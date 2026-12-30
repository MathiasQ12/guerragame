# ================================================================ PARTE 3: esqueleto, pesos, estudio y guardado
arm = bpy.data.armatures.new("Esqueleto"); root = bpy.data.objects.new("Soldado_women_rig", arm); col.objects.link(root)
bpy.context.view_layer.objects.active = root; root.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
for n, b in BN.items(): e = arm.edit_bones.new(n); e.head = b['head']; e.tail = b['tail']; e.roll = 0
for n, b in BN.items():
    if b['parent'] in BN: arm.edit_bones[n].parent = arm.edit_bones[b['parent']]
bpy.ops.object.mode_set(mode='OBJECT'); arm.display_type = 'STICK'; root.show_in_front = True; root.hide_render = True
RIGID = [  # (prefijo de nombre, hueso) para las piezas duras
    (("Ojo", "Pestanas", "Ceja", "Gorra", "Visera", "Pelo", "Coleta", "Auricular", "Diadema", "Micro"), "head")]
HAND = ("Nudillo", "Falange", "Reloj", "Guante_dorso")
def main_bone(c, allow):
    W = weights_at([c])[0]; k = [i for i, n in enumerate(NM) if n.startswith(allow)]; return NM[max(k, key=lambda i: W[i])]
SOFT = ("Piel", "Camisa", "Pantalon", "Guante", "Guante_puno", "Guante_correa", "Bota", "Bota_cuello", "Manga_vuelta", "Panuelo", "Rodillera", "Ajuste", "Suela", "Entresuela", "Cinta_pierna", "Costura")
for o in list(col.objects):
    if o.type != 'MESH': continue
    nm = o.name.split('.')[0]; P = co(o.data); c = P.mean(0); vg = {}
    if nm in SOFT or nm.startswith(("Rodillera", "Costura", "Cinta_pierna")):
        W = weights_at(P); W[W < .03] = 0; W /= W.sum(1, keepdims=True)
        for j in np.nonzero(W.any(0))[0]:
            g = o.vertex_groups.new(name=NM[j])
            for i in np.nonzero(W[:, j])[0]: g.add([int(i)], float(W[i, j]), 'REPLACE')
    elif c[2] < .32 or nm.startswith(HAND):             # piezas rigidas de bota y mano: pesos del cuerpo en su centro, solo de su lado
        W = weights_at([c])[0]; sd = '_l' if c[0] > 0 else '_r'; W = np.array([w if n.endswith(sd) else 0 for w, n in zip(W, NM)]); W[W < .05] = 0; W /= W.sum()
        for j in np.nonzero(W)[0]: o.vertex_groups.new(name=NM[j]).add(list(range(len(P))), float(W[j]), 'REPLACE')
    else:
        b = next((h for pre, h in RIGID if nm.startswith(pre)), None) or globals().get('HUESO', {}).get(nm)
        if not b:
            if c[2] < .80: b = "thigh_l" if c[0] > 0 else "thigh_r"
            elif c[2] < 1.02: b = "pelvis"
            else: b = "spine_03" if c[2] > 1.15 else "spine_02"
        o.vertex_groups.new(name=b).add(list(range(len(P))), 1, 'REPLACE')
    o.parent = root; m = o.modifiers.new("Esqueleto", 'ARMATURE'); m.object = root; 
    while o.modifiers[0] != m: 
        with bpy.context.temp_override(object=o): bpy.ops.object.modifier_move_up(modifier=m.name)
bpy.context.view_layer.update()
exec(compile(open(os.path.join(OUT, "pesos.py"), encoding="utf8").read(), "pesos.py", 'exec'))     # corrige manga, axila y entrepierna
print("OBJETOS", len(col.objects))
studio = bpy.data.collections.new("Estudio"); scene.collection.children.link(studio)
def light(n, loc, e, sx, sy, c, tgt=(0, 0, 1.1)):
    l = bpy.data.lights.new(n, 'AREA'); l.energy = e; l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.color = c; o = bpy.data.objects.new(n, l); o.location = loc
    o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); studio.objects.link(o)
light("Principal", (-2.4, -4.2, 3.4), 330, 2.2, 2.2, (1, .95, .88)); light("Relleno", (3.2, -4.6, 1.5), 120, 4, 3, (.80, .88, 1))
light("Contra_1", (3.0, 3.2, 3.2), 190, 1.6, 2.0, (.86, .93, 1)); light("Contra_2", (-3.2, 3.0, 3.0), 170, 1.6, 2.0, (1, .95, .88))
fm = bpy.data.materials.new("Fondo"); fm.use_nodes = True; fb = next(n for n in fm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
fb.inputs['Base Color'].default_value = (.16, .175, .19, 1); fb.inputs["Roughness"].default_value = .8; fb.inputs["Specular IOR Level"].default_value = .1
me = bpy.data.meshes.new("Suelo"); pf_ = [(-30, 0), (4, 0)]+[(4+6*sin(radians(a)), 6-6*cos(radians(a))) for a in range(5, 91, 5)]+[(10, 30)]
me.from_pydata([(x, y, z) for y, z in pf_ for x in (-40, 40)], [], [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(pf_)-1)])
me.polygons.foreach_set("use_smooth", [True]*len(me.polygons)); me.materials.append(fm); studio.objects.link(bpy.data.objects.new("Suelo", me))
w = bpy.data.worlds.new("Mundo"); scene.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (.42, .47, .52, 1); bg.inputs[1].default_value = .35
cam = bpy.data.objects.new("Camara", bpy.data.cameras.new("Camara")); studio.objects.link(cam); scene.camera = cam
cam.data.lens = 85; cam.location = (0, -6.2, 1.1); cam.rotation_euler = (Vector((0, 0, .88))-cam.location).to_track_quat('-Z', 'Y').to_euler()
scene.render.engine = 'CYCLES'; scene.cycles.samples = 128; scene.cycles.use_denoising = True; scene.cycles.device = 'GPU'
scene.render.resolution_x, scene.render.resolution_y = 1000, 1500; scene.view_settings.view_transform = 'AgX'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "borrador.blend" if DRAFT else "soldado_women.blend"), relative_remap=True)
print("GUARDADO")
