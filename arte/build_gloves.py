# Gera a malha, os pesos e os mapas-base das luvas.  Uso: blender -b -P build_gloves.py -- <sport|moto|wraps>
import bpy, sys, os, math, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import glovelib as G, glovedefs as D
from rig import ASSETS
CACHE = os.path.join(HERE, "cache"); SIZE = 2048
LO, HI = (-4.8, -10.8, -12.2), (6.6, 7.8, 12.0)


def mesh(name, f, h, ratio):
    t = time.time(); pad = h * 3                      # acha a caixa da peca numa grade grossa antes da fina
    g = np.stack(np.meshgrid(*[np.arange(a, b, .3, np.float32) for a, b in zip(LO, HI)], indexing="ij"), -1).reshape(-1, 3)
    m = g[np.concatenate([f(g[i:i+300000]) for i in range(0, len(g), 300000)]) < .3]; lo, hi = m.min(0) - .3 - pad, m.max(0) + .3 + pad
    P, Q = G.grid(f, lo, hi, h); P = G.snap(f, P, 2)
    me = bpy.data.meshes.new(name); me.from_pydata(P.tolist(), [], Q.tolist()); me.validate(); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    md = ob.modifiers.new("d", "DECIMATE"); md.ratio = ratio; dg = bpy.context.evaluated_depsgraph_get(); m2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); ob.data = m2
    V = np.empty(len(m2.vertices) * 3, np.float32); m2.vertices.foreach_get("co", V); V = G.snap(f, V.reshape(-1, 3), 3); m2.vertices.foreach_set("co", V.ravel()); m2.update()
    print("MALHA", name, len(Q) * 2, "->", sum(len(p.vertices) - 2 for p in m2.polygons), "tri %.0fs" % (time.time() - t)); return ob


def build(gid):
    bpy.ops.wm.read_factory_settings(use_empty=True); parts = D.PARTS[gid](); obs = [mesh(*p) for p in parts]
    for o in obs: o.select_set(True); (o.data.uv_layers or o.data.uv_layers.new(name="uv"))
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0, area_weight=.4, correct_aspect=True, scale_to_bounds=False); bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="ADD", margin=.0018, shape_method="CONCAVE"); bpy.ops.object.mode_set(mode="OBJECT")
    out = ["# Luva original do mod. v = x y z osso peso osso peso osso peso (ossos em gloves.json)"]; base = [1, 1]; PM = np.zeros((SIZE, SIZE, 3), np.float32); NM = PM.copy(); ZM = np.full((SIZE, SIZE), 255, np.uint8); tris = 0
    for oi, (o, p) in enumerate(zip(obs, parts)):
        me = o.data; n = len(me.vertices); V = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3); N = G.gradient(p[1], V)
        T = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", T); T = T.reshape(-1, 3); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 3, 2)
        fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        if (fn * N[T].sum(1)).sum() < 0: T = T[:, ::-1]; uv = uv[:, ::-1]
        W = p[4](V) if len(p) > 4 else G.weights(V); I, w = G.top3(W)
        out.append("o " + p[0]); out += ["v %.3f %.3f %.3f " % tuple(v) + " ".join("%d %.3f" % (a, b) for a, b in zip(i, x) if b > 0) for v, i, x in zip(V, I, w)]
        out += ["vn %.3f %.3f %.3f" % tuple(x) for x in N]; q, inv = np.unique(np.round(uv.reshape(-1, 2), 5), axis=0, return_inverse=True); inv = inv.reshape(-1, 3); out += ["vt %.5f %.5f" % tuple(x) for x in q]
        out += ["f " + " ".join("%d/%d/%d" % (a + base[0], b + base[1], a + base[0]) for a, b in zip(t, u)) for t, u in zip(T, inv)]; base[0] += n; base[1] += len(q); tris += len(T)
        raster(V[T], N[T], uv, oi, PM, NM, ZM)
    d = os.path.join(ASSETS, "gloves", gid); os.makedirs(d, exist_ok=True); open(os.path.join(d, "model.obj"), "w").write("\n".join(out) + "\n"); used = (ZM != 255).mean()
    for _ in range(6):                                 # dilata as bordas das ilhas
        for sh in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            src = np.roll(ZM, sh, (0, 1)); m = (ZM == 255) & (src != 255); ZM[m] = src[m]
            for A in (PM, NM): A[m] = np.roll(A, sh, (0, 1))[m]
    np.savez(os.path.join(CACHE, "glove_%s_maps.npz" % gid), P=PM, N=NM, Z=ZM); print("LUVA", gid, tris, "triangulos, UV %.1f%%" % (used * 100))


def raster(V, N, UV, oi, PM, NM, ZM):
    A = np.stack([UV[..., 0] * SIZE - .5, (1 - UV[..., 1]) * SIZE - .5], -1)
    for v, n, t in zip(V, N, A):
        x0, y0 = np.maximum(np.floor(t.min(0)).astype(int), 0); x1, y1 = np.minimum(np.ceil(t.max(0)).astype(int), SIZE - 1)
        den = (t[1][1]-t[2][1])*(t[0][0]-t[2][0]) + (t[2][0]-t[1][0])*(t[0][1]-t[2][1])
        if abs(den) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); a = ((t[1][1]-t[2][1])*(X-t[2][0]) + (t[2][0]-t[1][0])*(Y-t[2][1])) / den; b = ((t[2][1]-t[0][1])*(X-t[2][0]) + (t[0][0]-t[2][0])*(Y-t[2][1])) / den
        m = (a >= -1e-3) & (b >= -1e-3) & (a + b <= 1.001); w = np.stack([a, b, 1 - a - b], -1)[m]; yy, xx = Y[m], X[m]; PM[yy, xx] = w @ v; NM[yy, xx] = w @ n; ZM[yy, xx] = oi


os.makedirs(CACHE, exist_ok=True)
for g in sys.argv[sys.argv.index("--") + 1:]: build(g)
