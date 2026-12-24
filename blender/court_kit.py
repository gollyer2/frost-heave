"""Builds things out of boards, logs, iron and thick snow. Arrays only; Y is up, the front looks to +Z.

Everything made here takes its colour from the timber sheet (court_timber.py) and carries baked soft shade as vertex colour.
"""
import math
import os
import sys

os.environ.setdefault("NUMBA_NUM_THREADS", "6")
import numpy as np
from numba import njit, prange

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import court_fast as fast
from court_fast import vn, vnp
from court_lib import unit, sstep, V as vec
from court_timber import STRIPS, PATCH, PLANK, BEAM

SHEET = 2048.0
PXM = 512.0                                                   # pixels of the sheet to the metre


class Pile:
    """Triangles gathered by material: position, normal, texture place, tint."""

    def __init__(s):
        s.d = {}

    def add(s, mat, V, N, UV, T, tint=1.0):
        V, T = np.asarray(V, float).reshape(-1, 3), np.asarray(T, int).reshape(-1, 3)
        N = np.broadcast_to(np.asarray(N, float), V.shape)
        UV = np.zeros((len(V), 2)) if UV is None else np.asarray(UV, float).reshape(-1, 2)
        C = np.broadcast_to(np.asarray(tint, float), (len(V), 3)) if np.ndim(tint) != 1 or len(np.atleast_1d(tint)) == 3 else np.repeat(np.asarray(tint, float)[:, None], 3, 1)
        q = s.d.setdefault(mat, [[], [], [], [], [], 0])
        for k, a in enumerate((V, N, UV, C)):
            q[k].append(np.array(a, float))
        q[4].append(T + q[5])
        q[5] += len(V)
        return s

    def get(s, mat):
        q = s.d[mat]
        return [np.concatenate(a) for a in q[:5]]

    def put(s, mat, V, N, UV, C, T):
        s.d[mat] = [[V], [N], [UV], [C], [T], len(V)]

    def move(s, M=None, t=(0, 0, 0)):
        M = np.eye(3) if M is None else np.asarray(M, float)
        flip = np.linalg.det(M) < 0
        for q in s.d.values():
            q[0] = [a @ M.T + np.asarray(t, float) for a in q[0]]
            q[1] = [unit(a @ np.linalg.inv(M)) for a in q[1]]
            if flip:
                q[4] = [a[:, ::-1] for a in q[4]]
        return s

    def merge(s, o, M=None, t=(0, 0, 0)):
        M = np.eye(3) if M is None else np.asarray(M, float)
        for m in o.d:
            V, N, U, C, T = o.get(m)
            s.add(m, V @ M.T + np.asarray(t, float), unit(N @ np.linalg.inv(M)), U, T[:, ::-1] if np.linalg.det(M) < 0 else T, C)
        return s

    def tris(s):
        return {m: sum(len(t) for t in q[4]) for m, q in s.d.items()}

    def solid(s, skip=()):
        """All triangles in one list, for rays."""
        P, T, n = [], [], 0
        for m in s.d:
            if m in skip:
                continue
            V, _, _, _, t = s.get(m)
            P.append(V)
            T.append(t + n)
            n += len(V)
        return np.concatenate(P), np.concatenate(T)


def rot(axis, a):
    c, s = math.cos(a), math.sin(a)
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis], float)


def facing(V, T, N):
    """Turn triangles so that their front is the side their normals point to."""
    T = np.array(T, int)
    V, T, N = np.asarray(V, float), np.array(T, int), np.asarray(N, float)
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    bad = (f * N[T].sum(1)).sum(1) < 0
    T[bad] = T[bad][:, ::-1]
    return T


def frame(a, b, up):
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    t = (b - a) / L
    u = np.asarray(up, float)
    u = u - t * (u @ t)
    if np.linalg.norm(u) < 1e-6:
        u = np.array([0, 0, 1.0]) - t * t[2]
    u = unit(u)
    return a, t, u, np.cross(t, u), L


def strip_uv(name, u, v):
    """u in metres along, v 0..1 across a strip."""
    y, h = STRIPS[name]
    return np.stack([u * PXM / SHEET, (y + 2.0 + (h - 4.0) * v) / SHEET], -1)


def patch_uv(name, x, y):
    x0, y0, w, h = PATCH[name]
    return np.stack([(x0 + 3 + (w - 6) * x) / SHEET, (y0 + 3 + (h - 6) * y) / SHEET], -1)


class Joiner:
    """Cuts boards. The random stream gives every piece its own strip, offset, bend and tone."""

    def __init__(s, seed, pile=None, mat="timber"):
        s.rng, s.p, s.mat = np.random.default_rng(seed), pile or Pile(), mat

    def board(s, a, b, w, h, up=(0, 1, 0), kind="plank", seg=0.55, bev=None, warp=0.004, tint=1.0, ends=(1, 1), taper=1.0, strip=None, grow=0.012, frost=False):
        """A sawn piece from a to b, w wide across, h high towards `up`. kind: plank or beam. frost: rime along the upper edges."""
        rng = s.rng
        a, t, u, sd, L = frame(a, b, up)
        n = max(int(round(L / seg)), 1) + 1
        bev = min(0.011, 0.20 * min(w, h)) if bev is None else bev
        x = np.linspace(0, L, n)
        e = bev * 0.9
        st = np.concatenate([[0, e], x[1:-1], [L - e, L]])
        ins = np.zeros(len(st))
        ins[0] = ins[-1] = bev * 0.75
        k = len(st)
        # a slow bend, a little twist, uneven width
        p1, p2, p3, p4 = rng.uniform(0, 6.28, 4)
        f = st / max(L, 0.6)
        am = warp * min(L / 1.5, 1.6)
        bx = am * np.sin(f * math.pi * rng.uniform(1.0, 2.2) + p1) + am * 0.4 * np.sin(f * 9 + p2)
        by = am * np.sin(f * math.pi * rng.uniform(1.0, 2.0) + p3) * 0.8
        ww = w / 2 * (1 + grow * np.sin(f * 5.5 + p4)) * (1 + (taper - 1) * st / L)
        hh = h / 2 * (1 + grow * 0.7 * np.sin(f * 6.5 + p2)) * (1 + (taper - 1) * st / L)
        c = a + np.outer(st, t) + np.outer(bx, sd) + np.outer(by, u)
        W_, H_ = ww - ins, hh - ins
        B = np.full(k, bev)
        B[0] = B[-1] = bev * 0.55
        faces = [(u, sd, H_, W_), (sd, -u, W_, H_), (-u, -sd, H_, W_), (-sd, u, W_, H_)]          # normal, across, distance, half width
        names = [strip or "%s%d" % (kind, rng.integers(6 if kind == "plank" else 4)) for _ in range(4)]
        names[2] = names[0]
        off = rng.uniform(0, 4, 4)
        flip = rng.random(4) < 0.5
        if frost:
            names, flip = ["beam4", "beam4", names[2], "beam4"], [flip[0], False, flip[2], True]
        full = [w, h, w, h]
        sw = (PLANK if kind == "plank" else BEAM) / PXM
        base = tint * rng.uniform(0.93, 1.05)
        V, N, U, T, m = [], [], [], [], 0
        slant = np.zeros((k,))
        for q, (nn, ac, dist, half) in enumerate(faces):
            lo, hi = -(half - B), half - B
            P0, P1 = c + nn * dist[:, None] + ac * lo[:, None], c + nn * dist[:, None] + ac * hi[:, None]
            share = min(full[q] / sw, 1.0) if full[q] < 0.55 * sw else 1.0                       # thin sides take the edge of a strip
            v0, v1 = (0.0, share)
            if flip[q]:
                v0, v1 = v1, v0
            V += [P0, P1]
            N += [np.tile(nn, (k, 1))] * 2
            U += [strip_uv(names[q], st + off[q], np.full(k, v0)), strip_uv(names[q], st + off[q], np.full(k, v1))]
            i = np.arange(k - 1)
            T += [np.stack([m + i, m + i + 1, m + k + i + 1], 1), np.stack([m + i, m + k + i + 1, m + k + i], 1)]
            m += 2 * k
        for q in range(4):                                    # the bevel between this face and the next
            n0, a0, d0, h0 = faces[q]
            n1, a1, d1, h1 = faces[(q + 1) % 4]
            P0, P1 = c + n0 * d0[:, None] + a0 * (h0 - B)[:, None], c + n1 * d1[:, None] + a1 * (-(h1 - B))[:, None]
            V += [P0, P1]
            N += [np.tile(n0, (k, 1)), np.tile(n1, (k, 1))]
            U += [strip_uv(names[q], st + off[q], np.full(k, 0.0)), strip_uv(names[q], st + off[q], np.full(k, min(bev * 1.4 / sw, 0.1)))]
            i = np.arange(k - 1)
            T += [np.stack([m + i, m + i + 1, m + k + i + 1], 1), np.stack([m + i, m + k + i + 1, m + k + i], 1)]
            m += 2 * k
        V, N, U, T = np.concatenate(V), np.concatenate(N), np.concatenate(U), np.concatenate(T)
        # soften the shading at the very ends
        for q, dirn in ((0, -t), (k - 1, t)):
            ix = np.arange(q, len(V), k)
            N[ix] = unit(N[ix] * 0.55 + dirn * 0.8)
        T = facing(V, T, N)
        s.p.add(s.mat, V, N, U, T, base)
        for q, dirn, on in ((0, -t, ends[0]), (k - 1, t, ends[1])):
            if not on:
                continue
            pts = []
            for f_ in range(4):
                nn, ac, dist, half = faces[f_]
                pts += [c[q] + nn * dist[q] - ac * (half[q] - B[q]), c[q] + nn * dist[q] + ac * (half[q] - B[q])]
            pts = np.array(pts)
            r = pts - c[q]
            sz = max(w, h)
            uv = patch_uv("end%d" % rng.integers(6), 0.5 + (r @ sd) / sz * 0.96, 0.5 + (r @ u) / sz * 0.96)
            P = np.vstack([pts, c[q]])
            uv = np.vstack([uv, uv.mean(0)])
            T = [(8, j, (j + 1) % 8) for j in range(8)]
            NN = np.tile(dirn, (9, 1))
            s.p.add(s.mat, P, NN, uv, facing(P, T, NN), base * 0.92)
        return s

    def log(s, pts, rad, n=11, strip="pole", caps=(1, 1), tint=1.0, bump=0.02, scale=1.0):
        """A round pole through pts; rad per point."""
        rng = s.rng
        pts, rad = np.asarray(pts, float), np.asarray(rad, float)
        m = len(pts)
        d = unit(np.gradient(pts, axis=0))
        ref = np.array([0, 0, 1.0]) if abs(d[0][2]) < 0.8 else np.array([1.0, 0, 0])
        sv = unit(np.cross(d[0], ref))
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        o0, tn = rng.uniform(0, 4), tint * rng.uniform(0.95, 1.04)
        V, N, U = [], [], []
        ph = rng.uniform(0, 6.28, 3)
        for k in range(m):
            sv = unit(sv - d[k] * (sv @ d[k]))
            tv = np.cross(d[k], sv)
            a = np.arange(n + 1) / n * math.tau
            f = 1 + bump * (np.sin(a * 2 + ph[0] + k * 0.7) + 0.7 * np.sin(a * 3 + ph[1] - k * 1.1))
            o = np.cos(a)[:, None] * sv + np.sin(a)[:, None] * tv
            V.append(pts[k] + o * (rad[k] * f)[:, None])
            N.append(o)
            U.append(strip_uv(strip, np.full(n + 1, run[k] * scale + o0), np.arange(n + 1) / n))
        T = []
        w = n + 1
        for k in range(m - 1):
            for j in range(n):
                a, b, c, e = k * w + j, k * w + j + 1, (k + 1) * w + j + 1, (k + 1) * w + j
                T += [(a, b, c), (a, c, e)]
        V, N, U = np.concatenate(V), np.concatenate(N), np.concatenate(U)
        s.p.add(s.mat, V, N, U, facing(V, T, N), tn)
        for k, on, sg in ((0, caps[0], -1), (m - 1, caps[1], 1)):
            if not on:
                continue
            ring = V[k * w:k * w + n]
            c = pts[k] + d[k] * sg * rad[k] * 0.08
            a = np.arange(n) / n * math.tau
            P = np.vstack([ring, c])
            uv = np.vstack([patch_uv("end%d" % rng.integers(6, 8), 0.5 + 0.47 * np.cos(a), 0.5 + 0.47 * np.sin(a)), patch_uv("end6", np.array([0.5]), np.array([0.5]))])
            uv[-1] = uv[:-1].mean(0)
            NN = np.tile(d[k] * sg, (n + 1, 1))
            s.p.add(s.mat, P, NN, uv, facing(P, [(n, j, (j + 1) % n) for j in range(n)], NN), tn * 0.95)
        return s

    def peg(s, at, axis, r=0.017, L=0.03, n=7, iron=False):
        """The head of a wooden peg or an iron bolt."""
        ax = unit(np.asarray(axis, float))
        at = np.asarray(at, float)
        ref = np.array([0, 1.0, 0]) if abs(ax[1]) < 0.8 else np.array([1.0, 0, 0])
        x = unit(np.cross(ax, ref))
        y = np.cross(ax, x)
        a = np.arange(n) / n * math.tau + s.rng.uniform(0, 1)
        o = np.cos(a)[:, None] * x + np.sin(a)[:, None] * y
        V = np.vstack([at + o * r, at + ax * L * 0.75 + o * r * 0.94, at + ax * L + o * r * 0.5, at + ax * L * 1.03])
        N = np.vstack([o, unit(o + ax * 0.6), unit(o * 0.35 + ax), ax])
        T = []
        for k in range(2):
            for j in range(n):
                j2 = (j + 1) % n
                T += [(k * n + j, k * n + j2, (k + 1) * n + j2), (k * n + j, (k + 1) * n + j2, (k + 1) * n + j)]
        T += [(2 * n + j, 2 * n + (j + 1) % n, 3 * n) for j in range(n)]
        if iron:
            uv = patch_uv("iron", 0.3 + 0.1 * np.tile(np.cos(np.append(np.tile(a, 3), 0)), 1), 0.3 + 0.1 * np.append(np.repeat([0, 0.6, 1], n), 1.2))
        else:
            q = np.append(np.tile(a, 3), 0)
            R = np.append(np.repeat([0.46, 0.40, 0.22], n), 0)
            uv = patch_uv("end%d" % s.rng.integers(6), 0.5 + R * np.cos(q), 0.5 + R * np.sin(q))
        s.p.add(s.mat, V, N, uv, facing(V, T, N), 0.86 if not iron else 1.0)
        return s

    def strap(s, path, w, th=0.007, side=None, tint=1.0):
        """A flat iron band along a path of points; `side` is the direction of its width."""
        P = np.asarray(path, float)
        m = len(P)
        d = unit(np.gradient(P, axis=0))
        sd = unit(np.asarray(side, float))
        nn = unit(np.cross(sd, d))
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        V, N, U, T = [], [], [], []
        hw = w / 2
        prof = [(-hw, 0, -1, 0.2), (-hw * 0.8, th, -0.25, 1), (hw * 0.8, th, 0.25, 1), (hw, 0, 1, 0.2)]
        for k in range(m):
            for (x, y, nx, ny) in prof:
                V.append(P[k] + sd * x + nn[k] * y)
                N.append(unit(sd * nx + nn[k] * ny))
                U.append(((run[k] * 1.3) % 1.0, 0.5 + x / w * 0.6))
        U = np.array(U)
        uv = patch_uv("iron", 0.05 + 0.9 * np.abs(((U[:, 0] + 1) % 2) - 1), U[:, 1])
        for k in range(m - 1):
            for j in range(3):
                a = k * 4 + j
                T += [(a, a + 1, a + 5), (a, a + 5, a + 4)]
        V, N = np.array(V), np.array(N)
        s.p.add(s.mat, V, N, uv, facing(V, T, N), tint)
        return s

    def tube(s, pts, r, n=6, strip=None, tint=1.0, closed=False, turns=12.0):
        """Rope or iron rod."""
        P = np.asarray(pts, float)
        if closed:
            P = np.vstack([P, P[:1]])
        m = len(P)
        r = np.broadcast_to(np.asarray(r, float), (m,))
        d = unit(np.gradient(P, axis=0))
        if closed:
            d[0] = d[-1] = unit(P[1] - P[-2])
        ref = np.array([0, 1.0, 0]) if abs(d[0][1]) < 0.8 else np.array([1.0, 0, 0])
        sv = unit(np.cross(d[0], ref))
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        V, N, U, T = [], [], [], []
        for k in range(m):
            sv = unit(sv - d[k] * (sv @ d[k]))
            tv = np.cross(d[k], sv)
            a = np.arange(n + 1) / n * math.tau
            o = np.cos(a)[:, None] * sv + np.sin(a)[:, None] * tv
            V.append(P[k] + o * r[k])
            N.append(o)
            if strip:
                U.append(strip_uv(strip, np.full(n + 1, run[k]), np.arange(n + 1) / n))
            else:
                U.append(patch_uv("iron", np.full(n + 1, 0.1 + 0.8 * abs(((run[k] * 2 + 1) % 2) - 1)), 0.2 + 0.5 * np.arange(n + 1) / n))
        w = n + 1
        for k in range(m - 1):
            for j in range(n):
                a, b, c, e = k * w + j, k * w + j + 1, (k + 1) * w + j + 1, (k + 1) * w + j
                T += [(a, b, c), (a, c, e)]
        V, N, U = np.concatenate(V), np.concatenate(N), np.concatenate(U)
        s.p.add(s.mat, V, N, U, facing(V, T, N), tint)
        return s


# ------------------------------------------------------------------------------------------ snow

@njit(cache=True, fastmath=True)
def _loaf(q, x, y, z):
    """One long pillow. q: start 3, along 3, up 3, side 3, length, half width, height, overhang, round end, seed, unevenness."""
    dx, dy, dz = x - q[0], y - q[1], z - q[2]
    s = dx * q[3] + dy * q[4] + dz * q[5]
    h = dx * q[6] + dy * q[7] + dz * q[8]
    v = dx * q[9] + dy * q[10] + dz * q[11]
    L, W, H, O, E, sd, am = q[12], q[13], q[14], q[15], q[16], q[17], q[18]
    if h > H * 2.2 + 0.1 or h < -0.15 or abs(v) > W + O + 0.16 or s < -0.2 or s > L + 0.2:
        return 1.0
    k = int(sd)
    n1 = vnp(x * 1.6, y * 1.1 + sd, z * 1.6, k, 8, 4)           # repeats every 5 m along x and 2.5 m along z, so lengths join
    n2 = vnp(x * 4.0, y * 3.0 + sd, z * 4.0, k + 7, 20, 10)
    n3 = vnp(x * 2.4, y * 2.0 - sd, z * 2.4, k + 3, 12, 6)
    e = min(s, L - s)                                          # rounded, sinking ends
    r = 1.0
    if e < E:
        c = 1.0 - max(e, -E) / E
        r = math.sqrt(max(1.0 - min(c, 1.0) ** 2, 0.0))
    T = H * (1 + am * (0.60 * n1 + 0.17 * n2)) * (0.25 + 0.75 * r) + 1e-4
    w = (W + O * (1 + 0.8 * n3)) * (0.45 + 0.55 * r) + 1e-4
    a = abs(v) / w
    c = 0.28 * T
    if h > c:
        f = ((a ** 2.7 + ((h - c) / (T - c)) ** 2.05) ** (1 / 2.3) - 1) * min(w, T)
    else:
        f = ((a ** 2.7 + ((c - h) / (0.30 * T + 0.012)) ** 2.2) ** (1 / 2.4) - 1) * min(w, 0.6 * T)
    if e < 0:
        f = max(f, -e) if f < 0 else f - e
    return f


@njit(cache=True, parallel=True, fastmath=True)
def snow_grid(lo, h, n, Q, B, k, amp, seed):
    D = np.full((n[0], n[1], n[2]), 0.12, np.float32)
    for i in prange(n[0]):
        x = lo[0] + h * i
        for j in range(len(Q)):
            if x < B[j, 0] or x > B[j, 3]:
                continue
            a0, a1 = max(int((B[j, 1] - lo[1]) / h), 0), min(int((B[j, 4] - lo[1]) / h) + 1, n[1])
            b0, b1 = max(int((B[j, 2] - lo[2]) / h), 0), min(int((B[j, 5] - lo[2]) / h) + 1, n[2])
            for a in range(a0, a1):
                y = lo[1] + h * a
                for b in range(b0, b1):
                    g = _loaf(Q[j], x, y, lo[2] + h * b)
                    if g < 0.12:
                        f = D[i, a, b]
                        e = max(k - abs(f - g), 0.0) / k
                        D[i, a, b] = min(f, g) - e * e * k * 0.25
        for a in range(n[1]):
            for b in range(n[2]):
                if abs(D[i, a, b]) < 0.06:
                    D[i, a, b] += amp * vnp(x * 7.2, (lo[1] + h * a) * 7.0, (lo[2] + h * b) * 7.2, seed, 36, 18)
    return D


class Snow:
    """Thick rounded snow: pillows laid on whatever faces up, melted together into one surface."""

    def __init__(s, seed=1):
        s.q, s.b, s.seed, s.rng = [], [], seed, np.random.default_rng(seed)

    def on(s, a, b, w, h, over=0.012, end=None, up=(0, 1, 0), uneven=1.0):
        """a to b along the middle of the ledge, w wide, h thick."""
        a, t, u, sd, L = frame(a, b, up)
        end = min(0.10 + 0.4 * h, L * 0.45) if end is None else end
        s.q.append([*a, *t, *u, *sd, L, w / 2, h, over, end, float(s.rng.integers(1, 9999)), uneven])
        c = np.array([a, a + t * L])
        m = w / 2 + over * 2 + 0.05
        ext = np.abs(sd) * m + np.abs(t) * 0.05
        lo, hi = c.min(0) - ext - np.abs(u) * 0.06, c.max(0) + ext + np.abs(u) * (h * 1.9 + 0.05)
        s.b.append([*lo, *hi])
        return s

    def field(s, h=0.024, fuse=0.05, amp=0.004):
        from court_lib import Vol
        Q, B = np.array(s.q, float), np.array(s.b, float)
        lo, hi = B[:, :3].min(0) - 2 * h, B[:, 3:].max(0) + 2 * h
        v = Vol(lo, hi, h)
        v.D = snow_grid(v.lo, v.h, v.n.astype(np.int64), Q, B, fuse, amp, s.seed)
        return v

    def mesh(s, target, under=None, cell=0.024, fuse=0.05, amp=0.004, clip=None, keep=None):
        """Returns V, N, T. under(P) > 0 where a point is hidden in or below the thing the snow lies on."""
        v = s.field(cell, fuse, amp)
        P, Q = v.quads()
        T = np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
        P = v.snap(P, 2)
        if clip is not None:                                    # open cut at both ends, so that lengths join
            c = P[T].mean(1)
            T = T[(c[:, 0] > -clip) & (c[:, 0] < clip)]
        if under is not None:
            hid = under(P)
            T = T[~hid[T].all(1)]
        u = np.unique(T)
        m = np.full(len(P), -1)
        m[u] = np.arange(len(u))
        P, T = P[u], m[T]
        P, T = fast.simplify(P, T, target, border=6.0, reg=1e-6)
        N = v.grad(P, cell * 1.3)
        return P, N, facing(P, T, N)


def snow_uv(V, N, scale=0.9):
    """The snow picture repeats every `1/scale` metres; sides take it from the side."""
    a = np.abs(N)
    k = (a[:, 1] < 0.55).astype(float)
    side = np.where(a[:, 0] > a[:, 2], V[:, 2], V[:, 0])
    return np.stack([V[:, 0] * (1 - k) + side * k, V[:, 2] * (1 - k) + V[:, 1] * k], 1) * scale


def snow_split(V, N, C, T, scale=0.9):
    """Every triangle takes the snow picture from the side it faces; points on a change of side are doubled. Returns V, N, UV, C, T."""
    f = np.abs(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]))
    k = np.where(f[:, 1] >= 0.62 * np.maximum(f[:, 0], f[:, 2]), 0, np.where(f[:, 0] > f[:, 2], 1, 2))
    key = T * 3 + k[:, None]
    u, inv = np.unique(key, return_inverse=True)
    v, q = u // 3, u % 3
    P = V[v]
    U = np.where((q == 0)[:, None], P[:, [0, 2]], np.where((q == 1)[:, None], P[:, [2, 1]], P[:, [0, 1]])) * scale
    return P, N[v], U, C[v], inv.reshape(-1, 3)


# ------------------------------------------------------------------------------------------ swept snow

def wave(x, f, seed, L=2.5):
    """Smooth noise along the wall that repeats after every length; f waves to a length."""
    from court_fast import vnp
    return np.array([vnp(v / L * f + f, 0.5, 0.5, seed, f, 1 << 20) for v in np.ravel(x)]).reshape(np.shape(x))


def skin(p, P, closed=False, tone=(1, 1, 1), caps=False):
    """Rings of points (rings, points, 3) as one sheet of snow. The first and last ring only steer the normals, so that
    two lengths meet without a line between them. caps: closes both ends with a soft cut."""
    d = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0)
    N = np.cross(np.gradient(P, axis=1), d)
    N = unit(N * np.sign(N[..., 1].mean()))
    if not closed:
        P, N = P[1:-1], N[1:-1]
    n, m = P.shape[:2]
    a, b = np.meshgrid(np.arange(n if closed else n - 1), np.arange(m - 1), indexing="ij")
    i, j = (a * m + b).ravel(), (((a + 1) % n) * m + b).ravel()
    T = np.vstack([np.stack([i, j, j + 1], 1), np.stack([i, j + 1, i + 1], 1)])
    V, N = P.reshape(-1, 3), N.reshape(-1, 3)
    p.add("snow", V, N, snow_uv(V, N), facing(V, T, N), np.array(tone, float))
    for k, q in ((0, 1), (n - 1, n - 2)) if caps else ():
        R, i = P[k], np.arange(m)
        out = unit(R.mean(0) - P[q].mean(0))
        if abs(R[0, 1] - R[-1, 1]) > 0.012:                   # leans on something: closed towards the foot of it
            c = (R[0] if R[0, 1] > R[-1, 1] else R[-1]).copy()
            c[1] = R[:, 1].min()
            F = np.stack([i[:-1], i[1:], np.full(m - 1, m)], 1)
        else:
            c = R.mean(0) + out * 0.006
            F = np.stack([i, (i + 1) % m, np.full(m, m)], 1)
        R = np.vstack([R, c])
        M = unit(np.vstack([N.reshape(n, m, 3)[k] * 0.45, out * 0.2]) + out)
        p.add("snow", R, M, snow_uv(R, M), facing(R, F, np.tile(out, (m + 1, 1))), np.array(tone, float))


def rings(L, n):
    """n + 1 places along a length L and one more on either side."""
    return np.linspace(-L / 2 - L / n, L / 2 + L / n, n + 3)[:, None]


def crust(p, lay, L, n, a0, a1, y, h, seed, waves=(3, 8), loose=0.012, fine=True, caps=False):
    """Snow on a rail: from a0 to a1 across, about h thick, both edges wandering a little. lay(along, across, up) gives points."""
    s = rings(L, n)
    f = a0 + loose * wave(s, waves[0], seed, L) + 0.4 * loose * wave(s, waves[1], seed + 1, L)
    b = a1 + loose * wave(s, waves[0] + 1, seed + 2, L)
    H = np.maximum(h * (1 + 0.36 * wave(s, waves[0] - 1, seed + 3, L) + 0.18 * wave(s, waves[1] - 1, seed + 4, L)), 0.3 * h)
    e = (a1 - a0) / 0.22
    q = [(0.016, -0.10), (0.0, 0.10), (0.006, 0.42), (0.024, 0.72), (0.055, 0.93)] if fine else [(0.012, -0.10), (0.0, 0.22), (0.030, 0.80)]
    A = [f + u * e for u, _ in q] + [f + (b - f) * 0.52] + [b - u * e for u, _ in q[::-1]]
    Y = [H * v for _, v in q] + [H * (1.0 + 0.08 * wave(s, waves[1] - 2, seed + 5, L))] + [H * v for _, v in q[::-1]]
    skin(p, lay(np.repeat(s, len(A), 1), np.hstack(A), y + np.hstack(Y)), caps=caps)


def bank(p, lay, L, n, a, h, w, seed, waves=(3, 7), t=(0, 0.14, 0.32, 0.50, 0.68, 0.86, 1.0), tail=0.36, k=0.8):
    """A drift against boards from a outwards (w > 0 or w < 0), h high, w wide; at both ends it runs out in a round tail,
    which the next length covers."""
    t = np.array(t)[None]
    H = lambda s: h * (1 + 0.24 * wave(s, waves[0], seed, L) + 0.10 * wave(s, waves[1], seed + 1, L))
    W = lambda s: w * (1 + 0.20 * wave(s, waves[0] + 1, seed + 2, L) + 0.08 * wave(s, waves[1] + 1, seed + 3, L))
    sheet = lambda s, g=1.0: lay(np.repeat(s, t.shape[1], 1), a + W(s) * (0.4 + 0.6 * g) * t, (H(s) * g + 0.03) * fall(t, k) - 0.03)
    skin(p, sheet(rings(L, n)))
    d = np.array([-0.05, 0, 0.06, 0.15, 0.24, 0.31, 0.35, 0.36, 0.37])[:, None] / 0.36
    g = np.clip(1 - np.clip(d, 0, 1), 0, 1) ** 0.7
    for q in (-1, 1) if tail else ():
        skin(p, sheet(q * (L / 2 + d * tail), g))


SLOPE = np.array([0, 0.10, 0.22, 0.36, 0.50, 0.64, 0.78, 0.90, 1.0])


def fall(t, k=0.85):
    """A drift from the wall outwards: rounded shoulder, hollow toe."""
    return np.clip(np.cos(np.pi / 2 * t) ** 2, 0, 1) ** k



# ------------------------------------------------------------------------------------------ soft shade

def shade(pile, reach=0.9, floor=True, deep=0.42, power=1.0, cool=(0.93, 0.97, 1.06), extra=None, skip=(), rays=96, only=None):
    """Bakes how much of the surroundings each point sees into the vertex colours."""
    P, T = pile.solid(skip)
    if extra is not None:
        P, T = np.vstack([P, extra[0]]), np.vstack([T, extra[1] + len(P)])
    if floor:
        g = np.array([[-30, 0, -30], [30, 0, -30], [30, 0, 30], [-30, 0, 30]], float)
        P, T = np.vstack([P, g]), np.vstack([T, np.array([[0, 2, 1], [0, 3, 2]]) + len(P)])
    bvh = fast.Bvh(P, T)
    for m in pile.d:
        if only and m not in only:
            continue
        V, N, U, C, t = pile.get(m)
        W = V.copy()
        if floor:                                             # what is sunk in the ground is shaded as if it stood on it
            W[:, 1] = np.maximum(W[:, 1], 0.012)
        o = fast.occlusion(W, N, bvh, reach, rays, 0.006)
        o = np.clip((o - 0.10) / 0.86, 0, 1) ** power
        c = deep + (1 - deep) * o
        tone = np.asarray(cool) ** (1 - o)[:, None]
        pile.put(m, V, N, U, np.clip(C * c[:, None] * tone, 0, 1), t)
    return pile
