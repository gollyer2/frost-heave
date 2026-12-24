"""Catching, being pushed, missing, being hit and buried, climbing out, winning, losing."""
from moves_base import *
import moves_ground as G
import moves_swing as S

MOVES = {}
R = 0.30


# ---------------------------------------------------------------- reaching: the mitts make a basket where the ball will be

def basket(x, y, z, gap, l, r, **k):
    """Both palms round a ball that is not there yet, a hand's breadth wider than it."""
    return dict(bx=x, by=y, bz=z, br=R, lho=1, rho=1, lga=gap, rga=gap, **vec("lc", *l), **vec("rc", *r), lcu=8, rcu=8, lth=-14, rth=-14, **k)


def settle(a, over, b, T, t1=0.075, t2=0.125, extra=(), **k):
    """Shoots from a past b and settles there."""
    return Keys([(0.0, a), (t1, over), (t2, b), (T, b), *extra], **k)


def only(d, *drop):
    return {k: v for k, v in d.items() if not any(k == q or (len(q) == 1 and k[0] == q) for q in drop)}


BODY = [k for k in REST if k[0] == "h" or k[:2] in ("sy", "sp", "sr", "cy", "cp", "cr", "ny", "np", "nr")]
ARMS = [k for k in REST if k[0] in "lr"]
LEGS = [k for k in REST if k[0] in "LR"]
part = lambda c, ks: {k: c[k] for k in ks}


def catching(base, body, bask):
    """A finished catching pose as plain wrist targets, so that it can be reached from anywhere."""
    return freed(merge(REST, base, body, bask))


_poles = dict(**vec("lp", 0.70, 0.30, -0.62), **vec("rp", -0.70, 0.30, -0.62))
_rfeet = merge(foot_at("L", READY["Lx"], READY["Ly"], READY["Lw"], 0, k=10), foot_at("R", -0.265, 0.345, 30, 0, k=10))
REACH = catching(merge(READY, _rfeet), dict(hx=-0.045, hy=0.225, hz=-0.205, hyaw=-15, hpit=3, hrol=-3, syaw=5, spit=7, cyaw=8, cpit=8, crol=2, hdpit=3, hdyaw=0, lsf=8, rsf=8),
                 basket(0, -0.67, 1.10, 0.060, (0.82, 0.50, -0.26), (-0.84, 0.52, -0.10), **_poles))
_over = merge(part(REACH, BODY + ARMS), dict(hy=0.185, cpit=11, lwy=REACH["lwy"] - 0.030, rwy=REACH["rwy"] - 0.030, lwx=REACH["lwx"] + 0.025, rwx=REACH["rwx"] - 0.025, hz=-0.220))
_spot = G._spot
_reach = settle(part(READY, BODY + ARMS), _over, part(REACH, BODY + ARMS), 0.20, 0.068, 0.130, base=READY, drag=dict(hdpit=0.01), extra=[
    (0.000, part(READY, LEGS)), *stride("R", 0.0, 0.092, _spot(READY, "R"), _spot(REACH, "R"), 0.050, 14, off=0, on=0), (0.20, part(REACH, LEGS))])
MOVES["reach"] = dict(T=0.20, loop=False, f=_reach, first=("ready", 0), feet="LR")

LOW_C = catching(merge(G.LOW, foot_at("L", 0.430, -0.440, 34, -12, 0.0, k=14)), dict(hx=0.0, hy=0.100, hz=-0.535, hyaw=-10, hpit=20, hrol=0, syaw=4, spit=15, srol=0, cyaw=6, cpit=13, crol=0, hdyaw=0, hdpit=2, hdrol=0, lsf=8, rsf=8, lsu=0, rsu=0),
                 basket(0, -0.66, 0.44, 0.055, (0.82, 0.55, 0.12), (-0.82, 0.55, 0.16), **vec("lp", 0.90, 0.30, -0.10), **vec("rp", -0.90, 0.30, -0.10)))
_low1 = merge(part(LOW_C, BODY + ARMS), dict(hpit=23, lwy=LOW_C["lwy"] - 0.03, rwy=LOW_C["rwy"] - 0.03, lwz=LOW_C["lwz"] - 0.03, rwz=LOW_C["rwz"] - 0.03))
_rarm = [k for k in ARMS if k[0] == "r"]                    # this mitt comes out of the snow behind him: it goes round outside and arrives a little later
_reach_low = settle(G.LOW, only(_low1, "r"), LOW_C, 0.20, 0.070, 0.135, extra=[
    (0.095, part(LOW_C, [k for k in LEGS if k[0] == "L"])), (0.042, dict(**vec("rw", -0.500, -0.130, 0.330), **vec("rf", -0.80, -0.50, -0.20), **vec("rn", 0.45, -0.75, -0.40))), (0.088, part(_low1, _rarm))])
MOVES["reach_low"] = dict(T=0.20, loop=False, f=_reach_low, first=("slide_f", 0.24), speed=(0, -8.9))

_air_legs = dict(Lx=0.150, Ly=0.020, Lz=0.030, Lp=52, Lw=6, Lt=0.3, Rx=-0.150, Ry=0.110, Rz=0.190, Rp=50, Rw=8, Rt=0.3)
AIR_C = catching(merge(G.FALL0, _air_legs), dict(hx=0.0, hy=0.030, hz=0.010, hyaw=4, hpit=-5, hrol=0, syaw=-1, spit=-4, srol=0, cyaw=-3, cpit=-8, crol=2, hdyaw=0, hdpit=-20, hdrol=0, lsu=10, rsu=10, lsf=0, rsf=0),
                 basket(0, -0.400, 2.040, 0.050, (0.80, 0.42, -0.42), (-0.82, 0.42, -0.36), **vec("lp", 0.90, -0.10, -0.42), **vec("rp", -0.90, -0.10, -0.42)))
_reach_air = settle(G.FALL0, merge(part(AIR_C, BODY + ARMS), dict(hz=0.025, cpit=-11, lwz=AIR_C["lwz"] + 0.02, rwz=AIR_C["rwz"] + 0.02)), AIR_C, 0.20, 0.075, 0.140)
MOVES["reach_air"] = dict(T=0.20, loop=False, f=_reach_air, first=("fall", 0))

# the slip catch: out of the way to the left, the right arm goes round behind the back and takes the ball as it passes
_sl0 = G._slide_l(0.24)
SLIP = merge(_sl0, dict(hx=0.020, hy=0.010, hz=-0.505, hyaw=20, hpit=9, hrol=-6, syaw=-26, spit=7, srol=8, cyaw=-36, cpit=5, crol=11, hdyaw=-78, hdpit=14, hdrol=-4,
                        **vec("rw", -0.330, 0.500, 0.830), **vec("rf", -0.70, 0.30, -0.42), **vec("rn", -0.15, -0.92, 0.12), **vec("rp", -0.35, 0.60, 0.70), rsf=-18, rsu=6, rcu=16, rth=-12,
                        **vec("lw", 0.560, -0.420, 0.930), **vec("lf", 0.72, -0.62, 0.30), **vec("ln", -0.10, -0.60, -0.75), **vec("lp", 0.45, 0.60, -0.62), lsu=8, lcu=2, lth=-6))
_slip = Keys([(0.0, _sl0), (0.045, dict(**vec("rw", -0.610, 0.060, 0.480), **vec("rf", -0.80, 0.05, -0.55), **vec("rn", 0.10, -0.70, -0.60), hdyaw=-26, cyaw=-26)),
              (0.085, merge(part(SLIP, BODY + ARMS), dict(cyaw=-40, syaw=-29, **vec("rw", -0.350, 0.520, 0.810)))), (0.140, part(SLIP, BODY + ARMS)), (0.20, SLIP)])
MOVES["reach_slip_l"] = dict(T=0.20, loop=False, f=_slip, first=("slide_l", 0.24), speed=(8.9, 0))

# ---------------------------------------------------------------- pushed back by a heavy ball

P_T, P_C = 0.50, (0, -0.52, 1.10)
_pfeet = merge(foot_at("L", 0.205, -0.330, 4, -17, k=12), foot_at("R", -0.250, 0.430, 40, 0, k=10))


def pushed(t):
    p = t / P_T
    z = lambda k, s, f=(3, 5, 7, 8): P.tremble(p, k, s, f)
    q = syc(2 * p)
    c = merge(READY, _pfeet)
    c.update(hx=-0.030 + z(0.006, 1), hy=0.122 + 0.008 * q + z(0.004, 2), hz=-0.255 + 0.008 * syc(2 * p + 0.2) + z(0.004, 3), hyaw=-14 + z(1.0, 4), hpit=24 + z(0.8, 5), hrol=-3 + z(1.0, 12), syaw=4, spit=4 + z(0.8, 6), srol=-3, cyaw=8 + z(1.2, 7), cpit=-8 + 1.5 * q + z(1.2, 8), crol=-3 + z(1.6, 9),
             hdyaw=8 + z(1.0, 10), hdpit=6 + z(1.6, 11), hdrol=-17 + z(1.5, 13), lsu=2, rsu=8, lsf=-15, rsf=-2,
             bx=P_C[0], by=P_C[1], bz=P_C[2], br=R, lho=1, rho=1, **vec("lc", 0.96, -0.10, -0.20), **vec("rc", -0.97, -0.16, 0.12), lcu=curl(R), rcu=curl(R), lth=-8, rth=-8, **vec("lp", 0.93, 0.35, -0.35), **vec("rp", -0.95, 0.35, 0.05),
             Lp=-15 + z(2.0, 14), Rp=max(0.0, 3 + z(3.0, 15)), Lk=12 + z(1.5, 16), Rk=10 + z(1.5, 17))
    return c


MOVES["pushed"] = dict(T=P_T, loop=True, f=pushed, ball=lambda t: (*P_C, R), speed=(0, 3.0))

# ---------------------------------------------------------------- a catch that caught nothing

_lf = foot_at("L", 0.150, -0.330, 0, 0, k=6)
_miss = Keys([
    (0.00, READY),
    (0.065, dict(hx=0.0, hy=-0.010, hz=-0.120, hyaw=-4, hpit=11, spit=7, cpit=9, hdpit=2, **vec("lw", 0.072, -0.520, 1.110), **vec("rw", -0.072, -0.525, 1.100), **vec("lf", 0.0, -0.80, 0.60), **vec("rf", 0.0, -0.80, 0.60), **vec("ln", -1.0, 0.0, 0.0), **vec("rn", 1.0, 0.0, 0.0), lcu=4, rcu=4, lsf=8, rsf=8)),
    (0.115, dict(hx=0.020, hy=-0.090, hz=-0.150, hyaw=-8, hpit=20, spit=10, srol=2, cyaw=4, cpit=10, crol=3, hdyaw=8, hdpit=14, **vec("lw", 0.110, -0.560, 0.950), **vec("rw", -0.105, -0.570, 0.930), **vec("lf", 0.05, -0.92, 0.25), **vec("rf", -0.05, -0.92, 0.22), **vec("ln", -0.90, 0.0, -0.30), **vec("rn", 0.90, 0.0, -0.30))),
    (0.190, dict(hx=0.035, hy=-0.130, hz=-0.190, hyaw=16, hpit=20, hrol=-3, syaw=8, spit=8, srol=4, cyaw=20, cpit=6, crol=6, hdyaw=62, hdpit=8, hdrol=6, **vec("lw", 0.390, -0.420, 0.940), **vec("rw", -0.180, -0.560, 0.820), **vec("lf", 0.45, -0.72, 0.10), **vec("rf", -0.10, -0.85, -0.30), **vec("ln", -0.55, -0.20, -0.75), **vec("rn", 0.80, -0.15, -0.45), lcu=14, rcu=14, lsf=0, rsf=0)),
    (0.255, dict(hx=0.030, hy=-0.110, hz=-0.180, hyaw=20, hpit=16, cyaw=24, hdyaw=88, hdpit=5, hdrol=4, **vec("lw", 0.480, -0.270, 0.960), **vec("rw", -0.200, -0.500, 0.860))),
    (0.345, dict(hx=0.0, hy=0.010, hz=-0.130, hyaw=6, hpit=8, hrol=0, syaw=2, spit=4, srol=0, cyaw=5, cpit=4, crol=1, hdyaw=18, hdpit=4, hdrol=0, **vec("lw", 0.310, -0.360, 1.050), **vec("rw", -0.250, -0.400, 1.030), **vec("lf", 0.12, -0.55, 0.80), **vec("rf", -0.10, -0.55, 0.80), **vec("ln", -0.50, -0.80, -0.22), **vec("rn", 0.52, -0.80, -0.22))),
    (0.42, READY),
    # half a step forward to keep his balance, then back
    *stride("L", 0.030, 0.130, _spot(READY, "L"), _spot(_lf, "L"), 0.055, 4, off=6), (0.200, dict(Lp=0)), *stride("L", 0.275, 0.375, _spot(_lf, "L"), _spot(READY, "L"), 0.050, 14, off=8),
    (0.060, dict(Rp=8)), (0.150, dict(Rp=36)), (0.250, dict(Rp=38)), (0.360, dict(Rp=6)),
], drag=dict(hdpit=0.01))
MOVES["miss"] = dict(T=0.42, loop=False, f=arcs(_miss), first=("ready", 0), last=("ready", 0), feet="LR")

# ---------------------------------------------------------------- knocked into the bank

BUR = merge(REST, dict(hx=-0.015, hy=0.020, hz=0.050, hyaw=0, hpit=-3, hrol=6, syaw=0, spit=-2, srol=-5, cyaw=0, cpit=-3, crol=-6, hdyaw=-6, hdpit=-6, hdrol=15,
    lsp=0, lfr=1, lhs=0, **vec("lw", 0.520, 0.055, 1.720), **vec("lf", 0.42, 0.04, 0.90), **vec("ln", 0.05, -1.0, 0.05), **vec("lp", 0.80, 0.10, -0.55), lcu=-8, lth=-22, lsu=8,
    rsp=0, rfr=1, rhs=0, **vec("rw", -0.610, 0.060, 1.500), **vec("rf", -0.62, 0.04, 0.78), **vec("rn", -0.05, -1.0, 0.05), **vec("rp", -0.45, 0.10, -0.95), rcu=-8, rth=-22, rsu=2),
    foot_at("L", 0.470, 0.045, 70, -8, 0.115, k=30, t=0.2, qw=0.75, qx=0.75, qy=-0.60, qz=0.15), foot_at("R", -0.400, 0.060, 76, 14, 0.300, k=30, t=0.2, qw=0.9, qx=-0.90, qy=-0.40, qz=0.25))


def buried(t):
    p = t
    w, v = syc(p), syc(2 * p)
    l = lag(p, 0.12)
    f = lag(3 * p, 0.05)
    c = dict(BUR)
    c["hx"] += 0.014 * w
    c["hrol"] += 2.5 * w
    c["crol"] += -3.0 * l
    c["hdrol"] += -9 * lag(p, 0.18)
    c["hdyaw"] += 14 * lag(2 * p, 0.10) * 0.8
    c["hdpit"] += -4 * (1 - cyc(p)) * 0.5
    c["lwx"] += 0.020 * lag(2 * p, 0.05)
    c["lwz"] += 0.030 * v
    c["rwz"] += -0.034 * lag(2 * p, 0.16)
    c["lfx"] += 0.42 * f
    c["rfx"] += 0.36 * lag(3 * p, 0.22)
    c["lcu"] += 14 * (1 - cyc(3 * p)) * 0.5
    c["rcu"] += 14 * (1 - cyc(2 * p)) * 0.5
    c["Lz"] += 0.030 * lag(2 * p, 0.3)
    c["Lw"] += 10 * lag(3 * p, 0.1)
    c["Lr"] += 6 * lag(2 * p, 0.2)
    c["Rz"] += 0.045 * v
    c["Rw"] += -12 * lag(2 * p, 0.08)
    c["Rx"] += 0.020 * lag(p, 0.3)
    return c


def lag(p, d):
    """A sine that comes late by d but is still 0 at p = 0."""
    return syc(p - d) + syc(d)


MOVES["buried"] = dict(T=1.0, loop=True, f=buried)

_hit = Keys([
    (0.00, READY),
    # the ball goes into the chest: the back shoots out behind, head, arms and legs stay where they were
    (0.050, dict(hx=0.0, hy=0.210, hz=-0.075, hyaw=6, hpit=14, spit=17, cpit=24, cyaw=-3, hdpit=38, hdyaw=4, **vec("lw", 0.300, -0.455, 1.090), **vec("rw", -0.270, -0.470, 1.050), **vec("lf", 0.25, -0.95, 0.10), **vec("rf", -0.20, -0.96, 0.05), **vec("ln", -0.60, -0.10, -0.78), **vec("rn", 0.60, -0.10, -0.78), lsf=14, rsf=14, lcu=4, rcu=4,
                 Lp=-12, Rp=-6, Lz=0.0, Rz=0.0)),
    # folded round it and off the ground
    (0.115, dict(hx=-0.010, hy=0.290, hz=-0.110, hyaw=9, hpit=6, hrol=4, spit=20, cpit=26, crol=-4, hdpit=44, hdrol=-6, **vec("lw", 0.330, -0.400, 0.930), **vec("rw", -0.300, -0.430, 0.860), **vec("lf", 0.30, -0.93, -0.15), **vec("rf", -0.25, -0.92, -0.25),
                 Lx=0.250, Ly=-0.380, Lz=0.270, Lp=-26, Lw=14, Rx=-0.210, Ry=-0.300, Rz=0.170, Rp=-18, Rw=14)),
    (0.215, dict(hx=-0.015, hy=0.250, hz=-0.050, hyaw=6, hpit=0, hrol=6, spit=15, cpit=17, crol=-6, hdpit=26, **vec("lw", 0.430, -0.340, 1.120), **vec("rw", -0.420, -0.370, 1.000), **vec("lf", 0.45, -0.75, 0.35), **vec("rf", -0.50, -0.80, 0.10), **vec("ln", -0.30, -0.70, -0.55), **vec("rn", 0.30, -0.70, -0.60),
                 Lx=0.330, Ly=-0.360, Lz=0.300, Lp=-24, Lw=30, Rx=-0.300, Ry=-0.300, Rz=0.260, Rp=-10, Rw=34)),
    # the back meets the snow, everything else flies on into it
    (0.290, dict(hy=0.040, hz=0.045, hpit=-6, spit=2, cpit=0, hdpit=10, **vec("lw", 0.560, -0.130, 1.560), **vec("rw", -0.590, -0.170, 1.330), Lx=0.450, Ly=-0.170, Lz=0.200, Rx=-0.390, Ry=-0.170, Rz=0.330)),
    (0.340, dict(hy=0.022, hz=0.062, hpit=-3, spit=-3, cpit=-5, hdpit=-16, hdrol=9, crol=-6, **vec("lw", 0.535, 0.050, 1.740), **vec("rw", -0.625, 0.050, 1.510), Lx=BUR["Lx"] + 0.02, Ly=BUR["Ly"] - 0.01, Lz=0.135, Rx=BUR["Rx"] - 0.02, Ry=BUR["Ry"] - 0.01, Rz=0.325)),
    (0.40, BUR),
], drag=dict(hdpit=0.012, hdrol=0.01))
MOVES["hit"] = dict(T=0.40, loop=False, f=arcs(_hit), first=("ready", 0), last=("buried", 0))


def _climb():
    """Peels himself out of the snow, drops onto his feet, stumbles, shakes it off like a dog."""
    k = Keys([
        (0.00, BUR),
        # head and chest come first, the arms are still stuck
        (0.110, dict(**vec("lp", 0.45, 0.70, -0.55), **vec("rp", -0.35, 0.65, -0.65), hy=-0.030, hz=0.045, hpit=4, spit=8, cpit=16, crol=2, hdpit=20, hdrol=0, hdyaw=0, **vec("lw", 0.525, 0.030, 1.640), **vec("rw", -0.560, 0.010, 1.440))),
        (0.200, dict(hy=-0.085, hz=0.030, hpit=10, spit=12, cpit=19, hyaw=-12, cyaw=-14, crol=6, hdpit=22, hdyaw=-14, **vec("lw", 0.500, 0.010, 1.560), **vec("rw", -0.420, -0.420, 1.220), **vec("rf", -0.30, -0.85, 0.35), **vec("rn", 0.40, -0.60, -0.60), Lz=0.100, Ly=0.02, Rz=0.200, Ry=-0.060, Rx=-0.300, Rw=30, Rqw=0.2)),
        (0.290, dict(hy=-0.080, hz=-0.040, hpit=12, spit=10, cpit=14, hyaw=6, cyaw=8, crol=-2, hrol=0, srol=0, hdpit=18, hdyaw=6, **vec("lw", 0.420, -0.420, 1.150), **vec("lf", 0.30, -0.85, 0.20), **vec("ln", -0.40, -0.55, -0.70), **vec("rw", -0.440, -0.330, 1.020), lsu=2)),
        # onto the feet, deep, a step to catch himself
        (0.390, dict(**vec("lp", 0.30, 0.90, -0.30), **vec("rp", -0.30, 0.90, -0.30), hx=0.0, hy=0.050, hz=-0.290, hpit=24, spit=12, cpit=10, hyaw=4, cyaw=2, crol=0, hdpit=20, hdyaw=0, **vec("lw", 0.440, -0.300, 0.830), **vec("rw", -0.430, -0.280, 0.800), **vec("lf", 0.30, -0.80, -0.35), **vec("rf", -0.30, -0.78, -0.40), **vec("ln", -0.35, -0.30, -0.85), **vec("rn", 0.35, -0.30, -0.85), rsu=0, lcu=8, rcu=8, lth=0, rth=0)),
        (0.520, dict(hy=0.040, hz=-0.150, hpit=16, spit=9, cpit=8, hdpit=14, **vec("lw", 0.420, -0.230, 0.860), **vec("rw", -0.415, -0.215, 0.850))),
        (0.860, dict(**vec("lp", 0.38, 0.85, -0.35), **vec("rp", -0.38, 0.85, -0.35), hx=0.0, hy=0.045, hz=-0.140, hpit=10, spit=6, cpit=6, hyaw=0, cyaw=0, crol=0, hdyaw=0, hdpit=8, hdrol=0, **vec("lw", 0.370, -0.300, 0.940), **vec("rw", -0.360, -0.290, 0.935))),
        (0.990, dict(hz=-0.092, hpit=5, spit=3, cpit=2.5, hdpit=2, **vec("lw", 0.275, -0.370, 1.095), **vec("rw", -0.275, -0.370, 1.100), **{q: READY[q] for q in ("lfx", "lfy", "lfz", "lnx", "lny", "lnz", "rfx", "rfy", "rfz", "rnx", "rny", "rnz")})),
        (1.10, READY),
        (0.330, dict(Lx=0.235, Ly=-0.010, Lz=0.0, Lp=14, Lw=12, Lqw=0, Lt=1, Lr=0, Lk=10)), (0.365, dict(Lx=0.235, Ly=-0.010, Lz=0.0, Lp=0, Lw=12)), (0.880, dict(Lx=0.235, Ly=-0.010, Lz=0, Lw=12)), (0.930, dict(Lz=0.022, Lp=8)), (0.975, dict(Lx=READY["Lx"], Ly=READY["Ly"], Lw=READY["Lw"], Lz=0, Lp=0)),
        (0.310, dict(Rx=-0.225, Ry=0.020, Rz=0.060, Rp=30, Rw=14, Rqw=0, Rt=1, Rk=10)), (0.365, dict(Rx=-0.215, Ry=0.012, Rz=0.0, Rp=4, Rw=10)), (0.400, dict(Rp=0)), (1.0, dict(Rx=-0.215, Ry=0.012, Rz=0.0, Rp=0, Rw=7)),
    ], drag=dict(hdpit=0.015))

    def f(t):
        c = k(t)
        e = sstep(0.44, 0.54, t) * (1 - sstep(0.76, 0.94, t))   # the shake runs up from the hips to the head and out into the mitts
        w = lambda d: syc((t - d) * 7.6)
        c["hyaw"] += 11 * e * w(0.0)
        c["syaw"] += 7 * e * w(0.010)
        c["cyaw"] += 13 * e * w(0.020)
        c["hdyaw"] += 34 * e * w(0.045)
        c["hdrol"] += 13 * e * w(0.070)
        a = P.rz(27 * e * w(0.040))
        for s in "lr":
            q = a @ V(c[s + "wx"], c[s + "wy"], 0)
            c[s + "wx"], c[s + "wy"] = q[0], q[1]
            sg = 1 if s == "l" else -1
            c[s + "wz"] += 0.045 * e * w(0.050 + 0.02 * sg)
            c[s + "cu"] += 22 * e * w(0.065)
            h = a @ V(c[s + "fx"], c[s + "fy"], c[s + "fz"] + 0.5 * e * w(0.070))
            c.update(vec(s + "f", *h))
            c.update(vec(s + "n", *(a @ V(c[s + "nx"], c[s + "ny"], c[s + "nz"]))))
        return c
    return f


MOVES["climb"] = dict(T=1.10, loop=False, f=_climb(), first=("buried", 0), last=("ready", 0))

# ---------------------------------------------------------------- won, lost

UP = dict(**vec("lw", 0.330, -0.120, 1.830), **vec("rw", -0.290, -0.060, 1.880), **vec("lf", 0.22, -0.05, 0.97), **vec("rf", -0.10, 0.02, 1.0), **vec("ln", -0.75, -0.65, 0.10), **vec("rn", 0.75, -0.65, 0.10), **vec("lp", 0.90, -0.25, -0.30), **vec("rp", -0.90, -0.25, -0.30), lcu=66, rcu=66, lth=34, rth=34, lsu=10, rsu=14)
_win = Keys([
    (0.00, READY),
    (0.075, dict(**vec("lp", 0.62, 0.62, -0.35), **vec("rp", -0.62, 0.62, -0.35), hz=-0.215, hy=0.070, hpit=14, spit=8, cpit=7, hdpit=6, **vec("lw", 0.330, -0.280, 0.900), **vec("rw", -0.330, -0.260, 0.880), **vec("lf", 0.10, -0.80, -0.35), **vec("rf", -0.10, -0.80, -0.35), **vec("ln", -0.80, -0.20, 0.20), **vec("rn", 0.80, -0.20, 0.20), lcu=50, rcu=50, lth=24, rth=24)),
    (0.175, dict(**vec("lp", 0.70, 0.45, -0.45), **vec("rp", -0.70, 0.45, -0.45), hz=-0.245, hpit=17, spit=9, cpit=9, hdpit=4, **vec("lw", 0.350, -0.200, 0.850), **vec("rw", -0.350, -0.170, 0.830))),
    # up: both mitts, one knee
    (0.265, dict(hz=0.020, hy=0.010, hpit=-1, spit=-3, cpit=-6, hdpit=-14, crol=4, hrol=-2, **UP)),
    (0.400, dict(hz=0.265, hy=0.0, hpit=-4, spit=-5, cpit=-9, hdpit=-20, crol=7, hrol=-5, hyaw=-8, cyaw=6, lwz=1.860 + 0.18, rwz=1.900 + 0.20)),
    (0.505, dict(hz=0.225, hdpit=-16, lwz=1.860 + 0.13, rwz=1.900 + 0.15)),
    (0.640, dict(hz=-0.060, hpit=4, spit=1, cpit=-2, hdpit=-4, crol=2, hrol=0, hyaw=0, cyaw=0, lwz=1.760, rwz=1.800)),
    (0.725, dict(hz=-0.215, hy=0.060, hpit=13, spit=6, cpit=4, hdpit=4, lwz=1.540, rwz=1.570, lwx=0.400, rwx=-0.380, lwy=-0.260, rwy=-0.240)),
    # shakes the mitts, first to one side, then to the other
    (0.880, dict(hx=0.040, hz=-0.070, hy=0.035, hpit=1, spit=-1, cpit=-5, hyaw=6, hrol=-4, srol=4, crol=8, hdpit=-10, hdrol=6, hdyaw=6, lwx=0.400, rwx=-0.180, lwy=-0.150, rwy=-0.130, lwz=1.690, rwz=1.830)),
    (1.040, dict(hx=0.0, hz=-0.130, hrol=0, srol=0, crol=0, hyaw=0, hdpit=-4, hdrol=0, hdyaw=0, lwx=0.320, rwx=-0.310, lwz=1.660, rwz=1.640)),
    (1.200, dict(hx=-0.040, hz=-0.070, hy=0.035, hpit=1, spit=-1, cpit=-5, hyaw=-6, hrol=4, srol=-4, crol=-8, hdpit=-10, hdrol=-6, hdyaw=-6, lwx=0.180, rwx=-0.400, lwy=-0.130, rwy=-0.150, lwz=1.830, rwz=1.690, lcu=66, rcu=66)),
    (1.400, dict(hx=0.0, hz=-0.135, hy=0.050, hpit=7, spit=4, cpit=3, hyaw=0, hrol=0, srol=0, crol=0, hdpit=2, hdrol=0, hdyaw=0, **vec("lw", 0.350, -0.330, 1.350), **vec("rw", -0.350, -0.330, 1.350), lcu=40, rcu=40, lth=20, rth=20)),
    (1.590, dict(hz=-0.092, hpit=4.5, spit=3, cpit=3, hdpit=2.5, **vec("lw", 0.265, -0.370, 1.110), **vec("rw", -0.265, -0.370, 1.110), **{q: READY[q] for q in ("lfx", "lfy", "lfz", "lnx", "lny", "lnz", "rfx", "rfy", "rfz", "rnx", "rny", "rnz", "lpx", "lpy", "lpz", "rpx", "rpy", "rpz", "lcu", "rcu", "lth", "rth", "lsu", "rsu")})),
    (1.80, READY),
    # feet: up on the toes, off, one knee high, down where they were
    (0.200, dict(Lp=0, Rp=0, Lz=0, Rz=0)), (0.265, dict(Lp=46, Rp=50, Lz=0, Rz=0, Lx=0.215, Ly=0.012, Rx=-0.215, Ry=0.012, Lt=1, Rt=1)), (0.400, dict(Lz=0.440, Lp=30, Ly=-0.150, Rz=0.250, Rp=74, Ry=0.200, Lt=0.4, Rt=0.4, Lx=0.190, Rx=-0.170)), (0.505, dict(Lz=0.330, Lp=20, Ly=-0.090, Rz=0.215, Rp=62, Ry=0.130)),
    (0.640, dict(Lz=0, Rz=0, Lp=18, Rp=24, Lx=0.215, Ly=0.012, Rx=-0.215, Ry=0.012, Lt=1, Rt=1)), (0.690, dict(Lp=0, Rp=0)), (0.790, dict(Lp=0, Rp=0)), (0.880, dict(Rp=24, Lp=0)), (1.040, dict(Rp=0, Lp=0)), (1.200, dict(Lp=24, Rp=0)), (1.380, dict(Lp=0, Rp=0)),
], drag=dict(hdpit=0.02, hdrol=0.03, hdyaw=0.03, crol=0.015))
MOVES["win_a"] = dict(T=1.80, loop=False, f=arcs(_win), first=("ready", 0), last=("ready", 0), feet="LR")

_low0 = dict(hx=0.012, hy=0.200, hz=-0.170, hyaw=-3, hpit=40, hrol=-1, syaw=0, spit=17, srol=0, cyaw=2, cpit=14, crol=2, hdyaw=-6, hdpit=50, hdrol=4)


def _knees(c):
    """Lays the mitts on the thighs, just above the knees."""
    i = {}
    P.solve(c, i)
    o = {}
    for s, p, sg in (("L", "l", 1), ("R", "r", -1)):
        k, h = i["X"]["Shin" + s], i["X"]["Thigh" + s]
        a = unit(h - k)
        flat = lambda v, n: unit(v - n * float(v @ n))
        n = flat(V(sg * 0.42, -0.70, 0.60), a)               # from the bone to the mitt
        f = flat(V(-sg * 0.62, -0.30, -0.72), n)             # fingers: inwards, over the knee
        palm = k + a * 0.085 + n * 0.124
        o.update({**vec(p + "w", *(palm - f * 0.100 + n * 0.050)), **vec(p + "f", *f), **vec(p + "n", *(-n)), p + "cu": 26, p + "th": -6, **vec(p + "p", sg * 0.95, 0.10, 0.10), p + "su": 8, p + "sf": 0})
    return o


_lfeet = dict(Lx=0.215, Ly=0.012, Lw=7, Rx=-0.215, Ry=0.012, Rw=7, Lk=8, Rk=8)


def _lose():
    a = merge(READY, _lfeet, _low0)
    a.update(_knees(a))
    b = merge(a, dict(hz=-0.155, hpit=36, spit=12, cpit=6, hdpit=36, hdyaw=-6))
    b.update(_knees(b))
    b.update(lsu=16, rsu=16)
    d = merge(a, dict(hz=-0.158, hpit=36, spit=12, cpit=7, hdpit=20, hdyaw=0, hdrol=0))
    d.update(_knees(d))
    d.update(lsu=14, rsu=14)
    n = lambda c: {k: v for k, v in c.items() if k in BODY or k in ARMS}
    k = Keys([
        (0.00, READY),
        (0.090, dict(hz=-0.060, hy=0.020, hpit=-3, spit=-3, cpit=-6, hdpit=-20, lsu=12, rsu=12, **vec("lw", 0.340, -0.250, 0.980), **vec("rw", -0.330, -0.240, 0.970), **vec("lf", 0.25, -0.60, 0.20), **vec("rf", -0.25, -0.60, 0.15))),
        (0.320, merge(n(a), dict(hz=-0.195, cpit=17, hdpit=56))), (0.440, n(a)), (0.600, n(b)), (0.860, n(a)), (1.020, n(b)), (1.280, merge(n(a), dict(hdpit=44))), (1.450, n(d)),
        (1.640, dict(hx=0.0, hy=0.070, hz=-0.120, hpit=12, spit=6, cpit=4, hyaw=0, cyaw=0, crol=0, hdpit=4, **vec("lw", 0.330, -0.340, 0.950), **vec("rw", -0.330, -0.335, 0.950), **vec("lf", 0.12, -0.75, 0.35), **vec("rf", -0.12, -0.75, 0.35), **vec("ln", -0.60, -0.50, -0.45), **vec("rn", 0.60, -0.50, -0.45), lsu=2, rsu=2)),
        (1.80, READY),
    ], base=READY, drag=dict(hdpit=0.03, hdrol=0.03))
    return k


MOVES["lose"] = dict(T=1.80, loop=False, f=_lose(), first=("ready", 0), last=("ready", 0), feet="LR")
