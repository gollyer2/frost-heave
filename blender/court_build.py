"""Puts the court together:  python court_build.py            writes public/models/court.glb"""
import os
import subprocess
import sys

os.environ.setdefault("NUMBA_NUM_THREADS", "6")
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from court_lib import WORK, MODELS
from court_glb import Glb, jpeg

PIECES = {}


def made(name):
    """What court_timber.py, court_ice.py and court_peaks.py have worked out; does it now if it is missing."""
    path = os.path.join(WORK, name + ".npz")
    if not os.path.exists(path):
        os.makedirs(WORK, exist_ok=True)
        subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "court_%s.py" % name)], check=True)
    return np.load(path)


def piece(name):
    def f(fn):
        PIECES[name] = fn
        return fn
    return f


def small(a, k):
    h, w = a.shape[0] // k, a.shape[1] // k
    return a.reshape(h, k, w, k, -1).mean((1, 3)).squeeze()


def materials(g, need, q=86):
    if "timber" in need:
        z = made("timber")
        r = small(z["R"].astype(float), 2) / 255
        orm = np.stack([np.ones_like(r), r, np.zeros_like(r)], -1)
        g.material("timber", pbrMetallicRoughness=dict(baseColorFactor=[0.62, 0.63, 0.68, 1.0], baseColorTexture=dict(index=g.image(jpeg(z["C"], q), "timber")), metallicFactor=0.0, roughnessFactor=1.0,
                                                       metallicRoughnessTexture=dict(index=g.image(jpeg(orm, 80, False), "timber_rough"))),
                   normalTexture=dict(index=g.image(jpeg(z["N"], 79), "timber_normal"), scale=1.0))
    if "snow" in need:
        from court_snowtile import tile
        c, n = tile()
        g.material("snow", pbrMetallicRoughness=dict(baseColorTexture=dict(index=g.image(jpeg(c, 88), "snow")), metallicFactor=0.0, roughnessFactor=0.92),
                   normalTexture=dict(index=g.image(jpeg(n, 84), "snow_normal"), scale=0.6))
    cloth_materials(g, need)
    land_materials(g, need)
    if "ice" in need:
        ice_material(g, q)
    if "glow" in need:
        g.material("glow", pbrMetallicRoughness=dict(baseColorFactor=[1.0, 0.80, 0.55, 1.0], metallicFactor=0.0, roughnessFactor=0.35), emissiveFactor=[0.95, 0.52, 0.20])


def cloth_materials(g, need):
    import court_wood as W
    if "dye" in need:
        c, n = W.pennant_picture()
        g.material("dye", pbrMetallicRoughness=dict(baseColorTexture=dict(index=g.image(jpeg(c, 86), "pennant")), metallicFactor=0.0, roughnessFactor=0.95),
                   normalTexture=dict(index=g.image(jpeg(n, 82), "pennant_normal"), scale=0.8), doubleSided=True)
    if "plate" in need:
        c, n = W.plate_picture()
        k = g.image(jpeg(c, 88), "plate")
        g.material("plate", pbrMetallicRoughness=dict(baseColorTexture=dict(index=k), metallicFactor=0.0, roughnessFactor=0.86),
                   normalTexture=dict(index=g.image(jpeg(n, 84), "plate_normal"), scale=0.8), emissiveTexture=dict(index=k), emissiveFactor=[0.30, 0.24, 0.16])   # the two lanterns under the eaves


def land_materials(g, need):
    import court_trees as W
    if "pine" in need:
        c, n = W.pine_picture()
        g.material("pine", pbrMetallicRoughness=dict(baseColorTexture=dict(index=g.image(jpeg(c, 86), "pine")), metallicFactor=0.0, roughnessFactor=0.9),
                   normalTexture=dict(index=g.image(jpeg(n, 80), "pine_normal"), scale=0.8), doubleSided=True)
    if "rock" in need:
        c, n = W.rock_picture()
        g.material("rock", pbrMetallicRoughness=dict(baseColorTexture=dict(index=g.image(jpeg(c, 84), "rock")), metallicFactor=0.0, roughnessFactor=0.88),
                   normalTexture=dict(index=g.image(jpeg(n, 80), "rock_normal"), scale=0.8))


def land_piece(make):
    def f(g, name):
        import court_trees as W
        p = make(W, name)
        g.node(name, [(m, V, N, U, C, T) for m in p.d for V, N, U, C, T in [p.get(m)]])
        return p.tris()
    return f


def peaks_piece(g, name):
    z = made("peaks")
    g.material("peaks", pbrMetallicRoughness=dict(baseColorFactor=[0.80, 0.81, 0.84, 1.0], baseColorTexture=dict(index=g.image(jpeg(z["C"], 80), "peaks")), metallicFactor=0.0, roughnessFactor=1.0),
               normalTexture=dict(index=g.image(jpeg(z["M"], 74), "peaks_normal"), scale=1.0))
    g.node(name, [("peaks", z["V"], z["N"], z["U"], None, z["T"])], extras=dict(fog=False))   # the haze is in the picture
    return dict(peaks=len(z["T"]))


def board_piece(g, name):
    import court_wood as W
    p = W.scoreboard()
    k = g.node(name, [(m, V, N, U, C, T) for m in p.d for V, N, U, C, T in [p.get(m)]])
    q = W.plate().get("plate")
    for n, (x, y) in W.PLATES.items():
        g.node(n, [("plate", q[0], q[1], q[2], None, q[4])], parent=k, at=(x, y, W.PLATE_Z))
    return dict(p.tris(), plate=len(q[4]) * 5)


def ice_material(g, q=86):
    z = made("ice")
    r = small(z["R"].astype(float), 2) / 255
    orm = np.stack([np.ones_like(r), r, np.zeros_like(r)], -1)
    c, o, n = g.image(jpeg(z["C"], q), "ice"), g.image(jpeg(orm, 80, False), "ice_rough"), g.image(jpeg(z["N"], 84), "ice_normal")
    look = lambda: dict(pbrMetallicRoughness=dict(baseColorFactor=[0.42, 0.50, 0.57, 1.0], baseColorTexture=dict(index=c), metallicFactor=0.0, roughnessFactor=1.0, metallicRoughnessTexture=dict(index=o)),
                        normalTexture=dict(index=n, scale=1.0), emissiveTexture=dict(index=c), emissiveFactor=[0.05, 0.08, 0.10])
    g.material("ice", **look(), alphaMode="BLEND")            # see-through; how much is in the vertex colours
    g.material("ice_solid", "ice", **look())                  # the piers: they hide the teeth of the last length


def ice_piece(fn, mat="ice"):
    def f(g, name):
        import court_wall as W
        p, ice = getattr(W, fn)()
        prims = [(m, V, N, U, C, T) for m in p.d for V, N, U, C, T in [p.get(m)]]
        g.node(name, prims + [(mat, *ice)])
        return dict(p.tris(), ice=len(ice[4]))
    return f


def wood_piece(fn, extras=None):
    def f(g, name):
        import court_wood as W
        p = getattr(W, fn)()
        prims = [(m, V, N, U, C, T) for m in p.d for V, N, U, C, T in [p.get(m)]]
        g.node(name, prims, extras=extras(W) if extras else None)
        return p.tris()
    return f


PIECES["IceWall"] = (("timber", "snow", "ice"), ice_piece("wall_pile"))
PIECES["IceEnd"] = (("timber", "snow", "ice"), ice_piece("end_pile", "ice_solid"))
PIECES["Mast"] = (("timber", "snow", "glow"), wood_piece("mast", lambda W: dict(pennant=W.PENNANT_AT, lantern=(0.0, W.ARM_Y - 0.42, W.HANG_Z), rope=W.ROPE_Y)))
PIECES["Rope"] = (("timber", "glow"), wood_piece("rope"))
PIECES["Pennant"] = (("dye",), wood_piece("pennant"))
PIECES["Board"] = (("timber", "snow", "plate", "glow"), board_piece)
for n_, k_, s_ in (("Pine_1", "slim", 1250), ("Pine_2", "broad", 1500), ("Pine_3", "bent", 1200)):
    PIECES[n_] = (("pine", "snow"), land_piece(lambda W, name, k_=k_, s_=s_: W.pine(getattr(W, k_)(), s_)))
for n_ in ("Rock_1", "Rock_2"):
    PIECES[n_] = (("rock", "snow"), land_piece(lambda W, name: W.rock(name)))
PIECES["Peaks"] = (("peaks",), peaks_piece)
PIECES["Stand"] = (("timber", "snow"), wood_piece("stand", lambda W: dict(rows=W.rows())))


def write(path, names=None):
    names = [n for n in PIECES if not names or n in names]
    need = {m for n in names for m in PIECES[n][0]}
    g = Glb()
    materials(g, need)
    rep = {}
    for n in names:
        rep[n] = PIECES[n][1](g, n)
    size = g.save(path)
    return rep, "%.2f MB" % (size / 1e6)


if __name__ == "__main__":
    print(write(os.path.join(MODELS, "court.glb"), sys.argv[1:]))
