"""Cuerpo base femenino adulto a partir de datos CC0 de MakeHuman/MPFB (carpeta fuentes/)."""
import os, json, gzip, numpy as np
from mathutils import Vector, Matrix
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fuentes")
T = os.path.join(D, "targets")

ESC = .935            # altura final 1.74 m

def load_obj(f):
    V, VT, F, FT, G = [], [], [], [], []; g = ''
    for l in open(f):
        a = l.split()
        if not a: continue
        if a[0] == 'v': V.append([float(x) for x in a[1:4]])
        elif a[0] == 'vt': VT.append([float(x) for x in a[1:3]])
        elif a[0] == 'g': g = a[1]
        elif a[0] == 'f':
            p = [q.split('/') for q in a[1:]]
            F.append([int(q[0])-1 for q in p]); FT.append([int(q[1])-1 for q in p]); G.append(g)
    return np.array(V), np.array(VT), F, FT, G

def target(name):
    f = os.path.join(T, name+".target.gz"); I, O = [], []
    for l in gzip.open(f, 'rt'):
        a = l.split()
        if len(a) == 4 and a[0][0] != '#': I.append(int(a[0])); O.append([float(x) for x in a[1:]])
    return np.array(I, int), np.array(O).reshape(-1, 3)

U = "macrodetails/universal-female-young-"; H = "macrodetails/height/female-young-"; PR = "macrodetails/proportions/female-young-"
MORPH = {
    "macrodetails/caucasian-female-young": 1,
    U+"averagemuscle-averageweight": .62, U+"maxmuscle-averageweight": .38,
    H+"averagemuscle-averageweight-maxheight": .16, H+"maxmuscle-averageweight-maxheight": .18,
    PR+"averagemuscle-averageweight-idealproportions": .3, PR+"maxmuscle-averageweight-idealproportions": .3,
    "head/head-oval": .45, "head/head-fat-decr": .55, "chin/chin-width-decr": .45, "chin/chin-bones-incr": .12,
    "nose/nose-scale-horiz-decr": .25, "nose/nose-point-width-decr": .25, "nose/nose-hump-decr": .15,
    "mouth/mouth-lowerlip-volume-incr": .25, "mouth/mouth-upperlip-volume-incr": .2,
    "cheek/l-cheek-bones-incr": .35, "cheek/r-cheek-bones-incr": .35,
    "eyes/l-eye-height2-decr": .4, "eyes/r-eye-height2-decr": .4, "eyebrows/eyebrows-angle-down": .2, "head/head-age-incr": .10,
    "torso/measure-bust-circ-decr": .5, "torso/measure-shoulder-dist-decr": .75, "head/head-scale-horiz-decr": .22, "neck/neck-scale-horiz-decr": .15,
}

def build():
    V, VT, F, FT, G = load_obj(os.path.join(D, "3dobjs", "base.obj"))
    for n, w in MORPH.items():
        i, o = target(n); V[i] += o*w
    gv = {}
    for f, g in zip(F, G): gv.setdefault(g, set()).update(f)
    gv = {k: np.array(sorted(s)) for k, s in gv.items()}
    V = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)*.1*ESC         # Y arriba (dm) -> Z arriba (m), mira a -Y
    V[:, 2] -= V[gv['body'], 2].min()
    # cabeza un 5% mayor, con transicion en el cuello
    zn = V[gv['joint-neck'], 2].mean(); zh = V[gv['joint-head'], 2].mean(); k = np.clip((V[:, 2]-zn)/(zh-zn), 0, 1)*.075
    k[(np.abs(V[:, 0]) > .13) & (V[:, 2] < zh)] = 0; c = np.array([0, V[gv['joint-head'], 1].mean(), zh]); V += (V-c)*k[:, None]
    # esqueleto
    rig = json.load(open(os.path.join(D, "rigs/standard/rig.game_engine.json"))); rig = rig.get('bones', rig)
    W = json.load(open(os.path.join(D, "rigs/standard/weights.game_engine.json")))['weights']
    def pt(e):
        s = e['strategy']
        if s == 'CUBE': return V[gv[e['cube_name']]].mean(0)
        if s == 'VERTEX': return V[e['vertex_index']]
        if s == 'MEAN': return V[e['vertex_indices']].mean(0)
        raise Exception(str(e))
    bones = {k: dict(head=pt(b['head']), tail=pt(b['tail']), parent=b['parent'], roll=b['roll']) for k, b in rig.items()}
    names = list(bones); wm = np.zeros((len(V), len(names)))
    for j, n in enumerate(names):
        for i, w in W.get(n, []): wm[i, j] = w
    s = wm.sum(1, keepdims=True); wm = np.where(s > 0, wm/np.maximum(s, 1e-9), 0)
    # pose relajada: matrices de mundo acumuladas por jerarquia
    aim = {}
    for q, sx in (('l', 1), ('r', -1)):
        aim['upperarm_'+q] = (sx*.30, .035, -1); aim['lowerarm_'+q] = (sx*.21, -.20, -1); aim['hand_'+q] = (sx*.03, -.16, -1)
        aim['thigh_'+q] = (sx*.115, -.015, -1); aim['calf_'+q] = (sx*.075, .05, -1)
        aim['clavicle_'+q] = (sx*1, .02, -.20)
    M = {}
    def mat(n):
        if n in M: return M[n]
        b = bones[n]; P = mat(b['parent']) if b['parent'] in bones else Matrix()
        h, t = Vector(b['head']), Vector(b['tail']); L = Matrix()
        if n in aim:
            ref = t
            for c in ('lowerarm_', 'hand_', 'calf_', 'foot_'):         # apunta a la siguiente articulacion
                if n[:-1] in {'upperarm_': 'lowerarm_', 'lowerarm_': 'hand_', 'thigh_': 'calf_', 'calf_': 'foot_'} and \
                   {'upperarm_': 'lowerarm_', 'lowerarm_': 'hand_', 'thigh_': 'calf_', 'calf_': 'foot_'}[n[:-1]] == c: ref = Vector(bones[c+n[-1]]['head'])
            d = (P.to_3x3() @ (ref-h)).normalized()
            R = d.rotation_difference(Vector(aim[n]).normalized()).to_matrix().to_4x4()
            wh = P @ h; M[n] = Matrix.Translation(wh) @ R @ Matrix.Translation(-wh) @ P; return M[n]
        if n.startswith('foot_'):                                   # pie plano, punta hacia fuera
            sx = 1 if n[-1] == 'l' else -1; wh = P @ h
            M[n] = Matrix.Translation(wh) @ Matrix.Rotation(sx*.16, 4, 'Z') @ Matrix.Translation(-h); return M[n]
        if any(n.startswith(f) for f in ('index', 'middle', 'ring', 'pinky', 'thumb')):   # dedos semiflexionados
            fi = n.split('_')[0]; a = {'index': .20, 'middle': .27, 'ring': .32, 'pinky': .36, 'thumb': .08}[fi]
            q = n[-1]; hd = 'hand_'+q; m0 = mat(hd)
            across = Vector(bones['index_01_'+q]['head'])-Vector(bones['pinky_01_'+q]['head'])
            ax = (P.to_3x3() @ across).normalized()*(1 if q == 'l' else -1); wh = P @ h
            M[n] = Matrix.Translation(wh) @ Matrix.Rotation(a, 4, ax) @ Matrix.Translation(-wh) @ P; return M[n]
        M[n] = P; return P
    A = np.array([np.array(mat(n)) for n in names]); Vh = np.c_[V, np.ones(len(V))]
    pos = np.einsum('nij,vj->nvi', A, Vh)[..., :3]
    V2 = np.einsum('vn,nvi->vi', wm, pos); nz = wm.sum(1) < .5; V2[nz] = V[nz]
    # ayudas de cabeza (ojos, pestanas) quedan fijas a la cabeza
    for n in names:
        m = M[n]; b = bones[n]; b['head'] = np.array(m @ Vector(b['head'])); b['tail'] = np.array(m @ Vector(b['tail']))
    dz = V2[gv['body'], 2].min(); V2[:, 2] -= dz
    for b in bones.values(): b['head'][2] -= dz; b['tail'][2] -= dz
    J = {k: V2[v].mean(0) for k, v in gv.items() if k.startswith('joint-')}
    return dict(V=V2, VT=VT, F=F, FT=FT, G=G, gv=gv, bones=bones, names=names, W=wm, J=J)
