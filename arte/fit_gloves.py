# Ajuste das animacoes para a mao com luva: abre os dedos o minimo para nao atravessar a faca. So vale com luva; as animacoes originais nao mudam.
# Uso: python fit_gloves.py <faca>   ->  gloves/fit/<faca>.json
import json, os, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rig, glovelib as G, glovedefs as D
F = np.float32; TOL = .05; STEP = 1 / 50.; RINGED = ("karambit", "eclipse"); ELBOW, BACK = np.array([29, -25, 1.]), np.array([34, -22, -34.])


def surface(path, n, seed=1):
    """Pontos espalhados por area na superficie de cada peca."""
    V, T, cur = [], {}, None
    for l in open(os.path.join(rig.ASSETS, *path.split("/"))):
        if l.startswith("o "): cur = T.setdefault(l[2:].strip(), [])
        elif l.startswith("v "): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith("f "): cur.append([int(x.split("/")[0]) - 1 for x in l.split()[1:4]])
    V = np.array(V); rs = np.random.RandomState(seed); area = {}; out = {}
    for k, t in T.items(): t = np.array(t); T[k] = t; area[k] = np.linalg.norm(np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]]), axis=1)
    tot = sum(a.sum() for a in area.values())
    for k, t in T.items():
        a = area[k]; m = max(60, int(n * a.sum() / tot)); i = rs.choice(len(t), m, p=a / a.sum()); u = np.sqrt(rs.rand(m, 1)); v = rs.rand(m, 1); A, B, C = (V[t[i, j]] for j in range(3)); out[k] = (A * (1 - u) + B * u * (1 - v) + C * u * v).astype(F)
    return out


def ry(d): return rig.mat(rig.axis(0, 1, 0, d)).astype(F)


def pen(P, segs):
    """Quanto os pontos entram em cada segmento: segs = [(R, T, comprimento, meia-largura ini, fim, ponta)]"""
    d = np.full(len(P), 9., F)
    for R, T, L, w0, w1, tip in segs:
        q = (P - T) @ R; t = G.lerp(w0, w1, np.clip(-q[:, 2] / L, 0, 1)); r = t * .8; d = np.minimum(d, G.section(q, -L if not tip else -(L + tip - r), 0, t * .97, t, r))
    return max(0., float(-d.min()) - TOL) if len(d) else 0.


def fseg(k, c):
    R = ry(86 * c); T = np.array([1.95, G.KY[k], -2.55], F); L = G.LEN[k]; w = G.WID[k]; o = []
    for i, g in enumerate((0, 88, 58)):
        if i: T = T + R @ np.array([0, 0, -L[i-1]], F); R = R @ ry(g * c)
        a, b = ((.99, .95), (.95, .89), (.88, .79))[i]; o.append((R, T, L[i], a * w, b * w, .33 if i == 2 else 0))
    return o


def tseg(a, up):
    R = rig.mat(rig.mul(rig.euler(2, 20, 0), rig.axis(1, 0, 0, 60 * up))).astype(F) @ ry(30 * a); T = np.array([.75, 2.75, 3.1], F); R2 = R @ ry(-46 * a)
    return [(R, T, 3.1, 1.10, .98, 0), (R2, T + R @ np.array([0, 0, -3.1], F), 2.5, .98, .85, .32)]


def dp(cost, trans):
    """Caminho mais barato no tempo: cost[t, estado], trans[estado, estado]."""
    n, m = cost.shape; A = cost[0].copy(); bk = np.zeros((n, m), int)
    for t in range(1, n): Q = A[:, None] + trans; bk[t] = Q.argmin(0); A = Q.min(0) + cost[t]
    p = [int(A.argmin())]
    for t in range(n - 1, 0, -1): p.append(int(bk[t][p[-1]]))
    return np.array(p[::-1])


def simplify(t, v, tol):
    """Menos chaves, com erro maximo tol (Douglas-Peucker)."""
    keep = {0, len(t) - 1}; st = [(0, len(t) - 1)]
    while st:
        a, b = st.pop()
        if b - a < 2: continue
        u = (t[a+1:b] - t[a]) / (t[b] - t[a]); e = np.abs(v[a+1:b] - (v[a] + (v[b] - v[a]) * (u[:, None] if v.ndim > 1 else u))); e = e.max(1) if v.ndim > 1 else e; i = int(e.argmax())
        if e[i] > tol: keep.add(a + 1 + i); st += [(a, a + 1 + i), (a + 1 + i, b)]
    return sorted(keep)


def fit(a):
    kid, name = a; an = rig.load("knives/%s/animations.json" % kid); cl = an["clips"][name]; r = rig.Rig(kid); clip = rig.Clip(an["base"], cl); L = cl["length"]; ts = np.linspace(0, L, max(2, int(round(L / STEP)) + 1)); pts = surface("knives/%s/model.obj" % kid, 1500)
    c = os.path.join(rig.ASSETS, "knives", kid, "counter.json")
    if os.path.exists(c): j = rig.load("knives/%s/counter.json" % kid); q = np.concatenate(list(surface("counter/model.obj", 300).values())) * j.get("scale", 1); pts["contador:" + j["joint"]] = ((rig.mat(rig.euler(*j["rot"])) @ q.T).T + j["pos"]).astype(F)
    H, fr = [], []
    for t in ts:
        W = r.solve(clip.pose(t), hand=1); R, T = W["hand"]; H.append((np.concatenate([(W[k.split(":")[-1]][0] @ v.T).T + W[k.split(":")[-1]][1] for k, v in pts.items()]) - T) @ R); wr = R @ np.array([1.7, 0, 4.7]) + T; fr.append((R, T, wr))
    H = [h.astype(F) for h in H]; og = lambda ch: np.array([clip.pose(t)(ch, None) for t in ts])
    # 1. afasta a faca da palma e o antebraco do caminho dos cabos
    ring = kid in RINGED; DX = np.array([0.] if ring else np.arange(0, 2.0, .2)); AM = [(0, 0), (0, .15), (0, .3), (0, .45), (.25, 0), (.5, 0), (.75, 0), (1, 0), (.25, .3), (.5, .3), (1, .3), (.5, .6), (1, .6)]; WIDE = [tseg(x, y) for x, y in ((0, 1.1), (0, .4), (0, -.2), (1.5, 0), (1.5, .4), (1.0, 1.1), (.7, .1))]; st = [(d, *m) for d in DX for m in AM]; C = np.zeros((len(ts), len(st))); raw = np.zeros((len(ts), len(st)))
    for i, (h, (R, T, wr)) in enumerate(zip(H, fr)):
        near = h[(np.abs(h - np.array([1.5, -1, 4], F)) < np.array([5, 9, 10], F)).all(1)]
        for u, d in enumerate(DX):
            p = near - np.array([d, 0, 0], F); core = np.minimum(G.palm(p), 9) if len(p) else np.array([9.], F); tb = min(pen(p, s) for s in WIDE) if len(p) else 0
            for v, m in enumerate(AM):
                z = rig.norm(rig.norm(ELBOW + (BACK - ELBOW) * m[0] - wr) + m[1] * R[:, 0]); y = rig.norm(np.cross(z, R[:, 0] * .55 + np.array([.45, 0, 0]))); FR = (R.T @ np.stack([np.cross(y, z), y, z], -1)).astype(F); q = (p - np.array([1.7, 0, 4.7], F)) @ FR
                if len(p):
                    fl = np.array(D.FLARE, F); zz = q[:, 2]; ax, ay, rr = (np.interp(zz, fl[:, 0], fl[:, n]).astype(F) for n in (1, 2, 3)); x_, y_ = np.abs(q[:, 0]) - (ax - rr), np.abs(q[:, 1]) - (ay - rr)
                    cd = np.sqrt(np.maximum(x_, 0) ** 2 + np.maximum(y_, 0) ** 2) + np.minimum(np.maximum(x_, y_), 0) - rr; cd = np.where(zz > .2, cd, 9); e = max(0, -float(min(core.min(), cd.min())) - TOL)
                else: e = 0
                e = max(e, tb); raw[i, u * len(AM) + v] = e; C[i, u * len(AM) + v] = 40 * e * e + 2 * min(e, .2) + .10 * d * d + .05 * m[0] ** 2 + .25 * m[1] ** 2
    S = np.array(st); tr = ((S[:, None] - S[None]) ** 2) @ np.array([10., 3., 8.]); k0 = np.full(len(ts), 0) if raw[:, 0].max() < .02 else dp(C, tr); dx, am, ao = S[k0].T; left = [raw[np.arange(len(ts)), k0].max()]
    H = [h - np.array([d, 0, 0], F) for h, d in zip(H, dx)]; out = {}
    def widen(v, o):
        """A correcao comeca um pouco antes e termina um pouco depois, para a suavizacao nao comer o que evita o choque."""
        d = v - o; w = np.lib.stride_tricks.sliding_window_view(np.pad(d, 2, mode="edge"), 5); return o + np.where(np.abs(w.min(1)) >= np.abs(w.max(1)), w.min(1), w.max(1))
    def smooth(v): k = np.array([1, 2, 3, 2, 1.]) / 9; return np.convolve(np.pad(v, 2, mode="edge"), k, "valid")
    # 2. dedos
    CG = np.arange(0, 1.041, .04); names = ("index", "middle", "ring", "pinky")
    for k, n in enumerate(names):
        o = og(n)
        if ring and k == 0: continue
        SG = [fseg(k, c) for c in CG]; E = np.array([[pen(h[np.abs(h[:, 1] - G.KY[k]) < 1.1], s) for s in SG] for h in H]); C = 60 * E * E + 3 * E + 1.0 * (CG[None] - o[:, None]) ** 2; p = dp(C, 5.0 * (CG[:, None] - CG[None]) ** 2); v = CG[p]; e0 = E[np.arange(len(ts)), np.abs(CG[None] - o[:, None]).argmin(1)]
        v = np.where(np.abs(v - o) < .021, o, v); left.append(E[np.arange(len(ts)), p].max())
        if np.abs(v - o).max() > .03: out[n] = smooth(widen(v, o))
    # 3. polegar (dois canais)
    A, U = np.arange(0, 1.61, .1), np.arange(-.2, 1.11, .1); st = np.array([(x, y) for x in A for y in U]); SG = [tseg(x, y) for x, y in st]; o = np.stack([og("thumb"), og("thumb_up")], 1)
    E = np.array([[pen(h[(h[:, 1] > .2)], s) for s in SG] for h in H]); d2 = (st[None] - o[:, None]) ** 2; C = 60 * E * E + 3 * E + d2 @ np.array([.5, .8]); p = dp(C, ((st[:, None] - st[None]) ** 2) @ np.array([3., 3.])); v = st[p]; left.append(E[np.arange(len(ts)), p].max()); e0 = E[np.arange(len(ts)), d2.sum(2).argmin(1)]
    if e0.max() > .02: out["thumb"], out["thumb_up"] = smooth(v[:, 0]), smooth(v[:, 1])
    if am.max() > 0: out["arm_back"] = smooth(smooth(am))
    if ao.max() > 0: out["arm_out"] = smooth(smooth(ao))
    if cl.get("loop"): out = {k: np.full_like(v, np.median(v)) if k[:3] != "arm" else v for k, v in out.items()}
    res = {"length": L, "channels": {k: [[round(float(ts[i]), 3), round(float(v[i]), 3), "linear"] for i in simplify(ts, v, .012)] for k, v in out.items()}}
    if dx.max() > 0:
        b = np.array([(lambda q: q if q is not None else np.zeros(3))(clip.pose(t)("knife", "pos")) for t in ts]); b[:, 0] -= smooth(smooth(dx)); res["joints"] = {"knife": {"pos": [[round(float(ts[i]), 3)] + [round(float(x), 3) for x in b[i]] + ["linear"] for i in simplify(ts, b, .02)]}}
    return name, res, dict(zip(("palma/punho", *(names if not ring else names[1:]), "polegar"), np.round(np.array(left) + TOL * (np.array(left) > 0), 2)))


if __name__ == "__main__":
    t = time.time(); kid = sys.argv[1]; clips = list(rig.load("knives/%s/animations.json" % kid)["clips"]); clips.sort(key=lambda c: c != "inspect")
    with ProcessPoolExecutor(int(os.environ.get("N", 6))) as pool: R = list(pool.map(fit, [(kid, c) for c in clips]))
    d = os.path.join(rig.ASSETS, "gloves", "fit"); os.makedirs(d, exist_ok=True); open(os.path.join(d, kid + ".json"), "w").write("{\"clips\": {\n" + ",\n".join(json.dumps(n) + ": " + json.dumps(r) for n, r, _ in R) + "\n}}\n")
    for n, r, l in R: print(kid, n, "resto:", {k: float(v) for k, v in l.items() if v > 0} or "nada")
    print("%.0fs" % (time.time() - t))
