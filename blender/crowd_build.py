"""Reduces, unwraps and paints the people on the stand:  python crowd_build.py [side of the working picture]
Writes public/models/crowd.glb. One node per figure, one shared picture of 1024 x 1024.
COLOR_0: red = how far a point goes along when they cheer, green = takes the dye."""
import math
import os
import sys
import time

os.environ.setdefault("NUMBA_NUM_THREADS", "6")
import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crowd_model as M
from crowd_paint import paint
from court_lib import MODELS, SHOTS, Part, unwrap, pack, smooth_normals, unit, weld
from court_fast import _simplify, Bvh, occlusion, raster
from court_glb import Glb, jpeg

MAX = 898
WEIGHT = dict(skin=9, beard=5, tash=8, hair=4, hair2=4, knit=4, knit2=5, linen=4, leather=1.0, glass=8, mitt=5, scarf=3, strap=7, metal=5, fur=3, felt=0.5, trousers=0.4, sock=2,
              babycoat=2, skirt=0.6)


def cut(P, T, s):
    """Split triangles along the line s = 0. Returns points, triangles, side of each triangle (True where s < 0)."""
    s = np.where(np.abs(s) < 1e-5, 1e-5, s)
    neg = s < 0
    k = neg[T].sum(1)
    out, lab = [T[k == 0], T[k == 3]], [np.zeros((k == 0).sum(), bool), np.ones((k == 3).sum(), bool)]
    mids, new = {}, [P]
    n = len(P)

    def mid(a, b):
        nonlocal n
        q = (a, b) if a < b else (b, a)
        if q not in mids:
            t = np.clip(s[q[0]] / (s[q[0]] - s[q[1]]), 0.06, 0.94)
            new.append((P[q[0]] + (P[q[1]] - P[q[0]]) * t)[None])
            mids[q] = n
            n += 1
        return mids[q]
    tr, lb = [], []
    for t in T[(k == 1) | (k == 2)]:
        one = neg[t].sum() == 1
        i = int(np.argmax(neg[t] == one))
        a, b, c = t[i], t[(i + 1) % 3], t[(i + 2) % 3]
        ab, ac = mid(a, b), mid(a, c)
        tr += [(a, ab, ac), (ab, b, c), (ab, c, ac)]
        lb += [bool(neg[a]), bool(neg[b]), bool(neg[b])]
    if tr:
        out.append(np.array(tr))
        lab.append(np.array(lb))
    return np.concatenate(new), np.concatenate(out).astype(np.int64), np.concatenate(lab)


def dist(g, X, only):
    best = np.full(len(X), 1.0)
    P = [X[:, 0], X[:, 1], X[:, 2]]
    for i, p in enumerate(g.p):
        if only[i]:
            m = ((X > p.lo) & (X < p.hi)).all(1)
            if m.any():
                best[m] = np.minimum(best[m], np.broadcast_to(p.f([q[m] for q in P]), (int(m.sum()),)))
    return best


def reduce(g, seed):
    dy = np.array([p.mat in M.DYED for p in g.p])
    v = M.field(g, 0.0105, seed)
    P, Q = v.quads()
    T = np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    d = dist(g, P, dy) - dist(g, P, ~dy)
    P, T, lab = cut(P, T, d)
    own, _ = M.owner(g, P)
    w = np.array([WEIGHT.get(p.mat, 1.0) for p in g.p])[own]
    N = smooth_normals(P, T)
    w = w * np.where((N[:, 2] < -0.3) & (P[:, 1] < 1.0), 0.45, 1.0)          # their backs are never seen from the court
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    key = np.minimum(E[:, 0], E[:, 1]) * len(P) + np.maximum(E[:, 0], E[:, 1])
    o = np.argsort(key, kind="stable")
    ks, la = key[o], np.tile(lab, 3)[o]
    j = np.nonzero((ks[1:] == ks[:-1]) & (la[1:] != la[:-1]))[0]
    e = np.concatenate([o[j], o[j + 1]])
    B = np.stack([e % len(T), e // len(T)], 1).astype(np.int64)
    P2, T2 = _simplify(P, T, w, B, MAX, 14.0, 2e-5, 0.22)
    u = np.unique(T2)
    m = np.full(len(P2), -1)
    m[u] = np.arange(len(u))
    P2, T2 = P2[u], m[T2]
    # which side a triangle is on now
    c = np.zeros(len(T2))
    for a, b, cc in ((1 / 3, 1 / 3, 1 / 3), (0.6, 0.2, 0.2), (0.2, 0.6, 0.2), (0.2, 0.2, 0.6)):
        X = P2[T2[:, 0]] * a + P2[T2[:, 1]] * b + P2[T2[:, 2]] * cc
        c += np.sign(dist(g, X, dy) - dist(g, X, ~dy))
    lab = c < 0
    return P2, T2, lab, v


def charts(g, P, T, lab):
    """Separate charts for dyed and undyed cloth. Returns one mesh with chart coordinates in metres (faces drawn larger)."""
    out = [[], [], [], [], [], []]
    nv = ni = 0
    for q in (False, True):
        t = T[lab == q]
        if not len(t):
            continue
        u = np.unique(t)
        m = np.full(len(P), -1)
        m[u] = np.arange(len(u))
        p2, t2, uv, isl, src = unwrap(P[u], m[t], smooth=8, small=9)
        own, _ = M.owner(g, p2)
        for k in np.unique(isl):
            i = isl == k
            mats = [g.p[o].mat for o in own[i]]
            head = np.mean([x in ("skin", "glass", "tash") for x in mats])
            f = 1.0 + 0.75 * min(head * 2, 1)
            c = p2[i].mean(0)
            fn = np.cross(p2[t2[:, 1]] - p2[t2[:, 0]], p2[t2[:, 2]] - p2[t2[:, 0]])[np.isin(t2[:, 0], np.nonzero(i)[0])].sum(0)
            fn = unit(fn)
            if fn[1] < -0.6 or (fn[2] < -0.55):
                f *= 0.62
            elif c[1] < 0.42:
                f *= 0.80
            uv[i] *= f
        out[0].append(p2); out[1].append(t2 + nv); out[2].append(uv); out[3].append(isl + ni); out[4].append(u[src]); out[5].append(np.full(len(p2), q))
        nv += len(p2)
        ni += isl.max() + 1
    return [np.concatenate(o) for o in out]


def place(figs, side, pad):
    rects = []
    for f in figs:
        uv, isl = f["uv"], f["isl"]
        for k in np.unique(isl):
            m = isl == k
            lo = uv[m].min(0)
            rects.append((f, m, lo, np.maximum(uv[m].max(0) - lo, 1e-3)))
    a, b, good = 60.0, 900.0, None
    while b / a > 1.005:
        s = math.sqrt(a * b)
        r = pack([(q[3][0] * s, q[3][1] * s) for q in rects], side - pad, pad)
        if r:
            a, good = s, (s, r)
        else:
            b = s
    s, (pos, rot) = good
    for (f, m, lo, sz), (x, y), r in zip(rects, pos, rot):
        q = (f["uv"][m] - lo) * s
        if r:
            q = np.stack([sz[1] * s - q[:, 1], q[:, 0]], 1)
        f.setdefault("st", np.zeros_like(f["uv"]))[m] = q + (x + pad, y + pad)
    return s


def spread(img, mask, n):
    """Let the colours run over the edges of the charts."""
    img, mask = img.copy(), mask.copy()
    for _ in range(n):
        if mask.all():
            break
        s, w = np.zeros_like(img), np.zeros(mask.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            m = np.roll(mask, (dy, dx), (0, 1))
            s += np.roll(img, (dy, dx), (0, 1)) * m[..., None]
            w += m
        new = ~mask & (w > 0)
        img[new] = s[new] / w[new][:, None]
        mask |= new
    return img


def bake(gi, g, f, v, size, K, colour, normal, mask):
    P, T, st, N = f["P"], f["T"], f["st"] * K, f["N"]
    lab = f["dye"]
    A, tri = raster(st, T, np.hstack([P, N]), (size, size), np.zeros(len(T)), 0.9)
    jj, ii = np.nonzero(tri >= 0)
    t = tri[jj, ii]
    X0 = A[jj, ii, :3].astype(float)
    Nl = unit(A[jj, ii, 3:].astype(float))
    # onto the sculpture
    fine = M.field(g, 0.0070, gi + 1)
    X = X0.copy()
    for _ in range(4):
        X = X - fine.grad(X, 0.008) * np.clip(fine.sample(X), -0.012, 0.012)[:, None]
    far = np.linalg.norm(X - X0, axis=1)
    X = np.where((far > 0.035)[:, None], X0, X)
    n = fine.grad(X, 0.0075)
    n = np.where(((n * Nl).sum(1) < 0.1)[:, None], Nl, n)
    dy = np.array([p.mat in M.DYED for p in g.p])
    own = np.zeros(len(X), int)
    q = lab[T[t, 0]]
    for s in (False, True):
        m = q == s
        if m.any():
            own[m] = M.owner(g, X[m], dy == s)[0]
    C, Z = paint(gi, g, own, X, n)
    # soft shade
    Vq, Q = v.quads()
    Tq = np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    Nq = v.grad(Vq)
    fl = np.array([[-3, 0, -3], [3, 0, -3], [3, 0, 3], [-3, 0, 3]], float)
    box = [fl]
    if not g.stands:
        box.append(np.array([[-1, 0.44, -0.02], [1, 0.44, -0.02], [1, 0.44, -0.9], [-1, 0.44, -0.9]], float))
    VV, TT = [Vq], [Tq]
    k = len(Vq)
    for b in box:
        VV.append(b)
        TT.append(np.array([[0, 1, 2], [0, 2, 3]]) + k)
        k += 4
    B = Bvh(np.concatenate(VV), np.concatenate(TT))
    pick = np.arange(0, len(Vq), 2)
    ao = occlusion(Vq[pick], Nq[pick], B, 0.42, 128, 0.006)
    dd, nn = cKDTree(Vq[pick]).query(X, 6)
    w = np.exp(-(dd / 0.014) ** 2) + 1e-6
    ao = (ao[nn] * w).sum(1) / w.sum(1)
    ao = np.clip((ao - 0.10) / 0.72, 0, 1)
    sh = np.array([0.36, 0.38, 0.46]) * (1 - ao)[:, None] + ao[:, None]
    C = np.clip(C * sh, 0, 1)
    # relief
    s = f["scale"] * K
    H = np.zeros((size, size), np.float32)
    H[jj, ii] = Z
    I = -np.ones((size, size), np.int32)
    I[jj, ii] = f["isl"][T[t, 0]]
    gx, gy = np.zeros((size, size), np.float32), np.zeros((size, size), np.float32)
    okx = (I[:, 2:] == I[:, 1:-1]) & (I[:, :-2] == I[:, 1:-1])
    oky = (I[2:] == I[1:-1]) & (I[:-2] == I[1:-1])
    gx[:, 1:-1] = np.where(okx, (H[:, 2:] - H[:, :-2]) * 0.5 * s, 0)
    gy[1:-1] = np.where(oky, (H[2:] - H[:-2]) * 0.5 * s, 0)
    # tangents: how x and y of the picture run over the triangle
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    ua, ub, uc = st[T[:, 0]], st[T[:, 1]], st[T[:, 2]]
    fn = np.cross(b - a, c - a)
    A2 = (fn * fn).sum(1, keepdims=True) + 1e-18
    gu = (np.cross(fn, c - b) * ua[:, :1] + np.cross(fn, a - c) * ub[:, :1] + np.cross(fn, b - a) * uc[:, :1]) / A2
    gv = (np.cross(fn, c - b) * ua[:, 1:] + np.cross(fn, a - c) * ub[:, 1:] + np.cross(fn, b - a) * uc[:, 1:]) / A2
    Tx, Ty = gu[t], gv[t]
    Tx = unit(Tx - Nl * (Tx * Nl).sum(1, keepdims=True))
    Ty = unit(Ty - Nl * (Ty * Nl).sum(1, keepdims=True))
    tn = np.stack([(n * Tx).sum(1), (n * Ty).sum(1), np.maximum((n * Nl).sum(1), 0.15)], 1)
    tn[:, 0] -= gx[jj, ii] * 0.8
    tn[:, 1] -= gy[jj, ii] * 0.8
    tn = unit(tn)
    colour[jj, ii], normal[jj, ii], mask[jj, ii] = C, tn, True


def build(side=1024, K=2, only=None):
    t0 = time.time()
    figs = []
    for i, fn in enumerate(M.FANS):
        if only and i + 1 not in only:
            continue
        g = fn()
        P, T, lab, v = reduce(g, i + 1)
        P2, T2, uv, isl, src, dye = charts(g, P, T, lab)
        N = smooth_normals(P, T)[src]
        figs.append(dict(i=i, g=g, v=v, P=P2, T=T2, uv=uv, isl=isl, dye=dye.astype(bool), N=N))
    s = place(figs, side, 5)
    print("%d figures, %.0f px/m, %.1f s" % (len(figs), s, time.time() - t0), [len(f["T"]) for f in figs])
    S = side * K
    colour, normal, mask = np.zeros((S, S, 3), np.float32), np.zeros((S, S, 3), np.float32), np.zeros((S, S), bool)
    normal[..., 2] = 1
    for f in figs:
        f["scale"] = s
        bake(f["i"], f["g"], f, f["v"], S, K, colour, normal, mask)
    colour, normal = spread(colour, mask, 6 * K), spread(normal, mask, 6 * K)
    sm = lambda a: a.reshape(side, K, side, K, 3).mean((1, 3))
    colour[~mask & (colour.sum(-1) == 0)] = [0.45, 0.41, 0.36]
    colour, normal = sm(colour)[::-1], unit(sm(normal)[::-1])
    g = Glb("frost heave crowd")
    a, b = g.image(jpeg(colour, 90), "fans"), g.image(jpeg(normal * 0.5 + 0.5, 88), "fans_normal")
    g.material("fan", pbrMetallicRoughness=dict(baseColorFactor=[0.70, 0.71, 0.76, 1.0], baseColorTexture=dict(index=a), metallicFactor=0.0, roughnessFactor=0.94), normalTexture=dict(index=b, scale=1.0))
    for f in figs:
        own, _ = M.owner(f["g"], f["P"])
        R = M.swings(f["g"], f["P"], own)
        C = np.stack([R, f["dye"] * 1.0, R * 0, R * 0 + 1], 1)
        uv = f["st"] / side
        uv = np.stack([uv[:, 0], 1 - uv[:, 1]], 1)
        g.node(f["g"].name, [("fan", f["P"], f["N"], uv, C, f["T"])], extras=dict(stands=f["g"].stands))
    size = g.save(os.path.join(MODELS, "crowd.glb"))
    from PIL import Image
    os.makedirs(SHOTS, exist_ok=True)
    Image.fromarray((colour * 255).astype(np.uint8)).save(os.path.join(SHOTS, "sheet_fans.jpg"), quality=88)
    print("%.2f MB, %.1f s" % (size / 1e6, time.time() - t0))


if __name__ == "__main__":
    build(only=[int(x) for x in sys.argv[1:]] or None)
