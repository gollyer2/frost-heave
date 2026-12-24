"""Menu and results. The same things as on the court: a mitten on timber, iron hooks, lake ice, the horn, the bells."""
import dsp  # before numpy: it keeps every process to one thread
import numpy as np

from book import done, shot
from crowd import A3, A4, D4, D5, bells, blow, boots, claps
from dsp import N, SR, T, TAU, Mix, bp, contact, curve, fade, grains, hit_env, hp, norm, note, pan, place, resonate, scurve, squash, white
from materials import COLD, Cowbell, birch, crunch, ice_block, lumps, mitten_clap, powder, space, squeak, thump, weight, whumpf, wood_hit


def tap(r, f, n, soft=1.0, ring=1.0):
    """A knuckle in a mitten on a small piece of pine."""
    f = f * np.array([1, 2.68, 4.2, 5.9])
    return norm(resonate(contact(n, 0.9 * soft, r, 0.2), f, [1, 0.4, 0.2, 0.1], np.array([0.055, 0.024, 0.015, 0.01]) * ring))


@shot('ui_move', level=-26.0)
def ui_move(v, r):
    m = Mix(0.13)
    m.add(tap(r, 880, m.n, 0.8, 0.8), 0, win=0.02)
    m.add(mitten_clap(r, 0.5, 1.2)[:m.n], -6, win=0.02)
    m.add(crunch(m.n, r, 26, [(0, 1), (0.012, 0.5), (0.05, 0.05), (0.09, 0)], (1700, 5600)), -10, win=0.02)
    return done(hp(m.y, 90, 2), 'close', 0.1, 0.02, 1.0)


@shot('ui_ok', level=-21.0)
def ui_ok(v, r):
    """A mitten pats the wood, and the wood says yes: up a fifth."""
    m = Mix(0.42)
    m.add(mitten_clap(r, 1.0, 1.1), -1, win=0.02)
    m.add(tap(r, note('D5'), m.n, 0.8, 1.6), 0, win=0.02)
    m.add(tap(r, note('A5'), N(0.34), 0.7, 1.9), 1, 0.072, 0.12, win=0.02)
    m.add(crunch(m.n, r, 60, [(0, 1), (0.02, 0.5), (0.08, 0.3), (0.16, 0)], (1200, 5200)), -9)
    m.add(thump(0.2, 170, 105, 0.012, 0.022, 0.002, 1.2), -7)
    return done(m, 'close', 0.12, 0.03, 1.1)


@shot('ui_back', level=-23.0)
def ui_back(v, r):
    """The same, down again and softer."""
    m = Mix(0.36)
    m.add(mitten_clap(r, 1.2, 0.8), -2, win=0.02)
    m.add(tap(r, note('A4'), m.n, 1.0, 1.3), 0, win=0.02)
    m.add(tap(r, note('D4'), N(0.28), 1.2, 1.4), 0, 0.066, -0.12, win=0.02)
    m.add(thump(0.2, 140, 88, 0.012, 0.024, 0.003, 1.2), -7, 0.066)
    return done(m, 'close', 0.12, 0.03, 1.1)


@shot('plate', level=-19.0, tips=3.0)
def plate(v, r):
    """A wooden number goes on its iron hook: the ring finds the hook, slides home, the board knocks on the wall, knocks again,
    and hangs."""
    m = Mix(0.8)
    n = m.n
    iron = np.array([1980, 2870, 3910, 5230, 6480]) * r.uniform(0.98, 1.02, 5)
    x = contact(n, 0.16, r, 0.5) + contact(n, 0.14, r, 0.5, 0.012, 0.5) + contact(n, 0.14, r, 0.5, 0.029, 0.35)
    m.add(resonate(x, iron, [0.8, 1, 0.8, 0.5, 0.3], [0.09, 0.075, 0.055, 0.035, 0.025]), -9, win=0.02)
    slip = bp(white(n, r), 1700, 5200, 1) * scurve(n, [(0, 0), (0.02, 0.5), (0.052, 1), (0.066, 0.1), (0.09, 0)])
    m.add(slip, -18, win=0.02)
    y = np.zeros((n, 2))
    for at, g, hard in ((0.068, 1.0, 1.35), (0.205, 0.5, 1.1), (0.302, 0.24, 1.0), (0.368, 0.1, 0.9)):                       # it swings and settles
        place(y, wood_hit(r, 236 * r.uniform(0.985, 1.015), hard, 0.45, 1.0), at, g, r.uniform(-0.08, 0.08))
        place(y, pan(resonate(contact(N(0.12), 0.18, r, 0.5), iron[:3] * r.uniform(0.99, 1.01), [1, 0.8, 0.5], [0.05, 0.04, 0.03])), at + 0.004, 0.0009 * g)
    m.add(y, 0)
    m.add(thump(0.3, 150, 96, 0.012, 0.03, 0.002, 1.3), -8, 0.068)
    m.add(powder(n, r, 420, [(0, 0), (0.07, 0.4), (0.12, 1), (0.4, 0.2), (0.7, 0)]), -23)                                    # frost jumps off it
    return done(hp(m.y, 60, 2), 'court', 0.5, 0.05, 1.15)


@shot('unlock', level=-15.5, win=0.4, fout=0.6, tips=2.0)
def unlock(v, r):
    """Something new is yours: ice grows, creaks, and four blocks of it are struck one after the other, each higher."""
    m = Mix(3.4)
    n = m.n
    up = [(0, 0.35), (0.12, 0.6), (0.4, 1), (0.47, 0.3), (0.62, 0.06), (0.9, 0)]
    m.add(grains(n, r, 520, up, (1300, 5200), (3, 12), 1.3, 22, 0.8, 1.1, -2.3, fcurve=curve(n, [(0, 0.7), (0.45, 1.6), (3.4, 1.6)], True)), -8)
    m.add(squeak(N(0.5), r, curve(N(0.5), [(0, 90), (0.42, 330), (0.5, 340)], True), scurve(N(0.5), [(0, 0.3), (0.36, 1), (0.46, 0.1), (0.5, 0)]), COLD), -11)
    m.add(whumpf(N(0.5), r, scurve(N(0.5), [(0, 0.1), (0.4, 1), (0.45, 0.2), (0.5, 0)]), 2600, 900, 0.3), -14)
    ring = np.zeros((n, 2))
    for i, (q, at, g) in enumerate((('D5', 0.0, 0.85), ('E5', 0.11, 0.8), ('A5', 0.22, 0.85), ('D6', 0.44, 1.0))):
        place(ring, ice_block(n - N(at), r, note(q), 1.7 - 0.1 * i, 0.9, 0.5, 0.18, 0.3), at, g, (-0.35, 0.3, -0.12, 0.05)[i])
    m.add(space(ring, 'frost', 0.1), 0, win=0.2)
    m.add(weight(0.9, r, 140, 60, 0.015, 0.045, 1.8, 0.09, 3, 0.006), -3, 0.44)
    m.add(crunch(N(0.4), r, 240, [(0, 1), (0.01, 0.8), (0.05, 0.2), (0.14, 0)], (900, 5400)), -7, 0.44)
    m.add(grains(n, r, 60, [(0, 0), (0.45, 0.2), (0.6, 1), (1.4, 0.35), (2.6, 0)], (3300, 7600), (9, 26), 1.6, 9, 0.95, 0.3, -2.4), -24)
    return fade(space(norm(m.y), 'court', 0.4), 0, 0.5)


@shot('match_won', level=-13.0, win=0.4, fout=0.8, tips=3.0)
def match_won(v, r):
    """Three horns up the scale of the wood, and the whole stand comes in on the last note."""
    m = Mix(5.2)
    n = m.n
    h = np.zeros((n, 2))
    # half a bar at 104: the rhythm the match music will have
    b = 60 / 104
    lead = [(0.0, D4, 0.5 * b, 0.8, 0), (0.5 * b, D4, 0.75 * b, 0.7, 0), (0.75 * b, D4, b, 0.7, 0), (b, A4, 1.5 * b, 0.9, 0), (1.5 * b, D4, 2 * b, 0.8, 0),
            (2 * b, A4, 2.5 * b, 0.9, 0), (2.5 * b, D5, 5.2 * b, 0.95, 0.12)]
    place(h, blow(lead, 3.6, r, -0.15, 0.7), 0, 1.0)
    place(h, blow([(b, D4, 2 * b, 0.7, 0), (2 * b, D4, 2.5 * b, 0.7, 0), (2.5 * b, A4, 5.1 * b, 0.85, 0.12)], 3.6, r, 0.4, 0.8, detune=6), 0.012, 0.62)
    place(h, blow([(b, A3, 2.5 * b, 0.7, 0), (2.5 * b, D4, 5.1 * b, 0.85, 0.1)], 3.6, r, -0.45, 0.8, detune=-7), 0.02, 0.6)
    m.add(h, 0, win=0.4)
    keen = scurve(n, [(0, 0.0), (2.2 * b, 0.0), (2.5 * b, 1), (2.6, 0.95), (3.6, 0.45), (4.7, 0.08), (5.2, 0)])
    m.add(bells(n, r, 18, (6, 9), (4, 6), (0, 0.2), False, keen), -4, win=0.4)                                                 # under the horns: the chord is what stays
    m.add(boots(n, r, 18, (4, 6), (4, 6), (0, 0.2), False, keen, 6), -4.5, win=0.4)
    m.add(claps(n, r, 22, (3.8, 5.8), (4, 6), (0, 0.2), False, keen), -8, win=0.4)
    for at, g in ((0, -7), (b, -6), (2 * b, -5), (2.5 * b, 0)):                                                                # boots on the beat
        m.add(weight(0.6, r, 120, 56, 0.02, 0.05, 1.7, 0.1, 5, 0.012), g, at)
        m.add(wood_hit(r, 120, 1.0, 0.6, 1.2), g - 5, at)
    m.add(ice_block(N(2.4), r, note('D6'), 1.5, 0.9, 0.5, 0.18, 0.3), -8, 2.5 * b)
    y = squash(norm(m.y), -12, 1.8, 0.01, 0.15)
    return space(space(y, 'stands', 0.22), 'valley', 0.12)


@shot('match_lost', level=-17.0, win=0.4, fout=0.6, tips=2.0)
def match_lost(v, r):
    """The horn starts again, thinks better of it and sinks. One bell. Then the snow comes off the roof."""
    n = N(4.3)
    f, b = np.zeros(n), np.zeros(n)
    t = T(n)
    f = curve(n, [(0, D4), (0.5, D4), (0.62, A3), (1.05, A3), (1.55, A3 * 0.90), (1.95, A3 * 0.70), (4.3, A3 * 0.70)], True)
    f = f * (1 + 0.012 * np.sin(TAU * 5.2 * t) * np.clip((t - 0.9) / 0.5, 0, 1))
    b = scurve(n, [(0, 0), (0.05, 0.74), (0.46, 0.66), (0.56, 0.42), (0.66, 0.66), (1.1, 0.52), (1.6, 0.36), (2.0, 0.0), (4.3, 0)])
    m = Mix(n / SR)
    m.add(pan(birch(n, r, f, b, 1.0, 0.05, 1.5), -0.08), 0, win=0.4)
    c = Cowbell(np.random.default_rng(5), 1.35, 1.1, 1.4)
    x1, x2 = np.zeros(N(1.2)), np.zeros(N(1.2))
    x1 += c.force(len(x1), 0.0, 1.0, 0.7)
    x2 += c.force(len(x1), 0.21, 0.4, 0.6)
    m.add(c.ring(x1, x2), -7, 2.15, 0.3)
    # off the roof: it slides, a moment of nothing, and lands
    k = N(1.6)
    m.add(whumpf(k, r, scurve(k, [(0, 0), (0.22, 0.5), (0.34, 0.75), (0.38, 0), (1.6, 0)]), 2600, 900, 0.3), -14, 2.62)
    m.add(weight(0.9, r, 118, 54, 0.03, 0.06, 1.7, 0.13, 4, 0.016), -2.5, 3.16)
    m.add(whumpf(N(0.7), r, hit_env(N(0.7), 0.008, 0.06, 0.16, 0.3), 2200, 180, 0.06), -4, 3.16)
    m.add(crunch(N(0.7), r, 300, [(0, 0.7), (0.03, 1), (0.12, 0.3), (0.3, 0.04), (0.6, 0)], (420, 3600)), -7, 3.16)
    m.add(lumps(N(0.9), r, 8, [(0, 0), (0.2, 0), (0.32, 1), (0.6, 0.3), (0.8, 0)], (0.2, 0.7)), -15, 3.2)
    return space(space(norm(m.y), 'court', 0.4), 'valley', 0.14)
