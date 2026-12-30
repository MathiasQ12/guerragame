"""Baja las texturas CC0 de polyhaven.com a Fuentes/Texturas (color, normal DirectX y ARM en 2K) y comprueba su MD5."""
import json, os, hashlib, urllib.request
from concurrent.futures import ThreadPoolExecutor
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Fuentes", "Texturas")
LISTA = ["coast_sand_rocks_02", "gravelly_sand", "beige_wall_001", "sandstone_blocks_05", "asphalt_02", "red_brick_03", "cracked_concrete_wall", "concrete_floor_worn_001", "concrete_pavement_02",
    "snow_02", "container_side", "corrugated_iron", "metal_plate", "wood_planks_grey", "rock_face_03", "hessian_230"]
def baja(u): return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=50).read()
def una(n):
    try: j = json.loads(baja("https://api.polyhaven.com/files/"+n))
    except Exception as e: return n, "ERROR", str(e)
    r = []
    for clave, suf in ((("Diffuse", "diffuse"), "color"), (("nor_dx",), "normal"), (("arm", "ARM"), "arm")):
        k = next((k for k in clave if k in j), None)
        if not k: r.append("falta "+suf); continue
        f = j[k]["2k"]["jpg"]; p = os.path.join(D, f"{n}_{suf}.jpg")
        if not (os.path.exists(p) and hashlib.md5(open(p, "rb").read()).hexdigest() == f["md5"]):
            b = baja(f["url"]); assert f["url"].startswith("https://dl.polyhaven.org/") and hashlib.md5(b).hexdigest() == f["md5"], n; open(p, "wb").write(b)
        r.append("%s %.1fMB" % (suf, f["size"]/1e6))
    return n, r
if __name__ == "__main__":
    with ThreadPoolExecutor(8) as X:
        for r in X.map(una, LISTA): print(*r)
