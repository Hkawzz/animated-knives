# Texturas-base 2048x2048 das luvas.  Uso: python build_glove_textures.py <sport|moto|wraps>...
# color: R brilho do tom, G/B mascaras (dominante, linha, secundaria, neutra), A desgaste. material: R sombra, G aspereza, B metal, A fibra.
import os, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import glovelib as G, glovedefs as D
from artlib import *
from rig import ASSETS


def chunk(a):
    gid, P, N, Z = a; W = G.weights(P, pa := G.hand(P, True)); parts = D.PARTS[gid](); f = lambda q: np.min([p[1](q) for p in parts], 0)
    ao = np.ones(len(P), F)
    for h, k in ((.10, .55), (.28, .42), (.62, .30), (1.2, .20)): ao -= k * np.clip(h - f(P + N * h), 0, h) / h
    ctx = dict(P=P, N=N, Z=Z, W=W, n=G.local_normal(N, W), ao=np.clip(ao, .08, 1), names=[p[0] for p in parts], **G.coords(P, W, pa)); r = D.SURFACE[gid](ctx)
    return [np.asarray(r[k], F) * np.ones(len(P), F) for k in ("lum", "m1", "m2", "wear", "rough", "metal", "sheen", "height")] + [ctx["ao"] * r.get("ao", 1)]


def build(gid, pool):
    t = time.time(); m = np.load(os.path.join(HERE, "cache", "glove_%s_maps.npz" % gid)); m = {k: m[k][::2, ::2] if DRAFT else m[k] for k in ("P", "N", "Z")}; Z = m["Z"]; used = Z != 255; P, N, Zu = m["P"][used], m["N"][used], Z[used]; N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6)
    s = 120000; R = [np.concatenate(x) for x in zip(*pool.map(chunk, [(gid, P[i:i+s], N[i:i+s], Zu[i:i+s]) for i in range(0, len(P), s)]))]
    def im(v, d): a = np.full(Z.shape, d, F); a[used] = v; return a
    lum, m1, m2, wear, rough, metal, sheen, H, ao = R; d = os.path.join(ASSETS, "gloves", gid); q = lambda x, n: np.round(np.clip(x, 0, 1) * n) / n
    nm = relief(im(H, 0), m["P"], used); jobs = [(os.path.join(d, "color.png"), np.stack([im(q(lum * .5, 100), .5), im(q(m1, 15), 0), im(q(m2, 15), 0), im(q(wear, 40), 0)], -1)),
        (os.path.join(d, "material.png"), np.stack([im(q(ao, 50), 1), im(q(rough, 40), .7), im(q(metal, 15), 0), im(q(sheen, 15), 0)], -1)), (os.path.join(d, "normal.png"), np.round((nm * .5 + .5) * 63.75) / 63.75)]
    print(gid, [round(x / 1e6, 2) for x in pool.map(png, *zip(*jobs))], "MB %.0fs" % (time.time() - t))


if __name__ == "__main__":
    with ProcessPoolExecutor(7) as pool:
        for g in sys.argv[1:]: build(g, pool)
