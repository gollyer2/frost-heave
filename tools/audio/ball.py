"""The ball: round your head, past your face, out of your mitts, over the snow, into the ice, into the bank."""
import dsp  # before numpy: it keeps every process to one thread
import numpy as np

from book import around, done, loop, lvl, shot, tamed
from dsp import (N, SR, T, TAU, Mix, circ, contact, curve, drift, fade, grains, hit_env, hp, lp, norm, pan, place, resonate, sat, scurve, shaped, st, svf,
                 white)
from hands import between
from materials import DEEP, chunks, clump, cloth, crunch, ice_run, lumps, passby, powder, q60, smack, space, squeak, thump, weight, whoosh, whumpf


# ---------------------------------------------------------------- round you

def steady(x, amount=0.8, ms=70):
    """Ride the level so that a loop neither pumps nor beats: the game moves it, the sound itself stands still."""
    n = len(x)
    p = (circ(dsp.kweight, st(x)) ** 2).sum(1)
    w = N(ms / 1000)
    c = np.concatenate([p[-w:], p, p[:w]])
    h = np.hanning(2 * w + 1)
    e = np.sqrt(np.maximum(np.convolve(c, h / h.sum(), 'same')[w:w + n], 1e-20))
    return st(x) * ((e / e.mean()) ** -amount)[:, None]


def air_ring(n, r, f0, q, g, wander=0.2, rate=1.5):
    """A hollow in the air that wanders a little: what makes moving air sound like air and not like a detuned radio."""
    f = f0 * 2 ** (wander * drift(n, r, rate, True) + 0.3 * wander * drift(n, r, 6.5, True))
    b = svf(svf(white(n, r), f, q, 'bp', True), f, q * 0.7, 'bp', True)
    return lvl(st(b * (1 + 0.2 * drift(n, r, 9, True))), g)


@loop('swing_loop', 2.0, level=-22.5, drive=1.05)
def swing_loop(n, r):
    """The air round a heavy ball. One point in space, the same in both ears: the game carries it round the head."""
    x = np.arange(n) / n
    # weight: the low part shudders, 26 times a second, never evenly. That is what tells it from a hiss
    shake = 1 + 0.30 * np.sin(TAU * 52 * x + 1.4 * drift(n, r, 3, True)) + 0.12 * np.sin(TAU * 83 * x + 1.0) + 0.18 * drift(n, r, 21, True)
    low = shaped(n, r, [(40, -22), (80, -9), (125, -0.5), (185, 0), (300, -3), (560, -13), (1400, -36)])
    y = lvl(st(low * shake), 0.5)
    body = shaped(n, r, [(120, -16), (260, -4), (520, 0), (1000, -2.5), (1900, -6.5), (3400, -11), (5200, -20), (9000, -42)])
    y = y + lvl(st(body * (1 + 0.35 * (shake - 1))), 0.5)
    # hollows that open and close as it moves
    for f0, q, g in ((270, 3.2, -3), (520, 3.6, -2.5), (980, 3.8, -3.5), (1750, 3.6, -5), (3000, 3.0, -8)):
        y = y + air_ring(n, r, f0, q, g, 0.24)
    rush = shaped(n, r, [(500, -26), (1200, -7), (2300, 0), (3600, -2), (5200, -10), (9000, -32)])
    y = y + lvl(st(rush * np.clip(1 + 0.5 * drift(n, r, 70, True) + 0.35 * drift(n, r, 180, True), 0.1, 2)), -8)      # torn, not smooth
    dust = grains(n, r, 3600, np.ones(n), (1500, 6200), (0.9, 2.4), 1.8, 10, 0.0, 0.3, -2.2, loop=True)
    y = y + lvl(dust, -13)
    y = st(y.mean(1))
    return steady(steady(y, 0.8, 110), 0.45, 70)


PASS = 0.150                 # seconds from the start of the file to the moment the ball is right in front, the same in all six


def pinned(y, at, amount=0.8):
    """Noise puts its loudest moment where it likes. Bring the loudness back to a clean arch with its top exactly `at`."""
    n = len(y)
    w = np.hanning(N(0.036))
    e = np.sqrt(np.maximum(np.convolve((dsp.kweight(st(y)) ** 2).sum(1), w / w.sum(), 'same'), 1e-16))
    t = T(n) - at
    on = np.abs(t) < 0.12
    best = None
    for wide in np.linspace(0.02, 0.09, 29):
        for power in (0.7, 1.0, 1.4, 2.0, 2.8):
            arch = (1 + (t / wide) ** 2) ** -power
            miss = np.log(e[on]) - np.log(arch[on])
            err = miss.std()
            if best is None or err < best[0]:
                best = err, arch * np.exp(miss.mean())
    g = np.clip(best[1] / e, 0.35, 2.8) ** (amount * np.clip(1.4 - np.abs(t) / 0.15, 0, 1))
    return st(y) * g[:, None]


def passed(v, r, size):
    """The ball comes past the front. One clear moment, sharp enough to throw by: letting go exactly here is the clean throw.
    a is round and full, b quicker and ragged, as if the ball had turned its rough side to the face."""
    s = lambda *three: between(size, *three)
    k = [0.93, 1.2][v]
    m = Mix(s(0.40, 0.48, 0.60))
    n = m.n
    reach, speed = s(0.40, 0.47, 0.56), s(9.8, 8.4, 7.2) * [0.97, 1.14][v]
    m.add(passby(n, r, PASS, reach, speed, s(1650, 1080, 700) * k, s(470, 300, 190) * k, 0.2, 1.9, 0.14), 0)
    near = np.exp(-((T(n) - PASS) / (s(0.026, 0.034, 0.046) * [1.06, 0.88][v])) ** 2)
    # the instant itself: a dry edge of torn air, narrow in time
    edge = whoosh(n, r, curve(n, [(0, 3200 * k), (PASS, s(3000, 2400, 1900) * k), (n / SR, s(1500, 1200, 900))], True), near ** 1.7, 0.9, 1.9, 0.15)
    if v:                                                                                                                # lumps on it chop the air
        edge = edge * (1 + 0.5 * np.cos(TAU * s(62, 47, 35) * (T(n) - PASS)))[:, None]
    m.add(edge, s(-4, -4.5, -5.5) + [-1.5, 2.5][v])
    low = shaped(n, r, [(30, -16), (55, -3), (90, 0), (150, -3), (300, -16), (900, -44)])
    m.add(low * near, s(-14, -8, -3.5) + [0.5, -3][v])                                                                                  # the push of air in the face
    lead = s(0.012, 0.018, 0.025)
    m.add(thump(0.4, s(150, 98, 76), s(108, 68, 50), 0.05, s(0.024, 0.036, 0.055), lead, 1.3), s(-18, -11, -6) + [0, -2.5][v], PASS - lead)
    m.add(grains(n, r, int(s(130, 220, 360)), near ** 0.6 + 0.015, (1400, 6000), (0.9, 2.6), 1.7, 10, 0.25, 0.3, -2.0),
          s(-13, -13, -12) + [-3, 3][v])                                                                                 # loose snow it drags along
    y = m.y * np.clip(0.5 + 0.5 * T(n) / 0.04, 0, 1)[:, None]
    return pinned(space(sat(norm(y, 0.9), 1.15), 'court', 0.3), PASS)


@shot('whoosh_s', 'ab', level=-17.8, exact=True, fout=0.09)
def whoosh_s(v, r):
    return passed(v, r, 0)


@shot('whoosh_m', 'ab', level=-16.5, exact=True, fout=0.11)
def whoosh_m(v, r):
    return passed(v, r, 1)


@shot('whoosh_l', 'ab', level=-15.2, exact=True, fout=0.14)
def whoosh_l(v, r):
    return passed(v, r, 2)


# ---------------------------------------------------------------- away

def thrown(v, r, size):
    """It leaves the mitts: wool brushes off packed snow, sleeves crack, the air closes behind it and it is gone."""
    s = lambda *three: between(size, *three)
    k = [0.96, 1.16][v]
    m = Mix(s(0.5, 0.66, 0.95))
    n = m.n
    pk = s(0.020, 0.030, 0.044) * [1, 0.72][v]
    c = curve(n, [(0, s(700, 460, 300) * k), (pk, s(1750, 1200, 820) * k), (pk + s(0.07, 0.1, 0.14), s(950, 640, 430) * k),
                  (s(0.3, 0.4, 0.55), s(480, 330, 220) * k), (n / SR, s(300, 210, 150))], True)
    e = hit_env(n, pk, s(0.045, 0.066, 0.1), s(0.11, 0.16, 0.24), 0.28)
    spin = 1 + 0.24 * np.sin(TAU * s(27, 19, 13) * k * T(n) + r.uniform(0, TAU)) * np.clip(T(n) / 0.07, 0, 1)      # it turns as it goes
    m.add(whoosh(n, r, c, e * spin, 1.05, 2.1, 0.35), 0)
    # letting go: a short dry brush, sharp at the front
    j = N(0.12)
    m.add(smack(j, r, s(980, 760, 600) * k, 1.5, s(0.6, 0.8, 1.0), 0.8), s(-7, -7.5, -8), win=0.02)
    m.add(whumpf(j, r, hit_env(j, 0.0009, s(0.009, 0.012, 0.016)), 4200, 800, 0.012), s(-7, -7, -7), win=0.02)
    m.add(cloth(n, r, scurve(n, [(0, 0.5), (0.03, 1), (s(0.12, 0.16, 0.24), 0.35), (s(0.28, 0.36, 0.5), 0)]), s(38, 31, 25), (210, 1700)), s(-7, -6, -5.5))
    # the push of the whole body: it goes up, not down
    m.add(thump(n / SR, s(108, 72, 50) * k, s(170, 118, 84) * k, s(0.03, 0.045, 0.07), s(0.026, 0.05, 0.085), s(0.005, 0.008, 0.012), 1.5), s(-9, -4.5, -2))
    low = shaped(n, r, [(25, -12), (50, 0), (110, -1), (230, -12), (700, -36)], 2)
    m.add(low * hit_env(n, pk * 1.2, s(0.03, 0.055, 0.1), s(0.08, 0.12, 0.2), 0.2)[:, None], s(-14, -8, -4))
    m.add(crunch(n, r, int(s(90, 170, 300)), [(0, 1), (0.012, 0.8), (0.05, 0.2), (0.14, 0.02), (0.25, 0)], (780, 4900)), s(-7, -7, -7))
    m.add(powder(n, r, int(s(1300, 2200, 3800)), [(0, 0.7), (0.015, 1), (0.07, 0.6), (s(0.2, 0.26, 0.36), 0.24), (n / SR - 0.05, 0)]), s(-10, -10.5, -11))
    if size:
        m.add(lumps(n, r, int(s(0, 3, 7)), [(0, 0), (0.2, 0), (0.3, 1), (n / SR - 0.15, 0)], (0.15, s(0, 0.4, 0.7))), s(0, -21, -18))
    return done(m, 'court', 0.55, 0.05, 1.3)


@shot('throw_s', 'ab', level=-18.0)
def throw_s(v, r):
    return thrown(v, r, 0)


@shot('throw_m', 'ab', level=-16.6)
def throw_m(v, r):
    return thrown(v, r, 1)


@shot('throw_l', 'ab', level=-15.1)
def throw_l(v, r):
    return thrown(v, r, 2)


@loop('fly_loop', 2.0, level=-22.0, drive=1.05)
def fly_loop(n, r):
    """A lumpy ball rushing at you through cold air: higher and thinner than the swing, and it flutters as it spins."""
    x = np.arange(n) / n
    flut = 1 + 0.2 * np.sin(TAU * 26 * x) + 0.09 * np.sin(TAU * 52 * x + 0.8) + 0.07 * drift(n, r, 11, True)         # 13 turns a second
    body = shaped(n, r, [(70, -22), (170, -9), (380, -2), (900, 0), (2000, -3), (3800, -7), (6500, -14), (10000, -27), (15000, -50)])
    y = lvl(st(body * flut), 0)
    for f0, q, g in ((430, 2.4, -6), (820, 3.0, -5.5), (1500, 3.6, -6), (2650, 3.6, -8.5), (4300, 3.0, -12)):
        y = y + air_ring(n, r, f0, q, g, 0.16, 2.0) * (1 + 1.2 * (flut - 1))[:, None]
    # cold air whistling in the dents: only a breath of a tone, never a note
    f = 1180 * 2 ** (0.07 * np.sin(TAU * 26 * x + 0.5) + 0.1 * drift(n, r, 2.5, True))
    w = svf(svf(white(n, r), f, 11, 'bp', True), f, 7, 'bp', True) + 0.5 * svf(white(n, r), f * 1.94, 13, 'bp', True)
    y = y + lvl(st(w * flut ** 2), -12)
    dust = grains(n, r, 6200, flut ** 2, (2100, 7400), (0.9, 2.4), 1.8, 9, 0.35, 0.2, -2.3, loop=True)
    y = y + lvl(dust, -11)
    m = y.mean(1, keepdims=True)
    return steady(m + (y - m) * 0.5, 0.7, 160)


@loop('skim_loop', 2.0, level=-21.0, drive=1.1)
def skim_loop(n, r):
    """A finger's breadth over the snow, touching it: a hiss full of crystals, and now and then a skip."""
    e = 1 + 0.2 * drift(n, r, 8, True) + 0.18 * drift(n, r, 37, True)
    snow = shaped(n, r, [(250, -34), (700, -14), (1500, -5), (3000, 0), (5200, -1), (8000, -7), (11500, -17), (16000, -38)], 2)
    y = lvl(snow * (e * np.clip(1 + 0.45 * drift(n, r, 140, True), 0.1, 2))[:, None], 0)
    y = y + lvl(grains(n, r, 7000, e ** 2, (1300, 7200), (0.9, 3.2), 1.45, 18, 0.6, 0.6, -1.9, loop=True), -0.5)
    y = y + lvl(grains(n, r, 1300, e ** 2, (420, 2300), (0.8, 2.2), 1.4, 16, 0.4, 0.7, -1.2, loop=True), -5)
    low = shaped(n, r, [(50, -14), (120, 0), (260, -2), (520, -10), (1500, -32)])
    y = y + lvl(st(low * e ** 1.5), -8)
    f = 1650 * 2 ** (0.14 * drift(n, r, 2.5, True))
    y = y + lvl(st(svf(svf(white(n, r), f, 4, 'bp', True), f, 3, 'bp', True) * e), -9)                                    # the glide in it
    z = np.zeros((n, 2))
    for at in (0.21, 0.58, 0.83, 1.27, 1.52, 1.88):
        k = N(0.09)
        around(z, whumpf(k, r, hit_env(k, 0.004, 0.014), 3400, 420, 0.02), at + r.uniform(-0.05, 0.05), r.uniform(0.4, 1), r.uniform(-0.2, 0.2))
    return y + tamed(z, -14)


# ---------------------------------------------------------------- against things

@shot('bounce', 'abc', level=-16.5)
def bounce(v, r):
    """It hits trodden snow and kicks up: a thud with a crust on it, and a fan of spray in the direction it goes on."""
    k = [1.0, 1.2, 0.86][v]
    up = [0.055, 0.036, 0.085][v]                                                                 # how soon the spray stands
    m = Mix(0.8)
    n = m.n
    crust = resonate(contact(n, 1.1, r, 0.35), np.array([265, 410, 640, 980, 1500]) * k * r.uniform(0.95, 1.05, 5), [0.8, 1, 0.8, 0.6, 0.4],
                     q60(np.array([265, 410, 640, 980, 1500]), [2.6, 2.8, 2.4, 2, 1.8]))
    m.add(crust, [-2, 0, -4][v], win=0.02)
    m.add(weight(0.7, r, 172 * k, 64 * k, 0.015, 0.04, 1.9, 0.07, 3, 0.007), [1, -1.5, 2.5][v])
    m.add(whumpf(n, r, hit_env(n, 0.0007, 0.02, 0.05, 0.2), 3600, 260, 0.02), -2.5)
    m.add(crunch(n, r, 460, [(0, 1), (0.01, 0.9), (0.035, 0.5), (up, 0.55), (up + 0.055, 0.12), (0.25, 0.01), (0.35, 0)],
                 (640 * k, 5000 * k), alpha=1.9, span=9, cluster=0.4), [-1.5, -0.5, -2.5][v])                      # no crack may outdo the blow
    m.add(chunks(n, r, 46, [(0, 1), (0.03, 0.5), (0.1, 0.06), (0.2, 0)]), -5)
    # up again: the snow it takes along
    c = curve(n, [(0, 700 * k), (up, 2100 * k), (0.3, 1000 * k), (0.8, 600)], True)
    m.add(whoosh(n, r, c, scurve(n, [(0, 0.1), (up, 1), (up + 0.075, 0.45), (0.34, 0)]), 1.0, 2.0), [-7, -5.5, -8][v])
    m.add(powder(n, r, 3000, [(0, 0.3), (up * 0.8, 1), (up + 0.085, 0.55), (0.4, 0.13), (0.75, 0)]), [-9, -7.5, -10][v])
    m.add(lumps(n, r, 11, [(0, 0), (0.17, 0), (0.3, 1), (0.5, 0.4), (0.62, 0)], (0.1, 0.45)), -20)
    return done(m, 'court', 0.8, 0.06, 1.5, 2.5, 0.02)


@shot('ice', 'abcd', level=-15.5)
def ice(v, r):
    """A heavy snowball against a wall of thick clear ice: a hard dull knock, and then the wall sings: the high tones run
    ahead through the ice, come back from its ends, and each time the cry is longer and lower."""
    k = [1.0, 0.84, 1.2, 0.93][v]
    m = Mix(1.9)
    n = m.n
    # the knock: snow on ice, close
    body = np.array([188, 305, 452, 690, 1040, 1610]) * k * r.uniform(0.95, 1.05, 6)
    m.add(resonate(contact(n, 0.8, r, 0.4), body, [0.8, 1, 0.9, 0.75, 0.55, 0.4], [0.11, 0.1, 0.08, 0.055, 0.04, 0.03]), 0, win=0.02)
    m.add(weight(0.6, r, 176 * k, 78 * k, 0.015, 0.032, 1.7, 0.06, 3, 0.005), [-2.5, -1, -5, -2.5][v])
    m.add(whumpf(n, r, hit_env(n, 0.0006, 0.012, 0.034, 0.2), 4200, 420, 0.014), -4.5)
    m.add(crunch(n, r, 240, [(0, 1), (0.008, 0.8), (0.03, 0.3), (0.09, 0.05), (0.18, 0)], (900, 5400)), [-6, -7, -4, -7][v])
    # the song: every way through the ice and back is a cry of its own
    ways = [[(5, 0.8), (62, 0.95), (134, 0.7), (262, 0.5)], [(5, 0.8), (88, 1.0), (205, 0.72)], [(5, 0.8), (46, 0.9), (97, 0.7), (158, 0.55), (300, 0.36)],
            [(5, 0.8), (74, 0.95), (182, 0.75), (330, 0.45)]][v]
    slow = [7.2, 6.3, 8.4, 6.8][v]
    x = contact(n, 0.26, r, 0.4) + contact(n, 0.8, r, 0.3, 0, 0.8)
    sing = np.stack([ice_run(x, [(d * (1 + (0.022 if (i + c) % 2 else -0.022)), g * (1.15 if (i + c) % 2 else 0.85)) for i, (d, g) in enumerate(ways)], slow, 1500.0, 0.0021)
                     for c in range(2)], 1)
    m.add(lp(hp(sing, 270, 2), 5200, 1), -3, win=0.1)
    # and the block that was hit keeps a hollow note of its own, uneven, like nothing cast or tuned
    f0 = [415, 352, 468, 388][v]
    f = f0 * np.array([1, 1.29, 1.71, 2.22, 2.43, 3.05, 3.7, 4.4, 5.3]) * r.uniform(0.98, 1.02, 9)
    a = np.array([1, 0.7, 0.8, 0.6, 0.6, 0.45, 0.35, 0.25, 0.18]) * r.uniform(0.6, 1.1, 9)
    tone = np.stack([resonate(contact(n, 0.45, r, 0.3), f, a * r.uniform(0.7, 1.3, 9), 0.85 * (f / f0) ** -0.9 * r.uniform(0.8, 1.2, 9)) for _ in range(2)], 1)
    m.add(tone, -6)
    m.add(grains(n, r, 60, [(0, 1), (0.03, 0.6), (0.12, 0.3), (0.4, 0.06), (0.7, 0)], (1700, 5600), (4, 12), 1.35, 14, 0.8, 0.6, -2.2), -14)            # splinters
    m.add(powder(n, r, 1400, [(0, 0.4), (0.03, 1), (0.2, 0.3), (0.6, 0)]), -17)
    m.add(lumps(n, r, 7, [(0, 0), (0.25, 0), (0.42, 1), (0.7, 0.3), (0.9, 0)], (0.1, 0.4)), -23)
    y = done(m, 'court', 0.8, 0.0, 1.3, 1.5, 0.015)
    return fade(space(y, 'frost', 0.09), 0, 0.5)


# ---------------------------------------------------------------- falling to pieces

@shot('crumble', level=-17.5)
def crumble(v, r):
    """Held on to for too long: it cracks in the mitts, comes apart in lumps and runs through them."""
    m = Mix(1.35)
    n = m.n
    y = np.zeros((n, 2))
    for at, g, f in ((0.0, 0.7, 1.0), (0.085, 0.55, 1.2), (0.15, 1.0, 0.85), (0.235, 0.6, 1.1)):                              # dull cracks: the crust goes
        j = N(0.16)
        x = resonate(contact(j, 0.7, r, 0.5) + contact(j, 0.5, r, 0.6, 0.004, 0.4), np.array([300, 470, 760, 1250, 2100]) * f, [0.8, 1, 0.9, 0.6, 0.4],
                     q60(np.array([300, 470, 760, 1250, 2100]) * f, [2.4, 2.4, 2.2, 2, 1.8]))
        place(y, norm(pan(x) + 0.7 * np.abs(x).max() * crunch(j, r, 90, [(0, 1), (0.015, 0.6), (0.06, 0.08), (0.12, 0)], (700, 5000))), at, g, r.uniform(-0.3, 0.3))
    m.add(y, 0)
    flow = [(0, 0.12), (0.13, 0.4), (0.17, 1), (0.34, 0.8), (0.55, 0.35), (0.85, 0.08), (1.2, 0)]
    m.add(crunch(n, r, 900, flow, (520, 4400)), 0)
    m.add(chunks(n, r, 90, flow), -3)
    m.add(squeak(N(0.2), r, curve(N(0.2), [(0, 210), (0.13, 420), (0.2, 430)], True), scurve(N(0.2), [(0, 0.4), (0.1, 1), (0.16, 0.2), (0.2, 0)])), -8)
    m.add(lumps(n, r, 22, [(0, 0), (0.2, 0), (0.3, 1), (0.6, 0.7), (1.0, 0.1), (1.15, 0)], (0.4, 1.5), 0.6, 0.35), -2)
    m.add(weight(0.7, r, 128, 62, 0.03, 0.06, 1.5, 0.1), -4, 0.36)                                                                # the big half lands
    m.add(whumpf(N(0.6), r, hit_env(N(0.6), 0.01, 0.07, 0.15, 0.3), 1500, 200, 0.07), -4, 0.35)
    m.add(powder(n, r, 4600, [(0, 0.1), (0.2, 0.7), (0.45, 1), (0.8, 0.45), (1.3, 0)]), -9)
    return done(m, 'close', 0.15, 0.08, 1.3)


def bursting(v, r, size):
    """The whole ball flies to pieces at once: soft, wide, and the bigger it was the longer it snows afterwards."""
    s = lambda *three: between(size, *three)
    k = [1.04, 0.87][v]
    m = Mix(s(0.95, 1.7, 3.0))
    n = m.n
    end = n / SR
    again = s(0.05, 0.085, 0.14) * [0.85, 1.35][v]                                                                                    # when the pieces hit each other
    m.add(weight(end, r, s(168, 128, 106) * k, s(70, 51, 42) * k, s(0.022, 0.036, 0.062), s(0.04, 0.09, 0.18), s(1.7, 2.0, 2.3), s(0.09, 0.2, 0.45),
                 int(s(3, 4, 5)), s(0.007, 0.012, 0.018)), s(-1.5, 0, 1))
    m.add(whumpf(n, r, hit_env(n, 0.0005, s(0.006, 0.008, 0.011)), 7000, 1300, 0.008), s(-4, -4.5, -5), win=0.02)                       # it splits: dry and bright
    m.add(whumpf(n, r, hit_env(n, s(0.0016, 0.0025, 0.004), s(0.036, 0.075, 0.13), s(0.08, 0.18, 0.38), 0.25),
                 s(3600, 3200, 2900) * k, s(260, 190, 130), s(0.035, 0.07, 0.12)), s(0, 0.5, 1))
    if v:
        m.add(whumpf(n, r, hit_env(n, 0.004, s(0.02, 0.04, 0.07), s(0.05, 0.1, 0.2), 0.25), s(2600, 2200, 1900), s(240, 170, 120), s(0.03, 0.05, 0.09)),
              s(-5, -3, -2), again)
    m.add(crunch(n, r, int(s(420, 850, 1600)), [(0, 0.9), (0.005, 1), (again * 0.6, 0.6), (again, 0.75), (again * 2, 0.35), (again * 5, 0.06), (again * 9, 0)],
                 (s(700, 560, 440), 4800)), -1)
    m.add(chunks(n, r, int(s(55, 110, 220)), [(0, 1), (again, 0.8), (again * 2.4, 0.25), (again * 6, 0.02), (again * 9, 0)],
                 (s(190, 140, 90), s(800, 680, 560))), s(-5, -3.5, -2.5))
    if size:
        m.add(thump(1.2, s(0, 94, 80) * k, s(0, 53, 45) * k, 0.045, s(0, 0.07, 0.14), 0.008, 1.7), s(0, -8, -5), again)
        low = shaped(n, r, [(20, -10), (40, 0), (85, -2), (180, -13), (500, -32), (2000, -60)], 2)
        m.add(low * (hit_env(n, 0.02, s(0, 0.13, 0.32)) * np.clip(1 + 0.45 * drift(n, r, 9), 0.1, 2))[:, None], s(0, -13, -9))
    # out of the middle, past both ears, and down
    c = curve(n, [(0, s(1600, 1200, 900) * k), (s(0.03, 0.05, 0.08), s(2600, 2100, 1700) * k), (s(0.2, 0.35, 0.6), s(900, 700, 520) * k), (end, 400)], True)
    m.add(whoosh(n, r, c, hit_env(n, s(0.02, 0.03, 0.045), s(0.05, 0.09, 0.15), s(0.12, 0.2, 0.34), 0.25), 0.9, 2.0, 0.85), s(-5, -4.5, -4))
    m.add(powder(n, r, int(s(3000, 6500, 14000)), [(0, 0.3), (s(0.03, 0.05, 0.08), 1), (s(0.15, 0.3, 0.55), 0.7), (s(0.36, 0.75, 1.4), 0.26), (end - 0.05, 0)],
                 (2000, 8200)), s(-7, -7.5, -8) + [1.0, -2.0][v])
    m.add(lumps(n, r, int(s(8, 20, 48)), [(0, 0), (s(0.13, 0.2, 0.3), 0), (s(0.22, 0.38, 0.6), 1), (s(0.45, 0.8, 1.4), 0.5), (end - 0.15, 0)],
                (s(0.2, 0.3, 0.4), s(0.7, 1.1, 1.7)), 0.9), s(-13, -12.5, -12) + [-1.5, 1.5][v])
    y = done(m, 'court', 1.0, s(0.05, 0.1, 0.3), s(1.45, 1.6, 1.75), s(3, 3.5, 4.5), s(0.018, 0.03, 0.05))
    return space(y, 'valley', s(0.0, 0.05, 0.13), 0.35) if size else y


@shot('burst_s', 'ab', level=-15.0)
def burst_s(v, r):
    return bursting(v, r, 0)


@shot('burst_m', 'ab', level=-13.0)
def burst_m(v, r):
    return bursting(v, r, 1)


@shot('burst_l', 'ab', level=-11.0, fout=0.2)
def burst_l(v, r):
    return bursting(v, r, 2)


def dull(x, soft):
    """What falls into deep snow has no edge: the front is rounded and the top stays in the powder."""
    x = lp(x, 4200 - 2900 * soft, 2)
    k = N(0.002 + 0.012 * soft)
    x[:k] *= (0.5 - 0.5 * np.cos(np.pi * np.arange(k) / k))[:, None]
    return x


@shot('bank', 'ab', level=-12.5, fout=0.05)
def bank(v, r):
    """Somebody disappears into three metres of soft snow. A huge soft 'fwoomp' that shuts behind them, a pause to wonder,
    and then the bank has a few last remarks."""
    m = Mix([2.7, 2.9][v])
    n = m.n
    k = [1.0, 0.9][v]
    end = n / SR
    # in they go: the snow gives and gives. It starts open and is muffled as they sink
    m.add(weight(1.6, r, 122 * k, 45 * k, 0.085, 0.13, 2.0, 0.28, 5, 0.024), 0.5)
    m.add(whumpf(n, r, hit_env(n, 0.012, 0.1, 0.2, 0.3), 3000 * k, 210, 0.085), 2)
    m.add(thump(0.9, 86 * k, 44 * k, 0.09, 0.12, 0.02, 1.7), -4, 0.075)
    m.add(whumpf(N(0.12), r, hit_env(N(0.12), 0.003, 0.018), 2400, 500, 0.02), -6, 0, win=0.03)
    m.add(crunch(n, r, 1100, [(0, 0.5), (0.02, 1), (0.1, 0.8), (0.2, 0.3), (0.34, 0.05), (0.5, 0)], (380, 3300), (0.8, 1.9)), -3)
    m.add(chunks(n, r, 170, [(0, 0.7), (0.04, 1), (0.16, 0.6), (0.32, 0.08), (0.5, 0)], (110, 680)), -1.5)
    m.add(squeak(N(0.4), r, curve(N(0.4), [(0, 210 * k), (0.32, 74 * k), (0.4, 70)], True), scurve(N(0.4), [(0, 0.2), (0.09, 1), (0.25, 0.5), (0.4, 0)]), DEEP), -8, 0.02)
    m.add(cloth(n, r, scurve(n, [(0, 0.6), (0.05, 1), (0.22, 0.2), (0.4, 0)]), 22, (150, 1200)), -8)
    # the jacket lets its air out: 'pffff'
    j = N(0.5)
    p = scurve(j, [(0, 0), (0.05, 1), (0.2, 0.55), (0.42, 0.06), (0.5, 0)])
    puff = svf(shaped(j, r, [(200, -20), (600, -3), (1300, 0), (2600, -6), (6000, -20), (12000, -44)], 2), curve(j, [(0, 2500), (0.5, 420)], True), 1.1)
    m.add(puff * (p * (1 + 0.45 * np.sin(TAU * np.cumsum(curve(j, [(0, 31), (0.45, 17), (0.5, 17)])) / SR)))[:, None], -10, [0.27, 0.3][v])
    m.add(powder(n, r, 5200, [(0, 0.2), (0.08, 0.9), (0.25, 1), (0.6, 0.35), (1.1, 0.06), (1.6, 0)], (1900, 7200)), -12)
    # the remarks
    z = np.zeros((n, 2))
    if v == 0:
        #                pat ...... pat-pat ............. and one more, fat, in the middle of the head
        for at, size, g, p, soft in ((0.74, 1.3, 0.6, -0.4, 0.4), (1.03, 0.6, 0.42, 0.35, 0.1), (1.14, 0.45, 0.33, 0.45, 0.0),
                                     (1.27, 0.3, 0.2, 0.2, 0.0), (1.94, 3.6, 1.0, 0.0, 0.8)):
            place(z, dull(clump(r, size, soft), soft), at, g, p)
        q = N(0.5)
        place(z, whumpf(q, r, hit_env(q, 0.012, 0.05, 0.12, 0.3), 1700, 190, 0.05), 1.935, 1.1)
        place(z, powder(N(0.6), r, 900, [(0, 0.2), (0.05, 1), (0.25, 0.3), (0.58, 0)]), 1.96, 0.16)
        for at, a, b, g in ((1.46, 150, 330, 0.3), (1.63, 175, 400, 0.24)):                                                  # a boot, wriggling: 'eek, eek'
            q = N(0.13)
            place(z, squeak(q, r, curve(q, [(0, a), (0.13, b)], True), np.sin(np.pi * np.arange(q) / q) ** 1.3), at, g, 0.12)
    else:
        # the overhang thinks about it, and comes down as well
        q = N(1.0)
        fall = scurve(q, [(0, 0), (0.12, 0.3), (0.24, 1), (0.36, 0.55), (0.6, 0.1), (0.95, 0)])
        place(z, whumpf(q, r, fall, 1900, 170, 0.35), 0.86, 0.95)
        place(z, crunch(q, r, 480, fall ** 1.3, (360, 3000)), 0.86, 0.4)
        place(z, pan(thump(0.7, 98, 50, 0.05, 0.09, 0.02, 1.6)), 1.07, 0.75)
        place(z, powder(q, r, 2200, fall), 0.9, 0.2)
        for at, size, g, p, soft in ((1.5, 0.7, 0.36, -0.45, 0.2), (1.68, 0.5, 0.3, 0.4, 0.1), (1.8, 0.35, 0.22, 0.2, 0.0), (2.34, 0.55, 0.34, -0.05, 0.0)):
            place(z, dull(clump(r, size, soft), soft), at, g, p)
    m.add(z, -5.5, win=0.1)
    y = done(m, 'court', 0.6, 0.12, 1.55, 2, 0.05)
    return space(y, 'valley', 0.05, 0.1)
