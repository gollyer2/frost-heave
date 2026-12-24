"""The wall of ice blocks as geometry: shells of the blocks (see-through), slush in the joints, rail, straps, snow."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from court_kit import *
from court_ice import COURSES, END_COURSES, LEN, THICK, END_LEN, END_THICK, SHEET as ICE, WALL_W, END_W, P_WALL, P_END, blocks
from court_lib import noise, fbm


def lines(L, r, step):
    """Cuts along one side of a block: three close ones round each edge, wide ones between."""
    n = max(int(round((L - 2 * r) / step)), 1)
    return np.concatenate([[0, r * 0.32], np.linspace(r, L - r, n + 1), [L - r * 0.32, L]])


def box_grid(xs, ys, zs):
    """Surface of a box cut along the given lines: points, quads that look outwards, side of each quad (0 +x 1 -x 2 +y 3 -y 4 +z 5 -z)."""
    n = (len(xs), len(ys), len(zs))
    ids, V, Q, S = {}, [], [], []

    def at(i, j, k):
        q = (i, j, k)
        if q not in ids:
            ids[q] = len(V)
            V.append((xs[i], ys[j], zs[k]))
        return ids[q]
    a, b, c = n[0] - 1, n[1] - 1, n[2] - 1
    for j in range(b):
        for k in range(c):
            Q += [(at(a, j, k), at(a, j + 1, k), at(a, j + 1, k + 1), at(a, j, k + 1)), (at(0, j, k), at(0, j, k + 1), at(0, j + 1, k + 1), at(0, j + 1, k))]
            S += [0, 1]
    for k in range(c):
        for i in range(a):
            Q += [(at(i, b, k), at(i, b, k + 1), at(i + 1, b, k + 1), at(i + 1, b, k)), (at(i, 0, k), at(i + 1, 0, k), at(i + 1, 0, k + 1), at(i, 0, k + 1))]
            S += [2, 3]
    for i in range(a):
        for j in range(b):
            Q += [(at(i, j, c), at(i + 1, j, c), at(i + 1, j + 1, c), at(i, j + 1, c)), (at(i, j, 0), at(i, j + 1, 0), at(i + 1, j + 1, 0), at(i + 1, j, 0))]
            S += [4, 5]
    return np.array(V, float), np.array(Q, int), np.array(S, int)


def block(rng, x0, x1, y0, y1, z0, z1, r=0.026, floor=False, ends=()):
    """One block of ice: soft uneven edges, faces that were sawn by hand and have thawed a little since."""
    lo, hi = np.array([x0, y0, z0]), np.array([x1, y1, z1])
    c, half = (lo + hi) / 2, (hi - lo) / 2
    seed = int(rng.integers(1, 9999))
    turn = rot("y", rng.normal() * 0.004) @ rot("x", rng.normal() * 0.004) @ rot("z", rng.normal() * 0.006)
    rr = rng.uniform(0.85, 1.25, 8)
    chips = []
    for _ in range(int(rng.integers(3, 6))):                 # corners and edges that broke when the block was hauled
        s = rng.choice([-1, 1], 3).astype(float)
        if rng.random() < 0.6:
            s[2] = rng.uniform(-0.9, 0.9)
        p = s * half
        n = unit(np.sign(s) * (np.abs(s) > 0.95) * rng.uniform(0.4, 1.0, 3) + rng.normal(size=3) * 0.15)
        chips.append((p, n, rng.uniform(0.004, 0.017)))

    def f(P):
        q = (P - c) @ turn
        w = np.stack([noise(q * 3.1 + seed), noise(q * 3.1 + seed + 40), noise(q * 3.1 + seed + 80)], 1)
        q = q + w * 0.0055
        k = r * (1.10 + 0.55 * noise(q * 2.3 + seed + 9))
        a = np.abs(q) - (half - k[:, None])
        d = np.linalg.norm(np.maximum(a, 0), axis=1) + np.minimum(a.max(1), 0) - k
        for p, n, dep in chips:
            t = (q - p) @ n + dep + r * 0.5
            near = np.linalg.norm(q - p, axis=1)
            t = np.where(near < 0.16, t, -1.0)
            d = np.maximum(d, t)
        return d

    def grad(P, e=0.004):
        return unit(np.stack([f(P + v) - f(P - v) for v in np.eye(3) * e], 1))
    V, Q, S = box_grid(lines(x1 - x0, r, 0.3) + x0, lines(y1 - y0, r, 0.22) + y0, lines(z1 - z0, r, 0.26) + z0)
    for _ in range(5):
        V = V - np.clip(f(V), -0.02, 0.02)[:, None] * grad(V)
    N = grad(V, 0.006)
    # what lies deep in the joints is never seen
    m = V[Q].mean(1)
    deep = (S >= 2) & (np.minimum(m[:, 0] - x0, x1 - m[:, 0]) > r * 1.6)
    for q in ends:                                            # the outside of a pier is seen
        deep &= S != q
    if floor:
        deep |= (S == 3)
    Q, S = Q[~deep], S[~deep]
    d0, d1 = np.linalg.norm(V[Q[:, 0]] - V[Q[:, 2]], axis=1), np.linalg.norm(V[Q[:, 1]] - V[Q[:, 3]], axis=1)
    a = (d0 <= d1)[:, None]
    T = np.vstack([np.where(a, Q[:, [0, 1, 2]], Q[:, [0, 1, 3]]), np.where(a, Q[:, [0, 2, 3]], Q[:, [1, 2, 3]])])
    e = np.sort(np.minimum(V - lo, hi - V), 1)
    # see-through in the middle, closed round the edges, where the light is caught
    inner = np.minimum(np.minimum(V[:, 1] - y0, y1 - V[:, 1]), np.minimum(V[:, 2] - z0, z1 - V[:, 2]))
    alpha = 0.70 + 0.30 * (1 - sstep(r * 0.4, r * 1.3 + 0.05, inner))
    if ends:                                                  # those faces get points of their own: their picture runs along x
        s2 = np.concatenate([S, S])
        k = np.isin(s2, ends)
        u, inv = np.unique(T[k], return_inverse=True)
        T = np.vstack([T[~k], inv.reshape(-1, 3) + len(V)])
        V, N, alpha = np.vstack([V, V[u]]), np.vstack([N, N[u]]), np.concatenate([alpha, alpha[u]])
        return V, N, T, alpha, len(u)
    return V, N, T, alpha


def slush(p, rng, a, b, up, x0, x1, th, tone=(0.74, 0.86, 0.94)):
    """Snow and water frozen between two blocks: a lumpy sheet a little back from the faces."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    t, u = (b - a) / L, np.asarray(up, float)
    n = max(int(L / 0.11), 2) + 1
    s = np.linspace(0, L, n)
    seed = rng.uniform(0, 90)
    V, N = [], []
    for sg, x in ((-1, x0), (1, x1)):
        w = noise(np.stack([s * 7 + seed, s * 0 + sg, s * 0], 1))
        w2 = noise(np.stack([s * 9 + seed + 50, s * 0 + sg, s * 0], 1))
        for k in range(3):                                    # a rounded bead: edge, middle, edge
            y = (-1, 0, 1)[k] * th * (0.62 + 0.14 * w2)
            xx = x - sg * (0.010 + 0.006 * w) * (1 if k != 1 else 0.0)
            P = a + np.outer(s, t) + np.outer(y, u)
            P[:, 0] = xx
            V.append(P)
            N.append(np.tile(unit(np.array([sg, 0, 0]) + u * (-0.7, 0, 0.7)[k]), (n, 1)))
    V, N = np.concatenate(V), np.concatenate(N)
    T = []
    i = np.arange(n - 1)
    rows = [(0, 1), (1, 2), (3, 4), (4, 5), (0, 3), (2, 5)]
    for A, B in rows:
        T += [np.stack([A * n + i, A * n + i + 1, B * n + i + 1], 1), np.stack([A * n + i, B * n + i + 1, B * n + i], 1)]
    T = np.concatenate(T)
    # the two inner sheets need normals of their own
    p.add("snow", V, N, snow_uv(V, N), facing(V, T[:len(T) * 4 // 6], N), np.array(tone))
    q = np.concatenate([V[:n], V[3 * n:4 * n], V[2 * n:3 * n], V[5 * n:6 * n]])
    NN = np.concatenate([np.tile(-u, (2 * n, 1)), np.tile(u, (2 * n, 1))])
    T2 = np.concatenate([np.stack([i, i + 1, n + i + 1], 1), np.stack([i, n + i + 1, n + i], 1)])
    p.add("snow", q, NN, snow_uv(q, NN), facing(q, np.vstack([T2, T2 + 2 * n]), NN), np.array(tone))


def ice_uv(V, first, ppm, x0):
    return np.stack([((V[:, 2] - first) * ppm + x0) / ICE[0], 1 - V[:, 1] * ppm / ICE[1]], 1)


def wall():
    J = Joiner(301)
    p, rng = J.p, np.random.default_rng(12)
    g = 0.007
    top = COURSES[-1][1]
    order = []
    for lo, hi, a, b, first in blocks(COURSES, LEN):
        dx = rng.uniform(0.0, 0.012)
        V, N, T, al = block(rng, dx, THICK - rng.uniform(0, 0.012), lo + (g if lo else -0.03), hi - g, a + g, b - g, floor=lo == 0)
        order.append((V, N, ice_uv(V, first, P_WALL, 0), T, np.concatenate([np.ones((len(V), 3)), al[:, None]], 1)))
    for lo, hi, js in COURSES:
        e = list(js)
        for z in e:
            slush(p, rng, (0, max(lo, 0.0) + 0.01, z), (0, hi - 0.004, z), (0, 0, 1), 0.020, THICK - 0.020, 0.016)
        if lo:
            z0 = min(js[0], [c for c in COURSES if c[1] == lo][0][2][0])
            slush(p, rng, (0, lo, -1.26), (0, lo, 1.60 if js[0] > -1.2 or lo > 0.9 else 1.26), (0, 1, 0), 0.020, THICK - 0.020, 0.016)
    slush(p, rng, (0, top + 0.004, -1.26), (0, top + 0.004, 1.26), (0, 1, 0), 0.046, 0.292, 0.018)
    rail(J, -LEN / 2, LEN / 2, top)
    return p, order


def rail(J, z0, z1, top):
    """Squared timber on the ice, bedded in frozen slush, held by iron dogs; frost and a crust of snow on it."""
    y = top + 0.012
    h = 1.595 - y
    e = 0.004
    J.board((0.168, y + h / 2, z0 + e), (0.168, y + h / 2, z1 - e), 0.27, h, kind="beam", seg=0.32, warp=0.004, bev=0.017, ends=(1, 1), tint=1.0, frost=True)
    for z in (z0 + 0.30, z0 + 1.55):                          # iron dogs: over the rail and down into the ice
        for x, s, f in ((0.030, -1, -0.004), (0.306, 1, THICK + 0.003)):
            J.strap([(x - s * 0.075, y + h + 0.001, z), (x - s * 0.012, y + h + 0.001, z), (x + s * 0.004, y + h - 0.016, z), (x + s * 0.005, y + 0.015, z), (f, y - 0.022, z), (f, y - 0.080, z), (f + s * 0.002, y - 0.120, z)], 0.036, 0.007, side=(0, 0, s))
            J.peg((x + -s * 0.052, y + h + 0.006, z), (0, 1, 0), 0.011, 0.008, 6, iron=True)
            J.peg((x + s * 0.008, y + h * 0.45, z), (s, 0, 0), 0.011, 0.008, 6, iron=True)


def wall_pile():
    p, order = wall()
    # snow: a crust on the rail, a drift against the outside, a hand's breadth of it at the foot of the court side
    S = Snow(23)
    e = 1.45
    S.on((0.180, 1.592, -e), (0.180, 1.592, e), 0.215, 0.046, 0.006, end=0.0001, uneven=1.2)
    S.on((0.50, -0.02, -e), (0.50, -0.02, e), 0.34, 0.42, 0.05, end=0.0001, uneven=0.9)
    S.on((-0.008, -0.022, -e), (-0.008, -0.022, e), 0.095, 0.078, 0.010, end=0.0001, uneven=0.8)

    def under(P):
        x, y = P[:, 0], P[:, 1]
        return (y < -0.004) | ((x > 0.03) & (x < THICK - 0.02) & (y < 1.590)) | ((np.abs(x - 0.168) < 0.128) & (y < 1.589) & (y > 1.4))
    V, N, T = S.mesh(1500, under, cell=0.017, fuse=0.03, clip=None)
    k = np.abs(V[T].mean(1)[:, 2]) < 1.266
    T = T[k]
    p.add("snow", V, N, snow_uv(V, N), T)
    return finish(p, order)


def finish(p, order):
    # shade from the timber, slush and snow; the ice itself lets the light through
    shade(p, 0.5, deep=0.5)
    V, N, U, C, T = p.get("snow")
    ice = [np.concatenate([o[k] for o in order]) for k in (0, 1, 2)]
    off = np.cumsum([0] + [len(o[0]) for o in order])
    IT = np.concatenate([o[3] + off[i] for i, o in enumerate(order)])
    IC = np.concatenate([o[4] for o in order])
    # court side last, so that it is laid over everything behind it
    IT = IT[np.argsort(-ice[0][IT].mean(1)[:, 0], kind="stable")]
    P, S = p.solid()
    bvh = fast.Bvh(np.vstack([P, [[-30, 0, -30], [30, 0, -30], [30, 0, 30], [-30, 0, 30]]]), np.vstack([S, np.array([[0, 2, 1], [0, 3, 2]]) + len(P)]))
    o = fast.occlusion(ice[0], ice[1], bvh, 0.35, 64, 0.004)
    IC[:, :3] = (0.80 + 0.20 * np.clip((o - 0.2) / 0.7, 0, 1))[:, None] * np.array([[0.97, 0.99, 1.0]])
    return p, (ice[0], ice[1], ice[2], IC, IT)


def end_pile():
    """The pier that closes a wall: centred on its end, it hides the teeth of the last length."""
    J = Joiner(77)
    p, rng, order = J.p, np.random.default_rng(5), []
    g = 0.007
    x0, x1 = -0.030, END_THICK - 0.03
    for lo, hi, a, b, first in blocks(END_COURSES, END_LEN):
        ends = [q for q, z in ((5, a), (4, b)) if abs(abs(z) - END_LEN / 2) < 0.01]
        V, N, T, al, m = block(rng, x0 + rng.uniform(0, 0.010), x1 - rng.uniform(0, 0.012), lo + (g if lo else -0.03), hi - g, a + g, b - g, r=0.032, floor=lo == 0, ends=ends)
        uv = ice_uv(V, first, P_END, WALL_W)
        k = len(V) - m
        uv[k:, 0] = ((V[k:, 0] - x0) / (x1 - x0) * min(b - a, 0.47) + (a - first)) * P_END / ICE[0] + WALL_W / ICE[0]
        order.append((V, N, uv, T, np.ones((len(V), 4))))
    for lo, hi, js in END_COURSES:
        for z in js[1:]:
            slush(p, rng, (0, lo + 0.01, z), (0, hi - 0.004, z), (0, 0, 1), x0 + 0.02, x1 - 0.02, 0.016)
        if lo:
            slush(p, rng, (0, lo, -0.41), (0, lo, 0.41), (0, 1, 0), x0 + 0.02, x1 - 0.02, 0.016)
            q = Pile()                                         # the same across the two outer ends
            slush(q, rng, (0, lo, x0 + 0.02), (0, lo, x1 - 0.02), (0, 1, 0), -END_LEN / 2 + 0.018, END_LEN / 2 - 0.018, 0.016)
            V, N, U, C, T = q.get("snow")
            V, N = V[:, [2, 1, 0]], N[:, [2, 1, 0]]
            p.add("snow", V, N, U, facing(V, T, N), C)
    top = END_COURSES[-1][1]
    xc = (x0 + x1) / 2
    for i, dz in enumerate((-0.305, 0.0, 0.305)):
        J.board((x0 - 0.045, top + 0.045, dz), (x1 + 0.045, top + 0.045, dz), 0.292, 0.075, kind="beam", seg=0.25, bev=0.016, warp=0.003)
    for x in (x0 + 0.06, x1 - 0.06):
        J.board((x, top + 0.115, -0.47), (x, top + 0.115, 0.47), 0.10, 0.065, kind="beam", seg=0.3, bev=0.012, warp=0.003)
    S = Snow(61)
    S.on((xc, top + 0.080, -0.46), (xc, top + 0.080, 0.46), END_THICK + 0.05, 0.19, 0.012, end=0.16, uneven=0.7)
    S.on((-0.03, -0.02, -0.46), (-0.03, -0.02, 0.46), 0.09, 0.075, 0.012, end=0.06)
    S.on((0.52, -0.02, -0.50), (0.52, -0.02, 0.50), 0.34, 0.40, 0.05, end=0.12)

    def under(P):
        x, y, z = P.T
        return (y < -0.004) | ((x > x0 + 0.03) & (x < x1 - 0.03) & (y < top + 0.074) & (np.abs(z) < 0.40)) | ((x > x0 - 0.04) & (x < x1 + 0.04) & (y < top + 0.078) & (y > 1) & (np.abs(z) < 0.44))
    V, N, T = S.mesh(520, under, cell=0.020, fuse=0.04)
    p.add("snow", V, N, snow_uv(V, N), T)
    return finish(p, order)
