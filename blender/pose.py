"""Posing an athlete: skeleton at rest, solver for legs, arms, shoulders and head, curves for the clips. Plain numpy.

A pose is a dictionary of controls (see REST). Angles in degrees, places in metres, Blender axes: the athlete
faces -Y, the left side is +X. yaw + turns to the left, pitch + leans forward, roll + leans to the left.
Capital L / R are the feet, small l / r the arms. All places and directions are real ones (x of the right side is
negative); only the angles of the feet are counted outwards on both sides. `mirror` gives the same pose on the other side.
"""
import math
import numpy as np
import skel as K
from skel import V, unit

D2R = math.pi / 180
TAU = math.tau


# ---------------------------------------------------------------- small maths

def mix(a, b, t):
    return a + (b - a) * t


def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def sstep(a, b, x):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def rx(a):
    c, s = math.cos(a * D2R), math.sin(a * D2R)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(a):
    c, s = math.cos(a * D2R), math.sin(a * D2R)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(a):
    c, s = math.cos(a * D2R), math.sin(a * D2R)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def ypr(y, p, r):
    return rz(y) @ rx(p) @ ry(r)


def about(ax, a):
    """Rotation by a degrees round a unit axis."""
    c, s = math.cos(a * D2R), math.sin(a * D2R)
    x, y, z = ax
    C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                     [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def quat(R):
    """w x y z of a rotation matrix."""
    t = R[0, 0] + R[1, 1] + R[2, 2]
    if t > 0:
        s = math.sqrt(t + 1) * 2
        q = [0.25 * s, (R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s]
    else:
        i = int(np.argmax(np.diag(R)))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = math.sqrt(max(R[i, i] - R[j, j] - R[k, k] + 1, 1e-12)) * 2
        q = [0, 0, 0, 0]
        q[0] = (R[k, j] - R[j, k]) / s
        q[i + 1] = 0.25 * s
        q[j + 1] = (R[j, i] + R[i, j]) / s
        q[k + 1] = (R[k, i] + R[i, k]) / s
    q = np.array(q)
    return q / np.linalg.norm(q)


def mat(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def slerp(A, B, t):
    if t <= 0:
        return A
    if t >= 1:
        return B
    q = quat(A.T @ B)
    if q[0] < 0:
        q = -q
    a = 2 * math.acos(min(1.0, q[0]))
    if a < 1e-7:
        return A
    return A @ about(unit(q[1:]), a * t / D2R)


def twist_of(R, ax):
    """Angle in degrees of the turn of R round axis ax."""
    q = quat(R)
    if q[0] < 0:
        q = -q
    return 2 * math.atan2(float(q[1:] @ ax), q[0]) / D2R


def pchip(x, y):
    """Curve through the points that never overshoots them: flat at every turning point."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    h = np.diff(x)
    d = np.diff(y) / h
    m = np.zeros(len(x))
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(x) - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    return hermite(x, y, m)


def cubic(x, y, v0=None, v1=None, closed=False):
    """Smoothest curve through the points (C2). v0, v1: slopes at the ends, None = free. closed: the ends are the same point."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    n = len(x)
    h = np.diff(x)
    d = np.diff(y) / h
    A, r = np.zeros((n, n)), np.zeros(n)
    for i in range(1, n - 1):                             # equal bending on both sides of every point, in terms of the slopes
        A[i, i - 1], A[i, i], A[i, i + 1] = h[i], 2 * (h[i - 1] + h[i]), h[i - 1]
        r[i] = 3 * (h[i] * d[i - 1] + h[i - 1] * d[i])
    if closed:
        A[0, 0], A[0, -1] = 1, -1
        A[-1, 0], A[-1, 1], A[-1, -2], A[-1, -1] = 2 * h[-1], h[-1], h[0], 2 * h[0]
        r[-1] = 3 * (h[-1] * d[0] + h[0] * d[-1])
    else:
        A[0, 0], r[0] = 1, v0 if v0 is not None else 0
        if v0 is None:
            A[0, 0], A[0, 1], r[0] = 2, 1, 3 * d[0]
        A[-1, -1], r[-1] = 1, v1 if v1 is not None else 0
        if v1 is None:
            A[-1, -1], A[-1, -2], r[-1] = 2, 1, 3 * d[-1]
    return hermite(x, y, np.linalg.solve(A, r))


def hermite(x, y, m):
    x, y, m = [float(a) for a in x], [float(a) for a in y], [float(a) for a in m]
    n = len(x)

    def f(u):
        if u <= x[0]:
            return y[0]
        if u >= x[-1]:
            return y[-1]
        i = 0
        while i < n - 2 and u >= x[i + 1]:
            i += 1
        h = x[i + 1] - x[i]
        t = (u - x[i]) / h
        a, b = t * t, t * t * t
        return (2 * b - 3 * a + 1) * y[i] + (b - 2 * a + t) * h * m[i] + (3 * a - 2 * b) * y[i + 1] + (b - a) * h * m[i + 1]
    return f


# ---------------------------------------------------------------- skeleton at rest

BONES = K.bones()
ORDER = list(BONES)
PARENT = {n: BONES[n][2] for n in ORDER}
HEAD = {n: np.asarray(BONES[n][0], float) for n in ORDER}
TAIL = {n: np.asarray(BONES[n][1], float) for n in ORDER}
KEYED = list(K.KEYED)
assert all(PARENT[n] is None or ORDER.index(PARENT[n]) < i for i, n in enumerate(ORDER))


def _axes(n):
    y = unit(TAIL[n] - HEAD[n])
    z = np.asarray(BONES[n][3], float)
    z = unit(z - y * (z @ y))
    return np.stack([np.cross(y, z), y, z], 1)


RESTM = {n: _axes(n) for n in ORDER}                       # axes of the bones at rest: x, along the bone, z
MX = np.diag([-1.0, 1, 1])
I3 = np.eye(3)
FH = np.stack([K.HL_T, K.HL_Y, K.HL_D], 1)                 # left hand at rest: thumb, along, back
PALM = V(0, K.PALM_AT[0], K.PALM_AT[1])                    # centre of the palm in that frame
FOOT_DIR = V(math.sin(K.TOE_OUT), -math.cos(K.TOE_OUT), 0)  # left foot
FOOT_LAT = V(math.cos(K.TOE_OUT), math.sin(K.TOE_OUT), 0)
_G = K.ANKLE_L * V(1, 1, 0)
HEEL = 0.082                                               # heel behind the ankle


def _boot():
    """Outline of the left boot at rest, and how much each point belongs to the toes."""
    p = [(-HEEL, -0.036, 0.0, 0), (-HEEL, 0.036, 0.0, 0), (0.05, 0.045, 0.0, 0), (0.05, -0.040, 0.0, 0), (0.135, 0.050, 0.0, 0.5), (0.135, -0.046, 0.0, 0.5), (0.225, 0.034, 0.004, 1), (0.225, -0.032, 0.004, 1),
         (0.262, 0.0, 0.014, 1), (-0.090, 0.0, 0.080, 0), (0.215, 0.0, 0.088, 1), (0.130, 0.0, 0.105, 0.5)]
    return np.array([_G + FOOT_DIR * a + FOOT_LAT * b + V(0, 0, z) for a, b, z, _ in p]), np.array([t for *_, t in p], float)


SOLE_P, SOLE_T = _boot()

REST = dict(
    hx=0, hy=0, hz=0, hyaw=0, hpit=0, hrol=0, syaw=0, spit=0, srol=0, cyaw=0, cpit=0, crol=0,
    nyaw=0, npit=0, nrol=0, hdyaw=0, hdpit=0, hdrol=0,     # the head is turned in the space of Root, so that the eyes stay where they look
    # the ball the mitts may lie on
    bx=0, by=-0.66, bz=1.0, br=0.30,
    # left arm: wrist, its space (0 Root, 1 chest, 2 = lw is only the direction from the shoulder in chest space and lst how far the arm is stretched, so that hands
    # move on arcs); hand: 0 follows the forearm, 1 turned freely; fingers point along lf, the palm looks along ln,
    # both in the space lhs (0 Root, 1 chest); bend of a hand that follows (+ towards the palm), turn, tilt; place of the elbow in chest space; fingers; thumb
    lwx=K.WL[0], lwy=K.WL[1], lwz=K.WL[2], lsp=1, lst=0.9, lfr=0, lfx=K.HL_Y[0], lfy=K.HL_Y[1], lfz=K.HL_Y[2], lnx=-K.HL_D[0], lny=-K.HL_D[1], lnz=-K.HL_D[2], lhs=1,
    lfl=0, ltw=0, ldv=0, lpx=0.50, lpy=0.72, lpz=-0.35, lcu=0, lth=0, lsu=0, lsf=0,
    # hold: 1 = the palm lies on the ball at the direction lc from its centre, lrl turns the hand there, lga is the gap to the ball
    lho=0, lcx=0.80, lcy=0.55, lcz=-0.20, lrl=0, lga=0,
    # left foot: place of the flat foot, height of its lowest point, heel up +, yaw + = toes out, roll, toes stay flat; knee outwards,
    # or the knee towards a direction in Root space with weight Lqw
    Lx=K.ANKLE_L[0], Ly=K.ANKLE_L[1], Lz=0, Lp=0, Lw=0, Lr=0, Lt=1, Lk=0, Lqx=0, Lqy=-1, Lqz=0, Lqw=0,
)
ARM = [k[1:] for k in REST if k[0] == "l"]
LEG = [k[1:] for k in REST if k[0] == "L"]
_FLIP = {"wx", "fx", "nx", "px", "cx"}                    # controls of the arms that change sign on the other side
for _k in ARM:
    REST["r" + _k] = -REST["l" + _k] if _k in _FLIP else REST["l" + _k]
for _k in LEG:
    REST["R" + _k] = -REST["L" + _k] if _k in ("x", "qx") else REST["L" + _k]
_ODD = {"hx", "hyaw", "hrol", "syaw", "srol", "cyaw", "crol", "nyaw", "nrol", "hdyaw", "hdrol", "bx"}


def other(k):
    """Name of the control on the other side and its sign."""
    if k in _ODD:
        return k, -1
    if k[0] in "lr" and k[1:] in ARM:
        return ("r" if k[0] == "l" else "l") + k[1:], -1 if k[1:] in _FLIP else 1
    if k[0] in "LR" and k[1:] in LEG:
        return ("R" if k[0] == "L" else "L") + k[1:], -1 if k[1:] in ("x", "qx") else 1
    return k, 1


def mirror(c):
    """The same pose on the other side."""
    o = {}
    for k, v in c.items():
        n, s = other(k)
        o[n] = v * s
    return o


def both(**c):
    """Controls of the left side, given to both sides."""
    return {**c, **mirror(c)}


def vec(p, x, y, z):
    """Three controls at once: vec("lw", x, y, z)."""
    return {p + "x": x, p + "y": y, p + "z": z}


def blend(a, b, w):
    """Pose between a and b."""
    o = dict(a)
    for k, v in b.items():
        o[k] = mix(a[k], v, w) if k in a else v
    return o


# ---------------------------------------------------------------- the solver

def two(a, c, la, lb, pole):
    """Two-bone chain: directions of both bones and the normal of the bend; also how far the reach was used."""
    d = c - a
    L = math.sqrt(float(d @ d))
    u = d / max(L, 1e-9)
    m = la + lb
    use = L / m
    L2 = min(max(L, abs(la - lb) + 1e-3), m * 0.9985)
    x = (la * la - lb * lb + L2 * L2) / (2 * L2)
    h = math.sqrt(max(la * la - x * x, 0))
    p = unit(pole - u * float(pole @ u))
    mid = a + u * x + p * h
    end = a + u * L2
    return unit(mid - a), unit(end - mid), unit(np.cross(p, u)), mid, end, use


def within(a, p, m, soft=0.05, top=0.985):
    """Pull p towards a so that the distance stays below top * m, starting gently a little earlier."""
    d = p - a
    L = math.sqrt(float(d @ d))
    s = (top - soft) * m
    if L <= s:
        return p
    L2 = s + soft * m * (1 - math.exp(-(L - s) / (soft * m)))
    return a + d * (L2 / L)


def bend_frame(u, n):
    n = unit(n - u * float(n @ u))
    return np.stack([u, n, np.cross(u, n)], 1)


def _rest_bend(a, b, c):
    u1, u2 = unit(b - a), unit(c - b)
    n = unit(np.cross(u1, u2))
    return bend_frame(u1, n), bend_frame(u2, n), u2


ARM1, ARM2, ARMU = _rest_bend(K.SL, K.EL, K.WL)
LEG1, LEG2, LEGU = _rest_bend(K.HIP_L, K.KNEE_L, K.ANKLE_L)
REACH = K.UPPER + K.LOWER
NECK_SHARE = 0.45


def _arm(Dc, Xc, c, p, ball, r, info):
    """The left arm. For the right one everything comes in mirrored and goes out mirrored. p: prefix of the controls."""
    g = (lambda k: c[p + k]) if p == "l" else (lambda k: -c["r" + k] if k in _FLIP else c["r" + k])
    v = lambda k: V(g(k + "x"), g(k + "y"), g(k + "z"))
    chest = lambda q: Xc + Dc @ (q - HEAD["Chest"])
    w = v("w")
    s = g("sp")
    arc = s >= 2
    if arc:
        reach = Dc @ unit(w) * g("st") * REACH
        w = chest(K.SL) + reach
    else:
        w = chest(w) if s >= 1 else (w if s <= 0 else mix(w, chest(w), s))
    ho = clamp(g("ho"))
    at = w
    if ho > 0:
        n = unit(v("c"))
        touch = ball + n * (r + g("ga"))
        at = mix(w, touch, ho)
    # clavicle: follows the hand a little, and gives more the longer the arm has to be
    t = Dc.T @ (at - chest(K.SL))
    far = math.sqrt(float(t @ t))
    t = t / max(far, 0.25)
    e = sstep(0.40, 0.62, far)
    up = 24 * sstep(-0.35, 1.0, t[2]) + g("su")
    fw = (16 + 12 * e) * sstep(0.0, 1.0, -t[1]) - (10 + 8 * e) * sstep(0.1, 0.9, t[1]) + 10 * sstep(0.1, 1.0, -t[0]) + g("sf")
    Ds = Dc @ rz(-fw) @ ry(-up)
    A = chest(HEAD["ShoulderL"]) + Ds @ (K.SL - HEAD["ShoulderL"])
    sd = "R" if p == "r" else "L"
    info["clav" + sd] = (up, fw)
    if arc:
        w = A + reach
    pole = Dc @ v("p")
    Hh = None
    if ho > 0:                                            # palm on the ball, fingers along the line from the shoulder, or along the forearm if the elbow is bent
        f = f0 = unit(touch - A)
        w0 = w
        free = g("fr") >= 2                               # lfr 2: the fingers point along lf as far as the ball allows
        if free:
            f = unit(v("f"))
        for k in range(1 if free else 5):
            y = unit(f - n * float(f @ n))
            if g("rl"):
                y = about(n, g("rl")) @ y
            Hh = np.stack([np.cross(y, n), y, n], 1)
            w = mix(w0, touch - Hh @ V(0, PALM[1], 0) - n * PALM[2], ho)
            if k < 4 and not free:
                f = unit(f0 * 0.3 + two(A, w, K.UPPER, K.LOWER, pole)[1] * 0.7)
    if ho < 1:
        w = mix(within(A, w, REACH), w, ho)
    u1, u2, nn, mid, end, use = two(A, w, K.UPPER, K.LOWER, pole)
    u_ = unit(w - A)
    info["hold" + sd] = (A, end, Dc)
    U, Lw = bend_frame(u1, nn) @ ARM1.T, bend_frame(u2, nn) @ ARM2.T
    H = None
    fr = clamp(g("fr"))
    if ho < 1:
        if fr < 1:
            H = Lw @ about(ARMU, g("tw")) @ about(FH[:, 0], -g("fl")) @ about(FH[:, 2], g("dv"))
        if fr > 0:
            y, n_ = unit(v("f")), v("n")
            hs = g("hs")
            if hs > 0:
                y, n_ = unit(mix(y, Dc @ y, hs)), mix(n_, Dc @ n_, hs)
            b = -unit(n_ - y * float(n_ @ y))
            Hf = np.stack([np.cross(y, b), y, b], 1) @ FH.T
            H = Hf if H is None else slerp(H, Hf, fr)
    if ho > 0:
        Hb = Hh @ FH.T
        H = Hb if H is None else slerp(H, Hb, ho)
    tw = twist_of(Lw.T @ H, ARMU)
    Lt = Lw @ about(ARMU, tw * 0.5)
    F = about(FH[:, 0], -g("cu"))
    th = g("th")
    T = about(unit(FH[:, 1] * 0.8 + FH[:, 2] * 0.2), th) @ about(FH[:, 0], -th * 0.4)
    info["arm" + sd], info["twist" + sd] = use, tw
    info["line" + sd] = (Dc.T @ u_, v("p"))                  # from the shoulder to the wrist, and where the elbow should go: both in chest space
    info["wrist" + sd] = math.degrees(math.acos(clamp(float((H @ FH[:, 1]) @ u2), -1, 1)))
    d = pole - u_ * float(pole @ u_)
    info["pole" + sd] = math.degrees(math.asin(clamp(math.sqrt(float(d @ d)) / math.sqrt(float(pole @ pole)))))
    return Ds, U, Lt, H, H @ F, H @ T


def solve(c, info=None, legs=True):
    """Controls -> {bone: turn against the parent, in the axes of the bone}, shift of the hips in its axes, world turns and places."""
    D, X = {"Root": I3}, {"Root": V(0, 0, 0)}
    info = {} if info is None else info

    def world(n, W, off=None):
        p = PARENT[n]
        D[n] = W
        X[n] = X[p] + D[p] @ (HEAD[n] - HEAD[p]) + (off if off is not None else 0)

    shift = V(c["hx"], c["hy"], c["hz"])
    world("Hips", ypr(c["hyaw"], c["hpit"], c["hrol"]), shift)
    world("Spine", D["Hips"] @ ypr(c["syaw"], c["spit"], c["srol"]))
    world("Chest", D["Spine"] @ ypr(c["cyaw"], c["cpit"], c["crol"]))
    hd = ypr(c["hdyaw"], c["hdpit"], c["hdrol"])
    world("Neck", slerp(D["Chest"], hd, NECK_SHARE) @ ypr(c["nyaw"], c["npit"], c["nrol"]))
    world("Head", hd)
    info["neck"] = math.degrees(2 * math.acos(min(1.0, abs(quat(D["Chest"].T @ hd)[0]))))
    ball = V(c["bx"], c["by"], c["bz"])

    # ---- arms: the right one is the left one seen in a mirror
    for s, p in (("L", "l"), ("R", "r")):
        if s == "L":
            r = _arm(D["Chest"], X["Chest"], c, p, ball, c["br"], info)
        else:
            r = [MX @ q @ MX for q in _arm(MX @ D["Chest"] @ MX, MX @ X["Chest"], c, p, MX @ ball, c["br"], info)]
        for n, W in zip(("Shoulder", "UpperArm", "LowerArm", "Hand", "Fingers", "Thumb"), r):
            world(n + s, W)

    # ---- legs
    for s in "LR" if legs else "":
        sg = 1 if s == "L" else -1
        m = I3 if s == "L" else MX
        A0, B0 = m @ K.ANKLE_L, m @ K.BALL_L
        H0 = m @ (_G - FOOT_DIR * HEEL)
        lat, dr = m @ FOOT_LAT * sg, m @ FOOT_DIR          # lat points to +X on both sides
        yaw = c[s + "w"] * sg
        p = c[s + "p"]
        F = rz(yaw) @ about(lat, p) @ about(dr, -c[s + "r"] * sg)
        toe = min(max(p, 0), 58) * c[s + "t"]
        Tl = about(lat, -toe)
        base = V(c[s + "x"], c[s + "y"], 0)
        if p >= 0:                                         # rolls over the ball of the foot, or back over the heel
            ank = base + rz(yaw) @ ((B0 - A0) * V(1, 1, 0)) + F @ (A0 - B0)
        else:
            ank = base + rz(yaw) @ ((H0 - A0) * V(1, 1, 0)) + F @ (A0 - H0)
        P = SOLE_P @ m.T
        q = (P - A0) @ F.T
        qt = (B0 - A0) @ F.T + (P - B0) @ (F @ Tl).T
        low = (q * (1 - SOLE_T)[:, None] + qt * SOLE_T[:, None])[:, 2].min() + ank[2]
        ank[2] += c[s + "z"] - low
        n = "Thigh" + s
        a = X["Hips"] + D["Hips"] @ (HEAD[n] - HEAD["Hips"])
        if c[s + "z"] > 0.02:
            ank = within(a, ank, K.THIGH + K.SHIN, 0.04, 0.992)
        # the knee bends in the plane that belongs to hips and foot together, so it never flips when the foot swings high
        side = unit(unit(D["Hips"] @ V(1, 0, 0)) * 0.55 + unit(rz(yaw) @ lat) * 0.45)
        side = rz(c[s + "k"] * sg) @ side
        pole = np.cross(unit(ank - a), side)
        qw = clamp(c[s + "qw"])
        if qw > 0:
            pole = mix(unit(pole), unit(V(c[s + "qx"], c[s + "qy"], c[s + "qz"])), qw)
        u1, u2, nn, mid, end, use = two(a, ank, K.THIGH, K.SHIN, pole)
        info["leg" + s] = use
        F1, F2 = _leg_rest[s]
        world(n, bend_frame(u1, nn) @ F1.T)
        Lw = bend_frame(u2, nn) @ F2.T
        u20 = m @ LEGU
        tw = float(np.clip(twist_of(Lw.T @ F, u20), -50, 50))
        info["ankle" + s] = math.degrees(math.acos(clamp(float((F @ (m @ V(0, 0, 1))) @ -u2), -1, 1)))
        world("Shin" + s, Lw @ about(u20, tw * 0.35))
        world("Foot" + s, F)
        world("Toe" + s, F @ Tl)
    info.update(D=D, X=X)
    if not legs:
        return None
    for n in ORDER:
        if n not in D:
            world(n, D[PARENT[n]])
    out = {n: quat(RESTM[n].T @ (D[PARENT[n]].T @ D[n]) @ RESTM[n]) for n in KEYED}
    return out, RESTM["Hips"].T @ shift


_leg_rest = {"L": (LEG1, LEG2), "R": _rest_bend(K.mx(K.HIP_L), K.mx(K.KNEE_L), K.mx(K.ANKLE_L))[:2]}


# ---------------------------------------------------------------- curves

class Keys:
    """Curves through poses. keys: [(time, {control: value})]; controls that are missing in a key keep their own rhythm.
    drag: {control: delay in seconds}. loop: length of the cycle or None. smooth: controls drawn with the smoothest curve."""

    def __init__(self, keys, loop=None, base=None, drag=None, smooth=()):
        self.loop, self.base, self.drag = loop, {**REST, **(base or {})}, drag or {}
        ch = {}
        for t, d in keys:
            for k, v in d.items():
                if k not in REST:
                    raise KeyError(k)
                ch.setdefault(k, []).append((t, v))
        self.f, self.ch = {}, ch
        for k, a in ch.items():
            a = sorted({round(q[0], 6): q for q in a}.values(), key=lambda q: q[0])     # two keys at the same time: the later one counts
            t, v = [q[0] for q in a], [q[1] for q in a]
            assert all(q > p for p, q in zip(t, t[1:])), (k, t)
            if loop:
                if t[0] <= 1e-9 and t[-1] >= loop - 1e-9:
                    t, v = t[:-1], v[:-1]
                if len(t) > 1:
                    t = [q - loop for q in t] + t + [q + loop for q in t]
                    v = v * 3
            if len(t) == 1:
                self.base[k] = v[0]
                continue
            self.f[k] = (cubic if (smooth is True or k in smooth) and len(t) > 2 else pchip)(t, v), t[0], t[-1]

    def __call__(self, t):
        o = dict(self.base)
        for k, (f, a, b) in self.f.items():
            u = t - self.drag.get(k, 0)
            o[k] = f(u % self.loop if self.loop else min(max(u, a), b))
        return o


def cyc(p):
    return math.cos(TAU * p)


def syc(p):
    return math.sin(TAU * p)


def tremble(p, k, seed, f=(11, 13, 16, 19)):
    """Small shaking that repeats when p has gone from 0 to 1."""
    r = np.random.default_rng(seed)
    return k * sum(a * math.sin(TAU * (q * p + h)) for q, a, h in zip(f, (0.5, 0.45, 0.4, 0.3), r.uniform(0, 1, 4)))


def swivel(U, W, loop, tau=0.022, dt=1 / 60):
    """The way of the elbow round the line from shoulder to wrist as one calm curve. U: directions of that line, W: where the elbow should go,
    one row per frame. Where the wish points along the arm it says nothing, and the curve simply passes over that moment."""
    U = U / np.linalg.norm(U, axis=1, keepdims=True)
    W = W / np.linalg.norm(W, axis=1, keepdims=True)
    n = len(U)
    e = np.empty((n, 3))
    d = W[0] - U[0] * (W[0] @ U[0])
    e[0] = unit(d if np.linalg.norm(d) > 1e-3 else np.cross(U[0], V(0.3, 0.5, 0.8)))
    for i in range(1, n):                                  # carried along without any turn of its own
        q = np.cross(U[i - 1], U[i])
        s = np.linalg.norm(q)
        a = about(q / s, math.degrees(math.atan2(s, U[i - 1] @ U[i]))) @ e[i - 1] if s > 1e-9 else e[i - 1]
        e[i] = unit(a - U[i] * (a @ U[i]))
    g = np.cross(U, e)
    a, b = (W * e).sum(1), (W * g).sum(1)
    k = a * a + b * b                                       # sine squared of the angle between wish and arm
    f = np.empty(n)
    last = 0.0
    for i in range(n):
        x = math.atan2(b[i], a[i])
        f[i] = x + TAU * round((last - x) / TAU)
        last = f[i] if k[i] > 0.02 else last
    w = np.clip((k - 0.03) / 0.35, 1e-4, 1) ** 2
    lam = (tau / dt) ** 4
    A, r = np.diag(w), w * f
    m = n - 1
    if loop:                                               # frame n - 1 is frame 0 again, but seen from a carried frame that has turned
        gap = f[-1] - f[0]
        A, r = A[:m, :m].copy(), r[:m].copy()
        for i in range(m):
            z = [((i - 1) % m, 1.0, -gap if i == 0 else 0.0), (i, -2.0, 0.0), ((i + 1) % m, 1.0, gap if i == m - 1 else 0.0)]
            for p, u, _ in z:
                for q, v, _ in z:
                    A[p, q] += lam * u * v
                r[p] -= lam * u * sum(v * o for _, v, o in z)
        x = np.linalg.solve(A, r)
        x = np.append(x, x[0] + gap)
    else:
        for i in (0, m):
            A[i, i] += 1e4
            r[i] += 1e4 * f[i]
        for i in range(1, m):
            z = [(i - 1, 1.0), (i, -2.0), (i + 1, 1.0)]
            for p, u in z:
                for q, v in z:
                    A[p, q] += lam * u * v
        x = np.linalg.solve(A, r)
    return e * np.cos(x)[:, None] + g * np.sin(x)[:, None]


def ball_of_foot(side, x, y, yaw):
    """Controls of a foot whose ball stands at x, y: it can drill round on that point."""
    m = I3 if side == "L" else MX
    o = rz(yaw * (1 if side == "L" else -1)) @ (m @ ((K.BALL_L - K.ANKLE_L) * V(1, 1, 0)))
    return {side + "x": x - o[0], side + "y": y - o[1], side + "w": yaw}


if __name__ == "__main__":
    import time
    t0 = time.perf_counter()
    inf = {}
    for _ in range(200):
        out, sh = solve(REST, inf)
    print("one pose %.2f ms" % ((time.perf_counter() - t0) * 5))
    print("largest turn at rest", max(math.degrees(2 * math.acos(min(1, abs(q[0])))) for q in out.values()), "degrees")
    e = max(np.linalg.norm(inf["X"][n] - HEAD[n]) for n in ORDER)
    print("largest shift at rest %.5f m" % e)
    a = {**REST, "lwx": 0.2, "lwy": -0.4, "lwz": 1.3, "hyaw": 20, "cpit": 12, "Ly": -0.3, "Lp": 20, "lfr": 1, "lfx": 0, "lfy": -0.5, "lfz": 1, "lnx": -0.5, "lny": -1, "lnz": 0, "rho": 1}
    p, _ = solve(a)
    q, _ = solve(mirror(a))
    w = 0
    for n in KEYED:
        o = n[:-1] + {"L": "R", "R": "L"}[n[-1]] if n[-1] in "LR" else n
        w = max(w, np.abs(np.abs(q[o]) - np.abs(p[n])).max())
    print("mirror error %.2e" % w)
