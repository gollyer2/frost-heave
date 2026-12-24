"""Oda: seventy-five, champion for thirty-one winters. Head with headscarf, spectacles and braid, and the shawl.

    python athlete_oda.py [Head_Oda] [Extra_Oda]
"""
import athlete_paint as PT
from athlete_heads import *

# ---------------------------------------------------------------- her face

EYE_O = V(0.0345, -0.1040, 1.6370)
# lines of the face, left side; the smile is one line across and climbs a little more on her left: cheeky
SMILE = Curve([V(-0.0475, -0.0930, 1.5570), V(-0.0410, -0.1010, 1.5520), V(-0.0250, -0.1130, 1.5455), V(0.0000, -0.1190, 1.5430), V(0.0260, -0.1125, 1.5465), V(0.0430, -0.1000, 1.5550), V(0.0500, -0.0920, 1.5615)])
LAUGH = Curve([V(0.0205, -0.1270, 1.6010), V(0.0370, -0.1170, 1.5905), V(0.0510, -0.1030, 1.5740), V(0.0585, -0.0930, 1.5570), V(0.0600, -0.0880, 1.5440)])
CRESCENT = Curve([V(0.0170, -0.118, 1.6320), V(0.0250, -0.122, 1.6378), V(0.0350, -0.123, 1.6400), V(0.0455, -0.119, 1.6370), V(0.0540, -0.112, 1.6305)])


def line(P, C, r, n=16):
    """Distance to a curve with the radius r(t)."""
    t = np.linspace(0, 1, n)
    Q = C.at(t)
    d = None
    for i in range(n - 1):
        q = sd_cone(P, Q[i], Q[i + 1], r(t[i]), r(t[i + 1]))
        d = q if d is None else np.minimum(d, q)
    return d


def oda_vol(nose=True, h=0.0026):
    v = Vol((-0.125, -0.195, 1.40), (0.125, 0.160, 1.80), h)
    v.add(lambda P: sd_ell(P, V(0, 0.014, 1.662), V(0.0965, 0.1180, 0.1150)))
    v.add(lambda P: sd_ell(P, V(0, -0.028, 1.596), V(0.0880, 0.0870, 0.0860)), 0.05)                    # broad face
    v.add(lambda P: sd_ell(P, V(0, -0.044, 1.531), V(0.0680, 0.0640, 0.0400)), 0.05)                    # soft jaw
    v.add(lambda P: sd_ell(P, V(0, -0.0940, 1.5140), V(0.0260, 0.0190, 0.0175)), 0.03)                  # chin
    v.add(lambda P: sd_cone(P, V(0, 0.010, 1.40), V(0, 0.016, 1.56), 0.060, 0.058), 0.03)
    if not nose:
        return v.blur(2).true()
    S = sx
    v.add(lambda P: sd_ell(S(P), V(0.0535, -0.0870, 1.6010), V(0.0335, 0.0315, 0.0265)), 0.024)         # cheeks pushed up by the smile
    v.add(lambda P: sd_ell(S(P), V(0.0560, -0.0560, 1.5500), V(0.0290, 0.0330, 0.0270)), 0.030)         # and soft below them
    v.add(lambda P: sd_ell(S(P), V(0.0330, -0.0960, 1.6680), V(0.0330, 0.0170, 0.0110)), 0.030)         # brows, round and raised
    v.cut(lambda P: sd_ell(S(P), V(0.0365, -0.1310, 1.6420), V(0.0230, 0.0160, 0.0110)), 0.016)
    v.add(lambda P: sd_ell(S(P), EYE_O, V(0.0200, 0.0170, 0.0150)), 0.0060)                             # lids
    v.add(lambda P: sd_ell(S(P), V(0.0365, -0.1075, 1.6235), V(0.0200, 0.0110, 0.0055)), 0.0065)        # soft bags, she has laughed a lot
    v.add(lambda P: sd_cone(P, V(0, -0.1060, 1.6560), V(0.0005, -0.1290, 1.6180), 0.0125, 0.0165), 0.018)     # a big nose with a hump
    v.add(lambda P: sd_cone(P, V(0.0005, -0.1290, 1.6180), V(0.0010, -0.1375, 1.6000), 0.0160, 0.0185), 0.010)
    v.add(lambda P: sd_ell(P, V(0.0010, -0.1405, 1.5945), V(0.0205, 0.0185, 0.0165)), 0.008)
    v.add(lambda P: sd_ell(S(P), V(0.0185, -0.1240, 1.5915), V(0.0120, 0.0150, 0.0110)), 0.009)
    v.cut(lambda P: sd_ell(S(P), V(0.0100, -0.1360, 1.5770), V(0.0050, 0.0070, 0.0035)), 0.004)
    v.add(lambda P: sd_ell(P, V(0, -0.1040, 1.5560), V(0.0330, 0.0120, 0.0080)), 0.014)                 # upper lip, thin and stretched
    v.add(lambda P: sd_ell(P, V(0, -0.1060, 1.5370), V(0.0280, 0.0120, 0.0078)), 0.010)                 # lower lip
    on = lambda C, k: Curve(v.snap(C.at(np.linspace(0, 1, 9)) * V(1, 1, 1), 6, 0.0) + k * v.grad(v.snap(C.at(np.linspace(0, 1, 9)), 6, 0.0)))
    sm, la, cr = on(SMILE, 0.0002), on(LAUGH, 0.0008), on(CRESCENT, 0.0)
    v.cut(lambda P: line(P, sm, lambda t: 0.0022 + 0.0012 * abs(2 * t - 1)**2, 22), 0.0045)
    for x, z in ((0.0520, 1.5630), (-0.0495, 1.5585)):                                                  # dimples where it ends
        q = v.snap(V(x, -0.0920, z)[None], 6)[0]
        v.cut(lambda P: sd_ball(P, q, 0.0030), 0.010)
    v.cut(lambda P: line(S(P), la, lambda t: 0.0003 + 0.0019 * math.sin(pi * min(1, 0.10 + 0.90 * t))), 0.0080)
    v.cut(lambda P: line(S(P), cr, lambda t: 0.0004 + 0.0022 * math.sin(pi * t)**0.7), 0.0026)
    v.cut(lambda P: sd_cone(S(P), V(0.000, -0.1120, 1.5250), V(0.028, -0.1030, 1.5225), 0.0010, 0.0004), 0.008)                       # fold above the chin
    v.info = dict(smile=sm, laugh=la, crescent=cr)
    return v.blur(1)


def skin():
    v = oda_vol()
    p = carve("oda_skin", "skin_oda", v, 2300, dirs=[(0, -1, 0.10), (1, 0.05, 0), (-1, 0.05, 0), (0, 1, 0), (0, 0, 1), (0, -0.1, -1)], even=0.8e-4, cutaway=lambda c: c[:, 2] > 1.470)
    p.density = 1.75
    p.info["hide"] = True
    p.info["lines"] = {k: c.at(np.linspace(0, 1, 60)) for k, c in v.info.items()}
    return p


# ---------------------------------------------------------------- headscarf

KNOT = V(0.0015, -0.1300, 1.4865)
EGG = lambda x, z: np.sqrt((x / np.where(z > 1.612, 0.0890, 0.0890 - 0.10 * np.maximum(1.560 - z, 0)))**2 + ((z - 1.612) / np.where(z > 1.612, 0.0950, 0.1205))**2) - 1       # the opening for the face, seen from the front


STOUT = 0.35                                              # her build in the game; the headscarf has no shape key and is made for it
_COAT = []


def coat():
    """The jacket as she wears it: dense points, normals, weights."""
    if not _COAT:
        import athlete_forms as FM
        J = FM.shape([p for p in fetch("jacket") if p.brush == "jacket"])
        P, D, W = (np.concatenate(a) for a in ([p.P for p in J], [p.morph["stout"] for p in J], [p.W for p in J]))
        q = CL.load("jacket")
        d, i = cKDTree(P).query(q["P"], k=4)
        w = 1 / (d + 1e-3)
        w = (w / w.sum(1)[:, None])[..., None]
        _COAT.append((q["P"] + STOUT * (D[i] * w).sum(1), q["N"], (W[i] * w).sum(1)))
    return _COAT[0]


def hood_vol(h=0.0034):
    v = Vol((-0.180, -0.185, 1.390), (0.180, 0.225, 1.830), h)
    v.add(lambda P: sd_ell(P, V(0, 0.022, 1.673), V(0.1110, 0.1330, 0.1200)))
    v.add(lambda P: sd_ell(P, V(0, -0.006, 1.590), V(0.1010, 0.1060, 0.0950)), 0.05)
    v.add(lambda P: sd_ell(P, V(0, -0.028, 1.530), V(0.0830, 0.0820, 0.0470)), 0.04)                    # under the jaw
    v.add(lambda P: sd_cone(P, V(0, 0.012, 1.43), V(0, 0.016, 1.56), 0.078, 0.074), 0.04)
    v.add(lambda P: sd_cone(sx(P), V(0.056, -0.060, 1.516), V(0.004, -0.108, 1.488), 0.020, 0.0125), 0.020)             # gathered towards the knot
    v.add(lambda P: sd_ell(P, V(0, 0.085, 1.520), V(0.060, 0.050, 0.070)), 0.05)                        # the third corner lies over the plait
    f = oda_vol(True, 0.0034).true().blur(26)
    v.add(lambda P: f.sample(np.stack(np.broadcast_arrays(*P), -1)) - 0.0105, 0.010)                    # never inside her cheeks
    v.add(lambda P: sd_flat(P, V(0, 0.108, 1.620), V(0, 0.168, 1.515), 0.056, 0.030, unit(V(0, 0.87, 0.50)), 0.62), 0.035)
    v.add(lambda P: sd_flat(P, V(0, 0.168, 1.515), V(0, 0.196, 1.455), 0.030, 0.0075, unit(V(0, 0.93, 0.36)), 0.80), 0.014)
    v.add(lambda P: sd_flat(P, V(0, -0.002, 1.395), V(0, 0.004, 1.492), 0.158, 0.098, V(0, 1, 0), 0.95), 0.022)           # and out over the collar
    P, N, _ = coat()
    m = (P[:, 2] > 1.39) & (np.hypot(P[:, 0], P[:, 1]) < 0.185)
    P, N, t = P[m], N[m], cKDTree(P[m])

    def over(Q):                                          # it lies on the collar of her jacket
        X = np.stack(np.broadcast_arrays(*Q), -1)
        d, i = t.query(X, k=6, workers=6)
        e = ((X[..., None, :] - P[i]) * N[i]).sum(-1).mean(-1) - 0.0080
        r = np.hypot(X[..., 0], X[..., 1])
        return np.where((r < 0.168) & (d[..., 0] < 0.05), e, 0.05)
    v.add(over, 0.012, lo=(-0.175, -0.175, 1.40), hi=(0.175, 0.175, 1.515))
    return v.blur(2).true()


def pleats(X, d0=0.10):
    """Folds that all run to the knot, deep near it and gone at the crown."""
    q = X - KNOT
    a = np.arctan2(q[:, 2], q[:, 1] + 0.012 + 0.10 * np.abs(q[:, 0]))
    r = np.linalg.norm(q * V(0.8, 1, 1), axis=1)
    s = np.sign(q[:, 0])
    f = np.sin(15.0 * a + 1.1 * s + 2.2 * np.sin(2.3 * a + s)) + 0.45 * np.sin(29 * a + 2.0 * s + 1.5 * np.sin(4 * a))
    k = 0.0036 * np.exp(-(np.maximum(r - 0.035, 0) / d0)**2) * sstep(0.010, 0.050, r) + 0.0007
    nape = 0.0030 * np.sin((X[:, 2] + 0.25 * np.abs(X[:, 0])) * 235 + 1.5 * np.sin(X[:, 0] * 30)) * sstep(0.03, 0.09, X[:, 1]) * gauss(X[:, 2], 1.555, 0.045)
    return f * k + nape


def edging(name, brush, X, T, N, pick, section, nu, nv, middle, start, knot=None, soft=5):
    """A folded or rolled edge along an open border of a dense mesh. section: (away from the opening, off the cloth).
    middle: a point in the opening. start: where the ring is joined, best where nobody looks."""
    from scipy import ndimage
    l = max((l for l in loops(T) if pick(X[l])), key=len)
    E, n0 = X[l], N[l]
    c = Curve(E[::max(1, len(l) // 90)], closed=True)
    m = 400
    C = ndimage.gaussian_filter1d(c.at(np.linspace(0, 1, m + 1)[:-1]), soft, axis=0, mode="wrap")
    C = np.roll(C, -int(np.linalg.norm(C - start, axis=1).argmin()), 0)
    nn = unit(ndimage.gaussian_filter1d(n0[cKDTree(E).query(C)[1]], 7, axis=0, mode="wrap"))
    tt = unit(np.roll(C, -1, 0) - np.roll(C, 1, 0))
    nn = unit(nn - tt * dot(nn, tt)[:, None])
    e = np.cross(tt, nn)
    if dot(e, C - middle).mean() < 0:
        e = -e
    length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([C, C[:1]]), axis=0), axis=1))])
    sec = Curve(np.array([(a, b, 0) for a, b in section]))

    def band(nu, nv, fine):
        u, t = np.linspace(0, m, nu + 1), np.linspace(0, 1, nv)
        i = np.round(u).astype(int) % m
        S = sec.at(t)
        U, B = np.meshgrid(u / m, t, indexing="ij")
        L = U * length[-1]
        kn = sstep(0.075, 0.025, np.linalg.norm(C[i] - knot, axis=1))[:, None] if knot is not None else np.zeros((len(i), 1))    # gathered where it goes into the knot
        k = [max(1, round(f * length[-1] / TAU)) * TAU * U for f in (55, 11, 118, 21, 40)]                    # whole waves, so that the ring closes
        wv = 0.0011 * np.sin(k[0] + 3 * np.sin(k[1])) + 0.0009 * np.sin(k[2] + 1)
        x = S[None, :, 0] * (1 + 0.10 * np.sin(k[3] + 1)) * (1 - 0.35 * kn)
        y = S[None, :, 1] + (wv + (0.0011 * np.sin(B * 26 + k[4]) * kn if fine else 0)) * sstep(0.1, 0.35, B)
        P = C[i][:, None] + e[i][:, None] * x[..., None] + nn[i][:, None] * y[..., None]
        mid = S[:, :2].mean(0)
        return P, C[i][:, None] + e[i][:, None] * mid[0] + nn[i][:, None] * (mid[1] - 0.006) + 0 * P, L, B
    G, ref, L, B = band(nu, nv, False)
    b = sheet(name, brush, G, ref, None, el=L, eb=B)
    G2, ref2, L2, B2 = band(m, 40, True)
    H, F = G2.reshape(-1, 3), split(grid_faces(m + 1, 40))
    if (face_normals(H, F) * (H[F].mean(1) - ref2.reshape(-1, 3)[F].mean(1))).sum() < 0:
        F = F[:, ::-1]
    b.high = dict(P=H, T=F, N=smooth_normals(H, F), rest=np.stack([L2.ravel(), B2.ravel(), 0 * L2.ravel()], 1), grid=(m + 1, 40))
    b.info["at"] = ("el", length[-1], "eb", 1.0)
    b.info["length"] = length[-1]
    b.attr["rest"] = np.stack([L.ravel(), B.ravel(), 0 * L.ravel()], 1)
    return b


def headscarf():
    v = hood_vol()
    P, Q = v.quads()
    P = even_out(P, Q, v, 8)
    T = split_short(P, Q)
    e = np.where(P[:, 1] < 0.0, EGG(P[:, 0], P[:, 2]) * 0.1, 0.05)
    P, T = trim(P, T, e)
    low = np.minimum(P[:, 2] - 1.4480 + 0.034 * sstep(-0.03, -0.09, P[:, 1]) * np.exp(-(P[:, 0] / 0.085)**2), 0.1500 - np.hypot(P[:, 0], P[:, 1]) + 3 * np.maximum(P[:, 2] - 1.490, 0) + 0.1 * sstep(0.085, 0.055, np.abs(P[:, 0])) * sstep(0.07, 0.11, P[:, 1]))
    P, T = trim(P, T, np.maximum(low, (P[:, 1] - 0.158) * 0.5))
    k = pieces(T, len(P))
    P, T = keep_faces(P, T, k == np.bincount(k).argmax())
    rest = P.copy()
    n = v.grad(P)
    w = Waves(17, 0.075, 3, 10)
    X = P + n * (pleats(P) + 0.0014 * w(P))[:, None]
    A = link(T, len(X))
    for _ in range(2):
        X = X + 0.5 * (A @ X - X)
    q = dict(P=X, T=T, N=smooth_normals(X, T), rest=rest)
    r = rest
    wt = 1 + 1.2 * sstep(0.12, 0.04, np.linalg.norm(r - KNOT, axis=1))
    p = lower("oda_hood", "kerchief", q, 1950, lambda X, F: ((X[F].mean(1)[:, 0] > 0).astype(int), None), lambda k, X, t: None, wt, even=1.5e-4)
    p.attr["way"] = align(p, p.attr["rest"][:, 1])
    out = [p]
    face_ = lambda E: (E[:, 1] < -0.02).mean() > 0.5 and E[:, 2].max() > 1.66
    out.append(edging("oda_edge", "kerchief_edge", X, T, q["N"], face_, [(0.0110, -0.0125), (0.0000, -0.0080), (-0.0050, -0.0030), (-0.0056, 0.0022), (-0.0020, 0.0060), (0.0050, 0.0072), (0.0140, 0.0068), (0.0215, 0.0060), (0.0250, 0.0040), (0.0248, 0.0000)], 58, 7, V(0, -0.16, 1.60), KNOT, KNOT, 9))
    # the knot and its two ends
    v = Vol((-0.105, -0.215, 1.380), (0.105, -0.070, 1.535), 0.0022)
    K0 = KNOT
    v.add(lambda P: sd_ell(P, K0, V(0.0165, 0.0135, 0.0150)))
    R = np.stack([unit(V(0.35, 0.10, 1.0)), unit(V(0, -1, 0.10)), unit(np.cross(unit(V(0.35, 0.10, 1.0)), unit(V(0, -1, 0.10))))])
    v.add(lambda P: sd_torus(P, K0 + V(0, -0.001, 0), R, 0.0150, 0.0125, 0.0062), 0.003)
    for sg, pts, wd in ((1, [K0 + V(0.006, -0.004, -0.004), V(0.028, -0.1460, 1.4710), V(0.051, -0.1660, 1.4460), V(0.067, -0.1830, 1.4120)], (0.0085, 0.0205, 0.0250, 0.0050)),
                        (-1, [K0 + V(-0.006, -0.004, -0.006), V(-0.020, -0.1460, 1.4610), V(-0.037, -0.1680, 1.4320), V(-0.047, -0.1860, 1.3950)], (0.0085, 0.0195, 0.0240, 0.0045))):
        cu = Curve(pts)
        t = np.linspace(0, 1, 9)
        w_ = pchip([0, 0.35, 0.72, 1.0], wd)
        up = unit(V(0.30 * sg, -1.0, 0.45))
        for i in range(8):
            a, b_ = cu.at(t[i]), cu.at(t[i + 1])
            tn = unit(b_ - a)
            v.add(lambda P: sd_flat(P, a, b_, float(w_(t[i])), float(w_(t[i + 1])), up - tn * (up @ tn), 0.24), 0.0022)
        ax, tn = cu.at(0.5), unit(cu.at(0.9) - cu.at(0.1))
        sd = unit(np.cross(up, tn))
        v.push(lambda P: 0.0026 * np.sin(((P[0] - ax[0]) * sd[0] + (P[1] - ax[1]) * sd[1] + (P[2] - ax[2]) * sd[2]) * 330) * sstep(0.010, 0.030, np.sqrt((P[0] - K0[0])**2 + (P[1] - K0[1])**2 + (P[2] - K0[2])**2)) * (P[0] * sg > 0.0))
    for sg in (1, -1):                                    # where the cloth comes in from both sides
        v.add(lambda P: sd_flat(P, V(0.036 * sg, -0.0980, 1.5010), K0 + V(0.004 * sg, 0.002, 0.002), 0.0165, 0.0085, unit(V(0.45 * sg, -0.7, -0.5)), 0.50), 0.004)
    v.blur(1)
    k = carve("oda_knot", "kerchief_knot", v, 760, dirs=[(0, -1, 0.25), (0, 1, -0.25), (0, -0.2, -1), (0, 0, 1)], even=1.0e-4)
    out.append(k)
    for a in out:
        a.mat = "dye"
        if a.name != "oda_edge":
            a.info["motifs"] = scatter(a.high["P"], a.high["N"], 0.0225)
    return out


def scatter(X, N, gap, it=40, seed=4):
    """Places for a small printed pattern: evenly spread over any shape, so that it needs no seam."""
    d, i = cKDTree(X).query(X, k=7)
    area = (pi * d[:, 6]**2 / 6.0).sum()
    n = max(8, int(area / (gap * gap * 0.866)))
    C = X[np.random.default_rng(seed).choice(len(X), n, replace=False)]
    for _ in range(it):
        i = cKDTree(C).query(X)[1]
        m = np.bincount(i, minlength=n)
        C = np.where(m[:, None] > 0, np.stack([np.bincount(i, X[:, k], n) for k in range(3)], 1) / np.maximum(m, 1)[:, None], C)
    j = cKDTree(X).query(C)[1]
    C, z = X[j], N[j]
    a = unit(np.cross(z, np.repeat(V(0.8, 0.1, 0.6)[None], n, 0)))
    return C, a, np.cross(z, a)


# ---------------------------------------------------------------- hair

def strand(tf, pts, W, H, up, K=None):
    """One lock along given points."""
    n = tf.K
    cu = Curve(pts)
    t = np.linspace(0, 1, n)
    P = cu.at(t)
    T_ = unit(np.gradient(P, axis=0))
    U = np.broadcast_to(np.asarray(up, float), P.shape)
    Nd = unit(U - T_ * dot(U, T_)[:, None])
    tf.P.append(P), tf.W.append(np.cross(Nd, T_)), tf.N.append(Nd)
    g = pchip([0, 0.10, 0.40, 0.75, 1.0], [0.55, 0.90, 1.0, 0.70, 0.10])(t)
    tf.rw.append(np.maximum(g * W / 2, 0.0013)), tf.rn.append(np.maximum(g * H / 2, 0.0012))


def hair():
    f = oda_vol(False)
    r = np.random.default_rng(3)
    on = lambda x, y, z, l: f.snap(V(x, y, z)[None], 6, l)[0]
    tf = Tufts(11)
    for sg in (1, -1):                                    # parted in the middle, combed to both sides under the scarf
        for i in range(7):
            u = i / 6
            j = r.uniform(-1, 1, 5)
            z0 = 1.7180 - 0.0050 * u
            a = on(sg * (0.0015 + 0.0045 * u), -0.100, 1.7300 - 0.034 * u + 0.001 * j[0], 0.0030)
            b = on(sg * (0.040 + 0.004 * u), -0.090, 1.7180 - 0.036 * u + 0.002 * j[1], 0.0045)
            c = on(sg * (0.072 + 0.004 * u), -0.066, 1.6960 - 0.038 * u + 0.002 * j[2], 0.0030)
            d = on(sg * (0.093), -0.030, 1.6720 - 0.036 * u, -0.0030)
            strand(tf, [a, b, c, d], 0.0125, 0.0100, unit(V(sg * 0.35, -0.85, 0.35)))
    h1 = fur("oda_hair", "hair_oda", tf, 520, h=0.0022, k=0.0025, dirs=[(0, -1, 0.3), (0.9, -0.5, 0.2), (-0.9, -0.5, 0.2), (0, 0.4, 1), (0, 0, -1)], hide=lambda c: f.sample(c) > -0.0005)
    g = oda_vol(True, 0.0030)
    tf = Tufts(17)                                        # the one that never stays under the scarf
    for i, (dx, dz, w, off, a) in enumerate(((0.0, 0.0, 0.0076, 0.0040, 0.0), (0.0050, 0.006, 0.0062, 0.0034, 0.9), (-0.0046, -0.008, 0.0054, 0.0044, -0.8), (0.0024, -0.014, 0.0046, 0.0058, 1.8))):
        pts = [(0.0590, 1.6930), (0.0690, 1.6760), (0.0735, 1.6540), (0.0720, 1.6320), (0.0675, 1.6090), (0.0665, 1.5880 + dz), (0.0730, 1.5745 + dz)]
        q = [g.snap(V(x + dx * k / 4 + 0.0022 * math.sin(k * 1.9 + a), -0.110 + 0.35 * (x - 0.05), z)[None], 8, (-0.0050, -0.0010, off * 0.7)[k] if k < 3 else off if k < 5 else off + 0.002 * (k - 4))[0] for k, (x, z) in enumerate(pts)]
        strand(tf, q, w, w * 0.62, unit(V(0.6, -1, 0)))
    h2 = fur("oda_strand", "brow_oda", tf, 280, h=0.0017, k=0.0014, dirs=[(0.7, -0.7, 0), (-0.4, -1, 0), (0, 0.2, 1)], hide=lambda c: g.sample(c) > -0.0004)
    tf = Tufts(11)                                        # brows
    on = lambda x, z, l: g.snap(V(x, -0.118, z)[None], 8, l)[0]
    for sg, up in ((1, 0.0030), (-1, 0.0)):
        for k in range(11):
            u = k / 10
            x0 = 0.0115 + 0.0480 * u
            arc = lambda x: 1.6655 + up + 0.0085 * math.sin(pi * min(1, (x - 0.004) / 0.066)**0.9)
            ln, ri = 0.0150 - 0.0020 * u, (0.0075 * (1 - u)**1.5 - 0.0050 * u) + 0.0022 * r.uniform(-1, 1)
            dz = 0.0016 * r.uniform(-1, 1)
            strand(tf, [on(sg * (x0 + ln * w), arc(x0 + ln * w) - 0.0018 + dz + ri * w**1.4, 0.0002 + 0.0022 * w) for w in (0, 0.33, 0.66, 1.0)], 0.0066, 0.0064, V(0, -1, 0.3))
    h3 = fur("oda_brows", "brow_oda", tf, 300, h=0.0015, k=0.0012, dirs=[(0, -1, 0), (0, 0, 1), (0, 0, -1)], hide=lambda c: g.sample(c) > -0.0004)
    for a, d in ((h1, 1.25), (h2, 1.8), (h3, 1.8)):
        a.density = d
    return [h1, h2, h3]


# ---------------------------------------------------------------- spectacles

def spectacles():
    c, n, R, rim = V(0.0350, -0.1400, 1.6335), unit(V(0.13, -0.99, -0.10)), 0.0222, 0.00165
    x = unit(np.cross(Z3, n))
    y = np.cross(n, x)
    out = []
    for nm, s in (("L", V(1, 1, 1)), ("R", V(-1, 1, 1))):
        a = np.linspace(0, TAU, 29)[:-1]
        cu = Curve((c + np.cos(a)[:, None] * x * R + np.sin(a)[:, None] * y * R) * s, closed=True)
        out.append(tube(f"oda_rim{nm}", "brass", cu, np.linspace(0, 1, 25), np.full(25, rim), 5, n * s, 1.0))
        h = (c + x * R) * V(1, 1, 1) + V(0.0006, 0, 0.0060)
        arm = Curve([h, h + V(0.0060, 0.0040, 0.0008), V(0.0790, -0.1010, 1.6410), V(0.0925, -0.0680, 1.6420), V(0.0945, -0.0520, 1.6420)])
        out.append(tube(f"oda_arm{nm}", "brass", Curve(arm.Q * s) if hasattr(arm, "Q") else Curve(arm.at(np.linspace(0, 1, 9)) * s), np.linspace(0, 1, 7), np.array([0.0026, 0.0018, 0.0014, 0.0014, 0.0014, 0.0014, 0.0014]), 5, Z3))
    b = c - x * R * 0.96 + V(0, 0, 0.0045)
    out.append(tube("oda_bridge", "brass", Curve([b, b + V(-0.0045, -0.0045, 0.0030), V(0, -0.1535, b[2] + 0.0042), (b + V(-0.0045, -0.0045, 0.0030)) * V(-1, 1, 1), b * V(-1, 1, 1)]), np.linspace(0, 1, 8), np.full(8, 0.0016), 5, Z3))
    for q in out:
        q.density = 0.7
    return out


# ---------------------------------------------------------------- plait

BRAID = Curve([V(0.0, 0.100, 1.575), V(0.0, 0.150, 1.530), V(0.0, 0.186, 1.475), V(0.0, 0.203, 1.400), V(0.0, 0.211, 1.300), V(0.0, 0.209, 1.215)])


def plait():
    """Three thick locks, each over the next, tied at the end."""
    n = 71
    t = np.linspace(0, 1, n)
    C, T_ = BRAID.at(t), BRAID.tan(t)
    sd = np.repeat(V(1, 0, 0)[None], n, 0)
    out = unit(np.cross(sd, T_))
    out = np.where(out[:, 1:2] < 0, -out, out)
    tf = Tufts(n)
    slim = pchip([0, 0.10, 0.50, 0.88, 1.0], [0.70, 1.0, 0.98, 0.78, 0.52])(t)
    ph = t * BRAID.len / 0.086 * TAU
    for k in range(3):
        a = ph + k * TAU / 3
        P = C + sd * (0.0155 * np.sin(a) * slim)[:, None] + out * (0.0080 * np.sin(2 * a) * slim)[:, None]
        T2 = unit(np.gradient(P, axis=0))
        N = unit(out - T2 * dot(out, T2)[:, None])
        tf.P.append(P), tf.W.append(np.cross(N, T2)), tf.N.append(N)
        tf.rw.append(0.0148 * slim), tf.rn.append(0.0112 * slim)
    p = fur("oda_plait", "plait_oda", tf, 1000, h=0.0024, k=0.0014, dirs=[(0, 1, 0), (0, -1, 0), (1, 0.2, 0), (-1, 0.2, 0)])
    e, d = BRAID.at(1.0), unit(BRAID.tan(1.0))
    tf = Tufts(11)
    for i in range(7):
        a = i / 7 * TAU
        o = V(math.cos(a), math.sin(a), 0)
        b = e - d * 0.006
        strand(tf, [b + o * 0.0030, b + o * 0.0085 + d * 0.018, b + o * 0.0095 + d * 0.040, b + o * 0.0030 + d * (0.064 + 0.006 * math.sin(i * 2.1))], 0.0135, 0.0110, o)
    q = fur("oda_plait_end", "hair_oda", tf, 260, h=0.0022, k=0.0030, dirs=[(0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0)])
    a = np.linspace(0, TAU, 13)                           # wool thread wound round the end
    pr = np.array([(0.0090, 0.0075), (0.0126, 0.0060), (0.0138, 0.0020), (0.0138, -0.0030), (0.0126, -0.0075), (0.0085, -0.0095)])
    G = e + np.stack([np.cos(a)[:, None] * pr[:, 0], np.sin(a)[:, None] * pr[:, 0] * 0.96, np.repeat(pr[None, :, 1], 13, 0)], -1)
    w = sheet("oda_tie", "tie_oda", G, e + 0 * G, None)
    w.mat = "dye"
    g = [w]
    return [p, q] + g


def head_oda():
    s, sc, h, gl = skin(), headscarf(), hair(), spectacles()
    pl = plait()
    W = {p.name: p.W for p in pl}
    out = on_head([s] + sc + h + gl + pl, "Head_Oda", "oda")
    def swing(P):
        z = [BONES[f"Braid{i}"][0][2] for i in (1, 2, 3)]
        h = P[:, 2]
        w1, w2, hd = sstep(z[1] + 0.03, z[1] - 0.03, h), sstep(z[2] + 0.03, z[2] - 0.03, h), sstep(1.548, 1.590, h)
        U = np.zeros((len(h), len(ORDER)))
        U[:, IX["Head"]] = hd
        U[:, IX["Braid1"]], U[:, IX["Braid2"]], U[:, IX["Braid3"]] = (1 - hd) * (1 - w1), w1 * (1 - w2), w2
        return U
    for p in out:
        if p.name in W:
            p.W = swing(p.P)
        z = p.P[:, 2]
        if p.name in ("oda_skin", "oda_hood", "oda_edge"):                                          # the neck turns with the neck
            t = sstep(1.482, 1.548, z - 0.25 * np.minimum(p.P[:, 1], 0) * 0)[:, None]
            p.W = weigh(p.P, ["Neck", "Head", "Chest"]) * (1 - t) + one("Head", len(z)) * t
        if p.name == "oda_hood":
            P, N, JW = coat()
            d, i = cKDTree(P).query(p.P, k=12)
            k = (sstep(0.030, 0.011, d[:, 0]) * sstep(1.505, 1.485, z))[:, None]
            p.W = p.W * (1 - k) + JW[i].mean(1) * k
            k = (sstep(0.150, 0.172, p.P[:, 1]) * sstep(0.062, 0.040, np.abs(p.P[:, 0])))[:, None]
            p.W = p.W * (1 - k) + swing(p.P) * k
        if p.name == "oda_knot":
            d = np.linalg.norm(p.P - KNOT, axis=1)
            t = sstep(0.018, 0.085, d) * (z < KNOT[2])
            p.W = (one("Head", len(z)) * (0.62 - 0.34 * t)[:, None] + one("Neck", len(z)) * (0.38 - 0.03 * t)[:, None] + one("Chest", len(z)) * (0.37 * t)[:, None])
    return out


# ---------------------------------------------------------------- shawl

def hem_of(X):
    """How far above the lower border of the shawl a place is: a point down the back, round over the arms, shorter in front."""
    a, t = np.abs(X[:, 0]), sstep(0.045, -0.055, X[:, 1])
    back, front = 1.165 + 0.46 * a, 1.222 + 0.30 * a
    return (X[:, 2] - (back * (1 - t) + front * t) - 0.012 * np.sin(a * 21) * (1 - 0.5 * t)) / 1.10


def lap_of(X):
    """Distance to the edge of the half that lies on top, in front. Positive: on top."""
    a, b = V(-0.052, 1.500), V(0.062, 1.215)
    d = unit(b - a)
    q = np.stack([X[:, 0], X[:, 2]], 1) - a
    s = -(q[:, 0] * d[1] - q[:, 1] * d[0]) + 0.006 * np.sin((q @ d) * 22)
    return np.where(X[:, 1] < 0.02, s, 0.2 * np.sign(X[:, 0]))


def bent(P, W, S):
    i, w = four(W)
    A = (S[i.astype(int)] * (w / 255.0)[..., None, None]).sum(1)
    return np.einsum("nij,nj->ni", A[:, :, :3], P) + A[:, :, 3]


def clearance(L, F, W, margin=0.0060, most=0.020):
    """How much farther out every place of the shawl has to lie, so that the jacket does not come through when she moves."""
    import athlete_forms as FM
    import athlete_pose as AP
    J = [p for p in fetch("jacket") if p.brush == "jacket"]
    me = Part("shawl", "shawl", L, F, L[:, :2])
    me.W, me.node = W, "Extra_Oda"
    FM.shape(J + [me])
    k = 0.35
    JP, JW, JR = np.concatenate([p.P + k * p.morph["stout"] for p in J]), np.concatenate([p.W for p in J]), np.concatenate([p.P for p in J])
    JT = np.concatenate([p.T + b for p, b in zip(J, np.cumsum([0] + [len(p.P) for p in J]))])
    mid = JR[JT].mean(1)
    n = smooth_normals(L, F)
    A = link(F, len(L))
    E = edges(F)[0]
    need = np.zeros(len(L))
    poses = [S for _, S, _ in AP.tests(["ready", "catch", "swing", "low", "slide", "up", "star", "sprint", "pushed", "lob", "side", "pack", "tired", "back", "reach"])]
    poses += [AP.Clips().at(c, t) for c, ts in (("laugh", (0.3, 0.9, 1.4)), ("wave", (0.5, 1.0)), ("beckon", (0.6, 1.2)), ("win_a", (0.4, 1.0, 1.6)), ("win_b", (0.5, 1.2)), ("throw_star", (0.5, 0.9))) if c in AP.Clips().clips for t in ts]
    for turn in range(4):
        extra = np.zeros(len(L))
        for S in poses:
            a, b = bent(JP, JW, S), bent(L + n * need[:, None] + k * me.morph["stout"], W, S)
            ray, nb = Rays(a, JT), smooth_normals(b, F)
            for front, back in ((0.030, 0.0), (0.0, margin)):
                t, q, d = ray.find(b, nb, front, back)
                ok = (t >= 0) & (np.linalg.norm(mid[np.maximum(t, 0)] - L, axis=1) < 0.075)
                extra = np.maximum(extra, np.where(ok, (d + margin) if front else (margin - d), 0))
        for _ in range(2):
            m = extra.copy()
            np.maximum.at(m, E[:, 0], 0.72 * extra[E[:, 1]])
            np.maximum.at(m, E[:, 1], 0.72 * extra[E[:, 0]])
            extra = m
        for _ in range(3):
            extra = 0.5 * extra + 0.5 * (A @ extra)
        need = np.minimum(need + extra, most)
        print(f"  clearance, round {turn}: {(extra > 0.0005).sum()} of {len(L)} places moved, most {1000 * need.max():.1f} mm", flush=True)
        if extra.max() < 0.001:
            break
    for _ in range(4):                                    # no dents between the raised places
        need = np.maximum(need, A @ need)
    for _ in range(4):
        need = 0.5 * need + 0.5 * (A @ need)
    return need


def shawl():
    q = CL.load("jacket")
    P, N = q["P"], q["N"]
    v = Vol((-0.47, -0.30, 1.06), (0.47, 0.29, 1.57), 0.0056)
    ax = [v.lo[k] + v.h * np.arange(v.n[k]) for k in range(3)]
    G = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
    d, i = cKDTree(P).query(G, k=4, distance_upper_bound=0.09, workers=6)
    ok = np.isfinite(d[:, 0])
    D = np.full(len(G), 0.09)
    j = np.where(np.isfinite(d[ok]), i[ok], i[ok][:, :1])
    D[ok] = ((G[ok][:, None] - P[j]) * N[j]).sum(-1).mean(1)
    D[~ok & (np.hypot(G[:, 0], G[:, 1]) < 0.17) & (G[:, 2] < 1.40)] = -0.09
    D = D.reshape(v.n).astype(np.float32)
    v.D = D - 0.0150
    v.add(lambda P: sd_flat(P, V(0, 0.002, 1.40), V(0, 0.004, 1.53), 0.142, 0.100, V(0, 1, 0), 0.92), 0.03)              # up round the neck, over the headscarf
    v.blur(16)
    jac = D - 0.0085
    v.D = smin(v.D - 0.0020, jac, 0.010).astype(np.float32)
    knobs = np.concatenate([p.P for p in fetch("toggles")])
    knobs = knobs[knobs[:, 2] > 1.17]
    d = cKDTree(knobs).query(G, distance_upper_bound=0.05, workers=6)[0]
    v.D = smin(v.D, np.minimum(d, 0.05).reshape(v.n).astype(np.float32) - 0.0085, 0.014).astype(np.float32)          # the toggles of the jacket stay below it
    v.blur(3)
    v.true()
    P, Q = v.quads()
    P = even_out(P, Q, v, 8)
    T = split_short(P, Q)
    P, T = trim(P, T, hem_of(P))
    rim = 1.4680 - 0.060 * sstep(0.02, -0.08, P[:, 1]) * np.exp(-(P[:, 0] / 0.080)**2)                  # the neck: low in front to leave the knot free, else tight enough to cover the collar below
    P, T = trim(P, T, np.maximum(np.hypot(P[:, 0], (P[:, 1] - 0.004) / 0.92) - 0.1070 - 1.3 * np.maximum(P[:, 2] - rim, 0), 1.385 - P[:, 2]))
    k = pieces(T, len(P))
    P, T = keep_faces(P, T, k == np.bincount(k).argmax())
    rest = P.copy()
    n = v.grad(P)
    e, l = hem_of(P), lap_of(P)
    a = np.arctan2(P[:, 0], -(P[:, 1] + 0.02))
    w = Waves(23, 0.10, 3, 10)
    low = sstep(0.24, 0.02, e)
    f = (0.0052 * np.sin(13 * a + 1.3 * np.sin(3 * a)) + 0.0030 * np.sin(24 * a + 2 + np.sin(5 * a))) * (0.15 + 0.85 * low)                      # it hangs in soft folds from the shoulders
    pull = np.exp(-(np.linalg.norm((P - V(0.003, -0.170, 1.362)) * V(1, 0.6, 1), axis=1) / 0.12)**2)                                              # and is drawn together by the pin
    b = np.arctan2(P[:, 2] - 1.362, P[:, 0] - 0.003)
    f = f + 0.0032 * np.sin(11 * b + 1.5 * np.sin(3 * b)) * pull * (P[:, 1] < 0)
    X = P + n * (f + 0.0016 * w(P) + 0.0058 * sstep(-0.0010, 0.0045, l) * (P[:, 1] < 0.02) + 0.0010)[:, None]
    A = link(T, len(X))
    for _ in range(2):
        X = X + 0.5 * (A @ X - X)
    q2 = dict(P=X, T=T, N=smooth_normals(X, T), rest=rest)
    front = lambda c: c[:, 1] < 0.0
    p = lower("shawl", "shawl", q2, 1900, lambda R, F: (np.where(front(R[F].mean(1)), 0, 1), None), lambda k, R, t: None, 0.45 + 0.55 * sstep(0.004, 0.030, e), even=5e-4)
    p.attr["way"] = align(p, p.attr["rest"][:, 2])
    out = [p]
    L, F, R = p.info.pop("thin")
    N0 = smooth_normals(L, F)
    # it moves as the jacket below it moves
    J = [p for p in fetch("jacket") if p.brush == "jacket"]
    JP, JW = np.concatenate([p.P for p in J]), np.concatenate([p.W for p in J])
    d, i = cKDTree(JP).query(L, k=24)
    w = np.exp(-(d / (d[:, :1] + 0.018))**2)
    LW = (JW[i] * w[..., None]).sum(1) / w.sum(1)[:, None]
    A = link(F, len(L))
    for _ in range(6):
        LW = 0.5 * LW + 0.5 * (A @ LW)
    need = clearance(L, F, LW)
    at = cKDTree(L).query(p.P)[1]
    p.P = p.P + N0[at] * need[at][:, None]
    d, i = cKDTree(L).query(X, k=3)
    w = 1 / (d + 1e-4)
    X = X + q2["N"] * ((need[i] * w).sum(1) / w.sum(1))[:, None]
    L = L + N0 * need[:, None]
    p.N, N0 = None, smooth_normals(L, F)
    p.N = N0[at]
    q2 = dict(P=X, T=T, N=smooth_normals(X, T), rest=rest)
    p.high = dict(q2)
    ring = max((l for l in loops(F) if L[l][:, 2].min() < 1.30), key=len)
    E, n0 = L[ring], N0[ring]
    e_ = np.cross(unit(np.roll(E, -1, 0) - np.roll(E, 1, 0)), n0)
    for _ in range(3):
        e_ = unit(e_ + np.roll(e_, 1, 0) + np.roll(e_, -1, 0))
    G_ = np.stack([np.concatenate([r, r[:1]]) for r in (E, E + e_ * 0.0022 - n0 * 0.0026, E - n0 * 0.0055 - e_ * 0.030)], 1)
    ref = np.stack([np.concatenate([r, r[:1]]) for r in (E - e_ * 0.01, E - e_ * 0.01 - n0 * 0.0026, E + n0 * 0.004 - e_ * 0.030)], 1)
    out.append(sheet("shawl_hem", "shawl_hem", G_, ref))
    neck_ = lambda E: E[:, 2].min() > 1.36
    out.append(edging("shawl_roll", "shawl_roll", X, T, q2["N"], neck_, [(0.0100, -0.0170), (-0.0060, -0.0110), (-0.0130, -0.0010), (-0.0100, 0.0085), (0.0010, 0.0130), (0.0150, 0.0125), (0.0270, 0.0090), (0.0330, 0.0045), (0.0325, -0.0010)], 40, 7, V(0, 0, 1.54), V(0, 0.2, 1.46), soft=8))
    # fringe of its own wool along the border
    ring = max((l for l in loops(F) if L[l][:, 2].min() < 1.30), key=len)
    c = Curve(L[ring], closed=True)
    p.info["ring"] = c.at(np.linspace(0, 1, 1600)[:-1]), np.linspace(0, c.len, 1600)[:-1]
    n = int(round(c.len / 0.0132))
    r = np.random.default_rng(12)
    s0 = (np.arange(n) + 0.5) / n
    B, near = c.at(s0), cKDTree(L).query(c.at(s0))[1]
    tan = c.tan(s0, 0.01)
    for i in range(n):
        nn = unit(N0[near[i]])
        dn = np.cross(tan[i], nn)
        dn = dn if dn[2] < 0 else -dn
        dn = unit(dn * 0.45 + V(0, 0, -0.75) + nn * 0.06)
        j = r.uniform(-1, 1, 4)
        a = B[i] - nn * 0.0020 - dn * 0.004
        H = 0.056 + 0.004 * j[0]
        bow = 0.0030 * math.sin(i * 0.9) + 0.0016 * j[1]
        cu = Curve([a, a + dn * H * 0.45 + nn * 0.0012 + tan[i] * bow * 0.5, a + dn * H + tan[i] * bow + nn * 0.0015 * j[2]])
        t = tube(f"tassel{i}", "shawl_fringe", cu, np.array([0, 0.62, 1.0]), np.array([0.0052, 0.0064, 0.0046]), 3, nn)
        k = 2 * 4 + np.array([0, 1, 2])                   # closed below with one triangle
        k = k if dot(face_normals(t.P, k[None]), dn[None])[0] > 0 else k[::-1]
        t.T = np.concatenate([t.T, k[None]])
        t.density = 0.7
        t.attr["rest"] = t.P.copy()
        if i:
            t.share = "tassel0"
        t.info["root"] = near[i]
        out.append(t)
    # a round brass pin
    at = X[np.argmin(np.linalg.norm((P - V(0.003, -0.17, 1.362)) * V(1, 0.2, 1) + (P[:, 1:2] > 0) * 1.0, axis=1) + 3 * np.abs(l) * 0)]
    z = unit(q2["N"][np.argmin(np.linalg.norm(X - at, axis=1))])
    x = unit(np.cross(V(0, 0, 1), z))
    y = np.cross(z, x)
    a = np.linspace(0, TAU, 15)
    prof = np.array([(0.0165, -0.004), (0.0172, 0.0030), (0.0150, 0.0050), (0.0110, 0.0042), (0.0, 0.0085)])
    G = at + np.cos(a)[:, None, None] * x * prof[None, :, 0:1] + np.sin(a)[:, None, None] * y * prof[None, :, 0:1] + z * prof[None, :, 1:2]
    out.append(sheet("shawl_pin", "brass", G, at - z * 0.02))
    tr = cKDTree(L)
    for p in out:
        i = tr.query(p.P, k=4)
        k = 1 / (i[0] + 1e-5)
        p.W = (LW[i[1]] * k[..., None]).sum(1) / k.sum(1)[:, None]
        if "root" in p.info:
            p.W = np.repeat(LW[p.info["root"]][None], len(p.P), 0)
        if p.name == "shawl_pin":
            p.W = np.repeat(p.W.mean(0)[None], len(p.P), 0)
        p.node, p.group = "Extra_Oda", "shawl"
        p.attr.setdefault("rest", p.P.copy())
        if p.high is not None:
            p.high.setdefault("rest", p.high["P"].copy())
    return out


# ---------------------------------------------------------------- painters

rgb, lay, ramp, tone, valley = PT.rgb, PT.lay, PT.ramp, PT.tone, PT.valley


def along(L, X, both=False):
    """Distance to a line on the face and the place 0..1 along it."""
    c = Curve(L)
    t = np.linspace(0, 1, 700)
    Y = X * V(1, 1, 1) if not both else np.stack([np.abs(X[:, 0]), X[:, 1], X[:, 2]], 1)
    d, i = cKDTree(c.at(t)[:, [0, 2]]).query(Y[:, [0, 2]])                                               # seen from the front
    return d, t[i], Y[:, 2] - c.at(t)[i][:, 2]


def wrinkle(X, pts, w):
    """A fine line across the face, seen from the front; thin at both ends."""
    t = np.linspace(0, 1, 200)
    c = Curve([V(a, 0, b) for a, b in pts]).at(t)
    d, i = cKDTree(c[:, [0, 2]]).query(np.stack([np.abs(X[:, 0]), X[:, 2]], 1))
    return valley(d, w * (0.35 + 0.65 * np.sin(pi * t[i]))) * (X[:, 1] < -0.03)


def front_(y):
    return sstep(-0.050, -0.075, y)


def p_skin_oda(q):
    X = q.R
    x, y, z = np.abs(X[:, 0]), X[:, 1], X[:, 2]
    n1, n2, n3 = q.noise(20, 3, 81), q.noise(75, 3, 82), q.noise(260, 2, 83)
    c = ramp(0.55 + 0.14 * n1 + 0.06 * n2, ["cc8f70", "dfa788", "ebbfa2"])
    red = 0.95 * np.exp(-(((x - 0.053) / 0.028)**2 + ((z - 1.601) / 0.021)**2)) * (y < -0.02)
    red = np.maximum(red, 1.0 * np.exp(-((x / 0.024)**2 + ((z - 1.594) / 0.022)**2 + ((y + 0.150) / 0.030)**2)))
    red = np.maximum(red, 0.45 * np.exp(-((x / 0.022)**2 + ((z - 1.514) / 0.014)**2)) * (y < -0.08))
    c = lay(c, rgb("c14b3d"), 0.66 * red * (0.82 + 0.25 * n2))
    vein = sstep(0.055, 0.015, np.abs(q.noise(120, 2, 84))) * red
    c = lay(c, rgb("a83a34"), 0.22 * vein)                                                               # wind of thirty-one winters
    L = q.p.info["lines"]
    d, t, up = along(L["laugh"], X, True)
    c = lay(c, rgb("9a5540"), 0.55 * front_(y) * valley(d, 0.0045) + 0.62 * front_(y) * valley(d, 0.0012) * sstep(0, 0.12, t) * sstep(1, 0.80, t))
    d, t, up = along(L["smile"], X)
    mid = np.clip(1 - np.abs(2 * t - 1)**2.5, 0, 1)
    front = y < -0.06
    c = lay(c, rgb("b65a52"), 0.70 * front * mid * np.where(up > 0, sstep(0.0068, 0.0035, d), sstep(0.0090, 0.0048, d)))
    c = lay(c, rgb("5b2420"), 0.92 * front * sstep(0.0018, 0.0007, d))
    c = lay(c, rgb("8e4a3b"), 0.40 * front * valley(d, 0.0055) * (np.abs(2 * t - 1) > 0.90))
    h = 0.00012 * n2 + 0.00006 * n3
    d, t, up = along(L["crescent"], X, True)
    eye = y < -0.07
    w = 0.0010 + 0.0017 * np.sin(pi * np.clip(t, 0.02, 0.98))**0.6
    c = lay(c, rgb("a8634c"), 0.42 * eye * np.exp(-((up - 0.0045) / 0.0045)**2) * (d < 0.02) * sstep(0.016, 0.008, d))      # the lid
    c = lay(c, rgb("f0c6a8"), 0.35 * eye * np.exp(-((up + 0.0058) / 0.0030)**2) * sstep(0.014, 0.008, d))
    c = lay(c, rgb("2a1712"), 0.96 * eye * sstep(w * 1.25, w * 0.80, d))
    for a, b in (((0.0500, 1.6335), (0.0562, 1.6360)), ((0.0460, 1.6370), (0.0512, 1.6410)), ((0.0530, 1.6310), (0.0590, 1.6315))):      # lashes
        A, B = np.array(a), np.array(b)
        pt = np.stack([x, z], 1) - A
        u = np.clip((pt @ (B - A)) / ((B - A) @ (B - A)), 0, 1)
        dd = np.linalg.norm(pt - u[:, None] * (B - A), axis=1)
        c = lay(c, rgb("33201a"), 0.85 * eye * sstep(0.0011, 0.0005, dd + 0.0006 * u))
    fine = 0
    for pts in ([(0.0600, 1.6350), (0.0660, 1.6400), (0.0720, 1.6480)], [(0.0615, 1.6310), (0.0690, 1.6325), (0.0770, 1.6365)], [(0.0600, 1.6265), (0.0675, 1.6240), (0.0745, 1.6245)],          # crow's feet
                [(0.0240, 1.6255), (0.0360, 1.6205), (0.0500, 1.6225)], [(0.0000, 1.6900), (0.0250, 1.6915), (0.0520, 1.6880)], [(0.0000, 1.6980), (0.0230, 1.6995), (0.0460, 1.6960)],
                [(0.0030, 1.6620), (0.0045, 1.6680), (0.0030, 1.6740)], [(0.0620, 1.5760), (0.0665, 1.5640), (0.0650, 1.5500)]):
        fine = np.maximum(fine, wrinkle(X, pts, 0.0011))
    c = lay(c, rgb("94523e"), 0.50 * fine)
    h = h - 0.00045 * fine
    e = cells((np.stack([X[:, 0], z], 1) / 0.0125).astype(np.float64), 1.0, 15)
    c = lay(c, rgb("a9714f"), 0.35 * sstep(0.17, 0.11, e[:, 0]) * (e[:, 4] > 0.70) * (y < -0.02) * (x > 0.058))
    c = base_wear_(q, c)
    return c, h, 0.56 + 0.06 * n1 - 0.10 * red, 0


def base_wear_(q, c):
    return PT.base_wear(q, c, rgb("f0c8aa"), rgb("99583f"), 0.60)


def blossoms(q):
    """1 on the small pattern printed on the headscarf."""
    C, a, b = q.p.info["motifs"]
    d, i = cKDTree(C).query(q.HX, k=3)
    o = q.HX - C[i[:, 0]]
    u, v = dot(o, a[i[:, 0]]), dot(o, b[i[:, 0]])
    r, f = np.hypot(u, v), np.arctan2(v, u)
    petal = 0.0050 * (0.36 + 0.64 * np.abs(np.cos(2 * f))**0.75)
    m = sstep(0.0004, -0.0004, r - petal) * sstep(0.0010, 0.0016, r)
    dots = sstep(0.0021, 0.0013, (d[:, 2] - d[:, 0]) * 0.75)                                                                # a dot where three of them meet
    return np.maximum(m, 0.9 * dots)


def cloth_print(q, pat, low=0.55):
    u, v = q.uv.T
    n = q.noise(14, 3, 301)
    wv = np.sin(u * TAU / 0.0026) * np.sin(v * TAU / 0.0026)
    t = (0.945 + 0.04 * n) * (1 - (1 - low) * pat) * (0.985 + 0.015 * wv)
    t = t * (1 - 0.34 * np.clip(-q.cv / 55, 0, 1)) + 0.05 * np.clip(q.cv / 55, 0, 1)
    return tone(t), 0.00010 * wv + 0.00012 * q.noise(300, 2, 302), np.full(q.n, 0.82), 0


def p_kerchief(q):
    return cloth_print(q, blossoms(q))


def p_kerchief_edge(q):
    l, b, _ = q.R.T
    v = b * 0.068
    n = round(q.p.info["length"] / 0.0125)
    f = (l / q.p.info["length"] * n) % 1.0 - 0.5
    pat = np.maximum(sstep(0.0011, 0.0006, np.abs(v - 0.0290)), sstep(0.0011, 0.0006, np.abs(v - 0.0530)))
    pat = np.maximum(pat, sstep(0.0008, 0.0, np.abs(v - 0.0410) + np.abs(f) * 0.0125 * 1.15 - 0.0052) * sstep(0.0, 0.0008, np.abs(v - 0.0410) + np.abs(f) * 0.0125 * 1.15 - 0.0018))
    return cloth_print(q, pat, 0.52)


def p_tie(q):
    z = q.R[:, 2]
    s = np.sin(z * TAU / 0.0042)
    return tone(0.80 + 0.16 * s), 0.0006 * s, np.full(q.n, 0.9), 0


GREY = ["66635f", "97948e", "bebab3", "dedad3"]


def p_hair_oda(q):
    c, h, r, m = PT.tuft_paint(q, GREY, 9, 15, 0.0008, 0.50, 0.75)
    return c, h, r - 0.16, 0


def p_brow_oda(q):
    c, h, r, m = PT.tuft_paint(q, ["85817c", "aeaaa3", "cdc9c1", "e4e0d9"], 3.2, 15, 0.0005, 0.42, 0.80)
    return c, h, r - 0.12, 0


def p_plait_oda(q):
    o = nearest_tuft(np.ascontiguousarray(q.HX, np.float64), *q.p.info["tufts"])
    i, t, x, gap = o[:, 0].astype(int), o[:, 1], o[:, 2], o[:, 4]
    s = np.stack([x * 5.0 + i * 7.3, t * 9.0 + i * 3.1, 0 * t], 1)
    n1, n2 = noise(s, 1.0, 2, 41), noise(s * V(2.6, 1.0, 1.0), 1.0, 1, 43)
    c = ramp(0.58 + 0.26 * n1 + 0.16 * n2 - 0.30 * x * x, GREY)
    c = lay(c, rgb("4a4744"), 0.70 * sstep(0.0038, 0.0, gap))
    return c, 0.0010 * (n1 + 0.6 * n2) - 0.0008 * sstep(0.003, 0.0, gap), np.full(q.n, 0.68), 0


def wool_oda(q, u, v, shift=0.0):
    """Hand-spun grey-brown wool, woven in twill."""
    n1, n2, n3 = q.noise(9, 3, 311), q.noise(48, 3, 312), q.noise((520, 520, 90), 2, 313)
    tw = np.sin((u + v) * TAU / 0.0052)
    c = ramp(0.50 + shift + 0.18 * n1 + 0.10 * n2 + 0.07 * tw, ["4d4339", "665a4c", "807262"])
    c = lay(c, rgb("a89a84"), 0.40 * sstep(0.35, 0.8, n3))
    c = lay(c, rgb("39312a"), 0.30 * sstep(0.35, 0.8, -n3))
    return c, 0.00030 * tw + 0.00020 * n3


def p_shawl(q):
    X = q.R
    P, S = q.p.info["ring"]
    e, i = cKDTree(P).query(q.HX)
    l = S[i]
    front = X[:, 1] < 0.02
    lap = lap_of(X)
    top = front & (lap > 0)
    c, h = wool_oda(q, *q.uv.T)
    d = np.where(top, np.minimum(e, lap + 0.004), np.where(front & (X[:, 2] > 0), e, e))
    cream, beet = ramp(0.5 + 0.4 * q.noise(60, 2, 315), ["c9bb9d", "ddd0b4"]), ramp(0.5 + 0.4 * q.noise(60, 2, 316), ["7a2c4a", "963a5f"])
    st = lambda a, b: sstep(a - 0.0005, a + 0.0005, d) * sstep(b + 0.0005, b - 0.0005, d)
    c = lay(c, cream, 0.92 * np.maximum(st(0.0150, 0.0200), st(0.0430, 0.0480)))
    c = lay(c, beet, 0.90 * st(0.0235, 0.0395))
    u = np.where(e <= d + 1e-6, l, X[:, 2]) / 0.0160
    f = np.abs(u - np.floor(u) - 0.5) * 0.0160
    c = lay(c, cream, 0.88 * sstep(0.0006, -0.0002, np.abs(d - 0.0315) + f - 0.0048) * (d > 0.0235))                       # small lozenges in the beet stripe
    c = lay(c, cream, 0.80 * st(0.0720, 0.0745))
    edge = np.where(front, lap, 1)
    c = lay(c, rgb("2c251f"), 0.75 * valley(edge + 0.0018, 0.0022) * (edge < 0.0008))
    c = lay(c, rgb("a89a84"), 0.35 * valley(edge - 0.0016, 0.0012))
    h = h + 0.0022 * np.where(front, sstep(-0.0004, 0.0014, lap), sstep(0.0, 0.18, X[:, 0]))
    c = PT.base_wear(q, c, rgb("a3957f"), rgb("2f2821"), 0.75)
    return c, h, np.full(q.n, 0.95), 0


def p_shawl_plain(q):
    c, h = wool_oda(q, *q.uv.T, -0.12)
    return c, h, np.full(q.n, 0.95), 0


def p_shawl_roll(q):
    l, b, _ = q.R.T
    c, h = wool_oda(q, l, b * 0.075, 0.06)
    cream = ramp(0.5 + 0.4 * noise(q.R * V(60, 4, 0), 1.0, 2, 317), ["c9bb9d", "ddd0b4"])
    c = lay(c, cream, 0.90 * np.maximum(sstep(0.036, 0.030, np.abs(b - 0.70)) * 1.0, 0))
    c = PT.base_wear(q, c, rgb("a3957f"), rgb("2f2821"), 0.6)
    return c, h, np.full(q.n, 0.95), 0


def p_shawl_fringe(q):
    a, r = q.at["al"], q.at["ar"]
    s = np.sin((a / 0.016 + r / TAU * 2) * TAU)
    n = noise(np.stack([np.cos(r) * 2, np.sin(r) * 2, a * 60], 1), 1.0, 2, 319)
    c = ramp(0.52 + 0.22 * s + 0.18 * n, ["86775f", "a3937a", "c2b297"])
    return c, 0.0007 * s, np.full(q.n, 0.95), 0


PAINT = dict(skin_oda=p_skin_oda, kerchief=p_kerchief, kerchief_edge=p_kerchief_edge, kerchief_knot=p_kerchief, tie_oda=p_tie, hair_oda=p_hair_oda, brow_oda=p_brow_oda, plait_oda=p_plait_oda,
             shawl=p_shawl, shawl_hem=p_shawl_plain, shawl_roll=p_shawl_roll, shawl_fringe=p_shawl_fringe)
PT.AO_CARE.update(skin_oda=(0.45, 5), kerchief=(0.25, 3), kerchief_edge=(0.35, 3), kerchief_knot=(0.30, 3), shawl=(0.30, 4), shawl_roll=(0.40, 4), hair_oda=(0.60, 2), brow_oda=(0.60, 2), plait_oda=(0.35, 2))
MINE = dict(Head_Oda=head_oda, Extra_Oda=shawl)
CLAY.update(tie_oda="d42a78", skin_oda="d9a07f", kerchief="d42a78", kerchief_edge="e65a98", kerchief_knot="d42a78", hair_oda="b9b6b0", brow_oda="c4c1bb", plait_oda="a8a59f", fringe="d42a78", shawl="8d7c66", shawl_hem="8d7c66", shawl_roll="a08e76", shawl_fringe="d8ccb4")

if __name__ == "__main__":
    for n in [a for a in sys.argv[1:] if a in MINE] or list(MINE):
        t = time.time()
        r = MINE[n]()
        keep(n, r)
        print(f"{n:10s} {len(r):3d} parts {sum(len(p.T) for p in r):6d} triangles  {time.time() - t:5.1f} s", flush=True)
        print("    " + ", ".join(f"{p.name} {len(p.T)}" for p in r if not p.share))
