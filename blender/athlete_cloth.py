"""Jacket and trousers: dense cloth draped over the body, with quilting, belt and boots pulling it in.

    python athlete_cloth.py            both
    python athlete_cloth.py trousers   only this one
Results are kept in work/athlete/cloth_*.npz: points, triangles, normals and the cloth's own coordinates.
"""
import sys
import time
from athlete_shape import *

NCH = 24                                                 # quilted channels round the body
RINGS = 9                                                # quilted rings along the sleeve
CUFF_D, HEM_Z, TAPE = 0.530, 0.866, 0.017
HOLE = lambda z: 0.206 + 0.030 * np.clip(1.47 - z, 0, 0.3)  # where the sleeve is set in
YOKE = lambda x, y: np.where(y < 0, 1.372 + 0.045 * np.abs(x), 1.335 + 0.10 * np.abs(x))


def _angle_table():
    """Channel number by angle: equal widths round the chest."""
    q = ring(1.25, np.linspace(-pi, pi, 1441))
    ph = np.unwrap(np.arctan2(q[:, 0], -q[:, 1]))
    ph = ph - ph[720]
    l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    l = l / l[-1] * NCH
    return ph, l - l[720]


_PH, _CH = _angle_table()


def channel(P):
    """Quilting coordinate round the torso, whole numbers at the seams; 0 at the front middle, + towards the left."""
    ph = np.arctan2(P[:, 0], -P[:, 1])
    ph = ph + 0.016 * np.sin(P[:, 2] * 9 + ph * 3) * np.abs(np.sin(ph))
    return np.interp(ph, _PH, _CH)


def on_arm(P):
    """Metres along the sleeve and angle round it (0 = outside top, + to the front), for either arm."""
    Q = P * V(1, 1, 1)
    Q[:, 0] = np.abs(Q[:, 0])
    s, _ = ARM_C.nearest(Q)
    C, T = ARM_C.at(s), ARM_C.tan(s)
    d = s * ARM_C.len + np.where(s > 0.999, dot(Q - C, T), 0) + np.where(s < 0.001, dot(Q - C, T), 0)
    up = unit(V(0.75, 0, 0.66) - T * (T @ V(0.75, 0, 0.66))[:, None])
    fr = np.cross(T, up)
    fr = np.where((fr[:, 1] > 0)[:, None], -fr, fr)
    return d, np.arctan2(dot(Q - C, fr), dot(Q - C, up)), T * np.stack([np.sign(P[:, 0]), 0 * s + 1, 0 * s + 1], 1)


def save(name, P, T, N, **attr):
    np.savez(os.path.join(WORK, f"cloth_{name}.npz"), P=P.astype(f4), T=T.astype(np.int32), N=N.astype(f4), **{k: np.asarray(v, f4) for k, v in attr.items()})


def load(name):
    d = np.load(os.path.join(WORK, f"cloth_{name}.npz"))
    return {k: (d[k].astype(np.int64) if k == "T" else d[k].astype(float)) for k in d.files}


def rounded(x, y, a, b, r):
    """Distance to a rounded rectangle with half sides a, b."""
    q, w = np.abs(x) - a + r, np.abs(y) - b + r
    return np.sqrt(np.maximum(q, 0)**2 + np.maximum(w, 0)**2) + np.minimum(np.maximum(q, w), 0) - r


def jacket_marks(P):
    """Where everything lies on the jacket, worked out on the shape it starts from."""
    d, ang, along = on_arm(P)
    ax, z = np.abs(P[:, 0]), P[:, 2]
    low = (z < 1.03) & (ax < 0.285)
    arm = (ax > HOLE(z)) & ~low
    ph = np.arctan2(P[:, 0], -P[:, 1])
    hem = HEM_Z + 0.008 * np.cos(ph)
    ch = channel(P)
    wid = np.linalg.norm(ring(z, ph + 0.01) - ring(z, ph - 0.01), axis=1) / 0.02 * np.gradient(_PH, _CH)[np.clip(np.searchsorted(_CH, ch), 0, 1440)]
    s1 = np.abs(ch - np.round(ch)) * wid                  # metres to the next seam
    sa = np.maximum(ax - HOLE(z), 0) / 0.66
    q = RINGS * sa / np.maximum(sa + np.maximum(CUFF_D - d, 0), 1e-6)
    s2 = np.where(q < 0.5, 1, np.abs(q - np.round(q)) * 0.052)
    elbow = rounded(wrap(ang + 1.75) * 0.068, d - 0.292, 0.046, 0.066, 0.030)
    up = z - YOKE(P[:, 0], P[:, 1]) - 0.055 * np.clip(ax - 0.20, 0, 0.1) / 0.1
    yoke = (up > 0) & (~arm | (q < 1.0))                  # the plain yoke runs on over the shoulder
    ye = np.where(arm & (q > 1.02), 1, np.abs(up))
    hole = np.where(low | (up > 0), 1, np.abs(ax - HOLE(z)))
    tape = np.where(arm, 1, z - hem)                      # metres above the hem
    flap = (ch + 0.62) * wid                              # metres from the edge of the left front, which lies on top
    return dict(d=d, ang=ang, along=along, arm=arm, ph=ph, ch=ch, wid=wid, s1=s1, q=q, s2=s2, elbow=np.where(arm, elbow, 1), yoke=yoke, ye=ye, hole=hole, tape=tape, flap=flap,
                belt=np.where(arm, 1, np.abs(z - BELT_Z + 0.008 * np.cos(ph))))


def unfold(X, P, body, A, rounds):
    """Takes the overlaps out of cloth: every point keeps its height over the body, but neighbours keep their order."""
    h = body.sample(X)
    t = X - P
    n = body.grad(P)
    t = t - n * dot(t, n)[:, None]
    for _ in range(rounds):
        t = t + 0.6 * (A @ t - t)
    Y = P + t
    for _ in range(3):
        Y = Y - body.grad(Y) * body.sample(Y)[:, None]
    return Y + body.grad(Y) * h[:, None]


def evened(h, a, b, ok, wide, na, nb, ring=False):
    """Mean of h over a stretch `wide` along a, at the same place b between two seams. a and b run from 0 to 1; wide in units of a."""
    from scipy.ndimage import gaussian_filter
    i, j = np.clip((a * na).astype(int), 0, na - 1), np.clip((b * nb).astype(int), 0, nb - 1)
    f = lambda A: gaussian_filter(A.reshape(na, nb).astype(float), (wide * na, 0.9), mode=("wrap" if ring else "nearest", "nearest"))
    w, v = f(np.bincount((i * nb + j)[ok], minlength=na * nb)), f(np.bincount((i * nb + j)[ok], h[ok], minlength=na * nb))
    out = h.copy()
    out[ok] = (v / np.maximum(w, 1e-6))[i[ok], j[ok]]
    return out


PIT = V(0.226, 0.004, 1.292)                              # the armpit


def jacket():
    t = time.time()
    body = jacket_vol(0.0034)
    P, Q = body.quads()
    P = even_out(P, Q, body, 10)
    T = split_short(P, Q)
    near = lambda P: np.abs(P[:, 0]) < 0.28
    P, T = trim(P, T, np.where(near(P), P[:, 2] - HEM_Z - 0.008 * np.cos(np.arctan2(P[:, 0], -P[:, 1])), 1.0))
    P, T = trim(P, T, CUFF_D - on_arm(P)[0])
    P, T = trim(P, T, 1.488 + 0.06 * P[:, 1] - P[:, 2])
    k = pieces(T, len(P))
    P, T = keep_faces(P, T, k == np.bincount(k).argmax())
    rest = P.copy()
    m = jacket_marks(P)
    arm, yoke, tape, belt, flap = m["arm"], m["yoke"], m["tape"], m["belt"], m["flap"]
    front = (P[:, 1] < 0) & ~arm
    seam = np.where(arm, m["s2"], m["s1"])
    mid = front & (np.abs(m["ch"]) < 1.5)                 # no quilting where the two fronts overlap
    seam = np.where(yoke | (mid & (np.abs(m["ch"]) < 0.9)), 0.05, seam)
    seam = np.where(m["elbow"] < 0.006, 0.05, seam)
    seam = np.minimum(np.minimum(seam, m["ye"]), m["hole"])
    pit = np.exp(-(np.linalg.norm((P * V(1, 1, 1) - PIT * np.stack([np.sign(P[:, 0]), 0 * tape + 1, 0 * tape + 1], 1)) * V(1, 0.75, 1), axis=1) / 0.060)**4)       # calm cloth in the armpit
    H = np.where(yoke, 0.0015, np.where(arm, 0.0125, np.where(P[:, 2] < BELT_Z, 0.0085, 0.0110)))
    H = np.where(m["elbow"] < 0, 0.0085, H)
    H = H * (1 - pit) - 0.001 * pit
    G = -0.0085 * (1 - pit) - 0.003 * pit                   # the bottom of the seams
    lo = np.full(len(P), -0.0165) * (1 - pit) - 0.006 * pit
    lo = np.maximum(lo, G - 0.0055)
    round_ = np.sqrt(np.clip(1 - (1 - np.clip(seam / np.where(yoke, 0.010, 0.0170), 0, 1))**2, 0, 1))                 # every channel is a small round pillow
    hi = G + (H - G) * round_
    khi = mix(0.45, 0.25, sstep(0.002, 0.008, seam))
    hi = np.minimum(hi, 0.0020 + 0.9 * np.abs(m["elbow"]))                                     # the patch is sewn down round its edge
    hi = mix(hi, np.minimum(hi, -0.003), sstep(0.0050, 0.0015, np.abs(tape - TAPE)))
    k = tape < TAPE - 0.002
    hi[k], khi[k], lo[k] = 0.0065, 0.4, 0.0005
    groove = -0.0125 + 0.95 * np.maximum(belt - 0.0215 - 0.0075 * front * bump(P[:, 0], 0, 0.055), 0)
    hi = np.minimum(hi, groove)                             # the belt pulls it in
    k = belt < 0.0235
    khi[k], lo[k] = 0.6, -0.016
    k = m["d"] > CUFF_D - 0.080                             # goes into the cuff of the mitt
    hi[k & arm], khi[k & arm] = -0.004, 0.6
    press = np.where(yoke, 6.0, 46.0) * (1 - 0.6 * bump(belt, 0, 0.05)) * np.where(m["elbow"] < 0.004, 0.25, 1) * np.where(tape < TAPE, 0.1, 1) * (1 - 0.8 * pit)
    ga = np.where(arm, 1.125, 1.050)
    gc = np.where(arm, 1.0 + 0.66 * hi / 0.068, 1.120)                                    # a sleeve is exactly as wide as its pillows are high, so nothing is left over to crease
    plain = yoke | (mid & (np.abs(m["ch"]) < 1.0)) | (tape < TAPE) | (m["elbow"] < 0)
    ga, gc = np.where(plain, 1.014, mix(ga, 1.0, pit)), np.where(plain, 1.014, mix(gc, 1.0, pit))
    ax = np.where(arm[:, None], m["along"], Z3)
    leash = np.where(tape < TAPE + 0.004, 0.008, 0.022) * (1 - 0.7 * pit)
    lo = np.where(tape < TAPE, lo, np.maximum(lo, hi - np.where(arm, 0.0040, 0.0060) - 0.004 * sstep(0.008, 0.002, seam)))    # shallow wrinkles, never a deep crease
    pin = (P[:, 2] > 1.474) & (np.abs(P[:, 0]) < 0.2)
    X = P + body.grad(P) * (0.0020 * Waves(4, 0.045, 3, 12)(P))[:, None]
    print("jacket", len(P), "points", round(time.time() - t, 1), "s", flush=True)
    X = drape(X, T, body, pin, (ga, gc), ax, lo, hi, khi, press, 520, 1 / 200, bend=0.10, squeeze=np.where(arm, 0.18, 0.45), damp=0.975, fric=0.25, leash=leash)
    A = link(T, len(X))
    X = unfold(X, P, body, A, 16)
    # A crease along the arm would cut through every pillow at the same place, and small ripples make ragged seams:
    # height and bulge are evened out along each pillow, round the arm and down the body.
    hx, g = body.sample(X), body.grad(P)
    ax_ = unit(ax - g * dot(ax, g)[:, None])
    rd = np.cross(g, ax_)
    t_ = X - P
    ta, tr = dot(t_, ax_), dot(t_, rd)
    h_, a_, r_ = hx.copy(), ta.copy(), tr.copy()
    for left in (True, False):
        k = arm & (m["elbow"] > 0.004) & ((P[:, 0] > 0) == left)
        f = lambda q: evened(q, (m["ang"] + pi) / TAU, m["q"] / RINGS, k, 0.040, 180, 340, True)
        h_[k] = (f(hx) + np.clip(0.30 * (hx - f(hx)), -0.0008, 0.0010))[k]
        a_[k] = (f(ta) + np.clip(0.30 * (ta - f(ta)), -0.0015, 0.0015))[k]
        r_[k] = 0.15 * tr[k]
    k = ~arm & ~yoke & (tape > TAPE + 0.004) & (belt > 0.030) & (seam < 0.049)
    c0, c1, z0 = m["ch"].min(), m["ch"].max(), 0.84
    for up in (True, False):                              # above and below the belt
        kk = k & ((P[:, 2] > BELT_Z) == up)
        f = lambda q: evened(q, (P[:, 2] - z0) / 0.66, (m["ch"] - c0) / (c1 - c0), kk, 0.013 / 0.66, 220, int((c1 - c0) * 26))
        for q, o in ((hx, h_), (ta, a_), (tr, r_)):
            o[kk] = f(q)[kk]
    sl = np.where(arm, sstep(0.0, 0.03, m["hole"]) * sstep(CUFF_D - 0.06, CUFF_D - 0.09, m["d"]) * sstep(0.004, 0.010, m["elbow"]),
                  k * sstep(0.030, 0.044, belt) * sstep(TAPE + 0.004, TAPE + 0.014, tape))
    Y = P + ax_ * a_[:, None] + rd * r_[:, None]
    for _ in range(3):
        Y = Y - body.grad(Y) * body.sample(Y)[:, None]
    Y = Y + body.grad(Y) * h_[:, None]
    X = X * (1 - sl[:, None]) + Y * sl[:, None]
    X = X + 0.35 * (A @ X - X)
    plk = np.where(front, sstep(1.10, 0.85, np.abs(m["ch"])), 0) * sstep(0.03, 0.05, tape)                               # the overlapping fronts lie flat and their edge is straight
    calm = np.maximum(plk, pit)
    for _ in range(26):
        X = X + 0.6 * calm[:, None] * (A @ X - X)
    X[:, 0] = mix(X[:, 0], rest[:, 0] * 1.03, plk)
    for _ in range(4):
        X = X + 0.6 * calm[:, None] * (A @ X - X)
    for _ in range(3):                                    # nothing stands out under the belt
        X = X - body.grad(X) * (np.maximum(body.sample(X) - np.maximum(groove, -0.0125) - 0.0006, 0) * sstep(0.034, 0.024, belt) * (belt < 1))[:, None]
    lift = 0.0023 * sstep(0.0015, -0.0015, m["elbow"]) + 0.0018 * sstep(TAPE + 0.001, TAPE - 0.002, tape)
    lift = lift + np.where(front, 0.0016 * sstep(-0.004, 0.002, flap) * sstep(0.085, 0.020, flap), 0) * sstep(0.024, 0.034, belt)
    X = X + smooth_normals(X, T) * lift[:, None]
    N = smooth_normals(X, T)
    m.pop("along")
    save("jacket", X, T, N, rest=rest, seam=seam, pit=pit, **m)
    print("jacket done", round(time.time() - t, 1), "s", flush=True)


def trouser_marks(P):
    z = P[:, 2]
    C = LEG_C.at(np.interp(-z, -LEG_C.Q[:, 2], LEG_C.S))
    ang = np.arctan2(np.abs(P[:, 0]) - C[:, 0], -(P[:, 1] - C[:, 1]))        # 0 = front, 90 degrees = outside
    knee = rounded((ang - 0.08) * 0.085, z - 0.508, 0.060, 0.092, 0.024)
    out = np.where(z < 0.90, np.abs(wrap(ang - 1.50)) * 0.085, np.abs(P[:, 1] - 0.005))
    return dict(side=np.sign(P[:, 0]), ang=ang, knee=knee, seam=out)


def trousers():
    t = time.time()
    body = trouser_vol(0.004)
    P, Q = body.quads()
    P = even_out(P, Q, body, 14)
    T = split_short(P, Q)
    P, T = trim(P, T, P[:, 2] - 0.283)
    P, T = trim(P, T, 1.020 - P[:, 2])
    rest = P.copy()
    m = trouser_marks(P)
    z = P[:, 2]
    pin = (z > 1.010) | (z < 0.290)
    low = sstep(0.64, 0.46, z)
    ga = 1.050 + 0.060 * low * sstep(0.28, 0.34, z) + 0.02 * gauss(z, 0.80, 0.05)
    gc = 1.030 + 0.012 * low
    k = m["knee"] < 0
    ga, gc = np.where(k, 1.035, ga), np.where(k, 1.02, gc)
    lo = np.full(len(P), -0.017)
    hi = np.interp(z, [0.283, 0.315, 0.35, 0.80, 0.86, 1.02], [-0.004, -0.001, 0.017, 0.017, -0.004, -0.006])
    k = (m["seam"] < 0.0025) & (z < 0.95)                   # side seam
    hi = np.where(k, np.minimum(hi, 0.004), hi)
    bend = np.where(np.abs(m["knee"]) < 0.004, 0.25, np.where(m["knee"] < 0, 0.14, 0.075))
    X = P + body.grad(P) * (0.0030 * Waves(11, 0.055, 3, 12)(P))[:, None]
    print("trousers", len(P), "points", round(time.time() - t, 1), "s", flush=True)
    X = drape(X, T, body, pin, (ga, gc), Z3, lo, hi, 0.3, 0.0, 900, 1 / 200, bend=bend, squeeze=0.55, damp=0.985, fric=0.30, leash=0.035)
    A = link(T, len(X))
    X = unfold(X, P, body, A, 8)
    X = X + 0.35 * (A @ X - X)
    X = X + smooth_normals(X, T) * (0.0026 * sstep(0.0015, -0.0015, m["knee"]))[:, None]
    N = smooth_normals(X, T)
    save("trousers", X, T, N, rest=rest, **m)
    print("trousers done", round(time.time() - t, 1), "s", flush=True)


if __name__ == "__main__":
    import athlete_look as L
    want = sys.argv[1:] or ["jacket", "trousers"]
    for n in want:
        globals()[n]()
    m = []
    for n, c in (("jacket", "b9ab93"), ("trousers", "5b5f6a")):
        if os.path.exists(os.path.join(WORK, f"cloth_{n}.npz")):
            q = load(n)
            m.append((q["P"], q["T"], c, q["N"]))
    L.clay(m, L.BODY, "cloth.png", w=520, h=860, fov=17)
    L.clay(m, [(0, 4, 2.4, (0, 0, 1.22)), (180, 6, 2.4, (0, 0, 1.22)), (20, 4, 2.4, (0.1, 0, 0.60)), (130, 6, 2.4, (0.2, 0, 1.20))], "cloth_near.png", w=760, h=760, cols=2, fov=18)
