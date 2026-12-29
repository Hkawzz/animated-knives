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


# ---------------------------------------------------------------- motociclista
FLARE_M = [(-1, 1.9, 2.5, 1.45), (.4, 1.98, 2.62, 1.45), (1.8, 2.24, 2.85, 1.45), (3.2, 3.0, 3.25, 1.4), (4.5, 3.90, 3.90, 1.3), (5.6, 4.12, 4.12, 1.2), (7.3, 4.36, 4.36, 1.2), (12, 4.4, 4.4, 1.2)]


def slots(P):
    """Tres entradas de ar na placa das costas da mao."""
    y, z = P[:, 1], P[:, 2]; return np.min([rect(y - q - .10 * z, z - .05 + .10 * abs(q), .16, .52, .15) for q in (-1.15, 0, 1.15)], 0)


def moto():
    def body(P):
        h = hand(P) - pads(P, .06) - .012; s, c, q = shell(P, 7.2, wall=.24, lip=.13, flare=FLARE_M); return smin(h, s, .35)

    def armor(P):
        """Casco rigido: uma cupula facetada por no e uma placa com entradas de ar."""
        h = hand(P); r = None; top = None
        for k, (la, s, out) in enumerate(knuckles(P)):
            w = WID[k] / .97; e = smax(rect(la, s + .22, .80 * w, .84, .24), .2 - out, .1); r = e if r is None else smin(r, e, .06)
            t = .34 * np.clip(1 - np.maximum(np.abs(la) / (1.02 * w), np.abs(s + .18) / 1.08) ** 2.4, 0, 1); top = t if top is None else np.maximum(top, t)
        y, z = P[:, 1], P[:, 2]; hw = 3.35 - .42 * np.clip(z + 1.2, 0, 3); plate = smax(rect(y - .05, z + .32, 3.4, 1.02, .22), np.abs(y - .05) - hw, .1); r = smin(r, smax(plate, 2.2 - P[:, 0], .1), .10)
        step = .07 * ss(.02, -.10, rect(y - .05, z - .02, 2.1 - .25 * np.clip(z, -1, 1), .72, .2)); v = ss(.03, -.05, slots(P)); return smax(smax(h - .20 - top - step + .09 * v, -(h + .1), .06), r, .09)

    def strap(P): c, q = cuff(P, FLARE_M); return smax(smax(c - .19, -(c + .08), .08), np.abs(q[:, 2] - 2.05) - .66, .10)

    def buckle(P):
        """Fivela, pino e rebites de metal."""
        c, q = cuff(P, FLARE_M); a = np.arctan2(q[:, 1], q[:, 0]) * 2.5; z = q[:, 2] - 2.05; ring = smax(rect(a - .1, z, .82, .90, .22), -rect(a - .1, z, .54, .62, .12), .06)
        o = smax(smax(ring, c - .40, .10), .12 - c, .06); pin = smax(smax(rect(a - .1, z, .62, .085, .08), c - .43, .06), .12 - c, .05); o = np.minimum(o, pin)
        for x in (-1.35, -2.0, 1.75): d = np.hypot(a - x, z); o = np.minimum(o, smax(smax(d - .20, c - .31 + .9 * d * d, .04), .1 - c, .04))
        return o
    return [("body", body, .135, .40), ("armor", armor, .075, .30), ("strap", strap, .10, .30), ("buckle", buckle, .055, .30)]


# ---------------------------------------------------------------- faixas
WRAP = [("h", (0, .04, 1), 3.9, 1.1), ("h", (0, -.12, 1), 2.7, 1.1), ("h", (0, .10, 1), 1.55, 1.05), ("h", (0, -.16, 1), .35, 1.0), ("h", (0, .52, .85), .35, .98), ("h", (0, -.58, .82), 1.15, .98), ("h", (0, .05, 1), -1.95, 1.02), ("h", (0, -.10, 1), -.95, .92),
        ("w", (0, -.13, 1), 5.35, 1.02), ("w", (0, .11, 1), 4.1, 1.05), ("w", (0, -.09, 1), 2.85, 1.05), ("w", (0, .12, 1), .35, 1.02), ("w", (0, -.07, 1), 1.55, 1.08)]


def bands(P):
    """Voltas da faixa: cada uma e um anel em volta da mao ou do punho, por cima das anteriores. Devolve altura, indice da de cima, posicao na largura e limite."""
    q = loc(P, "forearm"); H = np.zeros(len(P), F); top = np.full(len(P), -1); u = np.zeros(len(P), F); hw = np.ones(len(P), F)
    thumb_ = ss(.35, .05, thumb(P)) * ss(-1.2, -.4, -loc(P, "~ta")[:, 2]); fing = ss(-2.75, -3.05, P[:, 2])
    for i, (sp, d, o, w) in enumerate(WRAP):
        d = np.array(d, F); x = P if sp == "h" else q; ang = np.arctan2(x[:, 1], x[:, 0] - (1.8 if sp == "h" else 0)); v = x @ (d / np.linalg.norm(d)) - o + .07 * np.sin(ang * 2 + i * 1.7) + .03 * np.sin(ang * 5 + i)
        lim = ss(3.0, 2.4, q[:, 2]) if sp == "h" else ss(-1.6, -.9, q[:, 2]); lim = lim * (1 - thumb_) * (1 - fing); m = ss(w + .045, w - .045, np.abs(v)) * lim
        H = np.maximum(H * (1 - m) + (H + .055) * m, 0) if i else .055 * m; on = m > .5; top[on] = i; u[on] = v[on]; hw[on] = w
    return H, top, u, hw


def wraps():
    def body(P):
        h = hand(P) - .012; s, c, q = shell(P, 6.35, wall=.26, lip=0); return smin(h, s, .35) - .85 * bands(P)[0] + .06

    def tail(P):
        """Ponta da faixa com o fecho, presa por cima da ultima volta."""
        c, q = cuff(P, FLARE); a = np.arctan2(q[:, 1], q[:, 0]) * 2.5; z = q[:, 2] - 1.62 + .10 * a; r = rect(a - .35, z, 1.75, .88, .12); lift = .10 * ss(1.4, 2.1, a) + .02 * np.sin(a * 3)
        return smax(smax(c - .30 - lift, -(c - .10 - lift), .06), r, .07)
    return [("body", body, .12, .36), ("tail", tail, .075, .30)]


PARTS = {"sport": sport, "moto": moto, "wraps": wraps}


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


def moto_surface(c):
    P, Z, n, s, lat = c["P"], c["Z"], c["n"], c["s"], c["lat"]; N = len(P); k = Skin(N); is_ = lambda x: Z == c["names"].index(x)
    cloud = fbm(P, 1.1, 4); fine = noise(P, 34.0); nx = n[:, 0]; qf = c["qf"]; ang = np.arctan2(qf[:, 1], qf[:, 0]); wrist = c["wrist"] = c["W"][:, 1] + .6 * c["W"][:, 2]; low = ss(.44, .46, wrist)
    along = np.where(c["wt"] > .5, c["ts"], s); body = is_("body"); gr, gv = leather(P, 8.0); g2, _ = leather(P, 15.0); crease = np.abs(fbm(P, 1.7, 4, 60) - .5); crease = np.exp(-(crease / .012) ** 2)
    # couro liso de flor inteira: poros, vincos finos e brilho irregular
    k.put(1.0, 1, lum=.90 + .10 * gr + .16 * (cloud - .5) - .06 * crease, rough=.40 + .16 * (1 - gr) + .16 * (cloud - .5), sheen=0, height=.008 * gr + .003 * g2 - .010 * crease)
    if body.any():
        side = np.where(c["comp"] == 5, mix((P[:, 0] - 1.9) * .9, nx + .06, ss(-.9, .0, s)), nx + .06); palm_ = ss(.03, -.03, side) * (1 - low); y, z = P[:, 1], P[:, 2]; hand_ = c["comp"] == 5
        k.put(palm_, 2, lum=.90 + .12 * g2 + .14 * (cloud - .5), rough=.74, height=-.004 * gr)
        # reforco costurado na base da palma e entre o polegar e o indicador
        pr = rect(y + .9 + .25 * (z - 2), z - 2.35, 1.9, 1.25, .6); on = hand_ & (nx < -.3) & (wrist < .44); m = ss(.03, -.03, pr) * on; k.put(m, 3, lum=1.05 + .2 * (g2 - .5), rough=.62, height=.022); seam(k, np.where(on, pr + .16, 9), np.arctan2(z - 2.35, y + .9) * 1.7, sides=(0,), gap=0)
        # perfuracao nas costas dos dedos e no painel da mao
        a, b = np.where(c["comp"] < 5, lat, y) * 4.2, np.where(c["comp"] < 5, along, z) * 4.2; r_ = np.round(b / .866); a2 = a - .5 * (r_ % 2); dot = np.hypot(a2 - np.round(a2), b - r_ * .866)
        onf = (c["comp"] < 5) & (nx > .45); onb = hand_ & (nx > .3) & (z > 1.05) & (z < 3.0) & (np.abs(y) < 1.9 - .25 * (z - 1)); joint = np.ones(N, F); idx = np.minimum(c["comp"], 3); La = np.array([l[0] for l in LEN], F)[idx]; Lb = np.array([l[1] for l in LEN], F)[idx]
        zone = np.where(onf, ss(.30, .42, np.abs(s - La)) * ss(.30, .42, np.abs(s - La - Lb)) * ss(.62, .52, np.abs(lat)), 1.0) * (onf | onb); m = ss(.24, .17, dot) * zone; k.put(m, 3, lum=.30, rough=.9, height=-.030); k.put(ss(.34, .24, dot) * (1 - m) * zone, height=.006)
        if onb.any(): e = np.maximum(np.maximum(1.05 - z, z - 3.0), np.abs(y) - (1.9 - .25 * (z - 1))); seam(k, np.where(hand_ & (nx > .3) & (wrist < .44), e - .12, 9), y + z, sides=(1,))
        tl = np.array([sum(LEN[i]) for i in range(4)] + [5.6, 99, 99], F)[c["comp"]]; sd = np.where(wrist < .44, side * np.where(c["comp"] < 5, .95, 1.4), 9); seam(k, sd, along, thread=False); seam(k, np.where((along < tl - .35) & (np.abs(c["wt"] - .5) > .12), sd, 9), along, depth=0)
        # almofadas rigidas nos dedos
        pad = pads(P, 1.0); m = ss(.42, .52, pad); k.flat(m); k.put(m, 3, lum=1.1, rough=.30 + .10 * fine, height=.035 * ss(.45, .95, pad)); k.put(np.exp(-((pad - .47) / .07) ** 2), height=-.025, ao=.7)
        k.put(1.0, height=wrinkles(c, .045) * (1 - m)); f = folds(c, 1.0); k.put(1.0, height=.040 * f * (1 - m)); k.mul("lum", 1 - .12 * f * (nx > 0)); k.mul("ao", 1 - .35 * np.clip(1 - f, 0, 1) * (f > .02) * (nx > 0)); k.mul("rough", 1 - .12 * np.clip(f, 0, 1))
        # cano acolchoado: gomos, vivo na borda e forro
        zc = qf[:, 2]; cd = cuff(P, FLARE_M)[0]; k.mul("height", 1 - low); k.put(low, 1, lum=.90 + .10 * gr + .14 * (cloud - .5), rough=.44 + .14 * (1 - gr), height=wrinkles(c, .03) + .008 * gr)
        gm = (zc - 3.35) / .78; q_ = np.abs(gm - np.round(gm)); inq = low * ss(3.0, 3.05, zc) * ss(6.42, 6.38, zc); k.put(inq, height=.055 * np.sqrt(np.clip(q_ * 2, 0, 1)), lum=.92 + .10 * gr); seam(k, np.where(inq > .5, (gm - np.round(gm)) * .78, 9), ang * 3.9, sides=(0,), gap=0, depth=.02)
        k.put(low * ss(6.72, 6.76, zc), 2, lum=.95 + .1 * gr, rough=.5); seam(k, np.where(low > .5, zc - 6.66, 9), ang * 4, sides=(-1,)); k.put(low * ((cd < -.2) & (zc > 2)), 3, lum=.8, rough=.95, sheen=.35, height=-.008 * gr); set_in(k, c)
    ar = is_("armor")
    if ar.any():
        y, z = P[:, 1], P[:, 2]; k.flat(1. * ar); weave = np.sign(np.sin((y + z) * 21) * np.sin((y - z) * 21)); k.put(1. * ar, 3, lum=1.0 + .16 * weave, rough=.24 + .06 * weave + .10 * (cloud - .5), sheen=0, height=0, wear=0)
        kn = np.min([rect(la, sx + .22, .50, .50, .20) for la, sx, o in knuckles(P)], 0); k.put(ss(.03, -.03, kn) * ar, 1, lum=1.0, rough=.26, height=.004); k.put(np.exp(-(kn / .04) ** 2) * ar, height=-.03, ao=.6)
        v = slots(P); k.put(ss(.0, -.06, v) * ar, 3, lum=.35, rough=.8); k.put(np.exp(-((v - .06) / .035) ** 2) * ar, 2, lum=1.1, height=.01)
        sc = fbm(P * np.array([1, 7, 1], F), 1.6, 3, 90); k.put(ar * ss(.66, .74, sc) * .5, rough=.55, height=-.004)
    st = is_("strap")
    if st.any(): z = qf[:, 2] - 2.05; a = ang * 2.5; k.flat(1. * st); k.put(1. * st, 2, lum=.92 + .14 * gr, rough=.50 - .1 * gr, height=.008 * gr); seam(k, np.where(st, np.abs(z) - .48, 9), a, sides=(0,), gap=0)
    bk = is_("buckle")
    if bk.any(): br = noise(P * np.array([3, 3, 40], F), 1.0); k.flat(1. * bk); k.put(1. * bk, 4, lum=.92 + .12 * br, rough=.24 + .12 * br, metal=1, sheen=0, wear=0, height=.001 * br)
    convex(k, c, .75, .45); k.v["wear"] = k.v["wear"] * (1 - .9 * bk) * (1 - .55 * ar); return k.v


def wraps_surface(c):
    P, Z, n, s, lat = c["P"], c["Z"], c["n"], c["s"], c["lat"]; N = len(P); k = Skin(N); body = Z == 0; tail = Z == 1
    cloud = fbm(P, 1.2, 4); fine = noise(P, 34.0); nx = n[:, 0]; qf = c["qf"]; ang = np.arctan2(qf[:, 1], qf[:, 0]); c["wrist"] = c["W"][:, 1] + .6 * c["W"][:, 2]; along = np.where(c["wt"] > .5, c["ts"], s)
    # luva fina de malha por baixo, visivel na ponta dos dedos
    u, v = along * 11, lat * 11; knit = ss(.05, .6, np.abs(np.sin(np.pi * u)) * np.abs(np.sin(np.pi * (v + .5 * np.floor(u))))); k.put(1.0, 3, lum=1.25 + .5 * knit, rough=.86, sheen=.45, height=.012 * knit); k.put(1.0, height=folds(c, .03))
    # voltas nos dedos e no polegar: espiral com sobreposicao
    H, top, ub, hw = bands(P); hole = body & (c["comp"] >= 5) & (top < 0); along = np.where(hole, c["ts"], along); fi = (c["comp"] < 5) | hole; pitch = .80; end = np.array([l[0] + l[1] * .80 for l in LEN] + [3.75, 99, 99], F)[c["comp"]]; w = along + .16 * np.sin(np.arctan2(lat, nx) + c["comp"] * 1.3) + .03 * np.sin(lat * 6 + c["comp"]); i_ = np.floor(w / pitch); fr = w / pitch - i_; onf = fi & (w < np.floor(end / pitch) * pitch)
    onb = (top >= 0) & body & ~(fi & (H < .03)); onf = onf & body & ~onb
    across = np.where(onb, ub, (fr - .5) * pitch * 1.25); half = np.where(onb, hw, .5 * pitch * 1.25); bid = np.where(onb, top + 40, i_ + c["comp"] * 11); on = (onb | onf | tail) * 1.0
    sel = np.array([w_[0] == "h" for w_ in WRAP] + [False])[np.where(onb, top, -1)]; run = np.where(onb & sel, np.arctan2(P[:, 1], P[:, 0] - 1.8) * 3.0, ang * 2.9); run = np.where(onf, np.arctan2(lat, nx * .9) * .95, run)
    if tail.any(): zt = qf[:, 2] - 1.62 + .10 * ang * 2.5; across = np.where(tail, zt, across); half = np.where(tail, .88, half); run = np.where(tail, ang * 2.5, run); bid = np.where(tail, 77, bid)
    rnd = _hash(bid); thr = (np.abs(np.sin(across * 46)) * .55 + np.abs(np.sin(run * 30 + rnd * 9)) * .45); slub = noise(np.stack([across * 13, run * .8, rnd * 50], 1).astype(F), 1.0); edge = half - np.abs(across); pull = fbm(np.stack([across * 1.4, run * .5, rnd * 30], 1).astype(F), 1.0, 3)
    k.flat(on); crumple = np.cos(across * 2 * np.pi / .42 + 3 * pull * 2) * ss(.45, .65, pull)
    k.put(on, 1, lum=.82 + .15 * thr + .10 * (rnd - .5) + .08 * (slub - .5) + .16 * (cloud - .5), rough=.88, sheen=.75, metal=0, height=.010 * thr + .012 * (slub - .5) + .020 * crumple + (.035 * (1 - fr) * onf))
    # ourela: borda dobrada com um fio de contraste, sombra da volta de cima
    hem = on * ss(.21, .17, edge) * ss(.03, .06, edge); k.put(hem, 1, lum=1.02 + .14 * thr + .10 * np.cos(run * 34), rough=.8, height=.014); k.put(on * np.exp(-((edge - .24) / .03) ** 2), height=-.014, ao=.85); k.put(on * ss(.035, .0, edge), height=-.03, ao=.6, lum=.72)
    if body.any():
        e2 = np.full(N, 9., F); q = qf                    # sombra que a borda de cada volta faz na que esta embaixo
        for i, (sp, d, o, w_) in enumerate(WRAP):
            d = np.array(d, F); x = P if sp == "h" else q; vv = np.abs(x @ (d / np.linalg.norm(d)) - o) - w_; m = (top < i) & (vv > 0) & (sp == "w" or True); e2 = np.where(m & onb, np.minimum(e2, vv), e2)
        k.mul("ao", 1 - .62 * np.exp(-e2 / .13)); k.mul("ao", 1 - .6 * onf * np.exp(-(1 - fr) * pitch / .09)); zc = qf[:, 2]; cd = cuff(P, FLARE)[0]; k.put(((cd < -.16) & (zc > 2.2) & body) * 1.0, 3, lum=.9, rough=.95, sheen=.3)
        # nos: tecido mais gasto e puido
        kn = np.max([np.exp(-(la / .6) ** 2 - ((s_ + .2) / .7) ** 2) * (o > .4) for la, s_, o in knuckles(P)], 0); k.put(on * ss(.35, .9, kn * (.6 + .8 * slub)) * .45, wear=1.0)
    if tail.any(): a = ang * 2.5; r = rect(a - .35, across, 1.75, .88, .12); seam(k, np.where(tail, r + .22, 9), a + across, sides=(0,), gap=0); hk = ss(.03, -.03, rect(a + .55, across, .55, .50, .10)) * tail; k.put(hk, 3, lum=1.1 + .5 * (np.sin(a * 60) * np.sin(across * 60) > .2), rough=.8, sheen=.1, height=.02)
    convex(k, c, .55, .5); return k.v


def _hash(i): return ((np.sin(np.asarray(i, np.float64) * 127.1 + 3.7) * 43758.5453) % 1).astype(F)


SURFACE = {"sport": sport_surface, "moto": moto_surface, "wraps": wraps_surface}
