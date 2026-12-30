"""Renders: blender -b soldado_women.blend --python renders.py -- [--draft] [vista ...]"""
import bpy, sys, os
from math import radians, sin, cos
from mathutils import Vector
OUT = os.path.dirname(os.path.abspath(__file__)); A = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
DRAFT = "--draft" in A; SOLO = [a for a in A if a[0] != "-"]
scene = bpy.context.scene; cam = scene.camera
col, studio, root = bpy.data.collections["Soldado_women"], bpy.data.collections["Estudio"], bpy.data.objects["Soldado_women_rig"]
r = scene.render; r.engine = 'CYCLES'; scene.cycles.samples = 32 if DRAFT else 96; scene.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try: pr.compute_device_type = t
        except TypeError: continue
        pr.get_devices()
        if any(d.type == t for d in pr.devices):
            for d in pr.devices: d.use = True
            scene.cycles.device = 'GPU'; print("GPU", t); break
except Exception as e: print("CPU", e)
scene.view_settings.view_transform = 'AgX'
rd = os.path.join(OUT, "renders"); os.makedirs(rd, exist_ok=True)
def shot(nm, ang, tgt, dist, W, H, up=.25, lens=85):
    if SOLO and nm not in SOLO: return
    a = radians(ang); t = Vector(tgt); cam.data.lens = lens
    cam.location = t+Vector((sin(a)*dist, -cos(a)*dist, up)); cam.rotation_euler = (t-cam.location).to_track_quat('-Z', 'Y').to_euler()
    r.resolution_x, r.resolution_y = W, H; r.filepath = os.path.join(rd, nm+".png"); bpy.ops.render.render(write_still=True)
k = .6 if DRAFT else 1
rz = lambda a: setattr(root, "rotation_euler", (0, 0, radians(a)))     # gira el personaje, no las luces
for nm, a in (("frente", 0), ("tres_cuartos_izq", 35), ("tres_cuartos_der", -35), ("lado", -90), ("espalda", 180), ("espalda_34", 145)):
    rz(a); shot(nm, 0, (0, 0, .88), 5.6, int(1000*k), int(1500*k))
rz(22); shot("retrato", 0, (0, -.03, 1.62), 1.75, int(1200*k), int(1200*k), .0, 110)
rz(0); shot("cara", 0, (0, -.05, 1.60), 1.3, int(1100*k), int(1100*k), .0, 110)
rz(-150); shot("coleta", 0, (0, 0, 1.58), 2.2, int(1100*k), int(1100*k), .1)
rz(-12); shot("torso", 0, (0, 0, 1.22), 2.7, int(1200*k), int(1200*k), .1)
rz(160); shot("mochila", 0, (0, 0, 1.25), 2.8, int(1200*k), int(1200*k), .1)
rz(25); shot("piernas", 0, (0, 0, .42), 2.9, int(1200*k), int(1200*k), .3)
rz(0)
inst = []
for x, a in ((-1.05, 145), (1.05, -145)):
    e = bpy.data.objects.new("Vista", None); e.instance_type = 'COLLECTION'; e.instance_collection = col
    e.location = (x, 0, 0); e.rotation_euler = (0, 0, radians(a)); studio.objects.link(e); inst.append(e)
shot("lamina", 0, (0, 0, .90), 8.2, int(2400*k), int(1500*k), .15, 85)
for e in inst: bpy.data.objects.remove(e)
print("RENDERS FIN")
