# Gera as malhas (OBJ) e os mapas-base (posicao, zona, AO, desgaste) das facas e do braco.
# Uso: blender -b -P build_models.py -- <butterfly|bayonet|karambit|eclipse|arm>
# Unidades: centimetros. Lamina para +Y, fio para +X, espessura em Z. Arte 100% original.
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "mod", "src", "main", "resources", "assets", "butterflyknife"))
CACHE = os.path.join(HERE, "cache")
SIZE = 2048
ZONES = {}          # nome -> indice


def zone(name):
    if name not in ZONES:
        ZONES[name] = len(ZONES)
        bpy.data.materials.new(name)
    return bpy.data.materials[name]


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ZONES.clear()


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def mesh_obj(name, verts, faces, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], faces)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new(name, me))
    ob.data.materials.append(zone(mat))
    return ob


def interp(keys, y):
    """Interpolacao cubica monotona (perfil suave da lamina)."""
    ks = np.array(keys, float); x, v = ks[:, 0], ks[:, 1]
    d = np.diff(v) / np.diff(x)
    m = np.zeros(len(x)); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(x) - 1):
        m[i] = 0 if d[i-1] * d[i] <= 0 else 2 * d[i-1] * d[i] / (d[i-1] + d[i])
    y = min(max(y, x[0]), x[-1]); i = min(np.searchsorted(x, y, side="right") - 1, len(x) - 2)
    h = x[i+1] - x[i]; t = (y - x[i]) / h
    return ((2*t**3-3*t*t+1)*v[i] + (t**3-2*t*t+t)*h*m[i] + (-2*t**3+3*t*t)*v[i+1] + (t**3-t*t)*h*m[i+1])


def sstep(a, b, x):
    t = min(max((x - a) / (b - a), 0), 1)
    return t * t * (3 - 2 * t)


def blade(name, spine, edge, grind, half, y0, y1, n, swedge, fuller=None, mat="blade"):
    """Lamina por secoes: dorso, plano, (canal), desbaste, microfio."""
    ys = list(np.linspace(y0, y1, n))
    rows, tags = [], ["blade_spine", "blade_flat", "blade_flat", "blade_fuller", "blade_fuller",
                      "blade_fuller", "blade_flat", "blade_grind", "blade_edge"]
    for y in ys:
        s, e = interp(spine, y), interp(edge, y)
        w = e - s
        g = s + w * interp(grind, y)
        sw = interp(swedge, y)                     # 0 = dorso cheio, 1 = contra-fio
        h = half * min(1, 0.25 + 1.6 * max(0, (y1 - y)) / 2.2)
        hs = h * (1 - 0.86 * sw)
        cs = s + (0.05 + 0.40 * sw) * min(w, 1.6)
        if fuller:
            fy0, fy1, fa, fb, fd = fuller
            k = sstep(fy0, fy0 + .9, y) * (1 - sstep(fy1 - .9, fy1, y))
            a, b = s + w * fa, s + w * fb
        else:
            k, a, b, fd = 0, s + w * .4, s + w * .5, 0
        a = max(a, cs + .02); b = max(min(b, g - .02), a + .04)
        mid = (b - a)
        d = h * (1 - fd * k)
        plunge = 1 - interp(grind, y)
        he = 0.030 if plunge > .02 else h
        em = max(e - 0.075, g + .005)
        pts = [(s, 0 if hs < .02 else hs * .55), (cs, h), (a, h), (a + mid * .22, d), (b - mid * .22, d), (b, h), (max(g, b + .01), h),
               (em, he), (e, 0.004 if plunge > .02 else h * .9)]
        rows.append([(x, y, z) for x, z in pts])
    verts, faces, ft = [], [], []
    m = len(rows[0])
    for r in rows:
        verts += r
        verts += [(x, y, -z) for x, y, z in r]
    w = 2 * m
    for i in range(len(rows) - 1):
        A, B = i * w, (i + 1) * w
        for j in range(m - 1):
            faces.append((A + j, A + j + 1, B + j + 1, B + j)); ft.append(tags[j])
            faces.append((A + m + j, B + m + j, B + m + j + 1, A + m + j + 1)); ft.append(tags[j])
        faces.append((A, B, B + m, A + m)); ft.append("blade_spine")
        faces.append((A + m - 1, A + w - 1, B + w - 1, B + m - 1)); ft.append("blade_edge")
    for i in (0, (len(rows) - 1) * w):
        for j in range(m - 1):
            faces.append((i + j, i + m + j, i + m + j + 1, i + j + 1)); ft.append("blade_spine")
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in verts], [], faces)
    ob = link(bpy.data.objects.new(name, me))
    slots = []
    for t in dict.fromkeys(ft):
        ob.data.materials.append(zone(t)); slots.append(t)
    for p, t in zip(me.polygons, ft):
        p.material_index = slots.index(t)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    return ob


def plate(name, outlines, z0, z1, bevel, mat, res=2):
    """Chapa 2D com furos, extrudada e chanfrada. outlines[0] = contorno, demais = furos."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"
    for pts in outlines:
        sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
        for p, (x, y) in zip(sp.points, pts):
            p.co = (x, y, 0, 1)
        sp.use_cyclic_u = True
    cu.offset = -bevel
    cu.extrude = max((z1 - z0) / 2 - bevel, 1e-4); cu.bevel_depth = bevel; cu.bevel_resolution = res
    tmp = link(bpy.data.objects.new(name, cu))
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    me.transform(Matrix.Translation((0, 0, (z0 + z1) / 2)))
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    me.materials.clear(); me.materials.append(zone(mat))
    return link(bpy.data.objects.new(name, me))


def circle(cx, cy, r, n=28, ry=None, rot=0):
    ry = ry or r
    return [(cx + r * math.cos(rot + 2 * math.pi * i / n), cy + ry * math.sin(rot + 2 * math.pi * i / n)) for i in range(n)]


def slot(cx, y0, y1, r, n=12, slant=0.0):
    """Furo oblongo ao longo de Y."""
    p = [(cx + slant + r * math.cos(math.pi * i / n), y1 - r + r * math.sin(math.pi * i / n)) for i in range(n + 1)]
    return p + [(cx - slant - r * math.cos(math.pi * i / n), y0 + r - r * math.sin(math.pi * i / n)) for i in range(n + 1)]


def loft(name, rings, mat):
    verts, faces = [], []
    n = len(rings[0])
    for r in rings: verts += r
    for i in range(len(rings) - 1):
        for j in range(n):
            k = (j + 1) % n
            faces.append((i*n+j, i*n+k, (i+1)*n+k, (i+1)*n+j))
    faces.append(tuple(range(n))); faces.append(tuple(range((len(rings)-1)*n, len(rings)*n))[::-1])
    return mesh_obj(name, verts, faces, mat)


def superellipse(cx, y, a, b, p, n):
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n; c, s = math.cos(t), math.sin(t)
        out.append((cx + a * math.copysign(abs(c) ** (2 / p), c), y, b * math.copysign(abs(s) ** (2 / p), s)))
    return out


def join(name, objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name; ob.data.name = name
    return ob


def screw(cx, cy, z, r, sign, mat, hexr=None):
    """Cabeca de parafuso com sextavado rebaixado."""
    hexr = hexr or r * .5
    h = r * .34
    a = plate("s", [circle(cx, cy, r, 30), circle(cx, cy, hexr, 6)], z, z + h, r * .14, mat)
    b = plate("s2", [circle(cx, cy, r * .8, 20)], z - .02, z + h * .35, .01, "recess", 0)
    if sign < 0:
        for o in (a, b):
            o.data.transform(Matrix.Scale(-1, 4, (0, 0, 1))); o.data.flip_normals()
    return [a, b]


def cyl(cx, cy, r, z0, z1, mat, bevel=.03, n=30):
    return plate("c", [circle(cx, cy, r, n)], z0, z1, bevel, mat)


# ---------------------------------------------------------------- butterfly
def butterfly():
    PX = 0.62
    b = blade("blade",
              spine=[(0.55, -.80), (3, -.80), (5.5, -.72), (7.6, -.56), (9.2, -.58), (10.5, -.76), (11.5, -.98)],
              edge=[(0.55, .80), (1.2, .74), (1.9, .70), (2.6, .84), (4.5, .93), (6.8, .95), (8.4, .78), (9.8, .30), (10.8, -.33), (11.5, -.95)],
              grind=[(0.55, 1.0), (1.75, 1.0), (2.5, .44), (5, .36), (8, .40), (10.5, .46), (11.5, .5)],
              half=.165, y0=.55, y1=11.5, n=110,
              swedge=[(0.55, 0), (5.2, 0), (6.8, .75), (9.5, .9), (11.5, .95)],
              fuller=(2.6, 7.4, .13, .30, .42))
    tang = plate("tang", [[(-.80, .60), (-.86, .2), (-1.02, 0), (-.98, -.42), (-.62, -.66), (-.2, -.50), (0, -.44), (.2, -.50), (.62, -.66),
                           (.98, -.42), (1.02, 0), (.86, .2), (.80, .60)]], -.165, .165, .02, "tang")
    tp = [cyl(-.42, .92, .10, -.27, .27, "pin", .02, 18), cyl(.42, .92, .10, -.27, .27, "pin", .02, 18)]
    blade_o = join("blade", [b, tang] + tp)

    def handle(side):
        """Cabo em canal: duas talas vazadas + espacador interno. side=-1 (A) ou +1 (B)."""
        c = PX
        prof = [(.50, .36), (.34, .52), (0, .575), (-.5, .555), (-1.6, .50), (-3.2, .515), (-6.2, .56), (-9.4, .525), (-11.4, .55), (-12.3, .56), (-12.62, .46), (-12.75, .30)]
        right = [(c + (w if side > 0 else w - .02), y) for y, w in prof]
        left = [(c - (w - .02 if side > 0 else w), y) for y, w in prof]
        def dens(poly):
            out = []
            for (x0, y0), (x1, y1) in zip(poly[:-1], poly[1:]):
                k = max(1, int(abs(y1 - y0) / .45))
                out += [(x0 + (x1 - x0) * i / k, y0 + (y1 - y0) * i / k) for i in range(k)]
            return out + [poly[-1]]
        outline = dens(right) + dens(left)[::-1]
        sl = .06 * side
        holes = [slot(c, -2.75, -1.35, .27, slant=sl), slot(c, -4.45, -3.05, .28, slant=sl), circle(c, -5.12, .27),
                 slot(c, -7.15, -5.75, .29, slant=sl), circle(c, -7.82, .27), slot(c, -9.85, -8.45, .28, slant=sl), slot(c, -11.45, -10.15, .26, slant=sl)]
        def mx(poly): return [(x * side if side < 0 else x, y) for x, y in poly]
        outline, holes = mx(outline), [mx(h) for h in holes]
        parts = [plate("t1", [outline] + holes, .225, .50, .055, "handle", 3), plate("t2", [outline] + holes, -.50, -.225, .055, "handle", 3)]
        inner = [(c - .53, -1.35), (c - .36, -1.35), (c - .33, -6), (c - .36, -12.2), (c + .30, -12.35), (c + .36, -12.62), (c - .36, -12.62), (c - .50, -12.2)]
        parts.append(plate("sp", [mx(inner)], -.235, .235, .015, "spacer", 1))
        for s in (1, -1):
            parts += screw(c * side, -3.02 + .12, .485, .115, s, "pin") if False else []
            parts += screw(c * side, -12.0, .485, .15, s, "pin")
            parts += screw(c * side, 0, .485, .36, s, "pin")
        parts.append(cyl(c * side, 0, .2, -.49, .49, "pin", .01))
        parts.append(cyl(c * side, -12.0, .1, -.49, .49, "pin", .01, 16))
        return parts

    a = join("handle_a", handle(-1))
    bb = join("handle_b", handle(1))
    # trava: haste + cabeca em T, presa na ponta do cabo B
    lx, ly = PX, -12.42
    l = plate("latch", [[(lx - .13, ly + .12), (lx - .15, ly - .25), (lx - .10, ly - .95), (lx - .30, ly - 1.05), (lx - .33, ly - 1.28), (lx - .22, ly - 1.38),
                         (lx + .22, ly - 1.38), (lx + .33, ly - 1.28), (lx + .30, ly - 1.05), (lx + .10, ly - .95), (lx + .15, ly - .25), (lx + .13, ly + .12)]],
              -.17, .17, .05, "latch", 2)
    latch = join("latch", [l])
    return [blade_o, a, bb, latch]


# ---------------------------------------------------------------- bayonet
def bayonet():
    b = blade("blade",
              spine=[(0, -1.22), (8.5, -1.20), (10.6, -1.08), (12.6, -.72), (14.6, -.16), (16.4, .42)],
              edge=[(0, 1.18), (.8, 1.18), (1.1, 1.10), (1.5, 1.20), (9, 1.22), (12.2, 1.10), (14.4, .86), (15.7, .62), (16.4, .45)],
              grind=[(0, 1.0), (1.3, 1.0), (2.2, .62), (9, .60), (13, .56), (16.4, .5)],
              half=.26, y0=0, y1=16.4, n=130,
              swedge=[(0, 0), (8.2, 0), (9.6, .8), (13, .95), (16.4, .95)],
              fuller=(1.1, 12.2, .15, .42, .55))
    blade_o = join("blade", [b])

    # guarda: chapa com anel de boca, extrudada ao longo de Y
    rc, ro, ri = -2.55, 1.20, .82
    pts = []
    a0 = math.radians(33)
    for i in range(34):
        t = a0 + (2 * math.pi - 2 * a0) * i / 33
        pts.append((rc + ro * math.cos(t), ro * math.sin(t)))
    lower = [(-1.35, -.74), (-.9, -.92), (.9, -.92), (1.55, -.74), (2.15, -.46), (2.42, -.2)]
    upper = [(x, -y) for x, y in lower[::-1]]
    g = plate("g", [pts + lower + upper, circle(rc, 0, ri, 34)], -.36, .36, .09, "guard", 3)
    g.data.transform(Matrix.Translation((0, -.30, 0)) @ Matrix.Rotation(math.radians(-90), 4, "X"))
    col = loft("col", [superellipse(0, y, 1.33 * k, .98 * k, 3.2, 40) for y, k in ((.06, .80), (.16, .84), (.16, .90), (.05, .95), (-.05, .95))], "guard")
    fer = loft("fer", [superellipse(0, y, 1.30 * k, .97 * k, 3, 40) for y, k in ((-.60, .97), (-.66, 1.0), (-1.02, 1.0), (-1.10, .97))], "guard")
    guard_o = join("guard", [g, col, fer])

    # cabo: secao superelipse com inchaco e caneluras
    rings, y, top, bot = [], 0, -1.08, -10.7
    n = 300
    for i in range(n + 1):
        y = top + (bot - top) * i / n; t = i / n
        a = 1.20 + .10 * math.sin(math.pi * t) + .10 * sstep(.8, 1, t); c = .92 + .09 * math.sin(math.pi * t)
        ph = ((t * 15) % 1.0); inband = .045 < t < .955
        gr = .085 * (sstep(.0, .14, ph) * (1 - sstep(.30, .44, ph))) if inband else 0
        rings.append(superellipse(0, y, a - gr, c - gr, 2.7, 44))
    grip = loft("grip", rings, "grip")
    pl = []
    for s in (1, -1):
        zz = .915
        p = plate("panel", [[(-.42, -2.6), (-.28, -2.35), (.28, -2.35), (.42, -2.6), (.42, -4.1), (.28, -4.35), (-.28, -4.35), (-.42, -4.1)]], zz, zz + .11, .05, "grip_panel", 2)
        if s < 0: p.data.transform(Matrix.Scale(-1, 4, (0, 0, 1))); p.data.flip_normals()
        pl.append(p)
        pl += screw(0, -9.55, .93, .24, s, "pin")
    grip_o = join("grip", [grip] + pl)

    # pomo com trava
    P = [(-10.68, 1.22, .92), (-10.76, 1.33, 1.0), (-10.98, 1.36, 1.03), (-11.05, 1.30, .97), (-11.12, 1.30, .97), (-11.2, 1.38, 1.04), (-12.45, 1.42, 1.06), (-12.72, 1.34, .98), (-12.84, 1.16, .82)]
    pom = loft("pom", [superellipse(0, y, a, c, 4.2, 44) for y, a, c in P], "guard")
    bits = [pom]
    btn = plate("btn", [[(-.22, -.30), (.22, -.30), (.30, -.22), (.30, .22), (.22, .30), (-.22, .30), (-.30, .22), (-.30, -.22)]], 1.30, 1.62, .05, "pin", 2)
    btn.data.transform(Matrix.Translation((0, -11.82, 0)) @ Matrix.Rotation(math.radians(90), 4, "Y"))
    bits.append(btn)
    bits.append(plate("cap", [circle(0, 0, .52, 30), circle(0, 0, .2, 20)], 12.80, 12.95, .04, "pin", 2))
    bits[-1].data.transform(Matrix.Rotation(math.radians(90), 4, "X"))
    for s in (1, -1): bits += screw(-.55, -11.8, 1.01, .22, s, "pin")
    pommel = join("pommel", bits)
    return [blade_o, guard_o, grip_o, pommel]


# ---------------------------------------------------------------- facas em garra (origem = centro do anel)
def curve(keys, n):
    """Curva suave (Catmull-Rom centripeta simplificada) por pontos (x, y); n amostras."""
    P = np.array(keys, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    return np.array([[interp(list(zip(L, P[:, k])), t) for k in (0, 1)] for t in np.linspace(0, L[-1], n)])


def resample(pts, n):
    P = np.array(pts, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, L[-1], n)
    return np.stack([np.interp(t, L, P[:, k]) for k in (0, 1)], -1)


def claw(name, spine, edge, half, grind, swedge, fuller, n=130, energy=False, sharp=False):
    """Lamina curva: cada secao liga o dorso (lado convexo) ao fio (lado concavo).
    fuller = (u0, u1, a, b, profundidade); energy = o fundo do canal vira uma linha de energia."""
    f = resample if sharp else curve
    S, E = f(spine, n), f(edge, n)
    tags = ["blade_spine", "blade_flat", "blade_flat", "blade_fuller", "energy" if energy else "blade_fuller", "blade_fuller", "blade_flat", "blade_grind", "blade_edge"]
    verts, faces, ft = [], [], []; m = 9; w2 = 18
    for i in range(n):
        u = i / (n - 1); w = np.linalg.norm(E[i] - S[i]); d = (E[i] - S[i]) / max(w, 1e-6)
        h = half * min(1, .07 + 3.6 * (1 - u)); sw = interp(swedge, u); gr = interp(grind, u); hs = h * (1 - .86 * sw)
        cs = (.05 + .34 * sw) * min(w, 1.5); g = w * gr
        fu0, fu1, fa, fb, fd = fuller; k = sstep(fu0, fu0 + .07, u) * (1 - sstep(fu1 - .09, fu1, u))
        a, b = max(w * fa, cs + .02), w * fb; b = max(min(b, g - .02), a + .04); mid = b - a; dd = h * (1 - fd * k)
        plunge = 1 - gr; he = .03 if plunge > .02 else h; em = max(w - .085, g + .005)
        c0, c1 = (.36, .64) if energy else (.24, .76)
        pts = [(0, hs * .55), (cs, h), (a, h), (a + mid * c0, dd), (a + mid * c1, dd), (b, h), (max(g, b + .01), h), (em, he), (w, .004 if plunge > .02 else h * .9)]
        pts = [(min(x, w * (.3 + .7 * j / 8)) if w < .3 else x, z) for j, (x, z) in enumerate(pts)]      # na ponta tudo cabe na largura
        q = [S[i] + d * x for x, _ in pts]
        verts += [(*p, z) for p, (_, z) in zip(q, pts)] + [(*p, -z) for p, (_, z) in zip(q, pts)]
    tags = ["blade_spine", "blade_flat", "blade_fuller", "energy" if energy else "blade_fuller", "blade_fuller", "blade_flat", "blade_grind", "blade_edge"]
    for i in range(n - 1):
        A, B = i * w2, (i + 1) * w2; u = i / (n - 1)
        for j in range(m - 1):
            t = tags[j]
            if t == "energy" and not (fuller[0] + .03 < u < fuller[1] - .04): t = "blade_fuller"
            if t == "blade_fuller" and not (fuller[0] < u < fuller[1]): t = "blade_flat"
            faces.append((A + j, A + j + 1, B + j + 1, B + j)); ft.append(t)
            faces.append((A + m + j, B + m + j, B + m + j + 1, A + m + j + 1)); ft.append(t)
        faces.append((A, B, B + m, A + m)); ft.append("blade_spine")
        faces.append((A + m - 1, A + w2 - 1, B + w2 - 1, B + m - 1)); ft.append("blade_edge")
    for i in (0, (n - 1) * w2):
        for j in range(m - 1): faces.append((i + j, i + m + j, i + m + j + 1, i + j + 1)); ft.append("blade_spine")
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in verts], [], faces)
    ob = link(bpy.data.objects.new(name, me)); slots = []
    for t in dict.fromkeys(ft): ob.data.materials.append(zone(t)); slots.append(t)
    for p, t in zip(me.polygons, ft): p.material_index = slots.index(t)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return ob


def both(make):
    """Peca nos dois lados: make() gera a do lado +Z; a outra e o espelho."""
    out = []
    for s in (1, -1):
        for o in make():
            if s < 0: o.data.transform(Matrix.Scale(-1, 4, (0, 0, 1))); o.data.flip_normals()
            out.append(o)
    return out


def shape(front, back, n=70):
    """Contorno fechado: frente (concava, +X) descendo e costas subindo."""
    return [tuple(p) for p in curve(front, n)] + [tuple(p) for p in curve(back, n)[::-1]]


def inset(front, back, d, y0, y1, n=70):
    f, b = curve(front, n), curve(back, n)
    f = f[(f[:, 1] > y0) & (f[:, 1] < y1)]; b = b[(b[:, 1] > y0) & (b[:, 1] < y1)]
    return [(x - d, y) for x, y in f] + [(x + d, y) for x, y in b[::-1]]


RING = 1.36                          # raio interno do anel; o dedo mais largo tem 1,21 na diagonal


def karambit():
    front = [(-.62, 1.50), (-1.00, 1.98), (-1.22, 2.9), (-1.02, 3.92), (-1.24, 4.9), (-1.04, 5.88), (-1.26, 6.8), (-1.02, 7.72), (-.74, 8.3)]
    back = [(-1.70, .72), (-2.42, 1.55), (-2.98, 2.9), (-3.30, 4.6), (-3.40, 6.2), (-3.28, 7.6), (-3.18, 8.3)]
    b = claw("blade", spine=[(-3.18, 8.05), (-3.10, 9.5), (-2.62, 11.2), (-1.52, 12.9), (.18, 14.2), (2.25, 14.72), (4.25, 14.18)],
             edge=[(-.80, 8.05), (-.58, 9.2), (-.08, 10.4), (.80, 11.6), (1.92, 12.62), (3.10, 13.42), (4.26, 14.16)],
             half=.20, grind=[(0, 1), (.07, 1), (.16, .56), (.6, .52), (1, .5)], swedge=[(0, 0), (.50, 0), (.64, .8), (.88, .95), (1, .95)],
             fuller=(.12, .56, .14, .36, .42))
    tang = plate("tang", [shape(front, back)], -.165, .165, .02, "tang", 1)
    jim = []                                            # serrilhado para o polegar, no dorso
    for i in range(7):
        y = 6.35 + i * .27; x = interp([(p[1], p[0]) for p in back], y)
        jim.append(plate("j", [[(x - .05, y - .07), (x + .4, y - .07), (x + .4, y + .07), (x - .05, y + .07)]], -.165, .165, .03, "tang", 1))
    blade_o = join("blade", [b, tang] + jim)

    ring = plate("ring", [circle(0, 0, 1.88, 72), circle(0, 0, RING, 64)], -.30, .30, .13, "handle", 4)
    neck = both(lambda: [plate("neck", [inset(front, back, .06, .78, 2.55)], .12, .46, .10, "handle", 3)])
    bol = both(lambda: [plate("bol", [inset(front, back, .02, 7.35, 8.22)], .12, .52, .12, "handle", 3)])
    guard_o = join("guard", [ring] + neck + bol)

    liner = both(lambda: [plate("liner", [inset(front, back, .015, 2.40, 7.50)], .15, .245, .02, "spacer", 1)])
    def scales():
        """Talas em tres almofadas: os sulcos entre elas acompanham os dedos."""
        out = []
        for y0, y1 in ((2.46, 3.86), (3.98, 5.82), (5.94, 7.40)):
            out.append(plate("scale", [inset(front, back, .05, y0, y1)], .235, .66, .17, "grip", 4))
        out.append(plate("bed", [inset(front, back, .14, 2.46, 7.40)], .235, .50, .04, "grip", 1))
        return out
    pins = []
    for x, y in ((-2.10, 3.05), (-2.28, 4.9), (-2.25, 6.75)):
        for s in (1, -1): pins += screw(x, y, .645, .23, s, "pin")
    grip_o = join("grip", both(scales) + liner + pins)
    return [blade_o, guard_o, grip_o]


# ---------------------------------------------------------------- eclipse
def strip(name, pts, r, z0, z1, mat, bevel=.02):
    """Faixa fina que segue uma linha."""
    P = np.array(pts, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.stack([-T[:, 1], T[:, 0]], -1)
    k = np.minimum(1, np.minimum(np.arange(len(P)), np.arange(len(P))[::-1]) / 3 + .15)[:, None] * r
    return plate(name, [[tuple(p) for p in P + N * k] + [tuple(p) for p in (P - N * k)[::-1]]], z0, z1, bevel, mat, 1)


def eclipse():
    front = [(-.55, 1.50), (-1.00, 2.0), (-1.18, 3.0), (-1.00, 3.95), (-1.20, 4.95), (-1.00, 5.92), (-1.20, 6.8), (-.95, 7.7), (-.45, 8.35)]
    back = [(-1.95, .75), (-2.60, 1.6), (-3.05, 3.0), (-3.28, 4.6), (-3.34, 6.2), (-3.42, 7.5), (-3.62, 8.35)]
    SP = [(-3.45, 7.9), (-4.35, 8.75), (-3.42, 9.55), (-3.15, 11.0), (-2.25, 12.9), (-.65, 14.7), (1.55, 16.0), (4.75, 16.85)]
    ED = [(-.62, 7.9), (-.12, 8.85), (-.52, 9.35), (-.30, 10.6), (.35, 12.0), (1.45, 13.5), (2.95, 15.1), (4.77, 16.83)]
    b = claw("blade", sharp=True, spine=SP, edge=ED, half=.235, grind=[(0, 1), (.08, 1), (.15, .60), (.6, .56), (1, .52)], swedge=[(0, .2), (.12, .7), (.2, .55), (.45, .85), (1, .95)],
             fuller=(.10, .90, .16, .50, .50), energy=True, n=170)
    tang = plate("tang", [shape(front, back)], -.19, .19, .02, "tang", 1)
    blade_o = join("blade", [b, tang])

    # anel em lua crescente: o circulo de fora e deslocado para longe dos dedos
    crescent = plate("ring", [circle(-.30, -.26, 2.16, 80), circle(0, 0, RING + .13, 64)], -.32, .32, .12, "handle", 4)
    lining = plate("lining", [circle(0, 0, RING + .16, 64), circle(0, 0, RING, 64)], -.38, .38, .05, "silver", 3)
    arc = [(-.14 + 1.90 * math.cos(a), -.12 + 1.90 * math.sin(a)) for a in np.linspace(math.radians(292), math.radians(152), 40)]
    ring_e = both(lambda: [strip("re", arc, .075, .20, .345, "energy")])
    neck = both(lambda: [plate("neck", [inset(front, back, .05, .85, 2.45)], .12, .50, .12, "handle", 3)])
    guard_o = join("guard", [crescent, lining] + ring_e + neck)

    mid = [(p[0] + q[0]) / 2 for p, q in zip(curve(front, 60), curve(back, 60))]; my = [(p[1] + q[1]) / 2 for p, q in zip(curve(front, 60), curve(back, 60))]
    # caminho da energia, do anel ate a ponta: usado na textura de brilho e nos efeitos
    S, E = resample(SP, 60), resample(ED, 60); C = S + (E - S) * .33
    path = [p for p in arc] + [(x, y) for x, y in zip(mid, my) if 2.3 < y < 7.9] + [tuple(p) for p in C[4:]]
    os.makedirs(CACHE, exist_ok=True); np.save(os.path.join(CACHE, "eclipse_path.npy"), resample(path, 160))
    def plates():
        """Placas em V sobre um leito escuro, com a linha de energia no centro."""
        out = [plate("bed", [inset(front, back, .12, 2.35, 7.95)], .17, .44, .05, "grip", 1)]
        F = [(p[1], p[0]) for p in curve(front, 60)]; B = [(p[1], p[0]) for p in curve(back, 60)]
        for i in range(4):
            y0 = 2.50 + i * 1.34; y1 = y0 + 1.16
            for side in (0, 1):
                def pt(y, t):
                    f, k = interp(F, y), interp(B, y); c = (f + k) / 2; e = (f - .05) if side == 0 else (k + .05)
                    return (c + (e - c) * t, y)
                n = 8; lo = [pt(y0 + .42 * (1 - t), .16 + .84 * t) for t in np.linspace(0, 1, n)]; hi = [pt(y1 + .42 * (1 - t), .16 + .84 * t) for t in np.linspace(0, 1, n)]
                rim = [pt(y, 1) for y in np.linspace(y0, y1, 10)][1:-1]
                out.append(plate("armor", [lo + rim + hi[::-1]], .36, .66, .10, "handle", 3))
        out.append(strip("he", [(x, y) for x, y in zip(mid, my) if 2.3 < y < 7.9], .085, .30, .505, "energy"))
        return out
    trim = both(lambda: [plate("trim", [inset(front, back, .0, 7.86, 8.32)], .16, .56, .10, "silver", 3), plate("trim2", [inset(front, back, .02, 2.16, 2.42)], .16, .57, .08, "silver", 3)])
    bol = both(lambda: [plate("bol", [inset(front, back, .06, 8.2, 8.36)], .16, .40, .06, "handle", 2)])
    grip_o = join("grip", both(plates) + trim + bol)
    return [blade_o, guard_o, grip_o]

# ---------------------------------------------------------------- UV, OBJ e mapas
DENSITY = {"blade_flat": 1.5, "blade_grind": 1.5, "blade_fuller": 1.5, "blade_spine": 1.1, "blade_edge": 1.1, "handle": 1.15, "spacer": .55, "recess": .35, "tang": .7, "grip": .8, "energy": .8}


def finish(kid, objs):
    for o in objs:
        me = o.data
        for p in me.polygons: p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(24))
        if not me.uv_layers: me.uv_layers.new(name="uv")
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.quads_convert_to_tris(quad_method="BEAUTY", ngon_method="BEAUTY")
    bpy.ops.uv.smart_project(angle_limit=math.radians(38), island_margin=0.0, area_weight=0.3, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in objs:                         # mais texels para a lamina
        me = o.data; uv = me.uv_layers.active.data
        # ilhas pertencem a um so grupo de densidade: escala por face funciona porque separamos zonas
        bm = bmesh.new(); bm.from_mesh(me); ul = bm.loops.layers.uv.active; bm.faces.ensure_lookup_table()
        seen = set()
        for f in bm.faces:
            if f.index in seen: continue
            stack, isl = [f], []
            seen.add(f.index)
            while stack:
                q = stack.pop(); isl.append(q)
                for lp in q.loops:
                    for l2 in lp.edge.link_loops:
                        if l2.face.index in seen: continue
                        if (l2.link_loop_next[ul].uv - lp[ul].uv).length < 1e-6 and (l2[ul].uv - lp.link_loop_next[ul].uv).length < 1e-6:
                            seen.add(l2.face.index); stack.append(l2.face)
            area = {}
            for q in isl:
                nm = me.materials[q.material_index].name; area[nm] = area.get(nm, 0) + q.calc_area()
            k = DENSITY.get(max(area, key=area.get), 1.0)
            for q in isl:
                for lp in q.loops: lp[ul].uv = lp[ul].uv * k
        bm.to_mesh(me); bm.free()
    for o in objs: o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="ADD", margin=0.0022, shape_method="CONCAVE" if len(objs) < 9 else "AABB")
    bpy.ops.object.mode_set(mode="OBJECT")

    d = os.path.join(ASSETS, "knives", kid); os.makedirs(d, exist_ok=True); os.makedirs(CACHE, exist_ok=True)
    export(os.path.join(d, "model.obj"), objs)
    raster(kid, objs)
    bake(kid, objs)


def export(path, objs):
    out = ["# Butterfly Knife mod - modelo original, unidades em cm"]
    vo = to = no = 1
    tris = 0
    for o in objs:
        me = o.data; uv = me.uv_layers.active.data; cn = me.corner_normals
        out.append("o " + o.name)
        vs = {}; ts = {}; ns = {}; fl = []
        V, T, N = [], [], []
        for p in me.polygons:
            ref = []
            for li in p.loop_indices:
                c = me.vertices[me.loops[li].vertex_index].co; t = uv[li].uv; n = cn[li].vector
                kv = ("%.4f %.4f %.4f" % tuple(c)); kt = ("%.5f %.5f" % tuple(t)); kn = ("%.3f %.3f %.3f" % tuple(n))
                if kv not in vs: vs[kv] = vo + len(V); V.append("v " + kv)
                if kt not in ts: ts[kt] = to + len(T); T.append("vt " + kt)
                if kn not in ns: ns[kn] = no + len(N); N.append("vn " + kn)
                ref.append("%d/%d/%d" % (vs[kv], ts[kt], ns[kn]))
            for i in range(1, len(ref) - 1):
                fl.append("f %s %s %s" % (ref[0], ref[i], ref[i+1])); tris += 1
        out += V + T + N + fl
        vo += len(V); to += len(T); no += len(N)
    open(path, "w").write("\n".join(out) + "\n")
    print("OBJ", path, "triangulos:", tris)


def raster(kid, objs):
    """Rasteriza posicao/normal/zona no espaco UV e dilata as bordas."""
    P = np.zeros((SIZE, SIZE, 3), np.float32); Nn = np.zeros((SIZE, SIZE, 3), np.float32)
    Z = np.full((SIZE, SIZE), 255, np.uint8); part = np.full((SIZE, SIZE), 255, np.uint8)
    for oi, o in enumerate(objs):
        me = o.data; uv = me.uv_layers.active.data; cn = me.corner_normals
        for p in me.polygons:
            li = list(p.loop_indices); zi = ZONES[me.materials[p.material_index].name]
            for k in range(1, len(li) - 1):
                L = (li[0], li[k], li[k+1])
                t = np.array([[uv[i].uv[0] * SIZE - .5, (1 - uv[i].uv[1]) * SIZE - .5] for i in L])
                c = np.array([me.vertices[me.loops[i].vertex_index].co for i in L]); n = np.array([cn[i].vector for i in L])
                x0, y0 = np.floor(t.min(0) - 1).astype(int); x1, y1 = np.ceil(t.max(0) + 1).astype(int)
                x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, SIZE - 1), min(y1, SIZE - 1)
                den = (t[1][1]-t[2][1])*(t[0][0]-t[2][0]) + (t[2][0]-t[1][0])*(t[0][1]-t[2][1])
                if abs(den) < 1e-9 or x1 < x0 or y1 < y0: continue
                X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
                a = ((t[1][1]-t[2][1])*(X-t[2][0]) + (t[2][0]-t[1][0])*(Y-t[2][1])) / den
                b = ((t[2][1]-t[0][1])*(X-t[2][0]) + (t[0][0]-t[2][0])*(Y-t[2][1])) / den
                g = 1 - a - b; m = (a >= -1e-4) & (b >= -1e-4) & (g >= -1e-4)
                if not m.any(): continue
                w = np.stack([a, b, g], -1)[m]
                yy, xx = Y[m], X[m]
                P[yy, xx] = w @ c; Nn[yy, xx] = w @ n; Z[yy, xx] = zi; part[yy, xx] = oi
    used = (Z != 255).mean()
    for _ in range(7):
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            src = np.roll(Z, (dy, dx), (0, 1)); m = (Z == 255) & (src != 255)
            Z[m] = src[m]
            for A in (P, Nn, part): A[m] = np.roll(A, (dy, dx), (0, 1))[m]
    np.savez(os.path.join(CACHE, kid + "_maps.npz"), P=P, N=Nn, Z=Z, part=part, zones=np.array(sorted(ZONES, key=ZONES.get)), parts=np.array([o.name for o in objs]))
    print("UV", kid, "aproveitamento: %.1f%%" % (used * 100))


def bake(kid, objs):
    """AO e mascara de arestas (diferenca entre normal chanfrada e normal real)."""
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "CUDA"; pr.get_devices()
        for dv in pr.devices: dv.use = dv.type == "CUDA"
        sc.cycles.device = "GPU"
    except Exception as ex:
        print("sem GPU:", ex)
    sc.cycles.use_denoising = False
    if sc.world is None: sc.world = bpy.data.worlds.new("w")
    sc.world.light_settings.distance = 1.6
    res = {}
    for kind, samples in (("ao", 48), ("edge", 24)):
        img = bpy.data.images.new(kind, SIZE, SIZE, float_buffer=True, is_data=True)
        for name in ZONES:
            m = bpy.data.materials[name]; m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
            if kind == "ao":
                ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = 1.4
                nt.links.new(ao.outputs["AO"], em.inputs[0])
            else:
                bv = nt.nodes.new("ShaderNodeBevel"); bv.samples = 6; bv.inputs["Radius"].default_value = .07
                ge = nt.nodes.new("ShaderNodeNewGeometry"); dt = nt.nodes.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"
                nt.links.new(bv.outputs[0], dt.inputs[0]); nt.links.new(ge.outputs["Normal"], dt.inputs[1])
                nt.links.new(dt.outputs["Value"], em.inputs[0])
            nt.links.new(em.outputs[0], out.inputs[0])
            ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = img; nt.nodes.active = ti
        sc.cycles.samples = samples
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs: o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.bake(type="EMIT", margin=8, use_clear=True)
        a = np.empty(SIZE * SIZE * 4, np.float32); img.pixels.foreach_get(a)
        res[kind] = a.reshape(SIZE, SIZE, 4)[::-1, :, 0].copy()
    np.savez(os.path.join(CACHE, kid + "_bake.npz"), **res)
    print("BAKE", kid, {k: (float(v.min()), float(v.max())) for k, v in res.items()})


# ---------------------------------------------------------------- braco
class ArmMesh:
    """Caixas chanfradas cujas faces mostram retangulos da skin (em pixels, 64x64)."""
    def __init__(self): self.groups = {}

    def box(self, group, lo, hi, uv, bev):
        """uv: dict face -> (u0,v0,u1,v1, giro) ; faces: +x -x +y -y +z -z"""
        g = self.groups.setdefault(group, [])
        lo, hi = np.array(lo, float), np.array(hi, float); c, h = (lo + hi) / 2, (hi - lo) / 2
        bev = min(bev, h.min() * .8); inn = h - bev
        F = {}
        for ax in range(3):
            for s in (1, -1):
                key = ("+" if s > 0 else "-") + "xyz"[ax]
                n = np.zeros(3); n[ax] = s
                # eixos u (direita) e v (baixo) vistos de fora
                U, W = {"+x": ((0, 0, -1), (0, -1, 0)), "-x": ((0, 0, 1), (0, -1, 0)), "+y": ((1, 0, 0), (0, 0, 1)),
                        "-y": ((1, 0, 0), (0, 0, -1)), "+z": ((1, 0, 0), (0, -1, 0)), "-z": ((-1, 0, 0), (0, -1, 0))}[key]
                U, W = np.array(U, float), np.array(W, float)
                F[key] = (n, U, W)
        def uvat(key, p):
            n, U, W = F[key]; r = uv[key]; d = p - c
            a = np.dot(d, U) / np.dot(np.abs(U), h) * .5 + .5; b = np.dot(d, W) / np.dot(np.abs(W), h) * .5 + .5
            for _ in range(r[4] if len(r) > 4 else 0): a, b = b, 1 - a
            a, b = min(max(a, .004), .996), min(max(b, .004), .996)
            return (r[0] + (r[2] - r[0]) * a) / 64, 1 - (r[1] + (r[3] - r[1]) * b) / 64
        def quad(pts, nrm, key):
            pts = [np.array(p) for p in pts]
            fn = np.cross(pts[1] - pts[0], pts[2] - pts[0])
            if np.dot(fn, sum(np.array(n) for n in nrm)) < 0: pts, nrm = pts[::-1], nrm[::-1]
            idx = [(0, 1, 2), (0, 2, 3)] if len(pts) == 4 else [(0, 1, 2)]
            for t in idx: g.append([(pts[i] , nrm[i], uvat(key, pts[i])) for i in t])
        SEG = 3
        for key, (n, U, W) in F.items():
            hu, hw = np.abs(U) @ inn, np.abs(W) @ inn; hn = np.abs(n) @ h
            q = [c + n * hn + U * a * hu + W * b * hw for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            quad(q, [n] * 4, key)
        ks = list(F)
        def arc(n1, n2, t): return n1 * math.cos(t * math.pi / 2) + n2 * math.sin(t * math.pi / 2)
        for i in range(6):                       # arestas arredondadas
            for j in range(i + 1, 6):
                n1, n2 = F[ks[i]][0], F[ks[j]][0]
                if abs(np.dot(n1, n2)) > .5: continue
                ax = np.abs(np.cross(n1, n2)); base = c + n1 * (np.abs(n1) @ inn) + n2 * (np.abs(n2) @ inn); L = ax @ inn
                for k in range(SEG):
                    a, b = arc(n1, n2, k / SEG), arc(n1, n2, (k + 1) / SEG)
                    key = ks[i] if (k + .5) / SEG < .5 else ks[j]
                    quad([base + a * bev - ax * L, base + b * bev - ax * L, base + b * bev + ax * L, base + a * bev + ax * L], [a, b, b, a], key)
        for sx in (1, -1):                       # cantos (oitavo de esfera)
            for sy in (1, -1):
                for sz in (1, -1):
                    s = np.array((sx, sy, sz), float); ctr = c + s * inn
                    A, B, C = np.diag(s)
                    grid = {}
                    for i in range(SEG + 1):
                        for j in range(SEG + 1 - i):
                            v = A * i + B * j + C * (SEG - i - j); grid[i, j] = v / np.linalg.norm(v)
                    for i in range(SEG):
                        for j in range(SEG - i):
                            tris = [((i, j), (i + 1, j), (i, j + 1))]
                            if i + j < SEG - 1: tris.append(((i + 1, j), (i + 1, j + 1), (i, j + 1)))
                            for t in tris:
                                ns = [grid[q] for q in t]; m = np.abs(sum(ns)); ax = int(np.argmax(m))
                                key = ("+" if s[ax] > 0 else "-") + "xyz"[ax]
                                quad([ctr + nn * bev for nn in ns], ns, key)

    def write(self, path):
        out = ["# braco blocado com dedos; UV aponta para a skin do jogador"]; i = 1
        for name, tris in self.groups.items():
            out.append("o " + name); f = []
            for t in tris:
                for p, n, uv in t:
                    out.append("v %.4f %.4f %.4f" % tuple(p)); out.append("vt %.6f %.6f" % uv); out.append("vn %.4f %.4f %.4f" % tuple(n))
                f.append("f %d/%d/%d %d/%d/%d %d/%d/%d" % (i, i, i, i+1, i+1, i+1, i+2, i+2, i+2)); i += 3
            out += f
        os.makedirs(os.path.dirname(path), exist_ok=True); open(path, "w").write("\n".join(out) + "\n")
        print("BRACO", path, sum(len(t) for t in self.groups.values()), "triangulos")


def arm(slim):
    """Espaco da mao: punho em torno do eixo Y (cabo da faca), costas da mao em +X, antebraco sai para +Z."""
    A = ArmMesh(); fw = 3 if slim else 4        # largura da face da frente em pixels
    OUT = (40, 44); FR = (44, 44 + fw); IN = (44 + fw, 48 + fw); BK = (48 + fw, 48 + 2 * fw)
    # antebraco apontando para +Z local a partir do pulso; braco pendurado -> deitado: frente vira +Y
    hx = (2.5 if slim else 3.05); hy = 3.05; L = 34.0
    v0, v1 = 20.0, 31.0                          # ombro .. pulso
    def fore(group, g, dv):
        # em cada face: u atravessa o braco, v vai do ombro (+Z) ao pulso (-Z)
        A.box(group, (-hx - g, -hy - g, 0 - g * .2), (hx + g, hy + g, L), {
            "+y": (FR[0], v0 + dv, FR[1], v1 + dv, 2), "-y": (BK[0], v0 + dv, BK[1], v1 + dv, 0),
            "+x": (OUT[0], v0 + dv, OUT[1], v1 + dv, 3), "-x": (IN[0], v0 + dv, IN[1], v1 + dv, 1),
            "+z": (44, 16 + dv, 44 + fw, 20 + dv), "-z": (44 + fw, 16 + dv, 44 + 2 * fw, 20 + dv)}, .55 + g)
    fore("forearm", 0, 0); fore("sleeve", .34, 16)
    # palma: placa atras (+X) do cabo; costas = face externa da skin
    def R(u0, v0_, u1, v1_, r=0): return (u0, v0_, u1, v1_, r)
    o0, f0, i0, b0 = OUT[0], FR[0], IN[0], BK[0]
    A.box("palm", (1.15, -4.0, -2.9), (4.15, 4.0, 4.3), {
        "+x": R(o0, 28, o0 + 4, 32, 3), "-x": R(i0, 28, i0 + 4, 32, 1), "+y": R(f0, 28, f0 + fw, 32, 2), "-y": R(b0, 28, b0 + fw, 32),
        "+z": R(o0, 27, o0 + 4, 28), "-z": R(o0, 31, o0 + 4, 32)}, .75)
    # eminencia do polegar
    A.box("palm", (-.35, .3, 1.55), (3.4, 3.9, 4.5), {
        "+x": R(o0, 28, o0 + 2, 30), **{q: R(f0, 29, f0 + 1, 30) for q in ("-x", "+y", "-y", "+z", "-z")}}, .9)      # mesma cor do polegar: sem recorte na base
    A.box("ta", (-1.2, -1.2, -1.2), (1.2, 1.2, 1.2), {q: R(f0, 29, f0 + 1, 30) for q in ("+x", "-x", "+y", "-y", "+z", "-z")}, 1.0)     # junta arredondada: o polegar gira sem abrir fresta
    ys = [3.02, 1.02, -.98, -2.92]; w = [.99, 1.0, .97, .88]; ln = [1.0, 1.08, 1.02, .84]
    for k, (y, ww, l) in enumerate(zip(ys, w, ln)):
        col = 3 - k                                # coluna de pixel da face externa
        segs = [(3.2 * l, 29), (2.25 * l, 30), (1.7 * l, 31)]
        for s, (length, row) in enumerate(segs):
            t = [.98, .92, .84][s]
            # falange em repouso aponta para -Z a partir do proprio pivo (origem local)
            A.box("f%d%s" % (k, "abc"[s]), (-t, -ww, -length - .35), (t, ww, .55), {
                "+x": R(o0 + col, row, o0 + col + 1, row + 1), "-x": R(i0 + 3 - col, row, i0 + 4 - col, row + 1),
                "+y": R(o0 + col, row, o0 + col + 1, row + 1), "-y": R(o0 + col, row, o0 + col + 1, row + 1),
                "+z": R(o0 + col, row, o0 + col + 1, row + 1), "-z": R(o0 + col, 31, o0 + col + 1, 32)}, .42)
    for s, (length, row) in enumerate(((3.1, 29), (2.5, 31))):
        t = [1.10, .98][s]
        A.box("t" + "ab"[s], (-t, -t, -length - .3), (t, t, .6), {q: R(f0, row, f0 + 1, row + 1) for q in ("+x", "-x", "+y", "-y", "+z", "-z")}, .5)
    A.write(os.path.join(ASSETS, "arm", ("slim" if slim else "classic") + ".obj"))


what = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["butterfly", "bayonet", "arm"]
for w in what:
    if w == "arm": arm(False); arm(True)
    else:
        reset(); finish(w, {"butterfly": butterfly, "bayonet": bayonet, "karambit": karambit, "eclipse": eclipse}[w]())
