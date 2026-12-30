"""Construye los mapas: ue.sh mapas.py -GGMapas=Desierto+Ciudad+Nieve+Menu (sin la opcion, todos)."""
import unreal, math, random, re
EAL = unreal.EditorAssetLibrary; V = unreal.Vector; LC = unreal.LinearColor; MOV = unreal.ComponentMobility.MOVABLE
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(["/Engine/BasicShapes", "/Game"], True)
CUBO, CIL, ESF, CONO = (EAL.load_asset("/Engine/BasicShapes/"+n) for n in ("Cube", "Cylinder", "Sphere", "Cone")); MAT = {}
ROCAS, MONT = ([EAL.load_asset(f"/Game/Entorno/Mallas/{n}{i}") for i in (1, 2, 3)] for n in ("Roca", "Montana")); COCHE = {n: EAL.load_asset("/Game/Entorno/Mallas/Coche_"+n) for n in ("cuerpo", "cabina", "techo")}
def M(n):
    if n not in MAT: MAT[n] = EAL.load_asset("/Game/Entorno/MI_"+n); assert MAT[n], n
    return MAT[n]
EA = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); rad = math.radians
def pon(c, n, p, yaw=0, pitch=0, roll=0): a = EA.spawn_actor_from_class(c, V(*p), unreal.Rotator(roll, pitch, yaw)); a.set_actor_label(n); return a
def forma(malla, n, p, t, m, yaw=0, pitch=0, roll=0, col=True, fis=0, deco=False, oculto=False):      # p = centro; t = medidas en cm
    a = pon(unreal.StaticMeshActor, n, p, yaw, pitch, roll); a.set_actor_scale3d(V(*[x/100 for x in t])); c = a.static_mesh_component; c.set_static_mesh(malla); c.set_material(0, M(m))
    if fis: c.set_mobility(MOV); c.set_collision_profile_name("PhysicsActor"); c.set_simulate_physics(True); c.set_mass_override_in_kg("None", fis, True)
    if not col: c.set_collision_profile_name("NoCollision")
    if deco: a.set_editor_property("tags", ["Decorado"])
    if oculto: a.set_actor_hidden_in_game(True)
    return a
def caja(n, p, t, m, yaw=0, **k): return forma(CUBO, n, (p[0], p[1], p[2]+t[2]/2), t, m, yaw, **k)            # p = centro de la base
def gira(o, x, y, yaw): c, s = math.cos(rad(yaw)), math.sin(rad(yaw)); return o[0]+x*c-y*s, o[1]+x*s+y*c
def muro(n, a, b, h, g, m, huecos=(), z=0, marco=None):      # huecos: (distancia al centro desde a, ancho, z0, z1)
    L = math.dist(a, b); yaw = math.degrees(math.atan2(b[1]-a[1], b[0]-a[0])); x = 0
    def tramo(x0, x1, z0, z1):
        if x1-x0 > 1 and z1-z0 > 1: q = gira(a, (x0+x1)/2, 0, yaw); caja(n, (q[0], q[1], z+z0), (x1-x0, g, z1-z0), m, yaw)
    for d, w, z0, z1 in sorted(huecos):
        tramo(x, d-w/2, 0, h); tramo(d-w/2, d+w/2, 0, z0); tramo(d-w/2, d+w/2, z1, h); x = d+w/2
        if marco:
            for e in (-1, 1): q = gira(a, d+e*(w/2-4), 0, yaw); caja(n+"_marco", (q[0], q[1], z+z0), (8, g+8, z1-z0), marco, yaw, col=False)
            q = gira(a, d, 0, yaw); caja(n+"_dintel", (q[0], q[1], z+z1-8), (w, g+8, 12), marco, yaw, col=False)
            if z0 > 0: caja(n+"_alfeizar", (q[0], q[1], z+z0-6), (w+16, g+16, 8), marco, yaw, col=False)
    tramo(x, L, 0, h)
def casa(n, o, w, d, h, m, techo="Madera", yaw=0, puertas="SN", marco="Madera", suelo="Hormigon", parapeto=True, vig=True):
    e = [(-w/2, -d/2), (w/2, -d/2), (w/2, d/2), (-w/2, d/2)]; g = 26
    for i, s in enumerate("SENO"):
        A, B = gira(o, *e[i], yaw), gira(o, *e[(i+1) % 4], yaw); L = math.dist(A, B); H = []
        if s in puertas: H.append((L/2, 200, 0, 235)); vs = [L/2-250, L/2+250] if L > 760 else []
        else: vs = [L/3, 2*L/3] if L > 560 else [L/2]
        H += [(v, 120, 105, 215) for v in vs]; muro(f"{n}_{s}", A, B, h, g, m, H, marco=marco)
    caja(n+"_techo", (*o, h), (w+30, d+30, 22), techo, yaw); caja(n+"_suelo", (*o, 0), (w-20, d-20, 3), suelo, yaw)
    if parapeto:
        for i in range(4): muro(n+"_parapeto", gira(o, *e[i], yaw), gira(o, *e[(i+1) % 4], yaw), 55, g, m, z=h+20)
    if vig:
        for k in range(int(w//130)): q = gira(o, -w/2+80+k*130, -d/2-10, yaw); forma(CIL, n+"_viga", (q[0], q[1], h-20), (14, 14, 70), "Madera", yaw, 0, 90, col=False)
    l = pon(unreal.PointLight, n+"_luz", (*o, h-60)); c = l.point_light_component; c.set_mobility(MOV); c.set_editor_property("intensity", 90); c.set_editor_property("attenuation_radius", 700); c.set_light_color(LC(1, .78, .5)); c.set_editor_property("cast_shadows", False)
def sacos(o, yaw=0, n=5, filas=5):
    caja("Sacos_col", (*o, 0), (n*58, 40, filas*19), "Saco", yaw, oculto=True)
    for f in range(filas):
        for i in range(n+f % 2): q = gira(o, (i-(n-1+f % 2)/2)*58, R.uniform(-3, 3), yaw); forma(ESF, "Saco", (q[0], q[1], 10+f*18), (R.uniform(64, 70), R.uniform(40, 46), 27), "Saco", yaw+R.uniform(-6, 6), col=False)
def cajas(o, s=""):
    for i, (x, y, z) in enumerate(((0, 0, 0), (84, 6, 0), (38, 0, 76))): q = gira(o, x, y, R.uniform(0, 90)); caja("Caja", (o[0]+x, o[1]+y, z+.5), (75, 75, 75), "Madera"+s, R.uniform(-9, 9), fis=20)
def barriles(o, k=3):
    for i in range(k): x, y = o[0]+(i % 2)*66, o[1]+(i//2)*66; forma(CIL, "Barril", (x, y, 44.5), (58, 58, 88), R.choice(("Barril", "ContRojo")), R.uniform(0, 90), fis=35)
def cont(o, col, yaw=0, z=0, s=""):
    m = "Cont"+col+s; caja("Contenedor", (*o, z), (600, 236, 252), m, yaw)
    for x in (-300, 300):
        for y in (-118, 118): q = gira(o, x, y, yaw); caja("Cont_poste", (q[0], q[1], z), (16, 16, 259), m, yaw, col=False)
        for h in (0, 247): q = gira(o, x, 0, yaw); caja("Cont_viga", (q[0], q[1], z+h), (16, 236, 12), m, yaw, col=False)
    for y in (-118, 118):
        for h in (0, 247): q = gira(o, 0, y, yaw); caja("Cont_larguero", (q[0], q[1], z+h), (600, 16, 12), m, yaw, col=False)
    for y in (-60, -22, 22, 60): q = gira(o, 304, y, yaw); forma(CIL, "Cont_barra", (q[0], q[1], z+126), (5, 5, 235), "Metal", col=False)
def coche(o, yaw, m="Coche"):
    for n, k in (("cuerpo", m), ("cabina", "Negro"), ("techo", m)): forma(COCHE[n], "Coche_"+n, (*o, 0), (100, 100, 100), k, yaw)
    for x, y, t, k in ((214, 58, (8, 34, 13), "Hormigon"), (214, -58, (8, 34, 13), "Hormigon"), (-216, 62, (8, 28, 14), "ContRojo"), (-216, -62, (8, 28, 14), "ContRojo"), (219, 0, (8, 170, 16), "Negro"), (-221, 0, (8, 170, 16), "Negro")): q = gira(o, x, y, yaw); caja("Coche_pieza", (*q, 40 if k == "Negro" else 57 if x > 0 else 70), t, k, yaw, col=False)
    for x in (-135, 135):
        for y in (-84, 84): q = gira(o, x, y, yaw); forma(CIL, "Rueda", (*q, 33), (66, 66, 22), "Negro", yaw, 0, 90, col=False)
def barrera(o, yaw, s=""): caja("Barrera", (*o, 0), (300, 60, 28), "Hormigon"+s, yaw); caja("Barrera", (*o, 28), (300, 30, 72), "Hormigon"+s, yaw)
def escombros(o, r, m, k=14):
    for i in range(k): a, d = R.uniform(0, 360), r*math.sqrt(R.random()); t = R.uniform(15, 75); forma(CUBO, "Escombro", (o[0]+d*math.cos(a), o[1]+d*math.sin(a), t*.2), (t, t*R.uniform(.5, 1), t*R.uniform(.4, .8)), m, R.uniform(0, 360), R.uniform(-30, 30), R.uniform(-30, 30), col=False)
def roca(o, t, m="Roca", **k): forma(R.choice(ROCAS), "Roca", (o[0], o[1], t*.18), (t, t*R.uniform(.7, 1), t*R.uniform(.6, .9)), m, R.uniform(0, 360), R.uniform(-15, 15), R.uniform(-15, 15), **k)
def montana(o, w, h, m): forma(R.choice(MONT), "Montana", (*o, -110), (w/2, w/2*R.uniform(.7, 1.1), h), m, R.uniform(0, 360), col=False, deco=True)
def farola(o, yaw, luz=220):
    forma(CIL, "Farola", (*o, 260), (14, 14, 520), "Metal"); q = gira(o, 70, 0, yaw); caja("Farola_brazo", (*q, 512), (160, 10, 10), "Metal", yaw, col=False); q = gira(o, 140, 0, yaw); caja("Farola_foco", (*q, 500), (50, 24, 12), "Negro", yaw, col=False)
    if luz: l = pon(unreal.SpotLight, "Farola_luz", (*q, 495), 0, -90); c = l.spot_light_component; c.set_mobility(MOV); c.set_editor_property("intensity", luz); c.set_editor_property("attenuation_radius", 1300); c.set_editor_property("outer_cone_angle", 62); c.set_light_color(LC(1, .68, .35)); c.set_editor_property("cast_shadows", False)
def pino(o, h):
    forma(CIL, "Tronco", (*o, h*.15), (h*.05, h*.05, h*.3), "Madera", deco=True)
    for i in range(5): w = h*(.52-.095*i); forma(CONO, "Pino", (o[0], o[1], h*(.28+.165*i)), (w, w, h*.30), "Pino", R.uniform(0, 90), R.uniform(-3, 3), 0, col=False, deco=True)
def borde(LX, LY, h, m, g=60):
    for a, b in (((-LX, -LY), (LX, -LY)), ((LX, -LY), (LX, LY)), ((LX, LY), (-LX, LY)), ((-LX, LY), (-LX, -LY))): muro("Borde", a, b, h, g, m)
    for a, b in (((-LX, -LY), (LX, -LY)), ((LX, -LY), (LX, LY)), ((LX, LY), (-LX, LY)), ((-LX, LY), (-LX, -LY))): muro("Tope", a, b, 30, g+24, "Hormigon", z=h)
def suelo(LX, LY, m, fuera): caja("Suelo", (0, 0, -100), (LX*2+60, LY*2+60, 100), m); caja("Suelo_lejos", (0, 0, -108), (90000, 90000, 100), fuera, deco=True)
def salidas(LX, LY):
    for t, s in (("A", -1), ("B", 1)):
        for i, (x, y) in enumerate([(LX-250, k*LY*.29) for k in (-2.6, -1.3, 0, 1.3, 2.6)]+[(LX-620, k*LY*.29) for k in (-2, 0, 2)]): a = pon(unreal.PlayerStart, f"Salida_{t}{i}", (s*x, y, 100), 180 if s > 0 else 0); a.set_editor_property("player_start_tag", t)
def cielo(yaw, pitch, lux, color, sky, niebla=.02, cn=None, exp=(0, 0), nubes=True):
    s = pon(unreal.DirectionalLight, "Sol", (0, 0, 900), yaw, pitch); c = s.light_component; c.set_editor_property("mobility", MOV); c.set_editor_property("intensity", lux); c.set_editor_property("atmosphere_sun_light", True); c.set_light_color(LC(*color)); c.set_editor_property("light_source_angle", 1.0)
    pon(unreal.SkyAtmosphere, "Atmosfera", (0, 0, 0)); f = pon(unreal.ExponentialHeightFog, "Niebla", (0, 0, 0)).component; f.set_editor_property("fog_density", niebla)
    if nubes: pon(unreal.VolumetricCloud, "Nubes", (0, 0, 0)).get_component_by_class(unreal.VolumetricCloudComponent).set_material(EAL.load_asset("/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst"))
    k = pon(unreal.SkyLight, "Cielo", (0, 0, 500)).light_component; k.set_editor_property("mobility", MOV); k.set_editor_property("real_time_capture", True); k.set_editor_property("intensity", sky)
    p = pon(unreal.PostProcessVolume, "Imagen", (0, 0, 0)); p.set_editor_property("unbound", True); q = p.get_editor_property("settings")
    for n, v in (("auto_exposure_bias", exp[0]), ("auto_exposure_speed_up", 6), ("auto_exposure_speed_down", 4), ("vignette_intensity", .5), ("bloom_intensity", .5), ("color_saturation", unreal.Vector4(.95, .95, .95, 1)), ("color_contrast", unreal.Vector4(1.06, 1.06, 1.06, 1)), ("motion_blur_amount", .25)): q.set_editor_property("override_"+n, True); q.set_editor_property(n, v)
    p.set_editor_property("settings", q)
def foto(p, yaw, pitch, auto=False, fov=80):
    a = pon(unreal.CameraActor, "Foto", p, yaw, pitch); a.camera_component.set_editor_property("field_of_view", fov); a.camera_component.set_editor_property("constrain_aspect_ratio", False)
    if auto: a.set_editor_property("auto_activate_for_player", unreal.AutoReceiveInput.PLAYER0)

def desierto():
    LX, LY = 4300, 3000; suelo(LX, LY, "Arena", "Arena"); borde(LX, LY, 380, "Adobe"); salidas(LX, LY)
    # plaza con pozo y tres calles; el mapa es casi simetrico para que sea justo
    forma(CIL, "Pozo", (0, 0, 45), (330, 330, 90), "Piedra"); forma(CIL, "Pozo_agua", (0, 0, 88), (270, 270, 8), "Negro", col=False)
    for x in (-130, 130): caja("Pozo_poste", (x, 0, 90), (18, 18, 190), "Madera")
    caja("Pozo_travesano", (0, 0, 272), (300, 16, 16), "Madera", col=False)
    for s in (-1, 1):
        y = 180 if s > 0 else 0
        casa(f"Casa_a{s}", (s*1250, s*1050), 900, 700, 320, "Adobe", yaw=y, puertas="SN"); casa(f"Casa_b{s}", (s*1200, -s*1150), 760, 800, 330, "Piedra", yaw=y, puertas="EO")
        casa(f"Casa_c{s}", (s*2500, s*1900), 820, 720, 320, "Yeso", yaw=y, puertas="SE"); casa(f"Casa_d{s}", (s*2450, -s*350), 700, 900, 340, "Adobe", yaw=y, puertas="EO"); casa(f"Casa_e{s}", (s*2500, -s*2100), 900, 700, 310, "Yeso", yaw=y, puertas="NE")
        casa(f"Casa_f{s}", (s*150, s*2150), 1000, 640, 320, "Piedra", yaw=y, puertas="SN")
        muro("Tapia", (s*1800, s*550), (s*1800, s*1500), 170, 28, "Adobe", [(480, 220, 0, 170)]); muro("Tapia", (s*450, -s*1650), (s*450, -s*900), 150, 28, "Piedra")
        sacos((s*620, s*150), 90, 6); sacos((s*520, -s*520), 60, 5); sacos((s*3300, s*700), 90, 7); sacos((s*3300, -s*1200), 90, 7); sacos((s*1850, -s*1500), 90, 5)
        cajas((s*700, s*640)); cajas((s*1900, -s*1050)); cajas((s*3000, s*1250)); barriles((s*820, -s*620), 4); barriles((s*1950, s*250)); barriles((s*3100, -s*500), 4)
        caja("Toldo", (s*650, s*1050, 235), (260, 420, 4), "Tela", col=False); [caja("Toldo_poste", (s*650-s*120, s*1050+k*195, 0), (9, 9, 237), "Madera") for k in (-1, 1)]
        coche((s*1750, -s*300), 80, "Coche"); escombros((s*1650, s*1650), 180, "Adobe")
        for k in range(5): roca((s*R.uniform(3300, 4100), R.choice((-1, 1))*R.uniform(1500, 2850)), R.uniform(130, 260))
    for i in range(16): a = i*22.5+R.uniform(-6, 6); d = R.uniform(17000, 26000); montana((d*math.cos(rad(a)), d*math.sin(rad(a))), R.uniform(13000, 20000), R.uniform(2600, 5200), "RocaLejos")
    cielo(-55, -36, 8, (1, .93, .80), 3.2, .018); foto((-3150, -900, 420), 18, -9)
def bloque(n, o, w, d, pisos, m):      # edificio cerrado con ventanas, cornisas y azotea
    h = pisos*330+60; caja(n, (*o, 0), (w, d, h), m); caja(n+"_zocalo", (*o, 0), (w+16, d+16, 70), "Hormigon"); caja(n+"_cornisa", (*o, h), (w+50, d+50, 28), "Hormigon")
    for k in range(1, pisos): caja(n+"_faja", (*o, k*330+20), (w+14, d+14, 18), "Hormigon", col=False)
    for f, (L, a) in enumerate(((w, 0), (d, 90), (w, 180), (d, 270))):
        P = (d if f % 2 == 0 else w)/2; c = int(L//260)
        for k in range(pisos):
            for i in range(c):
                q = gira(o, (i-(c-1)/2)*L/c, -P, a); z = k*330+110; r = R.random()
                caja(n+"_ventana", (*q, z), (130, 10, 165), "Hormigon", a, col=False); caja(n+"_cristal", (*q, z+10), (110, 16, 145), "Negro" if r < .8 else "Madera", a, col=False)
                if r < .3: caja(n+"_travesano", (*q, z+80), (110, 20, 6), "Hormigon", a, col=False)
def ciudad():
    LX, LY = 4300, 3000; suelo(LX, LY, "Asfalto", "Asfalto"); borde(LX, LY, 420, "Hormigon"); salidas(LX, LY)
    for s in (-1, 1):
        y = 180 if s > 0 else 0
        for x, yy, w, d in ((s*1500, s*1350, 1700, 1300), (s*1500, -s*1450, 1700, 1300), (s*2850, s*150, 700, 1200)): caja("Acera", (x, yy, 0), (w, d, 13), "Acera")
        bloque(f"Edificio_a{s}", (s*1650, s*1500), 1000, 750, 3, "Ladrillo"); casa(f"Local_b{s}", (s*1450, -s*1450), 1150, 800, 360, "Yeso", "Hormigon", y, "SN", "Hormigon", "Hormigon", vig=False); bloque(f"Edificio_c{s}", (s*2850, s*200), 420, 760, 4, "LadrilloGris")
        # edificio derruido por el que se puede pasar
        o = (s*250, s*1700); muro("Ruina", (o[0]-420, o[1]-330), (o[0]+420, o[1]-330), 330, 30, "Ladrillo", [(210, 220, 0, 330), (560, 130, 100, 230)]); muro("Ruina", (o[0]-420, o[1]-330), (o[0]-420, o[1]+100), 240, 30, "Ladrillo", [(230, 140, 100, 240)]); muro("Ruina", (o[0]+420, o[1]-330), (o[0]+420, o[1]+330), 420, 30, "Ladrillo", [(330, 220, 0, 240)]); muro("Ruina", (o[0]-100, o[1]+330), (o[0]+420, o[1]+330), 180, 30, "Ladrillo")
        escombros((o[0]-300, o[1]+250), 230, "Ladrillo", 34); escombros((o[0]+100, o[1]), 280, "Hormigon", 18); escombros((s*700, -s*650), 200, "Hormigon", 20)
        coche((s*650, s*150), 12*s, "Coche"); coche((s*2150, -s*450), 100, "CocheRojo"); coche((s*500, -s*1250), 75, "Coche"); coche((s*3300, s*1500), 25, "CocheRojo"); barrera((s*1150, s*130), 90); barrera((s*1150, -s*220), 80); barrera((s*2150, s*250), 90); barrera((s*3350, -s*350), 90); barrera((s*3350, s*500), 95); barrera((s*350, s*750), 10)
        sacos((s*250, -s*420), 90, 6); sacos((s*2350, -s*1900), 90, 6); sacos((s*3300, -s*1500), 90, 7); cajas((s*900, s*650)); cajas((s*2500, s*1150)); cajas((s*3050, -s*900)); barriles((s*820, -s*330), 4); barriles((s*2350, s*1700)); cont((s*2700, -s*2250), "Oxido", 8*s); cont((s*750, s*2600), "Azul", 0)
        for x, yy in ((950, 620), (2250, 620), (950, -720), (2250, -720)): farola((s*x, s*yy), -90 if s*yy > 0 else 90)
    for k in range(-9, 10): caja("Linea", (k*440, 0, 0), (200, 14, .6), "Nieve", col=False)
    for k in range(-6, 7): caja("Paso", (0, k*46, 0), (240, 24, .7), "Nieve", col=False)
    for i in range(11):
        for s in (-1, 1): x = -5000+i*1000; w, d = R.uniform(700, 950), R.uniform(700, 1100); h = R.choice((1100, 1500, 1900, 2400)); caja("Fondo", (x, s*(3800+R.uniform(0, 500)), 0), (w, d, h), R.choice(("Ladrillo", "LadrilloGris", "Hormigon", "Yeso")), deco=True)
        if 1 < i < 9:
            for s in (-1, 1): caja("Fondo", (s*(5100+R.uniform(0, 600)), -5000+i*1000, 0), (1000, 850, R.choice((1300, 1900, 2600))), R.choice(("Ladrillo", "LadrilloGris", "Hormigon")), deco=True)
    cielo(28, -13, 5, (1, .68, .42), 3.4, .035); foto((-2350, 330, 300), -14, -6)
def nieve():
    LX, LY = 4300, 3000; suelo(LX, LY, "Nieve", "Nieve"); borde(LX, LY, 330, "HormigonNieve"); salidas(LX, LY); C = ("Verde", "Rojo", "Azul", "Oxido")
    for s in (-1, 1):
        y = 180 if s > 0 else 0
        casa(f"Hangar{s}", (s*1500, s*1750), 1500, 1000, 420, "Chapa", "ChapaNieve", y, "SNE", "Metal", "Hormigon", False, False); casa(f"Barracon{s}", (s*2550, -s*350), 700, 1000, 310, "Madera", "MaderaNieve", y, "EO", "Hormigon", "Madera", False, False); casa(f"Puesto{s}", (s*350, -s*2150), 760, 620, 310, "Hormigon", "HormigonNieve", y, "SNO", "Metal", "Hormigon", False, False)
        for i, (x, yy, a, z) in enumerate(((650, 480, 90, 0), (1250, 420, 0, 0), (1250, 420, 0, 259), (1000, -550, 25, 0), (1700, -1050, 90, 0), (1400, -1900, 0, 0), (1450, -1900, 6, 259), (2350, 850, 90, 0), (3050, 1700, 90, 0), (3050, 1700, 84, 259), (2600, -1800, 12, 0), (250, 1250, 0, 0))): cont((s*x, s*yy), C[(i+(s > 0)) % 4], a, z, "Nieve")
        barrera((s*450, -s*250), 90, "Nieve"); barrera((s*1900, s*100), 90, "Nieve"); barrera((s*3300, s*650), 90, "Nieve"); barrera((s*3300, -s*900), 90, "Nieve"); sacos((s*250, s*700), 0, 5); sacos((s*2050, -s*1500), 90, 6); sacos((s*3350, -s*1950), 90, 7)
        cajas((s*800, -s*1150), "Nieve"); cajas((s*1850, s*900), "Nieve"); cajas((s*3000, -s*1100), "Nieve"); barriles((s*750, -s*50), 4); barriles((s*2150, s*420)); farola((s*1950, -s*350), 180 if s > 0 else 0, 0); farola((s*700, s*1000), 90*s, 0)
        # torre de vigilancia
        for a in (-1, 1):
            for b in (-1, 1): caja("Torre_pata", (s*3500+a*110, s*2350+b*110, 0), (22, 22, 520), "Madera")
        caja("Torre_base", (s*3500, s*2350, 500), (320, 320, 20), "MaderaNieve"); caja("Torre_caseta", (s*3500, s*2350, 520), (300, 300, 110), "Madera"); caja("Torre_techo", (s*3500, s*2350, 760), (360, 360, 16), "ChapaNieve"); [caja("Torre_poste", (s*3500+a*140, s*2350+b*140, 520), (14, 14, 245), "Madera") for a in (-1, 1) for b in (-1, 1)]
        for k in range(4): roca((s*R.uniform(3500, 4100), -s*R.uniform(2300, 2850)), R.uniform(120, 240), "RocaNieve")
    forma(CIL, "Helipuerto", (0, 0, 2), (900, 900, 6), "Hormigon", col=False); [caja("H", (x, 0, 5), (40, 300, 1), "Nieve", col=False) for x in (-90, 90)]; caja("H", (0, 0, 5), (180, 40, 1), "Nieve", col=False)
    for i in range(90): a = R.uniform(0, 360); d = R.uniform(1, 2.2); x, yy = 5300*d*math.cos(rad(a)), 4300*d*math.sin(rad(a)); pino((x, yy), R.uniform(650, 1200))
    for i in range(18): a = i*20+R.uniform(-6, 6); d = R.uniform(21000, 31000); montana((d*math.cos(rad(a)), d*math.sin(rad(a))), R.uniform(17000, 26000), R.uniform(6000, 11000), "RocaNieveLejos")
    cielo(-30, -24, 6, (.92, .95, 1), 2.6, .045); foto((-3000, -700, 480), 12, -9)
def menu():
    caja("Suelo", (0, 0, -100), (90000, 90000, 100), "Arena"); casa("Casa", (700, -500), 900, 700, 320, "Adobe"); casa("Casa2", (900, 900), 800, 700, 330, "Piedra", puertas="O"); muro("Tapia", (250, 420), (250, 1500), 160, 28, "Yeso"); sacos((60, -330), 80, 6); sacos((90, 420), 100, 5); cajas((180, 150)); barriles((190, -120), 4); coche((520, 180), 60, "Coche"); escombros((300, 300), 200, "Adobe", 16)
    for x, y, yaw, mu, b in ((-250, 25, 197, False, 0), (-205, 165, 188, True, 1)): a = pon(unreal.GGSoldado, "Pose", (x, y, 93), yaw); a.set_editor_property("bMujer", mu); a.set_editor_property("Bando", b); a.set_editor_property("Nombre", "Pose") if hasattr(a, "Nombre") else None
    for i in range(9): montana((R.uniform(14000, 22000), -16000+i*4200), R.uniform(12000, 18000), R.uniform(3000, 5500), "RocaLejos")
    cielo(65, -14, 6, (1, .72, .45), 3, .03); foto((-640, -65, 135), 14, -1, True, 62)
TODOS = {"Desierto": desierto, "Ciudad": ciudad, "Nieve": nieve, "Menu": menu}; q = re.search(r"-GGMapas=(\S+)", unreal.SystemLibrary.get_command_line())
for n in (q.group(1).split("+") if q else TODOS):
    R = random.Random(7); W = unreal.EditorLoadingAndSavingUtils.new_blank_map(False); TODOS[n](); W.get_world_settings().set_editor_property("default_game_mode", unreal.GGModo)
    unreal.log_warning("GG MAPA %s guardado %s actores %d" % (n, unreal.EditorLoadingAndSavingUtils.save_map(W, "/Game/Mapas/"+n), len(EA.get_all_level_actors())))
