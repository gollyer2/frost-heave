"""The book of sounds: every recipe signs in here with its name and its loudness, and this is what turns recipes into files.

    @shot('catch_s', 'abc', level=-17)     fn(v, r) -> sound       writes catch_s_a.mp3, catch_s_b.mp3, catch_s_c.mp3
    @loop('swing_loop', 2.0, level=-20)    fn(n, r) -> n samples   writes swing_loop.mp3 and its line in loops.json
    music signs in by itself, see music.py

Loudness is what balances the game: with every file played at gain 1 a step stays under a catch and a catch under a perfect
one. For one-shots it is measured over the loudest 0.2 s, for loops over the whole loop (LUFS, K-weighted). No file peaks
above -1 dBFS.
"""
import json
import os
import time

import dsp  # before numpy: it keeps every process to one thread
import numpy as np

from dsp import N, OUT, SR, circ, db, fade, hp, kweight, limit, loudness, norm, pan, sat, seeded, st
from materials import _make, _rooms, space

CEIL = -1.0
PAD = 4410                      # a tenth of a second before and after each loop, see write_loop
SHOTS, LOOPS, MUSIC = {}, {}, {}


def shot(name, letters='', level=-16.0, win=0.2, vary=(), exact=False, fout=0.02, tail=-62.0, kbps=160, squeeze=6.0, tips=4.0):
    """vary: dB added per variant. exact: keep the time axis (the game counts on it). tips: dB that may be shaved off the peaks,
    little for anything with a note in it. squeeze: more than this in all is reported."""
    def keep(fn):
        SHOTS[name] = dict(fn=fn, letters=letters, level=level, win=win, vary=vary, exact=exact, fout=fout, tail=tail, kbps=kbps, squeeze=squeeze, tips=tips)
        return fn
    return keep


def loop(name, sec, level=-22.0, drive=1.2, kbps=160):
    def keep(fn):
        LOOPS[name] = dict(fn=fn, sec=sec, level=level, drive=drive, kbps=kbps)
        return fn
    return keep


def files_of(name):
    """The files one recipe writes."""
    if name not in SHOTS or not SHOTS[name]['letters']:
        return [name]
    return [f'{name}_{c}' for c in SHOTS[name]['letters']]


def recipe(name):
    return SHOTS.get(name) or LOOPS.get(name) or MUSIC[name]


def goes_round(name):
    """Is this file a loop?"""
    return name in LOOPS or name in MUSIC and MUSIC[name]['loops']


def load():
    """All recipes, in the order of the contract."""
    import feet, hands, ball, crowd, special, valley, menu, music     # noqa: F401  (they sign in on import)
    return list(SHOTS) + list(LOOPS) + list(MUSIC)


# ---------------------------------------------------------------- one-shots

def done(m, room='close', wet=0.15, tail=0.1, drive=1.25, kick=0.0, kick_t=0.03):
    """Lift the attack, let a touch of saturation make the layers one thing, add a little of the place."""
    y = m.y if isinstance(m, dsp.Mix) else m
    if kick:
        y = dsp.punch(y, kick, kick_t)
    return space(sat(norm(y, 0.92), drive), room, wet, tail)


def shave(x, c):
    """Round off the very tips of a hit. On the noise of a first millisecond nobody hears it; a limiter there would push the
    whole hit down into its body."""
    a, t = np.abs(x), 0.55 * c
    return np.where(a <= t, x, np.sign(x) * (t + (c - t) * np.tanh((a - t) / (c - t))))


def master(x, level, win=0.2, tips=4.0):
    """Bring a sound to its loudness with its peaks under the ceiling. Also returns how far it had to be pushed.
    tips: how many dB may be shaved off the tips before the limiter works."""
    c = db(CEIL)
    x = hp(st(x), 22, 2)
    x = x * db(level - loudness(x, win))
    y = x
    for _ in range(5):
        top = np.abs(x).max()
        y = x
        if top > c:
            y = limit(y, max(c, min(top, c * db(tips))), 0.0012, 0.05) if top > c * db(tips) else y
            y = shave(y, c)
        miss = level - loudness(y, win)
        if abs(miss) < 0.05:
            break
        x = x * db(miss)
    return y, max(0.0, 20 * np.log10(np.abs(x).max() / c))


def make_shot(name):
    s = SHOTS[name]
    told = []
    for i, full in enumerate(files_of(name)):
        y = np.nan_to_num(st(s['fn'](i, seeded(full))))
        y = fade(y, 0.0003, s['fout']) if s['exact'] else dsp.trim(y, tail=s['tail'], fout=s['fout'])
        y, took = master(y, s['level'] + (s['vary'][i % len(s['vary'])] if s['vary'] else 0), s['win'], s['tips'])
        dsp.save(full, y, s['kbps'], CEIL)
        told.append(f'{full} {len(y) / SR:.2f}s' + (f' (pushed {took:.1f} dB{"!" if took > s["squeeze"] else ""})' if took > 0.5 else ''))
    return ', '.join(told)


# ---------------------------------------------------------------- loops: everything lives on a circle

def around(buf, x, at, g=1.0, p=0.0):
    """Place a sound on the circle."""
    x = pan(x, p) if x.ndim == 1 else x * np.array([min(1, 1 - p), min(1, 1 + p)])
    np.add.at(buf, (N(at) + np.arange(len(x))) % len(buf), x * g)


def lvl(x, d):
    """Average loudness over the whole circle, dB from the reference."""
    p = (circ(kweight, st(x)) ** 2).sum(1).mean()
    return st(x) * db(dsp.REF + d + 0.691 - 10 * np.log10(p + 1e-20))


def tamed(x, d, crest=11.0):
    """lvl for a spiky layer: no single snap may stand more than `crest` dB over the average and set the level of everything."""
    return lvl(limit(lvl(x, d), db(dsp.REF + d + crest), 0.0015, 0.03, True), d)


def ring_space(x, kind, wet):
    """A place for a loop: its answer runs round the circle too, so the first beat already has the last one's tail."""
    if kind not in _rooms:
        _rooms[kind] = _make(kind)
    ir = _rooms[kind]
    n = len(x)
    y = circ(lambda s: hp(s, 120, 1), st(x))
    k = np.zeros((n, 2))
    for a in range(0, len(ir), n):                                               # fold a room longer than the loop
        k[:len(ir[a:a + n])] += ir[a:a + n]
    return st(x) + wet * np.stack([np.fft.irfft(np.fft.rfft(y[:, c]) * np.fft.rfft(k[:, c]), n) for c in range(2)], 1)


def make_loop(name):
    s = LOOPS[name]
    n = N(s['sec'])
    y = st(s['fn'](n, seeded(name)))
    y = circ(lambda q: hp(q, 28, 4), y)
    y = sat(norm(y, 0.9), s['drive'])
    c = db(CEIL)

    def average(z):
        return -0.691 + 10 * np.log10((circ(kweight, z) ** 2).sum(1).mean() + 1e-20)
    y = y * db(s['level'] - average(y))
    z = y
    for _ in range(3):
        z = limit(y, c, 0.002, 0.08, True)
        y = y * db(s['level'] - average(z))
    took = max(0.0, 20 * np.log10(np.abs(y).max() / c))
    e = write_loop(name, z, s['kbps'])
    return f"{name} {s['sec']:.1f}s at {e['offset']:.4f}" + (f' (limiter {took:.1f} dB)' if took > 0.5 else '')


def write_loop(name, x, kbps=160, **info):
    """The file holds a tenth of a second of the loop's end, the loop, and a tenth of its beginning. So whatever delay a
    decoder adds, playing from `offset` to `offset + length` joins two points in matching sound."""
    n = len(x)
    path = os.path.join(OUT, name + '.mp3')
    os.makedirs(OUT, exist_ok=True)
    y = x
    for _ in range(4):
        dsp.encode_loop(y, path, kbps, PAD)
        d = dsp.decode(path, np.float32)
        pk = float(np.abs(d).max())
        if pk <= db(CEIL + 0.2):
            break
        y = limit(y, float(np.abs(y).max()) * db(CEIL) / pk, 0.002, 0.08, True)
    # find the loop in what comes out of a decoder
    m = min(n, 1 << 17)
    a = np.asarray(y[:m], float).mean(1)
    b = np.asarray(d[:m + 3 * PAD], float).mean(1)
    size = 1 << int(np.ceil(np.log2(len(b) + m)))
    k = np.fft.irfft(np.fft.rfft(b, size) * np.conj(np.fft.rfft(a, size)), size)[:3 * PAD]
    at = int(np.argmax(k))
    entry = dict(length=round(n / SR, 9), offset=round(at / SR, 9), sampleRate=SR, samples=n, offsetSamples=at, **info)
    note_down(name, entry)
    return entry


def note_down(name, entry):
    """loops.json, one line per loop. Several workers may write at once."""
    path = os.path.join(OUT, 'loops.json')
    for turn in range(400):
        try:
            lock = os.open(path + '.lock', os.O_CREAT | os.O_EXCL)
            break
        except (FileExistsError, PermissionError):
            time.sleep(0.05)
    else:
        raise RuntimeError('loops.json.lock was left behind by a run that was stopped: delete it')
    try:
        al = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
        al[name] = entry
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write('{\n' + ',\n'.join(f'  {json.dumps(k)}: {json.dumps(al[k])}' for k in sorted(al)) + '\n}\n')
    finally:
        os.close(lock)
        os.remove(path + '.lock')


def make(name):
    t = time.time()
    said = MUSIC[name]['fn']() if name in MUSIC else make_loop(name) if name in LOOPS else make_shot(name)
    return f'{said}   [{time.time() - t:.1f} s]'
