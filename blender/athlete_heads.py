"""What people wear on their heads. One function per person; add a function to HEADS and it goes into the file.

    python athlete_heads.py [Head_You] [Head_Bruno]
"""
from numba import njit
from athlete_body import *

CAP_C, CAP_R = V(0, 0.018, 1.678), V(0.1085, 0.1320, 0.1300)     # a cap that sits on the skull


@njit(cache=True)
def _pairs(U, T, n):
    """Pairs of triangles of one drawing that cover the same texel. U in texels."""
    one_, out = -np.ones((n, n), np.int32), []
    for t in range(len(T)):
        a, b, d = T[t]
        x0, y0, x1, y1, x2, y2 = U[a, 0], U[a, 1], U[b, 0], U[b, 1], U[d, 0], U[d, 1]
        det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(det) < 1e-9:
            continue
        for j in range(max(0, int(min(y0, y1, y2)) - 1), min(n, int(max(y0, y1, y2)) + 2)):
            for i in range(max(0, int(min(x0, x1, x2)) - 1), min(n, int(max(x0, x1, x2)) + 2)):
                px, py = i + 0.5, j + 0.5
                l1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / det
                l2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / det
                if l1 > 1e-4 and l2 > 1e-4 and 1 - l1 - l2 > 1e-4:
                    if one_[j, i] < 0:
                        one_[j, i] = t
                    else:
                        out.append((one_[j, i], t))
    r = np.zeros((len(out), 2), np.int64)
    for k in range(len(out)):
        r[k, 0], r[k, 1] = out[k]
    return r


def untwist(p, rounds=4, ppm=800.0):
    """Where a drawing folds over itself, the part that looks away more becomes a drawing of its own."""
    _, i0, inv = np.unique(p.P, axis=0, return_index=True, return_inverse=True)
    L, N, T = p.P[i0], p.N[i0], inv.ravel()[p.T]
    n = np.cross(L[T[:, 1]] - L[T[:, 0]], L[T[:, 2]] - L[T[:, 0]])
    fn = unit(n)
    Tn, uv, isl, src = p.T, p.uv, p.isl, None
    lab = isl[Tn[:, 0]].astype(int)
    for _ in range(rounds):
        mark, fl = np.zeros(len(T), bool), isl[Tn[:, 0]]
        for c in np.unique(fl):
            f = np.flatnonzero(fl == c)
            if len(f) < 3:
                continue
            u = (uv - uv[Tn[f]].reshape(-1, 2).min(0)) * ppm + 2
            q = _pairs(u.astype(np.float64), Tn[f].astype(np.int64), int(u[Tn[f]].max()) + 4)
            if len(q) < 4:
                continue
            d = fn[f] @ unit(n[f].sum(0))
            mark[f[np.bincount(np.where(d[q[:, 0]] < d[q[:, 1]], q[:, 0], q[:, 1]), minlength=len(f)) > 1]] = True
        if not mark.any():
            break
        for _ in range(2):                                # no single holes in what is taken out
            e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
            fi = np.tile(np.arange(len(T)), 3)
            k = np.lexsort((e[:, 1], e[:, 0]))
            e, fi = e[k], fi[k]
            m = np.flatnonzero((e[1:] == e[:-1]).all(1))
            a, b = fi[m], fi[m + 1]
            s = lab[a] == lab[b]
            mark |= np.bincount(np.r_[a[s], b[s]], np.r_[mark[b[s]], mark[a[s]]].astype(float), len(T)) >= 2
        lab = np.where(mark, lab + lab.max() + 1, lab)
        Tn, uv, isl, src = charts(L, T, lab, relax=True)
        lab = isl[Tn[:, 0]].astype(int)
    if src is not None:
        p.P, p.N, p.T, p.uv, p.isl = L[src], N[src], Tn, uv, isl
    return p


_carve = carve


def carve(*a, **k):
    return untwist(_carve(*a, **k))


def head_ring(ph, z, off=0.0, C=CAP_C, R=CAP_R):
    """A place on the cap shape. ph 0 = front, + = left."""
    ph, z = np.broadcast_arrays(np.asarray(ph, float), np.asarray(z, float))
    k = np.sqrt(np.maximum(1 - ((z - C[2]) / R[2])**2, 0.0))
    return np.stack([(R[0] * k + off) * np.sin(ph), C[1] - (R[1] * k + off) * np.cos(ph), z], -1)


def on_head(parts, node, group):
    for p in parts:
        p.W = one("Head", len(p.P))
        p.node, p.group = node, group
        p.attr.setdefault("rest", p.P.copy())
        if p.high is not None:
            p.high.setdefault("rest", p.high["P"].copy())
    return parts


def ears_apart(bare, also=None, off=0.0034):
    """Extra cuts for carve: the ears get drawings of their own, so that they never lie over the head behind them. bare: the head without ears."""
    def f(c, l):
        l = l if also is None else also(c, l)
        m = (np.abs(c[:, 0]) > 0.070) & (c[:, 1] > -0.030) & (c[:, 1] < 0.075) & (c[:, 2] > 1.565) & (c[:, 2] < 1.690) & (bare.sample(c) > off)
        return np.where(m, 40 + l, l)
    return f


def face(tag, node, warm=True):
    """Skin and neck-warmer as most people wear them. The first head owns the drawing of them, all others share it."""
    out = []
    for n in ["head"] + (["warmer"] if warm else []):
        for p in fetch(n):
            q = p.copy(f"{p.name}_{tag}")
            if tag != "you":
                q.share, q.high = f"{p.name}_you", None
            q.node, q.group = node, "face"
            q.info["hide"] = p.brush == "skin"            # what is worn over the skin for good may be left out
            out.append(q)
    return out


def ring_band(name, brush, section, zc, nu, fine, C=CAP_C, R=CAP_R, bumps=None, wave=None, press=None, follow=0.35):
    """A band round the head. section: closed list of (outwards, up); zc(ph): height of its middle.
    bumps(ph, s) adds relief to the dense mesh only, wave(ph) lifts and lowers it a little."""
    sec = Curve(np.array([(a, b, 0) for a, b in section]), closed=True)

    def make(nu, nv, dense):
        ph, s = np.linspace(0, TAU, nu + 1), np.linspace(0, 1, nv + 1)
        q, t = sec.at(s), sec.tan(s)
        n = np.stack([t[:, 1], -t[:, 0]], 1)
        if (n * (q[:, :2] - q[:, :2].mean(0))).sum() < 0:
            n = -n
        H, S = np.meshgrid(ph, s, indexing="ij")
        b = bumps(H, S, np.broadcast_to(n[None, :, 0], H.shape)) if (bumps is not None and dense) else 0 * H
        r, z = q[None, :, 0] + n[None, :, 0] * b, q[None, :, 1] + n[None, :, 1] * b
        if press is not None:                             # pinched where a strap runs over it
            r = r - press(H, zc(H) + z + (wave(H) if wave else 0)) * np.maximum(n[None, :, 0], 0) * sstep(0, 0.01, r)
        base = head_ring(H, zc(H) + follow * z, 0.0, C, R)            # follow: how closely it leans with the skull
        o = np.stack([np.sin(H), -np.cos(H), 0 * H], -1)
        X = base + o * r[..., None]
        X[..., 2] = zc(H) + z + (wave(H) if wave else 0)
        mid = head_ring(H, zc(H), 0.0, C, R) + o * q[:, 0].mean()
        return X, mid, H, S
    X, mid, H, S = make(nu, len(section) if fine[1] is None else fine[1], False)
    p = sheet(name, brush, X, mid, None)
    p.attr["rest"] = np.stack([H.ravel(), S.ravel(), X[..., 2].ravel()], 1)
    X2, mid2, H2, S2 = make(fine[0], fine[2], True)
    P2, F = X2.reshape(-1, 3), split(grid_faces(fine[0] + 1, fine[2] + 1))
    if (face_normals(P2, F) * (P2[F].mean(1) - mid2.reshape(-1, 3)[F].mean(1))).sum() < 0:
        F = F[:, ::-1]
    p.high = dict(P=P2, T=F, N=smooth_normals(P2, F), rest=np.stack([H2.ravel(), S2.ravel(), X2[..., 2].ravel()], 1), grid=(fine[0] + 1, fine[2] + 1))
    p.attr["gu"], p.attr["gv"] = H.ravel(), S.ravel()
    p.info["at"] = ("gu", TAU, "gv", 1.0)
    return p


def strap(name, brush, zc, a0, width, over, thick=0.0032, nu=34, extra=0.0008):
    """A band that runs from one side of the goggles round the back of the head, tight over whatever is worn there."""
    P, T, b = [], [], 0
    for p in over:
        q = p.high or dict(P=p.P, T=p.T)
        P.append(q["P"])
        T.append(split(q["T"]) + b)
        b += len(q["P"])
    hit = Rays(np.concatenate(P), np.concatenate(T))
    ph = np.linspace(a0, TAU - a0, 121)
    o = np.stack([np.sin(ph), -np.cos(ph), 0 * ph], 1)
    r = []
    for dz in np.linspace(-0.45, 0.45, 5) * width:
        X = V(0, 0.018, 0) + o * 0.30 + Z3 * (zc(ph) + dz)[:, None]
        t, _, d = hit.find(X, o, 0.0, 0.30)
        r.append(np.where(t >= 0, 0.30 - d, 0.08))
    r = np.max(r, 0)
    from scipy import ndimage
    r = ndimage.gaussian_filter1d(ndimage.maximum_filter1d(r, 5, mode="nearest"), 2, mode="nearest")
    c = np.linspace(a0, TAU - a0, nu)
    r = np.interp(c, ph, r) + extra
    o = np.stack([np.sin(c), -np.cos(c), 0 * c], 1)
    prof = [(-0.50, -0.4), (-0.48, 0.75), (-0.36, 1.0), (0.36, 1.0), (0.48, 0.75), (0.50, -0.4)]
    G = np.stack([V(0, 0.018, 0) + o * (r + h * thick)[:, None] + Z3 * (zc(c) + w * width)[:, None] for w, h in prof], 1)
    p = sheet(name, brush, G, G - o[:, None] * 0.03, None, al=np.repeat(c[:, None] * 0.12, 6, 1), ac=np.repeat(np.array([[q[0] for q in prof]]), nu, 0))
    p.info["r"] = (c, r)
    G2 = np.stack([G[:, 5], G[:, 0]], 1)                  # the inner side, only where the strap stands off the temples
    q = []
    for k, i in enumerate((slice(0, 7), slice(nu - 7, nu))):
        q.append(sheet(f"{name}_in{k}", brush, G2[i], G2[i] + o[i][:, None] * 0.03, None, al=np.repeat(c[i][:, None] * 0.12, 2, 1), ac=np.repeat(np.array([[0.30, -0.30]]), 7, 0)))
        q[-1].density = 0.5
    p.info["inner"] = q
    return p


# ---------------------------------------------------------------- goggles

def disc(P, c, n, r):
    """Everything in front of the round plate at c that looks along n."""
    d = [P[i] - c[i] for i in range(3)]
    t = d[0] * n[0] + d[1] * n[1] + d[2] * n[2]
    return np.maximum(np.sqrt(np.maximum(d[0]**2 + d[1]**2 + d[2]**2 - t * t, 0)) - r, -t)


def goggles(tag, c, n, R, rim, cup, depth, brass, wing=None, dome=0.0055, bridge=0.0075, fine=1.0):
    """Leather cups with metal rims and dark glass. c: middle of the left rim, n: where it looks, R: its radius."""
    n = unit(n)
    k = V(-1, 1, 1)
    hv = head_vol(True)
    v = Vol((-0.115, -0.185, c[2] - R - 0.030), (0.115, -0.010, c[2] + R + 0.030), 0.0026)
    for s in (V(1, 1, 1), k):
        v.add(lambda P: sd_cone(P, (c - n * depth) * s, (c - n * 0.0055) * s, R + cup, R + 0.0030), 0.004)
    if wing is not None:
        v.add(lambda P: sd_flat((np.abs(P[0]), P[1], P[2]), c + V(R * 0.55, 0.012, 0), wing, R * 0.70, 0.0125, unit(np.cross(wing - c, Z3)), 0.36), 0.010)
        v.add(lambda P: sd_flat((np.abs(P[0]), P[1], P[2]), c + V(R * 0.40, 0.024, 0), wing + V(-0.0085, 0.006, 0), R * 0.62, 0.0108, unit(np.cross(wing - c, Z3)), 0.62), 0.006)     # padding against the temple, no gap to look through
    v.add(lambda P: sd_cone(P, V(-0.010, c[1] + 0.0015, c[2] + R * 0.28), V(0.010, c[1] + 0.0015, c[2] + R * 0.28), bridge, bridge), 0.010)
    w = Waves(31, 0.03, 3, 9)
    X = np.stack(np.broadcast_arrays(*v.box(v.lo, v.lo + v.h * (v.n - 1))[1]), -1)
    v.D -= (0.0010 * w(X.reshape(-1, 3)).reshape(v.D.shape)).astype(np.float32)
    for s in (V(1, 1, 1), k):                             # the rims lie on top, no leather runs over them
        v.cut(lambda P: disc(P, (c + n * 0.0002) * s, n * s, R + rim + 0.0010), 0.001)
    for s in (V(1, 1, 1), k):                             # the glass sits in a hole
        v.cut(lambda P: sd_cone(P, (c - n * 0.004) * s, (c + n * 0.05) * s, R - 0.001, R - 0.001), 0.002)
    v.blur(1)
    q = carve("cup" + tag, "cup", v, 760, dirs=[(0, -1, 0), (1, -0.4, 0), (-1, -0.4, 0), (0, -0.3, 1), (0, -0.3, -1)], even=1.5e-4, cutaway=lambda X: (hv.sample(X) > -0.0030) & (X[:, 1] < 0.0))
    out = [q]
    x = unit(np.cross(Z3, n))
    y = np.cross(n, x)
    for nm, s in (("L", V(1, 1, 1)), ("R", k)):
        a = np.linspace(0, TAU, 25)[:-1]
        cu = Curve((c + n * 0.0012 + np.cos(a)[:, None] * x * R + np.sin(a)[:, None] * y * R) * s, closed=True)
        t = np.linspace(0, 1, int(20 * fine) + 1)
        out.append(tube(f"rim{tag}{nm}", "brass" if brass else "steel", cu, t, np.full(len(t), rim), 6, n * s, 1.0))
        r = np.array([0.0, 0.34, 0.66, 0.90, 1.0]) * (R - rim * 0.35)
        a = np.linspace(0, TAU, int(18 * fine) + 1)
        P = c + n * (0.0005 + dome * (1 - (r / R)**2))[:, None, None] + np.cos(a)[None, :, None] * x * r[:, None, None] + np.sin(a)[None, :, None] * y * r[:, None, None]
        P = P * s
        g = sheet(f"lens{tag}{nm}", "glass", P, P - n * s * 0.02, np.stack([np.cos(a)[None] * r[:, None], np.sin(a)[None] * r[:, None]], -1), lx=np.cos(a)[None] * r[:, None] / R, ly=np.sin(a)[None] * r[:, None] / R)
        if nm == "R":
            g.uv[:, 0] *= -1
        g.uv -= g.uv.min(0)
        g.N = unit((P - (c - n * R * 1.6) * s).reshape(-1, 3))
        g.mat = "glass"
        g.density = 0.8
        out.append(g)
    return out


# ---------------------------------------------------------------- you

def head_you():
    C, R = V(0, 0.024, 1.684), V(0.1110, 0.1360, 0.1480)
    skull = Vol((-0.17, -0.18, 1.62), (0.17, 0.22, 1.88), 0.004)
    skull.add(lambda P: sd_ell(P, CAP_C, CAP_R - 0.004)).true()
    s = Vol((-0.17, -0.18, 1.62), (0.17, 0.22, 1.88), 0.004)
    s.add(lambda P: sd_ell(P, C, R))
    P, Q = s.quads()
    P = even_out(P, Q, s, 8)
    T = split_short(P, Q)
    base = 1.689 + 0.028 * np.cos(np.arctan2(P[:, 0], -P[:, 1]))
    P, T, base = trim(P, T, P[:, 2] - base, base)
    rest = P.copy()
    h = P[:, 2] - base
    pin = h < 0.012
    P = P - s.grad(P) * (0.0055 * sstep(0.034, 0.010, h))[:, None]
    ph = np.arctan2(P[:, 0], -(P[:, 1] - 0.02))
    X = P + s.grad(P) * (0.0040 * Waves(12, 0.085, 3, 10)(P))[:, None]
    X = X + sstep(0.03, 0.14, h)[:, None] * V(0.005, 0.012, -0.004)                       # it leans back a little
    X = drape(X, T, skull, pin, (1.16, 1.07), Z3, 0.0040, 0.012 + 0.026 * sstep(0.03, 0.12, h), 0.3, 0.0, 800, 1 / 200, grav=(0, 0.10, -0.55), bend=0.26, squeeze=0.6, leash=0.06)
    A = link(T, len(X))
    for _ in range(4):
        X = X + 0.5 * np.where(pin, 0, 1)[:, None] * (A @ X - X)
    q = dict(P=X, T=T, N=smooth_normals(X, T), rest=rest)
    a = lambda X: np.arctan2(X[:, 0], -(X[:, 1] - 0.02))
    dome = lower("cap", "cap", q, 1500, lambda X, F: ((a(X[F].mean(1)) > 0).astype(int), None), lambda k, X, t: None, even=2e-4)
    zc = lambda ph: 1.6920 + 0.0280 * np.cos(ph)
    zs = lambda ph: 1.6440 + 0.030 * sstep(0.75, 2.6, np.minimum(ph, TAU - ph))
    press = lambda H, z: 0.0055 * bump(z - zs(H), 0, 0.022) * sstep(0.8, 1.2, np.minimum(H, TAU - H))
    sec = [(0.0010, -0.0255), (0.0085, -0.0300), (0.0150, -0.0245), (0.0175, -0.0080), (0.0170, 0.0100), (0.0155, 0.0235), (0.0100, 0.0290), (0.0030, 0.0265), (-0.0020, 0.0150), (-0.0020, -0.0130)]
    rib = lambda H, S, n: (0.0026 * np.abs(np.cos(23 * H + 0.35 * np.sin(5 * H)))**0.7 - 0.0010) * sstep(-0.3, 0.35, n)
    brim = ring_band("brim", "brim", sec, zc, 46, (368, 12, 72), bumps=rib, wave=lambda H: 0.0032 * np.sin(2 * H + 0.8) + 0.0020 * np.sin(5 * H + 2), press=press)
    brim.mat = "dye"
    c, n = V(0.0385, -0.1365, 1.6430), V(0.30, -0.95, 0.02)
    g = goggles("You", c, n, 0.0335, 0.0040, 0.0070, 0.030, False, wing=V(0.0890, -0.0620, 1.6440))
    H = fetch("head")
    st = strap("strapYou", "strap", zs, math.radians(49), 0.0230, H + [dome, brim])
    b = []
    cc, rr = st.info["r"]                                 # buckle at the back
    f = lambda da, dz, l: V(0, 0.018, 0) + np.interp(pi + da, cc, rr) * V(math.sin(pi + da), -math.cos(pi + da), 0) + V(0, 0, 1) * (float(zs(np.array(pi))) + dz) + V(0, 1, 0) * l
    path = [(-0.055, -0.013), (0.055, -0.013), (0.062, -0.008), (0.062, 0.008), (0.055, 0.013), (-0.055, 0.013), (-0.062, 0.008), (-0.062, -0.008)]
    cu = Curve(np.array([f(x + 0.10, z * 1.12, 0.0052) for x, z in path]), closed=True)
    b.append(tube("strapYou_buckle", "steel", cu, np.linspace(0, 1, 17), np.full(17, 0.0022), 5, V(0, 1, 0)))
    return on_head([dome, brim] + g + [st] + st.info.pop("inner") + b, "Head_You", "you") + face("you", "Head_You")


# ---------------------------------------------------------------- Bruno

def lock(tf, r, base, flow, up, L, W, H, lift, curl, lean, sbend=0.0, part=0.17):
    """A tuft that splits into three thin wavy locks."""
    flow, up = unit(np.asarray(flow, float)), np.asarray(up, float)
    sd = unit(np.cross(unit(up - flow * (up @ flow)), flow))
    for k in (-1, 0, 1):
        j = r.uniform(-1, 1, 5)
        tf.add(base + sd * k * W * 0.27, flow + sd * (k * part + 0.07 * j[0]), up, L * (1 - 0.13 * abs(k) + 0.15 * j[1]), W * (0.60 + 0.08 * j[2]), H * (0.86 - 0.10 * abs(k)), lift + 0.02 * j[3], curl + 0.05 * j[3] - 0.02 * abs(k), lean + 0.09 * k + 0.10 * j[4], sbend + 0.10 * j[0])


def fur(name, brush, tf, target, h=0.0030, k=0.006, core=None, lo=None, hi=None, hide=None, dirs=None, iso=0.0):
    v = tf.volume(h, k, lo=lo, hi=hi)
    if core:
        v.add(core, 0.010)
    v.blur(1)
    p = carve(name, brush, v, target, dirs=dirs, even=2.5e-4, cutaway=hide)
    p.info["tufts"] = tf.arrays()
    return p


def head_bruno():
    r = np.random.default_rng(5)
    C, R = V(0, 0.018, 1.682), V(0.1120, 0.1360, 0.1270)
    v = Vol((-0.15, -0.16, 1.66), (0.15, 0.20, 1.84), 0.0032)

    def crown(P):
        x, y, z = P
        ph = np.arctan2(x, -(y - C[1]))
        s = np.abs(np.sin(2 * ph))                        # four panels
        up = sstep(1.70, 1.80, z)
        rr = np.hypot(x, y - C[1])
        e = sd_ell(P, C, R)
        puff = 0.0075 * (1 - np.exp(-(s * rr / 0.020)**2)) * sstep(0.004, 0.030, rr) - 0.0015
        wr = 0.0016 * np.sin(z * 190 + 3 * np.sin(2 * ph + 1)) * gauss(z, 1.748, 0.018)
        return e - puff * up - wr
    v.add(crown)
    v.blur(1)
    dome = carve("bruno_dome", "felt", v, 800, dirs=[(1, -1, 0.7), (-1, -1, 0.7), (1, 1, 0.7), (-1, 1, 0.7)], even=2e-4, cutaway=lambda c: c[:, 2] > 1.698)
    dome.info["C"] = C
    but = sheet("bruno_button", "felt", *(lambda a, rr: (C + V(0, 0, R[2] - 0.0020) + np.stack([np.cos(a)[None] * rr[:, None], np.sin(a)[None] * rr[:, None], np.repeat((0.0058 * np.sqrt(np.maximum(1 - (rr / 0.0125)**2, 0)))[:, None], len(a), 1)], -1), C + V(0, 0, R[2] - 0.02)))(np.linspace(0, TAU, 11), np.array([0, 0.005, 0.0095, 0.0125])))
    zb = lambda ph: 1.7440 + 0.004 * np.cos(ph)
    band = ring_band("bruno_band", "band", [(0.0000, -0.0150), (0.0060, -0.0145), (0.0078, -0.006), (0.0078, 0.006), (0.0060, 0.0145), (0.0000, 0.0150)], zb, 34, (240, 6, 24), C=C, R=R + 0.002)
    band.mat = "dye"
    # fur round the forehead, turned up
    tf = Tufts()
    rise = lambda ph: -0.002 + 0.023 * math.cos(ph) + 0.005 * math.exp(-(wrap(ph) / 0.6)**2)
    rows = [(1.6610, 38, 0.036, 0.0205, 0.0140, 0.0085, -0.42), (1.6665, 40, 0.046, 0.0205, 0.0150, 0.0150, -0.26), (1.6750, 42, 0.053, 0.0205, 0.0155, 0.0180, -0.08), (1.6840, 42, 0.053, 0.0205, 0.0155, 0.0180, 0.24), (1.6930, 40, 0.050, 0.0205, 0.0150, 0.0150, 0.56), (1.7000, 38, 0.042, 0.0205, 0.0140, 0.0085, 0.80)]
    for row, (z0, n, L, W, H_, out, tilt) in enumerate(rows):
        for i in range(n):                                # the nap runs one way round, as on a sewn strip, in soft waves
            j = r.uniform(-1, 1, 8)
            ph = (i + 0.5 * (row % 2) + 0.42 * j[0]) / n * TAU
            z = z0 + rise(ph) + 0.0040 * j[1]
            o = V(math.sin(ph), -math.cos(ph), 0)
            b = head_ring(ph, z, out - 0.0040, C, R)
            sw = 0.34 * math.sin(5 * ph + 0.6 + 0.5 * row) + 0.22 * math.sin(11 * ph + 2 - 0.7 * row)
            f = Z3 * (tilt + 0.75 * sw + 0.20 * j[2]) + o * (0.10 + 0.13 * j[7]) + np.cross(Z3, o) * 0.86
            lock(tf, r, b, f, o, L * (1 + 0.30 * j[4]), W * (1 + 0.22 * j[5]), H_, 0.06, -0.04 + 0.07 * j[7], 0.22 * j[6], 0.12 * j[2])
    bandfur = fur("bruno_fur", "fur", tf, 2300, h=0.0022, k=0.003, core=lambda P: sd_torus(P, V(0, C[1], 1.681), np.stack([V(1, 0, 0), V(0, 0.987, -0.160), V(0, 0.160, 0.987)]), 0.1165, 0.1405, 0.0215), lo=(-0.17, -0.18, 1.620), hi=(0.17, 0.21, 1.775),
                  hide=lambda c: np.hypot(c[:, 0] / 0.1120, (c[:, 1] - C[1]) / 0.1360) > 1.0, dirs=[(math.sin(a), -math.cos(a), 0.15) for a in np.arange(6) * TAU / 6])
    # flaps over the ears, leather outside, fur at the edges
    out = [dome, but, band, bandfur]
    flapc = Curve([V(0.1140, 0.012, 1.690), V(0.1165, 0.010, 1.645), V(0.1195, 0.005, 1.605), V(0.1225, -0.002, 1.570)])
    wide = pchip([0, 0.4, 0.75, 1.0], [0.0430, 0.0420, 0.0360, 0.0270])

    def flap_shape(P):
        X = (np.abs(P[0]), P[1], P[2])
        best = None
        for a in np.linspace(0, 0.8, 5):
            d = sd_flat(X, flapc.at(a), flapc.at(a + 0.2), float(wide(a)), float(wide(a + 0.2)), V(1, 0.12, 0.08), 0.20)
            best = d if best is None else smin(best, d, 0.010)
        return best
    v = Vol((0.080, -0.075, 1.500), (0.160, 0.095, 1.720), 0.0028)
    v.add(flap_shape)
    v.push(lambda P: 0.0012 * np.sin(P[2] * 210 + P[1] * 60) * gauss(P[2], 1.655, 0.02))
    v.blur(1)
    fl = carve("bruno_flapL", "flap", v, 380, dirs=[(1, 0, 0), (-1, 0, 0), (0, -1, 0), (0, 1, 0)], even=2e-4, cutaway=lambda c: c[:, 2] < 1.700)
    tf = Tufts()
    m = 44
    for i in range(m):                                    # round the rim: down the front, along the bottom, up the back
        j = r.uniform(-1, 1, 6)
        u = (i + 0.5 + 0.12 * j[5]) / m
        if u < 0.34:
            t, sd, dn = u / 0.34 * 0.92, -1.0, 0.0
        elif u > 0.66:
            t, sd, dn = (1 - u) / 0.34 * 0.92, 1.0, 0.0
        else:
            a = (u - 0.34) / 0.32 * pi
            t, sd, dn = 0.92, -math.cos(a), math.sin(a)
        c, w = flapc.at(t), float(wide(t))
        b = c + V(-0.0045, sd * w * 0.93, -dn * w * 0.93)
        d = V(0.20 + 0.20 * j[0], sd * 0.9 + 0.2 * j[4], -0.62 - 0.75 * dn + 0.25 * j[3])
        lock(tf, r, b - unit(d) * 0.012, d, V(1, 0, 0), 0.038 * (1 + 0.28 * j[1]), 0.0180 * (1 + 0.20 * j[2]), 0.0145, 0.08, -0.05 + 0.10 * j[3], 0.26 * j[4])
    ff = fur("bruno_flapfurL", "fur", tf, 720, h=0.0024, k=0.003, dirs=[(1, 0, 0), (-1, 0, 0), (0, -1, 0), (0, 1, 0), (0, 0, -1)])
    out += [fl, ff]
    out += [fl.mirror("bruno_flapR", SWAP) if False else mirror_head(fl, "bruno_flapR"), mirror_head(ff, "bruno_flapfurR")]
    # moustache over the neck-warmer
    tf = Tufts(13)
    tip = V(0.0730, -0.1140, 1.5385)                      # every strand of one side ends at the same place, which turns up a little
    for sg in (1, -1):
        for x, y, z, W, H_, li, tx, tz in [(0.004, -0.1465, 1.5810, 0.034, 0.028, 0.26, 0.000, 0.001), (0.004, -0.1500, 1.5690, 0.036, 0.030, 0.12, -0.002, -0.001), (0.010, -0.1500, 1.5760, 0.032, 0.026, 0.24, 0.002, 0.002), (0.002, -0.1470, 1.5600, 0.031, 0.026, -0.10, -0.006, -0.002)]:
            m_ = V(sg, 1, 1)
            a_, e_ = V(x, y, z), tip + V(tx, 0, tz)
            up = unit(V(0.25, -1, 0.15))
            f = unit(e_ - a_)
            sd = np.cross(unit(up - f * (up @ f)), f)
            L = float(np.linalg.norm(e_ - a_))
            cu = Curve([a_, a_ + (e_ - a_) * 0.35 + V(0.004, -0.004, li * 0.030), a_ + (e_ - a_) * 0.72 + V(0.002, -0.003, li * 0.012 - 0.006), e_, e_ + V(0.0090, 0.003, 0.0060), e_ + V(0.0125, 0.005, 0.0150)])
            t = np.linspace(0, 1, 13)
            P = cu.at(t) * m_
            T_ = unit(np.gradient(P, axis=0))
            Nd = unit(up * m_ - T_ * (T_ @ (up * m_))[:, None])
            tf.P.append(P), tf.W.append(np.cross(Nd, T_)), tf.N.append(Nd)
            g = pchip([0, 0.12, 0.36, 0.62, 0.82, 1.0], [0.72, 0.92, 1.0, 0.78, 0.42, 0.06])(t)
            tf.rw.append(np.maximum(g * W / 2, 0.0018)), tf.rn.append(np.maximum(g * H_ / 2, 0.0016))
    mo = fur("bruno_moustache", "beard", tf, 640, h=0.0022, k=0.005, dirs=[(0, -1, 0.1), (0, -0.3, -1), (0, -0.3, 1), (1, 0, 0), (-1, 0, 0)], hide=lambda c: c[:, 1] < -0.118)
    mo.density = 1.3
    # small round goggles
    c, n = V(0.0355, -0.1320, 1.6420), V(0.26, -0.96, 0.0)
    g = goggles("Bruno", c, n, 0.0245, 0.0044, 0.0060, 0.026, True, wing=V(0.0880, -0.0640, 1.6430), dome=0.0050, bridge=0.0050)
    H = fetch("head")
    zs = lambda ph: 1.6430 + 0.020 * sstep(0.75, 1.5, np.minimum(ph, TAU - ph))
    st = strap("strapBruno", "strap", zs, math.radians(49), 0.0170, H, nu=30)
    return on_head(out + [mo] + g + [st] + st.info.pop("inner"), "Head_Bruno", "bruno") + face("bruno", "Head_Bruno")


def mirror_head(p, name):
    p.W = one("Head", len(p.P))
    p.attr.setdefault("rest", p.P.copy())
    q = p.mirror(name, SWAP)
    q.info["mirrored"] = True
    return q


HEADS = dict(Head_You=head_you, Head_Bruno=head_bruno)
CLAY.update(cap="cdbf9f", brim="6b8fe0", cup="6a4a30", steel="8a9099", brass="b08a4a", glass="26323d", strap="4a3626", felt="5d4433", band="e8741c", fur="d9cbb0", flap="6a4a30", beard="6b4226")

if __name__ == "__main__":
    for n in sys.argv[1:] or list(HEADS):
        t = time.time()
        r = HEADS[n]()
        keep(n, r)
        print(f"{n:10s} {len(r):3d} parts {sum(len(p.T) for p in r):6d} triangles  {time.time() - t:5.1f} s", flush=True)
