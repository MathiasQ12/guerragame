"""Animaciones de la granada, sincronizadas con los clips "lanzar_granada" y "pistola_lanzar_granada" de los soldados.
Se ejecuta despues de exportar.py; no modifica granada.blend, granada.glb ni los personajes:
blender -b --factory-startup --python animar.py   -> granada_animada.glb, granada_animada.blend y animaciones.json
Clips: lanzar (1.9 s, empieza a la vez que el del soldado), quitar_anilla y soltar_palanca (sueltos).
La trayectoria no va en el clip: el juego cuelga la granada de hand_l en "coger" y la lanza con su fisica en "soltar"."""
import bpy, os, sys, json, struct
from math import radians, sin, pi
from mathutils import Vector, Matrix, Quaternion, Euler
AQUI = os.path.dirname(os.path.abspath(__file__)); PERS = os.path.normpath(os.path.join(AQUI, "..", "..", "personajes")); FPS = 30
sys.path.insert(0, PERS); sys.dont_write_bytecode = True
from animaciones import curva, marco, CLIPS as SOLD
EV = SOLD["lanzar_granada"]["eventos"]; T_ANILLA = .43; T_PALANCA = EV["soltar"]
# ---------------------------------------------------------------- agarre en la mano izquierda
def agarre(rig):
    """Matriz de la granada respecto al hueso hand_l: eje a lo ancho de la palma, cuello hacia el pulgar, palanca en la horquilla del pulgar, anilla hacia fuera."""
    B = rig.data.bones; h = lambda n: B[n].head_local; f = (h("middle_01_l")-h("hand_l")).normalized(); F = marco(f, f.cross(h("index_01_l")-h("pinky_01_l"))); f, n, l = F.col
    R = Matrix((n, f, -l)).transposed() @ Matrix.Rotation(radians(GIRO), 3, 'Z')
    return B["hand_l"].matrix_local.inverted() @ (Matrix.Translation(h("hand_l")+f*AG[0]+n*AG[1]-l*AG[2]) @ R.to_4x4())
AG = (.088, .050, .004); GIRO = 0           # a lo largo de los dedos, separacion de la palma, hacia el pulgar (m)
# ---------------------------------------------------------------- movimiento de las piezas: (posicion, giro, escala) respecto al reposo; u = segundos desde el evento
def anilla(u):                              # tiron, el pasador sale (22 mm) y la anilla se aleja dando vueltas
    c = lambda *k: curva(k, u); s = c((.20, 1), (.29, 0))
    return Vector((c((0, 0), (.05, .003), (.12, .026), (.40, .22)), c((.12, 0), (.40, .03)), c((.12, 0), (.40, -.09)))), Euler((radians(c((-.06, 0), (0, 14), (.06, -8), (.12, 0), (.40, 160))), radians(c((.10, 0), (.40, -230))), 0)), max(s, .001)
def palanca(u):                             # salta sobre su borde trasero y sale despedida
    c = lambda *k: curva(k, u); s = c((.42, 1), (.50, 0))
    return Vector((c((.10, 0), (.50, .05)), c((.07, 0), (.50, -.38)), c((.07, 0), (.25, .10), (.50, .04)))), Euler((radians(c((0, 0), (.10, -80), (.50, -420))), 0, radians(c((.10, 0), (.50, 50))))), max(s, .001)
CLIPS = {"lanzar": (SOLD["lanzar_granada"]["n"]/FPS, T_ANILLA, T_PALANCA, {"coger": EV["coger"], "anilla": T_ANILLA, "soltar": T_PALANCA}),
         "quitar_anilla": (.5, .07, 9, {"anilla": .07}), "soltar_palanca": (.5, -9, 0, {"palanca": 0})}
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = FPS
    bpy.ops.import_scene.gltf(filepath=os.path.join(AQUI, "granada.glb")); O = bpy.data.objects; datos = {}
    for o in (O["anilla"], O["palanca"]):
        fun = {"anilla": anilla, "palanca": palanca}[o.name]; o.rotation_mode = 'QUATERNION'; p0 = o.location.copy(); q0 = o.rotation_quaternion.copy(); ad = o.animation_data_create(); i0 = 0 if o.name == "anilla" else 1
        for nom, (dur, ta, tp, ev) in CLIPS.items():
            n = round(dur*FPS); a = bpy.data.actions.new(nom+"_"+o.name); ad.action = a; ant = q0
            for i in range(n+1):
                d, e, s = fun(i/FPS-(ta, tp)[i0]); q = e.to_quaternion() @ q0
                if q.dot(ant) < 0: q.negate()
                ant = q.copy(); o.location = p0+d; o.rotation_quaternion = q; o.scale = (s,)*3
                for c in ("location", "rotation_quaternion", "scale"): o.keyframe_insert(c, frame=i)
            for f in a.layers[0].strips[0].channelbags[0].fcurves:
                for k in f.keyframe_points: k.interpolation = 'LINEAR'
            ad.action = None; t = ad.nla_tracks.new(); t.name = nom; st = t.strips.new(nom, 0, a); st.extrapolation = 'NOTHING'; t.mute = nom != "lanzar"
            datos[nom] = dict(duracion=round(n/FPS, 3), bucle=False, eventos_s=ev)
        o.location, o.rotation_quaternion, o.scale = p0, q0, (1, 1, 1)
    sc.frame_start, sc.frame_end = 0, round(CLIPS["lanzar"][0]*FPS); sc.frame_set(0)
    bpy.ops.object.select_all(action='DESELECT')
    for n in ("granada", "cuerpo", "palanca", "anilla"): O[n].select_set(True)
    ruta = os.path.join(AQUI, "granada_animada")
    for o in (O["anilla"], O["palanca"]):
        for t in o.animation_data.nla_tracks: t.mute = False
    bpy.ops.export_scene.gltf(filepath=ruta+".glb", export_format='GLB', use_selection=True, export_image_format='AUTO', export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True, export_frame_range=False, export_optimize_animation_keep_anim_object=True)
    for o in (O["anilla"], O["palanca"]):
        for t in o.animation_data.nla_tracks: t.mute = t.name != "lanzar"
    bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=ruta+".blend", compress=True)
    # posicion de la granada como hija del nodo hand_l en glTF (Y arriba)
    C = Matrix.Rotation(radians(-90), 4, 'X'); ag = {}
    for p in ("soldado", "soldado_women"):
        with bpy.data.libraries.load(os.path.join(PERS, p, p+"_animado.blend")) as (a, b): b.objects = [x for x in a.objects if x.endswith("rig")]
        rig = next(o for o in b.objects if o and o.type == 'ARMATURE'); L = agarre(rig) @ C.inverted(); t, q, _ = L.decompose()
        ag[p] = dict(nodo="hand_l", posicion=[round(x, 5) for x in t], cuaternion_xyzw=[round(x, 5) for x in (q.x, q.y, q.z, q.w)])
    with open(os.path.join(AQUI, "animaciones.json"), "w", encoding="utf8") as f: json.dump(dict(clips=datos, agarre=ag), f, indent=1, ensure_ascii=False)
    print("ANIMADA", datos, ag)
if __name__ == "__main__": main()
