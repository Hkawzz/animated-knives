# Funcoes comuns das texturas novas: PNG compacto, ruido 3D e mascaras.
import os, struct, zlib
import numpy as np

F = np.float32
DRAFT = bool(os.environ.get("RASCUNHO"))              # 1 = metade do tamanho e compressao rapida, so para ver


def png(path, a, level=9):
    """PNG com o filtro de cada linha escolhido pelo menor residuo. a em 0..1 (H, W, 3 ou 4)."""
    a = np.clip(np.nan_to_num(a) * 255 + .5, 0, 255).astype(np.uint8); return png8(path, a, 1 if DRAFT else level)


def png8(path, a, level=9):
    h, w, c = a.shape; x = a.reshape(h, -1).astype(np.int16); up = np.zeros_like(x); up[1:] = x[:-1]; lf = np.zeros_like(x); lf[:, c:] = x[:, :-c]; ul = np.zeros_like(x); ul[1:, c:] = x[:-1, :-c]
    p = lf + up - ul; pa, pb, pc = np.abs(p - lf), np.abs(p - up), np.abs(p - ul); pae = np.where((pa <= pb) & (pa <= pc), lf, np.where(pb <= pc, up, ul)); best = None
    cand = [x, x - lf, x - up, x - ((lf + up) >> 1), x - pae]; cand = [(q & 255).astype(np.uint8) for q in cand]
    cost = np.stack([np.minimum(q, 256 - q.astype(np.int16)).sum(1) for q in cand], 1); k = np.argmin(cost, 1)
    for ks in [k] + ([] if level < 5 else [np.full(h, i) for i in (4,)]):
        raw = np.concatenate([ks[:, None].astype(np.uint8), np.choose(ks[:, None], cand)], 1).tobytes()
        for st in (zlib.Z_DEFAULT_STRATEGY,):
            z = zlib.compressobj(level, zlib.DEFLATED, 15, 9, st); d = z.compress(raw) + z.flush()
            if best is None or len(d) < len(best): best = d
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d)); os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {3: 2, 4: 6}[c], 0, 0, 0)) + ch(b"IDAT", best) + ch(b"IEND", b"")); return len(best)


def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return a + (b - a) * t


_perm = np.random.RandomState(7).randint(0, 1 << 30, 4096).astype(np.int64); _val = np.random.RandomState(11).rand(4096).astype(F)
def _i(x, y, z): return (_perm[(_perm[(_perm[x & 4095] + y) & 4095] + z) & 4095]) & 4095


def noise(p, s=1.0, off=0.0):
    q = p * np.asarray(s, F) + F(off); i = np.floor(q).astype(np.int64); f = (q - i).astype(F); f = f * f * (3 - 2 * f); x, y, z = i.T; r = 0
    for c in range(8):
        a, b, d = c & 1, c >> 1 & 1, c >> 2; r = r + (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if d else 1 - f[:, 2]) * _val[_i(x + a, y + b, z + d)]
    return r.astype(F)


def fbm(p, s, oct=4, off=0.0):
    a, r, t = .5, 0, 0
    for k in range(oct): r = r + a * noise(p, np.asarray(s, F) * 2 ** k, off + 17.3 * k); t += a; a *= .5
    return (r / t).astype(F)


def cells(p, s, off=0.0):
    """Celulas de Voronoi: (distancia a borda 0..1, valor aleatorio da celula)."""
    q = (p * F(s) + F(off)).astype(F); i = np.floor(q).astype(np.int64); d1 = np.full(len(p), 9., F); d2 = d1.copy(); v = np.zeros(len(p), F)
    for c in range(27):
        o = np.array([c % 3 - 1, c // 3 % 3 - 1, c // 9 - 1]); j = i + o; h = _i(*j.T); g = j + np.stack([_val[h], _val[(h * 7 + 13) & 4095], _val[(h * 13 + 101) & 4095]], 1); d = np.linalg.norm(q - g, axis=1)
        m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); v = np.where(m, _val[(h * 31 + 7) & 4095], v); d1 = np.where(m, d, d1)
    return np.clip(d2 - d1, 0, 1), v


def relief(H, P, used, clip=1.2):
    """Mapa de normais a partir da altura (cm), usando o vizinho valido de cada lado: sem linha nas bordas das ilhas."""
    nm = np.zeros((*H.shape, 3), F); nm[..., 2] = 1; d = np.linalg.norm(np.roll(P, -1, 1) - P, axis=-1); med = np.median(d[used & (d > 0)])
    for ax, k in ((1, 0), (0, 1)):
        g = np.zeros_like(H); c = np.zeros_like(H)
        for s in (-1, 1):
            dp = np.linalg.norm(np.roll(P, s, ax) - P, axis=-1); ok = used & np.roll(used, s, ax) & (dp > med * .2) & (dp < med * 3); dh = (np.roll(H, s, ax) - H) * -s; g[ok] += (dh / np.maximum(dp, 1e-6))[ok]; c += ok
        nm[..., k] = np.clip(-g / np.maximum(c, 1), -clip, clip)
    return nm / np.linalg.norm(nm, axis=-1, keepdims=True)
