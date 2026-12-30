"""Version para el juego: malla unica ligera con esqueleto y texturas horneadas (color, ORM, normal). Requiere esqueleto.py, ../telas.py y ../piel.py.
blender -b soldado.blend --python exportar.py   -> soldado.glb + texturas/"""
import bpy, os, sys, time
import numpy as np
from math import radians
OUT = os.path.dirname(os.path.abspath(__file__)); TX = os.path.join(OUT, "texturas"); os.makedirs(TX, exist_ok=True)
META, RES = 120000, int(os.environ.get("SOLDADO_RES", 4096))
T0 = time.time(); log = lambda *a: print("EXPORTAR %.0fs" % (time.time()-T0), *a, flush=True)
sc = bpy.context.scene; src = bpy.data.collections["Soldado"]
rig = bpy.data.objects["Soldado_rig"]; root = bpy.data.objects["Soldado_raiz"]; root.rotation_euler = (0, 0, 0); root.location = (0, 0, 0); bpy.context.view_layer.update()
pr = bpy.context.preferences.addons['cycles'].preferences
for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
    try: pr.compute_device_type = t
    except TypeError: continue
    pr.get_devices()
    if any(d.type == t for d in pr.devices):
        for d in pr.devices: d.use = True
        sc.cycles.device = 'GPU'; break
def snap(o):
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); me.transform(o.matrix_world); return me
def clone(o, me, name):          # objeto nuevo con los mismos grupos de vertices (huesos)
    n = bpy.data.objects.new(name, me); sc.collection.objects.link(n)
    if not n.vertex_groups:
        for g in o.vertex_groups: n.vertex_groups.new(name=g.name)
    return n
def join(meshes, name):
    obs = [clone(o, m, name) for o, m in zip(objs, meshes)]
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); obs[0].name = name; return obs[0]
objs = [o for o in src.objects if o.type == 'MESH']
for p in rig.pose.bones: p.matrix_basis.identity()
for o in objs: o.modifiers["Esqueleto"].show_viewport = False
bpy.context.view_layer.update(); high = [snap(o) for o in objs]
PESO = {'Mascara': 5, 'Pasamontanas': 2.5, 'Rostro': 1.5, 'Tubo_NVG': 3, 'Cuello_camisa': 2.5, 'Casco': 1.5, 'Granada': 2, 'Bote_humo': 2}      # la cara necesita mas detalle
ntri = lambda m: sum(p.loop_total-2 for p in m.polygons)
tot = sum(map(ntri, high)); low = []
# reparto por raiz cuadrada: las piezas pequenas conservan forma
w = [ntri(m)**.72*PESO.get(o.name.split('.')[0], 1) for o, m in zip(objs, high)]; k = META/sum(w)
for s, m, q in zip(objs, high, w):
    o = clone(s, m.copy(), "d")
    d = o.modifiers.new("d", 'DECIMATE'); d.ratio = min(1, max(k*q, 60)/ntri(m)); d.use_collapse_triangulate = True
    low.append(o)
bpy.context.view_layer.update(); lm = [snap(o) for o in low]
for o in low: bpy.data.objects.remove(o)
H = join(high, "Soldado_alta"); G = join(lm, "Soldado_juego")
log("triangulos", tot, "->", len(G.data.polygons), "materiales", len(G.data.materials))
bpy.ops.object.select_all(action='DESELECT'); G.select_set(True); bpy.context.view_layer.objects.active = G
G.data.polygons.foreach_set("use_smooth", [True]*len(G.data.polygons))
u = G.data.uv_layers.new(name="UVMap"); G.data.uv_layers.active = u; u.active_render = True          # "PielUV" (piel.py) se conserva hasta terminar de hornear
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=radians(62), island_margin=.0012, area_weight=.4, scale_to_bounds=False)
bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=.0008, shape_method='CONCAVE')      # aprovecha mejor el atlas: mas nitidez con el mismo tamano
bpy.ops.object.mode_set(mode='OBJECT'); log("uv")
src.hide_render = True; bpy.data.collections["Estudio"].hide_render = True
sc.render.engine = 'CYCLES'; b = sc.render.bake; b.margin = 4
def img(n, srgb):
    i = bpy.data.images.new(n, RES, RES, alpha=False); i.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; return i
mats = list({m for m in G.data.materials if m})
def target(i):
    for m in mats:
        nt = m.node_tree; n = nt.nodes.get("BAKE") or nt.nodes.new('ShaderNodeTexImage'); n.name = "BAKE"; n.image = i; nt.nodes.active = n
emi = {}
for m in mats:       # emision = color para hornear sin luz
    nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    e = nt.nodes.new('ShaderNodeEmission'); emi[m] = (nt, p, out, e, p.inputs['Base Color'].links[0].from_socket)
def use(mode):
    for nt, p, out, e, c in emi.values():
        for l in list(e.inputs[0].links): nt.links.remove(l)
        if mode == 'color': nt.links.new(c, e.inputs[0])
        else:
            q = nt.nodes.new('ShaderNodeCombineColor'); q.inputs[0].default_value = 1; q.inputs[2].default_value = p.inputs['Metallic'].default_value; r = p.inputs['Roughness']
            if r.links: nt.links.new(r.links[0].from_socket, q.inputs[1])
            else: q.inputs[1].default_value = r.default_value
            nt.links.new(q.outputs[0], e.inputs[0])
        nt.links.new((p if mode == 'bsdf' else e).outputs[0], out.inputs['Surface'])
H.hide_render = True; C, O, N = img("soldado_color", True), img("soldado_orm", False), img("soldado_normal", False)
use('color'); target(C); sc.cycles.samples = 12; bpy.ops.object.bake(type='EMIT'); log("color")
use('orm'); target(O); sc.cycles.samples = 1; bpy.ops.object.bake(type='EMIT'); log("orm")
use('bsdf'); target(N); sc.cycles.samples = 4; H.hide_render = False
H.select_set(True); G.select_set(True); bpy.context.view_layer.objects.active = G
bpy.ops.object.bake(type='NORMAL', use_selected_to_active=True, cage_extrusion=.0025, max_ray_distance=.006, normal_space='TANGENT'); log("normal")
a = np.empty(RES*RES*4, np.float32); N.pixels.foreach_get(a); a = a.reshape(-1, 4)
bad = (a[:, 2] < .55); a[bad, :3] = (.5, .5, 1); N.pixels.foreach_set(a.ravel()); log("normales neutralizadas %.1f%%" % (bad.mean()*100))
for i in (C, O, N): i.filepath_raw = os.path.join(TX, i.name+".png"); i.file_format = 'PNG'; i.save()
g = bpy.data.materials.new("Soldado"); g.use_nodes = True; nt = g.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
def tex(i): n = nt.nodes.new('ShaderNodeTexImage'); n.image = i; return n.outputs[0]
nt.links.new(tex(C), p.inputs['Base Color']); s = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tex(O), s.inputs[0])
nt.links.new(s.outputs[1], p.inputs['Roughness']); nt.links.new(s.outputs[2], p.inputs['Metallic'])
nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex(N), nm.inputs['Color']); nt.links.new(nm.outputs[0], p.inputs['Normal'])
[G.data.uv_layers.remove(q) for q in [G.data.uv_layers[n] for n in G.data.uv_layers.keys() if n != "UVMap"]]; G.data.materials.clear(); G.data.materials.append(g); G.data.polygons.foreach_set("material_index", [0]*len(G.data.polygons))
bpy.ops.object.select_all(action='DESELECT'); G.select_set(True); bpy.context.view_layer.objects.active = G
bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4); bpy.ops.object.vertex_group_normalize_all(lock_active=False)
rig.parent = None; G.parent = rig; m = G.modifiers.new("Esqueleto", 'ARMATURE'); m.object = rig; rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "soldado.glb"), export_format='GLB', use_selection=True, export_image_format='JPEG', export_image_quality=90, export_animations=False)
log("GLB %.1f MB" % (os.path.getsize(os.path.join(OUT, "soldado.glb"))/1e6)); print("EXPORTAR FIN")
