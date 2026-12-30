# ================================================================ PARTE 1: materiales, cabeza, uniforme, guantes, botas
import numpy as np, random
import cuerpo
random.seed(7)
TEXD = os.path.join(OUT, "texturas", "cc0")
def srgb(h):
    c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]
def image(f, data=False):
    i = bpy.data.images.load(f, check_existing=True); i.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return i
MATS = {}
class NT:
    def __init__(s, m): s.t = m.node_tree; s.N = s.t.nodes; s.L = s.t.links.new; s.b = next(n for n in s.N if n.type == 'BSDF_PRINCIPLED'); s.tc = s.N.new('ShaderNodeTexCoord')
    def nz(s, sc, det=5, ro=.6, off=0, dis=0, stretch=(1, 1, 1)):
        mp = s.N.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (off, off*1.7, off*.6); mp.inputs['Scale'].default_value = stretch
        s.L(s.tc.outputs['Object'], mp.inputs['Vector']); n = s.N.new('ShaderNodeTexNoise'); s.L(mp.outputs[0], n.inputs['Vector'])
        for k, v in (('Scale', sc), ('Detail', det), ('Roughness', ro), ('Distortion', dis)): n.inputs[k].default_value = v
        return n.outputs[0]
    def rng(s, a, lo0, hi0, lo=0, hi=1):
        r = s.N.new('ShaderNodeMapRange'); s.L(a, r.inputs[0])
        for i, v in enumerate((lo0, hi0, lo, hi)): r.inputs[i+1].default_value = v
        return r.outputs[0]
    def mix(s, f, A, B, mode='MIX'):
        x = s.N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = mode
        for v, i in ((f, 0), (A, 6), (B, 7)):
            if isinstance(v, bpy.types.NodeSocket): s.L(v, x.inputs[i])
            else: x.inputs[i].default_value = v if i == 0 else (*v[:3], 1)
        return x.outputs[2]
    def box(s, f, size, data=False):        # textura CC0 a escala real, proyeccion en caja
        mp = s.N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1/size,)*3; s.L(s.tc.outputs['Object'], mp.inputs['Vector'])
        n = s.N.new('ShaderNodeTexImage'); n.image = image(f, data); n.projection = 'BOX'; n.projection_blend = .25; s.L(mp.outputs[0], n.inputs[0]); return n.outputs[0]
    def bump(s, h, st, dist, prev=None):
        b = s.N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = st; b.inputs['Distance'].default_value = dist; s.L(h, b.inputs['Height'])
        if prev: s.L(prev, b.inputs['Normal'])
        return b.outputs[0]
MEDIA = {}
def media(f):                               # luminancia media de la textura, para tintarla sin oscurecer
    if f not in MEDIA:
        i = image(f); a = np.empty(len(i.pixels), np.float32); i.pixels.foreach_get(a); a = a.reshape(-1, 4)[::97, :3]
        a = np.where(a <= .04045, a/12.92, ((a+.055)/1.055)**2.4); MEDIA[f] = float((a @ [.2126, .7152, .0722]).mean())
    return MEDIA[f]
def mat(name, hexc, rough, metal=0, tex=None, size=.3, bump=.4, dist=.0005, camo=None, var=.18, ao=.7, wear="8E866F", dirt=1, contrast=1.0):
    m = bpy.data.materials.new("SW_"+name); m.use_nodes = True; n = NT(m); b = n.b
    if camo is not None:
        c = n.mix(n.rng(n.nz(8, 8, .68, camo, .6), .485, .535), srgb("7D7662"), srgb("55553F"))
        c = n.mix(n.rng(n.nz(13, 8, .70, camo+7, .8), .555, .60), c, srgb("37322A"))
        c = n.mix(n.rng(n.nz(17, 8, .72, camo+13, .5), .575, .615), c, srgb("9A9280"))
        c = n.mix(n.rng(n.nz(60, 6, .75, camo+21), .60, .66, 0, .5), c, srgb("2A2820"))
    else:
        c = n.mix(n.rng(n.nz(14, 6, .65), .3, .7), [x*(1-var) for x in srgb(hexc)], [min(1, x*(1+var)) for x in srgb(hexc)])
    nor = None; r = None
    if tex:
        f = os.path.join(TEXD, tex+"_color.jpg"); t = n.box(f, size); bw = n.N.new('ShaderNodeRGBToBW'); n.L(t, bw.inputs[0]); md = media(f)
        c = n.mix(1, c, n.rng(bw.outputs[0], md*.3, md*1.7, 1-.7*contrast, 1+.7*contrast), 'MULTIPLY')
        nor = n.bump(bw.outputs[0], bump, dist)
        r = n.rng(n.box(os.path.join(TEXD, tex+"_rough.jpg"), size, True), .2, 1, max(.05, rough-.2), min(1, rough+.1))
    nor = n.bump(n.nz(45, 5, .6, 5), .25, .003, nor)
    if dirt:
        sx = n.N.new('ShaderNodeSeparateXYZ'); n.L(n.tc.outputs['Object'], sx.inputs[0])
        c = n.mix(n.rng(sx.outputs[2], .45, .02, 0, .45*dirt), c, srgb("5A4E3A"))
        c = n.mix(n.rng(n.nz(5, 7, .7, 3), .52, .75, 0, .3*dirt), c, srgb("665D4A"))
    a = n.N.new('ShaderNodeAmbientOcclusion'); a.inputs['Distance'].default_value = .03; a.samples = 8
    c = n.mix(n.rng(a.outputs['AO'], .15, .95, ao, 0), c, (.030, .026, .018))
    if wear:
        g = n.N.new('ShaderNodeNewGeometry'); c = n.mix(n.rng(g.outputs['Pointiness'], .52, .60, 0, .35), c, srgb(wear))
    n.L(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if r: n.L(r, b.inputs['Roughness'])
    if rough > .75: b.inputs['Specular IOR Level'].default_value = .25
    if nor: n.L(nor, b.inputs['Normal'])
    m.diffuse_color = (*srgb(hexc), 1); MATS[name] = m; return m

mat("tela", "8A8068", .92, tex="rough_linen", size=.35, camo=0, contrast=1.3, bump=.5)
mat("tela2", "8A8068", .92, tex="rough_linen", size=.35, camo=41, contrast=1.3, bump=.5)
mat("cordura", "6A5F47", .88, tex="hessian_380", size=.26, contrast=.8, bump=.6)
mat("cordura2", "565338", .88, tex="hessian_380", size=.26, contrast=.8, bump=.6)
mat("cinta", "776B50", .85, tex="hessian_380", size=.17, contrast=.8, bump=.6)
mat("funda", "5C573F", .9, tex="rough_linen", size=.35, contrast=1.3, bump=.5)
mat("panuelo", "8C7B58", .95, tex="cotton_jersey", size=.22, contrast=1.1, bump=.6, wear=None)
mat("oscuro", "2A2925", .85, tex="hessian_380", size=.2, contrast=.6, wear="5A564B")
mat("camiseta", "3A3A33", .95, tex="cotton_jersey", size=.3, contrast=.8, wear=None)
mat("guante", "3B382F", .85, tex="scuba_suede", size=.2, contrast=1, wear="6B6557")
mat("guante2", "7A6A4C", .82, tex="scuba_suede", size=.2, contrast=1)
mat("guante_duro", "24231F", .5, wear="5A564B")
mat("bota", "6B5335", .85, tex="scuba_suede", size=.2, contrast=1.2, wear="9A8460")
mat("bota_cuero", "573F27", .62, tex="brown_leather", size=.25, contrast=.9, bump=.5, dist=.0008, wear="8A6F4B")
mat("bota_goma", "2B251D", .8, wear="5A5040")
mat("polimero", "1E1F1D", .5, wear="4A4B47"); mat("poli_verde", "44432F", .58, wear="77735C")
mat("acero", "55585A", .38, metal=.9, wear="9A9C9E"); mat("laton", "6B675A", .45, metal=.7)
mat("lente", "141C1A", .05, metal=.4, var=.05, dirt=0, wear=None)
mat("claro", "B7AF98", .85, tex="hessian_380", size=.17, contrast=.5)

# --- piel, ojos y pelo
def mat_piel():
    m = bpy.data.materials.new("SW_piel"); m.use_nodes = True; n = NT(m); b = n.b
    c = n.mix(n.rng(n.nz(30, 6, .65), .3, .7), srgb("B98A6E"), srgb("C99C80")); c = n.mix(n.rng(n.nz(9, 4, .6, 4), .45, .7, 0, .35), c, srgb("B87A62"))
    v = n.N.new('ShaderNodeVertexColor'); v.layer_name = "zonas"; s = n.N.new('ShaderNodeSeparateColor'); n.L(v.outputs[0], s.inputs[0])
    c = n.mix(s.outputs[0], c, srgb("B0634F"))                                   # rubor: mejillas, nariz, orejas
    c = n.mix(s.outputs[1], c, srgb("6E4B3A"))                                   # sombra de cejas, parpados y nacimiento del pelo
    uv = n.tc.outputs['UV']
    def mask(f):
        t = n.N.new('ShaderNodeTexImage'); t.image = image(os.path.join(OUT, "fuentes", "textures", f), True); n.L(uv, t.inputs[0]); return t.outputs[0]
    lip = mask("mpfb_lips.jpg"); c = n.mix(n.rng(lip, .1, .9, 0, .62), c, srgb("9A4A42"))
    c = n.mix(n.rng(n.nz(420, 3, .6, 9), .66, .74, 0, .35), c, srgb("8A5A42"))       # pecas finas
    a = n.N.new('ShaderNodeAmbientOcclusion'); a.inputs['Distance'].default_value = .014; a.samples = 8
    c = n.mix(n.rng(a.outputs['AO'], .1, .8, .6, 0), c, srgb("4A2318"))
    n.L(c, b.inputs['Base Color']); n.L(n.rng(lip, 0, 1, .52, .36), b.inputs['Roughness'])
    b.inputs['Subsurface Weight'].default_value = .18; b.inputs['Subsurface Radius'].default_value = (1, .35, .18); b.inputs['Subsurface Scale'].default_value = .006
    n.L(n.bump(n.nz(260, 4, .6, 2), .18, .0006, n.bump(n.nz(1100, 3, .6), .3, .0003)), b.inputs['Normal'])
    b.inputs['Roughness'].default_value = .5; m.diffuse_color = (.45, .27, .18, 1); MATS["piel"] = m
def mat_ojo():
    m = bpy.data.materials.new("SW_ojo"); m.use_nodes = True; n = NT(m); b = n.b
    t = n.N.new('ShaderNodeTexImage'); t.image = image(os.path.join(OUT, "fuentes", "eye", "brown_eye.png")); n.L(n.tc.outputs['UV'], t.inputs[0])
    h = n.N.new('ShaderNodeHueSaturation'); n.L(t.outputs[0], h.inputs['Color']); h.inputs['Hue'].default_value = .555; h.inputs['Saturation'].default_value = .62; h.inputs['Value'].default_value = 1.35
    n.L(h.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .06; b.inputs['Coat Weight'].default_value = .6; MATS["ojo"] = m
def mat_pelo(name, a, bb):
    m = bpy.data.materials.new("SW_"+name); m.use_nodes = True; n = NT(m); b = n.b
    at = n.N.new('ShaderNodeVertexColor'); at.layer_name = "mechon"
    c = n.mix(at.outputs[0], srgb(a), srgb(bb)); n.L(c, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .55; b.inputs['Specular IOR Level'].default_value = .3; MATS[name] = m
mat_piel(); mat_ojo(); mat_pelo("pelo", "2A1A10", "6B482B"); mat_pelo("ceja", "3A2717", "5E432C")

# ---------------------------------------------------------------- cuerpo base
BD = cuerpo.build(); V0 = BD['V']; GV = BD['gv']; NM = BD['names']; WM = BD['W']; BN = BD['bones']
bp = lambda n, e='head': Vector(BN[n][e])
body_f = [i for i, g in enumerate(BD['G']) if g == 'body']; NB = max(GV['body'])+1
def bw_(*pre): return WM[:NB][:, [i for i, n in enumerate(NM) if n.startswith(pre)]].sum(1)
wHead, wNeck = bw_('head'), bw_('neck'); wLow = bw_('lowerarm'); wUp = bw_('upperarm')
wHand = bw_('hand', 'index', 'middle', 'ring', 'pinky', 'thumb')
bme = bpy.data.meshes.new("cuerpo"); bme.from_pydata(V0[:NB].tolist(), [], [BD['F'][i] for i in body_f])
uv = bme.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", BD['VT'][[k for i in body_f for k in BD['FT'][i]]].ravel())
def evald(o, me_only=True):
    dg = bpy.context.evaluated_depsgraph_get(); r = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); return r
def sub(me, lv):
    o = bpy.data.objects.new("t", me); scene.collection.objects.link(o); s = o.modifiers.new("s", 'SUBSURF'); s.levels = s.render_levels = lv; return evald(o)
def keep_faces(me, mask):
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[v for v, k in zip(bm.verts, mask) if not k], context='VERTS'); bm.to_mesh(me); bm.free(); return me
def biggest(me):       # conserva solo la pieza conexa mayor
    bm = bmesh.new(); bm.from_mesh(me); seen = set(); best = []
    for v in bm.verts:
        if v in seen: continue
        st = [v]; seen.add(v); c = []
        while st:
            q = st.pop(); c.append(q)
            for e in q.link_edges:
                w = e.other_vert(q)
                if w not in seen: seen.add(w); st.append(w)
        if len(c) > len(best): best = c
    k = set(best); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in k], context='VERTS'); bm.to_mesh(me); bm.free(); return me
def co(me): a = np.empty(len(me.vertices)*3); me.vertices.foreach_get("co", a); return a.reshape(-1, 3)
BODY = treeof(bme)

# piel visible: cabeza, cuello y antebrazos
sk = bme.copy(); keep_faces(sk, (wHead+wNeck > .02) | ((wLow+wUp > .4) & (V0[:NB, 2] < 1.27) & (wHand < .98)) | (V0[:NB, 2] > 1.40)); sk = sub(sk, 2)
P_ = co(sk); eL = V0[GV['helper-l-eye']]; EC = Vector(eL.min(0)+eL.max(0))/2; ER = float(np.ptp(eL[:, 0])/2)
HTOP = float(P_[:, 2].max()); print("OJO", EC, ER, "alto", HTOP)
def gs(x0, y0, z0, sx, sz, both=True):
    ax = np.abs(P_[:, 0]) if both else P_[:, 0]; return np.exp(-((ax-x0)/sx)**2-((P_[:, 2]-z0)/sz)**2)*(P_[:, 1] < y0)
ez = EC.z; ex = EC.x
zon = np.zeros((len(P_), 4)); zon[:, 3] = 1
zon[:, 0] = np.clip(.45*gs(.045, -.03, ez-.036, .022, .018)+.40*gs(0, -.10, ez-.036, .013, .012)+.35*np.exp(-((np.abs(P_[:, 0])-.072)/.010)**2)*(np.abs(P_[:, 2]-ez+.01) < .04), 0, .6)
zon[:, 1] = np.clip(.45*gs(ex+.001, -.06, ez+.012, .018, .006)+.25*gs(ex, -.06, ez-.013, .016, .006), 0, .6)
vc = sk.color_attributes.new("zonas", 'FLOAT_COLOR', 'POINT'); vc.data.foreach_set("color", zon.ravel())
skin = finish(sk, "Piel", "piel"); SKT = treeof(sk)
print("PIEL verts", len(sk.vertices))

def strands(name, L, m, seg=5, color=None):
    """L: lista de (puntos, radio, tono). Mechones afinados en una sola malla."""
    bm = bmesh.new(); la = bm.verts.layers.float_color.new("mechon")
    for pts, r, tone in L:
        P = [Vector(p) for p in pts]; n = len(P); T = (P[1]-P[0]).normalized(); U = T.orthogonal().normalized(); prev = None
        for i, p in enumerate(P):
            T = (P[min(n-1, i+1)]-P[max(0, i-1)]).normalized(); U = (U-T*U.dot(T)).normalized(); W = T.cross(U)
            t = i/(n-1); q = r*(min(1, .55+t*3))*(1-t**3)**.6+r*.04
            ring = [bm.verts.new(p+(U*cos(2*pi*k/seg)+W*sin(2*pi*k/seg))*q) for k in range(seg)]
            for v in ring: v[la] = (tone, tone, tone, 1)
            if prev:
                for k in range(seg): bm.faces.new((prev[k], prev[(k+1) % seg], ring[(k+1) % seg], ring[k]))
            prev = ring
    return from_bm(bm, name, m)
def on(p, off, tr=None):
    h, n, _, _ = (tr or SKT).find_nearest(Vector(p)); return h+n*off, n

# ojos, pestanas y cejas
for s in (1, -1):
    c = Vector((s*EC.x, EC.y, EC.z)); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=ER)
    bmesh.ops.rotate(bm, matrix=Matrix.Rotation(pi/2, 3, 'X'), verts=bm.verts)
    for v in bm.verts:
        d = math.hypot(v.co.x, v.co.z)
        if v.co.y < 0: v.co.y -= .0011*max(0, 1-(d/.0062)**2)          # cornea
    ul = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for l in f.loops:
            q = l.vert.co; l[ul].uv = (.290+q.x/(.0000475*1024), 1-.710+(q.z)/(.0000475*1024)) if q.y < .004 else (.29, .05)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(c) @ Matrix.Rotation(radians(-s*1.5), 4, 'Z'), verts=bm.verts); from_bm(bm, "Ojo", "ojo")
    sd = 'l' if s > 0 else 'r'; L = []
    for g, N, ln, up in (('2', 70, .0072, 1), ('1', 34, .0028, -1)):
        Q = V0[GV['helper-%s-eyelashes-%s' % (sd, g)]]; dd = np.linalg.norm(Q-np.array(c), axis=1); inn = Q[dd <= np.median(dd)]; inn = inn[np.argsort(inn[:, 0]*s)]
        for i in range(N):
            t = (i+random.random()*.7)/N; x = s*(abs(inn[0, 0])+(abs(inn[-1, 0])-abs(inn[0, 0]))*t)
            p = Vector([np.interp(x*s, inn[:, 0]*s, inn[:, k]) for k in range(3)]); p.x = x
            side = (t-.45)*.9; l = ln*(.55+.55*t)*random.uniform(.8, 1.1); d = Vector((s*side, -1, 0)).normalized()
            L.append(([p, p+d*l*.45+Z*up*l*.08, p+d*l*.8+Z*up*l*.38, p+d*l*.92+Z*up*l*.75], .00022, random.random()*.3))
    strands("Pestanas", L, "ceja", 3); L = []
    for i in range(230):
        t = random.random(); u = random.gauss(0, .5); w = .0024*(1-.72*t**1.6)*(min(1, .5+t*4))
        x = .0125+.0385*t; z = EC.z+.0205+.0050*sin(pi*min(1, t*.78)**1.0)-.0030*max(0, t-.62)/.38+u*w
        a = radians(62-52*min(1, t*1.6)-u*22); a -= radians(22*max(0, t-.6)); l = .0085*(1-.35*t)*random.uniform(.8, 1.15); pts = []
        for k in range(4):
            h = SKT.ray_cast(Vector((s*(x+cos(a)*l*k/3), -.4, z+sin(a)*l*k/3*(1-.3*k/3))), Y)[0]; pts.append(h-Y*(.0002+.0006*sin(pi*k/3)))
        L.append((pts, .00022, random.random()))
    strands("Ceja", L, "ceja", 3)

# ---------------------------------------------------------------- gorra
CC = Vector((0, float((P_[wh := P_[:, 2] > EC.z+.03][:, 1].min()+P_[wh][:, 1].max())/2), EC.z+.022))
def skull(th, ph, ex=0):
    d = Vector((sin(th)*cos(ph), -cos(th)*cos(ph), sin(ph))); h = BODY.ray_cast(CC+d*.3, -d)[0]; return (h-CC).length+ex if h else .1
nu, nv = 144, 44
def cap_edge(th):       # borde inferior: frente alta, nuca baja
    k = (1+cos(th))/2; return .020*k-.026*(1-k)
RG = np.zeros((nv+1, nu)); PH = np.zeros((nv+1, nu))
for i in range(nu):
    th = 2*pi*i/nu; p0 = math.asin(cap_edge(th)/.095)
    for j in range(nv+1): ph = p0+(pi/2*.995-p0)*j/nv; PH[j, i] = ph; RG[j, i] = skull(th, ph)
for _ in range(14): RG = (RG*2+np.roll(RG, 1, 1)+np.roll(RG, -1, 1)+np.vstack([RG[:1], RG[:-1]])+np.vstack([RG[1:], RG[-1:]]))/6
def cap_pt(u, v, ex=0):
    i = (u % 1)*nu; j = min(nv-1e-6, max(0, v*nv)); i0, j0 = int(i) % nu, int(j); a, b = i-int(i), j-j0; i1 = (i0+1) % nu
    g = lambda A: (A[j0, i0]*(1-a)+A[j0, i1]*a)*(1-b)+(A[j0+1, i0]*(1-a)+A[j0+1, i1]*a)*b
    th = 2*pi*(u % 1); ph = g(PH); r = g(RG)+.0105+.006*smooth01(sin(ph))*(.6+.4*cos(th))+ex
    return CC+Vector((sin(th)*cos(ph), -cos(th)*cos(ph), sin(ph)))*r
def cap_seam(u, v):
    a = min(abs(((u*6+.5) % 1)-.5), 1)/6*2*pi*.09*max(.05, cos(v*pi/2)); q = -.0016*exp(-(a/.0016)**2)
    q += .0007*exp(-((a-.005)/.0012)**2)-.0014*exp(-((v-.13)/.012)**2)
    return q+.0022*(noise.noise(Vector((u*22, v*7, 3)))*.6+noise.noise(Vector((cos(u*2*pi)*4, sin(u*2*pi)*4, v*9)))*.5)*smooth01(v*5)
def gridm(name, fn, nu, nv, m, closed=False, keep=None, c=None):
    bm = bmesh.new(); G = [[bm.verts.new(fn(i/nu, j/nv)) for i in range(nu if closed else nu+1)] for j in range(nv+1)]
    for a, b in zip(G, G[1:]):
        for i in range(nu):
            q = (a[i], a[(i+1) % len(a)], b[(i+1) % len(a)], b[i])
            if keep is None or keep((i+.5)/nu, (G.index(a)+.5)/nv): bm.faces.new(q)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); c = c or CC
    if sum((p.center-c).dot(p.normal) for p in me.polygons) < 0: me.flip_normals()
    return finish(me, name, m)
opening = lambda u, v: not (abs(u-.5) < .062 and v < .40*math.sqrt(max(0, 1-((u-.5)/.062)**2)) and v > .13)    # arco trasero por donde sale la coleta
cap = gridm("Gorra", lambda u, v: cap_pt(u, v, cap_seam(u, v)), 288, 88, "funda", True, opening); solid(cap, .0022, .0006); cap.modifiers["Grosor"].offset = -1
CT = treeof(cap.data)
lathe("Gorra_boton", [(0, .004), (.004, .0036), (.0065, .0015), (.007, -.002)], "funda", Matrix.Translation(cap_pt(0, 1, .0005)), seg=24)
def brim(t, r, off):    # visera curva
    a = radians(-66+132*t); b = cap_pt(a/(2*pi), .035, .0005); d = Vector((sin(a)*.62, -1, 0)).normalized(); l = .070*max(0, 1-abs(2*t-1)**3.2)**.55*r
    p = b+d*l; p.z -= .006*r+.10*l*.9+5.0*p.x*p.x*r*.9; p.z += off; return p
vis = gridm("Visera", lambda u, v: brim(u, v, 0), 64, 22, "funda", c=Vector((0, -.15, 0))); 
if sum(p.normal.z for p in vis.data.polygons) < 0: vis.data.flip_normals()
solid(vis, .0032, .001)
for r in (.45, .58, .71, .84): tube("Visera_costura", [brim(.06+.88*i/40, r, .0036) for i in range(41)], .0005, "cinta", seg=5, sub=1)
def cap_fr(u, v, off=0):
    p = cap_pt(u, v, off); a = cap_pt(u+.01, v)-cap_pt(u-.01, v); b = cap_pt(u, min(1, v+.03))-cap_pt(u, max(0, v-.03)); n = a.cross(b).normalized()
    if n.dot(p-CC) < 0: n = -n
    return p, n, b.normalized()
tube("Gorra_ribete", [cap_pt(.5+.064*cos(a), max(.125, .41*sin(a)), .0002) for a in [pi*i/48 for i in range(49)]], .0024, "funda", seg=8, sub=2)
CS = gridm("tmp", lambda u, v: cap_pt(u, v), 144, 44, "funda", True); CT0 = CT; CT = treeof(CS.data); bpy.data.objects.remove(CS)      # gorra sin costuras para apoyar el parche
p, n, u_ = cap_fr(0, .40); pillow("Gorra_velcro", p, u_.cross(-n), u_, .070, .042, -n, CT, .0022, "oscuro", its=30, rad=.004, edge=.0015, res=.003)
pillow("Gorra_parche", p, u_.cross(-n), u_, .050, .026, -n, CT, .0040, "claro", its=30, rad=.002, edge=.0012, res=.0025)
for q in (-1, 0, 1): pillow("Gorra_parche_franja", p+u_*q*.0075, u_.cross(-n), u_, .044, .0035, -n, CT, .0048, "poli_verde", its=2, rad=.001, edge=.0008, res=.0015)
for k in (1, 2, 4, 5): p, n, _ = cap_fr(k/6+1/12 if k < 3 else k/6-1/12, .62); button(p-n*.0012, n, .0035, "oscuro")
rbox("Gorra_cierre", (.022, .004, .012), frame(cap_pt(.5, .06, .003), cap_fr(.5, .06)[1]), "acero", .001, res=.004)

# ---------------------------------------------------------------- pelo recogido y coleta
HB = cap_pt(.5, .30, -.001)+Vector((0, .004, 0))       # salida de la coleta
gridm("Pelo_nuca", lambda u, v: cap_pt(.36+.28*u, v*.6, -.0072), 60, 30, "pelo")
L = []
def hair_path(th, z0, k=9, lift=.004):
    pts = []; a1 = pi*(1 if th >= 0 else -1)
    for i in range(k+1):
        t = i/k; a = th+(a1-th)*t**.95; z = z0+(HB.z-.004-z0)*t**1.5; d = Vector((sin(a), -cos(a), 0)); h = SKT.ray_cast(Vector((0, CC.y, z))+d*.3, -d)[0] or Vector((0, CC.y, z))+d*.08
        q, n = on(h, lift*(.55+.45*min(1, t*3)))
        pts.append(q)
    return pts
for s in (1, -1):
    for i in range(210):                                # laterales y nuca
        t = i/209; th = s*radians(84+92*t**.9)
        if t < .12: z0 = EC.z+.034-.028*random.random()
        elif t < .42: z0 = EC.z+.012+.028*random.random()              # rodea la oreja
        else: z0 = EC.z-.016-.052*smooth01((t-.42)/.4)+.045*random.random()
        L.append((hair_path(th, z0, 8, random.uniform(.0025, .0062)), random.uniform(.0013, .0024), random.random()))
    for i in range(16):                                 # mechones sueltos en la sien
        x0 = Vector((s*.071, CC.y-.040+random.uniform(-.006, .008), EC.z+.040)); l = random.uniform(.03, .065)
        L.append(([on(x0+Vector((s*.004*t, .006*t+random.uniform(-.001, .001), -l*t)), .0012+.004*t*t)[0] for t in (0, .25, .5, .75, 1)], .00045, random.random()))
strands("Pelo_recogido", L, "pelo", 5); L = []
base = gridm("Pelo_base", lambda u, v: (lambda a, z: on(SKT.ray_cast(Vector((0, CC.y, z))+Vector((sin(a), -cos(a), 0))*.3, -Vector((sin(a), -cos(a), 0)))[0] or Vector((0, 0, z)), .0022)[0])(radians(88+184*u), (EC.z-.058*smooth01((1-abs(2*u-1))*2.4)+.010)*(1-v)+(EC.z+.045)*v), 90, 24, "pelo")
for i in range(330):                                    # coleta
    a = random.random()*2*pi; r = math.sqrt(random.random()); ln = .235*random.uniform(.72, 1.06)-.03*r; o = Vector((cos(a)*r, 0, sin(a)*r)); w = random.uniform(-1, 1)
    pts = []
    for k in range(11):
        t = k/10; c = HB+Vector((0, .050*(1-exp(-t*4.5))+.006*sin(t*3), .014*sin(min(1, t*3)*pi/1.5)-ln*max(0, t-.10)**1.12))
        fat = .010+.018*smooth01(t*3.2)*(1-.62*t**2.2); tw = .5*t*w
        x, z = o.x*cos(tw)-o.z*sin(tw), o.x*sin(tw)+o.z*cos(tw)
        k2 = smooth01(t*2.6); pts.append(c+Vector((x*fat, z*fat*.85*k2, z*fat*(1-k2)))+Vector((.003*sin(t*7+a*2)*t, .002*cos(t*6+a)*t, 0)))
    L.append((pts, random.uniform(.0011, .0021), random.random()))
strands("Coleta", L, "pelo", 5)
tube("Coleta_goma", [HB+Vector((cos(a)*.0125, .011, sin(a)*.0125+.004)) for a in [2*pi*i/16 for i in range(17)]], .0034, "oscuro", seg=10, sub=2)

# ---------------------------------------------------------------- tela: envolvente del cuerpo
def envelope(off, vox, its):
    me = bme.copy(); a = co(me); N_ = np.empty(len(a)*3); me.vertices.foreach_get("normal", N_); N_ = N_.reshape(-1, 3); a += N_*off(a)[:, None]
    me.vertices.foreach_set("co", a.ravel()); bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary]); return remesh(bm, vox, 2), its
def lap(me, its, w=None):
    a = co(me); e = np.empty(len(me.edges)*2, np.int32); me.edges.foreach_get("vertices", e); e = e.reshape(-1, 2); n = np.bincount(e.ravel(), minlength=len(a))[:, None]
    w = 1 if w is None else w[:, None]
    for _ in range(its):
        s = np.zeros_like(a)
        for c in range(3): s[:, c] = np.bincount(e[:, 0], a[e[:, 1], c], len(a))+np.bincount(e[:, 1], a[e[:, 0], c], len(a))
        a += (s/np.maximum(n, 1)-a)*.6*w
    me.vertices.foreach_set("co", a.ravel()); me.update()
KD = None
def weights_at(P):      # pesos del cuerpo en puntos arbitrarios
    global KD
    from mathutils.kdtree import KDTree
    if KD is None:
        KD = KDTree(NB)
        for i in range(NB): KD.insert(V0[i], i)
        KD.balance()
    R = np.zeros((len(P), len(NM)))
    for i, p in enumerate(P):
        for _, j, d in KD.find_n(p, 4): R[i] += WM[j]/(d+1e-4)
    return R/R.sum(1, keepdims=True)
SHO, ELB, WRI = bp('upperarm_l'), bp('lowerarm_l'), bp('hand_l'); HIP, KNE, ANK = bp('thigh_l'), bp('calf_l'), bp('foot_l')
VX = .0075 if DRAFT else .0045
def region(P, *pre):
    W = weights_at(P); return W[:, [i for i, n in enumerate(NM) if n.startswith(pre)]].sum(1)
arm_t = lambda P: ((np.abs(P)*[1, 0, 0]+P*[0, 1, 1]-np.array(SHO)) @ np.array((ELB-SHO).normalized()))/(ELB-SHO).length
k9 = (.0045/VX)**2
# camisa remangada
me, _ = envelope(lambda a: np.where((a[:, 2] > 1.34) | (np.abs(a[:, 0]) > .15), .006, .0115), VX, 0); lap(me, int(26*k9))
a = co(me); arm = region(a, 'upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb'); t = arm_t(a); hd = region(a, 'head')
keep_faces(me, ((arm < .5) & (a[:, 2] > .93) & (np.hypot(a[:, 0], a[:, 1]+.008) > np.where(a[:, 2] > 1.40+.095*np.clip((a[:, 1]+.03)/.05, 0, 1), .068, 0)) & (hd < .3)) | ((arm >= .5) & (t < .84)))
biggest(me)
def shirt_folds(p, n):
    s = 1 if p.x > 0 else -1; q = Vector((abs(p.x), p.y, p.z)); t = (q-SHO).dot((ELB-SHO).normalized())/(ELB-SHO).length
    if abs(p.x) > .165 and t > .05:
        c = SHO.lerp(ELB, t); a = math.atan2(p.y-c.y, abs(p.x)-c.x); nn = noise.noise(Vector((p.x*8+s*3, p.y*8, p.z*7)))
        m = smooth01(.5+1.5*noise.noise(Vector((p.x*11+s*9, p.y*11, p.z*9))))
        return (.0035+.0065*smooth01((t-.45)/.3))*fold(p.z*85+1.8*sin(a-.8)+3.4*nn)*(.2+.8*m)+.0026*(ridge(Vector((p.x*18, p.y*18, p.z*30+a)))-.45)
    f = .0055*(ridge(Vector((p.x*8*s+p.z*9, p.y*8, p.z*10)))-.45); w = exp(-((p.z-1.03)/.06)**2)
    return f+.0045*w*fold(p.z*70+2.5*noise.noise(p*7)+1.5*s*p.x*8)
displace(me, shirt_folds); shirt_o = solid(finish(me, "Camisa", "tela"), .0015, .0004); CT_ = treeof(me)
A = (ELB-SHO).normalized()
for s in (1, -1):                                       # manga remangada: tres vueltas de tela
    c = lambda t: Vector((s*SHO.lerp(ELB, t).x, *SHO.lerp(ELB, t).yz)); ax = Vector((s*A.x, A.y, A.z)); e1 = ax.orthogonal().normalized(); e2 = ax.cross(e1)
    def rad(t, a):
        d = e1*cos(a)+e2*sin(a); h = CT_.ray_cast(c(t)+d*.12, -d)[0]; return (h-c(t)).length if h and (h-c(t)).length > .03 else .048
    R0 = [sum(rad(.70+.03*j, 2*pi*i/60) for j in range(4))/4 for i in range(60)]
    for _ in range(4): R0 = [(R0[i-1]+R0[i]*2+R0[(i+1) % 60])/4 for i in range(60)]
    prof = [(.68, .001), (.685, .0065), (.70, .0095), (.735, .0100), (.750, .0085), (.757, .0062), (.764, .0092), (.79, .0112), (.835, .0108), (.850, .0090), (.858, .0070), (.866, .0088), (.89, .0092), (.915, .0070), (.922, .0020), (.90, -.004), (.86, -.006)]
    def mg(u, v):
        x = v*(len(prof)-1); i = min(int(x), len(prof)-2); f = x-i; tt = prof[i][0]*(1-f)+prof[i+1][0]*f; q = prof[i][1]*(1-f)+prof[i+1][1]*f; a = 2*pi*u
        k = u*60; r = R0[int(k) % 60]*(1-k % 1)+R0[(int(k)+1) % 60]*(k % 1); w = .0030*(ridge(Vector((cos(a)*1.6+s*5, sin(a)*1.6, v*2.2)))-.4)+.0022*sin(a*3+v*9+s)
        tt += .010*noise.noise(Vector((cos(a)*1.3, sin(a)*1.3, s*4))); return c(tt)+(e1*cos(a)+e2*sin(a))*(r*.99+q+(w if q > .004 else 0))
    gridm("Manga_vuelta", mg, 90, 80, "tela2", True, c=c(.8))
# camiseta y cuello de camisa
NK = bp('neck_01')
def neck_r(a, z, tr=SKT):
    d = Vector((sin(a), -cos(a), 0)); c = Vector((0, -.012, z)); h = tr.ray_cast(c+d*.25, -d)[0]; return min((h-c).length, .115) if h else .07
nz_ = NK.z
def scarf(u, v):        # panuelo tactico: rollo de tela con pliegues, mas caido por delante
    a = 2*pi*u; fr = (1+cos(a))/2; b = 2*pi*v; z = nz_+.012-.040*fr**1.6; r = Rn[int(u*96) % 96]
    k = .0062*fold(b*2.0+a*1.0+2.2*noise.noise(Vector((cos(a)*1.5, sin(a)*1.5, 2))))+.0050*(ridge(Vector((cos(a)*3+cos(b)*.5, sin(a)*3, sin(b)*.9+a*.3)))-.45)
    rr, rz_ = .0155+k+.005*fr, .0265+k+.007*fr
    return Vector((sin(a)*(r+.013-rr*cos(b)*1), -.012-cos(a)*(r+.013-rr*cos(b)), z+rz_*sin(b)-.010*cos(b)*-1))
Rn = [neck_r(2*pi*i/96, nz_+.012-.042*((1+cos(2*pi*i/96))/2)**1.6) for i in range(96)]
for _ in range(10): Rn = [(Rn[i-1]+Rn[i]*2+Rn[(i+1) % 96])/4 for i in range(96)]
bm = bmesh.new(); G = [[bm.verts.new(scarf(i/192, j/56)) for i in range(192)] for j in range(56)]
for j in range(56):
    for i in range(192): bm.faces.new((G[j][i], G[j][(i+1) % 192], G[(j+1) % 56][(i+1) % 192], G[(j+1) % 56][i]))
from_bm(bm, "Panuelo", "panuelo")

# pantalon
me, _ = envelope(lambda a: np.where(a[:, 2] > .86, .0095, .0125+.004*np.clip((.45-a[:, 2])/.2, 0, 1)), VX, 0); lap(me, int(34*k9))
a = co(me); arm = region(a, 'upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb'); keep_faces(me, (arm < .5) & (a[:, 2] < .985) & (a[:, 2] > .205))
biggest(me)
def legc(z):
    if z > KNE.z: k = min(1, (HIP.z-z)/(HIP.z-KNE.z)); c = HIP.lerp(KNE, max(0, k))
    else: c = KNE.lerp(ANK, min(1, (KNE.z-z)/(KNE.z-ANK.z)))
    return c.x, c.y
def leg_folds(p, n):
    s = 1 if p.x > 0 else -1; cx, cy = legc(p.z); a = math.atan2(p.y-cy, abs(p.x)-cx); b = p.y > cy
    kn = exp(-((p.z-.50)/.07)**2)*(1 if b else .45); an = exp(-((p.z-.285)/.05)**2); cr = exp(-((p.z-.80)/.06)**2)*(0 if b else 1)
    nn = noise.noise(Vector((p.x*6+s*4, p.y*6, p.z*4))); m = smooth01(.5+1.6*noise.noise(Vector((p.x*8+s*7, p.y*8, p.z*6))))
    ph = p.z*66+1.8*sin(a+.8)+3.4*nn
    if p.z > .76: ph = p.z*52-abs(p.x)*46+2.6*nn
    up = 1-.6*smooth01((p.z-.80)/.08)
    f = up*((.0042+.0068*kn+.0085*an+.0032*cr)*fold(ph)*(.2+.8*m)+.0030*(ridge(Vector((p.x*14, p.y*14, p.z*22+a)))-.45))
    return f+.010*exp(-((p.z-.262)/.028)**2)-.004*smooth01((.225-p.z)/.02)          # bombacho sobre la bota
displace(me, leg_folds); leg_o = solid(finish(me, "Pantalon", "tela"), .0015, .0004); LT = treeof(me)
bpy.context.view_layer.update()

# ---------------------------------------------------------------- guantes sobre la mano real
gm = bme.copy(); keep_faces(gm, (wHand > .02) & (V0[:NB, 2] < WRI.z+.03)); gm = sub(gm, 1)
for s in (1, -1):
    m2 = gm.copy(); a = co(m2); keep_faces(m2, a[:, 0]*s > 0); a = co(m2); N_ = np.empty(len(a)*3); m2.vertices.foreach_get("normal", N_); a += N_.reshape(-1, 3)*.0022
    m2.vertices.foreach_set("co", a.ravel()); bm = bmesh.new(); bm.from_mesh(m2); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
    g_ = remesh(bm, .0032 if DRAFT else .0019, 3); sd = 'l' if s > 0 else 'r'; J = lambda n, e='head': bp(n+'_'+sd, e)
    W0, D = J('hand'), (J('middle_01')-J('hand')).normalized(); ac = (J('index_01')-J('pinky_01')); ac = (ac-D*ac.dot(D)).normalized(); dor = ac.cross(D).normalized(); dor = dor if dor.x*s > 0 else -dor
    displace(g_, lambda p, n: .0013*(ridge(p*42)-.5)+.0012*fold((p-W0).dot(D)*260+2*noise.noise(p*30))*exp(-(((p-W0).dot(D)-.004)/.016)**2))
    go = finish(g_, "Guante", "guante"); GT = treeof(g_); q = lambda d, f, n: W0+D*d+ac*f+dor*n
    pillow("Guante_dorso", q(.052, 0, .02), ac, D, .056, .044, -dor, GT, .0030, "guante2", rad=.012, its=4, res=.003, edge=.004)
    for f in ('index', 'middle', 'ring', 'pinky'):
        a_, b_ = J(f+'_01'), J(f+'_02'); fd = (b_-a_).normalized(); hh, n, _, _ = GT.ray_cast(a_+dor*.05, -dor)
        if hh: rbox("Nudillo", (.0165, .008, .021), frame(hh+dor*.0012, dor, -D), "guante_duro", .0036, res=.004)
        m_ = a_.lerp(b_, .72); hh = GT.ray_cast(m_+dor*.04, -dor)[0]
        if hh: rbox("Falange", (.0125, .0045, .015), frame(hh+dor*.0006, dor, -fd), "guante_duro", .002, res=.004)
    E1 = ac; E2 = dor
    strap("Guante_correa", [q(-.004, .045*cos(t), .045*sin(t)) for t in [2*pi*i/12 for i in range(12)]], .020, "guante_duro", GT, .0022, .0015, closed=True, n=50)
    ar = (WRI-ELB).normalized(); ar = Vector((s*ar.x, ar.y, ar.z)); T0 = W0-ar*.012; o1 = ar.orthogonal().normalized(); o2 = ar.cross(o1); BT_ = bvh_of(skin)
    def cuff(u, v):
        t = 2*pi*u; d = o1*cos(t)+o2*sin(t); z = -.022+.026*v; cc = T0+ar*z; h = BT_.ray_cast(cc+d*.06, -d)[0]; r = min((h-cc).length, .036) if h else .026
        return cc+d*(r+(.0050 if .06 < v else .0008)+.0010*fold(v*20)+.0008*noise.noise(d*4+Vector((0, 0, v*5))))
    cf = gridm("Guante_puno", cuff, 60, 14, "guante2", True, c=T0); solid(cf, .0015, .0004)
    if s > 0:                                           # reloj en la muneca izquierda
        cw = T0-ar*.040; ro = []
        for i in range(24): t = 2*pi*i/24; ro.append(cw+(o1*cos(t)+o2*sin(t))*.06)
        strap("Reloj_correa", ro, .020, "oscuro", BT_, .0024, .0012, closed=True, n=60)
        h, n, _, _ = BT_.ray_cast(cw+dor*.06, -dor); F_ = frame(h+dor*.0065, dor, ar)
        lathe("Reloj", [(0, .0062), (.0150, .0062), (.0165, .0072), (.0185, .0066), (.0195, .0045), (.0195, -.004), (0, -.004)], "polimero", F_ @ Matrix.Rotation(pi/2, 4, 'X'), seg=40)
        lathe("Reloj_cristal", [(0, .0068), (.0148, .0066), (.0149, .006)], "lente", F_ @ Matrix.Rotation(pi/2, 4, 'X'), seg=40)

# ---------------------------------------------------------------- botas altas de cordones
BS = .86
for s in (1, -1):
    fo = ANK; toe = bp('ball_l'); ang = math.degrees(math.atan2(toe.x-fo.x, -(toe.y-fo.y)))
    M = TR(s*fo.x, fo.y+.004, 0, rz=s*ang) @ Matrix.Scale(BS, 4); Mi = M.inverted(); bm = bmesh.new()
    loft_bm([(0, .010, .292, .056, .064), (0, .010, .25, .056, .065), (0, .012, .21, .052, .062), (0, .012, .16, .048, .058), (0, .010, .115, .046, .060), (0, .006, .08, .045, .064), (0, 0, .045, .043, .066)], seg=48, sub=6, bm=bm)
    loft_bm([(0, .082, .055, .024, .028), (0, .068, .060, .038, .042), (0, .03, .066, .042, .052), (0, -.02, .074, .044, .058), (0, -.07, .064, .046, .046), (0, -.125, .052, .049, .036),
             (0, -.17, .048, .044, .031), (0, -.202, .045, .031, .025), (0, -.216, .042, .012, .012)], seg=48, sub=6, bm=bm, power=2.4, up=Z)
    for v in bm.verts: v.co.z = max(v.co.z, .024)
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts); me = remesh(bm, .0055 if DRAFT else .0032, 5)
    def bootd(p, n):
        q = Mi @ p; f = .0030*exp(-((q.y+.10)/.028)**2)*(q.z > .05)*sin(q.y*300+2*noise.noise(p*20))
        f += .0036*exp(-((q.z-.135)/.03)**2)*fold(q.z*150+q.y*30+noise.noise(p*15))
        f += .0024*smooth01((-.135-q.y)/.004)+.0022*smooth01((q.y-.040-(.1-q.z)*.15)/.004)*(q.z < .15)+.0018*smooth01((.054+.012*sin(q.y*25)-q.z)/.003)
        f += .0020*smooth01((q.z-.262)/.003)+.0016*exp(-((abs(q.x)-.030)/.0022)**2)*(q.y < 0)*(q.z > .09)
        return f-(.0022 if abs(q.x) < .017 and q.y < -.01 and q.y > -.13 else 0)+.0009*noise.noise(p*45)
    displace(me, bootd); boot = finish(me, "Bota", "bota"); boot.data.materials.append(MATS["bota_cuero"])
    for pl in me.polygons:
        q = Mi @ pl.center
        if q.y < -.135 or (q.y > .040+(.1-q.z)*.15 and q.z < .15) or q.z < .054+.012*sin(q.y*25): pl.material_index = 1
    BT = treeof(me)
    loft("Bota_cuello", [(*(M @ Vector((0, .010, z))), rx*BS, ry*BS) for z, rx, ry in ((.272, .055, .063), (.276, .060, .069), (.292, .060, .069), (.300, .057, .066), (.300, .050, .058))], "bota_cuero", seg=48, sub=4)
    ks = [(.095, .010), (.086, .030), (.05, .042), (-.02, .040), (-.08, .046), (-.13, .051), (-.18, .045), (-.212, .027), (-.226, .008)]
    def w_(y):
        for (a, p), (b, q) in zip(ks, ks[1:]):
            if b <= y <= a: return p+(q-p)*(a-y)/(a-b)
        return .008
    ys = [.095-.321*i/60 for i in range(61)]
    def slab(nm, g, z0, z1, m):
        out = [(w_(y)+g, y) for y in ys]+[(-w_(y)-g, y) for y in reversed(ys)]; bm = bmesh.new()
        A_ = [bm.verts.new((x, y, z0)) for x, y in out]; B_ = [bm.verts.new((x, y, z1)) for x, y in out]; bm.faces.new(A_); bm.faces.new(B_)
        for i in range(len(A_)): j = (i+1) % len(A_); bm.faces.new((A_[i], A_[j], B_[j], B_[i]))
        bmesh.ops.transform(bm, matrix=M, verts=bm.verts); o = from_bm(bm, nm, m, smooth=False); b = o.modifiers.new("Bisel", 'BEVEL'); b.width = .002; b.segments = 3; b.limit_method = 'ANGLE'
    slab("Suela", .003, .012, .024, "bota_goma"); slab("Entresuela", .0045, .024, .036, "bota_goma")
    for i in range(14):
        y = .082-.021*i
        if -.052 < y < .0 and i % 2: continue
        for q in (1, -1): rbox("Taco", (.026*BS, .013*BS, .014*BS), M @ Matrix.Scale(1/BS, 4) @ TR(BS*q*(w_(y)-.009), BS*y, BS*.008, rz=q*14), "bota_goma", .002, res=.02)
    # cordones: empeine y cana
    R3 = M.to_3x3().normalized(); row = []
    for i in range(5):
        y = -.112+.022*i; r = [BT.ray_cast(M @ Vector((x, y, .4)), R3 @ Vector((0, 0, -1)))[0] for x in (-.021, 0, .021)]
        if all(r) and all((Mi @ k).z < .13 for k in r): row.append([k+Z*.0012 for k in r])
    for i in range(8):
        z = .125+.0205*i; r = [BT.ray_cast(M @ Vector((x, -.3, z)), R3 @ Y)[0] for x in (-.022, 0, .022)]
        if all(r): row.append([k-(R3 @ Y)*.0012 for k in r])
    for a, b in zip(row, row[1:]):
        out = ((a[1]+b[1])/2-(M @ Vector((0, .01, .12)))).normalized()*.0030
        for q in (0, 2): tube("Cordon", [a[q], (a[1]+b[1])/2+out, b[2-q]], .0017, "poli_verde", seg=7, sub=4)
    for a in row:
        for q in (0, 2):
            nn = BT.find_nearest(a[q])[1]; button(a[q]-nn*.0008, nn, .0036, "laton")
    e = row[-1]; o_ = -(R3 @ Y)
    for q in (1, -1):
        sx = R3 @ X*q; tube("Cordon_lazo", [e[1]+o_*.004, e[1]+o_*.010+sx*.014+Z*.006, e[1]+o_*.009+sx*.026-Z*.008, e[1]+o_*.008+sx*.014-Z*.012, e[1]+o_*.004], .0016, "poli_verde", seg=7)
        tube("Cordon_cabo", [e[1]+o_*.004, e[1]+o_*.009+sx*.008-Z*.016, e[1]+o_*.006+sx*.011-Z*.040], .0016, "poli_verde", seg=7)
