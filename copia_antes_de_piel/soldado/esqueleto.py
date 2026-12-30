"""Esqueleto y pesos del soldado. Mismos huesos, nombres y jerarquia que soldado_women (la pose de reposo difiere un poco: usar retargeting al compartir animaciones).
Se ejecuta despues de build_soldado.py y antes de exportar.py; se puede repetir sin problema:
blender -b soldado.blend --python esqueleto.py"""
import bpy, numpy as np
from math import radians
from mathutils import Vector, Matrix
col = bpy.data.collections["Soldado"]; raiz = bpy.data.objects["Soldado_raiz"]; raiz.rotation_euler = (0, 0, 0); raiz.location = (0, 0, 0)
viejo = bpy.data.objects.get("Soldado_rig")
if viejo:
    for o in col.objects:
        if o.type == 'MESH':
            o.vertex_groups.clear(); o.parent = raiz
            for m in [m for m in o.modifiers if m.type == 'ARMATURE']: o.modifiers.remove(m)
    bpy.data.objects.remove(viejo)
V = lambda *a: Vector(a)
# ---------------------------------------------------------------- articulaciones (lado izquierdo, x > 0), medidas del modelo
SHO, ELB, WRI = V(.168, .006, 1.452), V(.300, .024, 1.225), V(.338, -.062, .985)
HIP, KNE, ANK = V(.100, .004, .925), V(.163, -.004, .560), V(.222, .022, .105)
D = V(-.10, -.20, -.97).normalized(); Nn = V(.86, -.50, 0); Nn = (Nn-D*Nn.dot(D)).normalized(); Fw = Nn.cross(D); Fw = Fw if Fw.y < 0 else -Fw
mano = lambda d, f, n: WRI+D*d+Fw*f+Nn*n
pie = lambda y, z: Matrix.Translation((.222, .012, 0)) @ Matrix.Rotation(radians(13), 4, 'Z') @ V(0, y, z)
H = {"Root": (V(0, 0, 0), V(0, 0, .15), None), "pelvis": (V(0, 0, .950), V(0, .004, 1.045), "Root"), "spine_01": (V(0, .004, 1.045), V(0, .004, 1.110), "pelvis"),
     "spine_02": (V(0, .004, 1.110), V(0, .004, 1.190), "spine_01"), "spine_03": (V(0, .004, 1.190), V(0, .010, 1.520), "spine_02"),
     "neck_01": (V(0, .010, 1.520), V(0, .002, 1.625), "spine_03"), "head": (V(0, .002, 1.625), V(0, .002, 1.840), "neck_01")}
DED = {"index": (.034, .076, 0), "middle": (.0115, .085, 1), "ring": (-.0115, .079, 2), "pinky": (-.033, .064, 3)}
L = {"clavicle": (V(.030, -.010, 1.468), SHO, "spine_03"), "upperarm": (SHO, ELB, "clavicle"), "lowerarm": (ELB, WRI, "upperarm"), "hand": (WRI, mano(.095, 0, 0), "lowerarm"),
     "thigh": (HIP, KNE, "pelvis"), "calf": (KNE, ANK, "thigh"), "foot": (ANK, pie(-.135, .030), "calf"), "ball": (pie(-.135, .030), pie(-.215, .030), "foot")}
for f, (y, l, i) in DED.items():
    c = 1+.18*i; q = [mano(.098, y, 0), mano(.105+l*.46, y*1.08, -.012*c), mano(.105+l*.76, y*1.07, -.032*c), mano(.105+l*.95, y*1.04, -.051*c)]
    for k in range(3): L[f"{f}_0{k+1}"] = (q[k], q[k+1], f"{f}_0{k}" if k else "hand")
q = [mano(.022, .024, -.006), mano(.054, .052, -.015), mano(.080, .062, -.025), mano(.113, .062, -.037)]
for k in range(3): L[f"thumb_0{k+1}"] = (q[k], q[k+1], f"thumb_0{k}" if k else "hand")
esp = lambda v, s: V(v.x*s, v.y, v.z)
for s, t in ((1, "_l"), (-1, "_r")):
    for n, (a, b, p) in L.items(): H[n+t] = (esp(a, s), esp(b, s), p if p in ("spine_03", "pelvis") else p+t)
arm = bpy.data.armatures.new("Esqueleto"); rig = bpy.data.objects.new("Soldado_rig", arm); col.objects.link(rig); rig.parent = raiz
bpy.context.view_layer.objects.active = rig; bpy.ops.object.select_all(action='DESELECT'); rig.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
for n, (a, b, p) in H.items(): e = arm.edit_bones.new(n); e.head, e.tail, e.roll = a, b, 0
for n, (a, b, p) in H.items():
    if p: arm.edit_bones[n].parent = arm.edit_bones[p]
arm.edit_bones["Root"].use_deform = False; bpy.ops.object.mode_set(mode='OBJECT'); arm.display_type = 'STICK'; rig.show_in_front = True

# ---------------------------------------------------------------- pesos
NM = list(H); IX = {n: i for i, n in enumerate(NM)}
def ss(x): x = np.clip(x, 0, 1); return x*x*(3-2*x)
def corte(P, a, b, ancho):      # 0 antes de la articulacion b, 1 despues, medido segun el eje a->b
    d = np.array((b-a).normalized()); return ss(((P-np.array(b)) @ d)/ancho+.5)
def lados(P, lado):
    """Pasa todo a x > 0 y devuelve la mascara de cada lado."""
    s = np.where(P[:, 0] >= 0, 1, -1) if lado is None else np.full(len(P), lado); return s, P*np.stack([s, np.ones(len(P)), np.ones(len(P))], 1)
def pon(W, s, n, v):
    for q, t in ((1, "_l"), (-1, "_r")): W[s == q, IX[n+t]] += v[s == q]
def w_columna(P):
    W = np.zeros((len(P), len(NM))); z = P[:, 2]; r = np.ones(len(P))
    for n, c, an in (("neck_01", 1.535, .05), ("spine_03", 1.180, .05), ("spine_02", 1.115, .05), ("spine_01", 1.055, .05)):
        k = ss((z-c)/an+.5)*r; W[:, IX[n]] = k; r = r-k
    W[:, IX["pelvis"]] = r; return W
def w_brazo(P, s, Q):            # Q: puntos llevados a x > 0
    W = np.zeros((len(P), len(NM))); a = corte(Q, SHO, ELB, .085); b = corte(Q, ELB, WRI, .035)
    pon(W, s, "upperarm", 1-a); pon(W, s, "lowerarm", a*(1-b)); pon(W, s, "hand", a*b); return W
def w_pierna(P, s, Q):
    W = np.zeros((len(P), len(NM))); a = corte(Q, HIP, KNE, .10); b = ss((.135-Q[:, 2])/.07+.5)*(Q[:, 2] < .19)
    e = np.array((pie(-1, 0)-pie(0, 0))); c = ss((((Q-np.array(pie(-.135, .03))) @ e))/.035+.5)*(Q[:, 2] < .10)
    pon(W, s, "thigh", 1-a); pon(W, s, "calf", a*(1-b)); pon(W, s, "foot", a*b*(1-c)); pon(W, s, "ball", a*b*c); return W
def w_camisa(P):
    s, Q = lados(P, None); z = Q[:, 2]; k = np.clip((z-1.34)/.16, 0, 1); xb = .200-.040*k; an = .012+.085*k
    a = ss((Q[:, 0]-xb)/an+.5)[:, None]; T = w_columna(P); cl = ss((Q[:, 0]-.05)/.10)*ss((z-1.36)/.09)*.8
    m = T[:, IX["spine_03"]]*cl; T[:, IX["spine_03"]] -= m; pon(T, s, "clavicle", m); return T*(1-a)+w_brazo(P, s, Q)*a
def w_pantalon(P):
    s, Q = lados(P, None); a = ss((.975-Q[:, 2]-.35*np.clip(.10-Q[:, 0], 0, .1))/.13)[:, None]; T = np.zeros((len(P), len(NM))); T[:, IX["pelvis"]] = 1
    return T*(1-a)+w_pierna(P, s, Q)*a
def w_guante(P, s0):
    s, Q = lados(P, s0); n = len(P); d = (Q-np.array(WRI)) @ np.array(D); f = (Q-np.array(WRI)) @ np.array(Fw); W = np.zeros((n, len(NM))); dist = []; C = []
    for g in (*DED, "thumb"):
        J = [np.array(L[f"{g}_0{k}"][0]) for k in (1, 2, 3)]+[np.array(L[g+"_03"][1])]; m = np.full(n, 9.)
        for a, b in zip(J, J[1:]): t = np.clip(((Q-a) @ (b-a))/((b-a) @ (b-a)), 0, 1); m = np.minimum(m, np.linalg.norm(Q-a-t[:, None]*(b-a), axis=1))
        dist.append(m); C.append(J)
    dist = np.array(dist); dist[4, :] += np.where(d > .095, .004, 0); k = dist.argmin(0)
    for i, (g, J) in enumerate(zip((*DED, "thumb"), C)):
        u = [ss(((Q-J[j]) @ ((J[j+1]-J[j])/np.linalg.norm(J[j+1]-J[j])))/w+.5) for j, w in ((0, .028 if g == "thumb" else .020), (1, .014), (2, .012))]
        m = (k == i)
        if g == "thumb": u[0] = u[0]*ss((.022-dist[4])/.010+.5)
        x1 = u[0]*m; x2 = x1*u[1]; x3 = x2*u[2]; pon(W, s, g+"_01", x1-x2); pon(W, s, g+"_02", x2-x3); pon(W, s, g+"_03", x3)
    r = 1-W.sum(1); h = ss((d+.004)/.028+.5); pon(W, s, "hand", r*h); pon(W, s, "lowerarm", r*(1-h)); return W
def suavizar(o, W, its):
    e = np.empty(len(o.data.edges)*2, np.int32); o.data.edges.foreach_get("vertices", e); a, b = e.reshape(-1, 2).T; n = len(W); c = np.maximum(np.bincount(e, minlength=n), 1); J = np.nonzero(W.any(0))[0]; w = W[:, J]
    for _ in range(its): w = .4*w+.6*np.stack([(np.bincount(a, w[b, j], n)+np.bincount(b, w[a, j], n))/c for j in range(len(J))], 1)
    W = W.copy(); W[:, J] = w; return W
BRAZO = ("Bolsillo_brazo", "Tapa_brazo", "Velcro_brazo", "Codera", "Puno")
PIERNA = ("Cargo", "Costura_bolsillo", "Rodillera", "Bolsillo_pantorrilla", "Tapa_pantorrilla", "Ajuste_pierna")
BOTA = ("Bota", "Bota_cuello", "Suela", "Entresuela", "Taco", "Cordon")
res = {}
for o in [o for o in col.objects if o.type == 'MESH']:
    nm = o.name.split('.')[0]; P = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get("co", P); P = P.reshape(-1, 3); c = P.mean(0); s0 = 1 if c[0] > 0 else -1; z = P[:, 2]
    def todo(n): W = np.zeros((len(P), len(NM))); W[:, IX[n]] = 1; return W
    lado = "_l" if s0 > 0 else "_r"; s = np.full(len(P), s0); Q = P*np.array([s0, 1, 1])
    if nm == "Camisa": W = suavizar(o, w_camisa(P), 10); t = "camisa"
    elif nm == "Pantalon": W = suavizar(o, w_pantalon(P), 14); t = "pantalon"
    elif nm == "Guante": W = suavizar(o, w_guante(P, s0), 4); t = "guante"
    elif nm in BRAZO: W = w_brazo(P, s, Q); t = "brazo"
    elif nm.startswith(PIERNA): W = w_pantalon(P) if nm == "Costura_bolsillo" else w_pierna(P, s, Q); t = "pierna"
    elif nm in BOTA: W = todo("calf"+lado) if nm == "Bota_cuello" else w_pierna(np.repeat(c[None], len(P), 0), s, np.repeat(c[None]*[s0, 1, 1], len(P), 0)) if nm == "Taco" else w_pierna(P, s, Q); t = "bota"
    elif nm in ("Nudillo", "Falange"):              # rigidas: falange proximal del dedo mas cercano
        f = float((c*[s0, 1, 1]-np.array(WRI)) @ np.array(Fw)); g = min(DED, key=lambda k: abs(DED[k][0]-f)); W = todo(g+"_01"+lado); t = "dedos"
        if nm == "Nudillo": W = W*.5+todo("hand"+lado)*.5
    elif nm in ("Guante_dorso", "Correa_guante"): W = todo("hand"+lado); t = "mano"
    elif nm in ("Braga_cuello", "Cuello_camisa", "Cable_PTT"):   # transicion pecho - cuello - cabeza
        W = np.zeros((len(P), len(NM))); a = ss((z-1.525)/.05+.5); b = ss((z-1.615)/.06+.5); W[:, IX["spine_03"]] = 1-a; W[:, IX["neck_01"]] = a*(1-b); W[:, IX["head"]] = a*b; t = "cuello"
    elif c[2] > 1.60 and not nm.startswith(("Antena", "Tubo_agua", "Tubo_espalda", "Radio", "Asa")): W = todo("head"); t = "cabeza"
    elif c[2] > 1.115: W = todo("spine_03"); t = "chaleco"
    else: W = todo("pelvis"); t = "cinturon"
    res.setdefault(t, set()).add(nm)
    W[W < .01] = 0                                    # maximo 4 huesos por vertice, como piden los motores
    if (W > 0).sum(1).max() > 4: W[W < np.sort(W, 1)[:, [-4]]] = 0
    W /= W.sum(1, keepdims=True)
    for j in np.nonzero(W.any(0))[0]:
        g = o.vertex_groups.new(name=NM[j]); w = W[:, j]; k = np.nonzero(w)[0]
        if np.ptp(w) < 1e-9: g.add(list(range(len(w))), float(w[0]), 'REPLACE')
        else:
            for i in k: g.add([int(i)], float(w[i]), 'REPLACE')
    o.parent = rig; m = o.modifiers.new("Esqueleto", 'ARMATURE'); m.object = rig
    o.modifiers.move(len(o.modifiers)-1, 0)
for t, n in res.items(): print("PIEZAS", t, sorted(n))
bpy.context.view_layer.update(); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_mainfile(); print("ESQUELETO OK", len(arm.bones))
