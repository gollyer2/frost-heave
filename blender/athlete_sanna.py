"""Sanna: thirty, never stands still. Broad knitted headband, a thick red-brown braid that starts high and swings, narrow slanted goggles.

    python athlete_sanna.py
"""
import athlete_paint as PT
from athlete_heads import *
from athlete_oda import line, strand

rgb, lay, ramp, tone, valley = PT.rgb, PT.lay, PT.ramp, PT.tone, PT.valley


# ---------------------------------------------------------------- her face

def sanna_vol(nose=True, h=0.0026):
    v = Vol((-0.125, -0.190, 1.40), (0.125, 0.160, 1.80), h)
    v.add(lambda P: sd_ell(P, V(0, 0.014, 1.662), V(0.0955, 0.1180, 0.1150)))
    v.add(lambda P: sd_ell(P, V(0, -0.030, 1.601), V(0.0770, 0.0880, 0.0900)), 0.045)                   # narrow face
    v.add(lambda P: sd_ell(P, V(0, -0.052, 1.529), V(0.0480, 0.0580, 0.0400)), 0.045)                   # jaw
    v.add(lambda P: sd_ell(P, V(0, -0.0985, 1.5150), V(0.0205, 0.0170, 0.0170)), 0.026)                 # firm chin
    v.add(lambda P: sd_cone(P, V(0, 0.010, 1.40), V(0, 0.016, 1.56), 0.055, 0.053), 0.03)
    if not nose:
        return v.blur(2).true()
    S = sx
    v.add(lambda P: sd_ell(S(P), V(0.0535, -0.0800, 1.6100), V(0.0265, 0.0270, 0.0175)), 0.022)         # high cheekbones
    v.cut(lambda P: sd_ell(S(P), V(0.0590, -0.0920, 1.5750), V(0.0200, 0.0160, 0.0170)), 0.030)         # hollow below them
    v.add(lambda P: sd_cone(S(P), V(0.012, -0.1130, 1.6640), V(0.058, -0.0880, 1.6720), 0.0110, 0.0090), 0.020)
    v.cut(lambda P: sd_ell(S(P), V(0.0370, -0.1290, 1.6400), V(0.0240, 0.0190, 0.0140)), 0.016)
    v.add(lambda P: sd_ell(S(P), V(0.0350, -0.1000, 1.6390), V(0.0175, 0.0160, 0.0150)), 0.005)
    v.add(lambda P: sd_cone(P, V(0, -0.1075, 1.6600), V(0, -0.1390, 1.6090), 0.0085, 0.0098), 0.014)    # a straight narrow nose
    v.add(lambda P: sd_ell(P, V(0, -0.1225, 1.6060), V(0.0125, 0.0160, 0.0130)), 0.006)                 # solid inside, or the paint finds the wall of a hollow
    v.add(lambda P: sd_ell(P, V(0, -0.1445, 1.6010), V(0.0108, 0.0120, 0.0105)), 0.009)
    v.add(lambda P: sd_ell(S(P), V(0.0100, -0.1310, 1.5965), V(0.0074, 0.0108, 0.0078)), 0.006)
    a = 0.16                                                                                            # ears, pressed flat by the band
    R = np.stack([V(math.sin(a), math.cos(a), 0), V(0, -0.18, 1.0) / math.hypot(0.18, 1.0), unit(V(math.cos(a), -math.sin(a), -0.05))])
    v.add(lambda P: sd_ell(S(P), V(0.0935, 0.0180, 1.6200), V(0.0160, 0.0270, 0.0080), R), 0.007)
    v.add(lambda P: sd_torus(S(P), V(0.0960, 0.0190, 1.6210), R, 0.0155, 0.0255, 0.0042), 0.004)
    v.cut(lambda P: sd_ell(S(P), V(0.0990, 0.0135, 1.6160), V(0.0085, 0.0150, 0.0060), R), 0.006)
    return v.blur(1)


def skin(v):
    p = carve("sanna_skin", "skin_sanna", v, 2100, dirs=[(0, -1, 0.15), (1, 0.1, 0), (-1, 0.1, 0), (0, 1, 0), (0, 0, 1), (0, -0.25, -1)], even=0.9e-4, cutaway=lambda c: c[:, 2] > 1.470,
              also=ears_apart(sanna_vol(False), lambda c, l: np.where((l == 0) & ((c[:, 2] < 1.574) | ((c[:, 2] < 1.588) & (c[:, 1] > -0.133) & (np.abs(c[:, 0]) < 0.03))), 6, l)))
    p.density = 1.5
    p.info["hide"], p.info["reach"] = True, 0.0045
    return p


# ---------------------------------------------------------------- headband

HAIR_C, HAIR_R = V(0, 0.018, 1.668), V(0.1050, 0.1275, 0.1330)
BAND = lambda ph: 1.6735 + 0.0490 * np.cos(ph)
SIDE = lambda ph: 1.6570 + 0.0200 * sstep(0.75, 1.55, np.minimum(ph, TAU - ph))                          # height of the strap of the goggles


def headband():
    sec = [(-0.0030, -0.0330), (0.0050, -0.0375), (0.0112, -0.0345), (0.0136, -0.0200), (0.0142, 0.0000), (0.0136, 0.0200), (0.0112, 0.0345), (0.0050, 0.0375), (-0.0030, 0.0330), (-0.0040, 0.0000)]
    ear = lambda H: 0.0070 * (gauss(H, pi / 2 + 0.06, 0.22) + gauss(H, TAU - pi / 2 - 0.06, 0.22))
    press = lambda H, z: 0.0040 * bump(z - SIDE(H), 0, 0.020) * sstep(1.75, 1.55, np.minimum(H, TAU - H)) - ear(H) * bump(z - BAND(H), -0.012, 0.040)
    b = ring_band("sanna_band", "band_sanna", sec, BAND, 50, (400, 12, 88), C=HAIR_C, R=HAIR_R, wave=lambda H: 0.0022 * np.sin(3 * H + 0.5), press=press, follow=0.90)
    b.mat = "dye"
    return b


# ---------------------------------------------------------------- hair

G0 = V(0, 0.100, 1.7665)                                  # where all of it is gathered: behind the crown, so that it lies combed back and not like the ribs of a cap
BRAID = Curve([V(0, 0.088, 1.756), V(0.000, 0.100, 1.797), V(-0.006, 0.109, 1.838), V(-0.027, 0.121, 1.872), V(-0.060, 0.139, 1.887), V(-0.092, 0.160, 1.872), V(-0.111, 0.181, 1.830), V(-0.113, 0.198, 1.766), V(-0.099, 0.209, 1.690), V(-0.074, 0.213, 1.602), V(-0.046, 0.210, 1.508), V(-0.024, 0.205, 1.412), V(-0.012, 0.200, 1.312), V(-0.011, 0.194, 1.215), V(-0.018, 0.196, 1.150)])   # up, over to her right and down: this is what is seen of her from afar
PART = 0.42                                               # the parting, on her left


def hair(wool):
    r = np.random.default_rng(21)
    C, R = HAIR_C, HAIR_R
    tf = Tufts(13)
    g = unit((G0 - C) / R)
    def comb(ph, size, lift, wave, z0=0.016, to=1.0):
        """One lock from the band at the angle ph back to the knot, flat on the head."""
        z = float(BAND(np.array(ph))) + z0
        a = unit((head_ring(np.array([ph]), np.array([z]), 0.0, C, R)[0] - C) / R)
        w = math.acos(np.clip(a @ g, -1, 1))
        t = np.linspace(0, to, 7)
        S = (np.sin((1 - t) * w)[:, None] * a + np.sin(t * w)[:, None] * g) / math.sin(w)
        S = S + unit(np.cross(a, g)) * (wave[0] * np.sin(pi * t) + wave[1] * np.sin(2 * pi * t + wave[2]))[:, None]
        S = S / np.linalg.norm(S, axis=1)[:, None]
        up = pchip([0, 0.16, 0.42, 0.80, 1.0], [-0.004, 0.72 * lift, lift, 0.42 * lift, -0.002])(t)
        P = C + S * R + unit(S / R) * up[:, None]
        cu = Curve(P)
        q = np.linspace(0, 1, tf.K)
        X, T_ = cu.at(q), cu.tan(q)
        Nd = unit((X - C) / R**2)
        Nd = unit(Nd - T_ * dot(Nd, T_)[:, None])
        tf.P.append(X), tf.W.append(np.cross(Nd, T_)), tf.N.append(Nd)
        tf.rw.append(size * pchip([0, 0.15, 0.5, 0.8, 1.0], [0.0165, 0.0185, 0.0170, 0.0118, 0.0080])(q))
        tf.rn.append(pchip([0, 0.15, 0.5, 0.8, 1.0], [0.0060, 0.0070, 0.0072, 0.0070, 0.0060])(q) * (0.6 + 0.4 * size))
    a = 0.0
    while a < TAU - 0.12:                                 # combed back from all sides
        size = r.choice([0.62, 0.95, 1.30, 1.55], p=[0.22, 0.30, 0.30, 0.18])
        w = 0.255 * size
        j = r.uniform(-1, 1, 4)
        ph = wrap(a + w / 2 + PART + 0.02)
        front = math.exp(-(ph / 1.0)**2)
        bow = (0.13 if ph < PART else -0.12) * front * (1 - 0.35 * abs(ph - PART))                     # away from the parting first, then back
        comb(ph, size, 0.0040 + 0.0040 * size + 0.0012 * j[0] + 0.0125 * front, (bow + 0.060 * j[1], 0.030 * j[2], 3 * j[3]))
        a += w * 0.90
    for ph, size, z0, w1 in ((0.10, 0.46, 0.018, 0.21), (-0.75, 0.42, 0.018, 0.09), (1.25, 0.46, 0.016, -0.15), (-1.55, 0.50, 0.016, 0.12), (2.35, 0.44, 0.016, -0.12), (-2.55, 0.40, 0.016, 0.10), (-0.30, 0.38, 0.018, 0.19), (0.80, 0.40, 0.018, -0.19)):
        comb(ph, size, 0.0150 + 0.0085 * math.exp(-(ph / 0.9)**2), (w1, 0.05, 1.0), z0)                 # thin ones that cross over
    ph = lambda c: np.arctan2(c[:, 0], -(c[:, 1] - C[1]))
    h1 = fur("sanna_hair", "hair_sanna", tf, 1650, h=0.0027, k=0.0022, core=lambda P: sd_ell(P, C, R + 0.0005), lo=(-0.135, -0.130, 1.625), hi=(0.135, 0.175, 1.830),
             hide=lambda c: c[:, 2] > BAND(ph(c)) + 0.012, dirs=[(0, -0.5, 1), (0, 1, 0.3), (1, 0, 0.3), (-1, 0, 0.3)])
    f = sanna_vol(True, 0.0032)
    on = lambda x, y, z, l: f.snap(V(x, y, z)[None], 8, l)[0]
    XP, XN = wool.high["P"], wool.high["N"]
    tree = cKDTree(XP)

    def free(X, d):                                       # on the wool, not in it
        i = tree.query(X, k=5)[1]
        e = ((X[:, None] - XP[i]) * XN[i]).sum(-1).mean(1)
        return X + XN[i].mean(1) * (np.maximum(d - e, 0) * (X[:, 2] < 1.612))[:, None]
    tf = Tufts(17)                                        # what the wind has pulled out at the temples: it frames the face
    for sg in (1, -1):
        for k, (y, z, ln, w, out, ph_) in enumerate(((-0.068, 1.678, 0.150, 0.0185, 0.0060, 0.0), (-0.055, 1.672, 0.126, 0.0165, 0.0110, 1.6), (-0.044, 1.668, 0.104, 0.0125, 0.0060, 3.1), (-0.078, 1.682, 0.098, 0.0085, 0.0105, 4.4))):
            if sg < 0:
                ln, out, ph_ = ln * (0.86, 1.14, 0.84, 1.16)[k], out * (1.3, 0.8, 1.1, 0.8)[k], ph_ + 0.9
            U = np.linspace(0, 1, 8)
            pts = np.array([on(sg * 0.09, y + 0.0095 * math.sin(u * 5.2 + ph_) * u**0.7 + 0.004 * u, z + 0.008 - ln * u, -0.001 + (0.0040 + out) * min(1, 3 * u)) for u in U])
            pts = free(pts, 0.0046 + out * 0.6)
            pts[-1] += V(sg * 0.008, 0.007 * math.cos(ph_), 0)
            strand(tf, pts, w, w * 0.60, unit(V(sg, -0.6, 0)))
        for i in range(9):                                # her own hairline: combed up under the band from the temple to the nape
            u = i / 8
            j = r.uniform(-1, 1, 3)
            y, z = -0.050 + 0.096 * u + 0.003 * j[0], 1.6260 - 0.018 * u + 0.004 * j[1]
            top = lambda yy: float(BAND(np.arctan2(0.09, -(yy - 0.018)))) - 0.026
            pts = [on(sg * 0.100, y + dy, z + (top(y + 0.026) - z) * v_, o) for dy, v_, o in ((0.028, 1.10, 0.0006), (0.021, 0.72, 0.0036), (0.010, 0.36, 0.0042), (0.000, 0.0, 0.0034))]
            strand(tf, pts, 0.0225, 0.0085, unit(V(sg, 0.4 * (u - 0.4), -0.1)))
    h2 = fur("sanna_loose", "brow_sanna", tf, 1320, h=0.0019, k=0.0012, dirs=[(1, -0.6, 0), (-1, -0.6, 0), (0, 1, 0)], hide=lambda c: f.sample(c) > -0.0004)
    tf = Tufts(11)                                        # brows, straight and steep
    on = lambda x, z, l: f.snap(V(x, -0.118, z)[None], 8, l)[0]
    for sg, up in ((1, 0.0), (-1, 0.0014)):
        for k in range(10):
            u = k / 9
            x0 = 0.0120 + 0.0400 * u
            arc = lambda x: 1.6600 + up + 0.46 * (min(x, 0.049) - 0.012) - 0.75 * max(0, x - 0.049)
            ln, ri = 0.0150, 0.0040 * (1 - u)**1.5 - 0.0010 * u
            strand(tf, [on(sg * (x0 + ln * w), arc(x0 + ln * w) - 0.0012 + ri * w, 0.0004 + 0.0018 * w) for w in (0, 0.33, 0.66, 1.0)], 0.0058 * (1 - 0.40 * u), 0.0052, V(0, -1, 0.3))
    h3 = fur("sanna_brows", "brow_sanna", tf, 260, h=0.0015, k=0.0012, dirs=[(0, -1, 0), (0, 0, 1), (0, 0, -1)], hide=lambda c: f.sample(c) > -0.0004)
    h1.density, h2.density, h3.density = 1.1, 1.6, 1.8
    return [h1, h2, h3]


def braid():
    """Three thick locks, each over the next; it springs from the back of the crown and falls behind her."""
    n = 101
    t = np.linspace(0, 1, n)
    C, T_ = BRAID.at(t), BRAID.tan(t)
    out = np.zeros((n, 3))                                # the side that looks away from her, carried along the curve without a twist
    o = V(0, 1, 0)
    for i in range(n - 1, -1, -1):
        o = unit(o - T_[i] * (o @ T_[i]))
        out[i] = o
    sd = np.cross(T_, out)
    tf = Tufts(n)
    slim = pchip([0, 0.050, 0.085, 0.17, 0.32, 0.56, 0.88, 1.0], [0.76, 0.76, 1.02, 1.34, 1.38, 1.18, 0.88, 0.60])(t)
    ph = t * BRAID.len / 0.098 * TAU
    for k in range(3):
        a = ph + k * TAU / 3
        P = C + sd * (0.0168 * np.sin(a) * slim)[:, None] + out * (0.0088 * np.sin(2 * a) * slim)[:, None]
        T2 = unit(np.gradient(P, axis=0))
        N = unit(out - T2 * dot(out, T2)[:, None])
        tf.P.append(P), tf.W.append(np.cross(N, T2)), tf.N.append(N)
        tf.rw.append(0.0160 * slim), tf.rn.append(0.0122 * slim)
    p = fur("sanna_braid", "plait_sanna", tf, 1900, h=0.0026, k=0.0014, dirs=[(0, 1, 0.2), (0, -1, -0.2), (1, 0, 0), (-1, 0, 0)])
    e, d = BRAID.at(1.0), unit(BRAID.tan(1.0))
    tf = Tufts(11)
    for i in range(8):
        a = i / 8 * TAU
        o = V(math.cos(a), math.sin(a), 0)
        b = e - d * 0.006
        strand(tf, [b + o * 0.0030, b + o * 0.0110 + d * 0.022, b + o * 0.0120 + d * 0.050, b + o * 0.0040 + d * (0.086 + 0.008 * math.sin(i * 2.1))], 0.0160, 0.0125, o)
    q = fur("sanna_end", "hair_sanna", tf, 300, h=0.0023, k=0.0028, dirs=[(0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0)])
    out_ = [p, q]
    for nm, at_, r_, sq, ln in (("sanna_tie", 1.0, 0.0130, 1.0, 1.0), ("sanna_tie2", 0.050, 0.0290, 0.88, 1.75)):      # wool wound round the end and round the beginning
        c, tn = BRAID.at(at_), unit(BRAID.tan(at_))
        x = V(1, 0, 0)
        y = unit(np.cross(tn, x))
        a = np.linspace(0, TAU, 15)
        pr = np.array([(0.72, 0.0115), (0.97, 0.0095), (1.06, 0.0035), (1.06, -0.0035), (0.97, -0.0095), (0.72, -0.0115)]) * V(r_, ln)
        G = c + np.cos(a)[:, None, None] * x * pr[None, :, 0:1] + np.sin(a)[:, None, None] * y * pr[None, :, 0:1] * sq + tn * pr[None, :, 1:2]
        w = sheet(nm, "tie_sanna", G, c + 0 * G, None, aa=np.repeat(a[:, None], 6, 1), ab=np.repeat(pr[None, :, 1], 15, 0))
        w.mat = "dye"
        out_.append(w)
    return out_


# ---------------------------------------------------------------- goggles

LENS_C, LENS_N, LENS_D = V(0.0392, -0.1290, 1.6405), None, unit(V(0.88, 0.37, 0.35))
LENS_N = unit(np.cross(LENS_D, unit(V(-0.30, 0.10, 1.0) - LENS_D * (V(-0.30, 0.10, 1.0) @ LENS_D))))
LENS_N = LENS_N if LENS_N[1] < 0 else -LENS_N
LENS_U = unit(np.cross(LENS_N, LENS_D))
LENS_U = LENS_U if LENS_U[2] > 0 else -LENS_U


def slit(a, k=1.0):
    """Outline of one lens: long, narrow, pointed towards the temple."""
    c, s = np.cos(a), np.sin(a)
    u = 0.0262 * np.sign(c) * np.abs(c)**0.92
    w = (0.0116 - 0.0034 * (u / 0.0262)) * np.sign(s) * np.abs(s)**0.86
    return LENS_C + k * (u[..., None] * LENS_D + (w + 0.0024 * (u / 0.0262)**2 + 0.0012 * u / 0.0262)[..., None] * LENS_U)


def goggles_sanna(face_):
    n, d, up, c = LENS_N, LENS_D, LENS_U, LENS_C
    mirror = V(-1, 1, 1)
    v = Vol((-0.115, -0.170, 1.600), (0.115, -0.020, 1.690), 0.0024)
    a_, b_ = c - d * 0.0155, c + d * 0.0170 + up * 0.0010
    for s in (V(1, 1, 1), mirror):
        v.add(lambda P: sd_cone(P, (a_ - n * 0.016) * s, (b_ - n * 0.016) * s, 0.0225, 0.0190), 0.004)
        v.add(lambda P: sd_cone(P, (a_ - n * 0.004) * s, (b_ - n * 0.004) * s, 0.0168, 0.0142), 0.006)
        v.add(lambda P: sd_flat(P, (b_ - n * 0.012) * s, V(0.0925, -0.0630, 1.6585) * s, 0.0165, 0.0115, unit(np.cross(V(0.0925, -0.0630, 1.6585) - b_, Z3)) * s, 0.42), 0.010)
        v.add(lambda P: sd_flat(P, (b_ - n * 0.024) * s, V(0.0850, -0.0570, 1.6580) * s, 0.0150, 0.0105, unit(np.cross(V(0.0925, -0.0630, 1.6585) - b_, Z3)) * s, 0.62), 0.006)
    v.add(lambda P: sd_cone(P, V(-0.012, -0.1310, 1.6455), V(0.012, -0.1310, 1.6455), 0.0080, 0.0080), 0.009)

    def before(P, s, off):
        q = [P[k] - ((c + n * off) * s)[k] for k in range(3)]
        return -(q[0] * n[0] * s[0] + q[1] * n[1] + q[2] * n[2])
    a = np.linspace(0, TAU, 73)[:-1]
    for s in (V(1, 1, 1), mirror):
        side = lambda P: np.maximum(before(P, s, 0.0006), -P[0] * s[0] - 0.0)
        v.cut(lambda P: np.maximum(side(P), 0.013 - np.abs(P[0])), 0.002)                               # flat in front, where the rim lies
        A, B = c - d * 0.0150, c + d * 0.0165 + up * 0.0010
        v.cut(lambda P: np.maximum(sd_cone(P, A * s, B * s, 0.0112, 0.0090), before(P, s, -0.0040)), 0.0015)                    # the glass sits in a hole
    v.cut(lambda P: smin(sd_cone(P, V(0, -0.1075, 1.6600), V(0, -0.1390, 1.6090), 0.0085, 0.0098), sd_ell(P, V(0, -0.1445, 1.6010), V(0.0108, 0.0120, 0.0105)), 0.012) - 0.0026, 0.002)      # room for the nose
    v.blur(1)
    q = carve("cupSanna", "cup_sanna", v, 760, dirs=[(0, -1, 0), (1, -0.4, 0), (-1, -0.4, 0), (0, -0.3, 1), (0, -0.3, -1)], even=1.2e-4, cutaway=lambda X: (face_.sample(X) > -0.0030) & (X[:, 1] < 0.0))
    out = [q]
    for nm, s in (("L", V(1, 1, 1)), ("R", mirror)):
        cu = Curve((slit(a, 1.045) + n * 0.0012) * s, closed=True)
        t = np.linspace(0, 1, 29)
        out.append(tube(f"rimSanna{nm}", "steel", cu, t, np.full(29, 0.0024), 5, n * s, 1.0))
        r = np.array([0.0, 0.45, 0.80, 1.0])
        b = np.linspace(0, TAU, 25)
        P = c + (slit(b)[None] - c) * r[:, None, None] + n * (0.0004 + 0.0048 * (1 - r**2))[:, None, None]
        P = P * s
        lx, ly = np.cos(b)[None] * r[:, None], np.sin(b)[None] * r[:, None]
        g = sheet(f"lensSanna{nm}", "glass", P, P - n * s * 0.02, np.stack([lx * 0.026, ly * 0.012], -1), lx=lx, ly=ly)
        if nm == "R":
            g.uv[:, 0] *= -1
        g.uv -= g.uv.min(0)
        g.N = unit((P - (c - n * 0.050) * s).reshape(-1, 3))
        g.mat = "glass"
        out.append(g)
    ph = np.linspace(math.radians(47), math.radians(93), 9)                                              # short straps, buttoned to the band
    prof = [(-0.50, 0.2), (-0.47, 0.85), (-0.34, 1.0), (0.34, 1.0), (0.47, 0.85), (0.50, 0.2)]
    for nm, sg in (("L", 1), ("R", -1)):
        wd = pchip([0, 0.55, 0.88, 1.0], [0.0205, 0.0190, 0.0175, 0.0100])(np.linspace(0, 1, 9))
        lift = pchip([0, 0.2, 0.5, 1.0], [0.0055, 0.0085, 0.0124, 0.0126])(np.linspace(0, 1, 9)) + 0.0056 * gauss(ph, pi / 2 + 0.06, 0.24)
        G = np.stack([head_ring(ph, SIDE(ph) + w * wd, 0.0, HAIR_C, HAIR_R) + np.stack([np.sin(ph), -np.cos(ph), 0 * ph], 1) * (lift + h * 0.0032)[:, None] for w, h in prof], 1)
        G = G * V(sg, 1, 1)
        o = np.stack([sg * np.sin(ph), -np.cos(ph), 0 * ph], 1)
        out.append(sheet(f"strapSanna{nm}", "strap", G, G - o[:, None] * 0.03, None, al=np.repeat(ph[:, None] * 0.12, 6, 1), ac=np.repeat(np.array([[q_[0] for q_ in prof]]), 9, 0)))
        k = math.radians(87)
        at = (head_ring(np.array([k]), np.array([float(SIDE(np.array(k)))]), 0.0206, HAIR_C, HAIR_R)[0]) * V(sg, 1, 1)
        z = unit(V(sg * math.sin(k), -math.cos(k), 0.12))
        x = unit(np.cross(Z3, z))
        y = np.cross(z, x)
        b = np.linspace(0, TAU, 13)
        pr = np.array([(0.0084, -0.003), (0.0088, 0.0016), (0.0070, 0.0034), (0.0046, 0.0026), (0.0, 0.0030)])
        G = at + np.cos(b)[:, None, None] * x * pr[None, :, 0:1] + np.sin(b)[:, None, None] * y * pr[None, :, 0:1] + z * pr[None, :, 1:2]
        out.append(sheet(f"buttonSanna{nm}", "steel", G, at - z * 0.02))
    return out


# ---------------------------------------------------------------- neck-warmer, pulled up tight

TOP = lambda X: 1.5800 + 0.019 * sstep(0.02, 0.080, np.abs(X[:, 0])) + 0.020 * sstep(0.02, 0.10, X[:, 1])


def warmer_tight():
    f = sanna_vol(False)
    b = Vol((-0.150, -0.180, 1.400), (0.150, 0.180, 1.700), 0.0036)
    X = np.stack(np.meshgrid(*[b.lo[k] + b.h * np.arange(b.n[k]) for k in range(3)], indexing="ij"), -1)
    b.D = f.sample(X).astype(np.float32)
    z = [1.420, 1.450, 1.480, 1.510, 1.545, 1.580, 1.640]
    tabs = (pchip(z, [0.106, 0.089, 0.0775, 0.0735, 0.0775, 0.0860, 0.090]), pchip(z, [0.104, 0.098, 0.1010, 0.1160, 0.1245, 0.1240, 0.118]), pchip(z, [0.100, 0.089, 0.0820, 0.0830, 0.0920, 0.1040, 0.112]))
    b.add(lambda P: torso(P, tabs, 1.405, 1.660), 0.012)
    b.add(lambda P: sd_ell(sx(P), V(0.0510, -0.0800, 1.5950), V(0.0300, 0.0300, 0.0270)), 0.030)
    b.blur(3).true()
    s = b.copy()
    s.D = s.D - 0.0055
    P, Q = s.quads()
    P = even_out(P, Q, s, 12)
    T = split_short(P, Q)
    P, T = trim(P, T, TOP(P) - P[:, 2])
    P, T = trim(P, T, P[:, 2] - 1.4260)
    k = pieces(T, len(P))
    P, T = keep_faces(P, T, k == np.bincount(k).argmax())
    R = P.copy()
    d = TOP(P) - P[:, 2]
    ph = np.arctan2(P[:, 0], -P[:, 1])
    lean = P[:, 2] + 0.012 * np.sin(ph + 0.7) + 0.006 * np.sin(2 * ph + 2.0)
    low = sstep(1.560, 1.500, P[:, 2])
    side = np.exp(-((np.abs(ph) - 1.15) / 0.42)**2)                                                      # pulled from the nose to the nape: soft lines over the cheeks
    f_ = 0.0042 * np.sin(lean * TAU / 0.034 + 1.2 * np.sin(1.5 * ph)) * low + 0.0016 * side * np.sin((P[:, 2] - 0.022 * np.abs(ph)) * TAU / 0.021 + 1) * (1 - low) + 0.0011 * Waves(33, 0.06, 3, 10)(P)
    X = P + s.grad(P) * (f_ * sstep(0.0, 0.016, d) - 0.0020 * sstep(0.010, 0.0, d))[:, None]
    face_ = sanna_vol(True, 0.0032).true()                # the upper edge lies on her cheeks, no tent
    for _ in range(3):
        g = np.clip(face_.sample(X) - 0.0032, -0.004, 0.030) * sstep(0.030, 0.002, d) * sstep(1.9, 1.3, np.abs(ph))
        X = X - face_.grad(X) * (0.8 * g)[:, None]
    A = link(T, len(X))
    for _ in range(4):
        X = X + 0.5 * (A @ X - X)
    q = dict(P=X, T=T, N=smooth_normals(X, T), rest=R)
    ang = lambda X: np.arctan2(X[:, 0], -(X[:, 1] + 0.005))
    p = lower("warmerSanna", "warmer_sanna", q, 1500, lambda X, F: (np.zeros(len(F), int), ang(X)[F]), lambda k, X, t: np.stack([(ang(X) + TAU * t) * 0.105, X[:, 2]], 1), even=1.5e-4)
    L, F, _ = p.info["thin"]
    r = lip("warmerSanna_top", "edge_sanna", L, F, lambda X: X[:, 2].mean() > 1.52, 0.0070, 0.012)
    out = [p] + r
    for q in out:
        z = q.attr["rest"][:, 2] if "rest" in q.attr else q.P[:, 2]
        t = sstep(1.485, 1.545, z)[:, None]
        q.W = weigh(q.P, ["Neck", "Head", "Chest"]) * (1 - t) + one("Head", len(q.P)) * t
        q.attr.setdefault("rest", q.P.copy())
        q.mat, q.density = "dye", 0.80
    return out


def swing(P):
    z = [BONES[f"Braid{i}"][0][2] for i in (1, 2, 3)]
    h = P[:, 2]
    w1, w2, hd = sstep(z[1] + 0.035, z[1] - 0.035, h), sstep(z[2] + 0.035, z[2] - 0.035, h), sstep(1.560, 1.640, h)
    U = np.zeros((len(h), len(ORDER)))
    U[:, IX["Head"]] = hd
    U[:, IX["Braid1"]], U[:, IX["Braid2"]], U[:, IX["Braid3"]] = (1 - hd) * (1 - w1), w1 * (1 - w2), w2
    return U


def head_sanna():
    v = sanna_vol()
    s, br, w = skin(v), braid(), warmer_tight()
    W = [p.W for p in w]
    out = on_head([s, headband()] + hair(w[0]) + goggles_sanna(v) + br + w, "Head_Sanna", "sanna")
    for p, a in zip(w, W):
        p.W = a
    for p in br:
        p.W = swing(p.P)
    t = sstep(1.500, 1.560, s.P[:, 2] - 0.25 * s.P[:, 1])[:, None]
    s.W = weigh(s.P, ["Neck", "Head", "Chest"]) * (1 - t) + one("Head", len(s.P)) * t
    return out


# ---------------------------------------------------------------- painters

def p_skin_sanna(q):
    X = q.R
    x, y, z = np.abs(X[:, 0]), X[:, 1], X[:, 2]
    n1, n2, n3 = q.noise(20, 3, 81), q.noise(75, 3, 82), q.noise(260, 2, 83)
    c = ramp(0.55 + 0.12 * n1 + 0.05 * n2, ["cd9372", "e0a987", "eebfa0"])
    red = 0.80 * np.exp(-(((x - 0.058) / 0.024)**2 + ((z - 1.603) / 0.016)**2)) * (y < -0.02)
    red = np.maximum(red, 0.80 * np.exp(-((x / 0.015)**2 + ((z - 1.601) / 0.016)**2 + ((y + 0.150) / 0.024)**2)))
    red = np.maximum(red, 0.6 * sstep(0.094, 0.102, x) * (np.abs(z - 1.618) < 0.04))
    c = lay(c, rgb("cb5b45"), 0.52 * red * (0.86 + 0.22 * n2))
    c = lay(c, rgb("f6cfb2"), 0.35 * np.exp(-((x / 0.0050)**2 + ((z - 1.622) / 0.020)**2)) * (y < -0.11))
    c = lay(c, rgb("5a2a22"), 0.7 * np.exp(-(((x - 0.0060) / 0.0032)**2 + ((y + 0.1360) / 0.0050)**2)) * (z < 1.5930) * sstep(-0.3, -0.7, q.HN[:, 2]))
    c = PT.base_wear(q, c, rgb("f3c8aa"), rgb("9d5b44"), 0.55)
    return c, 0.00008 * n2 + 0.00005 * n3, 0.52 + 0.05 * n1 - 0.08 * red, 0


RED = ["571f12", "8c3a1c", "b9582a", "dd8447"]


def p_hair_sanna(q):
    c, h, r, m = PT.tuft_paint(q, ["6b2b16", "984422", "c0602f", "df8a50"], 17, 33, 0.0011, 0.50)
    return c, h, r - 0.24, 0


def p_brow_sanna(q):
    c, h, r, m = PT.tuft_paint(q, ["5e2614", "8c3f1f", "b3582c", "d27a43"], 5, 35, 0.0006, 0.40, 0.90)
    return c, h, r - 0.20, 0


def p_plait_sanna(q):
    o = nearest_tuft(np.ascontiguousarray(q.HX, np.float64), *q.p.info["tufts"])
    i, t, x, gap = o[:, 0].astype(int), o[:, 1], o[:, 2], o[:, 4]
    s = np.stack([x * 6.0 + i * 7.3, t * 12.0 + i * 3.1, 0 * t], 1)
    n1, n2 = noise(s, 1.0, 2, 41), noise(s * V(2.6, 1.0, 1.0), 1.0, 1, 43)
    c = ramp(0.60 + 0.24 * n1 + 0.16 * n2 - 0.34 * x * x, RED)
    c = lay(c, rgb("32110a"), 0.72 * sstep(0.0042, 0.0, gap))
    return c, 0.0011 * (n1 + 0.6 * n2) - 0.0008 * sstep(0.003, 0.0, gap), np.full(q.n, 0.60), 0


def p_tie_sanna(q):
    b = q.at["ab"]
    s = np.sin((b / 0.0048 + q.at["aa"] / TAU) * TAU)
    return tone(0.80 + 0.17 * s), 0.0008 * s, np.full(q.n, 0.92), 0


def p_band_sanna(q):
    """A row of lozenges, as on the end of the scarf."""
    ph, s, z = q.R.T
    zz = z - BAND(ph) - 0.0022 * np.sin(3 * ph + 0.5)
    N, w, h0 = 100, 0.0079, 0.0071
    u = ph / TAU * N * w
    h, c, _, d = PT.knit(u, zz + 0.31 * h0, w, h0, 0.0016)
    r = np.floor((zz + 0.31 * h0) / h0 + 0.5).astype(int)
    c = np.mod(c + 5, 10) - 5
    e = np.abs(c) + np.abs(r)
    pat = ((e <= 3) & (e != 1)) | ((np.abs(c) == 5) & (np.abs(r) == 0)) | (np.abs(r) == 5) & (np.mod(c, 2) == 1)                       # lozenges as on the scarf
    n = q.noise((3, 14, 40), 3, 261)
    t = np.where(pat, 0.565 + 0.03 * n, 0.955 + 0.045 * n)
    t = t * (1 - 0.38 * sstep(0.40, 1.0, d))
    t = t * (1 - 0.25 * np.clip(-q.cv / 60, 0, 1))
    return tone(t), h, np.full(q.n, 0.94), 0


def p_cup_sanna(q):
    c, h, r = PT.hide(q, "3a2a20", "6b4c36", "1c130e", 113, 0.00012)
    return c, h, r - 0.06, 0


def p_warmer_sanna(q):
    """Her own colour, but deep, with sharp pale zigzags."""
    u = np.arctan2(q.R[:, 0], -(q.R[:, 1] + 0.005)) / TAU * 84 * 0.0084
    v = TOP(q.R) - q.R[:, 2]
    h, cc, _, d = PT.knit(u, -v, 0.0084, 0.0072, 0.0012)
    n, n2 = q.noise(9, 3, 91), q.noise(160, 2, 92)
    c = tone(0.43 + 0.05 * n + 0.05 * n2)
    k = np.floor(v / 0.0072).astype(int)
    zig = np.abs(np.mod(cc, 12) - 6)
    pale = (k >= 2) & (np.mod(k - 2, 8) == 6 - zig)
    c = lay(c, tone(0.97 + 0.03 * n), 0.95 * pale)
    c = lay(c, tone(0.20 + 0 * n), 0.50 * sstep(0.45, 1.0, d))
    return PT.base_wear(q, c, tone(np.array([0.70])), tone(np.array([0.22])), 0.50), h, np.full(q.n, 0.95), 0


def p_edge_sanna(q):
    n = q.noise(160, 2, 92)
    return tone(0.33 + 0.05 * n), 0.0003 * n, np.full(q.n, 0.95), 0


PAINT = dict(skin_sanna=p_skin_sanna, hair_sanna=p_hair_sanna, brow_sanna=p_brow_sanna, plait_sanna=p_plait_sanna, tie_sanna=p_tie_sanna, band_sanna=p_band_sanna, cup_sanna=p_cup_sanna, warmer_sanna=p_warmer_sanna, edge_sanna=p_edge_sanna)
PT.AO_CARE.update(skin_sanna=(0.45, 5), hair_sanna=(0.40, 2), brow_sanna=(0.60, 2), plait_sanna=(0.32, 2), band_sanna=(0.30, 3), warmer_sanna=(0.25, 3))
MINE = dict(Head_Sanna=head_sanna)
CLAY.update(skin_sanna="d9a585", hair_sanna="9c4323", brow_sanna="7d381c", plait_sanna="a04a24", tie_sanna="1f8a5b", band_sanna="1f8a5b", cup_sanna="3a2a20", warmer_sanna="bcbec1", edge_sanna="a3a6ab")

if __name__ == "__main__":
    for n in [a for a in sys.argv[1:] if a in MINE] or list(MINE):
        t = time.time()
        r = MINE[n]()
        keep(n, r)
        print(f"{n:10s} {len(r):3d} parts {sum(len(p.T) for p in r):6d} triangles  {time.time() - t:5.1f} s", flush=True)
        print("    " + ", ".join(f"{p.name} {len(p.T)}" for p in r if not p.share))
