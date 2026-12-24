"""The place itself: a mountain valley in winter."""
import dsp  # before numpy: it keeps every process to one thread
import numpy as np

from book import around, loop, lvl, ring_space
from dsp import N, TAU, contact, drift, grains, hit_env, lp, norm, pan, resonate, shaped, svf, white
from materials import creak, powder, whumpf


@loop('wind_loop', 16.0, level=-30.0, drive=1.0)
def wind_loop(n, r):
    """Wide and far away: air coming down off the snow, woods on the other side, now and then the ropes. It breathes twice in
    sixteen seconds and is never the same left and right."""
    x = np.arange(n) / n

    def gust(ph):
        g = 0.56 + 0.15 * np.sin(TAU * x + ph) + 0.12 * np.sin(TAU * 2 * x + 2.1 - ph) + 0.09 * np.sin(TAU * 5 * x + 0.6 + ph)
        return np.clip(g + 0.05 * drift(n, r, 1.4, True), 0.15, 1.1)
    out = np.zeros((n, 2))
    both = (gust(0.0), gust(0.55))
    for c, g in enumerate(both):
        # the big slow body of it
        a = shaped(n, r, [(30, -15), (70, -3), (150, 0), (340, -4), (800, -14), (2200, -31), (9000, -60)])
        a = svf(a, 150 + 700 * g ** 1.5, 0.75, 'lp', True) * (0.32 + g ** 1.3) * (1 + 0.13 * drift(n, r, 6, True))
        # over the crest
        b = shaped(n, r, [(60, -22), (280, 0), (800, -1), (2300, -9), (9000, -30)])
        b = svf(b, 230 + 560 * g, 2.0, 'bp', True) * g ** 1.6 * (1 + 0.2 * drift(n, r, 9, True))
        # fir trees across the valley: soft, even, high, a moment later
        w = np.roll(g, int((0.11 + 0.05 * c) * n / 16))
        t = shaped(n, r, [(500, -34), (1100, -9), (2100, 0), (3600, -4), (6500, -16), (12000, -40)]) * w ** 2.2 * (1 + 0.22 * drift(n, r, 13, True))
        # hollow notes in the rocks and ropes, only when it blows
        k = np.zeros(n)
        for f0, span, q, gg in ((294, 90, 15, 1.0), (440, 150, 19, 0.7), (660, 230, 23, 0.34)):
            f = f0 + span * (g - 0.55) + f0 * 0.03 * drift(n, r, 1.1, True)
            s = svf(svf(white(n, r), f, q, 'bp', True), f, q * 0.6, 'bp', True)
            k += gg * s / s.std()
        k = k * np.clip(g - 0.45, 0, 1) ** 1.6
        out[:, c] = a / a.std() + 0.5 * b / b.std() + 0.22 * t / t.std() + 0.17 * k / k.std()
    m = out.mean(1, keepdims=True)
    out = m + (out - m) * 0.9
    dust = grains(n, r, 3600, ((both[0] + both[1]) / 2) ** 3.2, (2300, 6400), (0.9, 3), 1.7, 12, 0.95, 0.3, -2.6, loop=True)      # dry snow blown along a crust
    return ring_space(lvl(out, 0) + lvl(dust, -22), 'valley', 0.10)


@loop('night_loop', 16.0, level=-32.0, drive=1.0)
def night_loop(n, r):
    """The same valley at night. The wind has gone to bed: a dark even breath, the cold far up in it, the snow of the slopes
    keeping quiet, and the lanterns on their ropes, which cannot quite."""
    x = np.arange(n) / n
    out = np.zeros((n, 2))
    for c, ph in enumerate((0.0, 0.9)):
        g = 0.62 + 0.12 * np.sin(TAU * x + ph) + 0.07 * np.sin(TAU * 3 * x + 1.3 - ph) + 0.03 * drift(n, r, 0.9, True)
        # the mass of cold air lying in the valley
        a = shaped(n, r, [(30, -20), (65, -7), (120, 0), (230, -1), (420, -7), (900, -20), (2500, -40), (9000, -66)])
        a = a * (0.55 + 0.6 * g) * (1 + 0.07 * drift(n, r, 3, True))
        # far snow: woods full of it, more felt than heard
        b = shaped(n, r, [(200, -30), (600, -8), (1300, 0), (2600, -5), (5200, -17), (11000, -40)]) * g ** 2 * (1 + 0.1 * drift(n, r, 5, True))
        # a hollow far away, two notes a fourth apart that come and go
        k = np.zeros(n)
        for f0, q, gg, turn in ((220.0, 20, 1.0, 0.0), (293.7, 24, 0.6, 2.2)):
            f = f0 * (1 + 0.012 * drift(n, r, 0.8, True))
            s = svf(svf(white(n, r), f, q, 'bp', True), f, q * 0.6, 'bp', True)
            k += gg * s / s.std() * (0.5 + 0.5 * np.sin(TAU * x * 2 + turn + ph)) ** 2
        out[:, c] = a / a.std() + 0.30 * b / b.std() + 0.20 * k / k.std()
    m = out.mean(1, keepdims=True)
    y = lvl(m + (out - m) * 0.9, 0)
    # frost: a tick here and there, never two in a row
    y = y + lvl(grains(n, r, 26, np.ones(n), (3200, 7600), (9, 26), 1.8, 7, 0.95, 0.0, -2.0, loop=True), -27)
    # four times the ropes: hemp stiff with ice, taking up the weight of a lantern and letting it down again
    z = np.zeros((n, 2))
    for at, dur, a, b, g, p in ((2.3, 1.15, 26, 15, 1.0, -0.55), (3.75, 0.8, 17, 23, 0.55, -0.5), (8.9, 1.4, 21, 12, 0.8, 0.6), (13.1, 0.9, 30, 19, 0.45, 0.15)):
        c = creak(dur, r, [(0, a), (dur * 0.45, (a * b) ** 0.5 * 1.15), (dur, b)], (330, 2600), 14, 0.035, 0.09,
                  [(0, 0), (0.12, 0.7), (dur * 0.4, 1), (dur * 0.75, 0.5), (dur, 0)], 0.3)
        around(z, lp(c, 3000, 1), at, g, p)
        if g > 0.7:                                                                          # the lantern itself: tin, very small
            t = np.array([1420, 2210, 3060, 4170]) * r.uniform(0.97, 1.03, 4)
            j = N(0.5)
            around(z, pan(norm(resonate(contact(j, 0.5, r, 0.3), t, [0.6, 1, 0.6, 0.3], [0.3, 0.24, 0.16, 0.1]))), at + dur * 0.62, 0.16 * g, p)
    z *= 0.29 * np.sqrt((y ** 2).mean()) / np.sqrt((z ** 2).mean())
    # and once a branch far off lets go of its snow
    k = N(1.6)
    fall = whumpf(k, r, hit_env(k, 0.05, 0.16, 0.35, 0.3), 1100, 190, 0.2) + 0.5 * norm(powder(k, r, 900, [(0, 0.2), (0.25, 1), (1.5, 0)]))
    around(z, lp(norm(fall), 1700, 1), 6.3, 1.6 * np.sqrt((y ** 2).mean()), 0.7)
    return ring_space(y + z, 'valley', 0.12)
