"""Poses to test the skin in: taken from the finished clips if they are there, or made with the solver of the clips.

A pose is an array (bones, 3, 4) that carries points from rest to the pose, in Blender axes.
"""
import json
import struct
from athlete_body import *
import pose as POSE
from pose import both, vec, REST

MOVES = os.path.join(HERE, "..", "public", "models", "moves.glb")


def carry(q, s):
    """Local turns {bone: 3x3, in the bone's own axes, against rest} and the shift of the hips -> matrices."""
    D, X = np.zeros((len(ORDER), 3, 3)), np.zeros((len(ORDER), 3))
    for i, n in enumerate(ORDER):
        p = BONES[n][2]
        if p is None:
            D[i], X[i] = np.eye(3), POSE.HEAD[n]
            continue
        k, R = IX[p], POSE.RESTM[n]
        D[i] = D[k] @ R @ q[n] @ R.T if n in q else D[k]
        X[i] = X[k] + D[k] @ (POSE.HEAD[n] - POSE.HEAD[p] + (R @ s if n == "Hips" else 0))
    S = np.zeros((len(ORDER), 3, 4))
    H = np.array([POSE.HEAD[n] for n in ORDER])
    S[:, :, :3] = D
    S[:, :, 3] = X - np.einsum("nij,nj->ni", D, H)
    return S


def solved(c):
    o, s = POSE.solve(c)
    return carry({n: POSE.mat(np.asarray(q)) for n, q in o.items()}, np.asarray(s))


class Clips:
    """Plays the clips of moves.glb."""

    def __init__(s, path=MOVES):
        s.j, s.b = read_glb(path)
        s.names = [n["name"] for n in s.j["nodes"]]
        s.clips = {a["name"]: a for a in s.j["animations"]}
        R = {}
        for n in ORDER:
            p = BONES[n][2]
            R[n] = POSE.RESTM[p].T @ POSE.RESTM[n] if p else POSE.RESTM[n]
        s.R = R

    def length(s, name):
        return max(float(glb_array(s.j, s.b, q["input"]).max()) for q in s.clips[name]["samplers"])

    def at(s, name, t):
        a = s.clips[name]
        q, sh = {}, np.zeros(3)
        for c in a["channels"]:
            n = s.names[c["target"]["node"]]
            m = a["samplers"][c["sampler"]]
            ts = glb_array(s.j, s.b, m["input"])[:, 0]
            v = glb_array(s.j, s.b, m["output"]).astype(float)
            if v.dtype != float:
                v = v.astype(float)
            i = int(np.clip(np.searchsorted(ts, t, side="right") - 1, 0, max(len(ts) - 2, 0)))
            e = min(i + 1, len(ts) - 1)
            f = 0 if e == i else min(max((t - ts[i]) / (ts[e] - ts[i]), 0), 1)
            if c["target"]["path"] == "rotation":
                x = v[i] * (1 - f) + v[e] * f * (1 if v[i] @ v[e] >= 0 else -1)
                x = x / np.linalg.norm(x)
                q[n] = s.R[n].T @ POSE.mat(np.array([x[3], x[0], x[1], x[2]]))
            elif c["target"]["path"] == "translation" and n == "Hips":
                rest = POSE.RESTM["Root"].T @ (POSE.HEAD["Hips"] - POSE.HEAD["Root"])
                sh = POSE.RESTM["Hips"].T @ POSE.RESTM["Root"] @ (v[i] * (1 - f) + v[e] * f - rest)
        return carry(q, sh)


def ball(c, r=0.30, n=40):
    u, v = np.meshgrid(np.linspace(0, TAU, n + 1)[:-1], np.linspace(0, pi, n // 2 + 1), indexing="ij")
    P = np.stack([np.cos(u) * np.sin(v), np.sin(u) * np.sin(v), np.cos(v)], -1).reshape(-1, 3) * r + np.asarray(c, float)
    m = n // 2 + 1
    a, b = np.meshgrid(np.arange(n), np.arange(m - 1), indexing="ij")
    q = np.stack([a * m + b, a * m + b + 1, (a + 1) % n * m + b + 1, (a + 1) % n * m + b], -1).reshape(-1, 4)
    return P, split(q)


SNOW = "f3f5fb"
# name: clip, share of its length, ball (centre, radius) or None
LIST = [("ready", "ready", 0.0, None), ("catch", "swing_l", 0.10, ((0, -0.66, 1.00), 0.30)), ("swing", "swing_l", 0.55, ((0, -0.66, 1.00), 0.30)), ("low", "swing_low_l", 0.25, ((0, -0.68, 0.42), 0.30)),
        ("slide", "slide_l", 0.45, None), ("up", "win_a", 0.45, None), ("star", "buried", 0.3, None), ("sprint", "run_f", 0.10, None), ("sprint2", "run_f", 0.62, None), ("pushed", "pushed", 0.2, ((0, -0.52, 1.10), 0.30)),
        ("lob", "throw_lob", 0.9, None), ("side", "run_l", 0.4, None), ("pack", "pack", 0.3, ((0, -0.42, 0.62), 0.16)), ("tired", "lose", 0.6, None), ("back", "slide_b", 0.4, None), ("reach", "reach_air", 1.0, None)]


def tests(names=None):
    C = Clips()
    out = []
    for n, clip, at, b in LIST:
        if names and n not in names:
            continue
        if clip not in C.clips:
            print("no clip", clip)
            continue
        out.append((n, C.at(clip, at * C.length(clip)), [] if b is None else [(*ball(*b), SNOW)]))
    return out
