"""Crea /Game/Mapas/Demo: los soldados con clips en marcha y las armas en la mano. Se ejecuta despues de importar.py."""
import unreal
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(["/Engine/BasicShapes", "/Game"], True)
L = unreal.EditorAssetLibrary.load_asset; EA = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); V = unreal.Vector
RUTA = "/Game/Mapas/Demo"; w = unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
def pon(c, n, p=(0, 0, 0), r=(0, 0, 0)):     # r = (roll, pitch, yaw)
    a = EA.spawn_actor_from_class(c, V(*p), unreal.Rotator(*r)); a.set_actor_label(n); return a
def esq(n, malla, clip, p=(0, 0, 0), yaw=0, esc=1, en=None):
    a = pon(unreal.SkeletalMeshActor, n, p, (0, 0, yaw)); c = a.skeletal_mesh_component; c.set_skeletal_mesh_asset(L(malla)); a.set_actor_scale3d(V(esc, esc, esc)); c.set_editor_property("visibility_based_anim_tick_option", unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
    if clip:
        s = L(clip); assert s, clip; c.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE); d = unreal.SingleAnimationPlayData(); d.set_editor_property("anim_to_play", s); d.set_editor_property("saved_looping", True); d.set_editor_property("saved_playing", True); d.set_editor_property("saved_play_rate", 1.0); c.set_editor_property("animation_data", d)
    if en: R = unreal.AttachmentRule; assert en[0].skeletal_mesh_component.does_socket_exist(en[1]), en[1]; a.attach_to_actor(en[0], en[1], R.SNAP_TO_TARGET, R.SNAP_TO_TARGET, R.KEEP_WORLD, False)
    return a
S, M, PI, GR = "/Game/Personajes/Soldado", "/Game/Personajes/SoldadoWomen", "/Game/Armas/Pistola", "/Game/Armas/Granada"
for i, (d, m, clip, g) in enumerate(((S, "SK_Soldado", "pistola_apuntar", 0), (M, "SK_SoldadoWomen", "pistola_caminar", 0), (S, "SK_Soldado", "pistola_lanzar_granada", 1), (M, "SK_SoldadoWomen", "pistola_reposo", 0))):
    a = esq(f"{m[3:]}_{clip}", f"{d}/{m}", f"{d}/Animaciones/A_{clip}", (-225+150*i, 0, 0)); esq(f"Pistola_{i+1}", PI+"/SK_Pistola", None, en=(a, "socket_arma"))
    if g: esq("Granada_en_mano", GR+"/SK_Granada", GR+"/Animaciones/A_lanzar", en=(a, "socket_granada"))
esq("Pistola_x5", PI+"/SK_Pistola", None, (-150, 120, 24), 90, 4); esq("Granada_x5", GR+"/SK_Granada", GR+"/Animaciones/A_lanzar", (150, 120, 15), 90, 4)
f = pon(unreal.StaticMeshActor, "Suelo"); f.static_mesh_component.set_static_mesh(L("/Engine/BasicShapes/Plane")); f.static_mesh_component.set_material(0, L("/Engine/BasicShapes/BasicShapeMaterial")); f.set_actor_scale3d(V(4000, 4000, 1))
s = pon(unreal.DirectionalLight, "Sol", (0, 0, 500), (0, -30, -115)); s.light_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE); s.light_component.set_editor_property("intensity", 7); s.light_component.set_editor_property("atmosphere_sun_light", True)
pon(unreal.SkyAtmosphere, "Atmosfera"); pon(unreal.ExponentialHeightFog, "Niebla"); k = pon(unreal.SkyLight, "Cielo").light_component; k.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE); k.set_editor_property("real_time_capture", True); k.set_editor_property("intensity", 1.5)
c = pon(unreal.CameraActor, "Camara", (0, 480, 125), (0, -3, -90)); c.set_editor_property("auto_activate_for_player", unreal.AutoReceiveInput.PLAYER0); c.camera_component.set_editor_property("field_of_view", 60); c.camera_component.set_editor_property("constrain_aspect_ratio", False)
pon(unreal.PlayerStart, "Inicio", (0, 640, 150), (0, 0, -90))
w.get_world_settings().set_editor_property("default_game_mode", unreal.GameModeBase)      # aqui no hay jugador: solo la camara
unreal.log_warning("GG MAPA %s actores %d" % (unreal.EditorLoadingAndSavingUtils.save_map(w, RUTA), len(EA.get_all_level_actors())))
