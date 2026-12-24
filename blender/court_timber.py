"""The timber sheet: long strips of weathered wood that wrap from left to right, cut out of a solid wood with rings and
knots, plus end grain, split shingles, iron and rope. Boards of any length take a piece of a strip.

    python court_timber.py            paints work/court/timber_*.npy and a picture to look at
"""
import math
import os
import sys

os.environ.setdefault("NUMBA_NUM_THREADS", "6")
import numpy as np
from scipy import ndimage as ndi
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from court_lib import WORK, SHOTS, sstep, mix, bump

W = 2048                       # pixels along a strip
METRES = 4.0                   # that many metres
PX = W / METRES                # 512 pixels to the metre
SS = 2                         # painted at twice the size
F = np.float32

# name: (top row, height) in the finished sheet of 2048 x 2048
PLANK, BEAM, POLE_H, ROPE_H = 112, 152, 256, 40
STRIPS, y = {}, 0
for i in range(6):
    STRIPS["plank%d" % i] = (y, PLANK)
    y += PLANK
for i in range(5):
    STRIPS["beam%d" % i] = (y, BEAM)
    y += BEAM
STRIPS["pole"] = (y, POLE_H)
y += POLE_H
STRIPS["rope"] = (y, ROPE_H)
y += ROPE_H
FOOT = y                       # 1728: the patches start here
PATCH = {"end%d" % i: ((i % 4) * 160, FOOT + (i // 4) * 160, 160, 160) for i in range(8)}
PATCH.update({"shake%d" % i: (640 + i * 168, FOOT, 168, 320) for i in range(4)})
PATCH["iron"] = (1312, FOOT, 320, 320)
PATCH["canvas"] = (1632, FOOT, 256, 320)
PATCH["dark"] = (1888, FOOT, 160, 320)


def hexc(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], F) / 255


def lat(rng, x, y, fx, fy):
    """Smooth noise -1..1 on a random lattice; wraps in x after fx cells. x, y in 0..1 of the strip."""
    n = int(math.ceil(fy)) + 6
    g = rng.uniform(-1, 1, (n, max(int(fx), 1))).astype(F)
    return ndi.map_coordinates(g, [(y * fy + 2.5).ravel(), (x * fx).ravel()], order=3, mode="grid-wrap", prefilter=False).reshape(x.shape).astype(F) * 1.7


def blur_x(a, sx, sy=0.0):
    a = ndi.gaussian_filter1d(a, sx, axis=1, mode="wrap") if sx > 0 else a
    return ndi.gaussian_filter1d(a, sy, axis=0, mode="nearest") if sy > 0 else a


def wood(seed, h, brown=0.3, dark=0.0, knots=3, adze=0.0, ring=0.013, wrap_y=False, checks=9, depth=(0.03, 0.10), frost=0.0):
    """One strip, h finished pixels high. Returns colour (h, W, 3), height in finished pixels, roughness."""
    rng = np.random.default_rng(seed)
    HH, WW = h * SS, W * SS
    y, x = np.mgrid[0:HH, 0:WW].astype(F)
    u, v = (x + 0.5) / WW, (y + 0.5) / HH                    # 0..1 along, 0..1 across
    w = h / PX                                               # metres across
    Y = v * w
    ny = lambda q: max(w / q, 0.5)                           # cells across for a size in metres
    nx = lambda q: max(int(METRES / q), 1)
    # knots push the grain aside
    dy = 0.004 * lat(rng, u, v, nx(0.9), ny(0.2)) + 0.0016 * lat(rng, u, v, nx(0.28), ny(0.08))
    KN = []
    for k in range(knots):
        kx, ky, kr = (k + rng.uniform(0.15, 0.85)) / knots, rng.uniform(0.18, 0.82), rng.uniform(0.007, 0.0155)
        KN.append((kx, ky * w, kr))
        dx = ((u - kx + 0.5) % 1 - 0.5) * METRES
        t = Y + dy - ky * w
        g = np.exp(-np.abs(dx / (4.2 * kr)) ** 1.6) * np.exp(-(t / (6.5 * kr)) ** 2)
        push = 1.35 * kr * g
        dy = dy + t * (np.abs(t) + 0.22 * kr) / (np.abs(t) + 0.22 * kr + push) - t
    Yg = Y + dy
    # the log it was cut from: the heart wanders under the face
    wave = lambda a, k: a * np.sin(2 * math.pi * (k * u + rng.uniform()))
    if wrap_y:                                               # a peeled pole shows one ring only, broken by its own taper
        r = 0.05 + wave(0.010, 1) + wave(0.006, 3) + 0.004 * lat(rng, u, v, nx(0.7), 5)
        r = r + 0.003 * lat(rng, u, v, nx(0.25), 7)
    else:
        y0 = w * rng.uniform(0.1, 0.9) + wave(0.022, 1) + wave(0.012, 2)
        z0 = rng.uniform(*depth) + wave(0.016, 1) + wave(0.009, 3)
        r = np.sqrt((Yg - y0) ** 2 + z0 ** 2) + 0.0016 * lat(rng, u, v, nx(0.5), ny(0.05))
    ph = r / ring + 0.35 * lat(rng, u, v, nx(1.3), ny(0.3))
    s = ph % 1.0
    late = sstep(0.42, 0.90, s) * (1 - sstep(0.93, 1.0, s))  # the hard dark line that closes a year
    if wrap_y:                                               # the outside of a trunk: long fibres instead of rings
        late = np.clip(lat(rng, u, v, nx(0.60), 34) * 0.8 + lat(rng, u, v, nx(0.35), 70) * 0.5 - 0.25, 0, 1)
        s = np.full_like(s, 0.25)
    fib = lat(rng, u, (Yg / w) % 1.0 if wrap_y else Yg / w, nx(0.22), ny(0.0035)) * 0.6 + lat(rng, u, (Yg / w) % 1.0 if wrap_y else Yg / w, nx(0.55), ny(0.009)) * 0.6
    streak = lat(rng, u, v if wrap_y else Yg / w, nx(1.1), ny(0.030))
    broad = lat(rng, u, v, nx(0.8), ny(0.16))
    H = 0.95 * late + 0.30 * fib + 0.5 * broad
    if adze:                                                 # shallow scoops along the beam
        P = [(rng.uniform(0, 1), rng.uniform(0, 1)) for _ in range(int(34 * h / 150))]
        A = np.full_like(H, 9.0)
        for px_, py_ in P:
            dx = ((u - px_ + 0.5) % 1 - 0.5) * METRES
            q = (dx / rng.uniform(0.16, 0.26)) ** 2 + ((v - py_) * w / rng.uniform(0.040, 0.065)) ** 2
            A = np.minimum(A, q + rng.uniform(0, 0.35))
        H = H + adze * (np.clip(A, 0, 1.6) - 0.8)
    # checks: cracks that open along the grain as the wood dries
    cr = np.zeros_like(H)
    for _ in range(checks):
        cx, cy, L = rng.uniform(0, 1), rng.uniform(0.06, 0.94) * w, rng.uniform(0.12, 0.75)
        dx = ((u - cx + 0.5) % 1 - 0.5) * METRES
        wob = 0.0025 * np.sin(dx * rng.uniform(4, 9) + rng.uniform(0, 6)) + 0.0010 * np.sin(dx * rng.uniform(18, 30) + rng.uniform(0, 6))
        t = np.clip(1 - np.abs(dx) / (L / 2), 0, 1)
        half = rng.uniform(0.0012, 0.0030) * t ** 0.5 + 1e-6
        cr = np.maximum(cr, np.clip(1.25 - np.abs(Yg - cy - wob) / half, 0, 1) * (t > 0) * np.minimum(1, t * 5))
    H = H - 3.2 * cr
    grey = np.clip(1 - brown + 0.26 * broad + 0.20 * streak + 0.10 * fib - 0.10 * late, 0, 1)
    old, fresh = hexc("#867f76"), hexc("#6d5139")
    c = fresh + (old - fresh) * grey[..., None]
    tone = 1.0 - dark + 0.085 * streak + 0.060 * broad + 0.050 * fib - 0.13 * late * (0.55 + 0.45 * np.clip(1 - grey, 0, 1)) + 0.035 * np.sin(s * 6.28)
    c = c * tone[..., None]
    silver = np.clip(streak * 0.7 + fib * 0.5 - 0.35, 0, 1) * grey
    c = c + (hexc("#aaa7a2") - c) * (0.42 * silver)[..., None]
    c = c * (1 - 0.66 * cr)[..., None]
    for kx, ky, kr in KN:
        dx = ((u - kx + 0.5) % 1 - 0.5) * METRES
        th = np.arctan2(Y - ky, dx)
        d = np.hypot(dx / 1.35, Y - ky) * (1 + 0.07 * np.sin(th * 3 + kx * 40) + 0.04 * np.sin(th * 7 + kx * 90))
        m = 1 - sstep(kr * 0.88, kr * 1.12, d)
        rg = np.cos(d / kr * 10)
        halo = np.exp(-((d - kr * 1.25) / (kr * 0.5)) ** 2) * (1 - m)
        kc = mix(hexc("#5b4433"), hexc("#7b6550"), 0.45) * (1 + 0.10 * rg[..., None]) * (1 - 0.30 * np.exp(-(d / (kr * 0.35)) ** 2))[..., None]
        c = c * (1 - 0.18 * halo)[..., None]
        c = c + (kc - c) * (0.86 * m)[..., None]
        H = H * (1 - 0.8 * m) + m * (0.9 + 0.35 * rg - 1.6 * np.exp(-(d / (kr * 0.4)) ** 2)) + 1.0 * halo
    # edges: rubbed light, with a few soft bruises
    if not wrap_y:
        e = np.minimum(Y, w - Y)
        worn = np.exp(-e / 0.0045) * (0.75 + 0.35 * lat(rng, u, v, nx(0.12), 2))
        c = c + (hexc("#a89d8d") - c) * np.clip(0.50 * worn, 0, 0.8)[..., None]
        H = H - 1.6 * np.exp(-e / 0.0035)
    rough = 0.80 + 0.06 * broad - 0.05 * late + 0.10 * cr
    if frost:                                                # rime: thick along the upper edge, thinning out in needles below
        n = 0.55 * lat(rng, u, v, nx(0.16), ny(0.05)) + 0.35 * lat(rng, u, v, nx(0.045), ny(0.018)) + 0.22 * lat(rng, u, v, nx(0.012), ny(0.010))
        reach = 0.055 * (1 + 0.6 * lat(rng, u, v, nx(0.45), 1))
        f = 1.15 - Y / np.maximum(reach, 0.012) + 0.75 * n
        f = np.maximum(f, 0.62 - np.minimum(np.abs(w - Y), 9) / 0.020 + 0.7 * n)
        f = np.maximum(f, 0.52 * n + 0.45 * late - 0.42)
        f = sstep(0.0, 1.0, f) * frost
        c = c + (hexc("#e6edf5") - c) * (0.90 * f)[..., None]
        H = H + 1.5 * f + 0.7 * f * lat(rng, u, v, nx(0.010), ny(0.008))
    k = SS
    dn = lambda a: a.reshape(h, k, W, k, -1).mean((1, 3)).squeeze()
    return dn(c), dn(H), dn(rough)


def normals(H, strength, wrap_x=True):
    gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * 0.5
    if not wrap_x:
        gx[:, 0] = gx[:, -1] = 0
    gy = np.gradient(H, axis=0)
    n = np.stack([-gx * strength, gy * strength, np.ones_like(H)], -1)    # picture rows run down, green points up
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def end_grain(seed, n=160, round_=False):
    rng = np.random.default_rng(seed)
    N = n * 2
    y, x = np.mgrid[0:N, 0:N].astype(F) / N
    cx, cy = rng.uniform(0.3, 0.7), rng.uniform(0.25, 0.75)
    if round_:
        cx, cy = 0.5 + rng.uniform(-0.05, 0.05), 0.5 + rng.uniform(-0.05, 0.05)
    a = np.arctan2(y - cy, x - cx)
    r = np.hypot(x - cx, y - cy) * (1 + 0.05 * np.sin(a * 2 + rng.uniform(0, 6)) + 0.03 * np.sin(a * 5 + rng.uniform(0, 6)))
    s = (r / 0.052 + 0.3 * np.sin(r * 23 + 1)) % 1
    late = sstep(0.45, 0.9, s) * (1 - sstep(0.94, 1, s))
    cr = np.zeros_like(x)
    for _ in range(7):
        a0, L, r0 = rng.uniform(-3.1, 3.1), rng.uniform(0.18, 0.6), rng.uniform(0, 0.12)
        d = np.abs(np.angle(np.exp(1j * (a - a0 - 0.12 * np.sin(r * 14))))) * r
        cr = np.maximum(cr, np.clip(1.2 - d / (0.010 * np.clip(1 - (r - r0) / L, 0.02, 1)), 0, 1) * (r > r0) * (r < r0 + L))
    c = mix(hexc("#7c6a56"), hexc("#a2937f"), 0.5)[None, None] * (1 - 0.20 * late - 0.10 * np.sin(r * 9))[..., None]
    c = c * (0.92 + 0.10 * lat(rng, x, y, 9, 9))[..., None]
    c = c * (1 - 0.62 * cr)[..., None]
    H = 0.9 * late - 3.0 * cr
    dn = lambda q: q.reshape(n, 2, n, 2, -1).mean((1, 3)).squeeze()
    return dn(c), dn(H), np.full((n, n), 0.88, F)


def shake(seed, w=168, h=320):
    """A split shingle: grain runs down the picture."""
    c, H, r = wood(seed, w, brown=0.18, knots=2, checks=16, ring=0.010)
    k = 260 + seed % 7 * 190
    c, H, r = (np.swapaxes(np.roll(q, -k, 1)[:, :h * 2:2], 0, 1) for q in (c, H, r))
    y = np.linspace(0, 1, h)[:, None]
    c = c * (1.06 - 0.24 * (1 - y) ** 2)[..., None]
    return c, H * 1.2, r


def iron(seed, w=320, h=320):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w].astype(F)
    H = np.full((h, w), 9.0, F)
    for _ in range(420):
        px_, py_, rr = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(9, 18)
        dx, dy_ = np.abs(x - px_), np.abs(y - py_)
        q = (np.minimum(dx, w - dx) ** 2 + np.minimum(dy_, h - dy_) ** 2) / rr ** 2
        H = np.minimum(H, q + rng.uniform(0, 0.5))
    H = np.clip(H, 0, 1.4)
    n1, n2 = lat(rng, x / w, y / h, 6, 6), lat(rng, x / w, y / h, 23, 23)
    rust = sstep(0.10, 0.75, 0.7 * n1 + 0.45 * n2)
    c = hexc("#3f3f44") * (0.86 + 0.14 * H + 0.05 * n2)[..., None]
    c = c + (hexc("#5d4a3e") - c) * (0.60 * rust)[..., None]
    return c, H * 1.8, 0.52 + 0.25 * rust


def rope(seed, h=ROPE_H):
    """Three-strand hemp: the strands run aslant and repeat along the strip."""
    y, x = np.mgrid[0:h * 2, 0:W * 2].astype(F)
    v = y / (h * 2)
    k = 96                                                  # turns in one strip
    ph = (x / (W * 2) * k + v * 1.0) % 1.0
    bulge = np.sin(ph * math.pi) ** 0.7
    fine = np.sin((x / (W * 2) * k * 7 - v * 4) * 2 * math.pi)
    c = mix(hexc("#6f6049"), hexc("#b3a184"), 0.5)[None, None] * (0.58 + 0.52 * bulge + 0.05 * fine)[..., None]
    H = 3.2 * bulge + 0.25 * fine
    dn = lambda q: q.reshape(h, 2, W, 2, -1).mean((1, 3)).squeeze()
    return dn(c), dn(H), np.full((h, W), 0.95, F)


def canvas(w=256, h=320):
    y, x = np.mgrid[0:h, 0:w].astype(F)
    rng = np.random.default_rng(3)
    we = np.sin(x * math.pi / 2) * np.sin(y * math.pi / 2)
    n = lat(rng, x / w, y / h, 5, 6)
    c = hexc("#a89a82")[None, None] * (0.95 + 0.05 * we + 0.07 * n)[..., None]
    return c, 0.5 * we + n, np.full((h, w), 0.95, F)


def paint():
    C, N, R = np.zeros((2048, 2048, 3), F), np.zeros((2048, 2048, 3), F), np.zeros((2048, 2048), F)
    N[..., 2] = 1

    def lay(box, c, H, r, bumpy, wrap=False):
        x0, y0, w, h = box
        C[y0:y0 + h, x0:x0 + w] = c[:h, :w]
        N[y0:y0 + h, x0:x0 + w] = normals(H, bumpy, wrap)[:h, :w]
        R[y0:y0 + h, x0:x0 + w] = r[:h, :w]

    plank = [(11, .22, .00, 3), (12, .12, .02, 2), (13, .34, .05, 4), (14, .18, -.03, 3), (15, .42, .08, 2), (16, .08, -.02, 3)]
    for i, (s, b, d, k) in enumerate(plank):
        lay((0, STRIPS["plank%d" % i][0], W, PLANK), *wood(s, PLANK, b, d, k), 0.55, True)
    beam = [(31, .60, .10, 3), (32, .48, .06, 3), (33, .72, .14, 4), (34, .40, .03, 2), (35, .42, .04, 3)]
    for i, (s, b, d, k) in enumerate(beam):                 # the last one is the frosted one
        lay((0, STRIPS["beam%d" % i][0], W, BEAM), *wood(s, BEAM, b, d, k, adze=1.5, checks=12, ring=0.012, frost=1.0 if i == 4 else 0.0), 0.55, True)
    c, H, r = wood(51, POLE_H, .34, .02, 9, wrap_y=True, checks=26)
    t = 24                                                  # the seam round the pole is faded over
    f = np.linspace(0, 1, t)[:, None]
    for q in (c, H, r):
        a = f[..., None] if q.ndim == 3 else f
        q[-t:] = q[-t:] * (1 - a) + q[:t][::-1] * a
    lay((0, STRIPS["pole"][0], W, POLE_H), c, H, r, 0.55, True)
    lay((0, STRIPS["rope"][0], W, ROPE_H), *rope(5), 0.5, True)
    for i in range(8):
        lay(PATCH["end%d" % i], *end_grain(70 + i, round_=i >= 6), 0.6)
    for i in range(4):
        lay(PATCH["shake%d" % i], *shake(90 + i), 0.6)
    lay(PATCH["iron"], *iron(7), 0.35)
    lay(PATCH["canvas"], *canvas(), 0.4)
    x0, y0, w, h = PATCH["dark"]
    C[y0:y0 + h, x0:x0 + w] = hexc("#2b2a2e")
    R[y0:y0 + h, x0:x0 + w] = 0.95
    return np.clip(C, 0, 1), N * 0.5 + 0.5, np.clip(R, 0, 1)


if __name__ == "__main__":
    C, N, R = paint()
    np.savez(os.path.join(WORK, "timber.npz"), C=(C * 255 + 0.5).astype(np.uint8), N=(N * 255 + 0.5).astype(np.uint8), R=(R * 255 + 0.5).astype(np.uint8))
    os.makedirs(SHOTS, exist_ok=True)
    Image.fromarray((C * 255).astype(np.uint8)).save(os.path.join(SHOTS, "sheet_timber.jpg"), quality=88)
    print("timber painted")
