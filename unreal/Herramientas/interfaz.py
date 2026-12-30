"""Importa las miniaturas de los mapas (Fuentes/Interfaz) a /Game/Interfaz."""
import unreal, os, glob
ts = []
for f in glob.glob(os.path.join(unreal.SystemLibrary.get_project_directory(), "Fuentes", "Interfaz", "*.png")):
    t = unreal.AssetImportTask(); [t.set_editor_property(k, v) for k, v in (("filename", f), ("destination_path", "/Game/Interfaz"), ("automated", True), ("replace_existing", True), ("save", True))]; ts.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(ts)
for p in unreal.EditorAssetLibrary.list_assets("/Game/Interfaz"): a = unreal.EditorAssetLibrary.load_asset(p); a.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI); a.set_editor_property("never_stream", True); unreal.EditorAssetLibrary.save_loaded_asset(a, False)
unreal.log_warning("GG INTERFAZ %d" % len(ts))
