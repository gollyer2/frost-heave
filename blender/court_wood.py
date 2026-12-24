"""The timber work of the court: stand, mast, rope, pennant, scoreboard. Y up, the front looks to +Z."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from court_kit import *

# the stand: floors of the three rows, and where people sit
FLOOR = (0.95, 1.345, 1.74)
SEAT = 0.45                                                   # height of the seat above the floor of its row
EDGE = (-0.90, -1.78, -2.66)                                  # front edge of the seat of each row


def stand():
    """Five metres of timber stand, 3.2 m deep. Three trestles carry everything; two of them stand at the ends, so that
    neighbours meet on a double post."""
    J = Joiner(41)
    b = J.board
    X = (-2.415, 0.0, 2.415)
    pw = 0.135
    step = [(-0.06, -0.94), (-0.94, -1.82), (-1.82, -2.70)]
    posts = [(-0.16, FLOOR[0] + 0.36), (-1.06, FLOOR[1] - 0.05), (-1.94, FLOOR[2] - 0.05), (-3.105, FLOOR[2] + 1.10)]
    for i, x in enumerate(X):
        s = 1 if i < 2 else -1                               # braces on the inner side
        b((x, 0.085, -0.02), (x, 0.085, -3.20), 0.15, 0.15, kind="beam", seg=0.8)                          # sill
        for z, top in posts:
            b((x, 0.155, z), (x, top, z), pw, pw, up=(0, 0, 1), kind="beam", seg=0.5, warp=0.003)
        for k, (z0, z1) in enumerate(step):                   # bearers under each floor, notched into the posts
            back = z1 - 0.10 if k < 2 else -3.16
            b((x, FLOOR[k] - 0.05 - 0.065, z0 + (0.02 if k else -0.02)), (x, FLOOR[k] - 0.05 - 0.065, back), 0.125, 0.13, kind="beam", seg=0.6, warp=0.002)
            pz = posts[k + 1][0] if k < 2 else posts[3][0]
            J.peg((x + s * pw / 2, FLOOR[k] - 0.115, pz), (s, 0, 0), 0.018, 0.022)
        # long brace across the trestle, pegged to every post it passes
        xb = x + s * (pw / 2 + 0.026)
        a, e = np.array([xb, 0.24, -0.10]), np.array([xb, 1.50, -3.12])
        b(a, e, 0.052, 0.135, up=(0, 1, 0), kind="plank", seg=0.7)
        for z, _ in posts:
            y = a[1] + (e[1] - a[1]) * (z - a[2]) / (e[2] - a[2])
            J.peg((xb + s * 0.026, y, z), (s, 0, 0), 0.016, 0.02)
    # braces along the back, and one cross under the floor
    for (x0, y0, x1, y1) in ((-2.40, 0.30, -0.02, 1.46), (2.40, 0.30, 0.02, 1.46)):
        b((x0, y0, -3.196), (x1, y1, -3.196), 0.05, 0.13, up=(0, 1, 0), seg=0.8)
        J.peg((x0 * 0.99, y0 + 0.02, -3.222), (0, 0, -1), 0.016, 0.02)
        J.peg((x1, y1 - 0.02, -3.222), (0, 0, -1), 0.016, 0.02)
    # floors: thick planks along the rows
    full = 2.497
    for k, (z0, z1) in enumerate(step):
        first = z0 - 0.0 if k == 0 else z0 - 0.33             # behind the seat the floor starts again
        n = 4 if k == 0 else 3
        d = (first - z1 - 0.012 * (n - 1)) / n
        for i in range(n):
            z = first - d / 2 - i * (d + 0.012)
            b((-full, FLOOR[k] - 0.025, z), (full, FLOOR[k] - 0.025, z), d, 0.05, seg=0.46, warp=0.0025, tint=0.96, ends=(1, 1))
    # seats: one broad worn plank and a narrow one behind it, on the edge of the next step
    for k in range(3):
        y, z = FLOOR[k] + SEAT, EDGE[k]
        base = FLOOR[k + 1] if k < 2 else FLOOR[2] + 0.395
        b((-full, y - 0.0275, z - 0.11), (full, y - 0.0275, z - 0.11), 0.22, 0.055, seg=0.42, warp=0.003, bev=0.014, tint=1.08, strip="plank%d" % (1, 5, 3)[k])
        b((-full, y - 0.030, z - 0.285), (full, y - 0.030, z - 0.285), 0.115, 0.055, seg=0.42, warp=0.003, bev=0.012, tint=1.02)
        for x in (-2.38, -1.22, 0.0, 1.22, 2.38):             # cleats between the seat and the step below it
            if k == 2:
                b((x, FLOOR[2], z - 0.17), (x, y - 0.055, z - 0.17), 0.09, 0.26, up=(0, 0, 1), kind="beam", seg=0.6, ends=(0, 0), tint=0.9)
        # riser: two broad boards behind the legs
        zr = z - 0.055
        for y0, y1 in ((FLOOR[k] + 0.012, FLOOR[k] + 0.196), (FLOOR[k] + 0.206, FLOOR[k] + 0.390)):
            b((-full, (y0 + y1) / 2, zr), (full, (y0 + y1) / 2, zr), y1 - y0, 0.028, up=(0, 0, 1), seg=0.5, warp=0.002, tint=0.88)
    # front: a skirt of boards and a low rail
    ys = [0.10, 0.31, 0.52, 0.73]
    for i, y in enumerate(ys):
        b((-full, y + 0.095, -0.075), (full, y + 0.095, -0.075), 0.195, 0.028, up=(0, 0, 1), seg=0.6, warp=0.003, tint=0.90)
    b((-full, FLOOR[0] + 0.33, -0.065), (full, FLOOR[0] + 0.33, -0.065), 0.10, 0.12, kind="beam", seg=0.5, warp=0.004)
    # back: boards to lean on, and the top rail
    for i, y in enumerate((FLOOR[2] + 0.56, FLOOR[2] + 0.80)):
        b((-full, y, -3.022), (full, y, -3.022), 0.205, 0.030, up=(0, 0, 1), seg=0.5, warp=0.004, tint=0.98)
    top = FLOOR[2] + 1.10
    b((-full, top + 0.045, -3.09), (full, top + 0.045, -3.09), 0.19, 0.09, kind="beam", seg=0.42, warp=0.004)
    for x in X:
        for y in (FLOOR[2] + 0.56, FLOOR[2] + 0.80):
            for dy in (-0.05, 0.05):
                J.peg((x, y + dy, -3.007), (0, 0, 1), 0.012, 0.012)
        J.peg((x, FLOOR[0] + 0.33, -0.015), (0, 0, 1), 0.016, 0.018)
    # snow
    S = Snow(17)
    e = 2.75
    S.on((-e, top + 0.088, -3.09), (e, top + 0.088, -3.09), 0.185, 0.125, 0.018, end=0.0001)
    S.on((-e, FLOOR[0] + 0.388, -0.065), (e, FLOOR[0] + 0.388, -0.065), 0.095, 0.062, 0.012, end=0.0001)
    for k in range(3):                                        # drifted behind the feet, trodden flat in front
        trodden(J.p, FLOOR[k], (-0.150, -1.300, -2.180)[k], EDGE[k] - 0.041, 11 + k)
        ys = FLOOR[k] + SEAT - 0.004                          # a ridge at the back of the seat, where nobody sits
        S.on((-e, ys, EDGE[k] - 0.315), (e, ys, EDGE[k] - 0.315), 0.075, 0.050, 0.004, end=0.0001, uneven=1.2)
    for x in X:
        S.on((x, 0.158, -0.24), (x, 0.158, -0.98), 0.13, 0.07, 0.01)
        S.on((x, 0.158, -1.16), (x, 0.158, -1.86), 0.13, 0.05, 0.01)
    S.on((-e, -0.085, 0.02), (e, -0.085, 0.02), 0.46, 0.225, 0.02, end=0.0001)

    def under(P):
        y, z = P[:, 1], P[:, 2]
        h = np.zeros(len(P), bool)
        for k in range(3):
            zf, zb = step[k]
            h |= (y < FLOOR[k] - 0.004) & (y > FLOOR[k] - 0.05) & (z < zf) & (z > zb)
            h |= (y < FLOOR[k] + SEAT - 0.010) & (y > FLOOR[k] + 0.10) & (z < EDGE[k] - 0.05) & (z > EDGE[k] - 0.40)
        h |= (y < top + 0.080) & (np.abs(z + 3.09) < 0.085) & (y > top)
        h |= (y < FLOOR[0] + 0.380) & (np.abs(z + 0.065) < 0.042) & (y > FLOOR[0] + 0.3)
        h |= (y < 0.152) & (np.abs(np.abs(P[:, 0]) - (np.abs(P[:, 0]) > 1) * 2.415) < 0.062) & (z < -0.15)
        h |= y < -0.012
        return h
    V, N, T = S.mesh(1700, under, cell=0.021, fuse=0.045, clip=2.512)
    J.p.add("snow", V, N, snow_uv(V, N), T)
    # neighbours to the left and right count for the shade
    return shade(J.p, 0.8, deep=0.36)


def trodden(p, y, zf, zb, seed, L=5.0, n=46):
    """Snow on a floor: flattened by boots, a soft ragged edge in front, a small drift against the board behind. Repeats every L."""
    from court_fast import vnp
    q = lambda x, z, f, k: np.array([[vnp(a * f, b * f, 0.5, seed * 7 + k, int(round(L * f)), 1 << 20) for a, b in zip(u, w)] for u, w in zip(x, z)])
    x = np.linspace(-L / 2 - L / n, L / 2 + L / n, n + 3)
    t = np.array([0.0, 0.0, 0.02, 0.09, 0.36, 0.66, 0.84, 0.94, 1.0])
    X = np.repeat(x[:, None], len(t), 1)
    e = zf - 0.045 + 0.050 * q(X, X * 0, 1.2, 1) + 0.022 * q(X, X * 0, 3.6, 2)
    Z = e + (zb - e) * t
    up = 0.021 + 0.008 * q(X, Z, 2.0, 3) + 0.006 * q(X, Z, 4.4, 4)
    drift = 0.075 * (1 + 0.55 * q(X, X * 0, 1.0, 5) + 0.30 * q(X, X * 0, 3.0, 6))
    Y = y + up * np.array([0, 0.45, 0.80, 1, 1, 1, 1, 1, 1]) + drift * np.array([0, 0, 0, 0, 0, 0.10, 0.42, 0.80, 1.0])
    Y[:, 0] = y - 0.004
    Z[:, 1] = e[:, 1] - 0.004
    P = np.stack([X, Y, Z], -1)
    N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    N = unit(N * np.sign(N[..., 1:2].mean()))
    N[:, 0] = unit(N[:, 0] * [1, 0.3, 1] + [0, 0, 0.5])
    P, N = P[1:-1], N[1:-1]
    a, b = np.meshgrid(np.arange(n), np.arange(len(t) - 1), indexing="ij")
    i = (a * len(t) + b).ravel()
    T = np.vstack([np.stack([i, i + len(t), i + len(t) + 1], 1), np.stack([i, i + len(t) + 1, i + 1], 1)])
    V, N = P.reshape(-1, 3), N.reshape(-1, 3)
    p.add("snow", V, N, snow_uv(V, N), facing(V, T, N))


def rows():
    return [dict(z=EDGE[k], floor=FLOOR[k], seat=round(FLOOR[k] + SEAT, 3)) for k in range(3)]


# ---------------------------------------------------------------------------------------------------- mast, rope, pennant

ARM_Y, HANG_Z, ROPE_Y = 4.72, 1.14, 5.50
PENNANT_AT = (0.0, 4.555, 0.58)                              # the rod under the arm; the cloth hangs in the plane of the arm


def lantern(J, at, h=0.40, w=0.115, sides=4, turn=math.pi / 4, snow=None, light=1.0):
    """A stable lantern: iron roof and floor, four bars, panes that glow. at = the ring it hangs from."""
    x, y, z = at
    p = J.p
    a = turn + np.arange(sides) / sides * math.tau
    ring = lambda r, yy: np.stack([x + np.cos(a) * r * 1.414, np.full(sides, y + yy), z + np.sin(a) * r * 1.414], 1)
    prof = [(0.018, 0.0), (0.030, -0.035), (0.050, -0.040), (w * 1.18, -0.135), (w * 1.22, -0.150), (w * 1.0, -0.156)]
    low = [(w * 0.86, -0.156 - h * 0.62), (w * 1.02, -0.160 - h * 0.62), (w * 1.02, -0.185 - h * 0.62), (w * 0.5, -0.20 - h * 0.62), (0.0, -0.20 - h * 0.62)]
    for pr in (prof, low):
        for (r0, y0), (r1, y1) in zip(pr[:-1], pr[1:]):
            A, B = ring(r0, y0), ring(max(r1, 1e-4), y1)
            for i in range(sides):
                j = (i + 1) % sides
                q = np.array([A[i], A[j], B[j], B[i]])
                n = unit(np.cross(q[1] - q[0], q[3] - q[0]) + np.cross(q[2] - q[1], q[3] - q[1]))
                out = q.mean(0) - np.array([x, q.mean(0)[1], z])
                if n @ out + n[1] * (0.5 if pr is prof else -0.5) < 0:
                    n = -n
                N = np.tile(n, (4, 1))
                uv = patch_uv("iron", np.array([0.1, 0.4, 0.4, 0.1]) + 0.12 * i, np.array([0.2, 0.2, 0.5, 0.5]))
                p.add("timber", q, N, uv, facing(q, [(0, 1, 2), (0, 2, 3)], N), 0.92)
    y0, y1 = -0.156, -0.158 - h * 0.62
    r0, r1 = w * 0.90, w * 0.80
    A, B = ring(r0, y0), ring(r1, y1)
    for i in range(sides):
        j = (i + 1) % sides
        q = np.array([A[i], A[j], B[j], B[i]])
        q = q + (np.array([x, 0, z]) - q * [1, 0, 1]) * 0.05
        n = unit(q.mean(0) * [1, 0, 1] - np.array([x, 0, z]))
        N = np.tile(n, (4, 1))
        p.add("glow", q, N, np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float), facing(q, [(0, 1, 2), (0, 2, 3)], N), light)
        J.board(A[i], B[i], 0.016, 0.016, up=(np.cos(a[i]), 0, np.sin(a[i])), seg=9, bev=0.003, warp=0, ends=(0, 0), tint=0.42)
        m0, m1 = (A[i] + A[j]) / 2, (B[i] + B[j]) / 2
        J.board(m0, m1, 0.009, 0.010, up=n, seg=9, bev=0.002, warp=0, ends=(0, 0), tint=0.40)
        f = 0.52
        J.board(A[i] + (B[i] - A[i]) * f, A[j] + (B[j] - A[j]) * f, 0.009, 0.010, up=n, seg=9, bev=0.002, warp=0, ends=(0, 0), tint=0.40)
    if snow is not None:
        snow.on((x - w * 1.02, y - 0.118, z), (x + w * 1.02, y - 0.118, z), w * 1.95, 0.092, 0.004, end=w * 0.95, uneven=0.5)
    return y + low[-1][1]


def chain(J, a, b, n=4, r=0.0055):
    a, b = np.asarray(a, float), np.asarray(b, float)
    for i in range(n):
        c = a + (b - a) * (i + 0.5) / n
        L = np.linalg.norm(b - a) / n * 0.72
        q = np.arange(8) / 8 * math.tau
        s = np.array([1.0, 0, 0]) if i % 2 else np.array([0, 0, 1.0])
        J.tube(c + np.outer(np.cos(q) * L * 0.42, s) + np.outer(np.sin(q) * L * 0.86, [0, 1, 0]), r, 4, closed=True, tint=0.9)


def mast():
    J = Joiner(63)
    ys = np.array([-0.10, 0.35, 1.05, 2.0, 3.0, 4.0, 4.72, 5.30, 5.92])
    r = 0.112 - 0.044 * np.maximum(ys / 6.0, 0) ** 0.9
    J.log(np.stack([0.022 * np.sin(ys * 0.9), ys, 0.018 * np.sin(ys * 0.7 + 1)], 1), r, 11, bump=0.022)
    # foot: two sills halved into each other, four knees
    J.board((-0.80, 0.075, 0), (0.80, 0.075, 0), 0.16, 0.15, kind="beam", seg=0.5)
    J.board((0, 0.078, -0.80), (0, 0.078, 0.80), 0.16, 0.15, kind="beam", seg=0.5)
    for d in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)):
        d = np.array(d, float)
        J.board(d * 0.70 + [0, 0.10, 0], d * 0.045 + [0, 1.12, 0], 0.085, 0.095, up=(0, 1, 0), kind="beam", seg=0.5, warp=0.002)
        J.peg(d * 0.118 + [0, 0.93, 0], d + [0, 0.65, 0], 0.016, 0.024)
        J.peg(d * 0.615 + [0, 0.265, 0], d + [0, 0.65, 0], 0.016, 0.024)
    # arm, wedged behind the pole, held up by an iron stay
    J.board((0, ARM_Y, -0.34), (0, ARM_Y, HANG_Z + 0.16), 0.095, 0.120, kind="beam", seg=0.35, taper=0.72, warp=0.003)
    J.board((-0.10, ARM_Y + 0.0, -0.165), (0.10, ARM_Y + 0.02, -0.165), 0.045, 0.050, seg=9, bev=0.008, tint=0.9)
    J.tube([(0, 5.56, 0.060), (0, 5.17, 0.62), (0, ARM_Y + 0.055, HANG_Z + 0.06)], 0.0085, 5)
    J.strap([(0.0545, ARM_Y - 0.05, HANG_Z + 0.06), (0.0545, ARM_Y + 0.045, HANG_Z + 0.06), (0.03, ARM_Y + 0.058, HANG_Z + 0.06), (-0.03, ARM_Y + 0.058, HANG_Z + 0.06), (-0.0545, ARM_Y + 0.045, HANG_Z + 0.06), (-0.0545, ARM_Y - 0.05, HANG_Z + 0.06)], 0.034, 0.006, side=(0, 0, 1))
    for yy, rr in ((5.56, 0.078), (5.50, 0.0785)):
        a = np.arange(12) / 12 * math.tau
        c = np.array([0.022 * math.sin(yy * 0.9), yy, 0.018 * math.sin(yy * 0.7 + 1)])
        J.strap(np.vstack([c + np.stack([np.cos(a) * rr, a * 0, np.sin(a) * rr], 1), c + [rr, 0, 0]])[::-1], 0.034, 0.006, side=(0, 1, 0))
    for s in (1, -1):                                         # the rings the ropes are tied to
        a = np.arange(9) / 9 * math.tau
        J.tube(np.stack([s * 0.118 - 0.021 + np.cos(a) * 0.036, ROPE_Y + np.sin(a) * 0.036, a * 0], 1), 0.007, 5, closed=True)
    # the rod for the pennant, on two loops of rope
    J.log([(0, PENNANT_AT[1], PENNANT_AT[2] - 0.32), (0, PENNANT_AT[1] + 0.004, PENNANT_AT[2]), (0, PENNANT_AT[1], PENNANT_AT[2] + 0.32)], [0.012, 0.012, 0.012], 6)
    for z in (PENNANT_AT[2] - 0.285, PENNANT_AT[2] + 0.285):
        J.tube([(0, PENNANT_AT[1] - 0.014, z), (0.050, ARM_Y - 0.055, z), (0.047, ARM_Y + 0.05, z), (0, ARM_Y + 0.060, z), (-0.047, ARM_Y + 0.05, z), (-0.050, ARM_Y - 0.055, z)], 0.0075, 5, strip="rope", closed=True)
    # lantern
    S = Snow(9)
    chain(J, (0, ARM_Y - 0.045, HANG_Z), (0, ARM_Y - 0.24, HANG_Z), 4)
    J.tube([(0, ARM_Y + 0.0, HANG_Z), (0, ARM_Y - 0.07, HANG_Z)], 0.008, 5)
    lantern(J, (0, ARM_Y - 0.235, HANG_Z), 0.46, 0.135, snow=S)
    # cap
    J.log([(0.02, 5.90, -0.018), (0.02, 5.955, -0.018)], [0.125, 0.105], 10, caps=(1, 1), tint=0.95)
    S.on((-0.075, 5.948, -0.018), (0.115, 5.948, -0.018), 0.20, 0.155, 0.012, end=0.10, uneven=0.5)
    S.on((0, ARM_Y + 0.058, 0.09), (0, ARM_Y + 0.046, HANG_Z + 0.02), 0.070, 0.058, 0.008, end=0.08)
    for d in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        S.on((d[0] * 0.10, 0.02, d[1] * 0.10), (d[0] * 0.86, -0.03, d[1] * 0.86), 0.30, 0.20, 0.03, end=0.20)
    S.on((-0.26, 0.02, 0.0), (0.26, 0.02, 0.0), 0.52, 0.27, 0.03, end=0.24)

    def under(P):
        return P[:, 1] < -0.006
    V, N, T = S.mesh(900, under, cell=0.020, fuse=0.06)
    J.p.add("snow", V, N, snow_uv(V, N), T)
    return shade(J.p, 0.6, deep=0.45, skip=("glow",))


def rope_y(x, sag=0.82):
    return ROPE_Y - sag * (1 - (x / 5.0) ** 2)


def rope():
    """Ten metres of hemp between two masts with nine small lanterns on it."""
    J = Joiner(8)
    x = np.linspace(-4.885, 4.885, 27)
    J.tube(np.stack([x, rope_y(x), 0.012 * np.sin(x * 2.1)], 1), 0.0135, 5, strip="rope")
    for s in (1, -1):                                         # the knot at the ring
        a = np.arange(8) / 8 * math.tau
        J.tube(np.stack([s * (4.905 + np.cos(a) * 0.028), rope_y(4.885) + np.sin(a) * 0.028, 0.006 * np.sin(a * 2)], 1), 0.0125, 5, strip="rope", closed=True)
    for i, xx in enumerate(np.linspace(-4.0, 4.0, 9)):
        y = rope_y(xx)
        z = 0.012 * math.sin(xx * 2.1)
        J.tube([(xx, y + 0.012, z), (xx, y - 0.085, z)], 0.006, 4, strip="rope")
        little(J, (xx, y - 0.08, z), 0.092 if i % 2 else 0.080, J.rng.uniform(0, 1))
    return shade(J.p, 0.3, floor=False, deep=0.6, skip=("glow",))


def little(J, at, r, turn):
    """A barrel lantern of thin horn between two turned caps."""
    x, y, z = at
    n = 8
    a = turn + np.arange(n + 1) / n * math.tau
    def ring(prof, mat, uv, tint):
        V, N, U, T = [], [], [], []
        P = np.array(prof, float)
        d = np.gradient(P, axis=0)
        for k in range(len(P)):
            nr = unit(np.array([-d[k][1], d[k][0]]))
            V.append(np.stack([x + np.cos(a) * P[k][0], np.full(n + 1, y + P[k][1]), z + np.sin(a) * P[k][0]], 1))
            N.append(np.stack([np.cos(a) * nr[0], np.full(n + 1, nr[1]), np.sin(a) * nr[0]], 1))
            U.append(uv(np.arange(n + 1) / n, np.full(n + 1, k / (len(P) - 1))))
        w = n + 1
        for k in range(len(P) - 1):
            for j in range(n):
                T += [(k * w + j, k * w + j + 1, (k + 1) * w + j + 1), (k * w + j, (k + 1) * w + j + 1, (k + 1) * w + j)]
        V, N, U = np.concatenate(V), np.concatenate(N), np.concatenate(U)
        if (N[:, 0] * (V[:, 0] - x) + N[:, 2] * (V[:, 2] - z)).sum() < 0:
            N = -N
        J.p.add(mat, V, N, U, facing(V, T, N), tint)
    wood_uv = lambda u, v: strip_uv("plank0", u * 0.5, 0.2 + 0.5 * v)
    ring([(0.001, 0.0), (r * 0.42, -0.004), (r * 0.60, -0.022), (r * 0.60, -0.040), (r * 0.5, -0.046)], "timber", wood_uv, 0.75)
    h = r * 2.35
    ring([(r * 0.52, -0.044), (r * 0.93, -0.044 - h * 0.22), (r * 1.0, -0.044 - h * 0.5), (r * 0.93, -0.044 - h * 0.78), (r * 0.52, -0.044 - h)], "glow", lambda u, v: np.stack([u, v], 1), 1.0)
    b = -0.044 - h
    ring([(r * 0.5, b + 0.002), (r * 0.60, b - 0.004), (r * 0.60, b - 0.020), (r * 0.34, b - 0.032), (0.001, b - 0.034)], "timber", wood_uv, 0.75)


def pennant():
    """A long swallow-tailed cloth on a rod. It hangs from its origin; u, v run 0..1 from the rod to the tips."""
    p = Pile()
    nu, nv = 9, 15
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
    L, W = 1.42, 0.52
    w = W * (1 - 0.10 * v)
    fork = 0.30 * (1 - np.abs(u * 2 - 1)) ** 0.9
    y = -v * (L - fork * v ** 1.5 * L)
    x = (u - 0.5) * w
    z = 0.030 * v * np.sin(u * 7.5 + v * 2.2 + 0.6) + 0.050 * v * v * np.sin(v * 5.0 + 0.9) + 0.012 * np.sin(u * 13 - v * 6) * v
    P = np.stack([x, y, z], -1)
    du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = unit(np.cross(dv, du))
    if N[..., 2].mean() < 0:
        N = -N
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing="ij")
    a = (i * nv + j).ravel()
    T = np.vstack([np.stack([a, a + nv, a + nv + 1], 1), np.stack([a, a + nv + 1, a + 1], 1)])
    V, N = P.reshape(-1, 3), N.reshape(-1, 3)
    p.add("dye", V, N, np.stack([u, v * 0.955 + 0.045], -1).reshape(-1, 2), facing(V, T, N))
    # the sleeve round the rod
    n = 9
    th = np.linspace(0, math.tau, n)
    r = 0.0165
    V, N, U = [], [], []
    for k, xx in enumerate((-W / 2, -W / 6, W / 6, W / 2)):
        V.append(np.stack([np.full(n, xx), np.cos(th) * r, np.sin(th) * r], 1))
        N.append(np.stack([th * 0, np.cos(th), np.sin(th)], 1))
        U.append(np.stack([np.full(n, xx / W + 0.5), 0.045 * np.linspace(0, 1, n)], 1))
    T = []
    for k in range(3):
        for q in range(n - 1):
            T += [(k * n + q, k * n + q + 1, (k + 1) * n + q + 1), (k * n + q, (k + 1) * n + q + 1, (k + 1) * n + q)]
    V, N, U = np.concatenate(V), np.concatenate(N), np.concatenate(U)
    p.add("dye", V, N, U, facing(V, T, N))
    return p


def pennant_picture(w=256, h=704):
    """Light undyed wool: twill, a hem, two woven bands and a row of lozenges. The game lays the dye over it."""
    from court_timber import lat
    rng = np.random.default_rng(4)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = x / w, y / h
    tw = np.sin((x + y) * math.pi / 2.5) * 0.5 + np.sin((x - y * 0.5) * 0.9) * 0.18
    n = lat(rng, u, v, 3, 7)
    tone = 0.93 + 0.018 * tw + 0.035 * n
    e = np.minimum(x, w - 1 - x)
    hem = np.exp(-((e - 13) / 1.6) ** 2)
    band = lambda c, s: np.clip(1 - np.abs(v - c) / s * 1.0, 0, 1) > 0
    B = np.zeros_like(x)
    for c, s in ((0.150, 0.006), (0.168, 0.003), (0.262, 0.003), (0.280, 0.006)):
        B = np.maximum(B, (np.abs(v - c) < s) * 1.0)
    k = np.abs(((u * 4) % 1) - 0.5) * 2 + np.abs((v - 0.215) / 0.030)
    B = np.maximum(B, ((k < 0.86) & (k > 0.40)) * 1.0)
    for c in (0.62, 0.64):
        B = np.maximum(B, (np.abs(v - c) < 0.0035) * 0.8)
    tone = tone - 0.30 * B - 0.10 * hem - 0.10 * np.exp(-e / 5.0)
    st = (np.abs(e - 13) < 1.2) & ((y % 11) < 6)
    tone = np.where(st, 0.98, tone)
    c = np.stack([tone * 1.0, tone * 0.985, tone * 0.955], -1)
    H = 0.6 * tw + 1.4 * B - 1.2 * hem + 2.0 * n
    gx, gy = np.gradient(H, axis=1), np.gradient(H, axis=0)
    N = np.stack([-gx * 0.5, gy * 0.5, np.ones_like(H)], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    return np.clip(c, 0, 1), N * 0.5 + 0.5


# ---------------------------------------------------------------------------------------------------- scoreboard

PLATES = dict(Plate_L10=(-1.600, 4.36), Plate_L1=(-0.860, 4.36), Plate_Value=(0.0, 4.70), Plate_R10=(0.860, 4.36), Plate_R1=(1.600, 4.36))      # middle of the upper edge
PLATE_Z = 0.075


def scoreboard():
    """Four metres wide, high enough to be read over the snowbank. Legs with struts, a gallery for whoever hangs the plates, a roof."""
    J = Joiner(90)
    b = J.board
    low, eave, peak = 3.22, 4.62, 5.52
    legs = (-1.23, 1.23)
    for x in legs:
        b((x, -0.05, -0.12), (x, 4.98, -0.12), 0.19, 0.19, up=(0, 0, 1), kind="beam", seg=0.62, warp=0.004)
        b((x, 0.02, -1.92), (x, 2.75, -0.20), 0.14, 0.14, up=(0, 1, 0), kind="beam", seg=0.7)                 # strut behind
        b((x, 0.09, -2.10), (x, 0.09, 0.42), 0.17, 0.16, kind="beam", seg=0.7)                                    # sill
        s = 1 if x > 0 else -1
        J.peg((x + s * 0.095, 2.58, -0.12), (s, 0, 0), 0.02, 0.025)
        J.peg((x + s * 0.095, 0.30, -0.12), (s, 0, 0), 0.02, 0.025)
        b((x, 2.30, -0.05), (x, 2.90, 0.56), 0.085, 0.095, up=(0, 1, 0), kind="beam", seg=0.6)                 # knee under the gallery
        b((x, 2.93, -0.22), (x, 2.93, 0.70), 0.11, 0.10, kind="beam", seg=0.5)
    b((-1.36, 1.05, -0.245), (1.36, 2.62, -0.245), 0.055, 0.145, up=(0, 1, 0), seg=0.6)                         # cross behind the legs
    b((-1.36, 2.62, -0.300), (1.36, 1.05, -0.300), 0.055, 0.145, up=(0, 1, 0), seg=0.6)
    for x, y in ((-1.23, 1.125), (1.23, 2.545)):
        J.peg((x, y, -0.27), (0, 0, -1), 0.017, 0.02)
    for x, y in ((-1.23, 2.545), (1.23, 1.125)):
        J.peg((x, y, -0.325), (0, 0, -1), 0.017, 0.02)
    # gallery
    for z in (0.16, 0.345, 0.53):
        b((-2.02, 3.005, z), (2.02, 3.005, z), 0.172, 0.045, seg=0.55, warp=0.004)
    # the panel: boards between a sill beam and the eaves, two carved posts either side of the middle plate
    b((-2.10, low, -0.03), (2.10, low, -0.03), 0.15, 0.13, kind="beam", seg=0.55, warp=0.003)
    for i in range(6):
        y = low + 0.165 + i * 0.212
        half = 2.02
        b((-half, y, -0.020), (half, y, -0.020), 0.204, 0.030, up=(0, 0, 1), seg=0.5, warp=0.003, tint=0.80)
    for i in range(2):
        y = low + 0.165 + (6 + i) * 0.212
        half = (peak - y - 0.05) / (peak - eave) * 2.30 - 0.05
        b((-half, y, -0.020), (half, y, -0.020), 0.204, 0.030, up=(0, 0, 1), seg=0.5, warp=0.003, tint=0.80)
    for x in (-2.02, 2.02):
        b((x, low + 0.03, 0.02), (x, eave + 0.08, 0.02), 0.115, 0.115, up=(0, 0, 1), kind="beam", seg=0.45, warp=0.003)
    for x in (-0.430, 0.430):
        b((x, low + 0.03, 0.035), (x, peak - 0.195, 0.035), 0.100, 0.090, up=(0, 0, 1), kind="beam", seg=0.4, warp=0.002)
        for y in (low + 0.16, low + 0.24, peak - 0.52, peak - 0.60):                                             # turned rings cut into the post
            b((x - 0.056, y, 0.042), (x + 0.056, y, 0.042), 0.100, 0.030, up=(0, 1, 0), kind="beam", seg=9, bev=0.010, tint=0.95)
    b((-0.38, 3.60, 0.020), (0.38, 3.60, 0.020), 0.045, 0.115, up=(0, 1, 0), kind="beam", seg=0.4)               # ledge under the middle plate
    # roof: rafters, boards, barge boards, shingles
    dz0, dz1 = -0.46, 0.42
    for s in (1, -1):
        E, P = np.array([s * 2.46, eave - 0.055, 0.0]), np.array([0.0, peak, 0.0])
        d = unit(P - E)
        n = unit(np.array([-d[1], d[0], 0]) * (1 if s < 0 else -1))
        n = n if n[1] > 0 else -n
        for z in (dz0 + 0.10, -0.12, dz1 - 0.12):
            b(E + n * -0.055 + [0, 0, z] + d * 0.05, P + n * -0.055 + [0, 0, z] - d * 0.03, 0.075, 0.095, up=n, kind="beam", seg=0.7, warp=0.002)
        L = np.linalg.norm(P - E)
        m = 9
        for i in range(m):                                    # laps: each row of shingles lies on the one below
            t0 = -0.03 + i * L / m
            t1 = t0 + L / m + 0.085
            A, B = E + d * t0 + n * 0.034, E + d * t1 + n * 0.012
            k = 6
            for q in range(k):
                z0 = dz0 + (dz1 - dz0) * q / k
                z1 = dz0 + (dz1 - dz0) * (q + 1) / k
                j = J.rng.uniform(-0.018, 0.018)
                shingle(J, A + d * j, B, z0 + 0.004, z1 - 0.004, n, 0.016)
        for z in (dz1 + 0.012, dz0 - 0.012):                  # barge boards
            b(E + n * 0.005 - d * 0.10 + [0, 0, z], P + n * 0.005 + d * 0.030 + [0, 0, z], 0.028, 0.165, up=n, seg=0.42, warp=0.003, bev=0.009, tint=0.98)
    b((0, peak + 0.075, dz0 - 0.04), (0, peak + 0.075, dz1 + 0.05), 0.10, 0.075, kind="beam", seg=0.3)          # ridge
    b((0, peak - 0.40, dz1 - 0.02), (0, peak + 0.20, dz1 - 0.02), 0.07, 0.07, up=(0, 0, 1), kind="beam", seg=0.4, taper=0.9)     # king post
    b((-0.66, peak - 0.315, dz1 - 0.035), (0.66, peak - 0.315, dz1 - 0.035), 0.05, 0.10, up=(0, 1, 0), kind="beam", seg=0.5)
    for x in (-1.23, 1.23):                                   # two lanterns that light the plates
        yy = eave - 0.055 + (2.46 - abs(x)) / 2.46 * (peak - eave + 0.055) - 0.13
        J.tube([(x, yy, dz1 - 0.12), (x, yy - 0.16, dz1 - 0.12)], 0.006, 4)
        lantern(J, (x, yy - 0.15, dz1 - 0.12), 0.20, 0.062)
    # ladder up to the gallery
    for x in (1.60, 1.98):
        b((x, -0.03, 1.42), (x, 3.34, 0.665), 0.045, 0.075, up=(0, 0, 1), seg=0.8)
    for i in range(10):
        t = 0.09 + i * 0.092
        c = np.array([0, -0.03 + 3.37 * t, 1.42 - 0.755 * t])
        J.log([c + [1.585, 0, 0], c + [1.995, 0, 0]], [0.016, 0.016], 6, caps=(1, 1))
    # hooks for the plates
    for x, y in PLATES.values():
        for dx in (-0.22, 0.22):
            J.tube([(x + dx, y - 0.020, -0.005), (x + dx, y - 0.032, 0.095), (x + dx, y - 0.012, 0.112), (x + dx, y + 0.012, 0.106)], 0.0075, 5)
    # snow
    S = Snow(31)
    for s in (1, -1):
        E, P = np.array([s * 2.46, eave - 0.055, 0.0]), np.array([0.0, peak, 0.0])
        d = unit(P - E)
        n = np.array([abs(d[1]) * s, abs(d[0]), 0])
        zc = (dz0 + dz1) / 2
        S.on(E + n * 0.045 - d * 0.02 + [0, 0, zc], P + n * 0.045 + d * 0.03 + [0, 0, zc], dz1 - dz0 + 0.02, 0.235, 0.034, end=0.18, up=n, uneven=0.50)
    S.on((0, peak + 0.095, dz0 - 0.01), (0, peak + 0.095, dz1 + 0.02), 0.40, 0.185, 0.02, end=0.14, uneven=0.4)
    S.on((-1.99, 3.024, 0.50), (1.34, 3.024, 0.50), 0.19, 0.085, 0.012, end=0.14, uneven=0.7)
    S.on((-1.98, 3.024, 0.205), (1.18, 3.024, 0.205), 0.17, 0.060, 0.004, end=0.12, uneven=0.7)
    S.on((-0.36, 3.655, 0.012), (0.36, 3.655, 0.012), 0.030, 0.026, 0.0)
    for x in legs:
        S.on((x, 0.16, 0.02), (x, 0.13, 0.40), 0.17, 0.10, 0.01)
        S.on((x, 0.16, -0.30), (x, 0.13, -1.60), 0.17, 0.09, 0.01)
        S.on((x - 0.26, -0.04, 0.10), (x + 0.26, -0.04, 0.10), 0.60, 0.24, 0.03, end=0.2)
        S.on((x - 0.24, -0.04, -1.90), (x + 0.24, -0.04, -1.90), 0.55, 0.22, 0.03, end=0.2)
    S.on((1.55, -0.04, 1.45), (2.05, -0.04, 1.45), 0.42, 0.17, 0.03, end=0.16)

    def under(P_):
        return P_[:, 1] < -0.006
    V, N, T = S.mesh(2300, under, cell=0.026, fuse=0.06)
    J.p.add("snow", V, N, snow_uv(V, N), T)
    return shade(J.p, 0.8, deep=0.38)


def shingle(J, a, b, z0, z1, n, th):
    """One split shingle: from its lower edge a up the slope to b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = unit(b - a)
    r = J.rng.uniform(-0.004, 0.006)
    A0, A1 = a + [0, 0, z0 - a[2]] + n * r, a + [0, 0, z1 - a[2]] + n * r
    B0, B1 = b + [0, 0, z0 - b[2]], b + [0, 0, z1 - b[2]]
    k = J.rng.integers(4)
    u0 = J.rng.uniform(0, 0.4)
    top = np.array([A0, A1, B1, B0])
    lip = np.array([A0, A1, A1 - n * th, A0 - n * th])
    tn = J.rng.uniform(0.82, 1.04)
    uv = patch_uv("shake%d" % k, np.array([u0, u0 + 0.6, u0 + 0.6, u0]), np.array([0.95, 0.95, 0.05, 0.05]))
    N = np.tile(n, (4, 1))
    J.p.add("timber", top, N, uv, facing(top, [(0, 1, 2), (0, 2, 3)], N), tn)
    N = np.tile(unit(-d + n * 0.4), (4, 1))
    uv = patch_uv("end%d" % J.rng.integers(6), np.array([0.2, 0.8, 0.8, 0.2]), np.array([0.40, 0.40, 0.5, 0.5]))
    J.p.add("timber", lip, N, uv, facing(lip, [(0, 1, 2), (0, 2, 3)], N), tn)
    bot = top - n * th
    N = np.tile(-n, (4, 1))
    J.p.add("timber", bot, N, uv, facing(bot, [(0, 1, 2), (0, 2, 3)], N), tn * 0.8)


def plate():
    """One number plate, 0.70 x 0.95 m, hanging from the middle of its upper edge. The face is unwrapped 0..1; so is every other side."""
    p = Pile()
    w, h, th, r = 0.35, 0.95, 0.024, 0.010
    x = np.array([-w, -w + r, 0, w - r, w])
    y = np.array([0, -r, -h / 2, -h + r, -h])
    X, Y = np.meshgrid(x, y, indexing="ij")
    e = np.minimum(np.minimum(X + w, w - X), np.minimum(-Y, Y + h))
    warp = 0.004 * (X / w) ** 2
    Z = th / 2 - (e < 1e-6) * r * 0.8 + warp
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    out = np.stack([np.where(X <= -w + 1e-6, -1.0, np.where(X >= w - 1e-6, 1.0, 0)), np.where(Y >= -1e-6, 1.0, np.where(Y <= -h + 1e-6, -1.0, 0)), np.where(e < 1e-6, 0.55, 1.0)], -1)
    N = unit(out.reshape(-1, 3))
    uv = np.stack([(X + w) / (2 * w), -Y / h], -1).reshape(-1, 2)
    i, j = np.meshgrid(np.arange(4), np.arange(4), indexing="ij")
    a = (i * 5 + j).ravel()
    T = np.vstack([np.stack([a, a + 5, a + 6], 1), np.stack([a, a + 6, a + 1], 1)])
    p.add("plate", V, N, uv, facing(V, T, N))
    ring = [i * 5 for i in range(5)] + [20 + j for j in range(1, 5)] + [i * 5 + 4 for i in range(3, -1, -1)] + [j for j in range(3, 0, -1)]
    A = V[ring]
    B = A * [1, 1, 0] + [0, 0, -th / 2] + np.stack([A[:, 0] * 0, A[:, 1] * 0, 0.004 * (A[:, 0] / w) ** 2], 1)
    c = np.array([0, -h / 2, 0])
    NN = unit((A - c) * [1 / w, 2 / h, 0])
    NN = unit(np.where(np.abs(NN) > 0.70, NN, NN * 0.0) + 1e-6)
    m = len(ring)
    S = np.vstack([A, B])
    U = np.vstack([uv[ring], uv[ring]])
    T = [q for k in range(m) for q in ((k, (k + 1) % m, m + (k + 1) % m), (k, m + (k + 1) % m, m + k))]
    NN = np.vstack([NN, NN])
    p.add("plate", S, NN, U, facing(S, T, NN))
    q = np.array([[-w, 0, 0], [w, 0, 0], [w, -h, 0], [-w, -h, 0]]) + [0, 0, -th / 2 + 0.004]
    N = np.tile([0, 0, -1.0], (4, 1))
    p.add("plate", q, N, np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float), facing(q, [(0, 1, 2), (0, 2, 3)], N))
    return p


def plate_picture(w=352, h=480):
    """A limewashed board with rounded corners of shade and two holes for the hooks."""
    from court_timber import wood
    c, H, r = wood(120, w, brown=0.25, knots=2, checks=7, ring=0.016)
    c, H = np.swapaxes(c[:, 300:300 + h * 2:2], 0, 1), np.swapaxes(H[:, 300:300 + h * 2:2], 0, 1)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    lime = np.array([0.865, 0.840, 0.790], np.float32)
    lum = c.mean(-1, keepdims=True)
    k = 0.80 + 0.10 * np.sin(x / 37 + 1) * np.sin(y / 61)
    c = c + (lime * (0.80 + 0.36 * lum / lum.mean() * 0.55) - c) * k[..., None]
    for sx in (w / 3 - 0.5, 2 * w / 3 + 0.5):                 # three boards side by side
        d = np.abs(x - sx)
        c = c * (1 - 0.55 * np.exp(-(d / 1.3) ** 2) - 0.10 * np.exp(-d / 5))[..., None]
        H = H - 5 * np.exp(-(d / 1.6) ** 2)
    e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))
    c = c * (1 - 0.26 * np.exp(-e / 7.0))[..., None]
    for dx in (-0.22, 0.22):
        px, py = (dx + 0.35) / 0.70 * w, 0.026 / 0.95 * h
        d = np.hypot(x - px, y - py)
        c = c * (1 - 0.85 * np.clip(7.5 - d, 0, 1) - 0.20 * np.exp(-((d - 9) / 4) ** 2))[..., None]
    gx, gy = np.gradient(H, axis=1), np.gradient(H, axis=0)
    N = np.stack([-gx * 0.45, gy * 0.45, np.ones_like(H)], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    return np.clip(c, 0, 1), N * 0.5 + 0.5
