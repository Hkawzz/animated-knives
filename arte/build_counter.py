# Modulo do contador de abates: malha, texturas 512x512 e posicao em cada faca. Desenho original.
# Uso: blender -b -P build_counter.py        Medidas em cm: tela em X (direita) e Y (cima), frente em +Z, base em z = 0.
import os, sys, json, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.argv = sys.argv[:1] + ["--"]
import build_models as M
from artlib import *
OUT = os.path.join(M.ASSETS, "counter"); M.SIZE = 512
W, H = 1.27, .50                                       # meia largura e meia altura do corpo


def oct(w, h, c): return [(-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c)]


def body():
    P = M.plate; o = [P("base", [oct(W, H, .16)], 0, .15, .035, "frame", 2)]                         # chassi parafusado
    win = [(-.98, -.275), (.98, -.275), (1.03, -.225), (1.03, .225), (.98, .275), (-.98, .275), (-1.03, .225), (-1.03, -.225)]
    o.append(P("bezel", [oct(1.15, .42, .12), win], .10, .30, .045, "bezel", 3)); o.append(P("bed", [oct(1.08, .33, .05)], .12, .205, .01, "recess", 0))      # moldura e fundo do visor
    for s in (-1, 1):
        o += M.screw(s * 1.18, 0, .145, .062, 1, "pin")
        for i in range(3): o.append(P("rib", [[(s * 1.215 - .035, -.36 + i * .085 - .02), (s * 1.215 + .035, -.36 + i * .085 - .02), (s * 1.215 + .035, -.36 + i * .085 + .02), (s * 1.215 - .035, -.36 + i * .085 + .02)]], .13, .19, .012, "frame", 1))
    o.append(P("accent", [[(-.55, .325), (.55, .325), (.49, .385), (-.49, .385)]], .27, .325, .014, "accent", 1))                                               # friso de borracha
    o.append(P("led", [M.circle(.86, .352, .035, 14)], .27, .325, .012, "led", 1)); return [M.join("body", o)]


M.reset(); obs = body(); M.finish("_contador", obs)
src = os.path.join(M.ASSETS, "knives", "_contador"); os.makedirs(OUT, exist_ok=True)
t = open(os.path.join(src, "model.obj")).read().rstrip("\n"); os.remove(os.path.join(src, "model.obj")); os.rmdir(src)
n = [sum(1 for l in t.split("\n") if l.startswith(k)) for k in ("v ", "vt ", "vn ")]; q = [(-1.02, -.265), (1.02, -.265), (1.02, .265), (-1.02, .265)]
t += "\no screen\n" + "\n".join("v %.4f %.4f .215" % p for p in q) + "\nvt 0 0\nvt 1 0\nvt 1 1\nvt 0 1\nvn 0 0 1\n"; f = lambda i: "%d/%d/%d" % (n[0] + i, n[1] + i, n[2] + 1)
open(os.path.join(OUT, "model.obj"), "w").write("# Contador de abates - modelo original\n" + t.split("\n", 1)[1] + "f %s %s %s\nf %s %s %s\n" % tuple(f(i) for i in (1, 2, 3, 1, 3, 4)))

m, b = (np.load(os.path.join(HERE, "cache", "_contador_%s.npz" % k)) for k in ("maps", "bake")); Z = m["Z"]; used = Z != 255; names = list(m["zones"]); P = m["P"][used]; z = Z[used]
is_ = lambda *k: np.isin(z, [names.index(x) for x in k]); ao = np.clip(b["ao"][used], 0, 1); edge = np.clip((1 - b["edge"][used]) * 5, 0, 1); N = len(P)
wear = np.clip(edge * ss(.35, .7, fbm(P, 5.0, 3, 4)) * 1.2, 0, 1); fine = noise(P, 60.0); brush = noise(P * np.array([4, 90, 4], F))
c = np.array([.105, .112, .125], F) * (1 + .25 * (fine[:, None] - .5)); r = .46 + .14 * (brush - .5); me = np.full(N, .85, F)
def put(k, col, rough, metal): global c, r, me; c = np.where(k[:, None], np.array(col, F), c); r = np.where(k, rough, r); me = np.where(k, metal, me)
put(is_("bezel"), (.055, .058, .066), .34, .3); put(is_("recess"), (.02, .02, .024), .6, 0); c = mix(c, np.array([.62, .63, .65], F), (wear * ~is_("recess"))[:, None]); r = mix(r, .28, wear)
put(is_("pin"), (.58, .59, .61), .28, 1); put(is_("accent"), (.80, .30, .06), .55, 0); put(is_("led"), (.10, .50, .40), .25, 0); em = is_("led") * 1.0
c = c * (1 - .35 * (1 - ss(.2, .8, ao)))[:, None]; A = np.zeros((*Z.shape, 4), F); A[..., :3] = .1; A[..., 3] = 1; A[used] = np.concatenate([c, 1 - em[:, None]], 1); Q = np.ones((*Z.shape, 3), F); Q[used] = np.stack([ao, r, me], 1)
Hh = np.zeros(Z.shape, F); Hh[used] = .0006 * brush * is_("frame") + .0008 * fine * is_("accent", "bezel"); png(os.path.join(OUT, "color.png"), A); png(os.path.join(OUT, "material.png"), Q); png(os.path.join(OUT, "normal.png"), relief(Hh, m["P"], used) * .5 + .5)

# posicao: junta, ponto de apoio, rot = [direcao "cima" da tela, direcao "direita" da tela] no espaco da peca
D = {"butterfly": ("handle_b", [.62, -10.45, -.485], [1, 0, 0, 0, 1, 0], 1.04), "bayonet": ("blade", [-.02, 1.42, -.235], [0, 1, 0, -1, 0, 0], .90),
     "karambit": ("blade", [-1.92, 9.02, .175], [0, -1, 0, -1, 0, 0], .88), "eclipse": ("blade", [-2.12, 9.30, .215], [0, -1, 0, -1, 0, 0], 1.0)}
for k, (j, p, rt, s) in D.items(): open(os.path.join(M.ASSETS, "knives", k, "counter.json"), "w").write(json.dumps({"joint": j, "pos": p, "rot": rt, "scale": s}) + "\n")
print("CONTADOR ok")
