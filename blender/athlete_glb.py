"""Writes public/models/athlete.glb and checks what was written.

    python athlete_glb.py          write the file from work/athlete/built.pkl and check it
    python athlete_glb.py check    only read the file again and check it
"""
import pickle
import sys
from athlete_body import *
import athlete_paint as PT
import pose as POSE

OUT = os.path.join(HERE, "..", "public", "models", "athlete.glb")
NODES = ["Body", "Mitts", "Scarf"]                        # then the heads, in the order they come
SHAPES = ["stout", "slight"]
PEOPLE = ["You", "Bruno", "Sanna", "Pim", "Magnus", "Oda"]
G = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]])        # Blender axes -> file axes


def rest_local():
    """Turn and place of every bone against its parent; the same frames the clips are written in."""
    R, X = {}, {}
    for n in ORDER:
        p = BONES[n][2]
        if p:
            R[n], X[n] = POSE.RESTM[p].T @ POSE.RESTM[n], POSE.RESTM[p].T @ (POSE.HEAD[n] - POSE.HEAD[p])
        else:
            R[n], X[n] = G @ POSE.RESTM[n], G @ POSE.HEAD[n]
    return R, X


def merged(parts, shape):
    """One block of vertices for several pieces."""
    P, N, U, T, W, D, DN, b = [], [], [], [], [], [], [], 0
    for p in parts:
        n = p.normals()
        P.append(p.P), N.append(n), U.append(p.st), T.append(p.T + b), W.append(p.W)
        d = p.morph.get(shape)
        if d is None:
            d, dn = np.zeros_like(p.P), np.zeros_like(p.P)
        else:
            dn = p.morph[shape + "_n"]
        D.append(d), DN.append(dn)
        b += len(p.P)
    return [np.concatenate(a) for a in (P, N, U, T, W, D, DN)]


def write(built, path=OUT, quality=(88, 86, 82)):
    parts, tex = built["parts"], built["tex"]
    g = Glb("Frost Heave athlete scripts")
    j = g.j
    j["samplers"].append(dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071))
    ix = {}
    kinds = ("cloth", "cloth2", "dye", "glass")          # cloth: body, cloth2: what belongs to one person
    for k in kinds[:3]:
        for im, what, q in zip(tex[k], ("colour", "normal", "orm"), quality):
            ix[k, what] = g.image(PT.jpeg(im, q), f"{k}_{what}")
    for k in kinds[:3]:
        j["materials"].append(dict(name=k, pbrMetallicRoughness=dict(baseColorTexture=dict(index=ix[k, "colour"]), metallicRoughnessTexture=dict(index=ix[k, "orm"]), metallicFactor=0.0 if k == "dye" else 1.0, roughnessFactor=1.0),
                                   normalTexture=dict(index=ix[k, "normal"]), occlusionTexture=dict(index=ix[k, "orm"], strength=0.8)))
    j["materials"].append(dict(name="glass", pbrMetallicRoughness=dict(baseColorTexture=dict(index=ix["cloth2", "colour"]), metallicFactor=0.0, roughnessFactor=0.08)))
    mat = {k: i for i, k in enumerate(kinds)}
    # bones
    R, X = rest_local()
    for n in ORDER:
        d = dict(name=n, rotation=quat(R[n]).tolist(), translation=X[n].tolist())
        kids = [IX[c] for c in ORDER if BONES[c][2] == n]
        if kids:
            d["children"] = kids
        j["nodes"].append(d)
    inv = np.zeros((len(ORDER), 4, 4), f4)
    for i, n in enumerate(ORDER):
        W = G @ POSE.RESTM[n]
        inv[i, :3, :3], inv[i, :3, 3], inv[i, 3, 3] = W.T, -W.T @ (G @ POSE.HEAD[n]), 1
    j["skins"].append(dict(name="Athlete", joints=list(range(len(ORDER))), skeleton=0, inverseBindMatrices=g.acc(np.swapaxes(inv, 1, 2).reshape(-1, 16).copy(), "MAT4")))
    tops = [0]
    count = {}
    for node in NODES + sorted({p.node for p in parts} - set(NODES), key=[p.node for p in parts].index):
        mine = [p for p in parts if p.node == node]
        shapes = [s for s in SHAPES if any(s in p.morph for p in mine)]
        prims = []
        for m in kinds:
            ps = [p for p in mine if p.mat == m]
            if not ps:
                continue
            P, N, U, T, W, D, DN = merged(ps, shapes[0] if shapes else None)
            i, w = four(W)
            order = np.arange(len(P))
            prim = dict(attributes=dict(POSITION=g.acc((P @ G.T).astype(f4), "VEC3", 34962, span=True), NORMAL=g.acc(unit(N @ G.T).astype(f4), "VEC3", 34962),
                                        TEXCOORD_0=g.acc(np.stack([U[:, 0], 1 - U[:, 1]], 1).astype(f4), "VEC2", 34962), JOINTS_0=g.acc(i.astype(np.uint8), "VEC4", 34962), WEIGHTS_0=g.acc(w.astype(np.uint8), "VEC4", 34962, norm=True)),
                        indices=g.acc(T.ravel().astype(np.uint16 if len(P) < 65536 else np.uint32), "SCALAR", 34963), material=mat[m])
            if shapes:
                prim["targets"] = []
                for s in shapes:
                    *_, D, DN = merged(ps, s)
                    prim["targets"].append(dict(POSITION=g.acc((D @ G.T).astype(f4), "VEC3", 34962, span=True), NORMAL=g.acc((DN @ G.T).astype(f4), "VEC3", 34962)))
            prims.append(prim)
            count[node, m] = (len(P), len(T))
        d = dict(name=node, primitives=prims)
        if shapes:
            d["weights"], d["extras"] = [0.0] * len(shapes), dict(targetNames=shapes)
        j["meshes"].append(d)
        j["nodes"].append(dict(name=node, mesh=len(j["meshes"]) - 1, skin=0))
        tops.append(len(j["nodes"]) - 1)
    at = {m["name"]: i for i, m in enumerate(j["meshes"])}
    for w in PEOPLE:                                      # nobody walks about without a head: until the own one is made, the cap of the first person sits there
        if f"Head_{w}" not in at:
            j["nodes"].append(dict(name=f"Head_{w}", mesh=at["Head_You"], skin=0))
            tops.append(len(j["nodes"]) - 1)
            print(f"  Head_{w} is a stand-in")
    j["scenes"].append(dict(name="Athlete", nodes=tops))
    size = g.save(path)
    print(f"written {os.path.relpath(path, HERE)}: {size / 1e6:.2f} MB")
    return count


def check(path=OUT):
    """Reads the file like a stranger would, and complains."""
    from PIL import Image
    import io
    j, b = read_glb(path)
    bad = []
    names = [n["name"] for n in j["nodes"]]
    sk = j["skins"][0]
    jn = [names[i] for i in sk["joints"]]
    if jn != list(BONES):
        bad.append("bones differ from skel.bones()")
    par = {names[c]: names[i] for i, n in enumerate(j["nodes"]) for c in n.get("children", [])}
    for n in ORDER:
        if par.get(n) != BONES[n][2]:
            bad.append(f"parent of {n}")
    inv = glb_array(j, b, sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
    W = {}
    for n in ORDER:                                       # rest places of the bones as the file has them
        d = j["nodes"][names.index(n)]
        x, y, z, w = d["rotation"]
        M = np.eye(4)
        M[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
        M[:3, 3] = d["translation"]
        W[n] = (W[par[n]] if n in par else np.eye(4)) @ M
        if np.abs(W[n][:3, 3] - G @ np.asarray(BONES[n][0], float)).max() > 1e-4 or np.abs(W[n] @ inv[IX[n]] - np.eye(4)).max() > 1e-4:
            bad.append(f"rest place of {n}")
    tris = {}
    for n in j["nodes"]:
        if "mesh" not in n:
            continue
        m = j["meshes"][n["mesh"]]
        t = 0
        for p in m["primitives"]:
            a = {k: glb_array(j, b, i) for k, i in p["attributes"].items()}
            I = glb_array(j, b, p["indices"]).reshape(-1, 3)
            t += len(I)
            if I.max() >= len(a["POSITION"]) or any(not np.isfinite(v).all() for v in a.values() if v.dtype == np.float32):
                bad.append(f"{n['name']}: numbers")
            if a["JOINTS_0"].shape[1] != 4 or np.abs(a["WEIGHTS_0"].astype(int).sum(1) - 255).max() > 0 or a["JOINTS_0"].max() >= len(jn):
                bad.append(f"{n['name']}: weights")
            if np.abs(np.linalg.norm(a["NORMAL"], axis=1) - 1).max() > 1e-3:
                bad.append(f"{n['name']}: normals")
            if a["TEXCOORD_0"].min() < 0 or a["TEXCOORD_0"].max() > 1:
                bad.append(f"{n['name']}: uv")
            X = a["POSITION"].astype(float)
            ar = np.linalg.norm(np.cross(X[I[:, 1]] - X[I[:, 0]], X[I[:, 2]] - X[I[:, 0]]), axis=1)
            fn = np.cross(X[I[:, 1]] - X[I[:, 0]], X[I[:, 2]] - X[I[:, 0]])
            turned = ((fn * a["NORMAL"][I].mean(1)).sum(1) < 0) & (ar > 1e-6)
            for q in p.get("targets", []):
                for k, i in q.items():
                    if not np.isfinite(glb_array(j, b, i)).all():
                        bad.append(f"{n['name']}: shape {k}")
            print(f"  {n['name']:11s} {j['materials'][p['material']]['name']:6s} {len(X):6d} points {len(I):6d} triangles, {int((ar < 1e-9).sum())} empty, {int(turned.sum())} turned over")
        print(f"  {n['name']:11s} shapes {m.get('extras', {}).get('targetNames', [])}, moves by at most {max([0] + [float(np.linalg.norm(glb_array(j, b, q['POSITION']), axis=1).max()) for p in m['primitives'] for q in p.get('targets', [])]):.3f} m")
        tris[n["name"]] = t
    for im in j["images"]:
        v = j["bufferViews"][im["bufferView"]]
        q = Image.open(io.BytesIO(b[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]))
        print(f"  picture {im['name']:13s} {q.size[0]} x {q.size[1]} {v['byteLength'] / 1e3:.0f} kB")
    base = sum(tris.get(k, 0) for k in NODES)
    for k, t in tris.items():
        if k not in NODES and not k.startswith("Extra"):
            t += tris.get(k.replace("Head", "Extra"), 0)
            print(f"  dressed as {k}: {base + t} triangles")
            if base + t > 45000:
                bad.append(f"{k} has too many triangles")
    size = os.path.getsize(path)
    if size > 9e6:
        bad.append("file too large")
    print(f"  {size / 1e6:.2f} MB, {len(jn)} bones, nodes {[n for n in names if n not in BONES]}")
    print("OK" if not bad else "WRONG: " + "; ".join(sorted(set(bad))))
    return bad


def swap(new, old):
    """Put the new file in the place of the old one in one step, so that a running game never reads half a file.
    Windows refuses the plain way while somebody reads the old file; the second way lets that reader finish with what it has open."""
    try:
        return os.replace(new, old)
    except PermissionError:
        if os.name != "nt":
            raise
    import ctypes
    from ctypes import wintypes as w
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateFileW.restype = w.HANDLE
    k.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE]
    k.SetFileInformationByHandle.argtypes = [w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD]
    k.CloseHandle.argtypes = [w.HANDLE]
    name = os.path.abspath(old)

    class Info(ctypes.Structure):
        _fields_ = [("flags", w.DWORD), ("root", w.HANDLE), ("length", w.DWORD), ("name", w.WCHAR * (len(name) + 1))]
    h = k.CreateFileW(os.path.abspath(new), 0x00110000, 7, None, 3, 0, None)       # the right to rename, shared with everybody
    if h == w.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        i = Info(3, None, len(name) * 2, name)                                     # replace, and do it even while the old one is open
        if not k.SetFileInformationByHandle(h, 22, ctypes.byref(i), ctypes.sizeof(i)):
            raise ctypes.WinError(ctypes.get_last_error())
    finally:
        k.CloseHandle(h)


if __name__ == "__main__":
    if "check" in sys.argv:
        sys.exit(1 if check() else 0)
    with open(os.path.join(WORK, "built.pkl"), "rb") as f:
        write(pickle.load(f), OUT + ".tmp")
    if check(OUT + ".tmp"):
        sys.exit("not good, the old file stays")
    swap(OUT + ".tmp", OUT)
    print("in place")
