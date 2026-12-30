"""Importa Fuentes/Texturas y crea /Game/Entorno/M_Base y sus variantes MI_*. Despues de bajar_texturas.py."""
import unreal, os, glob
EAL = unreal.EditorAssetLibrary; ML = unreal.MaterialEditingLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); LC = unreal.LinearColor; P = unreal.MaterialProperty
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(["/Game", "/Engine/EngineMaterials"], True)
D = os.path.join(unreal.SystemLibrary.get_project_directory(), "Fuentes", "Texturas"); ts = []
for f in sorted(glob.glob(D+"/*.jpg")):
    n = "T_"+os.path.basename(f)[:-4]
    if EAL.does_asset_exist("/Game/Entorno/Texturas/"+n): continue
    t = unreal.AssetImportTask(); [t.set_editor_property(k, v) for k, v in (("filename", f), ("destination_path", "/Game/Entorno/Texturas"), ("destination_name", n), ("automated", True), ("replace_existing", True), ("save", False))]; ts.append(t)
AT.import_asset_tasks(ts)
for p in EAL.list_assets("/Game/Entorno/Texturas"):
    t = EAL.load_asset(p); n = t.get_name()
    if n.endswith("_normal"): t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP); t.set_editor_property("srgb", False); t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP)
    elif n.endswith("_arm"): t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS); t.set_editor_property("srgb", False)
    EAL.save_loaded_asset(t, False)
T = lambda n, s: EAL.load_asset(f"/Game/Entorno/Texturas/T_{n}_{s}")
# ---- material base: la textura se proyecta segun la cara, en centimetros reales, asi no se estira al escalar
R = "/Game/Entorno/M_Base"
if EAL.does_asset_exist(R): m = EAL.load_asset(R); ML.delete_all_material_expressions(m)
else: m = AT.create_asset("M_Base", "/Game/Entorno", unreal.Material, unreal.MaterialFactoryNew())
N = lambda c, x, y: ML.create_material_expression(m, c, x, y)
def par(n, v, y):
    e = N(unreal.MaterialExpressionScalarParameter, -1200, y); e.set_editor_property("parameter_name", n); e.set_editor_property("default_value", v); return e
def tex(n, s, y, tipo):
    e = N(unreal.MaterialExpressionTextureObjectParameter, -1200, y); e.set_editor_property("parameter_name", n); e.set_editor_property("texture", T("red_brick_03", s)); e.set_editor_property("sampler_type", tipo); return e
def eje(v, y):
    c = N(unreal.MaterialExpressionConstant3Vector, -1400, y); c.set_editor_property("constant", LC(*v, 0)); t = N(unreal.MaterialExpressionTransform, -1200, y); t.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL); t.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD); ML.connect_material_expressions(c, "", t, ""); return t
S = unreal.MaterialSamplerType; ST = unreal.MaterialSamplerType
E = {"TC": tex("Color", "color", 0, ST.SAMPLERTYPE_COLOR), "TN": tex("Normal", "normal", 200, ST.SAMPLERTYPE_NORMAL), "TA": tex("ARM", "arm", 400, ST.SAMPLERTYPE_MASKS), "Esc": par("Escala", 200, 600), "Macro": par("Macro", .3, 680), "Nieve": par("Nieve", 0, 760), "RugM": par("Rugosidad", 1, 840),
    "W": N(unreal.MaterialExpressionWorldPosition, -1200, 1000), "O": N(unreal.MaterialExpressionObjectPositionWS, -1200, 1080), "VN": N(unreal.MaterialExpressionVertexNormalWS, -1200, 1160), "EX": eje((1, 0, 0), 1240), "EY": eje((0, 1, 0), 1340), "EZ": eje((0, 0, 1), 1440)}
ti = N(unreal.MaterialExpressionVectorParameter, -1200, 1540); ti.set_editor_property("parameter_name", "Tinte"); ti.set_editor_property("default_value", LC(1, 1, 1, 1)); E["Tinte"] = ti
UV = """float3 X=normalize(EX), Y=normalize(EY), Z=normalize(EZ); float3 d=W-O; float3 p=float3(dot(d,X),dot(d,Y),dot(d,Z))/Esc; float3 n=float3(dot(VN,X),dot(VN,Y),dot(VN,Z)); float3 a=abs(n), gx=ddx(p), gy=ddy(p);
float2 uv, ux, uy; float3 tt, bb; if (a.z>=a.x && a.z>=a.y) { uv=p.xy; ux=gx.xy; uy=gy.xy; tt=X; bb=Y; } else if (a.x>a.y) { uv=float2(p.y,-p.z); ux=float2(gx.y,-gx.z); uy=float2(gy.y,-gy.z); tt=Y; bb=-Z; } else { uv=float2(p.x,-p.z); ux=float2(gx.x,-gx.z); uy=float2(gy.x,-gy.z); tt=X; bb=-Z; }
float sn=Nieve*smoothstep(.55,.8,VN.z);
"""
def nodo(cod, tipo, usa, y):
    c = N(unreal.MaterialExpressionCustom, -600, y); c.set_editor_property("output_type", tipo); L = []
    for k in usa: i = unreal.CustomInput(); i.set_editor_property("input_name", k); L.append(i)
    c.set_editor_property("inputs", L); c.set_editor_property("code", UV+cod); [ML.connect_material_expressions(E[k], "", c, k) for k in usa]; return c
B = ["W", "O", "VN", "EX", "EY", "EZ", "Esc", "Nieve"]; F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT3
c = nodo("float3 c=Texture2DSampleGrad(TC,TCSampler,uv,ux,uy).rgb; float3 g=Texture2DSampleGrad(TC,TCSampler,uv*.173+.37,ux*.173,uy*.173).rgb; c=lerp(c,g*.5+c*g/max(dot(g,.333),.02)*.5,Macro)*Tinte.rgb; return lerp(c,float3(.78,.81,.86),sn);", F3, B+["TC", "Macro", "Tinte"], 0)
a = nodo("float3 r=Texture2DSampleGrad(TA,TASampler,uv,ux,uy).rgb; r.g=saturate(r.g*RugM); return lerp(r,float3(1,.75,0),sn);", F3, B+["TA", "RugM"], 300)
n = nodo("float3 q=UnpackNormalMap(Texture2DSampleGrad(TN,TNSampler,uv,ux,uy)).xyz; q.xy*=1-.7*sn; return normalize(tt*q.x+bb*q.y+VN*q.z);", F3, B+["TN"], 600)
m.set_editor_property("tangent_space_normal", False); ML.connect_material_property(c, "", P.MP_BASE_COLOR); ML.connect_material_property(n, "", P.MP_NORMAL)
for k, (ch, pr) in enumerate((("r", P.MP_AMBIENT_OCCLUSION), ("g", P.MP_ROUGHNESS), ("b", P.MP_METALLIC))):
    q = N(unreal.MaterialExpressionComponentMask, -300, 300+k*80); [q.set_editor_property(z, z == ch) for z in "rgba"]; ML.connect_material_expressions(a, "", q, ""); ML.connect_material_property(q, "", pr)
ML.recompile_material(m); EAL.save_loaded_asset(m, False)
def mi(nom, t, esc=200, tinte=(1, 1, 1), macro=.3, nieve=0, rug=1):
    r = "/Game/Entorno/MI_"+nom; i = EAL.load_asset(r) if EAL.does_asset_exist(r) else AT.create_asset("MI_"+nom, "/Game/Entorno", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    ML.set_material_instance_parent(i, m); [ML.set_material_instance_texture_parameter_value(i, k, T(t, s)) for k, s in (("Color", "color"), ("Normal", "normal"), ("ARM", "arm"))]
    [ML.set_material_instance_scalar_parameter_value(i, k, v) for k, v in (("Escala", esc), ("Macro", macro), ("Nieve", nieve), ("Rugosidad", rug))]; ML.set_material_instance_vector_parameter_value(i, "Tinte", LC(*tinte, 1)); ML.update_material_instance(i); EAL.save_loaded_asset(i, False)
mi("Arena", "gravelly_sand", 330, (1.15, 1.05, .9), .45); mi("Adobe", "cracked_concrete_wall", 480, (.86, .66, .46), .35); mi("Piedra", "sandstone_blocks_05", 260); mi("Yeso", "cracked_concrete_wall", 300, macro=.2); mi("Asfalto", "asphalt_02", 420, macro=.4); mi("Ladrillo", "red_brick_03", 170); mi("LadrilloGris", "red_brick_03", 170, (.75, .85, .95))
mi("Hormigon", "concrete_floor_worn_001", 300, (1.5, 1.47, 1.4), .3); mi("HormigonNieve", "concrete_floor_worn_001", 300, (1.4, 1.42, 1.45), .3, 1); mi("Acera", "concrete_pavement_02", 300); mi("Nieve", "snow_02", 450, (1.25, 1.27, 1.32), .4); mi("Madera", "wood_planks_grey", 110, (1.9, 1.5, 1.1), .1); mi("MaderaNieve", "wood_planks_grey", 110, (1.7, 1.45, 1.15), .1, 1)
mi("Chapa", "corrugated_iron", 250, (.62, .64, .66)); mi("ChapaNieve", "corrugated_iron", 250, (.6, .65, .7), .3, 1); mi("Metal", "metal_plate", 120); mi("Roca", "rock_face_03", 700); mi("RocaNieve", "rock_face_03", 900, (.75, .8, .9), .3, 1); mi("RocaLejos", "rock_face_03", 5200, (1.1, 1, .85), .5); mi("RocaNieveLejos", "rock_face_03", 5200, (.75, .8, .92), .5, 1.0); mi("Saco", "hessian_230", 45, (.9, .85, .72), .1); mi("Tela", "hessian_230", 60, (.75, .32, .2), .1); mi("Pino", "coast_sand_rocks_02", 160, (.35, .6, .35), .1, .75)
for k, t in (("Verde", (.8, .75, .75)), ("Rojo", (3.2, .33, .5)), ("Azul", (.45, .5, 2.6)), ("Oxido", (2.6, .62, .6))): mi("Cont"+k, "container_side", 244, t, .15); mi("Cont"+k+"Nieve", "container_side", 244, t, .15, 1)
for k, t in (("Barril", (.5, .75, 2.2)), ("Coche", (.8, .8, .82)), ("CocheRojo", (1.3, .32, .25)), ("Negro", (.06, .06, .06))): mi(k, "concrete_floor_worn_001", 200, t, .3, rug=.6)
unreal.log_warning("GG MATERIALES %d texturas nuevas %d" % (len(ts), len(EAL.list_assets("/Game/Entorno"))))
