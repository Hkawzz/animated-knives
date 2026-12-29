# Forma das luvas: campo de distancia (SDF) da mao, coordenadas locais e pesos do esqueleto. So numpy.
# A luva e modelada com a mao meio aberta (pose de modelagem); o motor desfaz essa pose com "bind" do gloves.json.
import json, os
import numpy as np
import rig

F = np.float32
SPLAY = (9.0, 2.5, -4.0, -11.0)                       # graus que cada dedo abre na pose de modelagem
CHAN = {"index": .24, "middle": .24, "ring": .24, "pinky": .24, "thumb": .55, "thumb_up": .35}
WRIST = 40.0                                          # o punho ja nasce dobrado: e o meio do que as animacoes usam
KY = (3.02, 1.02, -.98, -2.92); LEN = [[3.2 * l, 2.25 * l, 1.7 * l] for l in (1.0, 1.08, 1.02, .84)]
WID = (.965, .975, .95, .87)

# ossos: junta do esqueleto, ou [a, b] = meia rotacao entre a e b, no pivo de b (evita que a dobra murche)
BONES = ["hand", "forearm", ["hand", "forearm"]]
for k in range(4):
    f = "f%d" % k; BONES += [["hand", f + "a"], f + "a", [f + "a", f + "b"], f + "b", [f + "b", f + "c"], f + "c"]
BONES += [["hand", "ta"], "ta", ["ta", "tb"], "tb"]
BI = {(b if isinstance(b, str) else "~" + b[1]): i for i, b in enumerate(BONES)}


def bind():
    """Matrizes (R, T) dos ossos na pose de modelagem."""
    r = rig.Rig("butterfly"); joints = {"f%da" % k: rig.euler(a, 0, 0) for k, a in enumerate(SPLAY)}
    joints["forearm"] = rig.euler(WRIST, 0, 0)
    pose = lambda n, k: CHAN.get(n, 0.) if k is None else joints.get(n) if k == "rot" else None
    W = r.solve(pose, hand=1); out = []
    for b in BONES:
        if isinstance(b, str): R, T = W[b]
        else:
            a, c = rig.quat(W[b[0]][0]), rig.quat(W[b[1]][0]); a = -a if np.dot(a, c) < 0 else a
            q = a + c; R, T = rig.mat(q / np.linalg.norm(q)), W[b[1]][1]
        out.append((np.array(R, F), np.array(T, F)))
    return out


B = bind()


def loc(P, name): R, T = B[BI[name]]; return (P - T) @ R


def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def smax(a, b, k): return -smin(-a, -b, k)
def lerp(a, b, t): return a + (b - a) * t


def section(q, z0, z1, ax, ay, r):
    """Tubo ao longo de Z com secao de retangulo arredondado (meias-larguras ax, ay; canto r) e pontas redondas."""
    x = np.abs(q[:, 0]) - (ax - r); y = np.abs(q[:, 1]) - (ay - r); z = np.maximum(np.maximum(z0 - q[:, 2], q[:, 2] - z1), 0)
    return np.sqrt(np.maximum(x, 0) ** 2 + np.maximum(y, 0) ** 2 + z * z) + np.minimum(np.maximum(x, y), 0) - r


def cone(P, a, b, ra, rb):
    a, b = np.array(a, F), np.array(b, F); ab = b - a; t = np.clip((P - a) @ ab / (ab @ ab), 0, 1)
    return np.linalg.norm(P - a - t[:, None] * ab, axis=1) - lerp(ra, rb, t)


def ellipsoid(P, c, r):
    q = (P - np.array(c, F)) / np.array(r, F); k = np.linalg.norm(q, axis=1) + 1e-6; g = np.linalg.norm(q / np.array(r, F), axis=1) + 1e-6
    return k * (k - 1) / g


def finger(P, k):
    """Distancia ao dedo k, com leve saliencia nas juntas."""
    w = WID[k]; d = None; f = "f%d" % k
    for i, s in enumerate("abc"):
        q = loc(P, f + s); L = LEN[k][i]; u = np.clip(-q[:, 2] / L, 0, 1); t0, t1 = ((.99, .93), (.93, .87), (.87, .78))[i]
        t = lerp(t0, t1, u) * w + .045 * np.exp(-((u - (0 if i else 9)) / .22) ** 2) + .02 * np.exp(-((u - .62) / .25) ** 2) * (i == 0)
        r = t * .80; e = -L if i < 2 else -(L + .33 - t * .80)
        c = section(q, e, 0, t * .98, t, r); d = c if d is None else smin(d, c, .16)
    return d


def thumb(P):
    q = loc(P, "ta"); u = np.clip(-q[:, 2] / 3.1, 0, 1); a = section(q, -3.1, .2, lerp(1.12, .97, u), lerp(1.12, .99, u), .82)
    q = loc(P, "tb"); u = np.clip(-q[:, 2] / 2.6, 0, 1); t = lerp(.98, .84, u) + .06 * np.exp(-((u - .55) / .3) ** 2)
    return smin(a, section(q, -(2.82 - t * .8), 0, t * .94, t, t * .80), .2)


def palm(P):
    d = None
    for k, y in enumerate(KY):
        c = cone(P, (2.02, y * .985, -2.45), (2.45, y * .64, 3.9), 1.03 if k < 3 else .95, 1.30); d = c if d is None else smin(d, c, .75)
    d = smin(d, ellipsoid(P, (2.45, -.1, .9), (1.42, 3.35, 3.6)), .8)
    d = smax(d, 1.02 - P[:, 0], .5)                   # palma chata: o cabo encosta aqui
    d = smin(d, ellipsoid(P, (1.95, -2.35, 2.3), (.98, 1.35, 2.2)), .6)
    d = smin(d, smin(cone(P, (1.9, 1.5, 4.1), (.98, 2.55, 3.0), 1.42, 1.22), cone(P, (2.0, 2.2, 1.2), (1.1, 2.6, 2.6), 1.05, 1.1), .5), .75)
    return d


def wristcore(P):
    """Punho por dentro do cano: da base da mao ate o inicio do antebraco."""
    d = cone(P, (2.2, .8, 3.6), (1.9, .55, 4.9), 1.62, 1.6); d = smin(d, cone(P, (2.2, -.9, 3.5), (1.9, -.75, 4.7), 1.6, 1.6), .8)
    q = loc(P, "forearm"); return smin(d, section(q, -.3, 2.6, 1.85, 2.45, 1.5), .9)


def hand(P, detail=False):
    """Mao inteira ate o punho. detail=True devolve tambem as distancias de cada parte."""
    fs = [finger(P, k) for k in range(4)]; th = thumb(P); pa = palm(P); wr = wristcore(P)
    fing = fs[0]
    for f in fs[1:]: fing = smin(fing, f, .10)
    d = smin(smin(smin(pa, fing, .42), th, .55), wr, .9)
    return (d, fs, th, pa, wr) if detail else d


def cuff(P, flare):
    """Superficie externa do cano, no espaco do antebraco. flare = [(z, meia-largura x, y, canto)]."""
    q = loc(P, "forearm"); z = q[:, 2]; k = np.array(flare, F)
    ax, ay, r = (np.interp(z, k[:, 0], k[:, i]).astype(F) for i in (1, 2, 3))
    x = np.abs(q[:, 0]) - (ax - r); y = np.abs(q[:, 1]) - (ay - r)
    return np.sqrt(np.maximum(x, 0) ** 2 + np.maximum(y, 0) ** 2) + np.minimum(np.maximum(x, y), 0) - r, q


def weights(P, parts=None):
    """Pesos por osso (N x ossos), suaves nas juntas."""
    _, fs, th, pa, wr = parts or hand(P, True); W = np.zeros((len(P), len(BONES)), F)
    D = np.stack(fs, 1); L = np.exp(-(D - D.min(1, keepdims=True)) / .10); L /= L.sum(1, keepdims=True)

    def split(name, lo, hi, sign=-1):
        u = sign * loc(P, "~" + name)[:, 2]; t = ss(lo, hi, u); return np.maximum(1 - 2 * t, 0), 1 - np.abs(2 * t - 1), np.maximum(2 * t - 1, 0)
    ut = -loc(P, "~ta")[:, 2]; mt = ss(.85, .10, th) * ss(-1.5, -.2, ut)
    t0, t1, t2 = split("ta", -1.3, 1.1); s0, s1, s2 = split("tb", -.65, .6)
    W[:, BI["~ta"]] = mt * t1; W[:, BI["ta"]] = mt * t2 * s0; W[:, BI["~tb"]] = mt * t2 * s1; W[:, BI["tb"]] = mt * t2 * s2
    rest = 1 - mt * (1 - t0); w0, w1, w2 = split("forearm", -1.7, 1.5, 1)
    handw = np.zeros(len(P), F)
    for k in range(4):
        f = "f%d" % k; m = L[:, k] * rest; a0, a1, a2 = split(f + "a", -1.0, .85); b0, b1, b2 = split(f + "b", -.60, .55); c0, c1, c2 = split(f + "c", -.52, .48)
        handw += m * a0; W[:, BI["~" + f + "a"]] = m * a1; W[:, BI[f + "a"]] = m * a2 * b0; W[:, BI["~" + f + "b"]] = m * a2 * b1
        W[:, BI[f + "b"]] = m * a2 * b2 * c0; W[:, BI["~" + f + "c"]] = m * a2 * b2 * c1; W[:, BI[f + "c"]] = m * a2 * b2 * c2
    W[:, 0] = handw * w0; W[:, 2] = handw * w1; W[:, 1] = handw * w2
    return W / W.sum(1, keepdims=True)


def top3(W):
    i = np.argsort(-W, 1)[:, :3]; w = np.take_along_axis(W, i, 1); w[w < .004] = 0; return i, w / w.sum(1, keepdims=True)


def local_normal(N, W):
    """Normal no referencial de cada osso, misturada pelos pesos: X = costas da mao/dedo, em toda a luva."""
    o = np.zeros_like(N)
    for i, (R, _) in enumerate(B): o += W[:, i:i+1] * (N @ R)
    return o / np.maximum(np.linalg.norm(o, axis=1, keepdims=True), 1e-6)


def coords(P, W, parts):
    """Coordenadas para desenhar costuras: comp 0-3 dedos, 4 polegar, 5 mao, 6 punho; s = comprimento a partir do no dos dedos."""
    _, fs, th, pa, wr = parts; n = len(P); s = -(P[:, 2] + 2.55); lat = P[:, 1].copy(); k = np.argmin(np.stack(fs, 1), 1); seg = np.zeros(n, int)
    comp = np.full(n, 5); fs_ = np.zeros(n, F); fl = np.zeros(n, F)
    for i in range(4):
        f = "f%d" % i; qa, qb, qc = loc(P, f + "a"), loc(P, f + "b"), loc(P, f + "c"); pb = -loc(P, "~" + f + "b")[:, 2] > 0; pc = -loc(P, "~" + f + "c")[:, 2] > 0
        La, Lb, _ = LEN[i]; v = np.where(pc, La + Lb - qc[:, 2], np.where(pb, La - qb[:, 2], -qa[:, 2])); m = k == i
        fs_[m] = v[m]; fl[m] = np.where(pc, qc[:, 1], np.where(pb, qb[:, 1], qa[:, 1]))[m]; seg[m] = (pb.astype(int) + (pb & pc))[m]
    onf = (-(P[:, 2] + 2.55) > -.3) & (fs_ > 0); comp[onf] = k[onf]; t = ss(-.4, .6, fs_); s = np.where(P[:, 2] < -1.5, lerp(s, fs_, t), s); lat = np.where(onf, fl, lat)
    wt = W[:, BI["~ta"]] * .5 + W[:, BI["ta"]] + W[:, BI["~tb"]] + W[:, BI["tb"]]; qa, qb = loc(P, "ta"), loc(P, "tb"); pb = -loc(P, "~tb")[:, 2] > 0
    ts = np.where(pb, 3.1 - qb[:, 2], -qa[:, 2]); m = wt > .5; comp[m] = 4; s[m] = ts[m]; lat[m] = np.where(pb, qb[:, 1], qa[:, 1])[m]; seg[m] = pb[m]
    qf = loc(P, "forearm"); m = (W[:, 1] + W[:, 2] * .5) > .5; comp[m] = 6
    return dict(comp=comp, seg=seg, s=s, lat=lat, ts=ts, wt=wt, qf=qf, k=k, web=np.sort(np.stack(fs, 1), 1)[:, 1])


# ---------------------------------------------------------------- malha
def grid(f, lo, hi, h, chunk=400000):
    """Surface nets: vertices sobre a superficie f = 0 e faces de quatro lados."""
    ax = [np.arange(a, b + h, h, F) for a, b in zip(lo, hi)]; n = [len(a) for a in ax]
    G = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3); V = np.concatenate([f(G[i:i+chunk]) for i in range(0, len(G), chunk)]).reshape(n).astype(F)
    S = V < 0; c = np.zeros([x - 1 for x in n], np.uint8)
    for i in range(8): a, b, d = i & 1, i >> 1 & 1, i >> 2; c += S[a:n[0]-1+a, b:n[1]-1+b, d:n[2]-1+d]
    act = (c > 0) & (c < 8); idx = np.full(act.shape, -1, np.int64); I = np.argwhere(act); idx[act] = np.arange(len(I)); acc = np.zeros((len(I), 3), F); cnt = np.zeros(len(I), F)
    cor = [np.array([i & 1, i >> 1 & 1, i >> 2]) for i in range(8)]
    for a in cor:
        for e in np.eye(3, dtype=int):
            if a @ e: continue
            b = a + e; va, vb = V[tuple((I + a).T)], V[tuple((I + b).T)]; m = (va < 0) != (vb < 0); t = np.where(m, va / np.where(m, va - vb, 1), 0)
            acc += (a + t[:, None] * e) * m[:, None]; cnt += m
    P = np.array(lo, F) + (I + acc / cnt[:, None]) * h; quads = []
    for d in range(3):
        u, v = (d + 1) % 3, (d + 2) % 3; sl = [slice(1, -1)] * 3; sl[d] = slice(0, -1); s2 = [slice(1, -1)] * 3; s2[d] = slice(1, None)
        A, C = S[tuple(sl)], S[tuple(s2)]; X = np.argwhere(A != C) + np.where(np.arange(3) == d, 0, 1); up = A[A != C]
        eu, ev = np.eye(3, dtype=int)[u], np.eye(3, dtype=int)[v]; q = np.stack([idx[tuple((X - o).T)] for o in (eu * 0, eu, eu + ev, ev)], 1)
        q[~up] = q[~up][:, ::-1]; quads.append(q)
    Q = np.concatenate(quads); return P, Q[(Q >= 0).all(1)]


def gradient(f, P, e=.012):
    g = np.stack([f(P + np.eye(3, dtype=F)[i] * e) - f(P - np.eye(3, dtype=F)[i] * e) for i in range(3)], 1); return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)


def snap(f, P, it=4):
    for _ in range(it): P = P - gradient(f, P) * np.clip(f(P), -.06, .06)[:, None]
    return P
