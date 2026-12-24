"""What the game is made of: cold snow, padded wool, moving air, lake ice, sheet iron, timber, birch bark, and the places."""
import dsp  # before numpy: it keeps every process to one thread
import numpy as np
from scipy.signal import lfilter

from dsp import (N, SR, T, TAU, bp, contact, convolve, curve, db, drift, eq, grains, hit_env, hp, lp, norm, pan, place, resonate, room, sat,
                 seeded, shaped, st, stick_slip, svf, when, white)


def rms(x):
    return np.sqrt(np.mean(np.square(x))) + 1e-12


def q60(f, q):
    """Decay time (60 dB) of a mode with quality q."""
    return np.asarray(q, float) * 6.908 / (np.pi * np.asarray(f, float))


# ---------------------------------------------------------------- weight

def thump(dur, f0, f1, tf, ta, atk=0.002, drive=1.5, ta2=None, h2=0.0):
    """A body with a falling pitch: the weight under every hit. Mono, peak near 1."""
    n = N(dur)
    t = T(n)
    ph = TAU * np.cumsum(f1 + (f0 - f1) * np.exp(-t / tf)) / SR
    e = hit_env(n, atk, ta, ta2)
    y = np.sin(ph) * e
    if h2:
        y += h2 * np.sin(2 * ph + 0.4) * e ** 1.6
    return sat(y, drive)


def weight(dur, r, f0, f1, tf, ta, drive=1.6, ta2=None, parts=4, spread=0.011):
    """A soft heavy body: not one drum but several lumps landing almost together, each a little different."""
    n = N(dur)
    y = np.zeros((n, 2))
    for i in range(parts):
        k = 1 + (r.uniform(-0.13, 0.15) if i else 0)
        x = thump(dur, f0 * k, f1 * (1 + (k - 1) * 0.6), tf * r.uniform(0.8, 1.2), ta * (1 - 0.13 * i), 0.0022 + 0.001 * i, 1.0, ta2 and ta2 * (1 - 0.15 * i))
        if i:
            x = hp(x, f1 * 1.7, 2)                                       # only the first lump carries the deep end: nothing cancels it
        place(y, x, 0 if i == 0 else i * spread * r.uniform(0.7, 1.3), 1.0 if i == 0 else 0.62 * r.uniform(0.6, 1.0), r.uniform(-0.12, 0.12) * i / parts)
    x = lp(lp(white(n, r), 210, 2), 260, 1) * hit_env(n, 0.003, ta * 0.8)
    y += 0.35 * pan(x / (np.abs(x).max() + 1e-9))
    return sat(y / np.abs(y).max(), drive)


# ---------------------------------------------------------------- snow

def whumpf(n, r, env, hi, lo, tf, q=0.62, side=0.55):
    """Air and snow pressed out of the way: noise whose top closes as fast as the blow dies."""
    t = T(n)
    fc = lo + (hi - lo) * np.exp(-t / tf)
    m = svf(svf(white(n, r), fc, q), fc * 1.25, 0.7)
    s = svf(svf(white(n, r), fc, q), fc * 1.25, 0.7)
    s = hp(s, 170, 1)
    y = np.stack([m + side * s, m - side * s], 1) * env[:, None]
    return hp(y, 45, 1)


def powder(n, r, count, dens, f=(2300, 8200), air=0.35, tilt=-2.6, spread=0.9):
    """Powder in the air: thousands of light specks thinning out as they come down, never plain hiss."""
    d = curve(n, dens) if isinstance(dens, (list, tuple)) else np.asarray(dens, float)
    y = grains(n, r, int(count * 1.6), d, f, (0.8, 2.2), alpha=2.0, span=8, spread=spread, tilt=tilt, bigger_lower=0.2, follow=0.3)
    y /= rms(y)
    if air:
        a = shaped(n, r, [(300, -40), (1200, -14), (2600, -2), (4200, 0), (7000, -5), (11000, -16), (17000, -34)], 2)
        a = a * (d / (d.max() + 1e-9))[:, None] ** 0.8
        flick = 0.72 + 0.5 * drift(n, r, 46)
        a = a * flick[:, None] / rms(a)
        y = y + air * a
    return norm(lp(y, 10500, 1))


def crunch(n, r, count, dens, f=(620, 4600), q=(0.8, 2.2), alpha=1.35, span=26, cluster=0.9, spread=0.65, tilt=-1.2, follow=0.35):
    """Packed snow giving way: hundreds of small fractures, each big one setting off a few more."""
    return norm(grains(n, r, count, dens, f, q, alpha, span, spread, cluster, tilt, follow=follow))


def chunks(n, r, count, dens, f=(150, 720), q=(0.9, 1.9), spread=0.4, alpha=1.2, span=9):
    """The lumps inside the crunch. alpha, span: how rare the big ones are and how much bigger."""
    return norm(grains(n, r, count, dens, f, q, alpha, span, spread, 0.4, -1.0))


def clump(r, size=1.0, soft=0.0):
    """One lump of snow falling back on snow: a dull pat, no tone to it. soft: 0 on a crust .. 1 into powder."""
    k = size ** 0.4
    n = N(0.15 * k + 0.05 * soft)
    y = 0.4 * pan(thump(n / SR, 185 / k, 112 / k, 0.009, 0.015 * k, 0.0015 + 0.004 * soft, 1.2))
    y = y + 0.85 * (1 - 0.55 * soft) * norm(grains(n, r, int(70 * size) + 24, [(0, 1), (0.012, 0.7), (0.05, 0.08), (0.12, 0)], (380, 2600), (0.8, 2.0), 1.9, 8, 0.5, 0.3, -1.6))
    y = y + 0.65 * whumpf(n, r, hit_env(n, 0.0015 + 0.006 * soft, 0.013 * k * (1 + soft)), 2300 - 1100 * soft, 300, 0.014)
    return norm(y)


def lumps(n, r, count, dens, size=(0.4, 1.2), spread=0.8, soft=0.0, thin=0.6):
    """Lumps coming back down, one soft pat each, the last ones the smallest."""
    y = np.zeros((n, 2))
    ats = np.sort(when(n, count, dens, r))
    for at in ats:
        s = r.uniform(*size) * (1 - thin * (at - ats[0]) / (ats[-1] - ats[0] + 1))
        place(y, clump(r, max(s, 0.08), soft), at / SR, s * r.uniform(0.3, 1.0), r.uniform(-spread, spread))
    return y


COLD = ((880, 1.0, 7), (1560, 0.8, 9), (2480, 0.55, 10), (3650, 0.22, 10))
DEEP = ((430, 1, 5), (760, 0.8, 6), (1240, 0.5, 7))


def squeak(n, r, rate, env, formants=COLD, jitter=0.17, drop=0.08):
    """Cold snow under pressure: grains that stick and slip, a dry little creak with a voice to it."""
    x = stick_slip(n, r, rate, jitter, 0.55, drop)
    x = x * np.maximum(env, 0) * (0.7 + 0.5 * drift(n, r, 34))
    f = np.array([k[0] for k in formants]) * r.uniform(0.94, 1.06)
    a = np.array([k[1] for k in formants])
    t60 = q60(f, [k[2] for k in formants])
    y = resonate(x, f, a, t60)
    y2 = resonate(x, f * r.uniform(1.03, 1.08, len(f)), a, t60)
    return norm(np.stack([y + 0.35 * y2, y2 * 0.9 + 0.45 * y], 1))


def scrape(n, r, env, top, low=260.0, grit=80.0):
    """Something dragged over snow: the faster it goes, the higher and denser. `top`: how far it opens (Hz)."""
    x = shaped(n, r, [(90, -26), (260, -9), (700, -2), (1700, 0), (3600, -3), (6500, -9), (10500, -20), (16000, -44)], 2)
    rough = np.clip(1 + 0.42 * drift(n, r, grit) + 0.3 * drift(n, r, grit * 0.31), 0.12, 2.2)
    x = svf(x, np.maximum(np.broadcast_to(top, (n,)), low), 0.65)
    return norm(x * (np.asarray(env) * rough)[:, None])


# ---------------------------------------------------------------- wool, canvas, padding

def cloth(n, r, env, rate=24, tone=(180, 1500)):
    """Heavy wool and canvas moving: it flaps, it does not hiss."""
    x = bp(white(n, r), tone[0], tone[1], 1)
    x2 = bp(white(n, r), tone[0], tone[1], 1)
    flap = 0.24 + np.clip(0.42 + 0.9 * drift(n, r, rate), 0, 2) ** 1.6
    y = np.stack([0.8 * x + 0.4 * x2, 0.8 * x2 + 0.4 * x], 1) * (flap * env)[:, None]
    return norm(y)


def smack(n, r, pocket=620.0, hard=1.0, size=1.0, dry=1.0, crack=0.3):
    """Something solid stopped by a thick padded mitt: the palm first, then thumb and cuff closing round it. A pocket of
    air pops, and the padding lets nothing ring longer than a few hundredths of a second. crack: the dry edge at the front."""
    k = size ** 0.5
    x = contact(n, 0.5 * k / hard, r, 0.45)
    x2 = contact(n, 0.55 * k / hard, r, 0.45)
    for a, b, g in ((0.0011, 0.0021, 0.42), (0.0029, 0.0052, 0.3), (0.0068, 0.0105, 0.16)):
        at = r.uniform(a, b) * k
        x += contact(n, 0.75 * k / hard, r, 0.6, at, g * r.uniform(0.75, 1.2))
        x2 += contact(n, 0.75 * k / hard, r, 0.6, at * r.uniform(0.9, 1.12), g * r.uniform(0.75, 1.2))
    f = pocket * np.array([0.40, 0.66, 1.0, 1.52, 2.25, 3.3, 4.9, 7.2]) * r.uniform(0.95, 1.05, 8)
    q = np.array([1.3, 1.7, 2.5, 1.9, 1.5, 1.3, 1.15, 1.0])
    a = np.array([0.5, 0.75, 1.0, 0.8, 0.72, 0.62 * dry, 0.5 * dry, 0.32 * dry]) * r.uniform(0.85, 1.15, 8)
    y = resonate(x, f, a, q60(f, q))
    f2 = f * r.uniform(0.98, 1.03, 8)
    y2 = resonate(x2, f2, a * r.uniform(0.85, 1.15, 8), q60(f2, q))
    y = norm(np.stack([0.72 * y + 0.28 * y2, 0.28 * y + 0.72 * y2], 1))
    if crack:
        e = np.exp(-T(n) / 0.0011) + 0.22 * np.exp(-T(n) / 0.005)
        c = lp(hp(white(n, r), 1500, 1), 6800, 1) * e
        c = 0.8 * pan(c) + 0.35 * np.stack([lp(hp(white(n, r), 1500, 1), 6800, 1) * e for _ in range(2)], 1)
        y = y + crack * norm(c)
    return norm(y)


def mitten_clap(r, size=1.0, hard=1.0):
    """Two thick mittens clapped together: a round 'pof' with the wool brushing at the end of it."""
    n = N(0.16)
    x = contact(n, 0.62 * size ** 0.4 / hard, r, 0.3) + contact(n, 0.7 / hard, r, 0.4, r.uniform(0.003, 0.008), r.uniform(0.25, 0.5))
    f = 430 / size ** 0.5 * np.array([0.5, 0.78, 1.0, 1.55, 2.4, 3.7, 5.6]) * r.uniform(0.93, 1.07, 7)
    a = np.array([0.22, 0.55, 1.0, 1.0, 0.9, 0.7, 0.45]) * r.uniform(0.75, 1.2, 7)
    y = norm(resonate(x, f, a, q60(f, [1.3, 1.7, 2.2, 1.9, 1.5, 1.2, 1.1])))
    b = bp(white(n, r), 800, 3400, 1) * hit_env(n, 0.002, 0.010)
    return norm(y + 0.3 * hard * b / (np.abs(b).max() + 1e-9))


# ---------------------------------------------------------------- air

def whoosh(n, r, centre, env, q=1.2, up=2.2, side=0.5):
    """Something moving through air: two moving bands, uneven like real turbulence."""
    y = np.zeros((n, 2))
    for c in range(2):
        a = svf(svf(white(n, r), centre, q, 'bp'), centre, q * 0.7, 'bp')
        b = svf(white(n, r), np.minimum(centre * up, 9000), q, 'bp')
        y[:, c] = a / rms(a) + 0.32 * b / rms(b)
    m = y.mean(1, keepdims=True)
    y = m + (y - m) * side * 2
    turb = np.clip(1 + 0.42 * drift(n, r, 60) + 0.25 * drift(n, r, 140), 0.1, 2)
    return norm(y * (env * turb)[:, None])


def passing(n, at, reach, speed, sharp=1.6):
    """How near something is that flies past: 1 at the closest point, at `at` seconds. Also how it bends in pitch."""
    t = T(n) - at
    d = np.sqrt(reach ** 2 + (speed * t) ** 2) / reach
    return d ** -sharp, -np.tanh(t * speed / (reach * 1.5))


def passby(n, r, at, reach, speed, near, far, bend=0.16, sharp=1.6, side=0.16, floor=0.03,
           bands=((0.34, 0.8, 0.0), (0.62, 1.0, 0.0), (1.0, 1.1, -1.0), (1.75, 0.9, -5.0), (3.1, 0.8, -11.0), (5.4, 0.7, -18.0))):
    """Air torn open by something round going past the face. It rises and opens as it comes, and sinks as it leaves."""
    g, up = passing(n, at, reach, speed, sharp)
    fc = (far + (near - far) * g ** 0.8) * (1 + bend * up)
    out = np.zeros((n, 2))
    for ratio, q, d in bands:
        c = np.clip(fc * ratio, 40, 11000)
        m = svf(svf(white(n, r), c, q, 'bp'), c * r.uniform(0.95, 1.05), q * 0.8, 'bp')
        s = svf(white(n, r), c, q, 'bp')
        m, s = m / rms(m), s / rms(s)
        # high bands belong to the near moment only: distance and the ball itself hide them
        e = g ** (0.75 + 0.35 * np.log2(max(ratio, 0.5) + 1)) * np.clip(1 + 0.24 * drift(n, r, 55 * ratio ** 0.5 + 20) + 0.16 * drift(n, r, 150), 0.3, 1.8)
        out += db(d) * np.stack([m + side * s, m - side * s], 1) * (np.maximum(e, floor))[:, None]
    return norm(out)


# ---------------------------------------------------------------- ice

def ice_tick(r, f0=2600.0, ring=0.06, hard=1.0):
    n = N(ring * 1.6 + 0.02)
    rat = np.array([1, 1.62, 2.35, 3.24, 4.1]) * r.uniform(0.95, 1.05, 5)
    f = f0 * rat
    a = np.array([1, 0.62, 0.45, 0.25, 0.14]) * r.uniform(0.5, 1.1, 5) * np.minimum(1, (5600 / f) ** 0.8)
    return norm(resonate(contact(n, 0.2 / hard, r, 0.5), f, a, ring * rat ** -0.6))


# A thick free bar of ice: its bending modes lie closer together than those of a thin metal bar (1 : 2.76 : 5.4), which is
# why a block of ice sounds like ice and not like a chime. The inner friction of ice takes the high ones first.
BAR = np.array([1.0, 2.43, 4.13, 5.96, 7.85, 9.8])


def ice_block(n, r, f1, t60=1.7, glint=1.0, beat=0.5, broad=0.22, ms=0.32, at=0.0, twin=0.34):
    """A sawn block of clear lake ice, struck once and free to ring. Stereo: its two bending directions sit left and right.
    f1: its note. glint: how much of the glassy top. broad: how much of the wider side of the block joins in.
    beat, twin: no block is sawn quite square, so every mode has a twin `beat` Hz above it: a slow breath in the ring."""
    x = contact(n, ms, r, 0.12, at)
    a = np.array([1.0, 0.5, 0.36, 0.26, 0.17, 0.1]) * np.array([1, 1, glint, glint, glint, glint])
    f = f1 * BAR
    t = t60 / BAR ** 1.05
    fs = np.concatenate([f, f + beat * np.array([1, 1.7, 2.3, 3, 4, 5])])
    left = np.concatenate([a, a * twin])
    right = np.concatenate([a * 0.94, a * twin * 1.24])
    y = np.stack([resonate(x, fs, left, np.tile(t, 2)), resonate(x, fs, right, np.tile(t, 2))], 1)
    # the broader side, twisting and stretching: weak, short, off the row of the others
    g = f1 * np.array([1.36, 1.83, 3.21, 3.52, 5.05, 6.9]) * r.uniform(0.985, 1.015, 6)
    b = broad * np.array([0.5, 0.7, 0.8, 0.6, 0.5, 0.35])
    tb = 0.42 * t60 / (g / f1) ** 1.05
    y = y + np.stack([resonate(x, g, b * r.uniform(0.6, 1.2, 6), tb), resonate(x, g, b * r.uniform(0.6, 1.2, 6), tb)], 1)
    return norm(y)


def ice_run(x, runs, slow=7.0, top=1500.0, lose=0.006):
    """What a long sheet of ice does to a knock: bending waves run off through it, the high tones first, come back from the
    ends, and every arrival is drawn out a little more. This is what makes frozen lakes sing.
    runs: [(metres, gain)]. slow: how thin the ice feels (metres per root second). lose: what each metre takes from the top."""
    n = len(x)
    size = 1 << int(np.ceil(np.log2(n + N(0.8))))
    f = np.fft.rfftfreq(size, 1 / SR)
    w = TAU * f
    k = ((np.sqrt(w) / slow) ** 4 + (w / top) ** 4) ** 0.25                     # thin plate below, plain shear waves above
    h = np.zeros(len(f), complex)
    for d, g in runs:
        h += g * np.exp(-1j * k * d) * np.exp(-lose * d * (f / 1000) ** 0.9)
    return np.fft.irfft(np.fft.rfft(x, size) * h, size)[:n]


# ---------------------------------------------------------------- sheet iron

class Cowbell:
    """Iron sheet, folded round and riveted by hand: flat faces that ring like plates, no two sides alike, an iron clapper
    that chatters. size 1 is a hand high."""

    def __init__(self, r, size=1.0, ring=1.0, dull=1.0):
        self.r, self.size, self.dull = r, size, dull
        a, b = 0.092 * size * r.uniform(0.92, 1.08), 0.112 * size * r.uniform(0.92, 1.08)
        s = 1527 * 0.0012 * size ** 0.35 * r.uniform(0.92, 1.08)                 # stiffness of the sheet over its weight
        f, a0 = [], []
        for w, g in ((a, 1.0), (a * r.uniform(0.92, 0.985), 0.8), (a * r.uniform(0.5, 0.6), 0.55)):   # front, back, the narrow sides
            for i in range(1, 5):
                for j in range(1, 5):
                    v = np.pi / 2 * s * ((i / w) ** 2 + (j / b) ** 2) * r.uniform(0.955, 1.045)
                    if v < 9000:
                        f.append(v)
                        a0.append(g * r.uniform(0.35, 1.0) / (i * j) ** 0.1)
        f, a0 = np.array(f), np.array(a0)
        # the open mouth breathes in and out: two deep modes about a fifth apart, never the same distance
        low = f.min() * r.uniform(0.86, 0.95)
        f = np.concatenate([[low, low * r.uniform(1.40, 1.63)], f])
        a0 = np.concatenate([[0.72, 0.8], a0])
        self.f = f
        self.a = a0 / np.sqrt(1 + (f / (4700 / dull)) ** 2.8)
        self.t = 0.42 * ring * size ** 0.4 * (f / 800) ** -0.58 * r.uniform(0.6, 1.3, len(f))      # rivets and folds eat the ring
        self.other = r.uniform(-1.0, 1.0, len(f))                                 # how each mode takes a knock from the other side
        self.air = 640 / size
        self.level = 1.0

    def force(self, n, at, g=1.0, hard=1.0):
        """The clapper: one knock, then it chatters on the wall for a few thousandths."""
        r = self.r
        x = contact(n, 0.17 * self.size ** 0.4 * self.dull / hard, r, 0.45, at, g)
        for _ in range(r.integers(1, 4)):
            x += contact(n, 0.15 / hard, r, 0.5, at + r.uniform(0.0012, 0.0085), g * r.uniform(0.15, 0.55))
        return x

    def ring(self, x1, x2=None, spread=0.35):
        """x1, x2: knocks on one wall and on the other."""
        x2 = np.zeros_like(x1) if x2 is None else x2
        r = np.random.default_rng(int(self.f[0] * 1000))
        w = 1 + spread * r.uniform(-1, 1, len(self.f))
        out = []
        for side in (w, 2 - w):
            y = resonate(x1, self.f, self.a * side, self.t) + resonate(x2, self.f, self.a * self.other * side, self.t)
            y = y + 0.9 * resonate(x1 + x2, [self.air, self.air * 2.7], [1.0, 0.3], q60(np.array([self.air, self.air * 2.7]), [5, 5]))
            out.append(y)
        y = np.stack(out, 1)
        # loose rivets buzz for a moment after every knock
        d = np.exp(-1 / (0.011 * SR))
        e = lfilter([1.0], [1.0, -d], np.abs(x1) + np.abs(x2))
        buzz = np.stack([bp(white(len(x1), r), 2300, 6800, 1) for _ in range(2)], 1) * e[:, None]
        return y + 0.55 * self.a.mean() * buzz


# ---------------------------------------------------------------- timber

def wood_hit(r, f0=260.0, hard=1.0, hollow=0.3, ring=1.0):
    n = N(0.5)
    rat = np.array([1, 1.58, 2.71, 3.36, 4.38, 5.32, 6.71, 8.6, 10.7]) * r.uniform(0.965, 1.035, 9)
    f = f0 * rat
    a = np.array([0.8, 0.55, 0.9, 0.62, 0.66, 0.52, 0.42, 0.3, 0.18]) * r.uniform(0.6, 1.1, 9)
    t60 = 0.19 * ring * (f0 / 260) ** -0.45 * rat ** -0.9
    x = contact(n, 0.62 * (f0 / 260) ** -0.3 / hard, r, 0.35)
    x += contact(n, 0.35 / hard, r, 0.5, r.uniform(0.002, 0.007), 0.3)
    y = norm(resonate(x, f, a, t60))
    if hollow:
        fh = f0 * r.uniform(0.52, 0.62)
        y = y + hollow * norm(resonate(contact(n, 3.0, r, 0.1), [fh, fh * 1.9], [1, 0.3], [0.13, 0.06]))
    y = pan(y, r.uniform(-0.1, 0.1))
    y = y + 0.13 * hard * norm(grains(n, r, 14, [(0, 1), (0.02, 0.3), (0.09, 0)], (900, 4200), (1.4, 4), 1.2, 9, 0.5))
    return norm(y)


def wood_crack(r, size=1.0, tail=1.0):
    """Fibres letting go one after another, then the snap."""
    n = N(0.55)
    main = 0.016 * size * r.uniform(0.7, 1.2)
    x = contact(n, 0.3, r, 0.7, main, 1.0)
    for at in r.uniform(0, main, r.integers(4, 9)):
        x += contact(n, r.uniform(0.15, 0.4), r, 0.7, at, r.uniform(0.08, 0.4))
    for at in main + r.exponential(0.012, r.integers(3, 7)):
        x += contact(n, r.uniform(0.15, 0.35), r, 0.7, at, r.uniform(0.08, 0.3))
    f = np.exp(r.uniform(np.log(430 / size ** 0.4), np.log(5200), 20))
    y = norm(resonate(x, f, (f / 1000) ** -0.25 * r.uniform(0.3, 1, 20), 0.052 * (f / 1000) ** -0.55))
    b = 205 / size ** 0.6 * r.uniform(0.9, 1.1)
    y = y + 0.75 * norm(resonate(contact(n, 1.4, r, 0.3, main), b * np.array([1, 1.7, 2.75, 3.9]), [1, 0.6, 0.6, 0.35],
                                 [0.17, 0.1, 0.07, 0.05]))
    y = pan(y, r.uniform(-0.15, 0.15))
    if tail:
        y = y + 0.42 * tail * norm(grains(n, r, int(46 * tail), [(0, 0.1), (main, 1), (main + 0.05, 0.35), (0.42, 0.01)],
                                          (900, 5600), (1.5, 5), 1.15, 18, 0.75, 0.8, -1.5))
    return norm(y)


def creak(dur, r, rate, f=(170, 2300), modes=12, t60=0.05, jitter=0.13, env=None, rough=0.4):
    """Timber under load: slow stick and slip through the body of a beam."""
    n = N(dur)
    x = stick_slip(n, r, curve(n, rate, True), jitter, rough, 0.03, 0.0008)
    if env is not None:
        x = x * curve(n, env)
    fr = np.exp(np.linspace(np.log(f[0]), np.log(f[1]), modes)) * r.uniform(0.9, 1.1, modes)
    a = (fr / f[0]) ** -0.55 * r.uniform(0.4, 1, modes)
    y = resonate(x, fr, a, t60 * (fr / f[0]) ** -0.45)
    y2 = resonate(x, fr * r.uniform(0.985, 1.015, modes), a[::-1] * 0.6 + a * 0.4, t60 * (fr / f[0]) ** -0.45)
    return norm(np.stack([y, 0.6 * y + 0.4 * y2], 1))


def stand_modes(r, k=26):
    """The planks and beams of a timber stand: a big hollow box with people on it."""
    f = np.exp(np.sort(r.uniform(np.log(58), np.log(1500), k)))
    f[:3] = np.array([61, 88, 127]) * r.uniform(0.95, 1.05, 3)
    a = (f / 90) ** -0.28 * r.uniform(0.35, 1.0, k)
    t = 0.24 * (f / 100) ** -0.55 * r.uniform(0.7, 1.3, k)
    return f, a, t


# ---------------------------------------------------------------- birch bark horn

def birch(n, r, pitch, breath, body=1.0, air=0.03, rough=1.0, detune=0.0):
    """A long horn of birch bark: lips on a wooden tube. pitch (Hz) and breath (0..1) are curves; the harder it is blown the
    more overtones open. Raw and woody: small bell, no brass shine, the lips never quite steady."""
    pitch, breath = np.asarray(pitch, float), np.clip(np.asarray(breath, float), 0, 1.2)
    wob = 1 + rough * (0.0022 * drift(n, r, 3.1) + 0.0016 * drift(n, r, 9.0) + 0.0012 * drift(n, r, 31))
    ph = TAU * np.cumsum(pitch * wob * 2 ** (detune / 1200)) / SR + r.uniform(0, TAU)
    p = breath * (1 + rough * (0.05 * drift(n, r, 6.0) + 0.045 * drift(n, r, 17.0)))
    p = np.clip(p, 0, 1.25)
    g = np.clip(0.30 + 0.47 * p ** 0.8, 0, 0.83)                                 # each overtone is g times the one before
    c = np.cos(ph)
    y = ((1 - g * g) / (1 - 2 * g * c + g * g) - 1) / (2 * g)
    puff = np.clip((y - y.min()) / (np.ptp(y) + 1e-9), 0, 1)
    y = y * p ** 1.25
    # a slow growl under the note while the lips are loose
    loose = np.clip(1 - p / 0.55, 0, 1) * p
    y = y * (1 + 0.35 * rough * loose * np.cos(ph * 0.5 + 0.7))
    y = eq(y, ('low', 210, -5, 0.7), ('peak', 520, 4.0 * body, 1.1), ('peak', 1020, 5.0 * body, 1.4), ('peak', 1560, -5, 1.6), ('peak', 2350, 2.5, 1.5))
    y = lp(y, 4300, 1)
    w = lp(bp(white(n, r), 600, 3600, 1), 4200, 1)
    lips = np.clip(p - lp(p, 7, 1), 0, 1)                                         # air first, then the lips catch it
    w = w * ((0.35 + 0.65 * puff) * p + 2.2 * lips)
    y = y / (np.abs(y).max() + 1e-9)
    return norm(y + air * w / (np.abs(w).max() + 1e-9) * 3)


def call(n, notes, slur=0.032, scoop=0.07, dip=0.45):
    """A horn call: notes = [(start, Hz, end, loudness, swell)]. Gives pitch and breath curves. Neighbours that touch are
    slurred the way a natural horn does it: the lips jump, the air does not stop."""
    t = T(n)
    f = np.full(n, float(notes[0][1]))
    b = np.zeros(n)
    for i, (a, hz, z, g, swell) in enumerate(notes):
        tied = i > 0 and a - notes[i - 1][2] < 0.012
        on = t >= a
        if tied:
            prev = notes[i - 1][1]
            u = np.clip((t - a) / slur, 0, 1)
            f[on] = (prev * (hz / prev) ** (u * u * (3 - 2 * u)))[on]
        else:
            f[on] = (hz * 2 ** (-scoop * np.exp(-(t - a) / 0.028)))[on]
        rise = 0.012 if tied else 0.055
        u = np.clip((t - a) / rise, 0, 1)
        fall = np.clip((z - t) / (0.02 if i + 1 < len(notes) and notes[i + 1][0] - z < 0.012 else 0.12), 0, 1)
        e = (1 if tied else 0.13 + 0.87 * (0.5 - 0.5 * np.cos(np.pi * u))) * (0.5 - 0.5 * np.cos(np.pi * fall)) * g
        e = e * (1 + swell * np.sin(np.pi * np.clip((t - a) / max(z - a, 1e-6), 0, 1)) + 0.22 * np.exp(-(t - a).clip(0) / 0.05) * (not tied))
        b = np.maximum(b, np.where(on & (t < z), e, 0))
        if tied:
            b = np.where(np.abs(t - a) < 0.03, np.maximum(b, dip * g), b)
    return f, b


# ---------------------------------------------------------------- places (made once per process)

_rooms = {}


def _tap(ir, r, sec, g, p, hz, smear=0.0022):
    """One reflection off something rough: a short bright splash, not a copy, so it never colours the sound like a pipe.
    g: how much of the middle (300 to 3000 Hz) comes back. Much over 0.2 and a hit turns into two."""
    m = N(smear * 7)
    d = white(m, r) * np.exp(-T(m) / smear)
    d[0] = 1.5
    d = lp(d, hz, 1)
    h, f = np.abs(np.fft.rfft(d, 1 << 14)) ** 2, np.fft.rfftfreq(1 << 14, 1 / SR)
    d *= g / np.sqrt(h[(f > 300) & (f < 3000)].mean())
    i = N(sec)
    ir[i:i + m] += pan(d, p)[:len(ir[i:i + m])]


def _make(kind):
    r = seeded('room ' + kind)
    if kind == 'close':                      # body, mitts and the snow at your feet: almost dead
        early = [(r.uniform(0.003, 0.03), r.uniform(0.12, 0.5) * (1 if r.random() > 0.5 else -1), r.uniform(-0.8, 0.8), 4200) for _ in range(12)]
        return room(r, [0.2, 0.2, 0.18, 0.15, 0.13, 0.11, 0.09, 0.06, 0.05], 0.22, 0.003, 0.003, -1.0, 0.25, early)
    if kind == 'court':                      # two walls of ice answer from the sides, hard and bright; the snow swallows the rest
        ir = np.zeros((N(0.62), 2))
        for sec, g, p, hz in ((0.0186, 0.19, -0.85, 7600), (0.0253, 0.17, 0.85, 7600), (0.0421, 0.10, 0.7, 5200), (0.0477, 0.09, -0.7, 5200),
                              (0.0702, 0.055, -0.55, 3600), (0.0779, 0.05, 0.55, 3600), (0.103, 0.028, 0.4, 2600), (0.112, 0.026, -0.4, 2600)):
            _tap(ir, r, sec, g, p, hz)
        tail = room(r, [0.42, 0.45, 0.46, 0.44, 0.4, 0.34, 0.24, 0.13, 0.07], 0.55, 0.012, 0.012, -1.6, 0.1)
        ir[:len(tail)] += 0.075 * tail[:len(ir)]
        return ir
    if kind == 'valley':                     # woods and mountainsides, soft and late
        ir = np.zeros((N(2.9), 2))
        for at, g, p, long in ((0.16, 0.42, -0.5, 0.4), (0.27, 0.5, 0.55, 0.5), (0.43, 0.6, -0.3, 0.7), (0.69, 0.55, 0.4, 0.9), (1.08, 0.42, -0.5, 1.2)):
            e = room(r, [long * 1.2, long * 1.2, long, long * 0.85, long * 0.65, long * 0.42, long * 0.25, 0.08, 0.05], long * 1.4, 0, 0.03, -3.2, 0.2)
            e = e * np.array([1 - max(0, p) * 0.7, 1 + min(0, p) * 0.7])
            i = N(at)
            k = min(len(e), len(ir) - i)
            ir[i:i + k] += e[:k] * g
        return ir / np.sqrt((ir ** 2).sum(0).mean())
    if kind == 'stands':                     # planks, people in wool, a roof of boards
        early = [(r.uniform(0.006, 0.07), r.uniform(0.05, 0.24) * (1 if r.random() > 0.5 else -1), r.uniform(-0.9, 0.9), 4600) for _ in range(18)]
        return room(r, [0.62, 0.7, 0.68, 0.6, 0.52, 0.42, 0.3, 0.18, 0.09], 0.75, 0.008, 0.02, -1.4, 0.08, early)
    # 'frost': still, freezing air over the lake: only the clear middle hangs in it
    return room(r, [0.5, 0.7, 1.2, 2.3, 2.6, 2.2, 1.3, 0.6, 0.3], 2.7, 0.028, 0.045, -1.2, 0.0)


def space(x, kind='close', wet=0.2, tail=None):
    """Put a sound in a place; the sound itself stays as it is, the answer of the place is added."""
    if kind not in _rooms:
        _rooms[kind] = _make(kind)
    x = st(x)
    if tail:
        x = np.concatenate([x, np.zeros((N(tail), 2))])
    w = convolve(hp(x, 120, 1), _rooms[kind], False)
    return x + wet * w
