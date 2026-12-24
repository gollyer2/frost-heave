"""The athlete's design as volumes: how wide the torso, sleeves and legs are, and where the bones hold what.

Everything that is worn starts from these numbers, so the layers fit over each other.
"""
import os
import numpy as np
from lib import *
import skel as K

WORK = os.path.join(HERE, "work", "athlete")
SHOTS = os.path.join(os.path.dirname(HERE), "shots", "athlete")
os.makedirs(WORK, exist_ok=True)
os.makedirs(SHOTS, exist_ok=True)

BONES = K.bones()
ORDER = list(BONES)
IX = {n: i for i, n in enumerate(ORDER)}
SWAP = [IX[n[:-1] + ("R" if n[-1] == "L" else "L")] if n[-1] in "LR" and n[:-1] + "L" in IX else IX[n] for n in ORDER]
Z3 = V(0, 0, 1)

# ---------------------------------------------------------------- torso: half width, depth to the front, depth to the back

_z = [0.840, 0.870, 0.910, 0.955, 1.000, 1.030, 1.065, 1.120, 1.190, 1.260, 1.320, 1.375, 1.420, 1.452, 1.475, 1.510]
_a = [0.203, 0.202, 0.198, 0.189, 0.177, 0.171, 0.174, 0.184, 0.201, 0.213, 0.213, 0.193, 0.154, 0.119, 0.104, 0.103]
_f = [0.152, 0.149, 0.141, 0.131, 0.123, 0.118, 0.123, 0.135, 0.150, 0.159, 0.154, 0.137, 0.118, 0.106, 0.102, 0.104]
_b = [0.174, 0.173, 0.166, 0.152, 0.134, 0.123, 0.123, 0.129, 0.140, 0.149, 0.149, 0.139, 0.122, 0.108, 0.100, 0.098]
ta, tf, tb = pchip(_z, _a), pchip(_z, _f), pchip(_z, _b)
BELT_Z = 1.030


def ring(z, ph, off=0.0):
    """A place on the jacket. ph: 0 = front, +90 degrees = left."""
    z, ph = np.broadcast_arrays(np.asarray(z, float), np.asarray(ph, float))
    c, s = np.cos(ph), np.sin(ph)
    a = ta(z) + off
    b = np.where(c > 0, tf(z), tb(z)) + off
    k = (np.abs(c)**2.3 + np.abs(s)**2.3)**(-1 / 2.3)
    return np.stack([a * s * k, -b * c * k, z], -1)


def torso(P, tabs=(ta, tf, tb), z0=0.840, z1=1.510):
    """Distance to a stack of sections, closed at z0 and z1."""
    A, F, B = tabs
    x, y, z = P
    zz = np.clip(z, z0, z1).ravel()
    sh = np.broadcast(x, y, z).shape
    a, f, b = (np.asarray(t(zz)).reshape(z.shape) for t in (A, F, B))
    d = np.where(y < 0, f, b)
    u, v = np.abs(x) / a, np.abs(y) / d
    k = (u**2.3 + v**2.3)**(1 / 2.3)
    r = np.sqrt(x * x + y * y)
    q = r * (1 - 1 / np.maximum(k, 1e-3))                  # along the ray from the axis
    q = np.where(k < 0.25, -np.minimum(a, d) * (1 - k), q)
    side = np.maximum(z - z1, z0 - z)
    return np.broadcast_to(np.where(side > 0, np.sqrt(np.maximum(q, 0)**2 + side**2), np.maximum(q, side)), sh)


# ---------------------------------------------------------------- arms and legs

ARM_D = [0.0, 0.06, 0.12, 0.20, 0.285, 0.36, 0.43, 0.50, 0.56]
ARM_R = [0.070, 0.0775, 0.0775, 0.071, 0.067, 0.065, 0.060, 0.054, 0.051]
arm_r = pchip(ARM_D, ARM_R)
ARM_C = Curve([K.SL + V(-0.004, 0, -0.010), mix(K.SL, K.EL, 0.5), K.EL - unit(K.EL - K.SL) * 0.04, K.EL + unit(unit(K.WL - K.EL) - unit(K.EL - K.SL)) * 0.004,
               K.EL + unit(K.WL - K.EL) * 0.04, mix(K.EL, K.WL, 0.55), K.WL, K.WL + unit(K.WL - K.EL) * 0.03])


LEG_Z = [0.27, 0.300, 0.330, 0.370, 0.430, 0.500, 0.580, 0.680, 0.780, 0.860, 0.92]
LEG_R = [0.052, 0.053, 0.057, 0.064, 0.067, 0.070, 0.077, 0.088, 0.094, 0.094, 0.090]
leg_r = pchip(LEG_Z, LEG_R)
LEG_C = Curve([V(0.099, 0.004, 0.905), V(0.107, -0.004, 0.76), V(0.112, -0.016, 0.62), V(0.113, -0.022, 0.50), V(0.115, -0.010, 0.39), V(0.117, 0.004, 0.27)])

_pz = [0.838, 0.870, 0.910, 0.955, 1.000, 1.040, 1.070]
pa = pchip(_pz, [0.176, 0.184, 0.184, 0.176, 0.160, 0.146, 0.146])
pf = pchip(_pz, [0.092, 0.110, 0.114, 0.110, 0.104, 0.098, 0.098])
pb = pchip(_pz, [0.112, 0.140, 0.146, 0.136, 0.118, 0.106, 0.104])

sx = lambda P: (np.abs(P[0]), P[1], P[2])


def jacket_vol(h=0.004):
    v = Vol((-0.62, -0.23, 0.80), (0.62, 0.24, 1.56), h)
    v.add(torso)
    v.add(lambda P: sd_cone(sx(P), V(0.045, 0.006, 1.468), V(0.190, 0.008, 1.402), 0.050, 0.056), 0.045, (-0.40, -0.2, 1.28), (0.40, 0.2, 1.56))     # the slope from neck to shoulder
    s = np.linspace(0, 1, 40)
    v.limb(ARM_C.at(s), arm_r(s * ARM_C.len), 0.055, True)
    v.add(lambda P: sd_ell(sx(P), V(0.128, 0.052, 1.335), V(0.070, 0.050, 0.085)), 0.05, (-0.30, -0.1, 1.2), (0.30, 0.2, 1.5))                       # shoulder blades
    v.add(lambda P: sd_ell(sx(P), V(0.085, -0.075, 1.315), V(0.080, 0.050, 0.060)), 0.05, (-0.30, -0.23, 1.2), (0.30, 0.1, 1.45))                    # chest
    return v.blur(2).true()


def trouser_vol(h=0.004):
    v = Vol((-0.24, -0.20, 0.24), (0.24, 0.22, 1.10), h)
    v.add(lambda P: torso(P, (pa, pf, pb), 0.838, 1.075))
    q = LEG_C.at(np.linspace(0, 1, 30))
    v.limb(q, leg_r(q[:, 2]), 0.030, True)
    v.add(lambda P: sd_ell(sx(P), V(0.092, 0.060, 0.868), V(0.080, 0.074, 0.092)), 0.035)
    v.add(lambda P: sd_ell(sx(P), V(0.118, -0.030, 0.720), V(0.082, 0.078, 0.150)), 0.030)                                                          # thigh muscle
    v.cut(lambda P: np.abs(P[0]) + 0 * P[1] - 0.010 - np.maximum(P[2] - 0.800, 0) * -0.5, 0.020, (-0.05, -0.2, 0.24), (0.05, 0.22, 0.845))         # daylight between the legs
    return v.blur(2).true()


# ---------------------------------------------------------------- the bare body inside: where each bone rules

def field(refresh=False):
    """Bone weights in space, shared by every layer of clothing so that layers move together."""
    path = os.path.join(WORK, "field.npz")
    if os.path.exists(path) and not refresh:
        d = np.load(path)
        f = Field.__new__(Field)
        f.W, f.lo, f.h, f.order = d["W"], d["lo"], float(d["h"]), ORDER
        return f
    h = 0.010
    v = Vol((-0.80, -0.36, -0.02), (0.80, 0.30, 1.90), h)
    for g in (jacket_vol(0.008), trouser_vol(0.008)):
        X = np.stack(np.meshgrid(*[v.lo[k] + h * np.arange(v.n[k]) for k in range(3)], indexing="ij"), -1)
        ins = ((X > g.lo) & (X < g.lo + g.h * (g.n - 1))).all(-1)
        d = np.full(v.D.shape, 0.05, np.float32)
        d[ins] = g.sample(X[ins])
        v.D = np.minimum(v.D, d)
    v.add(lambda P: sd_ell(P, V(0, 0, 1.655), V(0.115, 0.135, 0.16)))
    v.add(lambda P: sd_cone(P, V(0, 0, 1.42), V(0, 0, 1.60), 0.095, 0.095))
    for s, sg in (("L", 1), ("R", -1)):
        M, W0 = K.hand_axes(s)
        v.add(lambda P: sd_cone(P, W0 - M[:, 1] * 0.03, W0 + M[:, 1] * 0.19, 0.055, 0.065))
        k = V(sg, 1, 1)
        v.add(lambda P: sd_cone(P, K.KNEE_L * k + V(0, 0, -0.18), K.ANKLE_L * k, 0.068, 0.062))
        v.add(lambda P: sd_cone(P, K.ANKLE_L * k + V(0, 0, -0.04), K.BALL_L * k, 0.060, 0.055))
        v.add(lambda P: sd_cone(P, K.BALL_L * k, K.TIP_L * k, 0.055, 0.050))
    cores = []
    cap = lambda a, b, r: (lambda P: sd_cone(P, a, b, r, r) < 0)
    ell = lambda c, r: (lambda P: sd_ell(P, V(*c), V(*r)) < 0)
    for s, sg in (("L", 1), ("R", -1)):
        k = V(sg, 1, 1)
        S, E, W_ = K.SL * k, K.EL * k, K.WL * k
        u1, u2 = unit(E - S), unit(W_ - E)
        M, _ = K.hand_axes(s)
        cores += [("UpperArm" + s, cap(S + u1 * 0.075, E - u1 * 0.055, 0.026)), ("LowerArm" + s, cap(E + u2 * 0.055, W_ - u2 * 0.035, 0.024)),
                  ("Hand" + s, cap(W_ + M[:, 1] * 0.030, W_ + M[:, 1] * 0.085, 0.030)), ("Fingers" + s, cap(W_ + M[:, 1] * 0.140, W_ + M[:, 1] * 0.20, 0.030)),
                  ("Shoulder" + s, cap(V(0.100, 0.006, 1.418) * k, V(0.158, 0.008, 1.412) * k, 0.020)),
                  ("Thigh" + s, cap(mix(K.HIP_L, K.KNEE_L, 0.26) * k, mix(K.HIP_L, K.KNEE_L, 0.84) * k, 0.032)),
                  ("Shin" + s, cap(mix(K.KNEE_L, K.ANKLE_L, 0.16) * k, mix(K.KNEE_L, K.ANKLE_L, 0.86) * k, 0.028)),
                  ("Foot" + s, cap(mix(K.ANKLE_L, K.BALL_L, 0.15) * k, mix(K.ANKLE_L, K.BALL_L, 0.70) * k, 0.028)),
                  ("Toe" + s, cap(mix(K.BALL_L, K.TIP_L, 0.35) * k, K.TIP_L * k, 0.026))]
    cores += [("Hips", ell((0, 0.006, 0.965), (0.100, 0.066, 0.045))), ("Spine", ell((0, 0.004, 1.120), (0.090, 0.060, 0.030))),
              ("Chest", ell((0, 0.004, 1.290), (0.105, 0.078, 0.085))), ("Neck", ell((0, 0, 1.490), (0.045, 0.045, 0.018))), ("Head", ell((0, 0, 1.670), (0.080, 0.100, 0.095)))]
    f = Field(v.D < 0, v.lo, h, cores, ORDER, 420)
    np.savez(path, W=f.W, lo=f.lo, h=f.h)
    return f


if __name__ == "__main__":
    import time
    t = time.time()
    f = field(True)
    print("weights in space", f.W.shape, round(time.time() - t, 1), "s")
    X = np.array([K.SL, K.EL, K.WL, V(0.17, 0, 1.25), V(0, -0.15, 1.0), V(0.1, -0.12, 0.86), V(0, 0.1, 1.5)])
    for x, w in zip(X, f.at(X)):
        i = np.argsort(-w)[:5]
        print(x.round(3), " ".join(f"{ORDER[k]} {w[k]:.2f}" for k in i))
