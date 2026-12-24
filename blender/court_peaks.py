"""The mountains round the valley: a ring some 400 m away. Land is lifted along the ring and worn down by water, so that ridges
and gullies branch the way they do in nature; then it is seen from the court, thinned out and painted.

    python court_peaks.py         works everything out and keeps it in work/court/peaks.npz
"""
import math
import os
import sys
import time

os.environ.setdefault("NUMBA_NUM_THREADS", "6")
import numpy as np
from numba import njit
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import court_fast as fast
from court_lib import WORK, SHOTS, unit, sstep

TAU = math.tau
CELL, SIDE = 1.9, 620                                         # the land: 1178 m square
R0, R1 = 286.0, 545.0                                         # foot of the mountains, end of the land
APRON = 105.0                                                 # snowfields reach in to here
W, H = 2048, 1024
FRONT = 78.0                                                  # degrees to each side that share the upper half of the picture
EDGE = 5.0
VA = 0.10                                                     # share of a row that shows the snowfields in front

# the skyline as seen from the court: compass (0 = ahead, plus = right), height in degrees, breadth
SUMMITS = [(-72, 9.8, 15), (-54, 7.6, 10), (-38, 7.9, 9), (-21, 11.2, 11), (-10, 9.4, 7), (4, 7.4, 9), (15, 9.8, 8), (25, 12.6, 11), (37, 10.6, 9), (50, 9.0, 11), (65, 11.4, 13), (83, 9.2, 13),
           (102, 11.0, 14), (123, 8.6, 13), (143, 10.6, 14), (165, 8.8, 14), (-172, 10.2, 14), (-150, 8.8, 13), (-129, 11.0, 14), (-108, 8.8, 13), (-90, 8.4, 12)]
STEEP = 1.12                                                  # loose snow and rock come to rest at this slope


def wish(deg):
    """How high the skyline should stand at this compass angle, degrees."""
    o = np.zeros_like(deg)
    for a, e, w in SUMMITS:
        d = np.abs((deg - a + 180) % 360 - 180) / w
        o = np.maximum(o, e * (1 - 0.40 * np.minimum(d, 1.6) ** 1.05))
    return np.maximum(o, 5.6)


@njit(cache=True)
def wear(h, U, fixed, jit, steps, K, m, dt, diff, dx, steep):
    """Lift and running water (implicit, along the steepest way down), a little creep."""
    n = h.shape[0]
    N = n * n
    rec = np.empty(N, np.int64)
    dist = np.empty(N)
    area = np.empty(N)
    H_ = h.copy().ravel()
    Uf, F, J = U.ravel(), fixed.ravel(), jit.ravel()
    for st in range(steps):
        for i in range(n):
            for j in range(n):
                a = i * n + j
                rec[a], dist[a] = a, 1.0
                if F[a]:
                    continue
                best = 0.0
                for di in range(-1, 2):
                    for dj in range(-1, 2):
                        if di == 0 and dj == 0:
                            continue
                        p, q = i + di, j + dj
                        if p < 0 or q < 0 or p >= n or q >= n:
                            continue
                        b = p * n + q
                        L = math.sqrt(di * di + dj * dj) * dx
                        s = (H_[a] - H_[b]) / L * (1 + 0.35 * J[(b * 7 + st * 13) % N])
                        if s > best:
                            best = s
                            rec[a], dist[a] = b, L
        order = np.argsort(H_)
        area[:] = dx * dx
        for k in range(N - 1, -1, -1):
            a = order[k]
            if rec[a] != a:
                area[rec[a]] += area[a]
        for k in range(N):
            a = order[k]
            if F[a]:
                continue
            h1 = H_[a] + Uf[a] * dt
            if rec[a] != a:
                c = K * area[a] ** m * dt / dist[a]
                h1 = (h1 + c * H_[rec[a]]) / (1 + c)
                h1 = min(h1, H_[rec[a]] + steep * dist[a] * (1 + 0.28 * J[a]))
            H_[a] = h1
        if diff > 0:
            G = H_.copy()
            for i in range(1, n - 1):
                for j in range(1, n - 1):
                    a = i * n + j
                    if not F[a]:
                        H_[a] = G[a] + diff * (G[a - 1] + G[a + 1] + G[a - n] + G[a + n] - 4 * G[a])
    return H_.reshape(n, n)


def fb(X, Y, s, scale, oct=4, gain=0.5):
    o, a, f = 0, 1.0, 1.0 / scale
    P = np.stack([X.ravel(), Y.ravel(), np.zeros(X.size)], 1)
    for k in range(oct):
        o = o + a * fast.vnoise(P * f + 31.7 * k, s + k)
        a *= gain
        f *= 2.03
    return o.reshape(X.shape)


def land():
    c = (np.arange(SIDE) - SIDE / 2 + 0.5) * CELL
    X, Z = np.meshgrid(c, c, indexing="ij")                    # x to the right, z towards the back of the court
    r = np.hypot(X, Z)
    deg = np.degrees(np.arctan2(X, -Z))
    E = wish(deg)
    n1, n2 = fb(X, Z, 3, 150.0), fb(X, Z, 9, 60.0)
    rc = 424 + 30 * n1
    band = np.exp(-(((r - rc) / np.where(r < rc, 74, 86)) ** 2))
    U = band * (E / 11.0) ** 1.6 * np.clip(1 + 0.55 * n2, 0.25, 2.2) + 0.020
    fixed = (r < R0 + 7 * n2) | (r > 575)
    rng = np.random.default_rng(3)
    h = np.where(fixed, 0, 6 * band + 3 * (n2 + 1) * band + rng.uniform(0, 0.6, X.shape))
    soft = ndi.gaussian_filter(rng.uniform(-1, 1, X.shape), 5)
    h = wear(h, U * 1.45, fixed, np.clip(soft / soft.std() * 0.6, -1, 1), 300, 0.072, 0.40, 1.0, 0.025, CELL, STEEP)
    return h, X, Z


class Land:
    def __init__(s, h):
        s.h = h

    def at(s, x, z, g=None, order=1):
        q = lambda v: v / CELL + SIDE / 2 - 0.5
        return ndi.map_coordinates(s.h if g is None else g, [q(np.asarray(x)).ravel(), q(np.asarray(z)).ravel()], order=order, mode="nearest").reshape(np.shape(x))


def polar(deg, r):
    a = np.radians(deg)
    return np.sin(a) * r, -np.cos(a) * r


def shape():
    """The worn land brought to the wished skyline, and how far out it is seen."""
    h, X, Z = land()
    L = Land(h)
    deg = np.arange(0, 360, 0.25) - 180
    rr = np.arange(R0, R1, 1.5)
    D, R = np.meshgrid(deg, rr, indexing="ij")
    q = np.degrees(np.arctan2(L.at(*polar(D, R)) - 2.0, R))
    top = q.max(1)
    env = ndi.maximum_filter1d(top, 33, mode="wrap")
    env = ndi.gaussian_filter1d(env, 9, mode="wrap")
    k = np.tan(np.radians(wish(deg))) / np.tan(np.radians(np.maximum(env, 1.0)))
    k = ndi.gaussian_filter1d(k, 9, mode="wrap")
    print("brought to height by %.2f .. %.2f" % (k.min(), k.max()))
    r = np.hypot(X, Z)
    dg = np.degrees(np.arctan2(X, -Z))
    K = np.interp(dg.ravel(), np.append(deg, 180), np.append(k, k[0])).reshape(dg.shape)
    h = h * K
    h = h + 0.9 * np.clip(h / 14, 0, 1) * (1 - np.abs(fb(X, Z, 21, 11.0, 3))) * 1.6 - 0.8 * np.clip(h / 14, 0, 1)
    L = Land(h)
    q = np.degrees(np.arctan2(L.at(*polar(D, R)) - 2.0, R))
    rc = rr[q.argmax(1)]
    rc = ndi.maximum_filter1d(rc, 13, mode="wrap")
    rc = np.minimum(ndi.gaussian_filter1d(rc, 5, mode="wrap") + 14, R1 - 4)
    return h, deg, rc


def rad(v, rc):
    """Row 0..1 of the picture to distance: snowfields first, then the slopes."""
    return np.where(v < VA, APRON + (R0 - APRON) * (v / VA) ** 1.0, R0 + (rc - R0) * np.clip((v - VA) / (1 - VA), 0, 1))


def height(L, x, z):
    r = np.hypot(x, z)
    a = np.clip((r - APRON) / (R0 - APRON), 0, 1)
    roll = 1.5 * np.sin(x * 0.030 + 1.3) * np.sin(z * 0.027 + 0.4) * np.sin(math.pi * a)
    return L.at(x, z) + (-2.2 + 4.2 * a ** 1.3 + roll)


def mesh(L, deg, rc, target=13500):
    D = np.append(deg, 180.0)
    C = np.append(rc, rc[0])
    v = np.concatenate([[0, 0.05], VA + (1 - VA) * np.linspace(0, 1, 74) ** 0.92])
    DD, VV = np.meshgrid(D, v, indexing="ij")
    RR = rad(VV, C[:, None])
    x, z = polar(DD, RR)
    P = np.stack([x, height(L, x, z), z], -1)
    n, m = DD.shape
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")
    a = (i * m + j).ravel()
    T = np.vstack([np.stack([a, a + 1, a + m + 1], 1), np.stack([a, a + m + 1, a + m], 1)])
    P, DD, VV = P.reshape(-1, 3), DD.ravel(), VV.ravel()
    el = np.degrees(np.arctan2(P[:, 1] - 2, np.hypot(P[:, 0], P[:, 2]))).reshape(n, m)
    crest = np.exp(-((el.max(1, keepdims=True) - el) / 0.8) ** 2).ravel()
    w = (1 + 7 * crest) * np.where(np.abs(DD) < 62, 3.0, 1.0)
    # keep the lines where the picture is cut
    t = T.reshape(-1, 3)
    B = []
    for cut in (-FRONT, FRONT):
        on = np.abs(DD - cut) < 0.13
        left = DD[t].mean(1) < cut
        for k in range(3):
            q = on[t[:, k]] & on[t[:, (k + 1) % 3]]
            B.append(np.stack([np.nonzero(q)[0], np.full(q.sum(), k)], 1))
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    key = np.minimum(e[:, 0], e[:, 1]) * len(P) + np.maximum(e[:, 0], e[:, 1])
    _, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    k = np.nonzero(cnt[inv] == 1)[0]
    B.append(np.stack([k % len(T), k // len(T)], 1))
    s = 1 / 400.0
    V, T = fast._simplify(P * s, T.astype(np.int64), w, np.concatenate(B).astype(np.int64), target, 40.0, 1e-7, 0.1)
    u = np.unique(T)
    q = np.full(len(V), -1)
    q[u] = np.arange(len(u))
    V, T = V[u] / s, q[T]
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if f[:, 1].sum() < 0:
        T = T[:, ::-1]
    return V, T


def locate(V, deg, rc):
    """Compass angle and picture row of a point."""
    d = np.degrees(np.arctan2(V[:, 0], -V[:, 2]))
    r = np.hypot(V[:, 0], V[:, 2])
    c = np.interp(d, np.append(deg, 180), np.append(rc, rc[0]))
    v = np.where(r < R0, (r - APRON) / (R0 - APRON) * VA, VA + (1 - VA) * (r - R0) / (c - R0))
    return d, np.clip(v, 0, 1)


def place(d, v, front):
    """Where that is in the picture (u right, v down, 0..1). Upper half: ahead; lower half: the rest."""
    pad = 3.0 / H
    span = FRONT + EDGE
    if front:
        u, top = (d + span) / (2 * span), 0.0
    else:
        q = np.where(d < 0, d + 360, d)                       # FRONT .. 360 - FRONT
        lo, hi = FRONT - EDGE, 360 - FRONT + EDGE
        u, top = (q - lo) / (hi - lo), 0.5
    return np.stack([u, top + 0.5 - pad - v * (0.5 - 2 * pad)], 1)


def paint(L, deg, rc):
    """Colour and direction of the surface at every point of the picture."""
    pad = 3.0
    j, i = np.mgrid[0:H, 0:W]
    front = j < H // 2
    y = np.where(front, j, j - H // 2) + 0.5
    v = np.clip(1 - (y - pad) / (H / 2 - 2 * pad), 0, 1)
    u = (i + 0.5) / W
    span = FRONT + EDGE
    lo, hi = FRONT - EDGE, 360 - FRONT + EDGE
    d = np.where(front, u * 2 * span - span, u * (hi - lo) + lo)
    d = (d + 180) % 360 - 180
    r = rad(v, np.interp(d, np.append(deg, 180), np.append(rc, rc[0])))
    x, z = polar(d, r)
    e = 1.1
    h = height(L, x, z)
    fine = lambda x, z: height(L, x, z) + np.clip(L.at(x, z) / 12, 0, 1) * (0.55 * fb(x, z, 41, 7.0, 3) + 0.0)
    gx = (fine(x + e, z) - fine(x - e, z)) / (2 * e)
    gz = (fine(x, z + e) - fine(x, z - e)) / (2 * e)
    N = unit(np.stack([-gx, np.ones_like(gx), -gz], -1))
    slope = np.degrees(np.arctan(np.hypot(gx, gz)))
    # gullies and ribs: height against the land around
    b1, b2 = ndi.gaussian_filter(L.h, 2.2), ndi.gaussian_filter(L.h, 6.0)
    rib = np.clip((L.at(x, z) - L.at(x, z, b1)) / 1.6, -1, 1)
    big = np.clip((L.at(x, z) - L.at(x, z, b2)) / 5.0, -1, 1)
    n1, n2, n3 = fb(x, z, 51, 26.0, 3), fb(x, z, 61, 9.0, 3), fb(x, z, 71, 3.0, 2)
    hexc = lambda s: np.array([int(s[k:k + 2], 16) for k in (1, 3, 5)]) / 255
    snow, snow2 = hexc("#e6ecf6"), hexc("#c3d0e6")
    rock, rock2, wood, wood2 = hexc("#69738a"), hexc("#4d5870"), hexc("#4b626e"), hexc("#6f8593")
    c = snow + (snow2 - snow) * np.clip(0.30 - 0.55 * big - 0.25 * rib + 0.12 * n1, 0, 1)[..., None]
    k = sstep(43, 53, slope + 6 * rib - 4 * big + 8 * n2 + 4 * n3 - 1.5) * sstep(8, 20, h)
    ck = rock2 + (rock - rock2) * np.clip(0.5 + 0.5 * rib + 0.30 * n2 + 0.20 * n3, 0, 1)[..., None]
    c = c + (ck - c) * (0.90 * k)[..., None]
    # woods on the lower slopes, thinning out upwards, broken by gullies
    line = 15 + 7 * n1 + 5 * big
    t = sstep(0.30, 0.62, np.clip((line - h) / 9 + 0.5, 0, 1) * np.clip(0.95 + 0.55 * n2 + 0.55 * n3 - 0.6 * np.clip(-rib, 0, 1), 0, 1.3)) * sstep(R0 - 60, R0 - 8, r + 22 * n1)
    cw = wood + (wood2 - wood) * np.clip(0.45 + 0.55 * n3 + 0.25 * n2, 0, 1)[..., None]
    c = c + (cw - c) * (0.88 * t)[..., None]
    # soft shade in the gullies; the air between: bluer and paler towards the foot
    c = c * (1 + 0.10 * np.clip(big, -1, 1) + 0.05 * rib)[..., None]
    a = 0.32 + 0.22 * np.exp(-np.maximum(h, 0) / 18)       # the game draws them without fog
    c = c + (hexc("#a9bfdf") - c) * a[..., None]
    return np.clip(c, 0, 1), N


def build():
    t0 = time.time()
    h, deg, rc = shape()
    L = Land(h)
    print("land %.1f s, highest %.0f m" % (time.time() - t0, h.max()))
    V, T = mesh(L, deg, rc)
    print("mesh %d triangles %.1f s" % (len(T), time.time() - t0))
    e = 1.5
    gx = (height(L, V[:, 0] + e, V[:, 2]) - height(L, V[:, 0] - e, V[:, 2])) / (2 * e)
    gz = (height(L, V[:, 0], V[:, 2] + e) - height(L, V[:, 0], V[:, 2] - e)) / (2 * e)
    NV = unit(np.stack([-gx, np.ones_like(gx), -gz], 1))
    d, v = locate(V, deg, rc)
    cen = V[T].mean(1)
    dc = np.degrees(np.arctan2(cen[:, 0], -cen[:, 2]))
    out = []
    for front in (True, False):
        t = T[(np.abs(dc) < FRONT) == front]
        u = np.unique(t)
        m = np.full(len(V), -1)
        m[u] = np.arange(len(u))
        out.append((V[u], NV[u], place(d[u], v[u], front), m[t]))
    k = len(out[0][0])
    V, N, U, T = np.vstack([out[0][0], out[1][0]]), np.vstack([out[0][1], out[1][1]]), np.vstack([out[0][2], out[1][2]]), np.vstack([out[0][3], out[1][3] + k])
    C, S = paint(L, deg, rc)
    print("painted %.1f s" % (time.time() - t0))
    # directions of the picture relative to the thinned mesh
    st = np.stack([U[:, 0] * W, (1 - U[:, 1]) * H], 1)
    A, tri = fast.raster(st, T, N, (W, H), np.zeros(len(T)), 1.5)
    A, tri = A[::-1], tri[::-1]
    jj, ii = np.nonzero(tri >= 0)
    t = tri[jj, ii]
    Nl = unit(A[jj, ii].astype(float))
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    ua, ub, uc = st[T[:, 0]], st[T[:, 1]], st[T[:, 2]]
    fn = np.cross(b - a, c - a)
    A2 = (fn * fn).sum(1, keepdims=True) + 1e-18
    gu = (np.cross(fn, c - b) * ua[:, :1] + np.cross(fn, a - c) * ub[:, :1] + np.cross(fn, b - a) * uc[:, :1]) / A2
    gv = (np.cross(fn, c - b) * ua[:, 1:] + np.cross(fn, a - c) * ub[:, 1:] + np.cross(fn, b - a) * uc[:, 1:]) / A2
    Tx, Ty = gu[t], gv[t]
    Tx = Tx - Nl * (Tx * Nl).sum(1, keepdims=True)
    Ty = Ty - Nl * (Ty * Nl).sum(1, keepdims=True)
    k = np.sqrt(np.maximum((Tx * Tx).sum(1), (Ty * Ty).sum(1)))[:, None] + 1e-12      # the same frame the renderer builds
    Tx, Ty = Tx / k, Ty / k
    M = np.stack([Tx, Ty, Nl], 2)
    n = S[jj, ii]
    det = np.abs(np.linalg.det(M))
    q = np.where((det > 0.08)[:, None], np.linalg.solve(M + np.eye(3) * 1e-6, n[..., None])[..., 0], [0, 0, 1.0])
    q[:, 2] = np.maximum(q[:, 2], 0.2)
    q = unit(q)
    q[:, :2] = np.clip(q[:, :2], -0.85, 0.85)
    TN = np.zeros((H, W, 3))
    TN[..., 2] = 1
    TN[jj, ii] = unit(q)
    np.savez(os.path.join(WORK, "peaks.npz"), V=V, N=N, U=U, T=T, C=(C * 255 + 0.5).astype(np.uint8), M=((TN * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8))
    from PIL import Image
    Image.fromarray((C * 255).astype(np.uint8)).save(os.path.join(SHOTS, "sheet_peaks.jpg"), quality=88)
    print("peaks: %d triangles, %.1f s" % (len(T), time.time() - t0))


if __name__ == "__main__":
    build()
