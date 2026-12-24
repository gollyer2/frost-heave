"""Pictures for the farmyard: one sheet for everything built (wood, tar, old white paint, stone, lit windows) and the skin of ice
on the fence, clear in some places and milky in others.

    python court_yardpaint.py            paints work/court/yardpaint.npz
"""
import math
import os
import sys

os.environ.setdefault("NUMBA_NUM_THREADS", "6")
import numpy as np
from scipy import ndimage as ndi
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import court_timber as T
from court_timber import hexc, lat, F, normals, end_grain, iron
from court_lib import WORK, SHOTS, sstep, mix

SIDE = 1024                                                   # 512 pixels to the metre, like the court
STRIPS, _y = {}, 0
for _n, _h in (("plank0", 104), ("plank1", 104), ("plank2", 104), ("paint", 104), ("tar0", 136), ("tar1", 136), ("beam0", 120), ("rope", 24)):
    STRIPS[_n] = (_y, _h)
    _y += _h
PATCH = {"end%d" % i: ((i % 4) * 96, _y + (i // 4) * 96, 96, 96) for i in range(8)}
PATCH.update(iron=(384, _y, 96, 192), stone=(480, _y, 128, 192), win0=(608, _y, 120, 192), win1=(728, _y, 120, 192), win2=(848, _y, 120, 192),
             flame=(968, _y, 56, 96), dark=(968, _y + 96, 56, 96))
GLAZE = (1024, 512)                                           # 2.5 m along, 1.6 m up


def wood(seed, h, **k):
    keep = T.W, T.METRES
    T.W, T.METRES = SIDE, SIDE / 512
    try:
        return T.wood(seed, h, **k)
    finally:
        T.W, T.METRES = keep


def soft(seed, h, w, cells, wrap=True):
    """Smooth noise -1..1 that wraps from left to right."""
    y, x = np.mgrid[0:h, 0:w].astype(F)
    return lat(np.random.default_rng(seed), x / w, y / h, cells, max(cells * h / w, 1))


def tarred(seed):
    """A log that has been tarred every tenth summer: nearly black in the grain, brown where sun and hail have rubbed it."""
    c, H, r = wood(seed, 136, brown=0.62, dark=0.05, knots=3, adze=1.6, checks=9, ring=0.013)
    g = c.mean(-1)
    g = (g - g.min()) / (np.percentile(g, 99) - g.min())
    y = np.linspace(0, 1, 136)[:, None]
    worn = np.clip(0.42 + 0.30 * soft(seed + 1, 136, SIDE, 5) + 0.25 * soft(seed + 2, 136, SIDE, 17) - 1.1 * np.abs(y - 0.42), 0, 1)
    a, b = hexc("#211a17"), hexc("#7a5b43")
    k = np.clip(0.14 + 0.62 * g * (0.55 + 0.9 * worn), 0, 1)
    c = a + (b - a) * k[..., None]
    silver = np.clip(worn * 1.5 - 0.75, 0, 1) * np.clip(g * 1.4 - 0.4, 0, 1)
    c = c + (hexc("#8b7a69") - c) * (0.55 * silver)[..., None]
    return np.clip(c * 1.27, 0, 1), H, 0.62 + 0.24 * worn + 0.05 * g


def painted(seed):
    """Window frames: white lead paint of long ago, gone chalky and lifting along the grain."""
    c, H, r = wood(seed, 104, brown=0.15, knots=2, checks=14)
    n = 0.55 * soft(seed + 1, 104, SIDE, 9) + 0.5 * soft(seed + 2, 104, SIDE, 34)
    g = c.mean(-1)
    bare = sstep(0.62, 0.86, 0.34 + 0.50 * n + 1.5 * (0.50 - g))
    p = hexc("#ece9df") * (0.93 + 0.06 * soft(seed + 3, 104, SIDE, 13))[..., None]
    return p + (c * 0.92 - p) * bare[..., None], H * 0.5 + 1.1 * (1 - bare), np.where(bare > 0.5, r, 0.62).astype(F)


def stone(w=128, h=192):
    """Grey gneiss from the field behind the house."""
    y, x = np.mgrid[0:h, 0:w].astype(F)
    rng = np.random.default_rng(8)
    a, b, d = (lat(rng, x / w, y / h, i, i * 1.5) for i in (4, 10, 30))
    c = hexc("#62656a") + (hexc("#8f8d89") - hexc("#62656a")) * np.clip(0.5 + 0.34 * a + 0.2 * b, 0, 1)[..., None]
    c = c * (1 + 0.09 * d)[..., None]
    return c, 1.5 * a + b + 0.6 * d, np.full((h, w), 0.86, F)


def window(seed, w=120, h=192):
    """What the light in the room shows through the panes: gathered curtains, something on the sill, the lamp further in."""
    rng = np.random.default_rng(seed)
    y, x = (np.mgrid[0:h * 2, 0:w * 2].astype(F) + 0.5) / np.array([h * 2, w * 2], F)[:, None, None]
    lx, ly = rng.uniform(0.38, 0.62), rng.uniform(0.40, 0.52)
    d = np.hypot((x - lx) * 0.75, (y - ly) * 1.05)
    v = 0.40 + 0.62 * np.exp(-(d / 0.36) ** 2) - 0.10 * y
    beam = sstep(0.018, 0.0, np.abs(y - 0.13 - 0.02 * x)) * 0.22                                # a beam under the ceiling
    v = v * (1 - beam)
    sh = np.exp(-((x - 0.47) / 0.13) ** 4) * sstep(0.60, 0.64, y) * sstep(0.735, 0.70, y) * (seed % 3 == 1)        # back of a chair
    v = v * (1 - 0.30 * sh)
    c = np.stack([v, v * (0.70 + 0.20 * v), v * (0.36 + 0.30 * v)], -1)
    # curtains: tied back half way down
    for s in (0, 1):
        q = x if s == 0 else 1 - x
        edge = 0.40 - 0.20 * sstep(0.0, 0.60, y) ** 1.3 + 0.07 * sstep(0.62, 1.0, y) + 0.012 * np.sin(y * 17 + s)
        fold = 0.5 + 0.5 * np.sin((q / np.maximum(edge, 0.05)) * 21 + 2.2 * np.sin(y * 3 + s) + seed)
        m = sstep(0.012, -0.012, q - edge)
        cc = np.stack([0.66 + 0.20 * fold, 0.47 + 0.18 * fold, 0.30 + 0.14 * fold], -1) * (0.62 + 0.45 * np.exp(-(d / 0.5) ** 2))[..., None]
        tie = np.exp(-((y - 0.61) / 0.018) ** 2)
        c = c + (cc * (1 - 0.35 * tie[..., None]) - c) * m[..., None]
    val = sstep(0.012, -0.012, y - 0.115 - 0.018 * np.abs(np.sin(x * math.pi * 7)))              # scalloped strip along the top
    c = c + (np.array([0.62, 0.45, 0.30]) * (0.72 + 0.25 * np.sin(x * 90))[..., None] * 0.9 - c) * val[..., None]
    # a pot, a jug or a candle as a dark shape on the sill
    k = seed % 3
    if k == 0:
        m = (np.abs(x - 0.55) < 0.062 + 0.018 * sstep(0.86, 0.80, y)) & (y > 0.80)
        for a in np.linspace(-1.1, 1.1, 7):
            t = np.clip((0.80 - y) / 0.20, 0, 1)
            m |= (np.abs(x - 0.55 - math.sin(a) * 0.20 * t ** 1.2) < 0.020 * np.sin(np.clip(t, 0, 1) * math.pi) + 0.004) & (y < 0.80) & (y > 0.80 - 0.20 * math.cos(a) ** 0.5)
    elif k == 1:
        t = np.clip((y - 0.74) / 0.26, 0, 1)
        m = (y > 0.74) & (np.abs(x - 0.44) < 0.036 + 0.040 * np.sin(t * math.pi) ** 0.8) | (np.abs(np.hypot((x - 0.53) * 1.0, (y - 0.86) * 0.8) - 0.045) < 0.010)
    else:
        m = (np.abs(x - 0.5) < 0.020) & (y > 0.78) | (np.abs(x - 0.5) < 0.062) & (y > 0.95)
        fl = np.exp(-(((x - 0.5) / 0.022) ** 2 + ((y - 0.735) / 0.040) ** 2))
        c = c + fl[..., None] * np.array([1.0, 0.9, 0.6])
    m = ndi.gaussian_filter(m.astype(F), 1.2)
    c = c * (1 - 0.72 * m)[..., None]
    fr = np.clip(1 - np.minimum(np.minimum(x, 1 - x) * 0.62, np.minimum(y, 1 - y)) / 0.10, 0, 1) ** 2 * (0.75 + 0.45 * soft(seed + 7, h * 2, w * 2, 26))   # frost in the corners
    c = c + (np.array([0.92, 0.80, 0.70]) * c.mean(-1, keepdims=True) * 1.25 - c) * np.clip(fr, 0, 0.85)[..., None]
    c = np.clip(c, 0, 1).reshape(h, 2, w, 2, 3).mean((1, 3))
    g = c @ np.array([0.30, 0.59, 0.11], F)
    c = g[..., None] + (c - g[..., None]) * (0.62 - 0.22 * g[..., None])                          # paler where it is brightest
    return c, np.zeros((h, w), F), np.full((h, w), 0.35, F)


def flame(w=56, h=96):
    y, x = (np.mgrid[0:h, 0:w].astype(F) + 0.5) / np.array([h, w], F)[:, None, None]
    d = np.hypot((x - 0.5) * 0.75, y - 0.60)
    v = 0.52 + 0.55 * np.exp(-(d / 0.30) ** 2) - 0.34 * sstep(0.34, 0.0, y)
    return np.clip(np.stack([v, v * (0.72 + 0.22 * v), v * (0.40 + 0.35 * v)], -1), 0, 1), np.zeros((h, w), F), np.full((h, w), 0.35, F)


def rope(h=24):
    y, x = np.mgrid[0:h * 2, 0:SIDE * 2].astype(F)
    ph = (x / (SIDE * 2) * 64 + y / (h * 2)) % 1.0
    b = np.sin(ph * math.pi) ** 0.7
    c = mix(hexc("#6f6049"), hexc("#b3a184"), 0.5)[None, None] * (0.58 + 0.52 * b)[..., None]
    dn = lambda q: q.reshape(h, 2, SIDE, 2, -1).mean((1, 3)).squeeze()
    return dn(c), dn(3.0 * b), np.full((h, SIDE), 0.95, F)


def sheet():
    C, N, R = np.zeros((SIDE, SIDE, 3), F), np.zeros((SIDE, SIDE, 3), F), np.zeros((SIDE, SIDE), F)
    N[..., 2] = 1

    def lay(box, c, H, r, bumpy, wrap=False):
        x, y, w, h = box
        C[y:y + h, x:x + w], N[y:y + h, x:x + w], R[y:y + h, x:x + w] = c[:h, :w], normals(H, bumpy, wrap)[:h, :w], r[:h, :w]
    row = lambda n: (0, STRIPS[n][0], SIDE, STRIPS[n][1])
    lay(row("plank0"), *wood(12, 104, brown=0.12, dark=0.00, knots=2, checks=6), 0.55, True)
    lay(row("plank1"), *wood(13, 104, brown=0.36, dark=0.05, knots=2, checks=5), 0.55, True)
    lay(row("plank2"), *wood(15, 104, brown=0.52, dark=0.10, knots=1, checks=5), 0.55, True)
    lay(row("paint"), *painted(21), 0.55, True)
    lay(row("tar0"), *tarred(31), 0.50, True)
    lay(row("tar1"), *tarred(33), 0.50, True)
    c, H, r = wood(34, 120, brown=0.50, dark=0.08, knots=2, adze=1.5, checks=7, ring=0.012)
    lay(row("beam0"), c * 1.17, H, r, 0.55, True)
    lay(row("rope"), *rope(), 0.5, True)
    for i in range(8):
        c, H, r = end_grain(70 + i, 96, round_=i >= 6)
        lay(PATCH["end%d" % i], c * 1.18, H, r, 0.6)
    c, H, r = iron(7, 96, 192)
    lay(PATCH["iron"], c, H, r, 0.35)
    lay(PATCH["stone"], *stone(), 0.6)
    for i in range(3):
        lay(PATCH["win%d" % i], *window(41 + i), 0.0)
    lay(PATCH["flame"], *flame(), 0.0)
    x, y, w, h = PATCH["dark"]
    C[y:y + h, x:x + w], R[y:y + h, x:x + w] = hexc("#1c1a1c"), 0.95
    return np.clip(C, 0, 1), N * 0.5 + 0.5, np.clip(R, 0, 1)


def glaze():
    """Water that ran down the planks and froze, winter after winter. Colour with alpha (how closed it is) and normals."""
    W, H = GLAZE
    y, x = np.mgrid[0:H, 0:W].astype(F)
    u, v = (x + 0.5) / W, (y + 0.5) / H                       # v 0 at the top
    rng = np.random.default_rng(4)
    n = lambda fx, fy: lat(rng, u, v, fx, fy)
    runs = 0.55 * n(26, 1.6) + 0.45 * n(58, 2.4)              # long vertical runs
    big, mid, fine = n(5, 3), n(14, 9), n(60, 38)
    milk = 0.24 + 0.24 * big + 0.16 * mid + 0.20 * np.clip(runs, -0.3, 1) - 0.10
    ribs = sstep(0.42, 0.90, runs + 0.25 * mid) * 0.34        # white threads where it ran last
    reach = 0.76 + 0.085 * lat(rng, u, v * 0, 7, 1) + 0.045 * lat(rng, u, v * 0, 19, 1) + 0.010 * lat(rng, u, v * 3, 70, 9)      # where it froze up from the foot
    foot = sstep(-0.10, 0.06, v - reach + 0.03 * mid) * (0.34 + 0.56 * np.clip((v - reach) * 4.5, 0, 1)) + 0.07 * sstep(-0.012, 0.030, v - reach)
    edge = np.exp(-((v - reach - 0.012) / 0.014) ** 2) * 0.05
    hang = 0.10 + 0.13 * np.clip(lat(rng, u, v * 0, 23, 1), 0, 1) + 0.10 * np.clip(lat(rng, u, v * 0, 61, 1), 0, 1)              # and others that came down from the top
    fall_ = sstep(0.050, -0.030, v - hang) * 0.40 + np.exp(-((v - hang + 0.008) / 0.012) ** 2) * 0.06
    step = np.sin((v * 1.6 + 0.012 * big + 0.007 * mid + 0.004 * runs) * 2 * math.pi / 0.026)
    B = np.zeros_like(u)
    for _ in range(150):                                      # air caught behind the skin: flat bubbles that rose a little
        cx, cy, r = rng.uniform(0, 1), rng.uniform(0.12, 0.92), rng.uniform(0.0035, 0.013)
        a = rng.uniform(0.25, 0.8)
        for _ in range(int(rng.integers(1, 6))):
            j0, j1, i0, i1 = int((cy - 0.05) * H), int((cy + 0.05) * H), int((cx - 0.016) * W), int((cx + 0.016) * W)
            jj, ii = np.arange(max(j0, 0), min(j1, H)), np.arange(i0, i1)
            e = np.hypot(((ii + 0.5) / W - cx)[None] * 2.5 / r, ((jj + 0.5) / H - cy)[:, None] * 1.6 / (r * rng.uniform(1.0, 2.0)))
            k = np.ix_(jj, ii % W)
            B[k] = np.maximum(B[k], a * np.clip((1.12 - e) / 0.45, 0, 1) * (0.55 + 0.45 * np.clip(e, 0, 1)))
            cy -= rng.uniform(0.010, 0.030)
            r *= rng.uniform(0.6, 1.05)
            cx += rng.normal() * 0.0012
    crack = np.zeros_like(u)
    for _ in range(9):                                        # a few broken planes
        cx, cy, a, ln = rng.uniform(0, 1) * 2.5, rng.uniform(0.2, 0.85) * 1.6, rng.uniform(-0.6, 0.6) + math.pi / 2, rng.uniform(0.10, 0.26)
        dx = ((u * 2.5 - cx + 1.25) % 2.5) - 1.25
        dy = v * 1.6 - cy
        s, t = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
        t = t + 0.5 * s * s + 0.012 * mid
        env = np.clip(1 - (s / ln) ** 2, 0, 1)
        crack = np.maximum(crack, env * np.where(t > 0, np.exp(-t / 0.035), np.clip(1 + t / 0.004, 0, 1)) * 0.42)
    m = np.clip(1 - (1 - np.clip(milk, 0, 1)) * (1 - ribs) * (1 - 0.8 * B) * (1 - crack) * (1 - np.clip(foot + edge, 0, 0.94)) * (1 - np.clip(fall_, 0, 0.7)), 0, 1)
    deep, white = hexc("#7fb4c8"), hexc("#eef6fa")
    c = deep + (white - deep) * np.clip(0.18 + 0.95 * m, 0, 1)[..., None]
    alpha = np.clip(0.20 + 0.80 * m, 0, 1)
    h = 5.0 * runs + 4.0 * big + 2.2 * mid + 0.5 * fine + 1.0 * B + 0.55 * step * (0.6 + 0.6 * mid) + 3.2 * (foot + 0.6 * fall_)
    N = normals(ndi.gaussian_filter(h, 0.8, mode=("nearest", "wrap")), 0.34)
    return np.concatenate([np.clip(c, 0, 1), alpha[..., None]], -1), N * 0.5 + 0.5


if __name__ == "__main__":
    C, N, R = sheet()
    G, GN = glaze()
    b = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    np.savez(os.path.join(WORK, "yardpaint.npz"), C=b(C), N=b(N), R=b(R), G=b(G), GN=b(GN))
    os.makedirs(SHOTS, exist_ok=True)
    Image.fromarray(b(C)).save(os.path.join(SHOTS, "sheet_yard.jpg"), quality=90)
    g = G[..., :3] * G[..., 3:] + (1 - G[..., 3:]) * hexc("#5a4636")
    Image.fromarray(b(g)).save(os.path.join(SHOTS, "sheet_glaze.jpg"), quality=90)
    print("yard painted")
