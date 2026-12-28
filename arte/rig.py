# Copia em Python da matematica do motor (M, Rig, Clip), usada para gerar e conferir animacoes.
import json, math, os
import numpy as np

np.seterr(divide="ignore", invalid="ignore")

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "mod", "src", "main", "resources", "assets", "butterflyknife"))


def norm(a): a = np.array(a, float); return a / np.linalg.norm(a)


def axis(x, y, z, deg): h = math.radians(deg) / 2; s = math.sin(h); return np.array([x * s, y * s, z * s, math.cos(h)])


def mul(a, b):
    return np.array([a[3]*b[0] + a[0]*b[3] + a[1]*b[2] - a[2]*b[1], a[3]*b[1] - a[0]*b[2] + a[1]*b[3] + a[2]*b[0],
                     a[3]*b[2] + a[0]*b[1] - a[1]*b[0] + a[2]*b[3], a[3]*b[3] - a[0]*b[0] - a[1]*b[1] - a[2]*b[2]])


def conj(q): return np.array([-q[0], -q[1], -q[2], q[3]])
def euler(x, y, z): return mul(mul(axis(0, 1, 0, y), axis(1, 0, 0, x)), axis(0, 0, 1, z))


def mat(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])


def quat(R):
    """Matriz de rotacao -> quaternion."""
    t = np.trace(R)
    if t > 0:
        s = math.sqrt(t + 1) * 2; return np.array([(R[2, 1]-R[1, 2])/s, (R[0, 2]-R[2, 0])/s, (R[1, 0]-R[0, 1])/s, s/4])
    i = int(np.argmax(np.diag(R))); j, k = (i + 1) % 3, (i + 2) % 3
    s = math.sqrt(1 + R[i, i] - R[j, j] - R[k, k]) * 2; q = np.zeros(4)
    q[i] = s/4; q[3] = (R[k, j]-R[j, k])/s; q[j] = (R[j, i]+R[i, j])/s; q[k] = (R[k, i]+R[i, k])/s
    return q


def basis(y, x):
    y = norm(y); x = np.array(x, float); x = norm(x - y * np.dot(x, y)); return quat(np.stack([x, y, np.cross(x, y)], -1))


def torot(v): return basis(v[:3], v[3:]) if len(v) == 6 else np.array(v, float) if len(v) == 4 else euler(*v)


EASE = {"linear": lambda u: u, "in": lambda u: u**3, "out": lambda u: 1 - (1-u)**3, "hold": lambda u: 0,
        "inout": lambda u: 4*u**3 if u < .5 else 1 - (-2*u+2)**3/2, "back": lambda u: 1 + 2.4*(u-1)**3 + 1.4*(u-1)**2}


class Track:
    def __init__(self, keys, rot=False):
        self.t, self.v, self.e = [], [], []
        for k in keys:
            k = list(k); self.e.append(k.pop() if isinstance(k[-1], str) else "spline")
            v = torot(k[1:]) if rot else np.array(k[1:], float)
            if rot and self.v and np.dot(v, self.v[-1]) < 0: v = -v
            self.t.append(k[0]); self.v.append(v)
        self.rot = rot

    def slope(self, i):
        t, v = self.t, self.v
        if i == 0 or i == len(t) - 1: return np.zeros_like(v[0])
        h0, h1 = t[i]-t[i-1], t[i+1]-t[i]; d0, d1 = (v[i]-v[i-1])/h0, (v[i+1]-v[i])/h1; w1, w2 = 2*h1+h0, h1+2*h0
        ok = d0 * d1 > 0; r = np.zeros_like(v[0]); r[ok] = (w1+w2) / (w1/d0[ok] + w2/d1[ok]); return r

    def at(self, x):
        t, v = self.t, self.v
        if x <= t[0]: return v[0]
        if x >= t[-1]: return v[-1]
        i = max(k for k in range(len(t)) if t[k] <= x); h = t[i+1]-t[i]; u = (x-t[i])/h
        if self.e[i] == "spline":
            r = (2*u**3-3*u*u+1)*v[i] + (u**3-2*u*u+u)*h*self.slope(i) + (-2*u**3+3*u*u)*v[i+1] + (u**3-u*u)*h*self.slope(i+1)
        elif self.rot:
            a, b, e = v[i], v[i+1], EASE[self.e[i]](u); th = math.acos(min(1, abs(np.dot(a, b))))
            r = a if th < 1e-4 else (math.sin((1-e)*th)*a + math.sin(e*th)*b) / math.sin(th)
        else: r = v[i] + (v[i+1]-v[i]) * EASE[self.e[i]](u)
        return r / np.linalg.norm(r) if self.rot else r


def load(path): return json.load(open(os.path.join(ASSETS, *path.split("/")), encoding="utf-8"))


class Rig:
    def __init__(self, kid):
        self.joints = load("arm/arm.json")["joints"] + load("knives/%s/knife.json" % kid)["joints"]

    def solve(self, pose, hand=None):
        """pose(junta, 'pos'|'rot') e pose(canal) -> valores. Devolve {junta: (R, T)}; hand=None deixa a mao na origem."""
        W = {}
        for j in self.joints:
            n = j["name"]; piv = np.array(j.get("hinge", j.get("pivot", [0, 0, 0])), float)
            q = euler(*j["rest"]) if "rest" in j else np.array([0, 0, 0, 1.]); p = piv.copy()
            r = pose(n, "rot"); o = pose(n, "pos")
            if n == "hand" and hand is None: r = o = None
            if r is not None: q = mul(q, r)
            if o is not None: p = p + o
            if "channel" in j: a = norm(j.get("axis", [0, 0, 1])); q = mul(q, axis(*a, j.get("offset", 0) + j.get("gain", 1) * pose(j["channel"], None)))
            R = mat(q); T = p - (R @ piv if "hinge" in j else 0)
            if "parent" in j: PR, PT = W[j["parent"]]; R, T = PR @ R, PR @ T + PT
            W[n] = (R, T)
        return W


class Clip:
    def __init__(self, base, clip):
        self.tr = {}
        for src in (base, clip):
            for n, d in src.get("joints", {}).items():
                for k in d: self.tr[n, k] = Track(d[k], k == "rot")
            for n, d in src.get("channels", {}).items(): self.tr[n, None] = Track(d)

    def pose(self, t):
        def f(n, k):
            x = self.tr.get((n, k))
            if x is None: return 0. if k is None else None
            v = x.at(t); return float(v[0]) if k is None else v
        return f


def obj(path):
    """{objeto: vertices}"""
    out, cur = {}, None
    for l in open(os.path.join(ASSETS, *path.split("/"))):
        if l.startswith("o "): cur = out.setdefault(l[2:].strip(), [])
        elif l.startswith("v "): cur.append([float(x) for x in l.split()[1:4]])
    return {k: np.array(v) for k, v in out.items()}
