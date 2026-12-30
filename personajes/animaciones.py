"""Animaciones de los dos soldados (mismos clips, adaptados a las medidas de cada esqueleto).
Se ejecuta despues de exportar.py; no modifica los .blend ni los .glb originales:
blender -b --python animaciones.py -- [soldado] [soldado_women]
   -> <personaje>/<personaje>_animado.glb, <personaje>/<personaje>_animado.blend y <personaje>/animaciones.json

Los clips van en el sitio (sin desplazamiento): animaciones.json da la velocidad a la que los pies no patinan.
El arma va siempre en la mano derecha: colgarla del nodo "socket_arma" (origen en la empunadura, canon hacia +Z en glTF).
Cada clip de fusil tiene su version de pistola a dos manos con el prefijo "pistola_" (mismo socket_arma, ../armas/pistola/pistola.glb).
Ejes de Blender: el personaje mira a -Y, su izquierda es +X. Angulos en grados: pitch + inclina hacia delante, yaw + gira a su izquierda."""
import bpy, json, os, sys
import numpy as np
from math import radians, sin, cos, pi, acos, degrees
from mathutils import Vector, Matrix, Quaternion
AQUI = os.path.dirname(os.path.abspath(__file__)); FPS = 30
V = lambda *a: Vector(a)
X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
giro = lambda eje, g: Matrix.Rotation(radians(g), 3, eje)
def E(pitch=0, roll=0, yaw=0): return giro(Z, yaw) @ giro(X, pitch) @ giro(Y, roll)
def marco(a, b):                       # base ortonormal con a como primer eje y b aproximado como segundo
    a = a.normalized(); b = (b-a*b.dot(a)).normalized(); return Matrix((a, b, a.cross(b))).transposed()
def mezcla(A, B, t): return A.to_quaternion().slerp(B.to_quaternion(), t).to_matrix()

# ================================================================ curvas
def curva(claves, t, ciclo=None):
    """Interpolacion cubica monotona (sin rebotes) de [(t, valor), ...]; ciclo = periodo si la curva se repite."""
    k = sorted(claves)
    if ciclo:
        t = t % ciclo; k = [(a-ciclo, v) for a, v in k]+k+[(a+ciclo, v) for a, v in k]
    if t <= k[0][0]: return k[0][1]
    if t >= k[-1][0]: return k[-1][1]
    i = max(j for j in range(len(k)) if k[j][0] <= t)
    s = [(k[j+1][1]-k[j][1])/(k[j+1][0]-k[j][0]) for j in range(len(k)-1)]
    def m(j):
        if j == 0 or j == len(k)-1 or s[j-1]*s[j] <= 0: return 0
        return 2*s[j-1]*s[j]/(s[j-1]+s[j])
    h = k[i+1][0]-k[i][0]; u = (t-k[i][0])/h; a, b = k[i][1], k[i+1][1]
    return a*(2*u**3-3*u*u+1)+b*(3*u*u-2*u**3)+h*(m(i)*(u**3-2*u*u+u)+m(i+1)*(u**3-u*u))
def onda(p, n=1, fase=0): return sin(2*pi*(n*p-fase))

# ================================================================ pose por parametros
BASE = dict(
    px=0, py=0, pz=-.025, pp=2, pr=0, pyaw=0,        # pelvis: desplazamiento (m) y giros
    sp=4, sr=0, sy=0,                                # columna, relativa a la pelvis
    hp=0, hr=0, hy=0,                                # cabeza, absoluta
    cl=0, cr=0,                                      # clavicula: + sube el hombro
    lx=0, ly=-.03, lz=0, lp=0, lyaw=0, lt=1, lk=0,   # pie izquierdo: lateral (+ fuera), y, altura, pitch, yaw, dedos planos, rodilla fuera
    rx=0, ry=.05, rz=0, rp=0, ryaw=0, rt=1, rk=0,
    ax=-.09, ay=-.29, az=-.25, ap=30, ar=0, ayaw=48, rc=1,   # fusil respecto a los hombros; rc = cuanto sigue al pecho
    ml=1, mr=1, gy=.23, gz=.035,                     # peso de cada mano sobre el fusil; punto de agarre izquierdo
    ix=.25, iy=-.1, iz=.95, ifx=0, ify=0, ifz=-1, ipx=-1, ipy=0, ipz=0,   # mano izquierda libre: posicion, dedos, palma
    dx=-.25, dy=-.1, dz=.95, dfx=0, dfy=0, dfz=-1, dpx=1, dpy=0, dpz=0,   # mano derecha libre
    el=.55, er=.65,                                  # codos: + hacia fuera
    fl=.55, fr=.75, fi=.55, fg=.3,                   # cierre de los dedos; fi = indice derecho sobre el gatillo, fg = pulgar izquierdo
    gx=0, gfx=-.42, gfy=-.86, gfz=.22, gpx=-.30, gpy=0, gpz=.95,   # mano izquierda sobre el arma: lateral, direccion de los dedos, palma
    mira=0, mz=0)                                    # mira = 1 pone las miras de la pistola a la altura de los ojos; mz = correccion (m)
APUNTAR = dict(BASE, pz=-.055, pyaw=-24, pp=5, sp=9, sy=-8, hp=19, hr=-11, hy=-3, cr=7, cl=3, ax=-.07, ay=-.27, az=.055, ap=0, ayaw=0, rc=0,
               ly=-.15, lx=-.02, ry=.17, rx=0, ryaw=-12, el=.25, er=.8)
RODILLA = dict(APUNTAR, pz=-.54, py=.03, rz=.014, pp=4, sp=8, ly=-.33, lx=-.04, ry=.36, rx=-.04, rp=62, ryaw=-6, rk=.25, lk=.12)
def mas(d, **k):                        # suma a los valores de d
    r = dict(d)
    for n, v in k.items(): r[n] += v
    return r

# ================================================================ esqueleto
ALZA = .0785                            # altura de las miras de la pistola sobre su origen
class Cuerpo:
    def __init__(s, rig):
        s.rig = rig; s.B = rig.data.bones; s.h = {b.name: b.head_local.copy() for b in s.B}; s.R = {b.name: b.matrix_local.to_3x3() for b in s.B}
        s.pad = {b.name: b.parent.name if b.parent else None for b in s.B}; h = s.h
        s.kp = ((h["calf_l"]-h["thigh_l"]).length+(h["foot_l"]-h["calf_l"]).length)/.8294
        s.kb = ((h["lowerarm_l"]-h["upperarm_l"]).length+(h["hand_l"]-h["lowerarm_l"]).length)/.5207
        s.hombros = (h["upperarm_l"]+h["upperarm_r"])/2; s.mano = {}; s.pie = {}; s.exceso = {}; s.torsion = {}
        for l, sg in (("l", 1), ("r", -1)):
            f = h["middle_01_"+l]-h["hand_"+l]; s.mano[l] = marco(f, f.cross(h["index_01_"+l]-h["pinky_01_"+l])*sg)
            a = h["foot_"+l]; d = h["ball_"+l]-a; d.z = 0; d.normalize(); q = h["ball_"+l].copy(); q.z = 0; t = a-d*.055; t.z = 0
            s.pie[l] = dict(tob=a, ade=d, bola=q, talon=t, lat=Z.cross(d))
        s.ojo = h["head"]+V(0, 0, .09); s.clip = ""
    def pon(s, n, D):                   # D: giro respecto al reposo, en ejes del personaje
        p = s.pad[n]; s.D[n] = D; s.P[n] = s.P[p]+s.D[p] @ (s.h[n]-s.h[p])
    def miembro(s, a, b, c, obj, polo, bis0):
        """IK de dos huesos a-b hasta c. bis0: eje de la bisagra en reposo."""
        h = s.h; u0, v0 = h[b]-h[a], h[c]-h[b]; la, lb = u0.length, v0.length; o = s.P[a]; r = obj-o; d = r.length; mx = (la+lb)*.998
        if d > mx: s.exceso[s.clip, a] = max(s.exceso.get((s.clip, a), 0), d-mx); d = mx
        d = max(d, abs(la-lb)*1.05); e = r.normalized(); pl = (polo-e*polo.dot(e)).normalized(); ca = (la*la+d*d-lb*lb)/(2*la*d)
        cod = o+e*(la*ca)+pl*(la*(max(0, 1-ca*ca))**.5); fin = o+e*d; bis = pl.cross(e)
        s.pon(a, marco(cod-o, bis) @ marco(u0, bis0).transposed()); s.pon(b, marco(fin-cod, bis) @ marco(v0, bis0).transposed())
    def pose(s, q):
        h = s.h; k = s.kp; s.D = {"Root": Matrix.Identity(3)}; s.P = {"Root": h["Root"].copy()}; D, P = s.D, s.P
        D["pelvis"] = E(q["pp"], q["pr"], q["pyaw"]); P["pelvis"] = h["pelvis"]+V(q["px"], q["py"], q["pz"])*k
        for n, f in (("spine_01", .3), ("spine_02", .3), ("spine_03", .4)): s.pon(n, D[s.pad[n]] @ E(q["sp"]*f, q["sr"]*f, q["sy"]*f))
        T = D["spine_03"]; cab = E(q["hp"], q["hr"], q["hy"]); s.pon("neck_01", mezcla(T, cab, .5)); s.pon("head", cab)
        # ---- piernas
        for l, sg in (("l", 1), ("r", -1)):
            f = s.pie[l]; pt = q[l+"p"]; G = giro(Z, q[l+"yaw"]); Dp = G @ Matrix.Rotation(radians(pt), 3, f["lat"]); base = f["tob"].copy(); base.z = 0
            piv = f["bola"] if pt > 0 else f["talon"]; suelo = base+G @ (piv-base)+V(q[l+"x"]*sg, q[l+"y"], q[l+"z"])*k
            tob = suelo+Dp @ (f["tob"]-piv); s.pon("thigh_"+l, Matrix.Identity(3))
            ad = (G @ f["ade"])*.5+(D["pelvis"] @ f["ade"])*.5; polo = ad+X*sg*q[l+"k"]+Z*.15; e0 = h["foot_"+l]-h["thigh_"+l]
            s.miembro("thigh_"+l, "calf_"+l, "foot_"+l, tob, polo, f["ade"].cross(e0)); s.pon("foot_"+l, Dp)
            s.pon("ball_"+l, Dp @ Matrix.Rotation(radians(-max(pt, 0)*q[l+"t"]), 3, f["lat"]))
        # ---- brazos y fusil
        for l, sg in (("l", 1), ("r", -1)): s.pon("clavicle_"+l, T @ giro(Y, -sg*q["c"+l]))
        kb = s.kb; med = P["spine_03"]+T @ (s.hombros-h["spine_03"]); C = mezcla(Matrix.Identity(3), T, q["rc"])
        A = C @ E(q["ap"], q["ar"], q["ayaw"]); emp = med+C @ (V(q["ax"], q["ay"], q["az"])*kb)
        if q["mira"]: ojo = P["head"]+D["head"] @ (s.ojo-h["head"]); emp.z += (ojo.z-ALZA+q["mz"]-emp.z)*q["mira"]
        for l, sg in (("r", -1), ("l", 1)):
            if l == "r": Mf = marco(V(0, -.93, -.36), V(1, 0, 0)); pf = V(0, 0, 0)
            else: Mf = marco(V(q["gfx"], q["gfy"], q["gfz"]), V(q["gpx"], q["gpy"], q["gpz"])); pf = V(q["gx"], -q["gy"], q["gz"])
            Mf = A @ Mf; pf = emp+A @ (pf*kb)-(Mf.col[0]*.085+Mf.col[1]*.028)*kb
            c = "i" if l == "l" else "d"; w = q["m"+l]
            if w < 1:
                Ml = marco(V(*[q[c+"f"+x] for x in "xyz"]), V(*[q[c+"p"+x] for x in "xyz"])); pl = V(q[c+"x"], q[c+"y"], q[c+"z"])*k
                Mf = mezcla(Ml, Mf, w); pf = pl.lerp(pf, w)
            Dm = Mf @ s.mano[l].transposed(); u0 = h["lowerarm_"+l]-h["upperarm_"+l]; v0 = h["hand_"+l]-h["lowerarm_"+l]
            s.pon("upperarm_"+l, Matrix.Identity(3)); polo = giro(Z, q["pyaw"]+q["sy"]) @ V(sg*q["e"+l], .35, -.9)
            s.miembro("upperarm_"+l, "lowerarm_"+l, "hand_"+l, pf, polo, u0.cross(v0))
            # la mitad del giro de la muneca la hace el antebrazo
            r = (D["lowerarm_"+l].transposed() @ Dm).to_quaternion(); eje = v0.normalized(); g = 2*np.arctan2(V(r.x, r.y, r.z).dot(eje), r.w); g = (g+pi) % (2*pi)-pi
            s.torsion[s.clip, l] = max(s.torsion.get((s.clip, l), 0), abs(degrees(g)))
            s.pon("lowerarm_"+l, D["lowerarm_"+l] @ Matrix.Rotation(g*.5, 3, eje)); s.pon("hand_"+l, Dm)
            flex = s.mano[l].col[2]
            for dedo in ("index", "middle", "ring", "pinky", "thumb"):
                c1 = q["f"+l]*((q["fg"] if l == "l" else .3) if dedo == "thumb" else q["fi"] if dedo == "index" and l == "r" and q["mr"] > .5 else 1)
                for j, a in ((1, 62), (2, 78), (3, 48)): n = f"{dedo}_0{j}_{l}"; s.pon(n, D[s.pad[n]] @ Matrix.Rotation(radians(a*c1), 3, flex))
        s.arma = (P["hand_r"]+D["hand_r"] @ s.agarre[0], D["hand_r"] @ s.agarre[1]) if hasattr(s, "agarre") else (emp, A)
        if not hasattr(s, "agarre"): i = D["hand_r"].transposed(); s.agarre = (i @ (emp-P["hand_r"]), i @ A)
    def bases(s):                       # giro local de cada hueso
        r = {}
        for n, p in s.pad.items():
            if p: r[n] = (s.R[n].transposed() @ s.D[p].transposed() @ s.D[n] @ s.R[n]).to_quaternion()
        return r, s.R["pelvis"].transposed() @ (s.P["pelvis"]-s.h["pelvis"])

# ================================================================ clips
def marcha(base, p, apoyo, zanc, alto, dirx=0, diry=-1, centro=0, pitch=()):
    """Coloca los dos pies en la fase p. zanc: metros que recorre el pie apoyado; el izquierdo pisa en p=0."""
    q = dict(base)
    for l, f, sg in (("l", 0, 1), ("r", .5, -1)):
        u = (p+f) % 1
        if u < apoyo: a = .5-u/apoyo; z = 0
        else:
            t = (u-apoyo)/(1-apoyo); m = -(1-apoyo)/apoyo; a = -.5*(2*t**3-3*t*t+1)+.5*(3*t*t-2*t**3)+m*(t**3-2*t*t+t)+m*(t**3-t*t)
            z = alto*sin(pi*t)**1.5
        d = a*zanc; q[l+"x"] += d*dirx*sg; q[l+"y"] += d*diry+centro; q[l+"z"] += z; q[l+"p"] = curva(pitch, u, 1); q[l+"t"] = curva([(0, 1), (apoyo+.06, 1), (apoyo+.24, .35), (.97, 1), (1, 1)], u)
    return q
def respira(q, t, T, a=1):
    o = onda(t/T); return mas(q, sp=-.9*a*o, cl=1.1*a*o, cr=1.1*a*o, pz=.003*a*o, az=.004*a*o)
CLIPS = {}
def clip(nombre, dur, bucle=True, vel=None, eventos=None):
    def d(f): CLIPS[nombre] = dict(f=f, n=round(dur*FPS), bucle=bucle, vel=vel, eventos=eventos or {}); return f
    return d
def claves(base, *k):
    """k: (segundo, {parametros}); un parametro ausente conserva el valor de la base."""
    ps = {n for _, d in k for n in d}
    def f(t): q = dict(base); q.update({n: curva([(a, d.get(n, base[n])) for a, d in k], t) for n in ps}); return q
    return f

@clip("reposo", 4)
def _(t):
    p = t/4; q = respira(BASE, t, 4); return mas(q, px=.012*onda(p), pr=.8*onda(p), sr=-.8*onda(p), hy=9*onda(p, 1, .15)+3*onda(p, 2), hp=1.5*onda(p, 2, .2))
@clip("apuntar", 3)
def _(t): p = t/3; return mas(respira(APUNTAR, t, 3, .6), ap=.35*onda(p, 1, .2), ayaw=.3*onda(p, 2))
@clip("agachado", 3)
def _(t): p = t/3; return mas(respira(RODILLA, t, 3, .6), ap=.35*onda(p, 1, .2), ayaw=.3*onda(p, 2))

P_AND = [(0, -16), (.09, 0), (.38, 0), (.52, 20), (.62, 42), (.74, 30), (.88, -8), (.96, -17)]
P_COR = [(0, -6), (.06, 0), (.15, 4), (.26, 28), (.36, 55), (.52, 55), (.74, 22), (.9, -6)]
P_ATR = [(0, 28), (.10, 5), (.18, 0), (.50, 0), (.62, -12), (.75, 8), (.9, 26)]
P_LAT = [(0, 6), (.1, 0), (.5, 0), (.6, 14), (.75, 16), (.9, 8)]
def andar(base, p, zanc, z, a=1, apoyo=.62, alto=.075, **k):
    q = marcha(dict(base, pz=z), p, apoyo, zanc, alto, **k); c = cos(2*pi*p)
    return mas(q, pz=-.016*a*cos(4*pi*(p-.04)), px=.022*a*onda(p, 1, .06), pr=-2.2*a*onda(p, 1, .04), sr=2.0*a*onda(p, 1, .04), pyaw=-6*a*c, sy=8*a*c)
@clip("caminar", 1.1, vel=(1.15, "adelante"))
def _(t):
    p = t/1.1; q = andar(dict(BASE, lx=-.07, rx=-.07, ly=0, ry=0, sp=6), p, 1.15*1.1*.62, -.062, centro=.045, pitch=P_AND)
    return mas(q, hp=.8*onda(p, 2), az=-.008*onda(p, 2, .1), ap=1.5*onda(p, 2, .15), ayaw=2*onda(p))
@clip("caminar_apuntando", 1.1, vel=(.95, "adelante"))
def _(t):
    b = dict(APUNTAR, lx=-.06, rx=-.05, ly=0, ry=.02, ryaw=-8); p = t/1.1
    return andar(b, p, .95*1.1*.62, -.085, .6, centro=.03, pitch=[(a, v*.8) for a, v in P_AND])
@clip("caminar_atras", 1.1, vel=(.8, "atras"))
def _(t):
    b = dict(APUNTAR, lx=-.06, rx=-.05, ly=0, ry=.02, ryaw=-8); p = t/1.1
    return andar(b, p, .8*1.1*.62, -.085, .6, diry=1, centro=.02, pitch=P_ATR)
def lateral(t, d):
    b = dict(APUNTAR, lx=.0, rx=.0, ly=-.06, ry=.08, pyaw=-16, sy=-16); p = t/.8; q = marcha(dict(b, pz=-.085), p, .6, .60*.8*.6, .055, dirx=d, diry=0, pitch=P_LAT)
    return mas(q, pz=-.010*cos(4*pi*(p-.04)), px=.012*onda(p, 1, .06), pr=1.5*d)
@clip("lateral_izquierda", .8, vel=(.60, "izquierda"))
def _(t): return lateral(t, 1)
@clip("lateral_derecha", .8, vel=(.60, "derecha"))
def _(t): return lateral(t, -1)
T_COR, V_COR, A_COR = 20/FPS, 4.2, .30   # ciclo (s), velocidad del juego (m/s) y parte del ciclo con cada pie apoyado
def carrera(b, p):
    """Piernas, pelvis y tronco de la carrera; el pie izquierdo pisa en p=0 y hay una fase de vuelo tras cada apoyo."""
    q = dict(b, pp=12, sp=15, hp=7, lx=-.10, rx=-.10, ly=0, ry=0, pz=-.063); z = V_COR*T_COR*A_COR; c = cos(2*pi*(p-.03))
    for l, f in (("l", 0), ("r", .5)):
        u = (p+f) % 1
        if u < A_COR: y = -.5*z+z*u/A_COR
        else:                           # sale hacia atras con el impulso, adelanta la rodilla y retrocede justo antes de pisar
            t = (u-A_COR)/(1-A_COR); m = z*(1-A_COR)/A_COR; y = .5*z*(2*t**3-3*t*t+1)-.5*z*(3*t*t-2*t**3)+.55*m*(t**3-2*t*t+t)+.62*m*(t**3-t*t)
        q[l+"y"] = y+.092; q[l+"z"] = curva([(0, 0), (A_COR, 0), (.40, .13), (.54, .36), (.66, .33), (.80, .19), (.93, .055), (1, 0)], u)
        q[l+"p"] = curva([(0, -5), (.05, 0), (.13, 3), (.22, 27), (A_COR, 58), (.40, 70), (.54, 62), (.68, 28), (.84, -4), (.94, -8)], u, 1)
        q[l+"t"] = curva([(0, 1), (A_COR, 1), (.42, .3), (.9, .3), (1, 1)], u)
    return mas(q, pz=-.034*cos(4*pi*(p-.14)), px=.012*onda(p), pr=-3.5*onda(p, 1, -.02), sr=3.5*onda(p, 1, -.02), pyaw=-10*c, sy=22*c, sp=1.5*cos(4*pi*(p-.18)), hp=1.2*cos(4*pi*(p-.22)))
@clip("correr", T_COR, vel=(V_COR, "adelante"))
def _(t):
    p = t/T_COR; q = carrera(dict(BASE, ax=-.08, ay=-.29, az=-.21, ap=18, ayaw=55, el=.8, er=.9), p); c = cos(2*pi*(p-.03))
    return mas(q, sy=-8*c, ax=.015*c, ar=4*c, az=-.018*onda(p, 2, .2), ap=3*onda(p, 2, .2))      # el fusil sujeta los brazos: menos giro de hombros
@clip("agachado_caminar", 1.1, vel=(.75, "adelante"))
def _(t):
    b = dict(APUNTAR, pp=16, sp=12, hp=14, lx=-.04, rx=-.04, ly=0, ry=.02, ryaw=-8, lk=.15, rk=.15); p = t/1.1
    return andar(b, p, .75*1.1*.62, -.27, .6, centro=.03, alto=.07, pitch=[(a, v*.7) for a, v in P_AND])

@clip("disparar", .3, False, eventos={"disparo": 0})
def _(t):
    k = curva([(0, 0), (.04, 1), (.12, .35), (.3, 0)], t); return mas(APUNTAR, ay=.028*k, ap=-2.6*k, az=.005*k, sp=-2.2*k, sy=-1.5*k, hp=-1.2*k, py=.006*k, cr=2*k)
POR = dict(ml=0, ix=.10, iy=-.24, iz=1.13, ifx=-.45, ify=.25, ifz=-.85, ipx=-.2, ipy=1, ipz=.2, fl=.4)     # mano izquierda en los portacargadores
CARG = dict(ml=1, gy=.075, gz=-.13)
REC = dict(ax=-.10, ay=-.26, az=-.10, ap=-14, ar=-14, ayaw=14, hp=22, hy=5, hr=-2)
@clip("recargar", 2.6, False, eventos={"quitar_cargador": .55, "coger_cargador": 1.05, "meter_cargador": 1.60, "cerrojo": 2.05})
def _(t): return claves(APUNTAR, (0, {}), (.38, dict(REC, **CARG, fl=.5)), (.55, dict(REC, **CARG, fl=.85)), (.72, dict(REC, ml=1, gy=.07, gz=-.24, fl=.8)),
    (1.05, dict(REC, **dict(POR, gz=-.24, gy=.07, fl=.9))), (1.40, dict(REC, ml=1, gy=.07, gz=-.24, fl=.85)), (1.60, dict(REC, **CARG, fl=.85, az=-.085)), (1.72, dict(REC, **CARG, fl=.7)),
    (2.0, dict(REC, ml=1, gy=.06, gz=.06, fl=.35, ap=-8)), (2.1, dict(REC, ml=1, gy=.03, gz=.06, fl=.5, ap=-7, az=-.09)), (2.6, {}))(t)
@clip("lanzar_granada", 1.9, False, eventos={"coger": .35, "soltar": 1.05})
def _(t):
    A = dict(ax=-.12, ay=-.24, az=-.27, ap=22, ayaw=22, rc=1, ml=0); F = dict(ifx=0, ify=-.3, ifz=.95, ipx=0, ipy=-1, ipz=-.3)
    return claves(BASE, (0, dict(ix=.07, iy=-.33, iz=1.20)), (.35, dict(A, ix=.09, iy=-.27, iz=1.27, ifx=-.6, ify=.2, ifz=.2, ipx=.1, ipy=1, ipz=0, fl=.6, hp=12)),
        (.80, dict(A, **F, ix=.36, iy=.20, iz=1.62, fl=.75, sy=34, pyaw=22, sp=-6, pp=-2, py=.05, hp=-6, hy=5, ly=-.03, ry=-.10, cl=8, el=1.2)),
        (.95, dict(A, **F, ix=.30, iy=.02, iz=1.80, fl=.75, sy=10, pyaw=4, sp=2, py=-.01, hp=-3, cl=14, ry=-.10, el=1.2)),
        (1.05, dict(A, ifx=0, ify=-.75, ifz=.65, ipx=0, ipy=-.65, ipz=-.75, ix=.19, iy=-.34, iz=1.75, fl=.25, sy=-12, pyaw=-10, sp=12, pp=6, py=-.05, cl=12, ry=-.10)),
        (1.30, dict(A, ifx=-.4, ify=-.7, ifz=-.6, ipx=-.6, ipy=.2, ipz=-.7, ix=.02, iy=-.46, iz=1.18, fl=.2, sy=-20, pyaw=-14, sp=17, pp=8, py=-.05, pz=-.05, cl=0, ry=-.08)), (1.9, dict(ix=.02, iy=-.40, iz=1.10)))(t)
@clip("saltar", 1.3, False, eventos={"despegue": .33, "aterrizaje": .80})
def _(t):
    s = lambda **k: k; y0 = dict(ly=-.03, ry=.05)
    q = claves(BASE, (0, {}), (.20, s(pz=-.20, pp=16, sp=12, az=-.28)), (.33, s(pz=.045, pp=3, sp=2, lp=38, rp=38, az=-.20)), (.80, s(pz=-.05, pp=7, sp=6, lp=10, rp=10, az=-.22)),
        (.93, s(pz=-.21, pp=17, sp=13, hp=4, az=-.265)), (1.3, {}))(t)
    if .33 < t < .80:
        u = (t-.33)/.47; a = 4*.27*u*(1-u); q["pz"] = .045*(1-u)-.05*u+a*1.12; e = sin(pi*u)
        q["lz"] = a+.10*e; q["rz"] = a+.05*e; q["ly"] -= .10*e; q["ry"] += .10*e; q["lp"] = q["rp"] = 38*(1-u)+10*u; q["rp"] += 14*e; q["lt"] = q["rt"] = .4
    return q
@clip("impacto", .55, False)
def _(t): return claves(APUNTAR, (0, {}), (.08, dict(sp=-8, sy=10, sr=7, hp=-10, hr=8, hy=12, py=.045, az=-.06, ap=9, ayaw=10, cl=9, pz=-.075)), (.22, dict(sp=15, sy=-2, hp=22, py=.03, az=-.09, ap=12, ayaw=4, pz=-.10)), (.55, {}))(t)
@clip("morir", 2.0, False, eventos={"soltar_arma": .75})
def _(t):
    pies = dict(ryaw=0, lyaw=0)
    M = lambda **k: dict(ml=0, mr=0, fl=.35, fr=.35, **k)
    return claves(dict(APUNTAR), (0, dict(ix=.10, iy=-.45, iz=1.30, dx=-.12, dy=-.22, dz=1.33, ifx=-.4, ify=-.8, ifz=.2, dfx=0, dfy=-.9, dfz=-.3)),
        (.12, dict(sp=-10, sy=6, hp=-14, hr=6, py=.05, pz=-.08, ap=10, az=-.05, ix=.10, iy=-.45, iz=1.30, dx=-.12, dy=-.22, dz=1.33, ifx=-.4, ify=-.8, ifz=.2, dfx=0, dfy=-.9, dfz=-.3)),
        (.50, dict(M(ix=.24, iy=-.42, iz=.95, dx=-.24, dy=-.34, dz=.92), sp=20, pp=8, hp=38, pyaw=-10, py=.05, pz=-.30, ly=-.02, ry=.17, lp=35, rp=42, ifz=-.6, dfz=-.6, ify=-.7, dfy=-.7)),
        (.80, dict(M(ix=.27, iy=-.62, iz=.50, dx=-.27, dy=-.56, dz=.46), sp=26, pp=22, hp=45, pyaw=-4, sy=0, py=.02, pz=-.505, ly=.36, ry=.42, lp=74, rp=74, lz=.018, rz=.018, lk=.2, rk=.2, ify=-.9, ifz=-.5, dfy=-.9, dfz=-.5)),
        (1.12, dict(M(ix=.33, iy=-.98, iz=.13, dx=-.34, dy=-.90, dz=.13), sp=12, pp=72, hp=68, hy=20, pyaw=0, sy=0, py=-.17, pz=-.72, ly=.60, ry=.62, lp=82, rp=82, lz=.022, rz=.022, lk=.2, rk=.2, ify=-1, ifz=0, dfy=-1, dfz=0, ipx=0, ipz=-1, dpx=0, dpz=-1)),
        (1.35, dict(M(ix=.36, iy=-1.02, iz=.097, dx=-.42, dy=-.84, dz=.097), sp=0, pp=88, hp=80, hy=38, hr=0, pyaw=0, sy=0, py=-.24, pz=-.80, ly=.72, ry=.68, lp=88, rp=88, lz=.026, rz=.026, lk=.5, rk=.7, ify=-1, ifz=0, dfy=-1, dfz=0, ipx=0, ipz=-1, dpx=0, dpz=-1)),
        (2.0, dict(M(ix=.37, iy=-1.02, iz=.095, dx=-.43, dy=-.83, dz=.095), sp=0, pp=89, hp=83, hy=42, hr=0, pyaw=0, sy=0, py=-.24, pz=-.80, ly=.73, ry=.68, lp=89, rp=89, lz=.026, rz=.026, lk=.5, rk=.7, ify=-1, ifz=0, dfy=-1, dfz=0, ipx=0, ipz=-1, dpx=0, dpz=-1)))(t)

# ================================================================ clips de pistola (a dos manos)
MANOS = dict(gx=.030, gy=.012, gz=-.030, gfx=-.30, gfy=-.80, gfz=-.52, gpx=-1, gpy=.12, gpz=.15, fl=.62, fg=.05, fr=.80, fi=.30)      # la izquierda abraza a la derecha
P_BASE = dict(BASE, **{**MANOS, **dict(ax=-.01, ay=-.33, az=-.27, ap=48, ayaw=0, rc=.6, sp=5, lx=.01, rx=.01, el=.7, er=.7)})
P_APUN = dict(P_BASE, pz=-.045, pp=4, sp=9, hp=5, hr=-3, pyaw=-6, sy=0, hy=-1, cl=5, cr=5, ax=-.018, ay=-.47, az=.12, ap=0, ayaw=0, rc=0, mira=1, fi=.42,
              ly=-.11, ry=.12, ryaw=-10, lx=.02, rx=.02, el=.55, er=.6)
P_RODI = dict(P_APUN, pz=-.54, py=.03, rz=.014, pp=4, sp=8, ly=-.33, lx=-.04, ry=.36, rx=-.04, rp=62, ryaw=-6, rk=.25, lk=.12)
def orienta(q, c, t, *k):
    """Orienta la mano izquierda (c = "i" libre, "g" sobre el arma) girando de verdad entre claves (segundo, dedos, palma): sin latigazos cuando la palma se da la vuelta."""
    k = [(a, marco(V(*f), V(*p))) for a, f, p in k]; i = max([j for j in range(len(k)) if k[j][0] <= t] or [0]); M = k[i][1]
    if i < len(k)-1: u = max(0, t-k[i][0])/(k[i+1][0]-k[i][0]); M = mezcla(M, k[i+1][1], u*u*(3-2*u))
    for j, e in enumerate("xyz"): q[c+"f"+e] = M[j][0]; q[c+"p"+e] = M[j][1]
    return q
def tiembla(q, p, a=1): return mas(q, ap=.4*a*onda(p, 1, .2), ayaw=.35*a*onda(p, 2))

@clip("pistola_reposo", 4)
def _(t): p = t/4; q = respira(P_BASE, t, 4); return mas(q, px=.012*onda(p), pr=.8*onda(p), sr=-.8*onda(p), hy=9*onda(p, 1, .15)+3*onda(p, 2), hp=1.5*onda(p, 2, .2))
@clip("pistola_apuntar", 3)
def _(t): return tiembla(respira(P_APUN, t, 3, .6), t/3)
@clip("pistola_agachado", 3)
def _(t): return tiembla(respira(P_RODI, t, 3, .6), t/3)
@clip("pistola_caminar", 1.1, vel=(1.15, "adelante"))
def _(t):
    p = t/1.1; q = andar(dict(P_BASE, lx=-.07, rx=-.07, ly=0, ry=0, sp=6), p, 1.15*1.1*.62, -.062, centro=.045, pitch=P_AND)
    return mas(q, hp=.8*onda(p, 2), az=-.008*onda(p, 2, .1), ap=1.5*onda(p, 2, .15), ayaw=1.5*onda(p))
P_PASO = dict(P_APUN, lx=-.06, rx=-.05, ly=0, ry=.02, ryaw=-8)
@clip("pistola_caminar_apuntando", 1.1, vel=(.95, "adelante"))
def _(t): return andar(P_PASO, t/1.1, .95*1.1*.62, -.085, .6, centro=.03, pitch=[(a, v*.8) for a, v in P_AND])
@clip("pistola_caminar_atras", 1.1, vel=(.8, "atras"))
def _(t): return andar(P_PASO, t/1.1, .8*1.1*.62, -.085, .6, diry=1, centro=.02, pitch=P_ATR)
def p_lateral(t, d):
    p = t/.8; q = marcha(dict(P_APUN, lx=0, rx=0, ly=-.06, ry=.08, pz=-.085), p, .6, .60*.8*.6, .055, dirx=d, diry=0, pitch=P_LAT)
    return mas(q, pz=-.010*cos(4*pi*(p-.04)), px=.012*onda(p, 1, .06), pr=1.5*d)
@clip("pistola_lateral_izquierda", .8, vel=(.60, "izquierda"))
def _(t): return p_lateral(t, 1)
@clip("pistola_lateral_derecha", .8, vel=(.60, "derecha"))
def _(t): return p_lateral(t, -1)
@clip("pistola_correr", T_COR, vel=(V_COR, "adelante"))
def _(t):                               # pistola en la derecha; los dos brazos bracean con el codo doblado, cada uno contrario a su pierna
    p = t/T_COR; q = carrera(dict(P_BASE, rc=.5, el=.3, er=.45, ml=0, fi=.12, fl=.95, ayaw=8), p); a = .5+.5*cos(2*pi*(p-.03)); h = 4*a*(1-a)
    q.update(ix=.17+.10*a, iy=-.46+.53*a, iz=1.20-.10*a-.09*h, ifx=-.30+.30*a, ify=-.70-.2*a, ifz=.60-.95*a, ipx=-1, ipy=0, ipz=0)
    b = 1-a; q.update(ax=-.10-.09*b, ay=-.37+.31*b, az=-.17-.13*b-.03*h, ap=20+32*b); return q
@clip("pistola_agachado_caminar", 1.1, vel=(.75, "adelante"))
def _(t): return andar(dict(P_PASO, pp=16, sp=12, hp=10, lx=-.04, rx=-.04, lk=.15, rk=.15), t/1.1, .75*1.1*.62, -.27, .6, centro=.03, alto=.07, pitch=[(a, v*.7) for a, v in P_AND])
@clip("pistola_disparar", .3, False, eventos={"disparo": 0})
def _(t):
    k = curva([(0, 0), (.04, 1), (.12, .35), (.3, 0)], t); g = curva([(0, 1), (.10, 1), (.2, 0), (.3, 0)], t)
    return mas(P_APUN, ay=.020*k, ap=-8*k, mz=.016*k, sp=-1.2*k, hp=-.5*k, py=.003*k, cr=1.5*k, cl=1.5*k, fi=.10*g)
P_REC = dict(mira=0, ax=-.05, ay=-.32, az=-.06, ap=-22, ar=-12, ayaw=16, hp=20, hy=2, hr=-2, fi=.12)
P_CAR = dict(ml=1, gx=.005, gy=.0, gz=-.050, gfx=-.75, gfy=-.62, gfz=.05, gpx=.1, gpy=0, gpz=1)                      # palma bajo el cargador
P_POR = dict(POR, **{k: v for k, v in P_CAR.items() if k != "ml"})
P_COR_ = dict(ml=1, gx=.0, gy=-.012, gz=.073, gfx=-1, gfy=-.30, gfz=-.10, gpx=-.1, gpy=0, gpz=-1)                    # mano sobre la corredera
@clip("pistola_recargar", 2.5, False, eventos={"quitar_cargador": .40, "coger_cargador": .92, "meter_cargador": 1.42, "corredera": 1.95})
def _(t):
    ab = dict(P_CAR, gz=-.14); G = lambda d: (V(d["gfx"], d["gfy"], d["gfz"]), V(d["gpx"], d["gpy"], d["gpz"]))
    q = claves(P_APUN, (0, {}), (.36, dict(P_REC, **{**P_POR, "ix": .12, "iy": -.36, "iz": 1.22})), (.48, dict(P_REC, **{**P_POR, "ix": .12, "iy": -.33, "iz": 1.16})), (.86, dict(P_REC, **{**P_POR, "fl": .45})), (.98, dict(P_REC, **{**P_POR, "fl": .85})),
        (1.27, dict(P_REC, **ab, fl=.8)), (1.42, dict(P_REC, **P_CAR, fl=.8, az=-.045)), (1.52, dict(P_REC, **P_CAR, fl=.5)), (1.68, dict(P_REC, **dict(P_CAR, gx=.065, gy=-.01, gz=.02), fl=.3, ap=-14, ar=-6)),
        (1.84, dict(P_REC, **P_COR_, fl=.45, ap=-6, ar=0)), (1.95, dict(P_REC, **dict(P_COR_, gy=-.045), fl=.6, ap=-6, ar=0, ay=-.33)), (2.05, dict(P_REC, **dict(P_COR_, gy=-.075, gz=.10), fl=.4, ap=-5, ar=0)), (2.5, {}))(t)
    return orienta(q, "g", t, (0, *G(MANOS)), (.36, *G(P_CAR)), (1.50, *G(P_CAR)), (1.68, V(-.3, -.95, .15), V(-1, .2, 0)), (1.84, *G(P_COR_)), (2.05, *G(P_COR_)), (2.5, *G(MANOS)))
@clip("pistola_lanzar_granada", 1.9, False, eventos={"coger": .35, "soltar": 1.05})
def _(t):
    A = dict(ax=-.12, ay=-.26, az=-.22, ap=30, ayaw=10, rc=1, ml=0, fi=.12); F = dict(ifx=0, ify=-.3, ifz=.95, ipx=0, ipy=-1, ipz=-.3)
    q = claves(P_BASE, (0, dict(ix=.07, iy=-.33, iz=1.20)), (.35, dict(A, ix=.09, iy=-.27, iz=1.27, ifx=-.6, ify=.2, ifz=.2, ipx=.1, ipy=1, ipz=0, fl=.6, hp=12)),
        (.80, dict(A, **F, ix=.36, iy=.20, iz=1.62, fl=.75, sy=34, pyaw=22, sp=-6, pp=-2, py=.05, hp=-6, hy=5, ly=-.03, ry=-.10, cl=8, el=1.2)),
        (.95, dict(A, **F, ix=.30, iy=.02, iz=1.80, fl=.75, sy=10, pyaw=4, sp=2, py=-.01, hp=-3, cl=14, ry=-.10, el=1.2)),
        (1.05, dict(A, ifx=0, ify=-.75, ifz=.65, ipx=0, ipy=-.65, ipz=-.75, ix=.19, iy=-.34, iz=1.75, fl=.25, sy=-12, pyaw=-10, sp=12, pp=6, py=-.05, cl=12, ry=-.10)),
        (1.30, dict(A, ifx=-.4, ify=-.7, ifz=-.6, ipx=-.6, ipy=.2, ipz=-.7, ix=.02, iy=-.46, iz=1.18, fl=.2, sy=-20, pyaw=-14, sp=17, pp=8, py=-.05, pz=-.05, cl=0, ry=-.08)), (1.9, dict(ix=.02, iy=-.40, iz=1.10)))(t)
    return orienta(q, "i", t, (0, (0, 0, -1), (-1, 0, 0)), (.35, (-.6, .2, .2), (.1, 1, 0)), (.57, (-.35, -.1, .9), (-1, .1, -.3)), (.80, (0, -.3, .95), (0, -1, -.3)), (.95, (0, -.3, .95), (0, -1, -.3)), (1.05, (0, -.75, .65), (0, -.65, -.75)),
        (1.30, (-.4, -.7, -.6), (-.6, .2, -.7)), (1.9, (-.4, -.75, -.5), (-1, .1, .1)))
@clip("pistola_saltar", 1.3, False, eventos={"despegue": .33, "aterrizaje": .80})
def _(t):
    d = CLIPS["saltar"]["f"](t); q = dict(P_BASE)
    for n in ("pz", "pp", "sp", "hp", "lz", "rz", "lp", "rp", "lt", "rt", "ly", "ry"): q[n] += d[n]-BASE[n]      # mismas piernas y tronco que con el fusil
    q["az"] += (d["az"]-BASE["az"])*.6; return q
@clip("pistola_impacto", .55, False)
def _(t): return claves(P_APUN, (0, {}), (.08, dict(sp=-8, sy=10, sr=7, hp=-10, hr=8, hy=12, py=.045, ay=-.42, mz=-.09, ap=12, ayaw=9, cl=9, pz=-.075)), (.22, dict(sp=15, sy=-2, hp=20, py=.03, ay=-.40, mz=-.06, ap=16, ayaw=3, pz=-.10)), (.55, {}))(t)
@clip("pistola_morir", 2.0, False, eventos={"soltar_arma": .75})
def _(t):                               # misma caida que con el fusil; solo cambia el arranque, desde la pose de pistola
    d = CLIPS["morir"]["f"](t); w = curva([(0, 1), (.45, 0)], t); q = {n: P_APUN[n]*w+d[n]*(1-w) if n not in ("ml", "mr") else d[n] for n in d}
    q["mira"] = w; q["ap"] += 14*sin(pi*min(1, t/.4)); return q

# ================================================================ horneado
def animar(rig, mallas, solo=None):
    c = Cuerpo(rig); c.ojo = ojos(mallas) or c.ojo; c.pose(APUNTAR); sc = bpy.context.scene; sc.render.fps = FPS; rig.animation_data_create(); inf = {}
    for b in rig.pose.bones: b.rotation_mode = 'QUATERNION'
    huesos = [n for n in c.pad if c.pad[n]]
    def aplica(q):
        c.pose(q); r, loc = c.bases()
        for n in huesos: rig.pose.bones[n].rotation_quaternion = r[n]
        rig.pose.bones["pelvis"].location = loc
    def fondo():                        # punto mas bajo de la malla
        dg = bpy.context.evaluated_depsgraph_get(); m = 9
        for o in mallas: e = o.evaluated_get(dg); a = np.empty(len(e.data.vertices)*3, np.float32); e.data.vertices.foreach_get("co", a); m = min(m, a[2::3].min())
        return float(m)
    for nombre, d in CLIPS.items():
        if solo and nombre not in solo: continue
        c.clip = nombre; n = d["n"]; Q = [d["f"](i/FPS) for i in range(n+1)]
        if d["bucle"]: Q[n] = Q[0]
        rig.animation_data.action = None
        if nombre == "morir":           # el cuerpo se apoya en el suelo sin atravesarlo
            for _ in range(3):
                alza = []
                for i, q in enumerate(Q): aplica(q); bpy.context.view_layer.update(); f = fondo(); alza.append(max(0, -f-.006))
                a = np.array(alza); a = np.maximum(a, np.convolve(np.pad(a, 2, mode='edge'), np.array([1, 2, 3, 2, 1])/9, 'valid'))
                for q, z in zip(Q, a): q["pz"] += z/c.kp
        act = bpy.data.actions.new(nombre); act.use_fake_user = True; act.use_frame_range = True; act.frame_start = 0; act.frame_end = n; act.use_cyclic = d["bucle"]
        rig.animation_data.action = act; ant = {}
        for i, q in enumerate(Q):
            aplica(q)
            for h in huesos:
                b = rig.pose.bones[h]; r = b.rotation_quaternion.copy()
                if h in ant and ant[h].dot(r) < 0: r.negate(); b.rotation_quaternion = r
                ant[h] = r; b.keyframe_insert("rotation_quaternion", frame=i, group=h)
            rig.pose.bones["pelvis"].keyframe_insert("location", frame=i, group="pelvis")
        for f in act.layers[0].strips[0].channelbags[0].fcurves:
            for k in f.keyframe_points: k.interpolation = 'LINEAR'
        inf[nombre] = dict(duracion=round(n/FPS, 3), bucle=d["bucle"])
        if d["vel"]: inf[nombre].update(velocidad_m_s=round(d["vel"][0]*c.kp, 3), direccion=d["vel"][1])
        if d["eventos"]: inf[nombre]["eventos_s"] = d["eventos"]
    for k, v in c.exceso.items():
        if v > .004: print("ESTIRADO", k, "%.3f m" % v)
    print("TORSION", {k: round(v) for k, v in c.torsion.items() if v > 100}); return c, inf
def ojos(mallas):                       # centro de los ojos en reposo; el atlas del soldado no los separa: medidas de build_soldado.py
    for o in mallas:
        if o.name.startswith("SW_Ojos") or any(m and m.name.startswith("Ojos") for m in o.data.materials):
            P = [v.co for v in o.data.vertices]; return V(0, (min(p.y for p in P)+max(p.y for p in P))/2, (min(p.z for p in P)+max(p.z for p in P))/2)
    return V(0, -.068, 1.712)
def cargar(nombre):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(AQUI, nombre, nombre+".glb"), bone_heuristic='BLENDER')
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); mallas = [o for o in rig.children if o.type == 'MESH']
    for o in [o for o in bpy.data.objects if o.name.startswith("Icosphere")]: bpy.data.objects.remove(o)
    for b in rig.pose.bones: b.custom_shape = None
    return rig, mallas
def socket(c):
    e = bpy.data.objects.new("socket_arma", None); e.empty_display_type = 'ARROWS'; e.empty_display_size = .1; c.rig.users_collection[0].objects.link(e)
    b = c.rig.data.bones["hand_r"]; M = Matrix.Translation(c.h["hand_r"]+c.agarre[0]) @ c.agarre[1].to_4x4()
    e.parent = c.rig; e.parent_type = 'BONE'; e.parent_bone = "hand_r"; e.matrix_parent_inverse = Matrix.Identity(4)
    e.matrix_basis = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted() @ M; return e
def main():
    A = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    for nombre in A or ("soldado", "soldado_women"):
        rig, mallas = cargar(nombre); c, datos = animar(rig, mallas); s = socket(c)
        rig.animation_data.action = bpy.data.actions["reposo"]; sc = bpy.context.scene; sc.frame_start, sc.frame_end = 0, CLIPS["reposo"]["n"]; sc.frame_set(0)
        ruta = os.path.join(AQUI, nombre, nombre+"_animado"); bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.object.select_all(action='DESELECT')
        for o in (rig, s, *mallas): o.select_set(True)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.export_scene.gltf(filepath=ruta+".glb", export_format='GLB', use_selection=True, export_image_format='AUTO', export_animations=True, export_animation_mode='ACTIONS',
                                  export_force_sampling=True, export_frame_range=False, export_optimize_animation_size=True, export_def_bones=False)
        bpy.ops.wm.save_as_mainfile(filepath=ruta+".blend", compress=True)
        print("ANIMADO", nombre, len(datos), "clips, %.1f MB" % (os.path.getsize(ruta+".glb")/1e6))
        with open(os.path.join(AQUI, nombre, "animaciones.json"), "w", encoding="utf8") as f: json.dump(datos, f, indent=1, ensure_ascii=False)
if __name__ == "__main__": main()
