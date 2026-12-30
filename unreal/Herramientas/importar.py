"""Importa ../Fuentes/*.glb al proyecto (se puede repetir: rehace las carpetas de contenido importado):
UnrealEditor-Cmd.exe Guerragame.uproject -run=pythonscript -script=Herramientas/importar.py -nullrhi -unattended"""
import unreal, os, json
P = unreal.SystemLibrary.get_project_directory(); F = os.path.join(P, "Fuentes"); RAIZ = os.path.normpath(os.path.join(P, "..")); EAL = unreal.EditorAssetLibrary
log = lambda *a: unreal.log_warning("GG "+" ".join(str(x) for x in a))
TODO = {"SK_Soldado": "/Game/Personajes/Soldado", "SK_SoldadoWomen": "/Game/Personajes/SoldadoWomen", "SK_Pistola": "/Game/Armas/Pistola", "SK_Granada": "/Game/Armas/Granada", "SM_Pistola": "/Game/Armas/Pistola", "SM_Granada": "/Game/Armas/Granada"}
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(["/Interchange", "/InterchangeAssets", "/Game"], True)
MAN = unreal.InterchangeManager.get_interchange_manager_scripted()
def importa(nom, dest):
    tmp = "/Game/_tmp/"+nom; pipes = []
    for i, d in enumerate(("DefaultGLTFAssetsPipeline", "DefaultGLTFPipeline")):
        p = EAL.duplicate_asset("/Interchange/Pipelines/"+d, f"/Game/_tmp/P_{nom}_{i}"); pipes.append(p)
    g = pipes[0]; sk = nom.startswith("SK"); g.set_editor_property("use_source_name_for_asset", True)
    g.common_meshes_properties.set_editor_property("recompute_normals", False); g.common_meshes_properties.set_editor_property("recompute_tangents", True)
    g.mesh_pipeline.set_editor_property("import_static_meshes", not sk); g.mesh_pipeline.set_editor_property("import_skeletal_meshes", sk); g.mesh_pipeline.set_editor_property("build_nanite", False)
    g.mesh_pipeline.set_editor_property("create_physics_asset", nom.startswith("SK_Soldado")); g.animation_pipeline.set_editor_property("import_animations", sk)
    par = unreal.ImportAssetParameters(); par.set_editor_property("is_automated", True); par.set_editor_property("replace_existing", True)
    par.set_editor_property("override_pipelines", [unreal.SoftObjectPath(p.get_path_name()) for p in pipes])
    ok = MAN.import_asset(tmp, unreal.InterchangeManager.create_source_data(os.path.join(F, nom+".glb")), par); log("IMPORTADO", nom, ok)
    A = [(p, EAL.load_asset(p)) for p in EAL.list_assets(tmp, True, False)]; esq = nom[3:]
    # la version SM_ reutiliza el material de la SK_
    if not sk:
        m = next(o for _, o in A if isinstance(o, unreal.StaticMesh)); mi = next(EAL.load_asset(p) for p in EAL.list_assets(dest+"/Materiales") if "MI_" in p)
        for i in range(len(m.static_materials)): m.set_material(i, mi)
        EAL.rename_asset(m.get_path_name(), f"{dest}/{nom}"); return
    for p, o in A:
        n = o.get_name(); c = type(o).__name__
        d = {"SkeletalMesh": f"{dest}/{nom}", "Skeleton": f"{dest}/SKEL_{esq}", "PhysicsAsset": f"{dest}/PHYS_{esq}", "AnimSequence": f"{dest}/Animaciones/A_{n}", "Texture2D": f"{dest}/Texturas/T_{n}"}.get(c)
        if d is None: d = f"{dest}/Materiales/MI_{n}" if isinstance(o, unreal.MaterialInterface) else f"{dest}/{n}"
        log("  ", c, n, "->", d, EAL.rename_asset(o.get_path_name(), d))
for d in ("/Game/_tmp", *sorted(set(TODO.values()))):
    if EAL.does_directory_exist(d): EAL.delete_directory(d)
for n, d in TODO.items(): importa(n, d)
EAL.save_directory("/Game/Personajes", False, True); EAL.save_directory("/Game/Armas", False, True); EAL.delete_directory("/Game/_tmp")
# ---------------------------------------------------------------- comprobacion
J = {"SK_Soldado": "personajes/soldado", "SK_SoldadoWomen": "personajes/soldado_women", "SK_Granada": "armas/granada"}
for n, d in TODO.items():
    m = EAL.load_asset(f"{d}/{n}")
    if not m: log("FALTA", n); continue
    b = m.get_bounds(); e = b.box_extent; mats = [x.material_interface.get_name() if x.material_interface else None for x in (m.materials if n[:2] == "SK" else m.static_materials)]
    log("MALLA", n, "cm %.1f x %.1f x %.1f" % (e.x*2, e.y*2, e.z*2), "base z %.1f" % (b.origin.z-e.z), mats)
    if n in J:
        r = json.load(open(os.path.join(RAIZ, J[n], "animaciones.json"), encoding="utf8")); r = r.get("clips", r); mal = []
        for k, v in r.items():
            a = EAL.load_asset(f"{d}/Animaciones/A_{k}") if EAL.does_asset_exist(f"{d}/Animaciones/A_{k}") else None
            if not a or abs(a.get_play_length()-v["duracion"]) > .02: mal.append((k, a and round(a.get_play_length(), 3), v["duracion"]))
        log("CLIPS", n, len(r), "esperados; con problemas:", mal)
log("FIN", [p for p in EAL.list_assets("/Game", True) if "Animaciones" not in p])
