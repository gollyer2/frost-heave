"""Magnus: sixty, tall and quiet. Bald, a beard down to the chest, thick brows, snow goggles carved from one piece of wood with one slit.

    python athlete_magnus.py
"""
import athlete_paint as PT
from athlete_heads import *
from athlete_oda import line, strand, wrinkle

rgb, lay, ramp, tone, valley = PT.rgb, PT.lay, PT.ramp, PT.tone, PT.valley
smax = lambda a, b, k: -smin(-a, -b, k)

# ---------------------------------------------------------------- his face

CREASE = Curve([V(0.0205, -0.1290, 1.6040), V(0.0350, -0.1190, 1.5950), V(0.0480, -0.1040, 1.5820), V(0.0560, -0.0950, 1.5650)])
FURROWS = [[(-0.0560, 1.6950), (-0.0420, 1.6990), (-0.0200, 1.6972), (0.0, 1.6985), (0.0230, 1.6966), (0.0450, 1.6992), (0.0580, 1.6965)], [(-0.0540, 1.7120), (-0.0380, 1.7092), (-0.0190, 1.7114), (0.0, 1.7100), (0.0210, 1.7122), (0.0400, 1.7104), (0.0530, 1.7128)],
           [(-0.0420, 1.7236), (-0.0200, 1.7212), (0.0, 1.7232), (0.0210, 1.7218), (0.0470, 1.7242)]]


def magnus_vol(nose=True, h=0.0027):
    v = Vol((-0.130, -0.195, 1.40), (0.130, 0.165, 1.80), h)
    v.add(lambda P: sd_ell(P, V(0, 0.014, 1.662), V(0.0970, 0.1180, 0.1150)))
    v.add(lambda P: sd_ell(P, V(0, 0.050, 1.6720), V(0.0830, 0.0860, 0.0830)), 0.05)                    # back of the skull
    v.add(lambda P: sd_ell(P, V(0, -0.0320, 1.6960), V(0.0800, 0.0760, 0.0640)), 0.04)                  # high forehead
    v.add(lambda P: sd_ell(P, V(0, -0.030, 1.598), V(0.0840, 0.0880, 0.0900)), 0.05)                    # long face
    v.add(lambda P: sd_ell(P, V(0, -0.046, 1.524), V(0.0640, 0.0640, 0.0430)), 0.05)
    v.add(lambda P: sd_cone(P, V(0, 0.012, 1.40), V(0, 0.022, 1.57), 0.074, 0.069), 0.035)              # a strong neck
    if not nose:
        return v.blur(2).true()
    S = sx
    v.add(lambda P: sd_ell(S(P), V(0.0520, -0.0850, 1.6040), V(0.0290, 0.0280, 0.0220)), 0.026)         # cheeks
    v.add(lambda P: sd_cone(S(P), V(0.012, -0.1130, 1.6660), V(0.060, -0.0880, 1.6680), 0.0140, 0.0110), 0.022)     # heavy brow
    v.cut(lambda P: sd_ell(S(P), V(0.0370, -0.1300, 1.6400), V(0.0240, 0.0190, 0.0140)), 0.016)
    v.add(lambda P: sd_ell(S(P), V(0.0350, -0.1000, 1.6390), V(0.0180, 0.0160, 0.0150)), 0.005)
    v.add(lambda P: sd_cone(P, V(0, -0.1080, 1.6580), V(0, -0.1390, 1.6100), 0.0108, 0.0135), 0.014)    # a long straight nose
    v.add(lambda P: sd_ell(P, V(0, -0.1455, 1.6000), V(0.0160, 0.0165, 0.0155)), 0.010)
    v.add(lambda P: sd_ell(S(P), V(0.0150, -0.1290, 1.5960), V(0.0100, 0.0130, 0.0095)), 0.008)
    a = 0.36                                                                                            # big ears
    R = np.stack([V(math.sin(a), math.cos(a), 0), V(0, -0.20, 1.0) / math.hypot(0.20, 1.0), unit(V(math.cos(a), -math.sin(a), -0.06))])
    v.add(lambda P: sd_ell(S(P), V(0.0985, 0.0200, 1.6270), V(0.0195, 0.0325, 0.0108), R), 0.008)
    v.add(lambda P: sd_torus(S(P), V(0.1020, 0.0215, 1.6295), R, 0.0186, 0.0306, 0.0066), 0.007)
    v.add(lambda P: sd_ell(S(P), V(0.1000, 0.0115, 1.5975), V(0.0110, 0.0110, 0.0070), R), 0.007)       # long lobes
    v.cut(lambda P: sd_ell(S(P), V(0.1070, 0.0150, 1.6240), V(0.0100, 0.0175, 0.0062), R), 0.008)
    on = lambda P, k: v.snap(P, 8) + k * v.grad(v.snap(P, 8))
    for i, pts in enumerate(FURROWS):
        cu = Curve(on(np.array([V(x, -0.10, z) for x, z in pts]), 0.0004))
        v.cut(lambda P: line(P, cu, lambda t: 0.0002 + 0.0010 * math.sin(pi * t)**0.7, 24), 0.0065)
    cr = Curve(on(CREASE.at(np.linspace(0, 1, 9)), 0.0008))
    v.cut(lambda P: line(S(P), cr, lambda t: 0.0004 + 0.0016 * math.sin(pi * min(1, 0.15 + 0.85 * t))), 0.009)
    for z in (1.6660, 1.6700):                                                                          # two short lines above the nose
        v.cut(lambda P: sd_cone(S(P), V(0.0065, -0.1250, z), V(0.0072, -0.1230, z + 0.012), 0.0006, 0.0003), 0.006)
    v.info = dict(crease=cr)
    return v.blur(1)


def skin(v):
    p = carve("magnus_skin", "skin_magnus", v, 2900, dirs=[(0, -1, 0.25), (1, 0.1, 0), (-1, 0.1, 0), (0, 1, 0), (0, 0.1, 1), (0, -0.1, -1)], even=0.9e-4, cutaway=lambda c: c[:, 2] > 1.462, also=ears_apart(magnus_vol(False)))
    p.density = 1.25
    p.info["hide"], p.info["reach"] = True, 0.0042
    p.info["crease"] = v.info["crease"].at(np.linspace(0, 1, 60))
    return p


# ---------------------------------------------------------------- goggles, one piece of larch

_fy = pchip([0, 0.012, 0.024, 0.036, 0.048, 0.060, 0.070, 0.079, 0.087, 0.096], [-0.1460, -0.1448, -0.1405, -0.1340, -0.1268, -0.1186, -0.1096, -0.0965, -0.0800, -0.0560])


def front_y(x):
    """The front of the wood, bent like his face."""
    return _fy(np.clip(np.abs(x), 0, 0.096))


SLOPE = lambda x: np.sqrt(1 + ((front_y(np.abs(x) + 0.003) - front_y(np.maximum(np.abs(x) - 0.003, 0))) / (np.minimum(np.abs(x), 0.003) + 0.003))**2)
TOPZ = lambda x: 1.6625 - 2.1 * x * x
BOTZ = lambda x: 1.6165 + 0.0170 * np.exp(-(np.abs(x) / 0.0165)**2.6) + 2.2 * x * x
SLIT = lambda x: 1.6410 - 0.5 * x * x


def goggles_wood(face_):
    v = Vol((-0.100, -0.160, 1.595), (0.100, -0.020, 1.685), 0.0020)

    def plank(P):
        x, y, z = P
        s = SLOPE(x)
        ledge = 0.0048 * sstep(1.6525, 1.6560, z + 2.1 * x * x)
        f = (front_y(x) - ledge - y) / s
        b = (y - front_y(x)) / s - 0.0200
        d = smax(f, b, 0.003)
        d = smax(d, (z - TOPZ(x)) * 0.98, 0.0032)
        d = smax(d, (BOTZ(x) - z) * 0.92, 0.0032)
        return smax(d, (np.abs(x) - 0.0885) * 1.8, 0.005)
    v.add(plank)
    v.cut(lambda P: smax(np.abs(P[2] - SLIT(P[0])) - 0.0036 * np.sqrt(np.maximum(1 - (P[0] / 0.0685)**6, 0.0)), np.maximum((P[1] - front_y(P[0])) / SLOPE(P[0]) - 0.0046, np.abs(P[0]) - 0.0680), 0.001), 0.0008)
    v.cut(lambda P: face_.sample(np.stack(np.broadcast_arrays(*P), -1)) + 0.0008, 0.0010)               # it fits only him
    X = np.stack(np.broadcast_arrays(*v.box(v.lo, v.lo + v.h * (v.n - 1))[1]), -1)
    v.D += (0.00026 * Waves(51, 0.022, 3, 10)(X.reshape(-1, 3) * V(0.25, 1, 1)).reshape(v.D.shape)).astype(np.float32)      # cut with a knife
    v.blur(1)
    p = carve("magnus_wood", "larch", v, 1000, dirs=[(0, -1, 0), (1, -0.6, 0), (-1, -0.6, 0), (0, -0.2, 1), (0, -0.2, -1)], even=0.8e-4, cutaway=lambda c: (face_.sample(c) > -0.0010))
    p.density = 1.45
    return p


STRAP = lambda H: 1.6400 + 0.0370 * sstep(0.74, 1.66, np.minimum(H, TAU - H)) - 0.0100 * sstep(1.75, 2.70, np.minimum(H, TAU - H))        # over the ears


def cord(s):
    st = strap("strapMagnus", "strap", STRAP, math.radians(47), 0.0135, [s], thick=0.0030, nu=46)
    cc, rr = st.info["r"]                                 # held by a bone toggle behind
    c = V(0, 0.018 + np.interp(pi, cc, rr) + 0.0060, float(STRAP(np.array(pi))))
    t = np.linspace(0, 1, 7)
    tg = tube("magnus_toggle", "bone", Curve([c + V(-0.024, 0, 0.002), c + V(-0.012, 0.0022, 0.0006), c + V(0.012, 0.0022, -0.0006), c + V(0.024, 0, -0.002)]), t, 0.0062 * np.array([0.50, 0.86, 1.0, 0.94, 1.0, 0.86, 0.50]), 7, Z3, 1.0, True)
    out = [st] + st.info.pop("inner") + [tg]
    for sg in (1, -1):
        a = c + V(sg * 0.006, -0.002, -0.004)
        cu = Curve([a, a + V(sg * 0.006, 0.006, -0.012), a + V(sg * 0.010, 0.006, -0.030), a + V(sg * 0.007, 0.001, -0.046 - 0.008 * sg)])
        q = np.linspace(0, 1, 6)
        w = np.array([(-0.5, 0), (-0.42, 0.9), (0.42, 0.9), (0.5, 0)])
        T_ = cu.tan(q)
        G = np.stack([cu.at(q) + V(1, 0, 0) * k * 0.0092 + unit(np.cross(T_, V(1, 0, 0))) * -h_ * 0.0024 for k, h_ in w], 1)
        o = np.cross(T_, V(1, 0, 0))
        o = np.where(o[:, 1:2] < 0, -o, o)
        G = np.stack([cu.at(q) + V(1, 0, 0) * k * 0.0092 + unit(o) * h_ * 0.0024 for k, h_ in w], 1)
        out.append(sheet(f"strapMagnus_end{sg}", "strap", G, G - unit(o)[:, None] * 0.02, None, al=np.repeat(q[:, None] * 0.05, 4, 1), ac=np.repeat(np.array([[k * 0.6 for k, _ in w]]), 6, 0)))
    return out


# ---------------------------------------------------------------- beard

LINE = lambda x: pchip([0, 0.018, 0.040, 0.066, 0.084, 0.098], [1.5760, 1.5780, 1.5790, 1.5970, 1.6260, 1.6370])(np.clip(np.abs(x), 0, 0.098))      # where it begins on the cheeks


def beard_vol():
    """The mass of the beard. In front of the scarf, down to the chest."""
    v = Vol((-0.150, -0.260, 1.300), (0.150, 0.075, 1.680), 0.0036)
    C = [V(0, -0.066, 1.560), V(0, -0.106, 1.505), V(0, -0.146, 1.448), V(0, -0.164, 1.398), V(0, -0.172, 1.362)]
    r, q = [0.0970, 0.0930, 0.0800, 0.0580, 0.0340], [0.92, 0.72, 0.62, 0.60, 0.60]
    for i in range(4):
        n = unit(np.cross(V(1, 0, 0), C[i + 1] - C[i]))
        v.add(lambda P: sd_flat(P, C[i], C[i + 1], r[i], r[i + 1], n, 0.5 * (q[i] + q[i + 1])), 0.018)
    v.add(lambda P: sd_flat(sx(P), V(0.0925, -0.022, 1.632), V(0.0880, -0.040, 1.555), 0.0070, 0.0420, V(1, -0.25, 0), 0.52), 0.020)
    v.cut(lambda P: LINE(P[0]) - P[2] + 0 * P[1], 0.010)
    return v.blur(2).true()


def dressed():
    """Scarf and jacket as he wears them: points and normals."""
    import athlete_forms as FM
    J = [p for p in fetch("jacket") if p.brush == "jacket"]
    S = [p for p in fetch("scarf") if p.name == "scarf_loop"]
    for p in S:
        p.node = "Scarf"
    FM.shape(J + S, ("stout",))
    P = np.concatenate([p.P + 0.55 * p.morph["stout"] for p in J + S])
    N = np.concatenate([unit(p.normals() + 0.55 * p.morph["stout_n"]) for p in J + S])
    m = (P[:, 1] < 0.03) & (P[:, 2] > 1.25)
    return P[m], N[m]


def beard(face_):
    r = np.random.default_rng(60)
    v = beard_vol()
    both = v.copy()
    both.add(lambda P: face_.sample(np.stack(np.broadcast_arrays(*P), -1)), 0.004)
    XP, XN = dressed()
    tree = cKDTree(XP)

    def free(X, d=0.0090):                                # outside of the scarf and the jacket
        for _ in range(2):
            _, i = tree.query(X, k=5)
            e = ((X[:, None] - XP[i]) * XN[i]).sum(-1).mean(1)
            near = np.linalg.norm(X - XP[i[:, 0]], axis=1) < 0.05
            X = X + (XN[i].mean(1) * (np.where(near, np.maximum(d - e, 0), 0))[:, None]) * V(0.4, 1, 0.15)
        return X
    tf = Tufts(13)

    def lock_(p0, L, W, H, seed, lift=0.0075, stop=1.325):
        """A lock that follows the shape downwards; it splits into three strands that wind a little."""
        P, d = [p0], V(0, 0, -1)
        n, ds = 12, L / 12
        for k in range(n):
            x = P[-1]
            g = v.grad(x[None])[0]
            t = V(0, 0, -1.0) + V(-1, 0, 0) * (x[0] / 0.09) * (0.42 * sstep(1.52, 1.40, x[2]) - 0.20 * sstep(1.52, 1.58, x[2]))
            t = unit(t - g * (t @ g))
            d = unit(0.45 * d + 0.55 * t)
            P.append(v.snap((x + d * ds)[None], 3)[0] if x[2] > 1.365 else x + unit(d * 0.7 + V(0, 0.05, -0.6)) * ds)
        P = np.array(P)
        G = v.grad(P)
        G[P[:, 2] < 1.385] = unit(0.5 * G[P[:, 2] < 1.385] + V(0, -0.5, 0))
        u = np.linspace(0, 1, n + 1)
        for k in (-1, 0, 1):
            j = r.uniform(-1, 1, 6)
            Tn = unit(np.gradient(P, axis=0))
            sd = unit(np.cross(G, Tn))
            off = pchip([0, 0.2, 0.6, 1.0], [-0.0050, 0.0035, lift, 0.4 * lift + 0.0030 * j[0]])(u)
            X = P + G * off[:, None] + sd * (k * W * (0.29 + 0.05 * u) + (0.0032 + 0.0014 * j[1]) * np.sin(u * 7.5 + seed + 1.1 * k) * u**0.6)[:, None]
            m = max(6, int(round((n + 1) * (1 - 0.16 * abs(k) - 0.08 * abs(j[2])))))
            X = free(X[:m])
            cu = Curve(X)
            q = np.linspace(0, 1, tf.K)
            Y, T_ = cu.at(q), cu.tan(q)
            Nd = G[np.clip((q * (m - 1)).astype(int), 0, n)]
            Nd = unit(Nd - T_ * dot(Nd, T_)[:, None])
            g = pchip([0, 0.10, 0.40, 0.75, 1.0], [0.60, 0.95, 1.0, 0.66, 0.08])(q)
            tf.P.append(Y), tf.W.append(np.cross(Nd, T_)), tf.N.append(Nd)
            tf.rw.append(np.maximum(g * W * (0.31 + 0.03 * j[3]), 0.0015)), tf.rn.append(np.maximum(g * H * 0.5 * (1 - 0.12 * abs(k)), 0.0013))
    rows = [(0.004, 17, 0.097, 0.092, 0.0290), (0.030, 14, 0.089, 0.110, 0.0320), (0.058, 13, 0.083, 0.112, 0.0320), (0.088, 12, 0.086, 0.108, 0.0310), (0.118, 10, 0.080, 0.100, 0.0300), (0.146, 9, 0.072, 0.092, 0.0290), (0.172, 7, 0.056, 0.080, 0.0270)]
    k = 0
    for down, n, half, L, W in reversed(rows):
        for i in range(n):
            a = -1 + 2 * (i + 0.5 + 0.16 * r.uniform(-1, 1)) / n
            x = half * math.sin(a * pi / 2 * 0.97)
            z = float(LINE(np.array(x))) - down * (1 - 0.35 * abs(a)**3) + 0.004 * r.uniform(-1, 1)
            y = -0.20 + 0.19 * (1 - math.cos(a * pi / 2 * 0.97))
            p0 = v.snap(V(x, y, z)[None], 14)[0]
            thin = 1 - (0.55 * sstep(0.72, 0.95, abs(a)) if down < 0.02 else 0)
            lock_(p0, L * (1 + 0.12 * r.uniform(-1, 1)) * (1 - 0.30 * abs(a)**2), W * (1 - 0.22 * abs(a)**2) * thin, 0.0165 * (1 - 0.35 * abs(a)**3) * thin, 2.1 * k, 0.0075 * thin)
            k += 1
    for sg in (1, -1):                                    # the sides, flat to the cheek, up into the sideburn
        for y, z, L, W, H in ((-0.050, 1.604, 0.070, 0.0200, 0.0120), (0.004, 1.566, 0.056, 0.0190, 0.0110), (-0.014, 1.574, 0.066, 0.0200, 0.0115), (-0.034, 1.584, 0.074, 0.0210, 0.0120), (0.002, 1.594, 0.056, 0.0170, 0.0095), (-0.014, 1.606, 0.060, 0.0170, 0.0095),
                              (-0.031, 1.614, 0.062, 0.0175, 0.0100), (-0.010, 1.628, 0.048, 0.0130, 0.0070), (-0.024, 1.636, 0.050, 0.0130, 0.0070), (-0.018, 1.650, 0.038, 0.0095, 0.0050)):
            j = r.uniform(-1, 1, 3)
            lock_(v.snap(V(sg * 0.130, y + 0.003 * j[0], z + 0.003 * j[1])[None], 14)[0], L * (1 + 0.10 * j[2]), W, H, 1.7 * k, 0.0034)
            k += 1
    b = fur("magnus_beard", "beard_magnus", tf, 3900, h=0.0028, k=0.0022, core=lambda P: v.sample(np.stack(np.broadcast_arrays(*P), -1)) + 0.0040, lo=(-0.140, -0.250, 1.310), hi=(0.140, 0.060, 1.690),
            hide=lambda c: (face_.sample(c) > 0.0004) & (c[:, 1] < 0.020), dirs=[(0, -1, 0.1), (1, -0.4, 0), (-1, -0.4, 0), (0, 1, 0), (0, -0.2, -1)])
    tf = Tufts(13)                                        # moustache: hangs over the mouth and runs into the beard
    for sg in (1, -1):
        for k, (x0, z0, x1, z1, W, H, lift) in enumerate(((0.0030, 1.5850, 0.070, 1.522, 0.027, 0.022, 0.0125), (0.0025, 1.5790, 0.060, 1.510, 0.027, 0.023, 0.0135), (0.0020, 1.5740, 0.048, 1.503, 0.026, 0.022, 0.0125), (0.0015, 1.5690, 0.034, 1.503, 0.025, 0.021, 0.0105), (0.0010, 1.5650, 0.020, 1.508, 0.022, 0.018, 0.0080))):
            P = []
            for u in np.linspace(0, 1, 6):
                x = x0 + (x1 - x0) * (1 - (1 - u)**1.35)
                z = z0 + (z1 - z0) * u**1.45 + 0.0016 * math.sin(4 * u + k + sg)
                q = both.snap(V(sg * x, -0.190, z)[None], 14)[0]
                P.append(q + both.grad(q[None])[0] * lift * (0.75 + 0.6 * math.sin(pi * min(1, 0.15 + 0.85 * u)) - 0.55 * u**3))
            strand(tf, P, W, H, V(0.35 * sg, -1, 0.25))
    m = fur("magnus_moustache", "beard_magnus", tf, 640, h=0.0023, k=0.0030, dirs=[(0.5, -1, 0.1), (-0.5, -1, 0.1), (0, -0.3, -1), (0, -0.3, 1)], hide=lambda c: both.sample(c) > 0.0004)
    b.density, m.density = 0.95, 1.25
    return [b, m]


def brows(face_):
    r = np.random.default_rng(6)
    tf = Tufts(11)
    on = lambda x, z, l: face_.snap(V(x, -0.118, z)[None], 8, l)[0]
    for sg in (1, -1):
        for row in (0, 1):
            for k in range(9):
                u = k / 8
                x0 = 0.0090 + 0.0470 * u + 0.003 * row
                arc = lambda x: 1.6695 + 0.0050 * row + 0.0040 * math.sin(pi * min(1, x / 0.070)) - 3.0 * max(0, x - 0.045)**2 * 4
                ln = 0.0200 + 0.0050 * u + 0.002 * r.uniform(-1, 1)
                j = r.uniform(-1, 1, 3)
                pts = [on(sg * (x0 + ln * w * 0.92), arc(x0 + ln * w) - (0.0035 + 0.0060 * u) * w * w + 0.0010 * j[0], 0.0004 + (0.0075 + 0.0015 * j[1]) * w - 0.0015 * w * w) for w in (0, 0.33, 0.66, 1.0)]
                strand(tf, pts, 0.0105, 0.0100, V(0.2 * sg, -1, 0.35))
    p = fur("magnus_brows", "brow_magnus", tf, 520, h=0.0018, k=0.0014, dirs=[(0, -1, 0.2), (0, 0, 1), (0, -0.2, -1)], hide=lambda c: face_.sample(c) > -0.0004)
    p.density = 1.7
    return p


def head_magnus():
    v = magnus_vol()
    s = skin(v)
    g, c, b, e = goggles_wood(v), cord(s), beard(v), brows(v)
    out = on_head([s, g, e] + c + b, "Head_Magnus", "magnus")
    t = sstep(1.500, 1.560, s.P[:, 2] - 0.25 * s.P[:, 1])[:, None]
    s.W = weigh(s.P, ["Neck", "Head", "Chest"]) * (1 - t) + one("Head", len(s.P)) * t
    p = b[0]                                              # the tip rests on the chest and follows the head only half of the way
    t = sstep(1.535, 1.385, p.P[:, 2])[:, None]
    n = len(p.P)
    p.W = one("Head", n) * (1 - 0.64 * t) + one("Neck", n) * 0.28 * t + one("Chest", n) * 0.36 * t
    return out


# ---------------------------------------------------------------- painters

def p_skin_magnus(q):
    X = q.R
    x, y, z = np.abs(X[:, 0]), X[:, 1], X[:, 2]
    n1, n2, n3 = q.noise(20, 3, 81), q.noise(75, 3, 82), q.noise(260, 2, 83)
    c = ramp(0.52 + 0.15 * n1 + 0.07 * n2, ["b97f5f", "cf9775", "e0ae8d"])
    red = 0.70 * np.exp(-(((x - 0.054) / 0.026)**2 + ((z - 1.603) / 0.018)**2)) * (y < -0.02)
    red = np.maximum(red, 0.85 * np.exp(-((x / 0.022)**2 + ((z - 1.600) / 0.021)**2 + ((y + 0.150) / 0.028)**2)))
    red = np.maximum(red, 0.70 * sstep(0.096, 0.106, x) * (np.abs(z - 1.622) < 0.05))
    red = np.maximum(red, 0.22 * sstep(1.700, 1.750, z))
    c = lay(c, rgb("bd5a44"), 0.55 * red * (0.84 + 0.25 * n2))
    vein = sstep(0.055, 0.015, np.abs(q.noise(120, 2, 84))) * red * (z < 1.63)
    c = lay(c, rgb("a13f38"), 0.18 * vein)
    d = cKDTree(q.p.info["crease"][:, [0, 2]]).query(np.stack([x, z], 1))[0]
    c = lay(c, rgb("94563f"), 0.50 * valley(d, 0.0032) * (y < -0.05))
    fine = 0
    for i, pts in enumerate(FURROWS):
        t = np.linspace(0, 1, 300)
        cu = Curve([V(a, 0, b) for a, b in pts]).at(t)
        e, j = cKDTree(cu[:, [0, 2]]).query(np.stack([X[:, 0], z], 1))
        fine = np.maximum(fine, valley(e, 0.0016 * (0.25 + 0.75 * np.sin(pi * t[j]))) * (y < -0.02))
    for pts in ([(0.0640, 1.6300), (0.0720, 1.6330), (0.0800, 1.6390)], [(0.0650, 1.6250), (0.0740, 1.6240), (0.0820, 1.6260)], [(0.0560, 1.6120), (0.0660, 1.6060), (0.0720, 1.5960)]):
        fine = np.maximum(fine, 0.8 * wrinkle(X, pts, 0.0012))
    c = lay(c, rgb("8b4f3a"), 0.40 * fine)
    nape = 0
    for zc in (1.5710, 1.5560, 1.5420):
        nape = np.maximum(nape, valley(z - zc - 0.004 * np.cos(X[:, 0] * 30), 0.0014) * sstep(0.03, 0.06, y))
    c = lay(c, rgb("8b4f3a"), 0.45 * nape)
    # what a razor leaves: a grey shade round the back of the head, with short hairs
    m = sstep(-0.035, 0.020, y - 0.3 * (z - 1.66)) * sstep(1.735, 1.690, z + 0.006 * n1) * sstep(1.555, 1.580, z) * sstep(0.108, 0.098, x)
    m = np.maximum(m, 0.8 * sstep(1.655, 1.630, z) * (np.abs(y + 0.018) < 0.020) * (x > 0.08))
    st = np.clip(0.5 + 0.9 * q.noise(620, 2, 86), 0, 1)
    c = lay(c, rgb("8d827b"), m * (0.22 + 0.30 * st))
    c = lay(c, rgb("f1cbb0"), 0.22 * sstep(1.735, 1.775, z))
    e = cells((np.stack([np.arctan2(X[:, 0], -(y - 0.02)) * 0.10, z], 1) / 0.0150).astype(np.float64), 1.0, 17)       # a few spots of age
    c = lay(c, rgb("a56f50"), 0.34 * sstep(0.19, 0.12, e[:, 0]) * (e[:, 4] > 0.66) * sstep(1.675, 1.700, z))
    c = PT.base_wear(q, c, rgb("eebf9f"), rgb("8d5640"), 0.60)
    h = 0.00012 * n2 + 0.00007 * n3 - 0.00055 * np.maximum(fine, nape) + 0.00005 * st * m
    return c, h, 0.47 + 0.07 * n1 - 0.08 * red + 0.16 * m, 0


def p_larch(q):
    """Larch, cut with a knife, darkened by many winters; a burnt border and a row of notches."""
    X = q.R
    x, y, z = X.T
    n = q.noise((9, 120, 170), 3, 61)
    g = q.noise((22, 420, 560), 2, 62)
    rings = 0.5 + 0.5 * np.sin((z * 1.0 + 0.0035 * np.sin(x * 38 + 1) + 0.002 * n) * TAU / 0.0048)
    c = ramp(0.46 + 0.22 * n + 0.18 * g + 0.20 * (rings - 0.5), ["9a6a38", "c0904f", "dcb476", "ecce97"])
    s = SLOPE(x)
    deep = (y - front_y(x)) / s
    face_ = sstep(0.004, 0.001, deep)
    up, lo = TOPZ(x) - z, z - BOTZ(x)
    slit = np.abs(z - SLIT(x)) - 0.0036
    burnt = np.maximum(sstep(0.0058, 0.0010, np.minimum(up, lo)), sstep(0.0065, 0.0005, slit) * (np.abs(x) < 0.072))
    c = lay(c, rgb("5a351b"), 0.55 * burnt * (0.7 + 0.5 * n))
    h = 0.00016 * rings + 0.00016 * g
    a = np.sign(x) * (np.abs(x) + 1.7 * np.abs(x)**2.1)                                                  # way along the bent front
    row = 0
    f = np.abs(a / 0.0090 - np.floor(a / 0.0090) - 0.5) * 0.0090
    for d, flip in ((lo - 0.0092, 1), ):                                                                # small triangles, cut in below the slit
        tri = sstep(0.0004, -0.0003, np.maximum(np.abs(d) - 0.0022, f - 0.5 * (0.0022 + flip * d) * 1.25))
        row = np.maximum(row, tri)
    lines = np.maximum(valley(lo - 0.0056, 0.00055), valley(lo - 0.0128, 0.00055))
    ok = face_ * (np.abs(x) > 0.019) * (np.abs(x) < 0.069)
    cut_ = np.maximum(row, lines) * ok
    c = lay(c, rgb("3a2010"), 0.80 * cut_)
    h = h - 0.0010 * cut_
    inside = sstep(0.0008, -0.0002, slit) * sstep(0.0008, 0.0030, deep) * (np.abs(x) < 0.0695)
    c = lay(c, rgb("0b0807"), 0.97 * inside)
    c = PT.base_wear(q, c, rgb("f0d6a6"), rgb("5c3a1e"), 0.55 * (1 - inside))
    return c, h, 0.55 + 0.08 * n + 0.2 * inside, 0


def p_bone(q):
    a = q.at["al"]
    n = q.noise((60, 60, 200), 3, 63)
    c = ramp(0.55 + 0.3 * n, ["b9a988", "ddd0b2", "eee4cc"])
    return lay(c, rgb("5b4630"), 0.7 * valley(np.abs(a - a.max() / 2) - 0.0075, 0.0008)), 0.0001 * n, np.full(q.n, 0.38), 0


IRON = ["2f2d2c", "4d4a48", "74706c", "a6a19b"]


def frost(q, c, r, much, seed):
    """Breath that has frozen in the hair."""
    X = q.HX
    n = 0.75 * q.noise((420, 420, 70), 3, seed, X) + 0.35 * q.noise(60, 2, seed + 1, X)                   # fine, along the hairs
    m = sstep(-0.10, 0.60, n + 0.9 * much - 0.55) * np.clip(much * 1.5, 0, 1)
    return lay(c, rgb("d3dae4"), 0.58 * m), r + 0.10 * m


def p_beard_magnus(q):
    c, h, r, m = PT.tuft_paint(q, IRON, 15, 63, 0.0010, 0.52)
    X = q.HX
    c = lay(c, rgb("c9c4bc"), 0.30 * sstep(0.35, 0.9, q.noise((330, 330, 26), 2, 65, X)))                 # white hairs
    mouth = np.exp(-(((np.abs(X[:, 0]) - 0.010) / 0.036)**2 + ((X[:, 2] - 1.548) / 0.030)**2)) * (X[:, 1] < -0.11)
    c, r = frost(q, c, r - 0.10, 0.92 * mouth, 71)
    return c, h, r, 0


def p_brow_magnus(q):
    c, h, r, m = PT.tuft_paint(q, ["3c3937", "5d5955", "87827c", "b3ada6"], 5, 67, 0.0007, 0.50, 0.85)
    c, r = frost(q, c, r - 0.10, 0.42 * np.ones(q.n), 75)
    return c, h, r, 0


PAINT = dict(skin_magnus=p_skin_magnus, larch=p_larch, bone=p_bone, beard_magnus=p_beard_magnus, brow_magnus=p_brow_magnus)
PT.AO_CARE.update(skin_magnus=(0.45, 5), larch=(0.45, 3), beard_magnus=(0.30, 2), brow_magnus=(0.60, 2))
MINE = dict(Head_Magnus=head_magnus)
CLAY.update(skin_magnus="cf9775", larch="c0904f", bone="ddd0b2", beard_magnus="68645f", brow_magnus="87827c")

if __name__ == "__main__":
    for n in [a for a in sys.argv[1:] if a in MINE] or list(MINE):
        t = time.time()
        r = MINE[n]()
        keep(n, r)
        print(f"{n:10s} {len(r):3d} parts {sum(len(p.T) for p in r):6d} triangles  {time.time() - t:5.1f} s", flush=True)
        print("    " + ", ".join(f"{p.name} {len(p.T)}" for p in r if not p.share))
