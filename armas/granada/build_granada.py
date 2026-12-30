"""Granada de pina (utileria para el juego; solo forma exterior). Metros, palanca hacia -Y, Z arriba, origen en el centro del cuerpo.
blender -b --factory-startup --python build_granada.py   -> granada.blend
Las siluetas se dan en pixeles de la foto de referencia (u hacia atras, v hacia abajo) y P() las pasa a metros."""
import bpy, bmesh, os, math
from math import sin, cos, pi, radians
from mathutils import Vector
OUT = os.path.dirname(os.path.abspath(__file__)); K = .000238; U0, V0 = 263, 320
P = lambda u, v: ((u-U0)*K, (V0-v)*K)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; col = bpy.data.collections.new("Granada"); sc.collection.children.link(col)
srgb = lambda h: tuple((c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4) for c in (int(h[i:i+2], 16)/255 for i in (0, 2, 4)))
# ---------------------------------------------------------------- materiales
MT = {}
def mat(n, hexc, rough, metal=0, grano=0, esc=2500, canto=None):
    m = bpy.data.materials.new("GR_"+n); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links.new
    b = next(x for x in N if x.type == 'BSDF_PRINCIPLED'); tc = N.new('ShaderNodeTexCoord')
    def ruido(s, d): x = N.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value = s; x.inputs['Detail'].default_value = d; L(tc.outputs['Object'], x.inputs[0]); return x.outputs[0]
    def mix(f, A, B):
        x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'
        for v, i in ((f, 0), (A, 6), (B, 7)):
            if isinstance(v, bpy.types.NodeSocket): L(v, x.inputs[i])
            else: x.inputs[i].default_value = (*v, 1)
        return x.outputs[2]
    def rng(s, a, c, lo, hi):
        r = N.new('ShaderNodeMapRange'); L(s, r.inputs[0])
        for i, v in enumerate((a, c, lo, hi)): r.inputs[i+1].default_value = v
        return r.outputs[0]
    c = srgb(hexc); nz = ruido(70, 6); cl = mix(rng(nz, .3, .7, 0, 1), [x*.88 for x in c], [min(1, x*1.12) for x in c])
    if canto:                               # desgaste fino solo en las aristas
        bv = N.new('ShaderNodeBevel'); bv.samples = 8; bv.inputs[0].default_value = .0007; g = N.new('ShaderNodeNewGeometry'); d = N.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'
        L(bv.outputs[0], d.inputs[0]); L(g.outputs['Normal'], d.inputs[1]); q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY'
        L(rng(d.outputs['Value'], .995, .93, 0, .5), q.inputs[0]); L(rng(nz, .42, .62, .1, 1), q.inputs[1]); cl = mix(q.outputs[0], cl, srgb(canto))
    L(cl, b.inputs['Base Color']); L(rng(nz, .3, .7, rough-.05, rough+.05), b.inputs['Roughness']); b.inputs['Metallic'].default_value = metal
    if grano:
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = grano; bp.inputs['Distance'].default_value = .0002; L(ruido(esc, 2), bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    m.diffuse_color = (*c, 1); MT[n] = m
mat("cuerpo", "3C402A", .46, 0, .10, 2200, "5A5F42"); mat("cuello", "383D25", .50, 0, .10, 2200, "565B3B"); mat("palanca", "363A28", .48, .1, .55, 1500, "575B47")
mat("acero", "1B1C1E", .30, .85, .04, 2000, "6A6C70"); mat("letras", "5C861A", .5)
# ---------------------------------------------------------------- herramientas
def redondea(pts, n=7):
    """Poligono con esquinas redondeadas: cada punto es (u, v) o (u, v, radio)."""
    R = []; N = len(pts)
    for i, p in enumerate(pts):
        c = Vector(p[:2]); r = p[2] if len(p) > 2 else 0
        if not r: R.append(c); continue
        a = Vector(pts[i-1][:2])-c; b = Vector(pts[(i+1) % N][:2])-c; la, lb = a.length, b.length; a.normalize(); b.normalize(); h = a.angle(b)/2; d = min(r/math.tan(h), la*.48, lb*.48)
        for k in range(n+1): t = k/n; R.append((c+a*d)*(1-t)**2+c*2*t*(1-t)+(c+b*d)*t*t)
    return R
def malla(nom, bm, m, liso=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(nom, me); col.objects.link(o); me.materials.append(MT[m])
    if liso: me.polygons.foreach_set("use_smooth", [True]*len(me.polygons)); me.set_sharp_from_angle(angle=radians(liso))
    return o
def anillos(bm, R, cerrado=False):          # cose una lista de anillos de vertices
    n = len(R[0])
    for A, B in zip(R, R[1:]+(R[:1] if cerrado else [])):
        for j in range(n): k = (j+1) % n; bm.faces.new((A[j], A[k], B[k], B[j]))
    if not cerrado: bm.faces.new(R[0]); bm.faces.new(R[-1])
def prisma(nom, pts, x0, x1, m):            # silueta lateral extruida a lo ancho
    bm = bmesh.new(); q = [P(*p) for p in redondea(pts)]; anillos(bm, [[bm.verts.new((x, *p)) for p in q] for x in (x0, x1)]); return malla(nom, bm, m)
def tubo(nom, C, r, m, n=20, cerrado=False): # tubo de radio r a lo largo de una curva
    bm = bmesh.new(); R = []; N = len(C); C = [Vector(c) for c in C]
    for i, c in enumerate(C):
        t = (C[(i+1) % N]-C[i-1]) if cerrado else C[min(i+1, N-1)]-C[max(i-1, 0)]; t.normalize(); ref = Vector((1, 0, 0)) if abs(t.x) < .8 else Vector((0, 0, 1)); a = t.cross(ref).normalized(); b = t.cross(a)
        R.append([bm.verts.new(c+(a*cos(2*pi*j/n)+b*sin(2*pi*j/n))*r) for j in range(n)])
    anillos(bm, R, cerrado); return malla(nom, bm, m, 50)
def corta(o, *cs):
    for c in cs:
        b = o.modifiers.new("b", 'BOOLEAN'); b.solver = 'EXACT'; b.object = c; bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; bpy.data.objects.remove(c)
    return o
def canto(o, w=.0005, s=3, ang=32):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-6); bmesh.ops.dissolve_limit(bm, angle_limit=radians(.6), verts=bm.verts, edges=bm.edges); bm.to_mesh(o.data); bm.free()
    b = o.modifiers.new("bisel", 'BEVEL'); b.width = w; b.segments = s; b.limit_method = 'ANGLE'; b.angle_limit = radians(ang); b.harden_normals = True; b.miter_outer = 'MITER_ARC'
    o.data.polygons.foreach_set("use_smooth", [True]*len(o.data.polygons)); return o
# ---------------------------------------------------------------- cuerpo: superficie de revolucion con surcos en relieve
PERFIL = [(203, 100), (207, 109), (215, 117), (232, 124), (262, 129), (300, 131), (340, 129), (375, 123), (405, 113), (425, 104), (445, 90), (460, 76), (468, 66), (471, 58)]
def radio(v):                               # Catmull-Rom con claves no uniformes, en pixeles
    T = PERFIL; n = len(T); i = max(0, min(n-2, next((j-1 for j in range(1, n) if v <= T[j][0]), n-2))); (a, p), (b, q) = T[i], T[i+1]; h = b-a; k = (v-a)/h
    d = lambda j: (T[min(j+1, n-1)][1]-T[max(j-1, 0)][1])/(T[min(j+1, n-1)][0]-T[max(j-1, 0)][0]); m0, m1 = d(i)*h, d(i+1)*h
    return (2*k**3-3*k*k+1)*p+(k**3-2*k*k+k)*m0+(-2*k**3+3*k*k)*q+(k**3-k*k)*m1
NS = 8; ANC, RED, PROF = 1.7, 7.5, 6.5         # gajos; semiancho, redondeo y profundidad del surco (px)
SV = [260, 316, 371, 419]; SA = [2*pi*(i+.5)/NS for i in range(NS)]       # el angulo 0 mira a la camara (+X)
TA, TS, TV0, TV1 = radians(-31), radians(15), 416, 449                    # tapita inferior
dang = lambda a, b: abs((a-b+pi) % (2*pi)-pi)
def surco(v, a):
    r = radio(v); dh = min(abs(v-s) for s in SV)-ANC; dv = min(dang(a, s) for s in SA)*r-ANC if v < SV[-1] else 99
    k = min(1, math.hypot(max(0, 1-max(0, dh)/RED), max(0, 1-max(0, dv)/RED))); z = PROF*(1-math.sqrt(1-k*k))
    if v < SV[-1]: z += 2.2*max(0, 1-min(dang(a, SA[0]), dang(a, SA[0]+pi))*r/1.0)      # junta de las dos mitades
    da = (dang(a, TA)-TS)*r; dt = max(TV0-v, v-TV1); e = max(da, dt)                    # contorno de la tapita
    if v > SV[-1]: z += 2.6*max(0, 1-abs(e)/1.1)
    return z
def muestras(a, b, centros, cerca, fino, grueso):
    R = [a]
    while R[-1] < b: R.append(R[-1]+(fino if min(abs(R[-1]+fino-c) for c in centros) < cerca else grueso))
    R[-1] = b; return R
VS = muestras(203, 471, SV+[TV1, 205], 10, .45, 2.4); rm = 128
AS = muestras(0, 2*pi, SA+[TA+2*pi-TS, TA+2*pi+TS], 10/rm, .45/rm, 3/rm)[:-1]
bm = bmesh.new(); R = []
for v in VS: r = radio(v); z = P(0, v)[1]; R.append([bm.verts.new(((r-surco(v, a))*K*cos(a), (r-surco(v, a))*K*sin(a), z)) for a in AS])
anillos(bm, R); malla("Cuerpo", bm, "cuerpo", 60)
# ---------------------------------------------------------------- cuello conico con cupula
CU = [(0, 57), (30, 57, 16), (43, 80, 20), (45, 114, 26), (97, 187, 4), (104, 191, 3), (104, 205, 2), (0, 205)]
bm = bmesh.new(); q = [p for p in redondea(CU, 10) if p.x > .01]; n = 160
anillos(bm, [[bm.verts.new((p.x*K*cos(2*pi*j/n), p.x*K*sin(2*pi*j/n), P(0, p.y)[1])) for j in range(n)] for p in q]); malla("Cuello", bm, "cuello", 38)
# ---------------------------------------------------------------- cabezal y palanca
HW = .0070
cab = prisma("Cabezal", [(186, 33), (314, 33), (322, 117, 3), (290, 121), (226, 121), (196, 112, 4)], -HW, HW, "palanca")
for s in (1, -1): corta(cab, prisma("r", [(306, 42, 2), (311, 42, 2), (316, 108, 2), (307, 108, 2)], *sorted((s*(HW-.0007), s*.02)), "palanca"))
canto(cab, .0004)
dientes = []                                # moleteado del tramo inferior
for i in range(8): v = 262+i*13; u = 114+i*.9; dientes += [(u, v, 2), (u+.3, v+8, 2), (u+4.5, v+9.5, 1), (u+4.7, v+12, 1)]
EXT = [(318, 23, 3), (325, 36, 3), (190, 36, 6), (178, 78, 8), (160, 130, 14), (128, 206, 10), (124, 226, 6), (131, 243, 5), (130, 262, 4), (134, 330, 20), (133, 372, 4), (121, 373, 4)]
pal = prisma("Palanca", EXT+dientes[::-1]+[(114, 254, 3), (105, 240, 5), (106, 204, 10), (140, 112, 20), (158, 58, 14), (165, 27, 5)], -HW-.0008, HW+.0008, "palanca")
corta(pal, prisma("hueco", [(190, 45), (196, 90), (170, 145), (134, 215), (139, 240), (150, 380), (127, 380), (125.5, 300), (122, 250), (114, 236), (114.5, 207), (148, 115), (166, 62), (170, 45)], -HW+.0008, HW-.0008, "palanca")); canto(pal, .0004)
# ---------------------------------------------------------------- pasador y anilla
y0, z0 = P(208, 60); XA = .0142; RA = 45*K
pas = tubo("Anilla_pasador", [(-.0105, y0, z0), (-.0104, y0, z0), (.0119, y0, z0), (.0120, y0, z0)], .00085, "acero")
tubo("Anilla_ojal", [(XA+.0019*cos(2*pi*i/40), y0, z0+.0019*sin(2*pi*i/40)) for i in range(40)], .0005, "acero", 14, True)
N = 192; tubo("Anilla_aro", [(XA+(i/N-.5)*.0014, y0+RA*sin(4*pi*i/N+.5), z0-RA+RA*cos(4*pi*i/N+.5)) for i in range(N+1)], .00072, "acero")
# ---------------------------------------------------------------- rotulo pegado al cono
c = bpy.data.curves.new("t", 'FONT'); c.body = "M\u00b726 A2"; c.size = .0088; c.align_x = 'CENTER'; c.space_character = 1.12; c.resolution_u = 4; o = bpy.data.objects.new("t", c); col.objects.link(o); bpy.context.view_layer.update()
me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.triangulate(bm, faces=bm.faces)
for _ in range(4): bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > .0007], cuts=1); bmesh.ops.triangulate(bm, faces=bm.faces)
g = Vector((97-45, 187-114)); gl = g.normalized(); nr = Vector((gl.y, -gl.x))       # generatriz del cono (radio, v) y su normal
for w in bm.verts:
    p = Vector((97, 187))-gl*(9+w.co.y/K)+nr*.45; a = w.co.x/(80*K); w.co = (p.x*K*cos(a), p.x*K*sin(a), P(0, p.y)[1])
bm.normal_update()
if sum((f.normal.x for f in bm.faces)) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
me = bpy.data.meshes.new("Cuello_rotulo"); bm.to_mesh(me); bm.free(); me.materials.append(MT["letras"]); col.objects.link(bpy.data.objects.new("Cuello_rotulo", me))
# ---------------------------------------------------------------- jerarquia
raiz = bpy.data.objects.new("granada", None); raiz.empty_display_size = .03; col.objects.link(raiz)
for o in col.objects:
    if o != raiz: o.parent = raiz
bpy.data.orphans_purge(do_recursive=True)
# ---------------------------------------------------------------- estudio
est = bpy.data.collections.new("Estudio"); sc.collection.children.link(est); w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.78, .79, .80, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8
def luz(n, p, e, t): l = bpy.data.lights.new(n, 'AREA'); l.energy = e; l.size = t; o = bpy.data.objects.new(n, l); est.objects.link(o); o.location = p; o.rotation_euler = (-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
luz("clave", (.35, -.25, .45), 5, .3); luz("relleno", (.5, .4, .05), 1.4, .5); luz("contra", (-.5, .1, .4), 4, .3); luz("contra2", (-.4, -.5, .1), 1.5, .4)
c = bpy.data.cameras.new("cam"); o = bpy.data.objects.new("cam", c); est.objects.link(o); sc.camera = o; c.clip_start = .01
sc.unit_settings.length_unit = 'MILLIMETERS'; bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "granada.blend"), compress=True)
V = [o.matrix_world @ Vector(q) for o in col.objects if o.type == 'MESH' for q in o.bound_box]; print("GRANADA mm", [round((max(v[i] for v in V)-min(v[i] for v in V))*1000, 1) for i in range(3)], {o.name: len(o.data.polygons) for o in col.objects if o.type == 'MESH'})
