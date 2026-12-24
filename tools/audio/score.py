"""The music on paper.

One theme for the whole game, and it is a snowball. Two short notes and a long one: D F A, a rising triad. It rolls back, and
the next time it starts one step higher: E G B, F A C, G B D, A C E. In the match it gets as far as that and never home. At the
very end it takes the sixth step, B D F sharp, and the last note turns the whole thing from minor to major: that is the theme
complete. In the final it is turned around: the triad falls, and each time it falls one step deeper.

A line looks like "A4:1.5 G4:.5 F4:1 E4:1 | D4:3 E4:.5 G4:.5": name and length in beats, bar lines are checked. After a note:
! stronger, ? softer, ~ tied to the one before (same bow, same breath), ^ short.
"""
import numpy as np

from dsp import midi

SCALE = [0, 2, 3, 5, 7, 9, 10]            # D dorian, from D
NIGHT = [0, 2, 3, 5, 7, 8, 10]            # D minor


def line(text, at=0.0, v=0.7, shift=0, pick=0.0):
    """Text to notes [beat, length, midi, strength, options]. pick: beats of pickup before the first bar line."""
    out, t = [], at - pick
    for i, part in enumerate(text.replace('\n', ' ').split('|')):
        start = t
        for w in part.split():
            o, vel = {}, v
            while w[-1] in '!?~^':
                vel *= {'!': 1.15, '?': 0.8}.get(w[-1], 1)
                o.update({'~': {'slur': 1}, '^': {'short': 1}}.get(w[-1], {}))
                w = w[:-1]
            p, ln = w.split(':')
            for q in p.split('+'):
                if q != 'r':
                    out.append([t, float(ln), midi(q) + shift, min(1.0, vel), dict(o)])
            t += float(ln)
        want = pick if i == 0 and pick else 4.0
        if part.strip() and abs(t - start - want) > 1e-6:
            raise ValueError(f'bar {i} has {t - start} beats: {part}')
    return out


def krill(notes, start=-9.0, scale=SCALE):
    """What a village fiddler does to a long note: he touches the one above it on the way in."""
    out = []
    for a, ln, m, v, o in notes:
        if a < start or ln < 1.5 or o.get('slur'):
            out.append([a, ln, m, v, dict(o)])
            continue
        out += [[a, 0.17, m, v, dict(o)], [a + 0.17, 0.11, step(m, 1, scale), v, {'slur': 1}], [a + 0.28, ln - 0.28, m, v, {'slur': 1}]]
    return out


def arcs(notes, *spans):
    """Shape phrases: (from beat, to beat, strength at the start, at the top, at the end, where the top is 0..1)."""
    for a, b, v0, v1, v2, top in spans:
        for q in notes:
            if a <= q[0] < b:
                u = (q[0] - a) / (b - a)
                q[3] = float(np.clip(q[3] * np.interp(u, [0, top, 1], [v0, v1, v2]), 0.05, 1.0))
    return notes


def step(root, k, scale):
    """k steps up the scale from a note of it (midi)."""
    pc = [(2 + s) % 12 for s in scale]
    i = pc.index(root % 12)
    return root + sum(((pc[(j + 1) % 7] - pc[j % 7]) % 12) * (1 if k > 0 else -1) for j in (range(i, i + k) if k > 0 else range(i + k, i)))


# ---------------------------------------------------------------- the theme

CLIMB = """D4:.5 F4:.5~ | A4:1.5! G4:.5~ F4:1 E4:1~ | D4:3 E4:.5 G4:.5~ | B4:1.5! A4:.5~ G4:1 F4:1~ | E4:3 F4:.5 A4:.5~ |
C5:1.5! B4:.5~ C5:1 G4:.5 B4:.5~ | D5:1.5! C5:.5~ D5:1 A4:.5 C5:.5~ | E5:1.5! D5:.5~ C5:1 B4:1~ | A4:2.7 r:.3 r:1"""
# the second time it does not roll back: a step higher with every bar, and then it cannot stay up there
AGAIN = """D4:.5 F4:.5~ | A4:1.5! G4:.5~ A4:1 E4:.5 G4:.5~ | B4:1.5! A4:.5~ B4:1 F4:.5 A4:.5~ | C5:1.5! B4:.5~ C5:1 G4:.5 B4:.5~ |
D5:1.5! C5:.5~ D5:1 A4:.5 C5:.5~ | E5:1.5! D5:.5~ C5:1 D5:1 | E5:2! D5:.5 C5:.5~ B4:1 | C5:1.5 B4:.5~ A4:1 G4:1~ | A4:2.7 r:.3 r:1"""
# chords of the match, root of the bass and how the bar is divided
MATCH = ['D', 'D', 'G', 'C', 'F', 'G', 'C', 'A'] + ['D', 'E/D', 'F/D', 'G/D', 'C', 'A', 'F G', 'A']

# the final: turned around. It falls, and climbs back in vain; in the second half the old rising form fights its way up again
FALL = """A4:.5 F4:.5~ | D4:1.5! E4:.5~ F4:1 G4:1~ | A4:3 G4:.5 E4:.5~ | C4:1.5! D4:.5~ E4:1 F4:1~ | G4:3 F4:.5 D4:.5~ |
Bb3:1.5! C4:.5~ Bb3:1 E4:.5 C4:.5~ | A3:1.5! Bb3:.5~ A3:1 D4:.5 Bb3:.5~ | G3:1.5! A3:.5~ Bb3:1 D4:1~ | C#4:2.7 r:.3 r:1"""
STRIFE = """A4:.5 F4:.5~ | D4:1.5! E4:.5~ D4:1 G4:.5 E4:.5~ | C4:1.5! D4:.5~ C4:1 F4:.5 D4:.5~ | Bb3:1.5! C4:.5~ Bb3:1 E4:.5 C4:.5~ |
A3:2.7! r:.3 G3:.5 Bb3:.5~ | D4:1.5! C4:.5~ D4:1 A3:.5 C#4:.5~ | E4:1.5! D4:.5~ E4:1 Bb3:.5 D4:.5~ | F4:1.5! E4:.5~ F4:1 C#4:.5 E4:.5~ | G4:1.5! F4:.5~ E4:1.0 r:1"""
FINAL = ['D', 'D', 'C', 'C', 'Bb', 'F/A', 'G', 'A'] + ['D', 'C', 'Bb', 'F/A', 'G', 'A', 'Bb', 'A']

# the title: early morning, nobody up yet. The kantele tries three steps, thinks better of it and sits down again; then the low
# string takes the tune, the kantele answers in the gaps, and together they touch the fourth step, very softly, and let it go
MORNING = """D4:.5 F4:.5 | A4:2.5! G4:.5 F4:.5 E4:.5 | D4:3 E4:.5 G4:.5 | B4:2.5! A4:.5 G4:.5 F4:.5 | E4:3 F4:.5 A4:.5 |
C5:.16 D5:.12 C5:2.22! B4:.5 A4:.5 G4:.5 | A4:1.5 G4:.5 F4:1 D4:1 | E4:2.5 F4:.5 G4:1 | E4:4"""
ANSWERS = """r:1 D5:.5 C5:.5 A4:2 | r:1 F4:.5 A4:.5 D5:2 | r:1 D5:.5 B4:.5 G4:2 | r:1 C5:.5 B4:.5 G4:1 F4:.5 A4:.5 |
C5:2.5! B4:.5 C5:.5 G4:.25 B4:.25 | D5:3! r:1 | C5:1.5 B4:.5 A4:1 G4:1 | A4:4"""
LEFT = """D3:1 A3:3 | D3:1.5 A3:2.5 | G2:1 D3:1 B3:2 | C3:1.5 G3:2.5 | F2:1 C3:1 A3:2 | D3:1.5 F3:.5 A3:2 | A2:1 E3:1 C4:2 | A2:1.5 E3:.5 A3:2 |
D3:4 | D3+A3:4 | G2:2 D3:2 | C3:1.5 G3:2.5 | F2:1 C3:1 A3:2 | G2+D3:1.5 B3:2.5 | A2:1 E3:1 C4:2 | A2+E3:1.5 A3:2.5"""
LOW = """D3:.5 F3:.5~ | A3:2.5! G3:.5~ F3:.5~ E3:.5~ | D3:3 E3:.5 G3:.5~ | B3:2.5! A3:.5~ G3:.5~ F3:.5~ | E3:3 r:1 |
A3:2 G3:1~ F3:1~ | G3:3 D3:1~ | E3:2 C3:2~ | A2:3.4 r:.6"""

# the end: all six steps, and home
WHOLE = """D4:.5 F4:.5~ | A4:1.5! G4:.5~ F4:1 E4:1~ | D4:3 E4:.5 G4:.5~ | B4:1.5! A4:.5~ G4:1 F4:1~ | E4:3 F4:.5 A4:.5~ |
C5:1.5! B4:.5~ C5:1 G4:.5 B4:.5~ | D5:1.5! C5:.5~ D5:1 A4:.5 C5:.5~ | E5:1.5! D5:.5~ E5:1 B4:.5 D5:.5~ | F#5:2.5! E5:.5~ D5:1~ |
E5:1.5 D5:.5~ B4:1 A4:1~ | D5:3.6! r:.4"""
HOME = ['D', 'D', 'G', 'C', 'F', 'G', 'A', 'D', 'G A', 'D']
BRIGHT = [0, 2, 4, 5, 7, 9, 11]           # the scale of the bars that have turned to major
# the second horn, a third or so below, from the third step on
BESIDE = """A4:1.5! G4:.5~ A4:1 E4:.5 G4:.5~ | B4:1.5! A4:.5~ B4:1 F4:.5 A4:.5~ | C5:1.5! B4:.5~ C5:1 G4:.5 B4:.5~ | D5:2.5! C#5:.5~ A4:1~ | G4:2 F#4:1~ E4:1~ | F#4:3.6! r:.4"""
UNDER = """D3+A3:2 D4:2 | D3:1 A3:3 | G2+D3:2 B3:2 | C3+G3:1.5 C4:2.5 | F2+C3:2 A3:2 | G2+D3:2 B3:2 | A2+E3:2 C4:2 | D3+A3:1.5 F#4:2.5 | G2+D3:2 A2+E3:2 | D3+A3+D4+F#4+A4:4"""
# and then everybody has gone quiet, and the kantele says it once more, for the two of them
MITTS = """D4:.5 F#4:.5 | A4:2.5! G4:.5 F#4:.5 E4:.5 | D4:2? A4:2? | D5:4?"""
MITTS_LOW = """D3:1 A3:3 | D3+A3:4 | D2+D3+A3+F#4:4"""


# ---------------------------------------------------------------- what lies under it

BASS = {'D': 38, 'E': 40, 'F': 41, 'G': 43, 'A': 45, 'Bb': 46, 'C': 36, 'B': 47}


def bars(names, deep=False):
    """'F G' shares a bar, 'G/D' has another bass: a list of (beat, length, root, bass). deep: everything above the low D goes
    an octave down, which makes D C Bb A G one long staircase into the cellar."""
    out = []
    for i, w in enumerate(names):
        ws = w.split()
        for j, c in enumerate(ws):
            root, _, low = c.partition('/')
            b = BASS[low or root]
            out.append((4.0 * i + 4.0 * j / len(ws), 4.0 / len(ws), BASS[root], b - 12 if deep and b > 38 else b))
    return out


def at_bar(chords, beat):
    return [c for c in chords if c[0] <= beat + 1e-6][-1]


def pulse(chords, r):
    """The plucked pulse of the first layer: long short, three and three and two. Root, root, fifth; at the end of every
    fourth bar it walks on."""
    out = []
    for b in range(16):
        c = at_bar(chords, 4 * b)
        for e, ln, k, v in ((0, 1.45, 0, 0.8), (3, 1.3, 0, 0.52), (6, 0.9, 7, 0.56)):
            root = at_bar(chords, 4 * b + e / 2)[3]
            if b % 4 == 3 and e == 6:
                continue
            up = 12 if root <= 38 and e == 3 and b % 2 else 0
            out.append([4 * b + e / 2, ln, root + k + up, v * r.uniform(0.92, 1.06), {}])
        if b % 4 == 3:
            nxt = at_bar(chords, (4 * b + 4) % 64)[3]
            fifth = c[3] + 7
            out += [[4 * b + 3, 0.5, fifth, 0.5, {}], [4 * b + 3.5, 0.45, nxt + (2 if nxt != 45 else -2), 0.46, {}]]
    return out


def tread(chords, r, scale):
    """The pulse of the final: long, long, short, and at the end of the bar a sigh, the sixth step falling to the fifth."""
    out = []
    for b in range(16):
        low = at_bar(chords, 4 * b)[3]
        while low < 38:
            low += 12
        if low > 47:
            low -= 12
        row = [(0, 1.45, 0, 0.86), (3, 0.45, 0, 0.5), (4, 0.95, 7, 0.62), (6, 0.45, 5, 0.56), (7, 0.45, 4, 0.46)]
        if b % 4 == 3:
            row = [(0, 1.45, 0, 0.86), (3, 0.45, 0, 0.5), (4, 0.45, 4, 0.56), (5, 0.45, 3, 0.5), (6, 0.45, 2, 0.6), (7, 0.45, 1, 0.5)]
        for e, ln, s, v in row:
            m = step(low, s, scale)
            if at_bar(chords, 4 * b)[2] == BASS['A'] and m % 12 == 0:
                m += 1
            out.append([4 * b + e / 2, ln, m, v * r.uniform(0.92, 1.06), {}])
    return out


# (eighth, length, step of the scale over the root, strength)
ROLL = [((0, 1, 0, .95), (1, .5, 0, .5), (1.5, .5, 0, .55), (2, 1, 1, .66), (3, 1, 2, .92), (4, 1, 2, .55), (5, 1, 1, .66), (6, 1, 0, .86), (7, 1, -1, .62)),
        ((0, 1, 0, .95), (1, 1, 0, .55), (2, 1, 1, .62), (3, 1, 2, .92), (4, .5, 1, .5), (4.5, .5, 2, .54), (5, 1, 1, .62), (6, 1, 0, .86), (7, .5, 0, .55),
                (7.5, .5, -1, .6)),
        ((0, 1.5, 0, .95), (1.5, .5, 0, .55), (2, 1, 2, .7), (3, 1, 4, .95), (4, 1, 2, .6), (5, 1, 1, .66), (6, 1, 0, .86), (7, 1, 1, .7))]
# turned around: it starts on top and digs down
DIG = [((0, 1, 2, .95), (1, .5, 2, .52), (1.5, .5, 2, .56), (2, 1, 1, .66), (3, 1, 0, .95), (4, .5, 0, .52), (4.5, .5, 0, .56), (5, 1, 1, .66), (6, 1, 2, .88),
        (7, 1, 1, .64)),
       ((0, .5, 2, .95), (.5, .5, 2, .5), (1, 1, 1, .6), (2, 1, 0, .66), (3, 1, 0, .95), (4, .5, 0, .52), (4.5, .5, 0, .56), (5, 1, 2, .7), (6, 1, 1, .88),
               (7, .5, 0, .58), (7.5, .5, -1, .64)),
       ((0, 1, 4, .95), (1, .5, 2, .52), (1.5, .5, 2, .56), (2, 1, 0, .7), (3, 1, 4, .95), (4, .5, 2, .52), (4.5, .5, 2, .56), (5, 1, 0, .7), (6, 1, 2, .9), (7, 1, 1, .7))]


def figure(chords, cells, order, scale, low=48, lead=None):
    """The urgent figure of the low strings. order: which cell each bar takes. lead: bars in which C has to be C sharp."""
    out = []
    for b, k in enumerate(order):
        if k is None:
            continue
        for e, ln, s, v in cells[k]:
            root = at_bar(chords, 4 * b + e / 2)[2]
            while root < low:
                root += 12
            m = step(root, s, scale[b] if isinstance(scale[0], list) else scale)
            if lead and b in lead and m % 12 == 0:
                m += 1
            out.append([4 * b + e / 2, ln / 2, m, v, {'short': 1}])
    return out


# strokes of the right hand over the strings: (eighth, down or up, strength)
HAND = [((0, 1, .5), (3, 1, .8), (4, 0, .36), (6, 1, .74), (7, 0, .42)), ((3, 1, .8), (4.5, 0, .34), (6, 1, .74), (7, 0, .42), (7.5, 1, .34)),
        ((0, 1, .56), (1.5, 0, .32), (3, 1, .8), (6, 1, .74), (7, 0, .4))]
FIST = [((2, 1, .74), (3, 0, .36), (6, 1, .82), (7, 0, .42)), ((2, 1, .74), (4.5, 0, .32), (6, 1, .82)),
        ((0, 1, .6), (2, 1, .7), (3, 0, .36), (5, 0, .34), (6, 1, .82), (7, 1, .5))]


def strums(chords, r, hands, order, scale, thirds=True, q=0.577, lead=None):
    """The kantele as a rhythm instrument: chords struck across the strings, down with the whole hand, up with two or three
    fingers, and laid still again before the next one. q: seconds per beat. lead: bars in which C has to be C sharp."""
    out = []
    for b, k in enumerate(order):
        if k is None:
            continue
        row = hands[k]
        for j, (e, down, v) in enumerate(row):
            root = at_bar(chords, 4 * b + e / 2)[2] % 12
            sc = scale[b] if isinstance(scale[0], list) else scale
            have = {root, step(48 + root, 4, sc) % 12} | ({step(48 + root, 2, sc) % 12} if thirds else set())
            strings_ = [m + (1 if lead and b in lead and m % 12 == 0 else 0) for m in range(57, 77) if m % 12 in have]
            hit = strings_[r.integers(0, 2):][:5] if down else strings_[::-1][r.integers(0, 2):][:3]
            free = ((row[j + 1][0] if j + 1 < len(row) else 8.5) - e) / 2
            t = 4 * b + e / 2 + (r.normal(0, 0.004) - 0.010) / q
            for i, m in enumerate(hit):
                out.append([t, free, m, v * r.uniform(0.85, 1.1) * (1 - 0.05 * i), {'stop': min(free * q - 0.01, 0.55)}])
                t += r.uniform(0.006, 0.011) / q
    return out


def drones(chords, up=0, v=0.6):
    """One long bow for every chord, neighbours on the same note tied together."""
    out = []
    for at, ln, root, low in chords:
        m = low + up
        if out and out[-1][2] == m and at % 8:
            out[-1][1] += ln
        else:
            out.append([at, ln, m, v, {'swell': 0.35, 'rise': 0.12, 'fall': 0.12}])
    return out
