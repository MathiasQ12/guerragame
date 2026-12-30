"""Fusil con guardamanos tubular y culata de tubos (utileria para el juego; solo forma exterior). Metros, canon hacia -Y, Z arriba, origen en la empunadura: encaja en "socket_arma".
blender -b --factory-startup --python build_fusil.py   -> fusil.blend
Las medidas van en mm: f = hacia delante desde la empunadura, z = arriba; el lado derecho del arma es -X."""
import bpy, bmesh, os, math
from math import sin, cos, pi, radians
from mathutils import Vector
OUT = os.path.dirname(os.path.abspath(__file__)); B = 62      # B = altura del eje del canon
P = lambda f, z: (-f/1000, z/1000)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; col = bpy.data.collections.new("Fusil"); sc.collection.children.link(col)
srgb = lambda h: tuple((c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4) for c in (int(h[i:i+2], 16)/255 for i in (0, 2, 4)))
# ---------------------------------------------------------------- materiales
MT = {}
def mat(n, hexc, rough, metal=0, grano=0, esc=2500, canto=None, emi=0):
    m = bpy.data.materials.new("FU_"+n); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links.new; b = next(x for x in N if x.type == 'BSDF_PRINCIPLED')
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
mat("metal", "2A2B2E", .42, .45, .10, 3000, "7E8186"); mat("tubo", "242528", .50, .30, .12, 3200, "6C6F74"); mat("canon", "1F2023", .38, .70, .06, 3000, "85888D"); mat("polimero", "202123", .62, 0, .45, 1800, "55575B")
mat("oscuro", "0D0E0F", .65, 0, .1); mat("acero", "85878B", .30, .95, .05, 2000, "C4C6C8"); mat("letras", "8E9195", .5)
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
def prisma(nom, pts, x0, x1, m):            # silueta lateral (f, z, radio) extruida de x0 a x1 mm
    x0, x1 = x0/1000, x1/1000
    bm = bmesh.new(); q = [P(*p) for p in redondea(pts)]; a = [bm.verts.new((x0, *p)) for p in q]; b = [bm.verts.new((x1, *p)) for p in q]; bm.faces.new(a); bm.faces.new(b)
    for i in range(len(q)): j = (i+1) % len(q); bm.faces.new((a[i], a[j], b[j], b[i]))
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
def perfil(nom, sec, f0, f1, m):            # seccion transversal (x, z, radio) extruida a lo largo
    bm = bmesh.new(); s = redondea(sec); a, b = [[bm.verts.new((x/1000, -f/1000, z/1000)) for x, z in s] for f in (f0, f1)]; bm.faces.new(a); bm.faces.new(b)
    for i in range(len(s)): j = (i+1) % len(s); bm.faces.new((a[i], a[j], b[j], b[i]))
    return malla(nom, bm, m)
def torno(nom, pr, m, z=B, x=0, n=64):      # pr = [(f, radio), ...] girado sobre un eje paralelo al canon
    bm = bmesh.new(); R = [[bm.verts.new(((x+r*cos(2*pi*i/n))/1000, -f/1000, (z+r*sin(2*pi*i/n))/1000)) for i in range(n)] for f, r in pr]
    for a, b in zip(R, R[1:]):
        for i in range(n): j = (i+1) % n; bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(R[0]); bm.faces.new(R[-1]); return malla(nom, bm, m)
def eje(nom, f, z, r, x0, x1, m, n=32):     # cilindro atravesado (a lo ancho)
    bm = bmesh.new(); a, b = [[bm.verts.new((x/1000, (-f+r*cos(2*pi*i/n))/1000, (z+r*sin(2*pi*i/n))/1000)) for i in range(n)] for x in (x0, x1)]; bm.faces.new(a); bm.faces.new(b)
    for i in range(n): j = (i+1) % n; bm.faces.new((a[i], a[j], b[j], b[i]))
    return malla(nom, bm, m)
def broca(ang, f, r, z=B, lar=60, anc=0):   # cilindro (o ranura de largo anc) radial al canon para taladrar; ang 0 = derecha, 90 = arriba
    d = Vector((-cos(radians(ang)), 0, sin(radians(ang)))); u = Vector((0, 1, 0)); v = d.cross(u); bm = bmesh.new(); n = 32; c = Vector((0, -f, z)); R = []
    for l in (4, lar): R.append([bm.verts.new((c+d*l+u*(r*cos(2*pi*i/n)+(anc/2 if cos(2*pi*i/n) > 0 else -anc/2))+v*r*sin(2*pi*i/n))/1000) for i in range(n)])
    bm.faces.new(R[0]); bm.faces.new(R[1])
    for i in range(n): j = (i+1) % n; bm.faces.new((R[0][i], R[0][j], R[1][j], R[1][i]))
    return malla("b", bm, "oscuro")
def barra(nom, pts, r, m, cerrada=False, radio=12):      # tubo doblado por una ruta (x, f, z)
    q = [Vector((x, -f, z)) for x, f, z in pts]; R = []; N = len(q)
    for i, c in enumerate(q):
        if not cerrada and i in (0, N-1): R.append(c); continue
        a, b = q[i-1]-c, q[(i+1) % N]-c; d = min(radio, a.length*.45, b.length*.45); a.normalize(); b.normalize(); R += [(c+a*d)*(1-t)**2+c*2*t*(1-t)+(c+b*d)*t*t for t in (k/8 for k in range(9))]
    cu = bpy.data.curves.new("c", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r/1000; cu.bevel_resolution = 6; cu.use_fill_caps = True; sp = cu.splines.new('POLY'); sp.points.add(len(R)-1); sp.use_cyclic_u = cerrada
    for p, v in zip(sp.points, R): p.co = (*(v/1000), 1)
    t = bpy.data.objects.new("t", cu); col.objects.link(t); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t)
    o = bpy.data.objects.new(nom, me); col.objects.link(o); me.materials.clear(); me.materials.append(MT[m]); me.polygons.foreach_set("use_smooth", [True]*len(me.polygons)); return o
# ---------------------------------------------------------------- cajon superior
sup = perfil("Cajon_superior", [(-13, 44), (-13, 72, 7), (-8.5, 80, 2), (8.5, 80, 2), (13, 72, 7), (13, 44)], -44, 142, "metal")
corta(sup, prisma("v", [(14, 54, 2), (74, 54, 2), (74, 71, 2), (14, 71, 2)], -30, -7, "oscuro")); canto(sup, .0009, 3)
cie = prisma("Cerrojo", [(13, 53), (75, 53), (75, 72), (13, 72)], -10.6, 0, "acero"); corta(cie, prisma("r", [(50, 58), (68, 58), (68, 67), (50, 67)], -20, -9.4, "acero"), eje("r", 24, 62, 3, -20, -9.6, "acero")); canto(cie, .0004)
tapa = prisma("Tapa_ventana", [(15, 45.5), (73, 45.5), (73, 53), (15, 53)], -15.2, -12.8, "metal"); canto(tapa, .0005); t = torno("Tapa_eje", [(9, 1.6), (79, 1.6)], "canon", 46.5, -14.4, 20); canto(t, .0004)
dfl = prisma("Deflector", [(-4, 52, 3), (11, 54), (11, 72, 2), (4, 72, 4)], -18, -12, "metal"); canto(dfl, .0022, 4)
em = eje("Empujador", -24, 61, 7.5, -21, -10, "metal"); canto(em, .0010); em = eje("Empujador_boton", -24, 61, 5.4, -25.5, -20, "canon"); canto(em, .0009)
riel = perfil("Riel", [(-7.8, 79), (-7.8, 83), (-10.6, 85.6), (-10.6, 87), (-8.6, 89), (8.6, 89), (10.6, 87), (10.6, 85.6), (7.8, 83), (7.8, 79)], -40, 140, "metal")
corta(riel, *[prisma("d", [(f, 85.8), (f+5.2, 85.8), (f+5.2, 95), (f, 95)], -20, 20, "metal") for f in range(-34, 134, 10)]); canto(riel, .0004, 2)
pal = prisma("Palanca_carga", [(-56, 72, 1.5), (-40, 72), (-40, 79), (-56, 79, 1.5)], -17, 17, "metal"); canto(pal, .0010)
# ---------------------------------------------------------------- cajon inferior y brocal
inf = prisma("Cajon_inferior", [(-46, 45), (-46, 26, 8), (-24, 17, 10), (18, 15, 3), (24, 21, 4), (90, 21), (142, 30), (142, 45)], -11.5, 11.5, "metal")
cor = prisma("z", [(-46, 45), (-46, 38, 4), (142, 38), (142, 45)], -12.8, 12.8, "metal"); corta(inf, cor, op='UNION')
bro = prisma("z", [(84, 44), (84, -8, 2), (90, -11, 2), (148, -19, 3), (151, -14, 3), (147, 44)], -14.6, 14.6, "metal"); corta(inf, bro, op='UNION')
corta(inf, prisma("z", [(89, 30), (89, -40), (145, -40), (145, 30)], -11.4, 11.4, "oscuro"))
corta(inf, *[prisma("z", [(94, 33, 3), (94, -3, 3), (140, -9, 3), (140, 33, 3)], *x, "metal") for x in ((-20, -14.1), (14.1, 20))]); canto(inf, .0010, 3)
anl = eje("Pasador_delantero", 134, 39, 4, -15.3, 15.3, "canon"); canto(anl, .0006); p = eje("Pasador_trasero", -30, 39, 4, -14, 14, "canon"); canto(p, .0006)
for f, z in ((38, 33), (60, 31)): p = eje("Pasador", f, z, 2, -12.1, 12.1, "acero", 20); canto(p, .0003, 2)
ret = eje("Reten_cargador", 79, 33, 4.6, -15.4, -10, "canon"); canto(ret, .0006); v = prisma("Reten_valla", [(69, 27, 3), (71, 27), (71, 39), (86, 39), (86, 41, 1), (69, 41, 2)], -14.6, -11, "metal"); canto(v, .0006)
sel = eje("Selector", -6, 32, 5, -13.4, 13.4, "canon"); canto(sel, .0006); sl = prisma("Selector_palanca", [(-10, 35.5, 3), (-10, 28.5, 3), (14, 29.5, 2.5), (14, 34, 2.5)], 12.4, 15.6, "canon"); canto(sl, .0008); si = prisma("Selector_marca", [(-7, 32.8), (-7, 31.2), (1, 31.2), (1, 32.8)], -13.8, -13, "acero")
rc = prisma("Reten_cierre", [(72, 52, 3), (72, 40, 2), (78, 40), (78, 30, 2), (86, 30, 2), (86, 52, 3)], 12.4, 15.4, "canon"); canto(rc, .0007)
gd = prisma("Guardamonte", [(18, 17), (24, 17), (31, -5, 7), (78, -8.5, 5), (85, -4), (85, -8), (79, -13, 4), (27, -9, 9)], -5.5, 5.5, "metal"); canto(gd, .0010, 3)
gat = prisma("Gatillo", [(41, 23), (55, 23), (53, 12, 8), (52, 4, 6), (57, -4, 1.5), (54, -5.5, 1.5), (47, 1, 8), (45, 12, 10)], -3.4, 3.4, "canon"); canto(gat, .0012, 4)
# ---------------------------------------------------------------- empunadura: secciones superelipticas
def suave(T, t):
    i = max(j for j in range(len(T)-1) if T[j][0] <= t); (a, p), (b, q) = T[i], T[i+1]; k = (t-a)/(b-a); return p+(q-p)*k*k*(3-2*k)
FR = [(0, 25), (.12, 19), (.3, 17.5), (.55, 11), (1, -2)]; TR = [(0, -30), (.10, -27), (.28, -29), (.6, -39), (1, -52)]; AN = [(0, 11.5), (.2, 12.6), (.6, 14.4), (1, 14.2)]
bm = bmesh.new(); R = []; NT, NA = 90, 96
for i in range(NT+1):
    t = i/NT; f0, f1, w = suave(FR, t), suave(TR, t), suave(AN, t); red = 1.8-math.sqrt(max(0, 1.8**2-(1.8-min(1.8, (1-t)*106))**2)); c, e = (f0+f1)/2, (f0-f1)/2-red; w -= red; an = []
    for j in range(NA):
        a = 2*pi*j/NA; s, k = sin(a), cos(a); x = w*math.copysign(abs(s)**(2/3), s); y = c+e*math.copysign(abs(k)**(2/2.7), k); an.append(bm.verts.new((x/1000, -y/1000, (18-106*t-5*t*(y-c)/e)/1000)))
    R.append(an)
for a, b in zip(R, R[1:]):
    for j in range(NA): k = (j+1) % NA; bm.faces.new((a[j], a[k], b[k], b[j]))
bm.faces.new(R[0]); bm.faces.new(R[-1]); mg = malla("Empunadura", bm, "polimero")
corta(mg, *[prisma("z", [(30, z), (30, z-1.3), (-70, z-1.3), (-70, z)], *x, "polimero") for z in range(-20, -72, -6) for x in ((-30, -13.4), (13.4, 30))]); canto(mg, .0004, 2, 40)
# ---------------------------------------------------------------- canon y guardamanos
can = torno("Canon", [(120, 11), (440, 11), (445, 9.6), (690, 9.6)], "canon"); canto(can, .0006)
gas = torno("Tubo_gas", [(130, 2.6), (470, 2.6)], "acero", B+17, n=20)
an = torno("Anillo", [(141, 24), (141, 30.5), (163, 30.5), (163, 28), (167, 28), (167, 31), (186, 31), (186, 24)], "metal"); canto(an, .0009, 3)
for a in (20, 140, 260): b = broca(a, 176, 2.6, lar=31.8); b.name = "Anillo_tornillo"; b.data.materials[0] = MT["acero"]
gm = torno("Guardamanos", [(186, 29.2), (456, 29.2)], "tubo", n=128); corta(gm, torno("z", [(180, 26.4), (470, 26.4)], "oscuro", n=128))
corta(gm, *[broca(a, f, 5.6) for a in (48, 132) for f in (330, 354, 378, 402, 426)], *[broca(a, f, 2.3) for a in (4, 176, 270) for f in (214, 266, 318, 370, 422)]); canto(gm, .0007, 2)
# ---------------------------------------------------------------- toma de gases, mira delantera y anilla
blq = prisma("Bloque_gases", [(459, 42, 3), (508, 42, 3), (508, 76, 5), (500, 86, 3), (464, 86, 3), (459, 80, 2)], -15, 15, "metal"); corta(blq, prisma("z", [(478, 30), (484, 30), (484, 47), (478, 47)], -30, 30, "metal")); canto(blq, .0014, 3)
for f, z in ((466, 50), (466, 75), (500, 50)):
    b = eje("Bloque_tornillo", f, z, 3.6, -16.4, -14, "canon"); corta(b, eje("z", f, z, 1.9, -20, -15.4, "oscuro", 6)); canto(b, .0004, 2)
barra("Anilla", [(-21, 467, 47), (-21, 497, 47), (-21, 497, 78), (-21, 467, 78)], 2.3, "canon", True, 6)
for z in (47, 78): e = prisma("Anilla_soporte", [(476, z-4, 2), (489, z-4, 2), (489, z+4, 2), (476, z+4, 2)], -22.5, -14, "metal"); canto(e, .0008)
pom = eje("Bloque_pomo", 497, 36, 5.5, -11, 11, "canon"); canto(pom, .0010); pp = prisma("Bloque_pata", [(490, 44), (490, 35, 3), (504, 35, 3), (504, 44)], -7, 7, "metal"); canto(pp, .0008)
mb = prisma("Mira_base", [(468, 85), (500, 85), (498, 94, 3), (471, 94, 3)], -10, 10, "metal"); canto(mb, .0010)
md = prisma("Mira_delantera", [(476, 90), (492, 90), (490, 106, 3), (490, 128, 3), (472, 128, 2), (472, 118, 2), (479, 112, 4)], -7.5, 7.5, "metal")
corta(md, prisma("z", [(460, 108), (510, 108), (510, 140), (460, 140)], -4.2, 4.2, "metal"), *[prisma("z", [(488.9, z), (495, z), (495, z+1.3), (488.9, z+1.3)], -20, 20, "metal") for z in range(110, 127, 3)], *[prisma("z", [(465, z), (473.1, z), (473.1, z+1.3), (465, z+1.3)], -20, 20, "metal") for z in (120, 123)]); canto(md, .0006, 2)
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=.0013, radius2=.0009, depth=.016); bmesh.ops.translate(bm, verts=bm.verts, vec=(0, -.483, .114)); malla("Mira_punto", bm, "acero"); b = eje("Mira_eje", 484, 98, 3.2, -10.5, 10.5, "canon"); canto(b, .0005)
# ---------------------------------------------------------------- alza plegable
ab = prisma("Alza_base", [(-34, 84), (-6, 84), (-6, 94, 3), (-34, 94, 3)], -13, 13, "metal"); canto(ab, .0010); ap = prisma("Alza_brazo", [(-26, 92), (-14, 92), (-16, 108, 3), (-24, 108, 3)], -5, 5, "metal"); canto(ap, .0010)
ar = torno("Alza_aro", [(-24, 8.5), (-16, 8.5)], "metal", 114, n=40); corta(ar, torno("z", [(-30, 2.6), (0, 2.6)], "oscuro", 114, n=32)); canto(ar, .0008); ak = eje("Alza_rueda", -20, 97, 6, 5, 16, "canon", 20); canto(ak, .0006, 2); ak = eje("Alza_tornillo", -20, 89, 3.5, -16, -12, "canon"); canto(ak, .0005)
# ---------------------------------------------------------------- bocacha
bo = torno("Bocacha", [(668, 12.4), (704, 12.8), (712, 11.2), (724, 11.2), (806, 14.4), (816, 14.4)], "canon", n=96); corta(bo, torno("z", [(712, 6.4), (806, 9.2), (830, 10.2)], "oscuro", n=64))
corta(bo, *[broca(a, 763, 2.0, lar=40, anc=72) for a in range(30, 390, 60)]); canto(bo, .0006, 2); torno("Bocacha_fondo", [(706, 6.6), (713, 6.6)], "oscuro")
aro = torno("Bocacha_arandela", [(662, 11.4), (668, 11.4)], "canon"); canto(aro, .0006)
# ---------------------------------------------------------------- culata de tubos
pl = prisma("Culata_placa", [(-44, 78, 6), (-52, 78, 6), (-52, 20, 5), (-44, 20, 5)], -14.5, 14.5, "metal"); canto(pl, .0012)
tu = torno("Culata_tuerca", [(-66, 17), (-52, 17)], "metal"); corta(tu, *[broca(a, -62, 2.2, lar=30, anc=6) for a in range(0, 360, 60)]); canto(tu, .0006, 2)
tb = torno("Culata_tubo", [(-276, 14.2), (-52, 14.2)], "tubo"); canto(tb, .0008)
barra("Culata_varilla", [(0, -46, 40), (0, -272, 40)], 4.2, "tubo"); barra("Culata_puntal", [(0, -46, 27), (0, -160, 27), (0, -222, -14), (0, -274, -14)], 8.2, "tubo", radio=30)
for z, r in ((B, 18.5), (-14, 13)): a = torno("Culata_abrazadera", [(-272, r), (-248, r)], "metal", z); canto(a, .0018, 4)
ca = prisma("Cantonera", [(-262, 84, 9), (-286, 84, 7), (-284, 20), (-290, -34, 7), (-262, -34, 9)], -17, 17, "metal")
corta(ca, prisma("z", [(-266, 38, 5), (-279, 38, 4), (-280, 6, 4), (-266, 6, 5)], -30, 30, "metal"), *[prisma("z", [(-283.4+(20-z)*.09*(z < 20), z), (-296, z), (-296, z+2), (-283.4+(20-z)*.09*(z < 20), z+2)], -30, 30, "metal") for z in range(-26, 80, 7)]); canto(ca, .0012, 3)
# ---------------------------------------------------------------- cargador (no sale en la foto: pieza aparte que se puede ocultar)
cur = lambda s, z: s+(.0016*(z-5)**2 if z < 5 else 0)
zs = [28, 5, -20, -45, -70, -95, -120, -140]; cg = prisma("Cargador", [(cur(143, z), z) for z in zs]+[(cur(91, z), z-6) for z in zs[::-1]], -10.8, 10.8, "polimero")
corta(cg, *[prisma("z", [(cur(s, z), z) for z in zs[2:]]+[(cur(s+5, z), z) for z in zs[:1:-1]], *x, "polimero") for s in (102, 114, 126) for x in ((-20, -9.8), (9.8, 20))]); canto(cg, .0011, 3)
bs = prisma("Cargador_base", [(cur(147, -138), -137), (cur(147, -146), -148, 3), (cur(87, -146), -156, 3), (cur(87, -138), -145)], -13, 13, "polimero"); canto(bs, .0012, 3)
# ---------------------------------------------------------------- rotulo propio (la marca de la foto no se copia)
def texto(t, f, z, alto, s):
    c = bpy.data.curves.new("t", 'FONT'); c.body = t; c.size = alto/1000; c.extrude = .00008; c.resolution_u = 3; c.align_x = 'CENTER'; o = bpy.data.objects.new("t", c); col.objects.link(o)
    o.rotation_euler = (pi/2, 0, s*pi/2); o.location = (s*.01412, -f/1000, z/1000); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.transform(o.matrix_world); bpy.data.objects.remove(o)
    r = bpy.data.objects.new("Rotulo", me); col.objects.link(r); me.materials.clear(); me.materials.append(MT["letras"])
for s in (1, -1): texto("GUERRA", 117, 14, 9, s); texto("R1", 117, 3, 9, s)
# ---------------------------------------------------------------- jerarquia: piezas moviles
raiz = bpy.data.objects.new("fusil", None); raiz.empty_display_size = .03; col.objects.link(raiz)
for o in col.objects:
    if o != raiz: o.parent = raiz
for o in bpy.data.objects:
    if o.type == 'MESH' and not o.users_collection: bpy.data.objects.remove(o)
bpy.data.orphans_purge(do_recursive=True)
# ---------------------------------------------------------------- estudio
est = bpy.data.collections.new("Estudio"); sc.collection.children.link(est); w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.78, .79, .80, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8
def luz(n, p, e, t): l = bpy.data.lights.new(n, 'AREA'); l.energy = e; l.size = t; o = bpy.data.objects.new(n, l); est.objects.link(o); o.location = p; o.rotation_euler = (-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
luz("clave", (-.7, -.5, 1.0), 22, .7); luz("relleno", (-1.0, .7, .1), 8, .9); luz("contra", (.9, .2, .8), 16, .6); luz("contra2", (.8, -.9, .2), 6, .8)
c = bpy.data.cameras.new("cam"); o = bpy.data.objects.new("cam", c); est.objects.link(o); sc.camera = o; c.clip_start = .01
sc.unit_settings.length_unit = 'MILLIMETERS'; bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "fusil.blend"), compress=True)
V = [o.matrix_world @ Vector(q) for o in col.objects if o.type == 'MESH' for q in o.bound_box]; print("FUSIL mm", [round((max(v[i] for v in V)-min(v[i] for v in V))*1000, 1) for i in range(3)], "piezas", len(col.objects))
for o in col.objects:
    if o.type == 'MESH' and len(o.data.polygons) < 4: print("OJO pieza vacia", o.name)
