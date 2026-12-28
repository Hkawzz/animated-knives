# Confere, em cada instante das animacoes, se a faca atravessa a mao e se o dedo passa pelo anel.
# Uso: python check_hand.py <faca> [animacao...]    (python do Blender serve)
import sys
import numpy as np
import rig

# caixas arredondadas do braco: junta -> (minimo, maximo, raio), iguais as de build_models.arm()
BOX = {"palm": [((1.15, -4, -2.9), (4.15, 4, 4.3), .75), ((-.35, .3, 1.55), (3.4, 3.9, 4.5), .9)],
       "ta": [((-1.1, -1.1, -3.4), (1.1, 1.1, .6), .5)], "tb": [((-.98, -.98, -2.8), (.98, .98, .6), .5)]}
for k, (w, l) in enumerate(zip((.99, 1.0, .97, .88), (1.0, 1.08, 1.02, .84))):
    for s, n in enumerate("abc"): t = (.98, .92, .84)[s]; BOX["f%d%s" % (k, n)] = [((-t, -w, -(3.2, 2.25, 1.7)[s] * l - .35), (t, w, .55), .42)]


def sdf(p, lo, hi, r):
    c, h = (np.array(lo) + hi) / 2, (np.array(hi) - lo) / 2; q = np.abs(p - c) - (h - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r


def finger_ring(W):
    """Desvio entre o eixo do indicador e o centro do anel, no plano do anel. None = dedo fora dele."""
    R, T = W["spin"]; best = None
    for a, l in (("f0a", 3.2), ("f0b", 2.25), ("f0c", 1.7)):
        FR, FT = W[a]; A = R.T @ (FT - T); B = R.T @ (FT + FR @ np.array([0, 0, -l]) - T)
        if A[2] * B[2] <= 0 and A[2] != B[2]:
            m = A + (B - A) * A[2] / (A[2] - B[2]); d = np.hypot(m[0], m[1]); best = d if best is None else min(best, d)
    return best


def check(kid, names=None, step=.02, quiet=False):
    r = rig.Rig(kid); a = rig.load("knives/%s/animations.json" % kid); mesh = rig.obj("knives/%s/model.obj" % kid); rs = np.random.RandomState(1)
    pts = {k: v[rs.permutation(len(v))[:1800]] for k, v in mesh.items()}; res = {}
    for name, c in a["clips"].items():
        if names and name not in names: continue
        clip = rig.Clip(a["base"], c); worst = {}; off = []
        for t in np.arange(0, c["length"] + 1e-6, step):
            W = r.solve(clip.pose(t)); V = np.concatenate([(W[k][0] @ v.T).T + W[k][1] for k, v in pts.items()])
            for j, bs in BOX.items():
                L = (V - W[j][1]) @ W[j][0]
                for b in bs:
                    d = -sdf(L, *b).min()
                    if d > worst.get(j, (0, 0))[0]: worst[j] = (d, t)
            off.append((finger_ring(W), t))
        on = [o for o in off if o[0] is not None]; m = max(on) if on else None
        res[name] = (worst, m, [t for o, t in off if o is None])
        if not quiet:
            print("%-8s anel: desvio max %s; fora do dedo: %s" % (name, "%.2f em %.2fs" % m if m else "-", "%.2f a %.2fs" % (res[name][2][0], res[name][2][-1]) if res[name][2] else "nunca"))
            print("         atravessa (cm): " + (", ".join("%s %.2f@%.2f" % (j, d, t) for j, (d, t) in sorted(worst.items(), key=lambda x: -x[1][0]) if d > .08) or "nada"))
    return res


if __name__ == "__main__": check(sys.argv[1], sys.argv[2:])
