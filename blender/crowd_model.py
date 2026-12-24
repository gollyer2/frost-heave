"""The people on the stand: eight sculpted figures in wool, as distance fields. Y up, they look to +Z.

All eight share one spot: the origin lies on the floor under the front edge of the seat (0.45 m high, reaching back from there).
Seated figures sit on it, standing ones stand just in front of it.
"""
import math
import os
import sys

os.environ.setdefault("NUMBA_NUM_THREADS", "6")
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from court_lib import Vol, unit, sstep, smin, Waves
from court_fast import vnoise

SEAT = 0.45
HEAD = 1.12
A = np.array


class Part:
    """A piece of clothing. f(P) distance; uv(P) place in the knitting, metres; k melts it into what is already there."""

    def __init__(s, name, mat, f, lo, hi, k=0.0, uv=None, arm=None, tone=1.0, **kw):
        s.name, s.mat, s.f, s.lo, s.hi, s.k, s.uv, s.arm, s.tone, s.kw = name, mat, f, A(lo, float), A(hi, float), k, uv, arm, tone, kw


def seg(P, a, b):
    ab = b - a
    t = sum((P[k] - a[k]) * ab[k] for k in range(3)) / max(ab @ ab, 1e-9)
    return t


def about(a, b, ref=(0, 0, 1)):
    """Frame of a limb: along, and two across."""
    t = unit(A(b, float) - A(a, float))
    x = A(ref, float) - t * (t @ A(ref, float))
    if np.linalg.norm(x) < 0.05:
        x = A([1.0, 0, 0]) - t * t[0]
    x = unit(x)
    return t, x, np.cross(t, x)


class Figure:
    def __init__(s, name, stands, swing):
        s.name, s.stands, s.swing, s.p, s.heads, s.grow = name, stands, swing, [], [], None

    def add(s, *a, **k):
        p = Part(*a, **k)
        if "cutface" in p.kw:                                  # caps end at the brow, scarves and hair leave the face free
            H, c, f0, wrap = s.H, p.kw["cutface"], p.f, p.name in ("kerchief", "hair")

            def f(P):
                d = [P[i] - H["c"][i] for i in range(3)]
                y, z = (sum(d[i] * H[q][i] for i in range(3)) / H["r"] for q in "uf")
                return np.maximum(f0(P), ((z - c) if wrap else (0.10 + 0.30 * z - y)) * H["r"] * 0.9)
            p.f = f
        if s.grow is not None:
            o, k, f1, uv1 = s.grow, HEAD, p.f, p.uv
            p.f = lambda P: k * f1([(P[i] - o[i]) / k + o[i] for i in range(3)])
            p.uv = lambda P: uv1([(P[i] - o[i]) / k + o[i] for i in range(3)])
            p.lo, p.hi = (p.lo - o) * k + o, (p.hi - o) * k + o
        s.p.append(p)
        return s

    # basic shapes -------------------------------------------------------------------------------
    def cone(s, name, mat, a, b, ra, rb, k=0.02, flat=1.0, ref=(0, 0, 1), **kw):
        """Capsule from a to b; flat squeezes it along the direction ref."""
        a, b = A(a, float), A(b, float)
        t, x, y = about(a, b, ref)
        L = np.linalg.norm(b - a)

        def f(P):
            d = [P[i] - a[i] for i in range(3)]
            h = sum(d[i] * t[i] for i in range(3))
            u = sum(d[i] * x[i] for i in range(3)) / flat
            v = sum(d[i] * y[i] for i in range(3))
            q = np.clip(h / max(L, 1e-9), 0, 1)
            return (np.sqrt(u * u + v * v + (h - q * L) ** 2) - (ra + (rb - ra) * q)) * min(flat, 1.0)

        def uv(P):
            d = [P[i] - a[i] for i in range(3)]
            h = sum(d[i] * t[i] for i in range(3))
            u = sum(d[i] * x[i] for i in range(3)) / flat
            v = sum(d[i] * y[i] for i in range(3))
            return np.arctan2(v, u) * (ra + rb) / 2, h
        r = max(ra, rb) * max(flat, 1.0) + 0.06
        return s.add(name, mat, f, np.minimum(a, b) - r, np.maximum(a, b) + r, k, uv, **kw)

    def ell(s, name, mat, c, r, k=0.02, R=None, **kw):
        c, r = A(c, float), A(r, float)
        M = np.eye(3) if R is None else A(R, float)

        def loc(P):
            d = [P[i] - c[i] for i in range(3)]
            return [sum(d[i] * M[j][i] for i in range(3)) for j in range(3)]

        def f(P):
            d = loc(P)
            k0 = np.sqrt(sum((d[i] / r[i]) ** 2 for i in range(3)))
            k1 = np.sqrt(sum((d[i] / (r[i] * r[i])) ** 2 for i in range(3)))
            return k0 * (k0 - 1) / np.maximum(k1, 1e-9)

        def uv(P):
            d = loc(P)
            return np.arctan2(d[0], d[2]) * (r[0] + r[2]) / 2, d[1]
        q = r.max() + 0.06
        return s.add(name, mat, f, c - q, c + q, k, uv, **kw)

    def ring(s, name, mat, c, rx, rz, rad, h=0.0, k=0.0, tilt=0.0, roll=0.0, squash=1.0, **kw):
        """A band round the vertical axis: scarf, brim, collar, belt. h: half height of its straight part."""
        c = A(c, float)
        ct, st, cr, sr = math.cos(tilt), math.sin(tilt), math.cos(roll), math.sin(roll)

        def loc(P):
            x, y, z = P[0] - c[0], P[1] - c[1], P[2] - c[2]
            y, z = y * ct - z * st, y * st + z * ct
            x, y = x * cr + y * sr, -x * sr + y * cr
            return x, y, z

        def f(P):
            x, y, z = loc(P)
            q = np.sqrt((x / rx) ** 2 + (z / rz) ** 2)
            d = (q - 1) * min(rx, rz) if False else np.hypot(x, z) * (1 - 1 / np.maximum(q, 1e-6))
            yy = np.maximum(np.abs(y) - h, 0)
            return np.sqrt((d / squash) ** 2 + yy ** 2) * min(squash, 1.0) - rad * min(squash, 1.0)

        def uv(P):
            x, y, z = loc(P)
            d = np.hypot(x / rx, z / rz) - 1
            return np.arctan2(x, z) * (rx + rz) / 2, y + 0.0 * d
        q = max(rx, rz) + rad * max(squash, 1) + 0.06
        return s.add(name, mat, f, c - [q, q * abs(st) + h + rad + 0.06, q], c + [q, q * abs(st) + h + rad + 0.06, q], k, uv, **kw)

    def skirt(s, name, mat, y0, y1, c0, r0, c1, r1, k=0.02, rnd=0.03, waves=0, amp=0.0, **kw):
        """Coat or dress: elliptic tube from the hem y0 (centre c0 = x, z; half axes r0 = x, z) up to y1."""
        c0, r0, c1, r1 = (A(q, float) for q in (c0, r0, c1, r1))

        def f(P):
            t = np.clip((P[1] - y0) / (y1 - y0), 0, 1)
            cx, cz = c0[0] + (c1[0] - c0[0]) * t, c0[1] + (c1[1] - c0[1]) * t
            tt = t ** 0.85
            rx, rz = r0[0] + (r1[0] - r0[0]) * tt, r0[1] + (r1[1] - r0[1]) * tt
            x, z = P[0] - cx, P[2] - cz
            if waves:
                w = 1 + amp * np.sin(np.arctan2(x / rx, z / rz) * waves + 0.8) * (1 - t) ** 1.3
                rx, rz = rx * w, rz * w
            q = np.sqrt((x / rx) ** 2 + (z / rz) ** 2)
            d = np.sqrt(x * x + z * z) * (1 - 1 / np.maximum(q, 1e-6))
            d = np.where(q < 0.15, -np.minimum(rx, rz) * 0.85, d) + rnd
            v = np.abs(P[1] - (y0 + y1) / 2) - (y1 - y0) / 2 + rnd
            return (np.sqrt(np.maximum(d, 0) ** 2 + np.maximum(v, 0) ** 2) + np.minimum(np.maximum(d, v), 0) - rnd) * 0.9

        def uv(P):
            return np.arctan2(P[0] - c0[0], P[2] - c0[1]) * (r0[0] + r0[1]) / 2, P[1] - y0
        m = np.maximum(r0, r1) * (1 + amp) + 0.06
        lo = A([min(c0[0], c1[0]) - m[0], y0 - 0.06, min(c0[1], c1[1]) - m[1]])
        hi = A([max(c0[0], c1[0]) + m[0], y1 + 0.06, max(c0[1], c1[1]) + m[1]])
        return s.add(name, mat, f, lo, hi, k, uv, **kw)

    def slab(s, name, mat, c, h, r, k=0.02, R=None, **kw):
        c, h = A(c, float), A(h, float)
        M = np.eye(3) if R is None else A(R, float)

        def loc(P):
            d = [P[i] - c[i] for i in range(3)]
            return [sum(d[i] * M[j][i] for i in range(3)) for j in range(3)]

        def f(P):
            d = loc(P)
            q = [np.abs(d[i]) - (h[i] - r) for i in range(3)]
            return np.sqrt(sum(np.maximum(q[i], 0) ** 2 for i in range(3))) + np.minimum(np.maximum(q[0], np.maximum(q[1], q[2])), 0) - r

        def uv(P):
            d = loc(P)
            return d[0], d[1]
        q = np.linalg.norm(h) + 0.05
        return s.add(name, mat, f, c - q, c + q, k, uv, **kw)

    def tail(s, name, mat, pts, w, th, k=0.006, face=(0, 0, 1), **kw):
        """A flat strip of cloth through points: the end of a scarf."""
        pts = [A(p, float) for p in pts]
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            t, x, y = about(a, b, face)
            c, L = (a + b) / 2, np.linalg.norm(b - a) / 2 + th * 0.6
            s.slab("%s%d" % (name, i), mat, c, (w, L, th), th * 0.9, k if i else kw.get("k0", 0.006), R=[y, t, x], along=(a, t, i), **{q: v for q, v in kw.items() if q != "k0"})
        return s

    # people -----------------------------------------------------------------------------------------
    def leg(s, hip, knee, ankle, toe, r=(0.090, 0.072, 0.062), boot="leather", cloth="trousers", top=0.30, sole=True, sock=True):
        hip, knee, ankle, toe = (A(q, float) for q in (hip, knee, ankle, toe))
        s.cone("thigh", cloth, hip, knee, r[0], r[1], 0.03)
        s.cone("shin", cloth, knee, ankle + [0, 0.05, 0], r[1], r[2], 0.03)
        up = ankle + (knee - ankle) * (top / max(np.linalg.norm(knee - ankle), 1e-6))
        s.cone("shaft", boot, ankle, up, r[2] + 0.014, r[2] + 0.024, 0.012, tone=0.95)
        heel = A([ankle[0], 0.052, ankle[2] - 0.015])
        s.cone("foot", boot, heel, A([toe[0], 0.050, toe[2] - 0.045]), 0.052, 0.050, 0.03, flat=0.94, ref=(0, 1, 0))
        if sock:
            d = unit(up - ankle)
            s.cone("sock", "sock", up - d * 0.012, up + d * 0.022, r[2] + 0.034, r[2] + 0.032, 0.004)
        return s

    def arm(s, side, S, E, W, D, r=(0.080, 0.066, 0.056), cloth="coat", size=1.0, k=0.035, thumb=None, cuff=True, grip=0.0, back=None):
        """Sleeve from shoulder S over elbow E to wrist W; the mitten points along D."""
        S, E, W, D = A(S, float), A(E, float), A(W, float), unit(A(D, float))
        s.cone("upper" + side, cloth, S, E, r[0], r[1], k, arm=(0.22, 0.60))
        s.cone("fore" + side, cloth, E, W, r[1], r[2], 0.022, arm=(0.60, 0.92))
        th = unit(A(thumb if thumb is not None else (0, 1, 0), float))
        th = unit(th - D * (th @ D))
        bk = np.cross(D, th)
        if cuff:
            s.cone("cuff" + side, "mitt", W - D * 0.040, W + D * 0.012, 0.062 * size, 0.058 * size, 0.0, arm=(0.90, 0.95), rib=True)
        c = W + D * 0.080 * size
        s.ell("hand" + side, "mitt", c, (0.052 * size, 0.082 * size, (0.042 + 0.012 * grip) * size), 0.022, R=[th, D, bk], arm=(1.0, 1.0))
        s.cone("thumb" + side, "mitt", W + D * 0.030 * size + th * 0.030 * size, W + D * 0.078 * size + th * 0.066 * size, 0.024 * size, 0.021 * size, 0.012, arm=(1.0, 1.0))
        return s

    def head(s, c, r=0.118, yaw=0.0, pitch=0.0, nose=1.0, eyes="dot", mouth="smile", brow="#4a3a2e"):
        """Face between cap and scarf: skin, cheeks and a nose, no more."""
        c = A(c, float)
        cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
        fwd, side, up = A([sy * cp, -sp, cy * cp]), A([cy, 0, -sy]), None
        up = np.cross(fwd, side)
        s.H = dict(c=c, r=r, f=fwd, s=side, u=up, eyes=eyes, mouth=mouth, brow=brow)
        s.grow = o = c - up * r
        s.heads.append(dict(s.H, c=o + (c - o) * HEAD, r=r * HEAD))
        at = lambda x, y, z: c + side * x * r + up * y * r + fwd * z * r
        s.at = at
        s.ell("skull", "skin", c, (r * 0.96, r * 1.16, r * 1.02), 0.02, R=[side, up, fwd])
        s.ell("jaw", "skin", at(0, -0.55, 0.22), (r * 0.72, r * 0.62, r * 0.72), 0.03, R=[side, up, fwd])
        for q in (1, -1):
            s.ell("cheek", "skin", at(0.42 * q, -0.22, 0.76), (r * 0.30, r * 0.26, r * 0.24), 0.02, R=[side, up, fwd], blush=1.0)
        s.ell("nose", "skin", at(0, -0.10, 1.08), (r * 0.19 * nose, r * 0.23 * nose, r * 0.24 * nose), 0.014, R=[side, up, fwd], blush=1.3)
        return s


def rotm(axis, a):
    c, s = math.cos(a), math.sin(a)
    return A({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis], float)


def body_swing(y0, y1, top=0.34):
    """How much the trunk goes along when they cheer: nothing at the seat, a third at the head."""
    return lambda P: top * sstep(y0, y1, P[1])


# ------------------------------------------------------------------------------------------------- the eight

def fan1():
    """An old bear of a man, standing: long sheepskin, fur cap with flaps, a beard down to the chest, mittens clapping."""
    g = Figure("Fan_1", True, body_swing(0.6, 1.7, 0.30))
    z = 0.19
    for s in (1, -1):
        g.leg((0.12 * s, 0.86, z), (0.135 * s, 0.50, z + 0.02), (0.145 * s, 0.11, z), (0.19 * s, 0, z + 0.20), (0.115, 0.095, 0.080), top=0.24, boot="felt")
    g.skirt("coat", "hide", 0.42, 1.16, (0, z), (0.285, 0.205), (0, z), (0.255, 0.200), 0.02, 0.035, 7, 0.030)
    g.ell("belly", "hide", (0, 1.02, z + 0.035), (0.270, 0.260, 0.225), 0.05)
    g.ell("chest", "hide", (0, 1.27, z - 0.005), (0.255, 0.215, 0.185), 0.06)
    g.cone("yoke", "hide", (0.130, 1.405, z - 0.02), (-0.130, 1.405, z - 0.02), 0.104, 0.104, 0.07)
    g.ring("hem", "fur", (0, 0.445, z), 0.275, 0.192, 0.036, 0.018, 0.006)
    g.ring("belt", "leather", (0, 0.985, z + 0.030), 0.268, 0.214, 0.014, 0.024, 0.0, squash=0.8)
    g.slab("front", "fur", (0.012, 0.80, z + 0.232), (0.030, 0.36, 0.026), 0.024, 0.012, R=rotm("x", -0.06))
    g.arm("L", (0.222, 1.350, z - 0.01), (0.302, 1.115, z + 0.11), (0.130, 1.150, z + 0.320), (-0.75, 0.42, 0.10), (0.090, 0.075, 0.066), "hide", 1.22, thumb=(0, 0.8, 0.5))
    g.arm("R", (-0.222, 1.350, z - 0.01), (-0.295, 1.100, z + 0.12), (-0.120, 1.090, z + 0.340), (0.72, 0.50, 0.10), (0.090, 0.075, 0.066), "hide", 1.22, thumb=(0, 0.7, 0.6))
    g.ring("collar", "fur", (0, 1.475, z), 0.120, 0.112, 0.060, 0.012, 0.02, tilt=-0.10)
    g.head((0, 1.630, z + 0.035), 0.124, 0.10, -0.02, nose=1.25, eyes="arc", mouth="none", brow=None)
    g.ell("beard", "beard", g.at(0, -0.92, 0.62), (0.112, 0.150, 0.082), 0.02, R=[g.H["s"], g.H["u"], g.H["f"]])
    g.ell("beardtip", "beard", g.at(0, -1.62, 0.66), (0.070, 0.105, 0.055), 0.04, R=[g.H["s"], g.H["u"], g.H["f"]])
    for s in (1, -1):
        g.cone("tash", "beard", g.at(0.05 * s, -0.36, 1.06), g.at(0.52 * s, -0.56, 0.88), 0.027, 0.014, 0.008)
        g.cone("flap", "fur", g.at(0.98 * s, 0.10, 0.06), g.at(0.92 * s, -0.78, 0.16), 0.052, 0.046, 0.016, flat=0.70, ref=(1, 0, 0))
        g.cone("brow", "beard", g.at(0.14 * s, 0.20, 1.02), g.at(0.52 * s, 0.17, 0.86), 0.015, 0.011, 0.004)
    g.ell("cap", "hide", g.at(0, 0.84, -0.04), (0.137, 0.112, 0.139), 0.01, tone=0.95)
    g.ring("brim", "fur", g.at(0, 0.80, -0.02), 0.122, 0.126, 0.038, 0.020, 0.008, tilt=0.06)
    g.ell("peak", "fur", g.at(0, 1.02, 0.96), (0.088, 0.058, 0.034), 0.014)
    return g


def fan2():
    """A small round grandmother, seated: headscarf, heavy shawl, skirts to the floor, mittens in her lap."""
    g = Figure("Fan_2", False, body_swing(0.5, 1.2, 0.36))
    for s in (1, -1):
        g.cone("foot", "leather", (0.085 * s, 0.052, 0.17), (0.105 * s, 0.050, 0.275), 0.052, 0.049, 0.0)
    g.ell("seat", "skirt", (0, 0.615, -0.160), (0.255, 0.165, 0.200), 0.0)
    g.cone("lapL", "skirt", (0.115, 0.575, -0.10), (0.120, 0.535, 0.145), 0.130, 0.112, 0.08)
    g.cone("lapR", "skirt", (-0.115, 0.575, -0.10), (-0.120, 0.535, 0.145), 0.130, 0.112, 0.08)
    g.skirt("skirt", "skirt", 0.075, 0.56, (0, 0.155), (0.245, 0.150), (0, 0.120), (0.215, 0.130), 0.07, 0.03, 9, 0.055)
    g.ring("hemband", "sock", (0, 0.105, 0.155), 0.236, 0.143, 0.018, 0.012, 0.004)
    g.ell("trunk", "coat", (0, 0.835, -0.150), (0.215, 0.235, 0.175), 0.05)
    g.arm("L", (0.175, 0.960, -0.13), (0.240, 0.770, 0.00), (0.085, 0.722, 0.140), (-0.85, 0.02, 0.35), (0.074, 0.064, 0.054), "coat", 1.06, thumb=(0, 1, 0.1))
    g.arm("R", (-0.175, 0.960, -0.13), (-0.240, 0.765, 0.00), (-0.090, 0.697, 0.165), (0.85, 0.02, 0.30), (0.074, 0.064, 0.054), "coat", 1.06, thumb=(0, 1, 0.1))
    g.ell("shawl", "shawl", (0, 0.985, -0.145), (0.262, 0.165, 0.205), 0.03)
    g.skirt("shawlskirt", "shawl", 0.735, 1.03, (0, -0.150), (0.292, 0.232), (0, -0.140), (0.190, 0.165), 0.05, 0.030, 11, 0.030)
    g.ell("pin", "metal", (0.012, 0.985, 0.072), (0.034, 0.034, 0.014), 0.0)
    g.ring("scarf", "scarf", (0, 1.095, -0.105), 0.098, 0.098, 0.042, 0.008, 0.01, tilt=-0.12)
    g.head((0, 1.215, -0.085), 0.108, -0.12, 0.05, nose=1.15, eyes="arc", mouth="smile", brow="#a89c8c")
    H = g.H
    g.ell("kerchief", "linen", g.at(0, 0.18, -0.14), (0.122, 0.142, 0.126), 0.006, R=[H["s"], H["u"], H["f"]], cutface=0.42)
    g.ring("kerchiefrim", "linen", g.at(0, 0.02, 0.36), 0.106, 0.128, 0.020, 0.0, 0.012, tilt=math.pi / 2 - 0.10, rim=True)
    g.ell("knot", "linen", g.at(0, -1.14, 0.62), (0.034, 0.024, 0.024), 0.006)
    for s in (1, -1):
        g.cone("ends", "linen", g.at(0.08 * s, -1.18, 0.70), g.at(0.46 * s, -1.62, 0.92), 0.017, 0.022, 0.004, flat=0.6)
    g.cone("kerchieftail", "linen", g.at(0, -0.30, -1.02), g.at(0, -1.20, -1.42), 0.070, 0.030, 0.03, flat=0.5)
    for s in (1, -1):
        g.cone("hair", "beard", g.at(0.05 * s, 0.70, 0.82), g.at(0.62 * s, 0.36, 0.66), 0.018, 0.016, 0.006)
    return g


def fan3():
    """A child, standing, both arms thrown up: padded suit, long pointed cap with a tassel, a scarf far too long."""
    g = Figure("Fan_3", True, body_swing(0.25, 1.1, 0.42))
    z = 0.17
    for s in (1, -1):
        g.leg((0.070 * s, 0.50, z), (0.088 * s, 0.31, z + 0.01), (0.092 * s, 0.09, z), (0.115 * s, 0, z + 0.155), (0.085, 0.076, 0.062), top=0.13, cloth="coat")
    g.ell("trunk", "coat", (0, 0.66, z), (0.165, 0.215, 0.145), 0.04)
    g.ell("chest", "coat", (0, 0.80, z - 0.005), (0.150, 0.120, 0.128), 0.05)
    g.ring("waist", "leather", (0, 0.600, z), 0.158, 0.138, 0.010, 0.012, 0.0, squash=0.8)
    g.arm("L", (0.130, 0.860, z), (0.250, 1.010, z + 0.030), (0.235, 1.190, z + 0.075), (0.05, 1.0, 0.18), (0.064, 0.058, 0.050), "coat", 1.0, thumb=(-1, 0, 0.3))
    g.arm("R", (-0.130, 0.860, z), (-0.265, 0.985, z + 0.040), (-0.295, 1.165, z + 0.095), (-0.18, 1.0, 0.20), (0.064, 0.058, 0.050), "coat", 1.0, thumb=(1, 0, 0.3))
    g.ring("scarf", "scarf", (0, 0.925, z + 0.005), 0.098, 0.094, 0.040, 0.012, 0.008, tilt=-0.10, roll=0.10)
    g.ring("scarf2", "scarf", (0, 0.972, z + 0.012), 0.092, 0.090, 0.034, 0.006, 0.008, tilt=-0.16, roll=-0.12)
    g.tail("tail", "scarf", [(0.055, 0.915, z + 0.128), (0.075, 0.76, z + 0.175), (0.085, 0.60, z + 0.172), (0.078, 0.45, z + 0.150)], 0.043, 0.014, fringe=True)
    g.head((0, 1.080, z + 0.022), 0.106, 0.06, -0.16, nose=0.85, mouth="open", brow="#7a5a3a")
    H = g.H
    g.ell("cap", "knit", g.at(0, 0.58, -0.08), (0.121, 0.112, 0.121), 0.006, R=[H["s"], H["u"], H["f"]], cutface=0.55)
    g.cone("cone", "knit", g.at(0, 1.12, -0.12), g.at(0.35, 2.25, -0.45), 0.094, 0.050, 0.05)
    g.cone("cone2", "knit", g.at(0.35, 2.25, -0.45), g.at(1.10, 2.55, -0.90), 0.050, 0.022, 0.02)
    g.ring("turn", "knit", g.at(0, 0.64, -0.03), 0.107, 0.110, 0.025, 0.021, 0.004, tilt=0.15, rib=True)
    g.ell("tassel", "sock", g.at(1.28, 2.40, -0.98), (0.040, 0.046, 0.040), 0.006)
    return g


def fan4():
    """A tall thin man, standing: long belted coat, high cap, goggles, one arm up and waving."""
    g = Figure("Fan_4", True, body_swing(0.6, 1.75, 0.30))
    z = 0.185
    for s in (1, -1):
        g.leg((0.085 * s, 0.98, z), (0.095 * s, 0.53, z + 0.015), (0.100 * s, 0.11, z), (0.135 * s, 0, z + 0.20), (0.085, 0.070, 0.062), top=0.27)
    g.skirt("coat", "canvas", 0.54, 1.18, (0, z), (0.212, 0.158), (0, z), (0.165, 0.130), 0.02, 0.025, 6, 0.045)
    g.ell("chest", "canvas", (0, 1.31, z), (0.185, 0.245, 0.140), 0.05)
    g.cone("yoke", "canvas", (0.130, 1.50, z - 0.012), (-0.130, 1.50, z - 0.012), 0.085, 0.085, 0.05)
    g.ring("belt", "leather", (0, 1.105, z), 0.176, 0.139, 0.012, 0.022, 0.0, squash=0.8)
    g.ell("buckle", "metal", (0.0, 1.105, z + 0.148), (0.028, 0.026, 0.010), 0.0)
    for s in (1, -1):
        g.slab("pocket", "canvas", (0.105 * s, 0.93, z + 0.128), (0.056, 0.058, 0.020), 0.014, 0.004, R=rotm("y", 0.50 * s), tone=0.93)
    g.arm("L", (0.180, 1.495, z - 0.01), (0.335, 1.640, z + 0.02), (0.330, 1.865, z + 0.070), (-0.10, 1.0, 0.12), (0.074, 0.062, 0.052), "canvas", 1.18, thumb=(-1, 0, 0.2))
    g.arm("R", (-0.185, 1.480, z - 0.01), (-0.265, 1.235, z + 0.035), (-0.195, 1.080, z + 0.185), (0.55, 0.30, 0.65), (0.074, 0.062, 0.052), "canvas", 1.18, thumb=(0.2, 1, 0))
    g.ring("scarf", "scarf", (0, 1.585, z + 0.005), 0.094, 0.092, 0.044, 0.016, 0.008, tilt=-0.10, roll=-0.08)
    g.ring("scarf2", "scarf", (0, 1.640, z + 0.015), 0.088, 0.088, 0.036, 0.008, 0.008, tilt=-0.18, roll=0.10)
    g.tail("tail", "scarf", [(-0.050, 1.565, z + 0.120), (-0.066, 1.38, z + 0.168), (-0.070, 1.20, z + 0.172), (-0.072, 1.045, z + 0.175)], 0.052, 0.015, fringe=True)
    g.head((0, 1.760, z + 0.025), 0.112, 0.18, -0.04, nose=1.2, eyes="none", mouth="open", brow=None)
    H = g.H
    g.ell("cap", "knit", g.at(0, 0.84, -0.10), (0.121, 0.122, 0.122), 0.006, R=[H["s"], H["u"], H["f"]], cutface=0.40)
    g.cone("capt", "knit", g.at(0, 1.10, -0.12), g.at(0.02, 1.78, -0.34), 0.107, 0.084, 0.04)
    g.ring("turn", "knit", g.at(0, 0.88, -0.03), 0.108, 0.111, 0.026, 0.030, 0.004, tilt=0.08, rib=True)
    goggles(g, 0.17)
    return g


def goggles(g, y=0.1, wide=1.0):
    H, r = g.H, g.H["r"]
    R = [H["s"], H["u"], H["f"]]
    for s in (1, -1):
        g.ell("frame", "leather", g.at(0.40 * s, y, 0.90), (r * 0.40 * wide, r * 0.31, r * 0.24), 0.004, R=R)
        g.ell("glass", "glass", g.at(0.41 * s, y, 1.03), (r * 0.30 * wide, r * 0.215, r * 0.165), 0.0, R=R)
    g.ring("strapband", "leather", g.at(0, y + 0.04, 0.0), r * 1.04, r * 1.08, 0.007, 0.014, 0.0, tilt=0.04, squash=0.8)


def bell(g, top, down=(0, -1, 0), face=(0, 0, 1), size=1.0, arm=(1.0, 1.0)):
    """A forged cowbell on a woven strap."""
    top, d = A(top, float), unit(A(down, float))
    f = A(face, float)
    f = unit(f - d * (f @ d))
    x = np.cross(d, f)
    h, w0, w1, t0, t1 = 0.150 * size, 0.040 * size, 0.078 * size, 0.026 * size, 0.050 * size

    def loc(P):
        q = [P[i] - top[i] for i in range(3)]
        return [sum(q[i] * v[i] for i in range(3)) for v in (x, d, f)]

    def fn(P):
        a, b, c = loc(P)
        t = np.clip(b / h, 0, 1)
        bulge = 0.012 * size * np.sin(t * math.pi * 0.9)
        qx, qz = np.abs(a) - (w0 + (w1 - w0) * t + bulge) + 0.022, np.abs(c) - (t0 + (t1 - t0) * t + bulge) + 0.022
        qy = np.abs(b - h / 2) - h / 2 + 0.012
        o = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qz, 0) ** 2) - 0.022
        o = np.maximum(o, np.maximum(qx, qz) - 0.022)
        shell = np.sqrt(np.maximum(o + 0.012, 0) ** 2 + np.maximum(qy, 0) ** 2) - 0.012
        return shell * 0.92

    def uv(P):
        a, b, c = loc(P)
        return a, b
    g.add("bell", "metal", fn, top - 0.24 * size, top + 0.24 * size, 0.0, uv, arm=arm)
    g.ring("lip", "metal", top + d * (h - 0.006), 0.079 * size, 0.054 * size, 0.0085, 0.0, 0.004, arm=arm, tilt=math.atan2(f[1], f[2]) if abs(d[1]) > 0.8 else 0.0)
    g.p[-1].f = lipf(top + d * (h - 0.004), x, f, d, 0.078 * size, 0.052 * size, 0.010 * size)


def lipf(c, x, f, d, w, t, r):
    def fn(P):
        q = [P[i] - c[i] for i in range(3)]
        a, b, e = (np.abs(sum(q[i] * v[i] for i in range(3))) for v in (x, f, d))
        qx, qz = a - w + 0.022, b - t + 0.022
        o = np.abs(np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qz, 0) ** 2) + np.minimum(np.maximum(qx, qz), 0) - 0.022)
        return np.sqrt(o * o + e * e) - r
    return fn


def fan5():
    """A young woman, seated, upright: patterned jersey, broad headband, a braid, ringing a cowbell held high."""
    g = Figure("Fan_5", False, body_swing(0.5, 1.3, 0.36))
    for s in (1, -1):
        g.leg((0.090 * s, 0.555, -0.14), (0.110 * s, 0.530, 0.185), (0.125 * s, 0.11, 0.165), (0.155 * s, 0, 0.345), (0.098, 0.076, 0.060), top=0.24, boot="felt")
    g.ell("hips", "trousers", (0, 0.575, -0.165), (0.185, 0.125, 0.155), 0.04)
    g.ell("waist", "jersey", (0, 0.770, -0.150), (0.160, 0.215, 0.128), 0.02)
    g.ell("chest", "jersey", (0, 0.945, -0.145), (0.172, 0.170, 0.135), 0.05)
    g.ring("rib", "jersey", (0, 0.655, -0.158), 0.168, 0.132, 0.022, 0.018, 0.006, rib=True)
    g.cone("yoke", "jersey", (0.110, 1.055, -0.155), (-0.110, 1.055, -0.155), 0.072, 0.072, 0.045)
    g.arm("L", (0.158, 1.050, -0.150), (0.252, 0.850, -0.035), (0.150, 0.665, 0.105), (-0.30, -0.35, 0.80), (0.066, 0.058, 0.050), "jersey", 1.08, thumb=(-1, 0.3, 0))
    g.arm("R", (-0.158, 1.050, -0.145), (-0.285, 0.990, 0.015), (-0.335, 1.225, 0.105), (-0.18, 0.72, 0.62), (0.066, 0.058, 0.050), "jersey", 1.10, thumb=(1, 0, -0.3), grip=1.0)
    hb = A([-0.352, 1.282, 0.165])
    g.ring("loop", "strap", hb + [0.0, -0.060, 0.035], 0.060, 0.060, 0.030, 0.060, 0.0, arm=(1, 1))
    g.p[-1].f = strapf(hb, hb + A([-0.006, -0.128, 0.062]))
    bell(g, hb + A([-0.006, -0.122, 0.060]), (-0.03, -1, 0.10), (-0.25, 0.1, 1), 1.0)
    g.ring("scarf", "scarf", (0, 1.130, -0.128), 0.088, 0.086, 0.040, 0.014, 0.008, tilt=-0.12)
    g.tail("tail", "scarf", [(0.060, 1.115, -0.020), (0.078, 0.98, 0.018), (0.084, 0.85, 0.008), (0.088, 0.745, 0.000)], 0.045, 0.014, fringe=True)
    g.head((0, 1.275, -0.110), 0.108, -0.10, -0.04, nose=0.9, mouth="open", brow="#5a3820")
    H = g.H
    R = [H["s"], H["u"], H["f"]]
    g.ell("hair", "hair", g.at(0, 0.22, -0.14), (0.116, 0.130, 0.120), 0.006, R=R, cutface=0.30)
    g.ell("crownhair", "hair", g.at(0, 0.74, -0.05), (0.104, 0.085, 0.108), 0.02, R=R)
    g.ring("band", "knit", g.at(0, 0.72, -0.04), 0.105, 0.110, 0.019, 0.032, 0.0, tilt=0.14, rib=True)
    b0, b1, b2 = g.at(0.15, -0.35, -1.05), g.at(0.55, -1.35, -1.05), g.at(0.85, -2.30, -0.60)
    pts = [b0, (b0 + b1) / 2, b1, (b1 + b2) / 2, b2]
    for i, q in enumerate(pts):
        g.ell("braid", "hair", q, (0.034 - 0.003 * i, 0.044 - 0.003 * i, 0.032 - 0.003 * i), 0.012, knot=i)
    g.ell("braidend", "hair", b2 + [0.010, -0.050, 0.01], (0.018, 0.034, 0.018), 0.01)
    return g


def strapf(a, b, w=0.016, t=0.006):
    """A loop of webbing from a hand down to the crown of a bell."""
    a, b = A(a, float), A(b, float)

    def fn(P):
        best = None
        side = unit(np.cross(b - a, A([0.0, 0, 1.0]) + 0.01))
        for s in (1, -1):
            m = (a + b) / 2 + side * 0.026 * s
            for p, q in ((a, m), (m, b)):
                d = b - a
                ab = q - p
                h = np.clip(sum((P[i] - p[i]) * ab[i] for i in range(3)) / (ab @ ab), 0, 1)
                e = np.sqrt(sum((P[i] - p[i] - ab[i] * h) ** 2 for i in range(3))) - 0.0125
                best = e if best is None else np.minimum(best, e)
        return best
    return fn


def fan6():
    """A stout man with a big moustache, seated, a blanket over his knees and the largest cowbell of the valley in both hands."""
    g = Figure("Fan_6", False, body_swing(0.5, 1.3, 0.30))
    for s in (1, -1):
        g.leg((0.12 * s, 0.560, -0.15), (0.165 * s, 0.535, 0.170), (0.180 * s, 0.11, 0.170), (0.230 * s, 0, 0.345), (0.118, 0.095, 0.074), top=0.22)
    g.ell("hips", "coat", (0, 0.610, -0.170), (0.265, 0.160, 0.190), 0.04)
    g.ell("belly", "coat", (0, 0.790, -0.110), (0.258, 0.235, 0.220), 0.06)
    g.ell("chest", "coat", (0, 0.985, -0.150), (0.232, 0.180, 0.180), 0.07)
    g.cone("yoke", "coat", (0.135, 1.090, -0.165), (-0.135, 1.090, -0.165), 0.098, 0.098, 0.05)
    g.cone("rugL", "rug", (0.130, 0.590, -0.050), (0.165, 0.565, 0.165), 0.128, 0.112, 0.02)
    g.cone("rugR", "rug", (-0.130, 0.590, -0.050), (-0.165, 0.565, 0.165), 0.128, 0.112, 0.09)
    g.slab("rugfront", "rug", (0, 0.440, 0.248), (0.262, 0.165, 0.028), 0.026, 0.07, R=rotm("x", 0.05))
    g.arm("L", (0.205, 1.060, -0.155), (0.298, 0.865, 0.010), (0.160, 0.845, 0.205), (-0.85, 0.10, 0.30), (0.086, 0.072, 0.062), "coat", 1.20, thumb=(0, 1, 0.2), grip=0.8)
    g.arm("R", (-0.205, 1.060, -0.155), (-0.298, 0.865, 0.010), (-0.160, 0.855, 0.205), (0.85, 0.10, 0.30), (0.086, 0.072, 0.062), "coat", 1.20, thumb=(0, 1, 0.2), grip=0.8)
    g.cone("strapbar", "strap", (0.075, 0.895, 0.245), (-0.075, 0.900, 0.245), 0.020, 0.020, 0.0, arm=(0.95, 0.95))
    bell(g, (0, 0.868, 0.262), (0, -1, 0.10), (0, 0.1, 1), 1.42, arm=(0.9, 0.9))
    g.ring("collar", "fur", (0, 1.150, -0.150), 0.122, 0.108, 0.050, 0.010, 0.02, tilt=-0.10)
    g.ring("scarf", "scarf", (0, 1.185, -0.135), 0.094, 0.092, 0.034, 0.010, 0.006, tilt=-0.14)
    g.head((0, 1.310, -0.115), 0.120, 0.12, 0.03, nose=1.35, eyes="arc", mouth="none", brow=None)
    H = g.H
    for s in (1, -1):
        g.cone("tash", "tash", g.at(0.04 * s, -0.36, 1.12), g.at(0.50 * s, -0.46, 0.98), 0.032, 0.023, 0.010)
        g.cone("tash2", "tash", g.at(0.50 * s, -0.46, 0.98), g.at(0.86 * s, -0.24, 0.74), 0.023, 0.009, 0.008)
        g.cone("brow", "tash", g.at(0.15 * s, 0.20, 1.02), g.at(0.52 * s, 0.18, 0.86), 0.014, 0.010, 0.004)
        g.cone("side", "tash", g.at(0.92 * s, 0.10, 0.20), g.at(0.88 * s, -0.34, 0.26), 0.022, 0.016, 0.006)
    g.ell("cap", "felt", g.at(0, 1.06, -0.06), (0.143, 0.072, 0.147), 0.006, R=[H["s"], H["u"], H["f"]])
    g.ring("capband", "fur", g.at(0, 0.80, -0.03), 0.117, 0.121, 0.035, 0.020, 0.008, tilt=0.06)
    return g


def fan7():
    """A lad jumping for joy, both fists in the air: short hooded jacket, bobble cap, trousers tucked in tall socks."""
    g = Figure("Fan_7", True, body_swing(0.6, 1.6, 0.36))
    z = 0.18
    for s in (1, -1):
        g.leg((0.090 * s, 0.86, z), (0.112 * s, 0.48, z + 0.03), (0.120 * s, 0.10, z - 0.005), (0.165 * s, 0, z + 0.185), (0.098, 0.076, 0.060), top=0.20)
        g.cone("longsock", "sock", (0.118 * s, 0.16, z), (0.113 * s, 0.44, z + 0.026), 0.070, 0.080, 0.008, rib=True)
    g.ell("hips", "trousers", (0, 0.875, z), (0.172, 0.125, 0.140), 0.04)
    g.ell("trunk", "coat2", (0, 1.080, z), (0.196, 0.235, 0.158), 0.03)
    g.ell("chest", "coat2", (0, 1.225, z), (0.192, 0.165, 0.148), 0.05)
    g.ring("rib", "knit", (0, 0.900, z), 0.176, 0.142, 0.022, 0.020, 0.004, rib=True)
    g.arm("L", (0.165, 1.325, z), (0.330, 1.460, z + 0.030), (0.350, 1.680, z + 0.085), (0.10, 1.0, 0.15), (0.078, 0.066, 0.056), "coat2", 1.16, thumb=(-1, 0, 0.2), grip=1.0)
    g.arm("R", (-0.165, 1.325, z), (-0.325, 1.480, z + 0.015), (-0.325, 1.705, z + 0.055), (-0.06, 1.0, 0.15), (0.078, 0.066, 0.056), "coat2", 1.16, thumb=(1, 0, 0.2), grip=1.0)
    g.ell("hood", "coat2", (0, 1.385, z - 0.105), (0.150, 0.110, 0.085), 0.03)
    g.ring("hoodfur", "fur", (0, 1.405, z - 0.015), 0.128, 0.116, 0.040, 0.004, 0.012, tilt=-0.30)
    g.ring("scarf", "scarf", (0, 1.440, z + 0.012), 0.092, 0.090, 0.040, 0.010, 0.008, tilt=-0.12, roll=0.08)
    g.tail("tail", "scarf", [(0.050, 1.425, z + 0.118), (0.120, 1.31, z + 0.185), (0.165, 1.19, z + 0.215)], 0.046, 0.014, fringe=True)
    g.head((0, 1.565, z + 0.030), 0.112, -0.08, -0.18, nose=1.0, mouth="open", brow="#241812")
    H = g.H
    g.ell("cap", "knit2", g.at(0, 0.72, -0.12), (0.122, 0.118, 0.122), 0.006, R=[H["s"], H["u"], H["f"]], cutface=0.42)
    g.ring("turn", "knit2", g.at(0, 0.66, -0.05), 0.109, 0.112, 0.025, 0.024, 0.004, tilt=0.20, rib=True)
    g.ell("bobble", "sock", g.at(0, 1.92, -0.50), (0.056, 0.054, 0.056), 0.004)
    return g


def fan8():
    """A mother with a toddler on her lap, both wrapped in one thick blanket."""
    g = Figure("Fan_8", False, body_swing(0.5, 1.3, 0.30))
    for s in (1, -1):
        g.leg((0.10 * s, 0.560, -0.14), (0.125 * s, 0.535, 0.180), (0.135 * s, 0.11, 0.170), (0.165 * s, 0, 0.340), (0.105, 0.082, 0.064), top=0.24, boot="felt")
    g.ell("hips", "coat", (0, 0.590, -0.165), (0.210, 0.140, 0.170), 0.04)
    g.ell("trunk", "coat", (0, 0.830, -0.155), (0.188, 0.245, 0.150), 0.05)
    g.cone("yoke", "coat", (0.120, 1.045, -0.165), (-0.120, 1.045, -0.165), 0.085, 0.085, 0.05)
    # blanket round both
    g.ell("wrap", "rug2", (0, 0.780, -0.060), (0.268, 0.215, 0.215), 0.04)
    g.cone("lapL", "rug2", (0.110, 0.600, -0.060), (0.130, 0.570, 0.180), 0.128, 0.116, 0.05)
    g.cone("lapR", "rug2", (-0.110, 0.600, -0.060), (-0.130, 0.570, 0.180), 0.128, 0.116, 0.09)
    g.slab("lapfront", "rug2", (0, 0.440, 0.262), (0.245, 0.170, 0.030), 0.028, 0.07, R=rotm("x", 0.05))
    g.arm("L", (0.172, 1.000, -0.150), (0.268, 0.815, 0.000), (0.128, 0.770, 0.190), (-0.92, 0.05, 0.22), (0.072, 0.064, 0.055), "coat", 1.12, thumb=(0, 1, 0.2))
    g.arm("R", (-0.172, 1.000, -0.150), (-0.268, 0.810, 0.000), (-0.132, 0.735, 0.200), (0.92, 0.05, 0.22), (0.072, 0.064, 0.055), "coat", 1.12, thumb=(0, 1, 0.2))
    # the child
    c = A([0.020, 0.985, 0.075])
    g.ell("babybody", "babycoat", (0.018, 0.850, 0.055), (0.118, 0.140, 0.105), 0.01)
    g.ring("babyscarf", "scarf", (0.018, 0.922, 0.066), 0.066, 0.064, 0.026, 0.004, 0.006, tilt=-0.10)
    g.head(c, 0.082, 0.16, -0.05, nose=0.75, mouth="open", brow=None)
    H = g.H
    g.ell("babycap", "knit2", g.at(0, 0.60, -0.10), (0.096, 0.092, 0.096), 0.006, R=[H["s"], H["u"], H["f"]], cutface=0.55)
    g.ring("babyturn", "knit2", g.at(0, 0.60, -0.03), 0.084, 0.086, 0.018, 0.013, 0.004, tilt=0.17, rib=True)
    for s in (1, -1):
        g.ell("babyear", "sock", g.at(0.66 * s, 1.42, -0.10), (0.026, 0.026, 0.022), 0.006)
    g.grow = None                                              # the mother
    g.ring("scarf", "scarf", (0, 1.125, -0.140), 0.092, 0.090, 0.042, 0.014, 0.008, tilt=-0.10)
    g.head((-0.018, 1.268, -0.112), 0.110, 0.14, 0.20, nose=0.95, eyes="arc", brow="#33241a")
    H = g.H
    g.ell("hair", "hair2", g.at(0, 0.10, -0.16), (0.121, 0.140, 0.118), 0.006, R=[H["s"], H["u"], H["f"]], cutface=0.30)
    g.ell("hairlow", "hair2", g.at(0, -0.62, -0.62), (0.098, 0.075, 0.062), 0.03)
    g.ell("cap", "knit", g.at(0, 0.74, -0.16), (0.124, 0.114, 0.126), 0.004, R=[H["s"], H["u"], H["f"]], cutface=0.36)
    g.ring("turn", "knit", g.at(0, 0.62, -0.07), 0.112, 0.115, 0.025, 0.024, 0.004, tilt=0.17, rib=True)
    return g


FANS = [fan1, fan2, fan3, fan4, fan5, fan6, fan7, fan8]


# ------------------------------------------------------------------------------------------------- from parts to a surface

def folds(seed):
    """Slow creases in the cloth."""
    w1, w2 = Waves(seed, 0.16, 3, 9), Waves(seed + 1, 0.075, 3, 9)

    def f(P):
        X = np.stack(np.broadcast_arrays(P[0], P[1] * 0.42, P[2]), -1)
        return 0.0042 * w1(X) + 0.0016 * w2(X)
    return f


SOFT = {"coat", "coat2", "canvas", "hide", "trousers", "skirt", "shawl", "rug", "rug2", "jersey", "babycoat", "linen"}


TUFT = dict(fur=(0.0062, 0.034, 1.0), beard=(0.0055, 0.026, 2.6), tash=(0.0030, 0.020, 1.5), hair=(0.0035, 0.024, 2.6), hair2=(0.0035, 0.024, 2.6), sock=(0.0022, 0.022, 1.0))


def field(g, h=0.0115, seed=1):
    lo = np.min([p.lo for p in g.p], 0)
    hi = np.max([p.hi for p in g.p], 0)
    lo[1] = max(lo[1], -0.03)
    v = Vol(lo, hi, h, 0.2)
    f = folds(seed)
    for p in g.p:
        sl, P = v.box(p.lo, p.hi)
        d = np.asarray(p.f(P), np.float32)
        d = np.broadcast_to(d, tuple(s.stop - s.start for s in sl)).copy()
        if p.mat in TUFT:
            near = np.abs(d) < 0.03
            if near.any():
                a, sc, st = TUFT[p.mat]
                Q = np.stack([np.broadcast_to(q, d.shape)[near] for q in P], 1).astype(float) / [sc, sc * st, sc]
                d[near] -= a * (vnoise(Q, 5) + 0.55 * vnoise(Q * 2.1 + 7.3, 6))
        if p.mat in SOFT:
            near = np.abs(d) < 0.03
            if near.any():
                Q = [np.broadcast_to(q, d.shape)[near] for q in P]
                d[near] -= f(Q)
        v.D[sl] = smin(v.D[sl], d, p.k)
    P = v.box(lo, hi)[1]
    v.D = np.maximum(v.D, -P[1] + 0.0005).astype(np.float32)               # flat soles
    return v


def owner(g, X, only=None):
    """Which part each point belongs to. only: one flag per part."""
    P = (X[:, 0], X[:, 1], X[:, 2])
    best, own = np.full(len(X), 1e9), np.zeros(len(X), int)
    for i, p in enumerate(g.p):
        if only is not None and not only[i]:
            continue
        m = ((X > p.lo) & (X < p.hi)).all(1)
        if not m.any():
            continue
        d = np.full(len(X), 1e9)
        d[m] = np.broadcast_to(p.f([q[m] for q in P]), (int(m.sum()),))
        w = d < best - 1e-5
        best[w], own[w] = d[w], i
    return own, best


DYED = {"mitt", "scarf", "strap"}


def swings(g, X, own):
    """Red: how far a point goes along when they cheer."""
    R = np.clip(g.swing((X[:, 0], X[:, 1], X[:, 2])), 0, 1)
    for i, p in enumerate(g.p):
        m = own == i
        if p.arm is not None and m.any():
            a, b = p.arm
            raised = 1.0 if X[m, 1].mean() > 0.95 else 0.62
            if a == b:
                R[m] = a * raised
            else:
                u, t = p.uv([X[m, 0], X[m, 1], X[m, 2]])
                t = np.clip(t / max(np.percentile(t, 98), 1e-3), 0, 1)
                R[m] = np.maximum(R[m] * (1 - t), (a + (b - a) * t) * (raised if a > 0.5 else 0.5 + 0.5 * raised))
    return R
