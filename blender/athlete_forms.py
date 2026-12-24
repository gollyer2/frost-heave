"""Other bodies in the same clothes: how far every point moves for the shape keys. Joints, mitts and heads stay where they are.

A body is described like the figure itself: by how much further out the torso, the arms and the legs reach at each height.
"""
from athlete_body import *

_tz = [0.840, 0.870, 0.910, 0.955, 1.000, 1.030, 1.065, 1.120, 1.190, 1.260, 1.320, 1.375, 1.420, 1.452, 1.480, 1.520, 1.560, 1.590, 1.70]
_ad = [0.0, 0.08, 0.16, 0.24, 0.285, 0.36, 0.43, 0.50, 0.53, 0.60]
_lz = [0.27, 0.300, 0.330, 0.370, 0.430, 0.500, 0.580, 0.680, 0.780, 0.860, 0.920, 1.0]

FORMS = dict(
    # a big heavy man: barrel chest, belly hanging over a belt that dips in front, thick arms and thighs
    stout=dict(front=[.058, .064, .073, .081, .084, .085, .098, .117, .107, .080, .058, .040, .028, .020, .017, .017, .010, .003, 0],
               side=[.038, .041, .046, .050, .050, .048, .054, .057, .052, .044, .036, .027, .018, .014, .014, .015, .009, .003, 0],
               back=[.034, .037, .041, .041, .038, .036, .040, .043, .044, .042, .038, .031, .021, .014, .011, .009, .005, .001, 0],
               sag=[-.026, -.028, -.031, -.036, -.042, -.044, -.040, -.028, -.013, -.004, 0, 0, 0, 0, 0, 0, 0, 0, 0], hem=-.006,
               arm=[.020, .026, .027, .021, .017, .016, .010, .002, 0, 0], leg=[0, 0, .003, .010, .015, .017, .023, .032, .037, .036, .034, .034], inner=.16),
    # a thin boy in a jacket he has yet to grow into: narrow chest, thin arms and legs, the hem hangs low and wide
    slight=dict(front=[-.004, -.006, -.011, -.018, -.025, -.028, -.029, -.031, -.035, -.037, -.037, -.032, -.023, -.013, -.007, -.003, 0, 0, 0],
                side=[-.005, -.008, -.015, -.024, -.034, -.038, -.039, -.041, -.045, -.047, -.045, -.036, -.022, -.012, -.007, -.003, 0, 0, 0],
                back=[-.003, -.005, -.010, -.017, -.024, -.027, -.029, -.031, -.034, -.036, -.036, -.031, -.021, -.011, -.006, -.003, 0, 0, 0],
                sag=[0.0] * 19, hem=-.020,
                arm=[-.014, -.020, -.022, -.019, -.016, -.014, -.009, -.002, 0, 0], leg=[0, 0, -.003, -.010, -.015, -.017, -.021, -.027, -.029, -.025, -.020, -.018], inner=1.0),
)


def push(X, W, f):
    """How far the points X with bone weights W move for the form f."""
    x, y, z = X.T
    ph = np.arctan2(x, -y)
    c, s = np.cos(ph), np.sin(ph)
    r = np.hypot(x, y)
    F, S, B, A = (pchip(_tz, f[k])(np.clip(z, 0.84, 1.70)) for k in ("front", "side", "back", "sag"))
    out = S * s * s + np.where(c > 0, F, B) * c * c
    a, b = ta(np.clip(z, 0.84, 1.51)), np.where(c > 0, tf(np.clip(z, 0.84, 1.51)), tb(np.clip(z, 0.84, 1.51)))
    R = 1 / np.sqrt((s / a)**2 + (c / b)**2)
    m = sstep(0.12, 0.62, r / R)
    e = np.stack([x, y, 0 * z], 1) / np.maximum(r, 1e-6)[:, None]
    D = e * (out * m)[:, None]
    D[:, 2] += (A * np.maximum(c, 0)**1.4 + f["hem"] * sstep(1.05, 0.90, z)) * m
    w = lambda *n: sum(W[:, IX[k]] for k in n)
    for sd, sg in (("L", 1), ("R", -1)):
        k = V(sg, 1, 1)
        # arm: away from its own axis, less on the side of the body
        q = X * k
        t, near = _along(ARM_C, q)
        e = q - near
        e = e - ARM_C.tan(t) * dot(e, ARM_C.tan(t))[:, None]
        n = np.linalg.norm(e, axis=1)
        e = e / np.maximum(n, 1e-6)[:, None]
        g = pchip(_ad, f["arm"])(np.clip(t * ARM_C.len, 0, 0.6)) * sstep(0.004, 0.030, n)
        g = g * (1 - 0.40 * sstep(0.0, 0.9, -e[:, 0]))
        M, W0 = K.hand_axes("L")
        g = g * sstep(-0.116, -0.178, ((q - W0) @ M)[:, 1])                                 # nothing grows inside the cuff of the mitt
        wa = np.clip(w("UpperArm" + sd, "LowerArm" + sd, "Hand" + sd, "Fingers" + sd, "Thumb" + sd), 0, 1)[:, None]
        D = D * (1 - wa) + wa * (e * g[:, None]) * k
        # leg: outwards, to the front and to the back, hardly to the inside where the thighs already meet
        c_ = LEG_C.at(np.clip((LEG_C.Q[0, 2] - z) / (LEG_C.Q[0, 2] - LEG_C.Q[-1, 2]), 0, 1))
        e = (q - c_) * V(1, 1, 0)
        n = np.linalg.norm(e, axis=1)
        e = e / np.maximum(n, 1e-6)[:, None]
        g = pchip(_lz, f["leg"])(np.clip(z, 0.27, 1.0)) * sstep(0.004, 0.030, n)
        g = g * (1 - (1 - np.interp(z, [0.45, 0.62, 0.76], [0.85, 0.5, f["inner"]])) * sstep(0.1, 0.9, -e[:, 0]))
        wl = np.clip(w("Thigh" + sd, "Shin" + sd, "Foot" + sd, "Toe" + sd), 0, 1)[:, None]
        D = D * (1 - wl) + wl * (e * g[:, None]) * k
    return D


def _along(C, X, n=160):
    """Nearest place on a curve: parameter and point."""
    t = np.linspace(0, 1, n)
    P = C.at(t)
    i = cKDTree(P).query(X)[1]
    i0, i1 = np.maximum(i - 1, 0), np.minimum(i + 1, n - 1)
    d = P[i1] - P[i0]
    u = np.clip(dot(X - P[i0], d) / np.maximum(dot(d, d), 1e-12), 0, 1)
    return t[i0] + (t[i1] - t[i0]) * u, P[i0] + d * u[:, None]


def stiff(P, D):
    """Wood, iron and small leather tabs do not stretch: the best turn and shift instead of the free movement D."""
    Q = P + D
    a, b = P.mean(0), Q.mean(0)
    U, _, Vt = np.linalg.svd((P - a).T @ (Q - b))
    R = (U @ np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]) @ Vt)
    return (P - a) @ R + b - P


HARD = [("buckle", "buckle_pin")] + [(f"toggle{i}",) for i in range(4)] + [(f"tab{i}{c}",) for i in range(4) for c in "ab"]


WORN = dict(Head_Bruno="stout", Head_Pim="slight")


def shape(parts, names=tuple(FORMS)):
    """Gives Body, Scarf and the extras the shape keys."""
    J = [p for p in parts if p.name == "jacket"][0]
    for name in names:
        f = FORMS[name]
        still = {}
        for g in HARD:                                    # parts that move as one
            q = [p for p in parts if p.name in g]
            if q:
                P = np.concatenate([p.P for p in q])
                D = stiff(P, np.concatenate([push(p.P, p.W, f) for p in q]))
                if g[0] == "buckle":                       # stays in front of the cloth that bulges round it
                    D = D + V(0, -0.0045, 0)
                for p, d in zip(q, np.split(D, np.cumsum([len(p.P) for p in q])[:-1])):
                    still[p.name] = d
        tree = cKDTree(J.P)
        DJ = push(J.P, J.W, f)
        for p in parts:
            if p.node in WORN:                            # a neck-warmer only one kind of body wears is made for that body
                if WORN[p.node] == name and p.brush.startswith("warmer"):
                    P0, N0 = p.info.setdefault("plain", (p.P.copy(), p.normals().copy()))
                    D = push(P0, p.W, f)
                    p.P, p.N = P0 + D, unit(N0 + smooth_normals(P0 + D, p.T) - smooth_normals(P0, p.T))
                continue
            if p.node not in ("Body", "Scarf") and not (p.node.startswith("Extra") and name == "stout"):
                continue
            if p.node != "Body":                          # lies on the jacket and goes where the jacket goes
                d, i = tree.query(p.P, 70)
                g = np.exp(-((d - d[:, :1]) / 0.045)**2)
                D = (DJ[i] * g[..., None]).sum(1) / g.sum(1)[:, None]
                if p.node != "Scarf":                     # the neck stays as thick as it is
                    r = np.hypot(p.P[:, 0], p.P[:, 1])
                    D = D * mix(1.0, sstep(0.100, 0.205, r), sstep(1.40, 1.44, p.P[:, 2]))[:, None]
            else:
                D = still[p.name] if p.name in still else push(p.P, p.W, f)
                if p.name == "neck":
                    D = D * sstep(1.500, 1.455, p.P[:, 2])[:, None]
            if np.abs(D).max() < 1e-5:
                D = np.zeros_like(D)
            n0, n1 = smooth_normals(p.P, p.T), smooth_normals(p.P + D, p.T)
            N = p.normals()
            p.morph[name], p.morph[name + "_n"] = D, unit(N + n1 - n0) - N
    return parts
