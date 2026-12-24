"""Listens to the finished music with the score on its knees.

Is the tune really there, note by note, and in tune? Do hands and bows land on the beat, but not like a machine? Are layers of
one piece equally long, in step, and safe to play together? Can anybody hear where a loop joins? Is there room for the thump
of a catch in the layer that plays all the time? check.py asks these questions.

python follow.py        tells what it heard
"""
import os
import sys

sys.dont_write_bytecode = True
import dsp  # before numpy: it keeps every process to one thread
import numpy as np

import book
import measure as me
from dsp import N, OUT, SR, hp, kweight, note, uniform_filter1d

NAMES = 'C C# D Eb E F F# G G# A Bb B'.split()
SETS = {'match': ['music_match_1', 'music_match_2', 'music_match_3'], 'final': ['music_final_1', 'music_final_2', 'music_final_3']}


def played(name):
    """The piece as the game plays it."""
    x = me.load(name)
    return me.loop_of(name, x) if book.goes_round(name) else x


def spread(y, size=1 << 16):
    """Spectrum with the big slopes taken out, so that a drum below does not drown a note above."""
    p = np.abs(np.fft.rfft(y * np.hanning(len(y)), size)) / len(y)
    f = np.fft.rfftfreq(size, 1 / SR)
    return p, f


def hears(p, f, hz, top=7):
    """How strongly a note stands in a spectrum: the sum over its first overtones, each weaker one counting less."""
    s = 0.0
    for k in range(1, top):
        q = (f > hz * k * 0.985) & (f < hz * k * 1.015)
        s += 0.84 ** (k - 1) * np.sqrt(p[q].max())
    return s


def tune(name, tail=0.32):
    """Every note of at least a quarter of a second: is it the one that comes in there, of the thirteen round it?"""
    import music
    stand, notes = music.TUNES[name]
    x = played(name).mean(1)
    n = len(x)
    round_ = book.goes_round(name)
    right, wrong, cents = 0, [], []
    for beat, ln, m, v, o in notes:
        a = stand.sec(beat) - stand.zero
        d = stand.sec(beat + ln) - stand.sec(beat)
        if d < 0.24:
            continue
        k = N(min(d - 0.05, tail))
        cut = lambda t: x[(N(t) + np.arange(k)) % n] if round_ else x[max(0, N(t)):max(0, N(t)) + k]
        q, f = spread(cut(a - k / SR - 0.01))
        for late in (0.03, 0.4 * d) if d > 0.8 else (0.03,):                                    # a long bow may take its time
            p, _ = spread(cut(a + late))
            p = np.maximum(p - 0.55 * q, 0)                                                     # what is new
            s = [hears(p, f, note(m + i)) for i in range(-6, 7)]
            if int(np.argmax(s)) == 6:
                break
        if int(np.argmax(s)) == 6:
            right += 1
            j = (f > note(m) * 0.975) & (f < note(m) * 1.025)
            i = int(np.argmax(p[j]))
            cents.append(1200 * np.log2(f[j][i] / note(m)))
        else:
            wrong.append(f'bar {int(beat // 4) + 1} beat {beat % 4 + 1:g} {NAMES[m % 12]}{m // 12 - 1} heard as {NAMES[(m + int(np.argmax(s)) - 6) % 12]}')
    return right, wrong, float(np.median(cents)), float(np.percentile(np.abs(np.array(cents) - np.median(cents)), 80))


def strokes(x, hop=64, w=1024):
    """Where something new begins: how much every part of the spectrum rises, 690 times a second. The floor hides the faint smear
    that MP3 puts in front of a stroke."""
    y = np.concatenate([x[-w:], x, x[:w]]).mean(1)
    n = len(x) // hop
    win = np.hanning(w)
    prev, out = None, np.zeros(n)
    for a in range(0, n, 512):
        i = (np.arange(a, min(a + 512, n)) * hop)[:, None] + np.arange(w) + w // 2
        s = np.log(np.abs(np.fft.rfft(y[i] * win, axis=1))[:, 2:400] + 0.3)
        d = np.diff(np.concatenate([prev if prev is not None else s[:1], s]), axis=0)
        out[a:a + len(s)] = np.maximum(d, 0).mean(1)
        prev = s[-1:]
    return out, hop / SR


def beats(name):
    """How far the first beat of every bar lies from where the metronome has it, in ms. The window sees a stroke 3.7 ms before
    it happens (tried on single drums), which is taken off."""
    import music
    stand = {'match': music.MATCH, 'final': music.FINAL}[name.split('_')[1]]
    s, dt = strokes(played(name))
    bar, off = 4 * stand.q, []
    e = uniform_filter1d(s, 5, mode='wrap')
    for b in range(stand.bars):
        i = np.arange(int((b * bar - 0.045) / dt), int((b * bar + 0.045) / dt))
        off.append((i[int(np.argmax(e[i % len(e)]))] * dt - b * bar) * 1000 + 3.7)
    return np.array(off)


def join(x, bars, w=2048):
    """How much the first bar line stands out against the other bar lines (1: exactly like the others)."""
    n, win = len(x), np.hanning(w)
    y = x.mean(1)
    s = lambda i: np.log(np.abs(np.fft.rfft(y[np.arange(i, i + w) % n] * win))[2:700].reshape(-1, 2).mean(1) + 1e-5)
    c = [np.abs(s(int(k * n / bars)) - s(int(k * n / bars) - w)).mean() for k in range(bars)]
    e = np.abs(np.diff(y[np.arange(n - 400, n + 400) % n]))
    lines = [np.abs(np.diff(y[np.arange(int(k * n / bars) - 400, int(k * n / bars) + 400) % n]))[396:403].max() for k in range(1, bars)]
    return c[0] / np.median(c), max(c[1:]) / np.median(c), e[396:403].max() / (max(lines) + 1e-9)


def room(x):
    """What layer 1 leaves free: the energy between 200 and 900 Hz against everything, dB."""
    p, f = me.spectrum(x)
    return 10 * np.log10(p[(f > 200) & (f < 900)].sum() / p.sum())


def chords(x, bars):
    """The strongest pitch classes of every bar."""
    out, n = [], len(x) // bars
    for b in range(bars):
        p, f = spread(x[b * n:(b + 1) * n].mean(1), 1 << 18)
        q = (f > 70) & (f < 1100)
        m = 69 + 12 * np.log2(f[q] / 440)
        near = np.abs(m - np.round(m)) < 0.3
        c = np.zeros(12)
        np.add.at(c, np.round(m[near]).astype(int) % 12, p[q][near] ** 2 / f[q][near] ** 0.5)
        out.append(c / c.sum())
    return out


def score_sheet(ok):
    """Everything check.py wants to know. ok(condition, name, what is wrong)."""
    import music
    said, have = [], [n for n in book.MUSIC if os.path.exists(os.path.join(OUT, n + '.mp3'))]
    if len(have) < len(book.MUSIC):
        return ['music: not complete']
    marks = me.loops()
    for piece, names in SETS.items():
        stand = {'match': music.MATCH, 'final': music.FINAL}[piece]
        i = [marks[n] for n in names]
        ok(len({(k['samples'], k['offsetSamples']) for k in i}) == 1, piece, 'layers are not equally long')
        ok(i[0]['samples'] == N(64 * 60 / {'match': 104, 'final': 116}[piece]), piece, 'is not 16 bars long')
        xs = [played(n) for n in names]
        loud = [me.average(x) for x in xs]
        ok(loud[0] + 1 < loud[1] and loud[1] + 1 < loud[2], piece, f'layers do not grow: {loud}')
        for k in (1, 2, 3):
            s = sum(xs[:k])
            pk = me.dbs(np.abs(s).max())
            ok(pk < 0.0, piece, f'layers 1 to {k} together peak at {pk:+.1f} dBFS')
            j, others, st = join(s, 16)
            ok(j < others * 1.15 and st < 1.6, piece, f'layers 1 to {k}: the join stands out (x{j:.2f}, other bar lines up to x{others:.2f}, step {st:.2f})')
            said.append(f'{piece} 1..{k}: {me.average(s):.1f} LUFS, peak {pk:+.1f} dBFS, join x{j:.2f} (other bar lines up to x{others:.2f})')
        gap = room(xs[0])
        ok(gap < -11, names[0], f'fills the room of the catches: {gap:.0f} dB between 200 and 900 Hz')
        small = [me.average(hp(np.concatenate([x[-N(0.5):], x]), 220, 4)[N(0.5):]) for x in xs]
        ok(small[0] > -32, names[0], f'is gone on a laptop ({small[0]:.0f} LUFS)')
        said.append(f'{piece} 1 leaves 200 to 900 Hz free ({gap:.0f} dB); on a laptop the layers are at ' + ', '.join(f'{v:.0f}' for v in small) + ' LUFS')
        for n in names:
            d = beats(n)
            ok(abs(np.median(d)) < 6 and np.percentile(np.abs(d), 60) < 12, n, f'is not on the beat: {np.round(d).astype(int)} ms')
            said.append(f'{n}: first beats {np.median(d):+.0f} ms, most within {np.percentile(np.abs(d - np.median(d)), 80):.0f} ms of each other')
        odd = {'match': (1, 3, 6, 8), 'final': (3, 6, 8)}[piece]                                # notes that are nowhere in the score
        c = chords(sum(xs), 16)
        ok(max(q[list(odd)].sum() for q in c) < 0.16, piece, 'has notes in it that nobody wrote')
        said.append(f'{piece}: strongest notes bar by bar ' + ' '.join('/'.join(NAMES[i] for i in np.argsort(-q)[:2]) for q in c))
    for n in ('music_title',):
        x = played(n)
        j, others, st = join(x, 16)
        ok(j < others * 1.15 and st < 1.6, n, f'the join stands out (x{j:.2f}, other bar lines up to x{others:.2f})')
        ok(48 <= len(x) / SR <= 64, n, f'is {len(x) / SR:.0f} s long')
    for n in music.TUNES:
        r, w, c, s = tune(n)
        ok(r >= 0.9 * (r + len(w)), n, f'the tune is not there: {len(w)} of {r + len(w)} notes missing: {w}')
        ok(abs(c) < 6 and s < 12, n, f'is out of tune: {c:+.0f} cents, spread {s:.0f}')
        said.append(f'{n}: {r} of {r + len(w)} notes of the tune heard, {c:+.1f} cents, most within {s:.0f}' + (f' (not: {"; ".join(w)})' if w else ''))
    x = played('music_end')
    ok(30 <= len(x) / SR <= 40, 'music_end', f'is {len(x) / SR:.1f} s long')
    e = 10 * np.log10(uniform_filter1d((kweight(x) ** 2).sum(1), N(2.0)) + 1e-12) - 0.691
    at = lambda beat: N(music.END.sec(beat) - music.END.zero)
    first, top, alone = e[at(4)], e[at(30):at(38)].max(), e[at(44):at(50)].max()
    ok(top > first + 6 and top > alone + 5, 'music_end', f'does not grow and go quiet again: {first:.0f}, {top:.0f}, {alone:.0f} LUFS')
    said.append(f'music_end: begins at {first:.0f}, everybody at {top:.0f}, the kantele alone at {alone:.0f} LUFS')
    size = sum(os.path.getsize(os.path.join(OUT, n + '.mp3')) for n in have)
    ok(size < 6e6, 'music', f'takes {size / 1e6:.1f} MB')
    said.append(f'all music: {size / 1e6:.2f} MB')
    return said


if __name__ == '__main__':
    book.load()
    wrong = []
    print('\n'.join(score_sheet(lambda c, n, w: c or wrong.append(f'{n}: {w}'))))
    print('\n'.join(['WRONG:'] + ['  ' + w for w in wrong]) if wrong else 'all good')
