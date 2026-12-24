"""Writes and reads GLB files straight from arrays: Y up, metres, pictures as JPEG inside the file."""
import io
import json
import math
import os
import struct

import numpy as np
from PIL import Image, ImageFile

ImageFile.MAXBLOCK = 1 << 25


def jpeg(a, quality=88, full=True):
    """0..1 float or uint8 picture (row 0 on top) to JPEG bytes. full: colour kept at full resolution."""
    a = np.asarray(a)
    if a.dtype != np.uint8:
        a = np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8)
    b = io.BytesIO()
    Image.fromarray(a).save(b, "JPEG", quality=quality, subsampling=0 if full else 2, optimize=True)
    return b.getvalue()


class Glb:
    def __init__(s, generator="frost heave court"):
        s.bin = bytearray()
        s.j = dict(asset=dict(version="2.0", generator=generator), scene=0, scenes=[dict(name="scene", nodes=[])], nodes=[], meshes=[], materials=[],
                   textures=[], images=[], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)], accessors=[], bufferViews=[])
        s.mat = {}

    def view(s, data, target=None):
        while len(s.bin) % 4:
            s.bin.append(0)
        v = dict(buffer=0, byteOffset=len(s.bin), byteLength=len(data))
        if target:
            v["target"] = target
        s.bin += data
        s.j["bufferViews"].append(v)
        return len(s.j["bufferViews"]) - 1

    def acc(s, a, kind, target=34962, norm=False, span=False):
        a = np.ascontiguousarray(a)
        ct = {np.dtype("float32"): 5126, np.dtype("uint16"): 5123, np.dtype("uint32"): 5125, np.dtype("uint8"): 5121}[a.dtype]
        d = dict(bufferView=s.view(a.tobytes(), target), componentType=ct, count=len(a), type=kind)
        if norm:
            d["normalized"] = True
        if span:
            b = a.reshape(len(a), -1)
            d["min"], d["max"] = b.min(0).tolist(), b.max(0).tolist()
        s.j["accessors"].append(d)
        return len(s.j["accessors"]) - 1

    def image(s, data, name):
        s.j["images"].append(dict(bufferView=s.view(data), mimeType="image/jpeg", name=name))
        s.j["textures"].append(dict(sampler=0, source=len(s.j["images"]) - 1, name=name))
        return len(s.j["textures"]) - 1

    def material(s, name, called=None, **kw):
        """name is what the pieces ask for; `called` is the name in the file, when two kinds share one."""
        s.j["materials"].append(dict(name=called or name, **kw))
        s.mat[name] = len(s.j["materials"]) - 1
        return s.mat[name]

    def node(s, name, prims, parent=None, at=None, extras=None):
        """prims: [(material, V, N, UV or None, C or None, T)]. Vertices nobody uses are dropped."""
        ps = []
        for m, V, N, UV, C, T in prims:
            if m == "snow":
                from court_kit import snow_split
                V, N, UV, C, T = snow_split(np.asarray(V, float), np.asarray(N, float), np.asarray(C, float), np.asarray(T, int), 0.55 if name.startswith("Pine") else 0.9)
            T = np.asarray(T, int)
            V = np.asarray(V, float)
            a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
            T = T[np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-10]
            seen, first = np.unique(T.reshape(-1), return_index=True)
            o = seen[np.argsort(first)]
            back = np.full(len(V), -1)
            back[o] = np.arange(len(o))
            T = back[T]
            N = np.asarray(N, float)[o]
            N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
            at_ = dict(POSITION=s.acc(V[o].astype(np.float32), "VEC3", span=True), NORMAL=s.acc(N.astype(np.float32), "VEC3"))
            if UV is not None:
                at_["TEXCOORD_0"] = s.acc(np.asarray(UV, float)[o].astype(np.float32), "VEC2")
            if C is not None:
                C = np.asarray(C, float)[o]
                if C.shape[1] == 3:
                    C = np.concatenate([C, np.ones((len(C), 1))], 1)
                at_["COLOR_0"] = s.acc(np.round(np.clip(C, 0, 1) * 255).astype(np.uint8), "VEC4", norm=True)
            ix = T.astype(np.uint16 if len(o) < 65536 else np.uint32).reshape(-1)
            ps.append(dict(attributes=at_, indices=s.acc(ix, "SCALAR", 34963), material=s.mat[m], mode=4))
        d = dict(name=name)
        if ps:
            s.j["meshes"].append(dict(name=name, primitives=ps))
            d["mesh"] = len(s.j["meshes"]) - 1
        if at is not None:
            d["translation"] = [float(x) for x in at]
        if extras:
            d["extras"] = extras
        s.j["nodes"].append(d)
        k = len(s.j["nodes"]) - 1
        if parent is None:
            s.j["scenes"][0]["nodes"].append(k)
        else:
            s.j["nodes"][parent].setdefault("children", []).append(k)
        return k

    def save(s, path):
        j = {k: v for k, v in s.j.items() if v or v == 0}
        while len(s.bin) % 4:
            s.bin.append(0)
        j["buffers"] = [dict(byteLength=len(s.bin))]
        t = json.dumps(j, separators=(",", ":")).encode()
        t += b" " * (-len(t) % 4)
        d = (struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(t) + 8 + len(s.bin)) + struct.pack("<I4s", len(t), b"JSON") + t
             + struct.pack("<I4s", len(s.bin), b"BIN\0") + bytes(s.bin))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.exists(path):                          # in place: a server may hold the old file open
            with open(path, "r+b") as f:
                f.write(d)
                f.truncate()
        else:
            with open(path, "wb") as f:
                f.write(d)
        return len(d)


def read(path):
    d = open(path, "rb").read()
    n = struct.unpack("<I", d[12:16])[0]
    return json.loads(d[20:20 + n]), d[20 + n + 8:]


def array(j, b, i):
    a = j["accessors"][i]
    v = j["bufferViews"][a["bufferView"]]
    dt = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[a["componentType"]]
    k = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)[a["type"]]
    return np.frombuffer(b, dt, a["count"] * k, v["byteOffset"] + a.get("byteOffset", 0)).reshape(a["count"], k)
