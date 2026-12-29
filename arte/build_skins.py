# Skins em camadas (6 a 13): cada uma guarda so o desenho e o material; escovado, desgaste e sombra vem do detail.png da faca.
# color: RGB + A (abaixo de 1 = brilha sozinho). material: R altura, G aspereza, B metal. detail: R escovado, G desgaste das quinas, B sombra.
# Uso: python build_skins.py <butterfly|bayonet|karambit> [skin...|detail]
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from artlib import *
from rig import ASSETS

rgb = lambda *c: np.array(c, F)[None, :]
gray = lambda v: np.repeat(np.asarray(v, F)[:, None], 3, 1)


class Knife:
    def __init__(s, kid):
        m = np.load(os.path.join(HERE, "cache", kid + "_maps.npz")); b = np.load(os.path.join(HERE, "cache", kid + "_bake.npz")); s.kid = kid; st = 2 if DRAFT else 1; g = lambda a: a[::st, ::st]
        s.Z = g(m["Z"]); s.used = s.Z != 255; names = list(m["zones"]); s.P = g(m["P"])[s.used]; s.N = g(m["N"])[s.used]; z = s.Z[s.used]; s.part = np.array(m["parts"])[g(m["part"])[s.used]]; s.n = len(s.P)
        is_ = lambda *k: np.isin(z, [names.index(x) for x in k if x in names]); s.ao = np.clip(g(b["ao"])[s.used], 0, 1); s.convex = np.clip((1 - g(b["edge"])[s.used]) * 5, 0, 1) * ss(.55, .95, s.ao)
        s.blade = is_("blade_spine", "blade_flat", "blade_fuller", "blade_grind", "blade_edge", "tang"); s.grind, s.edge, s.fuller, s.flat = is_("blade_grind"), is_("blade_edge"), is_("blade_fuller"), is_("blade_flat")
        s.handle, s.inner, s.pin, s.recess, s.grip, s.panel = is_("handle", "guard", "latch"), is_("spacer"), is_("pin"), is_("recess"), is_("grip"), is_("grip_panel"); s.face = np.abs(s.N[:, 2]) > .75
        s.cloud = fbm(s.P, .9, 4); s.micro = noise(s.P, 55.0, 3)
        s.near = [np.roll(s.used, sh, ax) for sh, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1))]

    def image(s, v, fill):
        """Mapa 2D com as bordas das ilhas esticadas, para nada vazar nem marcar emenda."""
        v = np.asarray(v, F).reshape(s.n, -1); a = np.zeros((*s.Z.shape, v.shape[1]), F); a[:] = fill; a[s.used] = v; ok = s.used.copy()
        for _ in range(3 if DRAFT else 5):
            for sh, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1)): src = np.roll(ok, sh, ax); m = src & ~ok; a[m] = np.roll(a, sh, ax)[m]; ok |= m
        return a

    def detail(s):
        P = s.P; an = np.where(s.blade[:, None], np.array([2.2, 70, 2.2], F), np.array([60, 1.6, 60], F)); br = noise(P * an, 1.0) * .6 + noise(P * an * 2.3, 1.0, 9) * .4; w = np.clip(s.edge + s.convex * ss(.42, .72, fbm(P, 2.6, 4, 40)), 0, 1)
        a = s.image(np.stack([np.round(br * 12) / 12, np.round(w * 12) / 12, np.round(s.ao * 48) / 48], 1), (.5, 0, 1)); return png(os.path.join(ASSETS, "knives", s.kid, "detail.png"), a)


# ---------------------------------------------------------------- desenhos. Devolvem cor, brilho proprio, altura, aspereza, metal
def base(k, col, rough, metal, pin=(.55, .56, .58), pinr=.28):
    """Pinos e furos iguais em todas; o resto e da skin."""
    c, e, h, r, m = col; hard = k.pin | k.recess; c = np.where(k.pin[:, None], rgb(*pin), np.where(k.recess[:, None], rgb(.07, .07, .08), c)); r = np.where(k.pin, pinr, np.where(k.recess, .7, r)); m = np.where(k.pin, 1, np.where(k.recess, .3, m)); return c, np.where(hard, 0, e), np.where(hard, .5, h), r, m


def soft(k, col): return rgb(*col) * (1 + .10 * (k.cloud - .5))[:, None]


def deep_blue(k):
    c = rgb(.012, .165, .60) * (1 + .30 * (k.cloud - .5))[:, None]; o = np.ones(k.n, F); r = .14 * o; dark = k.inner | k.fuller; c = np.where(dark[:, None], rgb(.010, .06, .22), c); r = np.where(dark, .24, r)
    side = k.handle & ~k.face; c = np.where(side[:, None], rgb(.010, .105, .40), c); g = k.grip | k.panel; c = np.where(g[:, None], soft(k, (.035, .050, .095)), c); return c, 0 * o, .5 * o, np.where(g, .50, r), np.where(g, 0., 1.)


def emerald(k):
    P = k.P; o = np.ones(k.n, F); q = P + (np.stack([fbm(P, .8, 3, i) for i in (3, 33, 63)], 1) - .5) * 1.1; e, v = cells(q, .62, 2.0); e2, v2 = cells(q, 1.5, 9.0); t = np.clip(.50 * v + .28 * v2 + .35 * (k.cloud - .5) * 2, 0, 1)
    c = mix(rgb(.010, .20, .095), rgb(.075, .66, .33), t[:, None]); vein = np.exp(-(e / .05) ** 2) * .55 + np.exp(-(e2 / .05) ** 2) * .22; c = mix(c, rgb(.30, .92, .58), np.clip(vein * ss(.3, .7, fbm(P, 1.6, 3, 50)), 0, .7)[:, None])
    c = np.where(k.inner[:, None], c * .45, c); g = k.grip | k.panel; c = np.where(g[:, None], c * .42, c); return c, .035 * vein, .5 * o, np.where(g, .34, .22 - .08 * t), np.where(g, .55, 1.)


def galaxy(k):
    P = k.P; o = np.ones(k.n, F); q = P * np.array([1, .8, 1], F); w = np.stack([fbm(q, .42, 4, i) for i in (5, 45, 85)], 1) - .5; q2 = q + 3.0 * w; a = fbm(q2, .55, 5, 11); b = fbm(q2, .8, 4, 71); arm = ss(.44, .70, a); core = ss(.58, .78, a) * ss(.40, .66, b)
    c = mix(rgb(.050, .020, .115), rgb(.40, .10, .66), arm[:, None]); c = mix(c, rgb(.12, .24, .72), (ss(.52, .72, b) * .65 * (1 - core))[:, None]); c = mix(c, rgb(.95, .42, .86), (core * .75)[:, None]); st = np.zeros(k.n, F); hue = np.zeros((k.n, 3), F)
    for s, th, size, off in ((2.4, .72, .085, 0.), (4.6, .66, .070, 40.), (1.1, .74, .070, 90.)):         # tres camadas de estrelas pequenas
        i = np.floor(P * s + off).astype(np.int64); d = np.full(k.n, 9., F); lum = np.zeros(k.n, F); u = lum.copy(); from_ = (P * s + off)
        import artlib as AL
        n_ = AL._i(*i.T); p = np.stack([AL._val[(n_ * 7 + j) & 4095] for j in (1, 2, 3)], 1) * .6 + .2; keep = AL._val[(n_ * 13 + 5) & 4095]; nz = np.abs(k.N); ax = np.argmax(nz, 1); dv = from_ - i - p; dv[np.arange(k.n), ax] *= .25; d = np.linalg.norm(dv, axis=1)
        m = ss(size * (.6 + keep), 0, d) * (keep > th); st = np.maximum(st, m); hue = np.where((m > .02)[:, None], mix(rgb(.72, .82, 1.0), rgb(1.0, .86, .80), AL._val[(n_ * 29) & 4095][:, None]), hue)
    dim = np.where(k.inner | k.grip | k.panel, .45, 1.0); c = c * dim[:, None]; c = mix(c, hue, st[:, None]); return c, np.clip(st * .9 + core * .06 + arm * .02, 0, 1), .5 * o, np.where(k.grip | k.panel, .42, .24), np.where(k.grip | k.panel, .2, .80) * (1 - st)


def rosette(P, s):
    """Guilhoche: rosetas de linhas finas numa malha hexagonal. Devolve a distancia a linha mais proxima."""
    x, y = P[:, 0] / s, P[:, 1] / s; d = np.full(len(P), 9., F); r_ = np.round(y / .866)
    for j in (-1, 0, 1):
        cy = r_ + j; off = .5 * (cy % 2); cx = np.round(x - off) + off
        for i in (-1, 0, 1):
            dx, dy = x - cx - i, y - cy * .866; r = np.hypot(dx, dy); a = np.arctan2(dy, dx)
            for r0, am, n, ph in ((.17, .30, 6, 0.), (.34, .22, 6, np.pi), (.34, .22, 6, 0.), (.50, .12, 12, 0.)): d = np.minimum(d, np.abs(r - r0 * (1 + am * np.cos(n * a + ph))))
    return d * s


def gold(k):
    P = k.P; o = np.ones(k.n, F); c = rgb(1.0, .72, .27) * (1 + .14 * (k.cloud - .5))[:, None]; q = P + np.array([.2, .35, 0], F); d = rosette(q, 1.75); on = k.face & (k.flat | (k.handle & (k.part != "latch"))) & ~k.grip; border = 1.0
    line = ss(.034, .012, d) * on; c = mix(c, rgb(.40, .235, .075), (line * .85)[:, None]); r = .27 + .22 * line; h = .5 - .42 * line; c = np.where(k.fuller[:, None], rgb(.72, .47, .15), c); c = np.where(k.inner[:, None], rgb(.50, .32, .11), c)
    g = k.grip | k.panel; weave = np.abs(np.sin(P[:, 1] * 9 + P[:, 0] * 9)) * np.abs(np.sin(P[:, 1] * 9 - P[:, 0] * 9)); pat = ss(.02, .10, weave); c = np.where(g[:, None], mix(rgb(.78, .52, .18), rgb(.075, .062, .055), pat[:, None]), c)
    return c, 0 * o, np.where(g, .35 + .25 * pat, h), np.where(g, mix(.34, .56, pat), r), np.where(g, 1 - pat, 1.)


def finish(k, c, r, me, grip=(.040, .041, .045), inner=.45):
    """Cabo sobrio: empunhadura de polimero escuro, separadores escurecidos."""
    c = np.where(k.inner[:, None], c * inner, c); g = k.grip | k.panel; c = np.where(g[:, None], soft(k, grip), c); return c, np.zeros(k.n, F), .5 * np.ones(k.n, F), np.where(g, .62, r), np.where(g, 0., me)


def tempered(k):
    """Aco temperado: manchas de oxido azul, roxo e palha, como no tratamento termico de verdade."""
    P = k.P; q = P * np.array([1, .85, 1], F); w = np.stack([fbm(q, .55, 4, i) for i in (7, 57, 97)], 1) - .5; q2 = q + 2.4 * w; a = fbm(q2, .50, 5, 15); b = fbm(q + 1.2 * w, 1.7, 4, 65); t = np.clip((a - .5) * 2.5 + .44 + (b - .5) * .75, 0, 1)
    x = [0, .14, .27, .40, .50, .60, .72, .86, 1]; col = [(.13, .21, .42), (.16, .30, .56), (.30, .46, .66), (.25, .24, .45), (.42, .27, .42), (.54, .37, .30), (.74, .58, .36), (.76, .69, .53), (.63, .63, .62)]
    c = np.stack([np.interp(t, x, [v[i] for v in col]) for i in range(3)], 1).astype(F); c = c * (.90 + .22 * (fbm(P, 3.4, 3, 8) - .5))[:, None]; return finish(k, c, .20 + .10 * (b - .5), 1.)


def marble(k):
    """Marmorizado: cores fluidas anodizadas sobre metal polido, com veios escuros de fumaca."""
    P = k.P; q = P * np.array([1, .62, 1], F); w = np.stack([fbm(q, .38, 4, i) for i in (9, 49, 89)], 1) - .5; q2 = q + 3.6 * w; w2 = np.stack([fbm(q2, .7, 3, i) for i in (19, 59)], 1) - .5; t = fbm(q2 + 1.3 * np.stack([w2[:, 0], w2[:, 1], 0 * w2[:, 0]], 1), .42, 4, 33); t = np.clip((t - .5) * 2.9 + .5, 0, 1)
    x = [0, .22, .33, .46, .55, .64, .78, 1]; col = [(.07, .16, .47), (.10, .28, .64), (.11, .11, .29), (.36, .05, .10), (.68, .09, .09), (.78, .30, .11), (.86, .62, .20), (.83, .70, .32)]
    c = np.stack([np.interp(t, x, [v[i] for v in col]) for i in range(3)], 1).astype(F); smoke = ss(.50, .72, fbm(q2, .85, 5, 71)); c = c * (1 - .68 * smoke)[:, None]; return finish(k, c, .16 + .10 * smoke, 1.)


def smoke_pink(k):
    """Rosa fume: metal polido rosa e magenta com nuvens pretas fluidas, mais fechadas perto do cabo."""
    P = k.P; q = P * np.array([1, .58, 1], F); w = np.stack([fbm(q, .36, 4, i) for i in (13, 53, 93)], 1) - .5; q2 = q + 3.2 * w; w2 = np.stack([fbm(q2, .8, 3, i) for i in (23, 63, 83)], 1) - .5; q3 = q2 + 1.5 * w2; a = fbm(q3, .50, 5, 37); b = fbm(q3, .62, 4, 73)
    t = np.clip((b - .5) * 2.6 + .5, 0, 1); x = [0, .30, .52, .74, 1]; col = [(.26, .05, .36), (.52, .05, .36), (.78, .09, .37), (.90, .24, .47), (.95, .46, .62)]; c = np.stack([np.interp(t, x, [v[i] for v in col]) for i in range(3)], 1).astype(F)
    sm = ss(.47, .62, a); c = mix(c, rgb(.040, .022, .045), (.94 * sm)[:, None]); return finish(k, c, .16 + .08 * sm, 1.)


def widow(k):
    """Teia desenhada fio a fio (raios e aneis que cedem entre eles) sobre vermelho escuro envernizado."""
    P = k.P; o = np.ones(k.n, F); s = 4.2; x, y = P[:, 0] / s + .31, P[:, 1] / s + .12; ix, iy = np.floor(x), np.floor(y); D = []
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            cx, cy = ix + a, iy + b; h = lambda q: (np.sin(cx * 127.1 + cy * 311.7 + q) * 43758.5453) % 1; D.append((np.hypot(x - cx - .2 - .6 * h(0), y - cy - .2 - .6 * h(2)), np.arctan2(y - cy - .2 - .6 * h(2), x - cx - .2 - .6 * h(0)), h(5)))
    R = np.stack([d[0] for d in D]); j = np.argmin(R, 0); n = np.arange(k.n); r = R[j, n]; an = np.stack([d[1] for d in D])[j, n]; hh = np.stack([d[2] for d in D])[j, n]; r2 = np.partition(R, 1, 0)[1]
    an = an + .10 * (noise(P, 1.6, 3) - .5); m = 10 + np.floor(hh * 3); sec = (an / (2 * np.pi) + hh) * m; fr = np.abs(sec - np.round(sec)); ray = fr / m * 2 * np.pi * r * s; sag = r * s * (1 + .13 * (1 - (2 * fr) ** 2) - .13); ring = np.abs(((sag / .43 + .35 * hh) % 1) - .5) * .43
    ed = (r2 - r) * s * .5; w = .014 + .015 * noise(P, 3.0, 7); th = np.maximum(ss(w + .012, w - .006, ray), np.maximum(ss(w + .008, w - .008, ring) * .92, ss(.6 * w + .010, .6 * w - .006, ed))); side = ss(.55, .85, np.abs(k.N[:, 2])); th = th * side * (noise(P, 1.4, 13) > .16)
    c = rgb(.50, .016, .028) * (1 + .60 * (k.cloud - .5) + .22 * (fbm(P, 2.8, 3, 9) - .5))[:, None]; c = mix(c, rgb(.018, .014, .016), th[:, None]); a = finish(k, c, .27 + .10 * th, .9); return a[0], a[1], a[2], a[3], a[4]


# brush: escovado na cor e na aspereza; wear: cor do metal exposto, aspereza e quanto aparece; coat: verniz; bump: relevo da altura
S = {"deep_blue": (deep_blue, "Azul Metálico", "Metallic Blue", dict(brush=[.05, .04], wear=[.80, .84, .92, .18, .75], coat=.7, bump=0)), "emerald": (emerald, "Verde Esmeralda", "Emerald Green", dict(brush=[.34, .05], wear=[.70, .95, .80, .18, .55], coat=1.0, bump=0)),
     "galaxy": (galaxy, "Roxo Galáxia", "Purple Galaxy", dict(brush=[.04, .03], wear=[.74, .66, .92, .22, .55], coat=.8, bump=0)), "gold": (gold, "Dourado", "Gold", dict(brush=[.15, .22], wear=[1.0, .84, .48, .18, .8], coat=0, bump=.55)),
     "tempered": (tempered, "Aço Temperado", "Tempered Steel", dict(brush=[.10, .09], wear=[.72, .70, .66, .22, .55], coat=0, bump=0)), "marble": (marble, "Marmorizado", "Marbled", dict(brush=[.09, .06], wear=[.84, .84, .87, .18, .6], coat=.25, bump=0)),
     "smoke_pink": (smoke_pink, "Rosa Fumê", "Smoked Pink", dict(brush=[.08, .05], wear=[.86, .82, .86, .18, .6], coat=.25, bump=0)), "widow": (widow, "Viúva Negra", "Black Widow", dict(brush=[.08, .08], wear=[.64, .62, .62, .26, .8], coat=.35, bump=0))}

if __name__ == "__main__":
    kid, only = sys.argv[1], sys.argv[2:]; k = Knife(kid); out = {}
    if not only or "detail" in only: out["detail"] = k.detail()
    for s, (f, pt, en, lay) in S.items():
        if only and s not in only: continue
        c, e, h, r, m = base(k, f(k), 0, 0); st = 4 / 255; q = lambda v, n: np.round(np.clip(v, 0, 1) * n) / n; d = os.path.join(ASSETS, "knives", kid, "skins", s)
        A = k.image(np.concatenate([np.round(np.clip(c, 0, 1) / st) * st, 1 - q(e, 255)[:, None]], 1), 0); M = k.image(np.stack([q(h, 40 if lay["bump"] else 1), q(r, 24), q(m, 8)], 1), .5)
        out[s] = png(os.path.join(d, "color.png"), A) + png(os.path.join(d, "material.png"), M); open(os.path.join(d, "skin.json"), "w", encoding="utf-8").write(json.dumps({"name": {"pt_BR": pt, "en_US": en}, "layer": lay}, ensure_ascii=False) + "\n")
    print(kid, {a: round(b / 1e6, 2) for a, b in out.items()}, "MB %.1f" % (sum(out.values()) / 1e6))
