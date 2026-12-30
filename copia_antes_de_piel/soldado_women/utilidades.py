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
