"""Walls of lake ice. Big sawn blocks in three courses that reach over the ends of a length, so that lengths lock together,
frozen slush in the joints, a timber rail on top.

    python court_ice.py           paints the ice picture (work/court/ice.npz)
"""
import math
import os
import sys

os.environ.setdefault("NUMBA_NUM_THREADS", "6")
import numpy as np
from scipy import ndimage as ndi
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from court_lib import WORK, SHOTS, sstep, unit, noise, fbm
import court_fast as fast

F = np.float32
LEN, THICK = 2.5, 0.35
# courses from the ground up: bottom, top, where the joints are; the last joint is the first one of the next length
COURSES = [(0.00, 0.525, (-1.25, 0.06)), (0.525, 1.015, (-0.93, 0.40)), (1.015, 1.462, (-1.22, -0.26, 0.71))]
END_LEN, END_THICK = 0.84, 0.43
END_COURSES = [(0.0, 0.47, (-0.42,)), (0.47, 0.90, (-0.42, 0.06)), (0.90, 1.30, (-0.42,)), (1.30, 1.66, (-0.42, -0.10))]
SHEET = (2048, 1024)                                         # wall on the left 1536, the end pier on the right 512
WALL_W, END_W = 1536, 512
P_WALL = WALL_W / LEN
P_END = END_W / END_LEN
SS = 2


def hexc(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], F) / 255


def lat(rng, x, y, sx, sy):
    """Smooth noise -1..1 over metres; sx, sy the size of a lump."""
    g = rng.uniform(-1, 1, (int(y.max() / sy) + 7, int(x.max() / sx) + 7)).astype(F)
    return ndi.map_coordinates(g, [(y / sy + 2.3).ravel(), (x / sx + 2.6).ravel()], order=3, mode="nearest", prefilter=False).reshape(x.shape).astype(F) * 1.7


def paint_block(seed, L, H, ppm, milk="top", clear=0.5, discs=2, sheets=3):
    """Picture of one block seen from the court: x along, y down. Colour, height in millimetres, roughness, milkiness."""
    rng = np.random.default_rng(seed)
    w, h = int(round(L * ppm)) * SS, int(round(H * ppm)) * SS
    y, x = np.mgrid[0:h, 0:w].astype(F)
    x, y = (x + 0.5) / (ppm * SS), (y + 0.5) / (ppm * SS)      # metres from the upper left corner
    n1, n2, n3 = lat(rng, x, y, 0.42, 0.30), lat(rng, x, y, 0.17, 0.13), lat(rng, x, y, 0.055, 0.05)
    # what lies deep inside: clear water ice, darker and bluer where nothing scatters the light
    deep, pale, white = hexc("#417f9b"), hexc("#7db6ca"), hexc("#dcedf4")
    q = np.clip(0.5 + 0.34 * n1 + 0.16 * n2 + (0.5 - clear) * 0.9, 0, 1)
    c = deep + (pale - deep) * q[..., None]
    c = c * (1.04 - 0.10 * (y / H) + 0.03 * n2)[..., None]
    # the snow-ice that lay on top of the lake: a milky layer with a wavy lower edge, thin strata under it
    d = dict(top=y, bottom=H - y, left=x, right=L - x)[milk]
    span = dict(top=H, bottom=H, left=L, right=L)[milk]
    t = d / min(span, 0.6) + 0.10 * lat(rng, x, y, 0.33, 0.33) + 0.05 * n2
    k0 = rng.uniform(0.16, 0.30)
    m = (1 - sstep(k0 * 0.45, k0 * 1.35, t)) * 0.80
    for _ in range(int(rng.integers(1, 4))):
        at, th = k0 + rng.uniform(0.06, 0.50), rng.uniform(0.008, 0.030)
        m = np.maximum(m, rng.uniform(0.12, 0.32) * np.exp(-((t - at) / th) ** 2) * np.clip(0.55 + 0.8 * lat(rng, x, y, 0.30, 0.18), 0, 1))
    # stacks of flat bubbles, caught one above the other while the lake froze
    B = np.zeros_like(x)
    for _ in range(discs):
        cx, cy = rng.uniform(0.12, 0.88) * L, rng.uniform(0.30, 0.78) * H
        size, deepness = rng.uniform(0.018, 0.045), rng.uniform(0.2, 0.9)
        yy = cy
        for _ in range(int(rng.integers(3, 8))):
            r = size * rng.uniform(0.45, 1.2)
            ox = cx + rng.normal() * size * 0.35
            e = np.hypot((x - ox) / r, (y - yy) / (r * rng.uniform(0.20, 0.34)))
            soft = 0.18 + 0.75 * deepness
            v = np.clip((1.05 - e) / soft, 0, 1)
            B = np.maximum(B, (v * v * (3 - 2 * v)) * (0.92 - 0.45 * deepness) * (0.70 + 0.30 * np.clip(-(y - yy) / (r * 0.25), -1, 1)))
            yy -= size * rng.uniform(0.55, 1.15)
    # fine strings of pearls between them
    for _ in range(int(16 * L)):
        cx, y0 = rng.uniform(0.02, 0.98) * L, rng.uniform(0.15, 0.95) * H
        a = rng.uniform(0.25, 0.75)
        for _ in range(int(rng.integers(4, 13))):
            r = rng.uniform(0.0014, 0.0040)
            i0, i1 = int(max((y0 - 0.02) * ppm * SS, 0)), int(min((y0 + 0.02) * ppm * SS, h))
            j0, j1 = int(max((cx - 0.012) * ppm * SS, 0)), int(min((cx + 0.012) * ppm * SS, w))
            if i1 > i0 and j1 > j0:
                e = np.hypot((x[i0:i1, j0:j1] - cx) / r, (y[i0:i1, j0:j1] - y0) / (r * rng.uniform(1.3, 3.2)))
                B[i0:i1, j0:j1] = np.maximum(B[i0:i1, j0:j1], a * np.clip(1.3 - e, 0, 1))
            y0 -= rng.uniform(0.012, 0.035)
            cx += rng.normal() * 0.0016
    # broken planes inside: one sharp edge, fading away to the other side
    S = np.zeros_like(x)
    for _ in range(sheets):
        a = rng.uniform(-1.25, 1.25)
        cx, cy = rng.uniform(0.1, 0.9) * L, rng.uniform(0.15, 0.85) * H
        u, v = (x - cx) * math.cos(a) + (y - cy) * math.sin(a), -(x - cx) * math.sin(a) + (y - cy) * math.cos(a)
        ln, fade = rng.uniform(0.16, 0.42), rng.uniform(0.03, 0.12)
        k_ = rng.uniform(0.05, 0.16)
        v = v + 0.35 * u * u * rng.choice([-1, 1]) + 0.05 * np.abs(((u / k_ + cx * 9) % 2) - 1) * k_ * 2 + 0.003 * n3
        env = np.clip(1 - (np.abs(u) / ln) ** 2, 0, 1)
        S = np.maximum(S, env * np.where(v > 0, np.exp(-v / (fade * (0.4 + 0.6 * env) + 1e-4)), np.clip(1 + v / 0.0022, 0, 1)) * rng.uniform(0.22, 0.46))
    scat = 1 - (1 - m) * (1 - 0.85 * B) * (1 - 0.8 * S)
    c = c + (white - c) * scat[..., None]
    # edges: rounded and wet, full of tiny cracks, so they gather the light
    e = np.minimum(np.minimum(x, L - x), np.minimum(y, H - y))
    ragged = e * (1 + 0.35 * n3 + 0.25 * n2)
    rim = np.exp(-ragged / (0.018 * (1 + 0.55 * lat(rng, x, y, 0.30, 0.26)))) * np.clip(0.82 + 0.35 * n2, 0.3, 1)
    c = c + (hexc("#eaf6fa") - c) * np.clip(0.70 * rim, 0, 1)[..., None]
    # frost that settled on the face, thickest at the bottom and round the rim
    fr = sstep(0.42, 1.0, 0.62 * np.exp(-e / 0.075) + 0.42 * lat(rng, x, y, 0.24, 0.16) + 0.30 * n3 + 0.12 * (y / H))
    c = c + (hexc("#f0f6fa") - c) * (0.40 * fr)[..., None]
    # the saw: long shallow lines, a little aslant
    a = rng.uniform(-0.10, 0.10) + (0.0 if rng.random() < 0.7 else 1.45)
    line = (y * math.cos(a) + x * math.sin(a))
    saw = lat(rng, line * 0 + 0.1, line - line.min(), 1.0, 0.0085) * 0.6 + lat(rng, line * 0 + 0.1, line - line.min(), 1.0, 0.021) * 0.6
    keep = np.clip(0.55 + 0.8 * lat(rng, x, y, 0.35, 0.22), 0, 1)
    c = c * (1 + 0.020 * saw * keep)[..., None]
    hgt = 2.6 * lat(rng, x, y, 0.15, 0.11) + 1.1 * n3 + 0.22 * saw * keep + 0.35 * fr * lat(rng, x, y, 0.012, 0.012)
    # chips knocked off the edges: flat, angular scars that run out into the face
    for _ in range(int(2 + 3 * L)):
        along = rng.random() < 0.65
        cx, cy = (rng.uniform(0, L), rng.choice([0, H])) if along else (rng.choice([0, L]), rng.uniform(0, H))
        r = rng.uniform(0.012, 0.034)
        g = np.full_like(x, 9.0)
        for a in np.arange(5) / 5 * 2 * math.pi + rng.uniform(0, 1.2) + rng.uniform(-0.4, 0.4, 5):
            g = np.minimum(g, r * rng.uniform(0.45, 1.1) * (1.6 if along and abs(math.cos(a)) > 0.7 else 1.0) - ((x - cx) * math.cos(a) + (y - cy) * math.sin(a)))
        g = np.clip(g / 0.0022, 0, 1)
        tilt = np.clip(0.5 + ((x - cx) * rng.uniform(-1, 1) + (y - cy) * rng.uniform(-1, 1)) / r * 0.5, 0, 1)
        c = c + ((hexc("#cfe6ee") + (hexc("#f4fafc") - hexc("#cfe6ee")) * tilt[..., None]) - c) * (0.42 * g)[..., None]
        hgt = hgt - 2.4 * g * tilt
    rough = 0.15 + 0.42 * fr + 0.12 * np.clip(rim, 0, 1) + 0.05 * keep
    dn = lambda q: q[:h // SS * SS, :w // SS * SS].reshape(h // SS, SS, w // SS, SS, -1).mean((1, 3)).squeeze()
    return dn(np.clip(c, 0, 1)), dn(hgt), dn(np.clip(rough, 0.05, 1)), dn(np.clip(scat * 0.75 + rim * 0.8 + fr * 0.5, 0, 1))


STYLE = [  # milk side, clearness, stacks of flat bubbles, broken planes
    ("top", 0.60, 2, 2), ("left", 0.45, 1, 3), ("bottom", 0.35, 1, 2), ("top", 0.70, 3, 2), ("right", 0.55, 1, 2), ("top", 0.40, 2, 1), ("bottom", 0.62, 1, 3),
    ("top", 0.5, 2, 2), ("bottom", 0.65, 2, 2), ("left", 0.4, 0, 2), ("top", 0.6, 2, 2), ("bottom", 0.45, 1, 1), ("top", 0.35, 1, 1)]


def blocks(courses, length):
    """(low, high, from, to, first joint of the course) of every block."""
    out = []
    for lo, hi, js in courses:
        e = list(js) + [js[0] + length]
        out += [(lo, hi, e[i], e[i + 1], js[0]) for i in range(len(js))]
    return out


def paint():
    W, H = SHEET
    C, Hm, R, M = np.ones((H, W, 3), F) * hexc("#e4f2f7"), np.zeros((H, W), F), np.full((H, W), 0.4, F), np.ones((H, W), F)
    k = 0
    for courses, length, ppm, x0 in ((COURSES, LEN, P_WALL, 0), (END_COURSES, END_LEN, P_END, WALL_W)):
        for lo, hi, a, b, first in blocks(courses, length):
            c, h, r, m = paint_block(500 + k * 7, b - a, hi - lo, ppm, *STYLE[k])
            i = int(round((a - first) * ppm)) + x0
            j = H - int(round(hi * ppm))
            hh, ww = min(h.shape[0], H - j), min(h.shape[1], x0 + int(round(length * ppm)) - i)
            for A, q in ((C, c), (Hm, h), (R, r), (M, m)):
                A[j:j + hh, i:i + ww] = q[:hh, :ww]
            k += 1
    gx = (np.roll(Hm, -1, 1) - np.roll(Hm, 1, 1)) / 2 * (P_WALL / 1000)
    gy = np.gradient(Hm, axis=0) * (P_WALL / 1000)
    N = np.stack([-gx, gy, np.ones_like(gx)], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    return C, N * 0.5 + 0.5, R, M


if __name__ == "__main__":
    C, N, R, M = paint()
    np.savez(os.path.join(WORK, "ice.npz"), **{k: (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8) for k, a in dict(C=C, N=N, R=R, M=M).items()})
    Image.fromarray((C * 255).astype(np.uint8)).save(os.path.join(SHOTS, "sheet_ice.jpg"), quality=90)
    Image.fromarray((N * 255).astype(np.uint8)).resize((1024, 512)).save(os.path.join(SHOTS, "sheet_ice_n.jpg"), quality=90)
    print("ice painted")
