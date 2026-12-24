"""Knitted things for the farmyard: the washing line with a pair of mitts for every winter of one childhood, and the grandmother's own
old pair, which has the shape of the mitts the athletes wear.

    python court_mitts.py            paints work/court/yardwool.npz
"""
import math
import os
import sys

os.environ.setdefault("NUMBA_NUM_THREADS", "6")
import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import court_fast as fast
from court_lib import WORK, SHOTS, MODELS, sstep, unit
from court_glb import read, array

SIDE = 1024
F = np.float32
TAU = math.tau
BLUE, PINK = "#2456c9", "#d42a78"
OLD = 0.77                                                    # size of the old pair against the athletes' padded mitts
KW, KH = 0.0110, 0.0094                                       # one stitch of the athletes' mitts


def hexc(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], F) / 255


def lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def grain(seed, h, w, fy, fx):
    g = np.random.default_rng(seed).uniform(-1, 1, (fy + 6, fx + 6)).astype(F)
    y, x = np.mgrid[0:h, 0:w].astype(F)
    return ndi.map_coordinates(g, [(y / h * fy + 2.5).ravel(), (x / w * fx + 2.5).ravel()], order=3, mode="nearest", prefilter=False).reshape(h, w) * 1.7


def knit(u, v, w, h):
    """Stocking stitch. Returns height 0..1, number of the stitch across and along, shade between the yarns."""
    x = u / w
    c = np.floor(x + 0.5)
    x = (x - c) * 2
    y = v / h + 0.62 * np.abs(x)
    r = np.floor(y)
    f = (y - r) * 2 - 1
    q = np.clip(1 - ((np.abs(x) - 0.5) / 0.52) ** 2, 0, 1) ** 0.65 * (0.42 + 0.58 * np.clip(1 - 0.9 * f * f, 0, 1) ** 0.5)
    q = q * (1 + 0.05 * np.sin((y * 2 + np.abs(x) * 1.5) * TAU))
    return q, c.astype(int), r.astype(int), 1 - q


def star(c, r, L=3):
    """Eight petals of a knitted star."""
    x, y = np.abs(c), np.abs(r)
    a, b = np.minimum(x, y), np.maximum(x, y)
    return (a >= 1) & (a <= L) & (b - a >= 1) & (b - a <= L)


def slopes(H, s):
    """Height in pixels to a picture of normals, green upwards."""
    gx, gy = np.gradient(H, axis=1), np.gradient(H, axis=0)
    n = np.stack([-gx * s, gy * s, np.ones_like(H)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


# ------------------------------------------------------------------------------------------ mitts on the line: shape

#        total length, width of the hand, length of the cuff, thumb, how pointed, place in the sheet x y w h, half width of the picture
STYLE = [dict(L=0.105, W=0.068, c=0.030, thumb=0.0, tip=0.0, box=(704, 274, 98, 130)),        # tied bags without a thumb
         dict(L=0.135, W=0.082, c=0.036, thumb=0.8, tip=0.0, box=(806, 482, 143, 176)),
         dict(L=0.180, W=0.105, c=0.046, thumb=1.0, tip=0.0, box=(704, 662, 162, 198)),
         dict(L=0.225, W=0.124, c=0.056, thumb=1.0, tip=0.35, box=(806, 274, 178, 204)),
         dict(L=0.268, W=0.140, c=0.066, thumb=1.0, tip=0.80, box=(704, 0, 220, 270))]
PLAIN, BLANKET, CORD = (870, 662, 150, 198), (704, 864, 320, 134), (704, 1000, 320, 22)


def width(s):
    """Half width of the picture of a style, and how far its middle is pushed to the thumb."""
    k = s["thumb"]
    return s["W"] * (0.56 + 0.17 * k), s["W"] * 0.17 * k


def flat_sd(s, x, y):
    """Distance to the outline; y runs from the edge of the cuff to the finger tip."""
    L, W, c = s["L"], s["W"], s["c"]

    def cap(ax, ay, bx, by, ra, rb):
        t = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
        return np.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay)) - (ra + (rb - ra) * t)

    def smin(a, b, k):
        h = np.maximum(k - np.abs(a - b), 0) / k
        return np.minimum(a, b) - h * h * k * 0.25
    r = 0.10 * W
    q = np.maximum(np.abs(x) - W * 0.475 + r, 0), np.maximum(np.abs(y - c / 2) - c / 2 + r, 0)
    d = np.hypot(*q) - r
    e = smin(cap(0, c + 0.20 * W, 0, L - 0.47 * W, 0.43 * W, 0.47 * W), cap(0, L - 0.50 * W, 0, L - (0.40 - 0.24 * s["tip"]) * W, 0.44 * W, (0.40 - 0.24 * s["tip"]) * W), 0.05 * W)
    if s["thumb"]:
        k, y0 = s["thumb"], c + 0.24 * W + 0.10 * (L - c)
        e = smin(e, cap(0.30 * W, y0, (0.30 + 0.40 * k) * W, y0 + 0.36 * W * k, 0.18 * W, 0.155 * W), 0.10 * W)
    return smin(d, e, 0.05 * W)


_MESH = {}


def flat_mitt(k):
    """Front and back of a mitt that hangs empty: x to the thumb, y down from the cuff, z towards us. Points, normals, picture, triangles."""
    if k in _MESH:
        return _MESH[k]
    import contourpy
    from scipy.spatial import Delaunay
    from shapely.geometry import Polygon, Point
    s = STYLE[k]
    L, W = s["L"], s["W"]
    gx, gy = np.meshgrid(np.linspace(-W * 0.7, W * 1.0, 220), np.linspace(-0.05 * L, 1.06 * L, 300))
    D = flat_sd(s, gx, gy)
    line = max(contourpy.contour_generator(gx, gy, D).lines(0.0), key=len)
    ring = Polygon(line).simplify(0.022 * W).exterior
    P = np.array(ring.coords)[:-1]
    out = [P[0]]                                              # no edge much longer than a fifth of the width
    for a, b in zip(P, np.roll(P, -1, 0)):
        m = max(int(np.ceil(np.linalg.norm(b - a) / (0.36 * W))), 1)
        out += [a + (b - a) * i / m for i in range(1, m + 1)]
    P = np.array(out[:-1])
    inner = max(contourpy.contour_generator(gx, gy, D).lines(-0.105 * W), key=len)
    Q = np.array(Polygon(inner).simplify(0.05 * W).exterior.coords)[:-1]
    mid = [(0.0, s["c"] * 0.5), (0.0, s["c"] + 0.30 * W), (0.0, s["c"] + 0.30 * W + (L - s["c"]) * 0.32), (0.0, L - 0.50 * W)]
    A = np.vstack([P, Q, [q for q in mid if flat_sd(s, *np.array(q)) < -0.2 * W]])
    T = Delaunay(A).simplices
    body = Polygon(P).buffer(1e-7)
    T = np.array([t for t in T if body.contains(Point(*A[t].mean(0))) and abs(np.cross(A[t[1]] - A[t[0]], A[t[2]] - A[t[0]])) > 1e-9])
    n, m = len(P), len(A)

    def z(x, y):
        f = np.clip(-flat_sd(s, x, y) / (0.30 * W), 0, 1)
        swell = 1.12 - 0.20 * np.exp(-((y - s["c"] - 0.02 * W) / (0.10 * W)) ** 2)
        fold = 0.05 * np.sin(y / W * 9 + x / W * 5 + k) * sstep(0.1, 0.5, f)
        return 0.135 * W * np.sqrt(np.clip(1 - (1 - f) ** 2, 0, 1)) * swell + W * 0.10 * fold
    e = 0.004 * W
    x, y = A.T
    gxz, gyz = (z(x + e, y) - z(x - e, y)) / (2 * e), (z(x, y + e) - z(x, y - e)) / (2 * e)
    N = unit(np.stack([-gxz, -gyz, np.ones(m)], 1))
    g = unit(np.stack([flat_sd(s, x + e, y) - flat_sd(s, x - e, y), flat_sd(s, x, y + e) - flat_sd(s, x, y - e)], 1))
    N[:n] = unit(np.concatenate([g[:n] * 0.92, np.full((n, 1), 0.38)], 1))
    Z = z(x, y)
    Z[:n] = 0
    V = np.concatenate([np.stack([x, y, Z], 1), np.stack([x, y, -Z], 1)])
    N = np.concatenate([N, N * [1, 1, -1]])
    hw, off = width(s)
    bx, by, bw, bh = s["box"]
    fr = np.stack([(bx + 1 + (bw - 2) * ((x - off) / (2 * hw) + 0.5)) / SIDE, (by + 1 + (bh - 2) * y / L) / SIDE], 1)
    px, py, pw, ph = PLAIN
    ba = np.stack([(px + 1 + (pw - 2) * ((x - off) / (2 * hw) + 0.5)) / SIDE, (py + 1 + (ph - 2) * np.clip(y / L, 0, 1)) / SIDE], 1)
    _MESH[k] = V, N, np.concatenate([fr, ba]), np.vstack([T, T + m]), np.concatenate([y, y])
    return _MESH[k]


# ------------------------------------------------------------------------------------------ the old pair: shape of the athletes' mitts

PAINTING = __name__ == "__main__"


def old_shape():
    """The left mitt out of the athletes' file, in the space of the hand (x to the thumb, y along it, z out of its back), and its charts.
    Once it is painted, the shape that was painted is the one that counts."""
    path = os.path.join(WORK, "yardwool.npz")
    if not PAINTING and os.path.exists(path):
        z = np.load(path)
        return z["old_h"], z["old_n"], z["old_u"], z["old_t"], z["old_lab"], int(z["old_k"])
    import skel
    j, b = read(os.path.join(MODELS, "athlete.glb"))
    node = [n for n in j["nodes"] if n.get("name") == "Mitts"][0]
    p = j["meshes"][node["mesh"]]["primitives"][0]["attributes"]
    V, N, U = (array(j, b, p[k]).astype(float) for k in ("POSITION", "NORMAL", "TEXCOORD_0"))
    T = array(j, b, j["meshes"][node["mesh"]]["primitives"][0]["indices"]).reshape(-1, 3).astype(int)
    k = V[:, 0] > 0
    T = T[k[T].all(1)]
    u, T = np.unique(T, return_inverse=True)
    T = T.reshape(-1, 3)
    M, W = skel.hand_axes("L")
    turn = lambda A: np.stack([A[:, 0], -A[:, 2], A[:, 1]], 1)   # from Y up back to Z up
    H, N = (turn(V[u]) - W) @ M, turn(N[u]) @ M
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n, lab = connected_components(coo_matrix((np.ones(len(T) * 2), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), (len(H),) * 2), False)
    return H, unit(N), U[u] * 1024, T, lab, n


GROW = 1.11                                                   # finer than on the athletes: the camera comes close


def old_charts():
    """Places the charts for both hands; returns the shape and, for either hand, the place of every point in pixels (y down)."""
    H, N, U, T, lab, n = old_shape()
    U = U * GROW
    box = []
    for c in range(n):
        q = U[lab == c]
        box.append((q.min(0), q.max(0) - q.min(0)))
    order = sorted(range(n), key=lambda c: -box[c][1][1])
    pos, x, y, row = {}, 5.0, 5.0, 0.0
    for c in order:                                           # shelves, tallest first
        w, h = box[c][1]
        if x + w + 8 > 700:
            x, y, row = 5.0, y + row + 9, 0.0
        pos[c] = (x, y)
        x, row = x + w + 9, max(row, h)
    high = y + row + 6
    ST = []
    for hand in (0, 1):
        S = np.zeros_like(U)
        for c in range(n):
            S[lab == c] = U[lab == c] - box[c][0] + np.array(pos[c]) + [0, hand * high]
        ST.append(S)
    return H, N, U, T, lab, n, ST, high


def chart_axes(H, U, T, lab, n):
    """For every chart: where along the hand (or the thumb) runs in the picture; along and across in metres."""
    A = np.zeros((len(H), 2))
    kind = np.zeros(n, int)                                   # 0 hand, 1 thumb, 2 cuff
    for c in range(n):
        m = lab == c
        h, u = H[m], U[m]
        thumb = h[:, 0].mean() > 0.062
        cuff = h[:, 1].max() < 0.004 and h[:, 1].min() < -0.08 and np.ptp(h[:, 0]) > 0.12
        ax = unit(np.array([0.60, 0.78, -0.18])) if thumb else np.array([0.0, 1.0, 0.0])
        e = np.array([(a, b) for t in T[m[T[:, 0]]] for a, b in ((t[0], t[1]), (t[1], t[2]))])
        px = np.linalg.norm(U[e[:, 0]] - U[e[:, 1]], axis=1).sum() / max(np.linalg.norm(H[e[:, 0]] - H[e[:, 1]], axis=1).sum(), 1e-9)
        g = np.linalg.lstsq(np.c_[u - u.mean(0), np.ones(len(u))], h @ ax, rcond=None)[0][:2]
        g = g / np.linalg.norm(g)
        if abs(g[0]) > 0.9 or abs(g[1]) > 0.9:                # stitches lie square in the picture
            g = np.round(g)
        A[m] = np.stack([(u @ g), (u @ np.array([-g[1], g[0]]))], 1) / px
        kind[c] = 2 if cuff else 1 if thumb else 0
    return A, kind


def weave(u, v, q):
    """A darn: threads up and down, threads through them, over and under."""
    i, j = np.floor(u / q), np.floor(v / q)
    fu, fv = u / q - i - 0.5, v / q - j - 0.5
    a = np.cos(np.pi * fu).clip(0) ** 0.6 * (0.52 + 0.48 * np.cos(np.pi * (v / q - 0.5) + np.pi * i))
    b = np.cos(np.pi * fv).clip(0) ** 0.6 * (0.52 - 0.48 * np.cos(np.pi * (u / q - 0.5) + np.pi * j))
    return np.maximum(a, b), i.astype(int), a > b


#        hand, middle on the hand, from the back?, half sizes, turned, yarn
DARNS = [(1, (-0.020, 0.202), 1, (0.031, 0.025), 0.10, "#e8dcc2"),        # finger tip: undyed
         (0, (-0.047, 0.052), 1, (0.023, 0.030), -0.22, "#3f68c4"),       # edge of the hand: the blue of the child's cuffs
         (0, (0.094, 0.092), 1, (0.019, 0.021), 0.35, "#6d5b4c")]         # thumb: brown sheep


def paint_old(C, G):
    """Beet pink that has seen forty winters: pale where the sun and the snow took it, fulled in the palm, darned three times."""
    H, N, U, T, lab, n, ST, high = old_charts()
    A, kind = chart_axes(H, U, T, lab, n)
    pale, deep, dust = hexc("#e3a0b6"), hexc("#bb2f6b"), hexc("#dcc6c3")
    for hand in (0, 1):
        S = np.stack([ST[hand][:, 0], SIDE - ST[hand][:, 1]], 1)
        att = np.concatenate([H, N, A, lab[:, None].astype(float)], 1)
        X, tri = fast.raster(S.astype(np.float64), T.astype(np.int64), att.astype(np.float64), (SIDE, SIDE), np.zeros(len(T)), 5.0)
        X, tri = X[::-1], tri[::-1]
        on = tri >= 0
        jj, ii = np.nonzero(on)
        q = X[jj, ii]
        P, M, al, ac = q[:, :3], q[:, 3:6], q[:, 6], q[:, 7]
        ch = lab[T[tri[jj, ii], 0]]
        k = kind[ch]
        nz = lambda sd, fy, fx: grain(sd + hand * 50, SIDE, SIDE, fy, fx)[jj, ii]
        n1, n2, n3, n4 = nz(1, 9, 9), nz(2, 34, 34), nz(3, 120, 120), nz(4, 330, 330)
        hgt, col = np.zeros(len(P)), np.zeros((len(P), 3))
        back = M[:, 2] > 0
        for c in range(n):
            m = ch == c
            if not m.any():
                continue
            u, v = ac[m], al[m]
            if kind[c] == 2:                                  # turned cuff: ribs all round
                w = np.ptp(A[lab == c][:, 1]) / 30
                rb = np.abs(np.cos((u - A[lab == c][:, 1].min()) / w * np.pi)) ** 0.8
                row = (v / KH) % 1.0
                st = np.clip(1 - 0.9 * (row * 2 - 1) ** 2, 0, 1) ** 0.5
                band = (P[m][:, 1] < -0.080) & (P[m][:, 1] > -0.094) & (np.hypot(P[m][:, 0], P[m][:, 2]) > 0.070)
                t = (0.78 + 0.22 * sstep(0.05, 0.5, rb)) * (0.90 + 0.10 * st)
                hgt[m] = 0.0020 * rb + 0.0006 * st * sstep(0.1, 0.5, rb)
                pat = band
            else:
                tgt = np.array([-0.0085, 0.118]) if kind[c] == 0 else np.array([0.084, 0.090])
                i0 = np.argmin(np.hypot(H[lab == c][:, 0] - tgt[0], H[lab == c][:, 1] - tgt[1]))
                a0 = A[lab == c][i0]
                rel = H[lab == c][i0][:2] - tgt
                hh, cc, rr, d = knit(u - a0[1], v - a0[0] + rel[1] + KH / 2, KW, KH)
                dots = ((cc + 2 * ((rr // 4) % 2)) % 4 == 0) & (rr % 4 == 0)
                isback = N[lab == c][:, 2].mean() > 0.2
                if kind[c] == 0 and isback:
                    pat = star(cc, rr) | ((np.abs(cc) == 8) & (rr % 2 == 0)) | (dots & (np.abs(rr) > 9)) | (dots & (np.abs(cc) > 9))
                else:
                    pat = dots
                t = 1 - 0.42 * sstep(0.40, 1.0, d)
                hgt[m] = 0.0019 * hh
            col[m] = t[:, None]
            col[m] = col[m] * np.where(pat[:, None], 0.0, 1.0) - pat[:, None] * t[:, None]     # negative marks the pattern
        t, pat = np.abs(col[:, :1]), col[:, :1] < 0
        # fading: most on the back and the finger tips, least under the turned cuff
        sun = np.clip(0.50 + 0.30 * n1 + 0.16 * n2 + 0.30 * sstep(-0.2, 0.9, M[:, 2]) + 0.22 * sstep(0.12, 0.23, P[:, 1]) - 0.30 * (k == 2) * sstep(-0.4, 0.5, -M[:, 2]), 0, 1)[:, None]
        base = deep * 1.12 + (pale - deep * 1.12) * (0.38 + 0.62 * sun)
        patc = deep * 0.86 + (pale * 0.80 - deep * 0.86) * (0.10 + 0.42 * sun)
        c = np.where(pat, patc, base)
        worn = np.clip(0.45 * n1 + 0.4 * n2 + 0.9 * sstep(0.13, 0.235, P[:, 1]) + 0.9 * sstep(0.10, 0.13, P[:, 0]) - 0.62, 0, 1)
        c = c + (dust - c) * (0.42 * worn + 0.10 * np.clip(n4, 0, 1))[:, None]
        t = t + (0.94 - t) * (0.55 * worn)[:, None]            # fulled: the stitches run together
        hgt = hgt * (1 - 0.55 * worn) + 0.00022 * n4 + 0.00030 * n3
        c = c * t * (1 + 0.035 * n4 + 0.03 * n3)[:, None]
        for w, (x, y), bk, (hx, hy), a, yarn in DARNS:
            if w != hand:
                continue
            near = np.hypot(P[:, 0] - x, P[:, 1] - y) + 9.0 * (back != bool(bk))
            i0 = np.argmin(near)
            m = (ch == ch[i0]) & (near < 0.08)
            u, v = ac[m] - ac[i0], al[m] - al[i0]
            u, v = u * math.cos(a) + v * math.sin(a), -u * math.sin(a) + v * math.cos(a)
            u, v = u + 0.0007 * n2[m], v + 0.0007 * n1[m]
            q_ = 0.0056
            h, i, warp = weave(u, v, q_)
            rng = np.random.default_rng(7 + int(x * 1e3) % 91)
            la, lb = rng.uniform(-0.004, 0.006, 64), rng.uniform(-0.004, 0.006, 64)
            j = np.floor(v / q_).astype(int)
            A_ = (np.abs(u) < hx * np.sqrt(np.clip(1 - 0.35 * (v / hy) ** 2, 0, 1))) & (np.abs(v) < hy + la[i % 64])
            B_ = (np.abs(v) < hy * np.sqrt(np.clip(1 - 0.35 * (u / hx) ** 2, 0, 1))) & (np.abs(u) < hx + lb[j % 64])
            in_ = (A_ & warp) | (B_ & ~warp) | (A_ & B_)
            y_ = hexc(yarn) * (0.94 + 0.10 * np.where(warp, 1.0, 0.0) + 0.05 * n3[m])[:, None] * (0.50 + 0.52 * h ** 0.7)[:, None]
            idx = np.nonzero(m)[0][in_]
            c[idx] = y_[in_]
            hgt[idx] = 0.0008 + 0.0024 * h[in_]
            ed = m.nonzero()[0][~in_]                          # the wool round a darn is drawn together
            e = np.maximum(np.abs(u) - hx, np.abs(v) - hy)[~in_]
            c[ed] *= (1 - 0.24 * np.exp(-(np.clip(e, 0, 1) / 0.004) ** 2))[:, None]
        C[jj, ii], G[jj, ii] = np.clip(c, 0, 1), hgt * 1024 * GROW * 1.165    # height in pixels of the picture
    return high


# ------------------------------------------------------------------------------------------ pictures for the line, the blanket, the string

def paint_line(C, G):
    for k, s in enumerate(STYLE):
        bx, by, bw, bh = s["box"]
        ss = 3
        y, x = (np.mgrid[0:bh * ss, 0:bw * ss].astype(float) + 0.5) / ss
        hw, off = width(s)
        x = (x / bw - 0.5) * 2 * hw + off
        y = y / bh * s["L"]
        n = 2 * round(s["W"] / (0.0066 + 0.0042 * s["W"] / 0.14) / 2)      # small mitts are knitted with fewer, finer stitches
        w = s["W"] / n
        c, hgt = figures(k, s, x, y, w, w * 0.86, 100 + k)
        dn = lambda q: q.reshape(bh, ss, bw, ss, -1).mean((1, 3)).squeeze()
        C[by:by + bh, bx:bx + bw], G[by:by + bh, bx:bx + bw] = dn(c), dn(hgt) * bh / s["L"]
    bx, by, bw, bh = PLAIN
    s = dict(L=0.20, W=0.12, c=0.049, thumb=1.0)
    y, x = (np.mgrid[0:bh * 3, 0:bw * 3].astype(float) + 0.5) / 3
    c, hgt = figures(9, s, (x / bw - 0.5) * 0.17, y / bh * 0.20, 0.0086, 0.0074, 140)
    dn = lambda q: q.reshape(bh, 3, bw, 3, -1).mean((1, 3)).squeeze()
    C[by:by + bh, bx:bx + bw], G[by:by + bh, bx:bx + bw] = dn(c), dn(hgt) * bh / 0.20


def figures(k, s, x, y, w, h, seed):
    """One mitt as a picture: ribbed blue cuff, undyed wool, a pattern that gets richer with the years."""
    L, W, c0 = s["L"], s["W"], s["c"]
    H, wd = x.shape
    q, c, r, d = knit(x, y - c0, w, h)
    n1, n2 = grain(seed, H, wd, 7, 6), grain(seed + 1, H, wd, 60, 50)
    t = (0.95 + 0.03 * n1 + 0.03 * n2) * (1 - 0.40 * sstep(0.40, 1.0, d))
    R = int(round((L - c0) / h))
    pat = np.zeros_like(x, bool)
    m = R // 2 - 1
    if k == 1:
        pat = ((r == m) | (r == m + 3)) & (c % 2 == 0) | (r == m + 1) & (c % 2 != 0) & False
    elif k == 2:
        for a in (2, 7, 12):
            pat |= (r == a) | ((r == a + 2) & (c % 2 == 0))
    elif k == 3:
        z = np.abs((c % 8) - 4)
        pat = ((r - 4 == z) | (r - 6 == z)) | ((r > 12) & (r % 4 == 0) & ((c + 2 * ((r // 4) % 2)) % 4 == 0))
    elif k == 4:
        a = m - 1
        pat = star(c, r - a) | ((np.abs(c) == 6) & (r % 2 == 0) & (np.abs(r - a) <= 8)) | ((np.abs(r - a) == 8) & (c % 2 == 0) & (np.abs(c) <= 6))
        pat |= ((r - a > 9) | (np.abs(c) > 8)) & (r % 4 == 0) & ((c + 2 * ((r // 4) % 2)) % 4 == 0)
    wool = hexc("#f1ebdd")
    col = np.where(pat[..., None], wool * 0.46 * np.array([1.0, 0.95, 0.88]), wool)
    if k == 2:                                                # knitted by the light of a lamp: the grandmother ran out of the dark yarn
        col = np.where((pat & (r >= 12))[..., None], wool * np.array([0.66, 0.60, 0.52]), col)
    col = col * t[..., None]
    hgt = 0.17 * w * q * 1.05
    # cuff
    p = W / 12
    rb = np.abs(np.cos(x / p * np.pi)) ** 0.8
    st = np.clip(1 - 0.9 * ((y / h) % 1.0 * 2 - 1) ** 2, 0, 1) ** 0.5
    blue = hexc(BLUE) * (1.10 + 0.06 * n1[..., None])
    band = ((y > c0 * 0.66) & (y < c0 * 0.66 + h * 1.6))[..., None] if k >= 2 else np.zeros(x.shape + (1,), bool)
    cuff = np.where(band, wool * 0.95, blue) * ((0.60 + 0.42 * sstep(0.05, 0.55, rb)) * (0.86 + 0.14 * st))[..., None]
    e = y < c0
    col = np.where(e[..., None], cuff, col * (1 - 0.35 * np.exp(-((y - c0) / (0.05 * W)) ** 2))[..., None])
    hgt = np.where(e, 0.22 * p * rb + 0.04 * p * st, hgt) + 0.0030 * sstep(c0 + 0.0006, c0 - 0.0006, y) * (W / 0.14)
    return np.clip(col, 0, 1), hgt


def paint_rest(C, G):
    bx, by, bw, bh = BLANKET                                   # u across the blanket, v along the way it is folded: woven, with stripes
    y, x = np.mgrid[0:bh, 0:bw].astype(float)
    n1, n2 = grain(61, bh, bw, 5, 12), grain(62, bh, bw, 70, 160)
    stripe = lambda u: sum(((sstep(p - 0.006, p + 0.006, u) * sstep(q + 0.006, q - 0.006, u))[..., None] * (hexc(h) - hexc("#b9ad99")) for p, q, h in
                            ((0.10, 0.20, "#4a4038"), (0.23, 0.26, "#e6dcc8"), (0.29, 0.44, BLUE), (0.47, 0.50, "#e6dcc8"), (0.74, 0.80, "#4a4038"), (0.84, 0.87, "#e6dcc8"))), hexc("#b9ad99"))
    k = 4.0                                                   # thick yarn, woven two over two under
    X, Y = x + 0.7 * n1, y + 0.7 * n2
    i, j = np.floor(X / k), np.floor(Y / k)
    over = (i + j) % 4 < 2
    fx, fy = X / k - i, Y / k - j
    along = lambda a, b: ((a + b) % 4 % 2 + 0)                # which half of its float this crossing is
    lx, ly = (along(i, j) + fx) / 2, (along(i, j) + fy) / 2
    body = lambda f, l: np.sin(np.clip(f, 0, 1) * math.pi) ** 0.55 * (0.45 + 0.55 * np.sin(np.clip(l, 0, 1) * math.pi) ** 0.6)
    h = np.where(over, body(fx, ly), 0.86 * body(fy, lx))
    ply = 0.5 + 0.5 * np.sin(np.where(over, Y * 1.0 + X * 1.4, X * 1.0 + Y * 1.4) * TAU / 4.6)
    warp, weft = stripe((i + 0.5) * k / bw), hexc("#a99c88")
    c = np.where(over[..., None], warp, 0.62 * warp + 0.38 * weft)
    c = c * (0.62 + 0.38 * h + 0.06 * (ply - 0.5) + 0.06 * n1 + 0.04 * n2)[..., None]
    from scipy.ndimage import gaussian_filter
    c = 0.65 * c + 0.35 * gaussian_filter(c, (0.9, 0.9, 0))
    C[by:by + bh, bx:bx + bw] = np.clip(c, 0, 1)
    G[by:by + bh, bx:bx + bw] = 1.5 * h + 0.3 * ply * h + 0.4 * n2
    bx, by, bw, bh = CORD
    y, x = np.mgrid[0:bh, 0:bw].astype(float)
    b = np.sin(((x / bw * 24 + y / bh) % 1.0) * math.pi) ** 0.7
    C[by:by + bh, bx:bx + bw] = (hexc("#d9ccb2") * (0.52 + 0.50 * b)[..., None]).clip(0, 1)
    G[by:by + bh, bx:bx + bw] = 2.6 * b


# ------------------------------------------------------------------------------------------ pieces

WOOLS = ["#efe7d6", "#d9ccb4", "#e9dcc0", "#c3b49b", "#e4ddd0", "#cfc3b2", "#b7a88f", "#ebe2d0", "#a89c8c", "#dccbab", "#d5cdc0", "#c0ae90", "#e6dac4", "#cbbfa9"]
ROPE_AT, ROPE_SAG = 2.16, 0.24                                # height of the rope at the poles, how far it hangs through
HALF = 3.0


def rope_y(x):
    return ROPE_AT - ROPE_SAG * (1 - (np.asarray(x, float) / HALF) ** 2)


def line():
    """Fourteen winters of one child on a washing line, the first on the left. The fifth has only one mitt: the other lies under some snow."""
    from court_yardkit import Joiner, pole, dome, heap, slat, arr, shade
    J = Joiner(820)
    p, rng = J.p, np.random.default_rng(12)
    for s, bend in ((-1, 0.07), (1, -0.05)):                  # two crooked young birches, forked where the rope lies
        x = s * HALF
        c = lambda t: arr(x + bend * math.sin(t * 2.6) + s * 0.16 * (1 - t), -0.06 + t * (ROPE_AT + 0.05), 0.05 * math.sin(t * 4 + s))
        t = np.linspace(0, 1, 7)
        pole(J, [c(q) for q in t], 0.046 - 0.012 * t, 7, "plank0", 0.92, (0, 0), 0.07)
        top = c(1.0)
        for q, (dx, dz, h) in enumerate(((0.05, 0.085, 0.24), (-0.03, -0.095, 0.17))):
            e = top + arr(dx * s, h, dz)
            pole(J, [top - arr(0, 0.05, 0), top + arr(dx * s * 0.5, 0.05, dz * 0.75), e], [0.030, 0.024, 0.016], 6, "plank0", 0.92, (0, 1), 0.06)
            dome(p, e + arr(0, -0.004, 0), (0.025, 0.025), 0.032, 7, seed=40 + q + int(s), square=2.0, k=(1.0, 0.94, 0.58), f=(-0.12, 0.42, 0.88))
        for k in range(2):
            y = 0.8 + 0.5 * k + 0.1 * s
            b = c(y / (ROPE_AT + 0.05))
            pole(J, [b, b + arr(0.05 * (1 if k else -1), 0.045, 0.03)], [0.015, 0.011], 5, "plank0", 0.85, (0, 1), 0.0)
        f = c(0.03)
        heap(p, f[0] - 0.02, f[0] + 0.02, f[2] - 0.02, f[2] + 0.02, 0.17, 0.50, 0.019, 60 + s, 1, 1, 4, 0.0, np.array([0, 0.14, 0.34, 0.64, 1.0]))
        w = [arr(top[0] + math.cos(a) * 0.040, top[1] + 0.005 + a * 0.004, top[2] + math.sin(a) * 0.040) for a in np.linspace(0, 2 * math.tau, 15)]
        J.tube(w, 0.0075, 4, strip="rope")
        J.tube([w[-1], w[-1] + arr(0.02 * s, -0.10, 0.02), w[-1] + arr(0.03 * s, -0.24, 0.015)], 0.0075, 4, strip="rope", tint=0.95)
    xs = np.linspace(-HALF, HALF, 33)
    J.tube(np.stack([xs, rope_y(xs), 0 * xs], 1), 0.0085, 4, strip="rope", tint=1.0)
    # the winters
    grow = np.linspace(0, 1, 14)
    size = 0.110 + 0.222 * grow ** 0.95                       # the last pair is as big as the mitts the athletes wear
    kind = [0, 0, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 4, 4]
    wide = np.array([2 * width(STYLE[k])[0] / STYLE[k]["L"] for k in kind]) * size
    gap = 0.018 + 0.012 * grow
    room = 2 * wide + gap
    free = (2 * HALF - 0.42 - room.sum()) / 13
    x = -HALF + 0.21
    for i, k in enumerate(kind):
        for h in (0, 1):
            cx = x + wide[i] * (0.5 + h) + gap[i] * h
            if (i, h) == (4, 1):
                continue
            hang(J, k, size[i], cx, h, WOOLS[i], rng, i)
        x += room[i] + free
    shade(p, 0.45, deep=0.46)
    return p, None


def hang(J, k, L, cx, hand, wool, rng, i):
    """One mitt with its peg: hand 0 has the thumb on the right, 1 on the left; both show their backs to the court."""
    from court_yardkit import slat, arr, facing
    V, N, U, T, y = flat_mitt(k)
    f = L / STYLE[k]["L"]
    off = width(STYLE[k])[1]
    s = 1 if hand == 0 else -1
    V = (V - [off, 0, 0]) * f
    bend, curl = rng.uniform(-0.10, 0.22), rng.uniform(-0.25, 0.25)
    q = V[:, 1] / L
    P = np.stack([V[:, 0] * s, -V[:, 1], V[:, 2]], 1)
    P[:, 2] += L * (bend * q ** 2) + V[:, 0] * s * curl * q ** 1.5 * 0.5      # frozen stiff, still swung by yesterday's wind
    M = np.stack([N[:, 0] * s, -N[:, 1], N[:, 2]], 1)
    M[:, 1] += -M[:, 2] * -2 * bend * q
    a, b = rng.normal() * 0.05, rng.normal() * 0.10            # hangs a little askew, turned a little
    ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
    R = np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]]) @ np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]])
    at = arr(cx, float(rope_y(cx)) - 0.004, 0.0)
    P, M = P @ R.T + at, unit(M @ R.T)
    tint = lin(hexc(wool)) / lin(hexc("#f1ebdd")) * rng.uniform(0.94, 1.02)
    e = sstep(STYLE[k]["c"] * f * 0.98, STYLE[k]["c"] * f * 1.06, V[:, 1])[:, None]
    J.p.add("wool", P, M, U, facing(P, T, M), np.clip(1 + (tint - 1) * e, 0, 1.0))
    h = 0.070
    w = rng.normal() * 0.06
    t = arr(math.sin(w), math.cos(w), 0)
    slat(J, at + t * -0.034 + arr(0, 0, 0.002), at + t * (h - 0.034) + arr(0, 0, 0.002), 0.014, 0.034, up=(0, 0, 1), strip="plank0", tint=arr(1.0, 0.93, 0.80), bev=0.004, ends=(0, 1), back=True)


def old_mitts():
    """The grandmother's pair, lying on their palms, fingers away from us, tied together between the cuffs."""
    from court_yardkit import Joiner, Pile, arr, facing, shade
    H, N, U, T, lab, n, ST, high = old_charts()
    J = Joiner(870)
    p = J.p
    H = H.copy()
    # empty for years: flat, the finger ends sunk down, the cuff no longer round
    def lay(q):
        q = np.array(q, float)
        lo = q[:, 2] < 0
        q[:, 2] *= np.where(lo, 0.46, 0.62) * (1 - 0.14 * sstep(0.02, -0.06, q[:, 1]))
        q[:, 2] *= 1 - 0.22 * sstep(0.10, 0.24, q[:, 1])
        q[:, 2] -= 0.030 * sstep(0.05, 0.25, q[:, 1]) ** 1.2 - 0.010 * sstep(-0.02, -0.11, q[:, 1])
        q[:, 2] += 0.004 * np.sin(q[:, 0] * 46 + q[:, 1] * 30) * sstep(-0.03, 0.03, q[:, 1]) * ~lo
        return q
    e = 0.002
    A = lay(H)
    J_ = np.stack([(lay(H + e * v) - lay(H - e * v)) / (2 * e) for v in np.eye(3)], 2)
    M = unit(np.einsum("nij,nj->ni", np.linalg.inv(J_).transpose(0, 2, 1), N))
    low = A[:, 2].min()
    # inside of the cuff: dark wool, so that nobody looks through
    a = np.arange(15) / 14 * TAU
    sq = (np.abs(np.cos(a)) ** 2.4 + np.abs(np.sin(a)) ** 2.4) ** (-1 / 2.4)
    rings = [(-0.0850, 0.0548), (-0.066, 0.0540), (-0.040, 0.0490), (-0.005, 0.0430), (0.030, 0.0330)]
    I = lay(np.concatenate([np.stack([np.cos(a) * sq * r * 1.02, np.full(15, y), np.sin(a) * sq * r * 0.94], 1) for y, r in rings] + [arr(0, 0.040, 0)[None]]))
    IT = [t for k in range(4) for j in range(14) for t in ((k * 15 + j, k * 15 + j + 1, k * 15 + j + 16), (k * 15 + j, k * 15 + j + 16, k * 15 + j + 15))] + [(60 + j, 61 + j, 75) for j in range(14)]
    IN = np.concatenate([np.stack([-np.cos(a), 0 * a - 0.2, -np.sin(a)], 1)] * 5 + [arr(0, -1, 0)[None]])
    IC = np.concatenate([np.repeat([0.46, 0.34, 0.20, 0.09, 0.05], 15), [0.04]])
    ends = []
    for hand in (0, 1):
        s = 1 if hand == 0 else -1                            # the left one lies on the left, thumbs inwards
        turn = 0.13 * s
        c, d = math.cos(turn), math.sin(turn)

        def put(q, v=False):
            x, y, z = q[:, 0] * s, q[:, 1], q[:, 2]
            w = np.stack([x, z if v else z - low, -y], 1)
            w = np.stack([w[:, 0] * c + w[:, 2] * d, w[:, 1], -w[:, 0] * d + w[:, 2] * c], 1)
            return w if v else w * OLD + [-s * 0.1065, 0.0005, 0.038]
        P, Q = put(A), put(M, True)
        uv = ST[hand] / SIDE
        p.add("wool", P, Q, uv, facing(P, T, Q))
        P, Q = put(I), put(IN, True)
        uv = np.stack([np.concatenate([np.tile(a / TAU, 5), [0.5]]) * 400 + 20, np.full(76, 300 + 461 * hand)], 1) / SIDE
        p.add("wool", P, unit(Q), uv, facing(P, np.array(IT), Q), IC)
        ends.append(put(lay(np.array([[0.056, -0.1080, 0.020]])))[0])
    knot(J, ends[0], ends[1])
    shade(p, 0.12, floor=True, deep=0.40, cool=(0.98, 0.94, 0.99))
    return p, None


def cord(J, P, r=0.0024, sides=4, tint=1.0):
    """The string in the wool sheet."""
    from court_yardkit import facing
    P = np.asarray(P, float)
    d = unit(np.gradient(P, axis=0))
    sv = unit(np.cross(d[0], (0, 1, 0)))
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    a = np.arange(sides + 1) / sides * TAU
    x0, y0, w, h = CORD
    V, N, U = [], [], []
    for k in range(len(P)):
        sv = unit(sv - d[k] * (sv @ d[k]))
        o = np.cos(a)[:, None] * sv + np.sin(a)[:, None] * np.cross(d[k], sv)
        f = 1 if 0 < k < len(P) - 1 else 0.7
        V.append(P[k] + o * r * f)
        N.append(o)
        q = abs((run[k] / 0.40 + 1) % 2 - 1)                  # there and back, inside its strip
        U.append(np.stack([np.full(sides + 1, (x0 + 3 + (w - 6) * q) / SIDE), (y0 + 1 + (h - 2) * np.arange(sides + 1) / sides) / SIDE], 1))
    i, j = np.meshgrid(np.arange(sides), np.arange(len(P) - 1))
    b = (j * (sides + 1) + i).ravel()
    T = np.vstack([np.stack([b, b + 1, b + sides + 2], 1), np.stack([b, b + sides + 2, b + sides + 1], 1)])
    V, N = np.concatenate(V), np.concatenate(N)
    J.p.add("wool", V, N, np.concatenate(U), facing(V, T, N), tint)


def curve(pts, n):
    from court_lib import Curve
    c = Curve([np.asarray(q, float) for q in pts])
    return c.at(np.linspace(0, 1, n))


def knot(J, a, b):
    """A string from cuff to cuff with a bow in the middle, lying on whatever the mitts lie on."""
    from court_yardkit import arr
    r = 0.0026
    m = arr(0.004, 0.0075, 0.158)
    for q, s in ((a, -1), (b, 1)):
        ring = [q + arr(0.0, 0.010 * math.sin(t), 0.0) + arr(-s * 0.002, 0, 0.0105 * math.cos(t) - 0.002) for t in np.linspace(-0.6, TAU - 0.9, 9)]      # through the edge of the cuff
        cord(J, ring, r)
        cord(J, curve([ring[-1], q + arr(s * -0.006, -0.014, 0.016), arr(q[0] * 0.72, r + 0.001, q[2] + 0.024), arr(q[0] * 0.40 + 0.004, r, 0.166 + 0.006 * s), m + arr(s * 0.010, -0.003, 0.0)], 11), r)
        loop = [m, m + arr(s * 0.020, 0.006, -0.012), m + arr(s * 0.052, 0.002, -0.017), m + arr(s * 0.066, -0.003, 0.002), m + arr(s * 0.046, -0.003, 0.018), m + arr(s * 0.016, 0.003, 0.010), m]
        cord(J, curve(loop, 13), r)
        cord(J, curve([m, m + arr(s * 0.012, 0.000, 0.020), m + arr(s * 0.024, -0.0048, 0.034), m + arr(s * (0.050 if s > 0 else 0.034), -0.0048, 0.050)], 6), r)
    for t0 in (0.0, 1.5):                                      # the knot itself: two turns
        cord(J, [m + arr(0.0075 * math.cos(t) * math.cos(t0) , 0.0062 * math.sin(t) + 0.001, 0.0075 * math.cos(t) * math.sin(t0) ) for t in np.linspace(0, TAU, 9)], r * 1.1)


PIECES = dict(Line=(line, dict(rope=ROPE_AT, winters=14)), OldMitts=(old_mitts, None))


def paint():
    C, G = np.full((SIDE, SIDE, 3), 0.62, F), np.zeros((SIDE, SIDE), F)
    high = paint_old(C, G)
    paint_line(C, G)
    paint_rest(C, G)
    return C, slopes(G, 0.85) * 0.5 + 0.5, high


if __name__ == "__main__":
    from PIL import Image
    C, N, high = paint()
    b = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    os.makedirs(SHOTS, exist_ok=True)
    H, M, U, T, lab, n = old_shape()
    np.savez(os.path.join(WORK, "yardwool.npz"), C=b(C), N=b(N), old_h=H, old_n=M, old_u=U, old_t=T, old_lab=lab, old_k=n)
    Image.fromarray(b(C)).save(os.path.join(SHOTS, "sheet_wool.jpg"), quality=92)
    Image.fromarray(b(N)).save(os.path.join(SHOTS, "sheet_wool_n.jpg"), quality=90)
    print("wool painted, one old mitt takes", round(high), "rows")
