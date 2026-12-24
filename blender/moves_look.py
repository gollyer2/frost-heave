"""Looking at the clips: a mannequin in a padded jacket on the skeleton, a small renderer, contact sheets.

    python moves_look.py swing_l throw_drive_l      sheets of these clips into shots/moves
    python moves_look.py                            all of them
    python moves_look.py far swing_l swing_low_l    how they look from 15 m away
    python moves_look.py big 90 8 swing_l           one view, large (from the left, 8 degrees up)
    python moves_look.py back pushed                from behind, as the player sees himself
    python moves_look.py real ...                   all of this with the finished figure of athlete.glb (or: bruno, oda)
"""
import os, sys, math
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(HERE, "..", "shots", "moves")
WORK = os.path.join(HERE, "work", "moves")
os.makedirs(SHOTS, exist_ok=True)
os.makedirs(WORK, exist_ok=True)
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("NUMBA_NUM_THREADS", "4")
os.environ.setdefault("NUMBA_CACHE_DIR", WORK)
import numpy as np
from numba import njit, prange
import pose as P
from pose import V, unit


# ---------------------------------------------------------------- pixels

@njit(cache=True, fastmath=True)
def raster(S, T, w, h):
    """Depth buffer. S: screen x, y, 1/depth. Returns the triangle of every pixel and its corner weights."""
    tri = -np.ones((h, w), np.int32)
    z = np.zeros((h, w), np.float32)
    bc = np.zeros((h, w, 3), np.float32)
    for t in range(len(T)):
        a, b, c = T[t]
        x0, y0, x1, y1, x2, y2 = S[a, 0], S[a, 1], S[b, 0], S[b, 1], S[c, 0], S[c, 1]
        if S[a, 2] <= 0 or S[b, 2] <= 0 or S[c, 2] <= 0:
            continue
        det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(det) < 1e-9:
            continue
        i0, i1 = max(0, int(min(x0, x1, x2))), min(w - 1, int(max(x0, x1, x2)) + 1)
        j0, j1 = max(0, int(min(y0, y1, y2))), min(h - 1, int(max(y0, y1, y2)) + 1)
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                px, py = i + 0.5, j + 0.5
                l1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / det
                l2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / det
                l0 = 1 - l1 - l2
                if l0 < 0 or l1 < 0 or l2 < 0:
                    continue
                q = l0 * S[a, 2] + l1 * S[b, 2] + l2 * S[c, 2]
                if q > z[j, i]:
                    z[j, i] = q
                    tri[j, i] = t
                    bc[j, i, 0], bc[j, i, 1], bc[j, i, 2] = l0 * S[a, 2] / q, l1 * S[b, 2] / q, l2 * S[c, 2] / q
    return tri, z, bc


@njit(cache=True, fastmath=True)
def lightmap(S, T, n):
    z = np.full((n, n), -1e9, np.float32)
    for t in range(len(T)):
        a, b, c = T[t]
        x0, y0, x1, y1, x2, y2 = S[a, 0], S[a, 1], S[b, 0], S[b, 1], S[c, 0], S[c, 1]
        det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(det) < 1e-9:
            continue
        i0, i1 = max(0, int(min(x0, x1, x2))), min(n - 1, int(max(x0, x1, x2)) + 1)
        j0, j1 = max(0, int(min(y0, y1, y2))), min(n - 1, int(max(y0, y1, y2)) + 1)
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                px, py = i + 0.5, j + 0.5
                l1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / det
                l2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / det
                l0 = 1 - l1 - l2
                if l0 < -1e-3 or l1 < -1e-3 or l2 < -1e-3:
                    continue
                q = l0 * S[a, 2] + l1 * S[b, 2] + l2 * S[c, 2]
                if q > z[j, i]:
                    z[j, i] = q
    return z


@njit(cache=True, fastmath=True)
def lit(Z, n, u, v, d):
    s = 0.0
    for j in range(-1, 2):
        for i in range(-1, 2):
            a, b = int(u + i * 1.5), int(v + j * 1.5)
            if a < 0 or a >= n or b < 0 or b >= n or Z[b, a] <= d + 0.012:
                s += 1.0
    return s / 9.0


@njit(cache=True, parallel=True, fastmath=True)
def shade(tri, bc, X, N, C, T, cam, f, Lf, c0, sc, Z, gr, out):
    """cam: rows eye, right, up, back. Lf: rows light, right, up. gr: cos, sin, x, y of the ground (it may move and turn under the figure)."""
    h, w = tri.shape
    ns = Z.shape[0]
    for j in prange(h):
        for i in range(w):
            t = tri[j, i]
            if t < 0:
                yy = j / h
                out[j, i, 0], out[j, i, 1], out[j, i, 2] = 0.40 + 0.2 * yy, 0.48 + 0.2 * yy, 0.66 + 0.15 * yy
                dx, dy = (i + 0.5 - w / 2) / f, -(j + 0.5 - h / 2) / f
                rx, ry, rz = -cam[3, 0] + dx * cam[1, 0] + dy * cam[2, 0], -cam[3, 1] + dx * cam[1, 1] + dy * cam[2, 1], -cam[3, 2] + dx * cam[1, 2] + dy * cam[2, 2]
                if rz < -1e-3:
                    s = -cam[0, 2] / rz
                    gx, gy = cam[0, 0] + rx * s, cam[0, 1] + ry * s
                    px, py, pz = gx - c0[0], gy - c0[1], 0.004 - c0[2]
                    l = lit(Z, ns, ns / 2 + (px * Lf[1, 0] + py * Lf[1, 1] + pz * Lf[1, 2]) * sc, ns / 2 + (px * Lf[2, 0] + py * Lf[2, 1] + pz * Lf[2, 2]) * sc, px * Lf[0, 0] + py * Lf[0, 1] + pz * Lf[0, 2])
                    qx, qy = gx * gr[0] + gy * gr[1] - gr[2], -gx * gr[1] + gy * gr[0] - gr[3]
                    k = 0.80 if abs((qx * 2) % 1 - 0.5) > 0.47 or abs((qy * 2) % 1 - 0.5) > 0.47 else 1.0
                    if abs(qx) < 0.02 or abs(qy) < 0.02:
                        k = 0.62
                    a = (0.45 + 0.55 * l) * k
                    d = min(s * 0.02, 0.6)
                    out[j, i, 0] = 0.80 * a * (1 - d) + 0.55 * d
                    out[j, i, 1] = 0.84 * a * (1 - d) + 0.62 * d
                    out[j, i, 2] = (0.92 * a + 0.04) * (1 - d) + 0.78 * d
                continue
            a, b, c = T[t]
            l0, l1, l2 = bc[j, i, 0], bc[j, i, 1], bc[j, i, 2]
            px, py, pz = X[a, 0] * l0 + X[b, 0] * l1 + X[c, 0] * l2, X[a, 1] * l0 + X[b, 1] * l1 + X[c, 1] * l2, X[a, 2] * l0 + X[b, 2] * l1 + X[c, 2] * l2
            nx, ny, nz = N[a, 0] * l0 + N[b, 0] * l1 + N[c, 0] * l2, N[a, 1] * l0 + N[b, 1] * l1 + N[c, 1] * l2, N[a, 2] * l0 + N[b, 2] * l1 + N[c, 2] * l2
            q = 1 / (math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9)
            nx, ny, nz = nx * q, ny * q, nz * q
            vx, vy, vz = cam[0, 0] - px, cam[0, 1] - py, cam[0, 2] - pz
            q = 1 / math.sqrt(vx * vx + vy * vy + vz * vz)
            nv = (nx * vx + ny * vy + nz * vz) * q
            if nv < 0:
                nx, ny, nz, nv = -nx, -ny, -nz, -nv
            ox, oy, oz = px + nx * 0.012 - c0[0], py + ny * 0.012 - c0[1], pz + nz * 0.012 - c0[2]
            l = lit(Z, ns, ns / 2 + (ox * Lf[1, 0] + oy * Lf[1, 1] + oz * Lf[1, 2]) * sc, ns / 2 + (ox * Lf[2, 0] + oy * Lf[2, 1] + oz * Lf[2, 2]) * sc, ox * Lf[0, 0] + oy * Lf[0, 1] + oz * Lf[0, 2])
            nl = max(nx * Lf[0, 0] + ny * Lf[0, 1] + nz * Lf[0, 2], 0.0) * l
            hem = 0.5 + 0.5 * nz
            rim = (1 - nv) ** 3 * 0.12
            for k in range(3):
                col = C[a, k] * l0 + C[b, k] * l1 + C[c, k] * l2
                sky = 0.34 if k == 0 else (0.38 if k == 1 else 0.48)
                gnd = 0.26 if k == 0 else (0.27 if k == 1 else 0.33)
                key = 0.98 if k == 0 else (0.88 if k == 1 else 0.72)
                out[j, i, k] = col * (nl * key + sky * hem + gnd * (1 - hem)) + rim


def rows(a):
    """Every row at length 1."""
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


def lin(h):
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


# ---------------------------------------------------------------- mannequin

def grid_tris(nu, nv, closed=True):
    t = []
    for i in range(nu - 1):
        for j in range(nv if closed else nv - 1):
            a, b, c, d = i * nv + j, i * nv + (j + 1) % nv, (i + 1) * nv + (j + 1) % nv, (i + 1) * nv + j
            t += [(a, b, c), (a, c, d)]
    return np.array(t)


def egg(c, R, r, nu=11, nv=18, pw=1.0):
    """Ellipsoid (pw < 1 = fuller, boxier) with middle c, axes in the columns of R, radii r."""
    u, v = np.meshgrid(np.linspace(0, math.pi, nu), np.linspace(0, 2 * math.pi, nv, endpoint=False), indexing="ij")
    f = lambda x: np.sign(x) * np.abs(x) ** pw
    s = np.stack([f(np.sin(u)) * f(np.cos(v)), f(np.sin(u)) * f(np.sin(v)), f(np.cos(u))], -1).reshape(-1, 3)
    n = rows(np.sign(s) * np.abs(s) ** (2 / pw - 1) / np.asarray(r))
    return np.asarray(c) + (s * r) @ R.T, n @ R.T, grid_tris(nu, nv)


def tube(a, b, ra, rb, nv=14, flat=1.0, side=None):
    """Capsule from a to b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    y = unit(b - a)
    x = unit(np.cross(y, side if side is not None else (V(0, 0, 1) if abs(y[2]) < 0.9 else V(0, 1, 0))))
    z = np.cross(x, y)
    L = np.linalg.norm(b - a)
    k = (ra - rb) / L
    ring = [(-ra * math.cos(t), ra * math.sin(t), -math.cos(t), math.sin(t)) for t in np.linspace(0.02, math.pi / 2, 5)] + [
        (L + rb * math.sin(t), rb * math.cos(t), math.sin(t), math.cos(t)) for t in np.linspace(0, math.pi / 2 - 0.02, 5)]
    X, N = [], []
    for h, r, ny, nr in ring:
        for v in np.linspace(0, 2 * math.pi, nv, endpoint=False):
            d = x * math.cos(v) + z * math.sin(v) * flat
            X.append(a + y * h + d * r)
            N.append(unit(unit(x * math.cos(v) + z * math.sin(v) / flat) * (nr + 1e-6) + y * (ny + k * nr)))
    return np.array(X), np.array(N), grid_tris(len(ring), nv)


WOOL, CANVAS, LEATHER, KNIT = "cfc4ae", "474c5a", "7a5637", "e6dcc8"
LEFT, RIGHT = "e8741c", "2456c9"                          # her left mitt is orange, the right one blue


def _hand(s):
    M, w = P.K.hand_axes(s)
    return M, w


def parts():
    """[(bone, points, normals, triangles, colour)] at rest."""
    o = []
    E = np.eye(3)
    add = lambda b, g, c: o.append((b, *g, lin(c)))
    add("Hips", egg(V(0, 0.005, 0.925), E, V(0.170, 0.130, 0.125), pw=0.85), CANVAS)
    add("Spine", egg(V(0, 0.0, 1.095), E, V(0.172, 0.135, 0.150), pw=0.85), WOOL)
    add("Chest", egg(V(0, 0.0, 1.290), E, V(0.205, 0.150, 0.190), pw=0.85), WOOL)
    add("Chest", tube(V(-0.130, 0.005, 1.395), V(0.130, 0.005, 1.395), 0.085, 0.085), WOOL)
    add("Neck", tube(V(0, 0.0, 1.455), V(0, -0.012, 1.540), 0.086, 0.078), "7f8ea6")
    add("Head", egg(V(0, -0.008, 1.645), E, V(0.106, 0.122, 0.142)), "e0b190")
    add("Head", egg(V(0, 0.004, 1.695), E, V(0.118, 0.132, 0.118)), "2c6e57")
    add("Head", egg(V(0, 0.004, 1.815), E, V(0.036, 0.036, 0.036), 7, 10), KNIT)
    add("Head", tube(V(-0.058, -0.108, 1.640), V(0.058, -0.108, 1.640), 0.034, 0.034, 10), "20232c")
    add("Head", egg(V(0, -0.140, 1.600), E, V(0.018, 0.022, 0.022), 7, 10), "d79a78")
    for s, k in (("L", 1), ("R", -1)):
        m = V(k, 1, 1)
        SH, EL, WR = P.K.SL * m, P.K.EL * m, P.K.WL * m
        M, w = _hand(s)
        q = lambda a, b, c: w + M @ V(a, b, c)
        dye, sleeve, leg = (LEFT, "d9c6a8", "5b4d46") if k > 0 else (RIGHT, "b9bdc4", "3d4a63")
        add("UpperArm" + s, tube(SH, EL, 0.076, 0.064), sleeve)
        add("LowerArm" + s, tube(EL, WR, 0.064, 0.052), sleeve)
        add("Hand" + s, tube(q(0, -0.035, 0), q(0, 0.015, 0), 0.066, 0.066), KNIT)
        add("Hand" + s, egg(q(0.0, 0.075, 0), M, V(0.092, 0.085, 0.050), pw=0.85), dye)
        add("Fingers" + s, egg(q(0.0, 0.155, 0), M, V(0.086, 0.088, 0.045), pw=0.85), dye)
        th = P.HEAD["Thumb" + s]
        add("Thumb" + s, tube(th, th + (P.TAIL["Thumb" + s] - th) * 0.8, 0.034, 0.030), dye)
        hip, knee, ank = P.K.HIP_L * m, P.K.KNEE_L * m, P.K.ANKLE_L * m
        add("Thigh" + s, tube(hip, knee, 0.098, 0.072), leg)
        add("Shin" + s, tube(knee, ank, 0.074, 0.060), leg)
        f, l = P.FOOT_DIR * m, P.FOOT_LAT * m
        B = np.stack([l, -f, V(0, 0, 1)], 1)
        g = ank * V(1, 1, 0)
        add("Shin" + s, tube(ank + V(0, 0, 0.02), ank + V(0, 0, 0.11), 0.070, 0.074), LEATHER)
        add("Foot" + s, egg(g + f * 0.030 + V(0, 0, 0.055), B, V(0.050, 0.118, 0.055), pw=0.7), LEATHER)
        add("Toe" + s, egg(g + f * 0.180 + V(0, 0, 0.046), B, V(0.052, 0.082, 0.046), pw=0.75), LEATHER)
    return o


class Dummy:
    def __init__(s):
        ps = parts()
        s.bone = np.concatenate([np.full(len(p[1]), P.ORDER.index(p[0])) for p in ps])
        s.P = np.concatenate([p[1] for p in ps])
        s.N = np.concatenate([p[2] for p in ps])
        s.C = np.concatenate([np.tile(p[4], (len(p[1]), 1)) for p in ps])
        b = np.cumsum([0] + [len(p[1]) for p in ps])
        s.T = np.concatenate([p[3] + k for p, k in zip(ps, b)])
        s.H = np.stack([P.HEAD[n] for n in P.ORDER])

    def bent(s, D, X):
        """D, X: turns and places of all bones, in the order of P.ORDER."""
        A = D[s.bone]
        return np.einsum("nij,nj->ni", A, s.P - s.H[s.bone]) + X[s.bone], np.einsum("nij,nj->ni", A, s.N)


class Real:
    """The finished figure out of athlete.glb. who: You, or somebody with more belly. A head that is not there yet is lent by You."""
    STOUT = dict(Bruno=1.0, Oda=0.35)

    def __init__(s, who="You", path=os.path.join(HERE, "..", "public", "models", "athlete.glb")):
        import io, json, struct
        from PIL import Image
        d = open(path, "rb").read()
        k = struct.unpack("<I", d[12:16])[0]
        j, b = json.loads(d[20:20 + k]), d[20 + k + 8:]
        KIND = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}

        def array(i):
            a = j["accessors"][i]
            v = j["bufferViews"][a["bufferView"]]
            m, ty = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)[a["type"]], KIND[a["componentType"]]
            o, st = v.get("byteOffset", 0) + a.get("byteOffset", 0), v.get("byteStride", 0)
            z = np.dtype(ty).itemsize * m
            if st and st != z:
                return np.stack([np.frombuffer(b, ty, m, o + q * st) for q in range(a["count"])])
            return np.frombuffer(b, ty, a["count"] * m, o).reshape(a["count"], m)

        def picture_of(mat):
            v = j["bufferViews"][j["images"][j["textures"][j["materials"][mat]["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]["bufferView"]]
            return np.asarray(Image.open(io.BytesIO(b[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]])).convert("RGB")) / 255.0
        tex, fat = {}, s.STOUT.get(who, 0)
        heads = {n["name"] for n in j["nodes"] if "mesh" in n}
        wear = {"Head_" + who if "Head_" + who in heads else "Head_You", "Extra_" + who}
        joints = [P.ORDER.index(j["nodes"][n]["name"]) for n in j["skins"][0]["joints"]]
        P_, N_, C_, T_, I_, W_, Q_, k = [], [], [], [], [], [], [], 0
        for n in j["nodes"]:
            if "mesh" not in n or (n["name"].startswith(("Head_", "Extra_")) and n["name"] not in wear):
                continue
            for p in j["meshes"][n["mesh"]]["primitives"]:
                a, mat = p["attributes"], p.get("material", 0)
                if mat not in tex:
                    tex[mat] = picture_of(mat)
                t, uv = tex[mat], array(a["TEXCOORD_0"]) % 1.0
                c = t[np.clip((uv[:, 1] * t.shape[0]).astype(int), 0, t.shape[0] - 1), np.clip((uv[:, 0] * t.shape[1]).astype(int), 0, t.shape[1] - 1)]
                x, m = array(a["POSITION"]).astype(float), array(a["NORMAL"]).astype(float)
                names = j["meshes"][n["mesh"]].get("extras", {}).get("targetNames", [])
                if fat and "stout" in names:
                    q = p["targets"][names.index("stout")]
                    x, m = x + fat * array(q["POSITION"]), rows(m + (fat * array(q["NORMAL"]) if "NORMAL" in q else 0))
                x = np.stack([x[:, 0], -x[:, 2], x[:, 1]], 1)
                c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
                if j["materials"][mat]["name"] == "dye":
                    c = c * np.where((n["name"] == "Mitts") & (x[:, :1] < 0), lin(RIGHT), lin(LEFT))
                elif j["materials"][mat]["name"] == "glass":
                    c = np.tile(lin("20232c"), (len(x), 1))
                P_.append(x); N_.append(np.stack([m[:, 0], -m[:, 2], m[:, 1]], 1)); C_.append(c)
                T_.append(array(p["indices"]).reshape(-1, 3).astype(np.int64) + k)
                w = array(a["WEIGHTS_0"]).astype(float)
                I_.append(np.array(joints)[array(a["JOINTS_0"]).astype(int)]); W_.append(w / w.sum(1, keepdims=True))
                Q_.append(np.full(len(x), n["name"].split("_")[0], dtype=object))
                k += len(x)
        s.P, s.N, s.C, s.T, s.I, s.W, s.part = (np.concatenate(q) for q in (P_, N_, C_, T_, I_, W_, Q_))
        s.H = np.stack([P.HEAD[n] for n in P.ORDER])

    def bent(s, D, X):
        x, n = np.zeros_like(s.P), np.zeros_like(s.N)
        for k in range(s.I.shape[1]):
            i, w = s.I[:, k], s.W[:, k, None]
            x += w * (np.einsum("nij,nj->ni", D[i], s.P - s.H[i]) + X[i])
            n += w * np.einsum("nij,nj->ni", D[i], s.N)
        return x, rows(n)


def striped_ball(r):
    X, N, T = egg(V(0, 0, 0), np.eye(3), V(r, r, r), 21, 30)
    z = X[:, 2] / r
    C = np.where(((np.abs(z) % 0.5) < 0.14)[:, None], lin(RIGHT), lin("f3f5fb"))
    return X, N, T, C


# ---------------------------------------------------------------- pictures

def camera(az, el, dist, at, w, h, view=2.45):
    """az 0 = in front of the athlete, 90 = at the left side, 180 = behind. view: metres that fit into the height at the figure."""
    a, e = math.radians(az), math.radians(el)
    d = V(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))
    r = V(math.cos(a), math.sin(a), 0)
    return dict(o=V(*at) + d * dist, r=r, u=np.cross(d, r), d=d, f=h * dist / view, w=w, h=h)


def picture(meshes, cam, ground=(1, 0, 0, 0), key=None, ss=2):
    X, N, C, T, b = [], [], [], [], 0
    for x, n, c, t in meshes:
        X.append(x); N.append(n); C.append(c); T.append(t + b)
        b += len(x)
    X, N, C, T = np.concatenate(X), np.concatenate(N), np.concatenate(C), np.ascontiguousarray(np.concatenate(T), np.int64)
    w, h, f = cam["w"] * ss, cam["h"] * ss, cam["f"] * ss
    q = X - cam["o"]
    z = -(q @ cam["d"])
    iz = np.where(z > 0.05, 1 / np.maximum(z, 0.05), 0)
    tri, _, bc = raster(np.stack([w / 2 + (q @ cam["r"]) * iz * f, h / 2 - (q @ cam["u"]) * iz * f, iz], 1), T, w, h)
    a, e = (math.radians(k) for k in (key or (35, 42)))
    L = V(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))
    lr = unit(np.cross(V(0, 0, 1), L))
    lu = np.cross(L, lr)
    c0 = X.mean(0) * V(1, 1, 0) + V(0, 0, 0.8)
    n = 640
    sc = n / 4.4
    d = X - c0
    Z = lightmap(np.stack([n / 2 + (d @ lr) * sc, n / 2 + (d @ lu) * sc, d @ L], 1), T, n)
    out = np.empty((h, w, 3), np.float32)
    g = lambda m: np.ascontiguousarray(m, np.float64)
    shade(tri, bc, g(X), g(N), g(C), T, np.stack([cam["o"], cam["r"], cam["u"], cam["d"]]), float(f), np.stack([L, lr, lu]), c0, sc, Z, np.array(ground, float), out)
    im = srgb(out).reshape(cam["h"], ss, cam["w"], ss, 3).mean((1, 3))
    return (im * 255 + 0.5).astype(np.uint8)


def label(im, text):
    from PIL import Image, ImageDraw
    i = Image.fromarray(im)
    ImageDraw.Draw(i).text((4, 2), text, fill=(16, 20, 40))
    return np.asarray(i)


def grid(rows):
    return np.concatenate([np.concatenate(r, 1) for r in rows], 0)


def save(im, name):
    from PIL import Image
    p = os.path.join(SHOTS, name)
    Image.fromarray(im).save(p)
    return p


def fk(q, s):
    """Turns and places of all bones for local turns q {bone: quaternion in its axes} and the shift of the hips."""
    D, X = np.empty((len(P.ORDER), 3, 3)), np.empty((len(P.ORDER), 3))
    ix = {n: i for i, n in enumerate(P.ORDER)}
    for i, n in enumerate(P.ORDER):
        p = P.PARENT[n]
        if p is None:
            D[i], X[i] = np.eye(3), P.HEAD[n]
            continue
        j = ix[p]
        R = P.RESTM[n]
        D[i] = D[j] @ R @ P.mat(q[n]) @ R.T if n in q else D[j]
        X[i] = X[j] + D[j] @ (P.HEAD[n] - P.HEAD[p] + (R @ s if n == "Hips" else 0))
    return D, X


def spin_z(M, a):
    R = P.rz(a)
    return M @ R.T


SIDES = ((25, 8), (100, 6))
_dummy = None


def scene(clip, t, world=False, dummy=None):
    """Meshes of the figure and the ball at time t of a clip. world: with the turn that the game adds."""
    global _dummy
    if dummy is None:
        _dummy = _dummy or Dummy()
        dummy = _dummy
    q, s = clip.at(t)
    D, X = fk(q, s)
    x, n = dummy.bent(D, X)
    ms = [[x, n, dummy.C, dummy.T]]
    b = clip.ball(t)
    if b is not None:
        bx, bn, bt, bc = striped_ball(b[3])
        ms.append([bx + V(*b[:3]), bn, bc, bt])
    if world and clip.spin:
        R = P.rz(clip.spin * 360 * t / clip.T)
        ms = [[x @ R.T, n @ R.T, c, t_] for x, n, c, t_ in ms]
    return ms


def times(clip, n):
    return np.linspace(0, clip.T, n + 1)[:-1] if clip.loop else np.linspace(0, clip.T, n)


def sheet(clip, n=8, w=196, h=250, sides=None, out=None, ts=None, at=(0, 0, 0.92), view=2.35):
    ts = times(clip, n) if ts is None else ts
    sides = sides or SIDES + (((0, 88, "world"),) if clip.spin else ())
    rows = []
    for sd in sides:
        world = len(sd) > 2 and sd[2] == "world"
        r = []
        for t in ts:
            g = clip.ground(t)
            if clip.spin and not world:
                a = math.radians(clip.spin * 360 * t / clip.T)
                g = (math.cos(a), -math.sin(a), 0, 0)          # the ground turns the other way under a figure that stands still
            el = sd[1]
            cam = camera(sd[0], el, 6.0, at if el < 60 else (0, 0, 0.6), w, h, view if el < 60 else 2.1)
            if el > 60:
                a = math.radians(sd[0])
                cam["u"] = np.cross(cam["d"], cam["r"])
            r.append(label(picture(scene(clip, t, world), cam, g, key=(sd[0] + 40, 45)), f"{clip.name} {t:.2f}"))
        rows.append(r)
    return save(grid(rows), out or f"{clip.name}.png")


def big(clip, n=8, side=(25, 8), out=None, w=392, h=440, view=2.2, at=(0, 0, 0.90), ts=None):
    """One view, large: two rows."""
    ts = times(clip, n) if ts is None else ts
    r = []
    for t in ts:
        g = clip.ground(t)
        if clip.spin:
            a = math.radians(clip.spin * 360 * t / clip.T)
            g = (math.cos(a), -math.sin(a), 0, 0)
        r.append(label(picture(scene(clip, t), camera(side[0], side[1], 6.0, at, w, h, view), g, key=(side[0] + 40, 45)), f"{clip.name} {t:.2f}"))
    k = (len(r) + 1) // 2
    if len(r) % 2:
        r.append(np.full_like(r[0], 200))
    return save(grid([r[:k], r[k:]]), out or f"big_{clip.name}.png")


def far(clips, n=8, out="far.png", dist=15.0, el=8):
    """As the rival sees it on a 1080 lines screen: 77 pixels for a metre."""
    rows = []
    for c in clips:
        r = []
        for t in times(c, n):
            cam = camera(0, el, dist, (0, 0, 1.0), 170, 190, 190 / 77)
            r.append(label(picture(scene(c, t, True), cam, c.ground(t) if not c.spin else (1, 0, 0, 0), key=(-35, 25), ss=3), f"{c.name} {t:.2f}"))
        rows.append(r)
    return save(grid(rows), out)


if __name__ == "__main__":
    import moves_make as M
    a = sys.argv[1:]
    if a and a[0] in ("real", "bruno", "oda"):
        who = a.pop(0)
        _dummy = Real(dict(real="You", bruno="Bruno", oda="Oda")[who])
        SHOTS = os.path.join(SHOTS, who)
        os.makedirs(SHOTS, exist_ok=True)
    mode = a.pop(0) if a and a[0] in ("far", "big", "back") else ""
    side = (float(a.pop(0)), float(a.pop(0))) if mode == "big" and a and a[0].lstrip("-").isdigit() else (25, 8)
    M.clip("ready")                                        # loads the list of clips
    names = a or [n for n in M.CLIPS if not n.endswith("_r")]
    cs = [M.clip(n) for n in names]
    if mode == "far":
        print(far(cs))
    elif mode == "big":
        for c in cs:
            print(big(c, side=side))
    elif mode == "back":                                   # as the player sees himself
        for c in cs:
            print(sheet(c, sides=((180, 14), (205, 8)), out=f"back_{c.name}.png"))
    else:
        for c in cs:
            print(sheet(c))
