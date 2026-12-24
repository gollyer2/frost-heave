"""Distance fields of snow-laden boughs and of boulders, compiled."""
import math

import numpy as np
from numba import njit, prange

from court_fast import vn

TAU = math.pi * 2
BX, BZ, HH, CA, SA, LL, RISE, DROOP, WW, TT, SIDE, BEND, LOB, PH1, PH2, AMP, U0, SNOWW = range(18)


@njit(cache=True, fastmath=True)
def outline(u):
    """Half width of a bough along its length, 0..1: narrow at the trunk, broad, blunt at the tip."""
    if u < 0:
        u = 0.0
    if u > 1:
        return 0.0
    if u < 0.60:
        return 0.24 + 0.76 * math.sin(u / 0.60 * math.pi * 0.5) ** 1.15
    return math.sqrt(max(1 - ((u - 0.60) / 0.40) ** 2.3, 0.0))


@njit(cache=True, fastmath=True)
def surf(b, u, v):
    """Height of the bough's surface at u along it and v metres to the side."""
    w = b[WW]
    q = min(max(v / w, -1.6), 1.6)
    return b[HH] + b[LL] * (b[RISE] * u - b[DROOP] * u * u) - b[SIDE] * w * q * q


@njit(cache=True, fastmath=True)
def _pillow(b, x, y, z, seed):
    dx, dz = x - b[BX], z - b[BZ]
    L = b[LL]
    al, la = dx * b[CA] + dz * b[SA], -dx * b[SA] + dz * b[CA]
    u = al / L
    if u < -0.25 or u > 1.3 or abs(la) > b[WW] * 1.8 + 0.25 or abs(y - b[HH]) > L * 1.3 + 0.7:
        return 1.0
    uc = min(max(u, b[U0]), 0.995)
    v = la - b[BEND] * L * uc * uc
    o = outline(uc)
    W = b[WW] * b[SNOWW] * o * (1 + b[AMP] * math.sin(TAU * (uc * b[LOB] + (b[PH1] if v > 0 else b[PH2])))) + 1e-4
    n = vn(x * 2.6, y * 2.6, z * 2.6, seed)
    T = b[TT] * o ** 0.7 * (1 + 0.30 * n) + 1e-4
    if u < b[U0] + 0.12:                                   # thins out towards the trunk
        T *= 0.55 + 0.45 * max(u - b[U0], 0.0) / 0.12
    w = y - surf(b, uc, v)
    a = abs(v) / W
    c = 0.30 * T                                           # widest a little above the needles: the rim rolls over
    if w > c:
        f = ((a ** 2.6 + ((w - c) / (T - c)) ** 2.1) ** (1 / 2.3) - 1) * min(W, T)
    else:
        f = ((a ** 2.6 + ((c - w) / (0.46 * T)) ** 2.1) ** (1 / 2.3) - 1) * min(W, 0.5 * T)
        f = max(f, -w - 0.02)
    e = max(u - uc, uc - u) * L
    if e > 0:
        f = f + e if f > 0 else max(f, e)
    return f


@njit(cache=True, parallel=True, fastmath=True)
def snowfield(P, B, E, seed, k, amp):
    out = np.empty(len(P))
    for i in prange(len(P)):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]
        f = 1.0
        for j in range(len(B)):
            g = _pillow(B[j], x, y, z, seed)
            if g < 1.0:
                h = max(k - abs(f - g), 0.0) / k
                f = min(f, g) - h * h * k * 0.25
        for j in range(len(E)):
            a, b, c = (x - E[j, 0]) / E[j, 3], (y - E[j, 1]) / E[j, 4], (z - E[j, 2]) / E[j, 5]
            r = math.sqrt(a * a + b * b + c * c)
            if r < 3:
                g = (r - 1) * min(E[j, 3], min(E[j, 4], E[j, 5]))
                h = max(k - abs(f - g), 0.0) / k
                f = min(f, g) - h * h * k * 0.25
        out[i] = f + amp * vn(x * 5.0, y * 5.0, z * 5.0, seed + 5)
    return out


@njit(cache=True, parallel=True)
def lowest(P, B):
    """Height over the nearest bough surface."""
    out = np.full(len(P), 9.0)
    for i in prange(len(P)):
        best = 9.0
        for j in range(len(B)):
            b = B[j]
            dx, dz = P[i, 0] - b[BX], P[i, 2] - b[BZ]
            u = (dx * b[CA] + dz * b[SA]) / b[LL]
            if u < -0.05 or u > 1.02:
                continue
            u = min(max(u, 0.0), 1.0)
            v = -dx * b[SA] + dz * b[CA] - b[BEND] * b[LL] * u * u
            if abs(v) < b[WW] * outline(u) * 1.2 + 0.04:
                w = P[i, 1] - surf(b, u, v)
                if abs(w) < abs(best):
                    best = w
        out[i] = best
    return out


@njit(cache=True, fastmath=True)
def _sx(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return max(a, b) + h * h * k * 0.25


@njit(cache=True, parallel=True, fastmath=True)
def rockfield(P, LY, PL, BIG, CR, d, k_in, k_cut, k_un, rough):
    """Tilted beds, each a many-sided slab, cut by a few big planes and cracks.
    LY: lower and upper bound of each bed along d. PL: nx ny nz r bed. BIG: nx ny nz r. CR: nx ny nz offset width depth."""
    out = np.empty(len(P))
    for i in prange(len(P)):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]
        s = x * d[0] + y * d[1] + z * d[2] + 0.012 * vn(x * 2.3, y * 0.7, z * 2.3, 9)
        f = 9.0
        j = 0
        for q in range(len(LY)):
            g = _sx(s - LY[q, 1], LY[q, 0] - s, k_in)
            while j < len(PL) and PL[j, 4] == q:
                g = _sx(g, x * PL[j, 0] + y * PL[j, 1] + z * PL[j, 2] - PL[j, 3], k_in)
                j += 1
            h = max(k_un - abs(f - g), 0.0) / k_un
            f = min(f, g) - h * h * k_un * 0.25
        for j in range(len(BIG)):
            f = _sx(f, x * BIG[j, 0] + y * BIG[j, 1] + z * BIG[j, 2] - BIG[j, 3], k_cut)
        for j in range(len(CR)):
            q = abs(x * CR[j, 0] + y * CR[j, 1] + z * CR[j, 2] - CR[j, 3] - 0.03 * vn(x * 3.1, y * 3.1, z * 3.1, 21 + j))
            w = CR[j, 4] * (0.6 + 0.4 * min(max(1 + f / CR[j, 5], 0.0), 1.0))
            f = _sx(f, min(w - q, f + CR[j, 5]), 0.01)
        out[i] = f + rough * (vn(x * 6.0, y * 6.0, z * 6.0, 3) + 0.6 * vn(x * 13.0, y * 13.0, z * 13.0, 4))
    return out
