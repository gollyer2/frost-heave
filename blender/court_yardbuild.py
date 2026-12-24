"""Puts the farmyard together:  python court_yardbuild.py            writes public/models/yard.glb"""
import io
import os
import subprocess
import sys

os.environ.setdefault("NUMBA_NUM_THREADS", "6")
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from court_lib import WORK, MODELS
from court_glb import Glb, jpeg

HERE = os.path.dirname(os.path.abspath(__file__))


def made(name, script):
    """The painted pictures; paints them now if they are missing."""
    path = os.path.join(WORK, name + ".npz")
    if not os.path.exists(path):
        os.makedirs(WORK, exist_ok=True)
        subprocess.run([sys.executable, os.path.join(HERE, script)], check=True)
    return np.load(path)


def picture(g, a, name, q=86, full=True, png=False):
    if not png:
        return g.image(jpeg(a, q, full), name)
    b = io.BytesIO()
    Image.fromarray(a).save(b, "PNG", optimize=True)
    k = g.image(b.getvalue(), name)
    g.j["images"][-1]["mimeType"] = "image/png"
    return k


def materials(g, need):
    z = made("yardpaint", "court_yardpaint.py")
    r = z["R"].astype(float).reshape(512, 2, 512, 2).mean((1, 3)) / 255
    orm = np.stack([np.ones_like(r), r, np.zeros_like(r)], -1)
    sheet = picture(g, z["C"], "yard", 87)
    g.material("timber", pbrMetallicRoughness=dict(baseColorFactor=[0.62, 0.63, 0.68, 1.0], baseColorTexture=dict(index=sheet), metallicFactor=0.0, roughnessFactor=1.0,
                                                   metallicRoughnessTexture=dict(index=picture(g, orm, "yard_rough", 78, False))),
               normalTexture=dict(index=picture(g, z["N"], "yard_normal", 77), scale=1.0))
    from court_snowtile import tile
    c, n = tile()
    g.material("snow", pbrMetallicRoughness=dict(baseColorTexture=dict(index=picture(g, c, "snow", 86)), metallicFactor=0.0, roughnessFactor=0.92),
               normalTexture=dict(index=picture(g, n, "snow_normal", 82), scale=0.42))
    # the panes show the room behind them: the same picture gives colour and light
    g.material("glow", pbrMetallicRoughness=dict(baseColorFactor=[1.0, 0.80, 0.55, 1.0], baseColorTexture=dict(index=sheet), metallicFactor=0.0, roughnessFactor=0.35),
               emissiveTexture=dict(index=sheet), emissiveFactor=[0.95, 0.52, 0.20])
    if "ice" in need:
        g.material("ice", pbrMetallicRoughness=dict(baseColorFactor=[0.58, 0.66, 0.74, 1.0], baseColorTexture=dict(index=picture(g, z["G"], "glaze", png=True)), metallicFactor=0.0, roughnessFactor=0.24),
                   normalTexture=dict(index=picture(g, z["GN"], "glaze_normal", 80), scale=1.0), emissiveFactor=[0.02, 0.035, 0.05], alphaMode="BLEND")
    if "wool" in need:
        w = made("yardwool", "court_mitts.py")
        g.material("wool", pbrMetallicRoughness=dict(baseColorTexture=dict(index=picture(g, w["C"], "wool", 86)), metallicFactor=0.0, roughnessFactor=0.95),
                   normalTexture=dict(index=picture(g, w["N"], "wool_normal", 78), scale=1.0))
    if "enamel" in need:
        g.material("enamel", pbrMetallicRoughness=dict(metallicFactor=0.0, roughnessFactor=0.28))


def write(path, names=None):
    import court_yard as Y
    pieces = dict(Y.PIECES)
    try:
        import court_mitts as M
        pieces.update(M.PIECES)
    except ImportError:
        pass
    names = [n for n in pieces if not names or n in names]
    out, need = {}, set()
    for n in names:
        fn, extras = pieces[n]
        p, ice = fn()
        prims = [(m, V, N, U, C, T) for m in p.d for V, N, U, C, T in [p.get(m)]]
        if ice is not None:
            V, N, U, T, C = ice
            prims.append(("ice", V, N, U, C, T))
        need |= {q[0] for q in prims}
        out[n] = (prims, extras)
    g = Glb("frost heave yard")
    materials(g, need)
    rep = {}
    for n, (prims, extras) in out.items():
        g.node(n, prims, extras=extras)
        rep[n] = sum(len(q[5]) for q in prims)
    size = g.save(path)
    return rep, sum(rep.values()), "%.2f MB" % (size / 1e6), {i["name"]: g.j["bufferViews"][i["bufferView"]]["byteLength"] // 1024 for i in g.j["images"]}


if __name__ == "__main__":
    print(write(os.path.join(MODELS, "yard.glb"), sys.argv[1:]))
