"""Pim: eleven years old, cheeky. A cap much too tall, goggles much too big, and a grin with a gap in it.

    python athlete_pim.py
"""
import athlete_paint as PT
from athlete_heads import *
from athlete_oda import line, strand

rgb, lay, ramp, tone, valley = PT.rgb, PT.lay, PT.ramp, PT.tone, PT.valley

# ---------------------------------------------------------------- his face

# the open mouth, seen from the front: lower edge of the upper lip and upper edge of the lower lip. He grins higher on his left
_x = [-0.0365, -0.0290, -0.0150, 0.0, 0.0160, 0.0310, 0.0405]
UP = lambda x: pchip(_x, [1.5630, 1.5622, 1.5602, 1.5592, 1.5612, 1.5652, 1.5678])(np.clip(x, _x[0], _x[-1]))
LO = lambda x: pchip(_x, [1.5615, 1.5528, 1.5452, 1.5428, 1.5455, 1.5560, 1.5664])(np.clip(x, _x[0], _x[-1]))
CREASE = Curve([V(0.0170, -0.1270, 1.5990), V(0.0330, -0.1170, 1.5900), V(0.0460, -0.1030, 1.5760), V(0.0510, -0.0960, 1.5620)])


def pim_vol(nose=True, h=0.0026):
    v = Vol((-0.130, -0.190, 1.40), (0.130, 0.160, 1.80), h)
    v.add(lambda P: sd_ell(P, V(0, 0.014, 1.662), V(0.0965, 0.1180, 0.1150)))
    v.add(lambda P: sd_ell(P, V(0, -0.029, 1.600), V(0.0860, 0.0860, 0.0800)), 0.05)                    # round face
    v.add(lambda P: sd_ell(P, V(0, -0.046, 1.541), V(0.0570, 0.0590, 0.0370)), 0.05)                    # small jaw
    v.add(lambda P: sd_ell(P, V(0, -0.0935, 1.5200), V(0.0195, 0.0160, 0.0140)), 0.026)                 # small chin
    v.add(lambda P: sd_cone(P, V(0, 0.010, 1.40), V(0, 0.016, 1.56), 0.053, 0.051), 0.03)
    if not nose:
        return v.blur(2).true()
    S = sx
    v.add(lambda P: sd_ell(P, V(0, -0.0800, 1.5560), V(0.0400, 0.0330, 0.0250)), 0.028)                 # round the mouth
    v.add(lambda P: sd_ell(S(P), V(0.0500, -0.0880, 1.5920), V(0.0310, 0.0300, 0.0250)), 0.022)         # cheeks pushed up by the grin
    v.add(lambda P: sd_cone(P, V(0, -0.1060, 1.6500), V(0, -0.1275, 1.6170), 0.0085, 0.0100), 0.018)    # a short nose that turns up
    v.add(lambda P: sd_ball(P, V(0, -0.1370, 1.6090), 0.0132), 0.012)
    v.add(lambda P: sd_ell(S(P), V(0.0110, -0.1270, 1.6035), V(0.0085, 0.0105, 0.0075)), 0.007)
    v.cut(lambda P: sd_ell(S(P), V(0.0058, -0.1405, 1.5985), V(0.0032, 0.0050, 0.0026)), 0.0025)
    a = 0.72                                                                                            # ears that stand off
    R = np.stack([V(math.sin(a), math.cos(a), 0), V(0, -0.12, 1.0) / math.hypot(0.12, 1.0), unit(V(math.cos(a), -math.sin(a), -0.05))])
    v.add(lambda P: sd_ell(S(P), V(0.1035, 0.0190, 1.6170), V(0.0185, 0.0280, 0.0088), R), 0.007)
    v.add(lambda P: sd_torus(S(P), V(0.1075, 0.0205, 1.6185), R, 0.0180, 0.0270, 0.0048), 0.005)
    v.cut(lambda P: sd_ell(S(P), V(0.1100, 0.0135, 1.6140), V(0.0100, 0.0160, 0.0062), R), 0.007)
    xs = np.linspace(_x[0], _x[-1], 13)
    put = lambda z, k: v.snap(np.stack([xs, np.full(13, -0.118), z], 1), 8) + V(0, k, 0)
    mid = put((UP(xs) + LO(xs)) / 2, 0)
    ys = lambda x: pchip(xs, mid[:, 1])(np.clip(x, xs[0], xs[-1]))
    a, b = Curve(put(UP(xs) + 0.0030, 0.0012)), Curve(put(LO(xs) - 0.0036, 0.0010))
    fat = lambda t: math.sin(pi * min(1, max(0, 0.04 + 0.92 * t)))**0.6
    v.add(lambda P: line(P, a, lambda t: 0.0014 + 0.0026 * fat(t)), 0.0045)
    v.add(lambda P: line(P, b, lambda t: 0.0014 + 0.0036 * fat(t)), 0.0050)
    cr = Curve(v.snap(CREASE.at(np.linspace(0, 1, 9)), 6) + 0.0008 * v.grad(v.snap(CREASE.at(np.linspace(0, 1, 9)), 6)))
    v.cut(lambda P: line(S(P), cr, lambda t: 0.0002 + 0.0013 * math.sin(pi * min(1, 0.12 + 0.88 * t))), 0.009)
    whole = v.copy()

    def gap(P):
        o = np.maximum(np.maximum(P[0] - _x[-1], _x[0] - P[0]), 0)
        return np.maximum(np.maximum(P[2] - UP(P[0]), LO(P[0]) - P[2]), P[1] - (ys(P[0]) + 0.0190)) + o
    v.cut(gap, 0.0022, lo=(-0.055, -0.150, 1.530), hi=(0.055, -0.060, 1.585))
    v.info = dict(ys=ys, whole=whole, crease=cr)
    return v.blur(1)


def skin(v):
    p = carve("pim_skin", "skin_pim", v, 2600, dirs=[(0, -1, 0.10), (1, 0.05, 0), (-1, 0.05, 0), (0, 1, 0), (0, 0, 1), (0, -0.1, -1)], even=0.8e-4, cutaway=lambda c: c[:, 2] > 1.470,
              also=ears_apart(pim_vol(False), lambda c, l: np.where(v.info["whole"].sample(c) < -0.0028, 6 + (c[:, 2] > (UP(c[:, 0]) + LO(c[:, 0])) / 2), l)))
    p.density = 1.6
    p.info["hide"], p.info["reach"] = True, 0.0045
    q = p.high
    q["in"] = v.info["whole"].sample(q["P"])
    p.attr["inside"] = v.info["whole"].sample(p.P)
    p.info["whole"] = v.info["whole"]
    p.info["crease"] = v.info["crease"].at(np.linspace(0, 1, 60))
    return p


def teeth(v):
    """Two big front teeth, and beside them one that is still on its way."""
    ys = v.info["ys"]
    w = Vol((-0.044, -0.130, 1.538), (0.046, -0.070, 1.582), 0.0011)
    for x, b, h in ((0.0052, 0.0102, 0.0100), (-0.0052, 0.0102, 0.0100), (-0.0140, 0.0074, 0.0082), (-0.0209, 0.0066, 0.0078), (-0.0270, 0.0058, 0.0066), (0.0226, 0.0068, 0.0080), (0.0291, 0.0062, 0.0070), (0.0348, 0.0054, 0.0052)):
        s = float((ys(np.array(x + 0.002)) - ys(np.array(x - 0.002))) / 0.004)
        t = unit(V(1, s, 0))
        z1 = float(UP(np.array(x))) + 0.0034
        z0 = float(UP(np.array(x))) - h
        c = V(x, float(ys(np.array(x))) + 0.0072, (z0 + z1) / 2)
        w.add(lambda P: sd_box(P, c, V(b / 2 - 0.0002, 0.0028, (z1 - z0) / 2), 0.0022, np.stack([t, V(-t[1], t[0], 0), Z3])), 0.0006)
    w.blur(1)
    p = carve("pim_teeth", "teeth", w, 330, dirs=[(0, -1, 0), (0, 1, 0), (0, 0, -1), (1, 0, 0), (-1, 0, 0)], even=0.6e-4, cutaway=lambda c: (c[:, 1] < ys(c[:, 0]) + 0.0092) & (c[:, 2] < UP(c[:, 0]) + 0.0020))
    p.density = 1.7
    return p


# ---------------------------------------------------------------- the cap

AX = Curve([V(0, 0.022, 1.690), V(0, 0.027, 1.770), V(0.001, 0.036, 1.850), V(0.014, 0.050, 1.924), V(0.046, 0.066, 1.970), V(0.086, 0.081, 1.966), V(0.113, 0.092, 1.922), V(0.119, 0.098, 1.868)])      # it falls to his left, close to the head: raised arms need the room
_ar = pchip([0, 0.16, 0.30, 0.42, 0.55, 0.68, 0.80, 0.91, 1.0], [0.098, 0.0905, 0.0740, 0.0600, 0.0460, 0.0350, 0.0265, 0.0195, 0.0140])
EDGE = lambda ph: 1.6850 + 0.0300 * np.cos(ph)


def _axis(n=240):
    t = np.linspace(0, 1, n)
    P, T = AX.at(t), AX.tan(t)
    e = np.zeros((n, 3))
    a = V(0, -1, 0)
    for i in range(n):
        a = unit(a - T[i] * (a @ T[i]))
        e[i] = a
    return t, P, T, e, cKDTree(P)


_AXIS = _axis()


def on_cap(X):
    """Way round the cap (0 = front, + = his left) and way up along its bent axis in metres, 0 at the lower edge of the skull part."""
    t, P, T, e, tree = _AXIS
    i = tree.query(X)[1]
    d = X - P[i]
    ph = np.arctan2(dot(d, np.cross(T[i], e[i])), dot(d, e[i]))
    return -ph, t[i] * AX.len + dot(d, T[i]), i


def cap(face_):
    v = Vol((-0.150, -0.160, 1.625), (0.225, 0.200, 2.020), 0.0036)
    v.add(lambda P: sd_ell(P, V(0, 0.022, 1.690), V(0.1120, 0.1365, 0.1180)))
    v.add(lambda P: line(P, AX, lambda t: float(_ar(t)), 34), 0.030)
    v.blur(2).true()
    P, Q = v.quads()
    P = even_out(P, Q, v, 8)
    T = split_short(P, Q)
    ph0 = lambda X: np.arctan2(X[:, 0], -(X[:, 1] - 0.022))
    P, T = trim(P, T, P[:, 2] - EDGE(ph0(P)))
    k = pieces(T, len(P))
    P, T = keep_faces(P, T, k == np.bincount(k).argmax())
    rest = P.copy()
    ph, s, i = on_cap(P)
    n = v.grad(P)
    h = P[:, 2] - EDGE(ph0(P))
    t = _AXIS[0][i]
    c = np.gradient(_AXIS[2], axis=0) / np.gradient(_AXIS[0] * AX.len)[:, None]                         # which way the cap bends, and how much
    c = np.stack([np.convolve(np.pad(c[:, k], 12, mode="edge"), np.ones(25) / 25, "valid") for k in range(3)], 1)
    inner = dot(n, c[i]) / 14
    f = 0.0062 * np.sin(s * TAU / 0.031 + 0.9 * np.sin(2 * ph + 0.6)) * np.clip(inner, 0, 1)            # it folds where it kinks
    f = f + 0.0034 * np.sin(s * TAU / 0.052 + 1.7 * np.sin(ph + 0.9) + 0.6 * np.sin(3 * ph)) * bump(s, 0.150, 0.110)      # and sinks into itself above the head
    f = f + 0.0024 * Waves(41, 0.085, 3, 10)(P) * sstep(0.01, 0.05, h) - 0.0050 * sstep(0.028, 0.006, h)
    X = P + n * f[:, None]
    A = link(T, len(X))
    for _ in range(3):
        X = X + 0.5 * (A @ X - X)
    q = dict(P=X, T=T, N=smooth_normals(X, T), rest=rest)

    def label(R, F):
        a = on_cap(R[F].mean(1))[0]
        return (np.abs(a) < pi / 2).astype(int), None
    p = lower("pim_cap", "cap_pim", q, 1750, label, lambda k, X, t: None, even=1.5e-4)
    p.mat = "dye"
    p.density = 0.86
    sec = [(0.0005, -0.0135), (0.0075, -0.0165), (0.0135, -0.0110), (0.0150, -0.0010), (0.0130, 0.0085), (0.0065, 0.0130), (-0.0010, 0.0110), (-0.0030, 0.0000)]
    C, R = V(0, 0.022, 1.690), V(0.1085, 0.1330, 0.1180)
    zs = lambda H: STRAP(H)
    press = lambda H, z: 0.0050 * bump(z - zs(H), 0, 0.020) * sstep(0.8, 1.2, np.minimum(H, TAU - H))
    b = ring_band("pim_edge", "edge_pim", sec, EDGE, 46, (368, 10, 56), C=C, R=R, wave=lambda H: 0.0030 * np.sin(2 * H + 0.4) + 0.0016 * np.sin(5 * H + 1), press=press)
    b.mat = "dye"
    b.density = 0.86
    return [p, b]


def tassel():
    e, d = AX.at(1.0), unit(AX.tan(1.0) * V(0.45, 0.3, 1))
    a = unit(np.cross(d, V(0, 1, 0)))
    b = np.cross(d, a)
    v = Vol(tuple(e - 0.035), tuple(e + 0.035), 0.0021)
    v.add(lambda P: sd_ell(P, e + d * 0.006, V(0.0170, 0.0170, 0.0150)))
    v.add(lambda P: sd_cone(P, e - d * 0.020, e + d * 0.020, 0.0125, 0.0120), 0.006)
    k = carve("pim_ball", "tie_pim", v, 150, dirs=[(0, -1, 0), (0, 1, 0), (1, 0, 0), (-1, 0, 0)], even=2e-4)
    tf = Tufts(11)
    r = np.random.default_rng(5)
    o = e + d * 0.014
    for i in range(15):
        g, q = i / 15 * TAU * 1.0 + 0.2 * r.uniform(-1, 1), (1.0 if i % 3 else 0.55)
        u = (a * math.cos(g) + b * math.sin(g))
        L = 0.104 + 0.008 * r.uniform(-1, 1)
        strand(tf, [o - d * 0.004 + u * 0.004, o + u * 0.0140 * q + d * 0.012, o + u * 0.0225 * q + d * L * 0.50, o + u * (0.0260 + 0.003 * r.uniform(-1, 1)) * q + d * L], 0.0170, 0.0130, u)
        tf.rw[-1][-3:], tf.rn[-1][-3:] = (0.0078, 0.0072, 0.0064), (0.0062, 0.0058, 0.0052)               # cut off, not pointed
    t = fur("pim_tassel", "tassel_pim", tf, 460, h=0.0022, k=0.0016, dirs=[(0, -1, 0), (0, 1, 0), (1, 0, 0), (-1, 0, 0)])
    for p in (k, t):
        p.mat = "dye"
        p.density = 0.86
    return [k, t]


# ---------------------------------------------------------------- goggles, hair

TILT = rot(V(0, 1, 0), math.radians(5.5))
STRAP = lambda H: 1.6450 + 0.0230 * sstep(0.85, 1.6, np.minimum(H, TAU - H)) + 0.012 * sstep(1.6, 2.8, np.minimum(H, TAU - H)) - 0.0100 * np.sin(H) * sstep(1.9, 0.9, np.minimum(H, TAU - H))      # as crooked as the goggles


def askew(p, o=V(0, -0.12, 1.644)):
    """They never sit straight on him."""
    p.P = (p.P - o) @ TILT.T + o
    if p.N is not None:
        p.N = p.N @ TILT.T
    if p.high is not None:
        p.high["P"], p.high["N"] = (p.high["P"] - o) @ TILT.T + o, p.high["N"] @ TILT.T
    return p


def goggles_pim(over):
    c, n = V(0.0500, -0.1330, 1.6440), V(0.30, -0.95, -0.03)
    g = [askew(p) for p in goggles("Pim", c, n, 0.0440, 0.0052, 0.0080, 0.036, True, wing=V(0.0985, -0.0600, 1.6450), dome=0.0100, bridge=0.0085, fine=1.45)]
    st = strap("strapPim", "strap", STRAP, math.radians(48), 0.0230, over)
    cc, rr = st.info["r"]                                 # much too long for him, so it is tied in a knot
    at = lambda a, dz, l: V(0, 0.018, 0) + (np.interp(a, cc, rr) + l) * V(math.sin(a), -math.cos(a), 0) + V(0, 0, 1) * (float(STRAP(np.array(a))) + dz)
    a0 = pi + 0.42
    K0 = at(a0, 0, 0.0060)
    out = V(math.sin(a0), -math.cos(a0), 0)
    sd = V(math.cos(a0), math.sin(a0), 0)
    v = Vol(tuple(K0 - V(0.075, 0.060, 0.090)), tuple(K0 + V(0.075, 0.060, 0.050)), 0.0024)
    v.add(lambda P: sd_ell(P, K0, V(0.0150, 0.0165, 0.0105), np.stack([sd, Z3, out])))
    v.add(lambda P: sd_flat(P, K0 + sd * 0.012 + Z3 * 0.004, K0 - sd * 0.013 - Z3 * 0.005, 0.0105, 0.0110, out + sd * 0.1, 0.72), 0.003)
    for pts in ([K0, K0 + sd * 0.018 + out * 0.008 + Z3 * 0.006, K0 + sd * 0.034 + out * 0.019 - Z3 * 0.006, K0 + sd * 0.043 + out * 0.020 - Z3 * 0.030],
                [K0, K0 - sd * 0.012 + out * 0.009 - Z3 * 0.016, K0 - sd * 0.016 + out * 0.017 - Z3 * 0.040, K0 - sd * 0.010 + out * 0.012 - Z3 * 0.066]):
        cu = Curve(pts)
        t = np.linspace(0, 1, 9)
        for i in range(8):
            p, q = cu.at(t[i]), cu.at(t[i + 1])
            tn = unit(q - p)
            u = unit(out + Z3 * 0.25)
            v.add(lambda P: sd_flat(P, p, q, 0.0096, 0.0096, u - tn * (u @ tn), 0.24), 0.0016)
    v.blur(1)
    k = carve("strapPim_knot", "cup", v, 380, dirs=[tuple(out), tuple(-out), (0, 0, 1), (0, 0, -1)], even=1.2e-4)
    return g + [st] + st.info.pop("inner") + [k]


def hair(f):
    """Straw that comes out wherever the cap ends."""
    r = np.random.default_rng(8)
    on = lambda x, y, z, l: f.snap(V(x, y, z)[None], 6, l)[0]
    tf = Tufts(11)
    for x, l, b, w in ((-0.062, 0.050, -0.30, 0.026), (-0.040, 0.056, 0.50, 0.027), (-0.017, 0.052, 0.10, 0.026), (0.005, 0.060, 0.70, 0.028), (0.028, 0.052, -0.35, 0.026), (0.050, 0.054, 0.60, 0.027), (0.070, 0.044, 0.80, 0.024)):      # pushed out over the goggles by the cap
        a = on(x, -0.105, 1.7230 - 4.6 * x * x, 0.003)
        o = unit(V(x * 6, -1, 0))
        lock(tf, r, a, o * 0.62 - Z3 * 0.42 + V(1, 0, 0) * b * 0.55, o * 0.4 + Z3, 1.14 * l, w, 0.0125, 0.16, -0.36, 0.10 * b, 0.1 * b, 0.26)
    for sg in (1, -1):
        for a0, z, l, w, k in ((1.66, 1.6630, 0.052, 0.027, 0.30), (1.92, 1.6600, 0.060, 0.029, 0.20), (2.18, 1.6570, 0.056, 0.030, 0.10), (2.45, 1.6550, 0.064, 0.030, 0.05), (2.72, 1.6540, 0.058, 0.030, -0.05), (2.98, 1.6540, 0.064, 0.029, 0.0)):      # wild at the back
            a0 = a0 + 0.10 * r.uniform(-1, 1)
            c = V(sg * math.sin(a0) * 0.0965, 0.014 - math.cos(a0) * 0.118, z)
            a = on(*c, 0.0010)
            o = unit(V(a[0], (a[1] - 0.014) * 0.8, 0))
            sd = V(-o[1], o[0], 0) * -sg
            lock(tf, r, a + Z3 * 0.008, -Z3 + o * 0.16 + sd * k * 0.6, o, l, w, 0.0150, 0.10, 0.40, 0.10 * k * sg, 0.0, 0.20)
        for y, z, l, w in ((-0.038, 1.6430, 0.044, 0.018), (-0.024, 1.6480, 0.040, 0.017)):              # in front of the ear, below the strap
            a = on(sg * 0.094, y, z, 0.0005)
            o = unit(V(a[0], (a[1] - 0.014) * 0.6, 0))
            lock(tf, r, a + Z3 * 0.006, -Z3 + V(0, -0.30, 0), o, l, w, 0.0100, 0.07, 0.10, 0.10, 0.0, 0.14)
    p = fur("pim_hair", "hair_pim", tf, 1150, h=0.0026, k=0.0030, dirs=[(0, -1, 0.3), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, 0, -1)], hide=lambda c: f.sample(c) > -0.0006)
    p.density = 1.1
    return p


# ---------------------------------------------------------------- neck-warmer, slipped down

TOP = lambda X: 1.5350 + 0.026 * sstep(-0.02, 0.080, X[:, 1]) - 0.004 * X[:, 0] / 0.06 + 0.0024 * np.sin(3 * np.arctan2(X[:, 0], -X[:, 1]) + 0.8)


def warmer_low():
    f = pim_vol(False)
    b = Vol((-0.150, -0.180, 1.400), (0.150, 0.180, 1.700), 0.004)
    X = np.stack(np.meshgrid(*[b.lo[k] + b.h * np.arange(b.n[k]) for k in range(3)], indexing="ij"), -1)
    b.D = f.sample(X).astype(np.float32)
    b.add(lambda P: torso(P, WARM, 1.405, 1.690), 0.012)
    z = [1.420, 1.450, 1.480, 1.510, 1.545, 1.600]
    wide = (pchip(z, [0.108, 0.094, 0.0900, 0.0880, 0.0700, 0.066]), pchip(z, [0.104, 0.100, 0.1100, 0.1250, 0.1190, 0.112]), pchip(z, [0.100, 0.092, 0.0890, 0.0860, 0.0700, 0.066]))
    b.add(lambda P: torso(P, wide, 1.405, 1.600), 0.012)
    b.blur(3).true()
    s = b.copy()
    s.D = s.D - 0.004
    P, Q = s.quads()
    P = even_out(P, Q, s, 12)
    T = split_short(P, Q)
    P, T = trim(P, T, TOP(P) - P[:, 2])
    P, T = trim(P, T, P[:, 2] - 1.4260)
    k = pieces(T, len(P))
    P, T = keep_faces(P, T, k == np.bincount(k).argmax())
    R = P.copy()
    d = TOP(P) - P[:, 2]
    pin = (d < 0.004) | (P[:, 2] < 1.432)
    ph = np.arctan2(P[:, 0], -P[:, 1])
    lean = P[:, 2] + 0.013 * np.sin(ph + 0.4) + 0.007 * np.sin(2 * ph + 1.0)
    X = P + s.grad(P) * (0.0062 * np.sin(lean * TAU / 0.031 + 1.3 * np.sin(1.5 * ph)) + 0.0012 * Waves(27, 0.06, 3, 10)(P))[:, None] * sstep(0.0, 0.018, d)[:, None]
    X = drape(X, T, b, pin, (1.30, 0.985), Z3, 0.0035, np.minimum(np.where(d < 0.012, 0.0075, 0.0230), 0.004 + 0.5 * np.maximum(P[:, 2] - 1.445, 0)), 0.3, 0.0, 900, 1 / 200, bend=0.22, squeeze=0.6, leash=0.035)
    A = link(T, len(X))
    for _ in range(3):
        X = X + 0.5 * np.where(pin, 0, 1)[:, None] * (A @ X - X)
    q = dict(P=X, T=T, N=smooth_normals(X, T), rest=R)
    ang = lambda X: np.arctan2(X[:, 0], -(X[:, 1] + 0.005))
    p = lower("warmerPim", "warmer_pim", q, 1650, lambda X, F: (np.zeros(len(F), int), ang(X)[F]), lambda k, X, t: np.stack([(ang(X) + TAU * t) * 0.105, X[:, 2]], 1), even=1.5e-4)
    L, F, _ = p.info["thin"]
    r = lip("warmerPim_top", "warmer_pim_in", L, F, lambda X: X[:, 2].mean() > 1.50, 0.0080, 0.020, close=0.016)
    out = [p] + r
    for q in out:
        z = q.attr["rest"][:, 2] if "rest" in q.attr else q.P[:, 2]
        t = sstep(1.485, 1.545, z)[:, None]
        q.W = weigh(q.P, ["Neck", "Head", "Chest"]) * (1 - t) + one("Head", len(q.P)) * t
        q.attr.setdefault("rest", q.P.copy())
    return out


def head_pim():
    v = pim_vol()
    s, c = skin(v), cap(v)
    g = goggles_pim([s] + c)
    w = warmer_low()
    W = [p.W for p in w]
    out = on_head([s, teeth(v), hair(v)] + c + tassel() + g + w, "Head_Pim", "pim")
    for p, a in zip(w, W):
        p.W = a
    t = sstep(1.500, 1.560, s.P[:, 2] - 0.25 * s.P[:, 1])[:, None]
    s.W = weigh(s.P, ["Neck", "Head", "Chest"]) * (1 - t) + one("Head", len(s.P)) * t
    return out


# ---------------------------------------------------------------- painters

def p_skin_pim(q):
    X = q.R
    x, y, z = np.abs(X[:, 0]), X[:, 1], X[:, 2]
    n1, n2, n3 = q.noise(20, 3, 81), q.noise(75, 3, 82), q.noise(260, 2, 83)
    c = ramp(0.55 + 0.12 * n1 + 0.05 * n2, ["d79f80", "e9b797", "f4cdb0"])
    red = 0.95 * np.exp(-(((x - 0.056) / 0.025)**2 + ((z - 1.588) / 0.019)**2)) * (y < -0.02)
    red = np.maximum(red, 0.95 * np.exp(-((x / 0.017)**2 + ((z - 1.609) / 0.016)**2 + ((y + 0.148) / 0.024)**2)))
    ear = sstep(0.097, 0.106, x) * (np.abs(z - 1.618) < 0.040)
    red = np.maximum(red, 0.85 * ear)
    c = lay(c, rgb("d9584a"), 0.52 * red * (0.86 + 0.22 * n2))
    front = y < -0.05
    # freckles: many on the nose, fewer over the cheeks
    P2 = np.stack([np.arctan2(X[:, 0], -(y + 0.030)) * 0.095, z], 1)
    where_ = np.exp(-((P2[:, 0] / 0.072)**2 + ((z - 1.601 + 0.10 * x) / 0.0160)**2)) * (1 - 0.35 * np.exp(-(x / 0.012)**2))
    for size, seed, much in ((0.0056, 5, 0.46), (0.0078, 9, 0.60), (0.0066, 12, 0.40)):
        fl = cells((P2 / size).astype(np.float64), 1.0, seed)
        c = lay(c, rgb("a2572f"), 0.68 * sstep(0.29, 0.17, fl[:, 0]) * (fl[:, 4] > 1 - 1.5 * much * where_) * front)
    d = cKDTree(q.p.info["crease"][:, [0, 2]]).query(np.stack([x, z], 1))[0]
    c = lay(c, rgb("a9604a"), 0.42 * front * valley(d, 0.0035))
    # lips and the inside of the mouth
    deep = -q.at["inside"] if q.hi is None else 0
    deep = -q.p.info["whole"].sample(q.HX)
    up, lo, xx = UP(X[:, 0]), LO(X[:, 0]), X[:, 0]
    off = np.maximum(np.maximum(z - up, lo - z), 0)
    side = np.clip(1 - np.maximum(np.abs(xx - 0.002) - 0.030, 0) / 0.010, 0, 1)
    lipm = front * (y < -0.085) * side * np.where(z > (up + lo) / 2, sstep(0.0062, 0.0040, off), sstep(0.0082, 0.0056, off))
    c = lay(c, rgb("c9675d"), 0.72 * lipm)
    c = lay(c, rgb("eaa294"), 0.30 * lipm * (z < lo) * np.exp(-((off - 0.0030) / 0.0016)**2))
    c = lay(c, rgb("8c4038"), 0.55 * front * np.exp(-(((xx - 0.0415) / 0.0030)**2 + ((z - 1.5672) / 0.0030)**2)) + 0.55 * front * np.exp(-(((xx + 0.0375) / 0.0030)**2 + ((z - 1.5622) / 0.0030)**2)))
    m = sstep(0.0015, 0.0045, deep) * front
    c = lay(c, lay(np.repeat(rgb("3b1210")[None], q.n, 0), rgb("96413b"), sstep(lo + 0.0062, lo + 0.0030, z) * sstep(0.028, 0.016, np.abs(xx))), m)
    c = lay(c, rgb("5a2a22"), 0.8 * front * np.exp(-(((x - 0.0058) / 0.0030)**2 + ((z - 1.5988) / 0.0024)**2)) * (y < -0.12))
    c = PT.base_wear(q, c, rgb("f8d6bb"), rgb("a9634c"), 0.50 * (1 - m))
    return c, 0.00008 * n2 + 0.00004 * n3, 0.52 + 0.05 * n1 - 0.08 * red - 0.20 * np.maximum(lipm * 0.6, m), 0


def p_teeth(q):
    x, y, z = q.R.T
    n = q.noise(90, 2, 87)
    c = ramp(0.6 + 0.2 * n, ["efe3c9", "f8f0dd"])
    c = lay(c, rgb("c9a58c"), 0.45 * sstep(UP(x) - 0.0022, UP(x) + 0.0006, z))
    return c, 0, np.full(q.n, 0.28), 0


STRAW = ["8a6230", "b98a48", "d9b06a", "ecd092"]


def p_hair_pim(q):
    c, h, r, m = PT.tuft_paint(q, STRAW, 8, 21, 0.0008, 0.55, 0.70)
    return c, h, r - 0.18, 0


def p_tassel(q):
    c, h, r, m = PT.tuft_paint(q, ["8a8a8a", "c4c4c4", "e6e6e6", "f6f6f6"], 7, 23, 0.0012, 0.62)
    return tone(c[:, 0]), h, np.full(q.n, 0.95), 0


def p_ball(q):
    X = q.R - AX.at(1.0)
    s = np.sin((X[:, 2] + 0.35 * X[:, 0] + 0.2 * X[:, 1]) * TAU / 0.0052)
    return tone(0.66 + 0.10 * s), 0.0009 * s, np.full(q.n, 0.94), 0


def stitches_pim(q):
    """Row and column of the stitches; the cap loses stitches on the way up, always inside a dark stripe."""
    ph, s, _ = on_cap(q.R)
    e = np.arctan2(q.R[:, 0], -(q.R[:, 1] - 0.022))
    v = s - 0.0  - (EDGE(e) - 1.690) * sstep(0.115, 0.0, s)
    v = v + 0.62 * PT.H_ * 0
    n = np.select([v < 0.1510, v < 0.2450, v < 0.3390], [72, 48, 30], 16)
    return ph, v, n


def p_cap_pim(q):
    ph, v, n = stitches_pim(q)
    W, H = 0.0110, 0.0094
    u = ph / TAU * n * W
    h, c, r, d = PT.knit(u, v, W, H, 0.0019)
    r = np.floor(v / H).astype(int)
    c = np.mod(c, n)
    zig = np.abs(np.mod(c, 12) - 6)
    pat = (r == 1) & (c % 2 == 0) | (r >= 3) & (r <= 9) & ((zig == r - 3) | (zig == r - 4) & (r > 3)) | (r == 11) & (c % 2 == 1)
    pat |= (r == 15) | (r == 16)
    pat |= (r > 17) & (r < 25) & (r % 4 == 0) & ((c + 2 * ((r // 4) % 2)) % 4 == 0)
    pat |= (r == 25) | (r == 26)
    pat |= (r > 27) & (r < 35) & (r % 4 == 0) & ((c + 2 * ((r // 4) % 2)) % 4 == 0)
    pat |= (r == 35) | (r == 36)
    pat |= (r > 37) & ((r // 2) % 2 == 1)
    k = q.noise(10, 3, 251)
    t = np.where(pat, 0.565 + 0.035 * k, 0.955 + 0.045 * k)
    t = t * (1 - 0.38 * sstep(0.40, 1.0, d))
    t = t * (1 - 0.30 * np.clip(-q.cv / 55, 0, 1)) + 0.03 * np.clip(q.cv / 60, 0, 1)
    return tone(t), h, np.full(q.n, 0.94), 0


def p_edge_pim(q):
    ph, s, z = q.R.T
    n = q.noise((3, 14, 1), 3, 253, np.stack([ph, s, 0 * s], 1))
    a = ph / TAU * 72
    f = a - np.floor(a) + 0.5 * np.sin(s * TAU * 1.0)                                                   # yarn that rolls over the edge
    st = np.abs(np.sin(pi * f))**0.7
    t = (0.600 + 0.04 * n) * (0.66 + 0.34 * st)
    return tone(t), 0.0016 * st, np.full(q.n, 0.95), 0


def p_warmer_pim(q):
    """Thick undyed wool, knitted in ribs."""
    a = np.arctan2(q.R[:, 0], -(q.R[:, 1] + 0.005))
    v = TOP(q.R) - q.R[:, 2]
    return _rib(q, a * 0.112, v)


def _rib(q, u, v):
    w = 0.0125
    f = u / w - np.floor(u / w)
    rib = np.abs(np.cos(pi * f))**0.8
    y = v / 0.0082 + 0.55 * np.abs(2 * f - 1)
    st = np.clip(1 - 0.9 * ((y - np.floor(y)) * 2 - 1)**2, 0, 1)**0.5
    n, n2 = q.noise(9, 3, 93), q.noise((260, 260, 120), 2, 94)
    c = ramp(0.52 + 0.26 * n + 0.20 * n2, ["b5a686", "cfc2a4", "e6dcc4"])
    c = lay(c, rgb("776a52"), 0.62 * sstep(0.45, 0.05, rib) + 0.22 * sstep(0.6, 0.0, st) * rib)
    c = lay(c, rgb("7d715a"), 0.30 * sstep(0.62, 0.85, n2))                                              # a few dark hairs in it
    return PT.base_wear(q, c, rgb("f2ead6"), rgb("85775c"), 0.70), 0.0021 * rib + 0.0008 * st * rib, np.full(q.n, 0.95), 0


def p_warmer_pim_in(q):
    u, v = q.uv.T
    return _rib(q, u, v)


PAINT = dict(skin_pim=p_skin_pim, teeth=p_teeth, hair_pim=p_hair_pim, tassel_pim=p_tassel, tie_pim=p_ball, cap_pim=p_cap_pim, edge_pim=p_edge_pim, warmer_pim=p_warmer_pim, warmer_pim_in=p_warmer_pim_in)
PT.AO_CARE.update(skin_pim=(0.45, 5), teeth=(0.72, 3), hair_pim=(0.45, 2), tassel_pim=(0.45, 2), tie_pim=(0.4, 2), cap_pim=(0.25, 3), warmer_pim=(0.25, 3))
MINE = dict(Head_Pim=head_pim)
CLAY.update(skin_pim="e2ae90", teeth="f4ead4", hair_pim="d0a560", tassel_pim="8d5cd8", tie_pim="5c3496", cap_pim="7a45c8", edge_pim="5c3496", warmer_pim="d3c7ab", warmer_pim_in="bcae90")

if __name__ == "__main__":
    for n in [a for a in sys.argv[1:] if a in MINE] or list(MINE):
        t = time.time()
        r = MINE[n]()
        keep(n, r)
        print(f"{n:10s} {len(r):3d} parts {sum(len(p.T) for p in r):6d} triangles  {time.time() - t:5.1f} s", flush=True)
        print("    " + ", ".join(f"{p.name} {len(p.T)}" for p in r if not p.share))
