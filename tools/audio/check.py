"""Do the finished sounds keep their promises? Everything is measured on the MP3s as a decoder gives them back.

python check.py              all of them, a line per file, then what is wrong (exit code 1 if anything is)
python check.py catch bell   only these, without the comparisons between groups
python check.py -q           only the verdict
"""
import os
import sys

sys.dont_write_bytecode = True
import dsp  # before numpy: it keeps every process to one thread
import numpy as np
from concurrent.futures import ThreadPoolExecutor

import book
import follow
import measure as me
from dsp import N, OUT, SR, bp, hp, kweight, loudness, note, uniform_filter1d

# ---------------------------------------------------------------- what the contract asks for

WANTED = {
    'feet': ['step abcdef', 'slide abc', 'jump ab', 'land ab', 'skid_loop'],
    'hands': ['pack abcd', 'catch_s abc', 'catch_m abc', 'catch_l abc', 'perfect abc', 'miss ab'],
    'ball': ['swing_loop', 'whoosh_s ab', 'whoosh_m ab', 'whoosh_l ab', 'throw_s ab', 'throw_m ab', 'throw_l ab', 'fly_loop', 'skim_loop',
             'bounce abc', 'ice abcd', 'crumble', 'burst_s ab', 'burst_m ab', 'burst_l ab', 'bank ab'],
    'crowd': ['bell abcdef', 'bells_1_loop', 'bells_2_loop', 'bells_3_loop', 'claps_1_loop', 'claps_2_loop', 'claps_3_loop', 'cheer ab', 'hush', 'horn',
              'horn_end'],
    'special': ['ready', 'echo', 'time_stop', 'time_tick', 'time_go', 'crystal', 'crystal_bounce abc'],
    'place': ['wind_loop', 'night_loop'],
    'menu': ['ui_move', 'ui_ok', 'ui_back', 'plate', 'unlock', 'match_won', 'match_lost'],
    'music': ['music_match_1', 'music_match_2', 'music_match_3', 'music_title', 'music_final_1', 'music_final_2', 'music_final_3', 'music_end'],
}

# How the real thing behaves. For each group:
#   sec    length of the file
#   atk    rise to the first peak, ms. A mitt, a block of ice or an iron bell answers within one or two thousandths; a body in soft snow does not
#   mid    middle of the spectrum in the first 60 ms, Hz, as the ear weighs it (K). Snow and wool sit at 0.4 to 2.5 kHz, iron above 1 kHz
#   drop   for hits: time until the level is 20 dB down, ms. Padding: a few hundredths of a second. Iron: tenths
#   fall   for what goes on: time until only a hundredth of the energy is still to come, ms
REAL = {
    'step': dict(sec=(0.2, 0.36), atk=(0, 9), mid=(700, 2600), fall=(50, 190)),
    'slide': dict(sec=(0.5, 0.9), atk=(0, 40), mid=(700, 3000), fall=(280, 620)),
    'jump': dict(sec=(0.3, 0.55), atk=(0, 12), mid=(600, 2600), fall=(80, 330)),
    'land': dict(sec=(0.4, 0.75), atk=(0, 12), mid=(400, 1800), drop=(40, 220)),
    'pack': dict(sec=(0.3, 0.6), atk=(0, 45), mid=(700, 2800), fall=(120, 420)),
    'catch_s': dict(sec=(0.35, 0.8), atk=(0, 1.5), mid=(550, 2200), drop=(25, 110)),
    'catch_m': dict(sec=(0.5, 1.1), atk=(0, 1.5), mid=(400, 1900), drop=(35, 150)),
    'catch_l': dict(sec=(0.8, 1.6), atk=(0, 2), mid=(330, 1600), drop=(60, 200)),
    'perfect': dict(sec=(2.0, 3.2)),
    'miss': dict(sec=(0.25, 0.6), atk=(0, 4), mid=(350, 1800), drop=(25, 200)),
    'whoosh_s': dict(sec=(0.3, 0.5)), 'whoosh_m': dict(sec=(0.35, 0.6)), 'whoosh_l': dict(sec=(0.45, 0.75)),
    'throw_s': dict(sec=(0.35, 0.6), atk=(0, 25), mid=(1100, 4000), fall=(80, 260)),
    'throw_m': dict(sec=(0.45, 0.8), atk=(0, 35), mid=(700, 3000), fall=(110, 340)),
    'throw_l': dict(sec=(0.6, 1.1), atk=(0, 45), mid=(450, 2200), fall=(150, 480)),
    'bounce': dict(sec=(0.5, 0.9), atk=(0, 4), mid=(500, 2400), drop=(50, 220)),
    'ice': dict(sec=(0.9, 1.8), atk=(0, 2.5), mid=(650, 2600), drop=(60, 420)),
    'crumble': dict(sec=(0.9, 1.6), atk=(0, 10), mid=(500, 2600), fall=(350, 1000)),
    'burst_s': dict(sec=(0.6, 1.2), atk=(0, 6), mid=(700, 2800), fall=(100, 420)),
    'burst_m': dict(sec=(1.2, 2.4), atk=(0, 7), mid=(500, 2500), fall=(250, 1000)),
    'burst_l': dict(sec=(2.2, 3.9), atk=(0, 9), mid=(350, 2200), fall=(700, 2000)),
    'bank': dict(sec=(2.0, 3.3), atk=(2, 40), mid=(250, 1500), fall=(300, 2300)),
    'bell': dict(sec=(0.4, 1.3), atk=(0, 2.5), mid=(900, 3600), fall=(130, 600)),
    'cheer': dict(sec=(3.9, 4.1), atk=(0, 60)), 'hush': dict(sec=(1.8, 3.0)), 'horn': dict(sec=(3.5, 5.6)), 'horn_end': dict(sec=(3.0, 5.6)),
    'ready': dict(sec=(0.7, 1.0)), 'echo': dict(sec=(1.1, 1.35)), 'time_stop': dict(sec=(0.6, 0.8)), 'crystal': dict(sec=(0.9, 1.25), atk=(0, 4)),
    'time_tick': dict(sec=(0.08, 0.16), atk=(0, 1.5), mid=(1500, 6000), drop=(5, 45)), 'time_go': dict(sec=(0.5, 0.75), atk=(0, 1.5), mid=(1300, 4500)),
    'crystal_bounce': dict(sec=(0.5, 0.8), atk=(0, 1.5), mid=(1200, 4500), drop=(40, 260)),
    'ui_move': dict(sec=(0.03, 0.2), atk=(0, 3)), 'ui_ok': dict(sec=(0.1, 0.45), atk=(0, 3)), 'ui_back': dict(sec=(0.1, 0.45), atk=(0, 3)),
    'plate': dict(sec=(0.4, 0.9), atk=(0, 4)), 'unlock': dict(sec=(1.8, 3.6)), 'match_won': dict(sec=(4.0, 5.6)), 'match_lost': dict(sec=(3.0, 4.6)),
}
NO_NOTE = ('step', 'slide', 'jump', 'land', 'pack', 'catch', 'miss', 'whoosh', 'throw', 'bounce', 'crumble', 'burst', 'bank', 'skid', 'swing', 'fly', 'skim',
           'claps', 'wind', 'night')                               # snow, wool and air never sing a note
STEADY = dict(swing_loop=0.6, fly_loop=0.8, skim_loop=1.5, skid_loop=1.8, bells_3_loop=1.2, claps_3_loop=1.0, bells_2_loop=2.2, claps_2_loop=1.6)

bad = []


def ok(cond, name, what):
    if not cond:
        bad.append(f'{name}: {what}')
    return cond


def expand(words):
    out = []
    for w in words:
        base, _, letters = w.partition(' ')
        out += [f'{base}_{c}' for c in letters] if letters else [base]
    return out


def group_of(name):
    return name if name in book.SHOTS or name in book.LOOPS or name in book.MUSIC or name[-2] != '_' else name[:-2]


def header(path):
    """Bit rate, sample rate and channels from the frames of an MP3, without help."""
    d = open(path, 'rb').read()
    i, rates, info = 0, [], None
    table = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0]
    while i + 4 < len(d):
        if d[i] == 255 and d[i + 1] & 0xE6 == 0xE2:
            br, sr = table[d[i + 2] >> 4], (44100, 48000, 32000, 0)[(d[i + 2] >> 2) & 3]
            if br and sr:
                rates.append(br)
                info = sr, 1 if d[i + 3] >> 6 == 3 else 2
                i += 144000 * br // sr + ((d[i + 2] >> 1) & 1)
                continue
        i += 1
    return (np.mean(rates), *info) if rates else (0, 0, 0)


# ---------------------------------------------------------------- one file

def general(name, x):
    g = group_of(name)
    lp_ = book.goes_round(name)
    spec = book.recipe(g)
    path = os.path.join(OUT, name + '.mp3')
    rate, sr, ch = header(path)
    ok(sr == 44100 and ch == 2 and 120 <= rate <= 200, name, f'is {rate:.0f} kbit/s, {sr} Hz, {ch} channels')
    pk = np.abs(x).max()
    ok(me.dbs(pk) <= -0.75, name, f'peaks at {me.dbs(pk):.2f} dBFS')
    flat = np.abs(np.diff(x, axis=0)) < 1e-7
    top = np.abs(x[1:]) > 0.98 * pk
    ok(int((flat & top).sum()) < 4, name, 'has flat tops (clipped)')
    ok(np.abs(x.mean(0)).max() < 10 ** (-60 / 20), name, f'DC {me.dbs(np.abs(x.mean(0)).max()):.0f} dBFS')
    p, f = me.spectrum(x)
    ok(10 * np.log10(p[f < 20].sum() / p.sum() + 1e-12) < -28, name, 'too much below 20 Hz')
    if lp_:
        l = me.average(me.loop_of(name, x))
        goal = spec['level']
    else:
        if name in book.MUSIC:
            import music
            l, v, exact = music.gated(x), (), False
        else:
            l, v, exact = loudness(x, spec['win']), spec['vary'], spec['exact']
        goal = spec['level'] + (v[book.files_of(g).index(name) % len(v)] if v else 0)
        on = me.onset(x, -46 if exact else -40)
        ok(on <= 3 or name in book.MUSIC, name, f'starts after {on:.1f} ms')
        end = np.abs(x[-N(0.002):]).max()
        ok(me.dbs(end) < -56 and me.dbs(end) < me.dbs(pk) - 48, name, f'does not end in silence ({me.dbs(end):.0f} dBFS)')
    ok(abs(l - goal) < 0.8, name, f'loudness {l:.1f} instead of {goal:.1f} LUFS')
    # the game pans everything and phones play it in mono: nothing may vanish or lean to one side
    y = me.loop_of(name, x) if lp_ else x
    k = (kweight(y) ** 2).sum(0)
    lost = 10 * np.log10(k.sum() / (2 * (kweight(y.mean(1)[:, None]) ** 2).sum()))
    ok(lost < (3.0 if name.startswith(('wind', 'night', 'hush')) else 2.2), name, f'loses {lost:.1f} dB in mono')
    ok(abs(10 * np.log10(k[0] / k[1])) < 2.5, name, f'leans to one side by {10 * np.log10(k[0] / k[1]):.1f} dB')
    if g.startswith(NO_NOTE):
        d, hz = me.tone(me.loop_of(name, x) if lp_ else x)
        ok(d < 10.5, name, f'has a note in it: {d:.1f} dB at {hz:.0f} Hz')
    return l, me.dbs(pk)


def nature(name, x):
    """Against the table of the real thing."""
    r = REAL.get(group_of(name))
    if not r:
        return ''
    k = kweight(x)
    a, mid, f, d = me.attack(x), me.centroid(k, 0, 0.06), me.fall(x, 20, weighted=True), me.drop(x, 20)
    sec = len(x) / SR
    for key, val, unit in (('sec', sec, 's'), ('atk', a, 'ms'), ('mid', mid, 'Hz'), ('fall', f, 'ms'), ('drop', d, 'ms')):
        if r.get(key):
            ok(r[key][0] <= val <= r[key][1], name, f'{key} {val:.1f} {unit}, the real thing has {r[key][0]} to {r[key][1]}')
    return f'{sec:5.2f} s  rise {a:4.1f} ms  middle {mid:5.0f} Hz  20 dB down after {d:4.0f} ms, energy after {f:4.0f}'


def looped(name, x):
    i = me.loops()[name]
    n, at = int(round(i['length'] * SR)), int(round(i['offset'] * SR))
    ok(n == i['samples'] and at == i['offsetSamples'] and n == N(book.recipe(name)['sec']), name, 'loops.json does not fit the recipe')
    ok(at >= 2205 and at + n + 2205 <= len(x), name, 'too little run-in or run-out')
    # the sound round the start and the sound round the end must be the same sound, whatever a decoder adds in front
    w = 2000
    a, b = x[at - w:at + w].ravel(), x[at + n - w:at + n + w].ravel()
    c = float(np.corrcoef(a, b)[0, 1])
    ok(c > 0.95, name, f'start and end do not match (correlation {c:.3f})')
    if name in book.MUSIC:                                              # follow.py compares its join with its other bar lines
        return f"{i['length']:5.1f} s  join {c:.4f}"
    s = me.seam(name, x)
    ok(s['spectral'] < max(1.6, s['worst']) and s['step'] < 1.3 and abs(s['level']) < s['usual'] + 1.0, name, f'the join can be heard: {s}')
    wob = me.wobble(me.loop_of(name, x))
    if name in STEADY:
        ok(wob < STEADY[name], name, f'is not steady: {wob:.1f} dB')
    return f"{i['length']:5.1f} s  join {c:.4f}  step {s['step']:.2f}  spectrum x{s['spectral']:.2f} (elsewhere up to {s['worst']:.2f})  moves {wob:.1f} dB"


# ---------------------------------------------------------------- the promises of single sounds

def low_peak(x, hi=260):
    p, f = me.spectrum(x[:N(0.25)], 1 << 16)
    p = uniform_filter1d(p, 9)
    i = (f > 30) & (f < hi)
    return float(f[i][np.argmax(p[i])])


def partials(x, lo=300, hi=9000, count=8, apart=0.045):
    """The strongest narrow lines: (Hz, dB)."""
    p, f = me.spectrum(x, 1 << 17)
    i = (f > lo) & (f < hi)
    p, f = p[i], f[i]
    out = []
    p = p.copy()
    top = p.max()
    while len(out) < count:
        k = int(np.argmax(p))
        if p[k] < top * 1e-5:
            break
        out.append((float(f[k]), 10 * np.log10(p[k] / top)))
        p[(f > f[k] * (1 - apart)) & (f < f[k] * (1 + apart))] = 0
    return out


def is_catch(name, x):
    d = me.second(x)
    ok(d < 8, name, f'something hits again right after it and stands {d:.0f} dB out: this must be one blow')
    return f'one blow: what follows never rises by more than {d:.0f} dB'


def is_perfect(name, x):
    import hands
    e = me.envelope(x, 1.0)
    hit = float(np.argmax(e > 0.5 * e[:N(0.2)].max())) / SR
    ok(abs(hit - hands.HIT) < 0.003, name, f'the hit comes at {hit * 1000:.1f} ms, promised {hands.HIT * 1000:.0f}')
    b = N(hands.HIT)
    peak, breath, gap = me.dbs(e[b:b + N(0.03)].max()), me.dbs(e[b - N(0.02):b - N(0.009)].max()), me.dbs(e[b - N(0.0065):b - N(0.0015)].min())
    ok(gap < breath - 10 and gap < peak - 28, name, f'no vacuum: breath {breath:.0f}, gap {gap:.0f}, hit {peak:.0f} dB')
    ok(-32 < breath - peak < -9, name, f'breath {breath - peak:.0f} dB under the hit')
    want = note(hands.NOTES['abc'.index(name[-1])])
    ps = partials(x[N(0.35):N(1.6)])
    f1 = ps[0][0]
    ok(abs(1200 * np.log2(f1 / want)) < 12, name, f'rings at {f1:.0f} instead of {want:.0f} Hz')
    early = partials(x[b + N(0.04):b + N(0.5)], count=12)
    ratio = [p for p, d in early if d > -34]
    second = min((p / f1 for p in ratio if p > 1.9 * f1), default=0, key=lambda q: abs(q - 2.43))
    ok(2.3 < second < 2.56, name, f'the second mode lies at {second:.2f}: a thick bar of ice has 2.4, a chime 2.76, a bell 2.0')
    t1 = me.ringing(x, f1, 0.4)
    lost = [float(np.diff(me.dbs(uniform_filter1d(me.partial(x, f), N(0.05))[[N(0.4), N(0.1)]]))[0]) for f in (f1, f1 * second)]
    ok(1.2 < t1 < 3.2, name, f'ring dies in {t1:.1f} s')
    ok(lost[1] > lost[0] + 4, name, f'in 0.3 s the note loses {lost[0]:.0f} dB and its glass {lost[1]:.0f}: ice swallows the top first')
    d = me.second(x, hands.HIT)
    ok(d < 8, name, f'something hits again right after it and stands {d:.0f} dB out')
    lead = me.dbs(e[b + N(0.3)]) - peak
    ok(-26 < lead < -10, name, f'the ring hangs {lead:.0f} dB under the hit')
    return f'hit {hit * 1000:.0f} ms, gap {gap - peak:.0f} dB, {f1:.0f} Hz for {t1:.1f} s, second mode x{second:.2f}, ' \
        f'after 0.3 s {lost[0]:.0f} and {lost[1]:.0f} dB less, ring {lead:.0f} dB'


def is_whoosh(name, x):
    import ball
    p = (kweight(x) ** 2).sum(1)
    w = np.hanning(N(0.036))
    e = np.sqrt(np.convolve(p, w / w.sum(), 'same'))
    top = float(np.argmax(e)) / SR
    on = np.where(e > e.max() / 2)[0]
    wide = (on[-1] - on[0]) / SR * 1000
    ok(abs(top - ball.PASS) < 0.012, name, f'passes at {top * 1000:.0f} ms, promised {ball.PASS * 1000:.0f}')
    ok(35 < wide < 150, name, f'the moment is {wide:.0f} ms wide')
    a, b = me.centroid(kweight(x), top - 0.1, top - 0.04), me.centroid(kweight(x), top + 0.05, top + 0.12)
    ok(b < a * 1.12, name, f'does not sink as it leaves ({a:.0f} to {b:.0f} Hz)')
    return f'passes at {top * 1000:.0f} ms, {wide:.0f} ms wide, middle {a:.0f} -> {b:.0f} Hz'


def is_swing(name, x):
    y = me.loop_of(name, x)
    ok(np.abs(y[:, 0] - y[:, 1]).max() < 0.01 * np.abs(y).max(), name, 'is not the same in both ears')
    p, f = me.spectrum(y)
    c = 160 * 2 ** (np.arange(15) / 3)
    b = np.array([10 * np.log10(p[(f >= q / 1.122) & (f < q * 1.122)].sum()) for q in c])
    ok(b.min() > b.max() - 15, name, f'thin between 150 Hz and 4 kHz: {np.round(b - b.max()).astype(int)}')
    ok(np.abs(np.diff(b)).max() < 4, name, 'has a hole or a bump in its spectrum')
    return 'third octaves 160 Hz to 4 kHz: ' + ' '.join(f'{v:.0f}' for v in b - b.max())


def is_ice(name, x):
    """The cry in the wall: does 2.4 kHz come before 1 kHz, and that before 400 Hz?"""
    m = x[:N(0.8)]
    at = []
    for hz in (2400, 1000, 420):
        p = uniform_filter1d((bp(m, hz / 1.15, hz * 1.15, 2) ** 2).sum(1), N(0.006))
        p = p[N(0.03):]                                                    # behind the knock
        q = p > 0.25 * p.max()
        at.append(float((np.arange(len(p)) * p * q).sum() / (p * q).sum()) / SR + 0.03)
    ok(at[0] < at[2], name, f'does not sing downwards: {[round(a * 1000) for a in at]} ms')
    e = me.dbs(me.envelope(kweight(x), 30))
    late = e[N(0.3)] - e.max()
    ok(-34 < late < -12, name, f'after 0.3 s the wall is at {late:.0f} dB')
    return f'2.4 / 1 / 0.4 kHz at {at[0] * 1000:.0f} / {at[1] * 1000:.0f} / {at[2] * 1000:.0f} ms, {late:.0f} dB after 0.3 s'


def is_bell(name, x):
    ps = partials(x[:N(0.4)], 280, 8000, 6)
    f = sorted(p for p, d in ps if d > -24)
    r = [b / f[0] for b in f[1:]]
    off = np.mean([abs(q - round(q)) for q in r]) if r else 0
    ok(len(f) >= 4, name, f'only {len(f)} partials: not iron')
    ok(off > 0.12, name, 'its partials are in tune')
    return f'{f[0]:.0f} Hz x ' + ' '.join(f'{q:.2f}' for q in r)


def is_bank(name, x):
    """Big and soft first, and then something to laugh about."""
    e = me.dbs(me.envelope(kweight(x), 12))
    base = me.dbs(uniform_filter1d(me.envelope(kweight(x), 12), N(0.3)))
    j, hits = N(0.65), []
    while j < len(e) - N(0.05):
        if e[j] > base[max(0, j - N(0.02))] + 5 and e[j] > e.max() - 42:
            hits.append(j / SR)
            j += N(0.09)
        j += 40
    ok(len(hits) >= 3, name, f'only {len(hits)} remarks after the fall')
    return 'remarks at ' + ' '.join(f'{h:.2f}' for h in hits)


def is_horn(name, x):
    """The notes of a natural horn on D, in the right order."""
    want = dict(horn=[(0.15, 'A3'), (0.7, 'D4'), (1.8, 'A4')], horn_end=[(0.12, 'D4'), (0.52, 'D4'), (1.2, 'A4'), (2.0, 'D4')])[name]
    said = []
    for at, q in want:
        s = x[N(at - 0.07):N(at + 0.07)].mean(1)
        c = np.correlate(s, s, 'full')[len(s) - 1:]
        lo, hi = int(SR / 700), int(SR / 150)
        k = lo + int(np.argmax(c[lo:hi]))
        f = SR / k
        while c[min(len(c) - 1, k // 2)] > 0.93 * c[k] and k // 2 > lo:
            k //= 2
            f = SR / k
        cents = 1200 * np.log2(f / note(q))
        said.append(f'{q} {cents:+.0f}')
        ok(abs(cents) < 45, name, f'plays {f:.0f} Hz at {at} s where {q} should be')
    return 'cents off: ' + ', '.join(said)


def is_hush(name, x):
    e = me.dbs(me.envelope(kweight(x), 40))
    drop = e[:N(0.25)].max() - e[N(0.6)]
    ok(drop > 12, name, f'falls only {drop:.0f} dB in 0.6 s')
    return f'{drop:.0f} dB down after 0.6 s'


def is_ready(name, x):
    """Three notes climb and open into the octave."""
    said = []
    for q, at in (('E5', 0.065), ('A5', 0.13), ('D6', 0.195)):
        e = me.dbs(me.partial(x, note(q)))
        up = e[N(at + 0.02):N(at + 0.05)].max() - e[N(at - 0.03)]
        ok(up > 5, name, f'{q} does not come in at {at} s (rises by {up:.0f} dB)')
        said.append(f'{q} +{up:.0f} dB')
    hi = me.octaves(x[N(0.2):N(0.4)])
    ok(10 * np.log10((10 ** (hi[6:8] / 10)).sum()) > -14, name, 'has nothing between 1.4 and 5.6 kHz to cut through')
    return ', '.join(said)


def is_echo(name, x):
    """The same again after 0.6 s, but paler."""
    import special
    k, at = kweight(x), special.AGAIN
    e = me.dbs(me.envelope(k, 20))
    first, before, again = e[:N(0.1)].max(), e[N(at - 0.05):N(at - 0.012)].max(), e[N(at):N(at + 0.09)].max()
    ok(again > before + 4, name, f'nothing comes at {at} s ({again - before:.0f} dB over what was there)')
    ok(-18 < again - first < -4, name, f'the double is {first - again:.0f} dB weaker')
    top = [me.dbs(np.sqrt((hp(x, 3000, 4)[N(a):N(a + 0.15)] ** 2).mean())) for a in (0, at)]
    ok(top[1] < top[0] - 14, name, 'the double is not pale')
    return f'comes back after {at} s, {first - again:.0f} dB weaker, its top {top[0] - top[1]:.0f} dB'


def is_stop(name, x):
    import special
    e = me.dbs(me.envelope(kweight(x), 8))
    b = N(special.STOP)
    top, gone, frost = e[:b].max(), e[b + N(0.03):b + N(0.05)].min(), e[b + N(0.06):b + N(0.35)].max()
    ok(int(np.argmax(e)) > b - N(0.05), name, 'is not loudest where it is cut off')
    ok(gone < top - 30, name, f'does not stop: still {top - gone:.0f} dB down after 40 ms')
    ok(-40 < frost - top < -12, name, f'the frost is {top - frost:.0f} dB under the rush')
    return f'cut off at {special.STOP * 1000:.0f} ms, {top - gone:.0f} dB in 40 ms, frost {top - frost:.0f} dB under it'


def is_bounce(name, x):
    import special
    want = note(special.COUNT['abc'.index(name[-1])])
    f1 = partials(x[N(0.05):N(0.4)], 800)[0][0]
    ok(abs(1200 * np.log2(f1 / want)) < 15, name, f'rings at {f1:.0f} instead of {want:.0f} Hz')
    p, f = me.spectrum(x[:N(0.15)])
    glass = 10 * np.log10(p[f > 1.6 * f1].sum() / p[(f > 0.9 * f1) & (f < 1.1 * f1)].sum())
    ok(glass > 0, name, f'is a tone and not glass: only {glass:.0f} dB above its note')
    return f'{f1:.0f} Hz, its glass {glass:+.0f} dB against the note'


SPECIAL = dict(ready=is_ready, echo=is_echo, time_stop=is_stop, crystal_bounce=is_bounce, catch_s=is_catch, catch_m=is_catch, catch_l=is_catch, perfect=is_perfect,
        whoosh_s=is_whoosh, whoosh_m=is_whoosh, whoosh_l=is_whoosh,
               swing_loop=is_swing, ice=is_ice, bell=is_bell, bank=is_bank,
               horn=is_horn, horn_end=is_horn, hush=is_hush)


def one(name):
    x = me.load(name)
    l, pk = general(name, x)
    line = f'{name:14s} {l:6.1f} LUFS  peak {pk:5.1f}  ' + (looped(name, x) if book.goes_round(name) else nature(name, x))
    fn = SPECIAL.get(group_of(name))
    return line + ('\n' + ' ' * 38 + fn(name, x) if fn else ''), l


# ---------------------------------------------------------------- one against another

def variants(names):
    """Variants must differ, but stay one family."""
    said = []
    for g in dict.fromkeys(group_of(n) for n in names):
        fam = [n for n in names if group_of(n) == g]
        if len(fam) < 2:
            continue
        xs = [me.load(n) for n in fam]
        d = [me.apart(a, b) for i, a in enumerate(xs) for b in xs[i + 1:]]
        k = [abs(np.corrcoef(a.mean(1)[:m], b.mean(1)[:m])[0, 1]) for i, a in enumerate(xs) for b in xs[i + 1:] for m in [min(len(a), len(b), N(0.3))]]
        ok(min(d) > 1.9, g, f'two variants are nearly the same ({min(d):.1f} dB apart; the same recipe with other dice gives 1.4 to 3)')
        ok(max(d) < (14 if g in ('bell', 'perfect') else 8), g, f'two variants do not belong together ({max(d):.1f} dB apart)')
        ok(max(k) < 0.9, g, f'two variants share a waveform (correlation {max(k):.2f})')
        said.append(f'{g} {min(d):.1f}-{max(d):.1f}')
    return 'apart (mean dB between fingerprints): ' + ', '.join(said)


def balance(l):
    """The order in which things may be loud."""
    m = lambda g: [v for n, v in l.items() if group_of(n) == g]
    top = lambda *gs: max(v for g in gs for v in m(g))
    low = lambda *gs: min(v for g in gs for v in m(g))
    for what, cond in (
            ('steps at least 5 dB under the smallest catch', top('step') < low('catch_s') - 5),
            ('catches grow with the ball', top('catch_s') < low('catch_m') and top('catch_m') < low('catch_l')),
            ('perfect above every catch', low('perfect') > top('catch_l') + 1),
            ('burst_l above every catch and the loudest of all', low('burst_l') > top('catch_l', 'perfect', 'bank', 'burst_m', 'cheer', 'match_won') + 0.5),
            ('bursts grow with the ball', top('burst_s') < low('burst_m') and top('burst_m') < low('burst_l')),
            ('throws under catches of their size', all(top('throw_' + s) < low('catch_' + s) for s in 'sml')),
            ('whooshes grow with the ball, clear of the swing and under the catch', all(low('swing_loop') + 4 < top('whoosh_' + s) < low('catch_' + s) + 0.5 for s in 'sml')
             and top('whoosh_s') < low('whoosh_m') and top('whoosh_m') < low('whoosh_l')),
            ('the crowd grows by 3 dB or more', all(l[f'{g}_{i + 1}_loop'] - l[f'{g}_{i}_loop'] > 3 for g in ('bells', 'claps') for i in (1, 2))),
            ('wind and night under everything', max(l['wind_loop'], l['night_loop']) <= -27),
            ('even a frenzy stays under the play', l['bells_3_loop'] < low('whoosh_s') - 3 and l['claps_3_loop'] < low('whoosh_s') - 3),
            ('menu under the game', top('ui_move', 'ui_ok', 'ui_back') < low('catch_s') - 3)):
        ok(cond, 'balance', 'broken: ' + what)
    # and on a laptop, which has nothing below 220 Hz
    small = {}
    for n in l:
        g = group_of(n)
        if g.startswith(('step', 'catch', 'perfect', 'burst', 'throw')):
            small.setdefault(g, []).append(loudness(hp(me.load(n), 220, 4), book.SHOTS[g]['win']))
    small = {g: float(np.mean(v)) for g, v in small.items()}
    ok(small['catch_s'] + 0.6 < small['catch_m'] and small['catch_m'] + 0.6 < small['catch_l'] < small['perfect'] - 1.5, 'balance',
       f'on a small speaker the catch does not grow: {small}')
    ok(small['burst_l'] == max(small.values()) and small['step'] < small['catch_s'] - 5, 'balance',
       f'wrong on a small speaker: {small}')
    # the thump goes down as the ball grows
    deep = [np.mean([low_peak(me.load(n)) for n in l if group_of(n) == g]) for g in ('catch_s', 'catch_m', 'catch_l')]
    ok(deep[0] > deep[1] * 1.15 and deep[1] > deep[2] * 1.12, 'catch', f'does not get deeper: {[round(d) for d in deep]} Hz')
    share = [np.mean([10 ** (me.octaves(me.load(n))[1] / 10) for n in l if group_of(n) == g]) for g in ('catch_s', 'catch_m', 'catch_l')]
    ok(share[0] < share[1] < share[2], 'catch', 'the big one has no more weight than the small one')
    return f'body of the catch: {deep[0]:.0f}, {deep[1]:.0f}, {deep[2]:.0f} Hz; share of the 63 Hz octave {share[0]:.0%}, {share[1]:.0%}, {share[2]:.0%}\non a laptop: ' \
        + ', '.join(f'{g} {v:.1f}' for g, v in small.items())


def main():
    words = [a for a in sys.argv[1:] if not a.startswith('-')]
    quiet = '-q' in sys.argv
    book.load()
    want = [n for part in WANTED.values() for n in expand(part)]
    names = [n for n in want if not words or any(n.startswith(w) for w in words)]
    for n in names:
        ok(os.path.exists(os.path.join(OUT, n + '.mp3')), n, 'is missing')
    here = [n for n in names if os.path.exists(os.path.join(OUT, n + '.mp3'))]
    with ThreadPoolExecutor(2) as pool:
        got = dict(zip(here, pool.map(one, here)))
    if not quiet:
        for n in here:
            print(got[n][0])
    l = {n: got[n][1] for n in here}
    if any(n not in book.MUSIC for n in here):
        print(variants(here))
    if all(n in here for n in book.MUSIC):
        print('\n'.join(follow.score_sheet(ok)))
    if not words and len(here) == len(want):
        print(balance(l))
        known = set(want) | {f for n in [*book.SHOTS, *book.LOOPS, *book.MUSIC] for f in book.files_of(n)}
        for f in os.listdir(OUT):
            ok(f == 'loops.json' or (f.endswith('.mp3') and f[:-4] in known), f, 'nobody asked for this file')
        ok(all(n in known for n in me.loops()), 'loops.json', 'knows loops that do not exist')
        size = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT))
        print(f'{len(here)} files, {size / 1e6:.2f} MB')
    print('\n'.join(['WRONG:'] + ['  ' + b for b in bad]) if bad else 'all good')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
