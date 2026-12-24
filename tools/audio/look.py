"""Draws the finished MP3s, because nobody is listening while they are made. Pictures go to shots/audio/ (ignored by git).

python look.py catch_m perfect          a table and one picture of these (names or beginnings of names)
python look.py --name hands catch miss  the same, picture called hands.png
python look.py --zoom 0.1 catch         only the first 0.1 s
python look.py --sheet match            music: all layers together, bar lines, and the written tune laid over it (match final title end)
"""
import glob
import os
import sys

import dsp  # before numpy: it keeps every process to one thread
import numpy as np

import measure as me
from dsp import OUT, SHOTS, SR, N, loudness


def every():
    return sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(OUT, '*.mp3')))


def pick(words):
    al, out = every(), []
    for w in words:
        out += [n for n in al if n == w] or [n for n in al if n.startswith(w)]
    return list(dict.fromkeys(out)) if words else al


def table(names):
    print(f"{'name':15s} {'sec':>5s} {'peak':>5s} {'LUFS':>6s} {'on':>4s} {'atk':>5s} | {'centroid 0-15 -60 -200 -600 ms':>30s} | {'fall 10 20 40 dB':>17s} | "
          + ' '.join(f'{int(o) if o < 1000 else str(int(o / 1000)) + "k":>4}' for o in me.OCTAVES) + ' |   tone')
    for n in names:
        x = me.load(n)
        lp = n in me.loops()
        if lp:
            x = me.loop_of(n, x)
        c = [me.centroid(x, a, b) for a, b in ((0, 0.015), (0.015, 0.06), (0.06, 0.2), (0.2, 0.6))]
        f = [me.fall(x, b) for b in (10, 20, 40)]
        t = me.tone(x)
        print(f"{n:15s} {len(x) / SR:5.2f} {me.dbs(np.abs(x).max()):5.1f} {me.average(x) if lp else loudness(x):6.1f} {me.onset(x):4.1f} {me.attack(x):5.1f} | "
              + ' '.join(f'{v:7.0f}' for v in c) + ' | ' + ' '.join(f'{v:5.0f}' for v in f) + ' | ' + ' '.join(f'{v:4.0f}' for v in me.octaves(x))
              + f' | {t[0]:4.1f}@{t[1]:.0f}' + (f'  wobble {me.wobble(x):.1f}' if lp else ''))


def spectro(ax, x, d, fmin=30, span=66):
    """Log frequency, constant relative bandwidth: long windows for the low end, short for the top."""
    y = x.mean(1)
    cols, rows, size = 420, 190, 16384
    grid = np.exp(np.linspace(np.log(fmin), np.log(16000), rows))
    out = np.zeros((rows, cols))
    f1 = SR / size
    at = np.linspace(0, len(y), cols, endpoint=False).astype(int)
    for win, lo, hi in ((6144, 0, 90), (3072, 90, 260), (1536, 260, 800), (768, 800, 2200), (384, 2200, 20000)):
        pad = np.concatenate([np.zeros(win // 2), y, np.zeros(win)])
        w = np.hanning(win)
        c = np.empty((cols, size // 2 + 2))
        for k in range(0, cols, 70):
            s = np.abs(np.fft.rfft(np.stack([pad[i:i + win] * w for i in at[k:k + 70]]), size, axis=1)) ** 2 / (w ** 2).sum()
            c[k:k + 70, 0] = 0
            c[k:k + 70, 1:] = np.cumsum(s, 1)
        for j in np.where((grid >= lo) & (grid < hi))[0]:
            a, b = int(grid[j] * 0.965 / f1), int(grid[j] * 1.035 / f1) + 1
            out[j] = (c[:, b] - c[:, a]) / size
    z = 10 * np.log10(out + 1e-12)
    ax.imshow(z, origin='lower', aspect='auto', extent=[0, d, 0, rows], cmap='magma', vmin=z.max() - span, vmax=z.max() - 1)
    t = [50, 100, 200, 500, 1000, 2000, 5000, 10000]
    ax.set_yticks([np.log(q / fmin) / np.log(16000 / fmin) * rows for q in t])
    ax.set_yticklabels(['50', '100', '200', '500', '1k', '2k', '5k', '10k'], fontsize=6)
    ax.tick_params(labelsize=6, length=2, pad=1)


def picture(name, names, cols=3, zoom=None, size=(4.6, 3.5)):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    os.makedirs(SHOTS, exist_ok=True)
    cols = min(cols, len(names))
    rows = -(-len(names) // cols)
    fig, ax = plt.subplots(rows * 2, cols, figsize=(size[0] * cols, size[1] * rows), dpi=88, squeeze=False,
                           gridspec_kw=dict(height_ratios=[1, 2.3] * rows, hspace=0.2, wspace=0.09))
    for a in ax.flat:
        a.axis('off')
    for i, nm in enumerate(names):
        x = me.load(nm)
        if nm in me.loops():
            x = me.loop_of(nm, x)
        x = x[:N(zoom)] if zoom else x
        r, c = divmod(i, cols)
        up, dn = ax[2 * r][c], ax[2 * r + 1][c]
        up.axis('on'), dn.axis('on')
        d = len(x) / SR
        k = max(1, len(x) // 5000)
        t = np.arange(len(x)) / SR
        up.plot(t[::k], x[::k, 0], lw=0.35, color='#9db7dd')
        up.set_xlim(0, d), up.set_ylim(-1, 1), up.set_xticks([]), up.set_yticks([])
        e = up.twinx()                                                                      # level in three bands, 60 dB high
        for lo, hi, col in ((None, 220, '#c0392b'), (220, 2000, '#1e8449'), (2000, None, '#6c3483')):
            y = dsp.lp(x, hi, 2) if hi else x
            y = dsp.hp(y, lo, 2) if lo else y
            v = me.dbs(me.envelope(y, max(2.0, d * 8)))
            e.plot(t[::k], v[::k], lw=0.8, color=col)
        e.set_ylim(-62, 0), e.set_yticks([-40, -20]), e.tick_params(labelsize=5, length=1, pad=1)
        up.set_title(nm, fontsize=8, pad=2)
        spectro(dn, x, d)
        if c:
            dn.set_yticklabels([])
    p = os.path.join(SHOTS, name + '.png')
    fig.savefig(p, bbox_inches='tight', pad_inches=0.04)
    plt.close(fig)
    print('picture:', os.path.relpath(p, dsp.ROOT).replace(os.sep, '/'))


def sheet(piece):
    """Did they play what is written? The piece from 60 Hz to 5 kHz with its bars, and the tune drawn where it should be."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import book
    import follow
    import music
    book.load()
    names = follow.SETS.get(piece, ['music_' + piece])
    x = sum(follow.played(n) for n in names)
    stand, tune = music.TUNES[names[-1]]
    zero = stand.zero
    fig, ax = plt.subplots(2, 1, figsize=(26, 12), dpi=62, gridspec_kw=dict(height_ratios=[4, 1], hspace=0.05), sharex=True)
    f, t, z = dsp.signal.spectrogram(x.mean(1), SR, nperseg=6144, noverlap=6144 - 768, nfft=8192)
    z = me.dbs(np.sqrt(z))
    ax[0].pcolormesh(t, f, z, vmin=z.max() - 70, vmax=z.max() - 4, cmap='magma', shading='auto', rasterized=True)
    ax[0].set_yscale('log'), ax[0].set_ylim(60, 5000)
    for at, ln, m, _, _ in tune:
        ax[0].plot([stand.sec(at) - zero, stand.sec(at + ln) - zero], [dsp.note(m)] * 2, color='#46e0e0', lw=1.4)
    d = len(x) / SR
    for lv, lw in ((0.03, 0.5), (1.5, 1.8)):
        ax[1].plot(np.arange(len(x))[::200] / SR, (10 * np.log10(dsp.uniform_filter1d((dsp.kweight(x) ** 2).sum(1), N(lv)) + 1e-9) - 0.691)[::200], lw=lw)
    ax[1].set_ylim(-60, -4), ax[1].set_xlim(0, d), ax[1].grid(alpha=0.3)
    for b in range(stand.bars + 1):
        for q in ax:
            q.axvline(stand.sec(4 * b) - zero, color='#9aa' if q is ax[0] else 'k', lw=0.5)
    p = os.path.join(SHOTS, f'music_{piece}.png')
    os.makedirs(SHOTS, exist_ok=True)
    fig.savefig(p, bbox_inches='tight', pad_inches=0.04)
    plt.close(fig)
    print('picture:', os.path.relpath(p, dsp.ROOT).replace(os.sep, '/'))


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--sheet' in a:
        for w in a[a.index('--sheet') + 1:]:
            sheet(w)
        sys.exit()
    opt = {}
    for key in ('--name', '--zoom', '--cols'):
        if key in a:
            i = a.index(key)
            opt[key] = a[i + 1]
            del a[i:i + 2]
    names = pick(a)
    table(names)
    if a:
        picture(opt.get('--name') or a[0], names, int(opt.get('--cols', 3)), float(opt['--zoom']) if '--zoom' in opt else None)
