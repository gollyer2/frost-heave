"""The crowd: forty people in wool on a timber stand, with cowbells, mittens, boots and a birch horn. Nobody shouts."""
import dsp  # before numpy: it keeps every process to one thread
import numpy as np

from book import around, loop, lvl, ring_space, shot, tamed
from dsp import N, SR, Mix, circ, contact, curve, drift, eq, fade, hp, lp, norm, note, pan, place, resonate, scurve, shaped, squash, svf, white
from materials import Cowbell, birch, call, cloth, mitten_clap, space, stand_modes, wood_hit


# ---------------------------------------------------------------- one bell

@shot('bell', 'abcdef', level=-22.5, vary=(0, -0.7, 0.5, -1.0, 0.7, -0.4), tips=2.0)
def bell(v, r):
    """Six bells from six barns. Sheet iron, hand high, each with its own dents: one swing, and the clapper comes back."""
    size = [1.0, 0.80, 1.24, 0.68, 1.48, 0.90][v]
    b = Cowbell(r, size, [1.0, 0.9, 1.1, 0.85, 1.15, 0.95][v], [1.0, 1.1, 1.2, 0.95, 1.35, 1.05][v])
    n = N(1.25)
    # seconds, strength, which wall of the bell
    swing = [[(0, 1, 0), (0.142, 0.5, 1)], [(0, 0.9, 0), (0.104, 0.75, 1), (0.216, 0.42, 0)], [(0, 1, 0), (0.028, 0.2, 0)],
             [(0, 0.8, 0), (0.083, 0.95, 1), (0.171, 0.7, 0), (0.262, 0.36, 1)], [(0, 1, 0), (0.187, 0.42, 1)], [(0, 1, 0), (0.121, 0.72, 1), (0.150, 0.16, 1)]][v]
    x = [np.zeros(n), np.zeros(n)]
    for at, g, wall in swing:
        x[wall] += b.force(n, at, g, 1.0 + 0.25 * g)
    y = norm(b.ring(x[0], x[1]))
    return fade(space(eq(y, ('high', 5200, -3, 0.7)), 'stands', 0.13), 0, 0.12)


# ---------------------------------------------------------------- many people

def spread(r, i, count):
    """Where somebody sits: evenly over the stand, never two in one place. Far ones are quieter and duller."""
    p = -0.92 + 1.84 * ((i + r.uniform(0.15, 0.85)) / count)
    far = r.uniform(0, 1)
    return p, 1.0 / (1 + 1.5 * far), 9000 - 5200 * far


def phrases(r, sec, rate, talk, rest, ring):
    """When one person knocks: (seconds, strength, beat). They start, get going, tire, rest. ring: on a circle of `sec` seconds."""
    out = []
    t = r.uniform(0, sec) if ring else r.uniform(0, 0.25)
    end = t + sec
    while t < end - 0.05:
        k = max(2, int(r.uniform(*talk) * rate))
        for i in range(k):
            if t >= end - 0.6 / rate:
                break
            g = (0.72 + 0.28 * np.sin(np.pi * (i + 1) / (k + 1))) * r.uniform(0.75, 1.1)
            out.append((t % sec if ring else t - 0, g, i))
            t += (1 / rate) * max(0.6, 1 + 0.07 * r.standard_normal())
        t += r.uniform(*rest)
    return out


def bells(n, r, count, rate, talk, rest, ring=True, keen=None, size=(0.52, 1.18)):
    """count people with cowbells. rate: knocks a second. keen: a curve of excitement for a sound that is not a loop."""
    y = np.zeros((n, 2))
    m = n if ring else n + N(0.8)
    for i in range(count):
        b = Cowbell(r, np.exp(r.uniform(np.log(size[0]), np.log(size[1]))), r.uniform(0.75, 1.05), r.uniform(0.9, 1.3))
        x = [np.zeros(m), np.zeros(m)]
        for at, g, beat in phrases(r, n / SR, r.uniform(*rate), talk, rest, ring):
            j = N(at)
            if keen is not None:
                g *= keen[min(j, n - 1)]
                if g < 0.02 or r.random() > 1.6 * keen[min(j, n - 1)] + 0.1:
                    continue
            k = N(0.03)
            f = b.force(k, 0.0, g * (1.0 if beat % 2 == 0 else r.uniform(0.45, 0.85)), 0.8 + 0.4 * g)
            i0 = (j + np.arange(k)) % m if ring else np.minimum(j + np.arange(k), m - 1)
            np.add.at(x[beat % 2], i0, f)
        p, g, hz = spread(r, i, count)
        s = circ(lambda q: b.ring(q[:, 0], q[:, 1]), np.stack(x, 1)) if ring else b.ring(x[0], x[1])[:n]
        s = s / (np.sqrt(np.mean(b.ring(b.force(N(0.3), 0.0), None) ** 2)) + 1e-12)                    # all bells about equally loud
        s = lp(s, hz, 1) if not ring else circ(lambda q: lp(q, hz, 1), s)
        y += s * g * r.uniform(0.7, 1.0) * np.array([min(1, 1 - p), min(1, 1 + p)])
    return y


def claps(n, r, count, rate, talk, rest, ring=True, keen=None):
    """count people clapping in mittens."""
    y = np.zeros((n, 2))
    for i in range(count):
        own = [mitten_clap(r, r.uniform(0.75, 1.45), r.uniform(0.8, 1.2)) for _ in range(3)]
        p, g, hz = spread(r, i, count)
        own = [lp(o, min(hz, 6500), 1) * r.uniform(0.7, 1) for o in own]
        for at, a, beat in phrases(r, n / SR, r.uniform(*rate), talk, rest, ring):
            if keen is not None:
                a *= keen[min(N(at), n - 1)]
                if a < 0.02:
                    continue
            (around if ring else place)(y, own[r.integers(3)], at, g * a, p)
    return y


def boots(n, r, count, rate, talk, rest, ring=True, keen=None, planks=6):
    """count people stamping on a timber stand. Everybody shakes the same planks."""
    m = n if ring else n + N(0.8)
    x = np.zeros((planks, m))
    for i in range(count):
        q = r.integers(planks)
        for at, a, beat in phrases(r, n / SR, r.uniform(*rate), talk, rest, ring):
            if keen is not None:
                a *= keen[min(N(at), n - 1)]
                if a < 0.02:
                    continue
            k = N(0.03)
            f = contact(k, r.uniform(2.6, 5.0), r, 0.3, 0, a * (1.0 if beat % 2 == 0 else 0.7)) + contact(k, 0.7, r, 0.5, r.uniform(0.001, 0.006), 0.34 * a)
            j = N(at) + np.arange(k)
            np.add.at(x[q], j % m if ring else np.minimum(j, m - 1), f)
    x = hp(x.T, 55, 1).T                                                           # mass moves planks, it does not pump the air
    y = np.zeros((n, 2))
    for q in range(planks):
        f, a, t = stand_modes(r)
        p = -0.8 + 1.6 * q / max(planks - 1, 1)
        s = circ(lambda z: resonate(z, f, a, t), x[q]) if ring else resonate(x[q], f, a, t)[:n]
        y += pan(s, p)
    return y


def stand(y, ring=True):
    return ring_space(y, 'stands', 0.3) if ring else space(y, 'stands', 0.3)


@loop('bells_1_loop', 8.0, level=-30.5, drive=1.0)
def bells_1_loop(n, r):
    """A few: six people, in no hurry, never all silent at once."""
    return stand(tamed(bells(n, r, 6, (2.8, 4.4), (0.8, 1.9), (0.6, 1.6)), 0, 13))


@loop('bells_2_loop', 8.0, level=-26.5, drive=1.1)
def bells_2_loop(n, r):
    """Many: they have seen something."""
    return stand(tamed(bells(n, r, 11, (4.2, 6.2), (1.4, 3.4), (0.15, 0.9)), 0, 12))


@loop('bells_3_loop', 8.0, level=-22.0, drive=1.35)
def bells_3_loop(n, r):
    """A frenzy: every bell there is, as fast as arms can go."""
    y = bells(n, r, 24, (6.2, 9.2), (2.5, 6.0), (0.05, 0.25))
    return stand(tamed(y, 0, 10))


@loop('claps_1_loop', 8.0, level=-31.0, drive=1.0)
def claps_1_loop(n, r):
    """Some mittens, one or two boots."""
    y = lvl(claps(n, r, 9, (2.2, 3.2), (1.2, 3.0), (0.4, 1.4)), 0)
    return stand(tamed(y + lvl(boots(n, r, 3, (1.6, 2.4), (1.0, 2.0), (1.0, 2.5)), -11), 0, 13))


@loop('claps_2_loop', 8.0, level=-26.5, drive=1.15)
def claps_2_loop(n, r):
    """The whole stand claps, and the planks begin to answer."""
    y = lvl(claps(n, r, 20, (2.8, 4.2), (2.0, 5.0), (0.1, 0.8)), 0)
    return stand(tamed(y + lvl(boots(n, r, 9, (2.2, 3.4), (1.5, 3.5), (0.3, 1.2)), -7), 0, 12))


@loop('claps_3_loop', 8.0, level=-22.0, drive=1.4)
def claps_3_loop(n, r):
    """Everybody on their feet: thunder on timber."""
    y = lvl(claps(n, r, 30, (3.8, 5.6), (3.0, 7.0), (0.0, 0.2)), 0)
    y = y + lvl(boots(n, r, 24, (4.2, 6.4), (3.0, 7.0), (0.0, 0.2), planks=8), -2.5)
    return stand(tamed(y, 0, 11))


# ---------------------------------------------------------------- the horn

def blow(notes, sec, r, seat=0.0, rough=1.0, body=1.0, air=0.03, detune=0.0):
    n = N(sec)
    f, b = call(n, notes)
    return pan(birch(n, r, f, b, body, air, rough, detune), seat)


D4, A3, A4, D5 = note('D4'), note('A3'), note('A4'), note('D5')


@shot('horn', level=-14.0, win=0.4, fout=0.9, tips=1.5)
def horn(v, r):
    """A long horn of birch bark calls a match: from below, up a fourth, up a fifth, held till the hills give it back, and a
    last hoot upwards as the lips let go."""
    y = blow([(0.0, A3, 0.34, 1.0, 0.1), (0.34, D4, 0.95, 0.95, 0.12), (0.95, A4, 2.85, 0.84, 0.22), (2.85, D5, 2.98, 0.7, 0.0)], 3.2, r)
    y = np.concatenate([y, np.zeros((N(2.2), 2))])
    low = pan(lp(shaped(len(y), r, [(60, -20), (150, 0), (320, -4), (900, -30)]), 300, 1)) * lp(np.abs(y).max(1), 12, 1)[:, None]      # the wood hums along
    y = norm(y) + 0.07 * norm(low)
    return space(space(y, 'court', 0.5), 'valley', 0.19)


@shot('horn_end', level=-14.0, win=0.4, fout=0.9, tips=1.5)
def horn_end(v, r):
    """Short, short, long: everybody in the world knows that this is the end."""
    y = blow([(0.0, D4, 0.25, 0.9, 0.0), (0.40, D4, 0.65, 0.92, 0.0), (0.80, A4, 1.62, 0.95, 0.12), (1.62, D4, 2.55, 0.74, 0.0)], 2.8, r)
    y = np.concatenate([y, np.zeros((N(2.2), 2))])
    return space(space(norm(y), 'court', 0.5), 'valley', 0.19)


# ---------------------------------------------------------------- all at once

@shot('cheer', 'ab', level=-14.5, win=0.4, exact=True, fout=0.5, tips=3.0)
def cheer(v, r):
    """The whole stand goes off: bells and boots first, then mittens, and two or three people had brought a horn."""
    n = N(4.0)
    keen = scurve(n, [(0, 0.55), (0.09, 1), (1.6, 0.95), (2.6, 0.6), (3.4, 0.22), (4.0, 0.02)])
    m = Mix(4.0)
    # the instant itself: everybody jumps up
    k = N(0.7)
    first = np.zeros((k, 2))
    f, a, t = stand_modes(r)
    x = np.zeros(k)
    for at in np.abs(r.normal(0, 0.035, 26)):
        x += contact(k, r.uniform(3.5, 6), r, 0.3, at, r.uniform(0.4, 1))
    first += pan(resonate(x, f, a, t))
    m.add(first, 0, 0.0, win=0.1)
    m.add(boots(n, r, 22, (4.0, 6.2), (3.5, 5.0), (0.0, 0.2), False, keen, 7), 0, win=0.4)
    m.add(bells(n, r, 20, (6.0, 9.0), (3.5, 5.0), (0.0, 0.2), False, keen), 2.5, win=0.4)
    m.add(claps(n, r, 28, (3.8, 5.8), (3.0, 5.0), (0.0, 0.2), False, keen), -2, win=0.4)
    horns = np.zeros((n, 2))
    who = [[(0.16, D4, A4, 0.9, -0.6), (0.5, A3, D4, 1.15, 0.55), (1.35, A4, D5, 0.7, 0.1)],
           [(0.12, A3, D4, 1.0, 0.5), (0.42, D4, A4, 1.25, -0.5), (1.6, D4, D5, 0.6, -0.1)]][v]
    for i, (at, f1, f2, long, seat) in enumerate(who):
        s = blow([(0.0, f1, 0.16, 0.8, 0.0), (0.16, f2, long, 0.95, 0.1)], long + 0.3, r, seat, 1.8, 1.0, 0.05, r.uniform(-28, 28))
        place(horns, lp(s, 3200, 1), at, (1.0, 0.9, 0.7)[i])
    m.add(horns, -1.5, win=0.4)
    y = squash(norm(m.y), -13, 2.0, 0.01, 0.15)
    return space(space(y, 'stands', 0.28), 'valley', 0.06) * scurve(n, [(0, 1), (3.0, 1), (4.0, 0)])[:, None]


@shot('hush', level=-23.0, exact=True, fout=0.7, tips=2.0)
def hush(v, r):
    """Match ball. In a third of a second forty people stop: bells caught in the hand, boots still, a sleeve, and then only
    the cold is left."""
    n = N(2.6)
    stop = scurve(n, [(0, 0.9), (0.06, 0.95), (0.2, 0.45), (0.34, 0.08), (0.5, 0), (2.6, 0)])
    bed = 1.0 * norm(bells(n, r, 9, (5, 7.5), (3, 5), (0, 0.2), False, stop)) + 0.8 * norm(claps(n, r, 14, (3.5, 5), (3, 5), (0, 0.2), False, stop)) \
        + 0.7 * norm(boots(n, r, 8, (3, 5), (3, 5), (0, 0.2), False, stop))
    shut = curve(n, [(0, 7000), (0.12, 5200), (0.36, 700), (0.7, 300), (2.6, 300)], True)
    m = Mix(2.6)
    m.add(svf(bed, shut, 0.7) * scurve(n, [(0, 1), (0.3, 0.6), (0.62, 0), (2.6, 0)])[:, None], 0, win=0.1)
    # the air goes out of the stand: a soft low breath that sinks and is gone
    c = curve(n, [(0, 700), (0.35, 330), (0.9, 150), (2.6, 130)], True)
    sink = svf(svf(np.stack([white(n, r), white(n, r)], 1), c, 1.1, 'bp'), c, 0.8, 'bp')
    m.add(sink * scurve(n, [(0, 0.35), (0.16, 1), (0.42, 0.55), (0.95, 0), (2.6, 0)])[:, None], -5, win=0.1)
    for i, (at, p) in enumerate(((0.30, -0.6), (0.47, 0.5), (0.74, 0.15))):                                  # a sleeve, a plank, a boot put down softly
        q = N(0.3)
        m.add(cloth(q, r, scurve(q, [(0, 0), (0.09, 1), (0.2, 0.3), (0.3, 0)]), 30, (260, 1700)), -21 - 2 * i, at, p)
    m.add(wood_hit(r, 150, 0.5, 0.4, 0.8), -19, 0.58, -0.35)
    # what is left: the still air of the valley
    g = curve(n, [(0, 0), (0.45, 0), (1.0, 1), (1.7, 0.8), (2.55, 0)])
    still = np.zeros((n, 2))
    for f0, q, a in ((196, 3.5, 1.0), (310, 4.5, 0.7), (620, 5, 0.25)):
        f = f0 * 2 ** (0.16 * drift(n, r, 1.5))
        still += a * np.stack([svf(svf(white(n, r), f, q, 'bp'), f, q * 0.6, 'bp') / q ** -0.5 for _ in range(2)], 1)
    m.add(still * g[:, None], -18, win=0.4)
    return space(m.y, 'stands', 0.35)
