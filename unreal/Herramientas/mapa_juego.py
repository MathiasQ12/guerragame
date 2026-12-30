"""Crea sonidos, materiales y /Game/Mapas/Juego (campo de practicas). Despues de importar.py y de compilar."""
import unreal, os
EAL = unreal.EditorAssetLibrary; L = EAL.load_asset; ML = unreal.MaterialEditingLibrary; V = unreal.Vector; AT = unreal.AssetToolsHelpers.get_asset_tools()
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(["/Engine/BasicShapes", "/Game"], True)
# ---------------------------------------------------------------- sonidos
D = os.path.join(unreal.SystemLibrary.get_project_directory(), "Fuentes", "Sonidos"); ts = []
for f in os.listdir(D):
    t = unreal.AssetImportTask(); t.set_editor_property("filename", os.path.join(D, f)); t.set_editor_property("destination_path", "/Game/Sonidos"); t.set_editor_property("automated", True); t.set_editor_property("replace_existing", True); t.set_editor_property("save", True); ts.append(t)
AT.import_asset_tasks(ts)
# ---------------------------------------------------------------- materiales
def material(ruta, f):
    if EAL.does_asset_exist(ruta): EAL.delete_asset(ruta)
    d, n = ruta.rsplit("/", 1); m = AT.create_asset(n, d, unreal.Material, unreal.MaterialFactoryNew()); f(m, lambda c, x, y: ML.create_material_expression(m, c, x, y)); ML.recompile_material(m); EAL.save_asset(ruta); return m
P = unreal.MaterialProperty
def efecto(m, N):
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    c = N(unreal.MaterialExpressionVectorParameter, -600, 0); c.set_editor_property("parameter_name", "Color"); c.set_editor_property("default_value", unreal.LinearColor(1, 1, 1, 1)); ML.connect_material_property(c, "", P.MP_EMISSIVE_COLOR)
    o = N(unreal.MaterialExpressionScalarParameter, -600, 250); o.set_editor_property("parameter_name", "Opacidad"); o.set_editor_property("default_value", 1.0)
    h = N(unreal.MaterialExpressionCustom, -350, 250); h.set_editor_property("code", "return O*pow(saturate(dot(N, V)), 2.2);"); h.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1); e = []
    for n in ("O", "N", "V"): i = unreal.CustomInput(); i.set_editor_property("input_name", n); e.append(i)
    h.set_editor_property("inputs", e); a = N(unreal.MaterialExpressionPixelNormalWS, -600, 400); b = N(unreal.MaterialExpressionCameraVectorWS, -600, 520)
    for x, n in ((o, "O"), (a, "N"), (b, "V")): ML.connect_material_expressions(x, "", h, n)
    ML.connect_material_property(h, "", P.MP_OPACITY)
material("/Game/Efectos/M_Efecto", efecto)
SU, MU, CA = (L("/Game/Entorno/MI_"+n) for n in ("Asfalto", "Hormigon", "Madera"))      # de materiales.py
# ---------------------------------------------------------------- mapa
W = unreal.EditorLoadingAndSavingUtils.new_blank_map(False); EA = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); CUBO = L("/Engine/BasicShapes/Cube")
def pon(c, n, p, yaw=0, pitch=0): a = EA.spawn_actor_from_class(c, V(*p), unreal.Rotator(0, pitch, yaw)); a.set_actor_label(n); return a
def bloque(n, p, t, m, yaw=0, pitch=0, fis=0):   # p = centro de la base; t = medidas (cm)
    a = pon(unreal.StaticMeshActor, n, (p[0], p[1], p[2]+t[2]/2), yaw, pitch); a.set_actor_scale3d(V(*[x/100 for x in t])); c = a.static_mesh_component; c.set_static_mesh(CUBO); c.set_material(0, m)
    if fis: c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_collision_profile_name("PhysicsActor"); c.set_simulate_physics(True); c.set_mass_override_in_kg("None", fis, True)
    return a
bloque("Suelo", (0, 0, -100), (7000, 5000, 100), SU)
for n, p, t in (("N", (3500, 0, 0), (50, 5050, 350)), ("S", (-3500, 0, 0), (50, 5050, 350)), ("E", (0, 2500, 0), (7050, 50, 350)), ("O", (0, -2500, 0), (7050, 50, 350))): bloque("Muro_"+n, p, t, MU)
for i, (x, y, l, h, yaw) in enumerate(((-900, 750, 400, 110, 90), (-400, -900, 350, 110, 70), (350, 650, 420, 120, 90), (900, -250, 300, 230, 90), (1500, 850, 500, 230, 60), (1500, -1100, 450, 120, 100), (2300, 200, 420, 110, 90))): bloque(f"Cobertura_{i+1}", (x, y, 0), (l, 45, h), MU, yaw)
bloque("Plataforma", (2700, -1700, 0), (1100, 1000, 180), MU); r = bloque("Rampa", (1850, -1700, -28), (760, 500, 30), MU, 0, 14.5); r.set_actor_location(V(1840, -1700, 75), False, False)
for i, (x, y, z) in enumerate(((-250, 330, 0), (-160, 330, 0), (-205, 330, 80), (650, -650, 0), (740, -650, 0), (690, -650, 80), (690, -560, 0), (1250, 250, 0), (1250, 340, 0), (2000, 1200, 0), (2090, 1200, 0), (2045, 1200, 80))): bloque(f"Caja_{i+1}", (x, y, z+.5), (75, 75, 75), CA, 7*i % 20, 0, 18)
for i, (x, y, z, yaw) in enumerate(((150, 0, 0, 180), (350, -220, 0, 170), (420, 180, 0, 190), (1100, 500, 0, 200), (1650, -500, 0, 170), (2050, 700, 0, 190), (2700, -1600, 180, 150), (2700, 900, 0, 200))):
    a = pon(unreal.GGSoldado, f"Blanco_{i+1}", (x, y, z+93), yaw); a.set_editor_property("bMujer", i % 2 == 1)
pon(unreal.PlayerStart, "Inicio", (-2400, 0, 95))
s = pon(unreal.DirectionalLight, "Sol", (0, 0, 900), 40, -38); s.light_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE); s.light_component.set_editor_property("intensity", 7); s.light_component.set_editor_property("atmosphere_sun_light", True)
pon(unreal.SkyAtmosphere, "Atmosfera", (0, 0, 0)); pon(unreal.ExponentialHeightFog, "Niebla", (0, 0, -100)); k = pon(unreal.SkyLight, "Cielo", (0, 0, 500)).light_component; k.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE); k.set_editor_property("real_time_capture", True); k.set_editor_property("intensity", 1.6)
W.get_world_settings().set_editor_property("default_game_mode", unreal.GGModo)
unreal.log_warning("GG MAPA %s actores %d sonidos %s" % (unreal.EditorLoadingAndSavingUtils.save_map(W, "/Game/Mapas/Juego"), len(EA.get_all_level_actors()), EAL.list_assets("/Game/Sonidos")))
