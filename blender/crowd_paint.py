"""Wool, fur, faces: colour and relief for the people on the stand, worked out point by point on the sculpture."""
import math
import os
import sys

os.environ.setdefault("NUMBA_NUM_THREADS", "6")
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from court_lib import unit, sstep
from court_fast import vnoise

H = lambda s: np.array([int(s[i:i + 2], 16) / 255 for i in (1, 3, 5)])
LOOK = [
    dict(hide="#8b6d50", fur="#d3c6ad", beard="#bdb4a6", trousers="#4b4540", felt="#5f574d", leather="#4a3424", skin="#d39a7c", sock="#cfc3ac"),
    dict(coat="#6d655b", skirt="#4d443d", shawl="#b4a58b", shawl2="#5f4f40", linen="#d8cdb8", linen2="#6f6152", beard="#d6d1c8", leather="#3c2e25", metal="#a89c86", skin="#dcab8c", sock="#c9bca3"),
    dict(coat="#94866f", knit="#ddd2bd", knit2="#6b5a49", sock="#e4dac6", leather="#5b3f2a", skin="#e2b092"),
    dict(canvas="#454955", knit="#8a7f70", knit2="#d5c9b2", trousers="#5a524a", leather="#6a4a30", metal="#a39a8a", glass="#1e2a36", skin="#bd8662", sock="#c2b59c"),
    dict(jersey="#d6cab2", jersey2="#5b4b3d", trousers="#4c505a", hair="#7a5233", knit="#e6dcc8", knit2="#6a5848", felt="#887a68", metal="#8a7d6b", skin="#dfab8b", sock="#cfc3ac"),
    dict(coat="#5d5146", fur="#8a7a66", rug="#c9bb9e", rug2="#5a4b3d", felt="#4a4038", tash="#ddd7cb", trousers="#48423c", leather="#4b3625", metal="#7d7262", skin="#d49879", sock="#b9ab93"),
    dict(coat2="#7b7d85", knit="#c6baa2", knit2="#d9ceb9", dark="#55493e", trousers="#514941", sock="#ddd2bd", leather="#5b412c", fur="#c4b69e", skin="#8a5c43"),
    dict(coat="#83786a", rug2="#a6977e", rugline="#ded3be", hair2="#3d2d23", knit="#cbbfa8", knit2="#e6dcc8", dark="#6d5d4d", babycoat="#b5a78e", trousers="#4d4640", leather="#4a3424", felt="#6b6155", skin="#d9a586", sock="#ddd2bd"),
]
M_DYED = ("mitt", "scarf", "strap")
DYE = np.array([0.90, 0.885, 0.86])                           # undyed ground of everything that takes a colour


def frac(x):
    return x - np.floor(x)


def stitch(u, v, pu=0.024, pv=0.018):
    """Chunky knitting: columns of small V."""
    a = np.abs(frac(u / pu) * 2 - 1)
    return np.abs(np.sin(math.pi * (v / pv + a * 0.75))) * (0.35 + 0.65 * np.sin(math.pi * np.clip(a, 0, 1)) ** 0.7)


def rib(u, p=0.021):
    return np.abs(np.sin(math.pi * u / p))


def motif(u, v, k):
    """Bands of an old pattern: 1 where the dark wool runs. v from the lower edge of the band."""
    if k == 0:                                                # teeth
        a = np.abs(frac(u / 0.040) * 2 - 1)
        return (v > 0) & (v < 0.030 * a + 0.006)
    if k == 1:                                                # lozenges between two lines
        a = np.abs(frac(u / 0.052) * 2 - 1)
        d = a + np.abs(v - 0.031) / 0.026
        return ((np.abs(v - 0.031) < 0.026) & (d < 1.0) & (d > 0.42)) | (np.abs(v + 0.006) < 0.005) | (np.abs(v - 0.068) < 0.005)
    a = frac(u / 0.030)                                       # dashes
    return (np.abs(v) < 0.007) & (a < 0.55)


def world(X, zc, r=0.17):
    return np.arctan2(X[:, 0], X[:, 2] - zc) * r, X[:, 1]


def paint(gi, g, own, X, N):
    """Colour 0..1 (sRGB) and relief in metres for points X with normals N on figure number gi."""
    L = {k: H(v) for k, v in LOOK[gi].items()}
    C = np.zeros((len(X), 3))
    Z = np.zeros(len(X))
    big = vnoise(X * [7.0, 5.0, 7.0], 11)
    mid = vnoise(X * 26.0, 12)
    fine = vnoise(X * 120.0, 13)
    zc = 0.18 if g.stands else -0.14
    wu, wv = world(X, zc)
    for i, p in enumerate(g.p):
        m = own == i
        if not m.any():
            continue
        x = X[m]
        u, v = (np.broadcast_to(q, (len(x),)) for q in p.uv([x[:, 0], x[:, 1], x[:, 2]]))
        b, d, f = big[m], mid[m], fine[m]
        t = p.mat
        if t not in L and t not in M_DYED:
            raise KeyError("no colour for %s on %s" % (t, g.name))
        c = L.get(t, DYE)
        c = np.tile(c, (len(x), 1))
        z = np.zeros(len(x))
        if t in ("mitt", "scarf"):
            c = np.tile(DYE, (len(x), 1))
            if p.kw.get("rib"):
                z = rib(u, 0.019) * 0.0034
            else:
                z = stitch(u, v) * 0.0030
            c *= (0.80 + 0.20 * z / 0.0032)[:, None]
            if p.kw.get("fringe"):                            # stripes and loose ends at the tail of the scarf
                yb = x[:, 1] - x[:, 1].min()
                e = X[np.isin(own, [j for j, q in enumerate(g.p) if q.name.startswith(p.name[:4]) and q.kw.get("fringe")]), 1]
                yb = x[:, 1] - e.min()
                c *= np.where((np.abs(yb - 0.115) < 0.011) | (np.abs(yb - 0.082) < 0.011), 0.52, 1.0)[:, None]
                q = (yb < 0.050)
                a = np.abs(np.sin(math.pi * u / 0.016))
                c *= np.where(q, 0.55 + 0.45 * a, 1.0)[:, None]
                z = np.where(q, a * 0.005, z)
        elif t == "strap":
            c = np.tile(DYE, (len(x), 1)) * (0.86 + 0.14 * np.sin(v * 700))[:, None]
        elif t in ("knit", "knit2", "sock"):
            if p.kw.get("rib"):
                z = rib(u, 0.020) * 0.0036
                c *= (0.76 + 0.24 * z / 0.0036)[:, None]
            else:
                z = stitch(u, v) * 0.0028
                c *= (0.84 + 0.16 * z / 0.0028)[:, None]
                if t != "sock" and p.name in ("cap", "cone", "capt", "babycap"):
                    y = sum((x[:, k] - g.heads[p.kw.get("hd", 0)]["c"][k]) * g.heads[p.kw.get("hd", 0)]["u"][k] for k in range(3))
                    a = np.arctan2(*(sum((x[:, k] - g.heads[p.kw.get("hd", 0)]["c"][k]) * g.heads[p.kw.get("hd", 0)][q][k] for k in range(3)) for q in "sf")) * 0.12
                    r = g.heads[p.kw.get("hd", 0)]["r"]
                    dk = L.get("knit2" if t == "knit" else "dark", c[0] * 0.5)
                    w = motif(a, y - r * 0.80, 1) | motif(a, y - r * 1.62, 0)
                    c = np.where(w[:, None], dk * (0.86 + 0.14 * z / 0.0028)[:, None], c)
            if t == "sock" and p.kw.get("rib"):
                w = np.abs(v - 0.21) < 0.016
                c = np.where(w[:, None], c * 0.45, c)
        elif t == "jersey":
            if p.arm is None:
                u, v = wu[m], wv[m]
                bands = [(0.895, 1), (0.990, 0), (0.860, 2), (1.045, 2), (0.755, 2), (0.700, 2)]
            else:
                bands = [(0.070, 1), (0.165, 0), (0.040, 2)] if p.name.startswith("fore") else [(0.10, 2), (0.15, 2)]
            z = (rib(u, 0.019) if p.kw.get("rib") else stitch(u, v, 0.022, 0.016)) * 0.0026
            w = np.zeros(len(x), bool)
            if not p.kw.get("rib"):
                for y0, k in bands:
                    w |= motif(u, v - y0, k)
            c = np.where(w[:, None], L["jersey2"], c) * (0.82 + 0.18 * z / 0.0026)[:, None]
        elif t in ("shawl", "rug", "rug2"):
            u, v = wu[m] * 1.25, wv[m] + x[:, 2] * (0.55 if t != "shawl" else 0.15)
            ln = L.get({"shawl": "shawl2", "rug": "rug2", "rug2": "rugline"}[t])
            if t == "rug":                                    # stripes across the knees
                s = frac(v / 0.150)
                k = (np.abs(s - 0.5) < 0.17) * 0.92 + (np.abs(s - 0.18) < 0.03) * 0.8 + (np.abs(s - 0.82) < 0.03) * 0.8
            else:                                             # a broad check
                q = lambda a, w: (np.abs(frac(a) - 0.5) < w) * 1.0
                k = 0.42 * q(u / 0.135, 0.22) + 0.42 * q(v / 0.135, 0.22) + 0.35 * q(u / 0.135 + 0.5, 0.035) + 0.35 * q(v / 0.135 + 0.5, 0.035)
            c = c + (ln - c) * np.clip(k, 0, 1)[:, None]
            z = (np.sin((u + v) * 900) * 0.5 + 0.5) * 0.0010
        elif t in ("coat", "coat2", "canvas", "trousers", "skirt", "babycoat", "felt", "linen", "hide"):
            if p.arm is None and t != "felt":
                u, v = wu[m], wv[m]
            z = 0.0005 * f
            if t in ("coat", "coat2", "babycoat") and p.arm is None:       # front edge, buttons of horn
                front = N[m, 2] > 0.2
                s = np.abs(x[:, 0] - 0.018)
                if p.name in ("trunk", "chest", "belly", "babybody"):
                    e = front & (s < 0.0045)
                    c = np.where(e[:, None], c * 0.45, c)
                    z = z - e * 0.004
                    by = frac(x[:, 1] / 0.115) - 0.5
                    bd = np.hypot(x[:, 0] + 0.016, by * 0.115)
                    bt = front & (bd < 0.0155)
                    c = np.where(bt[:, None], H("#d9cbb0") * (0.75 + 0.25 * np.clip(bd / 0.013, 0, 1) ** 2)[:, None], c)
                    z = np.where(bt, 0.006, z)
            if t == "hide":                                   # sewn skins
                sm = np.minimum(np.abs(frac(u / 0.30 + 0.27) - 0.5) * 0.30, 1)
                c = c * (1 - 0.42 * np.exp(-(sm / 0.0045) ** 2))[:, None] * (1 + 0.10 * d + 0.06 * f)[:, None]
                z = z - 0.004 * np.exp(-(sm / 0.006) ** 2)
            if t == "skirt":
                w = motif(np.arctan2(x[:, 0], x[:, 2] - 0.15) * 0.22, x[:, 1] - 0.165, 1)
                c = np.where(w[:, None], c + (H("#a89a84") - c) * 0.75, c)
            if t == "linen":
                a, e = frac(wu[m] / 0.034) - 0.5, frac((wv[m] - x[:, 2] * 0.4) / 0.034) - 0.5
                c = np.where((np.hypot(a, e) < 0.17)[:, None], L["linen2"], c)
            if t == "canvas":
                sm = np.abs(x[:, 0] - 0.030)
                e = (N[m, 2] > 0.25) & (p.arm is None)
                c = c * (1 - 0.35 * np.exp(-(sm / 0.0040) ** 2) * e)[:, None]
                by = frac(x[:, 1] / 0.135) - 0.5
                bd = np.hypot(np.abs(x[:, 0] - 0.0) - 0.062, by * 0.135)
                bt = e & (bd < 0.0145) & (x[:, 1] > 0.75)
                c = np.where(bt[:, None], H("#c9b48e"), c)
                z = np.where(bt, 0.006, z)
            if t == "felt" and p.name in ("shaft", "foot"):
                c = c * (1 + 0.09 * d)[:, None]
        elif t in ("fur", "beard", "tash", "hair", "hair2"):
            if t == "fur":
                s = vnoise(x * 62.0, 21) * 0.6 + vnoise(x * 140.0, 22) * 0.4
            else:
                a = v if t != "hair" or p.name != "braid" else v
                s = vnoise(np.stack([u * 210, a * 26 + b * 2, u * 0], 1), 23) * 0.7 + vnoise(np.stack([u * 95, a * 14, u * 0 + 3], 1), 24) * 0.5
            c = c * (0.93 + 0.21 * s)[:, None]
            z = 0.0024 * s
        elif t == "leather":
            c = c * (1 + 0.16 * d + 0.08 * f)[:, None]
            if p.name == "foot":
                c = np.where((x[:, 1] < 0.024)[:, None], c * 0.45, c)
                z = np.where(x[:, 1] < 0.024, 0.002, 0)
            if p.name == "shaft":                             # laces
                q = (np.abs(frac(v / 0.034) - 0.5) < 0.13) & (N[m, 2] > 0.45)
                c = np.where(q[:, None], H("#b5a688"), c)
                z = np.where(q, 0.003, 0)
        elif t == "metal":
            c = c * (1 + 0.20 * d + 0.10 * f)[:, None]
            if p.name == "bell":
                c = c * (0.80 + 0.35 * sstep(0.0, 0.15, v))[:, None]
                z = 0.0012 * d
            if p.name == "lip":
                c = c * 1.35
        elif t == "glass":
            y = (x[:, 1] - x[:, 1].min()) / max(np.ptp(x[:, 1]), 1e-6)
            c = c * (0.7 + 0.9 * y ** 2)[:, None] + (H("#9fb8cc") * np.exp(-((y - 0.72) / 0.10) ** 2)[:, None]) * 0.42
        elif t == "skin":
            c = face(g, p, x, c, L)
        if t not in ("skin", "glass", "metal"):               # wear and weather in broad shapes
            c = c * (1 + 0.075 * b + 0.045 * d + 0.030 * f)[:, None]
        C[m], Z[m] = np.clip(c * p.tone, 0, 1), z
    return C, Z


def face(g, p, x, c, L):
    """Skin with cold cheeks; eyes and a mouth as few soft strokes."""
    best = np.argmin([np.linalg.norm(p.lo + p.hi - 2 * q["c"]) for q in g.heads])
    q = g.heads[best]
    d = (x - q["c"]) / q["r"]
    a, y, z = d @ q["s"], d @ q["u"], d @ q["f"]
    front = sstep(0.15, 0.45, z)
    blush = np.exp(-(((np.abs(a) - 0.46) / 0.27) ** 2 + ((y + 0.26) / 0.24) ** 2)) + 0.85 * np.exp(-((a / 0.20) ** 2 + ((y + 0.12) / 0.20) ** 2)) * (z > 0.95)
    c = c + (c * [1.03, 0.74, 0.70] - c) * (np.clip(blush, 0, 1) * front * 0.62)[:, None]
    c = c * (1 - 0.16 * np.exp(-(((np.abs(a) - 0.36) / 0.20) ** 2 + ((y - 0.10) / 0.16) ** 2)) * front)[:, None]
    ink = H("#2a1d18")
    ax = np.abs(a) - 0.37
    if q["eyes"] == "dot":
        k = np.hypot(ax / 0.095, (y - 0.10) / 0.128)
        c = c + (ink - c) * ((1 - sstep(0.80, 1.12, k)) * front)[:, None]
        c = c + (0.95 - c) * ((1 - sstep(0.6, 1.2, np.hypot((a - np.sign(a) * 0.37 + 0.03) / 0.030, (y - 0.135) / 0.034))) * front)[:, None]
    elif q["eyes"] == "arc":                                  # screwed up with laughter
        k = np.abs(y - 0.13 + 3.2 * ax ** 2) / 0.040
        c = c + (ink - c) * ((1 - sstep(0.6, 1.2, k)) * (np.abs(ax) < 0.165) * front)[:, None]
    if q["brow"]:
        k = np.abs(y - 0.36 + 1.6 * (ax + 0.02) ** 2) / 0.045
        c = c + (H(q["brow"]) - c) * (0.85 * (1 - sstep(0.6, 1.25, k)) * (np.abs(ax) < 0.20) * front)[:, None]
    if q["mouth"] == "smile":
        k = np.abs(y + 0.60 - 1.5 * a ** 2) / 0.036
        c = c + (ink * 1.4 - c) * (0.85 * (1 - sstep(0.5, 1.2, k)) * (np.abs(a) < 0.27) * front)[:, None]
    elif q["mouth"] == "open":
        top = y + 0.485 - 0.62 * a ** 2                       # laughing: straight above, round below, corners up
        w = np.maximum(np.hypot(a / 0.300, (y + 0.485) / 0.270), 1 + top / 0.12)
        c = c + (H("#4a2422") - c) * ((1 - sstep(0.86, 1.10, w)) * front)[:, None]
        k = (np.abs(a) < 0) & (np.abs(y + 0.575) < 0.030)
        c = np.where((k & (front > 0.5))[:, None], H("#ece4d8"), c)
    return c
