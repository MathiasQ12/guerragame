# ================================================================ PARTE 2: equipo tactico
HUESO = {}
# ---------------------------------------------------------------- chaleco portaplacas
fc = lambda v: (.122 if v < .40 else .122-.036*smooth01((v-.40)/.5))
front = pillow("Placa_frontal", (0, -.1, 1.215), X, Z, .244, .310, Y, CT_, .024, "cordura", rad=.028, cut=fc, edge=.014, wr=.002, its=60)
back = pillow("Placa_trasera", (0, .1, 1.225), X, Z, .250, .330, -Y, CT_, .024, "cordura", rad=.028, cut=fc, edge=.014, wr=.002, its=60)
VT = bvh_of(shirt_o, front, back)
ring = lambda z, r=.30, n=120: [Vector((r*cos(2*pi*i/n), -.03+r*.8*sin(2*pi*i/n), z)) for i in range(n)]
inw = lambda p: Vector((-p.x, -.03-p.y, 0)).normalized()
def torso_hit(tr, p, zz):       # ignora los brazos: rayo desde dentro hacia fuera
    d = -inw(p); o = Vector((0, -.03, zz)); best = None; q = o+d*.02
    for _ in range(6):
        h = tr.ray_cast(q, d, .30)[0]
        if not h or abs(h.x) > .178 or (h-o).length > .235: break
        best = h; q = h+d*.0008
    return best
def wrap(name, z, w, tr, off, m, nz_=12, n=120, its=8, cond=None):
    bm = bmesh.new(); G = []
    for j in range(nz_+1):
        zz = z+w*(j/nz_-.5); P = [torso_hit(tr, p, zz) for p in ring(zz, n=n)]; ok = [i for i, p in enumerate(P) if p]
        P = [p or P[min(ok, key=lambda k: min((k-i) % n, (i-k) % n))].copy() for i, p in enumerate(P)]
        for _ in range(its): P = [(P[i-1]+P[i]*2+P[(i+1) % n])/4 for i in range(n)]
        G.append([bm.verts.new(p-inw(p)*(off if 0 < j < nz_ else -.002)) for p in P])
    for a, b in zip(G, G[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if sum(p.normal.dot(-inw(p.center)) for p in me.polygons) < 0: me.flip_normals()
    return finish(me, name, m)
faja = wrap("Faja", 1.150, .125, VT, .007, "cordura")
VT2 = bvh_of(shirt_o, front, back, faja); FT_ = bvh_of(front, back, faja)
for z in (1.108, 1.142, 1.176):
    web("Molle_faja", [(p, inw(p)) for p in ring(z, n=200)], FT_, closed=True)
fr = lambda x0, x1, z, n=40: [(Vector((x0+(x1-x0)*i/n, -.6, z)), Y) for i in range(n+1)]
for z in (1.255, 1.290, 1.325): web("Molle_pecho", fr(-.095, .095, z), FT_)
# hombreras: siguen el hombro real
for s in (1, -1):
    G = [Vector((s*x, y, z)) for x, y, z in ((.066, -.17, 1.335), (.080, -.14, 1.390), (.092, -.085, 1.455), (.095, -.02, 1.475), (.090, .045, 1.440), (.072, .085, 1.360))]
    st = strap("Tirante", G, .052, "cordura", VT, .010, .002); st.modifiers["Bisel"].width = .0035
    strap("Tirante_cinta", G, .024, "cinta", VT, .0022, .0135)
    h = VT.ray_cast(Vector((s*.072, -.6, 1.352)), Y)[0]; buckle(frame(h+Vector((0, -.018, 0)), (0, -1, .35)), .034, .028)
bpy.context.view_layer.update()
def surf(x, z, tr=None): return (tr or VT2).ray_cast(Vector((x, -.6, z)), Y)[0]
def magpouch(M, w=.072, d=.040, h=.150, flap=True):
    o = rbox("Portacargador", (w, d, h), M, "cordura", .009, puff=.004, wr=.003)
    rbox("Portacargador_solapa", (w+.005, d+.010, h*.36), M @ TR(0, -.002, h*.35), "cordura", .010, puff=.003, wr=.002)
    webs_on(o, M, w*.92, (-h*.36, -h*.36+.034))
    for q in (1, -1): rbox("Portacargador_fuelle", (.008, d*.8, h*.92), M @ TR(q*(w/2+.002), .002, -.002), "oscuro", .003)
    rbox("Portacargador_cinta", (.022, .0035, h*.62), M @ TR(0, -d/2-.0105, h*.17), "oscuro", .0014); buckle(M @ TR(0, -d/2-.0125, h*.06), .028, .028)
    rbox("Portacargador_tirador", (.016, .0045, .026), M @ TR(0, -d/2-.011, -h*.13), "cinta", .0014)
def gp(M, w, d, h, m="cordura2", cross=False):
    o = rbox("Bolsa_GP", (w, d, h), M, m, .014, puff=.007, wr=.005); webs_on(o, M, w*.88, (-h*.30, -h*.30+.034))
    rbox("Bolsa_solapa", (w+.005, d+.007, h*.30), M @ TR(0, -.001, h*.36), m, .012, puff=.003, wr=.003)
    tube("Cremallera", [M @ Vector((x*(w/2+.004), y, h*.205)) for x, y in ((-1, d*.3), (-1.01, -d*.3), (-.85, -d/2-.006), (0, -d/2-.011), (.85, -d/2-.006), (1.01, -d*.3), (1, d*.3))], .0024, "oscuro", seg=8)
    rbox("Tirador", (.006, .0035, .024), M @ TR(w*.33, -d/2-.012, h*.13), "poli_verde", .0014, res=.02)
    if cross:
        rbox("Parche_medico", (.042, .003, .042), M @ TR(0, -d/2-.0115, h*.355), "poli_verde", .0014, res=.01)
        for a, b in ((.030, .010), (.010, .030)): rbox("Parche_cruz", (a, .003, b), M @ TR(0, -d/2-.0130, h*.355), "claro", .0012, res=.01)
for x, rz in ((-.079, -9), (0, 0), (.079, 9)):         # fila inferior: tres portacargadores dobles
    h = surf(x, 1.150); magpouch(TR(x, h.y-.021, 1.143, rx=2, rz=rz))
for x, w, rz in ((-.066, .058, -7), (0, .062, 0), (.066, .058, 7)):         # fila superior: tres bolsas pequenas
    h = surf(x, 1.292); M = TR(x, h.y-.017, 1.283, rx=-6, rz=rz); o = rbox("Bolsa_pecho", (w, .030, .086), M, "cordura2", .008, puff=.004, wr=.003)
    rbox("Bolsa_pecho_solapa", (w+.004, .037, .036), M @ TR(0, -.0015, .029), "cordura2", .009, puff=.002, wr=.002)
    rbox("Bolsa_pecho_cinta", (.017, .003, .046), M @ TR(0, -.0215, .010), "cinta", .0012); button(M @ Vector((0, -.0235, .004)), M.to_3x3() @ -Y, .0055, "laton")
# laterales sobre la faja
def side(x_ang, z, off):       # punto y giro de una pieza apoyada en el costado
    d = Vector((sin(radians(x_ang)), -cos(radians(x_ang)), 0)); h = torso_hit(FT_, Vector((0, -.03, z))+d*.3, z); return h+d*off, x_ang
for a, w, d, h in ((62, .092, .044, .140), (-62, .092, .044, .140)):
    p, r = side(a, 1.148, .023); gp(TR(*p.xy, 1.143, rz=r), w, d, h, cross=(a < 0))
# identificacion y mosqueton
h = surf(0, 1.348, FT_)
if h: pillow("Parche_nombre", (0, -.3, 1.347), X, Z, .080, .022, Y, FT_, .003, "oscuro", rad=.003, edge=.0015, res=.003); pillow("Parche_nombre_txt", (0, -.3, 1.347), X, Z, .062, .008, Y, FT_, .0040, "claro", rad=.001, edge=.001, res=.002)
q = surf(-.092, 1.330); 
if q: carabiner(TR(-.086, surf(-.084, 1.31).y-.012, 1.305, ry=12), .013, .026)
q = surf(.080, 1.352) or surf(.070, 1.34)          # linterna de angulo en el tirante izquierdo
LM = TR(q.x+.004, q.y-.030, q.z+.004, rz=8, rx=-8)
rbox("Linterna_cuerpo", (.024, .024, .066), LM, "poli_verde", .006, res=.004); lathe("Linterna_foco", [(0, .014), (.0125, .014), (.0145, .012), (.0145, -.006), (.011, -.010), (0, -.010)], "polimero", LM @ TR(0, -.012, .024, rx=90), seg=28)
lathe("Linterna_lente", [(0, .0146), (.0115, .0143)], "lente", LM @ TR(0, -.012, .024, rx=90), seg=28)

# ---------------------------------------------------------------- mochila compacta con botella y antena
by = max(VT2.ray_cast(Vector((x, .6, z)), -Y)[0].y for x in (-.05, 0, .05) for z in (1.15, 1.22, 1.30))
BM = TR(0, by+.052, 1.235, rz=180, rx=-3)
pk = rbox("Mochila", (.205, .100, .345), BM, "cordura", .030, puff=.012, wr=.006, taper=.03)
pf = rbox("Mochila_frontal", (.160, .046, .200), BM @ TR(0, -.068, -.055), "cordura2", .020, puff=.008, wr=.005)
webs_on(pf, BM @ TR(0, -.068, -.055), .138, [-.070+.034*i for i in range(4)])
rbox("Mochila_tapa", (.212, .110, .080), BM @ TR(0, -.004, .143), "cordura", .030, puff=.007, wr=.005)
tube("Mochila_cremallera", [BM @ Vector((x, y, .102)) for x, y in ((-.106, .03), (-.108, -.03), (-.085, -.058), (0, -.066), (.085, -.058), (.108, -.03), (.106, .03))], .0026, "oscuro", seg=8)
R3 = BM.to_3x3(); PT = bvh_of(pk, pf, *[o for o in col.objects if o.name.startswith("Mochila_tapa")])
def onpack(x, z, off): h = PT.ray_cast(BM @ Vector((x, -.4, z)), R3 @ Y)[0]; return h-(R3 @ Y)*off
for sg in (1, -1):
    pts = [onpack(sg*.058, z, .003) for z in (.172, .150, .120, .092, .062)]; tube("Correa_mochila", pts, .0030, "cinta", seg=8)
    rbox("Correa_mochila", (.019, .0035, .105), Matrix.Translation(onpack(sg*.058, .118, .006)) @ R3.to_4x4() @ TR(0, 0, 0, rx=5), "cinta", .0014); buckle(Matrix.Translation(onpack(sg*.058, .085, .009)) @ R3.to_4x4(), .027, .032)
    for z in (-.10, .055): rbox("Compresion", (.005, .092, .019), BM @ TR(sg*.1115, 0, z), "cinta", .0016)
pp = Matrix.Translation(onpack(0, .148, .004)) @ R3.to_4x4()
rbox("Mochila_parche", (.056, .003, .036), pp, "oscuro", .0014, res=.01); rbox("Mochila_parche2", (.046, .003, .008), pp @ TR(0, -.0018, .007), "claro", .001, res=.01); rbox("Mochila_parche2", (.046, .003, .008), pp @ TR(0, -.0018, -.007), "claro", .001, res=.01)
tube("Asa", [BM @ Vector((x, .024, z)) for x, z in ((-.040, .172), (-.036, .194), (0, .205), (.036, .194), (.040, .172))], .0055, "cinta", seg=10)
# botella cilindrica en su derecha (en BM, x+ local = derecha de ella)
Q = BM @ TR(.142, -.006, -.020)
lathe("Botella_funda", [(0, -.112), (.034, -.112), (.040, -.106), (.0415, -.098), (.041, -.02), (.042, .040), (.0425, .072), (.040, .078), (.036, .078)], "cordura2", Q, seg=48, disp=None)
lathe("Botella", [(0, .070), (.0350, .070), (.0355, .090), (.030, .104), (.021, .110), (.021, .114), (.024, .115), (.024, .136), (.022, .139), (0, .139)], "poli_verde", Q, seg=40)
for z in (-.070, .010, .060): lathe("Botella_cinta", [(.0418, z-.010), (.0440, z-.009), (.0440, z+.009), (.0418, z+.010)], "cinta", Q, seg=48)
rbox("Botella_hebilla", (.022, .008, .024), Q @ TR(.030, -.034, .010, rz=42), "polimero", .003, res=.02)
# radio con antena en su izquierda
R = BM @ TR(-.140, -.004, -.010)
rbox("Radio_funda", (.058, .062, .190), R, "cordura2", .010, puff=.004, wr=.003); rbox("Radio", (.048, .050, .040), R @ TR(0, 0, .108), "polimero", .005)
rbox("Radio_cinta", (.062, .066, .018), R @ TR(0, 0, .050), "cinta", .008); webs_on(col.objects[-3], R, .050, (-.060, -.026))
for x, y in ((-.012, -.014), (.012, -.014)): lathe("Radio_mando", [(0, .012), (.0055, .012), (.006, 0), (0, 0)], "polimero", R @ TR(x, y, .128), seg=16)
tube("Antena_base", [R @ Vector((0, .010, z)) for z in (.126, .150, .175)], .0060, "polimero", seg=12); tube("Antena", [R @ Vector(q) for q in ((0, .010, .17), (.001, .011, .28), (.004, .014, .40))], .0038, "polimero", seg=10)
lathe("Antena_punta", [(0, .008), (.0042, .006), (.0048, 0), (.0042, -.008), (0, -.009)], "polimero", R @ TR(.004, .014, .402), seg=12)

# ---------------------------------------------------------------- casco de comunicaciones sobre la gorra
sx_ = {}
for s in (1, -1):
    e = P_[(P_[:, 0]*s > .055) & (np.abs(P_[:, 2]-EC.z+.012) < .03)]; w = max(e[:, 0]*s); ey = float(e[e[:, 0]*s > w-.008][:, 1].mean())
    M = frame(Vector((s*(w-.006), ey-.004, EC.z-.012)), (s, .02, -.04)); sx_[s] = M
    rbox("Auricular_almohadilla", (.054, .022, .070), M @ TR(0, .004, 0), "oscuro", .010, puff=.002, res=.004); rbox("Auricular", (.050, .020, .066), M @ TR(0, -.013, 0), "poli_verde", .009, puff=.003, res=.004)
    rbox("Auricular_tapa", (.033, .006, .044), M @ TR(0, -.0255, -.002), "polimero", .0028, res=.004); rbox("Auricular_boton", (.014, .006, .008), M @ TR(0, -.0275, .012), "poli_verde", .002, res=.004)
    for q in (1, -1): tube("Auricular_brazo", [M @ Vector((q*.010, -.012, .030)), M @ Vector((q*.010, -.014, .046)), M @ Vector((q*.006, -.006, .066))], .0024, "acero", seg=8)
DT = bvh_of(cap); G = [sx_[1] @ Vector((0, -.004, .062))]
for i in range(1, 20):
    a = pi*i/20; d = Vector((cos(a), 0, sin(a))); c = Vector((0, CC.y+.004, CC.z)); h = DT.ray_cast(c+d*.3, -d)[0]; G.append(h+d*.0055)
G.append(sx_[-1] @ Vector((0, -.004, .062))); GG = [Vector(crom([tuple(p) for p in G], i/80)) for i in range(81)]
bm = bmesh.new(); prev = None
for i, p in enumerate(GG):
    T = (GG[min(80, i+1)]-GG[max(0, i-1)]).normalized(); n = Y.cross(T); n = n if n.dot(p-CC) > 0 else -n
    r = [bm.verts.new(p+Y*y+n*q) for y, q in ((-.012, -.003), (.012, -.003), (.013, 0), (.011, .004), (-.011, .004), (-.013, 0))]
    if prev:
        for k in range(6): bm.faces.new((prev[k], prev[(k+1) % 6], r[(k+1) % 6], r[k]))
    prev = r
from_bm(bm, "Diadema", "oscuro")
M = sx_[1]; mouth = Vector((.030, float(P_[(np.abs(P_[:, 0]) < .01) & (np.abs(P_[:, 2]-EC.z+.068) < .01)][:, 1].min())-.006, EC.z-.074))
c0 = M @ Vector((0, -.018, -.028)); ck = on((.060, -.10, EC.z-.066), .012)[0]
tube("Micro_brazo", [c0, c0.lerp(ck, .5)+Vector((.008, -.004, -.006)), ck, mouth+Vector((.008, .004, 0))], .0019, "polimero", seg=8); tube("Micro", [mouth+Vector((.010, .005, 0)), mouth, mouth+Vector((-.012, -.003, 0))], .0062, "oscuro", seg=14)

# ---------------------------------------------------------------- cinturon
ZB = .957; BLT = bvh_of(leg_o, shirt_o)
wrap("Cinturon", ZB, .046, BLT, .009, "cordura", 6, its=14); CB = bvh_of(col.objects[-1])
web("Cinturon_ext", [(p, inw(p)) for p in ring(ZB, n=160)], CB, w=.030, m="cinta", bulge=.002, th=.0025, off=.0015, closed=True, its=10)
yb = CB.ray_cast(Vector((0, -.6, ZB)), Y)[0].y; rbox("Cinturon_hebilla", (.054, .011, .036), TR(0, yb-.008, ZB), "acero", .004, res=.005); rbox("Cinturon_hebilla_int", (.030, .013, .020), TR(0, yb-.0095, ZB), "polimero", .003, res=.005)
def bside(a, off, z=ZB): d = Vector((sin(radians(a)), -cos(radians(a)), 0)); h = CB.ray_cast(Vector((0, -.03, ZB))+d*.02, d)[0]; return TR(*(h+d*off).xy, z, rz=a)
M = bside(42, .018, .935); rbox("Funda_pistola_cargador", (.066, .032, .088), M, "cordura", .007, wr=.002)
for x in (-.016, .016): rbox("Cargador_pistola", (.026, .021, .100), M @ TR(x, 0, .024), "polimero", .003, res=.006); rbox("Cargador_cinta", (.017, .037, .011), M @ TR(x, 0, .018), "oscuro", .003)
for a in (152, -150): gp(bside(a, .024, .932), .100, .040, .098)
M = bside(-38, .010, .950); rbox("Guantes_enganche", (.018, .010, .060), M @ TR(0, 0, -.004), "cinta", .002)

# ---------------------------------------------------------------- piernas: bolsillos, pistolera, bolsa y rodilleras
yz = [LT.ray_cast(Vector((.003+.012*exp(-((z-.82)/.03)**2), -.5, z)), Y)[0] for z in (.925, .90, .87, .84, .81)]; tube("Costura_bragueta", [p-Y*.0006 for p in yz], .0016, "tela2", seg=8)
def lh(s, z, a, r=.3):      # superficie de la pierna en el angulo a (0 = frente, 90 = exterior)
    cx, cy = legc(z); d = Vector((s*sin(radians(a)), -cos(radians(a)), 0)); c = Vector((s*cx, cy, z)); h = LT.ray_cast(c+d*.02, d)[0]; return (h or c+d*.08), d
def legstrap(name, s, z, w, m="cinta", off=.003, tilt=0, th=.0024):
    cx, cy = legc(z); return strap(name, [(s*cx+.09*cos(t), cy+.09*sin(t), z+tilt*sin(t)) for t in [2*pi*i/14 for i in range(14)]], w, m, LT, th, off, closed=True, n=64)
for s in (1, -1):
    tube("Costura_bolsillo", [LT.ray_cast(Vector((s*x, -.5, z)), Y)[0] for x, z in ((.072, .925), (.088, .895), (.108, .865), (.128, .845))], .0020, "tela2", seg=8)
    pillow("Bolsillo_trasero", (s*.068, .2, .855), X, Z, .080, .090, -Y, LT, .005, "tela2", wr=.003); pillow("Bolsillo_trasero_tapa", (s*.068, .2, .892), X, Z, .084, .034, -Y, LT, .009, "tela2", rad=.006)
    # rodilleras
    p, d = lh(s, KNE.z-.004, 12); V = Vector((s*.03, -.02, 1)).normalized(); dd = Vector((-s*.16, 1, 0)).normalized(); U = V.cross(dd); c = Vector((p.x, -.2, KNE.z-.004))
    pillow("Rodillera_base", c, U, V, .096, .156, dd, LT, .009, "cordura", rad=.030, wr=.0015, its=11); pillow("Rodillera", c, U, V, .082, .124, dd, LT, .020, "poli_verde", its=11, rad=.036, edge=.015, puff=.008)
    pillow("Rodillera_centro", c+V*.004, U, V, .052, .070, dd, LT, .0275, "oscuro", its=11, rad=.020, edge=.005, puff=.003)
    for z in (-.050, .054): pillow("Rodillera_franja", c+V*z, U, V, .044, .008, dd, LT, .0222, "oscuro", rad=.002, edge=.0015)
    legstrap("Cinta_pierna_rod", s, KNE.z+.062, .024, "oscuro"); legstrap("Cinta_pierna_rod", s, KNE.z-.068, .020, "oscuro")
    # cintas del panel de muslo
    for z, tl in ((.705, .006), (.635, .004)): legstrap("Cinta_pierna", s, z, .026, "cinta", tilt=tl)
    for z in (.705, .635):
        p, d = lh(s, z, 20); buckle(frame(p+d*.0085, d), .030, .026)
    # colgante al cinturon
    a, _ = lh(s, .755, 88); a2 = CB.ray_cast(Vector((0, -.02, ZB)), Vector((s, .02, 0)))[0]
    g = [a2+Vector((s*.004, 0, -.005)), Vector((s*(max(abs(a2.x), abs(a.x))+.006), a2.y, .88)), a+Vector((s*.006, 0, .06)), a+Vector((s*.006, 0, -.02))]
    HT_ = [Vector(crom([tuple(p) for p in g], i/24)) for i in range(25)]; bm = bmesh.new(); prev = None
    for p in HT_:
        r = [bm.verts.new(p+Vector((s*q, y, 0))) for q, y in ((0, -.017), (0, .017), (.0035, .017), (.0035, -.017))]
        if prev:
            for k in range(4): bm.faces.new((prev[k], prev[(k+1) % 4], r[(k+1) % 4], r[k]))
        prev = r
    from_bm(bm, "Colgante", "cinta", smooth=False)
# bolsa de muslo izquierda
p, d = lh(1, .672, 88); M = TR(p.x+.026, p.y, .668, rz=86, ry=0, rx=-3); pillow("Panel_muslo", (.4, p.y, .672), Y, Z, .120, .150, -X, LT, .007, "cordura", rad=.02)
gp(M, .102, .046, .142)
# pistolera derecha con pistola
p, d = lh(-1, .672, 88); pillow("Panel_muslo", (-.4, p.y, .672), Y, Z, .125, .165, X, LT, .007, "cordura", rad=.02)
H = TR(p.x-.026, p.y+.002, .662, rx=0) @ Matrix.Rotation(radians(-90), 4, 'Z')      # -Y local = hacia fuera (-X); +X local = hacia delante (-Y)... ver giro
H = Matrix.Translation((p.x-.024, p.y+.002, .660)) @ Matrix((( 0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))    # X local = -Y mundo (delante), -Y local = -X mundo (fuera)
rbox("Pistolera", (.056, .034, .150), H @ TR(0, 0, -.010), "polimero", .009, res=.005, taper=-.08); rbox("Pistolera_guardamonte", (.050, .031, .046), H @ TR(.016, 0, .044), "polimero", .010, res=.005)
rbox("Pistolera_refuerzo", (.040, .006, .090), H @ TR(0, -.018, -.022), "poli_verde", .0025, res=.006)
for z in (-.055, .012): button(H @ Vector((0, -.0215, z)), Vector((-1, 0, 0)), .0042, "acero")
rbox("Pistola_corredera", (.034, .024, .060), H @ TR(-.002, 0, .078), "acero", .003, res=.005); rbox("Pistola_empunadura", (.036, .026, .088), H @ TR(-.036, 0, .080, ry=62), "polimero", .007, res=.005)
rbox("Pistola_cargador", (.030, .024, .010), H @ TR(-.078, 0, .100, ry=62), "acero", .002, res=.005); rbox("Pistola_alza", (.005, .012, .006), H @ TR(-.010, 0, .109), "polimero", .001, res=.02)
rbox("Pistolera_correa", (.014, .042, .030), H @ TR(.010, 0, .062), "oscuro", .004, res=.006)
