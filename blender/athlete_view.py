"""Pictures of the finished figure from work/athlete/built.pkl, painted and dyed.

    python athlete_view.py rest | near | far | heads | poses | stout ...
"""
import pickle
import sys
import athlete_look as LK
from athlete_body import *

DYE = dict(you="#2456c9", bruno="#e8741c")


class Figure:
    """One dressed person: the body, mitts, scarf and one head, ready to draw."""

    def __init__(s, built, who="you", stout=0.0):
        s.tex = [LK.textures(*built["tex"][k]) for k in ("cloth", "dye")]
        head = {"you": "Head_You", "bruno": "Head_Bruno"}[who]
        s.parts = [p for p in built["parts"] if p.node in ("Body", "Mitts", "Scarf", head)]
        P, T, N, U, M, W, b = [], [], [], [], [], [], 0
        for p in s.parts:
            X, n = p.P, p.normals()
            if stout and "stout" in p.morph:
                X = X + stout * p.morph["stout"]
                n = unit(n + stout * p.morph["stout_n"])
            P.append(X), N.append(n), T.append(p.T + b), U.append(p.st)
            W.append(p.W)
            M.append(np.full(len(p.T), {"cloth": 0, "dye": 1, "glass": 2}[p.mat]))
            b += len(p.P)
        s.P, s.N, s.T, s.U, s.M, s.W = (np.concatenate(a) for a in (P, N, T, U, M, W))
        i, w = four(s.W)
        s.I, s.w = i.astype(int), w / 255.0
        d = LK.hexlin(DYE[who])
        s.mat = np.array([[1, 1, 1, 0, 1, 0, 0], [*d, 0, 1, 1, 0], [1, 1, 1, 0.0, 0.08, 0, 1]], float)

    def posed(s, S=None):
        """S: per bone 3x4 matrices from rest to pose."""
        if S is None:
            return s.P, s.N
        A = (S[s.I] * s.w[..., None, None]).sum(1)
        return np.einsum("nij,nj->ni", A[:, :, :3], s.P) + A[:, :, 3], unit(np.einsum("nij,nj->ni", A[:, :, :3], s.N))

    def shot(s, cam, S=None, sun=(-50, 18), extra=None, **k):
        X, N = s.posed(S)
        T, U, M, mat = s.T, s.U, s.M, s.mat
        for e in extra or []:                             # plain things such as the ball: (P, T, colour)
            T = np.concatenate([T, e[1] + len(X)])
            M = np.concatenate([M, np.full(len(e[1]), len(mat))])
            mat = np.concatenate([mat, [[*LK.hexlin(e[2]), 0, 0.9, -1, 0]]])
            X, N, U = np.concatenate([X, e[0]]), np.concatenate([N, smooth_normals(e[0], e[1])]), np.concatenate([U, np.zeros((len(e[0]), 2))])
        return LK.render(X, N, T, M, mat, cam, U, s.tex, sun=sun, **k)


def load():
    with open(BUILT, "rb") as f:
        return pickle.load(f)


BUILT = os.path.join(WORK, "built.pkl")

if __name__ == "__main__":
    B = load()
    F = {w: Figure(B, w) for w in ("you", "bruno")}
    for what in sys.argv[1:] or ["rest"]:
        if what == "rest":
            ims = [F[w].shot(LK.camera(az, el, 5.4, (0, 0, 0.93), 470, 800, 21)) for w in ("you", "bruno") for az, el in ((0, 4), (180, 6), (90, 4), (38, 8))]
            LK.save(LK.grid(ims, 4), "rest.png")
        if what == "near":
            ims = [F["you"].shot(LK.camera(az, el, d, at, 760, 760, 22)) for az, el, d, at in ((0, 2, 2.4, (0, 0, 1.25)), (180, 8, 2.4, (0, 0, 1.25)), (25, 6, 2.0, (0, 0, 0.45)), (70, 0, 1.6, (0.55, -0.05, 0.92)))]
            LK.save(LK.grid(ims, 2), "near.png")
        if what == "heads":
            ims = [F[w].shot(LK.camera(az, el, 1.5, (0, 0, 1.60), 520, 560, 20)) for w in ("you", "bruno") for az, el in ((0, 2), (40, 6), (90, 2), (180, 6))]
            LK.save(LK.grid(ims, 4), "heads.png")
        if what == "stout":
            fig = Figure(B, "bruno", 1.0)
            ims = [q.shot(LK.camera(az, el, 5.4, (0, 0, 0.93), 470, 800, 21)) for q in (fig, F["bruno"]) for az, el in ((0, 4), (180, 6), (90, 4), (38, 8))]
            LK.save(LK.grid(ims, 4), "stout.png")
        if what == "far":
            ims = [F[w].shot(LK.camera(az, 9, d, (0, 0, 1.0), 460, 520, f)) for w, az, d, f in (("you", 180, 5.0, 26), ("bruno", 0, 15.0, 26), ("you", 180, 15.0, 26), ("bruno", 20, 5.0, 26))]
            LK.save(LK.grid(ims, 4), "far.png")
        if what.startswith("poses"):
            import athlete_pose as AP
            who = "bruno" if "bruno" in what else "you"
            fig = Figure(B, who, 1.0) if "stout" in what else F[who]
            T_ = AP.tests()
            for k, az in (("a", 25), ("b", 205)) if "2" not in what else (("c", 100), ("d", -65)):
                ims = [LK.label(fig.shot(LK.camera(az, 8, 6.2, (0, -0.15, 0.95), 420, 470, 21), S, extra=e), n) for n, S, e in T_]
                LK.save(LK.grid(ims, 6), f"{what}_{k}.png")
