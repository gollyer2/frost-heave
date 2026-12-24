"""Bakes the dense folds into small textures and paints cloth, leather, wool, fur and skin over them.

Two atlases: `cloth` (everything with its own colours, also the glass) and `dye` (light neutral tones, the game multiplies a dye over them).
"""
import io
import time
import athlete_cloth as CL
from athlete_body import *


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], f4)


def lay(c, col, a):
    """Paint colour col over c with strength a (0..1)."""
    a = np.clip(np.asarray(a, f4), 0, 1)
    a = a[:, None] if a.ndim == 1 else a
    return c + (np.asarray(col, f4) - c) * a


def ramp(t, cols):
    """Colour gradient through hex colours."""
    t = np.clip(t, 0, 1) * (len(cols) - 1)
    i = np.minimum(t.astype(int), len(cols) - 2)
    C = np.stack([rgb(c) for c in cols])
    return C[i] + (C[i + 1] - C[i]) * (t - i)[:, None]


class Px:
    """The texels of one part: where they lie on the dense surface, and everything needed to paint them."""

    def __init__(s, p, size, scale, tri, l, ij):
        T = p.T[tri]
        w = np.stack([1 - l[:, 0] - l[:, 1], l[:, 0], l[:, 1]], 1)
        s.p, s.ij, s.n = p, ij, len(tri)
        mixv = lambda a: (a[T] * (w[..., None] if a.ndim == 2 else w)).sum(1)
        s.X = mixv(p.P)
        Nv = p.normals()
        s.N = unit(mixv(Nv))
        s.uv = mixv(p.uv)
        s.ppm = scale * p.density
        st = p.st * size
        a, b, c = p.T.T
        d1, d2, e1, e2 = p.P[b] - p.P[a], p.P[c] - p.P[a], st[b] - st[a], st[c] - st[a]
        det = e1[:, 0] * e2[:, 1] - e2[:, 0] * e1[:, 1]
        det = np.where(np.abs(det) < 1e-12, 1e-12, det)[:, None]
        tu, tv = (d1 * e2[:, 1:2] - d2 * e1[:, 1:2]) / det, (d2 * e1[:, 0:1] - d1 * e2[:, 0:1]) / det
        tx, ty = tu[tri], tv[tri]
        s.tx = unit(tx - s.N * dot(tx, s.N)[:, None])
        ty = ty - s.N * dot(ty, s.N)[:, None]
        s.ty = unit(ty - s.tx * dot(ty, s.tx)[:, None])
        s.at = {k: mixv(v) for k, v in p.attr.items()}
        s.HN, s.HX, s.R = s.N, s.X, s.at.get("rest", s.X)
        s.cv = np.zeros(s.n)
        s.hi = None
        if p.high is not None and "grid" in p.high:        # swept pieces know their place on the dense mesh
            h = p.high
            nu, nv = h["grid"]
            a, la, b_, lb = p.info["at"]
            x, y = np.clip(s.at[a] / la, 0, 1) * (nu - 1), np.clip(s.at[b_] / lb, 0, 1) * (nv - 1)
            i, k = np.minimum(x.astype(int), nu - 2), np.minimum(y.astype(int), nv - 2)
            fx, fy = x - i, y - k
            ws = [((i + du) * nv + k + dv, (fx if du else 1 - fx) * (fy if dv else 1 - fy)) for du in (0, 1) for dv in (0, 1)]
            get = lambda A: sum(A[j] * (w_[:, None] if A.ndim == 2 else w_) for j, w_ in ws)
            s.HN, s.HX, s.R = unit(get(h["N"])), get(h["P"]), get(h["rest"])
            flip = dot(s.HN, s.N) < -0.2
            s.HN = np.where(flip[:, None], s.N, s.HN)
            s.cv = get(h["cv"]) if "cv" in h else s.cv
            s.ao_ = get(h["ao"]) if "ao" in h else None
        elif p.high is not None:
            h = p.high
            HT = split(h["T"])
            ray = Rays(h["P"], HT)
            reach = p.info.get("reach", 0.014)
            t, q, d = ray.find(s.X, s.N, reach, reach)
            ok = t >= 0
            if not ok.all():                              # off the edge of the dense mesh: nearest point
                j = cKDTree(h["P"]).query(s.X[~ok])[1]
            f = HT[np.maximum(t, 0)]
            get = lambda a: (a[f] * (q[..., None] if a.ndim == 2 else q)).sum(1)

            def fetch_(a):
                r = get(a)
                if not ok.all():
                    r[~ok] = a[j]
                return r
            s.HN, s.HX, s.R = unit(fetch_(h["N"])), fetch_(h["P"]), fetch_(h["rest"])
            s.cv = fetch_(h["cv"]) if "cv" in h else s.cv
            s.ao_ = fetch_(h["ao"]) if "ao" in h else None
            s.miss = 1 - ok.mean()

    def noise(s, f, octaves=3, seed=0, P=None, gain=0.5):
        return noise(s.R if P is None else P, f, octaves, seed, gain).astype(f4)


def valley(x, w):
    """1 in the middle of a groove of half width w."""
    return np.exp(-(x / w)**2)


def dashes(d, along, off=0.0, w=0.0011, L=0.0062, gap=0.42):
    """Stitches along a line: d distance to the line, along metres. Returns cover and height."""
    t = (along / L) % 1.0
    a = np.minimum(t, 1 - t) * 2                          # 0 at the holes, 1 in the middle
    m = sstep(w * 1.25, w * 0.65, np.abs(d - off)) * sstep(gap * 0.55, gap * 0.95, a)
    hole = np.exp(-((d - off) / (w * 1.1))**2) * sstep(gap * 0.7, 0.0, a)
    return m, m * 0.0007 - hole * 0.0006


def knit(u, v, w, h, amp=0.0016):
    """Stocking stitch: height, number of the stitch across and up, and how deep between the yarns it is."""
    x = u / w
    c = np.floor(x + 0.5)
    x = (x - c) * 2                                       # -1..1 in one stitch
    y = v / h + 0.62 * np.abs(x)
    r = np.floor(y)
    f = (y - r) * 2 - 1
    leg = np.clip(1 - ((np.abs(x) - 0.5) / 0.52)**2, 0, 1)**0.65
    sag = np.clip(1 - 0.9 * f * f, 0, 1)**0.5
    q = leg * (0.42 + 0.58 * sag)
    tw = 0.10 * np.sin((y * 2.0 + np.abs(x) * 1.5) * TAU)  # plies of the yarn
    return amp * (q + tw * q * 0.5), c.astype(int), r.astype(int), 1 - q


def rose(c, r, L=3):
    """The eight petals of a knitted star, stitch by stitch. c, r: stitches from the middle."""
    x, y = np.abs(c), np.abs(r)
    a, b = np.minimum(x, y), np.maximum(x, y)
    return (a >= 1) & (a <= L) & (b - a >= 1) & (b - a <= L)


# ---------------------------------------------------------------- painters. Each returns colour (sRGB), height, roughness, metal

def base_wear(q, c, light, dark, k=1.0):
    """Lighter where the cloth is proud, darker in the dips."""
    up, dn = np.clip(q.cv / 90, 0, 1), np.clip(-q.cv / 90, 0, 1)
    return lay(lay(c, light, 0.55 * k * up), dark, 0.65 * k * dn)


def canvas_weave(q, a=0.00011):
    u, v = q.uv.T
    return a * (np.sin(u * TAU / 0.0036) * np.sin(v * TAU / 0.0036)) + 0.00010 * q.noise(420, 2, 3)


LEATHER, CREAM = rgb("6a4a30"), rgb("d9cdb2")


def hide(q, c0="6a4a30", light="96704a", dark="3b281b", seed=1, grain=0.00016):
    """Worn leather: colour, height, roughness."""
    n1, n2 = q.noise(18, 3, seed), q.noise(70, 3, seed + 1)
    c = np.repeat(rgb(c0)[None], q.n, 0) * (1 + 0.10 * n1 + 0.06 * n2)[:, None]
    c = base_wear(q, c, rgb(light), rgb(dark), 1.1)
    c = lay(c, rgb(light), 0.30 * sstep(0.25, 0.9, n1 * 0.6 + n2 * 0.5))
    e = cells((q.uv / 0.0042).astype(np.float64), 0.95, seed)
    h = grain * np.clip((e[:, 1] - e[:, 0]) * 2.2, 0, 1) + 0.00012 * n2
    sc = q.noise((35, 35, 160), 3, seed + 5)
    h = h - 0.00025 * sstep(0.45, 0.8, sc)
    return c, h, 0.56 + 0.10 * n1 - 0.12 * np.clip(q.cv / 90, 0, 1)


def p_jacket(q):
    R = q.R
    m = CL.jacket_marks(R)
    ph, d, arm, yoke, tape, flap, belt, elbow = (m[k] for k in ("ph", "d", "arm", "yoke", "tape", "flap", "belt", "elbow"))
    n1, n2, n3 = q.noise(5, 3, 1), q.noise(22, 3, 2), q.noise(90, 3, 3)
    c = ramp(0.52 + 0.26 * n1 + 0.10 * n2, ["a3906f", "b7a484", "c8b797"])
    h = canvas_weave(q)
    rough = 0.80 + 0.05 * n2
    seam = np.where(yoke, 1, np.where(arm, m["s2"], np.where((np.abs(m["ch"]) < 0.9) & (R[:, 1] < 0), 1, m["s1"])))
    seam = np.where(tape < 0.019, 1, np.where(elbow < 0.004, 1, seam))
    c = lay(c, rgb("86724f"), 0.42 * valley(seam, 0.0070) + 0.14 * valley(seam, 0.018))
    al = np.where(arm, m["ang"] * 0.075, R[:, 2])
    k, hh = dashes(seam, al, 0.0, 0.0011, 0.0085, 0.34)
    c, h = lay(c, rgb("e9dec6"), 0.80 * k), h + 0.7 * hh
    line = np.where(arm, 40 + np.round(m["q"]), np.round(m["ch"])) * 7.3 + np.where(R[:, 0] > 0, 0, 91)                   # the stitches gather the cloth in small puckers
    pk = q.noise(1, 2, 31, P=np.stack([al / 0.0105, line, np.minimum(seam, 0.03) / 0.05], 1))
    h = h + 0.00085 * pk * np.exp(-(seam / 0.0105)**2) * sstep(0.0, 0.0016, seam)
    c = lay(c, rgb("86724f"), 0.20 * sstep(0.05, 0.5, -pk) * np.exp(-(seam / 0.0085)**2))
    # yoke: waxed, darker, two rows of stitches at its edge
    ye = np.minimum(np.where(m["ye"] < 0.5, m["ye"], 1), 1)
    y = yoke & (tape > 0.02)
    cy = ramp(0.5 + 0.28 * n1 + 0.14 * n2, ["6c5a41", "7d694c", "8f7a5a"])
    c = lay(c, cy, y * 1.0)
    rough = np.where(y, 0.62 + 0.06 * n2, rough)
    ea = np.where(np.abs(R[:, 0]) < 0.20, R[:, 0], d + 0.2)
    edge = np.where(y, np.minimum(ye, np.where(arm, np.abs(m["q"] - 1.0) * 0.055, 1)), 1)
    al = np.where(arm & (np.abs(m["q"] - 1.0) * 0.055 < ye), m["ang"] * 0.08, R[:, 0])
    for off in (0.0050, 0.0095):
        k, hh = dashes(edge, al, off, 0.0010, 0.0066)
        c, h = lay(c, rgb("d8c8a4"), 0.9 * k), h + hh
    # a small row of cross stitches on the back of the yoke
    xs = (y & (R[:, 1] > 0.0)) * 1.0
    u, v = R[:, 0] / 0.0135, (R[:, 2] - 1.390 - 0.10 * np.abs(R[:, 0]) * 0.6) / 0.0135
    cu, cv_ = np.floor(u), np.floor(v)
    fu, fv = u - cu - 0.5, v - cv_ - 0.5
    row = np.where(cv_ == 0, 1, np.where((np.abs(cv_) == 1) & (cu % 4 == 0), 1, np.where((cv_ == 2) & (cu % 8 == 0), 1, 0)))
    x_ = np.minimum(np.abs(fu - fv), np.abs(fu + fv)) / 1.414
    k = xs * row * sstep(0.115, 0.075, x_) * sstep(0.47, 0.42, np.maximum(np.abs(fu), np.abs(fv))) * (np.abs(R[:, 0]) < 0.175)
    c, h = lay(c, rgb("e6d9ba"), 0.92 * k), h + 0.0006 * k
    # leather: tape along the hem and the front edge, elbow patches
    lc, lh, lr = hide(q, "5f432c", "8b6644", "36251a", 11)
    fe = np.where(arm | (R[:, 1] > 0) | (np.abs(R[:, 0]) > 0.12), 1, flap)
    fr = (fe < 0.5) & (R[:, 2] > 0.862)
    front = fr & (fe > 0.0) & (fe < 0.0125)
    c = lay(c, rgb("5a4930"), 0.60 * fr * sstep(-0.0130, -0.0010, fe) * (fe < 0.0))                                 # shade under the edge of the upper front
    L = np.maximum(np.maximum(sstep(0.0180, 0.0172, tape), fr * sstep(-0.0004, 0.0004, fe) * sstep(0.0129, 0.0121, fe)), sstep(0.0004, -0.0004, elbow))
    c, h, rough = lay(c, lc, L), h * (1 - L) + lh * L, rough * (1 - L) + lr * L
    al = np.where(elbow < 0.02, np.arctan2(wrap(m["ang"] + 1.75) * 0.068, d - 0.292) * 0.055, np.where(front, R[:, 2], ph * 0.19))
    for e, off in ((np.where(elbow < 0.004, -elbow, 1), 0.0042), (np.where(tape < 0.018, 0.0172 - tape, 1), 0.0030), (np.where(front, 0.0125 - fe, 1), 0.0028)):
        k, hh = dashes(e, al, off, 0.0010, 0.0066)
        c, h = lay(c, rgb("d8c8a4"), 0.9 * k), h + hh
    h = h + fr * (0.0026 * sstep(-0.0013, 0.0011, fe) - 0.0010 * sstep(0.0115, 0.0135, fe)) * sstep(0.070, 0.016, fe)       # the step of the edge, running out softly
    c = lay(c, rgb("4f3d28"), 0.44 * sstep(0.0, 0.004, elbow) * sstep(0.010, 0.002, elbow))                               # shade round the patch
    c = base_wear(q, c, rgb("d9caab"), rgb("6a5840"), 0.75)
    pit = np.exp(-(np.linalg.norm((np.stack([np.abs(R[:, 0]), R[:, 1], R[:, 2]], 1) - CL.PIT) * V(1, 0.75, 1), axis=1) / 0.052)**2)
    pull = np.maximum(np.minimum(1.2 * pit, 1), q.at["pull"] if "pull" in q.at else 0)                                  # raised arms stretch this place: nothing there may smear
    c, h = lay(c, ramp(0.46 + 0.24 * n1 + 0.08 * n2, ["a3906f", "b7a484", "c8b797"]), 0.96 * pull), h * (1 - pull)
    q.HN = unit(q.HN * (1 - pull)[:, None] + q.N * pull[:, None])
    if q.ao_ is not None:
        q.ao_ = q.ao_ + (0.80 - q.ao_) * 0.8 * pull
    c = lay(c, rgb("6b5a42"), 0.30 * sstep(0.90, 0.868, R[:, 2]) * ~arm + 0.22 * bump(belt, 0.028, 0.02))               # wear at the hem and the belt
    return c, h, rough, 0


def p_lining(q):
    n = q.noise(30, 3, 4)
    return ramp(0.5 + 0.35 * n, ["6f6553", "857a65", "958a74"]), canvas_weave(q), np.full(q.n, 0.9), 0


def p_trousers(q):
    R = q.R
    m = CL.trouser_marks(R)
    n1, n2, n3 = q.noise(6, 3, 21), q.noise(26, 3, 22), q.noise((60, 60, 14), 3, 23)
    c = ramp(0.48 + 0.28 * n1 + 0.14 * n2 + 0.10 * n3, ["31343f", "3e424e", "4d515d"])
    u, v = q.uv.T
    h = 0.00016 * np.sin((u + v) * TAU / 0.0042) + 0.00010 * q.noise(300, 2, 5)                                        # twill
    rough = 0.84 + 0.04 * n2
    kn, z = m["knee"], R[:, 2]
    c = lay(c, rgb("6a6d77"), 0.45 * sstep(0.10, 0.0, kn) * sstep(0.2, 0.8, 0.5 + n2) * sstep(0, 0.01, kn) + 0.30 * gauss(z, 0.80, 0.10) * sstep(0.15, 0.7, 0.4 + n2))
    s = np.where(z > 0.34, m["seam"], 1)
    c = lay(c, rgb("23252e"), 0.6 * valley(s, 0.0016))
    for off in (0.0045, 0.0085):
        k, hh = dashes(s, z, off, 0.0009, 0.0060)
        c, h = lay(c, rgb("a59a80"), 0.75 * k), h + hh
    p = sstep(0.0004, -0.0004, kn)                                                                                    # patch on the knee
    cp = ramp(0.5 + 0.30 * n1 + 0.22 * n2, ["4a4438", "5d5545", "706752"])
    cp = lay(cp, rgb("8a8069"), 0.6 * sstep(0.1, 0.7, n2 + 0.3) * sstep(0.0, -0.03, kn))
    c = lay(c, cp, p)
    c = lay(c, rgb("20222a"), 0.55 * sstep(0.008, 0.001, kn) * (1 - p))
    a = np.arctan2((m["ang"] - 0.08) * 0.085, z - 0.508) * 0.075
    for off in (0.0040, 0.0085):
        k, hh = dashes(-kn, a, off, 0.0010, 0.0066)
        c, h = lay(c, rgb("c9bc9b"), 0.85 * k), h + hh
    c = base_wear(q, c, rgb("767985"), rgb("20222b"), 0.8)
    c = lay(c, rgb("8f98ad"), 0.16 * sstep(0.52, 0.36, z) * sstep(0.0, 0.8, q.noise(40, 3, 9)))                         # dust of snow
    return c, h, rough, 0


def p_boot(q):
    R = q.R                                               # foot space: x outwards, y to the heel, z up
    x, y, z = R.T
    c, h, rough = hide(q, "6b4a2f", "9c7448", "38261a", 31, 0.00014)
    n1, n2 = q.noise(24, 3, 32), q.noise(90, 3, 33)
    spring = 0.010 * np.clip((-y - 0.165) / 0.09, 0, 1)**2
    zz = z - spring
    c = lay(c, rgb("8a5f3a"), 0.35 * sstep(0.10, 0.25, z) * (0.5 + 0.5 * n1))
    cap = y + 1.6 * x * x
    c = lay(c, rgb("a57b4e"), 0.45 * sstep(-0.185, -0.235, y) * sstep(-0.1, 0.6, n1 + 0.3))
    c = lay(c, rgb("4d3421"), 0.45 * valley(cap + 0.1712, 0.0035))
    sew = [(np.where(zz > 0.036, cap + 0.1755, 1), x, 0.0), (np.where(zz > 0.036, cap + 0.1795, 1), x, 0.0),
           (np.where((z < 0.108) & (zz > 0.034), y - 0.16 * (z - 0.03) - 0.0145, 1), z, 0.0), (np.where((np.abs(x) < 0.05) & (y < 0.03) & (z > 0.092), np.abs(x) - 0.0275, 1), z, 0.0)]
    for d, a, o in sew:
        k, hh = dashes(d, a, o, 0.0009, 0.0056)
        c, h = lay(c, rgb("d2bd95"), 0.85 * k), h + hh
    tongue = sstep(0.0115, 0.0095, np.abs(x)) * sstep(0.090, 0.100, z) * (y < 0)
    c = lay(c, rgb("4a3322"), 0.75 * tongue)
    for i in range(6):                                    # eyelets
        zc = np.interp(i / 5, [0, 0.35, 1], [0.100, 0.155, 0.256])
        r = np.hypot((np.abs(x) - 0.0205), (z - zc) * 1.0) * (y < 0.0) + (y >= 0.0)
        c = lay(c, rgb("a08a5c"), sstep(0.0046, 0.0036, r))
        h = h + 0.0007 * sstep(0.0050, 0.0036, r) - 0.0014 * sstep(0.0022, 0.0012, r)
    so = sstep(0.0290, 0.0270, zz)                        # sole and welt
    cs = ramp(0.5 + 0.3 * n1 + 0.2 * n2, ["2a2019", "3a2c22", "4a392b"])
    cs = lay(cs, rgb("6d5335"), 0.65 * sstep(0.0175, 0.0200, zz))
    c, rough = lay(c, cs, so), rough * (1 - so) + 0.80 * so
    k, hh = dashes(np.where(zz > 0.0255, np.abs(zz - 0.0272), 1), np.arctan2(x, y + 0.08) * 0.085, 0.0, 0.0010, 0.0070)
    c, h = lay(c, rgb("d2bd95"), 0.8 * k), h + hh
    h = h - 0.0012 * so * valley((zz - 0.0125), 0.0010)
    c = lay(c, rgb("e9eef8"), 0.80 * sstep(0.35, 0.75, q.noise(60, 4, 35) * 0.6 + 0.55 * np.exp(-((zz - 0.031) / 0.007)**2)) + 0.10 * sstep(0.075, 0.03, z))      # snow in the welt
    return c, h, rough, 0


def p_lace(q):
    a, r = q.at.get("al", q.uv[:, 1]), q.at.get("ar", q.uv[:, 0] * 200)
    t = np.sin((a / 0.0056 + r / TAU) * TAU)
    c = lay(np.repeat(rgb("cbbd9d")[None], q.n, 0), rgb("8d7f63"), 0.5 * sstep(0.2, -0.9, t))
    return c, 0.0004 * t, np.full(q.n, 0.85), 0


def p_sock(q):
    a, s, _ = q.R.T
    n = q.noise((9, 40, 1), 3, 41, np.stack([a, s, 0 * a], 1))
    rib = 0.5 + 0.5 * np.cos(34 * a)
    c = ramp(0.55 + 0.25 * n, ["cfc3a8", "dfd4bb", "ece3cf"])
    c = lay(c, rgb("9d8f73"), 0.55 * sstep(0.42, 0.05, rib))
    c = lay(c, rgb("6e6558"), 0.88 * (bump(s, 0.600, 0.022) > 0.3) + 0.88 * (bump(s, 0.665, 0.022) > 0.3))
    u, v = a * 34 / TAU * 0.0155, s * 0.17
    h, _, _, d = knit(u, v, 0.0078, 0.0070, 0.0008)
    return lay(c, rgb("8b7d63"), 0.30 * sstep(0.5, 1.0, d)), h, np.full(q.n, 0.95), 0


def p_belt(q):
    c, h, r = hide(q, "553922", "83603c", "2f1f14", 51)
    ac, al = q.at["ac"], q.at["al"]
    for o in (0.0148,):
        k, hh = dashes(np.abs(ac) - o, al * 0.15, 0.0, 0.0009, 0.0062)
        c, h = lay(c, rgb("c9ad7e"), 0.85 * k), h + hh
    h = h - 0.0007 * valley(np.abs(ac) - 0.0170, 0.0007)
    c = lay(c, rgb("7d5a39"), 0.5 * sstep(0.0175, 0.0195, np.abs(ac)))
    end = q.at["al"] - 9
    for i in range(4):                                    # holes in the loose end
        k = np.hypot((end - 0.30 - 0.115 * i) * 0.13, ac)
        c, h = lay(c, rgb("1c120c"), sstep(0.0030, 0.0022, k)), h - 0.0018 * sstep(0.0032, 0.0020, k)
    return c, h, r, 0


def metal(hexes, seed, rough):
    def f(q):
        n = q.noise(60, 3, seed)
        c = ramp(0.55 + 0.35 * n, hexes)
        return lay(c, rgb(hexes[0]) * 0.6, 0.5 * sstep(0.2, 0.8, q.noise(130, 3, seed + 1))), 0.00012 * n, rough + 0.14 * n, 0.85
    return f


def p_wood(q):
    a, r = q.at["al"], q.at["ar"]
    P = np.stack([np.cos(r) * 0.006, np.sin(r) * 0.006, a], 1)
    n = q.noise((420, 420, 26), 3, 61, P)
    c = ramp(0.5 + 0.45 * n, ["6d4526", "935f35", "b98650"])
    mid = np.abs(a - a.max() / 2)
    c = lay(c, rgb("4d2f19"), 0.7 * sstep(0.0050, 0.0030, mid))
    return c, 0.00022 * n, np.full(q.n, 0.45), 0


def p_tab(q):
    c, h, r = hide(q, "5f432c", "8b6644", "36251a", 71)
    e = 0.0108 * (1 - np.maximum(np.abs(q.at["a"]), np.abs(q.at["b"])))
    k, hh = dashes(e, (q.at["a"] - q.at["b"]) * 0.0108, 0.0026, 0.0009, 0.0046)
    return lay(c, rgb("d8c8a4"), 0.85 * k), h + hh, r, 0


def p_skin(q):
    X = q.R
    x, y, z = np.abs(X[:, 0]), X[:, 1], X[:, 2]
    n1, n2 = q.noise(20, 3, 81), q.noise(75, 3, 82)
    c = ramp(0.55 + 0.14 * n1 + 0.06 * n2, ["c98d6c", "dba283", "e8b798"])
    red = 0.85 * np.exp(-(((x - 0.054) / 0.027)**2 + ((z - 1.600) / 0.021)**2)) * (y < -0.02)
    red = np.maximum(red, 0.95 * np.exp(-((x / 0.020)**2 + ((z - 1.595) / 0.022)**2 + ((y + 0.150) / 0.030)**2)))
    red = np.maximum(red, 0.70 * sstep(0.094, 0.104, x) * (np.abs(z - 1.628) < 0.04))
    c = lay(c, rgb("c4553f"), 0.62 * red * (0.85 + 0.25 * n2))
    c = lay(c, rgb("a5694f"), 0.40 * sstep(1.585, 1.560, z) + 0.30 * np.exp(-(((x - 0.036) / 0.026)**2 + ((z - 1.640) / 0.016)**2)) * (y < -0.05))
    c = lay(c, rgb("f2c9ab"), 0.35 * np.exp(-((x / 0.0065)**2 + ((z - 1.606) / 0.010)**2)) * (y < -0.12))
    c = base_wear(q, c, rgb("eec0a0"), rgb("9b5c45"), 0.55)
    fl = cells((np.stack([X[:, 0], z], 1) / 0.0062).astype(np.float64), 1.0, 5)                                        # a few freckles
    c = lay(c, rgb("a86a4a"), 0.40 * sstep(0.24, 0.12, fl[:, 0]) * (fl[:, 4] > 0.62) * np.exp(-(((x - 0.035) / 0.032)**2 + ((z - 1.608) / 0.015)**2)) * (y < -0.06))
    return c, 0.00010 * n2, 0.52 + 0.06 * n1 - 0.10 * red, 0


def p_neck(q):
    x, y, z = q.R.T
    n = q.noise(30, 3, 85)
    c = ramp(0.40 + 0.20 * n, ["b97f61", "cd9474", "dba283"])
    a = np.arctan2(x, -y)
    rib = 0.5 + 0.5 * np.cos(46 * a)
    w = sstep(1.4800, 1.4780, z)
    c = lay(c, lay(ramp(0.5 + 0.3 * n, ["bfb196", "d6cab0"]), rgb("8c7e64"), 0.5 * sstep(0.45, 0.05, rib)), w)
    return c, 0.0007 * rib * w, 0.60 + 0.34 * w, 0


def _wool_dark(q, u, v, top):
    """Charcoal wool with small light flecks. top: metres below the upper edge."""
    h, cc, r, d = knit(u, v, 0.0088, 0.0074, 0.0013)
    n, n2 = q.noise(9, 3, 91), q.noise(160, 2, 92)
    c = ramp(0.45 + 0.30 * n + 0.25 * n2, ["3a3d47", "4b4f5b", "626775"])
    k = np.floor(top / 0.0074)
    light = (k >= 2) & (((k % 4 == 2) & (cc % 4 == 0)) | ((k % 4 == 0) & (cc % 4 == 2)))                                  # single light stitches, never stripes: those look like teeth
    c = lay(c, ramp(0.5 + 0.4 * n, ["b9ae96", "d2c7ae"]), 0.90 * light)
    return lay(c, rgb("1f2129"), 0.55 * sstep(0.45, 1.0, d)), h


def p_warmer(q):
    u = np.arctan2(q.R[:, 0], -(q.R[:, 1] + 0.005)) * 0.112
    v = q.R[:, 2]
    X = q.R
    top = 1.5800 + 0.017 * sstep(0.02, 0.085, np.abs(X[:, 0])) + 0.054 * sstep(-0.01, 0.10, X[:, 1])
    c, h = _wool_dark(q, u, v - top, top - v)
    c = base_wear(q, c, rgb("8b90a0"), rgb("23252d"), 0.55)
    return c, h, np.full(q.n, 0.95), 0


def p_warmer_in(q):
    u, v = q.uv.T
    c, h = _wool_dark(q, u, v, 0 * v + 0.004)
    return c, h, np.full(q.n, 0.95), 0


def crown_uv(R, n, c=(0, 0.024)):
    """Knit coordinates on a cap: ribs run to the crown."""
    ph = np.arctan2(R[:, 0], -(R[:, 1] - c[1]))
    return ph, ph / TAU * n


def p_cap(q):
    R = q.R
    ph, col = crown_uv(R, 62)
    top = V(0, 0.024, 1.684)
    e = (R - top) / V(0.1110, 0.1360, 0.1480)
    th = np.arccos(np.clip(unit(e)[:, 2], -1, 1))         # 0 at the crown
    rib = np.cos(ph * 31)
    fade = sstep(0.10, 0.45, th)
    x = col - np.floor(col)
    y = th * 0.135 / 0.0085 + 0.6 * np.abs(x - 0.5) * 2
    st = np.clip(1 - 0.9 * ((y - np.floor(y)) * 2 - 1)**2, 0, 1)**0.5
    n = q.noise(8, 3, 101)
    h = 0.0019 * rib * fade + 0.0008 * st * (0.4 + 0.6 * fade)
    c = ramp(0.50 + 0.22 * n + 0.10 * q.noise(60, 2, 102), ["453e3b", "57504b", "6a625b"])
    c = lay(c, rgb("2c2725"), 0.65 * sstep(0.1, -0.9, rib) * fade + 0.25 * sstep(0.6, 0.0, st))
    c = lay(c, rgb("8d857a"), 0.28 * sstep(0.35, 0.9, q.noise(240, 2, 103)))
    c = base_wear(q, c, rgb("857c72"), rgb("272220"), 0.7)
    return c, h, np.full(q.n, 0.96), 0


def p_cup(q):
    c, h, r = hide(q, "5b3c25", "8f6a45", "2f1f14", 111, 0.00012)
    return c, h, r, 0


def p_strap(q):
    c, h, r = hide(q, "4a3220", "775638", "281a11", 121, 0.00012)
    k, hh = dashes(np.abs(q.at["ac"]) - 0.36, q.at["al"] / 0.023, 0.0, 0.040, 0.26)
    return lay(c, rgb("c4a878"), 0.85 * k), h + hh, r, 0


def p_glass(q):
    x, y = q.at["lx"], q.at["ly"]
    r = np.hypot(x, y)
    c = ramp(0.5 - 0.45 * y + 0.12 * x, ["0f1620", "1a2734", "2c4152", "4a6677"])
    c = lay(c, rgb("8fb0c4"), 0.35 * sstep(0.12, 0.0, np.abs(np.hypot(x + 0.25, y - 0.35) - 0.55)) * sstep(0.0, 0.4, y) * sstep(0.95, 0.8, r))
    return lay(c, rgb("0a0e14"), 0.8 * sstep(0.80, 1.0, r)), np.zeros(q.n), np.full(q.n, 0.10), 0


def p_felt(q):
    R = q.R
    n1, n2 = q.noise(14, 3, 131), q.noise(160, 3, 132)
    c = ramp(0.5 + 0.25 * n1 + 0.15 * n2, ["3c2b20", "4e392a", "634a37"])
    ph = np.arctan2(R[:, 0], -(R[:, 1] - 0.018))
    rr = np.hypot(R[:, 0], R[:, 1] - 0.018)
    d = np.abs(np.sin(2 * ph)) / 2 * rr
    h = 0.00025 * n2
    c = lay(c, rgb("261a12"), 0.6 * valley(d, 0.0022))
    k, hh = dashes(d, R[:, 2] + rr, 0.0055, 0.0010, 0.0070)
    c, h = lay(c, rgb("c4a878"), 0.85 * k), h + hh
    return base_wear(q, c, rgb("7b5e47"), rgb("241810"), 0.8), h, np.full(q.n, 0.88), 0


def p_flap(q):
    c, h, r = hide(q, "5a3f2a", "8b6645", "33231a", 141)
    return c, h, r, 0


def tuft_paint(q, cols, strands, seed, amp=0.0011, gap_=0.35, dark=0.72, calm=0.0):
    tf = q.p.info["tufts"]
    X = q.HX if not q.p.info.get("mirrored") else q.HX * V(-1, 1, 1)
    o = nearest_tuft(np.ascontiguousarray(X, np.float64), *tf)
    i, t, x, y, gap = o[:, 0].astype(int), o[:, 1], o[:, 2], o[:, 3], o[:, 4]
    rnd = pick(i, i * 0 + seed, 7, 3)
    s = np.stack([x * strands * 0.5 * (1 - 0.35 * t) + i * 7.3, t * 0.55 + i * 3.1, 0 * t + y * 0.3], 1)
    n1, n2 = noise(s, (1.0, 1.0, 1.0), 2, seed), noise(s * V(2.8, 1.2, 1.0), 1.0, 1, seed + 3)
    if calm:                                              # many strands end at one place: no scratches there
        k = sstep(calm + 0.16, calm - 0.10, t)
        n1, n2, rnd, gap = n1 * k, n2 * k, 0.5 + (rnd - 0.5) * k, gap + 0.01 * (1 - k)
    c = ramp(0.16 + 0.64 * t + 0.18 * n1 + 0.14 * n2 + 0.20 * (rnd - 0.5), cols)
    c = lay(c, rgb(cols[0]) * dark, gap_ * sstep(0.0040, 0.0, gap) * sstep(1.0, 0.5, t + 0.25 * n1))
    return c, amp * (n1 + 0.6 * n2), np.full(q.n, 0.86), 0


def p_fur(q):
    return tuft_paint(q, ["8f7c5f", "b8a786", "d3c4a6", "e6dac1", "f3ebda"], 6, 5, 0.0010, 0.55)


def p_beard(q):
    c, h, r, m = tuft_paint(q, ["5e3215", "7f4a21", "975a2a", "b06f36"], 12, 9, 0.0008, 0.35, calm=0.70)
    return c, h, r - 0.22, 0


# dye: light neutral tones, 1 = the full dye

def tone(v):
    v = np.clip(np.asarray(v, f4), 0, 1)
    return np.stack([v, v * 0.992, v * 0.975], 1)


W_, H_ = 0.0110, 0.0094                                   # one stitch of the mitts


def p_mitt(q):
    M, W0 = K.hand_axes("L")
    L = (q.R - 0) if q.p.info.get("local") else q.R
    kn = q.at["knit"]
    x, y, z = L.T
    back = dot(q.N, np.repeat(M[:, 2][None], q.n, 0)) > 0
    # stitch number 0, 0 in the middle of the back of the hand
    p = q.p
    for k in np.unique(p.isl):                            # every chart gets whole stitches, the star sits in the middle
        pass
    u, v = q.at["ku"][:, 0], q.at["ku"][:, 1]
    h, c, r, d = knit(u, v, W_, H_, 0.0019)
    star = rose(c, r) & back
    frame = back & (np.abs(r) == 9) & (c % 2 == 0) | back & (np.abs(r) == 8) & (c % 2 == 1) & False
    dots = ((c + 2 * ((r // 4) % 2)) % 4 == 0) & (r % 4 == 0) & (~back | (np.abs(r) > 9) | (np.abs(c) > 7))
    th = q.at["ku"][:, 2] > 0.5
    pat = np.where(th, (r % 4 == 0) & (c % 2 == 0), star | frame | dots)
    n = q.noise(12, 3, 201)
    t = 0.955 + 0.045 * n
    t = np.where(pat, 0.575 + 0.04 * n, t)
    t = t * (1 - 0.40 * sstep(0.40, 1.0, d))
    t = t * (1 - 0.20 * np.clip(-q.cv / 60, 0, 1)) + 0.03 * np.clip(q.cv / 60, 0, 1)
    return tone(t), h, np.full(q.n, 0.93), 0


def p_cuff(q):
    a, s, y = q.R.T
    rib = np.abs(np.cos(15 * a))**0.8
    n = q.noise((3, 14, 1), 3, 211, np.stack([a, s, 0 * a], 1))
    v = s * 0.40
    row = np.floor(v / 0.0092)
    f = v / 0.0092 - row
    st = np.clip(1 - 0.9 * (f * 2 - 1)**2, 0, 1)**0.5
    t = 0.93 + 0.05 * n
    band = (y < -0.082) & (y > -0.097) | (y < -0.062) & (y > -0.069)
    t = np.where(band, 0.575, t)
    t = t * (1 - 0.38 * sstep(0.45, 0.05, rib)) * (0.86 + 0.14 * st)
    return tone(t), 0.0007 * st * sstep(0.1, 0.5, rib), np.full(q.n, 0.93), 0


def yarn(q, u, v, w, h, seed, amp=0.0016):
    hh, c, r, d = knit(u, v, w, h, amp)
    n = q.noise((6, 14, 1), 3, seed, np.stack([u, v, 0 * u], 1))
    t = (0.945 + 0.05 * n) * (1 - 0.40 * sstep(0.40, 1.0, d))
    return t, hh, c, r, d


def p_scarf(q):
    al, ar, _ = q.R.T
    t, h, c, r, d = yarn(q, ar * 0.0262 + 0.02, al, 0.0109, 0.0094, 221, 0.0017)
    t = t * (1 - 0.30 * np.clip(-q.cv / 55, 0, 1)) + 0.03 * np.clip(q.cv / 55, 0, 1)
    return tone(t), h, np.full(q.n, 0.94), 0


def p_scarf_tail(q):
    al, x, sg = q.R.T
    t, h, c, r, d = yarn(q, x + np.where(sg < 0, 0.4, 0), -al, 0.0109, 0.0094, 231, 0.0017)
    e = 0.600 - al
    L = q.p.info.get("len", 0.60)
    k = np.floor((L - al) / 0.0094)
    band = ((k >= 3) & (k <= 6)) | ((k >= 9) & (k <= 10)) | ((k >= 13) & (k <= 16))
    dia = (k >= 20) & (k <= 24) & ((np.abs(k - 22) + np.abs((c % 6) - 3)) <= 2)
    t = np.where(band | dia, t * 0.60, t)
    t = t * (1 - 0.25 * sstep(0.064, 0.071, np.abs(x)) * 0.6)
    t = t * (1 - 0.30 * np.clip(-q.cv / 55, 0, 1))
    return tone(t), h, np.full(q.n, 0.94), 0


def p_fringe(q):
    a, r = q.at["al"], q.at["ar"]
    s = np.sin((a / 0.012 + r / TAU * 2) * TAU)
    t = 0.90 - 0.22 * sstep(0.1, -0.9, s) - 0.25 * bump(a, 0.012, 0.004)
    return tone(t), 0.0006 * s, np.full(q.n, 0.94), 0


def p_brim(q):
    ph, s, z = q.R.T
    rib = np.abs(np.cos(23 * ph + 0.35 * np.sin(5 * ph)))**0.7
    v = s * 0.155 / 0.0086
    st = np.clip(1 - 0.9 * ((v - np.floor(v)) * 2 - 1)**2, 0, 1)**0.5
    n = q.noise((3, 14, 1), 3, 241, np.stack([ph, s, 0 * s], 1))
    t = (0.945 + 0.05 * n) * (1 - 0.42 * sstep(0.45, 0.05, rib)) * (0.86 + 0.14 * st)
    return tone(t), 0.0008 * st * sstep(0.1, 0.5, rib), np.full(q.n, 0.94), 0


def p_band(q):
    ph, s, z = q.R.T
    zz = z - 1.7440 - 0.004 * np.cos(ph)
    u, v = ph * 0.122 / 0.0052, zz / 0.0052
    c, r = np.floor(u + 0.5), np.floor(v + 0.5)
    fu, fv = u - c, v - r
    w = np.where((c + r) % 2 == 0, np.cos(fu * pi), np.cos(fv * pi))
    pat = (np.abs(r) + np.abs((c % 6) - 3) == 2) | (np.abs(r) == 2) & False
    t = np.where(pat, 0.58, 0.95) * (0.80 + 0.20 * w)
    return tone(t), 0.0005 * w, np.full(q.n, 0.85), 0


PAINT = dict(jacket=p_jacket, lining=p_lining, trousers=p_trousers, boot=p_boot, lace=p_lace, sock=p_sock, belt=p_belt, iron=metal(["5a5f68", "878d96", "a9afb7"], 55, 0.42), wood=p_wood, tab=p_tab,
             neck=p_neck, skin=p_skin, warmer=p_warmer, warmer_in=p_warmer_in, cap=p_cap, cup=p_cup, strap=p_strap, steel=metal(["6c727b", "9aa1aa", "c0c6cd"], 57, 0.34), brass=metal(["7a5a2c", "ad8443", "cda35c"], 59, 0.36),
             glass=p_glass, felt=p_felt, flap=p_flap, fur=p_fur, beard=p_beard, mitt=p_mitt, cuff=p_cuff, scarf=p_scarf, scarf_tail=p_scarf_tail, fringe=p_fringe, brim=p_brim, band=p_band)


# ---------------------------------------------------------------- shade

# who can throw soft shade on whom: things that move against each other must not leave marks
SEES = dict(body=("body", "scarf", "face"), face=("body", "scarf", "face"), mitts=("mitts",), scarf=("body", "scarf", "face"), tail=("tail",), you=("you", "face", "body"), bruno=("bruno", "face", "body"),
            oda=("oda", "body"), shawl=("shawl", "body"), pim=("pim", "body"), sanna=("sanna", "body"), magnus=("magnus", "body"))


# brush: least openness, rounds of smoothing. Where a scarf lies on itself it must not get black spots
AO_CARE = dict(scarf=(0.45, 14), scarf_tail=(0.30, 6), jacket=(0.16, 2), warmer=(0.20, 3), skin=(0.50, 6), fur=(0.30, 2), beard=(0.20, 1), trousers=(0.10, 2))


def group_of(p):
    if p.group == "scarf" and p.name != "scarf_loop":
        return "tail"
    return p.group


def shade(parts, rays=40, log=print):
    """Openness and bend at every point of the dense meshes."""
    t = time.time()
    G = sorted({group_of(p) for p in parts})
    for g in G:
        occ = [p for p in parts if group_of(p) in SEES.get(g, (g, "body"))]
        P, T, b = [], [], 0
        for p in occ:
            use = p.high if (p.high is not None and group_of(p) == g) else dict(P=p.P, T=p.T)
            P.append(use["P"])
            T.append(split(use["T"]) + b)
            b += len(use["P"])
        P, T = np.concatenate(P), np.concatenate(T)
        grp = np.zeros(len(T), int)                       # 1, 2: sleeves, 3: the sides of the jacket under them
        b = 0
        for p in occ:
            use = p.high if (p.high is not None and group_of(p) == g) else dict(P=p.P, T=p.T)
            n = len(split(use["T"]))
            if "sleeve" in p.info and use is p.high:
                sl, X = p.info["sleeve"], use["P"]
                k = np.where(sl, np.where(X[:, 0] > 0, 1, 2), np.where((np.abs(X[:, 0]) > 0.10) & (X[:, 2] < 1.36), 3, 0))
                grp[b:b + n] = k[split(use["T"])].max(1)
            b += n
        masks = np.array([[1, 1, 1, 1], [1, 1, 1, 0], [1, 1, 1, 0], [1, 0, 0, 1]], bool)
        ray = Rays(P, T, grp)
        for p in parts:
            if group_of(p) != g or p.high is None:
                continue
            h = p.high
            of = np.zeros(len(h["P"]), int)
            if "sleeve" in p.info:
                sl, X = p.info["sleeve"], h["P"]
                of = np.where(sl, np.where(X[:, 0] > 0, 1, 2), np.where((np.abs(X[:, 0]) > 0.10) & (X[:, 2] < 1.36), 3, 0))
            o = ray.open(h["P"] + h["N"] * 0.0012, h["N"], rays=rays, reach=0.13, of=of, masks=masks[:, :max(int(grp.max()) + 1, 1)])
            h["ao"] = 0.55 * o[:, 0] + 0.45 * np.clip(o[:, 1], 0, 1.15)
            cv = curvature(h["P"], split(h["T"]), h["N"])
            A = link(split(h["T"]), len(h["P"]))
            low, turns = AO_CARE.get(p.brush, (0.0, 1))
            for _ in range(turns):
                h["ao"] = 0.5 * h["ao"] + 0.5 * (A @ h["ao"])
            h["ao"] = low + (1 - low) * h["ao"]
            for _ in range(3):
                cv = 0.5 * cv + 0.5 * (A @ cv)
            h["cv"] = np.clip(cv, -300, 300)
        for p in parts:
            if group_of(p) == g and p.high is None:
                p.info["ray"] = ray
    log(f"shade {time.time() - t:.1f} s")


# ---------------------------------------------------------------- the atlas

def fill(img, done):
    """Give the unused texels the colours around them, so that small mip levels do not bleed."""
    from PIL import Image
    w = done.astype(f4)
    col = img * w[..., None]
    out, have = img.copy(), done.copy()
    n = img.shape[0]
    lv, W = col, w
    while n > 1 and not have.all():
        n //= 2
        lv = (lv[0::2, 0::2] + lv[1::2, 0::2] + lv[0::2, 1::2] + lv[1::2, 1::2])
        W = W[0::2, 0::2] + W[1::2, 0::2] + W[0::2, 1::2] + W[1::2, 1::2]
        k = img.shape[0] // n
        m = np.repeat(np.repeat(W, k, 0), k, 1)
        c = np.repeat(np.repeat(lv, k, 0), k, 1) / np.maximum(m, 1e-9)[..., None]
        q = ~have & (m > 0)
        out[q] = c[q]
        have |= q
    return out


def atlas(parts, size, pad, log=print, soft=0.62):
    """Paint one atlas. Returns colour, normal and (occlusion, roughness, metal) pictures, 8 bit, top row first."""
    t0 = time.time()
    own = [p for p in parts if not p.share]
    scale = lay_out(parts, size, pad)
    ST, T, b, tb = [], [], 0, [0]
    for p in own:
        ST.append(p.st * size)
        T.append(p.T + b)
        b += len(p.P)
        tb.append(tb[-1] + len(p.T))
    lm, tri = raster(np.concatenate(ST).astype(np.float64), np.concatenate(T), size, pad * 0.5)
    log(f"atlas {size}: {len(own)} parts, {scale:.0f} px per metre, {100 * (tri >= 0).mean():.0f} % used, {time.time() - t0:.1f} s")
    col, nor, orm = np.zeros((size, size, 3), f4), np.zeros((size, size, 3), f4), np.zeros((size, size, 3), f4)
    Hm, Pp = np.zeros((size, size), f4), np.zeros((size, size), f4)
    flat = tri.ravel()
    ch = np.full(size * size, -1, np.int64)
    todo = []
    for i, p in enumerate(own):
        t = time.time()
        ij = np.flatnonzero((flat >= tb[i]) & (flat < tb[i + 1]))
        if not len(ij):
            continue
        l = np.clip(lm.reshape(-1, 2)[ij], -0.6, 1.6)
        q = Px(p, size, scale, flat[ij] - tb[i], l, ij)
        c, h, r, m = PAINT[p.brush](q)
        ao = getattr(q, "ao_", None)
        if ao is None:
            ray = p.info.get("ray")
            if ray is not None:
                s = max(1, len(ij) // 60000)
                o = ray.open(q.X[::s] + q.N[::s] * 0.0015, q.N[::s], rays=32, reach=0.10)
                o = 0.55 * o[:, 0] + 0.45 * np.clip(o[:, 1], 0, 1.15)
                ao = np.interp(np.arange(len(ij)), np.arange(len(ij))[::s], o) if s == 1 else o[cKDTree(q.X[::s]).query(q.X)[1]]
            else:
                ao = np.ones(q.n)
        ao = np.clip(ao / 0.93, 0, 1)
        if p.mat != "glass":
            k = 1 - soft * (1 - ao**1.15)                 # soft shade in the folds, a little warm where it is deep
            c = np.clip(c, 0, 1) * (k[:, None] ** np.array([1.0, 1.0, 1.0] if p.mat == "dye" else [0.94, 1.0, 1.04], f4))
        col.reshape(-1, 3)[ij] = np.clip(c, 0, 1)
        orm.reshape(-1, 3)[ij] = np.stack([0.25 + 0.75 * ao, np.clip(np.broadcast_to(r, (q.n,)), 0.05, 1), np.broadcast_to(np.asarray(m, f4), (q.n,))], 1)
        Hm.ravel()[ij], Pp.ravel()[ij] = h, q.ppm
        ch[ij] = i * 1000 + p.isl[p.T[flat[ij] - tb[i], 0]]
        n = np.stack([dot(q.HN, q.tx), dot(q.HN, q.ty), np.maximum(dot(q.HN, q.N), 0.12)], 1)
        nor.reshape(-1, 3)[ij] = n / n[:, 2:]
        if time.time() - t > 4 or getattr(q, "miss", 0) > 0.02:
            log(f"  {p.name:18s} {len(ij):8d} texels {time.time() - t:5.1f} s, {100 * getattr(q, 'miss', 0):.1f} % off the dense mesh")
    # fine relief: slope of the painted height, never across a border
    C2 = ch.reshape(size, size)
    gx, gy = np.zeros_like(Hm), np.zeros_like(Hm)
    a = (C2[:, 2:] == C2[:, 1:-1]) & (C2[:, :-2] == C2[:, 1:-1]) & (C2[:, 1:-1] >= 0)
    gx[:, 1:-1] = np.where(a, (Hm[:, 2:] - Hm[:, :-2]) * 0.5 * Pp[:, 1:-1], 0)
    a = (C2[2:] == C2[1:-1]) & (C2[:-2] == C2[1:-1]) & (C2[1:-1] >= 0)
    gy[1:-1] = np.where(a, (Hm[2:] - Hm[:-2]) * 0.5 * Pp[1:-1], 0)
    n = np.stack([nor[..., 0] - np.clip(gx, -1.6, 1.6), nor[..., 1] - np.clip(gy, -1.6, 1.6), np.ones_like(gx)], -1)
    n = n / np.linalg.norm(n, axis=-1, keepdims=True)
    done = tri >= 0
    n[~done] = (0, 0, 1)
    col, orm = fill(col, done), fill(orm, done)
    to8 = lambda a: (np.clip(a[::-1], 0, 1) * 255 + 0.5).astype(np.uint8)
    log(f"atlas {size} done {time.time() - t0:.1f} s")
    return to8(col), to8(n * 0.5 + 0.5), to8(orm)


def jpeg(im, q):
    from PIL import Image
    b = io.BytesIO()
    Image.fromarray(im).save(b, "JPEG", quality=q, subsampling=0 if q >= 85 else 2, optimize=True, progressive=True)
    return b.getvalue()
