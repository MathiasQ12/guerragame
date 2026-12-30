"""Telas reales (CC0, ver telas/CREDITOS.md) sobre los materiales de los dos soldados. Conserva colores, camuflaje, suciedad y desgaste.
Se ejecuta despues de construir el .blend (y de esqueleto.py) y antes de exportar.py; se puede repetir sin problema:
blender -b soldado/soldado.blend --python telas.py
blender -b soldado_women/soldado_women.blend --python telas.py"""
import bpy, os
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); DIRS = [os.path.join(AQUI, "telas"), os.path.join(AQUI, "soldado_women", "texturas", "cc0")]
RIP_M, RIP_N = .28, 40                      # el poplin mide 28 cm y lleva 40 cuadros de ripstop (7 mm)
#            tela, tamano del mosaico (m), contraste del color, fuerza del relieve
SD = {"tela": ("poplin_ripstop", RIP_M, .9, 1.3), "funda": ("poplin_ripstop", RIP_M, .9, 1.2), "cordura": ("fabric061", .16, .55, .9), "oscuro": ("fabric061", .16, .5, .8),
      "cinta": ("fabric062", .17, .6, .9), "malla": ("cotton_jersey", .25, 1, 1.4), "guante": ("scuba_suede", .22, 1, 1.4), "bota": ("brown_leather", .28, .9, 1.4)}
SW = {"tela": SD["tela"], "tela2": SD["tela"], "cordura": SD["cordura"], "cordura2": SD["cordura"], "oscuro": SD["oscuro"], "cinta": SD["cinta"], "claro": ("hessian_380", .17, .5, 1.0),
      "funda": ("rough_linen", .30, 1.1, 1.3), "panuelo": SD["malla"], "camiseta": SD["malla"], "guante": SD["guante"], "guante2": SD["guante"],
      "bota": ("scuba_suede", .20, 1.1, 1.4), "bota_cuero": SD["bota"]}
def ruta(n): return next((p for p in (os.path.join(d, n+".jpg") for d in DIRS) if os.path.exists(p)), None) or (_ for _ in ()).throw(FileNotFoundError(n))
def leer(n):
    i = bpy.data.images.load(ruta(n)); a = np.empty(len(i.pixels), np.float32); i.pixels.foreach_get(a); w, h = i.size; bpy.data.images.remove(i); return a.reshape(h, w, 4)
def ripstop():
    """Anade al algodon los hilos de refuerzo en cuadricula: relieve, tono y brusquedad."""
    if os.path.exists(os.path.join(DIRS[0], "poplin_ripstop_normal.jpg")): return
    C, N, R = (leer("stretch_poplin_"+k) for k in ("color", "normal", "rough")); h, w = C.shape[:2]
    def eje(n): x = ((np.arange(n)+.5)/n*RIP_N) % 1-.5; s = .055; g = np.exp(-(x/s)**2/2); return g, -x/s*g*.8       # altura y pendiente
    gx, dx = eje(w); gy, dy = eje(h); H = np.maximum(gx[None, :], gy[:, None])
    hilo = .5+.5*np.sin(np.arange(h)/h*2*np.pi*RIP_N*9)[:, None]*(gx[None, :] > gy[:, None])+.5*np.sin(np.arange(w)/w*2*np.pi*RIP_N*9)[None, :]*(gx[None, :] <= gy[:, None])
    v = N[..., :3]*2-1; v[..., 0] -= dx[None, :]*.9; v[..., 1] -= dy[:, None]*.9; v /= np.linalg.norm(v, axis=2, keepdims=True); N[..., :3] = v*.5+.5
    C[..., :3] *= (1+H*(.03+.09*hilo)-.02)[..., None]; R[..., :3] = R[..., :3]-.05*H[..., None]
    for a, k in ((C, "color"), (N, "normal"), (R, "rough")):
        i = bpy.data.images.new("t", w, h); i.colorspace_settings.name = 'Non-Color' if k != "color" else 'sRGB'; i.pixels.foreach_set(np.clip(a, 0, 1).astype(np.float32).ravel())
        i.filepath_raw = os.path.join(DIRS[0], f"poplin_ripstop_{k}.jpg"); i.file_format = 'JPEG'; i.save(quality=93); bpy.data.images.remove(i)
MEDIA = {}
def media(n):                               # luminancia y brusquedad medias, para variar el tono sin cambiarlo
    if n not in MEDIA:
        a = leer(n+"_color")[::9, ::9, :3]; a = np.where(a <= .04045, a/12.92, ((a+.055)/1.055)**2.4); l = a @ np.array([.2126, .7152, .0722]); MEDIA[n] = (float(l.mean()), float(leer(n+"_rough")[::9, ::9, 0].mean()))
    return MEDIA[n]
def tejer(m, tela, tam, contraste, relieve):
    nt = m.node_tree; N = nt.nodes; L = nt.links.new; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); BC, RO, NO = (b.inputs[k] for k in ('Base Color', 'Roughness', 'Normal'))
    # ---- quitar lo anterior
    v = N.get("TELA_color")
    if v: s = v.inputs[6].links[0].from_socket; L(s, BC)
    for n in [n for n in N if n.name.startswith("TELA_")]: N.remove(n)
    for n in [n for n in N if n.type == 'TEX_IMAGE']:         # tela antigua de la soldado: solo color y brusquedad
        for l in [l for l in n.outputs[0].links if l.to_node.type == 'RGBTOBW']:
            for q in [q.to_node for q in l.to_node.outputs[0].links if q.to_node.type == 'MAP_RANGE']:
                for x in [x.to_node for x in q.outputs[0].links if x.to_node.type == 'MIX']:
                    s = x.inputs[6].links[0].from_socket
                    for o in [o.to_socket for o in x.outputs[2].links]: L(s, o)
                    N.remove(x)
                N.remove(q)
        N.remove(n)
    base = m.get("brusquedad") or RO.default_value; m["brusquedad"] = base
    def nodo(t, nom="", **k):
        n = N.new(t); n.name = "TELA_"+(nom or t)
        for a, c in k.items(): setattr(n, a, c)
        return n
    def mat(op, x, y=None, z=None):
        n = nodo('ShaderNodeMath', operation=op)
        for i, q in enumerate((x, y, z)):
            if q is None: continue
            if isinstance(q, (int, float)): n.inputs[i].default_value = q
            else: L(q, n.inputs[i])
        return n.outputs[0]
    # ---- proyeccion triplanar propia: color, brusquedad y relieve quedan alineados
    tc = nodo('ShaderNodeTexCoord'); P = nodo('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], P.inputs[0]); S = nodo('ShaderNodeSeparateXYZ'); L(tc.outputs['Normal'], S.inputs[0])
    w = [mat('POWER', mat('ABSOLUTE', S.outputs[i]), 6) for i in range(3)]; tot = mat('ADD', mat('ADD', w[0], w[1]), w[2]); w = [mat('DIVIDE', x, tot) for x in w]
    lum = rug = None; d = [None]*3; acum = lambda a, x, p: mat('MULTIPLY', x, p) if a is None else mat('MULTIPLY_ADD', x, p, a)
    for e, (u, t) in enumerate(((1, 2), (0, 2), (0, 1))):
        q = nodo('ShaderNodeCombineXYZ'); L(mat('DIVIDE', P.outputs[u], tam), q.inputs[0]); L(mat('DIVIDE', P.outputs[t], tam), q.inputs[1])
        def img(k):
            i = nodo('ShaderNodeTexImage'); i.image = bpy.data.images.load(ruta(tela+"_"+k), check_existing=True); i.image.colorspace_settings.name = 'sRGB' if k == "color" else 'Non-Color'; L(q.outputs[0], i.inputs[0]); return i.outputs[0]
        bw = nodo('ShaderNodeRGBToBW'); L(img("color"), bw.inputs[0]); lum = acum(lum, bw.outputs[0], w[e]); sr = nodo('ShaderNodeSeparateColor'); L(img("rough"), sr.inputs[0]); rug = acum(rug, sr.outputs[0], w[e])
        sn = nodo('ShaderNodeSeparateColor'); L(img("normal"), sn.inputs[0])
        for c, k in ((u, 0), (t, 1)): d[c] = acum(d[c], mat('MULTIPLY_ADD', sn.outputs[k], 2*relieve, -relieve), w[e])
    ml, mr = media(tela)
    f = mat('MULTIPLY_ADD', mat('DIVIDE', lum, ml), contraste, 1-contraste); f = mat('MINIMUM', mat('MAXIMUM', f, .25), 1.8); cf = nodo('ShaderNodeCombineColor')
    for i in range(3): L(f, cf.inputs[i])
    x = nodo('ShaderNodeMix', "color", data_type='RGBA', blend_type='MULTIPLY'); x.inputs[0].default_value = 1; L(BC.links[0].from_socket, x.inputs[6]); L(cf.outputs[0], x.inputs[7]); L(x.outputs[2], BC)
    L(mat('MINIMUM', mat('MAXIMUM', mat('MULTIPLY_ADD', mat('SUBTRACT', rug, mr), .8, base), .05), 1), RO)
    dv = nodo('ShaderNodeCombineXYZ')
    for i in range(3): L(d[i], dv.inputs[i])
    vt = nodo('ShaderNodeVectorTransform', vector_type='VECTOR', convert_from='OBJECT', convert_to='WORLD'); L(dv.outputs[0], vt.inputs[0]); g = nodo('ShaderNodeNewGeometry')
    ad = nodo('ShaderNodeVectorMath', operation='ADD'); L(g.outputs['Normal'], ad.inputs[0]); L(vt.outputs[0], ad.inputs[1]); nn = nodo('ShaderNodeVectorMath', operation='NORMALIZE'); L(ad.outputs[0], nn.inputs[0])
    ult = NO.links[0].from_node if NO.links else None           # arrugas grandes ya existentes: se apoyan sobre la tela
    L(nn.outputs[0], ult.inputs['Normal'] if ult and ult.type == 'BUMP' else NO)
def main():
    mujer = "Soldado_women" in bpy.data.collections; pre, tabla = ("SW_", SW) if mujer else ("SD_", SD); ripstop()
    for n, k in tabla.items():
        m = bpy.data.materials.get(pre+n)
        if m: tejer(m, *k); print("TELA", pre+n, k)
        else: print("SIN USO", pre+n)             # Blender no guarda los materiales que ninguna pieza usa
    bpy.data.orphans_purge(do_recursive=True); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_mainfile(relative_remap=True); print("TELAS OK")
if __name__ == "__main__": main()
