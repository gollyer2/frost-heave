"""Everything that belongs to the node Body: neck, jacket, belt, toggles, trousers, socks, boots. Also the plain head and
the neck-warmer, which the heads take from here.

    python athlete_body.py             all pieces
    python athlete_body.py boots head  only these
Every piece is kept in work/athlete/part_*.pkl: thin mesh with charts, dense mesh to bake from, weights.
"""
import pickle
import sys
import time
from scipy.spatial import cKDTree
import athlete_cloth as CL
from athlete_shape import *


def keep(name, parts):
    with open(os.path.join(WORK, f"part_{name}.pkl"), "wb") as f:
        pickle.dump(parts, f, protocol=4)


def fetch(name):
    with open(os.path.join(WORK, f"part_{name}.pkl"), "rb") as f:
        return pickle.load(f)


_FIELD = []


def weigh(X, only=None):
    """Weights from the shared field. only: list of bones that may appear."""
    if not _FIELD:
        _FIELD.append(field())
    W = _FIELD[0].at(X).astype(float)
    if only is not None:
        m = np.zeros(len(ORDER))
        m[[IX[b] for b in only]] = 1
        W = W * m
    s = W.sum(1, keepdims=True)
    return np.where(s > 1e-4, W / np.maximum(s, 1e-9), 0)


def one(bone, n):
    W = np.zeros((n, len(ORDER)))
    W[:, IX[bone]] = 1
    return W


def wristed(X, W):
    """Sleeve ends, cuffs and the mouth of the mitts share these weights, so that they turn over the wrist as one."""
    W = W.copy()
    for sd in "LR":
        M, W0 = K.hand_axes(sd)
        h = (X - W0) @ M
        s = sstep(-0.112, 0.004, h[:, 1])
        k = (np.hypot(h[:, 0], h[:, 2]) < 0.12) * sstep(-0.170, -0.115, h[:, 1]) * (h[:, 1] < 0.05)
        w = one("LowerArm" + sd, len(X)) * (1 - s)[:, None] + one("Hand" + sd, len(X)) * s[:, None]
        W = W * (1 - k)[:, None] + w * k[:, None]
    return W


def tucked(X):
    """The last hand's breadth of a sleeve is gathered, so that the cuff of the mitt lies over it in every pose."""
    X = X.copy()
    lim = pchip([-0.160, -0.138, -0.122, -0.110, -0.095, -0.070, 0.020], [0.1000, 0.0860, 0.0715, 0.0620, 0.0560, 0.0520, 0.0480])
    for sd in "LR":
        M, W0 = K.hand_axes(sd)
        h = (X - W0) @ M
        r = np.maximum(np.hypot(h[:, 0], h[:, 2]), 1e-6)
        m = (h[:, 1] > -0.160) & (h[:, 1] < 0.060) & (r < 0.13)
        f = smin(r, lim(np.clip(h[:, 1], -0.160, 0.020)), 0.006) / r
        X[m] = (W0 + (h * np.stack([f, 1 + 0 * f, f], 1)) @ M.T)[m]
    return X


def pulled(L, F, W):
    """Where raised arms stretch the cloth so far that no seam and no stitch may be drawn on it: 0 to 1 for every point."""
    import athlete_pose as AP
    i, w = four(W)
    s = np.zeros(len(F))
    for _, S, _ in AP.tests(["up", "reach", "star"]):
        A = (S[i.astype(int)] * (w / 255.0)[..., None, None]).sum(1)
        X = np.einsum("nij,nj->ni", A[:, :, :3], L) + A[:, :, 3]
        for a, b in ((0, 1), (1, 2), (2, 0)):
            s = np.maximum(s, np.linalg.norm(X[F[:, a]] - X[F[:, b]], axis=1) / np.maximum(np.linalg.norm(L[F[:, a]] - L[F[:, b]], axis=1), 1e-6))
    v = np.zeros(len(L))
    for k in range(3):
        np.maximum.at(v, F[:, k], sstep(1.85, 2.60, s) * (np.linalg.norm(np.abs(L[F].mean(1)) * V(1, 0, 1) - CL.PIT * V(1, 0, 1), axis=1) < 0.15))
    A = link(F, len(L))
    v = np.maximum(v, 0.9 * (A @ v))
    for _ in range(2):
        v = 0.5 * v + 0.5 * (A @ v)
    return np.clip(1.25 * v, 0, 1)


def eased(L, F, X, W):
    """Raised arms pull at the whole side of a jacket: near the armpit the weights change slowly along the cloth, not at one line."""
    d = np.linalg.norm((X * V(1, 1, 1) - CL.PIT * np.stack([np.sign(X[:, 0]), 0 * X[:, 0] + 1, 0 * X[:, 0] + 1], 1)) * V(1, 0.8, 0.8), axis=1)
    k = (sstep(0.165, 0.060, d) * sstep(1.405, 1.350, X[:, 2]))[:, None]
    A = link(F, len(L))
    for _ in range(46):
        W = W + 0.6 * k * (A @ W - W)
    return W


def solid(p):
    """Wood and iron do not bend: every point has the weights of the middle."""
    p.W = np.repeat(weigh(p.P.mean(0)[None]), len(p.P), 0)
    return p


def lower(name, brush, q, target, label, first, weight=None, even=2e-4, it=16):
    """Thin mesh with charts from dense cloth. label(rest per face corner, faces) -> chart number, angle or None."""
    P, T = q["P"], q["T"]
    L, F = decimate(P, T, target, even, weight)
    i = cKDTree(P).query(L)[1]
    R = q["rest"][i] + (L - P[i])
    lab, ang = label(R, F)
    Tn, uv, isl, src = charts(L, F, lab, ang, first=lambda k, s, turns: first(k, R[s], turns), it=it)
    p = Part(name, brush, L[src], Tn, uv, isl, rest=R[src])
    p.N = smooth_normals(L, F)[src]
    p.high = dict(P=P, T=T, N=q["N"], rest=q["rest"])
    p.info["thin"] = (L, F, R)
    return p


def lip(name, brush, L, F, pick, th, deep, inward=None, back=0.0, close=0.0):
    """Rounded edge and a strip of lining for an open border of a thin mesh, so that cloth has a thickness.
    pick(points of a loop) -> bool. th: thickness, deep: how far the lining reaches in. close: it then turns inwards by this much,
    until it meets what is worn below, so that nobody looks past it."""
    N = smooth_normals(L, F)
    out = []
    for l in loops(F):
        X, n = L[l], N[l]
        if len(l) < 8 or not pick(X):
            continue
        t = unit(np.roll(X, -1, 0) - np.roll(X, 1, 0))
        e = np.cross(t, n)                                # away from the cloth
        for _ in range(3):
            e = unit(e + np.roll(e, 1, 0) + np.roll(e, -1, 0))
        inn = -n if inward is None else unit(inward(X))
        for _ in range(3):
            inn = unit(inn + np.roll(inn, 1, 0) + np.roll(inn, -1, 0))
        rows = [X, X + e * th * 0.42 + inn * th * 0.22, X + e * th * 0.42 + inn * th * 0.80, X + inn * th * 1.05 - e * th * 0.3, X + inn * (th * 1.3 + back) - e * deep]
        if close:
            rows.append(X + inn * close - e * (deep + 0.012))
        G = np.stack([np.concatenate([r, r[:1]]) for r in rows], 1)
        out_ = [e * 0.8 - inn * 0.4, e, e + inn * 0.6, inn + e * 0.2, inn, e][:len(rows)]        # where each row looks
        ref = np.stack([r - d * 0.01 for r, d in zip(rows, out_)], 1)
        p = sheet(name + (str(len(out)) if out else ""), brush, G, np.concatenate([ref, ref[:1]]))
        out.append(p)
    return out


# ---------------------------------------------------------------- jacket and trousers

def jacket():
    q = CL.load("jacket")
    q["P"] = tucked(q["P"])
    q["N"] = smooth_normals(q["P"], q["T"])
    R = q["rest"]
    m = CL.jacket_marks(R)
    w = 1 + 2.5 * bump(m["d"], 0.285, 0.10) * m["arm"] + 1.8 * (np.abs(R[:, 0]) > 0.15) * bump(R[:, 2], 1.36, 0.14) + 1.5 * q["pit"]
    w = np.where((R[:, 2] > 1.44) & (np.abs(R[:, 0]) < 0.13), 0.35, w)                    # under the scarf

    def label(X, F):
        c = X[F].mean(1)
        k = CL.jacket_marks(c)
        arm = k["arm"]
        lab = np.where(arm, np.where(c[:, 0] > 0, 0, 1), np.where(c[:, 1] < 0.006, 2, 3))
        a = CL.on_arm(X)[1][F]
        a = np.where(X[F][:, :, 0] * np.sign(c[:, 0])[:, None] < 0, 0, a)
        return lab, np.where(arm[:, None], a, 0.0)

    def first(k, X, turns):
        if k < 2:
            d, a, _ = CL.on_arm(X)
            return np.stack([(a + TAU * turns) * 0.075 * (1 if k == 0 else -1), -d], 1)
        return np.stack([X[:, 0] * (1 if k == 2 else -1), X[:, 2]], 1)
    p = lower("jacket", "jacket", q, 9500, label, first, w)
    L, F, R0 = p.info["thin"]
    W = wristed(L, eased(L, F, R0, weigh(R0)))
    near = cKDTree(L).query(p.P)[1]
    p.W, p.attr["pull"] = W[near], pulled(L, F, W)[near]
    p.info["sleeve"] = CL.jacket_marks(p.high["rest"])["arm"]
    L, F, _ = p.info["thin"]
    r = lip("jacket_hem", "lining", L, F, lambda X: X[:, 2].mean() < 0.92, 0.007, 0.060, lambda X: V(1, 1, 0) * -X, 0.004, 0.060)
    for a in r:
        a.W = weigh(a.P)
    return [p] + r


def trousers():
    q = CL.load("trousers")
    R = q["rest"]
    m = CL.trouser_marks(R)
    k = R[q["T"]].mean(1)[:, 2] < 0.950
    P, T, N, R2 = keep_faces(q["P"], q["T"], k, q["N"], R)
    q = dict(P=P, T=T, N=N, rest=R2)
    z = R2[:, 2]
    w = 1 + 1.6 * bump(z, 0.50, 0.12) + 1.5 * bump(z, 0.84, 0.10)
    w = np.where(z < 0.32, 0.4, w)
    around = lambda X: wrap(np.arctan2(np.abs(X[:, 0]) - 0.105, -(X[:, 1] - np.interp(X[:, 2], [0.3, 0.5, 0.8], [0.0, -0.022, 0.0]))) - pi / 2)      # 0 = outside

    def label(X, F):
        c = X[F].mean(1)
        lab = (c[:, 0] < 0).astype(int)
        a = around(X)[F]
        return lab, np.where((c[:, 2] < 0.835)[:, None], a, np.clip(a, -2.6, 2.6))

    def first(k, X, turns):
        return np.stack([-(around(X) + TAU * turns) * 0.088 * (1 if k == 0 else -1), X[:, 2]], 1)
    p = lower("trousers", "trousers", q, 6200, label, first, w)
    p.W = weigh(p.attr["rest"], ["Hips", "Spine", "ThighL", "ThighR", "ShinL", "ShinR"])
    return [p]


# ---------------------------------------------------------------- boots

_a = K.TOE_OUT
FOOT_M = np.stack([V(math.cos(_a), math.sin(_a), 0), V(-math.sin(_a), math.cos(_a), 0), Z3], 1)      # x outwards, y to the heel, z up
FOOT_O = V(K.ANKLE_L[0], K.ANKLE_L[1], 0)
SHAFT = lambda z: (-0.003 * (z - 0.095) / 0.205, -0.019 * (z - 0.095) / 0.205)
_SOLE = [(0.000, 0.036, 0.0415), (0.003, -0.030, 0.0400), (0.000, -0.100, 0.0500), (-0.003, -0.150, 0.0545), (-0.008, -0.200, 0.0490)]


def _outline(P):
    d = None
    for (ax, ay, ra), (bx, by, rb) in zip(_SOLE[:-1], _SOLE[1:]):
        dx, dy = bx - ax, by - ay
        t = np.clip(((P[0] - ax) * dx + (P[1] - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        q = np.sqrt((P[0] - ax - dx * t)**2 + (P[1] - ay - dy * t)**2) - (ra + (rb - ra) * t)
        d = q if d is None else smin(d, q, 0.02)
    return d


def _slab(P, grow, z0, z1, r):
    a = _outline(P) - grow
    b = np.abs(P[2] - (z0 + z1) / 2) - (z1 - z0) / 2
    return np.sqrt(np.maximum(a + r, 0)**2 + np.maximum(b + r, 0)**2) + np.minimum(np.maximum(a, b) + r, 0) - r


def boot_vol(h=0.0030):
    v = Vol((-0.085, -0.285, -0.012), (0.085, 0.105, 0.325), h)
    up = lambda P: (P[0], P[1], P[2] - 0.010 * np.clip((-P[1] - 0.165) / 0.09, 0, 1)**2)              # the toe looks up a little
    v.add(lambda P: sd_ell(up(P), V(-0.006, -0.192, 0.056), V(0.050, 0.061, 0.039)))
    v.add(lambda P: sd_ell(up(P), V(-0.001, -0.125, 0.062), V(0.053, 0.080, 0.045)), 0.03)
    v.add(lambda P: sd_cone(P, V(0, -0.115, 0.070), V(-0.001, -0.012, 0.130), 0.044, 0.053), 0.035)
    v.add(lambda P: sd_ell(P, V(0, 0.030, 0.066), V(0.0435, 0.048, 0.062)), 0.03)
    v.add(lambda P: sd_cone(P, V(0, -0.10, 0.052), V(0, 0.0, 0.056), 0.046, 0.041), 0.025)
    v.add(lambda P: sd_cone(P, V(0, 0.002, 0.10), V(SHAFT(0.30)[0], SHAFT(0.30)[1], 0.31), 0.0545, 0.063), 0.03)
    v.keep(lambda P: 0.026 - P[2] + 0.010 * np.clip((-P[1] - 0.165) / 0.09, 0, 1)**2, 0.004)

    def skin(P):
        x, y, z = up(P)
        ax, ay = SHAFT(z)
        fr = sstep(0.25, 0.75, -(y - ay) / np.sqrt((x - ax)**2 + (y - ay)**2 + 1e-9))                 # front of the shaft
        s = z + 0.55 * (y + 0.05)                                                                     # creases run down to the heel
        wob = 0.004 * np.sin(x * 55 + z * 20)
        r = 0.0026 * np.sin((s + wob - 0.100) * TAU / 0.027) * gauss(s, 0.105, 0.036) * (0.35 + 0.65 * sstep(0.06, -0.02, y))
        r = r + 0.0013 * np.sin((-y + 0.25 * z + wob) * TAU / 0.021) * gauss(-y, 0.118, 0.022) * sstep(0.05, 0.075, z) * 1.0
        r = r + 0.0018 * sstep(-0.1715, -0.1745, y + 1.6 * x * x) - 0.0010 * bump(y + 1.6 * x * x, -0.1700, 0.0035)     # toe cap
        r = r + 0.0016 * sstep(0.0085, 0.0115, y - 0.16 * (z - 0.03)) * sstep(0.112, 0.108, z)                         # heel counter
        top = sstep(0.086, 0.094, z) * fr
        r = r + top * (0.0016 * sstep(0.033, 0.030, np.abs(x)) - 0.0060 * sstep(0.0125, 0.0095, np.abs(x)))            # facing and the gap over the tongue
        return r
    v.push(skin)
    v.add(lambda P: _slab(up(P), 0.0065, 0.018, 0.0275, 0.003))                                       # welt
    v.add(lambda P: _slab(up(P), 0.0040, 0.000, 0.0215, 0.004), 0.0015)                               # sole
    v.cut(lambda P: np.maximum(np.abs(P[1] + 0.050) - 0.022, np.abs(P[2]) - 0.0065) + 0 * P[0], 0.004)                  # step before the heel
    return v.blur(1)


def _front(v, t, x, lift):
    """A place on the front of the boot: t 0 = low, 1 = top; x to the side; lift above the leather."""
    A = mix(V(0, -0.140, 0.098), V(-0.003, -0.080, 0.256), t)
    A[1] -= 0.012 * math.sin(pi * t) * -1
    n = unit(mix(V(0, -0.55, 0.83), V(0, -1, 0.12), min(1, t * 1.5)))
    q = A + n * 0.018 + V(x, 0.10 * abs(x), 0)
    return v.snap(q[None], 6, lift)[0]


def boots():
    v = boot_vol()
    p = carve("bootL", "boot", v, 1850, dirs=[(0, -0.35, 1), (0, 0, -1), (1, 0, 0.1), (-1, 0, 0.1), (0, 1, 0.1), (0, -1, 0.1)], even=1.5e-4, cutaway=lambda c: c[:, 2] < 0.312)
    out = [p]
    lo, hi = 0.0026, 0.0052
    n = 6
    rows = [(i / (n - 1)) for i in range(n)]
    eye = [(_front(v, t, -0.0205, 0.0004), _front(v, t, 0.0205, 0.0004)) for t in rows]
    k = 0
    for i in range(n - 1):
        for s in (0, 1):
            a, b = eye[i][s], eye[i + 1][1 - s]
            m = _front(v, (rows[i] + rows[i + 1]) / 2, 0.0, 0)
            m = v.snap(((a + b) / 2)[None], 1, 0)[0] * 0 + (a + b) / 2
            m = m + unit(V(0, -1, 0.35)) * (0.0050 if s else 0.0022)
            c = Curve([a, mix(a, m, 0.55) + unit(V(0, -1, 0.35)) * 0.0012, m, mix(b, m, 0.55) + unit(V(0, -1, 0.35)) * 0.0012, b])
            q = tube(f"laceL{k}", "lace", c, np.linspace(0, 1, 5), np.full(5, 0.0029), 4, V(0, -1, 0))
            out.append(q)
            k += 1
    a = _front(v, 1.0, 0, 0.004)
    kn = a + V(0, -0.003, 0.002)
    c = Curve([eye[-1][0], mix(eye[-1][0], kn, 0.6) + V(0, -0.003, 0), kn, mix(eye[-1][1], kn, 0.6) + V(0, -0.003, 0), eye[-1][1]])
    out.append(tube("laceL_top", "lace", c, np.linspace(0, 1, 7), np.full(7, 0.0028), 5, V(0, -1, 0)))
    out.append(tube("laceL_knot", "lace", Curve([kn + V(-0.0045, 0, 0.002), kn + V(0, -0.003, 0), kn + V(0.0045, 0, -0.002)]), np.array([0, 0.15, 0.5, 0.85, 1]), np.array([0.001, 0.0042, 0.0052, 0.0042, 0.001]), 6, V(0, -1, 0)))
    for s, nm in ((1, "a"), (-1, "b")):
        f = lambda q: np.array([kn + V(s * x, y, z) for x, y, z in q])
        loop = Curve(v.snap(f([(0.004, 0.000, 0.001), (0.018, 0.003, 0.006), (0.036, 0.013, 0.000), (0.044, 0.018, -0.014), (0.034, 0.009, -0.021), (0.016, 0.002, -0.011), (0.004, -0.001, -0.002)]), 4, 0.0048))
        out.append(tube(f"laceL_loop{nm}", "lace", loop, np.linspace(0, 1, 10), np.full(10, 0.0028), 4, V(0, -1, 0)))
        end = Curve(v.snap(f([(0.002, 0, -0.002), (0.010, 0.001, -0.016), (0.016, 0.001, -0.034 - 0.004 * s), (0.023, 0.003, -0.054 - 0.006 * s)]), 4, 0.0072))
        out.append(tube(f"laceL_end{nm}", "lace", end, np.array([0, 0.3, 0.6, 0.9, 1.0]), np.array([1, 1, 1, 1.15, 1.0]) * 0.0028, 4, V(0, -1, 0), capped=True))
    for q in out:
        q.density = 1.0 if q is p else 0.6
        if q.high is not None:
            q.high["rest"] = q.high["P"].copy()
        q.attr["rest"] = q.P.copy()
        q.move(FOOT_M, FOOT_O)
    p.W = weigh(p.P, ["ShinL", "FootL", "ToeL"])
    s = sstep(0.175, 0.215, p.P[:, 2])[:, None]
    p.W = p.W * (1 - s) + one("ShinL", len(p.P)) * s
    tree = cKDTree(p.P)
    for q in out[1:]:
        q.W = p.W[tree.query(q.P)[1]]
    # the sock, turned down over the top of the boot
    ax = lambda z: np.stack([FOOT_O[0] + (K.KNEE_L[0] - K.ANKLE_L[0]) * (z - 0.095) / 0.4, FOOT_O[1] + (K.KNEE_L[1] - K.ANKLE_L[1]) * (z - 0.095) / 0.4, z], -1)
    prof = Curve([V(.056, 0, .300), V(.064, 0, .334), V(.0765, 0, .3465), V(.0870, 0, .3375), V(.0895, 0, .315), V(.0880, 0, .288), V(.0850, 0, .268), V(.0770, 0, .2585), V(.066, 0, .2660)])

    def sock(nu, nv):
        th, s = np.linspace(0, TAU, nu + 1), np.linspace(0, 1, nv)
        c = prof.at(s)
        T, S = np.meshgrid(th, s, indexing="ij")
        soft = np.sin(pi * S)
        z = c[None, :, 2] + soft * (0.0040 * np.sin(2 * T + 0.6) + 0.0022 * np.sin(5 * T + 1.9)) * sstep(0.0, 0.6, S)
        r = c[None, :, 0] + soft * (0.0022 * np.sin(3 * T + 2.0) + 0.0013 * np.sin(7 * T))
        r = r + 0.0016 * soft * np.cos(34 * T) * (nu > 100)
        o = ax(z)
        return np.stack([o[..., 0] + r * np.sin(T), o[..., 1] - r * np.cos(T), z], -1), o, T, S
    G, o, T, S = sock(26, 9)
    q = sheet("sockL", "sock", G, None, None, a=T, sv=S)
    cen = np.repeat(ax(np.full(27, 0.302))[:, None], 9, 1) + unit(G - ax(np.full(27, 0.302))[:, None]) * V(1, 1, 0) * 0.074
    if (face_normals(q.P, q.T) * (q.P[q.T].mean(1) - cen.reshape(-1, 3)[q.T].mean(1))).sum() < 0:
        q.T = q.T[:, ::-1].copy()
        q.uv = q.uv * V(-1, 1) - (q.uv * V(-1, 1)).min(0)
    H, _, T2, S2 = sock(272, 48)
    X = H.reshape(-1, 3)
    HT = split(grid_faces(273, 48))
    hn = smooth_normals(X, HT)
    if (hn * (X - ax(np.full(len(X), 0.302)) - unit((X - ax(np.full(len(X), 0.302))) * V(1, 1, 0)) * 0.074)).sum() < 0:
        HT, hn = HT[:, ::-1], -hn
    q.high = dict(P=X, T=HT, N=hn, rest=np.stack([T2.ravel(), S2.ravel(), 0 * T2.ravel()], 1), grid=(273, 48))
    q.info["at"] = ("a", TAU, "sv", 1.0)
    q.attr["rest"] = np.stack([T.ravel(), S.ravel(), 0 * T.ravel()], 1)
    q.W = one("ShinL", len(q.P))
    out.append(q)
    return out + [a.mirror(a.name.replace("L", "R", 1), SWAP) for a in out]


# ---------------------------------------------------------------- belt, buckle, toggles

BELT_AT = -0.0045                                        # the inside of the belt, measured from the body surface


def belt():
    body = jacket_vol(0.004)
    zc = lambda ph: BELT_Z - 0.008 * np.cos(ph)
    prof = [(-0.0200, -0.0010), (-0.0185, 0.0030), (-0.0100, 0.0042), (0.0100, 0.0042), (0.0185, 0.0030), (0.0200, -0.0010)]

    def band(ph, prof, iso):
        q = []
        for z, r in prof:
            X = ring(zc(ph) + z, ph)
            X = body.snap(X, 5, 0.0)
            X[:, 2] = zc(ph) + z
            c = body.snap(ring(zc(ph), ph), 5, 0.0)
            X[:, :2] = mix(X[:, :2], c[:, :2], 0.75)
            n = unit(body.grad(X) * V(1, 1, 0.3))
            q.append(X + n * (iso + r))
        return np.stack(q, 1)
    out = []
    ph = np.linspace(-pi, pi, 49)
    G = band(ph, prof, BELT_AT)
    p = sheet("belt", "belt", G, np.stack([band(ph, [(0, -0.02)], 0)[:, 0]] * len(prof), 1), al=np.stack([ph] * len(prof), 1), ac=np.stack([np.full(49, q[0]) for q in prof], 1))
    out.append(p)
    c = np.array(prof)
    ph = np.linspace(0.02, 0.86, 13)                      # loose end, out of the buckle to the left
    hang = sstep(0.35, 0.9, ph)[:, None, None]
    G = band(ph, [(z * 0.93, r) for z, r in prof], BELT_AT + 0.0044) + hang * V(0, 0, -0.010) + hang * unit(ring(BELT_Z, ph) * V(1, 1, 0))[:, None] * 0.004
    tip = np.array([1.0, 1.0, 1.0, 1, 1, 1, 1, 1, 1, 1, 0.98, 0.80, 0.25])[:, None, None]
    G = (G - G.mean(1, keepdims=True)) * np.where(np.arange(13)[:, None, None] < 10, 1, tip * V(1, 1, 1)) + G.mean(1, keepdims=True)
    out.append(sheet("belt_end", "belt", G, G.mean(1, keepdims=True) - unit(ring(BELT_Z, ph) * V(1, 1, 0))[:, None] * 0.02, al=np.stack([ph + 9] * 6, 1), ac=np.stack([np.full(13, q[0]) for q in prof], 1)))
    f = lambda x, z, r: band(np.array([x / 0.128]), [(z, r)], BELT_AT)[0, 0]
    w, h, r = 0.0265, 0.0255, 0.008
    path = [(-w + r, -h), (0, -h), (w - r, -h), (w - r * .3, -h + r * .3), (w, -h + r), (w, 0), (w, h - r), (w - r * .3, h - r * .3), (w - r, h), (0, h), (-w + r, h), (-w + r * .3, h - r * .3), (-w, h - r), (-w, 0), (-w, -h + r), (-w + r * .3, -h + r * .3)]
    c = Curve(np.array([f(x, z, 0.0118) for x, z in path]), closed=True)
    s = np.sort(np.concatenate([c.knots[:-1], [1.0]]))
    b = tube("buckle", "iron", c, s, np.full(len(s), 0.0040), 6, V(0, -1, 0))
    out.append(b)
    pr = Curve([f(-w, 0.001, 0.0118), f(-w * 0.4, 0.001, 0.0142), f(w * 0.3, 0.0005, 0.0142), f(w + 0.003, 0, 0.0138)])
    out.append(tube("buckle_pin", "iron", pr, np.linspace(0, 1, 5), np.array([0.0030, 0.0025, 0.0022, 0.0020, 0.0014]), 5, V(0, -1, 0), capped=True))
    ph = np.linspace(0.405, 0.475, 3)                     # keeper loop
    k = band(ph, [(z * 1.12, q + 0.0052) for z, q in prof], BELT_AT)
    out.append(sheet("belt_loop", "belt", k, k.mean(1, keepdims=True) + V(0, 0.02, 0), al=np.stack([ph + 5] * 6, 1), ac=np.stack([np.full(3, q[0]) for q in prof], 1)))
    for q in out:
        q.attr["rest"] = q.P.copy()
        q.density = 1.0 if q.name.startswith("belt") else 0.8
        q.W = weigh(q.P * V(1, 1, 1))
    solid(b)
    out[[q.name for q in out].index("buckle_pin")].W = np.repeat(b.W[:1], len(out[[q.name for q in out].index("buckle_pin")].P), 0)
    return out


def toggles():
    """Wooden toggles with cord loops down the front."""
    q = CL.load("jacket")
    c = q["P"][q["T"]].mean(1)
    cloth = Rays(q["P"], q["T"][(c[:, 1] < -0.05) & (np.abs(c[:, 0]) < 0.16)])
    out = []

    def X(x, z, lift):
        """A place in front of the cloth at x, z. Below 6 mm it follows the cloth, above that it spans the dips."""
        p = np.array([[x + a, -0.24, z + b] for a in (-0.006, 0, 0.006) for b in (-0.006, 0, 0.006)])
        t, _, d = cloth.find(p, np.tile(V(0, -1, 0), (9, 1)), 0.0, 0.25)
        y = -0.24 + d
        return V(x, y[4] if lift < 0.006 else np.sort(y)[2], z) + V(0, -1, 0) * lift
    for i, z in enumerate((1.352, 1.272, 1.192, 1.106)):
        tilt = (0.10, -0.07, 0.05, -0.12)[i]
        x0 = -0.0300
        up = unit(X(x0 + tilt * 0.02, z + 0.02, 0) - X(x0 - tilt * 0.02, z - 0.02, 0))
        c = X(x0, z, 0.0120)
        cu = Curve([c - up * 0.0215 + V(0, 0.001, 0), c, c + up * 0.0215 + V(0, 0.001, 0)])
        s = np.array([0, 0.03, 0.14, 0.40, 0.46, 0.54, 0.60, 0.86, 0.97, 1.0])
        r = np.array([0.0015, 0.0040, 0.0058, 0.0070, 0.0056, 0.0056, 0.0070, 0.0058, 0.0040, 0.0015])
        out.append(tube(f"toggle{i}", "wood", cu, s, r, 7, V(0, -1, 0)))
        for nm, x1, w in (("a", 0.036, 0.0075), ("b", -0.068, 0.0045)):
            sg = 1 if x1 > x0 else -1
            for k in (1, -1):
                q = [X(x1, z + k * w * 0.5 - 0.001, 0.0040), X(mix(x1, x0, 0.4), z + k * w, 0.0062), X(x0 + sg * 0.012, z + k * w * 0.9, 0.0100), X(x0, z + k * 0.0035, 0.0195 if nm == "a" else 0.0060)]
                out.append(tube(f"cord{i}{nm}{k}", "lace", Curve(q), np.linspace(0, 1, 6), np.full(6, 0.0025), 4, V(0, -1, 0)))
            P = []
            for a in np.linspace(-1, 1, 4):               # leather patch that holds the cord
                P.append([X(x1 + sg * 0.004 + a * 0.0115, z + b * (0.0125 - 0.0035 * abs(a)), 0.0012 + 0.0050 * (1 - abs(a)**3) * (1 - abs(b)**3)) for b in (-1, -0.45, 0.45, 1)])
            P = np.array(P)
            out.append(sheet(f"tab{i}{nm}", "tab", P, P + V(0, 0.02, 0), a=np.repeat(np.linspace(-1, 1, 4)[:, None], 4, 1), b=np.repeat(np.array([[-1, -0.45, 0.45, 1.0]]), 4, 0)))
    for q in out:
        q.attr["rest"] = q.P.copy()
        q.density = 0.75
        q.W = weigh(q.P)
        if q.name.startswith(("toggle", "tab")):
            solid(q)
    return out


# ---------------------------------------------------------------- head and neck-warmer

EYE = V(0.0355, -0.1010, 1.638)


def head_vol(nose=True, h=0.0030):
    v = Vol((-0.125, -0.185, 1.40), (0.125, 0.160, 1.80), h)
    v.add(lambda P: sd_ell(P, V(0, 0.014, 1.662), V(0.0965, 0.1180, 0.1180)))
    v.add(lambda P: sd_ell(P, V(0, -0.030, 1.600), V(0.0800, 0.0880, 0.0950)), 0.05)                    # face
    v.add(lambda P: sd_ell(P, V(0, -0.050, 1.527), V(0.0520, 0.0600, 0.0420)), 0.05)                    # jaw
    v.add(lambda P: sd_ell(P, V(0, -0.0935, 1.514), V(0.0250, 0.0190, 0.0190)), 0.03)                   # chin
    v.add(lambda P: sd_cone(P, V(0, 0.010, 1.40), V(0, 0.016, 1.56), 0.060, 0.058), 0.03)
    if not nose:
        return v.blur(2).true()
    S = sx
    v.add(lambda P: sd_ell(S(P), V(0.0490, -0.0850, 1.5960), V(0.0310, 0.0290, 0.0270)), 0.030)         # cheeks
    v.add(lambda P: sd_cone(S(P), V(0.012, -0.1160, 1.6640), V(0.060, -0.0900, 1.6640), 0.0125, 0.0100), 0.022)     # brow
    v.cut(lambda P: sd_ell(S(P), V(0.0370, -0.1270, 1.6385), V(0.0240, 0.0190, 0.0150)), 0.016)         # sockets
    v.add(lambda P: sd_ell(S(P), EYE, V(0.0175, 0.0165, 0.0160)), 0.0045)                               # closed lids
    v.add(lambda P: sd_cone(P, V(0, -0.1080, 1.6560), V(0, -0.1400, 1.6050), 0.0105, 0.0140), 0.014)    # bridge of the nose
    v.add(lambda P: sd_ball(P, V(0, -0.1460, 1.5950), 0.0170), 0.010)
    v.add(lambda P: sd_ell(S(P), V(0.0140, -0.1290, 1.5900), V(0.0100, 0.0120, 0.0095)), 0.008)         # wings
    v.add(lambda P: sd_ell(P, V(0, -0.1130, 1.5520), V(0.0230, 0.0120, 0.0070)), 0.008)                 # lips
    v.add(lambda P: sd_ell(P, V(0, -0.1110, 1.5400), V(0.0195, 0.0120, 0.0075)), 0.007)
    v.cut(lambda P: sd_cone(S(P), V(0, -0.1290, 1.5465), V(0.0240, -0.1150, 1.5475), 0.0022, 0.0014), 0.004)
    a = 0.30                                                                                            # ears
    R = np.stack([V(math.sin(a), math.cos(a), 0) * V(1, 1, 1), V(0, -0.18, 1.0) / math.hypot(0.18, 1.0), unit(V(math.cos(a), -math.sin(a), -0.05))])
    v.add(lambda P: sd_ell(S(P), V(0.0960, 0.0180, 1.6260), V(0.0170, 0.0290, 0.0075), R), 0.006)
    v.add(lambda P: sd_torus(S(P), V(0.0985, 0.0190, 1.6280), R, 0.0165, 0.0275, 0.0040), 0.004)
    v.cut(lambda P: sd_ell(S(P), V(0.1015, 0.0140, 1.6230), V(0.0085, 0.0150, 0.0060), R), 0.005)
    return v.blur(1)


def head():
    v = head_vol()
    p = carve("head", "skin", v, 1900, dirs=[(0, -1, 0.15), (1, 0.1, 0), (-1, 0.1, 0), (0, 1, 0), (0, 0, 1), (0, -0.25, -1)], even=1e-4, cutaway=lambda c: c[:, 2] > 1.470,
              also=lambda c, l: np.where((l == 0) & ((c[:, 2] < 1.575) | ((c[:, 2] < 1.587) & (c[:, 1] > -0.134) & (np.abs(c[:, 0]) < 0.03))), 6, l))       # the hidden mouth is a piece of its own, so the nose lies flat
    p.high["rest"] = p.high["P"].copy()
    p.attr["rest"] = p.P.copy()
    t = sstep(1.500, 1.560, p.P[:, 2] - 0.25 * p.P[:, 1])[:, None]
    p.W = weigh(p.P, ["Neck", "Head", "Chest"]) * (1 - t) + one("Head", len(p.P)) * t
    p.density = 1.25
    return [p]


def neck():
    """The plain neck Body ends in: skin, and below it the edge of a wool shirt that closes the jacket."""
    z = np.array([1.424, 1.440, 1.452, 1.463, 1.472, 1.479, 1.492, 1.512, 1.536])
    a = np.array([0.136, 0.123, 0.107, 0.089, 0.0755, 0.0690, 0.0600, 0.0585, 0.0580])
    b = np.array([0.107, 0.103, 0.097, 0.085, 0.0750, 0.0690, 0.0600, 0.0585, 0.0580])
    y = np.array([0.000, 0.001, 0.003, 0.006, 0.0090, 0.0100, 0.0110, 0.0130, 0.0145])
    th = np.linspace(0, TAU, 21)
    X = np.stack([np.sin(th)[:, None] * a, y - np.cos(th)[:, None] * b, np.repeat(z[None], 21, 0)], -1)
    p = sheet("neck", "neck", X, np.stack([0 * X[..., 0], np.repeat(y[None], 21, 0), X[..., 2] - 0.02], -1), None)
    p.attr["rest"] = p.P.copy()
    t = sstep(1.500, 1.560, p.P[:, 2] - 0.25 * p.P[:, 1])[:, None]
    p.W = weigh(p.P, ["Neck", "Head", "Chest"]) * (1 - t) + one("Head", len(p.P)) * t
    p.density = 0.55
    return [p]


_wz = [1.420, 1.450, 1.480, 1.510, 1.540, 1.575, 1.620, 1.660]
WARM = (pchip(_wz, [0.108, 0.093, 0.0845, 0.0840, 0.0890, 0.0950, 0.0985, 0.099]), pchip(_wz, [0.104, 0.098, 0.102, 0.116, 0.1265, 0.1300, 0.127, 0.122]), pchip(_wz, [0.100, 0.090, 0.0845, 0.0860, 0.0950, 0.110, 0.124, 0.130]))


def warmer():
    """Knitted neck-warmer pulled up over the mouth: a tube with too much length, so it lies in folds."""
    v = head_vol(False, 0.004)
    b = Vol((-0.150, -0.180, 1.400), (0.150, 0.180, 1.720), 0.004)
    X = np.stack(np.meshgrid(*[b.lo[k] + b.h * np.arange(b.n[k]) for k in range(3)], indexing="ij"), -1)
    b.D = v.sample(X).astype(np.float32)
    b.add(lambda P: torso(P, WARM, 1.405, 1.690), 0.012)
    b.add(lambda P: sd_ell(sx(P), V(0.0490, -0.0870, 1.5960), V(0.0330, 0.0320, 0.0290)), 0.030)      # over the cheeks
    b.blur(3).true()
    s = b.copy()
    s.D = s.D - 0.004
    P, Q = s.quads()
    P = even_out(P, Q, s, 12)
    T = split_short(P, Q)
    top = lambda X: 1.5800 + 0.017 * sstep(0.02, 0.085, np.abs(X[:, 0])) + 0.054 * sstep(-0.01, 0.10, X[:, 1])
    P, T = trim(P, T, top(P) - P[:, 2])
    P, T = trim(P, T, P[:, 2] - 1.4260)
    k = pieces(T, len(P))
    P, T = keep_faces(P, T, k == np.bincount(k).argmax())
    R = P.copy()
    d = top(P) - P[:, 2]
    pin = (d < 0.004) | (P[:, 2] < 1.432)
    ph = np.arctan2(P[:, 0], -P[:, 1])
    lean = P[:, 2] + 0.010 * np.sin(ph * 1.0 + 0.7) + 0.006 * np.sin(2 * ph + 2.0)                 # folds run round, not quite level
    X = P + s.grad(P) * (0.0045 * np.sin(lean * TAU / 0.036 + 1.2 * np.sin(1.5 * ph)) + 0.0010 * Waves(21, 0.06, 3, 10)(P))[:, None] * sstep(0.0, 0.02, d)[:, None]
    X = drape(X, T, b, pin, (1.27, 0.985), Z3, 0.0035, np.minimum(np.where(d < 0.014, 0.0070, 0.0215), 0.004 + 0.5 * np.maximum(P[:, 2] - 1.445, 0)), 0.3, 0.0, 900, 1 / 200, bend=0.22, squeeze=0.6, leash=0.035)
    A = link(T, len(X))
    for _ in range(3):
        X = X + 0.5 * np.where(pin, 0, 1)[:, None] * (A @ X - X)
    q = dict(P=X, T=T, N=smooth_normals(X, T), rest=R)
    ang = lambda X: np.arctan2(X[:, 0], -(X[:, 1] + 0.005))
    p = lower("warmer", "warmer", q, 2000, lambda X, F: (np.zeros(len(F), int), ang(X)[F]), lambda k, X, t: np.stack([(ang(X) + TAU * t) * 0.105, X[:, 2]], 1), even=1.5e-4)
    L, F, _ = p.info["thin"]
    r = lip("warmer_top", "warmer_in", L, F, lambda X: X[:, 2].mean() > 1.52, 0.0075, 0.012)
    out = [p] + r
    for q in out:
        z = q.attr["rest"][:, 2] if "rest" in q.attr else q.P[:, 2]
        t = sstep(1.485, 1.545, z)[:, None]
        q.W = weigh(q.P, ["Neck", "Head", "Chest"]) * (1 - t) + one("Head", len(q.P)) * t
        q.attr.setdefault("rest", q.P.copy())
    return out


ALL = dict(jacket=jacket, trousers=trousers, boots=boots, belt=belt, toggles=toggles, neck=neck, head=head, warmer=warmer)
CLAY = dict(neck="d9a07f", jacket="b9ab93", lining="8f8578", trousers="4b4f5a", boot="6a4a30", lace="cdbf9f", sock="e6dcc8", belt="5a3b24", iron="777c85", wood="a97b4f", tab="6a4a30", skin="d9a07f", warmer="e6dcc8", warmer_in="cfc3ab")


def picture(parts, name, views, **k):
    import athlete_look as LK
    return LK.clay([(p.P, p.T, CLAY.get(p.brush, "cccccc"), p.normals()) for p in parts], views, name, **k)


if __name__ == "__main__":
    for n in sys.argv[1:] or list(ALL):
        t = time.time()
        r = ALL[n]()
        keep(n, r)
        print(f"{n:10s} {len(r):3d} parts {sum(len(p.T) for p in r):6d} triangles  {time.time() - t:5.1f} s", flush=True)
