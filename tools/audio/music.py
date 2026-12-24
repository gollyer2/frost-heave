"""Plays the score and mixes it.

Every part is played on a straight line, a beat of run-up in front and the rooms ringing out behind, and then laid round a ring
exactly as long as the loop. So what still sounds after the last bar is already there when the first one comes round, and
layers of one piece can only be in step.

python music.py match_1 title      plays these and shows what every part does; render.py writes the same files without the talk
"""
import sys

import dsp  # before numpy: it keeps every process to one thread
import numpy as np

import book
import instruments as I
import score as S
from book import write_loop
from dsp import N, SR, circ, db, eq, hp, kweight, limit, seeded, signal, squash, st
from materials import _make, _rooms

LEAD, TAIL = 1.6, 7.0
TUNES = {}                          # file: (its stand, the notes of its tune), for whoever wants to follow with the score


# ---------------------------------------------------------------- from beats to hands

class Stand:
    """A music stand: the tempo, the length, and how freely everybody plays from it."""

    def __init__(self, name, bpm, bars, breath=(), tempo=None, pickup=0.0):
        """breath: (beat, how many beats late). The tempo leans back there and catches up again before the next bar is over.
        tempo: [(beat, bpm)] for a piece that ends and may therefore really slow down. pickup: beats before the first bar line at
        which the file begins. The game fades music in; so it fades into a chord that is still ringing, and whoever hears the
        piece for the first time gets the tune from its first note."""
        self.name, self.q, self.bars = name, 60.0 / bpm, bars
        self.zero = LEAD - pickup * self.q - (0.04 if pickup else 0)                         # the moment on the line that opens the file
        self.late = np.array([b for b, _ in breath] or [0.0]), np.array([d for _, d in breath] or [0.0])
        self.map = None
        if tempo:
            b = np.arange(0, 4 * bars + 0.01, 0.05)
            self.map = b, np.concatenate([[0], np.cumsum(60 / np.interp(b[:-1] + 0.025, *zip(*tempo)) * 0.05)])
        self.long = bars * 4 * self.q if not tempo else float(self.map[1][-1])
        self.ring = N(self.long)
        self.n = N(LEAD + self.long + TAIL)

    def sec(self, beat):
        if self.map and beat > 0:
            return LEAD + float(np.interp(beat, *self.map))
        at, d = self.late
        u = (beat - at + 2 * self.bars) % (4 * self.bars) - 2 * self.bars                      # beats away from every breath, on the ring
        lean = d * np.where(u < 0, np.clip(1 + u / 1.6, 0, 1), np.clip(1 - u / 2.6, 0, 1)) ** 2
        return LEAD + (beat + float(lean.sum())) * self.q

    def play(self, notes, r, loose=0.005, gap=0.03, lag=0.0, breath=0.0):
        """Beats to seconds. Nobody is a clock: off by a few thousandths, never more than twelve. Between notes that are not
        tied there is a little air, and after a long one time to breathe."""
        out = []
        for at, ln, m, v, o in sorted(notes, key=lambda x: (x[0], x[2])):
            d = float(np.clip(lag + r.normal(0, loose), -0.012, 0.012))
            a, b = self.sec(at) + d, self.sec(at + ln) - (max(gap, breath) if ln > 2.3 else gap)
            if o.get('slur') and out and abs(out[-1][5] - at) < 1e-6:
                out[-1][1] = a
            out.append([a, b, m, float(np.clip(v * r.normal(1, 0.035), 0.05, 1)), o, at + ln])
        return [tuple(x[:5]) for x in out]

    def hits(self, strokes, r, loose=0.004):
        """strokes in eighths of a bar: [(bar, eighth, strength, ...)]"""
        return [(self.sec(4 * b + e / 2) + float(np.clip(r.normal(0, loose), -0.011, 0.011)), min(1.0, v * r.normal(1, 0.05)), *rest) for b, e, v, *rest in strokes]


# ---------------------------------------------------------------- the desk

def gated(x):
    """Loudness while something is playing (LUFS): rests do not count."""
    p = (kweight(x) ** 2).sum(1)
    h = N(0.1)
    p = p[:len(p) // h * h].reshape(-1, h).mean(1)
    q = np.convolve(p, np.ones(4) / 4, 'valid') + 1e-14
    q = q[-0.691 + 10 * np.log10(q) > -75]
    if not len(q):
        return -99.0
    rel = -0.691 + 10 * np.log10(q.mean()) - 10
    return float(-0.691 + 10 * np.log10(q[-0.691 + 10 * np.log10(q) > rel].mean()))


def far():
    if 'valley' not in _rooms:
        _rooms['valley'] = _make('valley')
    return _rooms['valley']


def wrap(y, n, lead=LEAD):
    ring = np.zeros((n, 2))
    i = (np.arange(len(y)) - N(lead)) % n
    for c in range(2):
        ring[:, c] = np.bincount(i, y[:, c], n)
    return ring


class Desk:
    """Parts go in with the loudness they should have; each sends a little of itself into the room and over the valley."""

    def __init__(self, stand, say=None):
        self.s, self.say = stand, say
        self.dry, self.near, self.far = (np.zeros((stand.n, 2)) for _ in range(3))

    def add(self, name, y, lufs, tone=(), near=-12.0, valley=-30.0, press=None):
        """tone: equaliser. near, valley: how much goes into the room and out over the valley, dB. press: hold hits together."""
        y = np.asarray(st(y), float)
        y = eq(hp(y, 30, 1), *tone) if tone else hp(y, 30, 1)
        y = y * db(lufs - gated(y))
        if press:
            y = squash(y, lufs + press, 3.0, 0.004, 0.11)
            y = y * db(lufs - gated(y))
        self.dry += y
        self.near += y * db(near)
        self.far += y * db(valley)
        if self.say:
            self.say(f'    {name:13s} {lufs:6.1f}   ' + self.levels(wrap(y, self.s.ring)))
        return self

    def levels(self, x, sect=4):
        """Loudness in steps of `sect` bars."""
        k = N(sect * 4 * self.s.q)
        p = (kweight(x) ** 2).sum(1)
        return ' '.join(f'{-0.691 + 10 * np.log10(p[i:i + k].mean() + 1e-12):5.0f}' for i in range(0, len(p) - k // 2, k))

    def mixed(self):
        near, over = I.parlour(), far()
        y = self.dry.copy()
        for send, ir, cut in ((self.near, near, 110), (self.far, over, 180)):
            z = hp(send, cut, 1)
            y += np.stack([signal.oaconvolve(z[:, c], ir[:, c])[:len(y)] for c in range(2)], 1)
        return y


def layer(name, stand, level, ceil, glue=1.5, drive=1.08):
    """Signs a looping piece in. The function under it puts the parts on the desk, everything after that happens here."""
    def keep(fn):
        def whole(say=None):
            return loop_out(name, stand, fn(stand, say), level, ceil, glue, drive)
        whole.__module__ = 'music'
        book.MUSIC[name] = dict(fn=whole, sec=stand.long, level=level, ceil=ceil, loops=True)
        return fn
    return keep


def loop_out(name, stand, y, lufs, ceil=-1.0, glue=1.5, drive=1.08):
    """Lay it round the ring, bring it to its loudness, write it."""
    x = wrap(y, stand.ring, stand.zero)
    x = circ(lambda s: hp(s, 27, 2), x)

    def average(z):
        return -0.691 + 10 * np.log10((circ(kweight, z) ** 2).sum(1).mean() + 1e-20)
    x = x * db(-18 - average(x))
    x = circ(lambda s: squash(s, -16, glue, 0.02, 0.25), x)
    x = dsp.sat(x, drive)
    x = x * db(lufs - average(x))
    z = x
    for _ in range(3):
        z = limit(z if _ else x, db(ceil), 0.003, 0.12, True)
        z = z * db(lufs - average(z)) if np.abs(z).max() * db(lufs - average(z)) <= db(ceil) else z
    took = 20 * np.log10(np.abs(x).max() / db(ceil))
    write_loop(name, z, 128)
    return f'{name} {len(z) / SR:.3f}s, {average(z):.1f} LUFS, peak {20 * np.log10(np.abs(z).max()):.1f} dBFS' + (f', limiter {took:.1f} dB' if took > 0 else '') \
        + '; every 4 bars ' + Desk(stand).levels(z)


# ---------------------------------------------------------------- strokes on skin
# The drums stand in the key as well: the frame drum on A, the big ones on low A and D. Their second and fifth tones are then F
# and D, so a skin struck over any of these chords never argues with it. A skin sounds a little higher than it rests, hence the odd numbers.

def frame(r, v, kind):
    """0 the open tone near the middle, 1 fingertips at the rim, 2 a muted knock."""
    if kind == 1:
        y = hp(I.drum(r, 233 * r.uniform(0.98, 1.02), v, 0.0, 0.35, 0.8), 700, 2)
        return dsp.pan(y[:N(0.2)], 0.16)
    if kind == 2:
        return dsp.pan(I.drum(r, 108.8, v, 0.35, 0.42, 0.3)[:N(0.35)] * 0.75, 0.16)
    return dsp.pan(I.drum(r, 108.8, v, 0.25, 0.85, 0.28), 0.16)


def felt(r, v, kind):
    """The big one that takes two to carry, struck with a felt beater. kind 1: a lighter touch for rolls."""
    return dsp.pan(I.drum(r, 54.5 * r.uniform(0.994, 1.006), v, 1.0, 1.35 if kind != 1 else 0.7, 0.22), -0.08)


def tall(r, v, kind):
    """Its little sister, a fourth higher and drier."""
    return dsp.pan(I.drum(r, 72.7 * r.uniform(0.994, 1.006), v, 0.8, 1.05 if kind != 1 else 0.6, 0.26), 0.12)


# ---------------------------------------------------------------- the match

MATCH = Stand('match', 104, 16)


@layer('music_match_1', MATCH, -23.6, -7.6)
def match_1(s, say):
    """Boots on one and three, mittens on two and four, a frame drum in threes, and the plucked pulse. Nothing between 200 and
    900 Hz that would stand in the way of a catch."""
    r = seeded('match 1')
    d = Desk(s, say)
    chords = S.bars(S.MATCH)
    d.add('lyre', I.lyre(s.n, s.play(S.pulse(chords, r), r, 0.005, 0.02), r, 1.5), -26, [('peak', 430, -10, 0.55), ('low', 110, -2, 0.7), ('high', 1300, 9, 0.7)], -13, -30)
    b = I.Bench(r, 8)
    boots, claps, fr = [], [], []
    for k in range(16):
        end8 = k % 8 == 7
        boots += [(k, 0, 0.95 if k % 2 == 0 else 0.85), (k, 4, 0.72)]
        if k in (3, 11):
            boots += [(k, 7, 0.45)]
        if k in (5, 10):
            boots += [(k, 3, 0.34)]
        if end8:
            boots += [(k, 6, 0.6), (k, 7, 0.7)]
        claps += [(k, 2, 0.62), (k, 6, 0.8)] if not end8 else [(k, 2, 0.7), (k, 5, 0.6), (k, 6, 0.8)]
        if k in (1, 5, 12):
            claps += [(k, 7, 0.34)]
        if k == 9:
            claps += [(k, 3, 0.3)]
        three = [(0, 0.86, 0), (1.5, 0.30, 1), (2, 0.26, 1), (3, 0.70, 0), (4, 0.24, 1), (4.5, 0.34, 1), (5, 0.28, 1), (6, 0.58, 2), (7, 0.40, 1)]
        if k % 2:
            three = [(0, 0.80, 0), (1, 0.26, 1), (2, 0.34, 1), (3, 0.70, 0), (4.5, 0.30, 1), (5, 0.36, 1), (6, 0.58, 2), (6.5, 0.28, 1), (7, 0.42, 1), (7.5, 0.24, 1)]
        if k in (4, 10, 13):
            three = [(0, 0.84, 0), (1, 0.24, 1), (1.5, 0.36, 1), (3, 0.62, 0), (3.5, 0.26, 1), (4.5, 0.36, 1), (6, 0.60, 2), (7, 0.3, 1), (7.5, 0.36, 1)]
        if k in (6, 11):
            three = [(0, 0.80, 0), (2, 0.36, 1), (3, 0.72, 0), (4, 0.22, 1), (5, 0.34, 1), (5.5, 0.24, 1), (6, 0.55, 0), (7, 0.40, 1)]
        if end8:
            three = [(0, 0.86, 0), (1.5, 0.3, 1), (3, 0.72, 0), (4, 0.4, 1), (4.5, 0.46, 1), (5, 0.52, 2), (5.5, 0.5, 1), (6, 0.66, 2), (6.5, 0.56, 1), (7, 0.7, 2),
                    (7.5, 0.6, 1)]
        fr += [(k, e, v * (0.92 + 0.1 * np.sin(np.pi * ((k % 8) + 0.5) / 8)), kind) for e, v, kind in three]
    d.add('boots', b.stamp(s.n, s.hits(boots, r)), -26, [('peak', 420, -9, 0.6), ('low', 60, -2, 0.7), ('high', 2500, 3, 0.7)], -11, -27)
    d.add('mittens', b.clap(s.n, s.hits(claps, r)), -30, [('low', 700, -12, 0.7), ('peak', 1900, 5, 0.7)], -9, -24)
    d.add('frame drum', I.beat(s.n, s.hits(fr, r), r, frame), -27.5, [('peak', 400, -9, 0.6), ('high', 2500, 3, 0.7)], -12, -28)
    y = d.mixed()
    return eq(y, ('peak', 420, -4.5, 0.5))


@layer('music_match_2', MATCH, -21.6, -9.6)
def match_2(s, say):
    """The low strings roll, the big drum comes in under them, and the frame drum starts to run."""
    r = seeded('match 2')
    d = Desk(s, say)
    chords = S.bars(S.MATCH)
    order = [0, 1, 0, 2, 0, 1, 2, 2, 1, 0, 1, 2, 0, 1, 2, 2]
    fig = S.arcs(S.figure(chords, S.ROLL, order, S.SCALE), (0, 16, 0.86, 1.0, 0.9, 0.7), (16, 32, 0.9, 1.05, 0.95, 0.8), (32, 48, 0.88, 1.08, 1.05, 1.0),
            (48, 64, 1.02, 1.1, 0.95, 0.4))
    d.add('low strings', I.strings(s.n, s.play(fig, r, 0.004, 0.02), r, 'cello', 3, 0.18, 0.34),
              -22.5, [('low', 130, -1.5, 0.7), ('peak', 320, -1.5, 0.9), ('peak', 1500, 2, 0.8), ('high', 2300, 6, 0.7)], -12, -28)
    d.add('bass', I.strings(s.n, s.play(S.drones(chords, 0, 0.72), r, 0.006, 0.05), r, 'bass', 2, 0.1, 0.1),
              -25.5, [('peak', 85, 1.5, 0.8), ('high', 1800, 2, 0.7)], -16, -34)
    hand = S.arcs(S.strums(chords, r, S.HAND, [2, 1, 0, 1, 0, 1, 2, 1, 0, 1, 0, 1, 2, 1, 0, 1], S.SCALE, True, s.q), (0, 32, 0.85, 1.0, 1.0, 0.8),
            (32, 64, 0.9, 1.1, 1.05, 0.8))
    d.add('kantele', I.kantele(s.n, s.play(hand, r, 0.001, 0.0), r, 0.1), -26, [('low', 260, -5, 0.7), ('high', 2600, 4, 0.7)], -10, -24)
    big, run = [], []
    for k in range(16):
        big += [(k, 0, 0.95), (k, 3, 0.62), (k, 6, 0.70)]
        if k % 4 == 3:
            big += [(k, 7, 0.55)]
        if k % 8 == 7:
            big += [(k, 5, 0.5, 1), (k, 6.5, 0.6, 1), (k, 7.5, 0.72, 1)]
        up = 0.9 + 0.25 * (k % 8) / 7
        for j in range(16):
            v = {0: 0.62, 6: 0.55, 12: 0.55}.get(j, 0.34 if j % 2 == 0 else 0.2)
            if j in (3, 9) or (k % 2 == 0 and j == 15):
                continue
            run.append((k, j / 2, v * up, 1 if v < 0.5 else 2))
    d.add('big drum', I.beat(s.n, s.hits(big, r), r, felt), -23.5, [('low', 65, -4, 0.7), ('peak', 330, -3, 0.7)], -13, -25, 6)
    d.add('frame drum', I.beat(s.n, s.hits(run, r, 0.003), r, frame), -30, [('low', 200, -3, 0.7)], -11, -28)
    return d.mixed()


def organum(notes):
    """A second voice in fifths under the tune, the oldest harmony there is; a fourth where the fifth would be a false one."""
    return [[a, ln, S.step(m, -4 if m % 12 != 5 else -3, S.SCALE), v * 0.92, dict(o)] for a, ln, m, v, o in notes]


def match_tune():
    first = S.arcs(S.line(S.CLIMB, 0, 0.74, 0, 1.0), (-1, 7, 0.86, 1.0, 0.86, 0.3), (7, 15, 0.9, 1.04, 0.9, 0.3), (15, 32, 0.95, 1.14, 0.95, 0.65))
    second = S.arcs(S.line(S.AGAIN, 32, 0.78, 0, 1.0), (31, 48, 0.9, 1.1, 1.1, 1.0), (48, 64, 1.12, 1.1, 0.9, 0.3))
    return first, second


TUNES['music_match_3'] = MATCH, sum(match_tune(), [])


@layer('music_match_3', MATCH, -19.4, -7.8)
def match_3(s, say):
    """The theme: horns and fiddles together, cellos an octave below; the second time a fifth goes along under it."""
    r = seeded('match 3')
    d = Desk(s, say)
    first, second = match_tune()
    tune = first + second
    d.add('horns', I.horns(s.n, s.play(tune, r, 0.004, 0.045, 0, 0.17), r, 3, -0.12, 0.35, 0.8), -20.5, [('low', 260, -2, 0.7), ('high', 2600, 2.5, 0.7)], -10, -19)
    d.add('second horn', I.horns(s.n, s.play(organum(second), r, 0.005, 0.045, 0, 0.17), r, 2, 0.25, 0.2, 0.9), -24.5, [('low', 200, -2, 0.7)], -10, -20)
    d.add('fiddles', I.strings(s.n, s.play(S.krill(tune, 32), r, 0.005, 0.02, 0.003, 0.10), r, 'fiddle', 4, -0.05, 0.6),
              -22, [('low', 280, -2, 0.7), ('high', 3000, 4, 0.7)], -9, -22)
    d.add('cellos', I.strings(s.n, s.play([[a, ln, m - 12, v, o] for a, ln, m, v, o in tune], r, 0.005, 0.02, 0.004), r, 'cello', 3, 0.3, 0.3),
              -23, [('peak', 1300, 2, 0.8)], -11, -26)
    # every time the snowball lands on its long note, everything lands with it
    land = [0, 2, 4, 5, 6] + list(range(8, 16))
    big = [(k, 0, 0.95 if k < 8 else 0.9) for k in land] + [(k, 4, 0.55) for k in (7, 14, 15)] + [(k, 5 + i / 2, 0.36 + 0.07 * i, 1) for k in (7, 15) for i in range(6)]
    d.add('second drum', I.beat(s.n, s.hits(big, r), r, tall), -24.5, [('peak', 330, -3, 0.7)], -12, -22, 7)
    iron = [(k, 0, 0.8, i % 3, i % 2) for i, k in enumerate(land)] + [(k, 3, 0.4, (i + 1) % 3, 1) for i,
            k in enumerate(land)] + [(k, 6, 0.45, (i + 2) % 3, 0) for i, k in enumerate(land)]
    d.add('iron', I.irons(s.n, s.hits(iron, r), r), -29.5, [('high', 6000, -2, 0.7)], -10, -22)
    b = I.Bench(r, 10)
    d.add('stand', b.stamp(s.n, s.hits([(k, 0, 0.9) for k in land] + [(k, 4, 0.5) for k in land], r)) + 0.8 * b.clap(s.n,
              s.hits([(k, 0, 0.7) for k in land] + [(k, 6, 0.6) for k in land], r)),
          -28, [('peak', 420, -3, 0.7)], -10, -22)
    return d.mixed()


# ---------------------------------------------------------------- the title

def rolled(notes, r, spread=0.045):
    """Notes on the same beat are strummed from below, as one hand does it."""
    out, last, k = [], None, 0
    for x in sorted(notes, key=lambda q: (q[0], q[2])):
        k = k + 1 if last is not None and abs(x[0] - last) < 1e-6 else 0
        last = x[0]
        out.append([x[0] + k * spread * r.uniform(0.8, 1.3), *x[1:]])
    return out


TITLE = Stand('title', 68, 16, [(8, 0.10), (16, 0.12), (24, 0.10), (32, 0.26), (40, 0.08), (48, 0.14), (54, 0.12), (56, 0.16), (64, 0.30)], pickup=2.0)


@layer('music_title', TITLE, -20.5, -3.0, 1.2, 1.02)
def title(s, say):
    """A quiet winter morning. One kantele; from bar 9 a single low string takes the tune."""
    r = seeded('title')
    d = Desk(s, say)
    hand = S.arcs(S.line(S.MORNING, 0, 0.46, 0, 1.0), (-1, 7, 0.9, 1.05, 0.72, 0.3), (7, 15, 0.95, 1.12, 0.75, 0.3), (15, 24, 1.0, 1.2, 0.8, 0.25),
            (24, 33, 0.85, 0.9, 0.62, 0.3))
    hand += S.arcs(S.line(S.ANSWERS, 32, 0.40), (32, 47, 0.75, 0.85, 0.85, 0.5), (47, 53, 1.0, 1.15, 0.9, 0.4), (53, 56, 0.86, 0.86, 0.7, 0.1),
            (56, 65, 0.9, 0.85, 0.7, 0.3))
    left = S.arcs(S.line(S.LEFT, 0, 0.36), *[(4 * b, 4 * b + 4, 1.1, 0.85, 0.7, 0.5) for b in range(16)])
    d.add('kantele', I.kantele(s.n, s.play(rolled(hand + left, r), r, 0.007, 0.0), r, 0.22, long=8.5),
              -19, [('low', 75, -8, 0.7), ('peak', 300, -1.5, 0.8), ('high', 3000, 3, 0.7)], -7, -15)
    low = S.arcs(S.line(S.LOW, 32, 0.46, 0, 1.0), (31, 39, 0.75, 1.0, 0.8, 0.35), (39, 47, 0.9, 1.1, 0.8, 0.35), (48, 65, 0.95, 0.95, 0.55, 0.3))
    for x in low:
        x[4].setdefault('rise', 0.16)
        x[4].setdefault('fall', 0.22)
        x[4].setdefault('swell', 0.3)
    d.add('low string', I.strings(s.n, s.play(low, r, 0.006, 0.02), r, 'cello', 1, 0.22, 0.0), -23.5, [('low', 120, -1, 0.7), ('high', 2500, 3, 0.7)], -7, -16)
    return d.mixed()


TUNES['music_title'] = TITLE, S.line(S.MORNING, 0, 0.5, 0, 1.0) + S.line(S.ANSWERS, 32) + S.line(S.LOW, 32, 0.5, 0, 1.0)


# ---------------------------------------------------------------- the final

FINAL = Stand('final', 116, 16)


@layer('music_final_1', FINAL, -23.2, -7.7)
def final_1(s, say):
    """Night. The stand treads in step, the big drum beats like a heart, long, long, short; the lyre sighs at the end of every bar."""
    r = seeded('final 1')
    d = Desk(s, say)
    chords = S.bars(S.FINAL, True)
    d.add('lyre', I.lyre(s.n, s.play(S.tread(chords, r, S.NIGHT), r, 0.005, 0.02), r, 1.6),
              -25, [('peak', 430, -10, 0.55), ('low', 100, -2, 0.7), ('high', 1300, 9, 0.7)], -12, -26)
    b = I.Bench(r, 12)
    boots, claps, heart, fr = [], [], [], []
    for k in range(16):
        end8 = k % 8 == 7
        boots += [(k, 0, 0.9), (k, 2, 0.4), (k, 4, 0.75), (k, 6, 0.42)] + ([(k, 7, 0.5)] if k % 4 == 3 else [])
        claps += [(k, 6, 0.8)] if not end8 else [(k, 4, 0.5), (k, 5, 0.6), (k, 6, 0.8), (k, 7, 0.7)]
        if k in (2, 5, 9, 12):
            claps += [(k, 2, 0.4)]
        heart += [(k, 0, 0.92), (k, 3, 0.55), (k, 4, 0.74)] + ([(k, 6, 0.5, 1), (k, 7, 0.6, 1)] if end8 else [])
        three = [(1, 0.26, 1), (1.5, 0.34, 1), (2, 0.5, 2), (3.5, 0.24, 1), (4.5, 0.3, 1), (5, 0.38, 1), (5.5, 0.24, 1), (6, 0.56, 2), (7, 0.3, 1), (7.5, 0.4, 1)]
        if k % 2:
            three = [(0.5, 0.22, 1), (1, 0.3, 1), (2, 0.5, 2), (2.5, 0.26, 1), (3, 0.36, 1), (4.5, 0.32, 1), (5, 0.24, 1), (5.5, 0.38, 1), (6, 0.56, 2),
                    (6.5, 0.24, 1), (7.5, 0.36, 1)]
        if k in (3, 6, 10):
            three = [(1.5, 0.3, 1), (2, 0.5, 2), (3, 0.3, 1), (5, 0.4, 1), (6, 0.56, 2), (7, 0.42, 1)]
        if end8:
            three = [(1, 0.3, 1), (2, 0.5, 2), (3, 0.4, 1)] + [(4 + i / 2, 0.36 + 0.05 * i, 2 if i % 3 == 0 else 1) for i in range(8)]
        fr += [(k, e, v, kind) for e, v, kind in three]
    d.add('boots', b.stamp(s.n, s.hits(boots, r)), -25.5, [('peak', 420, -9, 0.6), ('low', 60, -2, 0.7), ('high', 2500, 2, 0.7)], -10, -22)
    d.add('mittens', b.clap(s.n, s.hits(claps, r)), -29, [('low', 700, -12, 0.7), ('peak', 1900, 4, 0.7)], -8, -19)
    d.add('heart', I.beat(s.n, s.hits(heart, r), r, felt), -28, [('low', 65, -4, 0.7), ('peak', 330, -6, 0.6)], -13, -22, 7)
    d.add('frame drum', I.beat(s.n, s.hits(fr, r), r, frame), -28, [('peak', 400, -9, 0.6), ('high', 2500, 4, 0.7)], -11, -26)
    return eq(d.mixed(), ('peak', 420, -4.5, 0.5))


@layer('music_final_2', FINAL, -21.2, -9.7)
def final_2(s, say):
    """The low strings dig: every bar starts high and goes down, and the bass walks down its staircase under them."""
    r = seeded('final 2')
    d = Desk(s, say)
    chords = S.bars(S.FINAL, True)
    order = [0, 1, 0, 2, 0, 1, 2, 1, 0, 1, 2, 0, 1, 2, 0, 2]
    fig = S.arcs(S.figure(chords, S.DIG, order, S.NIGHT, 43, {7, 13, 15}), (0, 16, 0.86, 1.0, 0.92, 0.7), (16, 32, 0.92, 1.05, 1.0, 0.9),
            (32, 48, 0.88, 1.05, 1.0, 0.8), (48, 64, 1.0, 1.1, 1.08, 0.9))
    d.add('low strings', I.strings(s.n, s.play(fig, r, 0.004, 0.02), r, 'cello', 3, 0.16, 0.36),
              -21.8, [('low', 120, -2, 0.7), ('peak', 300, -1.5, 0.9), ('peak', 1400, 2, 0.8), ('high', 2300, 6, 0.7)], -11, -24)
    d.add('bass', I.strings(s.n, s.play(S.drones(chords, 0, 0.75), r, 0.006, 0.05), r, 'bass', 2, 0.06, 0.1),
              -25, [('peak', 110, 1.5, 0.7), ('high', 1500, 3, 0.7)], -16, -30)
    hand = S.arcs(S.strums(chords, r, S.FIST, [0, 1, 0, 2, 0, 1, 0, 2, 0, 1, 0, 2, 1, 0, 1, 2], S.NIGHT, False, s.q, {7, 13, 15}), (0, 32, 0.85, 1.0, 1.0, 0.8),
            (32, 64, 0.9, 1.15, 1.1, 0.8))
    d.add('kantele', I.kantele(s.n, s.play(hand, r, 0.001, 0.0), r, 0.08), -26.5, [('low', 260, -5, 0.7), ('high', 2400, 3, 0.7)], -9, -21)
    big, run = [], []
    for k in range(16):
        big += [(k, 0, 0.95), (k, 3, 0.6), (k, 4, 0.72), (k, 6.5, 0.42, 1), (k, 7, 0.55, 1)]
        if k % 4 == 3:
            big += [(k, 5, 0.5, 1), (k, 6, 0.6, 1), (k, 7.5, 0.66, 1)]
        up = 0.88 + 0.28 * (k % 8) / 7
        for j in range(16):
            v = {4: 0.6, 12: 0.64}.get(j, 0.36 if j % 4 == 2 else 0.22)
            if j in (0, 6, 8) or (k % 2 and j == 9):
                continue
            run.append((k, j / 2, v * up, 1 if v < 0.5 else 2))
    d.add('big drum', I.beat(s.n, s.hits(big, r), r, felt), -23, [('low', 65, -4, 0.7), ('peak', 330, -3, 0.7)], -12, -21, 6)
    d.add('frame drum', I.beat(s.n, s.hits(run, r, 0.003), r, frame), -29.5, [('low', 200, -3, 0.7)], -10, -25)
    return d.mixed()


def dark_fifths(notes):
    """The second horn of the final: a fifth below, but never the false one."""
    down = {1: 4, 10: 5}                                                             # under C sharp an A, under B flat an F
    return [[a, ln, m - down.get(m % 12, 7) if m % 12 != 4 else m - 7, v * 0.92, dict(o)] for a, ln, m, v, o in notes]


def final_tune():
    first = S.arcs(S.line(S.FALL, 0, 0.78, 0, 1.0), (-1, 7, 0.9, 1.04, 0.86, 0.3), (7, 15, 0.9, 1.04, 0.9, 0.3), (15, 32, 0.95, 1.12, 0.95, 0.6))
    second = S.arcs(S.line(S.STRIFE, 32, 0.8, 0, 1.0), (31, 47, 0.9, 1.05, 0.88, 0.5), (47, 63, 0.92, 1.15, 1.2, 0.9))
    return first, second


TUNES['music_final_3'] = FINAL, sum(final_tune(), [])


@layer('music_final_3', FINAL, -19.0, -7.9)
def final_3(s, say):
    """The theme turned around: it falls instead of climbing, each time one step deeper. In the last four bars it fights back up."""
    r = seeded('final 3')
    d = Desk(s, say)
    first, second = final_tune()
    tune = first + second
    d.add('horns', I.horns(s.n, s.play(tune, r, 0.004, 0.04, 0, 0.15), r, 3, -0.12, 0.35, 1.0), -20, [('low', 200, -2, 0.7), ('high', 2200, 5, 0.7)], -9, -17)
    d.add('low horn', I.horns(s.n, s.play(dark_fifths(second), r, 0.005, 0.04, 0, 0.15), r, 2, 0.25, 0.2, 1.1),
              -24.5, [('low', 160, -2, 0.7), ('high', 2000, 2, 0.7)], -9, -18)
    d.add('fiddles', I.strings(s.n, s.play([[a, ln, m + 12, v, o] for a, ln, m, v, o in S.krill(tune, 32, S.NIGHT)], r, 0.005, 0.02, 0.003, 0.09), r, 'fiddle', 4, -0.05, 0.6),
              -21.8, [('low', 280, -2, 0.7), ('high', 2800, 6, 0.7)], -8, -20)
    d.add('cellos', I.strings(s.n, s.play([list(x) for x in tune], r, 0.005, 0.02, 0.004), r, 'cello', 3, 0.3, 0.3),
              -23, [('peak', 1300, 2, 0.8), ('high', 2500, 3, 0.7)], -10, -24)
    land = [0, 2, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14, 15]
    big = [(k, 0, 0.95) for k in land] + [(k, 4, 0.6) for k in (7, 12, 13, 14, 15)] + [(k, 5 + i / 2, 0.38 + 0.07 * i, 1) for k in (7, 11, 15) for i in range(6)]
    d.add('second drum', I.beat(s.n, s.hits(big, r), r, tall), -24, [('peak', 330, -3, 0.7)], -11, -19, 7)
    iron = [(k, 0, 0.8, i % 3, i % 2) for i, k in enumerate(land)] + [(k, 4, 0.45, (i + 1) % 3, 1) for i,
            k in enumerate(land)] + [(k, e, 0.4, (i + e) % 3, 0) for i, k in enumerate(land) for e in (2, 6) if k > 7]
    d.add('iron', I.irons(s.n, s.hits(iron, r), r, (1.25, 1.0, 1.5), 1.3), -28.5, [('high', 5000, -2, 0.7)], -9, -19)
    b = I.Bench(r, 12)
    d.add('stand', b.stamp(s.n, s.hits([(k, 0, 0.9) for k in land] + [(k, 4, 0.6) for k in land], r)) + 0.8 * b.clap(s.n,
              s.hits([(k, 0, 0.7) for k in land] + [(k, 6, 0.7) for k in land], r)),
          -27.5, [('peak', 420, -3, 0.7)], -9, -19)
    return d.mixed()


# ---------------------------------------------------------------- the end

END = Stand('end', 96, 14, tempo=[(0, 95), (8, 99), (26, 103), (31, 99), (34, 97), (37, 90), (40, 80), (44, 76), (48, 72), (51, 60), (56, 60)])
END.zero, END_SEC = LEAD - END.q - 0.8, 40.0                # where the file begins (a moment of silence first, the game needs it to fade in), and how long it is
TUNES['music_end'] = END, S.line(S.WHOLE, 0, 0.6, 0, 1.0) + S.line(S.MITTS, 43, 0.46, 0, 1.0)


def end(say=None):
    """The theme complete for the first time. One begins, with every step of the climb somebody joins in, on the sixth step it turns
    to major and everybody is there; the last chord comes back from the mountains, and the kantele alone finishes it."""
    r = seeded('end')
    s = END
    d = Desk(s, say)
    whole = S.arcs(S.line(S.WHOLE, 0, 0.6, 0, 1.0), (-1, 7, 0.85, 1.0, 0.85, 0.3), (7, 15, 0.92, 1.08, 0.92, 0.3), (15, 27, 1.05, 1.25, 1.3, 0.9),
            (27, 32, 1.35, 1.5, 1.3, 0.4), (32, 40, 1.25, 1.3, 1.35, 0.8))
    since = lambda beat, notes: [[a, ln, m, v, dict(o)] for a, ln, m, v, o in notes if a >= beat - 1e-6]
    chords, scales = S.bars(S.HOME), [S.SCALE] * 7 + [S.BRIGHT] * 3

    # the kantele, from the first note to the last
    hand = [[a, ln, m, min(0.85, v), {}] for a, ln, m, v, o in whole] + S.line(S.UNDER, 0, 0.5)
    hand += [[36 + 0.02 * i, 3, m, 0.62, {}] for i, m in enumerate((74, 78, 81))]
    d.add('kantele', I.kantele(s.n, s.play(rolled(hand, r, 0.03), r, 0.006, 0.0), r, 0.18, long=6.5),
              -21, [('low', 75, -8, 0.7), ('peak', 300, -1.5, 0.8), ('high', 2500, 4, 0.7)], -9, -20)
    hand = S.arcs(S.strums(chords, r, S.HAND, [None] * 4 + [0, 1, 2, 1, 0, None], scales, True, s.q), (16, 36, 0.8, 1.15, 1.1, 0.7))
    d.add('strings struck', I.kantele(s.n, s.play(hand, r, 0.001, 0.0), r, 0.1), -26.5, [('low', 260, -5, 0.7), ('high', 2600, 4, 0.7)], -9, -21)
    alone = S.arcs(S.line(S.MITTS, 43, 0.46, 0, 1.0), (41, 55, 1.0, 1.05, 0.9, 0.2)) + S.line(S.MITTS_LOW, 43, 0.36)
    d.add('kantele alone', I.kantele(s.n, s.play(rolled(alone, r, 0.07), r, 0.006, 0.0), r, 0.26, long=9.5),
              -23, [('low', 75, -8, 0.7), ('peak', 300, -1.5, 0.8), ('high', 3000, 3, 0.7)], -7, -14)

    # who joins when: cellos on the second step, horns on the third, fiddles and the second horn on the fourth, and then the house
    low = [[a, ln, m - 12, v, o] for a, ln, m, v, o in since(7, whole)]
    d.add('cellos', I.strings(s.n, s.play(low, r, 0.005, 0.02, 0.003), r, 'cello', 3, 0.28, 0.3), -22.5, [('peak', 1300, 2, 0.8), ('high', 2500, 4, 0.7)], -10, -22)
    d.add('horns', I.horns(s.n, s.play(since(15, whole), r, 0.004, 0.04, 0, 0.16), r, 3, -0.12, 0.35, 0.8), -20.5, [('low', 260, -2, 0.7), ('high', 2600, 3, 0.7)], -9, -17)
    d.add('second horn', I.horns(s.n, s.play(S.arcs(S.line(S.BESIDE, 16, 0.7), (16, 28, 0.9, 1.15, 1.15, 1.0), (28, 40, 1.25, 1.2, 1.25, 0.5)), r, 0.005, 0.04, 0, 0.16), r, 2, 0.25, 0.2, 0.9),
              -23, [('low', 200, -2, 0.7)], -9, -18)
    high = S.krill(since(19, whole)[:-8], 19) + since(19, whole)[-8:]
    d.add('fiddles', I.strings(s.n, s.play(high, r, 0.005, 0.02, 0.003, 0.10), r, 'fiddle', 4, -0.05, 0.6), -21.5, [('low', 280, -2, 0.7), ('high', 3000, 4, 0.7)], -8, -19)
    up = [[a, ln, m + 12, v * 0.8, o] for a, ln, m, v, o in since(27, whole)]
    d.add('fiddles above', I.strings(s.n, s.play(up, r, 0.005, 0.02, 0.003), r, 'fiddle', 3, 0.1, 0.5), -26.5, [('low', 500, -2, 0.7), ('high', 4000, 2, 0.7)], -7, -18)
    fig = S.arcs(S.figure(chords, S.ROLL, [None, None, None, 0, 1, 2, 1, 0, 2, None], scales), (12, 28, 0.7, 1.0, 1.05, 0.9), (28, 40, 1.1, 1.1, 1.0, 0.5))
    fig += [[36, 3.6, m, 0.85, {'swell': 0.3}] for m in (50,)]
    d.add('low strings', I.strings(s.n, s.play(fig, r, 0.004, 0.02), r, 'cello', 3, 0.1, 0.4),
              -24, [('low', 130, -1.5, 0.7), ('peak', 1500, 2, 0.8), ('high', 2300, 5, 0.7)], -11, -24)
    base = [x for x in S.drones(chords, 0, 0.7) if x[0] >= 8 - 1e-6]
    base[-1][1] = 3.6
    d.add('bass', I.strings(s.n, s.play(S.arcs(base, (8, 40, 0.75, 1.1, 1.2, 0.7)), r, 0.006, 0.05), r, 'bass', 2, 0.05, 0.1),
              -24.5, [('peak', 85, 1.5, 0.8), ('high', 1800, 2, 0.7)], -15, -28)

    b = I.Bench(r, 14)
    boots, claps, fr, big, iron = [], [], [], [], []
    for k in range(9):
        g = [0.35, 0.4, 0.55, 0.65, 0.8, 0.85, 0.95, 1.0, 1.0][k]
        boots += [(k, 0, 0.85 * g), (k, 4, 0.7 * g)]
        if k > 1:
            claps += [(k, 2, 0.7 * g), (k, 6, 0.85 * g)] + ([(k, 7, 0.45 * g)] if k % 2 else [])
            fr += [(k, e, v * g, kind) for e, v, kind in ((0, 0.8, 0), (1.5, 0.34, 1), (2, 0.3, 1), (3, 0.7, 0), (4.5, 0.36, 1), (5, 0.3, 1), (6, 0.6, 2),
                    (7, 0.44, 1), (7.5, 0.3, 1))]
        if k > 3:
            big += [(k, 0, 0.95 * g), (k, 3, 0.6 * g), (k, 6, 0.72 * g)]
            iron += [(k, 0, 0.8 * g, k % 3, k % 2), (k, 3, 0.4 * g, (k + 1) % 3, 1), (k, 6, 0.5 * g, (k + 2) % 3, 0)]
    big += [(6, 7 + i / 3, 0.5 + 0.1 * i, 1) for i in range(3)] + [(8, 4 + i / 2, 0.4 + 0.06 * i, 1) for i in range(8)] + [(9, 0, 1.0)]
    boots += [(9, 0, 1.0)]
    claps += [(9, 0, 1.0)]
    fr += [(9, 0, 0.9, 0)]
    iron += [(9, i / 2.0, (0.95 if i == 0 else 0.62 - 0.06 * i), j, (i + j) % 2) for i in range(8) for j in range(3)]              # everybody shakes his bell on the last chord
    d.add('boots', b.stamp(s.n, s.hits(boots, r)), -26, [('peak', 420, -5, 0.6), ('low', 60, -2, 0.7)], -10, -20)
    d.add('mittens', b.clap(s.n, s.hits(claps, r)), -28, [('low', 500, -8, 0.7), ('peak', 1900, 3, 0.7)], -8, -18)
    d.add('frame drum', I.beat(s.n, s.hits(fr, r), r, frame), -27.5, [('peak', 400, -4, 0.6), ('high', 3000, 2, 0.7)], -11, -24)
    d.add('big drum', I.beat(s.n, s.hits(big, r), r, felt), -23.5, [('low', 65, -4, 0.7), ('peak', 330, -3, 0.7)], -11, -19, 7)
    d.add('iron', I.irons(s.n, s.hits(iron, r), r, (1.0, 0.8, 1.25, 0.9)), -29, [('high', 6000, -2, 0.7)], -9, -19)
    # the last big chord goes out over the valley and comes back
    b0, b1, b2 = (N(s.sec(b)) for b in (34, 37, 41))
    d.far *= np.interp(np.arange(s.n), [b0, b1, b2, b2 + N(0.3)], [1, 3.2, 3.2, 1])[:, None]
    y = d.mixed()
    y = y[N(s.zero):]
    y = squash(y * db(-17 - gated(y)), -14, 1.5, 0.02, 0.25)
    y = dsp.sat(y, 1.08)
    y = y * db(-17 - gated(y))
    y = limit(y, db(-1.2), 0.003, 0.12)
    y = dsp.fade(y[:N(END_SEC)], 0.002, 2.6)
    dsp.save('music_end', y, 128)
    p = [-0.691 + 10 * np.log10((kweight(y[i:i + N(2.5)]) ** 2).sum(1).mean() + 1e-12) for i in range(0, len(y) - N(1), N(2.5))]
    return f'music_end {len(y) / SR:.2f}s, {gated(y):.1f} LUFS, peak {20 * np.log10(np.abs(y).max()):.1f} dBFS; every 2.5 s ' + ' '.join(f'{v:.0f}' for v in p)


book.MUSIC['music_end'] = dict(fn=end, sec=END_SEC, level=-17.0, ceil=-1.2, loops=False)


if __name__ == '__main__':
    import music                                                                        # the copy that has signed in
    for w in sys.argv[1:]:
        for name in [n for n in book.MUSIC if n.startswith('music_' + w)]:
            print(book.MUSIC[name]['fn'](print), flush=True)
