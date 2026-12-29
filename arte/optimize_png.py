# Compacta os PNGs das cinco skins originais, da Eclipse e os relevos, sem diferenca visivel (cor: no maximo 2 niveis de 255).
# Uso: python optimize_png.py [faca...]
import os, sys, glob, struct, zlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from artlib import png8
from rig import ASSETS


def read_up(p):
    """Le PNG gravado so com o filtro Up (o que build_textures.py usava). None se for outro."""
    b = open(p, "rb").read(); i = 8; d = b""
    while i < len(b):
        n, = struct.unpack(">I", b[i:i+4]); t = b[i+4:i+8]
        if t == b"IHDR": w, h, _, ct = struct.unpack(">IIBB", b[i+8:i+18])
        if t == b"IDAT": d += b[i+8:i+8+n]
        i += 12 + n
    c = {2: 3, 6: 4}[ct]; r = np.frombuffer(zlib.decompress(d), np.uint8).reshape(h, 1 + w * c); return np.cumsum(r[:, 1:], 0, np.uint32).astype(np.uint8).reshape(h, w, c) if (r[:, 0] == 2).all() else None


def job(p):
    a = read_up(p); s0 = os.path.getsize(p)
    if a is None: return p, s0, s0
    n = os.path.basename(p); a = a.copy()
    if n == "material.png" and "eclipse" not in p: a[..., 0] = 255          # sombra igual em todas: vem do detail.png
    st = np.array({"color.png": (5, 5, 5, 5), "material.png": (1, 8, 16, 16)}.get(n, (1, 1, 1, 1))[:a.shape[2]]); q = np.clip(np.round(a / st) * st, 0, 255).astype(np.uint8); assert (np.abs(q.astype(int) - a) <= st // 2 + 0).all()
    return p, s0, png8(p, q)


if __name__ == "__main__":
    f = [p for k in (sys.argv[1:] or ["butterfly", "bayonet", "karambit", "eclipse"]) for p in glob.glob(os.path.join(ASSETS, "knives", k, "**", "*.png"), recursive=True) if not p.endswith("detail.png")]
    with ProcessPoolExecutor(6) as P: r = list(P.map(job, f))
    print("PNG %d arquivos: %.1f -> %.1f MB" % (len(r), sum(x[1] for x in r) / 1e6, sum(x[2] for x in r) / 1e6))
