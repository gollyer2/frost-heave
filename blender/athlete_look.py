"""A small renderer for quick looks: low warm sun, blue sky, shadows, painted textures, tinted dye. No Blender needed."""
import os
import sys
import math
import numpy as np
from numba import njit, prange
from lib import *

SHOTS = os.path.join(os.path.dirname(HERE), "shots", "athlete")


@njit(cache=True, fastmath=True)
def _gbuf(S, T, w, h, both):
    """Depth buffer: S = screen x, y, 1/depth. Triangle index and corner weights true to perspective."""
    tri = -np.ones((h, w), np.int32)
    z = np.zeros((h, w), np.float32)
    bc = np.zeros((h, w, 3), np.float32)
    for t in range(len(T)):
        a, b, c = T[t]
        x0, y0, x1, y1, x2, y2 = S[a, 0], S[a, 1], S[b, 0], S[b, 1], S[c, 0], S[c, 1]
        if S[a, 2] <= 0 or S[b, 2] <= 0 or S[c, 2] <= 0:
            continue
        det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(det) < 1e-9 or (det > 0 and not both):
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
def _depth(S, T, n):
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
def _lit(Z, n, u, v, d):
    s = 0.0
    for j in range(-2, 3):
        for i in range(-2, 3):
            a, b = int(u + i * 1.3), int(v + j * 1.3)
            if 0 <= a < n and 0 <= b < n:
                if Z[b, a] <= d + 0.005:
                    s += 1.0
            else:
                s += 1.0
    return s / 25.0


@njit(cache=True, fastmath=True)
def _tex(im, u, v, o):
    h, w = im.shape[0], im.shape[1]
    x, y = u * w - 0.5, (1 - v) * h - 0.5
    i, j = int(math.floor(x)), int(math.floor(y))
    fx, fy = x - i, y - j
    i0, i1 = min(max(i, 0), w - 1), min(max(i + 1, 0), w - 1)
    j0, j1 = min(max(j, 0), h - 1), min(max(j + 1, 0), h - 1)
    for k in range(3):
        o[k] = (im[j0, i0, k] * (1 - fx) + im[j0, i1, k] * fx) * (1 - fy) + (im[j1, i0, k] * (1 - fx) + im[j1, i1, k] * fx) * fy


@njit(cache=True, parallel=True, fastmath=True)
def _shade(tri, bc, X, N, T, U, M, mat, tex, b0, n0, o0, b1, n1, o1, cam, f, Lf, c0, sc, Z, KEY, SKY, GND, bg0, bg1, ground, out):
    """mat: per material r g b (tint, linear), metal, rough, texture set (-1 none, 0, 1), emptiness of the normal map."""
    h, w = tri.shape
    ns = Z.shape[0]
    for j in prange(h):
        e = np.empty(3)
        yy = j / max(h - 1, 1)
        for i in range(w):
            t = tri[j, i]
            if t < 0:
                for k in range(3):
                    out[j, i, k] = bg1[k] * (1 - yy) + bg0[k] * yy
                if ground:
                    dx, dy = (i + 0.5 - w / 2) / f, -(j + 0.5 - h / 2) / f
                    rx, ry, rz = -cam[3, 0] + dx * cam[1, 0] + dy * cam[2, 0], -cam[3, 1] + dx * cam[1, 1] + dy * cam[2, 1], -cam[3, 2] + dx * cam[1, 2] + dy * cam[2, 2]
                    if rz < -1e-3:
                        s = -cam[0, 2] / rz
                        gx, gy = cam[0, 0] + rx * s, cam[0, 1] + ry * s
                        far = min(math.sqrt(gx * gx + gy * gy) / 14, 1.0)
                        px, py, pz = gx - c0[0], gy - c0[1], 0.004 - c0[2]
                        lt = _lit(Z, ns, ns / 2 + (px * Lf[1, 0] + py * Lf[1, 1] + pz * Lf[1, 2]) * sc, ns / 2 + (px * Lf[2, 0] + py * Lf[2, 1] + pz * Lf[2, 2]) * sc, px * Lf[0, 0] + py * Lf[0, 1] + pz * Lf[0, 2])
                        for k in range(3):
                            sn = 0.86 if k == 0 else (0.89 if k == 1 else 0.96)
                            c_ = sn * (KEY[k] * (0.25 + 0.75 * Lf[0, 2]) * lt + SKY[k] * 0.9)
                            out[j, i, k] = c_ * (1 - far) + out[j, i, k] * far
                continue
            a, b, c = T[t]
            l0, l1, l2 = bc[j, i, 0], bc[j, i, 1], bc[j, i, 2]
            px, py, pz = X[a, 0] * l0 + X[b, 0] * l1 + X[c, 0] * l2, X[a, 1] * l0 + X[b, 1] * l1 + X[c, 1] * l2, X[a, 2] * l0 + X[b, 2] * l1 + X[c, 2] * l2
            nx, ny, nz = N[a, 0] * l0 + N[b, 0] * l1 + N[c, 0] * l2, N[a, 1] * l0 + N[b, 1] * l1 + N[c, 1] * l2, N[a, 2] * l0 + N[b, 2] * l1 + N[c, 2] * l2
            q = 1 / (math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9)
            nx, ny, nz = nx * q, ny * q, nz * q
            g1, g2, g3 = nx, ny, nz
            m = M[t]
            r0, gg0, bb0, me, ro, ts = mat[m, 0], mat[m, 1], mat[m, 2], mat[m, 3], mat[m, 4], mat[m, 5]
            ao = 1.0
            if tex and ts >= 0:
                u, v = U[a, 0] * l0 + U[b, 0] * l1 + U[c, 0] * l2, U[a, 1] * l0 + U[b, 1] * l1 + U[c, 1] * l2
                _tex(b0 if ts == 0 else b1, u, v, e)
                r0, gg0, bb0 = e[0] * r0, e[1] * gg0, e[2] * bb0
                if mat[m, 6] < 0.5:
                    _tex(o0 if ts == 0 else o1, u, v, e)
                    ao, ro, me = e[0] / 255, min(max(e[1] / 255, 0.06), 1.0), e[2] / 255
                    _tex(n0 if ts == 0 else n1, u, v, e)
                    tx, ty, tz = e[0] / 127.5 - 1, e[1] / 127.5 - 1, max(e[2] / 127.5 - 1, 0.05)
                    x1, y1, z1 = X[b, 0] - X[a, 0], X[b, 1] - X[a, 1], X[b, 2] - X[a, 2]
                    x2, y2, z2 = X[c, 0] - X[a, 0], X[c, 1] - X[a, 1], X[c, 2] - X[a, 2]
                    u1, v1, u2, v2 = U[b, 0] - U[a, 0], U[b, 1] - U[a, 1], U[c, 0] - U[a, 0], U[c, 1] - U[a, 1]
                    sg = 1.0 if u1 * v2 - u2 * v1 > 0 else -1.0
                    ax, ay, az = (x1 * v2 - x2 * v1) * sg, (y1 * v2 - y2 * v1) * sg, (z1 * v2 - z2 * v1) * sg
                    k0 = ax * nx + ay * ny + az * nz
                    ax, ay, az = ax - nx * k0, ay - ny * k0, az - nz * k0
                    q = 1 / (math.sqrt(ax * ax + ay * ay + az * az) + 1e-12)
                    ax, ay, az = ax * q, ay * q, az * q
                    bx, by, bz = (x2 * u1 - x1 * u2) * sg, (y2 * u1 - y1 * u2) * sg, (z2 * u1 - z1 * u2) * sg
                    k0 = bx * nx + by * ny + bz * nz
                    bx, by, bz = bx - nx * k0, by - ny * k0, bz - nz * k0
                    q = 1 / (math.sqrt(bx * bx + by * by + bz * bz) + 1e-12)
                    bx, by, bz = bx * q, by * q, bz * q
                    nx, ny, nz = ax * tx + bx * ty + nx * tz, ay * tx + by * ty + ny * tz, az * tx + bz * ty + nz * tz
                    q = 1 / (math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9)
                    nx, ny, nz = nx * q, ny * q, nz * q
            ox, oy, oz = px + g1 * 0.008 - c0[0], py + g2 * 0.008 - c0[1], pz + g3 * 0.008 - c0[2]
            lt = _lit(Z, ns, ns / 2 + (ox * Lf[1, 0] + oy * Lf[1, 1] + oz * Lf[1, 2]) * sc, ns / 2 + (ox * Lf[2, 0] + oy * Lf[2, 1] + oz * Lf[2, 2]) * sc, ox * Lf[0, 0] + oy * Lf[0, 1] + oz * Lf[0, 2])
            ndl = max(nx * Lf[0, 0] + ny * Lf[0, 1] + nz * Lf[0, 2], 0.0)
            vx, vy, vz = cam[0, 0] - px, cam[0, 1] - py, cam[0, 2] - pz
            q = 1 / math.sqrt(vx * vx + vy * vy + vz * vz)
            vx, vy, vz = vx * q, vy * q, vz * q
            hx, hy, hz = vx + Lf[0, 0], vy + Lf[0, 1], vz + Lf[0, 2]
            q = 1 / (math.sqrt(hx * hx + hy * hy + hz * hz) + 1e-9)
            hx, hy, hz = hx * q, hy * q, hz * q
            nh = max(nx * hx + ny * hy + nz * hz, 0.0)
            nv = min(max(nx * vx + ny * vy + nz * vz, 1e-3), 1.0)
            vh = min(max(vx * hx + vy * hy + vz * hz, 0.0), 1.0)
            al = max(ro, 0.08) ** 2
            D = al * al / (math.pi * (nh * nh * (al * al - 1) + 1) ** 2)
            kk = al / 2
            vis = 0.25 / max((nv * (1 - kk) + kk) * (max(ndl, 1e-3) * (1 - kk) + kk), 1e-3)
            fr5 = (1 - vh) ** 5
            fv5 = (1 - nv) ** 5
            hem = 0.5 + 0.5 * nz
            rz = 2 * nv * nz - vz
            rl = max((2 * nv * nx - vx) * Lf[0, 0] + (2 * nv * ny - vy) * Lf[0, 1] + 0.3, 0.0)
            en = min(max(0.5 + 1.2 * rz, 0.0), 1.0)
            for k in range(3):
                ab = r0 if k == 0 else (gg0 if k == 1 else bb0)
                f0 = ab * me + 0.04 * (1 - me)
                sp = (f0 + (1 - f0) * fr5) * D * vis * 3.14159
                x = (ab * (1 - me) + sp) * KEY[k] * ndl * lt
                x += ab * (1 - me) * (GND[k] * (1 - hem) + SKY[k] * hem) * ao
                sky = GND[k] * (1 - en) + (SKY[k] * 1.2 + KEY[k] * 0.10 * rl) * en
                x += sky * (f0 + max(1 - ro - f0, 0.0) * fv5) * ao * (1 - 0.65 * ro)
                out[j, i, k] = x


def lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def hexlin(h):
    h = h.lstrip("#")
    return lin([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


KEY, SKY, GND = lin([1.0, 0.84, 0.63]) * 2.6, lin([0.56, 0.68, 0.98]) * 0.95, lin([0.72, 0.76, 0.95]) * 0.62


def sundir(az, el):
    a, e = math.radians(az), math.radians(el)
    return V(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))


def camera(az, el, dist, at, w, h, fov=30.0):
    """az 0 looks at the front, 180 at the back, 90 at the athlete's left. fov: degrees from top to bottom."""
    d = sundir(az, el)
    r = unit(np.cross(V(0, 0, 1), d))
    return dict(o=V(*at) + d * dist, r=r, u=np.cross(d, r), d=d, f=0.5 * h / math.tan(math.radians(fov) / 2), w=w, h=h)


_T1 = np.zeros((1, 1, 3), np.float32)


def textures(base, normal, orm):
    lut = lin(np.arange(256) / 255.0).astype(np.float32)
    return [lut[np.asarray(base)], np.asarray(normal, np.float32), np.asarray(orm, np.float32)]


def render(X, N, T, M, mat, cam, U=None, tex=None, sun=(-50, 18), ss=2, ground=True, bg=((0.80, 0.84, 0.95), (0.52, 0.66, 0.90)), shadow=1200, both=False, expose=0.62, span=2.6):
    """sun: direction it comes from, relative to the camera (degrees to the right, height)."""
    w, h = cam["w"] * ss, cam["h"] * ss
    q = X - cam["o"]
    z = -(q @ cam["d"])
    iz = np.where(z > 0.05, 1 / np.maximum(z, 0.05), 0)
    S = np.stack([w / 2 + (q @ cam["r"]) * iz * cam["f"] * ss, h / 2 - (q @ cam["u"]) * iz * cam["f"] * ss, iz], 1)
    T, M = np.ascontiguousarray(T, np.int64), np.ascontiguousarray(M, np.int64)
    tri, zb, bc = _gbuf(S, T, w, h, both)
    caz = math.degrees(math.atan2(cam["d"][0], -cam["d"][1]))
    L = sundir(caz + sun[0], sun[1])
    lr = unit(np.cross(V(0, 0, 1), L))
    lu = np.cross(L, lr)
    c0 = X.mean(0)
    sc = shadow / span
    d = X - c0
    Z = _depth(np.stack([shadow / 2 + (d @ lr) * sc, shadow / 2 + (d @ lu) * sc, d @ L], 1), T, shadow)
    out = np.empty((h, w, 3), np.float32)
    c = lambda a: np.ascontiguousarray(a, np.float32)
    t = tex or [[_T1] * 3, [_T1] * 3]
    _shade(tri, bc, c(X), c(N), T, c(U if U is not None else np.zeros((len(X), 2))), M, c(mat), tex is not None, *t[0], *t[1], np.stack([cam["o"], cam["r"], cam["u"], cam["d"]]), float(cam["f"] * ss),
           np.stack([L, lr, lu]), c0, float(sc), Z, KEY, SKY, GND, lin(np.array(bg[0])), lin(np.array(bg[1])), ground, out)
    x = out * expose
    img = srgb((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14)) if False else srgb(x / (1 + 0.22 * x) * 1.12)
    img = img.astype(np.float32).reshape(cam["h"], ss, cam["w"], ss, 3).mean((1, 3))
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def clay(meshes, views, name, w=520, h=760, cols=4, fov=22, sun=(-50, 24), both=True, ss=2):
    """Untextured picture of meshes [(P, T, colour) or (P, T, colour, N)] from several sides. views: (azimuth, height, distance, target)."""
    X, N, T, M, mat, b = [], [], [], [], [], 0
    for i, m in enumerate(meshes):
        P, F = np.asarray(m[0], float), split(np.asarray(m[1]))
        X.append(P)
        N.append(m[3] if len(m) > 3 and m[3] is not None else smooth_normals(P, F))
        T.append(F + b)
        M.append(np.full(len(F), i))
        mat.append([*hexlin(m[2]), 0.0, 0.8, -1, 0])
        b += len(P)
    X, N, T, M = (np.concatenate(a) for a in (X, N, T, M))
    ims = [render(X, N, T, M, np.array(mat), camera(az, el, d, at, w, h, fov), sun=sun, both=both, ss=ss) for az, el, d, at in views]
    return save(grid(ims, cols), name)


def grid(ims, cols):
    h, w = ims[0].shape[:2]
    rows = (len(ims) + cols - 1) // cols
    G = np.full((rows * h, cols * w, 3), 255, np.uint8)
    for i, im in enumerate(ims):
        r, c = divmod(i, cols)
        G[r * h:r * h + im.shape[0], c * w:c * w + im.shape[1]] = im
    return G


def label(im, text):
    from PIL import Image, ImageDraw
    i = Image.fromarray(im)
    ImageDraw.Draw(i).text((6, 4), text, fill=(20, 24, 50))
    return np.asarray(i)


def save(im, name):
    from PIL import Image
    os.makedirs(SHOTS, exist_ok=True)
    p = os.path.join(SHOTS, name)
    Image.fromarray(im).save(p)
    return p


BODY = [(0, 4, 5.2, (0, 0, 0.92)), (180, 6, 5.2, (0, 0, 0.92)), (90, 4, 5.2, (0, 0, 0.92)), (38, 8, 5.2, (0, 0, 0.92))]
