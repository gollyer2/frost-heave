"""Feet: running, sliding, jumping and being shoved backwards over hard, cold, squeaking snow."""
import dsp  # before numpy: it keeps every process to one thread
import numpy as np

from book import around, done, loop, lvl, ring_space, shot, tamed
from dsp import N, SR, TAU, Mix, curve, drift, grains, hit_env, scurve, shaped
from materials import chunks, clump, cloth, crunch, lumps, powder, scrape, squeak, thump, weight, whoosh, whumpf, COLD, DEEP


@shot('step', 'abcdef', level=-25.0, win=0.2, vary=(0, -0.8, 0.5, -0.4, 0.7, -0.6))
def step(v, r):
    """A sprinter's step: the ball of the foot goes in, the snow is pressed shut, the toe kicks out behind. No two alike."""
    m = Mix(0.34)
    n = m.n
    toe = [0.088, 0.074, 0.099, 0.081, 0.093, 0.070][v]          # when the toe leaves: at full speed the next step is 0.23 s away
    kick = [0.62, 0.46, 0.72, 0.4, 0.55, 0.66][v]
    k = [1.0, 1.12, 0.88, 1.18, 0.94, 1.06][v]
    creaks = [-9, -14, -6.5, -12, -9.5, -17][v]                   # some squeak, some only crunch
    bright = [1.0, 1.2, 0.84, 1.08, 0.92, 1.28][v]
    e = scurve(n, [(0, 0.85), (0.003, 1), (0.022, 0.62), (toe - 0.02, 0.15), (toe + 0.002, kick), (toe + 0.026, kick * 0.4), (toe + 0.08, 0.05), (0.27, 0)])
    m.add(crunch(n, r, 300, e ** 1.15, (700 * bright, 5200 * bright), (0.8, 2.4), tilt=-0.9), 0)
    m.add(grains(n, r, 40, [(0, 1), (0.004, 0.8), (0.02, 0.1), (0.04, 0)], (1300, 5600), (0.8, 1.8), 1.5, 8, 0.4), -5, win=0.02)     # the crust breaks
    m.add(chunks(n, r, 34, e ** 1.6, (170, 720)), -3.5)
    m.add(thump(0.3, 132 * k, 72 * k, 0.012, 0.022, 0.002, 1.3), -8.5)                             # little of it: four a second, a whole match long
    m.add(whumpf(n, r, e ** 1.5, 1250, 240, 0.07), -7.5)
    m.add(squeak(n, r, curve(n, [(0, 175), (toe, 260), (toe + 0.09, 350)], True) * k, e ** 1.2), creaks)
    m.add(powder(n, r, 700, scurve(n, [(0, 0.35), (0.02, 0.6), (toe, 0.5), (toe + 0.03, 1), (toe + 0.12, 0.25), (0.33, 0)])), -14)
    return done(m, 'close', 0.12, 0.03, 1.3)


@shot('slide', 'abc', level=-20.0)
def slide(v, r):
    """Hip and shin go down and the whole body ploughs sideways for four metres, throwing up a fan of snow."""
    d = [0.60, 0.66, 0.56][v]
    m = Mix(d + 0.16)
    n = m.n
    k = [1.0, 0.92, 1.09][v]
    run = scurve(n, [(0, 0.35), (0.045, 1), (0.16, 0.92), (0.33, 0.62), (0.46, 0.3), (d, 0.04), (d + 0.1, 0)])
    top = curve(n, [(0, 1500), (0.05, 6400 * k), (0.2, 5200 * k), (0.45, 1900), (d, 900)], True)
    m.add(scrape(n, r, run, top, 300, 95), 0)
    m.add(grains(n, r, 1700, run ** 1.3, (520, 5000), (0.8, 2.3), 1.4, 22, 0.6, 0.9, -1.3), 0.5)
    m.add(weight(0.5, r, 118 * k, 58 * k, 0.03, 0.045, 1.6, 0.1), -3)                      # the hip lands
    m.add(cloth(n, r, run ** 0.8, 38, (240, 1900)), -5)                                     # canvas over snow
    low = shaped(n, r, [(35, -14), (80, 0), (170, -2), (360, -11), (1200, -34)], 2)
    m.add(low * (run * np.clip(1 + 0.6 * drift(n, r, 26), 0.1, 2))[:, None], -5)
    m.add(whoosh(n, r, curve(n, [(0, 1900 * k), (0.12, 1500 * k), (d, 620)], True), run, 2.2, 1.7), -9)
    m.add(squeak(n, r, curve(n, [(0, 340), (0.3, 250), (d, 120)], True) * k, run ** 1.5), -12)
    m.add(powder(n, r, 4200, scurve(n, [(0, 0.2), (0.08, 1), (0.3, 0.7), (0.5, 0.35), (d + 0.12, 0)])), -9)
    m.add(lumps(n, r, 5, [(0, 0), (0.28, 0.1), (0.42, 1), (d + 0.02, 0)], (0.2, 0.5)), -17)
    return done(m, 'close', 0.13, 0.06, 1.25)


@shot('jump', 'ab', level=-22.0)
def jump(v, r):
    """The snow is pressed hard, lets go, and the wool follows."""
    m = Mix(0.46)
    n = m.n
    k = [1.0, 1.1][v]
    e = scurve(n, [(0, 0.7), (0.01, 1), (0.045, 0.55), (0.1, 0.09), (0.2, 0)])
    m.add(crunch(n, r, 250, e, (620, 4600)), 0)
    m.add(chunks(n, r, 30, e ** 1.4), -4)
    m.add(squeak(n, r, curve(n, [(0, 190), (0.07, 390)], True) * k, e), -8)
    m.add(thump(0.4, 84 * k, 150 * k, 0.045, 0.04, 0.004, 1.3), -3)                       # pushed off, not landed on: the pitch goes up
    m.add(whoosh(n, r, curve(n, [(0, 340 * k), (0.1, 1050 * k), (0.4, 560 * k)], True), scurve(n, [(0, 0.1), (0.075, 1), (0.18, 0.4), (0.4, 0)]), 1.1), -4)
    m.add(cloth(n, r, scurve(n, [(0, 0.2), (0.06, 1), (0.17, 0.35), (0.34, 0)]), 32, (190, 1400)), -7.5)
    m.add(powder(n, r, 1200, scurve(n, [(0, 0.4), (0.03, 1), (0.16, 0.3), (0.42, 0)])), -12)
    return done(m, 'close', 0.12, 0.04, 1.2)


@shot('land', 'ab', level=-18.5)
def land(v, r):
    """Two feet, one a moment after the other, and knees that give."""
    m = Mix(0.66)
    n = m.n
    k = [1.0, 0.9][v]
    late = [0.021, 0.034][v]
    m.add(weight(0.6, r, 134 * k, 58 * k, 0.02, 0.038, 1.7, 0.066), -1.5)
    m.add(thump(0.4, 142 * k, 66 * k, 0.02, 0.034, 0.003, 1.4), -4, late, 0.12)
    m.add(whumpf(n, r, hit_env(n, 0.002, 0.034), 2000, 250, 0.034), -0.5)
    m.add(crunch(n, r, 420, [(0, 0.9), (0.006, 1), (late, 0.75), (late + 0.008, 0.95), (0.09, 0.28), (0.2, 0.05), (0.34, 0)],
                 (580, 4700), alpha=1.7, span=13, cluster=0.6), 0)
    m.add(chunks(n, r, 52, [(0, 1), (late, 0.7), (0.1, 0.2), (0.24, 0)]), -3.5)
    m.add(squeak(n, r, curve(n, [(0, 230), (0.13, 130)], True) * k, scurve(n, [(0, 0.3), (0.05, 1), (0.13, 0.25), (0.22, 0)]), DEEP), -11)
    m.add(cloth(n, r, scurve(n, [(0, 0.3), (0.05, 1), (0.2, 0.25), (0.4, 0)]), 27, (170, 1300)), -9)
    m.add(powder(n, r, 2100, [(0, 0.3), (0.03, 1), (0.12, 0.6), (0.32, 0.14), (0.6, 0)]), -11)
    m.add(lumps(n, r, 5, [(0, 0), (0.12, 0), (0.2, 1), (0.42, 0.2), (0.5, 0)], (0.25, 0.55)), -17)
    return done(m, 'close', 0.14, 0.07, 1.4)


@loop('skid_loop', 2.0, level=-19.0, drive=1.25)
def skid_loop(n, r):
    """Heels dug in, shoved backwards: two furrows, heavy and juddering, the snow squealing under the boots."""
    x = np.arange(n) / n
    judder = 1 + 0.26 * np.sin(TAU * 22 * x + 0.9 * np.sin(TAU * 3 * x)) + 0.3 * drift(n, r, 13, True) + 0.18 * drift(n, r, 41, True)
    judder = np.clip(judder, 0.15, 2)
    y = lvl(grains(n, r, 5200, judder ** 2.2, (420, 4300), (0.8, 2.3), 1.35, 24, 0.6, 0.9, -1.2, loop=True), 0)
    y = y + lvl(grains(n, r, 640, judder ** 2, (130, 680), (0.9, 1.9), 1.3, 9, 0.4, 0.4, -1, loop=True), -2)
    low = shaped(n, r, [(28, -12), (60, 0), (130, -2), (300, -10), (900, -30)], 2)
    y = y + lvl(low * (judder ** 1.5)[:, None], -2.5)
    hiss = shaped(n, r, [(200, -30), (600, -9), (1500, 0), (3500, -3), (7000, -12), (12000, -28)], 2)
    y = y + lvl(hiss * (judder * (1 + 0.3 * drift(n, r, 110, True)))[:, None], -5)
    z = np.zeros((n, 2))
    for i, at in enumerate((np.arange(7) + r.uniform(-0.25, 0.25, 7)) * 2 / 7):                       # each heel catches and lets go
        k = N(r.uniform(0.2, 0.34))
        a, b = sorted(r.uniform(120, 260, 2))
        around(z, squeak(k, r, curve(k, [(0, a), (k / SR, b * 1.25)], True), np.sin(np.pi * np.arange(k) / k) ** 1.5, DEEP if i % 2 else COLD), at,
               r.uniform(0.5, 1), (-0.35, 0.35)[i % 2])
    y = y + lvl(z, -8)
    z = np.zeros((n, 2))
    for at in r.uniform(0, 2, 16):
        around(z, clump(r, r.uniform(0.3, 1.0)), at, r.uniform(0.3, 1), r.uniform(-0.7, 0.7))
    return ring_space(y + tamed(z, -10), 'close', 0.12)
