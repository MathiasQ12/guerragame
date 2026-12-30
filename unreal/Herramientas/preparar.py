"""Prepara los GLB del juego para Unreal (no modifica los originales):  python preparar.py   -> ../Fuentes/*.glb
- Soldados: "socket_arma" (mano derecha) y "socket_granada" (mano izquierda) pasan a ser huesos del esqueleto.
- Pistola y granada: version SK_ con un hueso por pieza movil (la granada con sus clips) y version SM_ de una pieza."""
import json, struct, os, copy
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.normpath(os.path.join(AQUI, "..", "..")); SAL = os.path.join(AQUI, "..", "Fuentes"); os.makedirs(SAL, exist_ok=True)
def lee(*r):
    with open(os.path.join(RAIZ, *r), "rb") as f: f.read(12); n, _ = struct.unpack("<II", f.read(8)); J = json.loads(f.read(n)); m, _ = struct.unpack("<II", f.read(8)); return J, bytearray(f.read(m))
def escribe(nom, J, B):
    while len(B) % 4: B.append(0)
    J["buffers"] = [dict(byteLength=len(B))]; t = json.dumps(J, separators=(",", ":")).encode(); t += b" "*(-len(t) % 4)
    with open(os.path.join(SAL, nom), "wb") as f: f.write(struct.pack("<4sII", b"glTF", 2, 28+len(t)+len(B))+struct.pack("<I4s", len(t), b"JSON")+t+struct.pack("<I4s", len(B), b"BIN\0")+B)
    print("ESCRITO", nom, "%.1f MB" % (len(B)/1e6))
def datos(J, B, i):
    a = J["accessors"][i]; v = J["bufferViews"][a["bufferView"]]; k = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)[a["type"]]; t = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
    assert "byteStride" not in v or v["byteStride"] == k*np.dtype(t).itemsize; return np.frombuffer(bytes(B), t, a["count"]*k, v.get("byteOffset", 0)+a.get("byteOffset", 0)).reshape(-1, k).copy()
def nuevo(J, B, x, tipo, lim=False):
    while len(B) % 4: B.append(0)
    c = {"u1": 5121, "u2": 5123, "u4": 5125, "f4": 5126}[x.dtype.str[1:]]; J["bufferViews"].append(dict(buffer=0, byteOffset=len(B), byteLength=x.nbytes)); B += x.tobytes()
    a = dict(bufferView=len(J["bufferViews"])-1, componentType=c, count=len(x), type=tipo)
    if lim: a.update(min=x.min(0).tolist(), max=x.max(0).tolist())
    J["accessors"].append(a); return len(J["accessors"])-1
def trs(n):
    M = np.eye(4); x, y, z, w = n.get("rotation", (0, 0, 0, 1)); M[:3, :3] = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])*np.array(n.get("scale", (1, 1, 1))); M[:3, 3] = n.get("translation", (0, 0, 0)); return M
idx = lambda J, n: next(i for i, x in enumerate(J["nodes"]) if x["name"] == n)
# ---------------------------------------------------------------- soldados
AG = json.load(open(os.path.join(RAIZ, "armas", "granada", "animaciones.json"), encoding="utf8"))["agarre"]
for p, nom in (("soldado", "SK_Soldado"), ("soldado_women", "SK_SoldadoWomen")):
    J, B = lee("personajes", p, p+"_animado.glb"); N = J["nodes"]; g = AG[p]; N.append(dict(name="socket_granada", translation=g["posicion"], rotation=g["cuaternion_xyzw"])); N[idx(J, "hand_l")].setdefault("children", []).append(len(N)-1)
    s = J["skins"][0]; ib = datos(J, B, s["inverseBindMatrices"]); ext = []
    for h, m in (("socket_arma", "hand_r"), ("socket_granada", "hand_l")):
        i = idx(J, h); assert i in N[idx(J, m)]["children"] and i not in s["joints"]
        W = np.linalg.inv(ib[s["joints"].index(idx(J, m))].reshape(4, 4).T) @ trs(N[i]); ext.append(np.linalg.inv(W).T.reshape(16)); s["joints"].append(i)
    s["inverseBindMatrices"] = nuevo(J, B, np.vstack([ib, ext]).astype("<f4"), "MAT4")
    for o in J["skins"][1:]: raise SystemExit("mas de una piel")
    escribe(nom+".glb", J, B)
# ---------------------------------------------------------------- armas
def arma(origen, raiz, nom, esq):
    J, B = lee(*origen); N = J["nodes"]; REP = {x["name"]: x.get("translation", [0, 0, 0]) for x in lee("armas", raiz, raiz+".glb")[0]["nodes"]}     # reposo segun el modelo sin animar
    r = idx(J, raiz); H = N[r]["children"]; prim = []; joints = [r]+H; ib = [np.eye(4)]
    for k, h in enumerate(H):
        n = N[h]; n.pop("rotation", 0); n.pop("scale", 0); n["translation"] = REP.get(n["name"], [0, 0, 0]); t = np.array(n.get("translation", (0, 0, 0)), "f4")
        for q in J["meshes"][n.pop("mesh")]["primitives"]:
            q = copy.deepcopy(q); A = q["attributes"]; v = datos(J, B, A["POSITION"]); A["POSITION"] = nuevo(J, B, (v+t).astype("<f4"), "VEC3", True)
            if esq: j = np.zeros((len(v), 4), "u1"); j[:, 0] = k+1; w = np.zeros((len(v), 4), "<f4"); w[:, 0] = 1; A["JOINTS_0"] = nuevo(J, B, j, "VEC4"); A["WEIGHTS_0"] = nuevo(J, B, w, "VEC4")
            prim.append(q)
        M = np.eye(4); M[:3, 3] = -t; ib.append(M)
    if not esq:                              # una sola malla: se unen los vertices de todas las piezas
        q = dict(attributes={}, material=prim[0]["material"]); C = [len(datos(J, B, x["attributes"]["POSITION"])) for x in prim]; of = np.cumsum([0]+C)
        for a, tp in (("POSITION", "VEC3"), ("NORMAL", "VEC3"), ("TEXCOORD_0", "VEC2")): q["attributes"][a] = nuevo(J, B, np.vstack([datos(J, B, x["attributes"][a]) for x in prim]).astype("<f4"), tp, a == "POSITION")
        q["indices"] = nuevo(J, B, np.vstack([datos(J, B, x["indices"]).astype("<u4")+np.uint32(o) for x, o in zip(prim, of)]).astype("<u4"), "SCALAR"); prim = [q]
    J["meshes"] = [dict(name=nom, primitives=prim)]
    if esq: J["skins"] = [dict(name=nom, joints=joints, skeleton=r, inverseBindMatrices=nuevo(J, B, np.array([m.T.reshape(16) for m in ib], "<f4"), "MAT4"))]; N.append(dict(name=nom, mesh=0, skin=0)); J["scenes"][0]["nodes"].append(len(N)-1)
    else: J["nodes"] = [dict(name=nom, mesh=0)]; J["scenes"][0]["nodes"] = [0]; J.pop("animations", None)
    escribe(nom+".glb", J, B)
arma(("armas", "pistola", "pistola.glb"), "pistola", "SK_Pistola", True); arma(("armas", "granada", "granada_animada.glb"), "granada", "SK_Granada", True)
arma(("armas", "pistola", "pistola.glb"), "pistola", "SM_Pistola", False); arma(("armas", "granada", "granada.glb"), "granada", "SM_Granada", False)
