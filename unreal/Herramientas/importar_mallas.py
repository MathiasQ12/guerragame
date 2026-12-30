"""Importa Fuentes/Mallas/*.obj a /Game/Entorno/Mallas. Despues de mallas.py."""
import unreal, os, glob
EAL = unreal.EditorAssetLibrary; D = os.path.join(unreal.SystemLibrary.get_project_directory(), "Fuentes", "Mallas"); ts = []
for f in sorted(glob.glob(D+"/*.obj")):
    t = unreal.AssetImportTask(); [t.set_editor_property(k, v) for k, v in (("filename", f), ("destination_path", "/Game/Entorno/Mallas"), ("automated", True), ("replace_existing", True), ("save", False))]; ts.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(ts)
for p in EAL.list_assets("/Game/Entorno/Mallas"):
    m = EAL.load_asset(p)
    if not isinstance(m, unreal.StaticMesh): continue
    m.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); EAL.save_loaded_asset(m, False); b = m.get_bounds(); e, o = b.box_extent, b.origin; unreal.log_warning("GG MALLA %s %.0f %.0f %.0f centro %.0f %.0f %.0f" % (m.get_name(), e.x*2, e.y*2, e.z*2, o.x, o.y, o.z))
