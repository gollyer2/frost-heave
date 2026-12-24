"""Ears for a machine: everything look.py and check.py want to know about a finished MP3."""
import json
import os

import dsp  # before numpy: it keeps every process to one thread
import numpy as np

from dsp import OUT, SR, N, decode, hp, kweight, uniform_filter1d

OCTAVES = np.array([31.5, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000])


def load(name):
    return decode(os.path.join(OUT, name + '.mp3'))


def loops():
    with open(os.path.join(OUT, 'loops.json'), encoding='utf-8') as f:
        return json.load(f)


def loop_of(name, x=None):
    """The loop itself, cut out of the file the way the game plays it."""
    i = loops()[name]
    x = load(name) if x is None else x
    a = int(round(i['offset'] * SR))
    return x[a:a + int(round(i['length'] * SR))]


def dbs(x):
    return 20 * np.log10(np.maximum(x, 1e-7))


def envelope(x, ms=1.0):
    p = (np.atleast_2d(x.T).T ** 2).mean(1)
    return np.sqrt(np.maximum(uniform_filter1d(p, max(1, N(ms / 1000)), mode='constant'), 0))


def onset(x, under=-40.0):
    """First sample louder than `under` dB from the peak, in ms."""
    a = np.abs(x).max(1)
    return float(np.argmax(a > a.max() * 10 ** (under / 20))) / SR * 1000


def attack(x, at=0.0):
    """From a tenth to nine tenths of the first big rise after `at` seconds, in ms (0.5 ms envelope)."""
    e = envelope(x, 0.5)[N(at):]
    e = e[:N(0.6)]
    top = e.max()
    b = int(np.argmax(e > 0.9 * top))
    first = int(np.argmax(e > 0.5 * top))                               # a hit that is there at half strength counts from there
    b = min(b, first + int(np.argmax(e[first:] > 0.75 * e[first:first + N(0.02)].max()))) if first < b else b
    a = b - int(np.argmax(e[:b + 1][::-1] < 0.1 * e[b])) if (e[:b + 1] < 0.1 * e[b]).any() else 0
    return (b - a) / SR * 1000


def fall(x, by, at=0.0, weighted=False):
    """How long after the loudest moment the energy still to come has dropped by `by` dB (backward integration), in ms."""
    y = kweight(x) if weighted else x
    p = (y[N(at):] ** 2).sum(1)
    i = int(np.argmax(uniform_filter1d(p, N(0.005), mode='constant')))
    c = np.cumsum(p[i:][::-1])[::-1]
    c = 10 * np.log10(c / c[0] + 1e-12)
    return float(np.argmax(c < -by)) / SR * 1000 if (c < -by).any() else len(c) / SR * 1000


def drop(x, by, weighted=True, ms=12):
    """How long after its peak the level itself is `by` dB down for the first time, in ms. What comes later does not count."""
    e = dbs(envelope(kweight(x) if weighted else x, ms))
    i = int(np.argmax(e))
    under = e[i:] < e[i] - by
    return float(np.argmax(under)) / SR * 1000 if under.any() else (len(e) - i) / SR * 1000


def partial(x, hz, wide=0.02):
    """Level of one partial over time: only what lies within a few percent of `hz` (a bell-shaped band, so nothing rings along)."""
    n = 1 << int(np.ceil(np.log2(len(x) + N(0.3))))
    f = np.fft.fftfreq(n, 1 / SR)
    w = 2 * np.exp(-0.5 * ((f - hz) / (wide * hz)) ** 2) * (f > 0)
    return np.sqrt((np.abs(np.fft.ifft(np.fft.fft(x, n, axis=0) * w[:, None], axis=0)[:len(x)]) ** 2).mean(1))


def ringing(x, hz, a, b=None):
    """Decay time (60 dB) of one partial, from the energy still to come in its band, so that slow beating does not disturb it."""
    e = partial(x, hz)[N(a):N(b) if b else None] ** 2
    c = 10 * np.log10(np.cumsum(e[::-1])[::-1] / e.sum() + 1e-12)
    i, j = int(np.argmax(c < -3)), int(np.argmax(c < -18))
    return 60 / 15 * (j - i) / SR if j > i else 99.0


def second(x, at=0.0):
    """Is a hit followed by another one? The largest new rise 15 to 60 ms after it (nearer things melt into it), in the worse ear: how many dB something
    stands over the 7 ms before it, counting only what comes within 10 dB of the hit itself. 0 if nothing does. Above 500 Hz:
    the slow waves of a deep body have hills and valleys of their own."""
    e = dbs(np.sqrt(np.maximum(uniform_filter1d(hp(x, 500, 2) ** 2, N(0.001), axis=0, mode='constant'), 0)))[N(at):]
    top, most = e[:N(0.008)].max(), 0.0
    for i in range(N(0.015), N(0.06), 11):
        for c in range(2):
            if e[i, c] > top - 10:
                most = max(most, e[i, c] - np.median(e[i - N(0.008):i - N(0.001), c]))
    return float(most)


def spectrum(x, size=None):
    m = x.mean(1) if x.ndim == 2 else x
    size = size or max(4096, len(m))
    p = np.abs(np.fft.rfft(m * np.hanning(len(m)), size)) ** 2
    return p, np.fft.rfftfreq(size, 1 / SR)


def centroid(x, a=0.0, b=None):
    """Middle of the spectrum (power weighted) between two moments, in Hz. The window is flat at the front: hits start there."""
    x = x[N(a):N(b) if b else None]
    if len(x) < 32:
        return 0.0
    m = x.mean(1)
    w = np.ones(len(m))
    k = max(2, len(m) // 3)
    w[-k:] = 0.5 + 0.5 * np.cos(np.pi * np.arange(k) / k)
    p = np.abs(np.fft.rfft(m * w, max(2048, len(m)))) ** 2
    f = np.fft.rfftfreq(max(2048, len(m)), 1 / SR)
    return float((p * f).sum() / (p.sum() + 1e-20))


def octaves(x):
    """Share of the energy in each octave, dB."""
    p = (np.abs(np.fft.rfft(x, axis=0)) ** 2).sum(1)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    t = p.sum() + 1e-20
    return np.array([10 * np.log10(p[(f >= c / 1.414) & (f < c * 1.414)].sum() / t + 1e-9) for c in OCTAVES])


def tone(x, lo=300.0, hi=9000.0):
    """The sharpest narrow peak over its surroundings: (dB, Hz). Above about 12 dB an ear starts to hear a note."""
    p, f = spectrum(x, max(1 << 15, len(x)))
    g = np.exp(np.linspace(np.log(lo), np.log(hi), 420))
    c = np.concatenate([[0], np.cumsum(p)])
    i = lambda a: np.clip(np.searchsorted(f, a), 1, len(p) - 1)
    fine = (c[i(g * 1.01) + 1] - c[i(g * 0.99)]) / (i(g * 1.01) + 1 - i(g * 0.99))
    wide = (c[i(g * 1.35)] - c[i(g * 0.74)]) / (i(g * 1.35) - i(g * 0.74))
    d = 10 * np.log10(fine / (wide + 1e-20) + 1e-12)
    k = int(np.argmax(d))
    return float(d[k]), float(g[k])


def fingerprint(x, dur=None, bands=26, hop=0.012):
    """What it sounds like, roughly: loudness in 26 bands every 12 ms, smoothed so that the grain of the noise itself does not
    count (dB, K-weighted, floor 45 dB under the top)."""
    m = kweight(x).mean(1)
    if dur:
        m = np.concatenate([m, np.zeros(max(0, N(dur) - len(m)))])[:N(dur)]
    h = N(hop)
    w = np.hanning(2 * h)
    m = np.concatenate([np.zeros(h), m, np.zeros(2 * h)])
    k = (len(m) - 2 * h) // h
    s = np.abs(np.fft.rfft(np.stack([m[i * h:i * h + 2 * h] * w for i in range(k)]), 4096, axis=1)) ** 2
    f = np.fft.rfftfreq(4096, 1 / SR)
    e = np.exp(np.linspace(np.log(60), np.log(12000), bands + 1))
    s = np.stack([s[:, (f >= a) & (f < b)].sum(1) for a, b in zip(e, e[1:])], 1)
    s = uniform_filter1d(uniform_filter1d(s, 5, axis=0, mode='constant'), 5, axis=1, mode='nearest')
    z = 10 * np.log10(s + 1e-12)
    return np.maximum(z, z.max() - 45)


def apart(x, y):
    """How different two sounds are: mean difference of their fingerprints in dB, where at least one of them is sounding."""
    d = max(len(x), len(y)) / SR
    a, b = fingerprint(x, d), fingerprint(y, d)
    a, b = a - a.max(), b - b.max()
    on = np.maximum(a, b) > -40
    return float(np.abs(a - b)[on].mean())


def seam(name, x=None, w=2048):
    """How much the join of a loop stands out against the same measure everywhere else in it (1 = not at all)."""
    d = loop_of(name, x)
    n = len(d)
    win = np.hanning(w)
    cut = lambda i, k: d[np.arange(i, i + k) % n].mean(1).astype(float)
    s = lambda i: np.log(np.abs(np.fft.rfft(cut(i, w) * win))[2:700].reshape(-1, 2).mean(1) + 1e-5)

    def change(i):
        return np.abs(s(i) - s(i - w)).mean(), 10 * np.log10(((cut(i, w) ** 2).mean() + 1e-12) / ((cut(i - w, w) ** 2).mean() + 1e-12))
    j = change(n)
    rest = np.array([change(int(i)) for i in np.linspace(w, n - 2 * w, 80)])
    e = cut(n - 400, 800)
    st = np.abs(np.diff(e))
    return dict(spectral=float(j[0] / np.median(rest[:, 0])), worst=float(rest[:, 0].max() / np.median(rest[:, 0])), level=float(j[1]),
                usual=float(np.percentile(np.abs(rest[:, 1]), 95)), step=float(st[399] / (np.delete(st, 399).max() + 1e-9)))


def average(x):
    """Loudness of a loop as a whole, LUFS."""
    y = kweight(np.concatenate([x, x]))[len(x):]
    return float(-0.691 + 10 * np.log10((y ** 2).sum(1).mean() + 1e-20))


def wobble(x, ms=100):
    """How much the loudness of a loop moves up and down (standard deviation in dB of `ms` pieces)."""
    y = kweight(np.concatenate([x, x]))[len(x):]
    k = N(ms / 1000)
    p = (y[:len(y) // k * k] ** 2).sum(1).reshape(-1, k).mean(1)
    return float((10 * np.log10(p + 1e-12)).std())
