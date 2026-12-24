"""Tools for making figures from code: curves, distance volumes, draped cloth, charts, baking, pictures, GLB files.

Plain numpy and numba, no Blender needed. Blender axes: metres, Z up, a figure faces -Y, its left is +X.
"""
import os
import sys
import math
import json
import struct

for _k, _v in (("NUMBA_NUM_THREADS", "6"), ("OPENBLAS_NUM_THREADS", "4"), ("OMP_NUM_THREADS", "4")):
    os.environ.setdefault(_k, _v)
import numpy as np
from numba import njit, prange

HERE = os.path.dirname(os.path.abspath(__file__))
TAU = math.tau
pi = math.pi
f4 = np.float32


# ---------------------------------------------------------------- small maths

def V(*a):
    return np.array(a, float)


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def dot(a, b):
    return (a * b).sum(-1)


def sstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


def bump(x, c, w):
    """1 at c, 0 beyond c +- w, smooth."""
    t = np.clip(1 - np.abs((np.asarray(x, float) - c) / w), 0, 1)
    return t * t * (3 - 2 * t)


def gauss(x, c, w):
    return np.exp(-((np.asarray(x, float) - c) / w) ** 2)


def wrap(a):
    return (np.asarray(a) + pi) % TAU - pi


def pchip(xp, yp):
    """Monotone cubic through the points; returns a function."""
    xp, yp = np.asarray(xp, float), np.asarray(yp, float)
    one = yp.ndim == 1
    if one:
        yp = yp[:, None]
    h = np.diff(xp)[:, None]
    d = np.diff(yp, axis=0) / h
    m = np.zeros_like(yp)
    m[0], m[-1] = d[0], d[-1]
    if len(xp) > 2:
        w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
        with np.errstate(all="ignore"):
            hm = (w1 + w2) / (w1 / d[:-1] + w2 / d[1:])
        m[1:-1] = np.where(d[:-1] * d[1:] > 0, hm, 0)

    def f(x):
        x = np.asarray(x, float)
        sh = x.shape
        x = x.ravel()
        i = np.clip(np.searchsorted(xp, x, side="right") - 1, 0, len(xp) - 2)
        t = np.clip((x - xp[i]) / (xp[i + 1] - xp[i]), 0, 1)[:, None]
        H = h[i]
        y = ((2 * t**3 - 3 * t**2 + 1) * yp[i] + (t**3 - 2 * t**2 + t) * H * m[i] + (-2 * t**3 + 3 * t**2) * yp[i + 1] + (t**3 - t**2) * H * m[i + 1])
        return y.reshape(sh) if one else y.reshape(sh + (yp.shape[1],))
    return f


def cubic(xp, yp, closed=False):
    """C2 cubic spline (natural or periodic) through points of any dimension; returns a function."""
    xp, yp = np.asarray(xp, float), np.asarray(yp, float)
    one = yp.ndim == 1
    if one:
        yp = yp[:, None]
    n = len(xp)
    h = np.diff(xp)
    A, r = np.zeros((n, n)), np.zeros_like(yp)
    d = np.diff(yp, axis=0) / h[:, None]
    for i in range(1, n - 1):
        A[i, i - 1], A[i, i], A[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        r[i] = 6 * (d[i] - d[i - 1])
    if closed:
        A[0, 0], A[0, -1] = 1, -1
        A[-1, 0], A[-1, 1] = 2 * h[0], h[0]
        A[-1, -2], A[-1, -1] = h[-1], 2 * h[-1]
        r[-1] = 6 * (d[0] - d[-1])
    else:
        A[0, 0] = A[-1, -1] = 1
    M = np.linalg.solve(A, r)

    def f(x):
        x = np.asarray(x, float)
        sh = x.shape
        x = x.ravel()
        i = np.clip(np.searchsorted(xp, x, side="right") - 1, 0, n - 2)
        H = h[i][:, None]
        a = ((xp[i + 1] - x)[:, None]) / H
        b = 1 - a
        y = a * yp[i] + b * yp[i + 1] + ((a**3 - a) * M[i] + (b**3 - b) * M[i + 1]) * H * H / 6
        return y.reshape(sh) if one else y.reshape(sh + (yp.shape[1],))
    return f


class Waves:
    """Smooth pseudo noise from a handful of sines, about -1..1."""

    def __init__(s, seed, scale=1.0, dim=3, n=9, out=1):
        r = np.random.default_rng(seed)
        k = r.normal(size=(out, n, dim))
        s.k = k / np.linalg.norm(k, axis=-1, keepdims=True) * r.uniform(0.6, 1.7, (out, n, 1)) * TAU / scale
        s.p = r.uniform(0, TAU, (out, n))
        s.a = 1.35 / math.sqrt(n)

    def __call__(s, P):
        P = np.asarray(P, float)
        o = [np.sin(P @ s.k[j].T + s.p[j]).sum(-1) * s.a for j in range(len(s.k))]
        return o[0] if len(o) == 1 else np.stack(o, -1)


class Curve:
    """Spline through points with arc-length parameter s in 0..1."""

    def __init__(s, pts, closed=False, n=800):
        pts = np.asarray(pts, float)
        P = np.vstack([pts, pts[:1]]) if closed else pts
        t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) ** 0.75)])
        f = cubic(t, P, closed)
        u = np.linspace(0, t[-1], n + 1)
        s.Q = f(u)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(s.Q, axis=0), axis=1))])
        s.len, s.S, s.closed = L[-1], L / L[-1], closed
        s.knots = np.interp(t, u, s.S)

    def at(s, x):
        x = np.asarray(x, float)
        x = x % 1.0 if s.closed else np.clip(x, 0, 1)
        return np.stack([np.interp(x, s.S, s.Q[:, k]) for k in range(3)], -1)

    def tan(s, x, e=0.004):
        x = np.asarray(x, float)
        if s.closed:
            return unit(s.at(x + e) - s.at(x - e))
        return unit(s.at(np.clip(x + e, 0, 1)) - s.at(np.clip(x - e, 0, 1)))

    def frames(s, x, up):
        """T, N, B along x (sorted); N starts nearest to `up` and is carried without twist."""
        x = np.asarray(x, float)
        fine = np.unique(np.concatenate([x, np.linspace(x.min(), x.max(), 160)]))
        T = s.tan(fine)
        N = np.zeros_like(T)
        up = np.asarray(up, float)
        N[0] = unit(up - T[0] * (up @ T[0]))
        for i in range(1, len(fine)):
            v = N[i - 1]
            a = np.cross(T[i - 1], T[i])
            c = float(np.clip(T[i - 1] @ T[i], -1, 1))
            if np.linalg.norm(a) > 1e-9:
                v = v * c + np.cross(a, v) + a * (a @ v) / (1 + c)
            N[i] = unit(v - T[i] * (v @ T[i]))
        if s.closed and abs(x.max() - x.min() - 1) < 1e-6:
            a, b = N[-1], N[0]
            ang = math.atan2(np.cross(a, b) @ T[0], a @ b)
            w = (fine - fine[0]) / (fine[-1] - fine[0]) * ang
            N = N * np.cos(w)[:, None] + np.cross(T, N) * np.sin(w)[:, None]
        i = np.clip(np.searchsorted(fine, x), 0, len(fine) - 1)
        T, N = T[i], N[i]
        return T, N, np.cross(T, N)

    def nearest(s, P):
        """Parameter and distance of the nearest place on the curve."""
        from scipy.spatial import cKDTree
        d, i = cKDTree(s.Q).query(P)
        return s.S[i], d


def rot(ax, a):
    """Rotation matrix by a radians round axis ax."""
    x, y, z = unit(ax)
    c, s = math.cos(a), math.sin(a)
    C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s], [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


# ---------------------------------------------------------------- noise

@njit(cache=True)
def _h(i, j, k, s):
    h = (i * 73856093) ^ (j * 19349663) ^ (k * 83492791) ^ (s * 2654435761)
    h = (h ^ ((h >> 13) & 0x7ffffffff)) * 1274126177
    h = h ^ ((h >> 16) & 0xffffffffff)
    return (h & 0xffffff) / 16777215.0


@njit(cache=True, fastmath=True)
def _v3(x, y, z, s):
    i, j, k = int(math.floor(x)), int(math.floor(y)), int(math.floor(z))
    f, g, h = x - i, y - j, z - k
    f = f * f * f * (f * (f * 6 - 15) + 10)
    g = g * g * g * (g * (g * 6 - 15) + 10)
    h = h * h * h * (h * (h * 6 - 15) + 10)
    r = 0.0
    for a in range(2):
        wa = f if a else 1 - f
        for b in range(2):
            wb = wa * (g if b else 1 - g)
            r += wb * ((1 - h) * _h(i + a, j + b, k, s) + h * _h(i + a, j + b, k + 1, s))
    return r * 2 - 1


@njit(cache=True, parallel=True, fastmath=True)
def _fbm(P, fx, fy, fz, octaves, seed, gain):
    n = len(P)
    o = np.empty(n, np.float32)
    for q in prange(n):
        a, t, w, m = 1.0, 0.0, 0.0, 1.0
        for k in range(octaves):
            t += a * _v3(P[q, 0] * fx * m + 17.3 * k + 0.37, P[q, 1] * fy * m - 9.1 * k + 0.61, P[q, 2] * fz * m + 5.7 * k + 0.13, seed + k * 101)
            w += a
            a *= gain
            m *= 2.07
        o[q] = t / w * 1.35
    return o


def noise(P, f, octaves=3, seed=0, gain=0.5):
    """Smooth noise about -1..1 at places P (n, 2 or 3). f: waves per metre, one number or one per axis."""
    P = np.asarray(P, np.float32)
    if P.shape[1] == 2:
        P = np.concatenate([P, np.zeros((len(P), 1), np.float32)], 1)
    f = np.broadcast_to(np.asarray(f, float), (3,))
    return _fbm(np.ascontiguousarray(P), float(f[0]), float(f[1]), float(f[2]), octaves, seed, gain)


@njit(cache=True, parallel=True, fastmath=True)
def cells(U, jitter, seed):
    """Cell noise in units of cells: distance to the nearest and the second point, offset to the nearest, its random number."""
    n = len(U)
    o = np.empty((n, 5), np.float32)
    for q in prange(n):
        x, y = U[q, 0], U[q, 1]
        i, j = int(math.floor(x)), int(math.floor(y))
        b1, b2, bx, by, br = 1e9, 1e9, 0.0, 0.0, 0.0
        for a in range(-1, 2):
            for b in range(-1, 2):
                cx = i + a + 0.5 + jitter * (_h(i + a, j + b, 1, seed) - 0.5)
                cy = j + b + 0.5 + jitter * (_h(i + a, j + b, 2, seed) - 0.5)
                d = (x - cx) ** 2 + (y - cy) ** 2
                if d < b1:
                    b2, b1, bx, by, br = b1, d, x - cx, y - cy, _h(i + a, j + b, 3, seed)
                elif d < b2:
                    b2 = d
        o[q, 0], o[q, 1], o[q, 2], o[q, 3], o[q, 4] = math.sqrt(b1), math.sqrt(b2), bx, by, br
    return o


@njit(cache=True)
def pick(i, j, k, seed):
    """Random number 0..1 for whole numbers (arrays)."""
    o = np.empty(len(i), np.float32)
    for q in range(len(i)):
        o[q] = _h(i[q], j[q], k, seed)
    return o


# ---------------------------------------------------------------- signed distances

def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def _loc(P, c, R):
    d = [P[k] - c[k] for k in range(3)]
    if R is not None:
        d = [d[0] * R[i][0] + d[1] * R[i][1] + d[2] * R[i][2] for i in range(3)]
    return d


def sd_ball(P, c, r):
    return np.sqrt(sum((P[k] - c[k]) ** 2 for k in range(3))) - r


def sd_ell(P, c, r, R=None):
    """Ellipsoid; R rows are its axes."""
    d = _loc(P, c, R)
    k0 = np.sqrt(sum((d[k] / r[k]) ** 2 for k in range(3)))
    k1 = np.sqrt(sum((d[k] / (r[k] * r[k])) ** 2 for k in range(3)))
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


def sd_cone(P, a, b, ra, rb):
    """Capsule whose radius changes from ra to rb."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ab = b - a
    t = np.clip(sum((P[k] - a[k]) * ab[k] for k in range(3)) / max(ab @ ab, 1e-12), 0, 1)
    return np.sqrt(sum((P[k] - a[k] - ab[k] * t) ** 2 for k in range(3))) - (ra + (rb - ra) * t)


def sd_flat(P, a, b, ra, rb, n, q):
    """Capsule with a flattened section: n is the thin direction, q < 1 how thin."""
    a, b, n = np.asarray(a, float), np.asarray(b, float), unit(n)
    ab = b - a
    t = np.clip(sum((P[k] - a[k]) * ab[k] for k in range(3)) / max(ab @ ab, 1e-12), 0, 1)
    d = [P[k] - a[k] - ab[k] * t for k in range(3)]
    z = sum(d[k] * n[k] for k in range(3))
    r2 = sum(d[k] ** 2 for k in range(3)) - z * z
    r = ra + (rb - ra) * t
    k0 = np.sqrt(np.maximum(r2, 0) / r**2 + (z / (r * q)) ** 2)
    k1 = np.sqrt(np.maximum(r2, 0) / r**4 + (z / (r * q) ** 2) ** 2)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


def sd_box(P, c, h, r, R=None):
    d = _loc(P, c, R)
    q = [np.abs(d[k]) - (h[k] - r) for k in range(3)]
    o = np.sqrt(sum(np.maximum(q[k], 0) ** 2 for k in range(3)))
    return o + np.minimum(np.maximum(q[0], np.maximum(q[1], q[2])), 0) - r


def sd_torus(P, c, R, a, b, r):
    """Ring: a, b radii along the first two rows of R, r thickness."""
    d = _loc(P, c, R)
    ph = np.arctan2(d[1] / b, d[0] / a)
    x, y = a * np.cos(ph), b * np.sin(ph)
    return np.sqrt((d[0] - x) ** 2 + (d[1] - y) ** 2 + d[2] ** 2) - r


@njit(cache=True, parallel=True, fastmath=True)
def _limb(D, lo, h, A, r, k, pad, both):
    """Smooth union of the grid with a string of capsules through A; both: also mirrored."""
    n = len(A) - 1
    a0, a1 = np.empty(3), np.empty(3)
    for c in range(3):
        a0[c], a1[c] = A[:, c].min() - r.max() - pad, A[:, c].max() + r.max() + pad
    for x in prange(D.shape[0]):
        px = lo[0] + h * x
        for sg in range(2 if both else 1):
            qx = -px if sg else px
            if qx < a0[0] or qx > a1[0] or (both and qx < 0):
                continue
            for y in range(D.shape[1]):
                py = lo[1] + h * y
                if py < a0[1] or py > a1[1]:
                    continue
                for z in range(D.shape[2]):
                    pz = lo[2] + h * z
                    if pz < a0[2] or pz > a1[2]:
                        continue
                    best = 1e9
                    for i in range(n):
                        dx, dy, dz = A[i + 1, 0] - A[i, 0], A[i + 1, 1] - A[i, 1], A[i + 1, 2] - A[i, 2]
                        ex, ey, ez = qx - A[i, 0], py - A[i, 1], pz - A[i, 2]
                        t = (ex * dx + ey * dy + ez * dz) / (dx * dx + dy * dy + dz * dz + 1e-14)
                        t = 0.0 if t < 0 else (1.0 if t > 1 else t)
                        d = math.sqrt((ex - dx * t) ** 2 + (ey - dy * t) ** 2 + (ez - dz * t) ** 2) - (r[i] + (r[i + 1] - r[i]) * t)
                        if d < best:
                            best = d
                    o = D[x, y, z]
                    e = k - abs(o - best)
                    D[x, y, z] = min(o, best) - (e * e / (4 * k) if e > 0 else 0.0)


@njit(cache=True, parallel=True, fastmath=True)
def _tri(D, lo, h, X, o):
    """Value and slope of the grid at places X."""
    nx, ny, nz = D.shape
    for q in prange(len(X)):
        a, b, c = (X[q, 0] - lo[0]) / h, (X[q, 1] - lo[1]) / h, (X[q, 2] - lo[2]) / h
        a, b, c = min(max(a, 0.0), nx - 1.001), min(max(b, 0.0), ny - 1.001), min(max(c, 0.0), nz - 1.001)
        i, j, k = int(a), int(b), int(c)
        f, g, e = a - i, b - j, c - k
        v000, v001, v010, v011 = D[i, j, k], D[i, j, k + 1], D[i, j + 1, k], D[i, j + 1, k + 1]
        v100, v101, v110, v111 = D[i + 1, j, k], D[i + 1, j, k + 1], D[i + 1, j + 1, k], D[i + 1, j + 1, k + 1]
        x00, x01, x10, x11 = v000 + (v100 - v000) * f, v001 + (v101 - v001) * f, v010 + (v110 - v010) * f, v011 + (v111 - v011) * f
        y0, y1 = x00 + (x10 - x00) * g, x01 + (x11 - x01) * g
        o[q, 0] = y0 + (y1 - y0) * e
        o[q, 1] = (((v100 - v000) * (1 - g) + (v110 - v010) * g) * (1 - e) + ((v101 - v001) * (1 - g) + (v111 - v011) * g) * e) / h
        o[q, 2] = ((x10 - x00) * (1 - e) + (x11 - x01) * e) / h
        o[q, 3] = (y1 - y0) / h


class Vol:
    """A dense signed distance grid: negative inside."""

    def __init__(s, lo, hi, h, far=0.05):
        s.lo, s.h = np.asarray(lo, float), float(h)
        s.n = np.ceil((np.asarray(hi, float) - s.lo) / h).astype(int) + 1
        s.D = np.full(s.n, far, np.float32)

    def box(s, lo, hi):
        a = np.clip(np.floor((np.asarray(lo, float) - s.lo) / s.h).astype(int), 0, s.n - 1)
        b = np.clip(np.ceil((np.asarray(hi, float) - s.lo) / s.h).astype(int) + 1, 1, s.n)
        ax = [(s.lo[k] + s.h * np.arange(a[k], b[k])).astype(np.float32) for k in range(3)]
        return tuple(slice(a[k], b[k]) for k in range(3)), (ax[0][:, None, None], ax[1][None, :, None], ax[2][None, None, :])

    def _go(s, f, lo, hi):
        if lo is None:
            lo, hi = s.lo, s.lo + s.h * (s.n - 1)
        sl, P = s.box(lo, hi)
        return sl, np.asarray(f(P), np.float32)

    def add(s, f, k=0.0, lo=None, hi=None):
        sl, d = s._go(f, lo, hi)
        s.D[sl] = smin(s.D[sl], d, k)
        return s

    def limb(s, A, r, k=0.0, both=False):
        """Add a string of capsules through the points A with radii r; both: on both sides of the body."""
        s.D = np.ascontiguousarray(s.D)
        _limb(s.D, s.lo, s.h, np.asarray(A, float), np.asarray(r, float), float(k), float(k) + 0.05, both)
        return s

    def cut(s, f, k=0.0, lo=None, hi=None):
        sl, d = s._go(f, lo, hi)
        s.D[sl] = -smin(-s.D[sl], d, k)
        return s

    def keep(s, f, k=0.0, lo=None, hi=None):
        sl, d = s._go(f, lo, hi)
        s.D[sl] = -smin(-s.D[sl], -d, k)
        return s

    def push(s, f, lo=None, hi=None):
        """Displace: positive values swell the surface."""
        sl, d = s._go(f, lo, hi)
        s.D[sl] -= d
        return s

    def blur(s, n=1):
        for _ in range(n):
            for ax in range(3):
                D = s.D
                a = np.concatenate([D.take([0], ax), D.take(range(D.shape[ax] - 1), ax)], ax)
                b = np.concatenate([D.take(range(1, D.shape[ax]), ax), D.take([-1], ax)], ax)
                s.D = (a + 2 * D + b) * 0.25
        return s

    def look(s, X):
        """(n, 4): value and slope."""
        X = np.ascontiguousarray(np.asarray(X, float).reshape(-1, 3))
        o = np.empty((len(X), 4))
        _tri(np.ascontiguousarray(s.D), s.lo, s.h, X, o)
        return o

    def sample(s, X):
        X = np.asarray(X, float)
        return s.look(X)[:, 0].reshape(X.shape[:-1])

    def grad(s, X, e=None):
        X = np.asarray(X, float)
        e = e or s.h
        g = [s.sample(X + e * np.eye(3)[k]) - s.sample(X - e * np.eye(3)[k]) for k in range(3)]
        return unit(np.stack(g, -1))

    def snap(s, X, it=3, iso=0.0):
        X = np.asarray(X, float)
        for _ in range(it):
            q = s.look(X)
            g = np.maximum(np.linalg.norm(q[:, 1:], axis=1), 0.2)
            X = X - q[:, 1:] * (np.clip((q[:, 0] - iso) / g, -2 * s.h, 2 * s.h) / g)[:, None]
        return X

    def quads(s):
        """Mesh of the zero surface, faces outwards."""
        p, q = surface_nets(np.ascontiguousarray(s.D, np.float32))
        return p * s.h + s.lo, q.astype(np.int64)

    def true(s, far=0.06):
        """Make the values real distances (the surface stays where it is)."""
        s.D = _redistance(np.ascontiguousarray(s.D, np.float32), s.h, far)
        return s

    def copy(s):
        q = Vol.__new__(Vol)
        q.lo, q.h, q.n, q.D = s.lo.copy(), s.h, s.n.copy(), s.D.copy()
        return q


@njit(cache=True, fastmath=True)
def _redistance(D, h, far):
    """Fast sweeping: |slope| = 1 away from the zero surface."""
    nx, ny, nz = D.shape
    U = np.full((nx, ny, nz), far, np.float32)
    fix = np.zeros((nx, ny, nz), np.bool_)
    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                d = D[i, j, k]
                s2 = 0.0
                for ax in range(3):
                    n = (nx, ny, nz)[ax]
                    q = (i, j, k)[ax]
                    m = 1e9
                    for sg in (-1, 1):
                        if 0 <= q + sg < n:
                            e = D[i + (sg if ax == 0 else 0), j + (sg if ax == 1 else 0), k + (sg if ax == 2 else 0)]
                            if (e < 0) != (d < 0):
                                m = min(m, h * abs(d) / (abs(d) + abs(e) + 1e-12))
                    if m < 1e8:
                        s2 += 1 / max(m, 1e-7) ** 2
                if s2 > 0:
                    U[i, j, k] = 1 / math.sqrt(s2)
                    fix[i, j, k] = True
    for sweep in range(8):
        r = [range(n) if (sweep >> b) & 1 else range(n - 1, -1, -1) for b, n in ((0, nx), (1, ny), (2, nz))]
        for i in r[0]:
            for j in r[1]:
                for k in r[2]:
                    if fix[i, j, k]:
                        continue
                    a = min(U[i - 1, j, k] if i > 0 else far, U[i + 1, j, k] if i < nx - 1 else far)
                    b = min(U[i, j - 1, k] if j > 0 else far, U[i, j + 1, k] if j < ny - 1 else far)
                    c = min(U[i, j, k - 1] if k > 0 else far, U[i, j, k + 1] if k < nz - 1 else far)
                    if a > b:
                        a, b = b, a
                    if b > c:
                        b, c = c, b
                    if a > b:
                        a, b = b, a
                    x = a + h
                    if x > b:
                        t = 2 * h * h - (a - b) ** 2
                        x = 0.5 * (a + b + math.sqrt(max(t, 0.0)))
                        if x > c:
                            t = (a + b + c) ** 2 - 3 * (a * a + b * b + c * c - h * h)
                            x = (a + b + c + math.sqrt(max(t, 0.0))) / 3
                    if x < U[i, j, k]:
                        U[i, j, k] = x
    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                if D[i, j, k] < 0:
                    U[i, j, k] = -U[i, j, k]
    return U


@njit(cache=True)
def surface_nets(D):
    """Quads of the zero surface of D (index space). Outside is positive; faces look outwards."""
    nx, ny, nz = D.shape
    idx = -np.ones((nx, ny, nz), np.int32)
    n = 0
    for i in range(nx - 1):
        for j in range(ny - 1):
            for k in range(nz - 1):
                s = 0
                for a in range(2):
                    for b in range(2):
                        for c in range(2):
                            s += D[i + a, j + b, k + c] < 0
                if 0 < s < 8:
                    idx[i, j, k] = n
                    n += 1
    P = np.empty((n, 3), np.float64)
    for i in range(nx - 1):
        for j in range(ny - 1):
            for k in range(nz - 1):
                q = idx[i, j, k]
                if q < 0:
                    continue
                sx = sy = sz = 0.0
                m = 0
                for a in range(2):
                    for b in range(2):
                        u, v = D[i, j + a, k + b], D[i + 1, j + a, k + b]
                        if (u < 0) != (v < 0):
                            sx += u / (u - v)
                            sy += a
                            sz += b
                            m += 1
                        u, v = D[i + a, j, k + b], D[i + a, j + 1, k + b]
                        if (u < 0) != (v < 0):
                            sx += a
                            sy += u / (u - v)
                            sz += b
                            m += 1
                        u, v = D[i + a, j + b, k], D[i + a, j + b, k + 1]
                        if (u < 0) != (v < 0):
                            sx += a
                            sy += b
                            sz += u / (u - v)
                            m += 1
                P[q, 0], P[q, 1], P[q, 2] = i + sx / m, j + sy / m, k + sz / m
    f = 0
    F = np.empty((3 * n + 8, 4), np.int32)
    for i in range(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                a = D[i, j, k] < 0
                if a != (D[i + 1, j, k] < 0):
                    q = (idx[i, j - 1, k - 1], idx[i, j, k - 1], idx[i, j, k], idx[i, j - 1, k])
                    F[f, 0], F[f, 1], F[f, 2], F[f, 3] = q if a else (q[3], q[2], q[1], q[0])
                    f += 1
                if a != (D[i, j + 1, k] < 0):
                    q = (idx[i - 1, j, k - 1], idx[i - 1, j, k], idx[i, j, k], idx[i, j, k - 1])
                    F[f, 0], F[f, 1], F[f, 2], F[f, 3] = q if a else (q[3], q[2], q[1], q[0])
                    f += 1
                if a != (D[i, j, k + 1] < 0):
                    q = (idx[i - 1, j - 1, k], idx[i, j - 1, k], idx[i, j, k], idx[i - 1, j, k])
                    F[f, 0], F[f, 1], F[f, 2], F[f, 3] = q if a else (q[3], q[2], q[1], q[0])
                    f += 1
    return P, F[:f]


# ---------------------------------------------------------------- tufts of fur and hair

@njit(cache=True, fastmath=True)
def _tuft_d(px, py, pz, P, W, N, rw, rn):
    """Distance to one tuft, place along it (0..1), offset across (-1..1) and above."""
    best, bt, bx, by = 1e9, 0.0, 0.0, 0.0
    K = P.shape[0]
    for i in range(K - 1):
        ax, ay, az = P[i, 0], P[i, 1], P[i, 2]
        dx, dy, dz = P[i + 1, 0] - ax, P[i + 1, 1] - ay, P[i + 1, 2] - az
        l2 = dx * dx + dy * dy + dz * dz + 1e-14
        t = ((px - ax) * dx + (py - ay) * dy + (pz - az) * dz) / l2
        t = 0.0 if t < 0 else (1.0 if t > 1 else t)
        qx, qy, qz = px - ax - dx * t, py - ay - dy * t, pz - az - dz * t
        wx, wy, wz = W[i, 0] + W[i + 1, 0], W[i, 1] + W[i + 1, 1], W[i, 2] + W[i + 1, 2]
        nx, ny, nz = N[i, 0] + N[i + 1, 0], N[i, 1] + N[i + 1, 1], N[i, 2] + N[i + 1, 2]
        lw, ln, ll = math.sqrt(wx * wx + wy * wy + wz * wz) + 1e-14, math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-14, math.sqrt(l2)
        a, b = rw[i] + (rw[i + 1] - rw[i]) * t, rn[i] + (rn[i + 1] - rn[i]) * t
        x, y, z = (qx * wx + qy * wy + qz * wz) / lw, (qx * nx + qy * ny + qz * nz) / ln, (qx * dx + qy * dy + qz * dz) / ll
        k0 = math.sqrt((x / a) ** 2 + (y / b) ** 2 + (z / b) ** 2)
        k1 = math.sqrt((x / (a * a)) ** 2 + (y / (b * b)) ** 2 + (z / (b * b)) ** 2)
        d = k0 * (k0 - 1) / max(k1, 1e-9)
        if d < best:
            best, bt, bx, by = d, (i + t) / (K - 1), x / a, y / b
    return best, bt, bx, by


@njit(cache=True, parallel=True, fastmath=True)
def _add_tufts(D, lo, h, P, W, N, rw, rn, k, pad):
    n = P.shape[0]
    a, b = np.empty((n, 3), np.int64), np.empty((n, 3), np.int64)
    for i in range(n):
        r = rw[i].max() + pad
        for c in range(3):
            a[i, c] = max(0, int(math.floor((P[i, :, c].min() - r - lo[c]) / h)))
            b[i, c] = min(D.shape[c], int(math.ceil((P[i, :, c].max() + r - lo[c]) / h)) + 1)
    for x in prange(D.shape[0]):
        px = lo[0] + h * x
        for i in range(n):
            if x < a[i, 0] or x >= b[i, 0]:
                continue
            for y in range(a[i, 1], b[i, 1]):
                for z in range(a[i, 2], b[i, 2]):
                    d = _tuft_d(px, lo[1] + h * y, lo[2] + h * z, P[i], W[i], N[i], rw[i], rn[i])[0]
                    o = D[x, y, z]
                    e = k - abs(o - d)
                    D[x, y, z] = min(o, d) - (e * e / (4 * k) if e > 0 else 0.0)


@njit(cache=True, parallel=True, fastmath=True)
def nearest_tuft(X, P, W, N, rw, rn):
    """For each place: which tuft it lies on, how far along, across and above, and how much farther the next one is."""
    m, n = X.shape[0], P.shape[0]
    o = np.empty((m, 5), np.float32)
    c, r = np.empty((n, 3)), np.empty(n)
    for i in range(n):
        for k in range(3):
            c[i, k] = P[i, :, k].mean()
        q = 0.0
        for j in range(P.shape[1]):
            q = max(q, math.sqrt((P[i, j, 0] - c[i, 0]) ** 2 + (P[i, j, 1] - c[i, 1]) ** 2 + (P[i, j, 2] - c[i, 2]) ** 2))
        r[i] = q + rw[i].max() + 0.02
    for a in prange(m):
        b1, b2, bi, bt, bx, by = 1e9, 1e9, 0, 0.0, 0.0, 0.0
        for i in range(n):
            if (X[a, 0] - c[i, 0]) ** 2 + (X[a, 1] - c[i, 1]) ** 2 + (X[a, 2] - c[i, 2]) ** 2 > r[i] ** 2:
                continue
            d, t, x, y = _tuft_d(X[a, 0], X[a, 1], X[a, 2], P[i], W[i], N[i], rw[i], rn[i])
            if d < b1:
                b2 = b1
                b1, bi, bt, bx, by = d, i, t, x, y
            elif d < b2:
                b2 = d
        o[a, 0], o[a, 1], o[a, 2], o[a, 3], o[a, 4] = bi, bt, bx, by, b2 - b1
    return o


_TW = pchip([0, 0.12, 0.34, 0.62, 0.84, 1.0], [0.62, 0.86, 1.0, 0.80, 0.42, 0.05])
_TN = pchip([0, 0.15, 0.40, 0.70, 0.90, 1.0], [0.70, 0.95, 1.0, 0.72, 0.36, 0.08])


class Tufts:
    """A set of thick pointed tufts, sculpted as one volume; the painter asks it which tuft a place lies on."""

    def __init__(s, K=9):
        s.K, s.P, s.W, s.N, s.rw, s.rn = K, [], [], [], [], []

    def add(s, base, flow, up, L, W, H, lift=0.10, curl=0.0, lean=0.0, sbend=0.0):
        """flow: where it points; up: away from the skin; curl lifts the tip, lean bends it sideways."""
        flow, up = unit(flow), np.asarray(up, float)
        up = unit(up - flow * (up @ flow))
        sd = np.cross(up, flow)
        t = np.linspace(0, 1, s.K)
        P = (np.asarray(base, float) + np.outer(t * L, flow) + np.outer(L * (lift * np.sin(pi * np.minimum(t * 1.05, 1)) + curl * t**2.2), up)
             + np.outer(L * (lean * t**1.8 + sbend * np.sin(TAU * t) * 0.5), sd))
        T = unit(np.gradient(P, axis=0))
        Wd = unit(sd - T * (T @ sd)[:, None])
        Nd = np.cross(T, Wd)
        Nd = np.where((Nd @ up)[:, None] < 0, -Nd, Nd)
        s.P.append(P), s.W.append(Wd), s.N.append(Nd)
        s.rw.append(np.maximum(_TW(t) * W / 2, 0.0016)), s.rn.append(np.maximum(_TN(t) * H / 2, 0.0014))
        return s

    def arrays(s):
        return tuple(np.stack(a).astype(float) for a in (s.P, s.W, s.N, s.rw, s.rn))

    def volume(s, h=0.0030, k=0.006, pad=0.014, lo=None, hi=None):
        P, W, N, rw, rn = s.arrays()
        r = rw.max() + pad
        a, b = P.min((0, 1)) - r, P.max((0, 1)) + r
        if lo is not None:
            a, b = np.minimum(a, lo), np.maximum(b, hi)
        v = Vol(a, b, h)
        _add_tufts(v.D, v.lo, v.h, P, W, N, rw, rn, k, pad)
        return v

    def find(s, X):
        return nearest_tuft(np.ascontiguousarray(X, np.float64), *s.arrays())


# ---------------------------------------------------------------- meshes

def split(F):
    """Quads to triangles."""
    F = np.asarray(F)
    return np.vstack([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]) if F.shape[1] == 4 else F


def split_short(P, F):
    """Quads to triangles along the shorter diagonal."""
    if F.shape[1] == 3:
        return F
    a = np.linalg.norm(P[F[:, 0]] - P[F[:, 2]], axis=1) <= np.linalg.norm(P[F[:, 1]] - P[F[:, 3]], axis=1)
    t1 = np.where(a[:, None], F[:, [0, 1, 2]], F[:, [0, 1, 3]])
    t2 = np.where(a[:, None], F[:, [0, 2, 3]], F[:, [1, 2, 3]])
    return np.vstack([t1, t2])


def keep_faces(P, F, m, *more):
    """Only the faces m; unused points go. Extra per-point arrays are cut the same way."""
    F = F[m]
    used = np.unique(F)
    mp = -np.ones(len(P), int)
    mp[used] = np.arange(len(used))
    return (P[used], mp[F]) + tuple(a[used] for a in more)


def trim(P, T, d, *more):
    """Cut a triangle mesh along d = 0 and keep the side where d > 0, with a clean edge. Per-point arrays in `more` come along."""
    d = np.where(np.abs(d) < 4e-4, 4e-4 * np.where(d < 0, -1, 1), d)
    s = d > 0
    n = s[T].sum(1)
    out = [T[n == 3]]
    q = T[(n == 1) | (n == 2)]
    k = np.where(s[q].sum(1) == 1, s[q].argmax(1), (~s[q]).argmax(1))                  # the corner that is alone
    i = np.arange(len(q))
    a, b, c = q[i, k], q[i, (k + 1) % 3], q[i, (k + 2) % 3]
    e = np.sort(np.vstack([np.stack([a, b], 1), np.stack([a, c], 1)]), 1)
    u, inv = np.unique(e, axis=0, return_inverse=True)
    inv = inv.ravel() + len(P)
    ab, ac = inv[:len(q)], inv[len(q):]
    t = (d[u[:, 0]] / (d[u[:, 0]] - d[u[:, 1]]))
    P2 = np.vstack([P, P[u[:, 0]] + (P[u[:, 1]] - P[u[:, 0]]) * t[:, None]])
    m2 = [np.concatenate([m, m[u[:, 0]] + (m[u[:, 1]] - m[u[:, 0]]) * (t if m.ndim == 1 else t[:, None])]) for m in more]
    inside = s[a]
    out += [np.stack([a, ab, ac], 1)[inside], np.stack([ab, b, c], 1)[~inside], np.stack([ab, c, ac], 1)[~inside]]
    F = np.vstack(out)
    return keep_faces(P2, F, np.ones(len(F), bool), *m2)


def edges(F):
    """Unique edges (a < b) and how many faces use each."""
    k = F.shape[1]
    e = np.sort(np.vstack([F[:, [i, (i + 1) % k]] for i in range(k)]), 1)
    return np.unique(e, axis=0, return_counts=True)


def link(F, n):
    """Neighbour averaging matrix of a mesh with n points."""
    from scipy import sparse
    e, _ = edges(F)
    A = sparse.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
    d = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
    return sparse.diags(1 / d) @ A


def even_out(P, F, vol, it=16, k=0.5, iso=0.0):
    """Slide points over the surface until they lie evenly."""
    A = link(F, len(P))
    e, c = edges(F)
    rim = np.zeros(len(P), bool)
    rim[e[c == 1].ravel()] = True
    for _ in range(it):
        Q = P + (A @ P - P) * k
        Q[rim] = P[rim]
        P = vol.snap(Q, 2, iso)
    return P


def loops(F):
    """Closed border loops of an open triangle mesh, in the direction of the faces."""
    e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    key = {(a, b) for a, b in e.tolist()}
    nxt = {a: b for a, b in key if (b, a) not in key}
    out = []
    while nxt:
        a, b = nxt.popitem()
        l = [a]
        while b != l[0] and b in nxt:
            l.append(b)
            b = nxt.pop(b)
        out.append(np.array(l))
    return sorted(out, key=lambda l: -len(l))


def pieces(F, n):
    """Label of the connected piece of every face."""
    from scipy import sparse
    from scipy.sparse.csgraph import connected_components
    e, _ = edges(F)
    A = sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n))
    return connected_components(A, directed=False)[1][F[:, 0]]


def face_normals(P, T):
    return np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])


def weld(P, tol=2e-5):
    """Index of the first vertex at each place."""
    k = np.round(P / tol).astype(np.int64)
    _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
    return inv.ravel(), len(first)


def smooth_normals(P, T, tol=2e-5):
    """Area weighted normals that ignore chart seams."""
    inv, n = weld(P, tol)
    fn = face_normals(P, T)
    A = np.stack([sum(np.bincount(inv[T[:, k]], fn[:, a], n) for k in range(3)) for a in range(3)], 1)
    return unit(A)[inv]


def curvature(P, T, N, tol=2e-5):
    """Mean bend in 1/m, positive on ridges, ignoring chart seams."""
    inv, n = weld(P, tol)
    e = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    a, b = e[:, 0], e[:, 1]
    d = P[a] - P[b]
    l2 = np.maximum((d * d).sum(1), 1e-10)
    s = np.bincount(inv[a], 2 * (N[a] * d).sum(1) / l2, n) + np.bincount(inv[b], -2 * (N[b] * d).sum(1) / l2, n)
    c = np.bincount(inv[a], minlength=n) + np.bincount(inv[b], minlength=n)
    return (s / np.maximum(c, 1))[inv]


@njit(cache=True, fastmath=True)
def _cost(Q, P, a, b, out):
    q0, q1, q2, q3, q4 = Q[a, 0] + Q[b, 0], Q[a, 1] + Q[b, 1], Q[a, 2] + Q[b, 2], Q[a, 3] + Q[b, 3], Q[a, 4] + Q[b, 4]
    q5, q6, q7, q8, q9 = Q[a, 5] + Q[b, 5], Q[a, 6] + Q[b, 6], Q[a, 7] + Q[b, 7], Q[a, 8] + Q[b, 8], Q[a, 9] + Q[b, 9]
    c00, c01, c02 = q4 * q7 - q5 * q5, q2 * q5 - q1 * q7, q1 * q5 - q2 * q4
    det = q0 * c00 + q1 * c01 + q2 * c02
    mx, my, mz = (P[a, 0] + P[b, 0]) / 2, (P[a, 1] + P[b, 1]) / 2, (P[a, 2] + P[b, 2]) / 2
    ex, ey, ez = P[a, 0] - P[b, 0], P[a, 1] - P[b, 1], P[a, 2] - P[b, 2]
    l2 = ex * ex + ey * ey + ez * ez
    x, y, z = mx, my, mz
    tr = q0 + q4 + q7
    if det > 1e-5 * tr * tr * tr:
        c11, c12, c22 = q0 * q7 - q2 * q2, q1 * q2 - q0 * q5, q0 * q4 - q1 * q1
        x = -(c00 * q3 + c01 * q6 + c02 * q8) / det
        y = -(c01 * q3 + c11 * q6 + c12 * q8) / det
        z = -(c02 * q3 + c12 * q6 + c22 * q8) / det
        if (x - mx) ** 2 + (y - my) ** 2 + (z - mz) ** 2 > 2.2 * l2:
            x, y, z = mx, my, mz
    out[0], out[1], out[2] = x, y, z
    e = (q0 * x * x + 2 * q1 * x * y + 2 * q2 * x * z + 2 * q3 * x + q4 * y * y + 2 * q5 * y * z + 2 * q6 * y + q7 * z * z + 2 * q8 * z + q9)
    return max(e, 0.0), l2


@njit(cache=True)
def _push(hc, ha, hb, hs, n, c, a, b, s):
    i = n
    while i > 0:
        p = (i - 1) >> 1
        if hc[p] <= c:
            break
        hc[i], ha[i], hb[i], hs[i] = hc[p], ha[p], hb[p], hs[p]
        i = p
    hc[i], ha[i], hb[i], hs[i] = c, a, b, s
    return n + 1


@njit(cache=True)
def _pop(hc, ha, hb, hs, n):
    c, a, b, s = hc[0], ha[0], hb[0], hs[0]
    n -= 1
    C, A, B, S = hc[n], ha[n], hb[n], hs[n]
    i = 0
    while True:
        l = 2 * i + 1
        if l >= n:
            break
        if l + 1 < n and hc[l + 1] < hc[l]:
            l += 1
        if hc[l] >= C:
            break
        hc[i], ha[i], hb[i], hs[i] = hc[l], ha[l], hb[l], hs[l]
        i = l
    hc[i], ha[i], hb[i], hs[i] = C, A, B, S
    return c, a, b, s, n


@njit(cache=True)
def _thin(P, T, W, target, even, wall):
    """Collapse edges until about `target` triangles are left. W: how much each point matters.
    `even` > 0 favours well shaped triangles, `wall` holds open borders in place."""
    P = P.copy()
    T = T.copy()
    nv, nt = len(P), len(T)
    Q = np.zeros((nv, 10))
    head = -np.ones(nv, np.int64)
    tail = -np.ones(nv, np.int64)
    nxt = -np.ones(3 * nt, np.int64)
    dead = np.zeros(nt, np.bool_)
    gone = np.zeros(nv, np.bool_)
    stamp = np.zeros(nv, np.int64)
    for t in range(nt):
        a, b, c = T[t]
        ux, uy, uz = P[b, 0] - P[a, 0], P[b, 1] - P[a, 1], P[b, 2] - P[a, 2]
        wx, wy, wz = P[c, 0] - P[a, 0], P[c, 1] - P[a, 1], P[c, 2] - P[a, 2]
        nx, ny, nz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
        l = max(math.sqrt(nx * nx + ny * ny + nz * nz), 1e-16)
        nx, ny, nz = nx / l, ny / l, nz / l
        d = -(nx * P[a, 0] + ny * P[a, 1] + nz * P[a, 2])
        for k in range(3):
            v = T[t, k]
            w = l * 0.5 * W[v]
            Q[v, 0] += w * nx * nx
            Q[v, 1] += w * nx * ny
            Q[v, 2] += w * nx * nz
            Q[v, 3] += w * nx * d
            Q[v, 4] += w * ny * ny
            Q[v, 5] += w * ny * nz
            Q[v, 6] += w * ny * d
            Q[v, 7] += w * nz * nz
            Q[v, 8] += w * nz * d
            Q[v, 9] += w * d * d
            q = 3 * t + k
            if head[v] < 0:
                head[v] = q
            else:
                nxt[tail[v]] = q
            tail[v] = q
    mark = np.zeros(nv, np.int64)
    tick = 1
    cap = 64 * nv + 1024
    hc = np.empty(cap)
    ha = np.empty(cap, np.int64)
    hb = np.empty(cap, np.int64)
    hs = np.empty(cap, np.int64)
    n = 0
    pos = np.empty(3)
    for t in range(nt):
        for k in range(3):
            a, b = T[t, k], T[t, (k + 1) % 3]
            cnt = 0
            q = head[a]
            while q >= 0:
                f = q // 3
                if T[f, 0] == b or T[f, 1] == b or T[f, 2] == b:
                    cnt += 1
                q = nxt[q]
            if cnt == 1:
                c = T[t, (k + 2) % 3]
                ux, uy, uz = P[b, 0] - P[a, 0], P[b, 1] - P[a, 1], P[b, 2] - P[a, 2]
                wx, wy, wz = P[c, 0] - P[a, 0], P[c, 1] - P[a, 1], P[c, 2] - P[a, 2]
                nx, ny, nz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
                mx, my, mz = ny * uz - nz * uy, nz * ux - nx * uz, nx * uy - ny * ux
                l = math.sqrt(mx * mx + my * my + mz * mz) + 1e-18
                mx, my, mz = mx / l, my / l, mz / l
                d = -(mx * P[a, 0] + my * P[a, 1] + mz * P[a, 2])
                w = wall * (ux * ux + uy * uy + uz * uz)
                for v in (a, b):
                    Q[v, 0] += w * mx * mx
                    Q[v, 1] += w * mx * my
                    Q[v, 2] += w * mx * mz
                    Q[v, 3] += w * mx * d
                    Q[v, 4] += w * my * my
                    Q[v, 5] += w * my * mz
                    Q[v, 6] += w * my * d
                    Q[v, 7] += w * mz * mz
                    Q[v, 8] += w * mz * d
                    Q[v, 9] += w * d * d
    for t in range(nt):
        for k in range(3):
            a, b = T[t, k], T[t, (k + 1) % 3]
            if a > b:
                twin = False
                q = head[a]
                while q >= 0:
                    f = q // 3
                    if f != t and (T[f, 0] == b or T[f, 1] == b or T[f, 2] == b):
                        twin = True
                        break
                    q = nxt[q]
                if twin:
                    continue
            e, l2 = _cost(Q, P, a, b, pos)
            n = _push(hc, ha, hb, hs, n, e + even * l2 * l2, a, b, 0)
    left = nt
    while left > target and n > 0:
        c, a, b, s, n = _pop(hc, ha, hb, hs, n)
        if gone[a] or gone[b] or stamp[a] + stamp[b] != s:
            continue
        tick += 1
        q = head[a]
        while q >= 0:
            f = q // 3
            if not dead[f]:
                for k in range(3):
                    mark[T[f, k]] = tick
            q = nxt[q]
        mark[a] = mark[b] = 0
        common = shared = 0
        tick2 = tick
        q = head[b]
        seen = tick + 1
        tick += 1
        while q >= 0:
            f = q // 3
            if not dead[f]:
                if T[f, 0] == a or T[f, 1] == a or T[f, 2] == a:
                    shared += 1
                for k in range(3):
                    v = T[f, k]
                    if mark[v] == tick2:
                        mark[v] = seen
                        common += 1
            q = nxt[q]
        if common != shared or shared == 0:
            continue
        _cost(Q, P, a, b, pos)
        ok = True
        for v in (a, b):
            q = head[v]
            while q >= 0 and ok:
                f = q // 3
                if not dead[f]:
                    x, y, z = T[f]
                    if not ((x == a or y == a or z == a) and (x == b or y == b or z == b)):
                        k = q % 3
                        p1, p2 = T[f, (k + 1) % 3], T[f, (k + 2) % 3]
                        e1x, e1y, e1z = P[p1, 0] - pos[0], P[p1, 1] - pos[1], P[p1, 2] - pos[2]
                        e2x, e2y, e2z = P[p2, 0] - pos[0], P[p2, 1] - pos[1], P[p2, 2] - pos[2]
                        nx, ny, nz = e1y * e2z - e1z * e2y, e1z * e2x - e1x * e2z, e1x * e2y - e1y * e2x
                        o1x, o1y, o1z = P[p1, 0] - P[v, 0], P[p1, 1] - P[v, 1], P[p1, 2] - P[v, 2]
                        o2x, o2y, o2z = P[p2, 0] - P[v, 0], P[p2, 1] - P[v, 1], P[p2, 2] - P[v, 2]
                        mx, my, mz = o1y * o2z - o1z * o2y, o1z * o2x - o1x * o2z, o1x * o2y - o1y * o2x
                        ln = math.sqrt(nx * nx + ny * ny + nz * nz)
                        lm = math.sqrt(mx * mx + my * my + mz * mz)
                        if nx * mx + ny * my + nz * mz < 0.35 * ln * lm:
                            ok = False
                        l1 = e1x * e1x + e1y * e1y + e1z * e1z
                        l2 = e2x * e2x + e2y * e2y + e2z * e2z
                        if ln < 0.06 * max(l1, l2):
                            ok = False
                q = nxt[q]
        if not ok:
            continue
        P[a, 0], P[a, 1], P[a, 2] = pos[0], pos[1], pos[2]
        for k in range(10):
            Q[a, k] += Q[b, k]
        q = head[b]
        while q >= 0:
            f = q // 3
            if not dead[f]:
                if T[f, 0] == a or T[f, 1] == a or T[f, 2] == a:
                    dead[f] = True
                    left -= 1
                else:
                    T[f, q % 3] = a
            q = nxt[q]
        nxt[tail[a]] = head[b]
        tail[a] = tail[b]
        gone[b] = True
        stamp[a] += 1
        tick += 1
        q = head[a]
        while q >= 0:
            f = q // 3
            if not dead[f]:
                for k in range(3):
                    v = T[f, k]
                    if v != a and mark[v] != tick:
                        mark[v] = tick
                        if n < cap - 2:
                            e, l2 = _cost(Q, P, a, v, pos)
                            n = _push(hc, ha, hb, hs, n, e + even * l2 * l2, a, v, stamp[a] + stamp[v])
            q = nxt[q]
    mp = -np.ones(nv, np.int64)
    m = 0
    out = np.empty((left, 3), np.int64)
    r = 0
    for t in range(nt):
        if not dead[t]:
            for k in range(3):
                v = T[t, k]
                if mp[v] < 0:
                    mp[v] = m
                    m += 1
                out[r, k] = mp[v]
            r += 1
    Po = np.empty((m, 3))
    for v in range(nv):
        if mp[v] >= 0:
            Po[mp[v]] = P[v]
    return Po, out[:r]


def decimate(P, F, target, even=2e-4, weight=None, wall=3.0):
    """Thin a quad or triangle mesh to about `target` triangles."""
    T = split(np.asarray(F))
    s = 1.0 / max(np.ptp(P, 0).max(), 1e-9)
    c = P.mean(0)
    w = np.ones(len(P)) if weight is None else np.asarray(weight, float)
    v, t = _thin((np.asarray(P, np.float64) - c) * s, T.astype(np.int64), w, int(target), even, wall)
    return v / s + c, t


# ---------------------------------------------------------------- draped cloth

@njit(cache=True, fastmath=True)
def _drape(x, im, E, EL, Ek, Es, B, BL, Bk, F, D, lo, h, dlo, dhi, khi, press, steps, dt, grav, damp, fric, leash):
    """Position based cloth. E: edges (stiffness Ek against stretching, Es against squeezing), B: bending pairs.
    dlo, dhi: how close to and how far from the body surface (grid D) each point may lie."""
    n = len(x)
    v = np.zeros((n, 3))
    p = x.copy()
    x0 = x.copy()
    N = np.zeros((n, 3))
    nx, ny, nz = D.shape
    ne, nb = len(E), len(B)
    any_press = np.abs(press).max() > 0
    for s in range(steps):
        if any_press and s % 4 == 0:
            N[:] = 0
            for f in range(len(F)):
                a, b, c = F[f]
                ux, uy, uz = x[b, 0] - x[a, 0], x[b, 1] - x[a, 1], x[b, 2] - x[a, 2]
                wx, wy, wz = x[c, 0] - x[a, 0], x[c, 1] - x[a, 1], x[c, 2] - x[a, 2]
                mx, my, mz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
                for i in (a, b, c):
                    N[i, 0] += mx
                    N[i, 1] += my
                    N[i, 2] += mz
            for i in range(n):
                l = math.sqrt(N[i, 0] ** 2 + N[i, 1] ** 2 + N[i, 2] ** 2) + 1e-16
                for k in range(3):
                    N[i, k] /= l
        for i in range(n):
            if im[i] > 0:
                for k in range(3):
                    v[i, k] = (v[i, k] + dt * (grav[k] + press[i] * N[i, k])) * damp
                    p[i, k] = x[i, k] + dt * v[i, k]
        for q0 in range(ne):
            q = q0 if s % 2 == 0 else ne - 1 - q0
            a, b = E[q, 0], E[q, 1]
            w = im[a] + im[b]
            if w == 0:
                continue
            dx, dy, dz = p[b, 0] - p[a, 0], p[b, 1] - p[a, 1], p[b, 2] - p[a, 2]
            l = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-12
            c = l - EL[q]
            c = c * (Ek[q] if c > 0 else Es[q]) / (l * w)
            p[a, 0] += im[a] * c * dx
            p[a, 1] += im[a] * c * dy
            p[a, 2] += im[a] * c * dz
            p[b, 0] -= im[b] * c * dx
            p[b, 1] -= im[b] * c * dy
            p[b, 2] -= im[b] * c * dz
        for q0 in range(nb):
            q = q0 if s % 2 == 0 else nb - 1 - q0
            a, b = B[q, 0], B[q, 1]
            w = im[a] + im[b]
            if w == 0:
                continue
            dx, dy, dz = p[b, 0] - p[a, 0], p[b, 1] - p[a, 1], p[b, 2] - p[a, 2]
            l = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-12
            c = (l - BL[q]) * Bk[q] / (l * w)
            p[a, 0] += im[a] * c * dx
            p[a, 1] += im[a] * c * dy
            p[a, 2] += im[a] * c * dz
            p[b, 0] -= im[b] * c * dx
            p[b, 1] -= im[b] * c * dy
            p[b, 2] -= im[b] * c * dz
        for i in range(n):
            if im[i] == 0:
                continue
            a, b, c = (p[i, 0] - lo[0]) / h, (p[i, 1] - lo[1]) / h, (p[i, 2] - lo[2]) / h
            a, b, c = min(max(a, 0.0), nx - 1.001), min(max(b, 0.0), ny - 1.001), min(max(c, 0.0), nz - 1.001)
            I, J, K = int(a), int(b), int(c)
            f, g, e = a - I, b - J, c - K
            v000, v001, v010, v011 = D[I, J, K], D[I, J, K + 1], D[I, J + 1, K], D[I, J + 1, K + 1]
            v100, v101, v110, v111 = D[I + 1, J, K], D[I + 1, J, K + 1], D[I + 1, J + 1, K], D[I + 1, J + 1, K + 1]
            x00, x01, x10, x11 = v000 + (v100 - v000) * f, v001 + (v101 - v001) * f, v010 + (v110 - v010) * f, v011 + (v111 - v011) * f
            y0, y1 = x00 + (x10 - x00) * g, x01 + (x11 - x01) * g
            d = y0 + (y1 - y0) * e
            if d >= dlo[i] and d <= dhi[i]:
                continue
            gx = (((v100 - v000) * (1 - g) + (v110 - v010) * g) * (1 - e) + ((v101 - v001) * (1 - g) + (v111 - v011) * g) * e) / h
            gy = ((x10 - x00) * (1 - e) + (x11 - x01) * e) / h
            gz = (y1 - y0) / h
            l2 = max(gx * gx + gy * gy + gz * gz, 0.35)
            if d < dlo[i]:
                m = (dlo[i] - d) / l2
                p[i, 0] += gx * m
                p[i, 1] += gy * m
                p[i, 2] += gz * m
                for k in range(3):                       # friction
                    p[i, k] += (x[i, k] - p[i, k]) * fric
            else:
                m = (dhi[i] - d) / l2 * khi[i]
                p[i, 0] += gx * m
                p[i, 1] += gy * m
                p[i, 2] += gz * m
        for i in range(n):
            dx, dy, dz = p[i, 0] - x0[i, 0], p[i, 1] - x0[i, 1], p[i, 2] - x0[i, 2]
            l = math.sqrt(dx * dx + dy * dy + dz * dz)
            if l > leash[i]:                                 # nothing wanders off
                q = leash[i] / l
                p[i, 0], p[i, 1], p[i, 2] = x0[i, 0] + dx * q, x0[i, 1] + dy * q, x0[i, 2] + dz * q
        for i in range(n):
            dx, dy, dz = p[i, 0] - x[i, 0], p[i, 1] - x[i, 1], p[i, 2] - x[i, 2]
            l = math.sqrt(dx * dx + dy * dy + dz * dz)
            q = 1.0 if l < 0.002 else 0.002 / l             # nothing moves more than 2 mm in one step
            x[i, 0] += dx * q
            x[i, 1] += dy * q
            x[i, 2] += dz * q
            v[i, 0], v[i, 1], v[i, 2] = dx * q / dt, dy * q / dt, dz * q / dt
    return x


def bends(T):
    """Pairs of points that face each other across an edge."""
    e = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    o = np.r_[T[:, 2], T[:, 0], T[:, 1]]
    s = np.sort(e, 1)
    k = np.lexsort((s[:, 1], s[:, 0]))
    s, o = s[k], o[k]
    m = np.flatnonzero((s[1:] == s[:-1]).all(1))
    return np.stack([o[m], o[m + 1]], 1)


def drape(P, T, body, pin=None, grow=None, axis=None, lo=0.0, hi=0.02, khi=0.3, press=0.0, steps=600, dt=1 / 240, grav=(0, 0, -0.15),
          stretch=1.0, squeeze=0.5, bend=0.08, damp=0.985, fric=0.3, flat=0.0, leash=0.05):
    """Let the mesh hang on a body volume. grow = (along, across): how much longer the cloth is than the shape it starts from,
    axis: direction of 'along' at each point. pin: points that stay. leash: how far a point may move from where it starts.
    Weight must stay tiny: one pass per step cannot carry more over a hundred rows of cloth. flat: 0 the rest shape keeps its bends, 1 it wants to be flat."""
    n = len(P)
    im = np.ones(n) if pin is None else np.where(pin, 0.0, 1.0)
    e, _ = edges(T)
    b = bends(T)

    def rest(q):
        d = P[q[:, 1]] - P[q[:, 0]]
        l = np.linalg.norm(d, axis=1)
        if grow is None:
            return l
        ga, gc = (np.broadcast_to(np.asarray(g, float), (n,)) for g in grow)
        ga, gc = (ga[q[:, 0]] + ga[q[:, 1]]) / 2, (gc[q[:, 0]] + gc[q[:, 1]]) / 2
        ax = np.broadcast_to(np.asarray(axis, float), P.shape)
        c = np.abs(dot(unit(d), unit(ax[q[:, 0]] + ax[q[:, 1]])))
        return l * np.sqrt((ga * c) ** 2 + gc**2 * np.maximum(1 - c * c, 0))
    full = lambda a: np.ascontiguousarray(np.broadcast_to(np.asarray(a, float), (n,)))
    EL, BL = rest(e), rest(b)
    if flat:                                             # the pairs across an edge as far apart as if the two triangles lay flat
        mid = (P[b[:, 0]] + P[b[:, 1]]) / 2
        BL = BL * (1 + 0.10 * flat)
        del mid
    per = lambda k, m: np.full(m, float(k)) if np.ndim(k) == 0 else np.asarray(k, float)
    pe = lambda k, q: per(k, len(q)) if np.ndim(k) == 0 else (np.asarray(k)[q[:, 0]] + np.asarray(k)[q[:, 1]]) / 2
    return _drape(np.ascontiguousarray(P, np.float64).copy(), im, e.astype(np.int64), EL, pe(stretch, e), pe(squeeze, e), b.astype(np.int64), BL, pe(bend, b),
                  np.asarray(T, np.int64), np.ascontiguousarray(body.D), body.lo, body.h, full(lo), full(hi), full(khi), full(press), steps, dt, np.asarray(grav, float), damp, fric, full(leash))


# ---------------------------------------------------------------- rays

@njit(cache=True)
def _build(lo, hi, cen):
    """Median split tree over boxes. Leaves hold up to 4 triangles."""
    n = len(cen)
    order = np.arange(n)
    nlo, nhi = np.empty((2 * n + 1, 3)), np.empty((2 * n + 1, 3))
    left = -np.ones(2 * n + 1, np.int64)
    first, count = np.zeros(2 * n + 1, np.int64), np.zeros(2 * n + 1, np.int64)
    st = np.empty((128, 3), np.int64)
    sp = 1
    st[0] = np.array([0, 0, n])
    used = 1
    while sp > 0:
        sp -= 1
        nd, a, b = st[sp]
        cl, ch = np.full(3, 1e18), np.full(3, -1e18)
        nlo[nd], nhi[nd] = 1e18, -1e18
        for i in range(a, b):
            q = order[i]
            for k in range(3):
                nlo[nd, k] = min(nlo[nd, k], lo[q, k])
                nhi[nd, k] = max(nhi[nd, k], hi[q, k])
                cl[k] = min(cl[k], cen[q, k])
                ch[k] = max(ch[k], cen[q, k])
        if b - a <= 4:
            first[nd], count[nd] = a, b - a
            continue
        ax = 0
        for k in range(1, 3):
            if ch[k] - cl[k] > ch[ax] - cl[ax]:
                ax = k
        sub = order[a:b].copy()
        order[a:b] = sub[np.argsort(cen[sub, ax])]
        m = (a + b) // 2
        left[nd] = used
        st[sp] = np.array([used, a, m])
        st[sp + 1] = np.array([used + 1, m, b])
        sp += 2
        used += 2
    return nlo[:used], nhi[:used], left[:used], first[:used], count[:used], order


@njit(cache=True, fastmath=True)
def _hit(o, d, tmax, V0, E1, E2, nlo, nhi, left, first, count, order, skip, grp, mask, out):
    """Nearest hit within tmax; out = triangle, u, v."""
    st = np.empty(64, np.int64)
    sp = 1
    st[0] = 0
    ix, iy, iz = 1 / (d[0] if abs(d[0]) > 1e-12 else 1e-12), 1 / (d[1] if abs(d[1]) > 1e-12 else 1e-12), 1 / (d[2] if abs(d[2]) > 1e-12 else 1e-12)
    best = tmax
    out[0] = -1
    while sp > 0:
        sp -= 1
        nd = st[sp]
        a, b = (nlo[nd, 0] - o[0]) * ix, (nhi[nd, 0] - o[0]) * ix
        t0, t1 = min(a, b), max(a, b)
        a, b = (nlo[nd, 1] - o[1]) * iy, (nhi[nd, 1] - o[1]) * iy
        t0, t1 = max(t0, min(a, b)), min(t1, max(a, b))
        a, b = (nlo[nd, 2] - o[2]) * iz, (nhi[nd, 2] - o[2]) * iz
        t0, t1 = max(t0, min(a, b)), min(t1, max(a, b))
        if t1 < max(t0, 0) or t0 > best:
            continue
        if left[nd] >= 0:
            st[sp] = left[nd]
            st[sp + 1] = left[nd] + 1
            sp += 2
            continue
        for i in range(first[nd], first[nd] + count[nd]):
            q = order[i]
            if q == skip or not mask[grp[q]]:
                continue
            px = d[1] * E2[q, 2] - d[2] * E2[q, 1]
            py = d[2] * E2[q, 0] - d[0] * E2[q, 2]
            pz = d[0] * E2[q, 1] - d[1] * E2[q, 0]
            det = E1[q, 0] * px + E1[q, 1] * py + E1[q, 2] * pz
            if abs(det) < 1e-16:
                continue
            inv = 1 / det
            sx, sy, sz = o[0] - V0[q, 0], o[1] - V0[q, 1], o[2] - V0[q, 2]
            u = (sx * px + sy * py + sz * pz) * inv
            if u < 0 or u > 1:
                continue
            qx = sy * E1[q, 2] - sz * E1[q, 1]
            qy = sz * E1[q, 0] - sx * E1[q, 2]
            qz = sx * E1[q, 1] - sy * E1[q, 0]
            v = (d[0] * qx + d[1] * qy + d[2] * qz) * inv
            if v < 0 or u + v > 1:
                continue
            t = (E2[q, 0] * qx + E2[q, 1] * qy + E2[q, 2] * qz) * inv
            if 1e-6 < t < best:
                best = t
                out[0], out[1], out[2] = q, u, v
    return best


@njit(cache=True, parallel=True, fastmath=True)
def _open(X, N, tri, V0, E1, E2, nlo, nhi, left, first, count, order, grp, masks, mask_of, rays, reach, seed):
    """Openness of each point 0..1 with a soft falloff, and openness towards the sky."""
    n = len(X)
    out = np.empty((n, 2), np.float32)
    ga = math.pi * (3 - math.sqrt(5))
    for i in prange(n):
        nx, ny, nz = N[i]
        if abs(nz) < 0.9:
            tx, ty, tz = -ny, nx, 0.0
        else:
            tx, ty, tz = 0.0, -nz, ny
        l = math.sqrt(tx * tx + ty * ty + tz * tz)
        tx, ty, tz = tx / l, ty / l, tz / l
        bx, by, bz = ny * tz - nz * ty, nz * tx - nx * tz, nx * ty - ny * tx
        turn = ((i * 0.61803398875 + seed) % 1.0) * math.tau
        o = np.array([X[i, 0] + nx * 8e-4, X[i, 1] + ny * 8e-4, X[i, 2] + nz * 8e-4])
        d = np.empty(3)
        q3 = np.empty(3)
        s, k, kw = 0.0, 0.0, 1e-6
        mask = masks[mask_of[i]]
        for r in range(rays):
            u = (r + 0.5) / rays
            a = r * ga + turn
            q = math.sqrt(u)
            z = math.sqrt(1 - u)
            c, e = q * math.cos(a), q * math.sin(a)
            d[0], d[1], d[2] = tx * c + bx * e + nx * z, ty * c + by * e + ny * z, tz * c + bz * e + nz * z
            t = _hit(o, d, reach, V0, E1, E2, nlo, nhi, left, first, count, order, tri[i], grp, mask, q3)
            v = 1.0 if t >= reach else (t / reach) ** 0.6 * 0.85
            s += v
            w = max(d[2] + 0.25, 0.0)
            k += v * w
            kw += w
        out[i, 0] = s / rays
        out[i, 1] = k / rays * 2.0
    return out


@njit(cache=True, parallel=True, fastmath=True)
def _find(X, N, front, back, V0, E1, E2, nlo, nhi, left, first, count, order, grp, FN):
    """Nearest place on another mesh, looking along the normal both ways. Only faces turned the same way count."""
    n = len(X)
    o = np.empty((n, 4), np.float32)
    mask = np.ones(1, np.bool_)
    for i in prange(n):
        q = np.empty(3)
        d = np.empty(3)
        b1, t1, u1, v1 = 1e9, -1.0, 0.0, 0.0
        for sg in (1.0, -1.0):
            reach = front if sg > 0 else back
            for k in range(3):
                d[k] = N[i, k] * sg
            s = np.array([X[i, 0] - d[0] * 2e-5, X[i, 1] - d[1] * 2e-5, X[i, 2] - d[2] * 2e-5])
            t = _hit(s, d, min(reach, b1), V0, E1, E2, nlo, nhi, left, first, count, order, -1, grp, mask, q)
            if q[0] >= 0:
                f = int(q[0])
                if FN[f, 0] * N[i, 0] + FN[f, 1] * N[i, 1] + FN[f, 2] * N[i, 2] > 0.05 and t < b1:
                    b1, t1, u1, v1 = t, q[0], q[1], q[2]
        o[i, 0], o[i, 1], o[i, 2], o[i, 3] = t1, u1, v1, b1
    return o


class Rays:
    """A mesh ready to be hit by rays."""

    def __init__(s, P, T, grp=None):
        P, T = np.asarray(P, float), np.asarray(T, np.int64)
        s.P, s.T = P, T
        s.V0, s.E1, s.E2 = P[T[:, 0]], P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]
        q = P[T]
        lo, hi = q.min(1), q.max(1)
        s.tree = _build(lo, hi, (lo + hi) / 2)
        s.grp = np.zeros(len(T), np.int64) if grp is None else np.asarray(grp, np.int64)
        s.fn = unit(np.cross(s.E1, s.E2))

    def open(s, X, N, tri=None, of=None, masks=None, rays=48, reach=0.17, seed=0.37):
        n = len(X)
        c = np.ascontiguousarray
        tri = np.full(n, -1) if tri is None else tri
        of = np.zeros(n, np.int64) if of is None else of
        masks = np.ones((1, int(s.grp.max()) + 1), bool) if masks is None else masks
        return _open(c(X, np.float64), c(N, np.float64), c(tri, np.int64), s.V0, s.E1, s.E2, *s.tree, s.grp, masks, c(of, np.int64), rays, reach, seed)

    def find(s, X, N, front=0.02, back=0.02):
        """Triangle (-1 = none), corner weights, distance."""
        c = np.ascontiguousarray
        o = _find(c(X, np.float64), c(N, np.float64), front, back, s.V0, s.E1, s.E2, *s.tree, s.grp, s.fn)
        t = o[:, 0].astype(np.int64)
        return t, np.stack([1 - o[:, 1] - o[:, 2], o[:, 1], o[:, 2]], 1), o[:, 3]


# ---------------------------------------------------------------- weights that spread through the body

@njit(cache=True, fastmath=True)
def _spread(W, nb, fixed, it, over):
    """Gauss-Seidel for the Laplace equation: every free cell becomes the mean of its neighbours."""
    n, m = W.shape
    for s in range(it):
        for q0 in range(n):
            i = q0 if s % 2 == 0 else n - 1 - q0
            if fixed[i]:
                continue
            c = 0
            for k in range(6):
                if nb[i, k] >= 0:
                    c += 1
            if c == 0:
                continue
            for b in range(m):
                t = 0.0
                for k in range(6):
                    j = nb[i, k]
                    if j >= 0:
                        t += W[j, b]
                W[i, b] += (t / c - W[i, b]) * over


class Field:
    """Bone weights everywhere in space: fixed along the bones, spread like heat inside the body, carried on outside."""

    def __init__(s, inside, lo, h, cores, order, it=500):
        """inside: bool grid; cores: list of (bone, function(P) -> bool)."""
        from scipy import ndimage
        s.lo, s.h, s.order = np.asarray(lo, float), h, order
        sh = inside.shape
        ax = [s.lo[k] + h * np.arange(sh[k]) for k in range(3)]
        G = (ax[0][:, None, None], ax[1][None, :, None], ax[2][None, None, :])
        lab = -np.ones(sh, np.int64)
        for bone, f in cores:
            m = np.broadcast_to(f(G), sh) & inside & (lab < 0)
            lab[m] = order.index(bone)
        idx = -np.ones(sh, np.int64)
        c = np.flatnonzero(inside.ravel())
        idx.ravel()[c] = np.arange(len(c))
        nb = -np.ones((len(c), 6), np.int64)
        I = np.stack(np.unravel_index(c, sh), 1)
        for k in range(3):
            for j, d in enumerate((-1, 1)):
                q = I.copy()
                q[:, k] += d
                ok = (q[:, k] >= 0) & (q[:, k] < sh[k])
                nb[ok, 2 * k + j] = idx[q[ok, 0], q[ok, 1], q[ok, 2]]
        l = lab.ravel()[c]
        W = np.zeros((len(c), len(order)))
        fx = l >= 0
        W[fx, l[fx]] = 1
        near = ndimage.distance_transform_edt(lab < 0, return_distances=False, return_indices=True)   # start from the nearest core
        q = lab[tuple(near)].ravel()[c]
        W[~fx, q[~fx]] = 1
        _spread(W, nb, fx, it, 1.0)
        near = ndimage.distance_transform_edt(~inside, return_distances=False, return_indices=True)
        s.W = W[idx[tuple(near)]].astype(np.float32)
        for _ in range(3):                                # no steps where the outside begins
            for k in range(3):
                s.W = ndimage.uniform_filter1d(s.W, 3, axis=k, mode="nearest")

    def at(s, X):
        q = (np.asarray(X, float) - s.lo) / s.h
        q = np.clip(q, 0, np.array(s.W.shape[:3]) - 1.001)
        i = q.astype(int)
        f = (q - i).astype(np.float32)
        r = 0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    w = (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2])
                    r = r + w[:, None] * s.W[i[:, 0] + a, i[:, 1] + b, i[:, 2] + c]
        return r


def four(W):
    """The four strongest bones of each point: indices, and weights as bytes that add up to 255."""
    n = len(W)
    A = np.where(W < 0.012, 0, W)
    ix = np.argsort(-A, 1, kind="stable")[:, :4]
    w = np.take_along_axis(A, ix, 1)
    w = w / np.maximum(w.sum(1, keepdims=True), 1e-9)
    q = np.floor(w * 255).astype(int)
    rest = 255 - q.sum(1)
    fr = np.argsort(-(w * 255 - q), 1, kind="stable")
    for j in range(4):
        q[np.arange(n), fr[:, j]] += rest > j
    return np.where(q > 0, ix, 0).astype(np.uint8), q.astype(np.uint8)


# ---------------------------------------------------------------- charts

def cut(T, label, ang=None):
    """Split a mesh into charts: label per face; ang(face, corner) optional: angle round a tube, cut where it jumps.
    Returns new triangles, source vertex, chart, whole turns added to the angle at each new vertex."""
    lab = np.repeat(label, 3)
    v = T.ravel()
    if ang is None:
        k = np.zeros(len(v), int)
    else:
        a = ang[v] if ang.ndim == 1 else ang.ravel()
        A = a.reshape(-1, 3)
        m = np.arctan2(np.sin(A).sum(1), np.cos(A).sum(1))
        k = np.round((np.repeat(m, 3) - a) / TAU).astype(int)
    uq, inv = np.unique(np.stack([v, lab, k], 1), axis=0, return_inverse=True)
    return inv.ravel().reshape(-1, 3), uq[:, 0], uq[:, 1], uq[:, 2]


def flatten(P, T, uv, it=14):
    """Relax a chart from a rough layout uv until it is as rigid as possible (metres stay metres)."""
    from scipy import sparse
    from scipy.sparse.linalg import splu
    n = len(P)
    X = P[T]
    e1, e2 = X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]
    l1 = np.maximum(np.linalg.norm(e1, axis=1), 1e-9)
    ux = e1 / l1[:, None]
    nn = np.cross(e1, e2)
    ar = np.maximum(np.linalg.norm(nn, axis=1), 1e-12)
    uy = np.cross(nn / ar[:, None], ux)
    q = np.zeros((len(T), 3, 2))                          # each triangle laid flat
    q[:, 1, 0] = l1
    q[:, 2, 0], q[:, 2, 1] = (e2 * ux).sum(1), (e2 * uy).sum(1)
    c = np.zeros((len(T), 3))                             # cotangent opposite to each edge i -> i + 1
    for i in range(3):
        a, b, o = q[:, i], q[:, (i + 1) % 3], q[:, (i + 2) % 3]
        u, v = a - o, b - o
        c[:, i] = np.clip((u * v).sum(1) / np.maximum(np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]), 1e-12), 0.05, 20)
    I = np.concatenate([T[:, i] for i in range(3)])
    J = np.concatenate([T[:, (i + 1) % 3] for i in range(3)])
    w = np.concatenate([c[:, i] for i in range(3)])
    L = sparse.coo_matrix((np.r_[-w, -w, w, w], (np.r_[I, J, I, J], np.r_[J, I, I, J])), shape=(n, n)).tocsc()
    L = L + sparse.eye(n, format="csc") * 1e-7
    lu = splu(L)
    uv = np.asarray(uv, float).copy()
    d0 = np.concatenate([q[:, i] - q[:, (i + 1) % 3] for i in range(3)])
    for _ in range(it):
        d = np.concatenate([uv[T[:, i]] - uv[T[:, (i + 1) % 3]] for i in range(3)])
        S = (w[:, None, None] * d[:, :, None] * d0[:, None, :]).reshape(3, len(T), 2, 2).sum(0)
        th = np.arctan2(S[:, 1, 0] - S[:, 0, 1], S[:, 0, 0] + S[:, 1, 1])      # best turn without a flip
        co, si = np.tile(np.cos(th), 3), np.tile(np.sin(th), 3)
        g = np.stack([co * d0[:, 0] - si * d0[:, 1], si * d0[:, 0] + co * d0[:, 1]], 1) * w[:, None]
        b = np.stack([np.bincount(I, g[:, k], n) - np.bincount(J, g[:, k], n) for k in range(2)], 1)
        uv = lu.solve(b + uv * 1e-7)
    return uv


def align(p, along, src=None):
    """Chart coordinates of a part, turned so that v runs the way the values `along` (one per point) grow. Metres."""
    o = np.zeros_like(p.uv)
    for k in np.unique(p.isl):
        m = p.isl == k
        A = np.concatenate([p.uv[m] - p.uv[m].mean(0), np.ones((m.sum(), 1))], 1)
        g = np.linalg.lstsq(A, along[m], rcond=None)[0][:2]
        g = g / max(np.linalg.norm(g), 1e-9)
        q = p.uv[m] - p.uv[m].mean(0)
        o[m] = np.stack([q @ V(g[1], -g[0]), q @ g], 1)
    return o


def upright(uv, T=None, P=None):
    """Turn a chart so that its box is smallest."""
    best = None
    for a in np.linspace(0, pi / 2, 31)[:-1]:
        c, s = math.cos(a), math.sin(a)
        r = np.stack([uv[:, 0] * c - uv[:, 1] * s, uv[:, 0] * s + uv[:, 1] * c], 1)
        e = np.ptp(r, 0)
        if best is None or e[0] * e[1] < best[0] * 0.995:
            best = (e[0] * e[1], r - r.min(0))
    return best[1]


def charts(P, T, label, ang=None, first=None, relax=True, it=14):
    """Charts for a mesh. first(k, src, turns) -> rough uv of the vertices of chart k. Returns T, uv, chart, source vertex."""
    Tn, src, isl, k = cut(T, label, ang)
    uv = np.zeros((len(src), 2))
    fl = np.zeros(len(Tn), int)
    fl[:] = isl[Tn[:, 0]]
    done = 0
    out = np.zeros(len(src), int)
    for c in np.unique(isl):
        vs = np.flatnonzero(isl == c)
        fs = np.flatnonzero(fl == c)
        mp = np.zeros(len(src), int)
        mp[vs] = np.arange(len(vs))
        t = mp[Tn[fs]]
        X = P[src[vs]]
        g = None if first is None else first(c, src[vs], k[vs])
        if g is None:                                     # seen from its own side
            d = unit(face_normals(X, t).sum(0))
            ref = V(0, 0, 1) if abs(d[2]) < 0.8 else V(0, -1, 0)
            x = unit(np.cross(ref, d))
            g = np.stack([X @ x, X @ np.cross(d, x)], 1)
        lab = pieces(t, len(vs))
        r = np.zeros((len(vs), 2))
        for q in np.unique(lab):                          # loose bits of a chart are charts of their own
            f = lab == q
            v = np.unique(t[f])
            m2 = np.zeros(len(vs), int)
            m2[v] = np.arange(len(v))
            tt = m2[t[f]]
            u = g[v]
            A = u[tt]
            if ((A[:, 1, 0] - A[:, 0, 0]) * (A[:, 2, 1] - A[:, 0, 1]) - (A[:, 2, 0] - A[:, 0, 0]) * (A[:, 1, 1] - A[:, 0, 1])).sum() < 0:
                u = u * V(-1, 1)                          # never mirrored
            if relax and len(v) > 3:
                u = flatten(X[v], tt, u, it)
            r[v] = upright(u)
            out[vs[v]] = done
            done += 1
        uv[vs] = r
    return Tn, uv, out, src


def pack(sizes, side, pad):
    """Packs rectangles (w, h) in pixels into a square, lowest place first. Returns positions and turned flags, or None."""
    order = sorted(range(len(sizes)), key=lambda i: (-max(sizes[i]), -min(sizes[i])))
    sky = [(0, 0, side)]
    pos, turned = [None] * len(sizes), [False] * len(sizes)
    for i in order:
        best = None
        for r in (False, True):
            w, h = (sizes[i][1], sizes[i][0]) if r else sizes[i]
            w, h = int(math.ceil(w)) + pad, int(math.ceil(h)) + pad
            if w > side or h > side:
                continue
            for a in range(len(sky)):
                x = sky[a][0]
                if x + w > side:
                    break
                y, left, b, waste = 0, w, a, 0
                while left > 0 and b < len(sky):
                    y = max(y, sky[b][1])
                    left -= sky[b][2]
                    b += 1
                if left > 0 or y + h > side:
                    continue
                left, b = w, a
                while left > 0:
                    ww = min(left, sky[b][2])
                    waste += ww * (y - sky[b][1])
                    left -= sky[b][2]
                    b += 1
                score = (y + h + waste / side * 0.5, x)
                if best is None or score < best[0]:
                    best = (score, x, y, w, h, r)
        if best is None:
            return None
        _, x, y, w, h, r = best
        pos[i], turned[i] = (x, y), r
        new = []
        for sx, sy, sw in sky:
            if sx + sw <= x or sx >= x + w:
                new.append((sx, sy, sw))
            else:
                if sx < x:
                    new.append((sx, sy, x - sx))
                if sx + sw > x + w:
                    new.append((x + w, sy, sx + sw - x - w))
        new.append((x, y + h, w))
        new.sort()
        sky = []
        for q in new:
            if sky and sky[-1][1] == q[1] and sky[-1][0] + sky[-1][2] == q[0]:
                sky[-1] = (sky[-1][0], q[1], sky[-1][2] + q[2])
            else:
                sky.append(q)
    return pos, turned


def lay_out(parts, side=2048, pad=10):
    """Give every chart its place in the atlas. Writes p.st (0..1, v up) and returns pixels per metre."""
    rects = []
    for p in parts:
        if p.share:
            continue
        for k in np.unique(p.isl):
            m = p.isl == k
            lo, hi = p.uv[m].min(0), p.uv[m].max(0)
            rects.append((p, k, lo, np.maximum(hi - lo, 1e-4) * p.density))
    lo_s, hi_s, good = side * 0.08, side * 1.6, None
    for _ in range(18):
        s = math.sqrt(lo_s * hi_s)
        r = pack([(q[3][0] * s, q[3][1] * s) for q in rects], side - pad, pad)
        if r:
            good, lo_s = (s, r), s
        else:
            hi_s = s
        if hi_s / lo_s < 1.004 and good:
            break
    s, (pos, turned) = good
    byname = {}
    for p in parts:
        if not p.share:
            p.st = np.zeros_like(p.uv)
            byname[p.name] = p
    for (p, k, lo, sz), (x, y), r in zip(rects, pos, turned):
        m = p.isl == k
        q = (p.uv[m] - lo) * p.density * s
        if r:
            q = np.stack([sz[1] * s - q[:, 1], q[:, 0]], 1)
        p.st[m] = (q + (x + pad, y + pad)) / side
    for p in parts:
        if p.share:
            p.st = byname[p.share].st.copy()
    return s


# ---------------------------------------------------------------- parts

class Part:
    """A piece of surface: points (split at chart borders), triangles, chart uv in metres, weights, other shapes."""

    def __init__(s, name, brush, P, T, uv, isl=None, src=None, **attr):
        s.name, s.brush = name, brush                     # brush: who paints it
        s.P, s.T, s.uv = np.asarray(P, float), np.asarray(T, np.int64), np.asarray(uv, float)
        s.isl = np.zeros(len(s.P), int) if isl is None else np.asarray(isl, int)
        s.attr = {k: np.asarray(v, float) for k, v in attr.items()}
        s.N, s.W, s.morph = None, None, {}
        s.density, s.share, s.node, s.mat = 1.0, None, "Body", "cloth"
        s.high, s.info, s.flat, s.group = None, {}, False, "body"

    def set(s, **k):
        for a, b in k.items():
            setattr(s, a, b)
        return s

    def normals(s):
        return s.N if s.N is not None else smooth_normals(s.P, s.T)

    def copy(s, name=None):
        import copy
        q = copy.copy(s)
        q.name = name or s.name
        for a in ("P", "T", "uv", "isl", "N", "W"):
            v = getattr(s, a)
            setattr(q, a, None if v is None else v.copy())
        q.attr = {k: v.copy() for k, v in s.attr.items()}
        q.morph = {k: v.copy() for k, v in s.morph.items()}
        q.info = dict(s.info)
        return q

    def mirror(s, name, swap):
        """The same piece on the other side; it uses the texels of the original. swap: order of the bones on the other side."""
        q = s.copy(name)
        q.P[:, 0] *= -1
        if q.N is not None:
            q.N[:, 0] *= -1
        for v in q.morph.values():
            v[:, 0] *= -1
        q.T = q.T[:, ::-1].copy()
        if q.W is not None:
            q.W = q.W[:, swap]
        q.share = s.share or s.name
        q.high = None
        return q

    def move(s, M, t=(0, 0, 0)):
        M = np.asarray(M, float)
        s.P = s.P @ M.T + np.asarray(t, float)
        if s.N is not None:
            s.N = unit(s.N @ np.linalg.inv(M))
        if s.high is not None:
            s.high["P"] = s.high["P"] @ M.T + np.asarray(t, float)
            s.high["N"] = unit(s.high["N"] @ np.linalg.inv(M))
        if np.linalg.det(M) < 0:
            s.T = s.T[:, ::-1].copy()
            if s.high is not None:
                s.high["T"] = s.high["T"][:, ::-1].copy()
        return s


def grid_faces(nu, nv, flip=False):
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing="ij")
    a = (i * nv + j).ravel()
    f = np.stack([a, a + nv, a + nv + 1, a + 1], 1)
    return f[:, ::-1] if flip else f


def grid_uv(P):
    """Rectangular chart for a grid (nu, nv, 3): mean arc length along both directions."""
    du = np.linalg.norm(np.diff(P, axis=0), axis=2)
    dv = np.linalg.norm(np.diff(P, axis=1), axis=2)
    u = np.concatenate([[0], np.cumsum(np.sqrt((du**2).mean(1)))])
    v = np.concatenate([[0], np.cumsum(dv.mean(0))])
    A, B = np.meshgrid(u, v, indexing="ij")
    return np.stack([A, B], -1).reshape(-1, 2)


def sheet(name, brush, P, ref=None, uv=None, **attr):
    """Part from a grid of points (nu, nv, 3). ref: a point (or one per grid point) that lies behind the surface."""
    nu, nv = P.shape[:2]
    X = P.reshape(-1, 3)
    T = split_short(X, grid_faces(nu, nv))
    fn = face_normals(X, T)
    if ref is not None:
        r = np.broadcast_to(np.asarray(ref, float), P.shape).reshape(-1, 3)
        if (fn * (X[T].mean(1) - r[T].mean(1))).sum() < 0:
            T, fn = T[:, ::-1].copy(), -fn
    T = T[np.linalg.norm(fn, axis=1) > 1e-11]
    at = {k: np.asarray(v, float).reshape(nu * nv, -1).squeeze() for k, v in attr.items()}
    p = Part(name, brush, X, T, grid_uv(P) if uv is None else np.asarray(uv).reshape(-1, 2), **at)
    p.info["grid"] = (nu, nv)
    q = p.uv[T]                                           # charts must not be mirrored
    if ((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 2, 0] - q[:, 0, 0]) * (q[:, 1, 1] - q[:, 0, 1])).sum() < 0:
        p.uv = p.uv * V(-1, 1)
    p.uv = p.uv - p.uv.min(0)
    return p


def sweep(curve, s, th, sec, up):
    """Points (ns, nt, 3): section sec(s, th) -> (x, y) in the carried frame (N, B)."""
    s, th = np.asarray(s, float), np.asarray(th, float)
    T, N, B = curve.frames(s, up)
    S, H = np.meshgrid(s, th, indexing="ij")
    x, y = sec(S, H)
    return curve.at(s)[:, None] + x[..., None] * N[:, None] + y[..., None] * B[:, None]


def tube(name, brush, c, s, r, n, up, sq=1.0, capped=False):
    """Round tube along curve c with radii r at s. Attribute al: metres along, ar: angle."""
    s, r = np.asarray(s, float), np.asarray(r, float)
    R = np.repeat(r[:, None], n + 1, 1)
    P = sweep(c, s, np.linspace(0, TAU, n + 1), lambda S, H: (R * np.cos(H), R * np.sin(H) * sq), up)
    C = c.at(s)
    if capped:
        P = np.concatenate([np.repeat(C[:1, None], n + 1, 1), P, np.repeat(C[-1:, None], n + 1, 1)], 0)
        C, s = np.concatenate([C[:1], C, C[-1:]]), np.concatenate([s[:1], s, s[-1:]])
    p = sheet(name, brush, P, np.repeat(C[:, None], n + 1, 1))
    p.attr["al"] = np.repeat(s[:, None] * c.len, n + 1, 1).ravel()
    p.attr["ar"] = np.repeat(np.linspace(0, TAU, n + 1)[None], len(s), 0).ravel()
    p.info["r"] = float(r.max())
    return p


BOX6 = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]


def by_side(P, T, dirs=None, rounds=8):
    """Label faces by the direction they look in, with smooth borders."""
    from scipy import sparse
    dirs = unit(np.array(BOX6 if dirs is None else dirs, float))
    fn = unit(face_normals(P, T))
    cs = fn @ dirs.T
    e = np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
    fi = np.tile(np.arange(len(T)), 3)
    k = np.lexsort((e[:, 1], e[:, 0]))
    e, fi = e[k], fi[k]
    m = np.flatnonzero((e[1:] == e[:-1]).all(1))
    a, b = fi[m], fi[m + 1]
    A = sparse.coo_matrix((np.ones(2 * len(a)), (np.r_[a, b], np.r_[b, a])), shape=(len(T), len(T))).tocsr()
    S = cs.copy()
    for _ in range(rounds):                               # scores spread over the surface, then the best one wins
        S = 0.5 * S + 0.5 * (A @ S) / np.maximum(np.asarray(A.sum(1)), 1)
    S = np.where(cs < 0.02, -9, S)
    lab = S.argmax(1)
    for _ in range(4):                                    # tiny islands join their neighbours
        one = sparse.coo_matrix((lab[a] == lab[b], (a, b)), shape=(len(T), len(T)))
        from scipy.sparse.csgraph import connected_components
        c = connected_components(one, directed=False)[1]
        size = np.bincount(c)[c]
        small = size < 14
        if not small.any():
            break
        for f in np.flatnonzero(small):
            nb = A.indices[A.indptr[f]:A.indptr[f + 1]]
            nb = nb[~small[nb]]
            if len(nb):
                l = np.bincount(lab[nb]).argmax()
                if cs[f, l] > -0.15:
                    lab[f] = l
    return lab


def carve(name, brush, vol, target, dirs=None, even=2e-4, iso=0.0, relax=True, cutaway=None, also=None):
    """Part from a volume: a dense mesh to bake from and a thin one with charts. also(middles of the faces, labels) -> labels, for extra cuts."""
    P, Q = vol.quads()
    if cutaway is not None:
        P, Q = keep_faces(P, Q, cutaway(P[Q].mean(1)))
    hP = vol.snap(P, 2, iso)
    hT = split_short(hP, Q)
    hN = vol.grad(hP, vol.h * 0.9)
    L, T = decimate(hP, Q, target, even)
    L = vol.snap(L, 2, iso)
    N = vol.grad(L, vol.h * 1.5)
    lab = by_side(L, T, dirs)
    if also is not None:
        lab = also(L[T].mean(1), lab)
    Tn, uv, isl, src = charts(L, T, lab, relax=relax)
    p = Part(name, brush, L[src], Tn, uv, isl)
    p.N = N[src]
    p.high = dict(P=hP, T=hT, N=hN)
    return p


# ---------------------------------------------------------------- texture raster

@njit(cache=True)
def raster(ST, T, size, pad):
    """Which triangle and which corner weights every texel gets. ST in pixels (x right, y up). A little beyond the borders too."""
    out = np.zeros((size, size, 2), np.float32)
    tri = -np.ones((size, size), np.int32)
    best = np.full((size, size), -1e9, np.float32)
    for t in range(len(T)):
        a, b, c = T[t]
        x0, y0, x1, y1, x2, y2 = ST[a, 0], ST[a, 1], ST[b, 0], ST[b, 1], ST[c, 0], ST[c, 1]
        det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(det) < 1e-9:
            continue
        i0, i1 = max(0, int(math.floor(min(x0, x1, x2) - pad))), min(size - 1, int(math.ceil(max(x0, x1, x2) + pad)))
        j0, j1 = max(0, int(math.floor(min(y0, y1, y2) - pad))), min(size - 1, int(math.ceil(max(y0, y1, y2) + pad)))
        e0 = math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2) / abs(det) * pad
        e1 = math.sqrt((x2 - x0) ** 2 + (y2 - y0) ** 2) / abs(det) * pad
        e2 = math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2) / abs(det) * pad
        for j in range(j0, j1 + 1):
            py = j + 0.5
            for i in range(i0, i1 + 1):
                px = i + 0.5
                l1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / det
                l2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / det
                l0 = 1 - l1 - l2
                if l0 < -e0 or l1 < -e1 or l2 < -e2:
                    continue
                s = min(l0 / max(e0, 1e-9), l1 / max(e1, 1e-9), l2 / max(e2, 1e-9), 0.0)
                if tri[j, i] >= 0 and s <= best[j, i]:
                    continue
                best[j, i] = s
                tri[j, i] = t
                out[j, i, 0], out[j, i, 1] = l1, l2
    return out, tri


# ---------------------------------------------------------------- GLB

C = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]])        # Blender axes -> glTF axes


def quat(R):
    """x y z w of a rotation matrix."""
    t = np.trace(R)
    if t > 0:
        s = math.sqrt(t + 1) * 2
        q = [(R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s, 0.25 * s]
    else:
        i = int(np.argmax(np.diag(R)))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = math.sqrt(max(R[i, i] - R[j, j] - R[k, k] + 1, 1e-12)) * 2
        q = [0, 0, 0, (R[k, j] - R[j, k]) / s]
        q[i], q[j], q[k] = 0.25 * s, (R[j, i] + R[i, j]) / s, (R[k, i] + R[i, k]) / s
    q = np.array(q)
    return q / np.linalg.norm(q)


class Glb:
    def __init__(s, generator):
        s.bin = bytearray()
        s.j = dict(asset=dict(version="2.0", generator=generator), scene=0, scenes=[], nodes=[], meshes=[], skins=[], materials=[], textures=[], images=[], samplers=[], accessors=[], bufferViews=[], animations=[])

    def view(s, data, target=None):
        while len(s.bin) % 4:
            s.bin.append(0)
        v = dict(buffer=0, byteOffset=len(s.bin), byteLength=len(data))
        if target:
            v["target"] = target
        s.bin += data
        s.j["bufferViews"].append(v)
        return len(s.j["bufferViews"]) - 1

    def acc(s, a, kind, target=None, norm=False, span=False):
        a = np.ascontiguousarray(a)
        ct = {np.dtype("float32"): 5126, np.dtype("uint16"): 5123, np.dtype("uint32"): 5125, np.dtype("uint8"): 5121, np.dtype("int8"): 5120, np.dtype("int16"): 5122}[a.dtype]
        d = dict(bufferView=s.view(a.tobytes(), target), componentType=ct, count=len(a), type=kind)
        if norm:
            d["normalized"] = True
        if span:
            b = a.reshape(len(a), -1)
            d["min"], d["max"] = b.min(0).tolist(), b.max(0).tolist()
        s.j["accessors"].append(d)
        return len(s.j["accessors"]) - 1

    def image(s, data, name, mime="image/jpeg"):
        s.j["images"].append(dict(bufferView=s.view(data), mimeType=mime, name=name))
        s.j["textures"].append(dict(sampler=0, source=len(s.j["images"]) - 1, name=name))
        return len(s.j["textures"]) - 1

    def save(s, path):
        j = {k: v for k, v in s.j.items() if v or v == 0}
        while len(s.bin) % 4:
            s.bin.append(0)
        j["buffers"] = [dict(byteLength=len(s.bin))]
        t = json.dumps(j, separators=(",", ":")).encode()
        t += b" " * (-len(t) % 4)
        d = struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(t) + 8 + len(s.bin)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(s.bin), b"BIN\0") + bytes(s.bin)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".part", "wb") as f:             # readers never see half a file
            f.write(d)
        os.replace(path + ".part", path)
        return len(d)


def read_glb(path):
    d = open(path, "rb").read()
    n = struct.unpack("<I", d[12:16])[0]
    return json.loads(d[20:20 + n]), d[20 + n + 8:]


def glb_array(j, b, i):
    a = j["accessors"][i]
    v = j["bufferViews"][a["bufferView"]]
    dt = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8, 5120: np.int8, 5122: np.int16}[a["componentType"]]
    k = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)[a["type"]]
    return np.frombuffer(b, dt, a["count"] * k, v["byteOffset"] + a.get("byteOffset", 0)).reshape(a["count"], k)
