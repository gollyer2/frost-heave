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

for _n in ("athlete_oda", "athlete_pim", "athlete_sanna", "athlete_magnus"):     # everybody brings the painters for what only they wear
    if os.path.exists(os.path.join(HERE, _n + ".py")):
        PT.PAINT.update(__import__(_n).PAINT)

BODY_PARTS = ["neck", "jacket", "belt", "toggles", "trousers", "boots"]
HEADS = [n for n in ("Head_You", "Head_Bruno", "Head_Sanna", "Head_Pim", "Head_Magnus", "Head_Oda", "Extra_Oda") if os.path.exists(os.path.join(WORK, f"part_{n}.pkl"))]
BUILT = os.path.join(WORK, "built.pkl")


def gather():
    parts = []
    for n in BODY_PARTS + ["mitts", "scarf"] + HEADS:
        parts += fetch(n)
    names = [p.name for p in parts]
    assert len(set(names)) == len(names), "two pieces share a name"
    return parts


def compact(p, m):
    """Leave out triangles, and the points nobody needs any more."""
    use, inv = np.unique(p.T[m], return_inverse=True)
    n = len(p.P)
    p.T = inv.reshape(-1, 3)
    for a in ("P", "uv", "isl", "N", "W", "st"):
        v = getattr(p, a, None)
        if v is not None and len(v) == n:
            setattr(p, a, v[use])
    p.attr = {k: v[use] if len(v) == n else v for k, v in p.attr.items()}
    p.morph = {k: v[use] for k, v in p.morph.items()}


def unseen(parts):
    """Skin that a cap or a collar covers for good is left out. Heads that share a drawing keep it whole until it is painted."""
    seen = {}
    for p in parts:
        if not p.info.get("hide"):
            continue
        P, T, b = [], [], 0
        for q in parts:
            if q.node == p.node and q is not p:
                P.append(q.P), T.append(q.T + b)
                b += len(q.P)
        ray = Rays(np.concatenate(P), np.concatenate(T))
        X, N = p.P[p.T], p.normals()[p.T]
        s = np.zeros(len(p.T), bool)
        for w in ((1 / 3, 1 / 3, 1 / 3), (0.86, 0.07, 0.07), (0.07, 0.86, 0.07), (0.07, 0.07, 0.86)):
            w = np.array(w)[None, :, None]
            n = unit((N * w).sum(1))
            s |= ray.open((X * w).sum(1) + n * 0.0006, n, rays=64, reach=1e5)[:, 0] > 0.009      # with this reach only rays that get away count
        at = np.unique(np.round(p.P / 2e-5).astype(np.int64), axis=0, return_inverse=True)[1].ravel()
        k = np.zeros(at.max() + 1, bool)
        k[at[p.T[s]]] = True                              # and one ring more
        seen[p.name] = k[at[p.T]].any(1)
    own = {}
    for p in parts:
        if p.name in seen:
            own.setdefault(p.share or p.name, []).append(p)
    after = []
    for ps in own.values():
        m = np.any([seen[p.name] for p in ps], 0)
        for p in ps:
            after.append((p, seen[p.name][m]))
            print(f"{p.name}: {int(seen[p.name].sum())} of {len(m)} triangles can be seen")
            compact(p, m)
    return after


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
    later = unseen(parts)
    PT.shade(parts, 24 if quick else 44)
    for p in parts:                                       # body and heads have a picture each
        if p.mat == "cloth" and p.node.startswith(("Head", "Extra")):
            p.mat = "cloth2"
    k = 2 if quick else 1
    pick = lambda *m: [p for p in parts if p.mat in m]
    tex = dict(cloth=PT.atlas(pick("cloth"), 2048 // k, 10 // k), cloth2=PT.atlas(pick("cloth2", "glass"), 2048 // k, 10 // k), dye=PT.atlas(pick("dye"), 1024 // k, 8 // k))
    for p, m in later:
        compact(p, m)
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
