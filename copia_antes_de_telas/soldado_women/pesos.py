"""Corrige los pesos de manga, axila y entrepierna. Lo llama build_3_final.py antes de guardar; tambien se puede aplicar suelto:
blender -b soldado_women.blend --python pesos.py -- --guardar"""
import bpy, sys, numpy as np
def leer(o):
    G = [g.name for g in o.vertex_groups]; w = np.zeros((len(o.data.vertices), len(G)))
    for v in o.data.vertices:
        for g in v.groups: w[v.index, g.group] = g.weight
    return G, w
def escribir(o, G, w, corte=.01):
    w = np.where(w < corte, 0, w); w /= np.maximum(w.sum(1, keepdims=True), 1e-9); o.vertex_groups.clear()
    for j, n in enumerate(G):
        k = np.nonzero(w[:, j])[0]
        if len(k):
            g = o.vertex_groups.new(name=n)
            for i in k: g.add([int(i)], float(w[i, j]), 'REPLACE')
def suavizar(o, w, its):
    """Difunde los pesos por las aristas: respeta la separacion entre manga y torso aunque esten cerca."""
    e = np.empty(len(o.data.edges)*2, np.int32); o.data.edges.foreach_get("vertices", e); a, b = e.reshape(-1, 2).T; n = len(w); c = np.maximum(np.bincount(e, minlength=n), 1)
    for _ in range(its): w = .4*w+.6*np.stack([(np.bincount(a, w[b, j], n)+np.bincount(b, w[a, j], n))/c for j in range(w.shape[1])], 1)
    return w
def corregir():
    for o in bpy.data.collections["Soldado_women"].objects:
        nm = o.name.split('.')[0]
        if nm not in ("Manga_vuelta", "Camisa", "Pantalon", "Costura_bragueta", "Panuelo"): continue
        G, w = leer(o); P = np.empty(len(w)*3); o.data.vertices.foreach_get("co", P); P = P.reshape(-1, 3)
        if nm == "Manga_vuelta":                       # solo brazo de su lado
            s = '_l' if P[:, 0].mean() > 0 else '_r'
            for n in ("upperarm"+s, "lowerarm"+s):
                if n not in G: G.append(n); w = np.c_[w, np.zeros(len(w))]
            k = [G.index("upperarm"+s), G.index("lowerarm"+s)]; w[:, [j for j in range(len(G)) if j not in k]] = 0; w[w.sum(1) < .05, k[0]] = 1; w = suavizar(o, w/w.sum(1, keepdims=True), 10)
        elif nm == "Camisa": w = suavizar(o, w, 45)
        elif nm == "Pantalon":                         # cada pernera, solo con su pierna
            for s, q in (('_l', 1), ('_r', -1)): w[np.ix_((P[:, 0]*q < 0) & (P[:, 2] < .84), [j for j, n in enumerate(G) if n.endswith(s)])] = 0
            v = w.sum(1) < .02; w[v, G.index("pelvis")] = 1; w = suavizar(o, w/w.sum(1, keepdims=True), 40)
        elif nm == "Costura_bragueta": G, w = ["pelvis"], np.ones((len(w), 1))
        else: w = suavizar(o, w, 20)
        escribir(o, G, w)
    print("PESOS OK")
corregir()
if "--guardar" in sys.argv: bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_mainfile()
