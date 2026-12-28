# Gera o effects.json da Eclipse e os sons dela (sintese propria, sem amostras).
# Uso: blender -b -P build_effects.py
import json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.normpath(os.path.join(HERE, "..", "mod", "src", "main", "resources", "assets", "butterflyknife"))
P = np.load(os.path.join(HERE, "cache", "eclipse_path.npy")); P = P[np.linspace(0, len(P) - 1, 26).astype(int)]
fx = {
    "glow": {"from": [.52, .18, 1.0], "to": [.12, .85, 1.0], "period": 3.6, "pulse": .30, "aura": .085, "auraSize": 1.05},
    "path": [[round(float(x), 2), round(float(y), 2)] for x, y in P],
    "center": [-1.4, 7.4, 0],
    "trail": {"from": [-2.6, 9.6, 0], "to": [4.75, 16.84, 0], "seconds": .11, "strength": .62},
    "particles": {"count": 30, "near": 3.0, "far": 7.0, "height": 6.5, "size": .24, "speed": 1.5},
    "halo": {"radius": 5.5, "behind": 4.0},
    "sounds": {"draw": {"name": "eclipse.draw"}, "inspect": {"name": "eclipse.inspect"}},
    "base": {"glow": [[0, .62]], "sweep": [[0, -.3]], "power": [[0, 0]], "trail": [[0, 0]], "particles": [[0, 0]], "halo": [[0, 0]]},
    "clips": {
        "draw": {"glow": [[0, .75], [.95, .62]], "sweep": [[0, -.25], [.12, -.25, "inout"], [.74, 1.2], [.95, 1.2]], "power": [[0, 1], [.74, 1], [.95, 0]]},
        "attack1": {"glow": [[0, .8], [.12, 1.1], [.46, .62]], "trail": [[0, 0], [.03, .3], [.07, 1], [.19, .9], [.27, 0], [.46, 0]]},
        "attack2": {"glow": [[0, .8], [.12, 1.1], [.48, .62]], "trail": [[0, 0], [.03, .3], [.07, 1], [.19, .9], [.27, 0], [.48, 0]]},
        "inspect": {"glow": [[0, .62], [.9, .85], [2.9, 1.0], [3.5, 1.25], [4.3, 1.75], [4.8, 1.5], [5.3, 1.05], [6.1, .8], [6.6, .62]],
                    "particles": [[0, 0], [.5, .10], [1.2, .32], [2.9, .40], [3.6, .75], [4.2, 1.0], [4.8, .85], [5.4, .35], [6.0, 0], [6.6, 0]],
                    "halo": [[0, 0], [3.62, 0], [4.12, .92], [4.40, 1.0], [4.70, .80], [5.25, 0], [6.6, 0]]}}}
s = json.dumps({k: v for k, v in fx.items() if k != "clips"}, ensure_ascii=False)[1:-1]
body = "{\n" + ",\n".join("  %s: %s" % (json.dumps(k), json.dumps(v)) for k, v in fx.items() if k != "clips") + ',\n  "clips": {\n' + ",\n".join(
    "    %s: {\n%s}" % (json.dumps(c), ",\n".join("      %s: %s" % (json.dumps(k), json.dumps(v)) for k, v in d.items())) for c, d in fx["clips"].items()) + "\n  }\n}\n"
json.loads(body); open(os.path.join(A, "knives", "eclipse", "effects.json"), "w", encoding="utf-8").write(body)

SR = 44100; rs = np.random.RandomState(4)


def env(t, *k): return np.interp(t, [a for a, _ in k], [b for _, b in k])
def tone(t, f, ph=0): return np.sin(2 * np.pi * np.cumsum(np.broadcast_to(f, t.shape)) / SR + ph)


def air(t, lo, hi):
    """Ruido filtrado em faixa que se move (sopro)."""
    x = rs.randn(len(t)); y = np.zeros(len(t)); a = b = 0.
    lo, hi = 1 - np.exp(-2 * np.pi * np.broadcast_to(lo, t.shape) / SR), 1 - np.exp(-2 * np.pi * np.broadcast_to(hi, t.shape) / SR)
    for i in range(len(t)): a += hi[i] * (x[i] - a); b += lo[i] * (a - b); y[i] = a - b
    return y / (np.abs(y).max() + 1e-9)


def room(x, wet=.25):
    out = x.copy()
    for d, g in ((.031, .5), (.047, .42), (.071, .34), (.113, .25), (.167, .16)):
        k = int(d * SR); y = np.zeros_like(x); y[k:] = x[:-k]; out += wet * g * y
    return out


def bell(t, t0, f, dec, a):
    u = np.maximum(t - t0, 0); on = t >= t0
    return a * on * (1 - np.exp(-u * 900)) * sum(g * np.sin(2 * np.pi * f * r * u) * np.exp(-u * dec * k) for r, g, k in ((1, 1, 1), (2.01, .45, 1.6), (2.98, .22, 2.4), (4.24, .10, 3.5)))


def write(name, x, peak):
    x = room(x); n = int(.03 * SR); x[-n:] *= np.linspace(1, 0, n); x = np.tanh(x / np.abs(x).max() * 1.1); x *= peak / np.abs(x).max()
    import aud
    d = os.path.join(A, "sounds", "eclipse"); os.makedirs(d, exist_ok=True); p = os.path.join(d, name + ".ogg")
    aud.Sound.buffer(x.astype(np.float32).reshape(-1, 1).copy(order="C"), SR).write(p, aud.RATE_44100, aud.CHANNELS_MONO, aud.FORMAT_S16, aud.CONTAINER_OGG, aud.CODEC_VORBIS, 112000, 1024)
    print("SOM", name, "%.2fs" % (len(x) / SR), os.path.getsize(p), "bytes")


t = np.arange(int(1.15 * SR)) / SR                      # sacar: sopro que sobe do anel a ponta e um brilho no fim
write("draw", .55 * air(t, 300 + 900 * t, 900 + 3600 * t) * env(t, (0, 0), (.12, .5), (.45, 1), (.72, .15), (1.1, 0))
      + .30 * tone(t, 180 + 420 * np.clip(t / .7, 0, 1) ** 2) * env(t, (0, 0), (.15, .4), (.6, .9), (.8, 0)) + bell(t, .68, 1174.7, 6, .55) + bell(t, .71, 1760, 8, .25), .55)
t = np.arange(int(6.5 * SR)) / SR                       # inspecao: acorde grave que cresce ate o eclipse (4,3 s)
swell = env(t, (0, 0), (.4, .25), (3, .45), (4.25, 1), (5, .55), (6.4, 0)); x = 0
for f, g in ((110, .5), (164.81, .38), (220.6, .26), (329.0, .16), (440.8, .10)): x = x + g * tone(t, f * (1 + .0016 * np.sin(2 * np.pi * (.21 + f / 2000) * t)), f) * (1 + .25 * np.sin(2 * np.pi * (.33 + f / 900) * t))
x = x * swell + .10 * air(t, 700, 2600) * env(t, (0, 0), (.3, .5), (.95, .1), (3.2, .15), (3.7, .8), (4.3, .3), (5.2, .5), (6, 0))
for t0, f, a in ((1.02, 880, .10), (2.25, 987.8, .10), (3.62, 1318.5, .13), (4.22, 1760, .20), (4.27, 2637, .08), (5.95, 1174.7, .14)): x = x + bell(t, t0, f, 3.2, a)
write("inspect", x, .50)
S = {"eclipse." + n: {"category": "player", "sounds": [{"name": "eclipse/" + n, "stream": False}]} for n in ("draw", "inspect")}
open(os.path.join(A, "sounds.json"), "w").write(json.dumps(S, indent=2) + "\n")