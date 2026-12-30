"""Piel realista (CC0, ver piel/CREDITOS.md) sobre los dos soldados. La mujer usa las UV originales de MakeHuman; al hombre se le calculan ("PielUV").
Se ejecuta despues de construir el .blend y antes de exportar.py; se puede repetir sin problema:
blender -b soldado/soldado.blend --python piel.py
blender -b soldado_women/soldado_women.blend --python piel.py"""
import bpy, os
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
AQUI = os.path.dirname(os.path.abspath(__file__))
lin = lambda h: tuple(((c/12.92) if c <= .04045 else ((c+.055)/1.055)**2.4) for c in (int(h[i:i+2], 16)/255 for i in (0, 2, 4)))
#          material, textura, UV, color medio deseado de la cara, relieve de la foto (m), rubor
SW = ("SW_piel", "young_eurasian_female_diffuse.png", "UVMap", "C09277", .0006, .45)
SD = ("SD_piel", "old_eurasian_male_diffuse.png", "PielUV", "8A6A57", .0005, 0)
CARA = (.80, .96, .40, .56)                 # zona de la cara en la textura (u0, u1, v0, v1)
def material(nombre, tex, uv, tono, relieve, rubor):
    m = bpy.data.materials[nombre]; nt = m.node_tree; N = nt.nodes; L = nt.links.new; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    NO = b.inputs['Normal']
    for n in [n for n in N if n.name.startswith("PIEL_")]: N.remove(n)
    def nodo(t, **k):
        n = N.new(t); n.name = "PIEL_"+t
        for a, c in k.items(): setattr(n, a, c)
        return n
    def mix(f, A, B, modo='MIX'):
        x = nodo('ShaderNodeMix', data_type='RGBA', blend_type=modo)
        for v, i in ((f, 0), (A, 6), (B, 7)):
            if isinstance(v, bpy.types.NodeSocket): L(v, x.inputs[i])
            else: x.inputs[i].default_value = v if i == 0 else (*v[:3], 1)
        return x.outputs[2]
    def por(s, k):
        q = nodo('ShaderNodeMath', operation='MULTIPLY'); L(s, q.inputs[0]); q.inputs[1].default_value = k; return q.outputs[0]
    im = bpy.data.images.load(os.path.join(AQUI, "piel", tex), check_existing=True); im.colorspace_settings.name = 'sRGB'
    w, h = im.size; a = np.empty(w*h*4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)
    c = a[int(CARA[2]*h):int(CARA[3]*h), int(CARA[0]*w):int(CARA[1]*w), :3]; c = np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4); med = np.median(c.reshape(-1, 3), 0)
    tinte = np.array(lin(tono))/med; print("PIEL", nombre, "tinte", tinte.round(3))
    u = nodo('ShaderNodeUVMap', uv_map=uv); t = nodo('ShaderNodeTexImage', image=im, interpolation='Cubic'); L(u.outputs[0], t.inputs[0])
    col = mix(1, t.outputs[0], tinte, 'MULTIPLY')
    if rubor:                               # el rubor y la sombra de parpados pintados por vertice, mas suaves que antes
        v = nodo('ShaderNodeVertexColor', layer_name="zonas"); s = nodo('ShaderNodeSeparateColor'); L(v.outputs[0], s.inputs[0])
        col = mix(por(s.outputs[0], rubor), col, lin("B0634F")); col = mix(por(s.outputs[1], .5), col, lin("6E4B3A"))
    ao = nodo('ShaderNodeAmbientOcclusion', samples=8); ao.inputs['Distance'].default_value = .014; r = nodo('ShaderNodeMapRange'); L(ao.outputs['AO'], r.inputs[0])
    for i, x in enumerate((.1, .8, .55, 0)): r.inputs[i+1].default_value = x
    L(mix(r.outputs[0], col, lin("4A2318")), b.inputs['Base Color'])
    bw = nodo('ShaderNodeRGBToBW'); L(t.outputs[0], bw.inputs[0]); bp = nodo('ShaderNodeBump'); bp.inputs['Strength'].default_value = .6; bp.inputs['Distance'].default_value = relieve*8; L(bw.outputs[0], bp.inputs['Height'])
    n = NO.links[0].from_node               # la foto va debajo de los poros procedurales que ya habia
    while n.inputs['Normal'].links: n = n.inputs['Normal'].links[0].from_node
    L(bp.outputs[0], n.inputs['Normal'])
def uv_hombre():
    """Busca cada punto del rostro en la cara de MakeHuman (mirando de frente, con los ojos alineados) y copia su UV."""
    V, VT, F, FT, ojo, g = [], [], [], [], set(), ''
    for l in open(os.path.join(AQUI, "soldado_women", "fuentes", "3dobjs", "base.obj")):
        p = l.split()
        if not p: continue
        if p[0] == 'v': x, y, z = map(float, p[1:4]); V.append((x*.1, -z*.1, y*.1))
        elif p[0] == 'vt': VT.append((float(p[1]), float(p[2])))
        elif p[0] == 'g': g = p[1]
        elif p[0] == 'f':
            q = [k.split('/') for k in p[1:]]; i = [int(k[0])-1 for k in q]; t = [int(k[1])-1 for k in q]
            if g == 'helper-l-eye': ojo.update(i)
            if g == 'body':
                for k in range(1, len(i)-1): F.append((i[0], i[k], i[k+1])); FT.append((t[0], t[k], t[k+1]))
    E = np.array([V[i] for i in ojo]); E = (E.min(0)+E.max(0))/2; T = BVHTree.FromPolygons(V, F)
    O = [v.co for v in bpy.data.objects["Ojo"].data.vertices]; ox = (min(v.x for v in O)+max(v.x for v in O))/2; oz = (min(v.z for v in O)+max(v.z for v in O))/2; k = abs(E[0])/abs(ox)
    from mathutils.geometry import barycentric_transform as bt
    def busca(c):
        x, z = c.x, c.z; s = 1 if x > 0 else -1; dx, dz = x-s*abs(ox), z-oz; r = ((dx/ABRE[0])**2+(dz/ABRE[1])**2)**.5
        if r < 2.4: r = max(r, 1e-3); q = (1+r*1.4/2.4)/r; dx, dz = dx*q, dz*q      # los ojos son piezas aparte: aparta con suavidad la abertura pintada
        q = Vector((s*abs(E[0])+dx*k, -1, E[2]+dz*k)); co, _, f, _ = T.ray_cast(q, Vector((0, 1, 0)))
        if co is None or co.y > E[1]+.09: co, _, f, _ = T.find_nearest(Vector((q.x, E[1], q.z)))
        A, B, C = (Vector(V[i]) for i in F[f]); a, b, c_ = (Vector((*VT[i], 0)) for i in FT[f]); return bt(co, A, B, C, a, b, c_)[:2]
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.split('.')[0] not in ("Rostro", "Parpado_sup", "Parpado_inf"): continue
        me = o.data; uv = me.uv_layers.get("PielUV") or me.uv_layers.new(name="PielUV"); P = np.array([busca(v.co) for v in me.vertices]); i = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", i)
        uv.data.foreach_set("uv", P[i].ravel()); print("PIEL UV", o.name, P.min(0).round(3), P.max(0).round(3))
ABRE = (.0165, .0075)                       # semiejes de la abertura del ojo en la textura (m)
if "Soldado_women" in bpy.data.collections: material(*SW)
else: uv_hombre(); material(*SD)
bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_mainfile(relative_remap=True); print("PIEL OK")
