"""Soldado (mujer) de operaciones especiales. Mira hacia -Y, metros, Z arriba.
1) blender -b --factory-startup --python build_soldado_women.py [-- --draft]        -> soldado_women.blend
2) blender -b soldado_women.blend --python renders.py -- [--draft] [vistas]          -> renders/
3) blender -b soldado_women.blend --python exportar.py                               -> soldado_women.glb (malla ligera, texturas horneadas, esqueleto)"""
import bpy, bmesh, sys, os, math, time
from math import sin, cos, pi, exp, radians
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree
OUT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, OUT); sys.dont_write_bytecode = True
DRAFT = "--draft" in sys.argv; T_INI = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene; col = bpy.data.collections.new("Soldado_women"); scene.collection.children.link(col)
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
for f in ("utilidades.py", "build_1_cuerpo.py", "build_2_equipo.py", "build_3_final.py"):
    p = os.path.join(OUT, f)
    if os.path.exists(p): exec(compile(open(p, encoding="utf8").read(), p, 'exec')); print("PARTE %s %.0fs" % (f, time.time()-T_INI), flush=True)
