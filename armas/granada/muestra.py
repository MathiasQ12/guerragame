"""Vista previa de la granada con el soldado (no se usa en el juego).
blender -b ../../personajes/soldado/soldado_animado.blend --python muestra.py -- carpeta [cerca] [seg ...]     sin segundos: video completo"""
import bpy, os, sys
from math import radians
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import animar as G
A = sys.argv[sys.argv.index("--")+1:]; OUT = os.path.abspath(A[0]); CERCA = "cerca" in A; S = [float(a) for a in A[1:] if a != "cerca"]; sc = bpy.context.scene; FPS = 30; sc.render.fps = FPS
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); rig.animation_data.action = bpy.data.actions["lanzar_granada"]; rig.animation_data.action_slot = bpy.data.actions["lanzar_granada"].slots[0]
with bpy.data.libraries.load(os.path.join(G.AQUI, "granada_animada.blend")) as (a, b): b.objects = ["granada", "cuerpo", "palanca", "anilla"]
for o in b.objects: sc.collection.objects.link(o)
g = b.objects[0]; g.rotation_mode = 'QUATERNION'; L = G.agarre(rig); N0, N1 = round(G.EV["coger"]*FPS), round(G.EV["soltar"]*FPS); FIN = 75
def M(i): sc.frame_set(min(i, 57)); return rig.matrix_world @ rig.pose.bones["hand_l"].matrix @ L
R = [M(i) for i in range(N1+1)]; v0 = Vector((0, -11, 3.2)); W = Matrix.Translation((0, 0, 0))
for i in range(FIN+1):
    if i <= N1: m = R[max(i, N0)]
    else: t = (i-N1)/FPS; m = Matrix.Translation(R[N1].translation+v0*t+Vector((0, 0, -4.9*t*t))) @ (Matrix.Rotation(9*t, 4, 'X') @ R[N1].to_3x3().to_4x4())
    g.matrix_world = m; g.scale = (1, 1, 1) if i >= N0 else (.0001,)*3
    for c in ("location", "rotation_quaternion", "scale"): g.keyframe_insert(c, frame=i)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.62, .66, .70, 1); bg.inputs[1].default_value = .8
def luz(p, e, t, a): l = bpy.data.lights.new("l", 'AREA'); l.energy = e; l.size = t; o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); o.location = p; o.rotation_euler = (Vector(a)-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
luz((2.5, -2.5, 3.2), 220, 1.2, (0, 0, 1.2)); luz((3, 2, 2), 90, 2, (0, 0, 1.2)); luz((-2.5, 1.5, 3), 120, 1.5, (0, 0, 1.2))
bpy.ops.mesh.primitive_plane_add(size=400); s = bpy.data.materials.new("suelo"); s.use_nodes = True; s.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (.32, .33, .33, 1); bpy.context.object.data.materials.append(s)
c = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", c); sc.collection.objects.link(cam); sc.camera = cam; c.clip_start = .01
def mira(p, t, l): cam.location = p; c.lens = l; cam.rotation_euler = (Vector(t)-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
r = sc.render; r.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 24; sc.view_settings.look = 'AgX - Medium High Contrast'; r.resolution_x, r.resolution_y = 960, 720
mira((3.9, -2.8, 1.6), (0, -.50, 1.42), 44)
if S:
    for t in S:
        i = round(t*FPS); sc.frame_set(i)
        if CERCA: p = R[min(i, N1)].translation; mira(p+Vector((.55, -.65, .18)), p, 60); r.resolution_x, r.resolution_y = 560, 560
        r.filepath = os.path.join(OUT, ("cerca" if CERCA else "plano")+"_%03d.png" % round(t*100)); bpy.ops.render.render(write_still=True)
else:
    # segunda parte: primer plano de la granada sola, 2.5 veces mas lento
    with bpy.data.libraries.load(os.path.join(G.AQUI, "granada_animada.blend")) as (a, b): b.objects = ["granada", "cuerpo", "palanca", "anilla"]
    for o in b.objects: sc.collection.objects.link(o)
    sc.frame_set(0); PIV = {o: o.location.copy() for o in b.objects}
    Q = Vector((40, 0, 1)); b.objects[0].location = Q; I0, I1, LENTO = 11, 46, 2.5
    for o, fun, ev in ((b.objects[2], G.palanca, G.T_PALANCA), (b.objects[3], G.anilla, G.T_ANILLA)):
        o.animation_data_clear(); o.rotation_mode = 'QUATERNION'; o.scale = (1, 1, 1); o.rotation_quaternion = (1, 0, 0, 0); p0 = PIV[o]
        for k in range(round((I1-I0)*LENTO)+1):
            d, e, z = fun((I0+k/LENTO)/FPS-ev); o.location = p0+d; o.rotation_quaternion = e.to_quaternion(); o.scale = (z,)*3
            for c in ("location", "rotation_quaternion", "scale"): o.keyframe_insert(c, frame=FIN+1+k)
    c2 = bpy.data.cameras.new("c2"); c2.lens = 44; c2.clip_start = .01; cam2 = bpy.data.objects.new("c2", c2); sc.collection.objects.link(cam2); t = Q+Vector((.01, -.03, .035)); cam2.location = t+Vector((.42, -.30, .10)); cam2.rotation_euler = (t-cam2.location).to_track_quat('-Z', 'Y').to_euler()
    luz(Q+Vector((.5, -.5, .7)), 9, .4, Q); luz(Q+Vector((-.5, .3, .5)), 6, .4, Q)
    sc.timeline_markers.new("a", frame=0).camera = cam; sc.timeline_markers.new("b", frame=FIN+1).camera = cam2; FIN += round((I1-I0)*LENTO)
    sc.frame_start, sc.frame_end = 0, FIN; r.image_settings.media_type = 'VIDEO'; r.image_settings.file_format = 'FFMPEG'; r.ffmpeg.format = 'MPEG4'; r.ffmpeg.codec = 'H264'; r.ffmpeg.constant_rate_factor = 'HIGH'
    r.filepath = os.path.join(OUT, "granada_muestra.mp4"); bpy.ops.render.render(animation=True)
