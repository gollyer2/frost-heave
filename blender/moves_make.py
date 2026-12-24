"""All clips: solves them, mirrors the _r ones, writes public/models/moves.glb (skeleton and animations, no mesh).

    python moves_make.py            solve everything and write the file
    python moves_make.py swing_l    only solve these and say how far limbs are stretched
"""
import os, sys, json, math, struct
sys.dont_write_bytecode = True
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
import pose as P

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "public", "models", "moves.glb")
FPS = 60
CLIPS = {}


class Move:
    """What a clip is made of. f: time -> controls. ball: None, or time -> (x, y, z, radius) or None.
    speed: ground speed of the athlete (x, y). spin: turns of Root per clip, + to the left. first / last: the pose it must start / end in: (clip, time).
    again: the part from this time on repeats."""

    def __init__(s, T, loop, f, ball=None, speed=(0, 0), spin=0, first=None, last=None, feet=None, again=None):
        s.T, s.loop, s.f, s.ball, s.speed, s.spin, s.first, s.last, s.feet, s.again = T, loop, f, ball, speed, spin, first, last, feet, again


def add(name, *a, **k):
    CLIPS[name] = Move(*a, **k)


def _load():
    import moves_ground, moves_swing, moves_react, moves_joy
    for m in (moves_ground, moves_swing, moves_react, moves_joy):
        for n, v in m.MOVES.items():
            CLIPS[n] = Move(**v)
            if n.endswith("_l"):
                w = dict(v)
                for e in ("first", "last"):
                    if w.get(e) and w[e][0].endswith("_l"):
                        w[e] = (w[e][0][:-2] + "_r", w[e][1])
                w["speed"] = (-v.get("speed", (0, 0))[0], v.get("speed", (0, 0))[1])
                w["spin"] = -v.get("spin", 0)
                w["feet"] = v["feet"].translate({76: 82, 82: 76}) if v.get("feet") else None
                b = v.get("ball")
                if b:
                    w["ball"] = lambda t, b=b: (lambda q: None if q is None else (-q[0], q[1], q[2], q[3]))(b(t))
                CLIPS[n[:-2] + "_r"] = Move(**w)


def times(T):
    n = math.ceil(T * FPS - 1e-6)
    return np.linspace(0, T, n + 1)


class Clip:
    def __init__(s, name, move, t, q, shift, info=None):
        s.name, s.T, s.loop, s.t, s.q, s.s, s.info = name, float(t[-1]), move.loop, t, q, shift, info
        s.move, s.spin, s.speed = move, move.spin, move.speed

    def at(s, t):
        i = int(np.clip(np.searchsorted(s.t, t, side="right") - 1, 0, len(s.t) - 2))
        f = min(max((t - s.t[i]) / (s.t[i + 1] - s.t[i]), 0), 1)
        o = {}
        for n, a in s.q.items():
            q = a[i] * (1 - f) + a[i + 1] * f
            o[n] = q / np.linalg.norm(q)
        return o, s.s[i] * (1 - f) + s.s[i + 1] * f

    def ball(s, t):
        return s.move.ball(t) if s.move.ball else None

    def ground(s, t):
        return (1, 0, -s.speed[0] * t, -s.speed[1] * t)


def bake(name):
    m = CLIPS[name]
    ts = times(m.T)
    us = [0.0 if m.loop and i == len(ts) - 1 else float(t) for i, t in enumerate(ts)]    # the last frame of a loop is its first
    if m.again is not None:                                # the repeating part goes on for a while, so that its end knows what follows
        us[-1:] = [m.again + i / FPS for i in range(20)]
    cs = [m.f(u) for u in us]
    lines = {"L": [], "R": []}
    for c in cs:
        info = {}
        P.solve(c, info, legs=False)
        for s in "LR":
            lines[s].append(info["line" + s])
    for s, p, k in (("L", "l", 1), ("R", "r", -1)):         # calm elbows
        e = P.swivel(np.array([a[0] for a in lines[s]]), np.array([a[1] for a in lines[s]]), m.loop)
        for c, d in zip(cs, e):
            c.update(P.vec(p + "p", k * d[0], d[1], d[2]))
    cs = cs[:len(ts)]
    if m.again is not None:
        cs[-1] = cs[round(m.again * FPS)]
    Q, S, I = {n: [] for n in P.KEYED}, [], []
    for c in cs:
        info = {}
        o, sh = P.solve(c, info)
        for n in P.KEYED:
            q = o[n]
            if Q[n] and q @ Q[n][-1] < 0:
                q = -q
            Q[n].append(q)
        S.append(sh)
        I.append({k: v for k, v in info.items() if isinstance(v, float)})
    return Clip(name, m, ts, {n: np.array(v) for n, v in Q.items()}, np.array(S), I)


def swapped(n):
    return n[:-1] + ("R" if n[-1] == "L" else "L") if n[-1] in "LR" else n


def mirrored(c, name):
    """The clip seen in a mirror, number for number."""
    q = {swapped(n): a * np.array([1.0, 1, -1, -1]) for n, a in c.q.items()}
    return Clip(name, CLIPS[name], c.t, {n: q[n] for n in P.KEYED}, c.s * np.array([-1.0, 1, 1]), c.info)


_done = {}


def clip(name):
    if not CLIPS:
        _load()
    if name not in _done:
        _done[name] = mirrored(clip(name[:-2] + "_l"), name) if name.endswith("_r") else bake(name)
    return _done[name]


# ---------------------------------------------------------------- the file

C = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]])          # Blender axes -> glTF axes


def rest_local():
    """Turn and place of every bone against its parent at rest (bone axes: Y from head to tail)."""
    R, T = {}, {}
    for n in P.ORDER:
        p = P.PARENT[n]
        if p:
            R[n], T[n] = P.RESTM[p].T @ P.RESTM[n], P.RESTM[p].T @ (P.HEAD[n] - P.HEAD[p])
        else:
            R[n], T[n] = C @ P.RESTM[n], C @ P.HEAD[n]
    return R, T


def qmul(a, b):
    w, x, y, z = a
    bw, bx, by, bz = b[..., 0], b[..., 1], b[..., 2], b[..., 3]
    return np.stack([w * bw - x * bx - y * by - z * bz, w * bx + x * bw + y * bz - z * by, w * by - x * bz + y * bw + z * bx, w * bz + x * by - y * bx + z * bw], -1)


def xyzw(q):
    return np.concatenate([q[..., 1:], q[..., :1]], -1)


class Glb:
    def __init__(s):
        s.bin = bytearray()
        s.j = dict(asset=dict(version="2.0", generator="moves_make.py"), scene=0, scenes=[], nodes=[], skins=[], accessors=[], bufferViews=[], animations=[])

    def acc(s, a, kind, span=False):
        a = np.ascontiguousarray(a, np.float32)
        s.j["bufferViews"].append(dict(buffer=0, byteOffset=len(s.bin), byteLength=a.nbytes))
        s.bin += a.tobytes()
        d = dict(bufferView=len(s.j["bufferViews"]) - 1, componentType=5126, count=len(a), type=kind)
        if span:
            b = a.reshape(len(a), -1)
            d["min"], d["max"] = b.min(0).tolist(), b.max(0).tolist()
        s.j["accessors"].append(d)
        return len(s.j["accessors"]) - 1

    def save(s, path):
        s.j["buffers"] = [dict(byteLength=len(s.bin))]
        t = json.dumps(s.j, separators=(",", ":")).encode()
        t += b" " * (-len(t) % 4)
        d = struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(t) + 8 + len(s.bin)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(s.bin), b"BIN\0") + bytes(s.bin)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".part"
        with open(tmp, "wb") as f:
            f.write(d)
        os.replace(tmp, path)


def write(names=None, path=OUT):
    if not CLIPS:
        _load()
    g = Glb()
    j = g.j
    R, T = rest_local()
    j["nodes"].append(dict(name="Athlete", children=[1]))
    for n in P.ORDER:
        d = dict(name=n, translation=[float(x) for x in T[n]], rotation=[float(x) for x in xyzw(P.quat(R[n]))])
        ch = [1 + P.ORDER.index(c) for c in P.ORDER if P.PARENT[c] == n]
        if ch:
            d["children"] = ch
        j["nodes"].append(d)
    j["scenes"].append(dict(name="moves", nodes=[0]))
    ibm = []
    for n in P.ORDER:
        A = np.eye(4)
        A[:3, :3], A[:3, 3] = C @ P.RESTM[n], C @ P.HEAD[n]
        ibm.append(np.linalg.inv(A).T.ravel())
    j["skins"].append(dict(name="Athlete", joints=[1 + i for i in range(len(P.ORDER))], skeleton=1, inverseBindMatrices=g.acc(np.array(ibm), "MAT4")))
    for name in names or CLIPS:
        c = clip(name)
        ti = g.acc(c.t, "SCALAR", True)
        a = dict(name=name, channels=[], samplers=[])

        def chan(bone, what, val, kind):
            a["samplers"].append(dict(input=ti, output=g.acc(val, kind), interpolation="LINEAR"))
            a["channels"].append(dict(sampler=len(a["samplers"]) - 1, target=dict(node=1 + P.ORDER.index(bone), path=what)))
        for b in P.KEYED:
            chan(b, "rotation", xyzw(qmul(P.quat(R[b]), c.q[b])), "VEC4")
        chan("Hips", "translation", T["Hips"] + c.s @ R["Hips"].T, "VEC3")
        j["animations"].append(a)
    g.save(path)
    return path


def read(path=OUT):
    d = open(path, "rb").read()
    n = struct.unpack("<I", d[12:16])[0]
    return json.loads(d[20:20 + n]), d[20 + n + 8:]


def from_file(path=OUT):
    """The clips as they are in the file."""
    if not CLIPS:
        _load()
    j, b = read(path)

    def array(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        k = dict(SCALAR=1, VEC3=3, VEC4=4, MAT4=16)[a["type"]]
        return np.frombuffer(b, np.float32, a["count"] * k, v["byteOffset"]).reshape(a["count"], k).astype(float)
    R, T = rest_local()
    o = {}
    for a in j["animations"]:
        q, s, t = {}, None, None
        for ch in a["channels"]:
            sm = a["samplers"][ch["sampler"]]
            t, v = array(sm["input"])[:, 0], array(sm["output"])
            n = j["nodes"][ch["target"]["node"]]["name"]
            if ch["target"]["path"] == "rotation":
                w = np.concatenate([v[:, 3:], v[:, :3]], 1)
                r = P.quat(R[n])
                q[n] = qmul(r * np.array([1, -1, -1, -1]), w)
            elif ch["target"]["path"] == "translation" and n == "Hips":
                s = (v - T[n]) @ R[n]
            else:
                raise ValueError((a["name"], n, ch["target"]["path"]))
        o[a["name"]] = Clip(a["name"], CLIPS[a["name"]], t, q, s)
    return o, j


def report(c):
    m = {}
    for i in c.info or []:
        for k, v in i.items():
            m.setdefault(k, []).append(v)
    big = {k: round(max(v), 2) for k, v in m.items() if k.startswith(("arm", "leg"))}
    ang = {k: round(max(v, key=abs)) for k, v in m.items() if k.startswith(("wrist", "twist", "neck", "ankle"))}
    pole = {k: round(min(v)) for k, v in m.items() if k.startswith("pole")}
    st = {n: np.degrees(2 * np.arccos(np.clip(np.abs((a[1:] * a[:-1]).sum(1)), 0, 1))).max() for n, a in c.q.items()}
    top = sorted(st.items(), key=lambda a: -a[1])[:4]
    return f"{c.name:14s} {c.T:.3f} s {len(c.t):3d} | stretch {big} | {ang} {pole} | per frame {[(k, round(v)) for k, v in top]}"


if __name__ == "__main__":
    names = sys.argv[1:]
    if names:
        for n in names:
            print(report(clip(n)))
    else:
        import time
        t0 = time.time()
        write()
        print(len(CLIPS), "clips,", round(os.path.getsize(OUT) / 1e6, 2), "MB,", round(time.time() - t0, 1), "s")
