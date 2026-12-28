# Gera knife.json e animations.json das facas em garra (karambit, eclipse).
# As poses sao escritas a mao; o programa so calcula onde o anel deve estar para o indicador passar no centro dele.
# Uso: python build_anims.py [karambit] [eclipse]
import json, os, sys
import numpy as np
import rig
from rig import Track, mul, conj, euler, mat, axis, basis

REST = [0, -90, 180]                          # pegada invertida: lamina sai do lado do mindinho, ponta para a frente
PIV = np.array([.42, 4.06, -2.85])
NAMES = {"karambit": {"pt_BR": "Karambit", "en_US": "Karambit"}, "eclipse": {"pt_BR": "Eclipse", "en_US": "Eclipse"}}
GRIP = {"index": .93, "middle": .92, "ring": .92, "pinky": .85, "thumb": .80, "thumb_up": .16}
OPEN = {"middle": .13, "ring": .10, "pinky": .08, "thumb": .0, "thumb_up": .95}
SPLAY = -15


def write_knife(kid):
    J = [{"name": "knife", "mesh": "", "parent": "hand", "pivot": [round(float(x), 3) for x in PIV], "rest": REST},
         {"name": "spin", "mesh": "", "parent": "knife", "hinge": [0, 0, 0], "axis": [0, 0, 1], "channel": "spin"}] + [{"name": n, "parent": "spin"} for n in ("blade", "guard", "grip")]
    d = os.path.join(rig.ASSETS, "knives", kid); os.makedirs(d, exist_ok=True)
    s = '{\n  "name": %s,\n  "held": {"pos": [0.2, -4.6, -2.2], "rot": [0, 90, 0]},\n  "joints": [\n    %s\n  ]\n}\n' % (json.dumps(NAMES[kid], ensure_ascii=False), ",\n    ".join(json.dumps(j) for j in J))
    open(os.path.join(d, "knife.json"), "w", encoding="utf-8").write(s)


def fingers(point):
    """Rotacoes extras do indicador: 0 = fechado no anel, 1 = apontando reto para fora da palma."""
    return {"f0a": (0, 0, SPLAY * (1 - point)), "f0b": (0, -80 * point, 0), "f0c": (0, -50 * point, 0)}


def ring_at(R, index, point, x):
    """Onde o eixo do indicador cruza o plano X = x da mao."""
    f = {k: euler(*v) for k, v in fingers(point).items()}
    W = R.solve(lambda n, k: index if n == "index" else 0. if k is None else f.get(n) if k == "rot" else np.array([0, .45, 0]) if n == "f0a" else None)
    P = [W["f0a"][1], W["f0b"][1], W["f0c"][1], W["f0c"][1] + W["f0c"][0] @ np.array([0, 0, -1.7])]
    for A, B in zip(P[:-1], P[1:]):
        if (A[0] - x) * (B[0] - x) <= 0 and A[0] != B[0]: return A + (B - A) * (A[0] - x) / (A[0] - B[0])
    d = P[3] - P[2]; return P[3] + d * (x - P[3][0]) / d[0]            # alem da ponta: continua na mesma reta


def r3(v): return [round(float(x), 4) for x in v]


class Builder:
    def __init__(self, kid): self.R = rig.Rig(kid); self.clips = {}

    def base(self, pos, rot):
        z = ring_at(self.R, GRIP["index"], 0, PIV[0]) - PIV
        J = {"hand": {"pos": [[0] + pos], "rot": [[0] + rot]}, "knife": {"pos": [[0] + r3(z)]}, "f0a": {"pos": [[0, 0, .45, 0]], "rot": [[0] + list(fingers(0)["f0a"])]}}
        self.b = {"joints": J, "channels": {k: [[0, v]] for k, v in GRIP.items()}}

    def clip(self, name, length, pos, rot, spin=None, grip=None, slide=None, free=None, blend=None, loop=False, extra=None):
        """grip: [(t, abertura 0..1)] ; slide: [(t, x do anel na mao)] ; free: solta a faca no ar (ver flight)."""
        c = {"length": length}
        if loop: c["loop"] = True
        if blend is not None: c["blend"] = blend
        c["joints"] = {"hand": {"pos": pos, "rot": rot}}; ch = {}
        if spin: ch["spin"] = spin
        if grip:
            g = Track(grip); lag = {"pinky": -.02, "ring": -.01, "middle": 0, "thumb": -.03, "thumb_up": -.03}
            def late(k, t, v): return 0 if not 0 < t < length else .07 if k.startswith("thumb") and v == 0 and t > .1 else lag[k]      # o polegar so fecha com a faca no lugar
            for k, o in OPEN.items(): ch[k] = [[max(0, round(t + late(k, t, v), 3)), round(GRIP[k] + (o - GRIP[k]) * v, 3)] for t, v in grip]
            ch["index"] = [[t, round(GRIP["index"] + (1.0 - GRIP["index"]) * v, 3)] for t, v in grip]
            for k in ("f0a", "f0b", "f0c"): c["joints"][k] = {"rot": [[t] + r3(fingers(v)[k]) for t, v in grip]}
            # o anel acompanha o dedo em todos os instantes
            S = Track(slide); I = Track(ch["index"]); F = {k: Track(c["joints"][k]["rot"], True) for k in ("f0a", "f0b", "f0c")}
            ts = [x for x in np.arange(0, length + 1e-6, .02)]; keys = []
            for t in ts:
                f = {k: v.at(t) for k, v in F.items()}; x = float(S.at(t)[0])
                W = self.R.solve(lambda n, k: float(I.at(t)[0]) if n == "index" else 0. if k is None else f.get(n) if k == "rot" else np.array([0, .45, 0]) if n == "f0a" else None)
                P = [W["f0a"][1], W["f0b"][1], W["f0c"][1], W["f0c"][1] + W["f0c"][0] @ np.array([0, 0, -1.7])]; q = None
                for A, B in zip(P[:-1], P[1:]):
                    if (A[0] - x) * (B[0] - x) <= 0 and A[0] != B[0]: q = A + (B - A) * (A[0] - x) / (A[0] - B[0]); break
                if q is None: d = P[3] - P[2]; q = P[3] + d * (x - P[3][0]) / d[0]
                keys.append([round(float(t), 3)] + r3(q - PIV))
            c["joints"]["knife"] = {"pos": keys}
            if free: self.flight(c, keys, Track(pos), Track(rot, True), free)
            for j, d in c["joints"].items():
                if j != "hand":
                    for k in d: d[k] = thin(d[k])
        elif slide: raise ValueError("slide sem grip")
        if extra: ch.update(extra)
        if ch: c["channels"] = ch
        self.clips[name] = c

    def flight(self, c, keys, HP, HR, free):
        """Trecho em que a faca sai do dedo: poses escritas no espaco da camera, convertidas para o da mao."""
        t0, t1, cam = free; pos = [k for k in keys if k[0] <= t0 or k[0] >= t1]; Rq = euler(*REST); rot = [[0, 0, 0, 0, 1.]]
        P = Track([[t] + p for t, p, q in cam]); Q = Track([[t] + q for t, p, q in cam], True)
        def hand(t): return HP.at(t), HR.at(t)
        for t in np.arange(t0, t1 + 1e-6, .02):
            h, q = hand(t); k = Track(keys).at(t)
            # emenda suave nas duas pontas com a posicao presa ao dedo
            w = min(1, (t - t0) / .14, (t1 - t) / .14); w = w * w * (3 - 2 * w)
            loc = mat(conj(q)) @ (P.at(t) - h) - PIV; pos.append([round(float(t), 3)] + r3(k * (1 - w) + loc * w))
            ql = mul(conj(Rq), mul(conj(q), Q.at(t))); ql = ql if ql[3] >= 0 or abs(ql[3]) < 1e-3 else -ql
            a = np.array([0, 0, 0, 1.]); ql = ql if np.dot(rot[-1][1:], ql) >= 0 else -ql
            m = a * (1 - w) * (1 if ql[3] >= 0 else -1) + ql * w; rot.append([round(float(t), 3) or .001] + r3(m / np.linalg.norm(m)))
        pos = sorted({k[0]: k for k in pos}.values()); rot = sorted({k[0]: k for k in rot}.values())
        c["joints"]["knife"] = {"pos": pos, "rot": rot}

    def save(self, kid):
        def fmt(o): return json.dumps(o)
        L = ['{', '  "base": %s,' % fmt(self.b), '  "clips": {']
        for i, (n, c) in enumerate(self.clips.items()):
            L.append('    "%s": {' % n); parts = ['      "%s": %s' % (k, fmt(v)) for k, v in c.items() if k not in ("joints", "channels")]
            for sec in ("joints", "channels"):
                if sec in c: parts.append('      "%s": {\n        %s}' % (sec, ",\n        ".join('"%s": %s' % (k, fmt(v)) for k, v in c[sec].items())))
            L.append(",\n".join(parts)); L.append('    }' + ("," if i < len(self.clips) - 1 else ""))
        open(os.path.join(rig.ASSETS, "knives", kid, "animations.json"), "w", encoding="utf-8").write("\n".join(L + ['  }', '}', '']))


def thin(k, eps=.004):
    """Tira chaves que a curva ja reproduz (trechos parados)."""
    out = [k[0]]
    for i in range(1, len(k) - 1):
        if max(abs(a - b) for a, b in zip(k[i][1:], out[-1][1:])) > eps or max(abs(a - b) for a, b in zip(k[i][1:], k[i+1][1:])) > eps: out.append(k[i])
    return out + ([k[-1]] if len(k) > 1 else [])


# ---------------------------------------------------------------- karambit
def karambit():
    b = Builder("karambit"); X0 = float(PIV[0]); XS = -3.05
    P0, R0 = [6.3, -9.5, -28.5], [-.93, -.10, .05, .04, .62, .78]
    A = [.10, .99, -.10, -.12, .06, -1]                     # palma para a camera
    H = [.44, .89, -.06, -.16, .02, -1]                     # idem, inclinada para mostrar a lamina
    B = [-.62, -.74, .12, .10, .12, 1]                      # costas da mao para a camera
    M = [-.80, .42, .30, .10, .80, .30]                     # passagem entre as duas
    b.base(P0, R0)
    b.clip("idle", 4.4, loop=True, blend=.18, pos=[[0] + P0, [2.2, 6.36, -9.28, -28.55], [4.4] + P0], rot=[[0] + R0, [2.2, -.93, -.085, .055, .04, .63, .775], [4.4] + R0])
    b.clip("draw", .82, blend=0,
           pos=[[0, 15, -27, -27], [.13, 9.5, -8.5, -30], [.28, 7.0, -4.6, -31], [.42, 6.2, -6.0, -30.5], [.56, 6.6, -10.2, -29.2], [.68, 6.2, -9.7, -28.4], [.82] + P0],
           rot=[[0, .2, .9, -.2, -.2, .3, -.9], [.13, -.10, .98, .0, -.05, .30, -.95], [.28, -.35, .92, .12, 0, .45, -.88], [.42, -.66, .66, .30, .05, .70, -.40], [.56, -.94, -.02, .22, .08, .74, .62], [.68, -.93, -.13, .03, .03, .58, .81], [.82] + R0],
           spin=[[0, 300], [.08, 290], [.18, 215], [.38, 55], [.47, 8], [.52, 0], [.82, 0]],
           grip=[[0, 1], [.44, 1], [.62, 0], [.82, 0]], slide=[[0, XS], [.44, XS], [.56, X0], [.82, X0]])
    b.clip("attack1", .46, blend=.045,
           pos=[[0, 14.5, -.5, -30], [.055, 10.0, -.8, -32], [.11, 1.5, -3.4, -33.5], [.17, -6.0, -7.0, -32], [.25, -6.8, -11.5, -30], [.35, 0, -11.6, -29], [.46] + P0],
           rot=[[0, -.30, .95, .10, -.15, .10, -.98], [.055, .05, .98, .15, -.15, .14, -.97], [.11, .42, .88, .20, -.10, .24, -.96], [.17, .76, .60, .22, .10, .28, -.95], [.25, .80, .52, .30, .0, .55, -.83], [.35] + M, [.46] + R0])
    b.clip("attack2", .46, blend=.045,
           pos=[[0, -9.5, -12, -29], [.055, -6.0, -9.6, -31], [.11, 2.5, -6.2, -33], [.17, 11, -4.4, -31.5], [.25, 13, -7, -29], [.46] + P0],
           rot=[[0, -.45, .75, .45, .60, .10, .80], [.055, -.80, .42, .40, .42, .30, .86], [.11, -.98, -.10, .10, .12, .45, .88], [.17, -.78, -.62, .05, -.05, .45, .90], [.25, -.86, -.42, .15, .0, .60, .80], [.46] + R0])
    b.clip("block", .20, blend=.09,
           pos=[[0, 5.4, -8.4, -28], [.11, 6.6, -7.0, -27.6], [.20, 6.4, -7.4, -27.6]],
           rot=[[0, -.80, -.40, .25, .10, .55, .80], [.11, -.45, -.86, .20, .12, .22, .96], [.20, -.48, -.84, .20, .12, .25, .95]])
    b.clip("inspect", 5.3, blend=.12,
           pos=[[0] + P0, [.12, 5.0, -9.6, -29], [.32, 8.8, -6.4, -31.5], [.62, 9.2, -5.0, -31.5], [.80, 9.0, -1.6, -31], [1.0, 9.2, -2.7, -30.6], [1.45, 9.1, -2.3, -30.2], [1.95, 9.0, -2.6, -30.5],
                [2.20, 7.0, -7.0, -30], [2.48, 4.6, -6.6, -30], [2.70, 4.3, -7.0, -29.4], [3.25, 4.2, -6.7, -29.1], [3.48, 5.8, -8.0, -30.5], [3.78, 8.8, -6.0, -31.6], [4.36, 9.0, -5.0, -31.4], [4.52, 8.8, -2.4, -31], [4.80, 7.0, -4.6, -30], [5.3] + P0],
           rot=[[0] + R0, [.12, -.80, .42, .30, .05, .75, .20], [.32] + A, [.62, .28, .95, -.10, -.14, .04, -1], [.80, .54, .83, -.08, -.22, .06, -.97], [1.0] + H, [1.45, .38, .91, .06, .08, .02, -.99], [1.95, .46, .88, -.06, -.24, .04, -.97],
                [2.20] + M, [2.48] + B, [2.70, -.56, -.80, .10, .02, .10, 1], [3.25, -.68, -.70, .16, .26, .14, .96], [3.48] + M, [3.78] + A, [4.36, .20, .97, -.10, -.14, .06, -1], [4.52, .48, .86, -.08, -.20, .08, -.97], [4.80, -.20, .90, .22, .02, .45, -.80], [5.3] + R0],
           spin=[[0, 0], [.17, 0], [.24, -25], [.60, -335], [.68, -360], [3.62, -360], [3.70, -385], [4.32, -1050], [4.41, -1080], [5.3, -1080]],
           grip=[[0, 0], [.16, 1], [.66, 1], [.82, 0], [3.42, 0], [3.60, 1], [4.38, 1], [4.54, 0], [5.3, 0]],
           slide=[[0, X0], [.11, X0], [.22, XS], [.64, XS], [.76, X0], [3.51, X0], [3.64, XS], [4.36, XS], [4.48, X0], [5.3, X0]])
    b.save("karambit")


# ---------------------------------------------------------------- eclipse
def eclipse():
    b = Builder("eclipse"); X0 = float(PIV[0]); XS = -3.05; OUT = -7.6
    P0, R0 = [10.2, -7.9, -28.5], [.84, .47, .24, .36, -.24, -.90]
    A = [.14, .98, -.10, -.14, .05, -1]                     # palma para a camera
    H = [.50, .86, -.06, -.16, .02, -1]
    B = [-.55, -.80, .12, .14, .10, 1]                      # costas da mao
    M = [-.70, .55, .30, .15, .80, .25]
    U = [.75, .02, -.62, .04, -.96, -.26]                   # palma para cima, indicador apontando para o alto
    b.base(P0, R0)
    b.clip("idle", 4.8, loop=True, blend=.20, pos=[[0] + P0, [2.4, 10.24, -7.62, -28.5], [4.8] + P0], rot=[[0] + R0, [2.4, .845, .475, .225, .36, -.23, -.90], [4.8] + R0])
    b.clip("draw", .95, blend=0,
           pos=[[0, 15, -27, -28], [.14, 10.0, -8.0, -31], [.30, 9.2, -4.4, -32], [.50, 9.4, -5.2, -31.6], [.66, 9.9, -8.4, -29.8], [.78, 10.1, -8.2, -28.8], [.95] + P0],
           rot=[[0, .3, .9, -.2, -.2, .3, -.9], [.14, .10, .98, .05, -.10, .15, -.98], [.30, .10, .99, -.05, -.16, .06, -.98], [.50, .40, .90, .05, .05, .02, -1], [.66, .82, .50, .25, .34, -.18, -.92], [.78, .86, .43, .26, .38, -.27, -.88], [.95] + R0],
           spin=[[0, 520], [.08, 505], [.20, 380], [.50, 70], [.59, 9], [.65, 0], [.95, 0]],
           grip=[[0, 1], [.56, 1], [.74, 0], [.95, 0]], slide=[[0, XS], [.56, XS], [.68, X0], [.95, X0]])
    b.clip("attack1", .46, blend=.045,
           pos=[[0, 15, -.5, -30], [.055, 10.5, -.6, -32], [.11, 2.0, -3.0, -33.5], [.17, -5.6, -6.8, -32], [.25, -5.8, -11.2, -30], [.46] + P0],
           rot=[[0, -.30, .95, .10, -.15, .10, -.98], [.055, .05, .98, .15, -.15, .14, -.97], [.11, .42, .88, .20, -.10, .24, -.96], [.17, .76, .60, .22, .10, .28, -.95], [.25, .84, .46, .28, .10, .34, -.92], [.46] + R0])
    b.clip("attack2", .48, blend=.05,
           pos=[[0, -8.5, -11.5, -29], [.06, -5.5, -9.2, -31], [.115, 3.0, -5.8, -33], [.175, 11.5, -4.0, -31.5], [.25, 13.5, -6.4, -29.5], [.34, 12, -8.6, -29], [.48] + P0],
           rot=[[0, -.45, .75, .45, .60, .10, .80], [.06, -.80, .42, .40, .42, .30, .86], [.115, -.98, -.10, .10, .12, .45, .88], [.175, -.78, -.62, .05, -.05, .45, .90], [.25, -.86, -.20, .25, .05, .70, .70], [.34] + M, [.48] + R0])
    b.clip("block", .22, blend=.09,
           pos=[[0, 9.4, -7.2, -28.5], [.12, 8.2, -6.4, -28.2], [.22, 8.3, -6.8, -28.2]],
           rot=[[0, .80, .55, .22, .30, -.20, -.93], [.12, .94, .10, .20, .20, -.10, -.96], [.22, .93, .14, .20, .20, -.12, -.96]])
    # inspecao: giros crescentes, os dois lados, lancamento, faca flutuando de pe sobre a mao e volta ao dedo
    att = [-.75, -.02, .62, -.66, .18, -.72]                 # como a faca esta quando presa ao dedo com a mao em U
    cam = [(3.60, [8.6, -5.0, -31], att), (3.82, [9.8, -8.2, -31.6], [-.40, .90, .16, .90, .42, -.05]), (4.10, [11.0, -6.6, -32], [-.22, .97, .0, .93, .20, .32]), (4.45, [10.9, -6.2, -32], [-.16, .985, -.02, .985, .16, -.06]),
           (4.75, [10.6, -6.8, -31.8], [-.22, .97, .04, .92, .22, -.32]), (4.92, [9.5, -6.6, -31.4], [-.52, .82, .24, .82, .55, -.10]), (5.06, [8.6, -5.4, -31], att)]
    b.clip("inspect", 6.6, blend=.12,
           pos=[[0] + P0, [.12, 9.6, -9.0, -30], [.34, 9.2, -6.4, -32], [.90, 9.4, -5.4, -32], [1.08, 9.2, -2.2, -31.4], [1.28, 9.4, -3.2, -31], [1.72, 9.2, -2.8, -30.8], [2.00, 7.4, -6.8, -30.4], [2.28, 4.8, -6.4, -30.6], [2.50, 4.6, -6.9, -30], [2.92, 4.5, -6.6, -29.8],
                [3.14, 6.4, -9.4, -31], [3.34, 7.8, -12.2, -31.6], [3.52, 8.4, -10.6, -31.4], [3.80, 9.0, -14.0, -31.4], [4.40, 9.1, -14.4, -31.4], [4.90, 9.0, -13.8, -31.4], [5.18, 8.4, -11.4, -31.4], [5.32, 8.5, -12.0, -31.4], [5.58, 9.4, -7.4, -31.6], [5.86, 9.4, -5.6, -31], [6.04, 9.6, -6.6, -30], [6.6] + P0],
           rot=[[0] + R0, [.12, .60, .76, .20, .15, -.10, -.98], [.34] + A, [.90, .28, .95, -.08, -.14, .04, -1], [1.08, .58, .80, -.08, -.22, .06, -.97], [1.28] + H, [1.72, .44, .89, .04, .06, .02, -.99], [2.00] + M, [2.28] + B, [2.50, -.50, -.85, .10, .06, .08, 1], [2.92, -.60, -.77, .16, .26, .14, .96],
                [3.14, -.60, .30, -.10, .30, .85, .35], [3.34, .40, .55, -.60, -.10, -.70, -.70], [3.52] + U, [4.40, .73, .05, -.66, .06, -.95, -.28], [5.18] + U, [5.32] + U, [5.58, .40, .85, -.30, -.10, -.20, -.95], [5.86, .30, .95, -.05, -.12, .04, -1], [6.04, .62, .76, .04, .05, -.08, -.99], [6.6] + R0],
           spin=[[0, 0], [.16, 0], [.23, -25], [.80, -670], [.90, -720], [3.20, -720], [3.30, -740], [3.44, -900], [3.56, -1080], [5.14, -1080], [5.20, -1100], [5.76, -1770], [5.86, -1800], [6.6, -1800]],
           grip=[[0, 0], [.16, 1], [.88, 1], [1.06, 0], [3.00, 0], [3.17, 1], [5.84, 1], [6.02, 0], [6.6, 0]],
           slide=[[0, X0], [.11, X0], [.22, XS], [.86, XS], [1.00, X0], [3.10, X0], [3.23, XS], [3.50, XS], [3.70, OUT], [5.00, OUT], [5.18, XS], [5.82, XS], [5.96, X0], [6.6, X0]],
           free=(3.60, 5.06, cam))
    b.save("eclipse")

for k in sys.argv[1:] or ["karambit", "eclipse"]:
    write_knife(k); globals()[k]()
