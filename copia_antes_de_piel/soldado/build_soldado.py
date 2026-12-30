"""Soldado de operaciones especiales (basado en la lamina de referencia). Mira hacia -Y, metros, Z arriba.
1) blender -b --factory-startup --python build_soldado.py [-- --draft]    -> soldado.blend
2) blender -b soldado.blend --python renders.py -- [--draft] [vistas]      -> renders/
3) blender -b soldado.blend --python esqueleto.py                          -> anade el esqueleto a soldado.blend
4) blender -b soldado.blend --python exportar.py                           -> soldado.glb (malla ligera, esqueleto, texturas horneadas)"""
import bpy, bmesh, sys, os, math
from math import sin, cos, pi, exp, radians
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree

OUT = os.path.dirname(os.path.abspath(__file__))
DRAFT = "--draft" in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
col = bpy.data.collections.new("Soldado")
scene.collection.children.link(col)
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

# ---------------------------------------------------------------- materiales
def srgb(h):
    c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]

MATS = {}
def mat(name, hexc, rough, metal=0, bump=0, scale=200, camo=None, var=.25, ao=.75, dist=.0008):
    """Color procedural en coordenadas de objeto. camo=(tinte, desfase) activa el camuflaje."""
    m = bpy.data.materials.new("SD_"+name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    tc = N.new('ShaderNodeTexCoord')
    def nz(sc, det=5, ro=.6, off=0, dis=0):
        mp = N.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (off, off*1.7, off*.6)
        L(tc.outputs['Object'], mp.inputs['Vector'])
        n = N.new('ShaderNodeTexNoise'); L(mp.outputs[0], n.inputs['Vector'])
        n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = det
        n.inputs['Roughness'].default_value = ro; n.inputs['Distortion'].default_value = dis
        return n.outputs[0]
    def rng(s, a, c, lo=0, hi=1):
        r = N.new('ShaderNodeMapRange'); L(s, r.inputs[0])
        for i, v in enumerate((a, c, lo, hi)): r.inputs[i+1].default_value = v
        return r.outputs[0]
    def mix(f, A, B, mode='MIX'):
        x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = mode
        for v, i in ((f, 0), (A, 6), (B, 7)):
            if hasattr(v, 'links') or isinstance(v, bpy.types.NodeSocket): L(v, x.inputs[i])
            else: x.inputs[i].default_value = v if i == 0 else (*v[:3], 1)
        return x.outputs[2]
    if camo:
        tint, off = camo
        c = mix(rng(nz(8, 8, .68, off, .6), .485, .535), srgb("756E5E"), srgb("504E40"))
        c = mix(rng(nz(13, 8, .70, off+7, .8), .555, .60), c, srgb("302C22"))
        c = mix(rng(nz(17, 8, .72, off+13, .5), .575, .615), c, srgb("938B79"))
        c = mix(rng(nz(60, 6, .75, off+21), .60, .66, 0, .55), c, srgb("26241D"))
        c = mix(1, c, tint, 'MULTIPLY')
    else:
        c = mix(rng(nz(14, 6, .65), .3, .7), [x*(1-var) for x in srgb(hexc)], [min(1, x*(1+var)) for x in srgb(hexc)])
    # suciedad en la parte baja y polvo general
    sx = N.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sx.inputs[0])
    if name not in ("piel", "ojo", "iris", "pupila"):
        c = mix(rng(sx.outputs[2], .55, .03, 0, .45), c, srgb("40372A"))
        c = mix(rng(nz(4, 7, .7, 3), .52, .75, 0, .35), c, srgb("625A4A") if camo else srgb("3A352A"))
    # suciedad en contactos y desgaste en aristas
    a = N.new('ShaderNodeAmbientOcclusion'); a.inputs['Distance'].default_value = .035; a.samples = 8
    c = mix(rng(a.outputs['AO'], .15, .95, ao, 0), c, (.035, .030, .022))
    g = N.new('ShaderNodeNewGeometry')
    if name not in ("piel", "ojo", "iris", "pupila"):
        c = mix(rng(g.outputs['Pointiness'], .52, .60, 0, .30), c, srgb("A39A85") if camo else srgb("6B6557"))
    L(c, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if rough > .75: b.inputs['Specular IOR Level'].default_value = .25
    if bump:
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = dist
        L(nz(scale, 4, .6), bp.inputs['Height'])
        b2 = N.new('ShaderNodeBump'); b2.inputs['Strength'].default_value = bump*.7; b2.inputs['Distance'].default_value = .004
        L(nz(38, 5, .6, 5), b2.inputs['Height']); L(bp.outputs[0], b2.inputs['Normal'])
        L(b2.outputs[0], b.inputs['Normal'])
    m.diffuse_color = (*srgb(hexc), 1)
    MATS[name] = m

mat("tela", "8A8068", .92, bump=.5, scale=900, camo=((1, .98, .92), 0))
mat("cordura", "7C745C", .9, bump=.7, scale=700, camo=((.86, .85, .78), 31))
mat("cinta", "7C745C", .88, bump=.7, scale=900, camo=((1.0, .97, .88), 57))
mat("funda", "857C66", .9, bump=.6, scale=700, camo=((.95, .93, .86), 83))
mat("pintado", "857C66", .6, bump=.2, scale=300, camo=((.95, .95, .88), 105))
mat("oscuro", "23221E", .85, bump=.5, scale=600)
mat("polimero", "1E1F1D", .5, bump=.2, scale=400)
mat("poli_verde", "34342A", .6, bump=.25, scale=400)
mat("guante", "2C2A23", .8, bump=.6, scale=500)
mat("guante_duro", "24231F", .55, bump=.3, scale=300)
mat("malla", "3F3C30", .95, bump=.8, scale=800)
mat("bota", "2B2319", .82, bump=.5, scale=260)
mat("bota_goma", "1F1B16", .8, bump=.4, scale=200)
mat("granada", "3B3E2C", .5, metal=.2, bump=.3, scale=200)
mat("acero", "55585A", .38, metal=.9, bump=.15, scale=200)
mat("laton", "6B675A", .45, metal=.7)
mat("lente", "141C1A", .05, metal=.4, var=.05)
mat("piel", "7A5B4A", .68, bump=.25, scale=700, var=.10, ao=.55, dist=.0004)
mat("pelo", "20160F", .8, var=.3)
mat("ojo", "7E776E", .15, var=.02, ao=.4)
mat("iris", "3A2A1A", .1, var=.1, ao=0)
mat("pupila", "050505", .05, var=0, ao=0)

# ---------------------------------------------------------------- utilidades
def finish(me, name, m, smooth=True, colfn=None):
    me.materials.clear(); me.materials.append(MATS[m])
    if smooth: me.polygons.foreach_set("use_smooth", [True]*len(me.polygons))
    o = bpy.data.objects.new(name, me); col.objects.link(o)
    return o

def from_bm(bm, name, m, **k):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return finish(me, name, m, **k)

def crom(vals, t):
    n = len(vals)-1; x = t*n; i = min(int(x), n-1); f = x-i
    g = lambda j: vals[max(0, min(n, j))]
    a, b, c, d = g(i-1), g(i), g(i+1), g(i+2)
    return [.5*(2*q+(r-p)*f+(2*p-5*q+4*r-s)*f*f+(3*q-p-3*r+s)*f**3)
            for p, q, r, s in zip(a, b, c, d)]

def loft_bm(rows, seg=48, sub=6, power=2.0, disp=None, bm=None, up=Vector((0, -1, 0))):
    """rows: (x,y,z,rx,ry); seccion perpendicular al recorrido."""
    bm = bm or bmesh.new()
    N = (len(rows)-1)*sub
    S = [crom(rows, i/N) for i in range(N+1)]
    rings = []
    for i, s in enumerate(S):
        a = Vector(S[max(0, i-1)][:3]); b = Vector(S[min(N, i+1)][:3])
        T = (b-a).normalized()
        F = (up-T*up.dot(T)).normalized(); R = T.cross(F)
        r = []
        for k in range(seg):
            t = 2*pi*k/seg; c, q = cos(t), sin(t)
            cx = math.copysign(abs(c)**(2/power), c); sy = math.copysign(abs(q)**(2/power), q)
            d = disp(i/N, t) if disp else 0
            r.append(bm.verts.new(Vector(s[:3])+R*cx*(s[3]+d)+F*sy*(s[4]+d)))
        rings.append(r)
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            bm.faces.new((a[k], a[(k+1) % seg], b[(k+1) % seg], b[k]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1])
    return bm

def loft(name, rows, m, **k):
    return from_bm(loft_bm(rows, **k), name, m)

def lathe(name, prof, m, M=Matrix(), seg=48, disp=None):
    bm = bmesh.new(); rings = []
    for r, z in prof:
        if r < 1e-5: rings.append([bm.verts.new((0, 0, z))]); continue
        rings.append([bm.verts.new((r*cos(2*pi*k/seg), r*sin(2*pi*k/seg), z)) for k in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            j = (k+1) % seg
            if len(a) == 1 and len(b) == 1: break
            if len(a) == 1: bm.faces.new((a[0], b[j], b[k]))
            elif len(b) == 1: bm.faces.new((a[k], a[j], b[0]))
            else: bm.faces.new((a[k], a[j], b[j], b[k]))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    return from_bm(bm, name, m)

def box(name, size, M, m, bev=.008, taper=0, puff=0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        if v.co.z < 0: v.co.x *= 1+taper; v.co.y *= 1+taper
        v.co = Vector(a*b for a, b in zip(v.co, size))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=4, profile=.6, affect='EDGES')
    if puff:
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > .02], cuts=7, use_grid_fill=True)
        for v in bm.verts:
            q = [v.co[i]/(size[i]/2) for i in range(3)]
            w = max(0, 1-q[0]**2)*max(0, 1-q[2]**2)
            v.co.y += math.copysign(puff*w, q[1]) if abs(q[1]) > .8 else 0
            v.co.z += .5*puff*noise.noise(v.co*25+Vector((size[0]*99, 0, 0)))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    return from_bm(bm, name, m)

def TR(x, y, z, rx=0, ry=0, rz=0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(radians(rz), 4, 'Z') @ \
        Matrix.Rotation(radians(ry), 4, 'Y') @ Matrix.Rotation(radians(rx), 4, 'X')

def solid(o, th, bev=.0015):
    s = o.modifiers.new("Grosor", 'SOLIDIFY'); s.thickness = th; s.offset = 1
    b = o.modifiers.new("Bisel", 'BEVEL'); b.width = bev; b.segments = 2; b.limit_method = 'ANGLE'
    return o

def bvh_of(*objs):
    V, P = [], []
    for o in objs:
        n = len(V)
        V += [o.matrix_world @ v.co for v in o.data.vertices]
        P += [[n+i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(V, P)

def strap(name, guide, w, m, tree, th=.004, off=.002, closed=False, n=90):
    """Cinta que se apoya en la superficie siguiendo puntos guia."""
    g = [Vector(p) for p in guide]
    if closed: g = g+[g[0]]
    pts, nor = [], []
    for i in range(n+(0 if closed else 1)):
        q = Vector(crom([tuple(p) for p in g], i/n))
        h, nn, _, _ = tree.find_nearest(q)
        pts.append(h); nor.append(nn)
    L = len(pts); ix = (lambda i: i % L) if closed else (lambda i: max(0, min(L-1, i)))
    for _ in range(10):
        pts = [(pts[ix(i-1)]+pts[i]*2+pts[ix(i+1)])/4 for i in range(L)]
        nor = [(nor[ix(i-1)]+nor[i]*2+nor[ix(i+1)]).normalized() for i in range(L)]
    # el alisado puede hundir la cinta: se vuelve a sacar hasta la superficie
    for i in range(L):
        h = tree.ray_cast(pts[i]+nor[i]*.06, -nor[i], .1)[0]
        if h and (h-pts[i]).dot(nor[i]) > 0: pts[i] = h
    bm = bmesh.new(); R = []
    for i in range(L):
        T = (pts[ix(i+1)]-pts[ix(i-1)]).normalized(); W = nor[i].cross(T).normalized()
        R.append([bm.verts.new(pts[i]+nor[i]*off+W*w*(k/4-.5)) for k in range(5)])
    for i in range(L if closed else L-1):
        a, b = R[i], R[ix(i+1)]
        for k in range(4): bm.faces.new((a[k], b[k], b[k+1], a[k+1]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    # normales hacia fuera
    if me.polygons[0].normal.dot(nor[0]) < 0: me.flip_normals()
    return solid(finish(me, name, m), th)

def patch(name, fn, m, tree, nu=24, nv=24, off=.002, th=.004, d=Vector((0, 1, 0))):
    """Panel de tela: fn(u,v)->(x,z) proyectado sobre el cuerpo en la direccion d."""
    bm = bmesh.new(); G = []
    for j in range(nv+1):
        row = []
        for i in range(nu+1):
            x, z = fn(i/nu, j/nv)
            h, n, _, _ = tree.ray_cast(Vector((x, 0, z))-d*.6, d)
            row.append(bm.verts.new(h+n*off) if h else None)
        G.append(row)
    for a, b in zip(G, G[1:]):
        for i in range(nu):
            q = (a[i], a[i+1], b[i+1], b[i])
            if all(q): bm.faces.new(q)
    for _ in range(3): bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if not v.is_boundary], factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if me.polygons[0].normal.dot(d) > 0: me.flip_normals()
    return solid(finish(me, name, m), th)

def button(p, n, r=.011, m="laton"):
    q = Vector(n).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return lathe("Boton", [(0, .006), (r*.6, .0055), (r*.9, .004), (r, .001), (r, -.004), (0, -.004)],
                 m, Matrix.Translation(p) @ q, seg=20)

def remesh(bm, voxel, smooth=4):
    me = bpy.data.meshes.new("t"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("t", me); scene.collection.objects.link(o)
    r = o.modifiers.new("r", 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = voxel
    s = o.modifiers.new("s", 'SMOOTH'); s.iterations = smooth; s.factor = .5
    dg = bpy.context.evaluated_depsgraph_get()
    out = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o)
    return out

def displace(me, fn):
    N = [v.normal.copy() for v in me.vertices]
    for v, n in zip(me.vertices, N): v.co += n*fn(v.co.copy(), n)
    me.update()

def ridge(p):       # pliegue afilado 0..1
    return 1-min(1, abs(noise.noise(p))*2.6)

def fold(ph, k=1.3): return (1-abs(sin(ph)))**k-.33
def smooth01(x): x = max(0, min(1, x)); return x*x*(3-2*x)
def treeof(me): return BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices for p in me.polygons])
def frame(p, n, up=Z):
    """Matriz con -Y local hacia fuera (n) y Z local hacia up."""
    y = -Vector(n).normalized(); x = y.cross(up).normalized(); z = x.cross(y)
    return Matrix.Translation(p) @ Matrix((x, y, z)).transposed().to_4x4()

def tube(name, pts, r, m, seg=12, sub=8, rib=0):
    n = (len(pts)-1)*sub; P = [Vector(crom([tuple(p) for p in pts], i/n)) for i in range(n+1)]
    bm = bmesh.new(); T0 = (P[1]-P[0]).normalized(); U = T0.orthogonal().normalized(); R = []
    for i, p in enumerate(P):
        T = (P[min(n, i+1)]-P[max(0, i-1)]).normalized(); U = (U-T*U.dot(T)).normalized(); W = T.cross(U)
        q = r*(1+rib*(i % 2))
        R.append([bm.verts.new(p+U*q*cos(2*pi*k/seg)+W*q*sin(2*pi*k/seg)) for k in range(seg)])
    for a, b in zip(R, R[1:]):
        for k in range(seg): bm.faces.new((a[k], a[(k+1) % seg], b[(k+1) % seg], b[k]))
    bm.faces.new(R[0]); bm.faces.new(R[-1])
    return from_bm(bm, name, m)

SEED = [0]
def rbox(name, size, M, m, r=.01, bend=0, puff=0, wr=0, res=.007, taper=0):
    """Caja redondeada densa: bend curva alrededor de Z, puff la abomba, wr arrugas."""
    SEED[0] += 1; sd = Vector((SEED[0]*3.7, 0, 0))
    h = [s/2 for s in size]; r = min(r, *[x*.98 for x in h]); bm = bmesh.new(); C = {}
    ks = [max(3, min(44, int(s/res))) for s in size]
    def gr(i):   # mas densidad en las esquinas
        n = ks[i]; inn = [-(h[i]-r)+2*(h[i]-r)*j/n for j in range(n+1)]
        ed = [h[i]-r+r*q for q in (.35, .7, 1)]
        return [-e for e in reversed(ed)]+inn+ed
    g = [gr(i) for i in range(3)]
    def vert(p):
        k = tuple(round(x, 6) for x in p)
        if k in C: return C[k]
        inn = Vector([max(-(h[i]-r), min(h[i]-r, p[i])) for i in range(3)]); d = Vector(p)-inn
        q = inn+d.normalized()*r if d.length > 1e-9 else Vector(p)
        n = d.normalized() if d.length > 1e-9 else Z
        e = [q[i]/h[i] for i in range(3)]
        if puff: q = q+n*puff*(1-e[0]**2 if abs(n.x) < .8 else 1)*(1-e[2]**2 if abs(n.z) < .8 else 1)*(.3 if abs(n.z) > .8 else 1)
        if wr: q = q+n*wr*(ridge(Vector((q.x*14, q.y*14, q.z*26))+sd)-.45+.5*noise.noise(q*30+sd))
        if taper: f = 1+taper*(-e[2]); q = Vector((q.x*f, q.y*f, q.z))
        if bend: q.y += bend*q.x*q.x
        C[k] = bm.verts.new(q); return C[k]
    for ax in range(3):
        a, b = (ax+1) % 3, (ax+2) % 3
        for sg in (-1, 1):
            for i in range(len(g[a])-1):
                for j in range(len(g[b])-1):
                    f = []
                    for u, v in ((i, j), (i+1, j), (i+1, j+1), (i, j+1)):
                        p = [0]*3; p[ax] = sg*h[ax]; p[a] = g[a][u]; p[b] = g[b][v]; f.append(vert(p))
                    if len(set(f)) == 4: bm.faces.new(f if sg > 0 else f[::-1])
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    return from_bm(bm, name, m)

def pillow(name, c, U, V, w, h, d, tree, t, m, rad=.012, cut=None, edge=.008, puff=0, wr=0, res=.005, its=8, off=0):
    """Pieza acolchada cosida sobre la superficie: rejilla U,V proyectada segun d."""
    c, U, V, d = Vector(c), Vector(U).normalized(), Vector(V).normalized(), Vector(d).normalized()
    nu, nv = max(6, int(w/res)), max(6, int(h/res)); SEED[0] += 1; sd = Vector((SEED[0]*5.1, 0, 0))
    def hw(v):
        y = abs(v)*h/2; x = w/2
        k = y-(h/2-rad)
        if k > 0: x -= rad-math.sqrt(max(0, rad*rad-k*k))
        if cut: x = min(x, cut(v))
        return x
    P = []
    for j in range(nv+1):
        v = -1+2*j/nv; row = []
        for i in range(nu+1):
            q = c+U*(-1+2*i/nu)*hw(v)+V*v*h/2
            k = tree.ray_cast(q-d*.3, d, .55)[0]
            row.append(k)
        P.append(row)
    dep = [[(k-c).dot(d) if k else None for k in r] for r in P]
    ok = [x for r in dep for x in r if x is not None]; av = sorted(ok)[len(ok)//2]
    dep = [[av if x is None or abs(x-av) > .11 else x for x in r] for r in dep]
    for _ in range(its):
        dep = [[(dep[j][i]*2+dep[max(0, j-1)][i]+dep[min(nv, j+1)][i]+dep[j][max(0, i-1)]+dep[j][min(nu, i+1)])/6 for i in range(nu+1)] for j in range(nv+1)]
    Q = [[c+U*(-1+2*i/nu)*hw(-1+2*j/nv)+V*(-1+2*j/nv)*h/2+d*dep[j][i] for i in range(nu+1)] for j in range(nv+1)]
    bm = bmesh.new(); R = []
    for j in range(nv+1):
        v = -1+2*j/nv; row = []
        for i in range(nu+1):
            u = -1+2*i/nu
            n = (Q[j][min(nu, i+1)]-Q[j][max(0, i-1)]).cross(Q[min(nv, j+1)][i]-Q[max(0, j-1)][i])
            n = n.normalized() if n.length > 1e-9 else -d
            if n.dot(d) > 0: n = -n
            e = min((1-abs(u))*hw(v), (1-abs(v))*h/2)/edge
            k = math.sqrt(max(0, 1-(1-min(1, e))**2))
            o = off-.004+(t+.004)*k+puff*(1-u*u)*(1-v*v)
            if wr: o += wr*k*(ridge(Vector((Q[j][i].x*13, Q[j][i].y*13, Q[j][i].z*22))+sd)-.45)
            row.append(bm.verts.new(Q[j][i]+n*o))
        R.append(row)
    fs = []
    for a, b in zip(R, R[1:]):
        for i in range(nu): fs.append(bm.faces.new((a[i], a[i+1], b[i+1], b[i])))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if sum(p.normal.dot(d) for p in me.polygons) > 0: me.flip_normals()
    return finish(me, name, m)

def web(name, rays, tree, w=.025, m="cinta", pitch=.038, bulge=.0035, th=.0022, off=.001, up=Z, closed=False, its=6):
    """Cinta MOLLE: abombada entre costuras. rays: lista (origen, direccion)."""
    P, D = [], []
    for o, d in rays:
        h = tree.ray_cast(o, d)[0]
        if h: P.append(h); D.append(-Vector(d))
    L = len(P); ix = (lambda i: i % L) if closed else (lambda i: max(0, min(L-1, i)))
    if L < 4: return
    for _ in range(its): P = [(P[ix(i-1)]+P[i]*2+P[ix(i+1)])/4 for i in range(L)]
    bm = bmesh.new(); R = []; s = 0
    for i in range(L):
        if i: s += (P[i]-P[i-1]).length
        T = (P[ix(i+1)]-P[ix(i-1)]).normalized(); n = up.cross(T).normalized()
        if n.dot(D[i]) < 0: n = -n
        b = off+bulge*abs(sin(pi*s/pitch))**.6
        R.append([bm.verts.new(P[i]+n*b+up*w*(k/3-.5)) for k in range(4)])
    for i in range(L if closed else L-1):
        a, b = R[i], R[ix(i+1)]
        for k in range(3): bm.faces.new((a[k], b[k], b[k+1], a[k+1]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if me.polygons[0].normal.dot(D[0]) < 0: me.flip_normals()
    return solid(finish(me, name, m), th, .0006)

def webs_on(o, M, w, zs, **k):
    """Filas MOLLE en la cara -Y local de una pieza."""
    t = treeof(o.data); q = M.to_3x3(); n = max(12, int(w/.0045))
    for z in zs: web("Molle", [(M @ Vector((w*(i/n-.5), -.3, z)), q @ Y) for i in range(n+1)], t, up=q @ Z, **k)

def buckle(M, w=.030, h=.034, m="polimero"):
    rbox("Hebilla", (w, .009, h), M, m, .003, res=.02)
    rbox("Hebilla_diente", (w*.5, .012, h*.45), M @ TR(0, 0, h*.12), m, .002, res=.02)

def carabiner(M, a=.017, b=.032):
    pts = [M @ Vector((a*cos(t)*(1+.25*sin(t)), 0, b*sin(t))) for t in [2*pi*i/20 for i in range(21)]]
    tube("Mosqueton", pts, .0033, "acero", seg=10, sub=4)

VX = .0085 if DRAFT else .0045
# ---------------------------------------------------------------- camisa de combate
SH, EL, WR = (.175, .005, 1.475), (.300, .024, 1.225), (.338, -.062, .985)
bm = loft_bm([(0, 0, 1.00, .150, .112), (0, 0, 1.06, .157, .115), (0, 0, 1.12, .155, .113), (0, 0, 1.20, .163, .118),
              (0, .002, 1.34, .182, .127), (0, .005, 1.43, .180, .122), (0, .010, 1.50, .135, .100),
              (0, .012, 1.54, .080, .075), (0, .010, 1.560, .066, .066)], seg=72, sub=8, power=2.25)
for s in (1, -1):
    loft_bm([(s*.10, .008, 1.455, .055, .055), (s*.155, .006, 1.458, .060, .068), (s*.200, .008, 1.415, .061, .067),
             (s*.254, .015, 1.335, .053, .058), (s*EL[0], EL[1], EL[2], .047, .051), (s*.320, -.008, 1.12, .048, .050),
             (s*.332, -.044, 1.03, .041, .042), (s*WR[0], WR[1], WR[2], .038, .040)], seg=48, sub=8, bm=bm)
shirt = remesh(bm, VX, 5)
def shirt_folds(p, n):
    ax = abs(p.x); s = 1 if p.x > 0 else -1
    if ax > .205 or (ax > .19 and p.z < 1.35):
        cx = EL[0]+(p.z-EL[2])*(-.42 if p.z > EL[2] else -.17); cy = .02 if p.z > EL[2] else .02+(p.z-EL[2])*.33
        a = math.atan2(p.y-cy, ax-cx)
        el = exp(-((p.z-1.225)/.075)**2); wr = exp(-((p.z-1.045)/.05)**2); up = exp(-((p.z-1.34)/.05)**2)
        nn = noise.noise(Vector((p.x*8, p.y*8, p.z*6+s*3)))
        ph = p.z*88+1.5*sin(a-1.0)+3.2*nn
        mask = smooth01(.55+1.5*noise.noise(Vector((p.x*11+s*9, p.y*11, p.z*9))))
        return (.0045+.0095*el+.007*wr+.0045*up)*fold(ph)*(.25+.75*mask)+.0028*(ridge(Vector((p.x*20, p.y*20, p.z*34+a)))-.45)
    tr = Vector((p.x*9*s+p.z*10, p.y*9, p.z*12))
    return .007*(ridge(tr)-.45)*(.5+.8*exp(-((ax-.18)/.05)**2))
displace(shirt, shirt_folds)
shirt_o = finish(shirt, "Camisa", "tela"); CT = treeof(shirt)
for s in (1, -1):
    dv = Vector((-s, 0, -.12)).normalized()
    # bolsillo de hombro con velcro e insignia
    c = Vector((s*.246, .010, 1.375)); V = Vector((-s*.50, 0, .87)).normalized(); dd = Vector((-s*.87, 0, -.50)).normalized()
    pillow("Bolsillo_brazo", c, Y, V, .105, .125, dd, CT, .007, "tela", wr=.003)
    pillow("Tapa_brazo", c+V*.045, Y, V, .110, .042, dd, CT, .011, "cordura", rad=.006)
    pillow("Velcro_brazo", c-V*.020, Y, V, .075, .050, dd, CT, .0095, "oscuro" if s < 0 else "poli_verde", rad=.004, edge=.002)
    # codera
    a, b = Vector((s*EL[0], EL[1], EL[2])), Vector((s*.340, -.006, 1.12))
    pillow("Codera", (s*.306, .05, 1.195), X, (0, .15, 1), .085, .135, (0, -1, 0), CT, .007, "cordura", rad=.035, wr=.002)
    # puno ajustado
    a = Vector((s*.332, -.044, 1.03)); b = Vector((s*WR[0], WR[1], WR[2])); d = (b-a).normalized()
    loft("Puno", [(*(b-d*.035), .040, .041), (*(b-d*.032), .0455, .0465), (*b, .043, .044), (*(b+d*.012), .037, .038)], "cordura", seg=40, sub=4)
# cuello alto
loft("Cuello_camisa", [(0, .010, 1.505, .090, .084), (0, .010, 1.535, .076, .075), (0, .008, 1.562, .070, .071), (0, .008, 1.566, .064, .065)], "tela", seg=56,
     disp=lambda u, t: .004*(ridge(Vector((cos(t)*3, sin(t)*3, u*4)))-.4))

# ---------------------------------------------------------------- pantalon
bm = loft_bm([(0, 0, 1.105, .150, .112), (0, 0, 1.09, .160, .120), (0, .003, 1.0, .170, .127), (0, .006, .93, .178, .132), (0, .008, .885, .13, .10)], seg=64, sub=6, power=2.3)
LEG = [(.085, .008, .97, .083, .105), (.108, .004, .84, .092, .101), (.133, 0, .72, .085, .091), (.156, -.006, .60, .073, .079),
       (.170, -.002, .52, .069, .075), (.188, .012, .40, .070, .077), (.206, .017, .29, .066, .073), (.217, .015, .205, .067, .076), (.220, .014, .180, .066, .075), (.221, .014, .155, .062, .071)]
for s in (1, -1): loft_bm([(s*r[0], *r[1:]) for r in LEG], seg=56, sub=8, bm=bm)
leg = remesh(bm, VX, 5)
def legc(z):
    for a, b in zip(LEG, LEG[1:]):
        if b[2] <= z <= a[2]: k = (a[2]-z)/(a[2]-b[2]); return a[0]+(b[0]-a[0])*k, a[1]+(b[1]-a[1])*k
    return (LEG[0][:2] if z > .9 else LEG[-1][:2])
def leg_folds(p, n):
    s = 1 if p.x > 0 else -1; cx, cy = legc(p.z); a = math.atan2(p.y-cy, abs(p.x)-cx)
    kn = exp(-((p.z-.55)/.07)**2)*(1 if p.y > cy else .45); an = exp(-((p.z-.235)/.06)**2); cr = exp(-((p.z-.89)/.07)**2)
    nn = noise.noise(Vector((p.x*6+s*4, p.y*6, p.z*4)))
    mask = smooth01(.5+1.6*noise.noise(Vector((p.x*8+s*7, p.y*8, p.z*6))))
    ph = p.z*62+1.7*sin(a+.8)+3.4*nn
    if p.z > .80: ph = p.z*48-abs(p.x)*42+2.6*nn     # tension desde la entrepierna
    return (.25+.75*smooth01((p.z-.16)/.05)*1)*((.0045+.0085*kn+.0085*an+.005*cr)*fold(ph)*(.2+.8*mask)+.0030*noise.noise(p*13)+.0032*(ridge(Vector((p.x*15, p.y*15, p.z*24+a)))-.45))
displace(leg, leg_folds)
leg_o = finish(leg, "Pantalon", "tela"); LT = treeof(leg)
tube("Costura_bragueta", [LT.ray_cast(Vector((.004+.012*exp(-((z-.93)/.03)**2), -.5, z)), Y)[0]+Vector((0, -.001, 0)) for z in (1.07, 1.03, .99, .95, .925)], .0022, "cordura", seg=8)
for s in (1, -1):
    # bolsillo cargo lateral
    cx, cy = legc(.745); c = Vector((s*(cx+.09), cy, .755)); V = Vector((-s*.19, 0, 1)); dd = Vector((-s*.96, .28, -.18))
    U = dd.cross(V).normalized()
    pillow("Cargo", c, U, V, .118, .185, dd, LT, .016, "tela", rad=.012, puff=.007, wr=.006)
    pillow("Cargo_tapa", c+V.normalized()*.080, U, V, .126, .058, dd, LT, .026, "tela", rad=.010, wr=.002)
    pillow("Cargo_velcro", c+V.normalized()*.072, U, V, .030, .040, dd, LT, .0275, "cordura", rad=.004, edge=.002)
    # bolsillo delantero inclinado
    tube("Costura_bolsillo", [LT.ray_cast(Vector((s*x, -.5, z)), Y)[0] for x, z in ((.075, 1.06), (.095, 1.02), (.125, .98), (.150, .955))], .0028, "cordura", seg=8)
    # rodillera
    c = Vector((s*.158, -.1, .590)); dd = Vector((-s*.10, 1, 0)); V = Vector((-s*.19, 0, 1)); U = V.cross(dd)
    pillow("Rodillera_base", c, U, V, .140, .195, dd, LT, .008, "cordura", rad=.032, wr=.002)
    pillow("Rodillera", c, U, V, .108, .150, dd, LT, .021, "pintado", rad=.036, edge=.016, puff=.007)
    pillow("Rodillera_centro", c+V*.004, U, V, .066, .085, dd, LT, .029, "poli_verde", rad=.022, edge=.006, puff=.003)
    for z in (-.066, .066): pillow("Rodillera_franja", c+V.normalized()*z, U, V, .060, .010, dd, LT, .023, "oscuro", rad=.003, edge=.002)
    # bolsillo de pantorrilla y cinta de ajuste
    cx, cy = legc(.36); c = Vector((s*(cx+.06), cy, .365)); V = Vector((-s*.15, 0, 1)); dd = Vector((-s, .15, -.15)); U = dd.cross(V)
    pillow("Bolsillo_pantorrilla", c, U, V, .095, .115, dd, LT, .010, "tela", puff=.004, wr=.004)
    pillow("Tapa_pantorrilla", c+V.normalized()*.045, U, V, .100, .040, dd, LT, .017, "cordura", rad=.008)
    for z, w in ((.665, .024), (.500, .020)):
        cx, cy = legc(z)
        strap("Ajuste_pierna", [(s*cx+.09*cos(t), cy+.09*sin(t), z+.012*sin(t)) for t in [2*pi*i/14 for i in range(14)]], w, "cinta", LT, .0025, .003, closed=True, n=64)

# ---------------------------------------------------------------- botas de montana
for s in (1, -1):
    M = TR(s*.222, .012, 0, rz=s*13); Mi = M.inverted()
    bm = bmesh.new()
    loft_bm([(0, .014, .225, .056, .064), (0, .013, .19, .055, .062), (0, .012, .15, .051, .060), (0, .010, .115, .048, .062),
             (0, .006, .08, .046, .066), (0, 0, .045, .044, .068)], seg=48, sub=6, bm=bm)
    loft_bm([(0, .082, .055, .024, .028), (0, .068, .060, .040, .042), (0, .03, .066, .044, .052), (0, -.02, .072, .046, .058),
             (0, -.07, .062, .049, .046), (0, -.125, .052, .053, .037), (0, -.17, .049, .048, .033), (0, -.202, .046, .034, .027),
             (0, -.216, .043, .014, .014)], seg=48, sub=6, bm=bm, power=2.4, up=Z)
    for v in bm.verts: v.co.z = max(v.co.z, .024)
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    me = remesh(bm, .006 if DRAFT else .0038, 5)
    def bootd(p, n):
        q = Mi @ p
        f = .0035*exp(-((q.y+.10)/.03)**2)*(q.z > .05)*sin(q.y*300+2*noise.noise(p*20))
        f += .0045*exp(-((q.z-.125)/.03)**2)*fold(q.z*150+q.y*30)          # pliegues del tobillo
        f += .0028*smooth01((-.135-q.y)/.004)                                # puntera
        f += .0025*smooth01((q.y-.045-(.1-q.z)*.15)/.004)*(q.z < .13)        # talonera
        f += .0022*smooth01((.052+.012*sin(q.y*25)-q.z)/.003)                # banda baja
        lace = abs(q.x) < .017 and -.13 < q.y < -.01
        return f-(.002 if lace else 0)+.001*noise.noise(p*45)
    displace(me, bootd); boot = finish(me, "Bota", "bota"); BT = treeof(me)
    loft("Bota_cuello", [(*(M @ Vector((0, .014, z))), rx, ry) for z, rx, ry in ((.200, .050, .058), (.205, .055, .062), (.222, .055, .062), (.232, .052, .059), (.232, .046, .053))], "bota_goma", seg=40, sub=4)
    ks = [(.095, .010), (.086, .030), (.05, .044), (-.02, .043), (-.08, .050), (-.13, .056), (-.18, .049), (-.212, .029), (-.226, .008)]
    def w_(y):
        for (a, p), (b, q) in zip(ks, ks[1:]):
            if b <= y <= a: return p+(q-p)*(a-y)/(a-b)
        return .008
    ys = [.095-.321*i/60 for i in range(61)]
    def slab(nm, g, z0, z1, m):
        out = [(w_(y)+g, y) for y in ys]+[(-w_(y)-g, y) for y in reversed(ys)]
        bm = bmesh.new(); A = [bm.verts.new((x, y, z0)) for x, y in out]; B = [bm.verts.new((x, y, z1)) for x, y in out]
        bm.faces.new(A); bm.faces.new(B)
        for i in range(len(A)): j = (i+1) % len(A); bm.faces.new((A[i], A[j], B[j], B[i]))
        bmesh.ops.transform(bm, matrix=M, verts=bm.verts); o = from_bm(bm, nm, m, smooth=False)
        b = o.modifiers.new("Bisel", 'BEVEL'); b.width = .0025; b.segments = 3; b.limit_method = 'ANGLE'
    slab("Suela", .003, .012, .024, "bota_goma"); slab("Entresuela", .0045, .024, .036, "bota")
    for i in range(14):
        y = .082-.021*i
        if -.052 < y < .0 and i % 2: continue
        for q in (1, -1): rbox("Taco", (.026, .013, .014), M @ TR(q*(w_(y)-.009), y, .008, rz=q*14), "bota_goma", .002, res=.02)
    # cordones cruzados y ojales
    lp = []
    for i in range(7): lp.append((-.020-.014*i, .3)) if i < 7 else None
    pts = []
    for i, (y, _) in enumerate(lp):
        k = Mi @ (BT.ray_cast(M @ Vector((0, y-.022, .3)), M.to_3x3() @ Vector((0, 0, -1)))[0] or M @ Vector((0, y, .1)))
        pts.append(k)
    for a, b in zip(pts, pts[1:]):
        for q in (1, -1):
            tube("Cordon", [M @ Vector((-q*.021, a.y, a.z-.002)), M @ Vector((0, (a.y+b.y)/2, (a.z+b.z)/2+.0045)), M @ Vector((q*.021, b.y, b.z-.002))], .0022, "poli_verde", seg=8, sub=4)
    for z in (.135, .160, .185):
        k = BT.ray_cast(M @ Vector((0, -.3, z)), M.to_3x3() @ Y)[0]
        if k:
            k = Mi @ k
            tube("Cordon", [M @ Vector((-.024, k.y+.007, z)), M @ Vector((0, k.y-.003, z+.004)), M @ Vector((.024, k.y+.007, z+.009))], .0022, "poli_verde", seg=8, sub=4)

# ---------------------------------------------------------------- guantes
for s in (1, -1):
    b = Vector((s*WR[0], WR[1], WR[2])); D = Vector((-s*.10, -.20, -.97)).normalized()
    Nn = Vector((s*.86, -.50, 0)); Nn = (Nn-D*Nn.dot(D)).normalized()
    Fw = Nn.cross(D)*s; Fw = Fw if Fw.y < 0 else -Fw
    P = lambda d, f, n: b+D*d+Fw*f+Nn*n
    bm = bmesh.new()
    loft_bm([(*P(-.03, 0, 0), .033, .036), (*P(.01, 0, 0), .030, .034), (*P(.035, 0, .001), .024, .041),
             (*P(.075, 0, .002), .021, .048), (*P(.105, 0, 0), .018, .046)], seg=32, sub=5, bm=bm, power=2.5, up=Fw)
    F = ((.034, .076, .0116), (.0115, .085, .0121), (-.0115, .079, .0116), (-.033, .064, .0106))
    for i, (f, L, r) in enumerate(F):
        c = 1+.18*i
        loft_bm([(*P(.085, f*.95, 0), r, r), (*P(.105+L*.25, f*1.07, -.003*c), r*1.02, r*1.02), (*P(.105+L*.50, f*1.09, -.014*c), r, r),
                 (*P(.105+L*.76, f*1.07, -.032*c), r*.95, r*.95), (*P(.105+L*.90, f*1.04, -.046*c), r*.74, r*.74),
                 (*P(.105+L*.95, f*1.04, -.051*c), r*.3, r*.3)], seg=16, sub=5, bm=bm, up=Fw)
    loft_bm([(*P(.02, .022, -.005), .016, .018), (*P(.05, .050, -.014), .0150, .0155), (*P(.078, .062, -.024), .0130, .0130),
             (*P(.102, .063, -.033), .0110, .0110), (*P(.113, .062, -.037), .005, .005)], seg=16, sub=5, bm=bm, up=Nn)
    me = remesh(bm, .0045 if DRAFT else .0028, 3)
    displace(me, lambda p, n: .0022*(ridge(p*32)-.5)); finish(me, "Guante", "guante"); HT = treeof(me)
    pillow("Guante_dorso", P(.062, 0, .03), Fw, D, .070, .055, -Nn, HT, .004, "guante_duro", rad=.012, its=4, res=.004)
    for f, L, r in F:
        rbox("Nudillo", (.0195, .011, .024), frame(P(.100, f, .0185), Nn, -D), "guante_duro", .005, res=.005)
        rbox("Falange", (.0155, .006, .020), frame(P(.105+L*.36, f*1.08, r*.72), Nn+D*.25, -D), "guante_duro", .0028, res=.005)
    strap("Correa_guante", [P(.008, .06*cos(t), .06*sin(t)) for t in [2*pi*i/12 for i in range(12)]], .024, "guante_duro", HT, .003, .002, closed=True, n=50)

HC = Vector((0, -.012, 1.705))
def g2(x, z, x0, z0, sx, sz): return exp(-((x-x0)/sx)**2-((z-z0)/sz)**2)
def face(x, z):
    """Relieve frontal (hacia -Y). z relativo al centro de la cabeza."""
    ax = abs(x); f = 0
    f += .012*g2(ax, z, .024, .030, .024, .009)            # arco de cejas
    f -= .017*g2(ax, z, .031, .008, .017, .013)            # cuencas
    f += .008*g2(ax, z, .046, -.018, .017, .015)           # pomulos
    f -= .006*g2(ax, z, .050, -.052, .016, .020)           # mejillas hundidas
    if -.050 < z < .035:                                   # nariz
        t = (.030-z)/.066
        w = .0075+.0065*max(0, t)**2
        f += (.006+.023*max(0, min(1, t))**1.15)*exp(-(x/w)**2)*(1/(1+exp(-(z+.036)/.0022)))
    f += .009*g2(ax, z, .0125, -.030, .0065, .0065)        # aletas
    f += .008*g2(x, z, 0, -.060, .030, .017)               # boca
    f += .0045*g2(x, z, 0, -.0535, .019, .0042)+.0055*g2(x, z, 0, -.0655, .017, .0050)
    f -= .0050*g2(x, z, 0, -.0592, .024, .0018)
    f -= .004*g2(x, z, 0, -.077, .018, .005)
    f += .013*g2(x, z, 0, -.093, .022, .013)               # menton
    return f
def head_pt(th, ph, extra=0):
    d = Vector((cos(ph)*sin(th), -cos(ph)*cos(th), sin(ph)))
    p = Vector((d.x*.074, d.y*(.090 if d.y < 0 else .100), d.z*.118))
    if p.z < 0:
        k = -p.z/.118
        p.x *= 1-.20*k**1.5+.10*exp(-((k-.55)/.25)**2)
        if p.y > 0: p.y *= 1-.45*k
    if d.y < 0:
        fl = min(1, -d.y*1.3); p.y -= face(p.x, p.z)*fl
    p += d*extra
    return HC+p

def sphere(name, r, p, m, scl=(1, 1, 1)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=r)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(p) @ Matrix.Diagonal((*scl, 1)), verts=bm.verts)
    return from_bm(bm, name, m)
def lid(name, c, r, a0, a1, m):
    """Parpado: casquete entre dos angulos verticales; rasgado hacia las comisuras."""
    bm = bmesh.new(); R = []
    for j in range(9):
        row = []
        for i in range(25):
            th = radians(-78+156*i/24); k = cos(th)
            a = radians(a0+(a1-a0)*j/8)*(.35+.65*k if j == 8 else 1) if False else radians(a0*(.25+.75*k)*(1-j/8)+a1*(j/8))
            row.append(bm.verts.new(c+Vector((r*sin(th)*cos(a), -r*cos(th)*cos(a), r*sin(a)))))
        R.append(row)
    for a, b in zip(R, R[1:]):
        for i in range(24): bm.faces.new((a[i], a[i+1], b[i+1], b[i]))
    o = from_bm(bm, name, m); solid(o, .0014, .0004); return o

# ---------------------------------------------------------------- cabeza: piel, pasamontanas, ojos
HZ = HC.z
def grid(name, fn, nu, nv, m, keep=None, closed=False):
    bm = bmesh.new(); G = [[bm.verts.new(fn(i/nu, j/nv)) for i in range(nu if closed else nu+1)] for j in range(nv+1)]
    for a, b in zip(G, G[1:]):
        for i in range(nu):
            q = (a[i], a[(i+1) % len(a)], b[(i+1) % len(a)], b[i])
            if keep is None or keep(sum((v.co for v in q), Vector())/4): bm.faces.new(q)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if sum((p.center-HC).dot(p.normal) for p in me.polygons) < 0: me.flip_normals()
    return finish(me, name, m)
sk = grid("Rostro", lambda u, v: head_pt(radians(-80+160*u), radians(-40+75*v)), 200, 120, "piel")
SKT0 = treeof(sk.data)
def hole(p):
    q = p-HC
    return not (q.y < 0 and (abs(q.x)/.060)**3+(abs(q.z-.012)/.034)**3 < 1)
bal = grid("Pasamontanas", lambda u, v: head_pt(2*pi*u, radians(-84+172*v), .0045+.0012*(ridge(Vector((cos(2*pi*u)*3, sin(2*pi*u)*3, v*9)))-.4)), 220, 150, "malla", keep=hole, closed=True)
ec = {}
for f in bal.data.polygons:
    for k in f.edge_keys: ec[k] = ec.get(k, 0)+1
for i in {v for k, c in ec.items() if c == 1 for v in k}:      # borde liso alrededor de los ojos
    q = bal.data.vertices[i].co-HC
    if q.y > 0 or abs(q.z) > .06: continue
    e = ((abs(q.x)/.060)**3+(abs(q.z-.012)/.034)**3)**(1/3)
    x, z = q.x/e, .012+(q.z-.012)/e; h = SKT0.ray_cast(HC+Vector((x, -.3, z)), Y)[0]
    bal.data.vertices[i].co = Vector((HC.x+x, (h.y-.0045) if h else HC.y+q.y, HC.z+z))
solid(bal, .002, .0005)
loft("Braga_cuello", [(0, .012, 1.530, .066, .066), (0, .010, 1.560, .063, .065), (0, .006, 1.60, .059, .064), (0, 0, 1.635, .060, .067), (0, -.004, 1.665, .060, .070)], "malla", seg=72, sub=14,
     disp=lambda u, t: .0045*fold(u*24+1.2*sin(t)+2.5*noise.noise(Vector((cos(t)*1.6, sin(t)*1.6, u*3)))))
SKT = treeof(sk.data)
for s in (1, -1):
    ex, ez = s*.031, .007
    yS = SKT.ray_cast(Vector((ex, -.4, HZ+ez)), Y)[0].y
    E = Vector((ex, yS+.0085, HZ+ez))
    sphere("Ojo", .0125, E, "ojo")
    sphere("Iris", .0064, E+Vector((0, -.0098, -.0005)), "iris", (1, .55, 1))
    sphere("Pupila", .0027, E+Vector((0, -.0122, -.0005)), "pupila", (1, .5, 1))
    lid("Parpado_sup", E, .0134, 9, 80, "piel"); lid("Parpado_inf", E, .0134, -15, -80, "piel")
    loft("Ceja", [(s*x, SKT.ray_cast(Vector((s*x, -.4, HZ+z)), Y)[0].y-.0004, HZ+z, .0012, h)
                  for x, z, h in ((.012, .0215, .0022), (.022, .0245, .0033), (.036, .0265, .0030), (.048, .0225, .0014))],
         "pelo", seg=14, sub=6, up=Z)

# media mascara rigida ventilada
VENT = [(.034+.0*i, -.036-.0135*i) for i in range(4)]
def mask_f(u, v):
    th = radians(-80+160*u); at = abs(math.degrees(th))
    zt = -.004-.020*smooth01((at-8)/22)+.012*smooth01((at-45)/30)
    zb = -.110+.045*smooth01((at-35)/45)
    z = zb+(zt-zb)*v; ph = math.asin(max(-.97, z/.118))
    p = Vector((cos(ph)*sin(th)*.074, -cos(ph)*cos(th)*.090, z)); k = max(0, -z/.118)
    p.x *= 1-.20*k**1.5+.10*exp(-((k-.55)/.25)**2); d = Vector((sin(th)*.9, -cos(th), 0)).normalized()
    o = .0125+.0235*exp(-(abs(p.x)/(.017+.020*smooth01(-z/.075)))**1.7)*exp(-((z+.036)/.048)**2)+.010*exp(-(p.x/.030)**2)*exp(-((z+.088)/.022)**2)
    o += .003*smooth01((abs(p.x)-.026)/.003)*smooth01((.062-abs(p.x))/.003)*smooth01((z+.090)/.004)*smooth01((-.030-z)/.004)   # panel lateral
    o -= .0055*vent(p)
    if at < 7 and -.075 < z < -.052 and abs(((z+.075)/.0058) % 1-.5) < .27: o -= .004
    return HC+p+d*o
def vent(q):
    return max(smooth01((.0040-abs(q.z-(z+.25*(abs(q.x)-.045))))/.0018)*smooth01((abs(q.x)-.030)/.004)*smooth01((.058-abs(q.x))/.004) for _, z in VENT)
msk = grid("Mascara", mask_f, 240, 180, "pintado"); solid(msk, .0025, .0008)
MT = bvh_of(msk, bal)
for s in (1, -1):
    strap("Mascara_cinta", [HC+Vector((s*x, y, z)) for x, y, z in ((.068, -.045, -.030), (.080, -.01, -.020), (.080, .04, -.016), (.05, .09, -.02), (0, .11, -.022))], .016, "oscuro", MT, .002, .002)

# ---------------------------------------------------------------- casco de corte alto
def helm_edge(at):
    return .044+.012*smooth01((at-55)/18)-.085*smooth01((at-108)/34)-.012*smooth01((at-150)/25)
def helm(th, v, ex=0):
    at = abs(math.degrees(th)); ze = helm_edge(at)
    rz = .134; p0 = math.asin(ze/rz) if ze > 0 else math.asin(ze/rz)
    ph = p0+(pi/2-p0)*v; cy = -cos(th)
    p = Vector((sin(th)*cos(ph)*.106, cy*cos(ph)*(.120 if cy < 0 else .134), sin(ph)*rz))
    if ze < 0 and p.z < 0: p.y += .010*smooth01(-p.z/.05)
    n = Vector((p.x/.106**2, p.y/.125**2, p.z/rz**2)).normalized()
    e = .0012*(ridge(p*26)-.4)+.0018*exp(-((abs(p.x)-.040)/.002)**2)*(1 if p.z > .06 else 0)
    # cordon elastico en zigzag
    return HC+Vector((0, .010, 0))+p+n*(ex+e)
hel = grid("Casco", lambda u, v: helm(-pi+2*pi*u, v*.995), 240, 80, "funda", closed=True)
hs = hel.modifiers.new("Grosor", 'SOLIDIFY'); hs.thickness = .014; hs.offset = -1
HB = treeof(hel.data)
tube("Casco_borde", [helm(-pi+2*pi*i/120, 0, -.004) for i in range(121)], .0060, "oscuro", seg=10, sub=2)
grid("Casco_acolchado", lambda u, v: helm(-pi+2*pi*u, .02+v*.5, -.020), 120, 20, "oscuro", closed=True)
hz = [helm(radians(a), v, .003) for a, v in ((-168, .25), (-140, .55), (-115, .30), (-88, .58), (-62, .30), (-40, .60), (-22, .40), (0, .72), (22, .40), (40, .60), (62, .30), (88, .58), (115, .30), (140, .55), (168, .25))]
for a, b in zip(hz, hz[1:]):
    q = [a.lerp(b, i/8) for i in range(9)]
    q = [(lambda h: h[0]+h[1]*(.002 if h[1].dot(p-HC) > 0 else -.002))(HB.find_nearest(p)) for p in q]
    tube("Casco_cordon", q, .0019, "poli_verde", seg=8, sub=2)
def on_helm(name, th, v, w, h, m, t=.003, **k):
    p = helm(radians(th), v); q = helm(radians(th), min(.99, v+.03)); n = (p-HC-Vector((0, .01, 0))); n = Vector((n.x/.106**2, n.y/.125**2, n.z/.134**2)).normalized()
    V = (q-p).normalized(); U = V.cross(n).normalized()
    return pillow(name, p, U, V, w, h, -n, HB, t, m, **k), p, U, V, n
for s in (1, -1):
    on_helm("Velcro_casco", s*90, .50, .085, .040, "cordura", rad=.008, edge=.003)
    # riel lateral con ranuras
    R = []
    for i in range(33):
        a = s*(52+66*i/32); p = helm(radians(a), .13); n = p-HC; n.z = 0; R.append((p, n.normalized()))
    for lo, hi, off, wd, m in ((0, 32, .0045, .026, "poli_verde"), (3, 29, .0085, .013, "polimero")):
        bm = bmesh.new(); g = []
        for p, n in R[lo:hi+1]:
            g.append([bm.verts.new(p+n*o+Z*z) for o, z in ((-.004, -wd/2), (off, -wd/2), (off+.002, -wd/2+.002), (off+.002, wd/2-.002), (off, wd/2), (-.004, wd/2))])
        for a, b in zip(g, g[1:]):
            for k in range(6): bm.faces.new((a[k], a[(k+1) % 6], b[(k+1) % 6], b[k]))
        bm.faces.new(g[0]); bm.faces.new(g[-1]); from_bm(bm, "Riel", m, smooth=False)
    for i in (2, 16, 30):
        p, n = R[i]; button(p+n*.010, n, .0042, "acero")
on_helm("Bandera_nuca", 180, .62, .070, .042, "poli_verde", rad=.004, edge=.002)
rbox("Bateria_NVG", (.062, .030, .044), frame(helm(pi, .33, .012), (0, 1, .18)), "poli_verde", .007)
rbox("Bateria_tapa", (.020, .034, .030), frame(helm(pi, .33, .013), (0, 1, .18)), "polimero", .004)
tube("Cable_NVG", [helm(radians(172), .45, .012), helm(radians(168), .62, .006), helm(radians(150), .82, .006), helm(radians(20), .93, .006), helm(radians(9), .66, .008), helm(radians(5), .5, .02)], .0024, "polimero", seg=8)
# soporte frontal y visor nocturno levantado
F = helm(0, .30, .004); FM = frame(F, (0, -1, .42))
rbox("Shroud", (.046, .010, .056), FM, "polimero", .004, bend=2)
rbox("Shroud_int", (.026, .018, .036), FM @ TR(0, -.004, 0), "polimero", .003)
for q in (1, -1): button(FM @ Vector((q*.017, -.006, -.020)), (0, -1, .3), .0035, "acero")
A = FM @ Vector((0, -.020, .006))
rbox("Brazo_NVG_1", (.024, .024, .036), TR(0, A.y, A.z+.008, rx=-16), "polimero", .004)
rbox("Brazo_NVG_2", (.034, .030, .020), TR(0, A.y-.002, A.z+.028, rx=-16), "polimero", .004)
rbox("Brazo_NVG_3", (.018, .020, .040), TR(0, A.y-.010, A.z+.046, rx=22), "polimero", .003)
C = Vector((0, A.y-.024, A.z+.072)); NM = TR(*C, rx=38) @ Matrix.Scale(.86, 4)      # eje de los tubos = Z local, inclinados hacia delante
rbox("Puente_NVG", (.052, .024, .026), NM, "polimero", .005)
rbox("Puente_NVG_2", (.030, .034, .018), NM @ TR(0, .010, -.004), "polimero", .004)
for s in (1, -1):
    T = NM @ TR(s*.033, 0, 0, ry=s*3)
    lathe("Tubo_NVG", [(0, -.056), (.0130, -.056), (.0155, -.054), (.0155, -.040), (.0140, -.038), (.0140, -.030), (.0165, -.027), (.0165, -.012), (.0185, -.009),
                       (.0185, .016), (.0170, .019), (.0170, .026), (.0195, .029), (.0195, .050), (.0205, .052), (.0205, .062), (.0180, .063), (.0170, .058), (0, .057)], "polimero", T, seg=40)
    for z in (.032, .037, .042, .047): lathe("Tubo_anillo", [(.0193, z), (.0205, z+.0006), (.0205, z+.0024), (.0193, z+.003)], "polimero", T, seg=40)
    lathe("Lente_NVG", [(0, .0600), (.008, .0595), (.0172, .0580)], "lente", T, seg=32)
    lathe("Ocular_NVG", [(0, -.0575), (.011, -.0568), (.0128, -.0560)], "lente", T, seg=32)
    rbox("Rueda_NVG", (.010, .012, .020), T @ TR(s*.018, 0, .002), "polimero", .003)

# cascos auditivos, microfono y barboquejo
for s in (1, -1):
    c = HC+Vector((s*.094, .016, -.012)); M = frame(c, (s, .05, -.06))
    rbox("Auricular_almohadilla", (.066, .022, .086), M @ TR(0, .014, 0), "oscuro", .010, puff=.003)
    rbox("Auricular", (.062, .030, .080), M @ TR(0, -.006, 0), "poli_verde", .013, puff=.004)
    rbox("Auricular_tapa", (.042, .008, .056), M @ TR(0, -.0235, -.002), "polimero", .0038)
    rbox("Auricular_boton", (.018, .010, .010), M @ TR(0, -.025, .018), "poli_verde", .003)
    tube("Auricular_brazo", [M @ Vector((.012, -.012, .036)), M @ Vector((.012, -.018, .055)), M @ Vector((.008, -.013, .076))], .0032, "acero", seg=8)
    tube("Auricular_brazo", [M @ Vector((-.012, -.012, .036)), M @ Vector((-.012, -.018, .055)), M @ Vector((-.008, -.013, .076))], .0032, "acero", seg=8)
    # barboquejo: de la sien a la barbilla por delante y por detras de la oreja
    strap("Barboquejo", [HC+Vector((s*x, y, z)) for x, y, z in ((.080, -.055, .036), (.082, -.052, -.005), (.074, -.050, -.050), (.050, -.075, -.095), (.020, -.105, -.108), (0, -.112, -.110))], .015, "cinta", MT, .002, .004)
    strap("Barboquejo_tras", [HC+Vector((s*x, y, z)) for x, y, z in ((.070, .075, -.02), (.070, .045, -.055), (.068, .0, -.080), (.056, -.050, -.088))], .013, "cinta", MT, .002, .004)
c = HC+Vector((.104, -.010, -.034))
tube("Micro_brazo", [c, c+Vector((.004, -.030, -.012)), c+Vector((-.012, -.070, -.026)), HC+Vector((.052, -.122, -.062)), HC+Vector((.034, -.134, -.064))], .0024, "polimero", seg=8)
tube("Micro", [HC+Vector((.048, -.126, -.062)), HC+Vector((.036, -.135, -.064)), HC+Vector((.024, -.140, -.065))], .0075, "oscuro", seg=14)

# ---------------------------------------------------------------- portaplacas
fc = lambda v: (.135 if v < .45 else .135-.045*smooth01((v-.45)/.45))       # esquinas de tirador
front = pillow("Placa_frontal", (0, -.1, 1.315), X, Z, .27, .37, Y, CT, .034, "cordura", rad=.03, cut=fc, edge=.018, wr=.002, its=40)
back = pillow("Placa_trasera", (0, .1, 1.325), X, Z, .28, .39, (0, -1, 0), CT, .034, "cordura", rad=.03, cut=fc, edge=.018, wr=.002, its=40)
VT = bvh_of(shirt_o, front, back)
fr = lambda x0, x1, z, n=40: [(Vector((x0+(x1-x0)*i/n, -.6, z)), Y) for i in range(n+1)]
bk = lambda x0, x1, z, n=40: [(Vector((x0+(x1-x0)*i/n, .6, z)), -Y) for i in range(n+1)]
# faja lateral
ring = lambda z, r=.225, n=120: [Vector((r*cos(2*pi*i/n), r*.85*sin(2*pi*i/n), z)) for i in range(n)]
for z, w in ((1.235, .150),):
    bm = bmesh.new(); G = []
    for j in range(15):
        zz = z+w*(j/14-.5); P = [VT.ray_cast(p, Vector((-p.x, -p.y, 0)).normalized())[0] for p in ring(zz)]
        P = [p if p and abs(p.x) < .212 else Vector((math.copysign(.185, q.x), q.y*.5, zz)) for p, q in zip(P, ring(zz))]
        for _ in range(8): P = [(P[i-1]+P[i]*2+P[(i+1) % len(P)])/4 for i in range(len(P))]
        G.append([bm.verts.new(p+Vector((p.x, p.y*1.6, 0)).normalized()*(.008 if 0 < j < 14 else -.002)) for p in P])
    for a, b in zip(G, G[1:]):
        for i in range(len(a)): bm.faces.new((a[i], a[(i+1) % len(a)], b[(i+1) % len(a)], b[i]))
    me = bpy.data.meshes.new("Faja"); bm.to_mesh(me); bm.free()
    if sum(p.normal.dot(Vector((p.center.x, p.center.y, 0))) for p in me.polygons) < 0: me.flip_normals()
    faja = finish(me, "Faja", "cordura")
VT2 = bvh_of(shirt_o, front, back, faja)
for z in (1.185, 1.222, 1.259, 1.296): web("Molle_faja", [(p, Vector((-p.x, -p.y, 0)).normalized()) for p in ring(z, n=200)], VT2, closed=True)
# hombreras acolchadas
for s in (1, -1):
    G = [(s*.092, -.17, 1.455), (s*.108, -.13, 1.51), (s*.118, -.05, 1.545), (s*.120, .03, 1.55), (s*.112, .11, 1.52), (s*.095, .17, 1.45)]
    st = strap("Tirante", G, .064, "cordura", VT, .013, .002)
    st.modifiers["Bisel"].width = .004
    strap("Tirante_cinta", G, .026, "cinta", bvh_of(shirt_o, front, back), .0025, .0165)
    buckle(frame(Vector((s*.092, VT.ray_cast(Vector((s*.092, -.6, 1.462)), Y)[0].y-.017, 1.462)), (0, -1, .35)), .036, .026)
# pecho: MOLLE, velcro administrativo e identificacion
for z in (1.385, 1.422, 1.459): web("Molle_pecho", fr(-.125 if z < 1.44 else -.095, .125 if z < 1.44 else .095, z), VT)
pillow("Panel_admin", (-.035, -.2, 1.452), X, Z, .110, .050, Y, VT, .008, "cordura", rad=.006)
pillow("Parche", (-.055, -.2, 1.452), X, Z, .050, .030, Y, VT, .0105, "oscuro", rad=.003, edge=.002)

# cuatro portacargadores con solapa
bpy.context.view_layer.update()
def magpouch(M, w=.082, d=.048, h=.178, mag=True):
    o = rbox("Portacargador", (w, d, h), M, "cordura", .010, puff=.005, wr=.004)
    f = rbox("Portacargador_solapa", (w+.006, d+.012, h*.36), M @ TR(0, -.002, h*.35), "cordura", .011, puff=.004, wr=.003)
    webs_on(o, M, w*.92, (-h*.36, -h*.36+.037), m="cinta")
    # elasticos oscuros laterales y cierre
    for q in (1, -1): rbox("Portacargador_fuelle", (.010, d*.80, h*.92), M @ TR(q*(w/2+.003), .002, -.003), "oscuro", .004)
    rbox("Portacargador_cinta", (.024, .004, h*.62), M @ TR(0, -d/2-.0125, h*.17), "oscuro", .0015)
    buckle(M @ TR(0, -d/2-.0145, h*.06), .030, .030)
    rbox("Portacargador_tirador", (.018, .005, .030), M @ TR(0, -d/2-.013, -h*.13), "cinta", .0015)
for x, z, rz in ((-.139, 1.253, -20), (-.047, 1.258, -5), (.047, 1.258, 5), (.139, 1.253, 20)):
    h = VT2.ray_cast(Vector((x, -.6, z)), Y)[0]
    magpouch(TR(x, min(h.y, -.128)-.027, z, rx=3, rz=rz))
# bolsas laterales y traseras
def gp(M, w, d, h):
    o = rbox("Bolsa_GP", (w, d, h), M, "cordura", .016, puff=.010, wr=.006)
    webs_on(o, M, w*.88, (-h*.30, -h*.30+.037), m="cinta")
    rbox("Bolsa_solapa", (w+.006, d+.008, h*.30), M @ TR(0, -.001, h*.36), "cordura", .014, puff=.004, wr=.003)
    tube("Cremallera", [M @ Vector((x*(w/2+.005), y, h*.205)) for x, y in ((-1, d*.3), (-1.01, -d*.3), (-.85, -d/2-.008), (0, -d/2-.014), (.85, -d/2-.008), (1.01, -d*.3), (1, d*.3))], .0028, "oscuro", seg=8)
    rbox("Tirador", (.007, .004, .028), M @ TR(w*.33, -d/2-.014, h*.13), "poli_verde", .0015, res=.02)
for s in (1, -1):
    gp(TR(s*.226, -.030, 1.245, rz=s*80), .112, .052, .165)
    gp(TR(s*.180, .172, 1.215, rz=s*150), .125, .075, .190)
# granada, bote de humo y mosqueton en el pecho
def fy(x, z): return VT2.ray_cast(Vector((x, -.6, z)), Y)[0].y
g = Vector((.045, fy(.045, 1.405)-.036, 1.402))
rbox("Granada_funda", (.052, .030, .050), Matrix.Translation(g+Vector((0, .012, -.016))), "cordura", .010)
lathe("Granada", [(0, -.034), (.012, -.033), (.024, -.024), (.031, -.008), (.0318, .004), (.027, .018), (.016, .029), (.011, .032), (.011, .042), (.008, .046), (0, .046)], "granada", Matrix.Translation(g) @ Matrix.Rotation(radians(-25), 4, 'Y'), seg=36)
rbox("Granada_palanca", (.012, .004, .058), Matrix.Translation(g) @ Matrix.Rotation(radians(-25), 4, 'Y') @ TR(.026, -.012, .018, ry=-14), "acero", .0015, res=.02)
tube("Granada_anilla", [g+Vector((-.014+.011*cos(t), -.018, .046+.011*sin(t))) for t in [2*pi*i/12 for i in range(13)]], .0012, "acero", seg=6)
H = Matrix.Translation((.098, fy(.095, 1.415)-.034, 1.418)) @ Matrix.Rotation(radians(-14), 4, 'Y') @ Matrix.Rotation(radians(6), 4, 'X')
lathe("Bote_humo", [(0, -.062), (.022, -.062), (.0245, -.060), (.0245, -.056), (.0235, -.054), (.0235, .044), (.0245, .046), (.0245, .050), (.021, .053), (.010, .054), (.009, .068), (0, .069)], "granada", H, seg=36)
lathe("Bote_banda", [(.0236, .012), (.0243, .0125), (.0243, .0225), (.0236, .023)], "cinta", H, seg=36)
lathe("Bote_elastico", [(.0236, -.030), (.0262, -.029), (.0262, -.006), (.0236, -.005)], "oscuro", H, seg=36)
rbox("Bote_palanca", (.011, .005, .070), H @ TR(.0, -.026, .036, rx=2), "acero", .0015, res=.02)
rbox("Bote_soporte", (.040, .026, .060), H @ TR(0, .020, -.012), "cordura", .006)
carabiner(TR(-.072, fy(-.072, 1.405)-.010, 1.400, ry=14, rx=4))
rbox("Mosqueton_cinta", (.016, .005, .034), TR(-.080, fy(-.08, 1.435)-.006, 1.438, ry=14), "cinta", .0015)
# radio en el costado izquierdo con antena
R = TR(.150, .105, 1.36, rz=125)
rbox("Radio_funda", (.066, .042, .115), R, "cordura", .008, puff=.003, wr=.002)
rbox("Radio", (.056, .034, .040), R @ TR(0, 0, .070), "polimero", .005)
for q in (-.016, .004): lathe("Radio_mando", [(0, .012), (.006, .012), (.0065, .0), (0, 0)], "polimero", R @ TR(q, 0, .090), seg=16)
tube("Antena_base", [R @ Vector((.018, 0, .088)), R @ Vector((.018, 0, .105)), R @ Vector((.018, 0, .125))], .0055, "polimero", seg=12)
tube("Antena", [R @ Vector((.018, 0, .12)), R @ Vector((.019, .002, .20)), R @ Vector((.022, .006, .29))], .0026, "polimero", seg=8)
# PTT y cables
def lay(P, off, d=Y, tr=None):
    o = []
    for x, y, z in P:
        h = (tr or VT2).ray_cast(Vector((x, -.6 if d.y > 0 else .6, z)), d)[0]; o.append(Vector((x, h.y-d.y*off, z)) if h else Vector((x, y, z)))
    return o
p = lay([(.128, 0, 1.44)], .012)[0]
lathe("PTT", [(0, .010), (.013, .010), (.016, .006), (.017, -.006), (0, -.006)], "polimero", frame(p, (0, -1, .3)) @ TR(0, 0, 0, 90), seg=28)
tube("Cable_PTT", [p+Vector((0, 0, .015)), Vector((.125, -.125, 1.50)), Vector((.128, -.04, 1.568)), Vector((.120, .035, 1.575)), Vector((.108, .045, 1.63)), HC+Vector((.098, .022, -.050))], .0026, "polimero", seg=8)
# tubo de hidratacion: sale de la mochila, pasa el hombro derecho y cruza el pecho
hose = [(-.075, .235, 1.44), (-.088, .215, 1.53), (-.098, .13, 1.585), (-.102, .04, 1.592), (-.104, -.05, 1.578), (-.106, -.125, 1.530)]+[tuple(q) for q in lay([(-.112, 0, 1.47), (-.122, 0, 1.42), (-.118, 0, 1.375)], .016)]
tube("Tubo_agua", hose, .0072, "poli_verde", seg=14, sub=14, rib=.05)
q = Vector(hose[-1]); tube("Tubo_boquilla", [q+Vector((0, 0, .012)), q, q+Vector((.002, -.004, -.022))], .0100, "polimero", seg=14)

# cinturon con equipo
belt = [(p, Vector((-p.x, -p.y, 0)).normalized()) for p in ring(1.068, n=160)]
BLT = bvh_of(leg_o, shirt_o)
web("Cinturon", belt, BLT, w=.046, m="cordura", pitch=9, bulge=0, th=.006, off=.003, closed=True, its=14)
web("Cinturon_ext", belt, BLT, w=.030, m="cinta", bulge=.0025, th=.003, off=.0105, closed=True, its=14)
yb = BLT.ray_cast(Vector((0, -.6, 1.068)), Y)[0].y
rbox("Cinturon_hebilla", (.056, .012, .038), TR(0, yb-.017, 1.068), "acero", .004)
rbox("Cinturon_hebilla_int", (.030, .014, .022), TR(0, yb-.019, 1.068), "polimero", .003)
# cadera izquierda: funda abierta con dos cargadores de pistola y bengala; derecha: botiquin
Q = TR(.168, -.086, 1.030, rz=48, rx=4)
rbox("Funda_doble", (.078, .040, .105), Q, "cordura", .008, wr=.003)
for x in (-.019, .019):
    rbox("Cargador_pistola", (.030, .024, .120), Q @ TR(x, 0, .028), "polimero", .004)
    rbox("Cargador_cinta", (.020, .046, .012), Q @ TR(x, 0, .018), "oscuro", .003)
rbox("Funda_cinta", (.082, .045, .022), Q @ TR(0, 0, -.012), "cinta", .003)
Q = TR(.212, -.010, 1.020, rz=86, rx=3)
rbox("Funda_linterna", (.048, .036, .110), Q, "cordura", .010, wr=.002)
lathe("Linterna", [(0, -.05), (.013, -.05), (.013, .055), (.017, .062), (.017, .082), (.015, .084), (.014, .080), (0, .080)], "polimero", Q, seg=28)
Q = TR(-.200, -.030, 1.018, rz=-78, rx=3); gp(Q, .105, .055, .120)
Q = TR(-.105, .165, 1.020, rz=-150)
rbox("Bolsa_descarga", (.105, .036, .110), Q, "cordura", .014, puff=.006, wr=.005)

# ---------------------------------------------------------------- mochila de asalto
B = .226
BM = TR(0, B, 1.325, rz=180, rx=-2)            # -Y local = espalda
pk = rbox("Mochila", (.232, .115, .43), BM, "cordura", .034, puff=.014, wr=.007, taper=.03)
pf = rbox("Mochila_frontal", (.196, .050, .285), BM @ TR(0, -.076, -.055), "cordura", .022, puff=.008, wr=.005)
webs_on(pf, BM @ TR(0, -.076, -.055), .165, [-.110+.036*i for i in range(7)], m="cinta")
rbox("Mochila_tapa", (.238, .125, .095), BM @ TR(0, -.004, .178), "cordura", .034, puff=.008, wr=.005)
webs_on(pk, BM, .150, (.118,), m="cinta")
zz = [(x, z) for i in range(5) for x, z in ((-.082, -.17+.062*i), (.082, -.139+.062*i))]
PT = bvh_of(pf, pk, *[o for o in col.objects if o.name.startswith("Mochila_tapa")])
def onpack(x, z, off):
    o = BM @ Vector((x, -.4, z)); d = (BM.to_3x3() @ Y); h = PT.ray_cast(o, d)[0]
    return h-d*off
for sg in (1, -1):
    pts = [onpack(x*sg, z, .0085) for x, z in zz]
    for a, b in zip(pts, pts[1:]): tube("Cuerda_elastica", [a, a.lerp(b, .5)-(BM.to_3x3() @ Y)*.002, b], .0026, "oscuro", seg=8, sub=6)
for x, z in zz:
    for sg in (1, -1): rbox("Cuerda_ojal", (.014, .008, .012), Matrix.Translation(onpack(x*sg, z, .006)) @ BM.to_3x3().to_4x4(), "polimero", .003, res=.02)
for sg in (1, -1):
    pts = [onpack(sg*.070, z, .004) for z in (.205, .17, .13, .10)]
    rbox("Correa_mochila", (.020, .004, .115), Matrix.Translation(onpack(sg*.075, .150, .004)) @ BM.to_3x3().to_4x4() @ TR(0, 0, 0, rx=4), "cinta", .0015)
    buckle(Matrix.Translation(onpack(sg*.075, .112, .010)) @ BM.to_3x3().to_4x4(), .028, .034)
    # correas al chaleco
    tube("Compresion", [BM @ Vector((sg*.118, .02, z)) for z in (-.12, -.119)], .008, "polimero", seg=8)
    rbox("Compresion_cinta", (.006, .105, .022), BM @ TR(sg*.126, 0, -.02), "cinta", .002)
    rbox("Compresion_cinta", (.006, .105, .022), BM @ TR(sg*.126, 0, .10), "cinta", .002)
tube("Asa", [BM @ Vector((x, .030, z)) for x, z in ((-.045, .210), (-.040, .236), (0, .248), (.040, .236), (.045, .210))], .0065, "cinta", seg=10)
carabiner(Matrix.Translation(onpack(.030, .055, .014)) @ BM.to_3x3().to_4x4() @ TR(0, 0, 0, ry=12), .017, .034)
# tubo que rodea la mochila
tube("Tubo_espalda", [BM @ Vector(q) for q in ((.128, -.02, -.06), (.134, -.03, .05), (.128, -.035, .16), (.095, -.030, .235), (.02, -.025, .262), (-.07, -.012, .240), (-.095, .03, .215))], .0066, "poli_verde", seg=12, sub=14, rib=.05)

# ---------------------------------------------------------------- raiz y recuento
root = bpy.data.objects.new("Soldado_raiz", None); root.empty_display_size = .3; col.objects.link(root)
for o in col.objects:
    if o is not root: o.parent = root
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get(); tris = 0
for o in col.objects:
    if o.type == 'MESH':
        m = o.evaluated_get(deps).to_mesh(); m.calc_loop_triangles(); tris += len(m.loop_triangles)
print("SOLDADO objetos", len(col.objects), "triangulos", tris)

# ---------------------------------------------------------------- estudio oscuro
studio = bpy.data.collections.new("Estudio"); scene.collection.children.link(studio)
def light(n, loc, e, sx, sy, c, tgt=(0, 0, 1.15)):
    l = bpy.data.lights.new(n, 'AREA'); l.energy = e; l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.color = c
    o = bpy.data.objects.new(n, l); o.location = loc
    o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); studio.objects.link(o)
light("Principal", (-1.6, -4.6, 4.2), 520, 5.5, 1.2, (1, .95, .88))
light("Relleno", (2.5, -5.5, 1.4), 110, 6, 2, (.80, .88, 1))
light("Contra_1", (3.4, 3.4, 3.4), 520, 2.0, 2.0, (.86, .93, 1))
light("Contra_2", (-3.4, 3.4, 3.4), 520, 2.0, 2.0, (1, .95, .88))
fm = bpy.data.materials.new("Fondo"); fm.use_nodes = True
fb = next(n for n in fm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
fb.inputs['Base Color'].default_value = (.005, .005, .0055, 1); fb.inputs["Roughness"].default_value = .7; fb.inputs["Specular IOR Level"].default_value = .12
me = bpy.data.meshes.new("Suelo"); pf_ = [(-30, 0), (4, 0)]+[(4+6*sin(radians(a)), 6-6*cos(radians(a))) for a in range(5, 91, 5)]+[(10, 30)]
me.from_pydata([(x, y, z) for y, z in pf_ for x in (-40, 40)], [], [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(pf_)-1)])
me.polygons.foreach_set("use_smooth", [True]*len(me.polygons))
me.materials.append(fm); studio.objects.link(bpy.data.objects.new("Suelo", me))
w = bpy.data.worlds.new("Mundo"); scene.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (.010, .010, .011, 1); bg.inputs[1].default_value = 1
cam = bpy.data.objects.new("Camara", bpy.data.cameras.new("Camara")); studio.objects.link(cam); scene.camera = cam
cam.data.lens = 85; cam.location = (0, -6.2, 1.23); cam.rotation_euler = (Vector((0, 0, .98))-cam.location).to_track_quat('-Z', 'Y').to_euler()
scene.render.engine = 'CYCLES'; scene.cycles.samples = 160; scene.cycles.use_denoising = True; scene.cycles.device = 'GPU'
scene.render.resolution_x, scene.render.resolution_y = 1000, 1500; scene.view_settings.view_transform = 'AgX'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "soldado_borrador.blend" if DRAFT else "soldado.blend"))
print("SOLDADO GUARDADO")
