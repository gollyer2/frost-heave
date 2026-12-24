"""Puts the court together:  python court_build.py            writes public/models/court.glb"""
import os
import sys

os.environ.setdefault("NUMBA_NUM_THREADS", "6")
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from court_lib import WORK, MODELS
from court_glb import Glb, jpeg

PIECES = {}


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
        z = np.load(os.path.join(WORK, "timber.npz"))
        r = small(z["R"].astype(float), 2) / 255
        orm = np.stack([np.ones_like(r), r, np.zeros_like(r)], -1)
        g.material("timber", pbrMetallicRoughness=dict(baseColorTexture=dict(index=g.image(jpeg(z["C"], q), "timber")), metallicFactor=0.0, roughnessFactor=1.0,
                                                       metallicRoughnessTexture=dict(index=g.image(jpeg(orm, 80, False), "timber_rough"))),
                   normalTexture=dict(index=g.image(jpeg(z["N"], q), "timber_normal"), scale=1.0))
    if "snow" in need:
        from court_snowtile import tile
        c, n = tile()
        g.material("snow", pbrMetallicRoughness=dict(baseColorTexture=dict(index=g.image(jpeg(c, 88), "snow")), metallicFactor=0.0, roughnessFactor=0.92),
                   normalTexture=dict(index=g.image(jpeg(n, 84), "snow_normal"), scale=0.6))
    cloth_materials(g, need)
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
        g.material("plate", pbrMetallicRoughness=dict(baseColorTexture=dict(index=g.image(jpeg(c, 88), "plate")), metallicFactor=0.0, roughnessFactor=0.86),
                   normalTexture=dict(index=g.image(jpeg(n, 84), "plate_normal"), scale=0.8))


def board_piece(g, name):
    import court_wood as W
    p = W.scoreboard()
    k = g.node(name, [(m, V, N, U, C, T) for m in p.d for V, N, U, C, T in [p.get(m)]])
    q = W.plate().get("plate")
    for n, (x, y) in W.PLATES.items():
        g.node(n, [("plate", q[0], q[1], q[2], None, q[4])], parent=k, at=(x, y, W.PLATE_Z))
    return dict(p.tris(), plate=len(q[4]) * 5)


def ice_material(g, q=86):
    z = np.load(os.path.join(WORK, "ice.npz"))
    r = small(z["R"].astype(float), 2) / 255
    orm = np.stack([np.ones_like(r), r, np.zeros_like(r)], -1)
    c = g.image(jpeg(z["C"], q), "ice")
    g.material("ice", pbrMetallicRoughness=dict(baseColorTexture=dict(index=c), metallicFactor=0.0, roughnessFactor=1.0, metallicRoughnessTexture=dict(index=g.image(jpeg(orm, 80, False), "ice_rough"))),
               normalTexture=dict(index=g.image(jpeg(z["N"], 84), "ice_normal"), scale=1.0), emissiveTexture=dict(index=c), emissiveFactor=[0.10, 0.15, 0.18], alphaMode="BLEND")


def ice_piece(fn):
    def f(g, name):
        import court_wall as W
        p, ice = getattr(W, fn)()
        prims = [(m, V, N, U, C, T) for m in p.d for V, N, U, C, T in [p.get(m)]]
        g.node(name, prims + [("ice", *ice)])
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
PIECES["IceEnd"] = (("timber", "snow", "ice"), ice_piece("end_pile"))
PIECES["Mast"] = (("timber", "snow", "glow"), wood_piece("mast", lambda W: dict(pennant=W.PENNANT_AT, lantern=(0.0, W.ARM_Y - 0.42, W.HANG_Z), rope=W.ROPE_Y)))
PIECES["Rope"] = (("timber", "glow"), wood_piece("rope"))
PIECES["Pennant"] = (("dye",), wood_piece("pennant"))
PIECES["Board"] = (("timber", "snow", "plate"), board_piece)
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
