"""Pines bowed under snow, and boulders. A pine is a trunk and a list of boughs; every bough is one drooping surface:
the needles are that surface with a ragged rim, the snow is a swollen pillow lying on it, all pillows of a tree fused in one field."""
import math
import os
import sys

os.environ.setdefault("NUMBA_NUM_THREADS", "6")
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import court_fast as fast
from court_kit import Pile, snow_uv, facing
from court_lib import unit, sstep
from court_treefield import *

# where things are in the picture `pine` (512 x 512): needles left, bark right, both run with v
NEEDLE = (0.02, 0.70)
BARK = (0.75, 0.98)


class Pine:
    def __init__(s, seed, height, axis, trunk, boughs, tips=(), sticks=(), core=(), fuse=0.09, lump=0.016):
        s.seed, s.H, s.axis, s.trunk = seed, height, axis, trunk
        s.B, s.E = np.array(boughs, float), np.array(tips, float).reshape(-1, 6)
        s.sticks, s.core, s.fuse, s.lump = sticks, core, fuse, lump

    def at(s, b, u, v, dy=0.0):
        L = b[LL]
        al, la = u * L, v + b[BEND] * L * u * u
        return np.array([b[BX] + b[CA] * al - b[SA] * la, surf(b, u, v) + dy, b[BZ] + b[SA] * al + b[CA] * la])

    def up(s, b, u, v):
        e = 0.02
        n = np.cross(s.at(b, u, v + e) - s.at(b, u, v - e), s.at(b, u + e, v) - s.at(b, u - e, v))
        return unit(n if n[1] > 0 else -n)

    def field(s, P):
        return snowfield(np.ascontiguousarray(P, dtype=np.float64), s.B, s.E, s.seed, s.fuse, s.lump)


def make_bough(rng, axis, h, az, L, t, n=6, heavy=1.0, rise=(0.10, 0.42), droop=(0.52, 0.66), wide=1.0):
    b = np.zeros(18)
    x, z = axis(h)
    b[BX], b[BZ], b[HH], b[CA], b[SA], b[LL] = x, z, h, math.cos(az), math.sin(az), L
    b[RISE] = rise[0] + (rise[1] - rise[0]) * t + rng.normal() * 0.05
    b[DROOP] = droop[0] + (droop[1] - droop[0]) * (1 - t) + rng.normal() * 0.05
    b[WW] = max(min(0.30 * L * 6 / n, 0.42 * L) * wide * rng.uniform(0.88, 1.12), 0.055)
    b[SIDE] = rng.uniform(0.30, 0.48)
    full = rng.uniform(0.82, 1.15) if rng.random() > 0.14 else rng.uniform(0.45, 0.65)
    b[TT] = (0.105 + 0.115 * min(L, 1.7)) * heavy * full
    b[DROOP] = min(b[DROOP], b[RISE] + (h - 0.44) / L)     # the lowest tips stay clear of the ground
    b[BEND] = rng.normal() * 0.07
    b[LOB] = np.clip(L * 2.4, 1.6, 4.2)
    b[PH1], b[PH2] = rng.uniform(0, 1, 2)
    b[AMP] = rng.uniform(0.09, 0.17)
    b[U0] = 0.06 + 0.10 * (full < 0.7)
    b[SNOWW] = 0.93 if full > 0.7 else 0.74
    return b


def whorls(rng, tiers, axis, prof, Rmax, h0, H, count, **kw):
    out, spin = [], rng.uniform(0, TAU)
    for h in tiers:
        t = (h - h0) / (H - h0)
        n = count(t)
        spin += 2.399 + rng.normal() * 0.12
        for j in range(n):
            az = spin + (j + rng.uniform(-0.17, 0.17)) / n * TAU
            out.append(make_bough(rng, axis, h + rng.uniform(-0.17, 0.17) * (1 - 0.25 * t), az, Rmax * prof(t) * rng.uniform(0.84, 1.14), t, n, **kw))
    return out


def slim():
    """Tall and slim: many short boughs held close, a long pointed crown."""
    rng = np.random.default_rng(1207)
    axis = lambda y: (0.05 * math.sin(y * 0.55), 0.045 * math.sin(y * 0.43 + 1))
    H, h0 = 8.2, 0.70
    tiers, h = [], h0 + 0.30
    while h < 7.80:
        tiers.append(h)
        h += 0.64 - 0.034 * (h - h0)
    prof = lambda t: (1 - t) ** 0.80 * (0.86 + 0.14 * min(1, t / 0.10)) + 0.055
    B = whorls(rng, tiers, axis, prof, 1.36, h0, H, lambda t: 5 if t < 0.55 else 4 if t < 0.84 else 3, droop=(0.60, 0.86), rise=(0.16, 0.50))
    x, z = axis(7.7)
    return Pine(1207, H, axis, (0.185, 0.022, 0.42), B, [(x, 7.78, z, 0.085, 0.13, 0.085), (x + 0.012, 7.98, z, 0.052, 0.110, 0.052)], core=[(q, 0.42) for q in np.arange(1.15, 6.6, 0.8)])


def broad():
    """Full and heavy: broad tiers bowed to the ground under their load."""
    rng = np.random.default_rng(2719)
    axis = lambda y: (0.07 * math.sin(y * 0.5 + 0.7), 0.06 * math.sin(y * 0.38 + 2))
    H, h0 = 8.2, 0.62
    tiers, h = [], h0 + 0.42
    while h < 7.80:
        tiers.append(h)
        h += 0.82 - 0.055 * (h - h0)
    prof = lambda t: (1 - t) ** 0.88 * (0.90 + 0.10 * min(1, t / 0.12)) + 0.05
    B = whorls(rng, tiers, axis, prof, 2.15, h0, H, lambda t: 7 if t < 0.30 else 6 if t < 0.5 else 5 if t < 0.78 else 4 if t < 0.9 else 3, heavy=1.18, droop=(0.56, 0.70), rise=(0.14, 0.46))
    x, z = axis(7.7)
    return Pine(2719, H, axis, (0.235, 0.026, 0.40), B, [(x, 7.72, z, 0.120, 0.15, 0.120), (x + 0.015, 7.96, z - 0.01, 0.070, 0.125, 0.070)], core=[(q, 0.40) for q in np.arange(1.25, 6.6, 0.8)], fuse=0.11, lump=0.020)


def bent():
    """Storm-bent: a crooked trunk, boughs streaming to one side, bare wood on the other."""
    rng = np.random.default_rng(3331)

    def axis(y):
        q = max(y - 0.6, 0) / 7.6
        return 1.05 * q ** 1.7 - 0.36 * math.sin(q * math.pi * 1.15) + 0.08 * math.sin(y * 1.9) * min(1, y), 0.22 * math.sin(y * 0.8) * q + 0.10 * q
    H, h0 = 7.4, 1.20
    B = []
    plan = [(1.60, 0.04, 1.60, 1.15), (1.80, 0.33, 1.10, 0.9), (1.90, 0.74, 1.25, 1.0), (2.45, -0.10, 1.70, 1.2), (2.60, 0.20, 1.40, 1.05), (2.75, 0.55, 0.85, 0.7),
            (3.15, 0.06, 1.75, 1.25), (3.25, 0.80, 1.05, 0.95), (3.45, 0.36, 0.95, 0.8), (3.85, -0.04, 1.55, 1.2), (3.95, 0.17, 1.20, 1.0), (4.10, 0.62, 0.80, 0.75),
            (4.55, 0.05, 1.38, 1.2), (4.62, 0.84, 0.95, 1.0), (4.80, 0.34, 0.80, 0.8), (5.15, -0.03, 1.12, 1.1), (5.28, 0.19, 0.86, 0.95), (5.40, 0.60, 0.55, 0.6),
            (5.72, 0.03, 0.88, 1.05), (5.82, 0.82, 0.62, 0.8), (6.12, 0.10, 0.64, 0.95), (6.20, 0.88, 0.48, 0.8), (6.28, 0.42, 0.40, 0.6), (6.55, 0.02, 0.44, 0.9), (6.62, 0.35, 0.30, 0.6), (6.66, 0.72, 0.28, 0.6), (6.86, 0.06, 0.28, 0.8), (6.92, 0.42, 0.18, 0.6), (6.94, 0.74, 0.18, 0.6),
            (2.10, 0.46, 0.95, 0.8), (3.00, 0.62, 0.80, 0.75), (4.30, 0.48, 0.70, 0.7)]
    for h, a, L, load in plan:
        t = (h - h0) / (H - h0)
        b = make_bough(rng, axis, h, a * TAU + rng.normal() * 0.08, L, t, n=5, heavy=1.12 * load, rise=(0.05, 0.40), droop=(0.50, 0.62), wide=0.95)
        b[BEND] += -0.10 * math.sin(a * TAU)
        B.append(b)
    x, z = axis(6.95)
    sticks = [stick(rng, axis, h, a * TAU, L, u) for h, a, L, u in ((1.05, 0.52, 0.55, 0.05), (1.30, 0.12, 0.42, -0.10), (2.25, 0.50, 0.80, 0.12), (3.62, 0.52, 0.80, 0.10), (4.95, 0.50, 0.55, 0.15))]
    return Pine(3331, H, axis, (0.215, 0.030, 0.45), B, [(x + 0.02, 6.94, z, 0.090, 0.13, 0.085), (x + 0.06, 7.15, z + 0.01, 0.056, 0.115, 0.052)], sticks=sticks, core=[(q, 0.34) for q in np.arange(1.7, 5.6, 0.8)], fuse=0.09, lump=0.018)


def stick(rng, axis, h, az, L, up_):
    x, z = axis(h)
    d, s = np.array([math.cos(az), up_, math.sin(az)]), np.array([-math.sin(az), 0, math.cos(az)])
    return [np.array([x, h, z]) + d * L * u + s * (0.10 * L * math.sin(u * 4 + h)) + np.array([0, -0.25 * L * u * u, 0]) for u in (0, 0.5, 1.0)], 0.022 + 0.012 * L


def limb(p, pts, rad, n, tint, rng, cap=False):
    pts, m = np.asarray(pts, float), len(pts)
    d = unit(np.gradient(pts, axis=0))
    ref = np.array([0, 1.0, 0]) if abs(d[0][1]) < 0.8 else np.array([1.0, 0, 0])
    V, N, U = [], [], []
    s, run = unit(np.cross(d[0], ref)), 0.0
    u0 = rng.uniform(0, 0.4)
    for k in range(m):
        s = unit(s - d[k] * (s @ d[k]))
        t = np.cross(d[k], s)
        a = np.arange(n + 1) / n * TAU
        o = np.cos(a)[:, None] * s + np.sin(a)[:, None] * t
        run += np.linalg.norm(pts[k] - pts[k - 1]) if k else 0
        V.append(pts[k] + o * rad[k])
        N.append(o)
        q = np.abs(np.arange(n + 1) / n * 2 - 1)              # there and back, so that it closes
        U.append(np.stack([BARK[0] + (BARK[1] - BARK[0]) * q, np.full(n + 1, run / 1.6 + u0)], 1))
    T = [q for k in range(m - 1) for j in range(n) for q in ((k * (n + 1) + j, k * (n + 1) + j + 1, (k + 1) * (n + 1) + j + 1), (k * (n + 1) + j, (k + 1) * (n + 1) + j + 1, (k + 1) * (n + 1) + j))]
    V, N = np.concatenate(V), np.concatenate(N)
    p.add("pine", V, N, np.concatenate(U), facing(V, T, N), tint)


def needles(p, tree, b, rng, teeth):
    """The needles of one bough: a drooping blade, folded shoots along its rim, a fan at the tip, twigs hanging beneath."""
    W, L = b[WW], b[LL]
    rim = lambda u: W * outline(u) * 1.05 + 0.035
    x0 = rng.uniform(0.0, 0.25)
    uvx = lambda q: NEEDLE[0] + (NEEDLE[1] - NEEDLE[0]) * (x0 + q)
    dark, mid, tip_c = np.array([0.56, 0.58, 0.62]), np.array([0.84, 0.85, 0.86]), np.array([1.0, 1.0, 1.0])
    st = [0.03, 0.48, 0.92]
    V, N, C, U = [], [], [], []
    for u in st:
        w = rim(u)
        for v in (-w, 0.0, w):
            V.append(tree.at(b, u, v, -0.012 if v == 0 else -0.004))
            N.append(tree.up(b, u, v * 0.8))
            C.append(dark if v == 0 else mid * (0.7 + 0.3 * u))
            U.append((uvx(0.30 + v / 1.6), 0.10 + u * L * 0.45))
    T = []
    for k in range(len(st) - 1):
        a = k * 3
        T += [(a, a + 1, a + 4), (a, a + 4, a + 3), (a + 1, a + 2, a + 5), (a + 1, a + 5, a + 4)]
    p.add("pine", V, N, U, facing(V, T, N), np.array(C))
    along = np.array([b[CA], 0, b[SA]])

    def shoot(A, B, tip, n0, d, tone):
        q = rng.uniform(0, 0.45)
        w = min(np.linalg.norm(np.asarray(B) - A) / 0.9, 0.28)
        V = [A, B, tip]
        N = [n0, n0, unit(n0 + d * 0.7)]
        p.add("pine", V, N, [(uvx(q), 0.12), (uvx(q + w), 0.12), (uvx(q + w / 2), 0.12 + np.linalg.norm(np.asarray(tip) - A) * 0.9)], facing(V, [(0, 1, 2)], N), np.array([mid * 0.80, mid * 0.80, tip_c * tone]))
    nt = teeth if L > 0.5 else max(teeth - 2, 2)
    du = 0.82 / nt
    for s in (-1, 1):
        out = np.array([-b[SA] * s, 0, b[CA] * s])
        odd = rng.integers(0, 2)
        for j in range(nt):
            u = 0.12 + (j + 0.5 + rng.uniform(-0.18, 0.18)) * du
            w = rim(u)
            e = tree.at(b, u, s * w)
            fw = unit((tree.at(b, min(u + 0.05, 1), s * w) - e) * [1, 0, 1])
            th = math.radians(np.interp(u, [0.1, 0.95], [66, 30])) + rng.normal() * 0.12
            d = unit(fw * math.cos(th) + out * math.sin(th))
            long_ = (j + odd) % 2 == 0
            ln = (0.135 + 0.115 * min(L, 1.8)) * (rng.uniform(1.0, 1.45) if long_ else rng.uniform(0.75, 1.0))
            slope = -(b[RISE] - 2 * b[DROOP] * u) * math.cos(th) * 0.8 + 2 * b[SIDE] * math.sin(th) * outline(u) * 0.6
            tip = e + d * ln + [0, -ln * (0.20 + 0.55 * max(slope, 0)) - rng.uniform(0, 0.03), 0]
            hw = du * 0.60
            u1, u2 = max(u - hw, 0.02), min(u + hw * 0.8, 0.97)
            shoot(tree.at(b, u1, s * rim(u1) * 0.86, -0.008), tree.at(b, u2, s * rim(u2) * 0.86, -0.008), tip, tree.up(b, u, s * w * 0.8), d, rng.uniform(0.8, 1.0))
    fw = unit(tree.at(b, 1.0, 0) - tree.at(b, 0.93, 0.0))
    sd = np.array([-b[SA], 0, b[CA]])
    w = rim(0.93)
    n0 = tree.up(b, 0.93, 0)
    for q, k in ((-0.62, 0.95), (0.0, 1.25), (0.62, 0.9)) if L > 0.45 else ((0.0, 1.2),):
        d = unit(fw * math.cos(q * 1.05) + sd * math.sin(q * 1.05))
        side = unit(np.cross(n0, d))
        ln = (0.16 + 0.12 * min(L, 1.8)) * k * rng.uniform(0.88, 1.12)
        hw = w * (0.55 if L > 0.45 else 0.9)
        base = tree.at(b, 0.95 - 0.10 * q * q, w * 0.72 * q, -0.006)
        shoot(base - side * hw - d * 0.05, base + side * hw - d * 0.05, base + d * (ln + 0.04) + [0, -(0.20 + 0.10 * abs(q)) * ln, 0], n0, d, rng.uniform(0.9, 1.0))
    if L > 0.4:
        for s in (-1, 1):                                     # twigs hanging in the shade
            out = np.array([-b[SA] * s, 0, b[CA] * s])
            for j in range(2 if L > 1.0 else 1):
                u = 0.30 + 0.5 * (j + rng.uniform(0.2, 0.8)) / 2
                q = tree.at(b, u, s * rim(u) * rng.uniform(0.45, 0.8), -0.02)
                d = unit(out * rng.uniform(0.5, 1.0) + along * rng.uniform(0.3, 0.8) + [0, -rng.uniform(0.75, 1.25), 0])
                ln = (0.20 + 0.15 * min(L, 1.8)) * rng.uniform(0.8, 1.3)
                hw = along * (0.10 + 0.05 * min(L, 1.8))
                shoot(q - hw, q + hw, q + d * ln + [0, -0.03, 0], unit(out + [0, 0.35, 0]), d, 0.45)


def snow_of(tree, target, cell=0.045):
    B = tree.B
    r = np.stack([B[:, BX] + B[:, CA] * B[:, LL], B[:, BZ] + B[:, SA] * B[:, LL]], 1)
    m = 0.45
    lo = np.array([min(r[:, 0].min(), 0) - m, B[:, HH].min() - 1.9, min(r[:, 1].min(), 0) - m])
    hi = np.array([max(r[:, 0].max(), 0) + m, tree.H + 0.12, max(r[:, 1].max(), 0) + m])
    n = np.ceil((hi - lo) / cell).astype(int) + 1
    G = np.stack(np.meshgrid(*[lo[k] + cell * np.arange(n[k]) for k in range(3)], indexing="ij"), -1).reshape(-1, 3)
    D = tree.field(G).reshape(n).astype(np.float32)
    P, Q = fast.surface_nets(D)
    P = P * cell + lo
    T = np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]).astype(int)

    def grad(P, e):
        return unit(np.stack([tree.field(P + d) - tree.field(P - d) for d in np.eye(3) * e], 1))
    for _ in range(2):
        P = P - grad(P, 0.01) * np.clip(tree.field(P), -0.02, 0.02)[:, None] * 0.8
    f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    c = P[T].mean(1)
    T = T[~((unit(f)[:, 1] < -0.45) & (lowest(np.ascontiguousarray(c), B) < 0.012))]      # what lies on the needles
    u = np.unique(T)
    k = np.full(len(P), -1)
    k[u] = np.arange(len(u))
    P, T = P[u], k[T]
    V, T = fast.simplify(P, T, target, weight=1 + 8 * sstep(tree.H - 1.5, tree.H - 0.8, P[:, 1]), border=6.0, reg=2e-6)
    N = unit(grad(V, 0.045) + [0, 0.12, 0])
    return V, N, facing(V, T, N)


def pine(tree, snow, teeth=3):
    p, rng = Pile(), np.random.default_rng(tree.seed + 9)
    r0, r1, flare = tree.trunk
    top = tree.H - 0.55
    ys = [-0.10, 0.12, 0.5, 1.6, 3.2, 5.2, top]
    pts = [(tree.axis(max(y, 0))[0], y, tree.axis(max(y, 0))[1]) for y in ys]
    rad = [(r0 + (r1 - r0) * (max(y, 0) / top) ** 0.85) * (1 + flare * math.exp(-max(y, 0) / 0.16)) for y in ys]
    limb(p, pts, rad, 7, 1.0, rng)
    for P, r in tree.sticks:
        limb(p, P, [r, r * 0.65, r * 0.25], 4, 0.9, rng)
    for h, share in tree.core:                                # a dark heart, so that no light comes through the middle
        x, z = tree.axis(h)
        near = np.abs(tree.B[:, HH] - h) < 0.6
        rr = share * float(np.median(tree.B[near, LL])) if near.any() else 0.3
        a = np.arange(6) / 6 * TAU + h * 3
        rj = rr * rng.uniform(0.8, 1.2, 6)
        V = np.vstack([[x, h + 0.22, z], np.stack([x + np.cos(a) * rj, h - 0.35 * rr - rng.uniform(0.05, 0.2, 6), z + np.sin(a) * rj], 1)])
        N = np.vstack([[0, 1, 0], np.stack([np.cos(a), np.full(6, 0.5), np.sin(a)], 1)])
        U = np.stack([NEEDLE[0] + 0.3 + 0.28 * np.concatenate([[0], np.cos(a)]), 0.3 + 0.28 * np.concatenate([[0], np.sin(a)])], 1)
        p.add("pine", V, N, U, facing(V, [(0, 1 + (j + 1) % 6, 1 + j) for j in range(6)], N), np.array([0.30, 0.31, 0.35]))
    for i, b in enumerate(tree.B):
        needles(p, tree, b, np.random.default_rng(tree.seed * 31 + i), teeth)
    x, z = tree.axis(tree.H - 0.3)
    for j in range(7):                                        # the crown: a last tuft of upright shoots
        a = j * 2.4
        d = np.array([math.cos(a), 0, math.sin(a)])
        e = np.array([x, tree.H - 0.46 + 0.05 * j, z])
        q = np.cross(d, [0, 1.0, 0]) * 0.045
        tip = e + d * (0.21 - 0.016 * j) + [0, 0.02 + 0.045 * j, 0]
        V = np.array([e + q, e - q, tip])
        N = np.tile(unit(d + [0, 0.8, 0]), (3, 1))
        p.add("pine", V, N, [(0.1, 0.1), (0.2, 0.1), (0.15, 0.3)], facing(V, [(0, 1, 2)], N), 0.95)
    V, N, T = snow_of(tree, snow)
    p.add("snow", V, N, snow_uv(V, N, 0.6), T)
    # soft shade
    P, S = p.solid()
    bvh = fast.Bvh(P, S)
    for m in list(p.d):
        V, N, U, C, T = p.get(m)
        if m == "snow":
            o = np.clip(0.34 + 0.74 * fast.occlusion(V, N, bvh, 1.1, 96, 0.03), 0, 1)
            C = C * (np.array([0.62, 0.72, 0.94]) * (1 - o)[:, None] + o[:, None])
        else:
            o = np.clip((fast.occlusion(V, N, bvh, 1.5, 96, 0.02, both=True) - 0.22) / 0.50, 0, 1) ** 0.8 * 0.52 + 0.48
            C = C * o[:, None]
        p.put(m, V, N, U, np.clip(C, 0, 1), T)
    return p


# ------------------------------------------------------------------------------------------- boulders

ROCKS = {  # beds: (thickness, reach, sideways shift x, z). A bed that reaches less than the one below makes a ledge.
    "Rock_1": dict(seed=21, tilt=(0.16, -0.10), sides=7, beds=[(0.30, 0.50, 0, 0), (0.16, 0.40, 0.05, 0.02), (0.24, 0.45, 0.07, 0.05), (0.20, 0.27, 0.13, 0.09)], big=3, cracks=[(0.9, 0.06, 0.026, 0.10)], size=(2.7, 1.85, 2.3)),
    "Rock_2": dict(seed=58, tilt=(-0.36, 0.14), sides=6, beds=[(0.30, 0.45, -0.06, 0), (0.10, 0.415, -0.07, 0.03), (0.32, 0.455, 0.02, 0.0), (0.22, 0.36, 0.10, -0.03)], big=4, cracks=[(2.2, 0.10, 0.026, 0.09)], size=(1.8, 1.55, 1.6)),
}


def rock_field(spec):
    rng = np.random.default_rng(spec["seed"])
    d = unit(np.array([spec["tilt"][0], 1.0, spec["tilt"][1]]))
    m = spec["sides"]
    az = (np.arange(m) + rng.uniform(-0.25, 0.25, m)) / m * TAU + rng.uniform(0, TAU)
    face, lean = rng.uniform(0.88, 1.10, m), rng.uniform(-0.10, 0.22, m)
    LY, PL, s0 = [], [], -0.50
    for i, (th, reach, sx, sz) in enumerate(spec["beds"]):
        c = np.array([sx, 0, sz])
        for j in range(m):
            a = az[j] + rng.normal() * 0.09
            n = unit(np.array([math.cos(a), lean[j] + rng.normal() * 0.05, math.sin(a)]))
            PL.append((*n, reach * face[j] * rng.uniform(0.94, 1.06) + n @ c, i))
        top = s0 + th
        for j in rng.choice(m, 3, replace=False):             # chipped rim
            a = az[j] + rng.uniform(-0.35, 0.35)
            n = unit(np.array([math.cos(a), rng.uniform(0.75, 1.5), math.sin(a)]))
            r = np.array([math.cos(a) * reach * face[j], 0, math.sin(a) * reach * face[j]]) + c
            r = r + d * (top - r @ d)
            PL.append((*n, n @ r - rng.uniform(0.025, 0.065), i))
        LY.append((s0 - (0.0 if i == 0 else 0.04), top))
        s0 = top
    BIG = []
    for i in range(spec["big"]):
        a = i * TAU / spec["big"] + rng.uniform(-0.5, 0.5) + spec["seed"]
        BIG.append((*unit(np.array([math.cos(a), rng.uniform(0.25, 0.8), math.sin(a)])), rng.uniform(0.41, 0.46)))
    BIG.append((0, -1.0, 0, 0.46))
    CR = [(*unit(np.array([math.cos(a), 0.25, math.sin(a)])), off, w, dep) for a, off, w, dep in spec["cracks"]]
    A = [np.array(q, float) for q in (LY, PL, BIG, CR)]
    return lambda P: rockfield(np.ascontiguousarray(np.asarray(P, float).reshape(-1, 3)), *A, d, 0.014, 0.012, 0.014, 0.0032)


def hard(V, T, deg=28):
    """Splits points along edges sharper than deg and returns normals: broken stone keeps its edges."""
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    fn = unit(f)
    at = [[] for _ in V]
    for t, q in enumerate(T):
        for k in range(3):
            at[q[k]].append((t, k))
    VV, NN, TT = [], [], T.copy()
    lim = math.cos(math.radians(deg))
    for v, l in enumerate(at):
        left = list(l)
        while left:
            grp, rest = [left[0]], left[1:]
            ch = True
            while ch:
                ch = False
                for q in list(rest):
                    if any(fn[q[0]] @ fn[g[0]] > lim for g in grp):
                        grp.append(q)
                        rest.remove(q)
                        ch = True
            n = unit(sum(f[t] for t, _ in grp))
            for t, k in grp:
                TT[t, k] = len(VV)
            VV.append(V[v])
            NN.append(n)
            left = rest
    return np.array(VV), np.array(NN), TT


def biggest(P, T):
    lab = np.arange(len(P))
    while True:
        m = np.minimum(np.minimum(lab[T[:, 0]], lab[T[:, 1]]), lab[T[:, 2]])
        new = lab.copy()
        for k in range(3):
            np.minimum.at(new, T[:, k], m)
        new = new[new]
        if (new == lab).all():
            break
        lab = new
    v, c = np.unique(lab[T[:, 0]], return_counts=True)
    T = T[lab[T[:, 0]] == v[c.argmax()]]
    u = np.unique(T)
    k = np.full(len(P), -1)
    k[u] = np.arange(len(u))
    return P[u], k[T]


def bedded(V, N, T, d, scale=0.45):
    """The stone's picture, laid on every triangle from the side it faces, with its bands along the beds of the rock."""
    f = unit(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]))
    k = np.where(np.abs(f @ d) > 0.72, 0, np.where(np.abs(f[:, 0]) > np.abs(f[:, 2]), 1, 2))
    u, inv = np.unique(T * 3 + k[:, None], return_inverse=True)
    P, q = V[u // 3], (u % 3)[:, None]
    h = P @ d
    U = np.where(q == 0, P[:, [0, 2]], np.where(q == 1, np.stack([P[:, 2], h], 1), np.stack([P[:, 0], h], 1))) * scale
    return P, N[u // 3], U, inv.reshape(-1, 3)


SKIRT = 0.40                                                  # so far down the drift goes on, for rocks that lie on a slope


def rock(name, tris=1500, snow=700):
    from scipy import ndimage as ndi
    spec = ROCKS[name]
    f = rock_field(spec)
    c = 0.0165
    lo, hi = np.array([-1.12, -0.72, -1.12]), np.array([1.12, 0.92, 1.12])
    n = np.ceil((hi - lo) / c).astype(int)
    G = np.stack(np.meshgrid(*[lo[k] + c * np.arange(n[k]) for k in range(3)], indexing="ij"), -1).reshape(-1, 3)
    D = f(G).reshape(n).astype(np.float32)

    def mesh(D):
        P, Q = fast.surface_nets(np.ascontiguousarray(D, np.float32))
        return biggest(P * c + lo, np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]).astype(int))
    p = Pile()
    size = np.array(spec["size"])
    P, T = mesh(D)
    span = P.max(0) - P.min(0)
    k = size / span
    base = P[:, 1].min() + 0.29                               # sits this deep in the snow
    mid = np.array([(P[:, 0].max() + P[:, 0].min()) / 2, base, (P[:, 2].max() + P[:, 2].min()) / 2])
    # the cap: the stone itself pushed up by a hand's breadth and softened, so that it lies on every ledge
    s = int(round(0.165 / c))
    E = np.full_like(D, 0.3)
    E[:, s:] = D[:, :-s]
    E = ndi.gaussian_filter(np.minimum(E, 0.2), 4.6) + 0.036
    G2 = G.reshape(*n, 3)
    foot = np.sqrt((G2[..., 0] / (span[0] * 0.60)) ** 2 + (G2[..., 2] / (span[2] * 0.62)) ** 2)          # drift round the foot
    wave = 0.05 * np.sin(np.arctan2(G2[..., 2], G2[..., 0]) * 3 + spec["seed"])
    E2 = (G2[..., 1] - (base + 0.075 + wave - 0.30 * np.clip(foot - 0.62, 0, 9) ** 1.4)) * 0.8
    E = -np.log(np.exp(-E / 0.022) + np.exp(-E2 / 0.022)) * 0.022
    # a corner of stone that would only just peep out of the drift is covered
    lab, m = ndi.label((D < 0) & (E > 0) & (G2[..., 1] > base - 0.03))
    if m > 1:
        big = ndi.sum_labels(np.ones_like(D), lab, np.arange(1, m + 1))
        for i in np.where(big < 0.12 * big.max())[0] + 1:
            w = ndi.binary_dilation(lab == i, iterations=6)
            E[w] = np.minimum(E[w], D[w] - 0.045)
    E = ndi.gaussian_filter(E, 1.6)
    # stone that the snow hides is left out
    A, B = fast.simplify(P, T, tris, reg=3e-7, flip=0.1)
    deep = ndi.map_coordinates(E, ((A - lo) / c).T, order=1, mode="nearest") < -0.03
    A = (A - mid) * k
    B = B[~deep[B].all(1) & (A[B][:, :, 1].max(1) > -SKIRT)]
    A, N, B = hard(A, B, 34)
    A, N, U, B = bedded(A, N, B, unit(np.array([spec["tilt"][0], 1.0, spec["tilt"][1]])))
    p.add("rock", A, N, U, facing(A, B, N))
    P, T = mesh(E)
    hid = ndi.map_coordinates(D, ((P - lo) / c).T, order=1, mode="nearest") < -0.020
    w = (P - mid) * k
    T = T[~(hid[T].all(1) | (w[T][:, :, 1].max(1) < -SKIRT))]
    u = np.unique(T)
    m = np.full(len(P), -1)
    m[u] = np.arange(len(u))
    V, F = fast.simplify(P[u], m[T], snow, border=5.0, reg=1e-6)
    V = (V - mid) * k
    from court_lib import smooth_normals
    N = smooth_normals(V, F)
    p.add("snow", V, N, snow_uv(V, N), facing(V, F, N))
    from court_kit import shade
    return shade(p, 0.7, deep=0.42)


# ------------------------------------------------------------------------------------------- pictures

def hexc(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def pine_picture(n=512):
    """Needles on the left: strands running up the picture, light tips over dark gaps. Bark on the right."""
    SS = 2
    m = n * SS
    rng = np.random.default_rng(6)
    y, x = np.mgrid[0:m, 0:m].astype(np.float32) / m
    H = np.zeros((m, m), np.float32)
    C = np.ones((m, m, 3), np.float32) * hexc("#263f3a")
    # rows of short shoots, from the back to the front, wrapping over the edges
    order = np.argsort(rng.random(2300))
    for i, q in enumerate(order):
        cx, cy = rng.random(), rng.random()
        if cx > 0.74:
            continue
        a = rng.normal() * 0.42
        ln, w = rng.uniform(0.045, 0.085), rng.uniform(0.0022, 0.0036)
        depth = i / 2300
        tone = hexc("#33544b") + (hexc("#6c9080") - hexc("#33544b")) * (0.15 + 0.85 * depth * rng.uniform(0.4, 1))
        if rng.random() < 0.16:
            tone = hexc("#b4c8c6")                            # rime
        R = int(ln * m) + 3
        px, py = int(cx * m), int(cy * m)
        jj, ii = np.meshgrid(np.arange(py - R, py + R), np.arange(px - R, px + R), indexing="ij")
        u, v = (ii - px) / m, -(jj - py) / m
        al, ac = u * math.sin(a) + v * math.cos(a), u * math.cos(a) - v * math.sin(a)
        t = np.clip(al / ln, 0, 1)
        k = np.clip((w * (1 - 0.7 * t) - np.abs(ac)) * m / 1.2, 0, 1) * (al > 0) * (al < ln)
        J, I = jj % m, ii % m
        ok = ii < 0.735 * m
        J, I, k, t = J[ok], I[ok], k[ok], t[ok]
        c = tone * (0.72 + 0.42 * t)[:, None]
        C[J, I] = C[J, I] + (c - C[J, I]) * k[:, None]
        H[J, I] = np.maximum(H[J, I], k * (0.4 + 0.6 * depth))
    # bark: long plates with dark furrows
    bx = x > 0.735
    f = lambda s, a, b, o: fast.vnoise(np.stack([(x[bx] * a).astype(float), np.abs((y[bx] * 2) % 2 - 1).astype(float) * b, np.full(bx.sum(), o)], 1), s)
    r = np.abs(f(3, 60, 7, 0.0) + 0.5 * f(4, 120, 16, 1.0))
    fur = np.clip(1 - r / 0.26, 0, 1)
    c = hexc("#6b5b4e") * (1 + 0.16 * f(5, 40, 10, 2.0) + 0.08 * f(6, 200, 60, 3.0))[:, None]
    c = c + (hexc("#2c2523") - c) * (0.85 * fur)[:, None]
    C[bx] = c
    H[bx] = (1 - fur) * 1.4
    gx, gy = (np.roll(H, -1, 1) - np.roll(H, 1, 1)), (np.roll(H, -1, 0) - np.roll(H, 1, 0))
    N = np.stack([-gx * 0.9, gy * 0.9, np.ones_like(H)], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    dn = lambda q: q.reshape(n, SS, n, SS, 3).mean((1, 3))
    return np.clip(dn(C), 0, 1), dn(N) * 0.5 + 0.5


def rock_picture(n=512):
    """Grey gneiss in soft bands, lichen, a little frost. Repeats."""
    y, x = np.mgrid[0:n, 0:n].astype(float) / n

    def f(s, a, b):
        out = np.zeros(n * n)
        for i, w in ((1, 1.0), (2, 0.5), (4, 0.25)):
            out += w * fast.vnoise(torus(x, y, a * i, b * i), s + i)
        return out.reshape(n, n)
    b1, b2, b3 = f(3, 3, 9), f(13, 7, 7), f(23, 26, 26)
    t = 0.5 + 0.30 * b1 + 0.14 * b2
    c = hexc("#5c6068") + (hexc("#8d8c8b") - hexc("#5c6068")) * np.clip(t, 0, 1)[..., None]
    c = c * (1 + 0.10 * b3)[..., None]
    k = np.clip((f(33, 5, 5) - 0.42) * 3.2, 0, 1) * np.clip(0.6 + b3, 0, 1)
    c = c + (hexc("#8f937c") - c) * (0.45 * k)[..., None]
    H = 1.6 * b1 + 0.9 * b2 + 0.5 * b3
    gx, gy = (np.roll(H, -1, 1) - np.roll(H, 1, 1)), (np.roll(H, -1, 0) - np.roll(H, 1, 0))
    N = np.stack([-gx * 2.2, gy * 2.2, np.ones_like(H)], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    return np.clip(c, 0, 1).astype(np.float32), N * 0.5 + 0.5


def torus(x, y, a, b):
    """Points on a surface that closes both ways, so that the picture repeats."""
    A, B = x * TAU, y * TAU
    ra, rb = a / TAU, b / TAU
    return np.stack([ra * np.cos(A), ra * np.sin(A) + rb * np.cos(B) * 0.9 + 40, rb * np.sin(B)], -1).reshape(-1, 3)
