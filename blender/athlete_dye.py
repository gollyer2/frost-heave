"""What carries the dye: mitts and scarf.

    python athlete_dye.py [mitts] [scarf]
"""
from scipy import ndimage
from athlete_body import *

# ---------------------------------------------------------------- mitts. Hand space: x to the thumb, y along the hand, z out of the back


def mitt_vol(h=0.0032):
    v = Vol((-0.110, -0.075, -0.095), (0.150, 0.262, 0.085), h)
    tilt = lambda a: np.stack([V(1, 0, 0), V(0, math.cos(a), -math.sin(a)), V(0, math.sin(a), math.cos(a))])
    v.add(lambda P: sd_cone(P, V(0, -0.060, 0), V(0, 0.020, 0), 0.050, 0.056))
    v.add(lambda P: sd_box(P, V(-0.008, 0.078, -0.002), (0.0690, 0.064, 0.0460), 0.043), 0.035)
    v.add(lambda P: sd_box(P, V(-0.009, 0.152, -0.010), (0.0735, 0.0660, 0.0405), 0.0400, tilt(0.17)), 0.022)
    v.add(lambda P: sd_ell(P, V(-0.009, 0.190, -0.017), V(0.0640, 0.0480, 0.0370)), 0.030)
    v.add(lambda P: sd_cone(P, V(0.026, 0.030, -0.010), V(0.070, 0.070, -0.024), 0.0400, 0.0370), 0.030)              # thumb
    v.add(lambda P: sd_cone(P, V(0.070, 0.070, -0.024), V(0.096, 0.108, -0.034), 0.0370, 0.0305), 0.012)
    v.add(lambda P: sd_ell(P, V(-0.022, 0.044, -0.036), V(0.0440, 0.0400, 0.0200)), 0.018)                            # pads of the palm
    v.add(lambda P: sd_ell(P, V(-0.009, 0.158, -0.046), V(0.0560, 0.0480, 0.0140)), 0.018)
    v.add(lambda P: sd_ell(P, V(0.040, 0.050, -0.034), V(0.0300, 0.0360, 0.0190)), 0.016)

    def crease(P):
        x, y, z = P
        pal = sstep(0.0, -0.025, z)
        c = 0.0052 * gauss(y, 0.103 + 0.10 * np.maximum(x, 0) + 0.004 * np.sin(x * 40), 0.0080) * pal * sstep(0.072, 0.050, np.abs(x + 0.008))
        c = c + 0.0040 * gauss(np.hypot(x - 0.034, (y - 0.052)), 0.052, 0.0070) * pal * sstep(0.02, 0.05, y) * sstep(0.055, 0.02, x)
        b = (1 - pal)                                                                                              # soft folds over the knuckles and at the wrist
        c = c + 0.0026 * b * (gauss(y, 0.112 + 0.004 * np.sin(x * 50 + 1), 0.0075) + 0.8 * gauss(y, 0.136 + 0.005 * np.sin(x * 38 + 3), 0.0070)) * sstep(0.080, 0.050, np.abs(x + 0.008))
        c = c + 0.0028 * (gauss(y, 0.016 + 0.005 * np.sin(x * 45 + z * 30), 0.0060) + 0.7 * gauss(y, 0.036 + 0.006 * np.sin(x * 36 + 2 - z * 30), 0.0060))
        return -c
    v.push(crease)
    return v.blur(2).true()


def mitts():
    v = mitt_vol()
    P, Q = v.quads()
    P = even_out(P, Q, v, 10)
    T = split_short(P, Q)
    P, T = trim(P, T, P[:, 1] + 0.055)
    R = P.copy()
    pin = P[:, 1] < -0.045
    w = Waves(5, 0.050, 3, 12)
    X = drape(P + v.grad(P) * (0.0016 * w(P))[:, None], T, v, pin, (1.045, 1.015), V(0, 1, 0), -0.0060, 0.0050, 0.3, 14.0, 420, 1 / 200, grav=(0, 0, 0), bend=0.30, squeeze=0.6, leash=0.02)
    A = link(T, len(X))
    for _ in range(3):
        X = X + 0.5 * (A @ X - X)
    q = dict(P=X, T=T, N=smooth_normals(X, T), rest=R)

    def label(X, F):
        fn = unit(face_normals(X, F))
        c = X[F].mean(1)
        a, b = V(0.022, 0.030, -0.010), V(0.098, 0.108, -0.034)
        t = np.clip((c - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        near = np.linalg.norm(c - a - (b - a) * t[:, None], axis=1)
        d = np.stack([fn @ unit(V(0.16, 0, 1)), fn @ unit(V(-0.16, 0, -1))], 1)
        from scipy import sparse
        A = by_side(X, F, [(0.12, 0, 1), (-0.12, 0, -1)], 10)
        thumb = (near < 0.0435) & (t > 0.52) & (c[:, 0] > 0.058)
        return np.where(thumb, 2 + A, A), None
    p = lower("mittL", "mitt", q, 1500, label, lambda k, X, t: None, 1 + 1.5 * bump(R[:, 1], 0.10, 0.05), even=2e-4)
    H = p.attr["rest"]
    p.attr["knit"] = align(p, H[:, 1])
    # weights in hand space
    x, y, z = H.T
    a, b = V(0.036, 0.036, -0.012), V(0.098, 0.108, -0.034)
    t = np.clip((H - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
    r = np.linalg.norm(H - a - (b - a) * t[:, None], axis=1)
    th = sstep(0.056, 0.036, r) * sstep(0.10, 0.60, t) * sstep(0.044, 0.070, x + 0.15 * (y - 0.05))
    fi = sstep(0.074, 0.134, y) * (1 - th)
    lo = 1 - sstep(-0.112, 0.004, y)
    W = np.zeros((len(H), len(ORDER)))
    W[:, IX["ThumbL"]], W[:, IX["FingersL"]], W[:, IX["LowerArmL"]] = th, fi, lo
    W[:, IX["HandL"]] = np.maximum(1 - th - fi - lo, 0)
    p.W = W
    # the turned cuff
    prof = Curve([V(.0545, -.072, 0), V(.0600, -.104, 0), V(.0745, -.1120, 0), V(.0825, -.1010, 0), V(.0825, -.080, 0), V(.0790, -.050, 0), V(.0750, -.018, 0), V(.0685, -.0035, 0), V(.0580, -.0060, 0), V(.0540, -.016, 0)])

    def cuff(nu, nv):
        th, s = np.linspace(0, TAU, nu + 1), np.linspace(0, 1, nv)
        c = prof.at(s)
        T, S = np.meshgrid(th, s, indexing="ij")
        soft = np.sin(pi * S)
        r = c[None, :, 0] + soft * (0.0028 * np.sin(2 * T + 0.4) + 0.0020 * np.sin(3 * T + 2.4) + 0.0010 * np.sin(7 * T + 1))
        r = r + (0.0021 * soft * sstep(0.1, 0.3, S) * np.abs(np.cos(15 * T))**0.8 if nu > 100 else 0.0011 * soft)
        yy = c[None, :, 1] + soft * (0.0030 * np.sin(2 * T + 2.0) + 0.0018 * np.sin(5 * T))
        sq = lambda t: (np.abs(np.cos(t))**2.4 + np.abs(np.sin(t))**2.4)**(-1 / 2.4)
        return np.stack([r * sq(T) * np.cos(T) * 1.02, yy, r * sq(T) * np.sin(T) * 0.94], -1), T, S

    def facing(X, T):
        mid = X * V(0, 0, 0) + V(0, -0.055, 0)
        n = unit(X * V(1, 0, 1)) * 0.0685 + V(0, -0.055, 0) * V(0, 1, 0) + (X * V(0, 1, 0) - V(0, -0.055, 0)) * 0.8
        return (smooth_normals(X, T) * (X - n)).sum()
    G, T_, S_ = cuff(26, 11)
    c = sheet("cuffL", "cuff", G, None, None, a=T_, sv=S_)
    if facing(c.P, c.T) < 0:
        c.T, c.uv = c.T[:, ::-1].copy(), c.uv * V(-1, 1) - (c.uv * V(-1, 1)).min(0)
    G2, T2, S2 = cuff(300, 64)
    X2, F2 = G2.reshape(-1, 3), split(grid_faces(301, 64))
    if facing(X2, F2) < 0:
        F2 = F2[:, ::-1]
    c.high = dict(P=X2, T=F2, N=smooth_normals(X2, F2), rest=np.stack([T2.ravel(), S2.ravel(), X2[:, 1]], 1), grid=(301, 64))
    c.info["at"] = ("a", TAU, "sv", 1.0)
    c.attr["rest"] = np.stack([T_.ravel(), S_.ravel(), c.P[:, 1]], 1)
    s = sstep(-0.112, 0.004, c.P[:, 1])[:, None]
    c.W = one("LowerArmL", len(c.P)) * (1 - s) + one("HandL", len(c.P)) * s
    out = [p, c]
    M, W0 = K.hand_axes("L")
    for q in out:
        q.move(M, W0)
        q.node, q.mat, q.group = "Mitts", "dye", "mitts"
    r = [q.mirror(q.name.replace("L", "R"), SWAP) for q in out]
    return out + r


# ---------------------------------------------------------------- scarf: twice round the neck, one long tail down the back

def _wrap_path():
    """Centre line of the two turns: starts where the tail leaves, at the back left, and climbs."""
    a = np.linspace(0, 1, 26)
    ph = math.radians(150) - a * math.radians(716)                                       # 0 = front, + = left; runs left, front, right, back
    up = sstep(0.42, 0.62, a)
    rx_, ry_ = mix(0.142, 0.126, up), mix(0.146, 0.129, up)
    z = mix(1.4460, 1.4900, up) + 0.0085 * np.cos(ph + 2.9) - 0.006 * np.cos(ph) + 0.0035 * np.sin(2.2 * ph + 1)
    z = z + mix(0.034, 0.018, up) * np.sin(ph)**2                                          # over the shoulders
    x = np.sin(ph) * (rx_ + 0.004 * np.sin(3 * ph + 1))
    y = 0.006 - np.cos(ph) * (ry_ + 0.003 * np.sin(2 * ph))
    z = z - 0.012 * sstep(0.10, 0.0, a) - 0.016 * sstep(0.93, 1.0, a)                     # both ends dive under
    k = 1 - 0.13 * sstep(0.08, 0.0, a) - 0.16 * sstep(0.92, 1.0, a)
    # lie on the jacket, not in it
    q = CL.load("jacket")
    m = q["P"][:, 2] > 1.38
    m = m[q["T"]].all(1) & (q["N"][q["T"]][:, :, 2].mean(1) > 0.05)
    hit = Rays(q["P"], q["T"][m])
    P = np.stack([x * k, y * k, z], 1)
    o = unit(P * V(1, 1, 0))
    top = np.full(len(P), 0.0)
    for d in (-0.012, 0.0, 0.012, 0.024):
        X = P * V(1, 1, 0) + o * d + V(0, 0, 1.75)
        t, _, l = hit.find(X, np.tile(Z3, (len(X), 1)), 0.0, 0.5)
        top = np.maximum(top, np.where(t >= 0, 1.75 - l - 0.25 * max(d, 0), 0))
    need = np.where(top > 0, top + 0.0265, 0)
    lift = np.maximum(need - z, 0) * sstep(0.02, 0.10, a)
    for _ in range(2):
        lift = np.convolve(np.pad(lift, 1, mode="edge"), [0.25, 0.5, 0.25], "valid")
    lift = np.maximum(lift, np.where(a < 0.5, 0, 0.6 * np.interp((a - 0.503), a, lift)))       # the upper turn lies on the lower one
    P[:, 2] += lift
    return Curve(P)


def in_pieces(p, s, n):
    """Cut a long strip into n charts so that it packs well; s runs 0..1 along it."""
    f = np.minimum((s[p.T].mean(1) * n).astype(int), n - 1)
    key = f[:, None] * len(p.P) + p.T
    u, inv = np.unique(key.ravel(), return_inverse=True)
    src = u % len(p.P)
    q = Part(p.name, p.brush, p.P[src], inv.reshape(-1, 3), p.uv[src], u // len(p.P), **{k: v[src] for k, v in p.attr.items()})
    q.N = p.normals()[src]
    return q


def scarf():
    c = _wrap_path()

    def loop(ns, nt, fine):
        s, th = np.linspace(0, 1, ns), np.linspace(0, TAU, nt + 1)
        th = th + (0 if fine else 0.17) * np.sin(2 * th)                                  # more points where the edge turns
        Q, T = c.at(s), c.tan(s)
        O = unit(Q * V(1, 1, 0) - V(0, 0.006, 0))
        O = unit(O - T * dot(O, T)[:, None])
        B = np.cross(T, O)
        B = np.where(B[:, 2:] < 0, -B, B)
        roll = 0.42 + 0.16 * np.sin(s * 19 + 1)                                          # leans outwards, over the shoulders
        O2, B2 = O * np.cos(roll)[:, None] - B * np.sin(roll)[:, None] * -1, B * np.cos(roll)[:, None] - O * np.sin(roll)[:, None]
        S, H = np.meshgrid(s, th, indexing="ij")
        w = 0.0375 * (1 + 0.10 * np.sin(S * 23 + 0.5) + 0.06 * np.sin(S * 41 + 2))
        t = 0.0190 * (1 + 0.10 * np.sin(S * 17 + 2.0))
        end = 1 - 0.45 * sstep(0.95, 1.0, S) - 0.25 * sstep(0.04, 0.0, S)
        pw = 2.5
        e = (np.abs(np.cos(H))**pw + np.abs(np.sin(H))**pw)**(-1 / pw)
        x, y = t * e * np.cos(H), w * e * np.sin(H)                                       # x: outwards, y: up
        n = (0.0044 if fine else 0.0036)
        f = np.sin(3.0 * np.arcsin(np.clip(np.sin(H), -1, 1)) + 1.3 * np.sin(S * 14) + 9 * S + 0.8)            # folds that run along it
        g = np.sin(5.0 * np.arcsin(np.clip(np.sin(H), -1, 1)) - 1.0 * np.sin(S * 21 + 1) - 7 * S)
        k = n * f + 0.42 * n * g + 0.0013 * np.sin(S * 130 + 3 * np.sin(H)) * (1 if fine else 0)
        x = x + k * np.cos(H)
        y = y + 0.4 * k * np.sin(H)
        P = Q[:, None] + (x * end)[..., None] * O2[:, None] + (y * end)[..., None] * B2[:, None]
        return P, np.repeat(Q[:, None], nt + 1, 1), S, H
    G, ref, S, H = loop(74, 14, False)
    p = sheet("scarf_loop", "scarf", G, ref, None, al=S * c.len, ar=H)
    p = in_pieces(p, S.ravel(), 4)
    H2, ref2, S2, T2 = loop(900, 120, True)
    X = H2.reshape(-1, 3)
    F = split(grid_faces(900, 121))
    if (face_normals(X, F) * (X[F].mean(1) - ref2.reshape(-1, 3)[F].mean(1))).sum() < 0:
        F = F[:, ::-1]
    p.high = dict(P=X, T=F, N=smooth_normals(X, F), rest=np.stack([S2.ravel() * c.len, T2.ravel(), 0 * T2.ravel()], 1), grid=(900, 121))
    p.info["at"] = ("al", c.len, "ar", TAU)
    p.attr["rest"] = np.stack([p.attr["al"], p.attr["ar"], 0 * p.attr["al"]], 1)
    t = sstep(1.42, 1.52, p.P[:, 2])[:, None]
    p.W = one("Chest", len(p.P)) * (1 - 0.55 * t) + one("Neck", len(p.P)) * 0.55 * t
    # the tail
    B = BONES
    pts = [V(0.060, 0.098, 1.482), V(0.070, 0.122, 1.448)] + [B[f"Scarf{i}"][0] for i in (2, 3, 4)] + [B["Scarf4"][1]]
    pts[1] = V(0.079, 0.126, 1.440)
    tc = Curve(pts)
    J = CL.load("jacket")                                 # hangs clear of the quilting
    k = (J["P"][:, 1] > 0.03) & (np.abs(J["P"][:, 0]) < 0.22)
    back = Rays(J["P"], J["T"][k[J["T"]].all(1)])
    sq = np.linspace(0, 1, 60)
    Q = tc.at(sq)
    need = np.zeros(60)
    for dx in np.linspace(-0.078, 0.078, 13):
        w = np.interp(sq, [0, 0.10, 0.25, 0.5, 0.8, 1.0], [0.032, 0.041, 0.056, 0.069, 0.074, 0.0735]) / 0.0745
        o = np.stack([Q[:, 0] + dx * w, 0 * sq + 0.40, Q[:, 2]], 1)
        hit, _, l = back.find(o, np.tile(V(0, 1, 0), (60, 1)), 0.0, 0.40)
        need = np.maximum(need, np.where(hit >= 0, 0.40 - l + 0.0175 - Q[:, 1], 0))
    need = ndimage.gaussian_filter1d(ndimage.maximum_filter1d(need, 9, mode="nearest"), 5, mode="nearest") * sstep(0.04, 0.16, sq)
    print("tail moved out by", need.round(3).max())
    tc = Curve(Q + need[:, None] * V(0, 1, 0))

    def tail(ns, nt, fine):
        s, th = np.linspace(0, 1, ns), np.linspace(0, TAU, nt + 1)
        Q, T = tc.at(s), tc.tan(s)
        side = unit(V(1, -0.10, 0) - T * (T @ V(1, -0.10, 0))[:, None])
        out = np.cross(side, T)
        out = np.where(out[:, 1:2] < 0, -out, out)
        S, H = np.meshgrid(s, th, indexing="ij")
        w = pchip([0, 0.10, 0.25, 0.5, 0.8, 1.0], [0.032, 0.041, 0.056, 0.069, 0.074, 0.0735])(S)
        d = pchip([0, 0.10, 0.25, 0.5, 0.8, 1.0], [0.016, 0.0165, 0.0130, 0.0100, 0.0092, 0.0088])(S)
        d = np.where(S > 0.985, d * 0.8, d)
        pw = 2.0 + 3.5 * sstep(0.05, 0.5, S)
        e = (np.abs(np.cos(H))**pw + np.abs(np.sin(H))**pw)**(-1 / pw)
        x, y = w * e * np.cos(H), d * e * np.sin(H)
        u = x / w                                                                          # -1..1 across
        g = sstep(0.62, 0.05, S)                                                           # gathered folds that open towards the end
        y = y + (0.0085 * g * np.sin(u * 5.6 + 1.0 + 2.2 * S) + 0.0040 * g * np.sin(u * 11.0 + 3 * S)) + 0.0050 * np.sin(S * 7.5 + 1.2 * u) * sstep(0.2, 0.5, S) + 0.0036 * np.sin(u * 4.2 + S * 9 + 0.6) * sstep(0.35, 0.7, S)
        y = y - 0.011 * u * u * sstep(0.0, 0.4, S) + 0.0030 * u * np.sin(S * 11) * S
        x = x + 0.0030 * np.sin(S * 9 + 1) * S
        P = Q[:, None] + x[..., None] * side[:, None] + y[..., None] * out[:, None]
        mid = Q[:, None] + (x * 0.8)[..., None] * side[:, None] + (y - d * e * np.sin(H))[..., None] * out[:, None]
        return P, mid, S, H, Q, side, out
    G, ref, S, H, Q, side, out = tail(27, 14, False)
    t = sheet("scarf_tail", "scarf_tail", G, ref, None, al=S * tc.len, ar=H)
    G2, ref2, S2, H2 = tail(420, 220, True)[:4]
    X, F = G2.reshape(-1, 3), split(grid_faces(420, 221))
    if (face_normals(X, F) * (X[F].mean(1) - ref2.reshape(-1, 3)[F].mean(1))).sum() < 0:
        F = F[:, ::-1]
    across = lambda G, Q, side: ((G - Q[:, None]) * side[:, None]).sum(-1)
    t.high = dict(P=X, T=F, N=smooth_normals(X, F), rest=np.stack([S2.ravel() * tc.len, across(*(lambda r: (r[0], r[4], r[5]))(tail(420, 220, True))).ravel(), np.sin(H2).ravel()], 1), grid=(420, 221))
    t.info["at"] = ("al", tc.len, "ar", TAU)
    t.attr["rest"] = np.stack([t.attr["al"], across(G, Q, side).ravel(), np.sin(H).ravel()], 1)
    e = G[-1]
    n = len(e) - 1
    half = n // 2
    cap = np.stack([e[:half + 1], np.concatenate([e[n - i][None] for i in range(half + 1)])], 1)                          # closes the end
    q = sheet("scarf_end", "scarf_tail", cap, cap + V(0, 0, 0.05))
    q.attr["rest"] = np.stack([np.full(len(q.P), tc.len), ((q.P - Q[-1]) * side[-1]).sum(1), 0 * q.P[:, 0]], 1)
    parts = [p, t, q]
    r = np.random.default_rng(8)
    for i in range(11):                                                                                                   # fringe
        u = (i + 0.5) / 11 * 2 - 1
        a = Q[-1] + side[-1] * 0.0685 * u + out[-1] * (-0.011 * u * u) + V(0, 0, 0.004)
        j = r.uniform(-1, 1, 5)
        L = 0.066 + 0.006 * j[0]
        cu = Curve([a, a + V(0.002 * j[1], 0.002 + 0.002 * j[2], -L * 0.35), a + V(0.005 * j[1] + 0.004 * u, 0.002 + 0.004 * j[2], -L * 0.72), a + V(0.008 * j[3] + 0.006 * u, 0.006 * j[4], -L)])
        f = tube(f"fringe{i}", "fringe", cu, np.array([0, 0.10, 0.22, 0.60, 1.0]), np.array([0.0040, 0.0062, 0.0046, 0.0060, 0.0036]), 5, V(0, 1, 0), capped=True)
        f.density = 0.7
        f.attr["rest"] = f.P.copy()
        if i:
            f.share = "fringe0"
        parts.append(f)
    ze = [B[f"Scarf{i}"][0][2] for i in (1, 2, 3, 4)] + [B["Scarf4"][1][2]]
    for q in parts[1:]:
        z = q.P[:, 2]
        W = np.zeros((len(z), len(ORDER)))
        w1, w2, w3 = (sstep(ze[i] + 0.034, ze[i] - 0.034, z) for i in (1, 2, 3))
        ch = sstep(1.415, 1.470, z)
        W[:, IX["Chest"]] = ch
        W[:, IX["Scarf1"]], W[:, IX["Scarf2"]], W[:, IX["Scarf3"]], W[:, IX["Scarf4"]] = (1 - ch) * (1 - w1), w1 * (1 - w2), w2 * (1 - w3), w3
        q.W = W
    for q in parts:
        q.node, q.mat, q.group = "Scarf", "dye", "scarf"
    return parts


ALL2 = dict(mitts=mitts, scarf=scarf)
CLAY.update(mitt="6b8fe0", cuff="6b8fe0", scarf="6b8fe0", scarf_tail="6b8fe0", fringe="6b8fe0")

if __name__ == "__main__":
    for n in sys.argv[1:] or list(ALL2):
        t = time.time()
        r = ALL2[n]()
        keep(n, r)
        print(f"{n:10s} {len(r):3d} parts {sum(len(p.T) for p in r):6d} triangles  {time.time() - t:5.1f} s", flush=True)
