"""The special snowballs: one that comes twice, one that hangs still in the air, one of clear ice. And the moment one is earned.
All of them are made of the ice of the perfect catch; its three notes D E A count one, two, three wherever they turn up."""
import dsp  # before numpy: it keeps every process to one thread
import numpy as np

from ball import thrown
from book import done, shot
from dsp import N, SR, T, TAU, Mix, bp, contact, curve, drift, eq, fade, grains, hit_env, hp, lp, norm, note, pan, place, resonate, sat, scurve, svf, white
from materials import BAR, crunch, ice_block, ice_run, ice_tick, q60, rms, space, squeak, stick_slip, thump, weight, whoosh


def cries(n, r, ways, slow, loud=1.0, lose=0.003, ms=0.22):
    """What a sheet of ice shouts when it is struck: falling chirps, a little different left and right."""
    x = contact(n, ms, r, 0.3)
    y = np.stack([ice_run(x, [(d * (1 + (0.025 if (i + c) % 2 else -0.025)), g) for i, (d, g) in enumerate(ways)], slow, 1700.0, lose) for c in range(2)], 1)
    return loud * norm(hp(y, 420, 2))


def splinters(n, r, count, dens, f=(2600, 7600), q=(6, 20)):
    """Frost letting go: single dry ticks, no hiss between them."""
    return norm(grains(n, r, count, dens, f, q, 1.4, 14, 0.85, 0.5, -2.2))


# ---------------------------------------------------------------- earned

@shot('ready', level=-14.0, fout=0.3, tips=2.5, kbps=192)
def ready(v, r):
    """The three notes of three perfect catches run up and burst open into the octave. Proud, and over before the ball is back."""
    m = Mix(0.92)
    n = m.n
    top = 0.195
    ring = np.zeros((n, 2))
    for q, at, g, t60, p in (('D5', 0.0, 0.62, 0.7, -0.4), ('E5', 0.065, 0.66, 0.7, 0.4), ('A5', 0.13, 0.8, 1.5, -0.2), ('D6', top, 1.0, 1.7, 0.1),
            ('D5', top, 0.55, 1.6, 0.0)):
        k = n - N(at)
        place(ring, ice_block(k, r, note(q), t60, 1.25, 0.6, 0.24, 0.2, twin=0.25), at, g, p)
    m.add(ring, 0, win=0.1)
    m.add(cries(N(0.7), r, [(4, 1.0), (13, 0.8), (27, 0.5)], 9.5), -7, top, win=0.05)
    # air rushes in under the run and lets go of the last note
    k = N(top + 0.004)
    m.add(whoosh(k, r, curve(k, [(0, 900), (top, 4200)], True), scurve(k, [(0, 0.12), (top - 0.012, 1), (top, 0)]), 1.0, 1.9, 0.6), -9)
    m.add(weight(0.6, r, 170, 74, 0.012, 0.035, 1.8, 0.07, 3, 0.005), -4.5, top)
    m.add(crunch(N(0.2), r, 150, [(0, 1), (0.006, 0.7), (0.03, 0.15), (0.1, 0)], (1300, 6200)), -7, top, win=0.02)
    m.add(splinters(n, r, 60, [(0, 0), (top, 0.2), (top + 0.05, 1), (0.6, 0.3), (0.9, 0)]), -19)
    y = eq(norm(m.y), ('peak', 3100, 3.0, 0.8))                                              # it has to be heard over everything
    y = space(space(sat(y, 1.25), 'court', 0.4), 'frost', 0.05)
    return y * scurve(len(y), [(0, 1), (0.56, 1), (0.84, 0), (9, 0)])[:, None]


# ---------------------------------------------------------------- the one that comes twice

AGAIN = 0.6                  # seconds after which the same throw comes again, as in the rules


def hollow(n, r, pitch, env, q=17.0):
    """Air in something hollow: a blown note without a voice in it."""
    y = np.zeros((n, 2))
    for k, g, w in ((1.0, 1.0, 1.0), (2.0, 0.34, 1.3), (3.02, 0.22, 1.2), (4.05, 0.07, 1.0)):
        for c in range(2):
            f = pitch * k * (1 + 0.004 * drift(n, r, 5))
            x = svf(svf(white(n, r), f, q * w, 'bp'), f, q * w * 0.7, 'bp')
            y[:, c] += g * x / rms(x)
    m = y.mean(1, keepdims=True)
    return norm((m + (y - m) * 0.6) * env[:, None])


@shot('echo', level=-16.0, exact=True, fout=0.25, tips=3.0)
def echo(v, r):
    """One throw, and with it a hollow call. The valley keeps it for as long as the second ball takes, and throws it back:
    paler, thinner, from further off."""
    n = N(1.3)
    near = thrown(0, r, 0.8)
    m = Mix(1.3)
    m.add(near, 0)
    k = N(0.62)
    a, d = note('A3'), note('D4')
    tune = curve(k, [(0, a * 0.94), (0.05, a), (0.13, a), (0.19, d), (0.62, d * 0.985)], True)
    up = scurve(k, [(0, 0), (0.045, 0.8), (0.13, 0.55), (0.2, 1), (0.36, 0.45), (0.6, 0)])
    m.add(hollow(k, r, tune, up), -4, 0.015)
    first = m.y.copy()
    # the double: only its hollow middle comes back, and it has lost its feet
    j = N(0.7)
    pale = near[:j].copy()
    pale = lp(bp(pale, 380, 1900, 2), 2400, 3) + 0.9 * svf(pale, 640, 5, 'bp') + 0.6 * svf(pale, 1270, 6, 'bp')
    pale = fade(pale, 0.016, 0.1)                                                            # no edge left on it
    p = np.zeros((n, 2))
    place(p, norm(pale[:, ::-1]), AGAIN, 1.0)
    place(p, norm(hollow(k, r, tune * 0.997, up, 24.0)), AGAIN + 0.01, 0.8)
    p = space(p, 'valley', 0.10)
    wide = p.mean(1, keepdims=True)
    p = wide + 1.35 * (p - wide)
    y = norm(first) + 0.38 * norm(p)
    y = space(y, 'court', 0.4)
    y = y + 0.05 * norm(space(first, 'valley', 1.0) - first)                                # and between the two the hills murmur
    return y[:n] * scurve(n, [(0, 1), (1.0, 1), (1.29, 0), (1.3, 0)])[:, None]


# ---------------------------------------------------------------- the one that hangs still

STOP = 0.215                 # seconds of rushing before nothing moves any more


@shot('time_stop', level=-17.0, exact=True, fout=0.12, tips=3.0)
def time_stop(v, r):
    """A ball in full flight, and somebody holds the world: the rush runs backwards into itself and is cut off. What is left
    is a little frost growing round it."""
    m = Mix(0.72)
    n = m.n
    k = N(STOP)
    t = T(k)
    u = t / STOP
    # it was already flying when this begins; then it is drawn in, faster and faster, higher and narrower
    e = 0.55 * np.exp(-t / 0.045) + (np.exp(3.4 * u) - 1) / (np.exp(3.4) - 1)
    e = e * np.clip((STOP - t) / 0.0016, 0, 1)
    c = curve(k, [(0, 1250), (0.045, 760), (0.13, 1300), (STOP, 4300)], True)
    air = np.zeros((k, 2))
    for ratio, g in ((0.55, 0.9), (1.0, 1.0), (1.8, 0.5)):
        for ch in range(2):
            x = svf(svf(white(k, r), np.minimum(c * ratio, 9000), 1.5, 'bp'), np.minimum(c * ratio, 9000), 0.9, 'bp')
            air[:, ch] += g * x / rms(x)
    mid = air.mean(1, keepdims=True)
    air = mid + (air - mid) * (1.5 * (1 - u) + 0.1)[:, None]                                  # from all round into one point
    flut = 1 + 0.3 * np.cos(TAU * np.cumsum(curve(k, [(0, 26), (STOP, 95)], True)) / SR) * (1 - 0.6 * u)
    m.add(air * (e * flut)[:, None], 0)
    # a throw played backwards underneath: the snow goes back where it came from
    back = thrown(1, r, 0.4)[:k][::-1]
    m.add(back * np.clip((STOP - t) / 0.0016, 0, 1)[:, None] * (0.15 + 0.85 * u ** 1.5)[:, None], -4)
    pull = np.sin(TAU * np.cumsum(curve(k, [(0, 88), (STOP, 210)], True)) / SR) * e
    m.add(pull, -9)
    # it locks: very small, very dry. Then nothing, and in the nothing the frost
    m.add(ice_tick(r, 2900, 0.03, 1.4), -13, STOP + 0.001, win=0.02)
    m.add(resonate(contact(N(0.1), 0.5, r, 0.4), [310, 520, 830], [1, 0.8, 0.5], [0.05, 0.035, 0.02]), -13, STOP, win=0.02)
    f = np.zeros((n, 2))
    j = n - N(STOP)
    place(f, splinters(j, r, 34, [(0, 0), (0.05, 0.25), (0.12, 1), (0.24, 0.6), (0.4, 0.12), (0.47, 0)], (3000, 8200), (8, 26)), STOP, 1.0)
    place(f, squeak(N(0.3), r, curve(N(0.3), [(0, 70), (0.3, 190)], True), scurve(N(0.3), [(0, 0), (0.12, 1), (0.28, 0), (0.3, 0)]),
            ((2300, 1, 14), (3900, 0.7, 16), (5600, 0.4, 16))),
          STOP + 0.06, 0.16)
    m.add(space(f, 'frost', 0.10), -15)
    return m.y * scurve(n, [(0, 1), (0.6, 1), (0.715, 0), (0.72, 0)])[:, None]


@shot('time_tick', level=-17.0, exact=True, fout=0.03, tips=4.0)
def time_tick(v, r):
    """A hair crack runs through the frozen air and stops. Dry, small, close to the ear."""
    n = N(0.12)
    f = 1480 * np.array([1, 1.47, 1.93, 2.61, 3.34, 4.4]) * r.uniform(0.98, 1.02, 6)
    a = np.array([0.7, 1.0, 0.85, 0.8, 0.5, 0.3])
    x = contact(n, 0.11, r, 0.6) + contact(n, 0.10, r, 0.6, 0.0065, 0.42) + contact(n, 0.10, r, 0.6, 0.0105, 0.24)
    y = np.stack([resonate(x, f * k, a * r.uniform(0.7, 1.2, 6), 0.085 * (f / f[0]) ** -0.8) for k in (1.0, 1.013)], 1)
    knock = resonate(contact(n, 0.55, r, 0.3), [365, 610, 940], [1, 0.9, 0.6], [0.035, 0.028, 0.018])                # a knuckle on a frozen pond
    y = norm(y) + 0.6 * pan(norm(knock)) + 0.3 * splinters(n, r, 16, [(0, 1), (0.02, 0.5), (0.06, 0.1), (0.1, 0)])
    return hp(y, 180, 2) * scurve(n, [(0, 1), (0.05, 1), (0.118, 0), (0.12, 0)])[:, None]


@shot('time_go', level=-14.5, fout=0.14, tips=4.0)
def time_go(v, r):
    """The frost bursts and the ball is gone, twice as fast as before: a crack, and a rush that climbs away from you."""
    m = Mix(0.64)
    n = m.n
    t = T(n)
    m.add(cries(n, r, [(2.2, 1.0), (7, 0.8), (15, 0.4)], 9.0, ms=0.16), 0, win=0.02)
    m.add(resonate(contact(n, 0.35, r, 0.5), np.array([420, 690, 1080, 1730, 2650]) * r.uniform(0.96, 1.04, 5), [0.9, 1, 0.9, 0.7, 0.5],
            [0.07, 0.055, 0.04, 0.03, 0.02]), -1.5, win=0.02)
    m.add(crunch(n, r, 260, [(0, 1), (0.007, 0.8), (0.03, 0.25), (0.1, 0.03), (0.2, 0)], (1300, 6800), (0.9, 3.0)), 0, win=0.02)
    m.add(weight(0.4, r, 190, 80, 0.012, 0.028, 1.8, 0.05, 3, 0.004), -4)
    # away: the air climbs with it, and it spins at twice the speed
    pk = 0.052
    c = curve(n, [(0, 640), (pk, 2900), (0.16, 2300), (0.36, 1500), (0.64, 1050)], True)
    spin = 1 + 0.32 * np.cos(TAU * 52 * t) * np.exp(-t / 0.4)
    m.add(whoosh(n, r, c, hit_env(n, pk, 0.085, 0.19, 0.35) * spin, 1.25, 2.0, 0.4), 5)
    zip_ = np.sin(TAU * np.cumsum(curve(n, [(0, 170), (0.06, 540), (0.3, 430), (0.64, 400)], True)) / SR) * hit_env(n, 0.03, 0.05)
    m.add(zip_ * (1 + 0.5 * drift(n, r, 90)), -15)
    m.add(splinters(n, r, 70, [(0, 1), (0.03, 0.7), (0.15, 0.4), (0.45, 0.05), (0.6, 0)]), -13)
    return done(m, 'court', 0.5, 0.02, 1.3)


# ---------------------------------------------------------------- the one of clear ice

def glass(n, r, f1, rate, env):
    """Ice under tension: it is bent, sticks and slips inside, and sings on the edge of breaking."""
    x = stick_slip(n, r, rate, 0.05, 0.35, 0.02, 0.0002) * env
    f = f1 * BAR[:5]
    y = np.stack([resonate(x, f * k, np.array([1, 0.8, 0.6, 0.4, 0.2]) * r.uniform(0.8, 1.2, 5), 0.16 * BAR[:5] ** -0.7) for k in (1.0, 1.004)], 1)
    return norm(y)


@shot('crystal', level=-15.0, fout=0.4, tips=2.5, kbps=192)
def crystal(v, r):
    """A ball of clear ice leaves the mitts. The whole sheet it was cut from seems to sing after it."""
    m = Mix(1.15)
    n = m.n
    m.add(ice_tick(r, 2500, 0.07, 1.3), -3, win=0.02)
    m.add(thrown(1, r, 0.3), -8)
    m.add(cries(n, r, [(6, 1.0), (21, 0.95), (43, 0.75), (78, 0.6), (130, 0.45)], 7.6, lose=0.0016), 4, win=0.1)
    k = N(0.42)
    m.add(glass(k, r, note('A5'), curve(k, [(0, 150), (0.3, 420), (0.42, 440)], True), scurve(k, [(0, 0.2), (0.05, 0.6), (0.22, 1), (0.33, 0.35), (0.42, 0)])), -12,
            0.01, win=0.1)
    ring = np.zeros((n, 2))
    for q, at, g, p in (('A5', 0.0, 0.7, -0.35), ('D6', 0.012, 1.0, 0.3), ('A6', 0.03, 0.22, 0.0)):
        place(ring, ice_block(n - N(at), r, note(q), 1.5, 1.3, 1.1, 0.3, 0.18, twin=0.5), at, g, p)
    m.add(ring, -3.5, win=0.1)
    m.add(splinters(n, r, 50, [(0, 0.6), (0.05, 1), (0.4, 0.3), (0.9, 0)]), -17)
    m.add(thump(0.3, 150, 92, 0.02, 0.03, 0.002, 1.3), -8)
    y = space(space(sat(norm(m.y), 1.15), 'court', 0.4), 'frost', 0.07)
    return y * scurve(len(y), [(0, 1), (0.62, 1), (1.05, 0), (9, 0)])[:, None]


COUNT = ('D6', 'E6', 'A6')   # one, two, three: the notes of the perfect catch an octave higher


@shot('crystal_bounce', 'abc', level=-15.0, fout=0.25, tips=3.0, kbps=192)
def crystal_bounce(v, r):
    """Hard on hard: solid ice strikes and leaps off again with its note still in it."""
    m = Mix(0.72)
    n = m.n
    f1 = note(COUNT[v])
    k = f1 / note('D6')
    # the knock itself: two hard things meeting, short, with something heavy behind it
    f = np.array([520, 860, 1390, 2240, 3420, 5100]) * k ** 0.5 * r.uniform(0.96, 1.04, 6)
    m.add(resonate(contact(n, 0.14, r, 0.4), f, [0.8, -1, 0.9, 0.9, -0.7, 0.4], q60(f, [6, 7, 8, 9, 9, 8])), 1, win=0.02)
    m.add(weight(0.4, r, 200 * k ** 0.4, 92 * k ** 0.4, 0.01, 0.024, 1.8, 0.045, 3, 0.004), -4)
    ring = ice_block(n, r, f1, 0.85, 1.9, 1.2, 0.6, 0.12, twin=0.4) + 0.35 * ice_block(n, r, f1 / 2, 0.5, 1.6, 0.8, 0.5, 0.15)
    m.add(eq(ring, ('low', 1.5 * f1, -9, 0.8)), 0, win=0.05)                                 # its glass is louder than its note
    m.add(cries(n, r, [(4, 0.45), (12 - 2 * v, 0.9), (26 - 3 * v, 0.7), (47 - 5 * v, 0.5)], 9.0 + v, ms=0.14), 1, win=0.05)
    # off again: a quick breath of air upwards
    m.add(whoosh(n, r, curve(n, [(0, 1100 * k), (0.07, 3000 * k), (0.3, 1900 * k), (0.72, 1500)], True), hit_env(n, 0.05, 0.05, 0.1, 0.2), 1.4, 1.8, 0.4), -4)
    m.add(splinters(n, r, 46, [(0, 1), (0.02, 0.5), (0.1, 0.4), (0.35, 0.05), (0.5, 0)]), -11, win=0.02)
    y = space(sat(norm(m.y), 1.25), 'court', 0.4)
    return y * scurve(len(y), [(0, 1), (0.34, 1), (0.64, 0), (9, 0)])[:, None]
