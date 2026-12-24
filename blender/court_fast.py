"""Compiled helpers (numba, plain Python): surface nets, mesh thinning, texture raster, occlusion rays, noise."""
import math
import numpy as np
from numba import njit, prange


# ---------------------------------------------------------------- meshing

@njit(cache=True)
def surface_nets(D):
    """Quads of the zero surface of D (index space). Outside is positive; faces look outwards."""
    nx, ny, nz = D.shape
    idx = -np.ones((nx, ny, nz), np.int32)
    n = 0
    for i in range(nx - 1):
        for j in range(ny - 1):
            for k in range(nz - 1):
                s = 0
                for a in range(2):
                    for b in range(2):
                        for c in range(2):
                            s += D[i + a, j + b, k + c] < 0
                if 0 < s < 8:
                    idx[i, j, k] = n
                    n += 1
    V = np.empty((n, 3), np.float64)
    for i in range(nx - 1):
        for j in range(ny - 1):
            for k in range(nz - 1):
                q = idx[i, j, k]
                if q < 0:
                    continue
                sx = sy = sz = 0.0
                m = 0
                for a in range(2):
                    for b in range(2):
                        u, v = D[i, j + a, k + b], D[i + 1, j + a, k + b]
                        if (u < 0) != (v < 0):
                            sx += u / (u - v)
                            sy += a
                            sz += b
                            m += 1
                        u, v = D[i + a, j, k + b], D[i + a, j + 1, k + b]
                        if (u < 0) != (v < 0):
                            sx += a
                            sy += u / (u - v)
                            sz += b
                            m += 1
                        u, v = D[i + a, j + b, k], D[i + a, j + b, k + 1]
                        if (u < 0) != (v < 0):
                            sx += a
                            sy += b
                            sz += u / (u - v)
                            m += 1
                V[q, 0], V[q, 1], V[q, 2] = i + sx / m, j + sy / m, k + sz / m
    f = 0
    F = np.empty((3 * n + 8, 4), np.int32)
    for i in range(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                a = D[i, j, k] < 0
                if a != (D[i + 1, j, k] < 0):
                    q = (idx[i, j - 1, k - 1], idx[i, j, k - 1], idx[i, j, k], idx[i, j - 1, k])
                    F[f, 0], F[f, 1], F[f, 2], F[f, 3] = q if a else (q[3], q[2], q[1], q[0])
                    f += 1
                if a != (D[i, j + 1, k] < 0):
                    q = (idx[i - 1, j, k - 1], idx[i - 1, j, k], idx[i, j, k], idx[i, j, k - 1])
                    F[f, 0], F[f, 1], F[f, 2], F[f, 3] = q if a else (q[3], q[2], q[1], q[0])
                    f += 1
                if a != (D[i, j, k + 1] < 0):
                    q = (idx[i - 1, j - 1, k], idx[i, j - 1, k], idx[i, j, k], idx[i - 1, j, k])
                    F[f, 0], F[f, 1], F[f, 2], F[f, 3] = q if a else (q[3], q[2], q[1], q[0])
                    f += 1
    return V, F[:f]


# ---------------------------------------------------------------- thinning (quadric edge collapse)

@njit(cache=True, fastmath=True)
def _cost(Q, V, a, b, out):
    q0 = Q[a, 0] + Q[b, 0]
    q1 = Q[a, 1] + Q[b, 1]
    q2 = Q[a, 2] + Q[b, 2]
    q3 = Q[a, 3] + Q[b, 3]
    q4 = Q[a, 4] + Q[b, 4]
    q5 = Q[a, 5] + Q[b, 5]
    q6 = Q[a, 6] + Q[b, 6]
    q7 = Q[a, 7] + Q[b, 7]
    q8 = Q[a, 8] + Q[b, 8]
    q9 = Q[a, 9] + Q[b, 9]
    c00 = q4 * q7 - q5 * q5
    c01 = q2 * q5 - q1 * q7
    c02 = q1 * q5 - q2 * q4
    det = q0 * c00 + q1 * c01 + q2 * c02
    mx, my, mz = (V[a, 0] + V[b, 0]) / 2, (V[a, 1] + V[b, 1]) / 2, (V[a, 2] + V[b, 2]) / 2
    ex, ey, ez = V[a, 0] - V[b, 0], V[a, 1] - V[b, 1], V[a, 2] - V[b, 2]
    l2 = ex * ex + ey * ey + ez * ez
    x, y, z = mx, my, mz
    tr = q0 + q4 + q7
    if det > 1e-5 * tr * tr * tr:
        c11 = q0 * q7 - q2 * q2
        c12 = q1 * q2 - q0 * q5
        c22 = q0 * q4 - q1 * q1
        x = -(c00 * q3 + c01 * q6 + c02 * q8) / det
        y = -(c01 * q3 + c11 * q6 + c12 * q8) / det
        z = -(c02 * q3 + c12 * q6 + c22 * q8) / det
        if (x - mx) ** 2 + (y - my) ** 2 + (z - mz) ** 2 > 2.2 * l2:
            x, y, z = mx, my, mz
    out[0], out[1], out[2] = x, y, z
    e = (q0 * x * x + 2 * q1 * x * y + 2 * q2 * x * z + 2 * q3 * x + q4 * y * y + 2 * q5 * y * z + 2 * q6 * y + q7 * z * z + 2 * q8 * z + q9)
    return max(e, 0.0), l2


@njit(cache=True)
def _push(hc, ha, hb, hs, n, c, a, b, s):
    i = n
    while i > 0:
        p = (i - 1) >> 1
        if hc[p] <= c:
            break
        hc[i], ha[i], hb[i], hs[i] = hc[p], ha[p], hb[p], hs[p]
        i = p
    hc[i], ha[i], hb[i], hs[i] = c, a, b, s
    return n + 1


@njit(cache=True)
def _pop(hc, ha, hb, hs, n):
    c, a, b, s = hc[0], ha[0], hb[0], hs[0]
    n -= 1
    C, A, B, S = hc[n], ha[n], hb[n], hs[n]
    i = 0
    while True:
        l = 2 * i + 1
        if l >= n:
            break
        if l + 1 < n and hc[l + 1] < hc[l]:
            l += 1
        if hc[l] >= C:
            break
        hc[i], ha[i], hb[i], hs[i] = hc[l], ha[l], hb[l], hs[l]
        i = l
    hc[i], ha[i], hb[i], hs[i] = C, A, B, S
    return c, a, b, s, n


@njit(cache=True)
def thin(V, T, target, even):
    """Collapse edges until about `target` triangles are left. `even` > 0 favours well shaped triangles."""
    V = V.copy()
    T = T.copy()
    nv, nt = len(V), len(T)
    Q = np.zeros((nv, 10))
    head = -np.ones(nv, np.int64)
    tail = -np.ones(nv, np.int64)
    nxt = -np.ones(3 * nt, np.int64)
    dead = np.zeros(nt, np.bool_)
    gone = np.zeros(nv, np.bool_)
    stamp = np.zeros(nv, np.int64)
    fn = np.empty(3)
    for t in range(nt):
        a, b, c = T[t]
        ux, uy, uz = V[b, 0] - V[a, 0], V[b, 1] - V[a, 1], V[b, 2] - V[a, 2]
        wx, wy, wz = V[c, 0] - V[a, 0], V[c, 1] - V[a, 1], V[c, 2] - V[a, 2]
        nx, ny, nz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
        l = math.sqrt(nx * nx + ny * ny + nz * nz)
        if l < 1e-16:
            l = 1e-16
        nx, ny, nz = nx / l, ny / l, nz / l
        d = -(nx * V[a, 0] + ny * V[a, 1] + nz * V[a, 2])
        w = l * 0.5
        for k in range(3):
            v = T[t, k]
            Q[v, 0] += w * nx * nx
            Q[v, 1] += w * nx * ny
            Q[v, 2] += w * nx * nz
            Q[v, 3] += w * nx * d
            Q[v, 4] += w * ny * ny
            Q[v, 5] += w * ny * nz
            Q[v, 6] += w * ny * d
            Q[v, 7] += w * nz * nz
            Q[v, 8] += w * nz * d
            Q[v, 9] += w * d * d
            q = 3 * t + k
            if head[v] < 0:
                head[v] = q
            else:
                nxt[tail[v]] = q
            tail[v] = q
    mark = np.zeros(nv, np.int64)
    tick = 1
    cap = 64 * nv + 1024
    hc = np.empty(cap)
    ha = np.empty(cap, np.int64)
    hb = np.empty(cap, np.int64)
    hs = np.empty(cap, np.int64)
    n = 0
    pos = np.empty(3)
    # open borders get walls that hold them in place
    for t in range(nt):
        for k in range(3):
            a, b = T[t, k], T[t, (k + 1) % 3]
            cnt = 0
            q = head[a]
            while q >= 0:
                f = q // 3
                if T[f, 0] == b or T[f, 1] == b or T[f, 2] == b:
                    cnt += 1
                q = nxt[q]
            if cnt == 1:
                c = T[t, (k + 2) % 3]
                ux, uy, uz = V[b, 0] - V[a, 0], V[b, 1] - V[a, 1], V[b, 2] - V[a, 2]
                wx, wy, wz = V[c, 0] - V[a, 0], V[c, 1] - V[a, 1], V[c, 2] - V[a, 2]
                nx, ny, nz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
                mx, my, mz = ny * uz - nz * uy, nz * ux - nx * uz, nx * uy - ny * ux
                l = math.sqrt(mx * mx + my * my + mz * mz) + 1e-18
                mx, my, mz = mx / l, my / l, mz / l
                d = -(mx * V[a, 0] + my * V[a, 1] + mz * V[a, 2])
                w = 3.0 * (ux * ux + uy * uy + uz * uz)
                for v in (a, b):
                    Q[v, 0] += w * mx * mx
                    Q[v, 1] += w * mx * my
                    Q[v, 2] += w * mx * mz
                    Q[v, 3] += w * mx * d
                    Q[v, 4] += w * my * my
                    Q[v, 5] += w * my * mz
                    Q[v, 6] += w * my * d
                    Q[v, 7] += w * mz * mz
                    Q[v, 8] += w * mz * d
                    Q[v, 9] += w * d * d
    for t in range(nt):
        for k in range(3):
            a, b = T[t, k], T[t, (k + 1) % 3]
            if a < b or True:
                if a > b:
                    # only push once per edge when the twin exists
                    twin = False
                    q = head[a]
                    while q >= 0:
                        f = q // 3
                        if f != t and (T[f, 0] == b or T[f, 1] == b or T[f, 2] == b):
                            twin = True
                            break
                        q = nxt[q]
                    if twin:
                        continue
                e, l2 = _cost(Q, V, a, b, pos)
                n = _push(hc, ha, hb, hs, n, e + even * l2 * l2, a, b, 0)
    left = nt
    while left > target and n > 0:
        c, a, b, s, n = _pop(hc, ha, hb, hs, n)
        if gone[a] or gone[b] or stamp[a] + stamp[b] != s:
            continue
        # common neighbours
        tick += 1
        q = head[a]
        while q >= 0:
            f = q // 3
            if not dead[f]:
                for k in range(3):
                    mark[T[f, k]] = tick
            q = nxt[q]
        mark[a] = mark[b] = 0
        common = 0
        shared = 0
        tick2 = tick
        q = head[b]
        seen = tick + 1
        tick += 1
        while q >= 0:
            f = q // 3
            if not dead[f]:
                if T[f, 0] == a or T[f, 1] == a or T[f, 2] == a:
                    shared += 1
                for k in range(3):
                    v = T[f, k]
                    if mark[v] == tick2:
                        mark[v] = seen
                        common += 1
            q = nxt[q]
        if common != shared or shared == 0:
            continue
        _cost(Q, V, a, b, pos)
        ok = True
        for v in (a, b):
            q = head[v]
            while q >= 0 and ok:
                f = q // 3
                if not dead[f]:
                    x, y, z = T[f]
                    ha_ = (x == a or y == a or z == a)
                    hb_ = (x == b or y == b or z == b)
                    if not (ha_ and hb_):
                        k = q % 3
                        p1, p2 = T[f, (k + 1) % 3], T[f, (k + 2) % 3]
                        e1x, e1y, e1z = V[p1, 0] - pos[0], V[p1, 1] - pos[1], V[p1, 2] - pos[2]
                        e2x, e2y, e2z = V[p2, 0] - pos[0], V[p2, 1] - pos[1], V[p2, 2] - pos[2]
                        nx, ny, nz = e1y * e2z - e1z * e2y, e1z * e2x - e1x * e2z, e1x * e2y - e1y * e2x
                        o1x, o1y, o1z = V[p1, 0] - V[v, 0], V[p1, 1] - V[v, 1], V[p1, 2] - V[v, 2]
                        o2x, o2y, o2z = V[p2, 0] - V[v, 0], V[p2, 1] - V[v, 1], V[p2, 2] - V[v, 2]
                        mx, my, mz = o1y * o2z - o1z * o2y, o1z * o2x - o1x * o2z, o1x * o2y - o1y * o2x
                        ln = math.sqrt(nx * nx + ny * ny + nz * nz)
                        lm = math.sqrt(mx * mx + my * my + mz * mz)
                        if nx * mx + ny * my + nz * mz < 0.25 * ln * lm:
                            ok = False
                        l1 = e1x * e1x + e1y * e1y + e1z * e1z
                        l2 = e2x * e2x + e2y * e2y + e2z * e2z
                        if ln < 0.04 * max(l1, l2):
                            ok = False
                q = nxt[q]
        if not ok:
            continue
        # collapse b into a
        V[a, 0], V[a, 1], V[a, 2] = pos[0], pos[1], pos[2]
        for k in range(10):
            Q[a, k] += Q[b, k]
        q = head[b]
        while q >= 0:
            f = q // 3
            if not dead[f]:
                if T[f, 0] == a or T[f, 1] == a or T[f, 2] == a:
                    dead[f] = True
                    left -= 1
                else:
                    T[f, q % 3] = a
            q = nxt[q]
        nxt[tail[a]] = head[b]
        tail[a] = tail[b]
        gone[b] = True
        stamp[a] += 1
        tick += 1
        q = head[a]
        while q >= 0:
            f = q // 3
            if not dead[f]:
                for k in range(3):
                    v = T[f, k]
                    if v != a and mark[v] != tick:
                        mark[v] = tick
                        if n < cap - 2:
                            e, l2 = _cost(Q, V, a, v, pos)
                            n = _push(hc, ha, hb, hs, n, e + even * l2 * l2, a, v, stamp[a] + stamp[v])
            q = nxt[q]
    mp = -np.ones(nv, np.int64)
    m = 0
    out = np.empty((left, 3), np.int64)
    r = 0
    for t in range(nt):
        if not dead[t]:
            for k in range(3):
                v = T[t, k]
                if mp[v] < 0:
                    mp[v] = m
                    m += 1
                out[r, k] = mp[v]
            r += 1
    Vo = np.empty((m, 3))
    for v in range(nv):
        if mp[v] >= 0:
            Vo[mp[v]] = V[v]
    return Vo, out[:r]


def decimate(P, F, target, even=0.0):
    F = np.asarray(F)
    T = np.vstack([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]) if F.shape[1] == 4 else F
    s = 1.0 / max(np.ptp(P, 0).max(), 1e-9)
    c = P.mean(0)
    v, t = thin((np.asarray(P, np.float64) - c) * s, T.astype(np.int64), int(target), even)
    return v / s + c, t


# ---------------------------------------------------------------- texture raster

@njit(cache=True)
def raster(ST, T, A, size, prio, pad):
    """Interpolate vertex attributes A over the triangles in texture space.
    ST in pixels (x right, y up). Returns attributes, triangle index (-1 = empty). Higher prio wins."""
    m = A.shape[1]
    out = np.zeros((size[1], size[0], m), np.float32)
    tri = -np.ones((size[1], size[0]), np.int32)
    best = np.full((size[1], size[0]), -1e9, np.float32)
    for t in range(len(T)):
        a, b, c = T[t]
        x0, y0, x1, y1, x2, y2 = ST[a, 0], ST[a, 1], ST[b, 0], ST[b, 1], ST[c, 0], ST[c, 1]
        det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(det) < 1e-9:
            continue
        i0 = max(0, int(math.floor(min(x0, x1, x2) - pad)))
        i1 = min(size[0] - 1, int(math.ceil(max(x0, x1, x2) + pad)))
        j0 = max(0, int(math.floor(min(y0, y1, y2) - pad)))
        j1 = min(size[1] - 1, int(math.ceil(max(y0, y1, y2) + pad)))
        e0 = math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2) / abs(det) * pad
        e1 = math.sqrt((x2 - x0) ** 2 + (y2 - y0) ** 2) / abs(det) * pad
        e2 = math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2) / abs(det) * pad
        for j in range(j0, j1 + 1):
            py = j + 0.5
            for i in range(i0, i1 + 1):
                px = i + 0.5
                l1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / det
                l2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / det
                l0 = 1 - l1 - l2
                if l0 < -e0 or l1 < -e1 or l2 < -e2:
                    continue
                inside = min(l0 / max(e0, 1e-9), l1 / max(e1, 1e-9), l2 / max(e2, 1e-9), 0.0)
                s = inside * 1000 + prio[t]
                if tri[j, i] >= 0 and s <= best[j, i]:
                    continue
                best[j, i] = s
                tri[j, i] = t
                for k in range(m):
                    out[j, i, k] = l0 * A[a, k] + l1 * A[b, k] + l2 * A[c, k]
    return out, tri


# ---------------------------------------------------------------- rays

@njit(cache=True)
def _build(lo, hi, cen):
    """Median split tree over boxes. Leaves hold up to 4 triangles."""
    n = len(cen)
    order = np.arange(n)
    nlo = np.empty((2 * n + 1, 3))
    nhi = np.empty((2 * n + 1, 3))
    left = -np.ones(2 * n + 1, np.int64)
    first = np.zeros(2 * n + 1, np.int64)
    count = np.zeros(2 * n + 1, np.int64)
    st = np.empty((128, 3), np.int64)
    sp = 1
    st[0] = np.array([0, 0, n])
    used = 1
    while sp > 0:
        sp -= 1
        nd, a, b = st[sp]
        for k in range(3):
            nlo[nd, k] = 1e18
            nhi[nd, k] = -1e18
        cl = np.full(3, 1e18)
        ch = np.full(3, -1e18)
        for i in range(a, b):
            q = order[i]
            for k in range(3):
                nlo[nd, k] = min(nlo[nd, k], lo[q, k])
                nhi[nd, k] = max(nhi[nd, k], hi[q, k])
                cl[k] = min(cl[k], cen[q, k])
                ch[k] = max(ch[k], cen[q, k])
        if b - a <= 4:
            first[nd], count[nd] = a, b - a
            continue
        ax = 0
        for k in range(1, 3):
            if ch[k] - cl[k] > ch[ax] - cl[ax]:
                ax = k
        sub = order[a:b].copy()
        o = np.argsort(cen[sub, ax])
        order[a:b] = sub[o]
        m = (a + b) // 2
        left[nd] = used
        st[sp] = np.array([used, a, m])
        st[sp + 1] = np.array([used + 1, m, b])
        sp += 2
        used += 2
    return nlo[:used], nhi[:used], left[:used], first[:used], count[:used], order


@njit(cache=True, fastmath=True)
def _hit(o, d, tmax, V0, E1, E2, nlo, nhi, left, first, count, order, skip, grp, mask):
    st = np.empty(64, np.int64)
    sp = 1
    st[0] = 0
    ix, iy, iz = 1 / (d[0] if abs(d[0]) > 1e-12 else 1e-12), 1 / (d[1] if abs(d[1]) > 1e-12 else 1e-12), 1 / (d[2] if abs(d[2]) > 1e-12 else 1e-12)
    best = tmax
    while sp > 0:
        sp -= 1
        nd = st[sp]
        a, b = (nlo[nd, 0] - o[0]) * ix, (nhi[nd, 0] - o[0]) * ix
        t0, t1 = min(a, b), max(a, b)
        a, b = (nlo[nd, 1] - o[1]) * iy, (nhi[nd, 1] - o[1]) * iy
        t0, t1 = max(t0, min(a, b)), min(t1, max(a, b))
        a, b = (nlo[nd, 2] - o[2]) * iz, (nhi[nd, 2] - o[2]) * iz
        t0, t1 = max(t0, min(a, b)), min(t1, max(a, b))
        if t1 < max(t0, 0) or t0 > best:
            continue
        if left[nd] >= 0:
            st[sp] = left[nd]
            st[sp + 1] = left[nd] + 1
            sp += 2
            continue
        for i in range(first[nd], first[nd] + count[nd]):
            q = order[i]
            if q == skip or not mask[grp[q]]:
                continue
            px = d[1] * E2[q, 2] - d[2] * E2[q, 1]
            py = d[2] * E2[q, 0] - d[0] * E2[q, 2]
            pz = d[0] * E2[q, 1] - d[1] * E2[q, 0]
            det = E1[q, 0] * px + E1[q, 1] * py + E1[q, 2] * pz
            if abs(det) < 1e-14:
                continue
            inv = 1 / det
            sx, sy, sz = o[0] - V0[q, 0], o[1] - V0[q, 1], o[2] - V0[q, 2]
            u = (sx * px + sy * py + sz * pz) * inv
            if u < 0 or u > 1:
                continue
            qx = sy * E1[q, 2] - sz * E1[q, 1]
            qy = sz * E1[q, 0] - sx * E1[q, 2]
            qz = sx * E1[q, 1] - sy * E1[q, 0]
            v = (d[0] * qx + d[1] * qy + d[2] * qz) * inv
            if v < 0 or u + v > 1:
                continue
            t = (E2[q, 0] * qx + E2[q, 1] * qy + E2[q, 2] * qz) * inv
            if 1e-5 < t < best:
                best = t
    return best


@njit(cache=True, parallel=True, fastmath=True)
def occlusion(X, N, tri, V0, E1, E2, tree, grp, masks, mask_of, rays, reach, seed):
    """Openness of each point, 0..1, with a soft distance falloff, and openness towards the sky."""
    nlo, nhi, left, first, count, order = tree
    n = len(X)
    out = np.empty((n, 2), np.float32)
    ga = math.pi * (3 - math.sqrt(5))
    for i in prange(n):
        nx, ny, nz = N[i]
        if abs(nz) < 0.9:
            tx, ty, tz = -ny, nx, 0.0
        else:
            tx, ty, tz = 0.0, -nz, ny
        l = math.sqrt(tx * tx + ty * ty + tz * tz)
        tx, ty, tz = tx / l, ty / l, tz / l
        bx, by, bz = ny * tz - nz * ty, nz * tx - nx * tz, nx * ty - ny * tx
        rot = ((i * 0.61803398875 + seed) % 1.0) * math.tau
        o = np.array([X[i, 0] + nx * 8e-4, X[i, 1] + ny * 8e-4, X[i, 2] + nz * 8e-4])
        d = np.empty(3)
        s = 0.0
        k = 0.0
        kw = 1e-6
        mask = masks[mask_of[i]]
        for r in range(rays):
            u = (r + 0.5) / rays
            a = r * ga + rot
            q = math.sqrt(u)
            z = math.sqrt(1 - u)
            c, e = q * math.cos(a), q * math.sin(a)
            d[0], d[1], d[2] = tx * c + bx * e + nx * z, ty * c + by * e + ny * z, tz * c + bz * e + nz * z
            t = _hit(o, d, reach, V0, E1, E2, nlo, nhi, left, first, count, order, tri[i], grp, mask)
            v = 1.0 if t >= reach else (t / reach) ** 0.6 * 0.85
            s += v
            w = max(d[2] + 0.25, 0.0)
            k += v * w
            kw += w
        out[i, 0] = s / rays
        out[i, 1] = k / rays * 2.0
    return out


def rays_setup(P, T, grp):
    V0, E1, E2 = P[T[:, 0]], P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]
    q = P[T]
    lo, hi = q.min(1), q.max(1)
    return V0, E1, E2, _build(lo, hi, (lo + hi) / 2), np.asarray(grp, np.int64)


# -------------------------------------------------------------------------------- simplification

@njit(cache=True)
def _qcost(q, x, y, z):
    return (q[0] * x * x + 2 * q[1] * x * y + 2 * q[2] * x * z + 2 * q[3] * x + q[4] * y * y + 2 * q[5] * y * z + 2 * q[6] * y
            + q[7] * z * z + 2 * q[8] * z + q[9])


@njit(cache=True)
def _best(P, Q, a, b, reg):
    q = Q[a] + Q[b]
    ax, ay, az = P[a, 0], P[a, 1], P[a, 2]
    bx, by, bz = P[b, 0], P[b, 1], P[b, 2]
    mx, my, mz = (ax + bx) * 0.5, (ay + by) * 0.5, (az + bz) * 0.5
    l2 = (ax - bx) ** 2 + (ay - by) ** 2 + (az - bz) ** 2
    bc, x, y, z = _qcost(q, mx, my, mz), mx, my, mz
    for (u, v, w) in ((ax, ay, az), (bx, by, bz)):
        c = _qcost(q, u, v, w)
        if c < bc:
            bc, x, y, z = c, u, v, w
    det = q[0] * (q[4] * q[7] - q[5] * q[5]) - q[1] * (q[1] * q[7] - q[5] * q[2]) + q[2] * (q[1] * q[5] - q[4] * q[2])
    s = (q[0] + q[4] + q[7]) / 3
    if abs(det) > 1e-4 * s * s * s and s > 0:
        u = -(q[3] * (q[4] * q[7] - q[5] * q[5]) - q[1] * (q[6] * q[7] - q[5] * q[8]) + q[2] * (q[6] * q[5] - q[4] * q[8])) / det
        v = -(q[0] * (q[6] * q[7] - q[8] * q[5]) - q[3] * (q[1] * q[7] - q[5] * q[2]) + q[2] * (q[1] * q[8] - q[6] * q[2])) / det
        w = -(q[0] * (q[4] * q[8] - q[5] * q[6]) - q[1] * (q[1] * q[8] - q[6] * q[2]) + q[3] * (q[1] * q[5] - q[4] * q[2])) / det
        if (u - mx) ** 2 + (v - my) ** 2 + (w - mz) ** 2 < l2 * 2.0:
            c = _qcost(q, u, v, w)
            if c < bc:
                bc, x, y, z = c, u, v, w
    return max(bc, 0.0) + reg * l2, x, y, z


@njit(cache=True)
def _push2(hc, hi, n, c, a, b, sa, sb):
    i = n
    while i > 0:
        p = (i - 1) >> 1
        if hc[p] <= c:
            break
        hc[i] = hc[p]
        hi[i] = hi[p]
        i = p
    hc[i] = c
    hi[i, 0], hi[i, 1], hi[i, 2], hi[i, 3] = a, b, sa, sb
    return n + 1


@njit(cache=True)
def _pop2(hc, hi, n):
    n -= 1
    c = hc[n]
    a, b, sa, sb = hi[n, 0], hi[n, 1], hi[n, 2], hi[n, 3]
    i = 0
    while True:
        k = 2 * i + 1
        if k >= n:
            break
        if k + 1 < n and hc[k + 1] < hc[k]:
            k += 1
        if hc[k] >= c:
            break
        hc[i] = hc[k]
        hi[i] = hi[k]
        i = k
    hc[i] = c
    hi[i, 0], hi[i, 1], hi[i, 2], hi[i, 3] = a, b, sa, sb
    return n


@njit(cache=True)
def _simplify(P, T, W, B, target, bw, reg, flip):
    n, m = len(P), len(T)
    P, T = P.copy(), T.copy()
    Q = np.zeros((n, 10))
    alive = np.ones(m, np.bool_)
    head, tail = np.full(n, -1, np.int64), np.full(n, -1, np.int64)
    nxt = np.full(3 * m, -1, np.int64)
    for t in range(m):
        for k in range(3):
            v, c = T[t, k], 3 * t + k
            if head[v] < 0:
                head[v] = c
            else:
                nxt[tail[v]] = c
            tail[v] = c
    pl = np.zeros(4)
    qq = np.zeros(10)
    for t in range(m):
        a, b, c = P[T[t, 0]], P[T[t, 1]], P[T[t, 2]]
        nn = np.cross(b - a, c - a)
        L = math.sqrt(nn[0] ** 2 + nn[1] ** 2 + nn[2] ** 2)
        if L < 1e-14:
            continue
        nn = nn / L
        d = -(nn[0] * a[0] + nn[1] * a[1] + nn[2] * a[2])
        qq[0], qq[1], qq[2], qq[3], qq[4] = nn[0] * nn[0], nn[0] * nn[1], nn[0] * nn[2], nn[0] * d, nn[1] * nn[1]
        qq[5], qq[6], qq[7], qq[8], qq[9] = nn[1] * nn[2], nn[1] * d, nn[2] * nn[2], nn[2] * d, d * d
        for k in range(3):
            Q[T[t, k]] += qq * (L * 0.5 * W[T[t, k]])
    for i in range(len(B)):
        t, k = B[i, 0], B[i, 1]
        ia, ib = T[t, k], T[t, (k + 1) % 3]
        a, b = P[ia], P[ib]
        nn = np.cross(P[T[t, 1]] - P[T[t, 0]], P[T[t, 2]] - P[T[t, 0]])
        e = b - a
        nn = np.cross(e, nn)
        L = math.sqrt(nn[0] ** 2 + nn[1] ** 2 + nn[2] ** 2)
        if L < 1e-14:
            continue
        nn = nn / L
        d = -(nn[0] * a[0] + nn[1] * a[1] + nn[2] * a[2])
        w = bw * (e[0] ** 2 + e[1] ** 2 + e[2] ** 2)
        qq[0], qq[1], qq[2], qq[3], qq[4] = nn[0] * nn[0], nn[0] * nn[1], nn[0] * nn[2], nn[0] * d, nn[1] * nn[1]
        qq[5], qq[6], qq[7], qq[8], qq[9] = nn[1] * nn[2], nn[1] * d, nn[2] * nn[2], nn[2] * d, d * d
        Q[ia] += qq * w
        Q[ib] += qq * w
    ver = np.zeros(n, np.int64)
    cap = 3 * m + 14 * n + 64
    hc, hi = np.empty(cap), np.empty((cap, 4), np.int64)
    hn = 0
    mark = np.zeros(n, np.int64)
    stamp = 0
    for a in range(n):
        stamp += 1
        c = head[a]
        while c >= 0:
            t = c // 3
            for k in range(3):
                b = T[t, k]
                if b > a and mark[b] != stamp:
                    mark[b] = stamp
                    co, x, y, z = _best(P, Q, a, b, reg)
                    hn = _push2(hc, hi, hn, co, a, b, 0, 0)
            c = nxt[c]
    left = m
    while left > target and hn > 0:
        a, b, sa, sb = hi[0, 0], hi[0, 1], hi[0, 2], hi[0, 3]
        hn = _pop2(hc, hi, hn)
        if ver[a] != sa or ver[b] != sb:
            continue
        co, x, y, z = _best(P, Q, a, b, reg)
        # neighbours in common must be exactly those across the shared faces
        stamp += 1
        c = head[a]
        shared = 0
        while c >= 0:
            t = c // 3
            if alive[t]:
                hb = False
                for k in range(3):
                    mark[T[t, k]] = stamp
                    hb |= T[t, k] == b
                shared += hb
            c = nxt[c]
        if shared == 0:
            continue
        common = 0
        c = head[b]
        s2 = stamp + 1
        while c >= 0:
            t = c // 3
            if alive[t]:
                for k in range(3):
                    v = T[t, k]
                    if v != a and v != b and mark[v] == stamp:
                        mark[v] = s2
                        common += 1
            c = nxt[c]
        stamp = s2
        if common > shared:
            continue
        ok = True
        for who, oth in ((a, b), (b, a)):
            c = head[who]
            while c >= 0 and ok:
                t = c // 3
                if alive[t]:
                    i0, i1, i2 = T[t, 0], T[t, 1], T[t, 2]
                    if i0 != oth and i1 != oth and i2 != oth:
                        k = c % 3
                        p1, p2 = P[T[t, (k + 1) % 3]], P[T[t, (k + 2) % 3]]
                        ex, ey, ez = p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2]
                        o = P[who]
                        ux, uy, uz = o[0] - p1[0], o[1] - p1[1], o[2] - p1[2]
                        vx, vy, vz = x - p1[0], y - p1[1], z - p1[2]
                        nx, ny, nz = ey * uz - ez * uy, ez * ux - ex * uz, ex * uy - ey * ux
                        mx, my, mz = ey * vz - ez * vy, ez * vx - ex * vz, ex * vy - ey * vx
                        l0, l1 = math.sqrt(nx * nx + ny * ny + nz * nz), math.sqrt(mx * mx + my * my + mz * mz)
                        dd = nx * mx + ny * my + nz * mz
                        el = ex * ex + ey * ey + ez * ez
                        w1 = vx * vx + vy * vy + vz * vz
                        w2 = (vx - ex) ** 2 + (vy - ey) ** 2 + (vz - ez) ** 2
                        big = max(el, max(w1, w2))
                        if l0 > 1e-12 and (dd < flip * l0 * l1 or l1 < 0.035 * big):
                            ok = False
                c = nxt[c]
            if not ok:
                break
        if not ok:
            continue
        P[a, 0], P[a, 1], P[a, 2] = x, y, z
        Q[a] += Q[b]
        c = head[b]
        while c >= 0:
            t = c // 3
            if alive[t]:
                if T[t, 0] == a or T[t, 1] == a or T[t, 2] == a:
                    alive[t] = False
                    left -= 1
                else:
                    T[t, c % 3] = a
            c = nxt[c]
        nxt[tail[a]] = head[b]
        tail[a] = tail[b]
        ver[a] += 1
        ver[b] = -1
        stamp += 1
        c = head[a]
        while c >= 0:
            t = c // 3
            if alive[t]:
                for k in range(3):
                    v = T[t, k]
                    if v != a and mark[v] != stamp:
                        mark[v] = stamp
                        co, x, y, z = _best(P, Q, a, v, reg)
                        if hn < cap - 1:
                            hn = _push2(hc, hi, hn, co, a, v, ver[a], ver[v])
            c = nxt[c]
    return P, T[alive]


def simplify(V, T, target, weight=None, border=4.0, reg=1e-5, flip=0.15):
    """Edge collapse by quadric error, cheapest first. border holds open edges in place."""
    V, T = np.asarray(V, np.float64), np.asarray(T, np.int64)
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    key = np.minimum(E[:, 0], E[:, 1]) * len(V) + np.maximum(E[:, 0], E[:, 1])
    _, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    k = np.nonzero(cnt[inv] == 1)[0]
    B = np.stack([k % len(T), k // len(T)], 1).astype(np.int64) if len(k) else np.zeros((0, 2), np.int64)
    W = np.ones(len(V)) if weight is None else np.asarray(weight, np.float64)
    P, T = _simplify(V, T, W, B, int(target), float(border), float(reg), float(flip))
    u = np.unique(T)
    m = np.full(len(P), -1)
    m[u] = np.arange(len(u))
    return P[u], m[T]


# --------------------------------------------------------------------------------------- ray casting

@njit(cache=True)
def _build2(lo, hi, cen, leaf):
    n = len(cen)
    idx = np.arange(n)
    N = 2 * n + 1
    nlo, nhi = np.empty((N, 3), np.float32), np.empty((N, 3), np.float32)
    kid, st, ct = np.full(N, -1, np.int64), np.zeros(N, np.int64), np.zeros(N, np.int64)
    stack = [(0, 0, n)]
    used = 1
    while stack:
        q, a, b = stack.pop()
        l0, h0 = lo[idx[a]].copy(), hi[idx[a]].copy()
        cl, ch = cen[idx[a]].copy(), cen[idx[a]].copy()
        for i in range(a + 1, b):
            j = idx[i]
            for k in range(3):
                l0[k] = min(l0[k], lo[j, k])
                h0[k] = max(h0[k], hi[j, k])
                cl[k] = min(cl[k], cen[j, k])
                ch[k] = max(ch[k], cen[j, k])
        nlo[q], nhi[q] = l0, h0
        ext = ch - cl
        ax = int(np.argmax(ext))
        if b - a <= leaf or ext[ax] <= 0:
            st[q], ct[q] = a, b - a
            continue
        s = idx[a:b]
        o = np.argsort(cen[s, ax])
        idx[a:b] = s[o]
        m = (a + b) // 2
        kid[q] = used
        stack.append((used, a, m))
        stack.append((used + 1, m, b))
        used += 2
    return nlo[:used], nhi[:used], kid[:used], st[:used], ct[:used], idx


class Bvh:
    """Triangles ready for rays. two: 1 where both sides count, 0 where the back is see-through."""

    def __init__(self, V, T, two=None):
        V, T = np.asarray(V, np.float64), np.asarray(T, np.int64)
        X = V[T]
        lo, hi = X.min(1), X.max(1)
        nlo, nhi, kid, st, ct, idx = _build2(lo, hi, (lo + hi) * 0.5, 4)
        X = X[idx]
        self.idx = idx
        two = np.ones(len(T), np.uint8) if two is None else np.asarray(two, np.uint8)
        self.a = (nlo, nhi, kid, st, ct, X[:, 0].astype(np.float32), (X[:, 1] - X[:, 0]).astype(np.float32), (X[:, 2] - X[:, 0]).astype(np.float32), two[idx])


@njit(cache=True, fastmath=True)
def _cast(o0, o1, o2, d0, d1, d2, tmax, anyhit, nlo, nhi, kid, st, ct, A, E1, E2, two):
    i0 = 1 / d0 if abs(d0) > 1e-9 else 1e9
    i1 = 1 / d1 if abs(d1) > 1e-9 else 1e9
    i2 = 1 / d2 if abs(d2) > 1e-9 else 1e9
    stack = np.empty(64, np.int64)
    sp = 1
    stack[0] = 0
    best, tri, bu, bv = tmax, -1, 0.0, 0.0
    while sp > 0:
        sp -= 1
        q = stack[sp]
        t1, t2 = (nlo[q, 0] - o0) * i0, (nhi[q, 0] - o0) * i0
        tn, tf = min(t1, t2), max(t1, t2)
        t1, t2 = (nlo[q, 1] - o1) * i1, (nhi[q, 1] - o1) * i1
        tn, tf = max(tn, min(t1, t2)), min(tf, max(t1, t2))
        t1, t2 = (nlo[q, 2] - o2) * i2, (nhi[q, 2] - o2) * i2
        tn, tf = max(tn, min(t1, t2)), min(tf, max(t1, t2))
        if tf < max(tn, 0.0) or tn > best:
            continue
        if kid[q] >= 0:
            stack[sp] = kid[q]
            stack[sp + 1] = kid[q] + 1
            sp += 2
            continue
        for i in range(st[q], st[q] + ct[q]):
            e10, e11, e12 = E1[i, 0], E1[i, 1], E1[i, 2]
            e20, e21, e22 = E2[i, 0], E2[i, 1], E2[i, 2]
            p0, p1, p2 = d1 * e22 - d2 * e21, d2 * e20 - d0 * e22, d0 * e21 - d1 * e20
            det = e10 * p0 + e11 * p1 + e12 * p2
            if abs(det) < 1e-14 or (det < 0 and two[i] == 0):
                continue
            iv = 1 / det
            s0, s1, s2 = o0 - A[i, 0], o1 - A[i, 1], o2 - A[i, 2]
            u = (s0 * p0 + s1 * p1 + s2 * p2) * iv
            if u < 0 or u > 1:
                continue
            q0, q1, q2 = s1 * e12 - s2 * e11, s2 * e10 - s0 * e12, s0 * e11 - s1 * e10
            v = (d0 * q0 + d1 * q1 + d2 * q2) * iv
            if v < 0 or u + v > 1:
                continue
            t = (e20 * q0 + e21 * q1 + e22 * q2) * iv
            if t > 1e-5 and t < best:
                best, tri, bu, bv = t, i, u, v
                if anyhit:
                    return best, tri, bu, bv
    return best, tri, bu, bv


@njit(cache=True, parallel=True, fastmath=True)
def _occlude(P, N, D, tmax, eps, both, nlo, nhi, kid, st, ct, A, E1, E2, two):
    out = np.zeros(len(P))
    m = len(D)
    for i in prange(len(P)):
        s = w = 0.0
        for k in range(m):
            d0, d1, d2 = D[k, 0], D[k, 1], D[k, 2]
            c = d0 * N[i, 0] + d1 * N[i, 1] + d2 * N[i, 2]
            if both:
                g = 0.35 + 0.65 * abs(c)
                sg = 1.0 if c >= 0 else -1.0
            else:
                if c <= 0:
                    continue
                g, sg = c, 1.0
            o0, o1, o2 = P[i, 0] + N[i, 0] * eps * sg, P[i, 1] + N[i, 1] * eps * sg, P[i, 2] + N[i, 2] * eps * sg
            t, tri, u, v = _cast(o0, o1, o2, d0, d1, d2, tmax, False, nlo, nhi, kid, st, ct, A, E1, E2, two)
            q = g * (0.55 + 0.45 * d1)                     # more sky above than below
            s += q * (1.0 if tri < 0 else (t / tmax) ** 1.0 * 0.85)
            w += q
        out[i] = s / max(w, 1e-9)
    return out


def sphere_dirs(n):
    i = np.arange(n) + 0.5
    y = 1 - 2 * i / n
    a = i * math.pi * (3 - math.sqrt(5))
    r = np.sqrt(1 - y * y)
    return np.stack([np.cos(a) * r, y, np.sin(a) * r], 1)


def occlusion(P, N, bvh, reach=1.0, rays=128, eps=0.004, both=False):
    """Share of the surroundings each point can see, 0..1; distant blockers count for less."""
    return _occlude(np.asarray(P, float), np.asarray(N, float), sphere_dirs(rays), float(reach), float(eps), bool(both), *bvh.a)


# ---------------------------------------------------------------- value noise

@njit(cache=True, fastmath=True)
def _hash(i, j, k, s):
    h = (i * 374761393 + j * 668265263 + k * 2147483647 + s * 1274126177) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    h = ((h ^ (h >> 16)) * 1540483477) & 0xffffffff
    return (h ^ (h >> 15)) / 4294967296.0


@njit(cache=True, fastmath=True)
def vn(x, y, z, s):
    """Smooth value noise, -1..1."""
    i, j, k = math.floor(x), math.floor(y), math.floor(z)
    a, b, c = x - i, y - j, z - k
    a, b, c = a * a * (3 - 2 * a), b * b * (3 - 2 * b), c * c * (3 - 2 * c)
    i, j, k = int(i), int(j), int(k)
    o = 0.0
    for d in range(2):
        for e in range(2):
            for f in range(2):
                o += _hash(i + d, j + e, k + f, s) * (a if d else 1 - a) * (b if e else 1 - b) * (c if f else 1 - c)
    return o * 2 - 1


@njit(cache=True, fastmath=True)
def vnp(x, y, z, s, px, pz):
    """The same, repeating after px cells along x and pz cells along z."""
    i, j, k = math.floor(x), math.floor(y), math.floor(z)
    a, b, c = x - i, y - j, z - k
    a, b, c = a * a * (3 - 2 * a), b * b * (3 - 2 * b), c * c * (3 - 2 * c)
    i, j, k = int(i), int(j), int(k)
    o = 0.0
    for d in range(2):
        for e in range(2):
            for f in range(2):
                o += _hash((i + d) % px, j + e, (k + f) % pz, s) * (a if d else 1 - a) * (b if e else 1 - b) * (c if f else 1 - c)
    return o * 2 - 1


@njit(cache=True, parallel=True, fastmath=True)
def vnoise(P, s):
    """Value noise at many points, -1..1."""
    o = np.empty(len(P))
    for i in prange(len(P)):
        o[i] = vn(P[i, 0], P[i, 1], P[i, 2], s)
    return o
