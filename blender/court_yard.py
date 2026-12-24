"""The farmyard behind the house: farmhouse, barn, plank fence under ice, woodpile, bench, lantern. Every piece looks to +Z, metres, Y up."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from court_yardkit import *

# ------------------------------------------------------------------------------------------ the house

HX, HZ = 6.0, 3.25                                            # half length and half depth of the log walls
WALL, RIDGE = 5.05, 6.93                                      # top of the walls, top of the boards on the ridge
PITCH = (RIDGE - WALL) / HZ
EAVE, GABLE = 0.78, 0.62                                      # how far the roof reaches over the walls
BAY_X, BAY_W, BAY_Z = -1.75, 1.22, 1.42                       # the porch: middle, half width, depth
CHIM = (2.55, -0.62)
COURSE = 0.283


def roof_y(z):
    return RIDGE - PITCH * abs(z)


def frame_window(J, x, y, w, h, z, patch, out=(0, 0, 1), cross=(1, 2), snow=True, trim="paint", at=None):
    """A small window in a thick frame, w x h, lower edge at y, face at z. at(x, y, z) turns it into another wall."""
    at = at or (lambda q: q)
    A = lambda *q: at(arr(*q))
    o = np.asarray(out, float)
    f, d = 0.075, 0.13                                        # width and depth of the frame
    zf = z + 0.115
    glass(J, [A(x - w / 2, y, z + 0.060), A(x + w / 2, y, z + 0.060), A(x + w / 2, y + h, z + 0.060), A(x - w / 2, y + h, z + 0.060)], patch)
    kw = dict(up=o, strip=trim, bev=0.010, tint=1.0)
    for s in (-1, 1):
        slat(J, A(x + s * (w / 2 + f / 2 - 0.004), y - 0.01, zf - d / 2), A(x + s * (w / 2 + f / 2 - 0.004), y + h + 0.01, zf - d / 2), f, d, ends=(0, 0), **kw)
    slat(J, A(x - w / 2 - f - 0.035, y + h + f / 2, zf - d / 2 + 0.012), A(x + w / 2 + f + 0.035, y + h + f / 2, zf - d / 2 + 0.012), f + 0.012, d + 0.03, **kw)
    slat(J, A(x - w / 2 - f - 0.045, y - f / 2, zf - d / 2 + 0.025), A(x + w / 2 + f + 0.045, y - f / 2, zf - d / 2 + 0.025), f, d + 0.05, **kw)
    for i in range(cross[0]):
        xx = x - w / 2 + w * (i + 1) / (cross[0] + 1)
        slat(J, A(xx, y, z + 0.074), A(xx, y + h, z + 0.074), 0.034, 0.03, up=o, strip=trim, bev=0.006, ends=(0, 0))
    for i in range(cross[1]):
        yy = y + h * (i + 1) / (cross[1] + 1)
        slat(J, A(x - w / 2, yy, z + 0.070), A(x + w / 2, yy, z + 0.070), 0.026, 0.03, up=o, strip=trim, bev=0.006, ends=(0, 0))
    if snow:
        c, e = A(x, y - 0.006, z + 0.128), A(x + 1, y, z) - A(x, y, z)
        dome(J.p, c, (w / 2 + 0.075, 0.062), 0.080, 8, sink=0.006, seed=int(x * 37 + y * 11) % 997, turn=-math.atan2(e[2], e[0]), **SILL)
        c = A(x, y + h + f + 0.010, z + 0.075)
        dome(J.p, c, (w / 2 + 0.10, 0.072), 0.075, 8, sink=0.006, seed=int(x * 53 + y * 7) % 997, turn=-math.atan2(e[2], e[0]), **SILL)


def house():
    J = Joiner(501)
    p, rng, ice = J.p, J.rng, []
    face = 0.075                                              # how far a log bulges out of the plane of its wall
    n = int(round((WALL - 0.24) / COURSE))
    y0 = WALL - n * COURSE
    # walls: long logs front and back, the gables half a course higher
    logs(J, (-HX, HZ), (HX, HZ), (0, 1), y0, n, COURSE, seg=5)
    logs(J, (HX, -HZ), (-HX, -HZ), (0, -1), y0, n, COURSE, seg=1, prof=3)
    for s in (-1, 1):
        a, b = ((s * HX, s * HZ), (s * HX, -s * HZ))
        logs(J, a, b, (s, 0), y0 - COURSE / 2, n + 1, COURSE, seg=2, prof=4)
        for k in range(n + 1):                                # log ends, crossed at the corners
            y, far = y0 + COURSE * k, y0 + COURSE * k > 2.4
            m = 6 if far else 4
            r = COURSE * 0.53
            if k < n:
                stub(J, (s * (HX - 0.05), y + COURSE / 2, HZ - 0.085), (s * (HX + 0.27 + rng.uniform(-0.03, 0.05)), y + COURSE / 2, HZ - 0.085), r, m)
            stub(J, (s * (HX - 0.085), y, HZ - 0.05), (s * (HX - 0.085), y, HZ + 0.27 + rng.uniform(-0.03, 0.05)), r, m)
        for z in (-HZ + 0.02,):                               # behind, the corner is boarded over
            slat(J, (s * (HX + 0.03), 0.1, z - 0.02), (s * (HX + 0.03), WALL, z - 0.02), 0.30, 0.16, up=(s, 0, 0), strip="tar0")
            slat(J, (s * (HX - 0.05), 0.1, z - 0.08), (s * (HX - 0.05), WALL, z - 0.08), 0.30, 0.16, up=(0, 0, -1), strip="tar1")
    # gables over the walls: upright boards, a small window
    for s in (-1, 1):
        planks(J, (s * (HX + 0.02), s * HZ), (s * (HX + 0.02), -s * HZ), (s, 0), WALL - 0.06, lambda q: roof_y(HZ - q) - 0.05, 0.26, strips=("tar0", "tar1"), tint=1.0)
        slat(J, (s * (HX + 0.05), WALL - 0.05, -HZ - 0.02), (s * (HX + 0.05), WALL - 0.05, HZ + 0.02), 0.17, 0.10, up=(s, 0, 0), strip="tar1")
        turn = (lambda s_: lambda q: arr(s_ * (HX + q[2]), q[1], -s_ * q[0]))(s)
        frame_window(J, 0.0, 5.42, 0.44, 0.60, 0.0, "win%d" % (s > 0), out=(s, 0, 0), cross=(1, 1), at=turn)
        frame_window(J, -1.3 * s, 3.28, 0.56, 0.84, face - 0.01, "win2", out=(s, 0, 0), at=turn)
    # windows of the front: a row upstairs that shows above the snowbank, fewer below
    for i, x in enumerate((-4.75, 0.72, 2.58, 4.44)):
        frame_window(J, x, 3.30, 0.62, 0.90, HZ + face - 0.012, "win%d" % ((i * 2 + 1) % 3))
    for i, x in enumerate((-4.75, 1.20, 3.90)):
        frame_window(J, x, 0.98, 0.66, 0.96, HZ + face - 0.012, "win%d" % ((i + 2) % 3), cross=(1, 1))
    # ---- roof: purlins that look out of the gables, rafters, soffits, eaves boards
    d = unit(arr(0, PITCH, -1))
    nn = arr(0, d[2] * -1, PITCH / math.hypot(PITCH, 1))
    X = HX + GABLE
    for z in (0, 1.62, -1.62, HZ, -HZ):
        for s in (-1, 1):
            y = roof_y(z) - (0.20 if abs(z) == HZ else 0.17)
            stub(J, (s * (HX - 0.02), y, z), (s * (X - 0.09), y, z), 0.115, 7)
    for s in (-1, 1):
        ze = s * (HZ + EAVE)
        q = [(-X * s, roof_y(ze) - 0.055, ze), (X * s, roof_y(ze) - 0.055, ze), (X * s, roof_y(HZ) - 0.055, s * (HZ - 0.02)), (-X * s, roof_y(HZ) - 0.055, s * (HZ - 0.02))]
        flat(J, q, "plank2", 0.80, 4, look=(0, -1, 0))        # soffit, seen from below
        slat(J, (-X, roof_y(ze) - 0.055, ze + s * 0.012), (X, roof_y(ze) - 0.055, ze + s * 0.012), 0.155, 0.045, up=(0, 0, s), strip="plank2", seg=2.6, tint=0.72, warp=0.010)
        for g in (-1, 1):                                     # gables: soffit and barge boards, two deep
            a, b = arr(g * (X + 0.01), roof_y(ze) - 0.02 - 0.0, ze * 1.012), arr(g * (X + 0.01), RIDGE - 0.02, 0)
            up = unit(np.cross(b - a, (1, 0, 0)))
            up = up if up[1] > 0 else -up
            slat(J, a - up * 0.055, b - up * 0.055, 0.21, 0.050, up=(g, 0, 0), strip="plank2", seg=1.6, tint=0.72, warp=0.006)
            q = [(g * HX, roof_y(ze) - 0.05, ze), (g * HX, RIDGE - 0.05, 0), (g * X, RIDGE - 0.05, 0), (g * X, roof_y(ze) - 0.05, ze)]
            flat(J, q, "plank2", 0.75, 3, look=(0, -1, 0))
    for i in range(15):                                       # rafter tails under the front eaves
        x = -HX + 0.18 + i * (2 * HX - 0.36) / 14
        if abs(x - BAY_X) < BAY_W + 0.55:
            continue
        a, b = arr(x, roof_y(HZ) - 0.115, HZ), arr(x, roof_y(HZ + EAVE - 0.10) - 0.115, HZ + EAVE - 0.10)
        slat(J, b, a, 0.09, 0.12, up=unit(arr(0, -1, -PITCH)), strip="beam0", tint=0.62, ends=(1, 0), warp=0)
    porch(J)
    chimney(J)
    # ---- icicles
    for a, b, m, seed in (((-X + 0.1, 0, 0), (BAY_X - BAY_W - 0.62, 0, 0), 14, 3), ((BAY_X + BAY_W + 0.62, 0, 0), (X - 0.1, 0, 0), 24, 8)):
        z = HZ + EAVE + 0.045
        add_ice(ice, icicles(J, (a[0], roof_y(z) - 0.125, z), (b[0], roof_y(z) - 0.125, z), m, 0.10, 0.62, 4, seed, 0.027))
    ez = HZ + BAY_Z
    for s in (-1, 1):
        x = BAY_X + s * (BAY_W + 0.33)
        add_ice(ice, icicles(J, (x, bay_y(x) - 0.10, HZ + 0.75), (x, bay_y(x) - 0.10, ez + 0.20), 7, 0.08, 0.40, 4, 21 + s, 0.022))
    # ---- snow on the roof: four slopes melted into one
    e = roof_y(HZ + EAVE)
    S = [slab((0, e, s * (HZ + EAVE)), (1, 0, 0), (0, RIDGE - e, -s * (HZ + EAVE)), X + 0.02, math.hypot(RIDGE - e, HZ + EAVE), 0.60, 0.15, 0.15, 11 + s, 0.27) for s in (1, -1)]
    S.append(roll((-X + 0.22, RIDGE + 0.27, 0), (X - 0.22, RIDGE + 0.27, 0), 0.30))
    B = bay_y(BAY_X + BAY_W + 0.36)
    S.append(roll((BAY_X, bay_y(BAY_X) + 0.17, 1.2), (BAY_X, bay_y(BAY_X) + 0.17, ez + 0.20), 0.20))
    S += [slab((BAY_X + s * (BAY_W + 0.36), B, (1.4 + ez + 0.32) / 2), (0, 0, 1), (-s * (BAY_W + 0.36), bay_y(BAY_X) - B, 0), (ez + 0.32 - 1.4) / 2, math.hypot(BAY_W + 0.36, bay_y(BAY_X) - B), 0.40, 0.10, 0.10, 31 + s, 0.19) for s in (1, -1)]

    def under(P):
        x, y, z = P.T
        main = (y < roof_y(z) - 0.02) & (np.abs(x) < X - 0.06) & (np.abs(z) < HZ + EAVE - 0.06)
        bay = (y < bay_y(x) - 0.02) & (np.abs(x - BAY_X) < BAY_W + 0.30) & (z < ez + 0.26) & (z > 1)
        return main | bay
    v = roof_snow(p, S, (-X - 0.5, 4.0, -HZ - EAVE - 0.5), (X + 0.5, 8.0, ez + 0.75), 1450, 0.075, 0.30, under)
    # ---- the drift round the walls, a little one for the porch, steps trodden free
    heap(p, -HX - 0.05, HX + 0.05, -HZ - 0.05, HZ + 0.05, 0.66, 1.35, 0.35, 5, 13, 6, 3, 0.2, np.array([0, 0.16, 0.38, 0.66, 1.0]))
    heap(p, BAY_X - BAY_W - 0.02, BAY_X + BAY_W + 0.02, HZ + 0.2, HZ + BAY_Z + 0.02, 0.34, 0.75, 0.15, 9, 4, 3, 3, 0.2, np.array([0, 0.25, 0.60, 1.0]), side=lambda x, z: 0.25 if z > HZ + BAY_Z - 0.2 and abs(x - BAY_X) < 0.6 else 1.0)
    return finish(J, ice, 1.1, 0.40)


def bay_y(x):
    return 6.06 - 0.80 * np.abs(np.asarray(x) - BAY_X)


SMOKE = (CHIM[0], 8.62, CHIM[1])


def chimney(J):
    """Field stones without much mortar, a rim that sticks out, soot, and no snow where it is warm."""
    x, z = CHIM
    w, dp = 0.48, 0.40                                        # half width, half depth
    low, top, k = 6.95, 8.42, 6
    h = (top - low) / k
    for i in range(k):
        y = low + h * (i + 0.5)
        g = 0.012 * (k - i)
        W, D = w + g, dp + g
        tn = 0.92 - 0.18 * (i / k) ** 2
        for s in (-1, 1):
            cut = J.rng.uniform(-0.16, 0.16)
            parts = [(-W, W)] if s < 0 else [(-W, cut), (cut, W)] if i % 2 == 0 else [(-W, -0.16 + cut), (-0.16 + cut, 0.20 + cut), (0.20 + cut, W)]
            for a, b in parts:
                field_stone(J, (x + s * (a + b) / 2, y, z + s * D), ((b - a) / 2 - 0.004, h / 2 - 0.003), ((0, 0, s), 0.09), tn, 0.24 * min(1, 0.26 / (b - a)) + 0.06)
            parts = [(-D, D)] if i % 2 else [(-D, cut * 0.8), (cut * 0.8, D)]
            for a, b in parts:
                field_stone(J, (x + s * W, y, z - s * (a + b) / 2), ((b - a) / 2 - 0.004, h / 2 - 0.003), ((s, 0, 0), 0.09), tn, 0.24 * min(1, 0.26 / (b - a)) + 0.06)
    # mortar behind the stones, rim of slabs, flue
    b = arr(x, 0, z)
    for s in (-1, 1):
        flat(J, [b + arr(-w * s, low, s * (dp - 0.02)), b + arr(w * s, low, s * (dp - 0.02)), b + arr(w * s, top, s * (dp - 0.02)), b + arr(-w * s, top, s * (dp - 0.02))], "plank0", 0.42)
        flat(J, [b + arr(s * (w - 0.02), low, dp * s), b + arr(s * (w - 0.02), low, -dp * s), b + arr(s * (w - 0.02), top, -dp * s), b + arr(s * (w - 0.02), top, dp * s)], "plank0", 0.42)
        slat(J, b + arr(-w - 0.10, top + 0.055, s * (dp - 0.02)), b + arr(w + 0.10, top + 0.055, s * (dp - 0.02)), 0.24, 0.11, strip="stone_", tint=0.70, back=True, bev=0.022)
        slat(J, b + arr(s * (w - 0.02), top + 0.052, -dp + 0.09), b + arr(s * (w - 0.02), top + 0.052, dp - 0.09), 0.24, 0.108, strip="stone_", tint=0.66, back=True, bev=0.022, ends=(0, 0))
        flat(J, [b + arr(w * s, top + 0.10, -s * 0.26), b + arr(-w * s, top + 0.10, -s * 0.26), b + arr(-w * s, top - 0.5, -s * 0.26), b + arr(w * s, top - 0.5, -s * 0.26)][::-1], "dark_", 0.8)
        flat(J, [b + arr(-s * 0.34, top + 0.10, s * dp), b + arr(-s * 0.34, top + 0.10, -s * dp), b + arr(-s * 0.34, top - 0.5, -s * dp), b + arr(-s * 0.34, top - 0.5, s * dp)][::-1], "dark_", 0.8)
        dome(J.p, b + arr(s * (w - 0.03), top + 0.104, -0.05 * s), (0.125, 0.40), 0.10, 9, seed=60 + s)
    flat(J, [b + arr(-0.4, top - 0.4, 0.3), b + arr(0.4, top - 0.4, 0.3), b + arr(0.4, top - 0.4, -0.3), b + arr(-0.4, top - 0.4, -0.3)], "dark_", 0.5)
    dome(J.p, b + arr(-0.10, top + 0.106, -dp + 0.02), (0.30, 0.10), 0.085, 9, seed=71)


def porch(J):
    """Two storeys of posts in front of the door, a gallery upstairs with the lantern."""
    x, w, z0, z1 = BAY_X, BAY_W, HZ, HZ + BAY_Z
    p = J.p
    B = dict(strip="beam0", warp=0.0)
    for s in (-1, 1):
        for a, b in ((0.0, 2.70), (2.70, 4.98)):
            slat(J, (x + s * w, a, z1 - 0.09), (x + s * w, b, z1 - 0.09), 0.18, 0.18, up=(0, 0, 1), tint=0.62, back=True, ends=(0, 0), **B)
        slat(J, (x + s * w, 2.72, z0 + 0.02), (x + s * w, 2.72, z1 + 0.10), 0.16, 0.20, up=(s, 0, 0), tint=0.60, **B)
        slat(J, (x + s * w, 4.93, z0 + 0.02), (x + s * w, 4.93, z1 + 0.10), 0.15, 0.16, up=(s, 0, 0), tint=0.60, back=True, **B)
        for y in (2.62, 4.86):                                # knees
            slat(J, (x + s * (w - 0.04), y - 0.52, z1 - 0.09), (x + s * (w - 0.56), y, z1 - 0.09), 0.10, 0.09, up=(0, 0, 1), strip="beam0", tint=0.60, back=True, ends=(0, 0))
    slat(J, (x - w - 0.14, 2.72, z1 - 0.03), (x + w + 0.14, 2.72, z1 - 0.03), 0.20, 0.16, up=(0, 0, 1), tint=0.62, **B)
    slat(J, (x - w - 0.20, 4.93, z1 - 0.03), (x + w + 0.20, 4.93, z1 - 0.03), 0.17, 0.16, up=(0, 0, 1), tint=0.62, back=True, **B)
    flat(J, [(x - w, 2.80, z1), (x + w, 2.80, z1), (x + w, 2.80, z0), (x - w, 2.80, z0)], "plank1", 0.8, 6)
    flat(J, [(x + w, 2.64, z1), (x - w, 2.64, z1), (x - w, 2.64, z0), (x + w, 2.64, z0)], "plank2", 0.6, 5)
    # railing: flat boards sawn to a waist, a rail that hands have polished
    rail = [((x - w + 0.09, z1 - 0.09), (x + w - 0.09, z1 - 0.09), (0, 0, 1), 10), ((x - w, z1 - 0.18), (x - w, z0 + 0.06), (-1, 0, 0), 5), ((x + w, z0 + 0.06), (x + w, z1 - 0.18), (1, 0, 0), 5)]
    for a, b, o, m in rail:
        a, b, o = arr(a[0], 0, a[1]), arr(b[0], 0, b[1]), arr(*o)
        for y, h in ((2.93, 0.07), (3.66, 0.085)):
            slat(J, a + arr(0, y, 0), b + arr(0, y, 0), h, 0.085, up=o, strip="plank0", tint=0.80, back=True, ends=(0, 0), warp=0)
        for i in range(m):
            waist(J, a + (b - a) * (i + 0.5) / m, o, 2.95, 3.64, np.linalg.norm(b - a) / m * 0.5 - 0.006)
        dome(p, (a + b) / 2 + arr(0, 3.702, 0), (np.linalg.norm(b - a) / 2 - 0.02, 0.062), 0.080, 10, sink=0.008, seed=int(m * 7 + o[0]), turn=0 if o[2] else math.pi / 2, square=5.0, k=(1.0, 0.97, 0.62), f=(-0.10, 0.45, 0.94))
    # gable of the porch
    planks(J, (x - w - 0.05, z1 - 0.05), (x + w + 0.05, z1 - 0.05), (0, 1), 4.99, lambda s: bay_y(x - w - 0.05 + s) - 0.06, 0.21, strips=("tar0", "tar1"))
    planks(J, (x + w + 0.05, z1 - 0.10), (x - w - 0.05, z1 - 0.10), (0, -1), 4.99, lambda s: bay_y(x + w + 0.05 - s) - 0.06, 0.5, strips=("tar0",), tint=0.7)
    for s in (-1, 1):
        a, b = arr(x + s * (w + 0.36), bay_y(x + w + 0.36), z1 + 0.30), arr(x, bay_y(x), z1 + 0.30)
        u = unit(np.cross(b - a, (0, 0, 1)))
        u = u if u[1] > 0 else -u
        slat(J, a - u * 0.05, b - u * 0.05, 0.19, 0.045, up=(0, 0, 1), strip="paint", tint=0.95, back=True, warp=0)
        for k, o in ((0.06, 1), ):                            # boards of the roof from below, and their edge along the eaves
            q = [a - u * k, b - u * k, b - u * k + arr(0, 0, 1.6 - z1 - 0.30), a - u * k + arr(0, 0, 1.6 - z1 - 0.30)]
            flat(J, q, "plank2", 0.66, 5, look=(0, -1, 0))
        slat(J, a - u * 0.03, a - u * 0.03 + arr(0, 0, -1.75), 0.10, 0.04, up=(s, 0, 0), strip="plank2", tint=0.7, warp=0)
    # doors: one downstairs, one with a lit pane that opens on the gallery
    for y, h, lit in ((0.42, 2.02, 0), (2.84, 1.92, 1)):
        zf = z0 + 0.10
        planks(J, (x - 0.46, zf), (x + 0.46, zf), (0, 1), y, y + h, 0.19, strips=("plank2", "plank1"), tint=arr(0.62, 0.66, 0.74))
        for s in (-1, 1):
            slat(J, (x + s * 0.52, y - 0.02, zf - 0.01), (x + s * 0.52, y + h + 0.02, zf - 0.01), 0.11, 0.10, up=(0, 0, 1), strip="paint", ends=(0, 0))
        slat(J, (x - 0.62, y + h + 0.06, zf), (x + 0.62, y + h + 0.06, zf), 0.12, 0.12, up=(0, 0, 1), strip="paint")
        if lit:
            glass(J, [(x - 0.27, y + 1.02, zf + 0.012), (x + 0.27, y + 1.02, zf + 0.012), (x + 0.27, y + 1.66, zf + 0.012), (x - 0.27, y + 1.66, zf + 0.012)], "win2", (0.1, 0.1, 0.9, 0.72))
            for s in (-1, 1):
                slat(J, (x + s * 0.29, y + 0.98, zf + 0.02), (x + s * 0.29, y + 1.70, zf + 0.02), 0.05, 0.05, up=(0, 0, 1), strip="paint", ends=(0, 0), bev=0.008)
                slat(J, (x - 0.31, y + 1.34 + s * 0.345, zf + 0.022), (x + 0.31, y + 1.34 + s * 0.345, zf + 0.022), 0.05, 0.05, up=(0, 0, 1), strip="paint", bev=0.008)
            slat(J, (x, y + 1.02, zf + 0.018), (x, y + 1.66, zf + 0.018), 0.028, 0.03, up=(0, 0, 1), strip="paint", ends=(0, 0), bev=0.005)
            slat(J, (x - 0.27, y + 1.34, zf + 0.016), (x + 0.27, y + 1.34, zf + 0.016), 0.024, 0.03, up=(0, 0, 1), strip="paint", ends=(0, 0), bev=0.005)
    for i in range(3):                                        # steps
        slat(J, (x - 0.85, 0.36 - i * 0.13, z1 + 0.02 + i * 0.30), (x + 0.85, 0.36 - i * 0.13, z1 + 0.02 + i * 0.30), 0.32, 0.10, strip="beam0", tint=0.7)
    flat(J, [(x - w, 0.40, z1), (x + w, 0.40, z1), (x + w, 0.40, z0), (x - w, 0.40, z0)], "plank1", 0.7, 5)
    J.tube([(x + 0.10, 4.86, z1 - 0.10), (x + 0.10, 4.70, z1 - 0.10)], 0.006, 4)
    lamp(J, (x + 0.10, 4.71, z1 - 0.10), 0.46, 0.125, snow=False)


def waist(J, c, o, y0, y1, w):
    """A baluster board, narrower in the middle."""
    o = np.asarray(o, float)
    t = np.cross((0, 1, 0), o)
    ys = np.array([0, 0.22, 0.5, 0.78, 1.0]) * (y1 - y0) + y0
    ws = np.array([1.0, 1.0, 0.56, 1.0, 1.0]) * w
    P = np.array([np.asarray(c, float) + arr(0, y, 0) + t * s * ww + o * 0.013 for y, ww in zip(ys, ws) for s in (-1, 1)])
    name, o0 = "plank%d" % J.rng.integers(2), J.rng.uniform(0, 2)
    U = np.array([strip_uv(name, np.array([o0 + q[1]]), np.array([0.5 + 0.4 * s]))[0] for i, q in enumerate(P) for s in ((-1, 1)[i % 2],)])
    T = np.array([q for k in range(4) for q in ((2 * k, 2 * k + 1, 2 * k + 3), (2 * k, 2 * k + 3, 2 * k + 2))])
    b = 0.78 * J.rng.uniform(0.9, 1.05)
    for s in (1, -1):
        V = P if s > 0 else P - o * 0.026
        N = np.tile(o * s, (10, 1))
        J.p.add(J.mat, V, N, U, facing(V, T, N), b)


# ------------------------------------------------------------------------------------------ the fence

LEN = 2.5
BOARDS = [(0.205, 1.425), (0.235, 1.490), (0.185, 1.385), (0.250, 1.462), (0.215, 1.488), (0.200, 1.405), (0.245, 1.470), (0.190, 1.440), (0.225, 1.500), (0.215, 1.395), (0.185, 1.468), (0.150, 1.448)]


CAPS = [(1, 0.050, 0.004), (1, 0.085, 0.0), (1, 0.036, 0.008), (2, 0.092, 0.0), (1, 0.040, 0.0), (1, 0.074, 0.004), (1, 0.060, 0.0), (1, 0.095, 0.0), (1, 0.034, 0.010), (2, 0.070, 0.0)]


def fence():
    """2.5 m of old boards, side by side in two layers, under a skin of ice. The court lies towards -X, its side at x = 0."""
    J = Joiner(733)
    p, rng = J.p, J.rng
    w = np.array([b[0] for b in BOARDS])
    w = w / w.sum() * LEN
    e = np.concatenate([[0], np.cumsum(w)]) - LEN / 2
    kinds = ["plank0", "plank1", "plank1", "plank2", "plank0", "plank1", "beam0", "plank0", "plank1", "plank2", "plank0", "beam0"]      # three ages
    tones = [0.98, 0.90, 0.80, 0.96, 1.00, 0.86, 1.02, 0.92, 0.98, 0.84, 0.94, 0.86]
    top = np.array([b[1] for b in BOARDS])
    for k in range(len(w)):
        zc, lean = (e[k] + e[k + 1]) / 2, rng.uniform(-0.004, 0.004)
        x = 0.050 + rng.uniform(-0.005, 0.005)
        slat(J, (x, -0.04, zc - lean), (x, top[k], zc + lean), w[k] - 0.007, 0.036, up=(-1, 0, 0), strip=kinds[k], tint=tones[k], bev=0.010, ends=(0, 1), back=True, wear=0.0)
    k = 0
    for m, h, back in CAPS:                                   # boards it covers, how high, how far it has slid outwards
        lo, hi, t = e[k], e[k + m], top[k:k + m]
        dome(p, (0.074 + back, t.mean() - 0.004, (lo + hi) / 2), (0.070 + 0.10 * back, (hi - lo) / 2 + 0.004), h, 8 + 2 * (m > 1), sink=0.012 + np.ptp(t) / 2, seed=300 + k, square=2.6, k=(1.0, 0.98, 0.42), f=(-0.10, 0.42, 0.88))
        k += m
    # second layer over the joints, rails and posts outside
    planks(J, (0.100, LEN / 2), (0.100, -LEN / 2), (1, 0), -0.04, 1.36, 0.23, strips=("plank0", "plank1", "plank2"), tint=0.92)
    flat(J, [(0.074, -0.04, -LEN / 2), (0.074, 1.34, -LEN / 2), (0.074, 1.34, LEN / 2), (0.074, -0.04, LEN / 2)], "dark_", 0.6, look=(-1, 0, 0))
    for y in (0.50, 1.16):
        slat(J, (0.140, y, -LEN / 2), (0.140, y, LEN / 2), 0.13, 0.080, up=(1, 0, 0), strip="beam0", tint=0.84, ends=(0, 0), off=0.3)
        for s in (-1, 1):
            J.peg((0.178, y, s * 0.62 - 0.12), (1, 0, 0), 0.013, 0.010, 5, iron=True)
    for z in (-0.62, 0.62):
        slat(J, (0.235, -0.04, z), (0.235, 1.43, z + 0.01), 0.14, 0.12, up=(1, 0, 0), strip="beam0", tint=0.78)
        dome(p, (0.235, 1.424, z + 0.01), (0.072, 0.082), 0.10, 8, seed=330 + int(z > 0))
    # drifts: a hand's breadth towards the court, knee-high outside
    z = rings(LEN, 18)
    t = np.array([[0, 0.16, 0.36, 0.58, 0.80, 1.0]])
    H, W = np.maximum(0.125 + 0.110 * wave(z, 2, 131) + 0.050 * wave(z, 5, 132), 0.06), 0.170 + 0.085 * wave(z, 3, 133) + 0.040 * wave(z, 7, 134)
    skin(p, np.stack([0.030 - (W + 0.03) * t, (H + 0.014) * fall(t, 0.95) - 0.014, z + 0 * t], -1))
    soft_toe(p, 6, (0.12, 0.45, 1.0))
    H, W = 0.42 + 0.075 * wave(z, 2, 141) + 0.03 * wave(z, 5, 142), 0.50 + 0.09 * wave(z, 3, 143) + 0.04 * wave(z, 7, 144)
    skin(p, np.stack([0.15 + W * t, (H + 0.03) * fall(t, 0.75) - 0.03, z + 0 * t], -1))
    soft_toe(p, 6, (0.12, 0.45, 1.0))
    P, S = p.solid()
    more = np.vstack([P - [0, 0, LEN], P + [0, 0, LEN]]), np.vstack([S, S + len(P)])
    return finish(J, [skin_of_ice(e, top)], 0.6, 0.46, extra=more)


def skin_of_ice(e, top):
    """Frozen water over the boards: thin at the top, bulging where it ran, thick at the foot. Repeats with the length."""
    m = 9
    n = len(top)
    zs, tops = [], []
    for k in range(n):
        for f in (0.03, 0.36, 0.68, 0.97):
            zs.append(e[k] + (e[k + 1] - e[k]) * f)
            tops.append(top[k] - 0.006)
    zs, tops = np.array([-LEN / 2] + zs + [LEN / 2]), np.array([min(top[0], top[-1]) - 0.02] + tops + [min(top[0], top[-1]) - 0.02])
    y = np.array([0.0, 0.10, 0.24, 0.42, 0.62, 0.82, 0.93, 1.0])[None] * tops[:, None]

    def depth(z, y):                                          # how far the ice stands out from the boards towards the court
        a = 0.55 * wave(z, 9, 151, LEN) + 0.45 * wave(z, 21, 152, LEN)
        b = wave(z + 0.10 * np.sin(y * 3.1), 4, 153, LEN)
        g = np.array([np.min(np.abs(e - q)) for q in np.ravel(z)]).reshape(np.shape(z))
        th = 0.024 + 0.011 * a * (0.5 + 0.5 * np.sin(y * 2.3 + 1.0)) + 0.010 * b
        th = th - 0.009 * np.exp(-(g / 0.022) ** 2) * sstep(0.15, 0.7, y)
        return np.clip(th, 0.007, None) + 0.040 * sstep(0.55, 0.0, y) ** 1.5
    Z = np.repeat(zs[:, None], y.shape[1], 1)
    f = lambda z, q: 0.034 - depth(z, q)
    X = f(Z, y)
    X[:, -1] = 0.024
    d = 0.012
    gz, gy = (f(Z + d, y) - f(Z - d, y)) / (2 * d), (f(Z, y + d) - f(Z, np.maximum(y - d, 0))) / (2 * d)
    N = unit(np.stack([-np.ones_like(X), gy, gz], -1))
    V = np.stack([X, y - 0.02 * (y == 0), Z], -1)
    a, b = V.shape[:2]
    i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing="ij")
    q = (i * b + j).ravel()
    T = np.vstack([np.stack([q, q + b, q + b + 1], 1), np.stack([q, q + b + 1, q + 1], 1)])
    U = np.stack([(Z + LEN / 2) / LEN, 1 - y / 1.6], -1)
    al = 0.86 + 0.14 * sstep(0.8, 0.0, y) - 0.30 * sstep(0.90, 1.0, y / tops[:, None])
    C = np.concatenate([np.ones(V.shape), al[..., None]], -1)
    V, N = V.reshape(-1, 3), N.reshape(-1, 3)
    return V, N, U.reshape(-1, 2), facing(V, T, N), C.reshape(-1, 4)


def fence_end():
    """The thick post at either end of the fence: hewn by hand, bound with iron, leaning a little."""
    J = Joiner(741)
    p = J.p
    h = 1.74
    J.board((0.178, -0.05, 0.0), (0.186, h, 0.006), 0.40, 0.40, up=(-1, 0, 0), kind="beam", strip="beam0", seg=0.62, bev=0.045, warp=0.0, grow=0.0, tint=0.98, ends=(0, 1))
    for y in (1.40, 0.62):
        c, r, q = arr(0.178 + 0.008 * (y + 0.05) / (h + 0.05), y, 0.006 * (y + 0.05) / (h + 0.05)), 0.199, 0.045
        P = [(-r, -r + q), (-r, r - q), (-r + q, r), (r - q, r), (r, r - q), (r, -r + q), (r - q, -r), (-r + q, -r), (-r, -r + q)]
        P = np.array([c + arr(a, 0, b) for a, b in P])
        V, N, U = [], [], []
        for k, v in enumerate(P):
            o = unit((v - c) * [1, 0, 1])
            for yy, g in ((-0.026, -0.002), (-0.022, 0.007), (0.022, 0.007), (0.026, -0.002)):
                V.append(v + o * g + arr(0, yy, 0))
                N.append(unit(o + arr(0, np.sign(yy) * 0.35, 0)))
                U.append(patch_uv("iron", arr(abs((k * 0.23) % 2 - 1)), arr(0.5 + yy * 5)))
        T = [q_ for k in range(8) for j in range(3) for q_ in ((k * 4 + j, k * 4 + j + 1, k * 4 + j + 5), (k * 4 + j, k * 4 + j + 5, k * 4 + j + 4))]
        V, N = np.array(V), np.array(N)
        p.add("timber", V, N, np.array(U).reshape(-1, 2), facing(V, T, N), 1.0)
        for z in (-0.10, 0.10):
            J.peg((-0.024, y, z), (-1, 0, 0), 0.012, 0.010, 6, iron=True)
    dome(p, (0.186, h - 0.004, 0.006), (0.236, 0.236), 0.19, 14, sink=0.045, seed=5, square=4.6, k=(1.0, 1.04, 0.95, 0.72, 0.38), f=(-0.10, 0.22, 0.58, 0.86, 0.98))
    heap(p, -0.015, 0.38, -0.20, 0.20, 0.30, 0.34, 0.06, 23, 4, 4, 4, 0.25, np.array([0, 0.14, 0.32, 0.54, 0.78, 1.0]), side=lambda x, z: 0.50 + 0.85 * float(sstep(0.02, 0.34, x)))
    return finish(J, None, 0.7, 0.46)


# ------------------------------------------------------------------------------------------ the barn

BX, BZ, BWALL, BRIDGE = 3.0, 2.5, 2.72, 5.10


def barn_y(x):
    return BRIDGE - (BRIDGE - BWALL) / BX * abs(x)


def leaf(J, at, w, h, turn=0.0, z=0.0, tint=0.9, bars=(0.18, 0.80), brace=True):
    """A door of boards with ledges, a brace and iron hinges. at: its lower corner on the hinge side; opens outwards round it."""
    c, s = math.cos(turn), math.sin(turn)
    t = arr(c, 0, s) if w > 0 else arr(-c, 0, s)
    o = arr(-t[2], 0, t[0]) if w > 0 else arr(t[2], 0, -t[0])
    a, L = np.asarray(at, float) + o * z, abs(w)
    b = a + t * L
    if w > 0:
        planks(J, (a[0], a[2]), (b[0], b[2]), (o[0], o[2]), a[1], a[1] + h, 0.19, tint=tint)
        if turn:
            planks(J, (b[0] - o[0] * 0.03, b[2] - o[2] * 0.03), (a[0] - o[0] * 0.03, a[2] - o[2] * 0.03), (-o[0], -o[2]), a[1], a[1] + h, 0.25, tint=tint * 0.8)
    else:
        planks(J, (b[0], b[2]), (a[0], a[2]), (o[0], o[2]), a[1], a[1] + h, 0.19, tint=tint)
    ys = [a[1] + h * f for f in bars]
    for y in ys:
        slat(J, a + arr(0, y - a[1], 0) + o * 0.022 + t * 0.03, b + arr(0, y - a[1], 0) + o * 0.022 - t * 0.03, 0.15, 0.045, up=o, strip="plank2", tint=0.85, warp=0)
        q = a + arr(0, y - a[1], 0) + o * 0.049
        J.strap([q - t * 0.05, q + t * 0.02, q + t * L * 0.62], 0.045, 0.006, side=(0, 1, 0))
    if brace:
        slat(J, a + arr(0, ys[0] - a[1] + 0.07, 0) + o * 0.020 + t * 0.10, a + arr(0, ys[1] - a[1] - 0.07, 0) + o * 0.020 + t * (L - 0.10), 0.13, 0.040, up=o, strip="plank2", tint=0.80, warp=0, ends=(0, 0))


def barn():
    J = Joiner(611)
    p, rng, ice = J.p, J.rng, []
    course = 0.29
    for a, b, o, seg in (((-BX, BZ), (BX, BZ), (0, 1), 3), ((BX, BZ), (BX, -BZ), (1, 0), 2), ((BX, -BZ), (-BX, -BZ), (0, -1), 1), ((-BX, -BZ), (-BX, BZ), (-1, 0), 1)):
        logs(J, a, b, o, 0.0, 2, course, seg=seg, prof=4)
    for s in (-1, 1):
        for k in (1,):                                        # the lowest ones lie under the drift
            stub(J, (s * (BX - 0.05), course * (k + 0.5), BZ - 0.08), (s * (BX + 0.24), course * (k + 0.5), BZ - 0.08), course * 0.52, 6)
            stub(J, (s * (BX - 0.08), course * (k + 1.0), BZ - 0.05), (s * (BX - 0.08), course * (k + 1.0), BZ + 0.24), course * 0.50, 6)
    y0 = course * 2 - 0.02
    grey = ("plank0", "plank1", "plank1", "plank2")
    planks(J, (-BX, BZ + 0.03), (BX, BZ + 0.03), (0, 1), y0, lambda s: barn_y(s - BX) - 0.04, 0.235, strips=grey, tint=0.80)
    planks(J, (BX, -BZ - 0.03), (-BX, -BZ - 0.03), (0, -1), y0, lambda s: barn_y(BX - s) - 0.04, 0.50, strips=grey, tint=0.80)
    for s in (-1, 1):
        planks(J, (s * (BX + 0.03), s * BZ), (s * (BX + 0.03), -s * BZ), (s, 0), y0, BWALL - 0.02, 0.24 if s > 0 else 0.55, strips=grey, tint=0.80)
        for z in (BZ + 0.035, -BZ - 0.035):                   # corner boards
            f = np.sign(z)
            slat(J, (s * (BX - 0.055), y0, z + f * 0.010), (s * (BX - 0.055), BWALL + 0.02, z + f * 0.010), 0.17, 0.05, up=(0, 0, f), strip="beam0", tint=0.72, ends=(0, 0), warp=0)
            slat(J, (s * (BX + 0.045), y0, z - f * 0.050), (s * (BX + 0.045), BWALL - 0.03, z - f * 0.050), 0.17, 0.05, up=(s, 0, 0), strip="beam0", tint=0.72, ends=(0, 0), warp=0)
    slat(J, (-BX - 0.02, 2.74, BZ + 0.055), (BX + 0.02, 2.74, BZ + 0.055), 0.17, 0.07, up=(0, 0, 1), strip="beam0", tint=0.72, seg=2)
    # doors
    zf = BZ + 0.05
    leaf(J, (-1.22, 0.30, zf), 1.20, 2.16, 0.0, 0.05)
    leaf(J, (1.22, 0.30, zf), -1.20, 2.16, 0.0, 0.05)
    for s in (-1, 1):
        slat(J, (s * 1.31, 0.10, zf + 0.03), (s * 1.31, 2.56, zf + 0.03), 0.17, 0.11, up=(0, 0, 1), strip="beam0", tint=0.70, ends=(0, 0))
    slat(J, (-1.42, 2.56, zf + 0.035), (1.42, 2.56, zf + 0.035), 0.18, 0.13, up=(0, 0, 1), strip="beam0", tint=0.70, warp=0)
    slat(J, (-0.42, 1.36, zf + 0.11), (0.42, 1.36, zf + 0.11), 0.10, 0.06, up=(0, 0, 1), strip="plank2", tint=0.75, warp=0)
    for s in (-1, 1):
        J.strap([(s * 0.26, 1.27, zf + 0.09), (s * 0.26, 1.29, zf + 0.15), (s * 0.26, 1.43, zf + 0.15), (s * 0.26, 1.45, zf + 0.09)], 0.04, 0.007, side=(1, 0, 0))
    # hayloft: a dark hole, its door ajar, a beam with a wheel above it
    y1, h1, w1 = 3.10, 1.12, 0.96
    flat(J, [(-w1 / 2, y1, zf + 0.012), (w1 / 2, y1, zf + 0.012), (w1 / 2, y1 + h1, zf + 0.012), (-w1 / 2, y1 + h1, zf + 0.012)], "dark_", 0.75, look=(0, 0, 1))
    for s in (-1, 1):
        slat(J, (s * (w1 / 2 + 0.06), y1 - 0.02, zf + 0.02), (s * (w1 / 2 + 0.06), y1 + h1 + 0.02, zf + 0.02), 0.13, 0.09, up=(0, 0, 1), strip="beam0", tint=0.72, ends=(0, 0))
        slat(J, (-w1 / 2 - 0.16, y1 + h1 / 2 + s * (h1 / 2 + 0.06), zf + 0.03), (w1 / 2 + 0.16, y1 + h1 / 2 + s * (h1 / 2 + 0.06), zf + 0.03), 0.13, 0.11, up=(0, 0, 1), strip="beam0", tint=0.72, warp=0)
    leaf(J, (-w1 / 2 + 0.02, y1 + 0.03, zf + 0.07), w1 - 0.04, h1 - 0.06, 0.62, 0.0, 0.92, brace=False)
    slat(J, (0, 4.62, BZ - 0.1), (0, 4.62, BZ + 0.98), 0.13, 0.15, up=(0, 1, 0), strip="beam0", tint=0.72, back=True, warp=0)
    wheel(J, (0, 4.38, BZ + 0.80), 0.105)
    J.tube([(0, 4.55, BZ + 0.80), (0, 4.40, BZ + 0.80)], 0.008, 4)
    J.tube([(0.10, 4.38, BZ + 0.80), (0.102, 3.9, BZ + 0.80), (0.10, 3.32, BZ + 0.80), (0.085, 3.26, BZ + 0.80), (0.10, 3.21, BZ + 0.80), (0.13, 3.24, BZ + 0.80)], 0.011, 4, strip="rope")
    J.tube([(-0.10, 4.38, BZ + 0.80), (-0.13, 3.7, BZ + 0.74), (-0.22, 3.0, BZ + 0.60), (-0.32, 2.62, BZ + 0.26)], 0.011, 4, strip="rope")
    dome(p, (0, 4.692, BZ + 0.52), (0.085, 0.44), 0.10, 8, seed=88)
    # roof
    EV, GB = 0.55, 0.48
    X, Z, e = BX + EV, BZ + GB, barn_y(BX + EV)
    for s in (-1, 1):
        q = [(s * X, e - 0.05, -Z), (s * X, e - 0.05, Z), (s * (BX - 0.05), barn_y(BX) - 0.05 + 0.04, Z), (s * (BX - 0.05), barn_y(BX) - 0.05 + 0.04, -Z)]
        flat(J, q, "plank2", 0.75, 3, look=(0, -1, 0))
        slat(J, (s * (X + 0.012), e - 0.055, -Z), (s * (X + 0.012), e - 0.055, Z), 0.15, 0.045, up=(s, 0, 0), strip="plank2", tint=0.72, seg=2)
        for g in (-1, 1):
            a, b = arr(s * (X + 0.02), e - 0.075, g * (Z + 0.01)), arr(0, BRIDGE - 0.075, g * (Z + 0.01))
            slat(J, a, b, 0.20, 0.05, up=(0, 0, g), strip="plank2", tint=0.74, warp=0.006, seg=1.6)
            q = [(s * X, e - 0.05, g * BZ), (0, BRIDGE - 0.05, g * BZ), (0, BRIDGE - 0.05, g * Z), (s * X, e - 0.05, g * Z)]
            flat(J, q, "plank2", 0.70, 3, look=(0, -1, 0))
        stub(J, (s * 1.55, barn_y(1.55) - 0.17, BZ), (s * 1.55, barn_y(1.55) - 0.17, Z - 0.08), 0.10, 6)
    stub(J, (0, BRIDGE - 0.20, BZ), (0, BRIDGE - 0.20, Z - 0.08), 0.10, 6)
    S = [slab((s * X, e, 0), (0, 0, 1), (-s * X, BRIDGE - e, 0), Z + 0.02, math.hypot(X, BRIDGE - e), 0.46, 0.13, 0.13, 51 + s, 0.21) for s in (1, -1)]
    S.append(roll((0, BRIDGE + 0.20, -Z + 0.2), (0, BRIDGE + 0.20, Z - 0.2), 0.24))
    roof_snow(p, S, (-X - 0.45, 1.8, -Z - 0.4), (X + 0.45, 6.0, Z + 0.4), 660, 0.07, 0.26, lambda P: (P[:, 1] < BRIDGE - (BRIDGE - BWALL) / BX * np.abs(P[:, 0]) - 0.02) & (np.abs(P[:, 0]) < X - 0.05) & (np.abs(P[:, 2]) < Z - 0.05))
    for s, m in ((1, 12), (-1, 8)):
        x = s * (X + 0.05)
        add_ice(ice, icicles(J, (x, e - 0.13, -Z + 0.1), (x, e - 0.13, Z - 0.1), m, 0.08, 0.46, 4, 90 + s, 0.024))
    ladder(J)
    skis(J)
    sledge(J)
    heap(p, -BX - 0.04, BX + 0.04, -BZ - 0.04, BZ + 0.04, 0.50, 1.05, 0.3, 15, 7, 6, 3, 0.2, np.array([0, 0.18, 0.45, 1.0]), side=lambda x, z: 0.45 if z > BZ - 0.2 and abs(x) < 1.5 else 1.0)
    return finish(J, ice, 1.0, 0.42)


def wheel(J, c, r):
    """The grooved wheel of the hoist."""
    c = np.asarray(c, float)
    a = np.arange(10) / 10 * math.tau
    o = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
    R = [c + o * r * f + arr(0, 0, z) for f, z in ((1.0, 0.032), (0.80, 0.0), (1.0, -0.032))]
    V = np.vstack(R + [c + arr(0, 0, 0.040), c - arr(0, 0, 0.040)])
    N = np.vstack([unit(o + arr(0, 0, 0.8)), o, unit(o - arr(0, 0, 0.8)), arr(0, 0, 1)[None], arr(0, 0, -1)[None]])
    T = [t for k in range(2) for j in range(10) for t in ((k * 10 + j, k * 10 + (j + 1) % 10, k * 10 + 10 + (j + 1) % 10), (k * 10 + j, k * 10 + 10 + (j + 1) % 10, k * 10 + 10 + j))]
    T += [(j, (j + 1) % 10, 30) for j in range(10)] + [(20 + j, 20 + (j + 1) % 10, 31) for j in range(10)]
    uv = np.vstack([patch_uv("end6", 0.5 + 0.45 * np.cos(a) * f, 0.5 + 0.45 * np.sin(a) * f) for f in (1, 0.8, 1)] + [patch_uv("end6", arr(0.5), arr(0.5))] * 2)
    J.p.add("timber", V, N, uv, facing(V, T, N), 0.8)


def ladder(J):
    """Hangs along the side of the barn on two forged hooks."""
    x, z0, z1 = BX + 0.17, -1.85, 1.65
    for y in (1.48, 1.86):
        slat(J, (x, y, z0), (x, y + 0.01, z1), 0.075, 0.045, up=(1, 0, 0), strip="plank0", tint=0.95, back=True, seg=1.3)
    for i in range(9):
        z = z0 + 0.22 + i * (z1 - z0 - 0.44) / 8
        slat(J, (x, 1.50, z), (x, 1.84, z), 0.036, 0.034, up=(1, 0, 0), strip="plank1", tint=0.9, back=True, ends=(0, 0), bev=0.009)
    for z in (-1.18, 1.02):
        J.strap([(BX + 0.05, 2.08, z), (BX + 0.056, 1.93, z), (BX + 0.12, 1.905, z), (x + 0.045, 1.912, z), (x + 0.060, 1.96, z)], 0.035, 0.010, side=(0, 0, 1))
    dome(J.p, (x + 0.002, 1.902, -0.1), (0.026, 1.62), 0.045, 10, sink=0.004, seed=31, **SILL)


def skis(J):
    """A pair of long wooden skis with turned-up tips, and one stick."""
    for i, (x, lean) in enumerate(((2.06, 0.0), (2.21, 0.05))):
        a, b = arr(x, 0.24, BZ + 0.62), arr(x + lean, 2.16, BZ + 0.115)
        d = unit(b - a)
        n = unit(np.cross((1, 0, 0), d))
        n = n if n[2] > 0 else -n
        L = np.linalg.norm(b - a)
        s = np.array([0, 0.03, 0.5, 0.86, 0.93, 1.0, 1.05, 1.09])
        P = a + np.outer(s * L, d) + np.outer(0.55 * np.clip(s - 0.86, 0, 1) ** 1.6 * L * 1.1, n)
        W = np.array([0.030, 0.043, 0.036, 0.043, 0.043, 0.036, 0.022, 0.006])
        t = unit(np.gradient(P, axis=0))
        side = arr(1, 0, 0)
        m = unit(np.cross(side, t))
        m = m * np.sign(m[:, 2:3])
        th = 0.011
        q = [(-1, -1), (-1, 1), (1, 1), (1, -1)]
        for (u0, v0), (u1, v1) in zip(q, q[1:] + q[:1]):
            A, B = P + side * (W * u0)[:, None] + m * th * v0, P + side * (W * u1)[:, None] + m * th * v1
            nn = m * (v0 + v1) / 2 if v0 == v1 else np.tile(side * (u0 + u1) / 2, (len(P), 1))
            V, N = np.vstack([A, B]), np.vstack([nn, nn])
            k = np.arange(len(P) - 1)
            T = np.vstack([np.stack([k, k + 1, len(P) + k + 1], 1), np.stack([k, len(P) + k + 1, len(P) + k], 1)])
            uv = np.vstack([strip_uv("plank2", s * L + i, np.full(len(P), 0.2)), strip_uv("plank2", s * L + i, np.full(len(P), 0.7))])
            J.p.add("timber", V, N, uv, facing(V, T, N), 1.0)
        c = a + d * L * 0.46 + n * 0.014
        J.strap([c - side * 0.046 - n * 0.012, c - side * 0.035 + n * 0.030, c + n * 0.045, c + side * 0.035 + n * 0.030, c + side * 0.046 - n * 0.012], 0.05, 0.005, side=d, tint=arr(1.0, 0.75, 0.55))
    a, b = arr(2.42, 0.22, BZ + 0.50), arr(2.46, 1.78, BZ + 0.10)
    pole(J, [a, a + (b - a) * 0.5 + arr(0.006, 0, 0), b], [0.013, 0.014, 0.012], 5, "plank1", 0.9, (0, 1))
    c, d = a + (b - a) * 0.10, unit(b - a)
    r = [c + 0.085 * (math.cos(t) * arr(1, 0, 0) + math.sin(t) * unit(np.cross(d, (1, 0, 0)))) for t in np.linspace(0, math.tau, 9)]
    J.tube(r, 0.006, 3, strip="plank2")


def sledge(J):
    """A child's sledge, stood on end: runners of bent ash shod with iron, five slats, a cord."""
    up = unit(arr(0, 1, -0.20))
    o = unit(arr(0, 0.20, 1))
    c0 = arr(-2.16, 0.27, BZ + 0.36)
    sx = arr(1, 0, 0)
    s = np.array([0, 0.25, 0.55, 0.80, 0.92, 1.00, 1.045, 1.06, 1.03])
    y = np.array([0, 0, 0, 0.005, 0.030, 0.080, 0.150, 0.225, 0.285])
    for q in (-1, 1):
        P = c0 + sx * q * 0.20 + np.outer(s, up) + np.outer(0.24 - y, o)
        t = unit(np.gradient(P, axis=0))
        m = np.cross(sx, t)
        w, h = 0.014, 0.022
        ring = [(-1, -1), (-1, 1), (1, 1), (1, -1)]
        for (u0, v0), (u1, v1) in zip(ring, ring[1:] + ring[:1]):
            A, B = P + sx * w * u0 + m * h * v0, P + sx * w * u1 + m * h * v1
            nn = m * v0 if v0 == v1 else np.tile(sx * u0, (len(P), 1))
            V, N = np.vstack([A, B]), np.vstack([nn, nn])
            k = np.arange(len(P) - 1)
            T = np.vstack([np.stack([k, k + 1, len(P) + k + 1], 1), np.stack([k, len(P) + k + 1, len(P) + k], 1)])
            uv = np.vstack([strip_uv("beam0", s * 1.1 + q, np.full(len(P), 0.3)), strip_uv("beam0", s * 1.1 + q, np.full(len(P), 0.6))])
            J.p.add("timber", V, N, uv, facing(V, T, N), 0.92)
        slat(J, c0 + sx * q * 0.20 + up * 0.05 + o * 0.035, c0 + sx * q * 0.20 + up * 1.0 + o * 0.035, 0.045, 0.035, up=-o, strip="beam0", tint=0.9, back=True, warp=0)
        for f in (0.14, 0.47, 0.80):
            slat(J, c0 + sx * q * 0.20 + up * f + o * 0.04, c0 + sx * q * 0.20 + up * f + o * 0.22, 0.040, 0.028, up=up, strip="beam0", tint=0.85, back=True, ends=(0, 0), warp=0, bev=0.006)
    for f in (0.14, 0.47, 0.80):
        slat(J, c0 - sx * 0.20 + up * f + o * 0.075, c0 + sx * 0.20 + up * f + o * 0.075, 0.040, 0.030, up=o, strip="beam0", tint=0.85, back=True, ends=(0, 0), warp=0, bev=0.006)
    for i in range(5):
        x = (i - 2) * 0.092
        slat(J, c0 + sx * x + up * 0.0 + o * 0.008, c0 + sx * x + up * 1.04 + o * 0.008, 0.074, 0.016, up=-o, strip="plank1", tint=0.98, back=True, warp=0)
    e = [c0 + sx * (0.20 * math.cos(t)) + up * (1.05 - 0.55 * math.sin(t) ** 2 * (1 - 0.25 * math.cos(t))) + o * (0.03 + 0.24 * math.sin(t) ** 0.7) for t in np.linspace(0.02, math.pi - 0.02, 9)]
    J.tube(e, 0.006, 4, strip="rope")


# ------------------------------------------------------------------------------------------ small things

def woodpile():
    """Three metres of split logs under a little roof that slopes towards us."""
    from scipy.spatial import Voronoi
    from shapely.geometry import Point, Polygon
    J = Joiner(911)
    p, rng = J.p, J.rng
    x0, x1, y0 = -1.33, 1.33, 0.13
    top = lambda x: 1.22 + 0.05 * math.sin(x * 2.1 + 1) + 0.03 * math.sin(x * 5.3)
    nx, ny, tall = 10, 5, 1.09
    P = np.array([(x0 + (i + 0.5 + 0.5 * (j % 2) - 0.25) * (x1 - x0) / nx, y0 + (j + 0.5) * tall / ny) for j in range(ny) for i in range(nx)])
    P += rng.normal(size=P.shape) * [0.040, 0.030]
    P[:, 0], P[:, 1] = np.clip(P[:, 0], x0 + 0.05, x1 - 0.05), np.clip(P[:, 1], y0 + 0.05, y0 + tall - 0.05)
    mir = lambda P: np.vstack([P, P * [-1, 1] + [2 * x0, 0], P * [-1, 1] + [2 * x1, 0], P * [1, -1] + [0, 2 * y0], P * [1, -1] + [0, 2 * (y0 + tall)]])
    for _ in range(3):
        v = Voronoi(mir(P))
        C = [Polygon(v.vertices[v.regions[v.point_region[i]]]).convex_hull for i in range(len(P))]
        P = 0.55 * P + 0.45 * np.array([c.centroid.coords[0] for c in C])

    def halves(c, m, a):                                      # split through the heart
        d, n = arr(math.cos(a), math.sin(a)) * 2, arr(-math.sin(a), math.cos(a)) * 2
        return [c.intersection(Polygon([m - d, m + d, m + d + s * n, m - d + s * n])) for s in (1, -1)]
    bits = []
    for c in C:
        m = np.array(c.centroid.coords[0])
        w = np.arange(9) / 9 * math.tau + rng.uniform(0, 1)
        r0 = math.sqrt(c.area / math.pi) * rng.uniform(1.03, 1.10)        # round: the corners of the cell stay empty and dark
        c = c.intersection(Polygon(m + r0 * np.stack([np.cos(w), np.sin(w)], 1) * [1, rng.uniform(0.94, 1.06)]))
        m = m + rng.normal(size=2) * 0.010
        r, a = rng.random(), rng.uniform(0, math.pi)
        if r < 0.24:
            bits.append((c, m, c))
        elif r < 0.66:
            bits += [(q, m, c) for q in halves(c, m, a)]
        else:
            h = halves(c, m, a)
            bits += [(q, m, c) for q in halves(h[0], m, a + rng.uniform(1.2, 1.9))] + [(h[1], m, c)]
    for c, pith, whole in bits:
        a = np.array(c.simplify(0.010).exterior.coords)[:-1]
        a = a if Polygon(a).exterior.is_ccw else a[::-1]
        m = a.mean(0)
        a = m + (a - m) * (1 - rng.uniform(0.004, 0.011) / np.linalg.norm(a - m, axis=1).mean())
        up = (top(m[0]) - 1.22) * max((m[1] - y0) / tall, 0)
        a, heart = a + [0, up], pith + [0, up]
        n = len(a)
        edge = m[0] < x0 + 0.10 or m[0] > x1 - 0.10 or m[1] > y0 + tall - 0.17
        zf, tilt = 0.245 + rng.normal() * 0.026, rng.normal(size=2) * 0.12
        zz = zf + (a - m) @ tilt
        N = np.tile(unit(arr(-tilt[0], -tilt[1], 1)), (n, 1))
        face, sc = np.column_stack([a, zz]), 0.33
        uv = patch_uv("end%d" % rng.integers(8), np.clip(0.5 + (a - heart)[:, 0] / sc, 0, 1), np.clip(0.5 - (a - heart)[:, 1] / sc, 0, 1))
        t = rng.choice([1.0, 0.94, 0.86, 0.74], p=[0.35, 0.30, 0.22, 0.13])
        p.add("timber", face, N, uv, facing(face, [(0, j, j + 1) for j in range(1, n - 1)], N), arr(1.0, rng.uniform(0.90, 1.0), rng.uniform(0.74, 0.92)) * t)
        zb = -0.24 if edge else 0.13
        for j in range(n):
            u, w = a[j], a[(j + 1) % n]
            o = unit(arr(w[1] - u[1], -(w[0] - u[0]), 0))
            if o[1] < -0.45:                                  # nobody looks up from down there
                continue
            bark = whole.exterior.distance(Point(*((u + w) / 2 - [0, up]))) < 0.014
            Q = np.array([(*u, zz[j]), (*w, zz[(j + 1) % n]), (*w, zb), (*u, zb)])
            N = np.tile(unit(o + arr(0, 0, 0.25)), (4, 1))
            e0 = rng.uniform(0, 2)
            uv = strip_uv("tar1" if bark else "plank2", arr(e0, e0, e0 + zf - zb, e0 + zf - zb), arr(0.1, 0.8, 0.8, 0.1))
            p.add("timber", Q, N, uv, facing(Q, [(0, 1, 2), (0, 2, 3)], N), t * (0.62 if bark else 0.92))
    flat(J, [(x0 + 0.02, y0, 0.125), (x1 - 0.02, y0, 0.125), (x1 - 0.02, 1.16, 0.125), (x0 + 0.02, 1.16, 0.125)], "dark_", 0.6, look=(0, 0, 1))
    for k in range(4):                                        # wide boards behind
        flat(J, [(1.40, 0.02 + 0.29 * k, -0.27), (-1.40, 0.02 + 0.29 * k, -0.27), (-1.40, 0.30 + 0.29 * k, -0.262), (1.40, 0.30 + 0.29 * k, -0.262)], "plank%d" % (k % 3), 0.8, look=(0, 0, -1))
    flat(J, [(x0, 1.16, -0.25), (x1, 1.16, -0.25), (x1, 1.16, 0.12), (x0, 1.16, 0.12)], "plank2", 0.5, 2, look=(0, 1, 0))
    # sleepers, posts, roof
    for z in (0.13, -0.13):
        slat(J, (-1.42, 0.07, z), (1.42, 0.07, z), 0.13, 0.14, strip="beam0", tint=0.6)
    for s in (-1, 1):
        slat(J, (s * 1.405, -0.05, 0.27), (s * 1.405, 1.56, 0.29), 0.105, 0.105, up=(0, 0, 1), strip="beam0", tint=0.80, back=True, ends=(0, 0), seg=0.9)
        slat(J, (s * 1.405, -0.05, -0.29), (s * 1.405, 1.79, -0.29), 0.105, 0.105, up=(0, 0, 1), strip="beam0", tint=0.80, back=True, ends=(0, 0))
        slat(J, (s * 1.405, 1.505, 0.60), (s * 1.405, 1.885, -0.47), 0.10, 0.09, strip="beam0", tint=0.72, back=True)
        slat(J, (s * 1.44, 0.55, 0.24), (s * 1.44, 0.58, -0.27), 0.12, 0.035, up=(s, 0, 0), strip="plank1", tint=0.85)
    ry = lambda z: 1.905 - (z + 0.47) * 0.355
    for i in range(5):
        z = 0.565 - i * 0.232
        slat(J, (-1.62, ry(z) + 0.036, z), (1.62, ry(z) + 0.036, z), 0.236, 0.028, up=unit(arr(0, 1, 0.355)), strip="plank%d" % (i % 3), tint=0.85, back=True, seg=1.7)
    n = unit(arr(0, 1, 0.355))
    d = unit(arr(0, 0.355, -1))
    e = arr(0, ry(0.68) + 0.05, 0.68)
    roof_snow(p, [slab(e, (1, 0, 0), d, 1.60, 1.215, 0.25, 0.025, 0.02, 71, 0.12)], (-1.95, 1.3, -0.80), (1.95, 2.55, 0.98), 380, 0.05, 0.1, lambda P: (P - e) @ n < 0.0)
    ice = []
    add_ice(ice, icicles(J, (-1.55, e[1] - 0.035, 0.70), (1.50, e[1] - 0.035, 0.70), 9, 0.06, 0.26, 4, 73, 0.018))
    heap(p, -1.40, 1.40, -0.27, 0.27, 0.25, 0.46, 0.10, 75, 6, 2, 4, 0.1, np.array([0, 0.22, 0.56, 1.0]))
    return finish(J, ice, 0.7, 0.36)


SEAT = 0.455                                                  # height of the seat
PLACE = (0.34, 0.5385, -0.004)                                # top of the folded blanket: the old mitts lie well here


def bench():
    """Oda's bench: a plank seat with a back, a folded blanket, an enamel mug that somebody left out."""
    from court_mitts import BLANKET, SIDE as WOOL
    J = Joiner(931)
    p = J.p
    L = 0.80
    for z, w in ((0.115, 0.205), (-0.095, 0.205)):
        slat(J, (-L, SEAT - 0.022, z), (L, SEAT - 0.022, z), w, 0.044, strip="plank1", tint=0.95, back=True, seg=0.8, bev=0.012)
    for s in (-1, 1):
        x = s * 0.62
        slat(J, (x, -0.04, 0.155), (x, SEAT - 0.04, 0.140), 0.085, 0.070, up=(0, 0, 1), strip="beam0", tint=0.82, back=True, ends=(0, 0))
        slat(J, (x, -0.04, -0.215), (x, 0.93, -0.262), 0.085, 0.060, up=(0, 0, 1), strip="beam0", tint=0.82, back=True, ends=(0, 1), seg=0.5)
        slat(J, (x, SEAT - 0.085, -0.21), (x, SEAT - 0.085, 0.175), 0.070, 0.080, strip="beam0", tint=0.75, back=True)
    slat(J, (-0.62, 0.155, -0.03), (0.62, 0.155, -0.03), 0.075, 0.045, up=(0, 0, 1), strip="plank2", tint=0.85, back=True, ends=(0, 0))
    for y, w in ((0.66, 0.11), (0.845, 0.15)):
        slat(J, (-L, y, -0.222 - (y - 0.66) * 0.05), (L, y, -0.222 - (y - 0.66) * 0.05), w, 0.032, up=(0, 0, 1), strip="plank0" if y > 0.7 else "plank1", tint=0.95, back=True, seg=0.8, bev=0.010)
    blanket(p, arr(PLACE[0], SEAT, 0.0), BLANKET, WOOL)
    mug(J, (-0.13, SEAT, 0.075), 0.35)
    dome(p, (-0.515, SEAT - 0.004, -0.015), (0.270, 0.180), 0.066, 16, sink=0.010, seed=14, square=2.7, k=(1.0, 0.985, 0.90, 0.55), f=(-0.05, 0.30, 0.66, 0.95))
    dome(p, (0.0, 0.919, -0.231), (0.775, 0.026), 0.044, 14, sink=0.006, seed=13, square=5.0, k=(1.0, 0.98, 0.55), f=(-0.10, 0.45, 0.92))
    for s in (-1, 1):
        heap(p, s * 0.62 - 0.045, s * 0.62 + 0.045, -0.24, 0.17, 0.10, 0.18, 0.04, 14 + s, 1, 2, 4, 0.0, np.array([0, 0.25, 0.58, 1.0]))
    return finish(J, None, 0.35, 0.40)


def blanket(p, at, box, side):
    """One length of thick woven wool, folded over twice: every layer ends a little differently, every edge is round."""
    import court_fast as fast
    th, w, g = 0.0255, 0.225, 0.0270                          # thickness, half width, from layer to layer
    bend = lambda z, y, s: [(z + s * g / 2 * math.sin(a), y + g / 2 - g / 2 * math.cos(a)) for a in np.linspace(0, math.pi, 6)]
    c = [(-0.172, 0.0), (-0.05, 0.0), (0.06, 0.0)] + bend(0.146, 0.0, 1) + [(0.04, g), (-0.07, g)] + bend(-0.150, g, -1) + [(-0.03, 2 * g), (0.06, 2 * g), (0.136, 2 * g - 0.001), (0.156, 2 * g - 0.005), (0.163, 2 * g - 0.009)]
    c = np.array(c)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    bx, by, bw, bh = box
    P = (bh - 5) / ((bw - 4) / (2 * w))                       # length of cloth that the picture shows; it runs there and back
    more = np.arange(1, int(run[-1] / P) + 1) * P
    r = np.unique(np.round(np.concatenate([run, more[np.abs(more[:, None] - run).min(1) > 1e-3]]), 5))
    c = np.stack([np.interp(r, run, c[:, 0]), np.interp(r, run, c[:, 1])], 1)
    d = unit(np.gradient(c, axis=0))
    nn = np.stack([-d[:, 1], d[:, 0]], 1)
    f = np.ones(len(c))
    f[[0, -1]], f[-2] = 0.35, 0.85
    v = np.abs((r / P + 1) % 2 - 1)
    ring, rn, rv, rr = np.vstack([c, c[::-1]]), np.vstack([nn, -nn[::-1]]), np.r_[v, v[::-1]], np.r_[r, r[::-1]]
    rf = np.r_[f, f[::-1]]
    xs, fat, out = np.array([-1, -0.978, -0.92, -0.35, 0.35, 0.92, 0.978, 1.0]), (0.22, 0.80, 1, 1, 1, 1, 0.80, 0.22), (-2.2, -0.7, -0.1, 0, 0, 0.1, 0.7, 2.2)
    R, N, U = [], [], []
    for x, k, o in zip(xs, fat, out):
        e = x * w + abs(x) ** 6 * (0.0065 * np.sin(rr * 9.0 + (1.0 if x > 0 else 3.4)) + 0.003 * np.sin(rr * 23.0 + x))       # the edges do not lie exactly on each other
        q = ring + rn * (th / 2 * rf * k)[:, None]
        y = q[:, 1] + th / 2 + 0.0022 * np.sin(x * 2.6 + q[:, 0] * 14 + 1.0) * q[:, 1] / 0.06 - 0.0030 * abs(x) ** 8 * q[:, 1] / 0.06
        R.append(np.column_stack([e, y, q[:, 0] + 0.0025 * math.sin(x * 3.0 + 0.4)]))
        N.append(unit(np.column_stack([np.full(len(q), o), rn[:, 1], rn[:, 0]])))
        U.append(np.column_stack([np.full(len(q), (bx + 2 + (bw - 4) * (x * 0.5 + 0.5)) / side), (by + 2.5 + (bh - 5) * rv) / side]))
    m, n = len(ring), len(xs)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij")
    a, b = (i * m + j).ravel(), (i * m + (j + 1) % m).ravel()
    T = np.vstack([np.stack([a, b, b + m], 1), np.stack([a, b + m, a + m], 1)])
    V, N, U = np.concatenate(R) + at, np.concatenate(N), np.concatenate(U)
    h = m // 2
    ends = np.array([t for k in (0, n - 1) for q in range(h - 1) for t in ((k * m + q, k * m + q + 1, k * m + m - 2 - q), (k * m + q, k * m + m - 2 - q, k * m + m - 1 - q))])
    # nobody sees where layer lies on layer, or the side on the seat
    F = facing(V, np.vstack([T, ends]), N)
    K = V[F].mean(1)
    M = unit(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]))
    y = at[1] - 0.0005
    seat = np.array([[at[0] - 1, y, -1], [at[0] + 1, y, -1], [at[0] + 1, y, 1], [at[0] - 1, y, 1]])
    seen = fast.occlusion(K, M, fast.Bvh(np.vstack([V, seat]), np.vstack([F, np.array([[0, 2, 1], [0, 3, 2]]) + len(V)])), 0.10, 64, 0.0006) > 0.03
    F = F[seen]
    u, F = np.unique(F, return_inverse=True)
    p.add("wool", V[u], N[u], U[u], F.reshape(-1, 3))


def mug(J, c, turn):
    """Enamel over steel: off-white, a blue rim, chipped at the foot; the coffee has frozen."""
    p, c = J.p, np.asarray(c, float)
    n = 14
    a = np.arange(n + 1) / n * math.tau
    white, blue, black = lin3("#e4e2da"), lin3("#2456c9"), lin3("#2b2a2e")
    prof = [(0.034, 0.000, black), (0.0375, 0.002, white * 0.8), (0.0390, 0.008, white), (0.0395, 0.066, white), (0.0400, 0.070, blue), (0.0418, 0.0765, blue), (0.0405, 0.0785, blue), (0.0382, 0.0750, blue), (0.0372, 0.070, white * 0.9), (0.0362, 0.052, white * 0.6)]
    P = np.array([(r, y) for r, y, _ in prof])
    d = unit(np.gradient(P, axis=0))
    V, N, C = [], [], []
    for (r, y, k), t in zip(prof, d):
        V.append(c + np.stack([np.cos(a) * r, np.full(n + 1, y), np.sin(a) * r], 1))
        N.append(np.stack([np.cos(a) * t[1], np.full(n + 1, -t[0]), np.sin(a) * t[1]], 1))
        C.append(np.tile(k, (n + 1, 1)))
    i, j = np.meshgrid(np.arange(n), np.arange(len(prof) - 1))
    q = (j * (n + 1) + i).ravel()
    T = np.vstack([np.stack([q, q + 1, q + n + 2], 1), np.stack([q, q + n + 2, q + n + 1], 1)])
    V, N, C = np.concatenate(V), np.concatenate(N), np.concatenate(C)
    p.add("enamel", V, N, None, facing(V, T, N), C)
    D = np.vstack([c + np.stack([np.cos(a[:n]) * 0.0365, np.full(n, 0.054), np.sin(a[:n]) * 0.0365], 1), c + arr(0, 0.055, 0)])
    M = np.tile([0, 1.0, 0], (n + 1, 1))
    p.add("enamel", D, M, None, facing(D, [(n, k, (k + 1) % n) for k in range(n)], M), np.tile(lin3("#3a2a20"), (n + 1, 1)))
    ct, st = math.cos(turn), math.sin(turn)
    out = arr(ct, 0, st)
    H = [c + out * r + arr(0, y, 0) for r, y in ((0.0385, 0.060), (0.052, 0.063), (0.063, 0.056), (0.066, 0.042), (0.060, 0.027), (0.049, 0.018), (0.0385, 0.016))]
    w = np.arange(6) / 5 * math.tau
    side = arr(-st, 0, ct)
    t = unit(np.gradient(np.array(H), axis=0))
    V, N = [], []
    for h, tt in zip(H, t):
        u = np.cross(side, tt)
        o = np.cos(w)[:, None] * side * 1.0 + np.sin(w)[:, None] * u * 0.55
        V.append(h + o * 0.0062)
        N.append(unit(np.cos(w)[:, None] * side * 0.6 + np.sin(w)[:, None] * u))
    i, j = np.meshgrid(np.arange(5), np.arange(len(H) - 1))
    q = (j * 6 + i).ravel()
    T = np.vstack([np.stack([q, q + 1, q + 7], 1), np.stack([q, q + 7, q + 6], 1)])
    V, N = np.concatenate(V), np.concatenate(N)
    p.add("enamel", V, N, None, facing(V, T, N), np.tile(blue, (len(V), 1)))


def lin3(h):
    from court_mitts import hexc, lin
    return lin(hexc(h))


def lantern_post():
    """A stable lantern on the crook of a dead branch, two metres high: somebody lights it on dark mornings."""
    J = Joiner(951)
    p = J.p
    c = [(0.02, -0.06, 0.0), (0.0, 0.35, 0.01), (-0.045, 0.85, 0.0), (-0.030, 1.35, -0.015), (0.03, 1.80, 0.0), (0.05, 2.03, 0.005)]
    pole(J, c, [0.060, 0.056, 0.050, 0.046, 0.042, 0.036], 8, "plank0", 0.88, (0, 1), 0.07)
    pole(J, [(0.008, 1.66, -0.005), (0.10, 1.83, 0.01), (0.235, 1.955, 0.02), (0.360, 1.965, 0.02), (0.435, 1.905, 0.015)], [0.034, 0.030, 0.025, 0.021, 0.013], 7, "plank0", 0.88, (0, 1), 0.05)
    pole(J, [(-0.045, 0.92, 0.0), (-0.115, 1.02, 0.03)], [0.022, 0.014], 6, "plank0", 0.85, (0, 1), 0.0)
    x, y = 0.372, 1.932
    J.tube([(x, y + 0.024, 0.045), (x, y + 0.046, 0.020), (x, y + 0.024, -0.012), (x, y - 0.050, 0.0), (x + 0.012, y - 0.078, 0.010), (x, y - 0.098, 0.018), (x - 0.014, y - 0.080, 0.016)], 0.0055, 4)
    low = lamp(J, (x, y - 0.078, 0.016), 0.40, 0.108)
    dome(p, (0.052, 2.026, 0.005), (0.048, 0.048), 0.060, 9, seed=9, square=2.0)
    dome(p, (0.268, 1.978, 0.020), (0.100, 0.021), 0.030, 10, sink=0.014, seed=10, square=2.2, k=(1.0, 0.92, 0.55), f=(-0.10, 0.50, 0.92))
    heap(p, -0.03, 0.05, -0.04, 0.04, 0.24, 0.58, 0.038, 21, 1, 1, 5, 0.0, np.array([0, 0.10, 0.26, 0.48, 0.74, 1.0]))
    return finish(J, None, 0.6, 0.44)


LAMP = (0.66, 1.52, 0.30)                                     # where its light should come from: a step away from the post, which would burn out otherwise
PIECES = dict(House=(house, dict(smoke=SMOKE, lantern=(BAY_X + 0.10, 4.36, HZ + BAY_Z - 0.10))), Barn=(barn, None), Fence=(fence, None), FenceEnd=(fence_end, None), Woodpile=(woodpile, None),
              Bench=(bench, dict(mitts=PLACE)), Lantern=(lantern_post, dict(lantern=LAMP)))
