"""The place itself: a mountain valley in winter."""
import dsp  # before numpy: it keeps every process to one thread
import numpy as np

from book import loop, lvl, ring_space
from dsp import TAU, drift, grains, shaped, svf, white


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
