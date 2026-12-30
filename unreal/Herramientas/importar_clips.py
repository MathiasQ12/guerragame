"""Reimporta solo algunos clips de los soldados desde ../Fuentes, sin tocar mallas, materiales ni texturas (tras animaciones.py y preparar.py):
GG_CLIPS=correr,pistola_correr ./ue.sh importar_clips.py -nullrhi"""
import unreal, os
EAL = unreal.EditorAssetLibrary; F = os.path.join(unreal.SystemLibrary.get_project_directory(), "Fuentes"); CLIPS = os.environ.get("GG_CLIPS", "correr,pistola_correr").split(",")
log = lambda *a: unreal.log_warning("GG "+" ".join(str(x) for x in a)); TMP = "/Game/_tmp"
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(["/Interchange", "/InterchangeAssets", "/Game"], True)
MAN = unreal.InterchangeManager.get_interchange_manager_scripted()
if EAL.does_directory_exist(TMP): raise SystemExit("ya existe "+TMP)
for nom, dest in (("SK_Soldado", "/Game/Personajes/Soldado"), ("SK_SoldadoWomen", "/Game/Personajes/SoldadoWomen")):
    pipes = [EAL.duplicate_asset("/Interchange/Pipelines/"+d, f"{TMP}/P_{nom}_{i}") for i, d in enumerate(("DefaultGLTFAssetsPipeline", "DefaultGLTFPipeline"))]
    g = pipes[0]; c = g.common_skeletal_meshes_and_animations_properties; esq = EAL.load_asset(f"{dest}/SKEL_{nom[3:]}"); assert esq
    g.set_editor_property("use_source_name_for_asset", True); c.set_editor_property("import_only_animations", True); c.set_editor_property("skeleton", esq); g.animation_pipeline.set_editor_property("import_animations", True)
    par = unreal.ImportAssetParameters(); par.set_editor_property("is_automated", True); par.set_editor_property("replace_existing", True); par.set_editor_property("override_pipelines", [unreal.SoftObjectPath(p.get_path_name()) for p in pipes])
    ok = MAN.import_asset(f"{TMP}/{nom}", unreal.InterchangeManager.create_source_data(os.path.join(F, nom+".glb")), par)
    A = {o.get_name(): o for o in (EAL.load_asset(p) for p in EAL.list_assets(f"{TMP}/{nom}", True, False)) if isinstance(o, unreal.AnimSequence)}; log("IMPORTADO", nom, ok, len(A), "clips")
    for k in CLIPS:
        o = A.get(k)
        if not o or o.get_editor_property("skeleton") != esq: log("PROBLEMA", nom, k, o); continue      # se conserva el clip anterior
        d = f"{dest}/Animaciones/A_{k}"
        if EAL.does_asset_exist(d): EAL.delete_asset(d)
        log("CLIP", d, EAL.rename_asset(o.get_path_name(), d), EAL.save_asset(d, False), "%.3f s" % EAL.load_asset(d).get_play_length())
log("FIN")      # lo temporal no se guarda: desaparece al cerrar (borrarlo aqui cierra Unreal con un error)
