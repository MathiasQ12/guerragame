"""Pistola inteligente (utileria para el juego; solo forma exterior). Metros, canon hacia -Y, Z arriba, origen en la empunadura: encaja en "socket_arma".
blender -b --factory-startup --python build_pistola.py   -> pistola.blend
Las siluetas se dan en pixeles de la foto de referencia (u hacia atras, v hacia abajo) y P() las pasa a metros."""
import bpy, bmesh, os, math
from math import sin, cos, pi, radians
from mathutils import Vector
OUT = os.path.dirname(os.path.abspath(__file__)); K = .000376; U0, V0 = 392, 240          # origen: donde la mano enguantada deja libre la corredera
P = lambda u, v: ((u-U0)*K, (V0-v)*K)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; col = bpy.data.collections.new("Pistola"); sc.collection.children.link(col)
srgb = lambda h: tuple((c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4) for c in (int(h[i:i+2], 16)/255 for i in (0, 2, 4)))
# ---------------------------------------------------------------- materiales
MT = {}
def mat(n, hexc, rough, metal=0, grano=0, esc=2500, canto=None, emi=0):
    m = bpy.data.materials.new("PI_"+n); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links.new; b = next(x for x in N if x.type == 'BSDF_PRINCIPLED')
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60; nz.inputs['Detail'].default_value = 6; L(tc.outputs['Object'], nz.inputs[0])
    def mix(f, A, B):
        x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'
        for v, i in ((f, 0), (A, 6), (B, 7)):
            if isinstance(v, bpy.types.NodeSocket): L(v, x.inputs[i])
            else: x.inputs[i].default_value = v if i == 0 else (*v, 1)
        return x.outputs[2]
    def rng(s, a, c, lo, hi):
        r = N.new('ShaderNodeMapRange'); L(s, r.inputs[0])
        for i, v in enumerate((a, c, lo, hi)): r.inputs[i+1].default_value = v
        return r.outputs[0]
    c = srgb(hexc); col_ = mix(rng(nz.outputs[0], .3, .7, 0, 1), [x*.9 for x in c], [min(1, x*1.1) for x in c])
    if canto:                               # desgaste fino solo en las aristas
        bv = N.new('ShaderNodeBevel'); bv.samples = 8; bv.inputs[0].default_value = .0007; g = N.new('ShaderNodeNewGeometry'); d = N.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; L(bv.outputs[0], d.inputs[0]); L(g.outputs['Normal'], d.inputs[1])
        q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; L(rng(d.outputs['Value'], .995, .93, 0, .55), q.inputs[0]); L(rng(nz.outputs[0], .42, .62, .1, 1), q.inputs[1]); col_ = mix(q.outputs[0], col_, srgb(canto))
    L(col_, b.inputs['Base Color']); L(rng(nz.outputs[0], .3, .7, rough-.05, rough+.05), b.inputs['Roughness']); b.inputs['Metallic'].default_value = metal
    if grano:
        n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = esc; n2.inputs['Detail'].default_value = 2; L(tc.outputs['Object'], n2.inputs[0]); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = grano; bp.inputs['Distance'].default_value = .0002
        L(n2.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    m.diffuse_color = (*c, 1); MT[n] = m
mat("corredera", "3B3C3F", .36, .55, .12, 3000, "9A9DA1"); mat("polimero", "3A3B3E", .46, 0, .30, 2600, "77797D"); mat("panel", "202124", .24, .35, .06, 3000, "6E7176")
mat("oscuro", "17181A", .55, 0, .2); mat("acero", "7C7E82", .30, .95, .05, 2000, "C4C6C8"); mat("inserto", "77777C", .36, .8, .08, 2500, "B0B2B5")
mat("rojo", "C4281E", .38); mat("blanco", "D9DCD6", .5); mat("letras", "8E9195", .45)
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
def malla(nom, bm, m, padre=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(nom, me); col.objects.link(o)
    for x in (m if isinstance(m, list) else [m]): me.materials.append(MT[x])
    return o
def prisma(nom, pts, x0, x1, m):            # silueta lateral extruida a lo ancho
    bm = bmesh.new(); q = [P(*p) for p in redondea(pts)]; a = [bm.verts.new((x0, *p)) for p in q]; b = [bm.verts.new((x1, *p)) for p in q]; bm.faces.new(a); bm.faces.new(b)
    for i in range(len(q)): j = (i+1) % len(q); bm.faces.new((a[i], a[j], b[j], b[i]))
    return malla(nom, bm, m)
def perfil(nom, sec, u0, u1, m):            # seccion transversal (x mm, v) extruida a lo largo
    bm = bmesh.new(); s = redondea(sec); y0, y1 = P(u0, 0)[0], P(u1, 0)[0]; a = [bm.verts.new((x/1000, y0, P(0, v)[1])) for x, v in s]; b = [bm.verts.new((x/1000, y1, P(0, v)[1])) for x, v in s]; bm.faces.new(a); bm.faces.new(b)
    for i in range(len(s)): j = (i+1) % len(s); bm.faces.new((a[i], a[j], b[j], b[i]))
    return malla(nom, bm, m)
def tubo(nom, u0, u1, v, r, m, x=0, n=40, eje='Y'):
    bm = bmesh.new(); pts = lambda t: [((x+r*cos(2*pi*i/n)), P(t, 0)[0], P(0, v)[1]+r*sin(2*pi*i/n)) for i in range(n)]
    if eje == 'X': y, z = P(x, v); pts = lambda t: [(t, y+r*cos(2*pi*i/n), z+r*sin(2*pi*i/n)) for i in range(n)]
    a = [bm.verts.new(p) for p in pts(u0)]; b = [bm.verts.new(p) for p in pts(u1)]; bm.faces.new(a); bm.faces.new(b)
    for i in range(n): j = (i+1) % n; bm.faces.new((a[i], a[j], b[j], b[i]))
    return malla(nom, bm, m)
def aplica(o):
    bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; return o
def corta(o, *cs, op='DIFFERENCE', borra=True):
    for c in cs: b = o.modifiers.new("b", 'BOOLEAN'); b.operation = op; b.solver = 'EXACT'; b.object = c; aplica(o)
    if borra: [bpy.data.objects.remove(c) for c in cs]
    return o
def copia(o, nom): n = bpy.data.objects.new(nom, o.data.copy()); col.objects.link(n); return n
def canto(o, w=.0005, s=3, ang=32):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-6); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=2e-6); bmesh.ops.dissolve_limit(bm, angle_limit=radians(.6), verts=bm.verts, edges=bm.edges, delimit={'MATERIAL'}); bm.to_mesh(o.data); bm.free()
    b = o.modifiers.new("bisel", 'BEVEL'); b.width = w; b.segments = s; b.limit_method = 'ANGLE'; b.angle_limit = radians(ang); b.harden_normals = True; b.miter_outer = 'MITER_ARC'
    o.data.polygons.foreach_set("use_smooth", [True]*len(o.data.polygons)); return o
W = 12.5
def seccion(d=0):                           # corredera: hombros inclinados y techo plano; d = rebaje en mm
    k = d/(K*1000); return [(-W+d, 125), (-W+d, 62+k*.3, 7), (-8.2+d*.6, 40+k, 5), (8.2-d*.6, 40+k, 5), (W-d, 62+k*.3, 7), (W-d, 125)]
# ---------------------------------------------------------------- corredera
SILC = [(41, 40, 3), (402, 40, 14), (430, 58, 30), (450, 96), (450, 104.5), (35, 104.5, 2)]
def bloque(nom, d, m): o = perfil(nom, seccion(d), 20, 470, m); return corta(o, prisma("t", SILC, -.03, .03, m), op='INTERSECT')
cor = bloque("Corredera", 0, "corredera"); nucleo = bloque("n", .7, "panel")
PAN = [(232, 20), (392, 20), (402, 93, 5), (216, 93, 6)]
caja = prisma("c", PAN, -.03, .03, "panel"); marco = copia(caja, "m"); corta(marco, bloque("n2", 1.3, "panel")); corta(cor, marco)
pan = corta(nucleo, prisma("c2", [(233.5, 20), (390.5, 20), (400, 91.6, 5), (218, 91.6, 6)], -.03, .03, "panel"), op='INTERSECT'); pan.name = "Corredera_panel"; bpy.data.objects.remove(caja)
VEN = [(243, 48, 3), (316, 48, 3), (316, 82, 4), (243, 82, 4)]      # ventana de expulsion, lado derecho
for o in (cor, pan): corta(o, prisma("v", VEN, -.03, -.0045, "oscuro"))
corta(cor, tubo("h", 20, 75, 67, .0069, "oscuro"), tubo("h", 20, 60, 93, .0030, "oscuro"))
canto(cor); canto(pan, .0003)
rec = prisma("Recamara", [(244, 50), (315, 50), (315, 81), (244, 81)], -.0098, .002, "acero"); corta(rec, prisma("r", [(262, 78), (300, 78), (300, 90), (262, 90)], -.02, .02, "acero")); canto(rec, .0004)
can = tubo("Canon", 34, 200, 67, .0060, "acero", n=56); corta(can, tubo("a", 20, 120, 67, .0032, "oscuro", n=40)); canto(can, .0005)
anima = tubo("Canon_fondo", 110, 118, 67, .0031, "oscuro"); guia = tubo("Guia", 39, 70, 93, .0025, "acero"); canto(guia, .0005)
# miras
al = prisma("Alza", [(352, 43), (358, 31, 3), (404, 31, 4), (410, 43)], -.0085, .0085, "oscuro"); corta(al, perfil("m", [(-1.7, 20), (1.7, 20), (1.7, 35.5), (-1.7, 35.5)], 340, 420, "oscuro")); canto(al, .0005)
gm = prisma("Punto_mira", [(45, 42), (49, 32, 2), (62, 32, 3), (72, 42)], -.0017, .0017, "oscuro"); canto(gm, .0004)
for x in (-.0048, .0048): tubo("Alza_punto", 404, 404.8, 36, .0011, "blanco", x=x, n=20)
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=.0010); bmesh.ops.translate(bm, verts=bm.verts, vec=(0, P(64, 0)[0], P(0, 35.6)[1])); malla("Punto_mira_punto", bm, "blanco")
# banda roja del seguro
br = perfil("b", seccion(-.07), 418, 470, "rojo"); corta(br, prisma("t", [(416, 98.5), (451.3, 95.5), (451.6, 104), (417, 107)], -.03, .03, "rojo"), op='INTERSECT'); br.name = "Banda_roja"; canto(br, .0003)
# ---------------------------------------------------------------- armazon
arm = prisma("Armazon", [(35, 105.6), (400, 105.6), (400, 150), (345, 151), (196, 151, 8), (171, 157, 14), (82, 139, 26), (38, 118, 6)], -.0125, .0125, "polimero")
corta(arm, *[prisma("s", [(48, 112.6), (300, 112.6), (300, 114.0), (48, 114.0)], s*.0121, s*.02, "oscuro") for s in (1, -1)])
for s in (1, -1): corta(arm, prisma("s", [(327, 104), (366, 104), (369, 120, 4), (329, 120, 4)], s*.0112, s*.02, "oscuro"))
canto(arm, .0011, 4)
prisma("Rail", [(40, 100), (444, 100), (444, 110), (40, 110)], -.0112, .0112, "oscuro")          # cierra la rendija entre corredera y armazon
gd = prisma("Guardamonte", [(158, 139), (196, 139), (199, 151, 4), (230, 200, 12), (318, 187), (350, 183), (352, 206, 4), (222, 222, 8), (206, 218, 12)], -.0062, .0062, "polimero"); canto(gd, .0016, 4)
ig = prisma("Guardamonte_inserto", [(231, 199.2, 3), (322, 186.2, 5), (344, 180), (344, 208.4), (223, 223.2, 7), (215, 219, 4)], -.0068, .0068, "inserto"); canto(ig, .0012, 4)
for s in (1, -1):
    ret = prisma("Reten", [(329, 105.8, 1), (364, 105.8, 1), (366, 117.5, 4), (331, 117.5, 4)], *sorted((s*.0105, s*.0136)), "oscuro")
    corta(ret, *[prisma("e", [(k, 104), (k+1.8, 104), (k+3, 116), (k+1.2, 116)], *sorted((s*.0132, s*.015)), "oscuro") for k in (336, 341, 346, 351, 356)]); canto(ret, .0003, 2)
    for u, v, r in ((292, 128, .0017), (425, 124, .0017)): pn = tubo("Pasador", *sorted((s*.0115, s*.0127)), v, r, "acero", x=u, n=24, eje='X'); canto(pn, .0002, 2)
gat = prisma("Gatillo", [(243, 145), (277, 145), (275, 163, 14), (266, 184, 18), (250, 201, 4), (243, 198, 3), (252, 180, 16), (250, 163, 12)], -.0038, .0038, "oscuro"); canto(gat, .0011, 4)
# ---------------------------------------------------------------- empunadura: secciones superelipticas a lo largo del mango
def cat(T, t):                              # Catmull-Rom con claves no uniformes
    n = len(T); i = max(0, min(n-2, next((j-1 for j in range(1, n) if t <= T[j][0]), n-2))); (a, p), (b, q) = T[i], T[i+1]; h = b-a; k = (t-a)/h
    d = lambda j: (T[min(j+1, n-1)][1]-T[max(j-1, 0)][1])/(T[min(j+1, n-1)][0]-T[max(j-1, 0)][0]); m0, m1 = d(i)*h, d(i+1)*h
    return (2*k**3-3*k*k+1)*p+(k**3-2*k*k+k)*m0+(-2*k**3+3*k*k)*q+(k**3-k*k)*m1
FR = [(0, 316), (.10, 318), (.20, 324), (.32, 331), (.45, 335), (.62, 336), (.80, 339), (1, 345)]; TR = [(0, 451), (.05, 450.5), (.14, 442), (.24, 437.5), (.38, 439), (.55, 445), (.75, 453), (1, 461)]
AN = [(0, 12.54), (.18, 12.62), (.34, 13.3), (.52, 14.0), (.75, 14.5), (1, 14.2)]; EX = [(0, 14), (.10, 10), (.20, 6), (.34, 3.6), (.55, 3.0), (1, 3.2)]
VF = lambda t: 106+t*(350-106); VT_ = lambda t: 106+t*(314-106)
def punto(t, a, inf=0):
    f = Vector(P(cat(FR, t), VF(t))); b = Vector(P(cat(TR, t), VT_(t))); c = (f+b)/2; e = (b-f)/2; n = cat(EX, t); s, k = sin(a), cos(a); w = cat(AN, t)/1000
    x = w*math.copysign(abs(s)**(2/n), s); y = math.copysign(abs(k)**(2/n), k); r = c+e*y
    if inf: q = Vector((s/w, k/e.length)).normalized(); x += inf*q.x; r = r+e.normalized()*inf*q.y
    return Vector((x, r.x, r.y))
g01 = lambda x: math.exp(-x*x)
def relieve(t, a):
    y = cos(a); y = math.copysign(abs(y)**(2/cat(EX, t)), y); f = .42-1.45*t+.45*t*t
    return -.00055*g01((y-f)/.017)*max(0, min(1, (t-.185)/.03))          # junta curva que separa el lomo trasero
def angulos(t, na):                         # reparte los vertices por longitud de arco
    D = 1440; Q = [punto(t, 2*pi*i/D) for i in range(D+1)]; S = [0]
    for a, b in zip(Q, Q[1:]): S.append(S[-1]+(b-a).length)
    R = []; i = 0
    for j in range(na):
        l = S[-1]*j/na
        while S[i+1] < l: i += 1
        R.append(2*pi*(i+(l-S[i])/max(1e-12, S[i+1]-S[i]))/D)
    return R
def mango(nom, t0, t1, nt, na, m, inf=0, rel=True, r=.0008):
    bm = bmesh.new(); R = []
    L_ = .092*(t1-t0); fil = [t0+(t1-t0)*i/nt for i in range(nt+1)]
    for t in fil:
        fin = min((t-t0), (t1-t))*.092; red = -(r-math.sqrt(max(0, r*r-(r-fin)**2))) if fin < r else 0
        R.append([bm.verts.new(punto(t, a, inf+red+(relieve(t, a) if rel else 0))) for a in angulos(t, na)])
    for A, B in zip(R, R[1:]):
        for j in range(na): k = (j+1) % na; bm.faces.new((A[j], A[k], B[k], B[j]))
    bm.faces.new(R[0]); bm.faces.new(R[-1]); o = malla(nom, bm, m); o.data.polygons.foreach_set("use_smooth", [True]*len(o.data.polygons)); return o
mg = mango("Empunadura", 0, .955, 260, 400, "polimero"); mango("Cargador_junta", .94, .97, 4, 120, "oscuro", -.0012, False, .0001); base = mango("Cargador", .966, 1.045, 24, 160, "polimero", -.0002, False, .0012)
for s in (1, -1):                           # inserto inferior y boton del cargador
    ins = prisma("Cargador_boton", [(392, 318, 5), (440, 303, 6), (445, 314, 5), (397, 329, 5)], *sorted((s*.0100, s*.0147)), "oscuro"); canto(ins, .0006, 3)
# ---------------------------------------------------------------- rotulos propios
def texto(t, u, v, alto, s):
    c = bpy.data.curves.new("t", 'FONT'); c.body = t; c.size = alto; c.extrude = .00006; c.resolution_u = 3; c.space_character = 1.08; o = bpy.data.objects.new("t", c); col.objects.link(o); o.scale = (1.25, 1, 1); bpy.context.view_layer.update()
    y, z = P(u, v); o.rotation_euler = (pi/2, 0, s*pi/2); o.location = (s*.01254, y, z); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.transform(o.matrix_world); bpy.data.objects.remove(o)
    r = bpy.data.objects.new("Corredera_rotulo", me); col.objects.link(r); me.materials.clear(); me.materials.append(MT["letras"]); return r
for s in (1, -1):
    a, b = (66, 172) if s > 0 else (205, 99)
    texto("GUERRA G1", a, 89, .0050, s); texto("SMART", b, 83.5, .0021, s); texto("SYSTEM", b, 89, .0021, s)
# ---------------------------------------------------------------- jerarquia: piezas moviles
raiz = bpy.data.objects.new("pistola", None); raiz.empty_display_size = .03; col.objects.link(raiz)
for o in col.objects:
    if o != raiz: o.parent = raiz
for o in bpy.data.objects:
    if o.type == 'MESH' and not o.users_collection: bpy.data.objects.remove(o)
bpy.data.orphans_purge(do_recursive=True)
# ---------------------------------------------------------------- estudio
est = bpy.data.collections.new("Estudio"); sc.collection.children.link(est); w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.78, .79, .80, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8
def luz(n, p, e, t): l = bpy.data.lights.new(n, 'AREA'); l.energy = e; l.size = t; o = bpy.data.objects.new(n, l); est.objects.link(o); o.location = p; o.rotation_euler = (-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
luz("clave", (.35, -.25, .55), 5, .35); luz("relleno", (.6, .35, .05), 1.6, .5); luz("contra", (-.5, .1, .4), 4, .3); luz("contra2", (-.4, -.5, .1), 1.5, .4)
c = bpy.data.cameras.new("cam"); o = bpy.data.objects.new("cam", c); est.objects.link(o); sc.camera = o; c.clip_start = .01
sc.unit_settings.length_unit = 'MILLIMETERS'; bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "pistola.blend"), compress=True)
V = [o.matrix_world @ Vector(q) for o in col.objects if o.type == 'MESH' for q in o.bound_box]; print("PISTOLA mm", [round((max(v[i] for v in V)-min(v[i] for v in V))*1000, 1) for i in range(3)], "piezas", len(col.objects))
for o in col.objects:
    if o.type == 'MESH' and len(o.data.polygons) < 4: print("OJO pieza vacia", o.name)
