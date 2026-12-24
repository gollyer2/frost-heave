"""Hands: pressing snow, catching, catching perfectly, and clapping on nothing."""
import dsp  # before numpy: it keeps every process to one thread
import numpy as np

from book import done, shot
from dsp import N, SR, T, TAU, Mix, contact, curve, db, fade, grains, hit_env, hp, norm, note, place, resonate, sat, scurve, svf, white
from materials import COLD, DEEP, chunks, cloth, crunch, ice_block, ice_run, lumps, mitten_clap, powder, rms, smack, space, squeak, thump, weight, whumpf


@shot('pack', 'abcd', level=-21.0)
def pack(v, r):
    """Snow pressed and turned between two mitts: it creaks, gives, and creaks a little higher."""
    m = Mix(0.5)
    n = m.n
    two = v in (1, 3)
    if two:
        press = [(0, 0.4), (0.025, 1), (0.08, 0.8), (0.125, 0.12), (0.16, 0.5), (0.195, 1), (0.26, 0.55), (0.345, 0.06), (0.43, 0)]
        rate = [(0, 160), (0.09, 270), (0.135, 180), (0.2, 235), (0.32, 380), (0.5, 390)]
    else:
        press = [(0, 0.35), (0.04, 0.85), (0.12, 1), (0.2, 0.6), (0.3, 0.12), (0.4, 0)]
        rate = [(0, 140), (0.1, 220), (0.19, 345), (0.31, 420), (0.5, 430)]
    k = [1.0, 1.12, 0.87, 1.05][v]
    e = scurve(n, press)
    m.add(squeak(n, r, curve(n, rate, True) * k, e ** 1.1), -1.5)
    m.add(crunch(n, r, 420, e ** 1.2, (620, 4900), (0.9, 2.6)), 0)
    m.add(chunks(n, r, 60, e ** 1.5, (170, 760)), -4)
    m.add(squeak(n, r, curve(n, [(a, b * 0.27) for a, b in rate], True) * k, e, DEEP, 0.22, 0.12), -5)
    m.add(whumpf(n, r, e ** 1.6, 800, 240, 0.4), -7)
    m.add(thump(0.5, 150 * k, 84 * k, 0.03, 0.045, 0.006, 1.3), -7)
    if two:
        m.add(thump(0.3, 160 * k, 92 * k, 0.03, 0.04, 0.008, 1.3), -8, 0.165)
    m.add(cloth(n, r, e, 40, (900, 3800)), -12)                                             # knitted wool on ice crystals
    m.add(powder(n, r, 900, e), -16)
    return done(m, 'close', 0.13, 0.05, 1.3)


# ---------------------------------------------------------------- the catch

def between(size, *three):
    """A value for a small, a middling and a big ball."""
    return float(np.interp(size, (0, 1, 2), three))


def caught(v, r, size):
    """Packed snow driven into a thick padded mitt. First the flat dry smack of the palm, then the mass arriving behind it,
    then the ball settling into the padding, then what broke off falls on boots and snow."""
    s = lambda *three: between(size, *three)
    k = [1.0, 1.15, 0.89][v]
    edge = [0, 1.8, -1.8][v]                                     # in the palm; on its heel, where it cracks; deep in the pocket
    m = Mix(s(0.62, 0.95, 1.4))
    n = m.n
    end = n / SR
    m.add(smack(n, r, s(760, 590, 460) * k, s(1.7, 1.45, 1.25), s(0.8, 1.1, 1.6), db(edge * 0.8), s(0.42, 0.36, 0.3) * db(edge)), s(3, 5, 7), win=0.02)
    # the mass: short and dense, a few thousandths behind the palm. It knocks once and is swallowed. No drum
    behind = s(0.003, 0.0045, 0.0065)
    m.add(weight(end, r, s(215, 168, 138) * k, s(100, 69, 48) * k, s(0.009, 0.013, 0.02), s(0.02, 0.036, 0.056), s(1.5, 1.8, 2.1), s(0.04, 0.066, 0.105),
                 int(s(3, 4, 5)), s(0.005, 0.008, 0.012)), s(-3.5, -1, 0.5) - 0.7 * edge, behind)
    # the ball is not a stone: it squashes, and the snow inside it locks together
    m.add(whumpf(n, r, hit_env(n, s(0.0012, 0.0018, 0.0026), s(0.012, 0.021, 0.036), s(0.026, 0.05, 0.09), 0.16),
                 s(2900, 2400, 2000) * k, s(330, 250, 190), s(0.012, 0.02, 0.034)), s(-5, -3, -0.5) - 0.7 * edge)
    # dry snow on wool, only the first few thousandths
    m.add(whumpf(n, r, hit_env(n, 0.0004, s(0.0036, 0.0048, 0.0064)), s(6800, 6000, 5200) * k, s(1100, 850, 650), 0.006), s(-3.5, -3, -2.5) + edge, win=0.02)
    late = s(0.011, 0.017, 0.026) * [1, 1.35, 0.8][v]
    # two or three hundred cycles: the hollow of the glove and the chest behind it. This is what a small speaker has of the weight
    f = s(335, 262, 205) * k * np.array([1, 1.37, 1.83, 2.46, 3.2, 4.1]) * r.uniform(0.95, 1.05, 6)
    glove = np.stack([resonate(contact(n, s(0.7, 0.95, 1.25), r, 0.3), f * r.uniform(0.985, 1.015, 6), np.array([0.85, -1, 0.95, 0.75, -0.55, -0.4]) * r.uniform(0.8, 1.2, 6),
                               s(0.038, 0.055, 0.082) * (f / f[0]) ** -0.55) for _ in range(2)], 1)
    m.add(glove, s(0, 3, 5.5) - 0.4 * edge, 0.45 * behind)
    # dense and even: a single big crack would be a second hit
    m.add(crunch(n, r, int(s(170, 330, 640)), [(0, 0.3), (0.004, 1), (late, 0.4), (late * 1.7, 0.34), (late * 3.2, 0.16), (late * 6, 0.03), (late * 10, 0)],
                 (s(760, 620, 480) * k, s(5000, 4500, 4000) * k), alpha=2.0, span=7, cluster=0.2), s(-6.5, -6.3, -6.3) + edge)
    m.add(chunks(n, r, int(s(44, 84, 160)), [(0, 0.6), (0.004, 1), (late, s(0.5, 0.65, 0.8)), (late * 3, 0.16), (late * 6, 0.02), (late * 9, 0)],
                 (s(210, 160, 105), s(900, 740, 600)), alpha=2.0, span=5), s(-9, -7, -5.5))
    m.add(squeak(N(0.3), r, curve(N(0.3), [(0, s(330, 260, 200)), (0.1, s(230, 170, 120)), (0.3, 100)], True) * k,
                 scurve(N(0.3), [(0, 0.1), (late, 1), (late * 3, 0.35), (min(0.29, late * 6), 0)]), COLD if size < 1 else DEEP), s(-16, -14, -12))
    if size > 0.5:                                                                         # the arms give, and the jacket takes it
        m.add(thump(0.5, s(0, 112, 88) * k, s(0, 66, 54) * k, 0.02, s(0, 0.03, 0.05), 0.007, 1.5), s(0, -8, -4.5), s(0, 0.026, 0.038), 0.08)
        m.add(cloth(n, r, scurve(n, [(0, 0), (0.03, 1), (s(0, 0.14, 0.24), 0.2), (s(0, 0.28, 0.48), 0)]), 26, (170, 1300)), s(0, -15, -12))
    # crumbs: first a sprinkle, then single bits on snow
    m.add(powder(n, r, int(s(700, 1500, 3600)), [(0, 0.1), (0.03, 1), (0.1, 0.6), (s(0.24, 0.36, 0.6), 0.16), (end - 0.03, 0)]), s(-17, -16, -14.5))
    # they fall from the height of the chest: less than half a second later they patter down
    m.add(lumps(n, r, int(s(9, 16, 32)), [(0, 0), (0.08, 0.1), (s(0.27, 0.3, 0.32), 0.25), (s(0.38, 0.42, 0.45), 1), (s(0.47, 0.56, 0.7), 0.35), (end - 0.1, 0)],
                (s(0.08, 0.1, 0.14), s(0.26, 0.42, 0.85)), soft=0.3, thin=0.4), s(-22, -20, -17.5))
    return done(m, 'court', s(0.45, 0.5, 0.55), s(0.05, 0.08, 0.12), s(1.3, 1.4, 1.5), s(2, 2.5, 3), s(0.009, 0.011, 0.014))


@shot('catch_s', 'abc', level=-17.6)
def catch_s(v, r):
    return caught(v, r, 0)


@shot('catch_m', 'abc', level=-16.2)
def catch_m(v, r):
    return caught(v, r, 1)


@shot('catch_l', 'abc', level=-14.3)
def catch_l(v, r):
    return caught(v, r, 2)


# ---------------------------------------------------------------- the perfect catch

HIT = 0.050                  # seconds from the start of the file to the impact, the same in all three
GAP = 0.009                  # of nothing at all, just before it
NOTES = ('D5', 'E5', 'A5')   # a, b, c climb: first, second and third perfect catch on the way to a special snowball.
                             # Everything in the game that has a note stands in D (ice on D E A, horns on D and A), and so must the music


def frozen_breath(n, r, f1, t60):
    """Cold air that has taken on the note of the ice: without it the end of the ring would be a bare tone."""
    y = np.zeros((n, 2))
    t = T(n)
    for ratio, q, g, k in ((1.0, 26, 1.0, 1.0), (2.43, 34, 0.5, 0.6), (4.13, 30, 0.28, 0.4)):
        e = (1 - np.exp(-t / 0.05)) * 10 ** (-3 * t / (t60 * k))
        for c in range(2):
            x = svf(svf(white(n, r), f1 * ratio, q, 'bp'), f1 * ratio, q * 0.7, 'bp')
            y[:, c] += g * x / rms(x) * e
    return y / np.abs(y).max()


@shot('perfect', 'abc', level=-12.6, exact=True, fout=0.35, kbps=192)
def perfect(v, r):
    """The air is drawn out of the world for a blink. Then one clean deep hit, and the note of the ice stays in the cold."""
    f1 = note(NOTES[v])
    k = [1.0, 1.05, 0.96][v]
    m = Mix(2.9)
    n = m.n
    t = T(n)
    b = N(HIT)
    # the breath: from all round into the middle, rising, shut off
    stop = HIT - GAP
    u = np.clip(t[:b] / stop, 0, 1)
    e = (np.exp(2.6 * u) - 1) / (np.exp(2.6) - 1) * 0.84 + 0.16
    e = e * np.clip((stop - t[:b]) / 0.0018, 0, 1)
    c = curve(b, [(0, 480), (stop, 3000), (HIT, 3000)], True)
    mid = svf(svf(white(b, r), c, 1.0, 'bp'), c, 0.7, 'bp')
    side = svf(svf(white(b, r), c, 1.0, 'bp'), c, 0.7, 'bp') * (1 - u) ** 0.7
    breath = np.stack([mid / rms(mid) + 1.2 * side / rms(side), mid / rms(mid) - 1.2 * side / rms(side)], 1)
    pull = np.sin(TAU * np.cumsum(curve(b, [(0, 150), (stop, 72), (HIT, 72)], True)) / SR)
    back = ice_block(N(0.5), r, f1, 0.5, 0.6)[:b][::-1]                                     # the note itself runs backwards into the hit
    m.add(breath * e[:, None], -6, win=0.02)
    m.add(pull * e ** 1.3, -13, win=0.02)
    m.add(back * (e ** 1.2)[:, None], -16, win=0.02)
    # the hit: hard, clean, deep. Hardly a crumb
    j = n - b
    m.add(smack(j, r, 640 * k, 2.0, 1.0, 1.1, 0.45), 5, HIT, win=0.02)
    m.add(weight(0.9, r, 190 * k, 53 * k, 0.013, 0.05, 2.0, 0.095, 3, 0.005), 3.5, HIT)
    m.add(thump(0.4, 260 * k, 112 * k, 0.01, 0.026, 0.0012, 1.6), -2, HIT)
    m.add(whumpf(j, r, hit_env(j, 0.001, 0.014, 0.036, 0.12), 3200, 240, 0.014), -6, HIT)
    m.add(crunch(j, r, 200, [(0, 0.6), (0.003, 1), (0.014, 0.3), (0.04, 0.04), (0.08, 0)], (900, 5600)), -9, HIT)
    y = norm(space(sat(norm(m.y, 0.92), 1.4), 'court', 0.5))
    # the ring: a block of clear lake ice, set free by the hit
    ring = ice_block(j, r, f1, 2.5, 1.0, 0.42, 0.2, 0.26, twin=0.22)
    ring *= (1 - np.exp(-T(j) / 0.0035))[:, None]                                          # it blooms out of the hit instead of clicking with it
    run = np.stack([ice_run(contact(j, 0.3, r, 0.3), [(7 + c, 1.0), (19 - c, 0.6), (31 + c, 0.42), (43 - c, 0.28)], 8.0) for c in (0, 2)], 1)
    # the note itself stays dry and hangs still: a room would make it waver. Only its glass and the cry of the ice go out over the lake
    ring, run = norm(ring), 0.35 * norm(hp(run, 500, 2))
    ring = ring + run + 0.1 * space(hp(ring, 2.1 * f1, 6) + run, 'frost', 1.0) + 0.2 * frozen_breath(j, r, f1, 2.2)
    dust = grains(j, r, 46, [(0, 0.2), (0.12, 1), (0.5, 0.5), (1.3, 0.1), (1.9, 0)], (3400, 7800), (9, 26), 1.6, 9, 0.95, 0.3, -2.4)
    z = np.zeros((n, 2))
    place(z, norm(ring), HIT, 0.5)
    place(z, norm(space(dust, 'frost', 0.6)), HIT, 0.014)
    return fade(y + z, 0.0, 0.6)


# ---------------------------------------------------------------- nothing caught

@shot('miss', 'ab', level=-20.0)
def miss(v, r):
    """Two big empty mitts meet: a flat, slightly foolish 'pof', the air squeezed out between them, sleeves after it."""
    m = Mix(0.5)
    n = m.n
    k = [1.0, 0.9][v]
    y = np.zeros((n, 2))
    place(y, mitten_clap(r, 1.5 / k, 1.1), 0.0, 1.0, -0.06)
    if v == 1:
        place(y, mitten_clap(r, 1.1, 0.9), 0.027, 0.62, 0.14)                               # not even both at once
    m.add(y, 0)
    m.add(thump(0.3, 210 * k, 118 * k, 0.014, 0.022, 0.0025, 1.3), -5)
    m.add(whumpf(n, r, scurve(n, [(0, 0.2), (0.012, 1), (0.05, 0.35), (0.13, 0)]), 2100, 420, 0.04), -7)      # the air has nowhere to go
    m.add(cloth(n, r, scurve(n, [(0, 0.15), (0.05, 0.7), (0.13, 1), (0.26, 0.35), (0.42, 0)]), 22, (190, 1500)), -9)
    m.add(powder(n, r, 260, [(0, 1), (0.05, 0.6), (0.3, 0)]), -20)
    return done(m, 'court', 0.8, 0.04, 1.2)
