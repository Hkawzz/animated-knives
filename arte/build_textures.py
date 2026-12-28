# Gera as texturas 2048x2048 das skins e o mapa de ambiente. Arte procedural original.
# Uso: blender -b -P build_textures.py -- <env | butterfly | bayonet | karambit | eclipse> [skin...]
import sys, os, zlib, struct, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "mod", "src", "main", "resources", "assets", "butterflyknife"))
CACHE = os.path.join(HERE, "cache")


def png(path, a):
    a = np.clip(a * 255 + .5, 0, 255).astype(np.uint8); h, w, c = a.shape
    f = a.copy(); f[1:] -= a[:-1]                       # filtro "Up"
    raw = np.concatenate([np.full((h, 1), 2, np.uint8), f.reshape(h, -1)], 1).tobytes()
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {3: 2, 4: 6}[c], 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw, 7)) + ch(b"IEND", b""))


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def mix(a, b, t): return a + (b - a) * t


# ---------------------------------------------------------------- ruido 3D
_perm = np.random.RandomState(7).randint(0, 1 << 30, 4096).astype(np.int64)
_val = np.random.RandomState(11).rand(4096).astype(np.float32)


def _h(x, y, z): return _val[(_perm[(_perm[(_perm[x & 4095] + y) & 4095] + z) & 4095]) & 4095]


def noise(p, s=1.0, off=0.0):
    q = p * np.asarray(s, np.float32) + off; i = np.floor(q).astype(np.int64); f = (q - i).astype(np.float32); f = f * f * (3 - 2 * f)
    x, y, z = i[:, 0], i[:, 1], i[:, 2]; r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                r = r + w * _h(x + dx, y + dy, z + dz)
    return r


def fbm(p, s, oct=4, off=0.0):
    a, r, t = .5, 0, 0
    for k in range(oct):
        r = r + a * noise(p, np.asarray(s, np.float32) * 2 ** k, off + 17.3 * k); t += a; a *= .5
    return r / t


def grad(t, stops):
    """Gradiente de cores (sRGB) com posicoes."""
    xs = [s[0] for s in stops]; c = np.array([s[1] for s in stops], np.float32)
    return np.stack([np.interp(t, xs, c[:, k]) for k in range(3)], -1).astype(np.float32)


# ---------------------------------------------------------------- skins
def build(kid, only):
    m = np.load(os.path.join(CACHE, kid + "_maps.npz")); b = np.load(os.path.join(CACHE, kid + "_bake.npz"))
    Z = m["Z"]; used = Z != 255; names = list(m["zones"])
    P = m["P"][used]; N = m["N"][used]; Zu = Z[used]
    part = np.array(m["parts"])[m["part"][used]]
    ao = np.clip(b["ao"][used], 0, 1); convex = np.clip((1 - b["edge"][used]) * 5, 0, 1) * smooth(.55, .95, ao)
    is_ = lambda *k: np.isin(Zu, [names.index(x) for x in k if x in names])
    blade = is_("blade_spine", "blade_flat", "blade_fuller", "blade_grind", "blade_edge", "tang")
    grind, edge, fuller, spine = is_("blade_grind"), is_("blade_edge"), is_("blade_fuller"), is_("blade_spine", "tang")
    handle, inner, pin, recess = is_("handle", "guard", "latch"), is_("spacer"), is_("pin"), is_("recess")
    grip, panel = is_("grip"), is_("grip_panel")
    n = len(P); x, y, z = P[:, 0], P[:, 1], P[:, 2]
    aniso = np.where(blade[:, None], np.array([2.2, 70, 2.2], np.float32), np.array([60, 1.6, 60], np.float32))
    brush = noise(P * aniso, 1.0) * .6 + noise(P * aniso * 2.3, 1.0, 9) * .4          # escovado fino
    micro = noise(P, 55.0, 3)
    cloud = fbm(P, .9, 4); wearn = fbm(P, 2.6, 4, 40)
    scr = np.zeros(n, np.float32)                       # riscos longos e esparsos
    rs = np.random.RandomState(5)
    for k in range(26):
        a = rs.uniform(-.5, .5); c0 = rs.uniform(y.min(), y.max()); d = np.abs((y - c0) * np.cos(a) - x * np.sin(a) * 3)
        scr = np.maximum(scr, (1 - smooth(.004, .014, d)) * (noise(P, .8, k * 3.1) > .62) * rs.uniform(.3, .9))
    grime = 1 - smooth(.25, .8, ao)

    def emit(skin, col, rough, metal, height=None):
        A = np.zeros((*Z.shape, 3), np.float32); M = np.zeros_like(A)
        col = col * (1 - .35 * grime)[:, None]
        A[:] = np.median(col, 0); M[:] = (1, .5, 1)
        A[used] = np.clip(col, 0, 1)
        M[used] = np.stack([mix(ao, 1, .08), np.clip(rough, .04, 1), np.clip(metal, 0, 1)], -1)
        d = os.path.join(ASSETS, "knives", kid, "skins", skin)
        png(os.path.join(d, "color.png"), A); png(os.path.join(d, "material.png"), np.round(M * 127) / 127)

    gray = lambda v: np.repeat(np.asarray(v, np.float32)[:, None], 3, 1)
    rgb = lambda *c: np.array(c, np.float32)[None, :]
    one = np.ones(n, np.float32)

    # comum: aco de base e pinos
    steel = gray(.70 + .05 * (brush - .5) + .05 * (cloud - .5)) * rgb(.985, 1.0, 1.02)
    steel = np.where(grind[:, None], steel * 1.10, steel); steel = np.where(edge[:, None], gray(.90 * one), steel)
    steel = np.where(fuller[:, None], steel * .86, steel)
    srough = .30 + .16 * (brush - .5) + .10 * (cloud - .5); srough = np.where(grind, srough - .10, srough); srough = np.where(edge, .13, srough)
    srough = np.where(fuller, srough + .10, srough) + scr * .15
    pinc = gray(.60 + .04 * (micro - .5)); pinr = .26 + .1 * (micro - .5)
    pinc = np.where(recess[:, None], gray(.10 * one), pinc); pinr = np.where(recess, .75, pinr); hard = pin | recess
    poly = lambda c: (rgb(*c) * (1 + .22 * (micro - .5) + .25 * (cloud - .5))[:, None] + .035 * convex[:, None])

    def fin(skin, c, r, me):
        c = np.where(hard[:, None], pinc, c); r = np.where(hard, pinr, r); me = np.where(hard, np.where(recess, .3, 1), me)
        emit(skin, c, r, me)

    want = lambda s: (not only or s in only) and kid != "eclipse"
    if kid == "eclipse":                               # skin unica: azul-noite, prata e linhas violeta -> ciano
        silver, energy = is_("silver"), is_("energy")
        path = np.load(os.path.join(CACHE, "eclipse_path.npy")); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; L /= L[-1]
        dist = np.full(n, 9., np.float32); u = np.zeros(n, np.float32); xy = P[:, :2].astype(np.float32)
        for q, l in zip(path, L):                       # ponto mais proximo do caminho
            d = np.hypot(xy[:, 0] - q[0], xy[:, 1] - q[1]); k = d < dist; dist[k] = d[k]; u[k] = l
        forge = fbm(P * np.array([1, .8, 1], np.float32), 1.5, 5, 12); vein = np.exp(-((fbm(P, 1.1, 4, 70) - .5) / .012) ** 2)
        night = rgb(.066, .088, .190) * (1 + .55 * (forge - .5) + .08 * (brush - .5))[:, None] + vein[:, None] * rgb(.05, .06, .12)
        w = np.clip(convex * (.45 + wearn), 0, 1); c = mix(night, rgb(.66, .70, .80), (w * .8)[:, None]); r = mix(.30 + .16 * (forge - .5) + .06 * (brush - .5), .20, w); me = one.copy()
        gc = mix(rgb(.105, .130, .245), rgb(.31, .35, .49), smooth(.0, 1, (brush * .35 + forge * .65))[:, None]); c = np.where(grind[:, None], gc, c); r = np.where(grind, .20 + .08 * (brush - .5), r)
        sl = rgb(.86, .88, .93) * (1 + .06 * (brush - .5) + .05 * (cloud - .5))[:, None]; sv = silver | edge | (spine & (part == "blade") & (y > 8.4)); c = np.where(sv[:, None], sl, c); r = np.where(sv, .17 + .06 * (micro - .5), r)
        c = np.where(fuller[:, None], rgb(.035, .042, .095), c); r = np.where(fuller, .42, r)
        c = np.where(grip[:, None], rgb(.030, .034, .060) * (1 + .2 * (micro - .5))[:, None], c); r = np.where(grip, .62, r); me = np.where(grip, 0, me)
        hue = grad(u, [(0, (.52, .20, 1.0)), (.45, (.42, .38, 1.0)), (1, (.16, .86, 1.0))])
        c = np.where(energy[:, None], hue * .62, c); r = np.where(energy, .30, r); me = np.where(energy, 0, me)
        emit("eclipse", c, r, me)
        G = np.zeros((*Z.shape, 3), np.float32); G[..., 1] = .5          # R = linha, G = posicao no caminho, B = luz que cai no metal em volta
        G[used] = np.stack([energy * (.80 + .20 * noise(P, 6.0, 21)), u, np.exp(-(dist / .42) ** 1.3) * mix(.25, 1, ao) * ~energy], -1)
        G = G.reshape(SIZE2 := G.shape[0] // 2, 2, SIZE2, 2, 3).mean((1, 3)); png(os.path.join(ASSETS, "knives", kid, "skins", "eclipse", "glow.png"), G)
    if want("steel"):
        c, r, me = steel.copy(), srough.copy(), one.copy()
        dark = handle | inner
        hc = gray(.60 + .05 * (brush - .5) + .04 * (cloud - .5)) * rgb(.96, .99, 1.05)
        w = np.clip(convex * (0.5 + wearn), 0, 1)
        hc = mix(hc, gray(.74 * one), w[:, None]); hr = mix(.33 + .12 * (brush - .5), .22, w)
        c = np.where(dark[:, None], hc, c); r = np.where(dark, hr, r); c = np.where(inner[:, None], hc * .6, c)
        g = grip | panel; c = np.where(g[:, None], poly((.20, .215, .17)), c); r = np.where(g, .62 + .12 * (micro - .5), r); me = np.where(g, 0, me)
        fin("steel", c, r, me)
    if want("fade"):
        lo, hi = (-12.6, 11.4) if kid == "butterfly" else (-1.4, 16.4)
        col_t = lambda t: grad(t, [(0, (.98, .74, .22)), (.22, (.99, .47, .25)), (.45, (.90, .20, .50)), (.68, (.48, .20, .80)), (.86, (.16, .38, .92)), (1, (.12, .72, .86))])
        warp = .55 * (cloud - .5) * 2
        if kid == "butterfly":
            t = np.where(blade, (y + 1 + x * 1.1 + warp) / 12.5, (y + 12.8 + x * .8 + warp) / 13.4)
            t = np.where(blade, 1 - np.clip(t, 0, 1), np.clip(t, 0, 1) * .62 + .04)
            t = np.where(blade, .02 + .96 * (1 - t), t)
        else:
            t = np.where(blade, (y + x * 1.3 + warp) / 16.6, .10 + (x + 3) / 14)
        if kid == "karambit": t = np.where(blade, .16 + .84 * (y - 7.4 + x * .85 + warp) / 10.2, .02 + (y + 2.2 + warp) / 22)
        c = col_t(np.clip(t, 0, 1)); c = c * (1 + .09 * (brush - .5) + .06 * (micro - .5))[:, None]
        r = .20 + .12 * (brush - .5) + .08 * (cloud - .5); r = np.where(grind, r - .05, r)
        w = np.clip(np.maximum(edge * 1.0, convex * smooth(.45, .75, wearn)), 0, 1)
        c = mix(c, gray(.88 * one), w[:, None]); me = one.copy()
        c = np.where(inner[:, None], rgb(.16, .15, .19) * (1 + .2 * (micro - .5))[:, None], c); r = np.where(inner, .4, r)
        g = grip | panel; c = np.where(g[:, None], poly((.085, .080, .105)), c); r = np.where(g, .55 + .12 * (micro - .5), r); me = np.where(g, 0, me)
        fin("fade", c, r + scr * .1, me)
    if want("damascus"):
        q = P * np.array([1.0, .62, 1.0], np.float32)
        w1 = np.stack([fbm(q, .55, 4, 3), fbm(q, .55, 4, 31), fbm(q, .55, 3, 77)], -1) - .5
        q2 = q + 2.6 * w1; f = q2[:, 0] * 1.0 + q2[:, 2] * 2.0 + 1.6 * (fbm(q2, .8, 3, 5) - .5) * 2 + .25 * y * .2
        v = np.sin(f * 15.0) * .5 + .5 ; v2 = np.sin(f * 37.0 + 5 * cloud) * .5 + .5
        band = smooth(.12, .88, v * .66 + v2 * .34) * (.72 + .28 * cloud)
        dk = rgb(.30, .31, .335) * (1 + .5 * (micro - .5))[:, None]; lt = rgb(.74, .745, .75) * (1 + .06 * (brush - .5))[:, None]
        c = mix(dk, lt, band[:, None]); r = mix(.52 * one, .20 + .1 * (brush - .5), band)
        c = np.where(edge[:, None], gray(.88 * one), c); r = np.where(edge, .13, r); me = one.copy()
        if kid == "butterfly":
            h2 = handle; bz = rgb(.62, .42, .20) * (1 + .14 * (cloud - .5) + .10 * (brush - .5))[:, None]
            bz = mix(bz, rgb(.86, .66, .38), np.clip(convex * (.4 + wearn), 0, 1)[:, None])
            isl = part == "latch"; hc = np.where(isl[:, None], bz, mix(c, bz, .0))
            c = np.where((inner | isl)[:, None], bz * np.where(inner, .75, 1)[:, None], np.where(h2[:, None], hc * .92, c)); r = np.where(inner | isl, .30, r)
        else:
            bz = rgb(.60, .41, .20) * (1 + .16 * (cloud - .5) + .10 * (brush - .5))[:, None]
            bz = mix(bz, rgb(.86, .66, .38), np.clip(convex * (.4 + wearn), 0, 1)[:, None])
            c = np.where(handle[:, None], bz, c); r = np.where(handle, .28 + .1 * (cloud - .5), r)
            g = grip | panel                        # madeira escura
            ringn = np.sin((x * 2.2 + 3.0 * fbm(P * np.array([1, .12, 1], np.float32), 1.0, 4, 9)) * 9) * .5 + .5
            wd = mix(rgb(.17, .085, .045), rgb(.36, .19, .095), (ringn * .7 + .3 * noise(P * np.array([30, 1.2, 30], np.float32)))[:, None])
            c = np.where(g[:, None], wd, c); r = np.where(g, .42 + .15 * (1 - ringn), r); me = np.where(g, 0, me)
        fin("damascus", c, r, me)
    if want("matte_black"):
        base = gray(.075 + .020 * (micro - .5) + .018 * (cloud - .5)) * rgb(.97, 1.0, 1.05)
        w = np.clip(convex * smooth(.38, .62, wearn) * 1.2 + edge * 1.0 + scr * .25 * blade, 0, 1)
        c = mix(base, gray(.62 + .06 * (brush - .5)), w[:, None]); r = mix(.60 + .10 * (micro - .5), .26, w); me = mix(.35, 1, w)
        g = grip | panel; c = np.where(g[:, None], poly((.055, .057, .062)), c); r = np.where(g, .74, r); me = np.where(g, 0, me)
        c2 = pinc.copy(); c = np.where(inner[:, None], base * .8, c)
        pc = np.where(recess[:, None], pinc, gray(.20 + .05 * micro)); c = np.where(hard[:, None], pc, c); r = np.where(hard, .38, r); me = np.where(hard, np.where(recess, .3, 1), me)
        emit("matte_black", c, r, me)
    if want("red_metallic"):
        flake = noise(P, 42.0, 60) ** 6
        red = rgb(.80, .035, .055) * (1 + .20 * (cloud - .5) + .10 * (brush - .5))[:, None] + flake[:, None] * rgb(.20, .05, .05)
        c = red.copy(); r = .19 + .10 * (cloud - .5) + .08 * (micro - .5); me = one.copy()
        c = np.where(fuller[:, None], red * .55, c)
        blk = rgb(.115, .115, .13) * (1 + .12 * (brush - .5))[:, None]
        w = np.clip(edge * 1.0 + convex * smooth(.5, .8, wearn) * .8, 0, 1);
        c = mix(c, gray(.86 * one), w[:, None])
        if kid == "butterfly":
            hs = handle & (np.abs(N[:, 2]) < .8); c = np.where(hs[:, None], blk, c); r = np.where(hs, .30, r)   # chanfros grafite
        else:
            c = np.where(handle[:, None], blk + convex[:, None] * .25, c); r = np.where(handle, .30, r)
            c = np.where(panel[:, None], red * .9, c)
            c = np.where(grip[:, None], poly((.075, .075, .085)), c); r = np.where(grip, .58, r); me = np.where(grip, 0, me)
        c = np.where(inner[:, None], blk, c); r = np.where(inner, .4, r)
        fin("red_metallic", c, r, me)

    if not only or "relevo" in only:                    # relevo fino (tangente), comum a todas as skins
        H = np.zeros(Z.shape, np.float32)
        hgt = .00022 * brush * np.where(grind, .6, 1) * ~hard + np.where(grip, .0035 * (fbm(P, 11.0, 2, 4)), 0) - .0010 * scr
        H[used] = hgt; Pm = m["P"]; nm = np.zeros((*Z.shape, 3), np.float32); nm[..., 2] = 1
        for ax, k in ((1, 0), (0, 1)):
            dp = np.linalg.norm(np.roll(Pm, -1, ax) - np.roll(Pm, 1, ax), axis=-1); dh = np.roll(H, -1, ax) - np.roll(H, 1, ax)
            med = np.median(dp[used]); ok = used & np.roll(used, 1, ax) & np.roll(used, -1, ax) & (dp > med * .3) & (dp < med * 2.5)
            nm[..., k][ok] = np.clip(-dh[ok] / dp[ok], -.5, .5)
        nm /= np.linalg.norm(nm, axis=-1, keepdims=True)
        png(os.path.join(ASSETS, "knives", kid, "normal.png"), nm * .5 + .5)
    print("SKINS", kid, only or "todas")


# ---------------------------------------------------------------- ambiente
def env():
    W, H = 256, 128
    def dirs(w, h):
        u = (np.arange(w) + .5) / w * 2 * np.pi; v = (np.arange(h) + .5) / h * np.pi; u, v = np.meshgrid(u, v)
        return np.stack([np.sin(v) * np.sin(u), np.cos(v), np.sin(v) * np.cos(u)], -1), np.sin(v)
    d, sw = dirs(W, H); y = d[..., 1]; az = np.arctan2(d[..., 0], d[..., 2])
    sky = grad(np.clip(y, 0, 1).ravel(), [(0, (1.00, 1.03, 1.06)), (.10, (.80, .92, 1.08)), (.4, (.42, .60, .92)), (1, (.24, .40, .74))]).reshape(H, W, 3)
    gnd = grad(np.clip(-y, 0, 1).ravel(), [(0, (.40, .40, .36)), (.15, (.20, .20, .17)), (1, (.11, .10, .085))]).reshape(H, W, 3)
    e = np.where(y[..., None] > 0, sky, gnd)
    q = d.reshape(-1, 3); cl = smooth(.50, .72, fbm(q * np.array([1, 2.6, 1]), 2.2, 5, 8)).reshape(H, W) * smooth(.02, .2, y)
    e = mix(e, np.array([1.25, 1.24, 1.22]), (cl * .75)[..., None])
    hills = .05 + .10 * noise(np.stack([np.sin(az).ravel() * 2, np.cos(az).ravel() * 2, 0 * az.ravel()], -1).astype(np.float32), 1.6).reshape(H, W)
    e = np.where(((y > 0) & (y < hills))[..., None], np.array([.13, .17, .11]), e)
    s = np.array([.45, .62, .64]); s /= np.linalg.norm(s); c = d @ s
    e = e + (np.exp((c - 1) * 900) * 40 + np.exp((c - 1) * 28) * 1.3)[..., None] * np.array([1, .93, .80])
    for (a, el, wa, we, I) in ((-2.2, .55, .30, .38, 3.2), (2.6, .35, .16, .5, 2.4), (-.7, .9, .55, .12, 2.2)):   # rebatedores de estudio
        da = np.abs((az - a + np.pi) % (2 * np.pi) - np.pi); k = (1 - smooth(wa * .8, wa, da)) * (1 - smooth(we * .8, we, np.abs(np.arcsin(np.clip(y, -1, 1)) - el)))
        e = e + (k * I)[..., None]
    flat = e.reshape(-1, 3); fd = d.reshape(-1, 3).astype(np.float32); wgt = sw.ravel().astype(np.float32)
    strips = [np.clip(e, 0, 12)]
    w2, h2 = 64, 32; od, _ = dirs(w2, h2); od = od.reshape(-1, 3).astype(np.float32)
    for r in (.2, .4, .6, .8, None):
        c = np.clip(od @ fd.T, 0, 1)
        k = c if r is None else (lambda a2: 1 / ((c * c) * (a2 - 1) + 1) ** 2 * c)((r * r) ** 2 * 1.0 + 1e-6 if r > .3 else .0045)
        k = k * wgt; o = (k @ flat) / k.sum(1, keepdims=True); o = o.reshape(h2, w2, 3)
        yy = np.clip((np.arange(H) + .5) / H * h2 - .5, 0, h2 - 1); xx = ((np.arange(W) + .5) / W * w2 - .5) % w2
        y0 = np.floor(yy).astype(int); x0 = np.floor(xx).astype(int); fy = (yy - y0)[:, None, None]; fx = (xx - x0)[None, :, None]; y1 = np.minimum(y0 + 1, h2 - 1); x1 = (x0 + 1) % w2
        strips.append((o[y0][:, x0] * (1 - fx) + o[y0][:, x1] * fx) * (1 - fy) + (o[y1][:, x0] * (1 - fx) + o[y1][:, x1] * fx) * fy)
    a = np.concatenate(strips, 0)
    png(os.path.join(ASSETS, "env.png"), np.clip(a / 8, 0, 1) ** (1 / 2.4))
    print("ENV ok", a.max(), [float(s.mean()) for s in strips])


args = sys.argv[sys.argv.index("--") + 1:]
if args[0] == "env": env()
else: build(args[0], args[1:])
