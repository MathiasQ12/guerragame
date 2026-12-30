"""Version para el juego: malla ligera, texturas horneadas (color, ORM, normal) y piezas moviles separadas.
blender -b pistola.blend --python exportar.py   -> pistola.glb + texturas/
Nodos: pistola (raiz, origen en la empunadura) > armazon, corredera, gatillo, cargador. En glTF el canon mira a +Z y arriba es +Y."""
import bpy, os, numpy as np
from math import radians
from mathutils import Vector, Matrix
OUT = os.path.dirname(os.path.abspath(__file__)); TX = os.path.join(OUT, "texturas"); os.makedirs(TX, exist_ok=True); RES = 2048
sc = bpy.context.scene; src = bpy.data.collections["Pistola"]; pr = bpy.context.preferences.addons['cycles'].preferences
for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
    try: pr.compute_device_type = t
    except TypeError: continue
    pr.get_devices()
    if any(d.type == t for d in pr.devices):
        for d in pr.devices: d.use = True
        sc.cycles.device = 'GPU'; break
META = 14000; NODO = lambda n: "corredera" if n.startswith(("Corredera", "Alza", "Punto_mira", "Banda", "Recamara")) else "gatillo" if n.startswith("Gatillo") else "cargador" if n in ("Cargador",) or n.startswith("Cargador_boton") else "armazon"
ntri = lambda m: sum(p.loop_total-2 for p in m.polygons)
objs = [o for o in src.objects if o.type == 'MESH']; dg = bpy.context.evaluated_depsgraph_get(); hi = [bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg) for o in objs]
lo = []; w = [ntri(m)**.55*{'Empunadura': .8, 'Corredera_rotulo': 0}.get(o.name.split('.')[0], 1) for o, m in zip(objs, hi)]; k = META/sum(w)
def nuevo(me, n): o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); return o
def une(L, n):
    bpy.ops.object.select_all(action='DESELECT')
    for o in L: o.select_set(True)
    bpy.context.view_layer.objects.active = L[0]
    if len(L) > 1: bpy.ops.object.join()
    L[0].name = n; return L[0]
G = {}
for o, m, q in zip(objs, hi, w):
    if o.name.startswith("Corredera_rotulo"): continue      # solo se hornea
    l = nuevo(m.copy(), "l"); b = min(1, max(60, k*q)/ntri(m))
    if b < 1:
        d = l.modifiers.new("d", 'DECIMATE'); d.ratio = b; d.use_collapse_triangulate = True; bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(l.evaluated_get(bpy.context.evaluated_depsgraph_get())); l.modifiers.clear(); l.data = me
    a = l.data.attributes.get("custom_normal")
    if a: l.data.attributes.remove(a)
    l.data.polygons.foreach_set("use_smooth", [True]*len(l.data.polygons)); g = l.vertex_groups.new(name=NODO(o.name)); g.add(range(len(l.data.vertices)), 1, 'REPLACE'); lo.append(l)
H = une([nuevo(m, "h") for m in hi], "alta"); L = une(lo, "baja"); src.hide_render = True; bpy.data.collections["Estudio"].hide_render = True
bpy.context.view_layer.objects.active = L; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.set_sharpness_by_angle(angle=radians(50))
bpy.ops.uv.smart_project(angle_limit=radians(60), island_margin=.002, area_weight=.3, scale_to_bounds=False); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=.0025, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
# hornear de la alta a la baja
sc.render.engine = 'CYCLES'; bk = sc.render.bake; bk.margin = 8; I = {}
hm = [m for m in H.data.materials if m]; T = bpy.data.materials.new("destino"); T.use_nodes = True; tn = T.node_tree.nodes.new('ShaderNodeTexImage'); T.node_tree.nodes.active = tn; L.data.materials.clear(); L.data.materials.append(T); L.data.polygons.foreach_set("material_index", [0]*len(L.data.polygons))
em = []
for m in hm: nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); em.append((nt, p, next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), nt.nodes.new('ShaderNodeEmission')))
def hornea(tipo, n, spp):
    i = bpy.data.images.new("pistola_"+n, RES, RES, alpha=False); i.colorspace_settings.name = 'sRGB' if n == "color" else 'Non-Color'; tn.image = i; sc.cycles.samples = spp
    for nt, p, out, e in em:
        if n == "color": nt.links.new(p.inputs['Base Color'].links[0].from_socket, e.inputs[0])
        if n == "orm":
            c = nt.nodes.new('ShaderNodeCombineColor'); a = nt.nodes.new('ShaderNodeAmbientOcclusion'); a.inputs['Distance'].default_value = .012; nt.links.new(a.outputs['AO'], c.inputs[0]); nt.links.new(p.inputs['Roughness'].links[0].from_socket, c.inputs[1]); c.inputs[2].default_value = p.inputs['Metallic'].default_value; nt.links.new(c.outputs[0], e.inputs[0])
        nt.links.new((p if tipo == 'NORMAL' else e).outputs[0], out.inputs['Surface'])
    bpy.ops.object.select_all(action='DESELECT'); H.select_set(True); L.select_set(True); bpy.context.view_layer.objects.active = L
    bpy.ops.object.bake(type=tipo, use_selected_to_active=True, cage_extrusion=.0006, max_ray_distance=.0016, normal_space='TANGENT')
    if tipo == 'NORMAL':
        a = np.empty(RES*RES*4, np.float32); i.pixels.foreach_get(a); a = a.reshape(-1, 4); a[a[:, 2] < .55, :3] = (.5, .5, 1); i.pixels.foreach_set(a.ravel())
    i.filepath_raw = os.path.join(TX, i.name+".png"); i.file_format = 'PNG'; i.save(); I[n] = i
hornea('EMIT', "color", 16); hornea('EMIT', "orm", 32); hornea('NORMAL', "normal", 8)
M = bpy.data.materials.new("Pistola"); M.use_nodes = True; nt = M.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
def tex(n): x = nt.nodes.new('ShaderNodeTexImage'); x.image = I[n]; return x.outputs[0]
nt.links.new(tex("color"), p.inputs['Base Color']); s = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tex("orm"), s.inputs[0]); nt.links.new(s.outputs[1], p.inputs['Roughness']); nt.links.new(s.outputs[2], p.inputs['Metallic']); nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex("normal"), nm.inputs['Color']); nt.links.new(nm.outputs[0], p.inputs['Normal'])
g = bpy.data.node_groups.new("glTF Material Output", 'ShaderNodeTree'); g.interface.new_socket("Occlusion", socket_type='NodeSocketFloat'); gn = nt.nodes.new('ShaderNodeGroup'); gn.node_tree = g; nt.links.new(s.outputs[0], gn.inputs[0])
L.data.materials.clear(); L.data.materials.append(M)
# separar piezas moviles; el gatillo gira sobre su eje superior
bpy.data.objects["pistola"].name = "alta_raiz"; raiz = bpy.data.objects.new("pistola", None); sc.collection.objects.link(raiz); P = lambda u, v: Vector((0, (u-392)*.000376, (240-v)*.000376)); piv = {"gatillo": P(260, 148)}; sal = [raiz]
import bmesh
for n in ("armazon", "corredera", "gatillo", "cargador"):
    me = L.data.copy(); gi = L.vertex_groups[n].index; bm = bmesh.new(); bm.from_mesh(me); dl = bm.verts.layers.deform.active; bmesh.ops.delete(bm, geom=[v for v in bm.verts if v[dl].get(gi, 0) < .5], context='VERTS'); bm.verts.layers.deform.remove(dl); bm.to_mesh(me); bm.free()
    q = piv.get(n, Vector()); me.transform(Matrix.Translation(-q)); me.name = n; o = nuevo(me, n); o.location = q; o.parent = raiz; sal.append(o); print("PIEZA", n, len(me.polygons))
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in sal]; bpy.context.view_layer.objects.active = raiz; f = os.path.join(OUT, "pistola.glb")
bpy.ops.export_scene.gltf(filepath=f, export_format='GLB', use_selection=True, export_image_format='JPEG', export_image_quality=92, export_animations=False); print("EXPORTADO triangulos", sum(len(o.data.polygons) for o in sal[1:]), "GLB %.1f MB" % (os.path.getsize(f)/1e6))
