# Confere, nas animacoes, quanto a faca (ou o contador) entra na luva.  Uso: blender -b -P check_gloves.py -- <luva> <faca> [passo] [objeto extra.obj]
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from mathutils.bvhtree import BVHTree
from mathutils import Vector
import rig, glovelib as G


def skinned(path):
    V, I, W, T, obj, tag = [], [], [], [], None, []
    for l in open(path):
        p = l.split()
        if p[0] == "v": V.append([float(x) for x in p[1:4]]); q = p[4:] + ["0"] * (10 - len(p)); I.append([int(q[0]), int(q[2]), int(q[4])]); W.append([float(q[1]), float(q[3]), float(q[5])])
        elif p[0] == "f": T.append([int(x.split("/")[0]) - 1 for x in p[1:4]])
    return np.array(V), np.array(I), np.array(W), np.array(T)


def aim(R, T, HR, HT, back=0, out=0, k=.55):
    e = np.array([29, -25, 1.]) + (np.array([34, -22, -34.]) - np.array([29, -25, 1.])) * back; z = rig.norm(rig.norm(e - T) + out * HR[:, 0]); y = rig.norm(np.cross(z, HR[:, 0] * k + np.array([1 - k, 0, 0]))); return np.stack([np.cross(y, z), y, z], -1), T


def bones(W):
    o = []
    for b in G.BONES:
        if isinstance(b, str): o.append(W[b]); continue
        a, c = rig.quat(W[b[0]][0]), rig.quat(W[b[1]][0]); a = -a if a @ c < 0 else a; q = a + c; o.append((rig.mat(q / np.linalg.norm(q)), W[b[1]][1]))
    return o


def check(gid, kid, step=.04):
    V, I, Wt, T = skinned(os.path.join(rig.ASSETS, "gloves", gid, "model.obj")); r = rig.Rig(kid); a = rig.load("knives/%s/animations.json" % kid); rs = np.random.RandomState(1)
    pts = {k: v[rs.permutation(len(v))[:700]] for k, v in rig.obj("knives/%s/model.obj" % kid).items()}; tot = 0
    c = os.path.join(rig.ASSETS, "knives", kid, "counter.json")
    if os.path.exists(c):
        j = rig.load("knives/%s/counter.json" % kid); m = np.concatenate(list(rig.obj("counter/model.obj").values())); m = m[rs.permutation(len(m))[:700]] * j.get("scale", 1); pts["contador"] = (rig.mat(rig.euler(*j["rot"])) @ m.T).T + j["pos"]
    fit = rig.load("gloves/fit/%s.json" % kid)["clips"]; T4 = T.tolist()
    for name, cl in a["clips"].items():
        clip = rig.Clip(a["base"], cl); clip.tr.update(rig.Clip({}, fit[name]).tr); worst = {}
        for t in np.arange(0, cl["length"] + 1e-6, step):
            W = r.solve(clip.pose(t), hand=1); W["forearm"] = aim(*W["forearm"], *W["hand"], clip.pose(t)("arm_back", None), clip.pose(t)("arm_out", None)); M = [(R @ B[0].T, X - R @ B[0].T @ B[1]) for (R, X), B in zip(bones(W), G.B)]
            RR = np.stack([m[0] for m in M]); TT = np.stack([m[1] for m in M]); S = np.einsum("vk,vkij,vj->vi", Wt, RR[I], V) + np.einsum("vk,vki->vi", Wt, TT[I]); tree = BVHTree.FromPolygons(S.tolist(), T4)
            for k, v in pts.items():
                R, X = W[j["joint"] if k == "contador" else k]; q = (R @ v.T).T + X; d = 0
                for p in q[(q > S.min(0)).all(1) & (q < S.max(0)).all(1)]:
                    l, n, i, dist = tree.find_nearest(Vector(p), 2.0)
                    if l is not None and (Vector(p) - l).dot(n) < 0 and dist > d: d = dist; who = G.BONES[I[T[i][0]][0]]; who = who if isinstance(who, str) else "~" + who[1]
                if d > worst.get(k, (0, 0))[0]: worst[k] = (d, t, who + (" " + str(np.round((l - Vector(W[who.strip('~')][1])) @ __import__('mathutils').Matrix(W[who.strip('~')][0].tolist()), 1)) if os.environ.get('ONDE') else ''))
        tot = max([tot] + [d for d, *_ in worst.values()]); print("%-6s %-9s %-8s" % (gid, kid, name), ", ".join("%s %.2f@%.2f(%s)" % (k, d, t, w) for k, (d, t, w) in sorted(worst.items(), key=lambda x: -x[1][0]) if d > .05) or "nada")
    return tot


a = sys.argv[sys.argv.index("--") + 1:]; check(a[0], a[1], float(a[2]) if len(a) > 2 else .04)
