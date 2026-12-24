"""Standing, running, sliding, jumping, packing snow."""
from moves_base import *

MOVES = {}


def lag(p, d):
    """A sine that comes late by d but is still 0 at p = 0."""
    return syc(p - d) + syc(d)


def ready(t):
    """The weight goes from foot to foot twice, never the same way: a quick push, a moment on the leg. Everything is back in the common stance at 0."""
    p = t / 2.4
    big = 1 + 0.22 * syc(p)
    beat = lambda q: syc(q) + 0.16 * syc(3 * q)             # flat at the ends: he settles on the leg, then goes over fast
    late = lambda q, d: beat(q - d) + beat(d)
    w = beat(2 * p) * big                                   # + on the left foot
    l = late(2 * p, 0.07) * big
    m = late(2 * p, 0.14) * big
    hop = (1 - cyc(4 * p)) * 0.5                            # 1 on either leg, 0 while passing the middle
    c = dict(READY)
    c["hx"] += 0.078 * w
    c["hz"] += -0.030 * w * w + 0.012 * syc(4 * p - 0.06) + 0.012 * syc(0.06)
    c["hrol"] += -4.5 * w
    c["hyaw"] += 7.0 * l
    c["hpit"] += 1.5 * hop
    c["srol"] += 3.4 * l
    c["crol"] += 3.4 * m
    c["cyaw"] += -5.5 * m
    c["cpit"] += 2.2 * lag(4 * p, 0.10) * 0.5
    c["hdrol"] += -2.6 * l
    c["hdpit"] += 1.4 * lag(4 * p, 0.12)
    c["Rp"] = 33 * max(0.0, w / 1.2) ** 1.5
    c["Lp"] = 33 * max(0.0, -w / 1.2) ** 1.5
    c["Rk"] += -9 * max(0.0, w)
    c["Lk"] += -9 * max(0.0, -w)
    u, v = lag(4 * p, 0.14), lag(3 * p, 0.05)               # mitts: they bounce after the hips and circle, each its own way
    c["lwx"] += 0.058 * l + 0.020 * v
    c["rwx"] += 0.058 * l - 0.018 * lag(5 * p, 0.1)
    c["lwz"] += 0.036 * u - 0.022 * m
    c["rwz"] += 0.038 * lag(4 * p, 0.20) + 0.024 * m
    c["lwy"] += -0.030 * v - 0.014 * u
    c["rwy"] += 0.028 * lag(3 * p, 0.22) - 0.014 * lag(4 * p, 0.2)
    c["lfx"] += 0.16 * u
    c["rfx"] += 0.16 * lag(5 * p, 0.02)
    c["lsu"] += 3 * u
    c["rsu"] += 3 * lag(4 * p, 0.20)
    c["lcu"] += 13 * lag(3 * p, 0.3)
    c["rcu"] += 13 * lag(4 * p, 0.33)
    return c


MOVES["ready"] = dict(T=2.4, loop=True, f=ready, feet="LR")


# ---------------------------------------------------------------- at ease

_look = Keys([(0.0, dict(hdyaw=-4, hdpit=2, hdrol=-1)), (0.85, dict(hdyaw=-7, hdpit=3, hdrol=-2)), (1.18, dict(hdyaw=24, hdpit=0, hdrol=3)), (1.40, dict(hdyaw=31, hdpit=-2, hdrol=4)),
              (2.10, dict(hdyaw=28, hdpit=-3, hdrol=4)), (2.42, dict(hdyaw=-14, hdpit=5, hdrol=-3)), (2.60, dict(hdyaw=-20, hdpit=6, hdrol=-4)), (3.20, dict(hdyaw=-17, hdpit=4, hdrol=-3)), (3.55, dict(hdyaw=-4, hdpit=2, hdrol=-1))], loop=4.0)


def stand(t):
    """At ease on the left leg, the right one loose in front; two breaths, a look to the left and one to the right."""
    p = t / 4.0
    b, bl = syc(2 * p - 0.05), syc(2 * p - 0.13)
    w = syc(p - 0.10)
    g = _look(t)
    y = _look(t - 0.09)["hdyaw"]
    c = dict(REST)
    c.update({k: g[k] for k in ("hdyaw", "hdpit", "hdrol")})
    c.update(hx=0.050 + 0.012 * w, hy=0.010, hz=-0.034 + 0.004 * b, hyaw=-7 + 1.5 * w, hpit=-3, hrol=-5.0 - 1.0 * w, syaw=2, spit=2 + 1.0 * b, srol=4 + 0.6 * w, cyaw=5 + 0.13 * y, cpit=1.5 - 2.4 * b, crol=3.0 + 0.6 * syc(p - 0.16),
             lsu=1 + 3.0 * bl, rsu=-1 + 3.0 * bl, **vec("lw", 0.400 + 0.006 * bl, -0.040 + 0.012 * syc(p - 0.2), 0.930 + 0.006 * bl), **vec("rw", -0.385 - 0.006 * bl, -0.085 + 0.016 * syc(p - 0.28), 0.925 + 0.006 * bl),
             lfl=12 + 4 * syc(p - 0.25), rfl=20 + 5 * syc(p - 0.35), lcu=26 + 5 * syc(p - 0.3), rcu=30 + 6 * syc(2 * p - 0.3), lth=8, rth=10, **vec("lp", 0.55, 0.75, -0.2), **vec("rp", -0.55, 0.75, -0.2),
             Lx=0.110, Ly=0.030, Lw=6, Lk=-2, Rx=-0.190, Ry=-0.075, Rw=22, Rk=8, Rp=2 + 2 * max(0.0, w))
    return c


MOVES["stand"] = dict(T=4.0, loop=True, f=stand, feet="LR")

# ---------------------------------------------------------------- running

F_T = 0.50


def lanes(way, sg):
    """Way points whose sideways part is given outwards from the middle."""
    return [(p, a, -sg * o, z) for p, a, o, z in way]


_fw = [(0.31, 0.500, 0.085, 0.170), (0.43, 0.420, 0.104, 0.330), (0.58, 0.010, 0.122, 0.300), (0.74, -0.430, 0.105, 0.215), (0.89, -0.560, 0.085, 0.085)]
_f_roll = [(0.0, 3), (0.06, 4), (0.12, 18), (0.200, 54), (0.31, 84), (0.43, 88), (0.58, 50), (0.74, 6), (0.89, -4)]
_fl, _fr = (Gait(s, F_T, (0, 7.0), d=0.200, at=(sg * 0.080, -0.380), way=lanes(_fw, sg), roll=_f_roll, yaw=[(0, y), (0.5, y + 3)]) for s, sg, y in (("L", 1, 0), ("R", -1, 1)))
_f_arm = Keys([                                             # in the space of the chest: elbows at a right angle and close to the ribs, driven from the shoulder
    (0.42 * F_T, dict(**vec("lw", 0.150, -0.325, 1.345), lfl=12)), (0.66 * F_T, dict(**vec("lw", 0.338, -0.110, 1.142), lfl=-8)), (0.92 * F_T, dict(**vec("lw", 0.330, 0.165, 1.095), lfl=8)), (0.16 * F_T, dict(**vec("lw", 0.345, -0.090, 1.142), lfl=22)),
], loop=F_T, smooth=True)


def pump(arm, t, T, half=0.5):
    """The right arm does what the left one did half a cycle ago."""
    a, b = arm(t), P.mirror(arm(t - half * T))
    k = ("wx", "wy", "wz", "fl")
    return {**{"l" + q: a["l" + q] for q in k}, **{"r" + q: b["r" + q] for q in k}}


def run_f(t):
    p = t / F_T
    up, upl = -cyc(2 * (p - 0.115)), -cyc(2 * (p - 0.185))   # body height; the same later, for all that hangs on it
    s = cyc(p - 0.86)                                       # + left leg in front
    c = dict(REST)
    c.update(_fl(p))
    c.update(_fr(p - 0.5))
    c.update(pump(_f_arm, t, F_T))
    c.update(hx=0.010 * syc(p + 0.15), hy=0.012 * syc(2 * p), hz=-0.060 + 0.045 * up, hyaw=-15 * s, hrol=-4.5 * cyc(p - 0.10), hpit=12 - 2.5 * up, spit=6 + 1.8 * upl, srol=3.0 * cyc(p - 0.12), syaw=12 * cyc(p - 0.88),
             cpit=4 + 2.5 * upl, crol=2.6 * cyc(p - 0.16), cyaw=15 * cyc(p - 0.91), hdyaw=-3 * cyc(p - 0.95), hdpit=6 - 2.5 * upl, hdrol=2 * cyc(p - 0.2), lsu=-4 * upl, rsu=-4 * upl,
             lcu=52, rcu=52, lth=22, rth=22, **vec("lp", 0.42, 0.89, -0.17), **vec("rp", -0.42, 0.89, -0.17))
    return c


MOVES["run_f"] = dict(T=F_T, loop=True, f=run_f, speed=(0, -7.0), feet="LR")

B_T = 0.50
_bw = [(0.36, 0.440, 0.125, 0.060), (0.52, 0.230, 0.140, 0.125), (0.70, -0.190, 0.140, 0.135), (0.87, -0.440, 0.128, 0.075)]
_b_roll = [(0.0, 34), (0.07, 12), (0.14, 2), (0.20, 3), (0.25, 10), (0.36, 14), (0.52, 24), (0.72, 48), (0.88, 46)]
_bl, _br = (Gait(s, B_T, (0, -5.5), d=0.2333333, at=(sg * 0.125, 0.325), way=lanes(_bw, -sg), roll=_b_roll, yaw=[(0, y), (0.5, y + 3)], zout=0.7, zin=-0.8) for s, sg, y in (("L", 1, 6), ("R", -1, 7)))


def guard(c, t, T, a, lean=(0, 0)):
    """Mitts up while running: they only bob and pump a little, he may have to catch at any time."""
    p = t / T
    o = {}
    for s, sg, q in (("l", 1, p), ("r", -1, p - 0.5)):
        k = cyc(q - 0.36)                                   # + arm in front, against the leg of its own side
        u = -cyc(2 * (p - 0.20))
        o.update({**vec(s + "w", sg * (0.285 - 0.035 * k) + lean[0], -0.345 - a * k + lean[1], 1.105 + 0.45 * a * k + 0.024 * u), **vec(s + "f", sg * 0.10, -0.55 + 0.10 * k, 0.82), **vec(s + "n", -sg * 0.55, -0.78, -0.20)})
    o.update({k: READY[k] for k in READY if k[0] in "lr" and k not in o})
    c.update(o)


def run_b(t):
    p = t / B_T
    up, upl = -cyc(2 * (p - 0.125)), -cyc(2 * (p - 0.20))
    s = cyc(p - 0.08)                                       # + left leg behind
    c = dict(READY)
    c.update(_bl(p))
    c.update(_br(p - 0.5))
    guard(c, t, B_T, 0.085, (0, -0.02))
    c.update(hx=0.022 * syc(p + 0.12), hy=0.010 + 0.008 * syc(2 * p), hz=-0.105 + 0.026 * up, hyaw=9 * s, hrol=-3.5 * cyc(p - 0.12), hpit=10 - 1.5 * up, spit=6 + 1.5 * upl, srol=2.4 * cyc(p - 0.14), syaw=-7 * cyc(p - 0.10), cpit=5 + 2.0 * upl,
             crol=2.0 * cyc(p - 0.18), cyaw=-8 * cyc(p - 0.13), hdyaw=0, hdpit=2 - 1.5 * upl, hdrol=1.5 * cyc(p - 0.2), lsu=-3 * upl, rsu=-3 * upl)
    c["lwx"], c["rwx"] = c["lwx"] + 0.022, c["rwx"] - 0.022        # room for a jacket on a big belly
    c.update(**vec("lp", 0.78, 0.36, -0.52), **vec("rp", -0.78, 0.36, -0.52))
    return c


MOVES["run_b"] = dict(T=B_T, loop=True, f=run_b, speed=(0, 5.5), feet="LR")

L_T = 0.46
_lw = dict(d=6 / 28, zout=0.9, zin=-0.9)
_ll = Gait("L", L_T, (-6.5, 0), at=(0.350, 0.115), way=[(0.33, 0.470, -0.140, 0.130), (0.47, 0.320, -0.175, 0.230), (0.62, -0.080, -0.165, 0.215), (0.78, -0.420, -0.130, 0.150), (0.90, -0.500, -0.115, 0.070)],
           roll=[(0.0, 4), (0.06, 4), (0.12, 14), (0.215, 48), (0.33, 74), (0.47, 72), (0.62, 38), (0.78, 6), (0.90, 0)], yaw=[(0, 56), (0.12, 56), (0.215, 56), (0.45, 66), (0.75, 62)], **_lw)
_lr = Gait("R", L_T, (-6.5, 0), at=(0.335, -0.095), way=[(0.33, 0.480, 0.110, 0.140), (0.47, 0.320, 0.160, 0.240), (0.62, -0.070, 0.180, 0.225), (0.78, -0.400, 0.130, 0.150), (0.90, -0.475, 0.100, 0.070)],
           roll=[(0.0, 4), (0.06, 4), (0.12, 16), (0.215, 52), (0.33, 78), (0.47, 74), (0.62, 38), (0.78, 6), (0.90, 0)], yaw=[(0, -62), (0.12, -62), (0.215, -62), (0.45, -70), (0.75, -64)], **_lw)


def run_l(t):
    """To the left: the hips are half turned into it and drive like a run, the right leg crosses in front, chest and eyes stay on the rival."""
    p = t / L_T
    up, upl = -cyc(2 * (p - 0.115)), -cyc(2 * (p - 0.19))
    s = cyc(p - 0.86)                                       # + left leg leading
    c = dict(READY)
    c.update(_ll(p))
    c.update(_lr(p - 0.5))
    guard(c, t, L_T, 0.095, (0.050, 0.0))
    c.update(hx=0.030, hy=0.010 * syc(p), hz=-0.090 + 0.034 * up, hyaw=58 + 11 * s, hrol=7 + 3 * cyc(p - 0.1), hpit=7 - 2 * up, spit=4 + 1.5 * upl, srol=2, syaw=-23 - 6 * cyc(p - 0.89), cpit=4 + 2 * upl, crol=1 + 1.5 * cyc(p - 0.16),
             cyaw=-24 - 6 * cyc(p - 0.92), hdyaw=2, hdpit=3 - 1.5 * upl, hdrol=3 + 1.5 * cyc(p - 0.2), lsu=-3 * upl, rsu=-3 * upl, Lk=8, Rk=8)
    return c


MOVES["run_l"] = dict(T=L_T, loop=True, f=run_l, speed=(6.5, 0), feet="LR")

# ---------------------------------------------------------------- slides

_home = {k: READY[k] for k in READY if k[0] in "LR"}


def slide(low, up, **k):
    """Drops into the first pose of `low` within 0.08. Then the hips run ahead, the body settles on the trailing side and that mitt skips
    over the snow behind him, until he springs up into the stance."""
    deep = {**low[0], **low[1]}
    skip = lambda t, z, h, **m: (t, dict(rwz=deep["rwz"] + z, rfz=deep["rfz"] + 2.6 * z, hz=deep["hz"] + h, **m))
    return Keys([(0.0, READY), (0.036, dict(Rz=0.045, Lz=0.012)), (0.080, low[0]), (0.180, deep), skip(0.218, 0.034, 0.005), skip(0.258, 0.0, 0.0), skip(0.296, 0.026, 0.004),
                 skip(0.332, 0.0, 0.001, **{q: deep[q] for q in ("srol", "crol", "hx", "hrol", "rwx", "rwy")}), (0.400, {**deep, **low[2]}), *up, (0.55, READY)], **k)


_sl = merge(dict(hx=-0.010, hy=0.030, hz=-0.511, hyaw=34, hpit=4, hrol=-17, syaw=-12, spit=5, srol=6, cyaw=-20, cpit=4, crol=6, hdyaw=2, hdpit=2, hdrol=-5),
            foot_at("L", 0.755, -0.135, 58, -24, 0.0, k=0, qw=0.6, qx=0.3, qy=-0.75, qz=0.6), foot_at("R", -0.430, 0.020, -40, 158, 0.008, k=0, t=0, qw=1, qx=-0.35, qy=-0.85, qz=-0.25),
            dict(**vec("lw", 0.360, -0.400, 0.800), **vec("lf", 0.35, -0.60, 0.72), **vec("ln", -0.45, -0.85, -0.10), **vec("rw", -0.560, 0.080, 0.215), **vec("rf", -0.75, 0.10, -0.60), **vec("rn", 0.30, -0.35, -0.88), **vec("lp", 0.60, 0.40, -0.68), **vec("rp", -0.55, 0.80, 0.10), lsu=2, rsu=-4, rcu=4))
_slide_l = slide((_sl, dict(hx=0.025, hz=-0.538, hrol=-19, srol=-7, crol=-8, Lx=_sl["Lx"] + 0.015, lwz=0.780, **vec("rw", -0.530, -0.060, 0.100), **vec("rf", -0.74, 0.02, -0.67), **vec("rn", 0.18, -0.70, -0.62), rcu=8, rsu=-14, rsf=-4),
                  dict(hx=0.020, hz=-0.525, hrol=-12, srol=-1, crol=-2, **vec("rw", -0.500, 0.0, 0.330), rsu=-6)), [
    (0.470, dict(hx=0.050, hy=0.040, hz=-0.300, hyaw=14, hrol=-3, hpit=8, syaw=-4, cyaw=-6, srol=2, crol=1, **vec("rw", -0.330, -0.260, 0.780), **vec("rf", -0.25, -0.55, 0.70), **vec("rn", 0.50, -0.80, -0.20), rsu=0, rsf=0,
                 Lx=0.330, Ly=-0.030, Lw=20, Lp=-4, Lz=0.012, Lqw=0, **foot_at("R", -0.300, 0.120, -8, 66, 0.012, t=0.8, qw=0.4))),
    (0.515, dict(hx=0.012, hz=-0.120, hyaw=3, hrol=0, hpit=6, syaw=0, cyaw=0, srol=0, crol=0, Lx=0.215, Ly=0.012, Lw=7, Lp=0, Lz=0, Rx=-0.215, Ry=0.012, Rw=7, Rp=14, Rz=0, Rt=1, Rqw=0)),
])
MOVES["slide_l"] = dict(T=0.55, loop=False, f=_slide_l, speed=(8.9, 0), first=("ready", 0), last=("ready", 0))

_sf = merge(dict(hx=-0.010, hy=0.060, hz=-0.512, hyaw=-10, hpit=-6, hrol=-2, syaw=5, spit=6, srol=0, cyaw=8, cpit=6, crol=2, hdyaw=0, hdpit=2, hdrol=0),
            foot_at("L", 0.150, -0.600, 6, -20, 0.0, k=6), foot_at("R", -0.165, 0.190, -4, 160, 0.026, k=0, t=0, qw=1, qx=-0.15, qy=-0.90, qz=-0.35),
            dict(**vec("lw", 0.385, -0.400, 0.760), **vec("lf", 0.25, -0.70, 0.62), **vec("ln", -0.50, -0.78, -0.25), **vec("rw", -0.520, 0.200, 0.560), **vec("rf", -0.70, 0.35, -0.60), **vec("rn", 0.20, -0.75, -0.60), **vec("rp", -0.45, 0.75, 0.10), lsu=2, rsu=2, rcu=6))
_slide_f = slide((_sf, dict(hx=0.030, hz=-0.539, hpit=-9, hrol=-6, srol=-12, crol=-12, lwz=0.740, Ly=_sf["Ly"] - 0.015, **vec("rw", -0.370, 0.250, 0.100), **vec("rf", -0.26, 0.62, -0.74), **vec("rn", 0.42, -0.74, -0.58), rcu=8, rsu=-14, rsf=-6),
                  dict(hx=0.012, hz=-0.525, hpit=2, spit=9, hrol=-3, srol=-3, crol=-2, **vec("rw", -0.480, 0.080, 0.450), **vec("rf", -0.82, -0.02, -0.40), **vec("rn", 0.32, -0.78, -0.50), rsu=-6)), [
    (0.470, dict(hx=0.0, hy=0.030, hz=-0.300, hyaw=-3, hpit=9, syaw=1, cyaw=2, **vec("rw", -0.350, -0.250, 0.820), **vec("rf", -0.25, -0.55, 0.70), **vec("rn", 0.50, -0.80, -0.20), rsu=0, rsf=0, hrol=0, srol=0, crol=0, Lx=0.200, Ly=-0.190, Lw=7, Lp=-4, Lz=0.012, **foot_at("R", -0.200, 0.150, 4, 62, 0.012, t=0.8, qw=0.4))),
    (0.515, dict(hz=-0.120, hyaw=0, hpit=6, syaw=0, cyaw=0, Lx=0.215, Ly=0.012, Lw=7, Lp=0, Lz=0, Rx=-0.215, Ry=0.012, Rw=7, Rp=14, Rz=0, Rt=1, Rqw=0)),
])
MOVES["slide_f"] = dict(T=0.55, loop=False, f=_slide_f, speed=(0, -8.9), first=("ready", 0), last=("ready", 0))

_sb = merge(dict(hx=0.010, hy=0.150, hz=-0.514, hyaw=8, hpit=14, hrol=2, syaw=-3, spit=11, srol=-1, cyaw=-6, cpit=9, crol=-3, hdyaw=0, hdpit=0, hdrol=0),
            foot_at("L", 0.170, 0.020, 14, 26, 0.0, k=14), foot_at("R", -0.185, 0.090, 18, 40, 0.0, k=16),
            dict(**vec("lw", 0.330, -0.400, 0.640), **vec("lf", 0.22, -0.75, 0.55), **vec("ln", -0.45, -0.75, -0.45), **vec("rw", -0.520, -0.290, 0.350), **vec("rf", -0.50, -0.45, -0.72), **vec("rn", 0.25, -0.70, -0.60), **vec("rp", -0.90, 0.30, 0.05), lsu=0, rsu=-2, rcu=4))
_slide_b = slide((_sb, dict(hx=0.036, hz=-0.541, hpit=17, srol=-13, crol=-14, lwz=0.620, **vec("rw", -0.430, -0.310, 0.100), **vec("rf", -0.34, -0.56, -0.76), **vec("rn", 0.85, -0.10, -0.25), rcu=8, rsu=-15, rsf=0),
                  dict(hx=0.015, hz=-0.525, hpit=13, srol=-3, crol=-5, **vec("rw", -0.430, -0.310, 0.420), rsu=-6)), [
    (0.470, dict(hx=0.0, hy=0.080, hz=-0.300, hyaw=2, hpit=12, spit=7, cpit=6, cyaw=-1, **vec("rw", -0.330, -0.360, 0.780), **vec("rf", -0.15, -0.60, 0.70), **vec("rn", 0.50, -0.80, -0.20), rsu=0, rsf=0, srol=0, crol=0, Lx=0.205, Ly=0.012, Lw=9, Lp=10, Lz=0.004, Rx=-0.205, Ry=0.020, Rw=10, Rp=16, Rz=0.004)),
    (0.515, dict(hz=-0.120, hyaw=0, hpit=6, cyaw=0, Lx=0.215, Ly=0.012, Lw=7, Lp=0, Lz=0, Rx=-0.215, Ry=0.012, Rw=7, Rp=4, Rz=0)),
])
MOVES["slide_b"] = dict(T=0.55, loop=False, f=_slide_b, speed=(0, 8.9), first=("ready", 0), last=("ready", 0))
LOW = _slide_f(0.24)                                       # low on one shin: the pose reach_low comes from


# ---------------------------------------------------------------- in the air

def fall(t):
    """On the way down: legs reach for the ground, arms out for balance, small quick movements."""
    p = t / 0.6
    s, q = syc(p), cyc(p)
    f = lambda d: syc(2 * (p - d))
    c = dict(READY)
    c.update(hx=0, hy=0.030, hz=-0.035 + 0.006 * f(0), hpit=7, hyaw=4 * s, hrol=2.5 * s, spit=4, cpit=3 + 1.5 * f(0.1), syaw=-3 * s, cyaw=-4 * syc(p - 0.05), srol=-1.5 * s, crol=-2 * syc(p - 0.06), hdpit=10, hdyaw=0,
             **vec("lw", 0.545, -0.150 + 0.02 * q, 1.330 + 0.045 * f(0.05)), **vec("rw", -0.530, -0.165 - 0.02 * q, 1.300 + 0.045 * f(0.12)), **vec("lf", 0.62, -0.40, 0.55 + 0.18 * f(0.14)), **vec("rf", -0.62, -0.42, 0.50 + 0.18 * f(0.20)),
             **vec("ln", -0.10, -0.70, -0.62), **vec("rn", 0.10, -0.70, -0.62), **vec("lp", 0.25, 0.65, -0.72), **vec("rp", -0.25, 0.65, -0.72), lcu=2, rcu=2, lth=-6, rth=-6, lsu=5, rsu=5,
             Lx=0.215, Ly=0.012 - 0.075 * s, Lz=0.0, Lp=24, Lw=7, Lt=0.5, Rx=-0.215, Ry=0.012 + 0.075 * s, Rz=0.014, Rp=34, Rw=7, Rt=0.5)
    return c


MOVES["fall"] = dict(T=0.60, loop=True, f=fall)
FALL0 = fall(0.0)

_jump = Keys([
    # the last push: knees and toes nearly straight, arms already flying up
    (0.00, dict(hx=0, hy=0.010, hz=0.005, hpit=9, spit=4, cpit=2, hdpit=-2, hyaw=-4, cyaw=4, hrol=0, crol=0, **vec("lw", 0.350, -0.400, 1.330), **vec("rw", -0.330, -0.400, 1.250), **vec("lf", 0.18, -0.55, 0.80), **vec("rf", -0.18, -0.60, 0.76), **vec("ln", -0.45, -0.80, -0.25), **vec("rn", 0.45, -0.80, -0.25), lsu=4, rsu=2,
                Lx=0.190, Ly=0.020, Lz=0, Lp=36, Lw=6, Rx=-0.190, Ry=0.060, Rz=0, Rp=42, Rw=8, Lt=1, Rt=1)),
    (0.060, dict(hy=-0.005, hz=0.035, hpit=-1, spit=-4, cpit=-7, hdpit=-14, crol=3, **vec("lw", 0.330, -0.270, 1.730), **vec("rw", -0.360, -0.330, 1.560), **vec("lf", 0.16, -0.20, 0.96), **vec("rf", -0.20, -0.35, 0.90), lsu=12, rsu=8,
                 Lx=0.150, Ly=0.075, Lz=-0.045, Lp=66, Rx=-0.150, Ry=0.150, Rz=-0.025, Rp=70, Lt=0.4, Rt=0.4)),
    (0.115, dict(hz=0.040, hpit=1, spit=-3, cpit=-6, hdpit=-13, **vec("lw", 0.350, -0.250, 1.760), **vec("rw", -0.400, -0.300, 1.600), Ly=0.040, Lz=0.030, Lp=58, Ry=0.190, Rz=0.035, Rp=74)),
    (0.225, dict(hy=0.020, hz=0.015, hpit=12, spit=6, cpit=3, crol=1, hdpit=2, hyaw=-6, cyaw=6, **vec("lw", 0.480, -0.250, 1.500), **vec("rw", -0.500, -0.260, 1.430), **vec("lf", 0.50, -0.35, 0.78), **vec("rf", -0.52, -0.36, 0.74), Lx=0.170, Ly=-0.190, Lz=0.310, Lp=22, Rx=-0.170, Ry=0.080, Rz=0.235, Rp=46, Lt=0.3, Rt=0.3)),
    (0.330, dict(hz=-0.018, hpit=10, spit=5, cpit=3, hdpit=8, Lx=0.195, Ly=-0.100, Lz=0.130, Lp=18, Rx=-0.195, Ry=0.060, Rz=0.120, Rp=36)),
    (0.40, FALL0),
], base=READY, drag=dict(hdpit=0.012))
MOVES["jump"] = dict(T=0.40, loop=False, f=arcs(_jump), last=("fall", 0))

_land = Keys([
    # he comes down at nearly 4 m/s: the legs take that speed out of the body evenly, arms and head go on a little longer
    (0.00, {**FALL0, "Rz": 0.0}),
    (0.024, dict(hz=-0.122, Lp=0, Rp=5)),
    (0.050, dict(hz=-0.204, hy=0.062, hpit=14, spit=7, cpit=5, hdpit=8)),
    (0.078, dict(hz=-0.262, hy=0.082, hpit=19, hrol=1, spit=10, cpit=8, hdpit=11, **vec("lw", 0.480, -0.300, 0.880), **vec("rw", -0.470, -0.270, 0.820), **vec("lf", 0.40, -0.75, 0.05), **vec("rf", -0.42, -0.72, -0.05), **vec("ln", -0.20, -0.45, -0.85), **vec("rn", 0.20, -0.45, -0.85), lsu=-6, rsu=-6, Lp=0, Rp=0, Lk=15, Rk=15)),
    (0.108, dict(hz=-0.286, hpit=20, spit=11, cpit=10, hdpit=13, **vec("lw", 0.465, -0.330, 0.810), **vec("rw", -0.455, -0.310, 0.760))),
    (0.160, dict(hz=-0.215, hpit=13, spit=8, cpit=8, hdpit=9)),
    (0.225, dict(hz=-0.092, hy=0.040, hpit=4, spit=2.5, cpit=2, hdpit=2, **vec("lw", 0.275, -0.370, 1.110), **vec("rw", -0.275, -0.365, 1.115), lsu=2, rsu=2)),
    (0.28, READY),
], drag=dict(hdpit=0.010))
MOVES["land"] = dict(T=0.28, loop=False, f=_land, first=("fall", 0), last=("ready", 0), feet="LR")

# ---------------------------------------------------------------- packing snow

K_T, K_R, K_C = 0.60, 0.16, (0, -0.42, 0.62)
_kneel = merge(dict(hx=0.0, hy=0.120, hz=-0.440, hyaw=-14, hpit=8, hrol=-3, syaw=4, spit=10, srol=1, cyaw=8, cpit=10, crol=2),
               foot_at("L", 0.352, -0.205, 30, 0, 0.0, k=30), foot_at("R", -0.175, 0.400, 2, 82, 0.0, t=1, qw=1, qx=-0.10, qy=-0.80, qz=-0.60))


def pack(t):
    """Presses and turns the snow: one palm goes over the top while the other comes up from below."""
    p = t / K_T
    a = math.radians(33 + 35 * syc(p))
    q = syc(2 * p + 0.10)                                   # two presses per cycle
    tip = 0.20 * syc(p + 0.2)
    c = merge(READY, _kneel)
    n = unit(V(math.cos(a), 0.30 + tip, math.sin(a)))
    m = unit(V(-math.cos(a), 0.30 - tip, -math.sin(a)))
    c.update(bx=K_C[0], by=K_C[1], bz=K_C[2], br=K_R, lho=1, rho=1, **vec("lc", *n), **vec("rc", *m), lfr=2, rfr=2, **vec("lf", -0.30 - 0.15 * syc(p), -0.90, 0.10), **vec("rf", 0.30 - 0.15 * syc(p), -0.90, 0.10), lcu=curl(K_R), rcu=curl(K_R), lth=6, rth=6, **vec("lp", 0.88, 0.32, -0.05 + 0.2 * syc(p)), **vec("rp", -0.85, 0.35, -0.25 - 0.2 * syc(p)),
             hz=-0.440 - 0.008 * q, crol=2 + 5 * syc(p - 0.03), cyaw=8 - 4 * syc(p), cpit=10 + 2.5 * q, hdpit=15 + 2 * syc(2 * p - 0.1), hdyaw=2 * syc(p - 0.1), hdrol=4 * syc(p - 0.06), lsu=4 + 6 * syc(p), rsu=4 - 6 * syc(p), lsf=4 + 3 * q, rsf=4 + 3 * q)
    return c


_spot = lambda c, s: (c[s + "x"], c[s + "y"], c[s + "w"])
_packer = lambda t: (*K_C, K_R)
MOVES["pack"] = dict(T=K_T, loop=True, f=pack, ball=_packer, feet="LR")
_p0 = freed(pack(0.0))
_pack_in = Keys([
    (0.00, READY),
    (0.075, dict(hy=0.100, hz=-0.340, hyaw=-10, hpit=18, spit=12, cpit=11, cyaw=6, hdpit=16, **vec("lw", 0.330, -0.420, 0.560), **vec("rw", -0.330, -0.420, 0.520), **vec("lf", 0.05, -0.62, -0.78), **vec("rf", -0.05, -0.62, -0.78), **vec("ln", -0.70, -0.35, -0.35), **vec("rn", 0.70, -0.35, -0.35), lcu=10, rcu=10)),
    (0.145, dict(hy=0.135, hz=-0.455, hyaw=-14, hpit=26, spit=16, cpit=16, hdpit=22, lsu=-4, rsu=-4, **vec("lw", 0.200, -0.525, 0.205), **vec("rw", -0.215, -0.510, 0.190), **vec("lf", -0.15, -0.72, -0.62), **vec("rf", 0.15, -0.72, -0.62), **vec("ln", -0.85, -0.10, 0.30), **vec("rn", 0.85, -0.10, 0.30), lcu=24, rcu=24)),
    (0.215, dict(hpit=18, spit=14, cpit=14, hdpit=20, **vec("lw", 0.170, -0.505, 0.470), **vec("rw", -0.205, -0.470, 0.370))),
    (0.30, _p0),
    # the right foot goes back and the knee comes down; the left one steps out in front
    *stride("R", 0.0, 0.140, _spot(READY, "R"), _spot(_kneel, "R"), 0.055, 46, (-0.205, 0.250, 5), off=0, on=_kneel["Rp"]), (0.070, dict(Rqw=0.45)), (0.140, dict(Rqw=1)),
    *stride("L", 0.150, 0.250, _spot(READY, "L"), _spot(_kneel, "L"), 0.045, 10, off=8, on=0),
], base=dict(bx=K_C[0], by=K_C[1], bz=K_C[2], br=K_R), drag=dict(hdpit=0.01))
MOVES["pack_in"] = dict(T=0.30, loop=False, f=_pack_in, first=("ready", 0), last=("pack", 0), feet="LR")

import moves_swing
moves_swing.finish(FALL0)
