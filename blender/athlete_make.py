"""Puts the athlete together: loads the pieces, paints them, adds the other body shape and writes the file.

    python athlete_make.py            paint and write
    python athlete_make.py quick      half size textures, for a fast look
    python athlete_make.py forms      only the shape keys anew
"""
import pickle
import sys
import time
import athlete_forms as FM
import athlete_paint as PT
from athlete_body import *

BODY_PARTS = ["head", "warmer", "jacket", "belt", "toggles", "trousers", "boots"]
HEADS = ["Head_You", "Head_Bruno"]
BUILT = os.path.join(WORK, "built.pkl")


def gather():
    parts = []
    for n in BODY_PARTS + ["mitts", "scarf"] + HEADS:
        parts += fetch(n)
    names = [p.name for p in parts]
    assert len(set(names)) == len(names), "two pieces share a name"
    return parts


def stitches(p):
    """Whole stitches on every chart of the mitt, with the star in the middle of the back of the hand. Third column: on the thumb."""
    H, k = p.attr["rest"], p.attr["knit"]
    ku = np.zeros((len(H), 3))
    M, _ = K.hand_axes("L")
    N = p.normals() @ M
    for c in np.unique(p.isl):
        m = p.isl == c
        w = np.maximum(p.P[m][:, 0] * 0 + 1, 1)
        thumb = H[m][:, 0].mean() > 0.060
        t = V(-0.0085, 0.118) if not thumb else V(0.084, 0.090)
        d = np.hypot(H[m][:, 0] - t[0], H[m][:, 1] - t[1])
        g = np.exp(-(d / 0.018)**2) + 1e-9
        o = (k[m] * g[:, None]).sum(0) / g.sum() - ((H[m][:, :2] * g[:, None]).sum(0) / g.sum() - t) * V(1, 1) * (np.sign(np.cov(k[m][:, 0], H[m][:, 0])[0, 1]), 1)
        q = k[m] - o
        ku[m, 0], ku[m, 1], ku[m, 2] = q[:, 0], q[:, 1] + 0.0047, thumb
    p.attr["ku"] = ku


def main(quick=False):
    t = time.time()
    parts = gather()
    for p in parts:
        if p.name == "mittL":
            stitches(p)
        if p.brush == "scarf_tail":
            p.info["len"] = float(p.attr["rest"][:, 0].max())
    PT.shade(parts, 24 if quick else 44)
    cl = [p for p in parts if p.mat in ("cloth", "glass")]
    dy = [p for p in parts if p.mat == "dye"]
    k = 2 if quick else 1
    tex = dict(cloth=PT.atlas(cl, 2048 // k, 10 // k), dye=PT.atlas(dy, 1024 // k, 8 // k))
    FM.shape(parts)
    for p in parts:
        p.high = None
        p.info.pop("ray", None)
    with open(BUILT, "wb") as f:
        pickle.dump(dict(parts=parts, tex=tex), f, protocol=4)
    print(f"painted in {time.time() - t:.1f} s", flush=True)


def forms():
    with open(BUILT, "rb") as f:
        b = pickle.load(f)
    FM.shape(b["parts"])
    with open(BUILT, "wb") as f:
        pickle.dump(b, f, protocol=4)


if __name__ == "__main__":
    forms() if "forms" in sys.argv else main("quick" in sys.argv)
