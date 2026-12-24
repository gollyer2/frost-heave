"""The heave: swings on the ground, in a slide and in the air, and the four throws that come out of them.

Written for a turn to the left. The game turns Root by 360 degrees per clip, so a foot that stands on the snow runs backwards round
the origin here. The left foot is the pivot, the right one is lifted, brought round and set down once per turn, as a hammer thrower does it.
"""
from moves_base import *

T = 1.0
R = 0.30
BALL = dict(stand=(0, -0.66, 1.00), low=(0, -0.68, 0.42), air=(0, -0.60, 1.15))


def ball(k):
    return lambda t: (*BALL[k], R)


def ctl(k):
    x, y, z = BALL[k]
    return dict(bx=x, by=y, bz=z, br=R, lho=1, rho=1, lcu=curl(R), rcu=curl(R), lth=-6, rth=-6)


# ---------------------------------------------------------------- standing

ON, OFF = -0.21, 0.19                                      # the right foot stands from ON to OFF (0 = facing the rival)
RAD, ANG = 0.45, 176.0                                     # where it stands in the world, seen from the pivot at 0
_yaw_w = pchip([ON, 0.00, 0.10, OFF], [-16, -16, 6, 44])   # direction of its toes in the world: turns on the ball of the foot at the end


def _seen(u):
    """The standing right foot as the turning body sees it: angle round the origin, toes out."""
    return ANG - 360 * u, 360 * u - _yaw_w(u)


_a0, _w0 = _seen(OFF)
_a1, _w1 = _seen(ON)
_end = 1 + ON
_fly_a = cubic([OFF, 0.33, 0.50, 0.66, _end], [_a0, 104, 160, 226, _a1], -360, -360)
_fly_r = cubic([OFF, 0.34, 0.50, 0.66, _end], [RAD, 0.40, 0.31, 0.38, RAD], 0, 0)
_fly_w = cubic([OFF, 0.36, 0.58, _end], [_w0, 14, -26, _w1], 60, 360)
_fly_z = cubic([OFF, 0.31, 0.48, 0.66, _end], [0, 0.095, 0.165, 0.095, 0], 0.5, -0.45)
_r_p = Keys([(0.00, dict(Rp=0)), (0.04, dict(Rp=4)), (OFF, dict(Rp=40)), (0.30, dict(Rp=52)), (0.52, dict(Rp=26)), (0.70, dict(Rp=8)), (_end, dict(Rp=16)), (_end + 0.05, dict(Rp=0))], loop=T)


def right_foot(t):
    u = t if t <= OFF else t - 1
    if u >= ON:
        a, w = _seen(u)
        r, z = RAD, 0.0
    else:
        a, r, w, z = _fly_a(t), _fly_r(t), _fly_w(t), _fly_z(t)
    a *= math.pi / 180
    return {**ball_of_foot("R", r * math.cos(a), r * math.sin(a), w), "Rz": max(z, 0.0), "Rp": _r_p(t)["Rp"]}


_sw = Keys([
    # facing the rival: both feet down, deepest sit, the hardest pull
    (0.00, dict(hx=-0.075, hz=-0.290, hyaw=20, hpit=-3, hrol=-2, syaw=-12, spit=8, srol=1, cyaw=-19, cpit=12, crol=4, hdyaw=4, hdpit=5, hdrol=2, Lw=24, Lp=2)),
    # the right foot leaves, the body begins to rise over the pivot
    (0.19, dict(hx=-0.050, hz=-0.240, hyaw=8, hpit=-3, hrol=-5, syaw=-8, spit=8, srol=2, cyaw=-14, cpit=10, crol=3, hdyaw=6, hdpit=4, hdrol=4, Lw=12, Lp=9)),
    # on one leg: tall and gathered, the hips run ahead of the ball, the weight hangs behind
    (0.46, dict(hx=-0.030, hz=-0.168, hyaw=24, hpit=-6, hrol=-7, syaw=-16, spit=8, srol=3, cyaw=-28, cpit=10, crol=0, hdyaw=17, hdpit=2, hdrol=7, Lw=26, Lp=19)),
    # the right foot is early, wide and low; shoulders and ball are still behind
    (0.78, dict(hx=-0.070, hz=-0.250, hyaw=35, hpit=-4, hrol=1, syaw=-20, spit=9, srol=0, cyaw=-33, cpit=12, crol=-3, hdyaw=26, hdpit=5, hdrol=5, Lw=40, Lp=8)),
    (0.90, dict(hz=-0.305, hyaw=31, hpit=-3, spit=9, cpit=13, hdyaw=17, Lw=34, Lp=2)),
], loop=T, smooth=True, base=dict(hy=0.2))


def swing(t):
    c = _sw(t)
    c.update(ctl("stand"))
    c.update({**ball_of_foot("L", 0, 0, c["Lw"]), "Lz": 0.0, "Lk": 6, "Rk": 6})
    c.update(right_foot(t))
    pull = cyc(t + 0.05)                                    # + while both feet push
    c.update(**vec("lc", 0.76, 0.58, -0.36), **vec("rc", -0.76, 0.60, 0.02 - 0.05 * pull), **vec("lp", 0.62, 0.25, -0.75), **vec("rp", -0.75, 0.25, -0.50), lsu=2 * pull, rsu=4, lsf=6, rsf=6 + 2 * pull)
    return hang(c, 0.952 + 0.010 * pull, 0.940 + 0.010 * pull, turn=False)


# ---------------------------------------------------------------- low: a sit spin, one leg long

_lo = Keys([
    (0.00, dict(hx=-0.080, hz=-0.562, hyaw=10, hpit=10, hrol=-2, syaw=-2, spit=12, cpit=15, srol=1, crol=3, hdyaw=3, hdpit=6, hdrol=2, Lw=14, Lp=17)),
    (0.24, dict(hz=-0.512, hrol=-9, hyaw=3, hpit=7, cpit=12, hdyaw=12, hdrol=6, Lw=5, Lp=27)),
    (0.52, dict(hx=-0.055, hz=-0.484, hyaw=18, hpit=4, hrol=-8, syaw=-6, spit=11, cpit=12, crol=-1, hdyaw=26, hdrol=8, hdpit=6, Lw=22, Lp=32)),
    (0.80, dict(hz=-0.560, hyaw=27, hpit=8, hrol=2, syaw=-7, cpit=16, crol=5, hdyaw=29, hdrol=4, Lw=33, Lp=19)),
], loop=T, smooth=True, base=dict(hy=0.33))


def swing_low(t):
    c = _lo(t)
    c.update(ctl("low"))
    c.update({**ball_of_foot("L", 0, 0, c["Lw"]), "Lz": 0.0, "Lk": 10})
    a = math.radians(161 + 10 * syc(t - 0.10))              # the long leg trails behind the turn and comes up a little when he rises
    r = 0.725 - 0.02 * syc(t)
    c.update(Rx=c["hx"] - 0.10 + r * math.cos(a), Ry=c["hy"] - 0.02 + r * math.sin(a), Rz=0.055 + 0.045 * cyc(t - 0.42), Rp=-10, Rw=58, Rr=0, Rk=0, Rqw=0.7, **vec("Rq", -0.25, -0.75, 0.65))
    c.update(**vec("lc", 0.80, 0.56, 0.16), **vec("rc", -0.74, 0.64, 0.22), **vec("lp", 0.85, 0.35, -0.35), **vec("rp", -0.85, 0.35, -0.35), lsf=6, rsf=6, lsu=3, rsu=3)
    return hang(c, 0.955, 0.945)


# ---------------------------------------------------------------- in the air: legs wide, then gathered

AIR0 = merge(REST, dict(hx=0, hy=0.15, hz=-0.01, hpit=-6, spit=5, cpit=10, hdpit=4), ctl("air"),
             both(Lx=0.120, Ly=0.400, Lz=0.165, Lp=68, Lw=4, Lt=0.25, Lk=6, **vec("lc", 0.80, 0.55, -0.26), **vec("lp", 0.70, 0.25, -0.66), lsf=4, lsu=3))
AIR0 = hang(AIR0, 0.95, 0.95, turn=False)

_ai = Keys([
    (0.00, {k: AIR0[k] for k in ("hx", "hz", "hyaw", "hrol", "hpit", "syaw", "spit", "cpit", "srol", "crol", "hdyaw", "hdrol", "hdpit", *(s + k for s in "LR" for k in "xyzpw"))}),
    (0.27, dict(hz=0.030, hyaw=20, hrol=-13, hpit=-14, syaw=-10, spit=1, cpit=6, srol=4, crol=3, hdyaw=18, hdrol=7,
                Lx=0.500, Ly=-0.130, Lz=0.150, Lp=24, Lw=26, Rx=-0.500, Ry=0.500, Rz=0.200, Rp=58, Rw=26)),
    (0.42, dict(hz=0.025, hyaw=29, hrol=-11, hdyaw=28, Lx=0.480, Ly=-0.110, Lz=0.160, Rx=-0.490, Ry=0.490, Rz=0.215)),
    (0.72, dict(hz=-0.030, hyaw=25, hrol=3, hpit=-1, syaw=-10, spit=12, cpit=18, srol=-1, crol=-1, hdyaw=30, hdrol=3,
                Lx=0.100, Ly=0.250, Lz=0.330, Lp=54, Lw=6, Rx=-0.060, Ry=0.390, Rz=0.300, Rp=72, Rw=2)),
], loop=T, base=AIR0)


def swing_air(t):
    return hang(_ai(t), 0.95, 0.95)


# ---------------------------------------------------------------- the throws: the ball leaves at 0

FALL0 = {}                                                  # set by moves_ground: where lob and smash end


def throw(start, keys, end, L, **k):
    return arcs(Keys([(0.0, start), *keys, (L, end)], **k))


D0 = freed(swing(0.0))
_at = lambda s, x, y, w: (lambda q: (q[s + "x"], q[s + "y"], w))(ball_of_foot(s, x, y, w))
_r0 = (D0["Rx"], D0["Ry"], D0["Rw"])
_home = lambda s: (READY[s + "x"], READY[s + "y"], READY[s + "w"])

# Drive: the legs shoot, both arms go out after the ball and are carried round to the left; the right foot comes through and catches the weight in a deep lunge
_back, _back2 = _at("L", 0, 0, 44), _at("L", 0, 0, 56)
_front = _at("R", 0.000, -0.670, -22)
_drive = throw(D0, [
    (0.040, dict(hx=-0.055, hy=0.110, hz=-0.165, hyaw=40, hpit=2, hrol=-6, syaw=-2, cyaw=-14, spit=4, cpit=6, srol=0, crol=0, hdyaw=3, hdpit=2, hdrol=0, **vec("lw", 0.215, -0.585, 1.060), **vec("rw", -0.130, -0.585, 1.120), **vec("lf", 0.12, -0.97, 0.16), **vec("rf", 0.05, -0.98, 0.14),
                 **vec("ln", -0.80, -0.10, 0.45), **vec("rn", 0.80, -0.10, 0.45), **vec("lp", 0.55, 0.20, -0.80), **vec("rp", -0.60, 0.20, -0.75), lcu=0, rcu=0, lth=0, rth=0)),
    (0.095, dict(hx=-0.040, hy=-0.090, hz=-0.110, hyaw=54, hpit=6, hrol=-13, syaw=4, cyaw=2, spit=5, cpit=3, srol=-4, crol=-2, hdyaw=5, hdpit=1, hdrol=-3, **vec("lw", 0.450, -0.610, 1.330), **vec("rw", 0.180, -0.800, 1.290), **vec("lf", 0.62, -0.74, 0.28), **vec("rf", 0.38, -0.90, 0.20), **vec("ln", -0.55, -0.65, 0.45), **vec("rn", 0.75, 0.35, 0.50))),
    (0.150, dict(hx=-0.030, hy=-0.265, hz=-0.150, hyaw=62, hpit=10, hrol=-17, syaw=6, cyaw=5, spit=7, cpit=5, srol=-7, crol=-4, hdyaw=8, hdpit=3, hdrol=-7, **vec("lw", 0.620, -0.170, 1.440), **vec("rw", 0.450, -0.620, 1.310), **vec("lf", 0.92, 0.20, 0.36), **vec("rf", 0.92, -0.26, 0.26), **vec("ln", 0.12, -0.94, 0.20), **vec("rn", 0.30, 0.85, 0.35),
                 **vec("lp", 0.55, 0.15, -0.85), **vec("rp", -0.45, 0.10, -0.90))),
    (0.215, dict(hx=-0.020, hy=-0.335, hz=-0.205, hyaw=64, hpit=13, hrol=-15, syaw=6, cyaw=5, spit=10, cpit=8, srol=-8, crol=-6, hdyaw=12, hdpit=6, hdrol=-8, **vec("lw", 0.550, 0.050, 1.340), **vec("rw", 0.490, -0.420, 1.220), **vec("lf", 0.72, 0.66, 0.12), **vec("rf", 0.96, 0.20, 0.10), **vec("ln", 0.45, -0.80, -0.20), **vec("rn", -0.05, 0.95, 0.05))),
    (0.330, dict(hx=-0.005, hy=-0.165, hz=-0.180, hyaw=34, hpit=11, hrol=-4, syaw=2, cyaw=1, spit=8, cpit=7, srol=-2, crol=-2, hdyaw=6, hdpit=4, hdrol=-2, **vec("lw", 0.505, -0.200, 1.080), **vec("rw", 0.112, -0.612, 1.075), **vec("lf", 0.45, -0.50, 0.55), **vec("rf", 0.35, -0.80, 0.45), **vec("ln", -0.15, -0.90, -0.20), **vec("rn", 0.70, -0.20, -0.40),
                 **vec("lp", 0.55, 0.45, -0.70), **vec("rp", -0.55, 0.30, -0.80), lcu=14, rcu=14)),
    (0.435, dict(hx=0.0, hy=0.015, hz=-0.116, hyaw=6, hpit=6, hrol=0, syaw=0, cyaw=0, spit=4, cpit=4, srol=0, crol=0, hdyaw=0, hdpit=3, hdrol=0, **vec("lw", 0.300, -0.355, 1.070), **vec("rw", -0.215, -0.400, 1.080))),
    # feet: the pivot drills on, its heel rises, it is drawn home; the right one swings through to the front and goes back last
    (0.060, dict(Lw=34, Lp=20)), (0.130, dict(Lx=_back[0], Ly=_back[1], Lw=_back[2], Lp=44)), (0.215, dict(Lx=_back2[0], Ly=_back2[1], Lw=_back2[2], Lp=57)), *stride("L", 0.245, 0.335, (*_back2[:2], 56), _home("L"), 0.055, 34, (0.135, 0.125, 30), off=57, on=2),
    *stride("R", 0.028, 0.145, _r0, _front, 0.080, 14, (-0.290, -0.300, -18), off=26, on=-10), (0.170, dict(Rp=0)), (0.300, dict(Rp=0)), *stride("R", 0.355, 0.455, _front, _home("R"), 0.050, 20, (-0.130, -0.290, -6), off=18),
], READY, 0.50, drag=dict(hdpit=0.01))

# Skimmer: a bowler's release just above the snow, the back leg trails long behind; then up with the arms
S0 = freed(swing_low(0.0))
_low, _r1 = _at("L", 0, 0, 20), (S0["Rx"], S0["Ry"], S0["Rw"])
_trail = (-0.330, 0.700, 34)
_skim = throw(S0, [
    (0.045, dict(hx=-0.060, hy=0.170, hz=-0.515, hyaw=14, hpit=24, hrol=-2, syaw=0, cyaw=0, spit=14, cpit=12, hdyaw=2, hdpit=2, **vec("lw", 0.205, -0.680, 0.330), **vec("rw", -0.150, -0.690, 0.320), **vec("lf", 0.10, -0.99, 0.02), **vec("rf", 0.05, -0.99, 0.02),
                 **vec("ln", -0.70, -0.25, 0.55), **vec("rn", 0.75, -0.30, 0.45), lcu=0, rcu=0)),
    (0.105, dict(hx=-0.040, hy=0.020, hz=-0.520, hyaw=22, hpit=30, hrol=-4, syaw=3, cyaw=4, spit=13, cpit=9, crol=-3, hdyaw=4, hdpit=-4, **vec("lw", 0.300, -0.740, 0.470), **vec("rw", -0.030, -0.820, 0.470), **vec("lf", 0.22, -0.95, 0.22), **vec("rf", 0.10, -0.96, 0.24), **vec("ln", -0.55, -0.35, 0.70), **vec("rn", 0.60, -0.35, 0.65), **vec("lp", 0.80, 0.30, -0.50), **vec("rp", -0.80, 0.30, -0.50))),
    (0.175, dict(hx=-0.015, hy=-0.045, hz=-0.470, hyaw=28, hpit=23, hrol=-4, syaw=5, cyaw=6, spit=8, cpit=3, crol=-6, hdyaw=6, hdpit=-4, **vec("lw", 0.440, -0.590, 0.850), **vec("rw", -0.040, -0.800, 0.900), **vec("lf", 0.45, -0.76, 0.46), **vec("rf", 0.05, -0.80, 0.60), **vec("ln", -0.45, -0.60, 0.60), **vec("rn", 0.70, -0.25, 0.55))),
    (0.255, dict(hx=0.005, hy=-0.020, hz=-0.290, hyaw=24, hpit=9, hrol=-1, syaw=4, cyaw=5, spit=0, cpit=-5, crol=-5, hdyaw=4, hdpit=-3, **vec("lw", 0.450, -0.340, 1.200), **vec("rw", -0.190, -0.590, 1.290), **vec("lf", 0.40, -0.42, 0.80), **vec("rf", -0.08, -0.52, 0.85), **vec("ln", -0.45, -0.80, 0.15), **vec("rn", 0.80, -0.35, 0.15), **vec("lp", 0.62, 0.30, -0.68), **vec("rp", -0.75, 0.0, -0.55))),
    (0.360, dict(hx=0.0, hy=0.030, hz=-0.150, hyaw=10, hpit=6, hrol=0, syaw=1, cyaw=2, spit=2, cpit=1, crol=-1, hdyaw=0, hdpit=3, **vec("lw", 0.330, -0.360, 1.110), **vec("rw", -0.250, -0.440, 1.160), **vec("rn", 0.55, -0.60, -0.05), lcu=10, rcu=10)),
    (0.440, dict(hz=-0.104, hyaw=2, hpit=5, spit=3.5, cpit=3, crol=0)),
    (0.100, dict(Lp=30)), (0.200, dict(Lx=_low[0], Ly=_low[1], Lw=_low[2], Lp=26)), *stride("L", 0.300, 0.390, _low, _home("L"), 0.045, 16, (0.110, 0.075, 14), off=10),
    *stride("R", 0.0, 0.110, _r1, _trail, 0.045, 14, (-0.590, 0.690, 48), on=48), (0.0, dict(Rz=S0["Rz"], Rp=S0["Rp"])), (0.040, dict(Rqw=0.4)), (0.110, dict(Rqw=0.0)), (0.180, dict(Rp=66)), *stride("R", 0.205, 0.335, _trail, _home("R"), 0.085, 44, (-0.280, 0.330, 18), off=66, on=6), (0.370, dict(Rp=0)),
], READY, 0.50, drag=dict(hdpit=0.01))


def lob():
    """Heaved up from below: the whole body opens like a bow, the arms end high."""
    a = freed(AIR0)
    return throw(a, [
        (0.050, dict(hx=0.0, hy=0.075, hz=0.020, hyaw=4, hpit=-2, spit=-2, cpit=-4, hdpit=-12, **vec("lw", 0.250, -0.520, 1.500), **vec("rw", -0.235, -0.500, 1.560), **vec("lf", 0.10, -0.60, 0.78), **vec("rf", -0.08, -0.55, 0.82), **vec("ln", -0.60, -0.45, 0.55), **vec("rn", 0.60, -0.42, 0.55), lcu=4, rcu=4,
                     Ly=0.190, Lz=0.020, Lp=60, Ry=0.330, Rz=0.080, Rp=66)),
        (0.105, dict(hy=0.020, hz=0.045, hyaw=8, hpit=-6, spit=-8, cpit=-12, crol=3, hdpit=-26, **vec("lw", 0.250, -0.230, 1.830), **vec("rw", -0.205, -0.170, 1.900), **vec("lf", 0.15, -0.12, 0.98), **vec("rf", -0.08, -0.02, 1.0), **vec("ln", -0.45, -0.85, 0.20), **vec("rn", 0.45, -0.85, 0.20), lcu=-6, rcu=-6, lsu=8, rsu=12,
                     Lx=0.110, Ly=0.080, Lz=-0.020, Lp=66, Rx=-0.125, Ry=0.230, Rz=0.010, Rp=70)),
        (0.200, dict(hy=0.010, hz=0.040, hyaw=8, hpit=-7, spit=-9, cpit=-14, crol=4, hdpit=-28, **vec("lw", 0.290, -0.140, 1.850), **vec("rw", -0.225, -0.080, 1.925), Ly=0.060, Lz=0.0, Lp=62, Ry=0.300, Rz=0.070, Rp=72)),
        (0.320, dict(hy=0.020, hz=0.020, hpit=0, spit=-3, cpit=-5, hdpit=-10, **vec("lw", 0.450, -0.170, 1.650), **vec("rw", -0.400, -0.140, 1.700))),
    ], FALL0, 0.45, drag=dict(hdpit=0.012))


def smash():
    """Both arms whip down, the body folds over them."""
    a = freed(AIR0)
    return throw(a, [
        (0.045, dict(hy=0.080, hz=0.010, hpit=8, spit=9, cpit=12, hdpit=8, **vec("lw", 0.175, -0.560, 0.950), **vec("rw", -0.165, -0.570, 0.930), **vec("lf", 0.02, -0.75, -0.66), **vec("rf", -0.02, -0.74, -0.67), **vec("ln", -0.35, -0.55, -0.60), **vec("rn", 0.35, -0.55, -0.60), lcu=0, rcu=0, lsu=-4, rsu=-4,
                     Ly=0.330, Lz=0.230, Ry=0.360, Rz=0.200)),
        (0.095, dict(hy=0.090, hz=-0.010, hpit=26, spit=16, cpit=18, hdpit=14, **vec("lw", 0.390, -0.345, 0.610), **vec("rw", -0.384, -0.365, 0.592), **vec("lf", 0.08, -0.30, -0.95), **vec("rf", -0.06, -0.32, -0.95), **vec("ln", -0.35, -0.85, 0.30), **vec("rn", 0.35, -0.85, 0.30),
                     Lx=0.115, Ly=0.120, Lz=0.310, Lp=44, Rx=-0.110, Ry=0.190, Rz=0.280, Rp=52)),
        (0.160, dict(hy=0.110, hz=-0.020, hpit=34, spit=19, cpit=20, hdpit=16, hdyaw=0, **vec("lw", 0.435, 0.010, 0.575), **vec("rw", -0.428, -0.010, 0.558), **vec("lf", 0.30, 0.45, -0.84), **vec("rf", -0.28, 0.42, -0.86), **vec("ln", -0.30, -0.80, -0.50), **vec("rn", 0.30, -0.80, -0.50), lcu=10, rcu=10,
                     Lx=0.120, Ly=0.040, Lz=0.340, Lp=30, Rx=-0.115, Ry=0.120, Rz=0.310, Rp=40)),
        (0.250, dict(hy=0.080, hz=-0.010, hpit=24, spit=13, cpit=13, hdpit=12, **vec("lw", 0.450, 0.040, 0.720), **vec("rw", -0.440, 0.020, 0.710), Lz=0.260, Rz=0.260)),
    ], FALL0, 0.45, drag=dict(hdpit=0.01))


MOVES = dict(
    swing_l=dict(T=T, loop=True, f=swing, ball=ball("stand"), spin=1, feet="LR"),
    swing_low_l=dict(T=T, loop=True, f=swing_low, ball=ball("low"), spin=1, feet="L"),
    swing_air_l=dict(T=T, loop=True, f=swing_air, ball=ball("air"), spin=1),
    throw_drive_l=dict(T=0.50, loop=False, f=_drive, first=("swing_l", 0), last=("ready", 0), feet="LR"),
    throw_skim_l=dict(T=0.50, loop=False, f=_skim, first=("swing_low_l", 0), last=("ready", 0), feet="LR"),
)


def finish(fall0):
    """Lob and smash end in the fall, which is made elsewhere."""
    FALL0.update(fall0)
    MOVES["throw_lob"] = dict(T=0.45, loop=False, f=lob(), first=("swing_air_l", 0), last=("fall", 0))
    MOVES["throw_smash"] = dict(T=0.45, loop=False, f=smash(), first=("swing_air_l", 0), last=("fall", 0))
