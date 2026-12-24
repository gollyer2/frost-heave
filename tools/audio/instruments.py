"""The village band. Everything here can be carried up a mountain: a kantele, a low lyre for the pulse, bowed strings, skins
with felt and fingers, boots on planks, mittens, sheet iron, birch bark. All of it is calculated: strings as the modes of a
stiff wire, bows as a string that sticks and slips, boxes as a crowd of small resonances.

A melody is a list of notes (start, end, midi, strength 0..1, options), times in seconds. A stroke is (at, strength, ...).
"""
import dsp  # before numpy: it keeps every process to one thread
import numpy as np

from dsp import N, SR, T, TAU, contact, drift, hit_env, hp, lp, modal, note, pan, place, resonate, room, seeded, signal, svf, white
from kernels import _fiddle
from materials import Cowbell, birch, call, mitten_clap, stand_modes

# ---------------------------------------------------------------- boxes

BOXES = {'kantele': 0.80, 'low': 0.42, 'fiddle': 1.0, 'cello': 0.44, 'bass': 0.29}
_boxes = {}


def box(kind, which=0):
    """A hollow piece of wood: a few strong low resonances, then dozens of narrow ones. A note that slides or trembles moves its
    overtones across them, which is most of what makes a string sound alive."""
    key = kind, which
    if key in _boxes:
        return _boxes[key]
    s = BOXES[kind]
    r = seeded(f'box {kind} {which}')
    plucked = kind in ('kantele', 'low')
    f, a, q = [270, 390, 455, 560, 705], [0.8, 0.45, 0.72, 0.7, 0.55], [15, 20, 24, 26, 28]
    x, up = 790.0, s ** -0.62                                          # a big box is lower, but its bridge is not so much lower
    while x < 11000 * up:
        f.append(x)
        hill = (0.5 if plucked else 1.3) * np.exp(-0.5 * (np.log(x / (2300 * up)) / 0.34) ** 2)
        a.append((0.78 + hill) / (1 + (x / (5000 * up)) ** 2.6) * r.uniform(0.45, 1.3))
        q.append(r.uniform(20, 44))
        x += r.uniform(50, 160) * (1 + x / 6000)
    f = np.array(f) * s * r.uniform(0.985, 1.015, len(f))
    n = N(0.10 / s ** 0.5)
    t = T(n)
    ir = np.zeros(n)
    for fm, am, qm in zip(f, a, q):
        ir += am * fm / (500 * s) * np.exp(-np.pi * fm / qm * t) * np.sin(TAU * fm * t + r.uniform(-0.5, 0.5))
    ir *= 0.5 + 0.5 * np.cos(np.pi * np.arange(n) / n)
    m = np.abs(np.fft.rfft(ir, 1 << 15))
    fr = np.fft.rfftfreq(1 << 15, 1 / SR)
    ir /= np.sqrt(np.mean(m[(fr > 200 * s) & (fr < 4000)] ** 2))
    d = np.zeros(n)
    d[0] = 1.0
    ir = (0.55 if plucked else 0.8) * ir + (0.8 if plucked else 0.42) * lp(d, 7000, 1)
    _boxes[key] = ir
    return ir


def through(x, kind):
    """Both ears hear the same box from a slightly different place."""
    x = x if x.ndim == 2 else np.stack([x, x], 1)
    return np.stack([signal.oaconvolve(x[:, c], box(kind, c))[:len(x)] for c in range(2)], 1)


# ---------------------------------------------------------------- plucked wire

def wire(f0, v, r, t60=5.5, pos=0.17, flesh=1.0, stiff=1.1e-4, lazy=0.38, sec=None):
    """One steel string, pulled aside by a fingertip and let go. It swings in two directions that die at different speeds and
    are not quite in tune with each other: first a bright start, then the slow part that hangs in the air. Mono."""
    k = np.arange(1, 46)
    f = k * f0 * np.sqrt(1 + stiff * k * k)
    k, f = k[f < 13000], f[f < 13000]
    a = np.sin(np.pi * k * pos) / k ** 0.95 * np.exp(-(f / ((3000 + 6000 * v) * flesh)) ** 1.25)
    a = a / np.sqrt((a ** 2).sum()) * r.uniform(0.85, 1.15, len(k))
    t = t60 / (1 + (f / 2300) ** 1.25) * r.uniform(0.8, 1.15, len(k))
    beat = r.uniform(0.12, 0.42) * np.sqrt(k) * r.choice([-1, 1])
    n = N(sec or min(t60 * 1.15, 9.0))
    y = modal(n, np.concatenate([f, f + beat]), np.concatenate([a, a * lazy]), np.concatenate([t * 0.5, t * 1.15]), phase=np.pi / 2, attack=0.0006)
    return y


def touch(r, v, low=False):
    """The finger itself: skin and a little nail leaving the wire, and the knock it gives the box. Both lie 25 to 30 dB under the
    string. Nobody notices them, but without them a harp sounds like a machine."""
    n = N(0.06)
    skin = lp(hp(white(n, r), 1300, 1), 5200, 1) * hit_env(n, 0.0008, 0.0035)
    knock = contact(n, 2.2 if low else 1.4, r, 0.4)
    a, b = (1.0, 29.0) if low else (0.55, 20.0)
    return a * v * r.uniform(0.6, 1.5) * skin / np.abs(skin).max() + b * v * r.uniform(0.7, 1.3) * knock


def damp(y, at, tau=0.05):
    """A hand laid on the string."""
    i = min(N(at), len(y))
    y[i:] *= np.exp(-np.arange(len(y) - i) / (tau * SR))
    return y[:min(len(y), i + N(tau * 9))]


OPEN = ('D3', 'A3', 'D4', 'E4', 'F4', 'G4', 'A4', 'B4', 'C5', 'D5', 'E5')
_halo = {}


def halo(strings=OPEN):
    """The other strings hang open and answer whatever is played: the bloom of a kantele."""
    if strings not in _halo:
        r = seeded('halo')
        n = N(3.2)
        y = np.zeros((n, 2))
        for s in strings:
            f = note(s) * np.array([1, 2.0004, 3.0012, 4.003]) * 2 ** (r.normal(0, 1.5) / 1200)
            for c in range(2):
                y[:, c] += modal(n, f * r.uniform(0.9997, 1.0003, 4), np.array([1, 0.6, 0.35, 0.2]) * r.uniform(0.6, 1.2, 4), np.array([3.4, 2.6, 1.9, 1.3]), r,
                        attack=0.004)
        _halo[strings] = y / np.sqrt((np.abs(np.fft.rfft(y[:, 0])) ** 2).max())
    return _halo[strings]


def kantele(n, notes, r, bloom=0.16, strings=OPEN, long=5.6):
    """Low strings nearer the player's left. Nothing is damped unless a note says so: {'stop': seconds}."""
    dry = np.zeros((n, 2))
    for a, b, m, v, *o in notes:
        o = o[0] if o else {}
        f0 = note(m) * 2 ** (r.normal(0, 1.2) / 1200)
        t60 = float(np.clip(long * (294 / f0) ** 0.55, 1.2, 12.0))
        y = wire(f0, v, r, t60, r.uniform(0.13, 0.21), r.uniform(0.85, 1.1), sec=o['stop'] + 0.5 if o.get('stop') else None)
        if o.get('stop'):
            y = damp(y, o['stop'])
        p = float(np.clip((m - 64) / 26, -0.6, 0.6)) * 0.6
        g = v ** 1.3 * (294 / f0) ** 0.12
        place(dry, y * g, a, 1.0, p)
        place(dry, touch(r, v) * g, a - 0.002, 1.0, p)
    y = through(dry, 'kantele')
    if bloom:
        h = halo(strings)
        y = y + bloom * np.stack([signal.oaconvolve(y[:, c], h[:, c])[:n] for c in range(2)], 1)
    return y


def lyre(n, notes, r, t60=1.7):
    """The low pulse: a long thick wire on a hollow log, plucked with a horn plectrum and stopped by the next stroke."""
    dry = np.zeros((n, 2))
    for i, (a, b, m, v, *o) in enumerate(notes):
        f0 = note(m) * 2 ** (r.normal(0, 1.5) / 1200)
        y = wire(f0, v, r, t60 * (110 / f0) ** 0.3, r.uniform(0.17, 0.24), 0.95, 0.7e-4, 0.3, 2.4)
        place(dry, damp(y, b - a, 0.06) * v ** 1.2, a, 1.0, 0.05)
        place(dry, touch(r, v, True) * v, a - 0.001, 0.8, 0.05)
    return through(dry, 'low')


# ---------------------------------------------------------------- bowed

# box, dullness of the strings from low to high (Hz, pole of their losses), place of the bow, vibrato in cents, breath of the hair,
# and by how many cents a bow of this weight pulls the note up (measured), which the finger then takes back.
# A low string has to be thick and lazy: on a thin one the bow slips several times per swing and it whistles instead of singing.
BOWED = {
    'fiddle': ('fiddle', ((196, 0.70), (294, 0.60), (440, 0.50), (660, 0.44), (900, 0.40)), 0.095, 11, 0.030, 6.4),
    'cello': ('cello', ((65, 0.87), (98, 0.86), (147, 0.80), (220, 0.72), (330, 0.64), (500, 0.56)), 0.092, 9, 0.026, 4.4),
    'bass': ('bass', ((49, 0.88), (110, 0.86), (165, 0.80)), 0.090, 4, 0.022, 4.2),
}


def bow(n, notes, r, kind='cello', cents=0.0, late=0.0, vib=1.0, press=0.96):
    """One player and one string, bowed without a break: the finger moves, the bow turns round, the string never starts from
    nothing twice in the same way. notes: (start, end, midi, strength, {'slur': 1, 'short': 1, 'swell': x, 'rise': s, 'fall': s}).
    A string only holds its note while weight and speed of the bow fit together, so those two stay in step, and how loud and how
    bright it is comes on top. Mono."""
    _, dull, beta, depth, hair, sharp = BOWED[kind]
    t = T(n)
    f = np.full(n, float(note(notes[0][2])))
    vb = np.zeros(n)
    sl = np.full(n, 5 - 4 * press)
    trem, loud = np.zeros(n), np.zeros(n)
    way, prev = 1.0, None
    for i, (a, b, m, v, *o) in enumerate(notes):
        o = o[0] if o else {}
        a, b = a + late + r.normal(0, 0.003), b + late
        hz = note(m)
        i0, i1 = max(0, N(a)), min(n, N(b))
        if i1 <= i0:
            continue
        # the finger: a quick slide from the last note, longer under a slur
        glide = 0.028 if o.get('slur') else 0.012
        frm = prev if prev and o.get('slur') else hz * 2 ** (-r.uniform(5, 22) / 1200)
        g = N(glide) + 1
        u = np.clip((t[i0:i0 + g] - a) / glide, 0, 1)
        f[i0:i0 + g] = frm * (hz / frm) ** (u * u * (3 - 2 * u))
        f[i0 + g:] = hz
        prev = hz
        if not o.get('slur'):
            way = -way
        k = i1 - i0
        x = np.arange(k) / SR
        end = k / SR
        if o.get('short'):
            e = np.minimum(x / 0.010, 1) * (0.35 + 0.65 * np.exp(-x / 0.06)) * np.clip((end - x) / 0.03, 0, 1)
            sl[i0:i1] = 5 - 4 * np.clip(press + 0.08 * np.exp(-x / 0.03), 0.2, 0.99)
        else:
            rise = o.get('rise', 0.05 + 0.05 * (1 - v))
            tied = i + 1 < len(notes) and len(notes[i + 1]) > 4 and notes[i + 1][4].get('slur')
            e = np.minimum(x / rise, 1) if not o.get('slur') else np.ones(k)
            e = np.sin(np.pi / 2 * e) * (1 + o.get('swell', 0.16) * np.sin(np.pi * np.clip(x / end, 0, 1)) + 0.25 * np.exp(-x / 0.07) * (0 if o.get('slur') else v))
            if not tied:
                e = e * np.sin(np.pi / 2 * np.clip((end - x) / o.get('fall', 0.055), 0, 1))
            sl[i0:i1] = 5 - 4 * np.clip(press + 0.06 * np.exp(-x / 0.05), 0.2, 0.99)
            trem[i0:i1] = np.clip((x - 0.16) / 0.35, 0, 1) * np.clip((end - x) / 0.08, 0, 1)
        vb[i0:i1] = way * e * 0.075
        loud[i0:] = v
    rate = 5.1 + 0.35 * drift(n, r, 0.7)
    wave = np.sin(TAU * np.cumsum(rate) / SR + r.uniform(0, TAU))
    c = cents - sharp + vib * depth * trem * wave * (1 + 0.25 * drift(n, r, 1.1)) + 2.2 * drift(n, r, 1.9)
    vb = lp(vb, 70, 1) * (1 + hair * lp(white(n, r), 7000, 1) + 0.05 * drift(n, r, 7))
    pole = np.interp(np.log(f), *(np.log([a for a, _ in dull]), [b for _, b in dull]))
    x = _fiddle(f * 2 ** (c / 1200), vb, sl, beta * r.uniform(0.95, 1.05), pole, 0.975, lead_of(pole))
    loud = lp(loud, 14, 1)
    x = svf(x, 900 + 7600 * loud ** 1.2 * (1 if kind != 'bass' else 0.45), 0.6)                # a harder bow is a brighter one
    return hp(x, 32, 2) * loud ** 1.25


def lead_of(pole):
    """How much of a round trip the losses take: the delay of the one-pole filter and of the loop itself, in samples."""
    return pole / (1 - pole)


def tuned(r, players, cents):
    """Everybody a little off, but the section as a whole has tuned before it began."""
    c = r.normal(0, cents, players)
    return c - c.mean()


def strings(n, notes, r, kind='cello', players=3, seat=0.0, wide=0.3, vib=1.0, press=0.96, loose=0.006):
    """A few players who do not quite agree. Stereo, through their boxes."""
    out, off = np.zeros((n, 2)), tuned(r, players, 3.5)
    for p in range(players):
        x = bow(n, notes, r, kind, off[p], 0.0 if p == 0 else abs(r.normal(0, loose)), vib * r.uniform(0.8, 1.2), press + r.uniform(-0.02, 0.02))
        q = seat + (wide * (p / (players - 1) * 2 - 1) if players > 1 else 0)
        out += pan(signal.oaconvolve(x, box(BOWED[kind][0], p % 4))[:n], q)
    return out / np.sqrt(players)


# ---------------------------------------------------------------- birch bark horns

def horns(n, notes, r, players=2, seat=0.0, wide=0.35, rough=0.8, body=1.0, air=0.03, loose=0.008):
    """Tied notes are slurred; the others are only touched with the tongue, the breath goes on behind it. Where there is a real
    gap he takes a new one, every player for himself."""
    out, off = np.zeros((n, 2)), tuned(r, players, 5.0)
    for p in range(players):
        late = 0.0 if p == 0 else abs(r.normal(0, loose))
        f, e = np.full(n, float(note(notes[0][2]))), np.zeros(n)
        ph = [[max(0.0, a + late), note(m), b + late, v, (o[0] if o else {}).get('swell', 0.1)] for a, b, m, v, *o in notes]
        tongue = []
        for one, two in zip(ph, ph[1:]):
            if two[0] - one[2] < 0.09:
                if two[0] - one[2] > 0.012:
                    tongue.append(two[0])
                one[2] = two[0]
        while ph:                                                                            # breath by breath
            k = next((i for i in range(1, len(ph)) if ph[i][0] - ph[i - 1][2] > 0.012), len(ph))
            one, ph = ph[:k], ph[k:]
            i0, i1 = N(one[0][0] - 0.01), min(n, N(one[-1][2] + 0.15))
            f[i0:i1], e[i0:i1] = call(i1 - i0, [(a - i0 / SR, hz, b - i0 / SR, v, s) for a, hz, b, v, s in one])
            f[i1:] = f[i1 - 1]
        for at in tongue:
            w = np.arange(-N(0.05), N(0.12)) / SR
            i = N(at) + np.arange(-N(0.05), N(0.12))
            q = (i >= 0) & (i < n)
            e[i[q]] *= (1 - 0.78 * np.exp(-(w / np.where(w < 0, 0.013, 0.021)) ** 2) + 0.14 * np.exp(-((w - 0.045) / 0.03) ** 2))[q]
        x = birch(n, r, f, e, body, air, rough, off[p])
        q = seat + (wide * (p / (players - 1) * 2 - 1) if players > 1 else 0)
        out += pan(lp(x, 5200 - 700 * p, 1), q)
    return out / np.sqrt(players)


# ---------------------------------------------------------------- skins

SKIN = np.array([1.0, 1.59, 2.14, 2.30, 2.65, 2.92, 3.16, 3.50, 3.65])


def drum(r, f=74.0, v=0.8, felt=1.0, long=1.0, slap=0.3):
    """A skin over a wooden hoop. felt: 1 a soft beater, 0 the fingertips. It sags in pitch while it rings, and the harder it
    is hit the more of the upper skin speaks."""
    n = N(1.1 * long + 0.25)
    t = T(n)
    ph = TAU * np.cumsum(f * (1 + (0.015 + 0.05 * v) * np.exp(-t / 0.04))) / SR
    y = np.sin(ph) * hit_env(n, 0.0012 + 0.0035 * felt, 0.10 * long * (74 / f) ** 0.4, 0.21 * long * (74 / f) ** 0.4, 0.3)
    a = np.array([0, 0.5, 0.42, 0.2, 0.3, 0.2, 0.18, 0.12, 0.1]) * (0.35 + 0.75 * v) * r.uniform(0.6, 1.25, 9)
    x = contact(n, 1.0 + 3.4 * felt, r, 0.25)
    up = resonate(x, f * SKIN * r.uniform(0.985, 1.015, 9), a, 0.34 * long * (74 / f) ** 0.4 * SKIN ** -0.8)
    y = y + 0.8 * up / (np.abs(up).max() + 1e-9) * 0.5 * (0.5 + 0.6 * v)
    s = lp(hp(white(n, r), 400 + 1100 * (1 - felt), 1), 1500 + 3800 * (1 - felt) * (0.5 + v), 1) * hit_env(n, 0.0006 + 0.002 * felt, 0.006 + 0.008 * felt)
    y = y + slap * (0.3 + v) * s / np.abs(s).max()
    return dsp.sat(y, 1.15)


def beat(n, strokes, r, make, takes=5, seat=0.0):
    """strokes: (at, strength[, kind]). A few takes of every kind of stroke; never the same one twice running."""
    out = np.zeros((n, 2))
    bank, last = {}, {}
    for at, v, *kind in strokes:
        kind = kind[0] if kind else 0
        key = kind, round(v * 4) / 4
        if key not in bank:
            bank[key] = [make(r, max(0.2, key[1]), kind) for _ in range(takes)]
        i = (last.get(key, 0) + 1 + r.integers(0, takes - 1)) % takes
        last[key] = i
        x = bank[key][i]
        place(out, x if x.ndim == 2 else pan(x, seat), at, v ** 1.25 * r.uniform(0.92, 1.08))
    return out


# ---------------------------------------------------------------- people

class Bench:
    """Eight people on one plank bench: they stamp and clap together as well as people in thick boots and mittens can."""

    def __init__(self, r, people=8):
        self.r, self.people = r, people
        f, a, t = stand_modes(r)
        hum = np.array([note(q) for q in ('A1', 'D2', 'F2', 'A2', 'D3', 'F3', 'A3', 'D4')])       # the carpenter had an ear for it: no plank
        low = f < 270                                                                             # hums a note that the band does not play
        f[low] = hum[np.argmin(np.abs(np.log(f[low][:, None] / hum)), 1)] * 2 ** (r.normal(0, 12, low.sum()) / 1200)
        self.modes = f, a, t
        self.seat = np.linspace(-0.7, 0.7, people) + r.uniform(-0.06, 0.06, people)
        self.habit = r.normal(0, 0.006, people)                                          # some are always early, some late
        self.mitts = [[mitten_clap(r, r.uniform(0.8, 1.4), r.uniform(0.85, 1.2)) for _ in range(4)] for _ in range(people)]

    def stamp(self, n, strokes, spread=0.009, heel=0.35):
        """strokes: (at, strength)"""
        r = self.r
        x = np.zeros((2, n + N(0.6)))
        for at, v in strokes:
            for i in range(self.people):
                j = N(max(0.0, at + self.habit[i] + r.normal(0, spread)))
                k = N(0.03)
                f = contact(k, r.uniform(2.8, 4.6), r, 0.3, 0, v * r.uniform(0.7, 1.0)) + contact(k, 0.6, r, 0.5, r.uniform(0.001, 0.006), heel * v)
                w = 0.5 + 0.5 * self.seat[i]
                x[0, j:j + k] += f * (1 - w)
                x[1, j:j + k] += f * w
        f, a, t = self.modes
        y = np.stack([resonate(x[c], f * (1 + 0.004 * c), a, t) for c in range(2)], 1)[:n]
        return hp(y, 42, 1)

    def clap(self, n, strokes, spread=0.010, who=None):
        r = self.r
        y = np.zeros((n, 2))
        for at, v in strokes:
            for i in range(self.people if who is None else who):
                x = self.mitts[i][r.integers(4)]
                place(y, x, at + self.habit[i] + r.normal(0, spread), v * r.uniform(0.6, 1.0), self.seat[i])
        return y


def irons(n, strokes, r, sizes=(1.0, 0.8, 1.25), dull=1.1):
    """Cowbells, one per hand. strokes: (at, strength, which bell, which wall)"""
    out = np.zeros((n, 2))
    for i, s in enumerate(sizes):
        b = Cowbell(r, s, 0.9, dull)
        x = [np.zeros(n), np.zeros(n)]
        for at, v, w, wall in strokes:
            if w == i:
                x[wall] += b.force(n, max(0.0, at), v, 0.7 + 0.4 * v)
        if x[0].any() or x[1].any():
            y = b.ring(x[0], x[1])
            p = np.linspace(-0.5, 0.5, len(sizes))[i] if len(sizes) > 1 else 0
            out += y / np.sqrt(np.mean(b.ring(b.force(N(0.3), 0.0), None) ** 2)) * np.array([min(1, 1 - p), min(1, 1 + p)])
    return out


# ---------------------------------------------------------------- where they sit

_places = {}


def parlour():
    """A low room of logs with a stove in it and the window open."""
    if 'parlour' not in _places:
        r = seeded('parlour')
        early = [(0.0061, 0.20, -0.5, 6500), (0.0083, 0.19, 0.6, 6000), (0.0124, 0.15, -0.8, 5200), (0.0151, 0.14, 0.75, 5000), (0.0217, 0.11, 0.2, 4200),
                (0.0288, 0.09, -0.35, 3600)]
        _places['parlour'] = room(r, [0.75, 0.8, 0.82, 0.8, 0.74, 0.66, 0.5, 0.32, 0.18], 0.95, 0.009, 0.014, -0.8, 0.08, early)
    return _places['parlour']
