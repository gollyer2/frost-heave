"""Checks of the clips. Every number is measured on the bones as the game will see them, with straight lines between the stored frames.

    python moves_check.py                 the clips in public/models/moves.glb, all of them
    python moves_check.py swing_l reach   these clips, solved now
    python moves_check.py -v ...          also where and when the worst of each is
    python moves_check.py real [names]    measures the mesh of the finished figure (or: bruno, oda), without a verdict
"""
import os, sys, math
sys.dont_write_bytecode = True
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
import numpy as np
import pose as P
import moves_make as M
import moves_look as L
from pose import V, unit

LENGTH = dict(ready=2.40, stand=4.00, run_f=0.50, run_b=0.50, run_l=0.46, run_r=0.46, slide_l=0.55, slide_r=0.55, slide_f=0.55, slide_b=0.55, jump=0.40, fall=0.60, land=0.28, pack_in=0.30, pack=0.60,
              reach=0.20, reach_low=0.20, reach_air=0.20, reach_slip_l=0.20, reach_slip_r=0.20, swing_l=1.0, swing_r=1.0, swing_low_l=1.0, swing_low_r=1.0, swing_air_l=1.0, swing_air_r=1.0,
              throw_drive_l=0.50, throw_drive_r=0.50, throw_skim_l=0.50, throw_skim_r=0.50, throw_lob=0.45, throw_smash=0.45, pushed=0.50, miss=0.42, hit=0.40, buried=1.0, climb=1.10, win_a=1.80, lose=1.80,
              win_b=1.40, laugh=1.60, wave=1.80, beckon=1.40, give=2.40)
LOOPS = {"ready", "stand", "run_f", "run_b", "run_l", "run_r", "fall", "pack", "swing_l", "swing_r", "swing_low_l", "swing_low_r", "swing_air_l", "swing_air_r", "pushed", "buried", "laugh"}
QUICK = {"reach", "reach_low", "reach_air", "reach_slip_l", "reach_slip_r", "slide_l", "slide_r", "slide_f", "slide_b", "hit", "miss", "throw_drive_l", "throw_drive_r", "throw_skim_l", "throw_skim_r", "throw_lob", "throw_smash", "jump", "land"}
AIR = {"jump", "fall", "swing_air_l", "swing_air_r", "throw_lob", "throw_smash", "reach_air"}
STILL = {"ready": (0, 2.4), "stand": (0, 4.0), "pack": (0, 0.6), "lose": (0.35, 1.45), "win_b": (0.55, 0.93), "laugh": (0, 1.6), "wave": (0, 1.8), "beckon": (0, 1.4), "give": (0, 2.4)}   # here nothing but the feet carries the weight
GIFT = V(0, -0.45, 0.95)                                   # what `give` holds lies here, in the middle between the palms
IX = {n: i for i, n in enumerate(P.ORDER)}


# ---------------------------------------------------------------- bones over time

def tracks(c, rate=240):
    """Times, turns (time, bone, 3, 3) and places (time, bone, 3) of a clip, in the space of Root."""
    n = max(2, int(round(c.T * rate)))
    t = np.linspace(0, c.T, n + 1)
    i = np.clip(np.searchsorted(c.t, t, side="right") - 1, 0, len(c.t) - 2)
    f = np.clip((t - c.t[i]) / (c.t[i + 1] - c.t[i]), 0, 1)[:, None]
    D, X = np.empty((n + 1, len(P.ORDER), 3, 3)), np.empty((n + 1, len(P.ORDER), 3))
    for b, name in enumerate(P.ORDER):
        p = P.PARENT[name]
        if p is None:
            D[:, b], X[:, b] = np.eye(3), P.HEAD[name]
            continue
        a, R = IX[p], P.RESTM[name]
        if name in c.q:
            q = c.q[name]
            q = q[i] * (1 - f) + q[i + 1] * f
            q /= np.linalg.norm(q, axis=1, keepdims=True)
            w, x, y, z = q.T
            m = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y), 2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x),
                          2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1).reshape(-1, 3, 3)
            D[:, b] = D[:, a] @ R @ m @ R.T
        else:
            D[:, b] = D[:, a]
        o = np.tile(P.HEAD[name] - P.HEAD[p], (n + 1, 1))
        if name == "Hips":
            o = o + (c.s[i] * (1 - f) + c.s[i + 1] * f) @ R.T
        X[:, b] = X[:, a] + np.einsum("tij,tj->ti", D[:, a], o)
    return t, D, X


def points(D, X, bone, p):
    """Points p (n, 3), given at rest, on a moving bone: (time, n, 3)."""
    b = IX[bone]
    return np.einsum("tij,nj->tni", D[:, b], np.atleast_2d(p) - P.HEAD[bone]) + X[:, b, None]


# ---------------------------------------------------------------- volumes of a figure in a padded jacket

_parts = L.parts()
E3 = np.eye(3)
EGG = {                                                    # bone, middle, radii, fullness: as the mannequin
    "hips": ("Hips", V(0, 0.005, 0.925), V(0.170, 0.130, 0.125), 0.85), "belly": ("Spine", V(0, 0.0, 1.095), V(0.172, 0.135, 0.150), 0.85), "chest": ("Chest", V(0, 0.0, 1.290), V(0.205, 0.150, 0.190), 0.85),
    "head": ("Head", V(0, -0.008, 1.645), V(0.106, 0.122, 0.142), 1.0), "hat": ("Head", V(0, 0.004, 1.695), V(0.118, 0.132, 0.118), 1.0)}
TUBE = {"neck": ("Neck", V(0, 0.0, 1.455), V(0, -0.012, 1.540), 0.086, 0.078)}
for _s, _k in (("L", 1), ("R", -1)):
    _m = V(_k, 1, 1)
    TUBE["thigh" + _s] = ("Thigh" + _s, P.K.HIP_L * _m, P.K.KNEE_L * _m, 0.098, 0.072)
    TUBE["shin" + _s] = ("Shin" + _s, P.K.KNEE_L * _m, P.K.ANKLE_L * _m, 0.074, 0.062)
    TUBE["arm" + _s] = ("UpperArm" + _s, P.K.SL * _m, P.K.EL * _m, 0.074, 0.062)
    TUBE["forearm" + _s] = ("LowerArm" + _s, P.K.EL * _m, P.K.WL * _m, 0.062, 0.052)


def inside(D, X, vol, Q):
    """How deep the points Q (time, n, 3) are inside a volume, in metres (0 = outside)."""
    if vol in EGG:
        b, c, r, pw = EGG[vol]
        q = np.einsum("tji,tnj->tni", D[:, IX[b]], Q - X[:, IX[b], None]) + P.HEAD[b] - c
        s = (np.abs(q / r) ** (2 / pw)).sum(-1) ** (pw / 2)
        return np.where(s < 1, np.linalg.norm(q, axis=-1) * (1 / np.maximum(s, 1e-6) - 1), 0)
    b, a, e, ra, rb = TUBE[vol]
    q = np.einsum("tji,tnj->tni", D[:, IX[b]], Q - X[:, IX[b], None]) + P.HEAD[b] - a
    d = e - a
    f = np.clip(q @ d / (d @ d), 0, 1)
    return np.maximum(ra + (rb - ra) * f - np.linalg.norm(q - f[..., None] * d, axis=-1), 0)


def skin(D, X, bones):
    return np.concatenate([points(D, X, b, p) for b, p, *_ in _parts if b in bones], 1)


def lower_arm(D, X, s):
    """Forearm and mitt; the first part behind the elbow is left out, it may rest against the ribs."""
    o = []
    for b, p, *_ in _parts:
        if b == "LowerArm" + s:
            e, w = P.HEAD[b], P.TAIL[b]
            p = p[(p - e) @ unit(w - e) > 0.05]
        elif b not in ("Hand" + s, "Fingers" + s, "Thumb" + s):
            continue
        o.append(points(D, X, b, p))
    return np.concatenate(o, 1)


MASS = [("Head", V(0, 0, 1.63), 0.075), ("Chest", V(0, 0.01, 1.30), 0.235), ("Spine", V(0, 0, 1.10), 0.135), ("Hips", V(0, 0.01, 0.94), 0.135)]
for _s, _k in (("L", 1), ("R", -1)):
    _m = V(_k, 1, 1)
    MASS += [("UpperArm" + _s, (P.K.SL + P.K.EL) / 2 * _m, 0.030), ("LowerArm" + _s, (P.K.EL + P.K.WL) / 2 * _m, 0.017), ("Hand" + _s, P.HEAD["Fingers" + _s], 0.010),
             ("Thigh" + _s, (P.K.HIP_L * 0.57 + P.K.KNEE_L * 0.43) * _m, 0.100), ("Shin" + _s, (P.K.KNEE_L * 0.57 + P.K.ANKLE_L * 0.43) * _m, 0.046), ("Foot" + _s, P.K.BALL_L * _m, 0.017)]


def centre_of_mass(D, X):
    return sum(points(D, X, b, p)[:, 0] * m for b, p, m in MASS) / sum(m for *_, m in MASS)


# ---------------------------------------------------------------- feet

def sole(D, X, s):
    """Contact points of a boot (time, 12, 3) and its middle points under the heel, the ball and the tip of the toes (time, 3, 3)."""
    m = V(1 if s == "L" else -1, 1, 1)
    F, T = points(D, X, "Foot" + s, P.SOLE_P * m), points(D, X, "Toe" + s, P.SOLE_P * m)
    k = P.SOLE_T[:, None]
    q = F * (1 - k) + T * k
    g = P.K.ANKLE_L * V(1, 1, 0)
    mid = np.concatenate([points(D, X, "Foot" + s, (g - P.FOOT_DIR * 0.07) * m), points(D, X, "Toe" + s, P.K.BALL_L * V(1, 1, 0) * m), points(D, X, "Toe" + s, P.K.TIP_L * V(1, 1, 0) * m)], 1)
    return q, mid


def to_world(c, t, Q):
    """From the space of Root to the court: with the athlete's speed and the turn the game adds."""
    a = np.radians(c.spin * 360 * t / c.T)
    ca, sa = np.cos(a)[:, None], np.sin(a)[:, None]
    x = np.stack([Q[..., 0] * ca - Q[..., 1] * sa, Q[..., 0] * sa + Q[..., 1] * ca, Q[..., 2]], -1)
    return x + np.array([c.speed[0], c.speed[1], 0.0]) * t[:, None, None]


def slips(c, t, D, X):
    """For every contact with the snow: (foot, from, to, slip in cm, turn in degrees)."""
    o = []
    for s in c.move.feet or "":
        q, mid = sole(D, X, s)
        W = to_world(c, t, mid)
        low = q[:, :, 2]
        heel, ball, tip = low[:, :2].min(1) < 0.004, low[:, 4:6].min(1) < 0.006, low[:, 6:9].min(1) < 0.004
        on = heel | ball | tip
        d = W[:, 1] - W[:, 0]
        yaw = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
        i, n = 0, len(t)
        while i < n:
            if not on[i]:
                i += 1
                continue
            j = i
            path = [np.zeros(2)]
            while j + 1 < n and on[j + 1]:
                k = 1 if ball[j] and ball[j + 1] else (0 if heel[j] and heel[j + 1] else (2 if tip[j] and tip[j + 1] else 1))
                path.append(path[-1] + (W[j + 1, k] - W[j, k])[:2])
                j += 1
            if j > i:
                p = np.array(path)
                far = np.linalg.norm(p[:, None] - p[None], axis=-1).max() if len(p) < 700 else np.linalg.norm(p - p[0], axis=1).max()
                o.append((s, t[i], t[j], far * 100, math.degrees(np.ptp(yaw[i:j + 1]))))
            i = j + 1
    return o


# ---------------------------------------------------------------- one clip

def angle(A, B):
    """Angle in degrees between turns (.., 3, 3)."""
    return np.degrees(np.arccos(np.clip((np.einsum("...ij,...ij->...", A, B) - 1) / 2, -1, 1)))


BODY = [IX[n] for n in P.KEYED]


def apart(a, b):
    """Largest distance in cm and largest turn in degrees between two poses (D, X)."""
    d = np.linalg.norm(a[1][BODY] - b[1][BODY], axis=-1) * 100
    for s in "LR":
        h, k = IX["Hand" + s], V(1 if s == "L" else -1, 1, 1)
        p = (P.K.WL * k + (P.FH @ P.PALM) * k) - P.HEAD["Hand" + s]
        d = np.append(d, np.linalg.norm(a[1][h] + a[0][h] @ p - b[1][h] - b[0][h] @ p) * 100)
    r = angle(a[0][BODY], b[0][BODY])
    return float(d.max()), float(r.max()), P.KEYED[int(r.argmax())]


def pose_at(c, t):
    q, s = c.at(t)
    return L.fk(q, s)


def check(c, get):
    """{measure: (value, where)} of a clip. get: name -> clip, for the neighbours."""
    o = {}
    t, D, X = tracks(c)
    put = lambda k, v, w="": o.__setitem__(k, (float(v), w))
    if not all(np.isfinite(a).all() for a in (*c.q.values(), c.s, c.t)):
        put("nan", 1)
        return o
    # frames
    step = {n: angle(P_(a[1:]), P_(a[:-1])) for n, a in c.q.items()}
    n = max(step, key=lambda k: step[k].max())
    put("turn", step[n].max(), f"{n} at {c.t[step[n].argmax()]:.2f}")
    pop = (0, "")
    for n, a in step.items():                             # a jump: one frame that is much faster than both of its neighbours
        b = np.concatenate([a[-1:], a, a[:1]]) if c.loop else np.concatenate([a[:1], a, a[-1:]])
        k = (a - 12) / (2.2 * np.maximum(b[:-2], b[2:]) + 1e-6)
        if k.max() > pop[0]:
            pop = (k.max(), f"{n} at {c.t[k.argmax()]:.2f}")
    put("pop", *pop)
    spike = (0, "")                                        # a frame that lies off the way between its neighbours
    for n, a in c.q.items():
        if len(a) > 2:
            m = a[:-2] + a[2:]
            e = np.degrees(2 * np.arccos(np.clip(np.abs((m / np.linalg.norm(m, axis=1, keepdims=True) * a[1:-1]).sum(1)), 0, 1)))
            spike = max(spike, (e.max(), f"{n} at {c.t[1 + e.argmax()]:.2f}"))
    put("spike", *spike)
    put("jerk", np.linalg.norm(np.diff(c.s, 2, axis=0), axis=1).max() * 100, f"hips at {c.t[1 + np.linalg.norm(np.diff(c.s, 2, axis=0), axis=1).argmax()]:.2f}")
    # knees and elbows: they bend one way only, and the plane they bend in must not flip
    hinge = (0, "")
    for up, lo, sg in [("UpperArm", "LowerArm", 1), ("Thigh", "Shin", 1)]:
        for s in "LR":
            a, b = IX[up + s], IX[lo + s]
            u, v = P.TAIL[up + s] - P.HEAD[up + s], P.TAIL[lo + s] - P.HEAD[lo + s]
            n0 = unit(np.cross(u, v))
            U, W, N = D[:, a] @ unit(u), D[:, b] @ unit(v), D[:, a] @ n0
            bend = np.degrees(np.arctan2(np.einsum("ti,ti->t", np.cross(U, W), N), np.einsum("ti,ti->t", U, W)))
            put("bend_" + up[0] + s, bend.min())
            off = np.degrees(np.arcsin(np.clip(np.abs(np.einsum("ti,ti->t", W, N)), 0, 1))).max()   # sideways bend of a hinge
            put("side_" + up[0] + s, off)
            # speed of the bend plane round the limb
            root = IX["Chest" if up == "UpperArm" else "Hips"]
            n_ = np.einsum("tji,tj->ti", D[:, root], N)
            u_ = np.einsum("tji,tj->ti", D[:, root], U)
            w = np.cross(n_[:-1], n_[1:])
            sw = np.degrees(np.arctan2(np.einsum("ti,ti->t", w, u_[:-1]), np.einsum("ti,ti->t", n_[:-1], n_[1:])))
            k = np.convolve(sw, np.ones(4), "valid") if len(sw) >= 4 else sw                       # per 1/60 s
            if np.abs(k).max() > hinge[0]:
                hinge = (np.abs(k).max(), f"{up + s} at {t[np.abs(k).argmax()]:.2f}")
    put("flip", *hinge)
    # snow under everything
    low = min(((sole(D, X, s)[0][:, :, 2].min(1), "boot" + s) for s in "LR"), key=lambda a: a[0].min())
    put("under", max(0, -low[0].min() * 100), f"{low[1]} at {t[low[0].argmin()]:.2f}")
    b = skin(D, X, {x for x in P.KEYED if not x.startswith(("Foot", "Toe"))})[:, :, 2].min(1)
    put("under_body", max(0, -b.min() * 100), f"at {t[b.argmin()]:.2f}")
    sl = slips(c, t, D, X)
    real = [a for a in sl if a[2] - a[1] > 0.02]
    if real:
        w = max(real, key=lambda a: a[3])
        put("slip", w[3], f"{w[0]} {w[1]:.2f}-{w[2]:.2f}")
        w = max(real, key=lambda a: a[4])
        put("drill", w[4], f"{w[0]} {w[1]:.2f}-{w[2]:.2f}")
    if c.spin and c.move.feet:
        m = V(1 if c.spin > 0 else -1, 1, 1)
        p = points(D, X, "Foot" + ("L" if c.spin > 0 else "R"), P.K.BALL_L * m)[:, 0, :2]
        put("pivot", np.linalg.norm(p, axis=1).max() * 100)
    # the ball
    ball = np.array([c.ball(x) or (0, 0, -9, 0.0) for x in t]) if c.move.ball else None
    if c.move.first and c.move.first[0].startswith("swing"):
        q = get(c.move.first[0]).ball(0.0)
        ball = np.tile([0, 0, -9, 0.0], (len(t), 1))
        ball[0] = q
    if ball is not None:
        far, face, deep, legs = (0, ""), (0, ""), (0, ""), (0, "")
        ok = ball[:, 3] > 0
        for s in "LR":
            k = V(1 if s == "L" else -1, 1, 1)
            p = points(D, X, "Hand" + s, (P.K.WL + P.FH @ P.PALM) * k)[:, 0]
            d = p - ball[:, :3]
            r = np.linalg.norm(d, axis=1)
            e = np.where(ok, np.abs(r - ball[:, 3]) * 100, 0)
            far = max(far, (e.max(), f"{s} at {t[e.argmax()]:.2f}"))
            n = np.einsum("tij,j->ti", D[:, IX["Hand" + s]], -P.K.HL_D * k)
            a = np.where(ok, np.degrees(np.arccos(np.clip(-np.einsum("ti,ti->t", n, d) / np.maximum(r, 1e-6), -1, 1))), 0)
            face = max(face, (a.max(), f"{s} at {t[a.argmax()]:.2f}"))
        put("palm", *far)
        put("face", *face)
        for what, bones in dict(trunk=("Hips", "Spine", "Chest"), head=("Head", "Neck"), legs=("ThighL", "ShinL", "FootL", "ToeL", "ThighR", "ShinR", "FootR", "ToeR"), arms=("UpperArmL", "LowerArmL", "UpperArmR", "LowerArmR"),
                                mitts=("HandL", "FingersL", "ThumbL", "HandR", "FingersR", "ThumbR")).items():
            v = skin(D, X, bones)
            e = np.where(ok, (ball[:, 3] - np.linalg.norm(v - ball[:, None, :3], axis=-1).min(1)) * 100, 0)
            k = "ball_mitt" if what == "mitts" else "ball"
            if e.max() > o.get(k, (0,))[0]:
                put(k, max(e.max(), 0), f"{what} at {t[e.argmax()]:.2f}")
        o.setdefault("ball", (0.0, ""))
    # limbs and body
    arms = {s: lower_arm(D, X, s) for s in "LR"}
    w = (0, "")
    for s, r in ("LR", "RL"):
        for v in ("hips", "belly", "chest", "head", "hat", "neck", "thighL", "thighR", "shinL", "shinR", "arm" + r, "forearm" + r):
            e = inside(D, X, v, arms[s]).max(1) * 100
            if e.max() > w[0]:
                w = (e.max(), f"{s} in {v} at {t[e.argmax()]:.2f}")
    put("deep", *w)
    w = (0, "")
    for s, r in ("LR", "RL"):
        v = skin(D, X, {"Shin" + s, "Foot" + s, "Toe" + s})
        for k in ("shin" + r, "thigh" + r, "hips"):
            e = inside(D, X, k, v).max(1) * 100
            if e.max() > w[0]:
                w = (e.max(), f"{s} in {k} at {t[e.argmax()]:.2f}")
    put("legs", *w)
    # neighbours
    for e, u in (("first", 0.0), ("last", c.T)):
        k = getattr(c.move, e)
        if k:
            d, a, n = apart(pose_at(c, u), pose_at(get(k[0]), k[1]))
            e = "start" if e == "first" else "end"
            put(e, d, k[0])
            put(e + "_a", a, n)
    if c.loop or c.move.again is not None:
        j = 0 if c.loop else round(c.move.again * M.FPS)
        d, a, n = apart(pose_at(c, c.t[j]), pose_at(c, c.t[-1]))
        put("loop", d + a, n)
        s, n = 0.0, ""                                     # the speed goes on over the seam: its change next to it against the largest change anywhere else

        def seam(q):
            q = q[j:-1]                                    # round and round: the last frame is the first again
            a = np.linalg.norm(np.roll(q, -1, 0) - 2 * q + np.roll(q, 1, 0), axis=1)
            return max(a[0], a[-1]), a[1:-1].max()
        for b, q in c.q.items():
            k, a = seam(q)
            k = k / a if np.degrees(2 * k) > 1.5 else 0
            if k > s:
                s, n = k, b
        k, a = seam(c.s)
        if k > 0.004 and k / max(a, 1e-6) > s:
            s, n = k / max(a, 1e-6), "Hips shift"
        put("seam", s, n)
    if c.name == "give":
        p = [points(D, X, "Hand" + s, (P.K.WL + P.FH @ P.PALM) * V(k, 1, 1))[:, 0] for s, k in (("L", 1), ("R", -1))]
        d = np.linalg.norm((p[0] + p[1]) / 2 - GIFT, axis=1)[t >= c.move.again - 1e-9] * 100
        up = np.stack([D[:, IX["Hand" + s]] @ (-P.K.HL_D * V(k, 1, 1)) for s, k in (("L", 1), ("R", -1))], 1)[t >= c.move.again - 1e-9, :, 2]
        put("gift", d.max())
        put("palms_up", np.degrees(np.arccos(up.min())))
    # how much of the way is done after 0.07 s
    if c.name in QUICK or c.name in ("pack_in", "climb"):
        i = int(np.searchsorted(t, 0.07))
        h = [IX[k] for k in ("HandL", "HandR", "Hips", "FootL", "FootR", "Head")]
        put("quick", np.linalg.norm(X[i, h] - X[0, h], axis=1).max() * 100)
    # weight
    if c.name in STILL:
        a, b = STILL[c.name]
        m = centre_of_mass(D, X)
        w = (9.0, "")
        for i in np.where((t >= a) & (t <= b))[0][::4]:
            g = np.concatenate([q[i][q[i][:, 2] < 0.012][:, :2] for q in (sole(D, X, "L")[0], sole(D, X, "R")[0])] + [p[i][p[i][:, 2] < 0.02][:, :2] for p in (skin(D, X, {"ShinL", "ShinR"}),)])
            w = min(w, (inner(g, m[i, :2]) * 100, f"at {t[i]:.2f}"))
        put("tip", *w)
    return o


def P_(q):
    w, x, y, z = (q / np.linalg.norm(q, axis=1, keepdims=True)).T
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y), 2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x), 2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1).reshape(-1, 3, 3)


def inner(g, p):
    """Distance of p from the edge of the hull of the points g, + inside."""
    from scipy.spatial import ConvexHull
    if len(g) < 3:
        return -1.0
    h = ConvexHull(g)
    return float(-(h.equations[:, :2] @ p + h.equations[:, 2]).max())


# ---------------------------------------------------------------- verdict

def faults(c, o):
    """Everything that breaks a rule, in words."""
    f = []
    big = lambda k, m, u="cm": o.get(k, (0,))[0] > m and f.append(f"{k} {o[k][0]:.1f} {u} (max {m}) {o[k][1]}")
    if "nan" in o:
        return ["not a number"]
    if abs(c.T - LENGTH[c.name]) > 1e-4:
        f.append(f"length {c.T}")
    big("turn", 50, "deg per frame")
    big("pop", 1.0, "")
    big("spike", 10 if c.loop else 24, "deg off the way")
    big("jerk", 1.5 if c.loop else 5.6)
    big("flip", 32, "deg per frame")
    for k in ("AL", "AR", "TL", "TR"):
        k = k.replace("A", "U")
        if o["bend_" + k][0] < 0:
            f.append(f"bend_{k} {o['bend_' + k][0]:.1f} deg: bends the wrong way")
        big("side_" + k, 3.0, "deg")
    big("under", 0.8 if c.name not in AIR else 5.0)       # in the air stretched legs may hang below Root
    big("under_body", 1.5)
    big("slip", 1.5)
    big("pivot", 5.0)
    if not c.spin and not c.name.startswith("throw"):
        big("drill", 14.0, "deg")
    big("palm", 2.0)
    big("face", 20.0, "deg")
    big("ball", 1.0)
    big("ball_mitt", 2.5)
    big("deep", 2.0 if c.name not in ("lose", "miss") else 2.6)
    big("legs", 1.5)
    for k in ("start", "end"):
        big(k, 3.0)
        big(k + "_a", 6.0, "deg")
    big("loop", 0.01, "")
    big("gift", 0.3)
    big("palms_up", 35.0, "deg")
    big("seam", 1.35, "x the largest change inside")
    if "quick" in o and o["quick"][0] < (10 if c.name in QUICK else 6):
        f.append(f"quick {o['quick'][0]:.1f} cm after 0.07 s: too slow")
    if "tip" in o and o["tip"][0] < 0:
        f.append(f"tip {o['tip'][0]:.1f} cm {o['tip'][1]}: would fall over")
    return f


SHOW = ("slip", "pivot", "palm", "ball", "deep", "legs", "under", "start", "start_a", "end", "end_a", "flip", "turn", "quick", "tip", "loop", "seam", "gift")


def line(c, o):
    return f"{c.name:14s}" + " ".join(f"{k} {o[k][0]:.1f}" for k in SHOW if k in o)


# ---------------------------------------------------------------- the finished figure

def real(names, who="You", n=25):
    """The same questions on the mesh of athlete.glb: mitts and forearms in the clothes, the ball in the clothes, the ball in the mitts, boots under the snow."""
    from scipy.spatial import cKDTree
    f = L.Real(who)
    top = f.I[np.arange(len(f.I)), f.W.argmax(1)]
    is_ = lambda *b: np.isin(top, [IX[x] for x in b])
    mitt = f.part == "Mitts"
    body = ~mitt & (f.part != "Scarf")
    limb, rest = {}, {}
    for s in "LR":
        e, w = P.HEAD["LowerArm" + s], P.TAIL["LowerArm" + s]
        limb[s] = (mitt & (f.P[:, 0] * (1 if s == "L" else -1) > 0)) | (body & is_("LowerArm" + s, "Hand" + s) & ((f.P - e) @ unit(w - e) > 0.08))
        rest[s] = body & is_("Hips", "Spine", "Chest", "Neck", "Head", "ThighL", "ShinL", "ThighR", "ShinR")
    boots = is_("FootL", "ToeL", "FootR", "ToeR")
    name = lambda i: P.ORDER[top[i]]
    out = {}
    for c in names:
        w = dict(limb=(0, ""), ball=(0, ""), mitt=(-99, ""), gap=(-99, ""), under=(0, ""), knees=(0, ""))
        for t in np.linspace(0, c.T, n):
            x, m = f.bent(*pose_at(c, t))
            for s in "LR":
                r = np.where(rest[s])[0]
                q = np.where(limb[s])[0]
                d, i = cKDTree(x[r]).query(x[q], 3)
                g = np.einsum("nki,nki->nk", x[q][:, None] - x[r][i], m[r][i])
                e = np.where((g < 0).sum(1) > 1, -np.median(g, axis=1), 0)
                e[d[:, 0] > 0.10] = 0
                k = int(e.argmax())
                if e[k] * 100 > w["limb"][0]:
                    w["limb"] = (e[k] * 100, f"{name(q[k])} in {name(r[i[k, 0]])} at {t:.2f}")
            z = -x[boots][:, 2].min() * 100
            if z > w["under"][0]:
                w["under"] = (z, f"at {t:.2f}")
            z = -x[body & is_("ShinL", "ShinR", "ThighL", "ThighR", "Hips")][:, 2].min() * 100
            if z > w["knees"][0]:
                w["knees"] = (z, f"at {t:.2f}")
            b = c.ball(t)
            if b is None and t == 0 and c.name.startswith("throw"):
                b = clip_ball(c)
            if b is not None:
                r = np.linalg.norm(x - V(*b[:3]), axis=1)
                v = np.where(body, r, 9)
                k = int(v.argmin())
                if (b[3] - v[k]) * 100 > w["ball"][0]:
                    w["ball"] = ((b[3] - v[k]) * 100, f"{name(k)} at {t:.2f}")
                for s in "LR":
                    v = (b[3] - r[mitt & (f.P[:, 0] * (1 if s == "L" else -1) > 0)].min()) * 100
                    if v > w["mitt"][0]:
                        w["mitt"] = (v, f"{s} at {t:.2f}")
                    if -v > w["gap"][0]:
                        w["gap"] = (-v, f"{s} at {t:.2f}")
        out[c.name] = w
        print(f"{c.name:14s}" + "  ".join(f"{k} {v[0]:.1f} {v[1]}" for k, v in w.items() if v[1]))
    return out


def clip_ball(c):
    return M.clip(c.move.first[0]).ball(0.0) if c.move.first else None


def main():
    a = sys.argv[1:]
    who = dict(real="You", bruno="Bruno", oda="Oda")
    if a and a[0] in who:
        M.clip("ready")
        real([M.clip(x) for x in a[1:] or [x for x in M.CLIPS if not x.endswith("_r")]], who[a[0]])
        return 0
    talk = "-v" in a
    names = [x for x in a if x != "-v"]
    bad = 0
    if names:
        M.clip("ready")
        cs = {n: M.clip(n) for n in names}
        get = M.clip
    else:
        cs, j = M.from_file()
        get = cs.__getitem__
        miss = [n for n in LENGTH if n not in cs]
        if miss:
            print("missing:", " ".join(miss))
            bad += len(miss)
        for n in j["animations"]:
            ch = {(j["nodes"][x["target"]["node"]]["name"], x["target"]["path"]) for x in n["channels"]}
            if ch != {(b, "rotation") for b in P.KEYED} | {("Hips", "translation")}:
                print(n["name"], "wrong channels")
                bad += 1
        worst = 0.0
        for n, c in cs.items():                            # _r must be _l seen in a mirror
            if n.endswith("_l"):
                r, m = cs[n[:-2] + "_r"], M.mirrored(c, n[:-2] + "_r")
                worst = max(worst, np.abs(r.s - m.s).max(), max(min(np.abs(r.q[b] - m.q[b]).max(), np.abs(r.q[b] + m.q[b]).max()) for b in P.KEYED))
        print("mirror error %.1e" % worst)
        bad += worst > 1e-5
    for n, c in cs.items():
        o = check(c, get)
        f = faults(c, o)
        print(line(c, o))
        if talk:
            print("    " + ", ".join(f"{k} {v:.1f} {w}" for k, (v, w) in o.items() if w))
        for x in f:
            print("    ! " + x)
        bad += len(f)
    print(f"{len(cs)} clips, {bad} faults")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
