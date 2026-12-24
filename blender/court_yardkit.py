"""Light joinery for the farmyard: boards with few triangles, log walls, plank walls, field stones, deep snow on roofs, icicles.
Same rules as court_kit.py, whose functions take their pictures from the yard's sheet once this file is loaded."""
import court_kit as K
from court_kit import *
from court_lib import Vol, noise
import court_yardpaint as Y

K.SHEET, K.PLANK, K.BEAM = float(Y.SIDE), 104, 120
K.STRIPS = dict(Y.STRIPS)
K.STRIPS.update({"plank3": Y.STRIPS["plank0"], "plank4": Y.STRIPS["plank1"], "plank5": Y.STRIPS["plank2"], "beam1": Y.STRIPS["beam0"], "beam2": Y.STRIPS["plank2"],
                 "beam3": Y.STRIPS["beam0"], "beam4": Y.STRIPS["beam0"], "pole": Y.STRIPS["plank1"]})
K.PATCH = dict(Y.PATCH)
for _n in ("stone", "dark", "iron"):                          # patches that a board may take as well: only a short piece of them
    K.STRIPS[_n + "_"] = K.PATCH[_n]
TAR = ("tar0", "tar1")


def arr(*a):
    return np.array(a, float)


_strip = K.strip_uv


def strip_uv(name, u, v):
    """As in court_kit, but `stone_`, `dark_` and `iron_` are patches: there and back again instead of on and on."""
    if not name.endswith("_"):
        return _strip(name, u, v)
    w = np.abs((np.asarray(u, float) * 1.6 + 1) % 2 - 1)
    return patch_uv(name[:-1], np.clip(v, 0, 1), w)


def tone(t):
    return np.ones(3) * t if np.ndim(t) == 0 else np.asarray(t, float)


def slat(J, a, b, w, h, up=(0, 1, 0), strip=None, tint=1.0, bev=None, ends=(1, 1), back=False, seg=99.0, warp=0.003, wear=0.05, share=None, off=None, shift=0.0):
    """A board seen from three sides: a rounded front towards `up`, two edges, ends. w across, h deep. back closes the hidden side."""
    rng = J.rng
    a, t, u, sd, L = frame(a, b, up)
    n = max(int(math.ceil(L / seg)), 1) + 1
    s = np.linspace(0, L, n)
    bev = min(0.012, 0.22 * min(w, h)) if bev is None else bev
    f = s / max(L, 0.6)
    p1, p2 = rng.uniform(0, 6.28, 2)
    k = warp * min(L / 1.5, 1.6) if n > 2 else 0.0
    c = a + np.outer(s, t) + np.outer(k * np.sin(f * 4.1 + p1), sd) + np.outer(k * 0.8 * np.sin(f * 3.3 + p2) + shift, u)
    W = w / 2 * (1 + 0.012 * np.sin(f * 5 + p2) * (n > 2))
    H = h / 2
    strip = strip or "plank%d" % rng.integers(3)
    sw = 0.25 if strip.endswith("_") else Y.STRIPS[strip][1] / 512
    share = min(w / sw, 1.0) if share is None else share
    v0 = rng.uniform(0, 1 - share)
    flip = rng.random() < 0.5
    off = rng.uniform(0, 2) if off is None else off
    base = tone(tint) * rng.uniform(1 - wear, 1 + wear)
    #        across, up, normal, place across the strip
    side = min(h / sw, 0.45)
    q = [(-1, -H, (-1, 0), v0 + side), (-1, H - bev, (-1, 0), v0), (-1, H, (-0.28, 1), v0 + 0.02), (1, H, (0.28, 1), v0 + share - 0.02), (1, H - bev, (1, 0), v0 + share), (1, -H, (1, 0), v0 + share - side)]
    V, N, U = [], [], []
    for x, y, m, v in q:
        d = W * x - (bev * x if y == H else 0)
        V.append(c + d[:, None] * sd + y * u)
        N.append(np.tile(unit(sd * m[0] + u * m[1]), (n, 1)))
        v = np.clip(v, 0, 1)
        U.append(strip_uv(strip, s + off, np.full(n, 1 - v if flip else v)))
    i = np.arange(n - 1)
    T = np.concatenate([np.concatenate([np.stack([m * n + i, m * n + i + 1, m * n + n + i + 1], 1), np.stack([m * n + i, m * n + n + i + 1, m * n + n + i], 1)]) for m in range(5)])
    P, N, U = np.concatenate(V), np.concatenate(N), np.concatenate(U)
    J.p.add(J.mat, P, N, U, facing(P, T, N), base)
    if back:
        P = np.concatenate([V[0], V[5]])
        N = np.tile(-u, (2 * n, 1))
        T = np.concatenate([np.stack([i, i + 1, n + i + 1], 1), np.stack([i, n + i + 1, n + i], 1)])
        J.p.add(J.mat, P, N, np.concatenate([U[2 * n:3 * n], U[3 * n:4 * n]]), facing(P, T, N), base * 0.9)
    for e, d, on in ((0, -t, ends[0]), (n - 1, t, ends[1])):
        if on:
            P = np.array([v[e] for v in V])
            r = P - c[e]
            z = max(w, h)
            uv = patch_uv("end%d" % rng.integers(6), 0.5 + (r @ sd) / z * 0.94, 0.5 + (r @ u) / z * 0.94)
            N = np.tile(unit(d + u * 0.15), (6, 1))
            J.p.add(J.mat, P, N, uv, facing(P, [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)], N), base * 0.92)
    return J


def flat(J, q, strip=None, tint=1.0, n=1, look=None):
    """Four corners a b c d (a to b is the way of the grain) as n boards side by side: undersides, floors, soffits. look: the side it is seen from."""
    a, b, c, d = np.asarray(q, float)
    N = unit(np.cross(b - a, d - a))
    if look is not None and N @ np.asarray(look, float) < 0:
        a, b, c, d = b, a, d, c
        N = -N
    for i in range(n):
        s = strip or "plank%d" % J.rng.integers(3)
        A, B, C, D = a + (d - a) * i / n, b + (c - b) * i / n, b + (c - b) * (i + 1) / n, a + (d - a) * (i + 1) / n
        L, o = np.linalg.norm(B - A), J.rng.uniform(0, 2)
        P = np.array([A, B, C, D])
        J.p.add(J.mat, P, np.tile(N, (4, 1)), strip_uv(s, np.array([o, o + L, o + L, o]), arr(0.02, 0.02, 0.98, 0.98)), np.array([[0, 1, 2], [0, 2, 3]]), tone(tint) * J.rng.uniform(0.93, 1.05))
    return J


def logs(J, a, b, out, y0, n, pitch, seg=4, prof=5, tint=1.0, bend=0.012, r=None):
    """A wall of logs from a to b (x, z), one above the other; `out` is the way it looks. Each log is round towards us and sits in the next."""
    a, b, o = arr(a[0], 0, a[1]), arr(b[0], 0, b[1]), arr(out[0], 0, out[1])
    r = r or pitch * 0.555
    A = np.linspace(-1, 1, prof) * math.asin(min(pitch * 0.502 / r, 1))
    L = np.linalg.norm(b - a)
    t = (b - a) / L
    s = np.linspace(0, L, seg + 1)
    for k in range(n):
        y = y0 + pitch * (k + 0.5)
        ph = J.rng.uniform(0, 6.28, 3)
        dep = bend * np.sin(s * 0.9 + ph[0])
        name, o0 = TAR[J.rng.integers(2)], J.rng.uniform(0, 2)
        V, N, U = [], [], []
        flip = J.rng.random() < 0.5
        for j, w in enumerate(A):
            V.append(a + np.outer(s, t) + np.outer(r * math.cos(w) - r * math.cos(A[0]) + dep * math.cos(w * 1.3), o) + arr(0, y + r * math.sin(w), 0))
            N.append(np.tile(o * math.cos(w) + arr(0, math.sin(w), 0), (seg + 1, 1)))
            v = j / (prof - 1)
            U.append(strip_uv(name, s + o0, np.full(seg + 1, 1 - v if flip else v)))
        m, i = seg + 1, np.arange(seg)
        T = np.concatenate([np.concatenate([np.stack([q * m + i, q * m + i + 1, q * m + m + i + 1], 1), np.stack([q * m + i, q * m + m + i + 1, q * m + m + i], 1)]) for q in range(prof - 1)])
        V, N, U = np.concatenate(V), np.concatenate(N), np.concatenate(U)
        J.p.add(J.mat, V, N, U, facing(V, T, N), tone(tint) * J.rng.uniform(0.84, 1.06))
    return J


def stub(J, a, b, r, n=7, tint=1.0, strip=None, cap=True, r1=None, turn=None):
    """The end of a log that sticks out: a short round piece with its end grain."""
    a, t, u, sd, L = frame(a, b, (0, 1, 0) if abs(b[1] - a[1]) < 0.7 * np.linalg.norm(np.subtract(b, a)) else (0, 0, 1))
    w = np.arange(n + 1) / n * math.tau + (J.rng.uniform(0, 1) if turn is None else turn)
    o = np.cos(w)[:, None] * sd + np.sin(w)[:, None] * u
    f = 1 + 0.05 * np.sin(2 * w + J.rng.uniform(0, 6))
    f[-1] = f[0]
    r1 = r if r1 is None else r1
    strip = strip or TAR[J.rng.integers(2)]
    v = np.abs(np.arange(n + 1) / n * 2 - 1) * 0.84 + 0.08
    o0 = J.rng.uniform(0, 2)
    P = np.vstack([a + o * (r * f)[:, None], a + t * L + o * (r1 * f)[:, None]])
    N = np.vstack([o, o])
    U = np.vstack([strip_uv(strip, np.full(n + 1, o0), v), strip_uv(strip, np.full(n + 1, o0 + L), v)])
    i, base = np.arange(n), tone(tint) * J.rng.uniform(0.9, 1.05)
    J.p.add(J.mat, P, N, U, facing(P, np.vstack([np.stack([i, i + 1, n + 2 + i], 1), np.stack([i, n + 2 + i, n + 1 + i], 1)]), N), base)
    if cap:
        R = P[n + 1:2 * n + 1]
        uv = patch_uv("end%d" % J.rng.integers(6, 8), 0.5 + 0.46 * np.cos(w[:n]), 0.5 + 0.46 * np.sin(w[:n]))
        N = np.tile(t, (n, 1))
        J.p.add(J.mat, R, N, uv, facing(R, [(0, j, j + 1) for j in range(1, n - 1)], N), base * 1.0)
    return J


def pole(J, pts, rad, n=7, strip="plank1", tint=1.0, caps=(0, 1), knobs=0.05):
    """A trunk or branch through pts. The grain is mirrored round it, so that there is no seam."""
    P, R = np.asarray(pts, float), np.asarray(rad, float)
    m = len(P)
    d = unit(np.gradient(P, axis=0))
    sv = unit(np.cross(d[0], arr(0, 0, 1) if abs(d[0][2]) < 0.8 else arr(1, 0, 0)))
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]) + J.rng.uniform(0, 2)
    v = np.abs(np.arange(n + 1) / n * 2 - 1) * 0.86 + 0.07
    V, N, U = [], [], []
    ph = J.rng.uniform(0, 6.28, 3)
    w = np.arange(n + 1) / n * math.tau
    for k in range(m):
        sv = unit(sv - d[k] * (sv @ d[k]))
        o = np.cos(w)[:, None] * sv + np.sin(w)[:, None] * np.cross(d[k], sv)
        f = 1 + knobs * (np.sin(2 * w + ph[0] + k * 0.9) + 0.7 * np.sin(3 * w + ph[1] - 1.3 * k))
        V.append(P[k] + o * (R[k] * f)[:, None])
        N.append(o)
        U.append(strip_uv(strip, np.full(n + 1, run[k]), v))
    i, q = np.meshgrid(np.arange(n), np.arange(m - 1))
    a = (q * (n + 1) + i).ravel()
    T = np.vstack([np.stack([a, a + 1, a + n + 2], 1), np.stack([a, a + n + 2, a + n + 1], 1)])
    base = tone(tint) * J.rng.uniform(0.95, 1.04)
    A, B, C = np.concatenate(V), np.concatenate(N), np.concatenate(U)
    J.p.add(J.mat, A, B, C, facing(A, T, B), base)
    for k, on, s in ((0, caps[0], -1), (m - 1, caps[1], 1)):
        if on:
            Q = np.vstack([V[k][:n], P[k] + d[k] * s * R[k] * 0.12])
            uv = patch_uv("end%d" % J.rng.integers(6, 8), 0.5 + 0.46 * np.append(np.cos(w[:n]), 0), 0.5 + 0.46 * np.append(np.sin(w[:n]), 0))
            M = np.tile(d[k] * s, (n + 1, 1))
            J.p.add(J.mat, Q, M, uv, facing(Q, [(n, j, (j + 1) % n) for j in range(n)], M), base)
    return J


def planks(J, a, b, out, y0, top, w=0.20, strips=("plank0", "plank1", "plank2"), tint=1.0, gap=0.006, deep=0.018, foot=None):
    """Upright boards from a to b (x, z), closed in between. top: height as a number or a function of the way along."""
    a, b, o = arr(a[0], 0, a[1]), arr(b[0], 0, b[1]), arr(out[0], 0, out[1])
    L = np.linalg.norm(b - a)
    t = (b - a) / L
    n = max(int(round(L / w)), 1)
    c = np.cumsum(np.concatenate([[0], J.rng.uniform(0.80, 1.22, n)]))
    c = c / c[-1] * L
    h = top if callable(top) else lambda s: top
    y0 = y0 if callable(y0) else (lambda q: (lambda s: q))(y0)
    for k in range(n):
        s0, s1, z = c[k], c[k + 1], J.rng.uniform(-0.006, 0.006)
        name, o0, flip = strips[J.rng.integers(len(strips))], J.rng.uniform(0, 2), J.rng.random() < 0.5
        base = tone(tint) * J.rng.uniform(0.86, 1.05)
        q = [(s0, -deep, -0.9), (s0 + gap, z, -0.30), (s1 - gap, z, 0.30), (s1, -deep, 0.9)]
        V, N, U = [], [], []
        for (s, e, m), v in zip(q, (0.0, 0.05, 0.95, 1.0)):
            for y in (y0(s), h(s)):
                V.append(a + t * s + o * e + arr(0, y, 0))
                N.append(unit(o + t * m))
                U.append(strip_uv(name, np.array([o0 + y]), np.array([1 - v if flip else v]))[0])
        T = [q_ for j in (0, 2, 4) for q_ in ((j, j + 2, j + 3), (j, j + 3, j + 1))]
        V, N = np.array(V), np.array(N)
        J.p.add(J.mat, V, N, np.array(U), facing(V, T, N), base)
    return J


def field_stone(J, c, h, out, tint=1.0, r=0.30):
    """A stone built into a wall: centre of its face, half width and height, how far it comes out."""
    c, o = np.asarray(c, float), unit(np.asarray(out[0], float))
    s = unit(np.cross((0, 1, 0), o))
    u = np.cross(o, s)
    rng = J.rng
    w, hh, d = h[0], h[1], out[1]
    j = lambda q: rng.uniform(1 - q, 1 + q)
    A = [c + s * (w * sx) + u * (hh * sy) - o * d for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    B = [c + s * (w * sx * (1 - r) * j(0.08)) + u * (hh * sy * (1 - r) * j(0.08)) + o * rng.uniform(-0.006, 0.010) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    P = np.array(A + B)
    N = np.array([unit((p - c) * 0.9 + o * w * 0.4) for p in A] + [unit((p - c) * 0.38 + o * w) for p in B])
    ox, oy, sc = rng.uniform(0.2, 0.8), rng.uniform(0.2, 0.8), rng.uniform(0.7, 1.0)
    uv = patch_uv("stone", np.clip(ox + (P - c) @ s * sc / 0.40, 0, 1), np.clip(oy + (P - c) @ u * sc / 0.60, 0, 1))
    T = [(4, 5, 6), (4, 6, 7)] + [q for i in range(4) for q in ((i, (i + 1) % 4, 4 + (i + 1) % 4), (i, 4 + (i + 1) % 4, 4 + i))]
    J.p.add(J.mat, P, N, uv, facing(P, T, N), tone(tint) * rng.uniform(0.78, 1.05))
    return J


def glass(J, q, patch="win0", box=(0, 0, 1, 1)):
    """Lit panes: corners from lower left round to upper left."""
    q = np.asarray(q, float)
    n = unit(np.cross(q[1] - q[0], q[3] - q[0]))
    x0, y0, x1, y1 = box
    J.p.add("glow", q, np.tile(n, (4, 1)), patch_uv(patch, arr(x0, x1, x1, x0), arr(y1, y1, y0, y0)), np.array([[0, 1, 2], [0, 2, 3]]))
    return J


# ------------------------------------------------------------------------------------------ snow

def slab(e, along, d, half, D, thick, over, lip=0.12, seed=0, r=0.24):
    """Deep snow on one side of a roof, as a function of a point grid. e: middle of the eave on top of the boards, d: up the slope."""
    e, a, d = np.asarray(e, float), np.asarray(along, float), unit(np.asarray(d, float))
    n = np.cross(a, d)
    n = n if n[1] > 0 else -n

    def f(P):
        x, y, z = P
        X, Y_, Z = x - e[0], y - e[1], z - e[2]
        s = X * a[0] + Y_ * a[1] + Z * a[2]
        v = X * d[0] + Y_ * d[1] + Z * d[2]
        h = X * n[0] + Y_ * n[1] + Z * n[2]
        h = h + lip * sstep(0.55, -over, v) ** 2              # it creeps over the edge and bends down
        W = np.stack(np.broadcast_arrays(x + 0.0, 0 * x + seed, z + 0.0), -1)[:, :1, :]
        k = 1 + 0.17 * noise(W * 0.55, seed) + 0.09 * noise(W * 1.5, seed + 3) + 0.03 * noise(W * 4.2, seed + 5)
        t = thick * k * (0.90 + 0.16 * sstep(0.55 * D, 0.1, v))
        wob = 0.05 * noise(W * 1.3, seed + 9) + 0.025 * noise(W * 3.4, seed + 11)
        q0 = np.abs(s) - (half + wob) + r
        q1 = np.abs(v - (D - over) / 2) - ((D + over) / 2 + wob) + r
        q2 = np.abs(h - t / 2 + 0.02) - (t / 2 + 0.02) + np.minimum(r, t * 0.49)
        m = np.maximum(np.maximum(q0, q1), q2)
        return np.sqrt(np.maximum(q0, 0) ** 2 + np.maximum(q1, 0) ** 2 + np.maximum(q2, 0) ** 2) + np.minimum(m, 0) - r
    return f


def roll(a, b, r):
    """Snow that bridges a ridge."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ax = b - a
    L2 = float(ax @ ax)

    def f(P):
        x, y, z = P
        t = np.clip(((x - a[0]) * ax[0] + (y - a[1]) * ax[1] + (z - a[2]) * ax[2]) / L2, 0, 1)
        return np.sqrt((x - a[0] - t * ax[0]) ** 2 + (y - a[1] - t * ax[1]) ** 2 + (z - a[2] - t * ax[2]) ** 2) - r
    return f


SILL = dict(k=(1.0, 0.86), f=(-0.10, 0.74))                   # shape of small caps, in few triangles


def roof_snow(p, slabs, lo, hi, target, cell=0.07, fuse=0.28, under=None, tint=(1, 1, 1)):
    v = Vol(lo, hi, cell, far=0.4)
    for f in slabs:
        v.add(f, fuse)
    v.blur(1)
    P, Q = v.quads()
    T = np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    P = v.snap(P, 2)
    if under is not None:
        hid = under(P)
        T = T[~hid[T].all(1)]
    P, T = fast.simplify(P, T, target, border=5.0, reg=2e-6)
    N = v.grad(P, cell * 1.2)
    p.add("snow", P, N, snow_uv(P, N), facing(P, T, N), np.array(tint, float))
    return v


def dome(p, c, half, h, n=8, sink=0.012, seed=0, turn=0.0, tint=(1, 1, 1), hang=0.0, square=3.2, k=(1.0, 1.03, 0.80, 0.42), f=(-0.10, 0.34, 0.80, 0.98)):
    """A cap of snow on a post, a plank or a sill: rounded, a little lopsided, its rim under the edge."""
    rng = np.random.default_rng(seed)
    c = np.asarray(c, float)
    w = np.arange(n) / n * math.tau + math.pi / n
    m = rng.uniform(0, 6.28, 3)
    e = 1 + 0.06 * np.sin(2 * w + m[0]) + 0.05 * np.sin(3 * w + m[1])
    sq = (np.abs(np.cos(w)) ** square + np.abs(np.sin(w)) ** square) ** (-1 / square)
    off = rng.uniform(-0.10, 0.10, 2)
    R, b = [], min(half)
    for kk, ff in zip(k, f):                                  # a long cap is as steep at its ends as along its sides
        x, z = np.cos(w) * sq * e * (half[0] - (1 - kk) * b) + off[0] * b * max(ff, 0), np.sin(w) * sq * e * (half[1] - (1 - kk) * b) + off[1] * b * max(ff, 0)
        y = h * ff * (1 + 0.10 * np.sin(w + m[2])) - (hang * np.maximum(-np.sin(w) if hang < 0 else np.sin(w), 0) if ff < 0.1 else 0) - (sink if ff < 0 else 0)
        R.append(np.stack([c[0] + x * math.cos(turn) + z * math.sin(turn), c[1] + y, c[2] - x * math.sin(turn) + z * math.cos(turn)], 1))
    top = c + arr(0, h * 1.02, 0)
    V = np.vstack(R + [top[None]])
    q = len(R)
    T = [t for a in range(q - 1) for j in range(n) for t in ((a * n + j, a * n + (j + 1) % n, a * n + n + (j + 1) % n), (a * n + j, a * n + n + (j + 1) % n, a * n + n + j))]
    T += [((q - 1) * n + j, (q - 1) * n + (j + 1) % n, q * n) for j in range(n)]
    T = np.array(T)
    out = V - (c - arr(0, h * 0.9, 0))
    N = np.zeros_like(V)
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    fn = fn * np.sign((fn * out[T].mean(1)).sum(1))[:, None]
    for i in range(3):
        np.add.at(N, T[:, i], fn)
    N = unit(N)
    p.add("snow", V, N, snow_uv(V, N), facing(V, T, N), np.array(tint, float))


def soft_toe(p, m, k=(0.45, 1.0)):
    """The last sheet of snow (rows of m points) runs out level, so that it takes the light of the ground it ends in."""
    N = p.d["snow"][1][-1].reshape(-1, m, 3)
    for j, f in enumerate(k[::-1]):
        N[:, m - 1 - j] = unit(N[:, m - 1 - j] * (1 - f) + arr(0, f, 0))
    p.d["snow"][1][-1] = N.reshape(-1, 3)


def heap(p, x0, x1, z0, z1, h, w, r=0.3, seed=1, na=12, nb=8, nc=4, worn=0.25, steps=SLOPE, side=None):
    """The drift all round a building or a post: closed ring, worn at the corners. side(x, z) scales it from place to place."""
    from court_wall import around
    B, D = around(x0, x1, z0, z1, r, na, nb, nc)
    k = np.arange(len(B)) / len(B)
    g = np.ones(len(B)) if side is None else np.array([side(*b) for b in B])
    H = h * g * (1 + 0.20 * wave(k, 4, seed, 1) + 0.10 * wave(k, 11, seed + 1, 1))
    W = w * (0.4 + 0.6 * g) * (1 + 0.18 * wave(k, 5, seed + 2, 1) + 0.08 * wave(k, 13, seed + 3, 1))
    c = np.minimum(np.abs(D[:, 0]), np.abs(D[:, 1])) * 1.41
    c = np.convolve(np.tile(c, 3), [0.12, 0.22, 0.32, 0.22, 0.12], "same")[len(c):2 * len(c)]
    H, W = H * (1 - worn * c), W * (1 - 0.5 * worn * c)
    t = np.asarray(steps)[None]
    skin(p, np.stack([B[:, :1] + D[:, :1] * W[:, None] * t, (H[:, None] + 0.03) * fall(t, 0.8) - 0.03, B[:, 1:] + D[:, 1:] * W[:, None] * t], -1), closed=True)
    soft_toe(p, t.shape[1])


def icicles(J, a, b, n, lo=0.10, hi=0.55, sides=4, seed=3, r=0.020, back=(0, 0, 0), y=None):
    """A row of icicles under an edge from a to b, in clusters. They go into the material `ice`."""
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    s = np.sort(np.clip((rng.integers(0, max(n // 3, 1), n) + rng.uniform(0.05, 0.95, n)) / max(n // 3, 1) + rng.normal(size=n) * 0.012, 0, 1))
    V, N, U, C, T, m = [], [], [], [], [], 0
    for q in s:
        c = a + (b - a) * q + np.asarray(back) * rng.uniform(0, 1)
        if y is not None:
            c[1] = y(c[0], c[2])
        L = lo + (hi - lo) * rng.beta(1.3, 2.6)
        rr = r * (0.55 + 0.75 * (L / hi) ** 0.5) * rng.uniform(0.85, 1.2)
        lean = rng.normal(size=2) * 0.02 * L
        w = np.arange(sides) / sides * math.tau + rng.uniform(0, 1)
        o = np.stack([np.cos(w), 0 * w, np.sin(w)], 1)
        ring = [(1.30, 0.03), (0.72, -0.42 * L)]
        for k, (f, yy) in enumerate(ring):
            V.append(c + o * rr * f + arr(lean[0] * -yy / L, yy, lean[1] * -yy / L))
            N.append(unit(o + arr(0, -0.1, 0)))
        V.append((c + arr(lean[0], -L, lean[1]))[None])
        N.append(arr(0, -1, 0)[None])
        u0 = rng.uniform(0, 1)
        U.append(np.stack([np.full(2 * sides + 1, u0) + np.append(np.tile(np.arange(sides) * 0.004, 2), 0), 0.80 - 0.12 * np.append(np.repeat([0, 0.5], sides), 1)], 1))
        C.append(np.concatenate([np.ones((2 * sides + 1, 3)), np.append(np.repeat([0.95, 0.74], sides), 0.62)[:, None]], 1))
        for k in range(1):
            for j in range(sides):
                j2 = (j + 1) % sides
                T += [(m + k * sides + j, m + k * sides + j2, m + (k + 1) * sides + j2), (m + k * sides + j, m + (k + 1) * sides + j2, m + (k + 1) * sides + j)]
        T += [(m + sides + j, m + sides + (j + 1) % sides, m + 2 * sides) for j in range(sides)]
        m += 2 * sides + 1
    V, N = np.concatenate(V), np.concatenate(N)
    return V, N, np.concatenate(U), facing(V, T, N), np.concatenate(C)


def add_ice(store, q):
    """Pieces of ice keep their alpha, so they are gathered apart from the pile: [V, N, U, T, C with alpha]."""
    n = sum(len(s[0]) for s in store)
    store.append((q[0], q[1], q[2], np.asarray(q[3]) + n, q[4]))


def merged(store):
    return tuple(np.concatenate([s[k] for s in store]) for k in range(5)) if store else None


def lamp(J, at, h=0.34, w=0.10, turn=math.pi / 4, snow=True):
    """A stable lantern with few triangles: iron roof, floor, four bars, panes with the flame behind them. at: the ring it hangs from."""
    x, y, z = at
    p = J.p
    a = turn + np.arange(4) / 4 * math.tau
    ring = lambda r, yy: np.stack([x + np.cos(a) * r * 1.414, np.full(4, y + yy), z + np.sin(a) * r * 1.414], 1)
    g = h * 0.62
    prof = [(0.016, -0.028), (0.048, -0.034), (w * 1.22, -0.135), (w * 1.22, -0.152), (w * 0.9, -0.156)]
    low = [(w * 0.80, -0.156 - g), (w * 1.04, -0.160 - g), (w * 1.04, -0.186 - g), (w * 0.3, -0.198 - g)]
    for pr, s in ((prof, 0.5), (low, -0.5)):
        for (r0, y0), (r1, y1) in zip(pr[:-1], pr[1:]):
            A, B = ring(r0, y0), ring(r1, y1)
            for i in range(4):
                j = (i + 1) % 4
                q = np.array([A[i], A[j], B[j], B[i]])
                n = unit(np.cross(q[1] - q[0], q[3] - q[0]) + np.cross(q[2] - q[1], q[3] - q[1]))
                if n @ (q.mean(0) - arr(x, q.mean(0)[1], z)) + n[1] * s < 0:
                    n = -n
                N = np.tile(n, (4, 1))
                p.add("timber", q, N, patch_uv("iron", arr(0.1, 0.6, 0.6, 0.1), arr(0.1, 0.1, 0.3, 0.3) + 0.15 * i), facing(q, [(0, 1, 2), (0, 2, 3)], N), 0.95)
    q = ring(w * 0.3, -0.198 - g)
    p.add("timber", q, np.tile([0, -1.0, 0], (4, 1)), patch_uv("iron", arr(0, 1, 1, 0), arr(0, 0, 1, 1)), facing(q, [(0, 1, 2), (0, 2, 3)], np.tile([0, -1.0, 0], (4, 1))), 0.8)
    A, B = ring(w * 0.90, -0.156), ring(w * 0.80, -0.158 - g)
    for i in range(4):
        j = (i + 1) % 4
        q = np.array([B[i], B[j], A[j], A[i]])
        q = q + (arr(x, 0, z) - q * [1, 0, 1]) * 0.06
        n = unit(q.mean(0) * [1, 0, 1] - arr(x, 0, z))
        N = np.tile(n, (4, 1))
        p.add("glow", q, N, patch_uv("flame", arr(0, 1, 1, 0), arr(1, 1, 0, 0)), facing(q, [(0, 1, 2), (0, 2, 3)], N))
        r = unit(arr(np.cos(a[i]), 0, np.sin(a[i])))
        slat(J, A[i], B[i], 0.017, 0.014, up=r, strip="beam0", tint=0.42, bev=0.004, ends=(0, 0))
        f = 0.50
        slat(J, A[i] + (B[i] - A[i]) * f, A[j] + (B[j] - A[j]) * f, 0.009, 0.009, up=n, strip="beam0", tint=0.40, bev=0.002, ends=(0, 0))
    J.tube([(x + math.cos(t) * 0.022, y - 0.022 + math.sin(t) * 0.022, z) for t in np.linspace(0, math.tau, 8)], 0.004, 4)
    if snow:
        dome(p, (x, y - 0.110, z), (w * 1.18, w * 1.18), 0.075, 8, sink=0.02, seed=int(abs(x * 100)) + 3, turn=turn - math.pi / 4)
    return y - 0.198 - g


def finish(J, ice=None, reach=0.9, deep=0.42, floor=True, extra=None, cool=(0.93, 0.97, 1.06)):
    """Soft shade for everything, the ice included. Returns pile, ice."""
    p = J.p
    q = merged(ice or [])
    p.put_ice = q
    shade(p, reach, floor=floor, deep=deep, cool=cool, extra=extra, skip=("glow",))
    return p, q
