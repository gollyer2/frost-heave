"""The big stomp, a laugh, a wave, "come on, throw it here", and holding something out with both mitts."""
from moves_base import *
import moves_ground as G

MOVES = {}
HOME = freed(G.stand(0.0))                                 # at ease, hands held in the space of Root
only = lambda c, ks: {k: c[k] for k in ks}
LEGS = [k for k in REST if k[0] in "LR"]
ARMS = [k for k in REST if k[0] in "lr"]
HANDS = [k for k in ARMS if k[1:] in ("fx", "fy", "fz", "nx", "ny", "nz", "px", "py", "pz", "cu", "th", "su", "sf")]


# ---------------------------------------------------------------- joy: everything goes up on one leg and comes down at once

_rfist, _lopen = dict(rcu=70, rth=32), dict(lcu=4, lth=-14)
_stomp = Keys([
    (0.000, READY),
    # gathers over the right leg: left knee and right fist go up, the right side gets long
    (0.075, dict(hx=-0.060, hy=0.045, hz=-0.120, hyaw=3, hpit=3, hrol=-2, cyaw=4, cpit=0, hdpit=-2, **vec("rw", -0.330, -0.330, 1.290), **vec("rf", -0.12, -0.35, 0.93), **vec("rn", 0.75, -0.62, -0.05), **vec("rp", -0.75, 0.05, -0.60),
                 **vec("lw", 0.300, -0.410, 1.020), **vec("lf", 0.20, -0.75, 0.60), **vec("ln", -0.40, -0.70, -0.55), rcu=52, rth=20, lcu=20)),
    (0.265, dict(hx=-0.118, hy=0.030, hz=0.022, hyaw=12, hpit=-8, hrol=-7, syaw=2, spit=-5, srol=6, cyaw=4, cpit=-11, crol=8, hdyaw=0, hdpit=-16, hdrol=5, **vec("rw", -0.330, 0.020, 1.900), **vec("rf", -0.12, 0.12, 0.98), **vec("rn", 0.80, -0.55, 0.15), **vec("rp", -0.90, -0.30, -0.20), rsu=12, **_rfist,
                 **vec("lw", 0.430, -0.330, 1.180), **vec("lf", 0.55, -0.70, 0.45), **vec("ln", -0.20, -0.55, -0.80), **vec("lp", 0.55, 0.30, -0.78), lcu=10, lth=-8)),
    (0.325, dict(hx=-0.100, hz=0.038, hpit=-8, cpit=-12, crol=9, hdpit=-18, rwz=1.930, rwy=0.035)),
    # down: the boot, then the fist, then the other arm
    (0.392, dict(hx=-0.055, hz=-0.060, hy=0.030, hyaw=2, hpit=3, hrol=-2, spit=3, srol=1, cyaw=-2, cpit=2, crol=1, hdpit=-6, hdrol=2, **vec("rw", -0.400, -0.300, 1.440), **vec("rf", -0.05, -0.60, 0.80), **vec("rn", 0.85, -0.30, -0.25), **vec("rp", -0.60, 0.72, -0.35), rsu=4)),
    (0.440, dict(hx=0.000, hz=-0.165, hy=0.015, hyaw=-7, hpit=13, hrol=2, spit=9, srol=-3, cyaw=-10, cpit=8, crol=-5, hdpit=2, hdrol=-2, **vec("rw", -0.405, -0.250, 0.960), **vec("rf", 0.02, -0.92, -0.20), **vec("rn", 0.92, 0.05, 0.10), **vec("rp", -0.42, 0.90, 0.00), rsu=-4,
                 **vec("lw", 0.600, -0.300, 1.060), **vec("lf", 0.80, -0.50, 0.10), **vec("ln", 0.10, -0.30, -0.95))),
    (0.510, dict(hx=0.040, hz=-0.262, hy=0.002, hyaw=-12, hpit=17, hrol=3, spit=11, srol=-4, cyaw=-17, cpit=9, crol=-8, hdpit=6, hdrol=-4, **vec("rw", -0.400, 0.050, 0.700), **vec("rf", 0.10, -0.55, -0.82), **vec("rn", 0.97, 0.10, 0.10), rsu=-8, rsf=-6,
                 **vec("lw", 0.670, -0.200, 1.130), **vec("lf", 0.92, -0.20, 0.30), **vec("ln", 0.30, -0.10, -0.95), **vec("lp", 0.20, 0.80, -0.55), **_lopen)),
    # chin up; the fist shakes once more
    (0.640, dict(hx=0.044, hz=-0.205, hy=-0.012, hpit=10, spit=5, cyaw=-15, cpit=-3, crol=-6, hdpit=-23, hdrol=-6, **vec("rw", -0.405, 0.030, 0.800), lwz=1.235, lwx=0.690, lwy=-0.150, lsu=5)),
    (0.735, dict(hz=-0.200, cpit=-4, hdpit=-26, rwz=0.830, rwy=0.005, lwz=1.225)),
    (0.810, dict(hz=-0.232, hpit=11, cpit=1, cyaw=-18, crol=-8, hdpit=-23, rwz=0.745, rwy=0.060, lwz=1.180, lwx=0.680)),
    (0.930, dict(hx=0.020, hz=-0.205, hy=0.010, hpit=9, hrol=2, spit=4, srol=-3, cyaw=-13, cpit=-2, crol=-5, hdpit=-21, hdrol=-4, rwz=0.790, rwy=0.020, lwz=1.180, lwx=0.660)),
    # and back into the stance
    (1.120, dict(hx=-0.020, hy=0.045, hz=-0.130, hyaw=-3, hpit=6, hrol=0, syaw=0, spit=4, srol=0, cyaw=-3, cpit=2, crol=-1, hdpit=-6, hdrol=-1, **vec("rw", -0.360, -0.240, 0.930), **vec("rf", -0.05, -0.80, 0.25), **vec("rn", 0.80, -0.45, -0.20), **vec("rp", -0.60, 0.55, -0.55),
                 **vec("lw", 0.470, -0.340, 1.060), **vec("lf", 0.45, -0.70, 0.50), **vec("ln", -0.25, -0.65, -0.65), **vec("lp", 0.55, 0.50, -0.62), rcu=44, rth=16, lcu=10, lth=-4, lsu=2, rsu=0, rsf=0)),
    (1.300, dict(hx=0.0, hz=-0.106, hyaw=0, hpit=5, cyaw=0, spit=3.5, cpit=3.5, crol=0, hdpit=2, hdrol=0, **vec("rw", -0.262, -0.368, 1.072), **vec("lw", 0.268, -0.374, 1.082), **only(READY, HANDS))),
    (1.400, READY),
    # boots
    (0.000, only(READY, LEGS)), (0.040, dict(Lz=0.0, Lp=16)), (0.075, dict(Lx=0.205, Ly=-0.010, Lz=0.090, Lp=30)), (0.265, dict(Lx=0.150, Ly=-0.215, Lw=10, Lz=0.500, Lp=22, Lt=0.4, Lk=10, Rp=24, Rz=0.0)), (0.325, dict(Lx=0.165, Ly=-0.225, Lz=0.500, Lp=8, Rp=28)),
    (0.392, dict(Lx=0.250, Ly=-0.205, Lz=0.190, Lp=-4, Lw=15, Rp=6)), (0.434, dict(Lx=0.285, Ly=-0.190, Lw=17, Lk=12, Rp=0)), (0.440, dict(Lz=0.0, Lp=0, Lt=1)),
    (0.510, dict(Rp=0)), (0.640, dict(Rp=6)), (0.735, dict(Rp=7)), (0.810, dict(Rp=3)), (0.930, dict(Rp=0)),
    *stride("L", 0.950, 1.150, (0.285, -0.190, 17), (0.215, 0.012, 7), 0.055, 18, off=0, on=0),
], base=READY, drag=dict(hdpit=0.015, hdrol=0.02))
MOVES["win_b"] = dict(T=1.40, loop=False, f=arcs(_stomp), first=("ready", 0), last=("ready", 0), feet="LR")


# ---------------------------------------------------------------- a laugh that shakes the whole body

L_T = 1.60
# ha, ha-ha-ha, a pause, ha-ha, and a deep breath: when, how strong
_ha = ((0.06, 1.00), (0.25, 0.70), (0.41, 0.62), (0.56, 0.40), (0.90, 0.86), (1.07, 0.50))


def _shakes(t, up=0.055, down=0.125):
    """1 at the top of a strong "ha": quick up, slower down."""
    s = 0.0
    for a, k in _ha:
        x = (t - a + up) % L_T
        s += k * (sstep(0, up, x) if x < up else 1 - sstep(up, up + down, x))
    return s


_sway = Keys([
    (0.00, dict(hx=0.042, hy=-0.022, hz=-0.050, hpit=-8, hrol=-4, spit=-6, srol=4, cyaw=6, cpit=-9, crol=4, hdyaw=-4, hdpit=-32, hdrol=6)),
    (0.45, dict(hx=0.030, hy=-0.010, hz=-0.064, hpit=-5, hrol=-2, spit=-3, srol=2, cyaw=3, cpit=-5, crol=1, hdyaw=3, hdpit=-27, hdrol=-1)),
    (0.74, dict(hx=0.020, hy=0.000, hz=-0.076, hpit=-1, hrol=-1, spit=1, srol=0, cyaw=-1, cpit=-1, crol=-3, hdyaw=9, hdpit=-19, hdrol=-8)),
    (1.05, dict(hx=0.022, hy=0.000, hz=-0.074, hpit=-1, hrol=-1, spit=1, srol=0, cyaw=-1, cpit=-1, crol=-4, hdyaw=9, hdpit=-20, hdrol=-9)),
    (1.38, dict(hx=0.038, hy=-0.020, hz=-0.042, hpit=-8, hrol=-3, spit=-6, srol=3, cyaw=5, cpit=-12, crol=2, hdyaw=1, hdpit=-35, hdrol=0)),
], loop=L_T, smooth=True, base=HOME)
# where the mitts lie on the jacket at rest, which way it looks there, which way the fingers point, and which bones carry it
_spots = {
    "l": (V(0.192, -0.058, 1.005), V(0.92, -0.45, 0.13), V(-0.24, -0.66, -0.71), (("Hips", 0.72), ("Spine", 0.22), ("Chest", 0.06))),
    "r": (V(-0.053, -0.190, 1.100), V(-0.20, -0.97, 0.05), V(0.93, -0.15, -0.34), (("Hips", 0.19), ("Spine", 0.51), ("Chest", 0.30))),
}


def rest_on(c, spots, thick=0.060):
    """Lays the mitts on the body: they go along with the cloth under them."""
    i = {}
    solve(c, i, legs=False)
    o = {}
    for p, (at, look, along, bones) in spots.items():
        x = sum(w * (i["D"][b] @ (at - P.HEAD[b]) + i["X"][b]) for b, w in bones)
        n, f = (unit(sum(w * (i["D"][b] @ v) for b, w in bones)) for v in (look, along))
        f = unit(f - n * float(f @ n))
        o.update({**vec(p + "w", *(x + n * thick - f * 0.100)), **vec(p + "f", *f), **vec(p + "n", *(-n)), p + "sp": 0, p + "hs": 0, p + "fr": 1, p + "ho": 0})
    return o


def laugh(t):
    """He holds his belly and his hip, the shoulders jump, the head falls back for a breath."""
    c = _sway(t)
    h, hb, hh, hk = _shakes(t), _shakes(t - 0.018), _shakes(t - 0.045), _shakes(t - 0.030)
    c["spit"] += 3.2 * hb
    c["cpit"] += 5.5 * hb
    c["crol"] += 1.2 * hb
    c["hz"] -= 0.018 * hk
    c["hpit"] += 1.6 * hk
    c["hdpit"] += 8.0 * hh
    c["hdrol"] += 1.6 * hh
    air = sstep(1.18, 1.46, t) * (1 - sstep(1.52, 1.62, t))
    c.update(lsu=3 + 15 * h + 7 * air, rsu=2 + 16 * _shakes(t - 0.010) + 7 * air, lsf=-4 - 3 * air, rsf=4 - 4 * air, lcu=9 + 5 * h, rcu=20 + 6 * h, lth=-4, rth=-2, **vec("lp", 0.92, 0.36, -0.10), **vec("rp", -0.92, 0.10, -0.30))
    c.update(rest_on(c, _spots))
    return c


MOVES["laugh"] = dict(T=L_T, loop=True, f=laugh, feet="LR")


# ---------------------------------------------------------------- a wave from the shoulder

_out = dict(hx=0.058, hz=-0.030, hrol=-7, srol=7, cyaw=2, crol=9, cpit=-2, hdrol=5, hdyaw=-3, **vec("rw", -0.520, -0.080, 1.735), **vec("rf", -0.62, -0.10, 0.78), **vec("rn", 0.05, -0.98, -0.10), Rp=9)
_in = dict(hx=0.052, hz=-0.024, hrol=-6, srol=5, cyaw=-3, crol=5, cpit=-3, hdrol=2, hdyaw=-6, **vec("rw", -0.215, -0.120, 1.875), **vec("rf", 0.16, -0.06, 0.98), **vec("rn", 0.10, -0.98, -0.08), Rp=14)
_wave = Keys([
    (0.000, HOME),
    (0.080, dict(hz=-0.050, crol=2, rsu=6, **vec("rw", -0.480, -0.140, 0.980), **vec("rf", -0.20, -0.45, -0.85), rcu=16)),
    (0.180, dict(hx=0.056, hz=-0.040, hrol=-6, srol=6, crol=6, hdpit=-3, hdrol=3, rsu=10, **vec("rw", -0.640, -0.200, 1.330), **vec("rf", -0.80, -0.35, -0.10), **vec("rn", 0.20, -0.75, -0.62), **vec("rp", -0.45, 0.50, -0.74), rcu=8, rth=-8, Rp=6)),
    (0.330, dict(_in, rsu=13, **vec("rf", -0.20, -0.05, 0.98), **vec("rp", -0.90, -0.10, -0.40), rcu=5, rth=-12)),
    (0.640, _out), (0.960, _in), (1.260, dict(_out, hdrol=4, Rp=7)),
    (1.440, dict(hx=0.054, hz=-0.036, hrol=-6, srol=5, crol=5, cyaw=4, hdrol=1, hdyaw=-4, rsu=6, **vec("rw", -0.640, -0.170, 1.330), **vec("rf", -0.72, -0.20, 0.66), **vec("rn", 0.20, -0.93, -0.30), **vec("rp", -0.55, 0.45, -0.70), Rp=4)),
    (1.590, dict(hx=0.050, hz=-0.042, hrol=-5, srol=4, crol=2.5, cyaw=5, hdrol=-1, rsu=0, **vec("rw", -0.440, -0.120, 0.945), **vec("rf", -0.42, -0.45, -0.60), **vec("rn", 0.80, -0.35, -0.45), rcu=20, rth=0, Rp=2)),
    (1.700, dict(**vec("rw", -0.352, -0.060, 0.903), **vec("rf", 0.02, -0.40, -0.90), **vec("rn", 0.97, 0.02, 0.0))),
    (1.800, HOME),
    # the other arm goes out a little against it
    (0.330, dict(**vec("lw", 0.462, -0.040, 0.905), lsu=-2, lcu=16)), (0.640, dict(**vec("lw", 0.500, -0.060, 0.925))), (0.960, dict(**vec("lw", 0.470, -0.035, 0.908))), (1.260, dict(**vec("lw", 0.495, -0.060, 0.922), lcu=14)), (1.590, dict(**vec("lw", 0.425, -0.030, 0.884), lsu=1)),
    (0.330, dict(hdpit=-5)), (1.260, dict(hdpit=-4)),
], base=HOME, drag=dict(crol=0.02))


def _late(k, drag, end):
    """Some controls come late, but everything is home at the end."""
    def f(t):
        c = k(t)
        for n, d in drag.items():
            c[n] = k(t - d * (1 - sstep(end - 0.30, end - 0.05, t)))[n]
        return c
    f.ch = k.ch
    f.loop = None
    return f


MOVES["wave"] = dict(T=1.80, loop=False, f=arcs(_late(_wave, dict(rfx=0.05, rfy=0.05, rfz=0.05, hdrol=0.05, hdyaw=0.04), 1.80), "r"), first=("stand", 0), last=("stand", 0), feet="LR")


# ---------------------------------------------------------------- come on, throw it here

_open = dict(hx=0.004, hy=0.045, hz=-0.120, hyaw=-4, hpit=11, hrol=-1, syaw=1, spit=7, srol=1, cyaw=2, cpit=5, crol=1, hdyaw=0, hdpit=0, hdrol=2, **vec("lw", 0.250, -0.450, 1.010), **vec("lf", 0.12, -0.80, 0.56), **vec("ln", -0.28, -0.50, 0.80), **vec("lp", 0.62, 0.42, -0.66),
             **vec("rw", -0.235, -0.500, 1.000), **vec("rf", -0.06, -0.97, 0.12), **vec("rn", 0.12, -0.12, 0.98), **vec("rp", -0.72, 0.35, -0.60), lcu=8, rcu=6, lth=-10, rth=-12, lsf=5, rsf=8, lsu=0, rsu=0)
_scoop = dict(hy=0.058, hz=-0.092, hpit=7, spit=3, cpit=-2, cyaw=7, hdpit=-8, hdrol=5, **vec("rw", -0.175, -0.330, 1.150), **vec("rf", 0.36, 0.02, 0.93), **vec("rn", 0.05, 0.98, 0.05), rcu=54, rth=10, rsf=2, rsu=4, lwz=1.030, lwy=-0.440)
_beckon = Keys([
    (0.000, HOME),
    (0.075, dict(hz=-0.075, hy=0.025, hpit=3, spit=4, **vec("rw", -0.330, -0.220, 0.900), **vec("lw", 0.370, -0.190, 0.890), rsf=6, lsf=4)),
    (0.220, _open), (0.285, dict(_open, hz=-0.124)),
    (0.430, _scoop), (0.470, dict(rwz=1.158)), (0.625, dict(_open, hz=-0.128, hpit=12, hdrol=0, hdpit=1)), (0.790, dict(_scoop, hz=-0.084, rwz=1.180, rwy=-0.312, rwx=-0.160, cpit=-4, hdpit=-10, hdrol=6)), (0.835, dict(rwz=1.186)),
    (0.980, dict(_open, hz=-0.100, hpit=7, spit=4, cpit=2, hdrol=3, hdpit=-3, **vec("rw", -0.300, -0.400, 0.985), **vec("rf", -0.10, -0.92, 0.0), lwz=0.975, lwy=-0.380)),
    (1.180, dict(hx=0.040, hy=0.018, hz=-0.055, hyaw=-6, hpit=0, hrol=-4, spit=3, srol=3, cyaw=4, cpit=1, crol=2, hdrol=0, hdyaw=-3, hdpit=1, **vec("rw", -0.365, -0.170, 0.895), **vec("rf", 0.02, -0.60, -0.75), **vec("rn", 0.95, -0.10, 0.12), **vec("lw", 0.410, -0.130, 0.878), **vec("lf", 0.02, -0.55, -0.80), **vec("ln", -0.95, -0.05, 0.10), rcu=20, rth=4, lcu=18, lth=2)),
    (1.310, dict(HOME, rwy=-0.060, lwy=-0.030)), (1.400, HOME),
], base=HOME)
MOVES["beckon"] = dict(T=1.40, loop=False, f=arcs(_late(_beckon, dict(rfx=0.03, rfy=0.03, rfz=0.03, rnx=0.03, rny=0.03, rnz=0.03, rcu=0.04, hdpit=0.03, hdrol=0.04), 1.40)), first=("stand", 0), last=("stand", 0), feet="LR")


# ---------------------------------------------------------------- holds something small out in front

GIVE_AT, GIVE_IN, GIVE_T = V(0, -0.45, 0.95), 0.60, 1.80   # the middle between the palms; the part from 0.60 on repeats after 1.80


def _bowl():
    """Both palms look up and a little at each other, the edges of the mitts touch."""
    o = {}
    for p, sg in (("l", 1), ("r", -1)):
        n = unit(V(-sg * 0.42, 0.10, 0.90))
        f = V(-sg * 0.16, -0.95, 0.10)
        f = unit(f - n * float(f @ n))
        o.update({**vec(p + "w", *(GIVE_AT + V(sg * 0.080, 0, 0) - f * 0.100 - n * 0.050)), **vec(p + "f", *f), **vec(p + "n", *n), **vec(p + "p", sg * 0.66, 0.34, -0.66), p + "cu": 16, p + "th": -4, p + "sp": 0, p + "hs": 0, p + "fr": 1, p + "ho": 0})
    return o


_held = Keys([
    (0.00, dict(hx=0.018, hy=0.055, hz=-0.080, hyaw=-3, hpit=11, hrol=-2, syaw=1, spit=8, srol=1, cyaw=2, cpit=8, crol=1, hdyaw=0, hdpit=27, hdrol=-2, lsu=0, rsu=0, lsf=6, rsf=6)),
    (0.42, dict(hx=0.020, hz=-0.084, hpit=11.5, spit=8.5, cpit=8.5, hdpit=29, hdrol=-3, lsu=-1, rsu=-1)),
    (0.86, dict(hx=0.010, hy=0.050, hz=-0.072, hpit=10, spit=6.5, cpit=4, hdpit=-2, hdrol=5, hdyaw=-2, lsu=5, rsu=4, lsf=7, rsf=8)),
    (1.24, dict(hx=0.008, hy=0.050, hz=-0.074, hpit=10, spit=7, cpit=5, hdpit=-4, hdrol=6, hdyaw=-2, lsu=3, rsu=3)),
], loop=GIVE_T, base=HOME, smooth=("hx", "hy", "hz", "hpit", "spit", "cpit", "lsu", "rsu", "lsf", "rsf"))
HOLD = {**_held(0.0), **_bowl()}
_bring = Keys([
    (0.000, HOME),
    (0.080, dict(hz=-0.055, hdpit=9, **vec("lw", 0.380, -0.150, 0.880), **vec("rw", -0.335, -0.180, 0.895))),
    (0.260, dict(hx=0.030, hy=0.035, hz=-0.088, hpit=7, spit=6, cpit=6, hdpit=24, hdyaw=0, hdrol=-1, **vec("lw", 0.230, -0.370, 0.875), **vec("rw", -0.215, -0.375, 0.880), **vec("lf", 0.02, -0.85, -0.35), **vec("rf", -0.02, -0.85, -0.35), **vec("ln", -0.80, -0.05, 0.55), **vec("rn", 0.80, -0.05, 0.55), lcu=10, rcu=10)),
    (0.440, dict(HOLD, hz=-0.086)), (GIVE_IN, HOLD),
], base=HOME)


def give(t):
    a, b = _bring(min(t, GIVE_IN)), {**_held(t - GIVE_IN), **_bowl()}
    w = sstep(GIVE_IN - 0.25, GIVE_IN, t)
    return {k: v + w * (b[k] - HOLD[k]) for k, v in a.items()} if t < GIVE_IN else b


MOVES["give"] = dict(T=GIVE_IN + GIVE_T, loop=False, f=give, first=("stand", 0), feet="LR", again=GIVE_IN)
