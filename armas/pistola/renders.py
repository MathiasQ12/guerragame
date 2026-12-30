"""blender -b pistola.blend --python renders.py -- [--draft] [vista ...]"""
import bpy, sys, os
from math import radians, sin, cos
from mathutils import Vector
OUT = os.path.dirname(os.path.abspath(__file__)); A = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []; D = "--draft" in A; S = [a for a in A if a[0] != "-"]
sc = bpy.context.scene; cam = sc.camera; r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = 48 if D else 160; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
pr = bpy.context.preferences.addons['cycles'].preferences
for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
    try: pr.compute_device_type = t
    except TypeError: continue
    pr.get_devices()
    if any(d.type == t for d in pr.devices):
        for d in pr.devices: d.use = True
        sc.cycles.device = 'GPU'; break
#        vista: azimut (0 = lado izquierdo), elevacion, distancia, objetivo
for n, (az, el, d, t) in {"referencia": (-14, 5, .62, (0, -.052, .016)), "lado_derecho": (180, 3, .62, (0, -.052, .016)), "frente_34": (-58, 14, .60, (0, -.045, .018)), "atras_34": (48, 22, .60, (0, -.045, .018)), "detalle": (-24, 12, .34, (0, -.045, .048))}.items():
    if S and n not in S: continue
    a, e = radians(az), radians(el); t = Vector(t); cam.data.lens = 105; cam.location = t+Vector((cos(a)*cos(e), sin(a)*cos(e), sin(e)))*d; cam.rotation_euler = (t-cam.location).to_track_quat('-Z', 'Y').to_euler()
    r.resolution_x, r.resolution_y = (900, 700) if D else (1600, 1240); r.filepath = os.path.join(OUT, "renders", n+".png"); bpy.ops.render.render(write_still=True)
