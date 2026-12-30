"""Version para el juego: malla ligera con esqueleto y texturas horneadas.
blender -b soldado_women.blend --python exportar.py   -> soldado_women.glb + texturas/
Materiales: Equipo (atlas 4K), Piel (2K, UV propio), Ojos (1K) y Pelo (degradado)."""
import bpy, os, time, numpy as np
from math import radians
OUT = os.path.dirname(os.path.abspath(__file__)); TX = os.path.join(OUT, "texturas"); NAME = "soldado_women"
RES = int(os.environ.get("SOLDADO_RES", 4096)); T0 = time.time(); log = lambda *a: print("EXPORTAR %.0fs" % (time.time()-T0), *a, flush=True)
sc = bpy.context.scene; src = bpy.data.collections["Soldado_women"]; rig = bpy.data.objects["Soldado_women_rig"]
rig.rotation_euler = (0, 0, 0); rig.location = (0, 0, 0); bpy.context.view_layer.update()
pr = bpy.context.preferences.addons['cycles'].preferences
for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
    try: pr.compute_device_type = t
    except TypeError: continue
    pr.get_devices()
    if any(d.type == t for d in pr.devices):
        for d in pr.devices: d.use = True
        sc.cycles.device = 'GPU'; break
SETS = {"Equipo": 72000, "Piel": 15000, "Ojos": 2400, "Pelo": 26000}
def which(o): n = o.name.split('.')[0]; return "Piel" if n == "Piel" else "Ojos" if n == "Ojo" else "Pelo" if n.startswith(("Pelo", "Coleta", "Ceja", "Pestanas")) and n != "Coleta_goma" else "Equipo"
objs = [o for o in src.objects if o.type == 'MESH']
for o in objs: o.modifiers["Esqueleto"].show_viewport = False
bpy.context.view_layer.update()
def snap(o): return bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get())
def clone(o, me):
    n = bpy.data.objects.new("c", me); sc.collection.objects.link(n)
    if not n.vertex_groups:
        for g in o.vertex_groups: n.vertex_groups.new(name=g.name)
    return n
def join(obs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1: bpy.ops.object.join()
    obs[0].name = name; return obs[0]
def only(o): bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
ntri = lambda m: sum(p.loop_total-2 for p in m.polygons)
PESO = {'Gorra': 1.6, 'Visera': 1.6, 'Auricular': 1.4, 'Micro': 2, 'Diadema': 3, 'Guante': 1.8, 'Panuelo': 1.5, 'Pestanas': 3, 'Ceja': 1.6, 'Costura_bragueta': .5}
HI, LO = {}, {}
for s, budget in SETS.items():
    A = [o for o in objs if which(o) == s]; M = [snap(o) for o in A]; w = [ntri(m)**.72*PESO.get(o.name.split('.')[0], 1) for o, m in zip(A, M)]; k = budget/sum(w); low = []
    for o, m, q in zip(A, M, w):
        if o.name.startswith('Visera_costura'): continue          # solo se hornea en el relieve
        l = clone(o, m.copy()); d = l.modifiers.new("d", 'DECIMATE'); d.ratio = min(1, max(k*q, 40)/ntri(m)); d.use_collapse_triangulate = True
        bpy.context.view_layer.update(); me = snap(l); l.modifiers.clear(); l.data = me; low.append(l)
    LO[s] = join(low, "SW_"+s); LO[s].data.polygons.foreach_set("use_smooth", [True]*len(LO[s].data.polygons))
    if s in ("Equipo", "Piel"): HI[s] = join([clone(o, m) for o, m in zip(A, M)], "alta_"+s)
    log(s, sum(map(ntri, M)), "->", len(LO[s].data.polygons), "grupos", len(LO[s].vertex_groups))
src.hide_render = True; bpy.data.collections["Estudio"].hide_render = True
for o in [*HI.values(), *LO.values()]: o.hide_render = True
G = LO["Equipo"]; only(G)
while G.data.uv_layers: G.data.uv_layers.remove(G.data.uv_layers[0])
G.data.uv_layers.new(name="UVMap"); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=radians(62), island_margin=.0010, area_weight=.4, scale_to_bounds=False)
bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=.0008, shape_method='CONCAVE')      # aprovecha mejor el atlas: mas nitidez con el mismo tamano
bpy.ops.object.mode_set(mode='OBJECT'); log("uv")
sc.render.engine = 'CYCLES'; b = sc.render.bake; b.margin = 4
def img(n, r, srgb): i = bpy.data.images.new(n, r, r, alpha=False); i.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; return i
def bake(s, res):
    o = LO[s]; h = HI.get(s); o.hide_render = False; mats = [m for m in o.data.materials if m]; emi = []
    for m in mats:
        nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); e = nt.nodes.new('ShaderNodeEmission'); t = nt.nodes.new('ShaderNodeTexImage'); nt.nodes.active = t
        emi.append((nt, p, next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), e, t))
    def run(kind, i, spp):
        for nt, p, out, e, t in emi:
            t.image = i
            for l in list(e.inputs[0].links): nt.links.remove(l)
            if kind == 'color': nt.links.new(p.inputs['Base Color'].links[0].from_socket, e.inputs[0])
            if kind == 'orm':
                c = nt.nodes.new('ShaderNodeCombineColor'); c.inputs[0].default_value = 1; c.inputs[2].default_value = p.inputs['Metallic'].default_value; r = p.inputs['Roughness']
                if r.links: nt.links.new(r.links[0].from_socket, c.inputs[1])
                else: c.inputs[1].default_value = r.default_value
                nt.links.new(c.outputs[0], e.inputs[0])
            nt.links.new((p if kind == 'normal' else e).outputs[0], out.inputs['Surface'])
        sc.cycles.samples = spp; only(o)
        if kind == 'normal':
            h.hide_render = False; h.select_set(True); bpy.context.view_layer.objects.active = o
            bpy.ops.object.bake(type='NORMAL', use_selected_to_active=True, cage_extrusion=.0025, max_ray_distance=.006, normal_space='TANGENT'); h.hide_render = True
            a = np.empty(res*res*4, np.float32); i.pixels.foreach_get(a); a = a.reshape(-1, 4); bad = a[:, 2] < .55; a[bad, :3] = (.5, .5, 1); i.pixels.foreach_set(a.ravel()); log("normales neutralizadas %.1f%%" % (bad.mean()*100))
        else: bpy.ops.object.bake(type='EMIT')
        i.filepath_raw = os.path.join(TX, i.name+".png"); i.file_format = 'PNG'; i.save(); log(s, kind); return i
    n = NAME+"_"+s.lower(); C = run('color', img(n+"_color", res, True), 10); O = run('orm', img(n+"_orm", res, False), 2); N = run('normal', img(n+"_normal", res, False), 4) if h else None
    o.hide_render = True; return C, O, N
def final(s, C, O=None, N=None, rough=.6):
    g = bpy.data.materials.new(s); g.use_nodes = True; nt = g.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); p.inputs['Roughness'].default_value = rough
    def tex(i): n = nt.nodes.new('ShaderNodeTexImage'); n.image = i; return n.outputs[0]
    nt.links.new(tex(C), p.inputs['Base Color'])
    if O: q = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tex(O), q.inputs[0]); nt.links.new(q.outputs[1], p.inputs['Roughness']); nt.links.new(q.outputs[2], p.inputs['Metallic'])
    if N: m = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex(N), m.inputs['Color']); nt.links.new(m.outputs[0], p.inputs['Normal'])
    o = LO[s]; o.data.materials.clear(); o.data.materials.append(g); o.data.polygons.foreach_set("material_index", [0]*len(o.data.polygons)); o.hide_render = False
RS = {"Equipo": RES, "Piel": RES//2, "Ojos": RES//4}; res = {s: bake(s, r) for s, r in RS.items()}
for s, r in res.items(): final(s, *r)
# pelo: degradado de 64x2 pixeles (izq. pelo, der. cejas) indexado con el tono de cada mechon
h = LO["Pelo"]; me = h.data; tone = np.zeros(len(me.vertices)*4)
at = me.attributes.get("mechon")
if at: at.data.foreach_get("color", tone)
tone = tone.reshape(-1, 4)[:, 0]; cj = [("ceja" in (m.name if m else "")) for m in me.materials]
while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
uv = me.uv_layers.new(name="UVMap")
for p in me.polygons:
    for l in p.loop_indices: uv.data[l].uv = (.02+.46*min(1, tone[me.loops[l].vertex_index])+(.5 if cj[p.material_index] else 0), .5)
D = img(NAME+"_pelo_color", 64, True); hx = lambda q: np.array([int(q[i:i+2], 16)/255 for i in (0, 2, 4)]); a = np.ones((64, 64, 4), np.float32)
for x in range(64): t = (x % 32)/31; A, B = (("2A1A10", "6B482B") if x < 32 else ("3A2717", "5E432C")); a[:, x, :3] = hx(A)*(1-t)+hx(B)*t
D.pixels.foreach_set(a.ravel()); D.filepath_raw = os.path.join(TX, D.name+".png"); D.file_format = 'PNG'; D.save(); final("Pelo", D)
for a_ in list(me.color_attributes): me.color_attributes.remove(a_)
for o in LO.values():
    for c in list(o.data.color_attributes): o.data.color_attributes.remove(c)
    only(o); bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4); bpy.ops.object.vertex_group_normalize_all(lock_active=False)
    o.parent = rig; m = o.modifiers.new("Esqueleto", 'ARMATURE'); m.object = rig
bpy.ops.object.select_all(action='DESELECT')
for o in LO.values(): o.select_set(True)
rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, NAME+".glb"), export_format='GLB', use_selection=True, export_image_format='JPEG', export_image_quality=90, export_animations=False)
log("TRIANGULOS", sum(ntri(o.data) for o in LO.values()), "GLB %.1f MB" % (os.path.getsize(os.path.join(OUT, NAME+".glb"))/1e6)); print("EXPORTAR FIN")
