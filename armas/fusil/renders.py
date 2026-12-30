"""blender -b fusil.blend --python renders.py -- [--draft] [vista ...]"""
import bpy, sys, os
from math import radians, sin, cos
from mathutils import Vector
OUT = os.path.dirname(os.path.abspath(__file__)); A = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []; D = "--draft" in A; S = [a for a in A if a[0] != "-"]; SC = "--sin-cargador" in A
sc = bpy.context.scene; cam = sc.camera; r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = 48 if D else 160; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
pr = bpy.context.preferences.addons['cycles'].preferences
for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
    try: pr.compute_device_type = t
    except TypeError: continue
    pr.get_devices()
    if any(d.type == t for d in pr.devices):
        for d in pr.devices: d.use = True
        sc.cycles.device = 'GPU'; break
if SC:
    for o in bpy.data.objects: o.hide_render = o.hide_render or o.name.startswith("Cargador")
#        vista: azimut (0 = lado izquierdo, 180 = derecho), elevacion, distancia, objetivo
for n, (az, el, d, t) in {"referencia": (218, 40, 1.42, (0, -.36, .02)), "lado_derecho": (180, 2, 2.05, (0, -.265, .02)), "lado_izquierdo": (0, 2, 2.05, (0, -.265, .02)), "frente_34": (-128, 16, 1.6, (0, -.28, .03)), "atras_34": (140, 20, 1.75, (0, -.22, .03)), "detalle": (196, 14, .80, (0, -.05, .035)), "detalle_boca": (212, 16, .80, (0, -.62, .065))}.items():
    if S and n not in S: continue
    a, e = radians(az), radians(el); t = Vector(t); cam.data.lens = 105 if 'detalle' in n else 58; cam.location = t+Vector((cos(a)*cos(e), sin(a)*cos(e), sin(e)))*d; cam.rotation_euler = (t-cam.location).to_track_quat('-Z', 'Y').to_euler()
    if n == 'referencia': cam.rotation_euler.rotate_axis('Z', radians(26))      # mismo encuadre que la foto
    r.resolution_x, r.resolution_y = ((800, 920) if D else (1400, 1610)) if n == 'referencia' else (1100, 560) if D else (1920, 980); r.filepath = os.path.join(OUT, "renders", n+".png"); bpy.ops.render.render(write_still=True)
