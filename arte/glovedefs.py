# Desenho dos tres modelos de luva: pecas (forma) e zonas (costuras, tecidos, desgaste). Arte original.
import numpy as np
from glovelib import *
from artlib import noise, fbm, cells, mix

FLARE = [(-1, 1.9, 2.5, 1.45), (.4, 1.95, 2.6, 1.5), (1.8, 2.2, 2.8, 1.5), (3.2, 2.95, 3.2, 1.45), (4.5, 3.74, 3.74, 1.35), (5.6, 3.88, 3.88, 1.3), (12, 3.96, 3.96, 1.28)]


def rect(x, y, hx, hy, r):
    a, b = np.abs(x) - (hx - r), np.abs(y) - (hy - r); return np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2) + np.minimum(np.maximum(a, b), 0) - r


def shell(P, z1, wall=.30, lip=.10, flare=FLARE):
    """Cano da luva: casca com espessura, borda arredondada e bainha saliente."""
    c, q = cuff(P, flare); z = q[:, 2]; c = c - lip * np.exp(-((z - z1 + .28) / .22) ** 2)
    return smax(smax(c, -(c + wall), .14), smax(z - z1, .2 - z, .1), .16), c, q


def pads(P, amp, segs="ab"):
    """Almofadas nas costas das falanges."""
    o = np.zeros(len(P), F)
    for k in range(4):
        for i, s in enumerate("ab"):
            if s not in segs: continue
            if k == 0 and i == 0: continue             # por aqui passa o anel da Karambit e da Eclipse
            q = loc(P, "f%d%s" % (k, s)); L = LEN[k][i]; r = rect(q[:, 2] + L * (.56 if i == 0 else .52), q[:, 1], L * (.27 if i == 0 else .30), .56 * WID[k], .30)
            o = np.maximum(o, ss(.10, -.12, r) * ss(.1, .5, q[:, 0]) * ss(2.2, 1.4, q[:, 0]))
    return o * amp


def knuckles(P):
    """Coordenadas do no de cada dedo: (lateral, ao longo, para fora)."""
    return [(lambda q: (q[:, 1], -q[:, 2], q[:, 0]))(loc(P, "~f%da" % k)) for k in range(4)]


def wrap_angle(a): return (a + np.pi) % (2 * np.pi) - np.pi


# ---------------------------------------------------------------- esportiva
def sport():
    def body(P):
        h = hand(P) - pads(P, .085); s, c, q = shell(P, 6.6); return smin(h, s, .35)

    def guard(P):
        """Protetor de borracha unico, flexivel, com um gomo por no."""
        h = hand(P); r = None; top = None
        for k, (la, s, out) in enumerate(knuckles(P)):
            e = smax(rect(la, s + .30, .80 * WID[k] / .97, .92, .42), .15 - out, .2); r = e if r is None else smin(r, e, .10)
            b = .13 * np.exp(-(la / .55) ** 2) * np.exp(-((s + .28) / .75) ** 2); top = b if top is None else np.maximum(top, b)
        y = P[:, 1]; z = P[:, 2]; bridge = smax(rect(y - .05, z + .95 - .10 * np.abs(y), 3.62, .52, .34), 2.2 - P[:, 0], .2); r = smin(r, bridge, .35)
        ridge = .035 * np.cos((z + .16 * np.abs(y)) * 2 * np.pi / .46) * ss(-.05, -.3, r)
        return smax(smax(h - .22 - top - ridge, -(h + .1), .1), r, .16)

    def strap(P):
        c, q = cuff(P, FLARE); return smax(smax(c - .20, -(c + .08), .1), np.abs(q[:, 2] - 2.15) - .86, .14)

    def tab(P):
        """Ponta do fecho: camada de cima, com a ponta arredondada nas costas da mao."""
        c, q = cuff(P, FLARE); a = np.arctan2(q[:, 1], q[:, 0]) * 2.5; r = rect(a - .15, q[:, 2] - 2.15, 1.95, .70, .45)
        return smax(smax(c - .40, -(c - .14), .1), r, .13)
    return [("body", body, .135, .42), ("guard", guard, .085, .34), ("strap", strap, .10, .30), ("tab", tab, .085, .30)]


PARTS = {"sport": sport}


# ---------------------------------------------------------------- superficie
class Skin:
    """Monta zonas de material de tras para a frente."""
    def __init__(s, n): s.v = {k: np.full(n, d, F) for k, d in dict(lum=1, m1=0, m2=0, wear=0, rough=.7, metal=0, sheen=0, height=0, ao=1).items()}
    def put(s, m, zone=None, **k):
        """m = mascara 0..1; zone: 1 dominante, 2 secundaria, 3 neutra, 4 linha. height e somado; os demais sao misturados."""
        if zone: k.update(m1=float(zone in (1, 4)), m2=float(zone in (2, 4)))
        for a, b in k.items(): s.v[a] = s.v[a] + m * b if a == "height" else s.v[a] * (1 - m) + m * b
    def flat(s, m): s.v["height"] = s.v["height"] * (1 - m)       # apaga o relevo do que esta por baixo
    def mul(s, a, f): s.v[a] = s.v[a] * f


def seam(k, d, along, depth=.03, thread=True, gap=.13, pitch=.27, sides=(-1, 1)):
    """Costura: sulco onde d = 0 e pontos de linha dos dois lados. along = comprimento ao longo dela."""
    k.put(1.0, height=-depth * np.exp(-(d / .035) ** 2) + depth * .55 * (np.exp(-((np.abs(d) - .085) / .055) ** 2))); k.mul("ao", 1 - .55 * np.exp(-(d / .04) ** 2))
    if not thread: return
    for s in sides:
        u = (along / pitch + (.5 if s > 0 else 0)) % 1 - .5; e = rect(u * pitch, d - s * gap, .100, .030, .030); m = ss(.012, -.008, e)
        k.put(ss(.05, .0, e) * (1 - m), height=-.010, ao=.75); k.put(m, 4, height=.020 * np.sqrt(np.clip(1 - ((d - s * gap) / .034) ** 2, 0, 1)), rough=.62, lum=.96 + .10 * np.cos((u * pitch + (d - s * gap)) * 90), sheen=.25, metal=0, wear=0, ao=1)


def folds(c, amp, seg=None):
    """Rugas de flexao: nas costas das juntas e do lado da palma."""
    o = np.zeros(len(c["s"]), F); nx = c["n"][:, 0]; P = c["P"]
    for k in range(4):
        m = c["comp"] == k
        if not m.any(): continue
        j = [LEN[k][0], LEN[k][0] + LEN[k][1]]; s = c["s"][m] + .05 * np.sin(c["lat"][m] * 5 + k) + .05 * (noise(P[m], 2.0, k) - .5); v = np.zeros(m.sum(), F)
        for q, w in zip(j, (.62, .48)):
            u = (s - q); back = ss(-.1, .5, nx[m]); v += back * np.exp(-(u / w) ** 2) * (.5 + .5 * np.cos(u * 2 * np.pi / .27)) - (1 - back) * (np.exp(-((u + .10) / .055) ** 2) + .8 * np.exp(-((u - .13) / .05) ** 2))
        o[m] = v
    m = c["comp"] == 4; u = c["ts"][m] - 3.1; o[m] = np.exp(-(u / .55) ** 2) * (.5 + .5 * np.cos(u * 2 * np.pi / .27)) * .8
    return o * amp


def wrinkles(c, amp=.05):
    """Dobras largas do tecido: em volta do punho, na base do polegar e atravessadas nas costas da mao."""
    P = c["P"]; q = c["qf"]; w = c["W"][:, 2] + .5 * c["W"][:, 1]; z = q[:, 2] + .5 * (fbm(P, .55, 3, 3) - .5) * 2
    a = np.cos(z * 2 * np.pi / .85) * ss(.15, .5, w) * ss(1.0, .7, w); b = (np.abs(fbm(P * np.array([1, .45, 1.2], F), .9, 3, 21) - .5) * 9); b = np.exp(-b * b)
    t = np.cos((c["ts"] + .4 * np.sin(P[:, 0] * 2)) * 2 * np.pi / .75) * ss(.1, .4, c["wt"]) * ss(.98, .7, c["wt"]); return amp * (a * .8 + t * .7 - b * .9 * (c["comp"] >= 5))


def set_in(k, c, zone_thread=True):
    """Costuras que fecham o polegar e o punho; as cores mudam exatamente nelas."""
    P = c["P"]; q = loc(P, "ta"); a = np.arctan2(q[:, 1], q[:, 0]) * 1.25; seam(k, np.where(c["wrist"] < .4, (c["wt"] - .5) * 2.1, 9), a, thread=zone_thread)
    w = np.arctan2(c["qf"][:, 1], c["qf"][:, 0]) * 2.7; seam(k, (c["wrist"] - .45) * 2.6, w, thread=zone_thread, sides=(1,))


def leather(P, s=9.0):
    e, v = cells(P, s); return ss(0, .28, e), v


def sport_surface(c):
    P, Z, n, s, lat = c["P"], c["Z"], c["n"], c["s"], c["lat"]; N = len(P); k = Skin(N); is_ = lambda x: Z == c["names"].index(x)
    cloud = fbm(P, 1.3, 4); fine = noise(P, 34.0); nx = n[:, 0]; qf = c["qf"]; ang = np.arctan2(qf[:, 1], qf[:, 0]); wrist = c["wrist"] = c["W"][:, 1] + .6 * c["W"][:, 2]; low = ss(.44, .46, wrist)
    along = np.where(c["wt"] > .5, c["ts"], s); body = is_("body")
    # tecido tecnico nas costas: trama em favo fino, feita das coordenadas do dedo e da mao
    u, v = along * 9.5, np.where(c["comp"] == 6, ang * 3.3, lat) * 9.5; knit = np.abs(np.sin(np.pi * (u + v * .5))) * np.abs(np.sin(np.pi * (u - v * .5))); knit = ss(.02, .55, knit)
    k.put(1.0, 1, lum=.86 + .20 * knit + .10 * (cloud - .5), rough=.80, sheen=.55, height=.013 * knit)
    # palma e laterais: camurca sintetica
    side = np.where(c["comp"] == 5, mix((P[:, 0] - 1.9) * .9, nx + .06, ss(-.9, .0, s)), nx + .06); edge = ss(.03, -.03, side); gr, gv = leather(P, 13.0); palm_ = edge * (1 - low)
    k.put(palm_, 2, lum=.88 + .16 * gr + .16 * (cloud - .5) + .05 * (fine - .5), rough=.90, sheen=.35, height=-.013 * knit + .008 * gr)
    # pastilhas de silicone na palma e na ponta dos dedos
    hx, hy = P[:, 1] * 2.0, P[:, 2] * 2.0; onp = (c["comp"] == 5) & (P[:, 0] < 1.75) & (nx < -.55); fa = (c["comp"] < 5) & (nx < -.62)
    hx = np.where(fa, lat * 2.6, hx); hy = np.where(fa, along * 2.6, hy); r_ = np.round(hy / .866); hx2 = hx - .5 * (r_ % 2); dot = np.hypot(hx2 - np.round(hx2), hy - r_ * .866)
    area = np.where(fa, ss(.55, .7, np.abs(np.sin((along - .2) * 1.15))), 1.0) * (onp | fa) * ss(.5, .62, fbm(P, .5, 2, 9) + .22); m = ss(.33, .27, dot) * area
    k.put(m, 3, lum=1.0, rough=.42, sheen=0, height=.030 * ss(.36, .22, dot))
    if body.any():
        # painel central das costas da mao e recortes em V, entre a borracha dos nos e o punho
        y, z = P[:, 1], P[:, 2]; vz = z + .42 * np.abs(y); top = (nx > .25) & (c["comp"] == 5)
        d1 = np.where(top, np.abs(y) - 2.35 - .06 * z, 9)
        for q in (.9, 1.75, 2.6):
            e = np.maximum(np.abs(vz - q) - .17, np.abs(y) - (1.95 - .26 * q)); m = ss(.035, -.035, e) * top; mesh_ = ss(.25, .6, np.hypot(((y * 7) % 1) - .5, ((z * 7) % 1) - .5) * 2)
            k.put(m, 3, lum=.45 + .7 * mesh_, rough=.75, sheen=.1, height=-.055 + .02 * mesh_); k.put(np.exp(-(e / .05) ** 2) * top, height=.022)
        k.put(ss(.03, -.03, -d1) * top * (1 - low), 2, lum=.95 + .12 * gr, rough=.62, sheen=.12, height=-.012 * knit + .006 * gr); seam(k, np.where(top & (wrist < .44), d1, 9), z)
        tl = np.array([sum(LEN[i]) for i in range(4)] + [5.6, 99, 99], F)[c["comp"]]; sd = np.where(wrist < .44, side * np.where(c["comp"] < 5, .95, 1.4), 9)
        seam(k, sd, along, thread=False); seam(k, np.where((along < tl - .35) & (np.abs(c["wt"] - .5) > .12), sd, 9), along, depth=0)
        k.put(1.0, height=wrinkles(c))
        # almofadas dos dedos
        pad = pads(P, 1.0); m = ss(.45, .62, pad); k.flat(m); k.put(m, 3, lum=1.0, rough=.50, sheen=0, height=.012 * np.cos(along * 2 * np.pi / .22)); k.put(np.exp(-((pad - .5) / .10) ** 2), height=-.018, ao=.8)
        k.put(1.0, height=folds(c, .030) * (1 - m)); f = folds(c, 1.0); k.mul("lum", 1 - .10 * f * (nx > 0)); k.mul("ao", 1 - .28 * np.clip(1 - f, 0, 1) * (f > .02) * (nx > 0))
        # cano de neoprene: canelado, bainha e forro
        zc = qf[:, 2]; cd = cuff(P, FLARE)[0]; m = low; k.mul("height", 1 - m); k.put(m, height=wrinkles(c, .03) + .004 * noise(P, 22.0, 3)); rib = np.cos(ang * 46) * ss(3.0, 3.6, zc) * ss(6.1, 5.7, zc)
        k.put(m * ss(6.05, 6.0, zc), 1, lum=.95 + .05 * rib + .10 * (cloud - .5), rough=.72, sheen=.35, height=.016 * rib)
        k.put(m * ss(6.02, 6.08, zc), 2, lum=.95, rough=.66, sheen=.15); seam(k, np.where(m > .5, zc - 5.98, 9), ang * 3.9, sides=(-1,))
        k.put(m * ((cd < -.16) & (zc > 2)), 3, lum=.8, rough=.95, sheen=.3); set_in(k, c)
    g = is_("guard")
    if g.any():
        k.flat(1. * g); k.put(1. * g, 3, lum=1.0 + .10 * (cloud - .5), rough=.46 + .10 * (fine - .5), sheen=0, height=.0025 * fine, wear=0); out = np.full(N, 9, F); la_ = np.zeros(N, F)
        for i, (la, sx, o) in enumerate(knuckles(P)): m = np.abs(la) < 1.0; out = np.where(m, np.minimum(out, np.abs(rect(la, sx + .30, .46, .46, .24))), out)
        inn = np.min([rect(la, sx + .30, .46, .46, .24) for la, sx, o in knuckles(P)], 0); k.put(ss(.03, -.03, inn) * g, 1, lum=1.0, rough=.36, sheen=0); k.put(np.exp(-(inn / .045) ** 2) * g, height=-.028, ao=.65)
    st = is_("strap") | is_("tab")
    if st.any():
        z = qf[:, 2] - 2.15; a = ang * 2.5; t = is_("tab"); tw = np.abs(np.sin((z + a) * 26)) * .5 + np.abs(np.sin((z - a) * 26)) * .5
        k.flat(1. * st); k.put(1. * st, 2, lum=.90 + .16 * tw, rough=.82, sheen=.4, height=.010 * tw); seam(k, np.where(is_("strap"), np.abs(z) - .66, 9), a, sides=(0,), gap=0)
        r = rect(a - .15, z, 1.95, .70, .45); seam(k, np.where(t, r + .16, 9), a + z, sides=(0,), gap=0)
        ri = rect(a + .05, z, 1.15, .30, .16); m = ss(.03, -.03, ri) * t; k.put(m, 1, lum=1.0, rough=.40, sheen=0, height=.03 - .010 * tw); k.put(np.exp(-(ri / .04) ** 2) * t, height=-.012, ao=.75)
        for q in (-.62, -.31, 0, .31, .62): k.put(ss(.02, -.02, np.abs(a + .05 - q + z * .5) - .05) * m, 3, height=-.02, rough=.55)
    convex(k, c, .9, .35); return k.v


def convex(k, c, amt, base):
    """Desgaste nas quinas e pontos altos, e sujeira nos vincos."""
    P = c["P"]; w = fbm(P, 2.4, 4, 40); tip = np.zeros(len(P), F)
    for i in range(4): tip = np.maximum(tip, (c["comp"] == i) * ss(sum(LEN[i]) - .9, sum(LEN[i]) + .2, c["s"]))
    kn = np.max([np.exp(-(la / .5) ** 2 - (s / .7) ** 2) * (o > .5) for la, s, o in knuckles(P)], 0); m = np.clip(tip * .7 + kn * .8 + .12, 0, 1)
    k.put(np.clip(amt * m * ss(.48, .78, w + .25 * noise(P, 16.0, 5) - .1), 0, .8), wear=1.0); k.mul("lum", 1 - base * .4 * ss(.62, .25, c["ao"])); k.v["wear"] = np.clip(k.v["wear"] + .20 * ss(.6, .9, w), 0, 1)


SURFACE = {"sport": sport_surface}
