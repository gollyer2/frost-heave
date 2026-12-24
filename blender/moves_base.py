"""The stance everything starts from and returns to, and small tools the clips share."""
import math
import numpy as np
import pose as P
from pose import V, unit, REST, Keys, vec, both, mirror, mix, sstep, clamp, cyc, syc, cubic, pchip, solve, ball_of_foot, rz

# palms forward and in, elbows down and away from the ribs; the same on both sides, so that every _l and _r clip can start here
GUARD = dict(lsp=0, lfr=1, lhs=0, **vec("lw", 0.255, -0.375, 1.085), **vec("lf", 0.10, -0.52, 0.85), **vec("ln", -0.52, -0.80, -0.20), **vec("lp", 0.62, 0.40, -0.68), lcu=16, lth=4, lsu=0, lsf=0, lho=0, lrl=0, lga=0)
FEET = dict(Lx=0.215, Ly=0.012, Lz=0, Lp=0, Lw=7, Lr=0, Lt=1, Lk=6, Lqw=0)
TRUNK = dict(hx=0, hy=0.045, hz=-0.10, hyaw=0, hpit=5, hrol=0, syaw=0, spit=3.5, srol=0, cyaw=0, cpit=3.5, crol=0, nyaw=0, npit=0, nrol=0, hdyaw=0, hdpit=3, hdrol=0)
READY = {**REST, **TRUNK, **both(**GUARD), **both(**FEET)}


def merge(*ds):
    o = {}
    for d in ds:
        o.update(d)
    return o


def freed(c):
    """The same pose, but with every hand held by its wrist in the space of Root instead of by the ball, the chest or the forearm."""
    i = {}
    solve(c, i)
    o = dict(c)
    for s, p in (("L", "l"), ("R", "r")):
        m = np.eye(3) if s == "L" else P.MX
        H = i["D"]["Hand" + s] @ m @ P.FH
        o.update({**vec(p + "w", *i["X"]["Hand" + s]), **vec(p + "f", *H[:, 1]), **vec(p + "n", *(-H[:, 2])), p + "sp": 0, p + "hs": 0, p + "fr": 1, p + "ho": 0, p + "fl": 0, p + "tw": 0, p + "dv": 0})
    j = {}
    solve(o, j, legs=False)
    for s, p in (("L", "l"), ("R", "r")):                   # the shoulders stay where they were
        o[p + "su"] += i["clav" + s][0] - j["clav" + s][0]
        o[p + "sf"] += i["clav" + s][1] - j["clav" + s][1]
    return o


def curl(r):
    """Bend of the fingers that follows a ball of radius r."""
    return math.degrees(math.asin(min(1, 0.115 / (2 * (r + 0.05))))) + 2


def stride(s, t0, t1, a, b, lift=0.07, pitch=22, mid=None, off=None, on=0, e=None):
    """Keys of one step: the foot stands at a until t0 and at b from t1 on. a, b, mid: x, y, yaw. It is up before it moves and there before it is down,
    so that it never scrapes. off: heel up when it leaves, on: when it lands (- = heel first)."""
    d = t1 - t0
    e = min(0.018, 0.16 * d) if e is None else e
    m = mid or (mix(a[0], b[0], 0.5), mix(a[1], b[1], 0.5), mix(a[2], b[2], 0.5))
    k = lambda p: {s + "x": p[0], s + "y": p[1], s + "w": p[2]}
    return [(t0, {s + "z": 0.0, **({s + "p": off} if off is not None else {})}), (t0 + e, k(a)), (t0 + d * 0.5, {**k(m), s + "z": lift, s + "p": pitch}), (t1 - e, k(b)), (t1, {s + "z": 0.0, s + "p": on})]


def hang(c, l=0.955, r=0.945, turn=True):
    """Moves the hips back and turns the chest until both arms are that long: he hangs on the ball, he does not carry it."""
    c = dict(c)

    def off(d):
        i = {}
        solve(d, i, legs=False)
        return V(i["armL"] - l, i["armR"] - r)
    for _ in range(6):
        e = off(c)
        if np.abs(e).max() < 0.0015:
            break
        a = (off({**c, "hy": c["hy"] + 0.01}) - e) / 0.01
        if not turn:
            c["hy"] -= float(clamp(e.mean() / a.mean(), -0.08, 0.08))
            continue
        b = (off({**c, "cyaw": c["cyaw"] + 1.0}) - e)
        x = np.linalg.solve(np.stack([a, b], 1), -e)
        c["hy"] += clamp(float(x[0]), -0.08, 0.08)
        c["cyaw"] += clamp(float(x[1]), -10, 10)
    return c


def arcs(k, sides="lr"):
    """The same keys, but in between the hands move on arcs round the shoulders instead of along straight lines."""
    new = []
    for p in sides:
        s = "L" if p == "l" else "R"
        m = V(1 if p == "l" else -1, 1, 1)
        last = None
        for t in sorted(q[0] for q in k.ch.get(p + "wx", [])):
            c = k(t)
            i = {}
            solve(c, i, legs=False)
            A, w, D = i["hold" + s]
            up, fw = i["clav" + s]
            d = D.T @ (w - A)
            n = float(np.linalg.norm(d))
            u = d / n
            q = {**vec(p + "w", *(u * m)), p + "st": n / P.REACH, p + "sp": 2, p + "ho": 0, p + "su": c[p + "su"], p + "sf": c[p + "sf"]}
            for _ in range(2):                             # the shoulder stays where it was
                solve({**c, **q}, i, legs=False)
                q[p + "su"] += up - i["clav" + s][0]
                q[p + "sf"] += fw - i["clav" + s][1]
            if last is not None and u @ last < -0.6:
                print("arc of", int(math.degrees(math.acos(u @ last))), "degrees before", t, p)
            last = u
            new.append((t, q))
    a = Keys(new, loop=k.loop)
    names = {n for _, q in new for n in q}

    def f(t):
        c, o = k(t), a(t)
        c.update({n: o[n] for n in names})
        return c
    f.keys = k
    return f


def foot_at(side, x, y, yaw, p, z=0.0, **more):
    """Controls of a foot whose ankle is at x, y (Root space), toes turned out by yaw, heel up by p; its lowest point at height z."""
    m = np.eye(3) if side == "L" else P.MX
    sg = 1 if side == "L" else -1
    A0, B0 = m @ P.K.ANKLE_L, m @ P.K.BALL_L
    H0 = m @ (P._G - P.FOOT_DIR * P.HEEL)
    F = rz(yaw * sg) @ P.about(m @ P.FOOT_LAT * sg, p)
    q = B0 if p >= 0 else H0
    o = rz(yaw * sg) @ ((q - A0) * V(1, 1, 0)) + F @ (A0 - q)
    return {side + "x": x - o[0], side + "y": y - o[1], side + "w": yaw, side + "p": p, side + "z": z, **{side + k: v for k, v in more.items()}}


class Gait:
    """One foot of a run. It stands from phase 0 to d and runs with the ground; its ball follows via points in between.
    v: how fast the ground runs under the body (x, y). at: place of the ball at touch-down. way: [(phase, along, across, height)] with
    along = metres against the ground's motion counted from the origin, across = sideways. roll: [(phase, heel up)], yaw: [(phase, toes out)]."""

    def __init__(s, side, T, v, d, at, way, roll, yaw, zin=-0.9, zout=1.0):
        s.side, s.T, s.d = side, T, d
        s.v = V(*v)
        n = float(np.linalg.norm(s.v))
        s.u = s.v / n                                      # direction in which the ground runs
        s.n = V(-s.u[1], s.u[0])
        a0, c0 = float(V(*at) @ s.u), float(V(*at) @ s.n)
        s.a0, s.c0, s.k = a0, c0, n * T
        a1 = a0 + s.k * d
        ph = [d] + [w[0] for w in way] + [1.0]
        s.al = cubic(ph, [a1] + [w[1] for w in way] + [a0], s.k, s.k)
        s.ac = cubic(ph, [c0] + [w[2] for w in way] + [c0], 0, 0)
        s.z = cubic(ph, [0] + [w[3] for w in way] + [0], zout, zin)
        s.roll = Keys([(p * T, {side + "p": a}) for p, a in roll], loop=T, smooth=True)
        s.yaw = Keys([(p * T, {side + "w": a}) for p, a in yaw], loop=T, smooth=True)

    def __call__(s, p):
        p %= 1.0
        t = p * s.T
        w = s.yaw(t)[s.side + "w"]
        if p <= s.d:
            a, c, z = s.a0 + s.k * p, s.c0, 0.0
        else:
            a, c, z = s.al(p), s.ac(p), max(s.z(p), 0.0)
        q = s.u * a + s.n * c
        return {**ball_of_foot(s.side, q[0], q[1], w), s.side + "z": z, s.side + "p": s.roll(t)[s.side + "p"]}
