class_name Mundo extends Node3D
## Gestor de niveles: monta los sectores, decide que salas se dibujan (portales),
## lleva el estado de la luz y calcula por donde viaja el sonido.
signal cambio_sala(id: String)
signal montaje(p: float)

const AMB := 3.0
const DIR := "res://assets/luz/"
var K: Constructor
var salas := {}            # id -> Node3D
var puertas := {}          # id -> Puerta
var objetos := {}          # id -> Interactivo
var nodos := {}            # id de mueble -> Node3D
var vecinos := {}          # id -> [Puerta]
var jugador: Node3D
var principal
var camara: Camera3D
var entorno: Environment
var sala_j := "EXT"
var sucia := true
var visibles := {}
var ascensor: Ascensor
var estado: Image
var tex_estado: ImageTexture
var luz := {}              # id -> {r, g, mr, mg, t, par}
var forzado := {}          # id -> multiplicador puesto por eventos
var apagados := {}         # interruptores
var modo_f := false        # tras el recuento
var modo_f_final := false
var calidez := 0.0         # final alternativo
var _t := 0.0
var _vis_t := 0.0
var veg: Array[MultiMeshInstance3D] = []
var hierba: Array[MultiMeshInstance3D] = []
var brumas: Array[Node3D] = []
var haces: Array[Node3D] = []
var polvo: MultiMeshInstance3D
var _lej: MeshInstance3D

static func trans(m: Dictionary) -> Transform3D: return Plano.trans(m)

static func crea_entorno(cal: int) -> Environment:
	var en := Environment.new(); en.background_mode = Environment.BG_SKY; var sk := Sky.new(); var sm := ShaderMaterial.new(); sm.shader = load("res://shaders/cielo.gdshader"); sm.set_shader_parameter("ruido", load("res://assets/tex/suciedad.png")); sk.sky_material = sm; sk.radiance_size = Sky.RADIANCE_SIZE_32; sk.process_mode = Sky.PROCESS_MODE_QUALITY; en.sky = sk
	en.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; en.ambient_light_color = Color.BLACK; en.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	en.tonemap_mode = Environment.TONE_MAPPER_FILMIC; en.tonemap_exposure = 3.0; en.tonemap_white = 1.6; en.glow_enabled = cal > 0; en.glow_intensity = 0.42; en.glow_bloom = 0.02; en.glow_hdr_threshold = 1.0
	en.fog_enabled = true; en.fog_mode = Environment.FOG_MODE_EXPONENTIAL; en.fog_light_color = Color(0.030, 0.040, 0.050); en.fog_sky_affect = 0.0; en.fog_density = 0.0; return en

## densidad y color de la niebla segun el lugar
func niebla(dt: float) -> void:
	if entorno == null: return
	var s: Dictionary = Plano.salas[sala_j]; var d := 0.012; var c := Color(0.010, 0.011, 0.011)
	match s.sector:
		"G": d = 0.034; c = Color(0.0125, 0.0165, 0.0205)
		"E": d = 0.030; c = Color(0.010, 0.010, 0.009)
		"F": d = 0.020; c = Color(0.014, 0.012, 0.009)
		"B": d = 0.022; c = Color(0.010, 0.008, 0.006)
	if calidez > 0: c = c.lerp(Color(0.05, 0.042, 0.032), calidez)
	entorno.fog_density = lerpf(entorno.fog_density, d, minf(1.0, dt * 1.5)); entorno.fog_light_color = entorno.fog_light_color.lerp(c, minf(1.0, dt * 1.5))

# --- montaje ---------------------------------------------------------------
func texturas() -> void:
	estado = Image.create(64, 5, false, Image.FORMAT_RGBAF); K = Constructor.new()
	for id in Plano.orden:
		var s: Dictionary = Plano.salas[id]; var b := K.bloques[s.i]; estado.set_pixel(s.i, 3, Color(b.off.x, b.off.y, b.off.z, s.y + s.h)); estado.set_pixel(s.i, 4, Color(b.esc.x, b.esc.y, b.esc.z, 0)); luz[id] = {"r": 0.0, "g": 1.0, "par": 1.0, "t": randf() * 5, "mr": 1.0, "mg": 1.0, "rafaga": 0.0}
	tex_estado = ImageTexture.create_from_image(estado); Materiales.tex_estado = tex_estado; Materiales.tex_ids = ImageTexture.create_from_image(_ids())
	Materiales.tex_lm = load(DIR + "luzmapa.png"); var vi: Image = (load(DIR + "volumen.png") as Texture2D).get_image()
	if vi.is_compressed(): vi.decompress()
	vi.convert(Image.FORMAT_RGB8); var cap: Array[Image] = []
	for i in Constructor.VOL.z: cap.append(vi.get_region(Rect2i(0, i * Constructor.VOL.y, Constructor.VOL.x, Constructor.VOL.y)))
	var t := ImageTexture3D.new(); t.create(Image.FORMAT_RGB8, Constructor.VOL.x, Constructor.VOL.y, Constructor.VOL.z, false, cap); Materiales.tex_vol = t

static func _ids() -> Image:
	var im := Image.create(864, 384, false, Image.FORMAT_R8); im.fill(Color(Plano.salas.EXT.i / 255.0, 0, 0))
	for id in Plano.orden:
		if id == "EXT": continue
		var s: Dictionary = Plano.salas[id]; var r := Rect2i(roundi((s.x0 + 56) * 4), roundi((s.z0 + 36) * 4), roundi((s.x1 - s.x0) * 4), roundi((s.z1 - s.z0) * 4))
		if s.y < -1: im.fill_rect(Rect2i(r.position + Vector2i(432, 0), r.size), Color(s.i / 255.0, 0, 0))
		if s.y > -1 or id in ["D8", "ELV"]: im.fill_rect(r, Color(s.i / 255.0, 0, 0))
	return im

func montar() -> void:
	texturas(); var n := 0
	var por_sala := {}; for m in Plano.muebles: por_sala.get_or_add(m.sala, []).append(m)
	for id in Plano.orden:
		var r := Node3D.new(); r.name = id; add_child(r); salas[id] = r; vecinos[id] = []
		if id == "EXT": _exterior(r)
		else: _sala(id, r)
		for m in por_sala.get(id, []): _mueble(m, r)
		n += 1
		if n % 4 == 0: montaje.emit(float(n) / Plano.orden.size() * 0.85); await get_tree().process_frame
	for h in Plano.huecos:
		var p := Puerta.new(); add_child(p); p.monta(h, self); puertas[h.id] = p; vecinos[h.a].append(p)
		if h.b != "": vecinos[h.b].append(p)
	for o in Plano.objetos: var i := Interactivo.new(); salas[o.sala].add_child(i); i.monta(o, self); objetos[o.id] = i
	ascensor = Ascensor.new(); add_child(ascensor); ascensor.monta(self); _polvo(); montaje.emit(1.0)

func _sala(id: String, r: Node3D) -> void:
	var s: Dictionary = Plano.salas[id]; var mi := MeshInstance3D.new(); mi.mesh = K.malla_sala(id); mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; r.add_child(mi)
	var b := StaticBody3D.new(); b.set_meta("paso", s.paso); var f := PackedVector3Array()
	for i in mi.mesh.get_surface_count(): var a := mi.mesh.surface_get_arrays(i); for j in a[Mesh.ARRAY_INDEX]: f.append(a[Mesh.ARRAY_VERTEX][j])
	var c := CollisionShape3D.new(); var sh := ConcavePolygonShape3D.new(); sh.set_faces(f); sh.backface_collision = true; c.shape = sh; b.add_child(c); add_child(b)
	for l in s.luces:
		var k := Constructor.modelo_luz(l)
		if k == "" or l.get("oculta", false): continue
		if l.get("muerta", false) and l.t == "jaula": k = "jaula:2"
		var n: MeshInstance3D = Modelos.nodo(k); n.position = Vector3(s.x0 + l.x, s.y + (l.y if l.y >= 0 else s.h), s.z0 + l.z); n.rotation.y = deg_to_rad(l.rot); r.add_child(n); n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if l.t.begins_with("aplique") and not l.get("muerta", false): _bombilla_aplique(n, l.g)
		if l.t == "foco": _haz("haz_foco", n.position + Vector3(0, -0.2, 0), 0, r)
		if l.t == "tubo" and id in ["D0", "D2", "D6", "A1", "BD", "F2"]: _haz("haz_tubo", n.position + Vector3(0, -0.1, 0), l.rot, r)
	for h in Plano.huecos:
		if h.a == id and h.b == "EXT" and h.tipo == "ventana" and h.eje == "z" and h.en > s.z0 + 0.1: _haz("haz_vent", Vector3(h.pos, h.alf + h.h * 0.5, h.en - 0.15), 180, r)

func _haz(k: String, p: Vector3, rot: float, r: Node3D) -> void:
	var n := Modelos.nodo(k); n.position = p; n.rotation.y = deg_to_rad(rot); r.add_child(n); haces.append(n)

func _bombilla_aplique(n: Node3D, g: int) -> void:
	var q := MallaP.new(); q.esfera("luz:%d:4" % g, Vector3(0, -0.05, 0.075), Vector3(0.05, 0.07, 0.045), 10); var m := q.malla(); m.surface_set_material(0, Materiales.de("luz:%d:4" % g)); var i := MeshInstance3D.new(); i.mesh = m; i.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; n.add_child(i)

func _mueble(m: Dictionary, r: Node3D) -> void:
	if m.m == "sillas_recuento": _sillas(r, m.pos); return
	if m.m.begins_with("papel:") and m.esc < 0.05: return
	var n := Modelos.nodo(m.m); n.transform = trans(m); r.add_child(n)
	if m.id != "": nodos[m.id] = n; n.set_meta("base", n.transform)
	if m.m == "columpio":
		for x in [-0.8, 0.8]: var a := Modelos.nodo("columpio_a"); a.position = Vector3(x, 2.38, 0); n.add_child(a); var s := MeshInstance3D.new(); var q := MallaP.new(); q.caja("tablas", Vector3(0, -1.9, 0), Vector3(0.5, 0.03, 0.2)); s.mesh = q.malla(); s.mesh.surface_set_material(0, Materiales.de("tablas")); a.add_child(s); nodos["columpio_%d" % int(x > 0)] = a
	if m.m == "cartel_ent": var c := Modelos.nodo("papel:c_entrada"); c.position = Vector3(0, 1.45, 0.02); c.scale = Vector3.ONE * 2.3; n.add_child(c)
	if m.m.begins_with("monitor") or m.id == "tv_estar": _pantalla(n, m)
	if m.m == "torre_luz": _lej = n; _ventana_lejana(n)
	if m.col: _choque(n, m)

func _pantalla(n: Node3D, m: Dictionary) -> void:
	var q := MeshInstance3D.new(); var pl := QuadMesh.new(); var mt := ShaderMaterial.new(); mt.shader = load("res://shaders/pantalla.gdshader")
	if m.id == "tv_estar": pl.size = Vector2(0.36, 0.28); q.position = Vector3(-0.05, 0.25, 0.212); mt.set_shader_parameter("fuerza", 0.8)
	else:
		pl.size = Vector2(0.42, 0.34); q.position = Vector3(-0.05, 0.01, 0.157); var i := int(m.m.get_slice(":", 1)); var f: String = ["foto_vestibulo", "foto_comedor", "foto_pasillo", "foto_nueve", "foto_monitor", "foto_comedor", "foto_vestibulo", "foto_pasillo", "foto_nueve"][i]
		if i in [1, 5, 6]: mt.set_shader_parameter("mezcla", 0.0); mt.set_shader_parameter("fuerza", 0.55)
		else: mt.set_shader_parameter("foto", Materiales.papel(f)); mt.set_shader_parameter("mezcla", 0.82)
	q.mesh = pl; q.material_override = mt; n.add_child(q); nodos[("pant_" + m.m) if m.id == "" else m.id + "_p"] = q

func _ventana_lejana(n: Node3D) -> void:
	var q := MeshInstance3D.new(); var pl := QuadMesh.new(); pl.size = Vector2(1.2, 1.2); var mt := StandardMaterial3D.new(); mt.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; mt.albedo_color = Color(1.0, 0.72, 0.36) * 1.5; mt.disable_fog = true; q.mesh = pl; q.material_override = mt; q.position = Vector3(1.2, 4.2, 2.54); q.visible = false; n.add_child(q); nodos["luz_lejana"] = q

func _choque(n: Node3D, m: Dictionary) -> void:
	var ab: AABB = n.mesh.get_aabb(); var b := StaticBody3D.new(); b.set_meta("mueble", m.m); n.add_child(b); var lista := []
	match m.m:
		"escalera_d8":
			lista = [[Vector3(2, -0.12, 2.36), Vector3(3.76, 0.24, 4.48), 0.0]]; b.set_meta("paso", "horm")
			var c := CollisionShape3D.new(); var sh := ConvexPolygonShape3D.new(); var z0 := 4.6; var z1 := 12.18; sh.points = PackedVector3Array([Vector3(0.12, 0, z0), Vector3(2.5, 0, z0), Vector3(0.12, -5.4, z1), Vector3(2.5, -5.4, z1), Vector3(0.12, -5.4, z0), Vector3(2.5, -5.4, z0)]); c.shape = sh; b.add_child(c)
			lista.append([Vector3(2.45, -2.0, 8.4), Vector3(0.06, 6.2, 7.6), 0.0]); lista.append([Vector3(3.16, 0.5, 4.65), Vector3(1.4, 1.0, 0.06), 0.0])
		"tarima": lista = [[Vector3(0, 0.4, 0), Vector3(17.7, 0.8, 4.4), 0.0]]
		"escalera_t":
			var c := CollisionShape3D.new(); var sh := ConvexPolygonShape3D.new(); sh.points = PackedVector3Array([Vector3(-0.6, 0, 0.7), Vector3(0.6, 0, 0.7), Vector3(-0.6, 0.8, -0.35), Vector3(0.6, 0.8, -0.35), Vector3(-0.6, 0.8, -0.65), Vector3(0.6, 0.8, -0.65), Vector3(-0.6, 0, -0.65), Vector3(0.6, 0, -0.65)]); c.shape = sh; b.add_child(c)
		"pasarela": var c := CollisionShape3D.new(); var sh := BoxShape3D.new(); sh.size = Vector3(2.4, 0.18, 1.8); c.shape = sh; c.position = Vector3(0, 0.09, 0.6); b.add_child(c)
		"columpio": for x in [-1.7, 1.7]: lista.append([Vector3(x, 1.2, 0), Vector3(0.1, 2.4, 1.7), 0.0])
		"cabina": lista = [[Vector3(-0.72, 1.05, 0), Vector3(0.05, 2, 1.5), 0.0], [Vector3(0.72, 1.05, 0), Vector3(0.05, 2, 1.5), 0.0]]
		"torre_luz", "pilares_verja": for x in [-1.85, 1.85]: lista.append([Vector3(x, 1.5, 0), Vector3(0.6, 3, 0.6), 0.0])
		"farola": lista = [[Vector3(0, 1.5, 0), Vector3(0.22, 3, 0.22), 0.0]]
		"cartel_ent": lista = [[Vector3(0, 1.0, -0.05), Vector3(2.1, 2.2, 0.16), 0.0]]
		_: lista = [[ab.get_center(), ab.size.max(Vector3(0.04, 0.04, 0.04)), 0.0]]
	for e in lista: var c := CollisionShape3D.new(); var sh := BoxShape3D.new(); sh.size = e[1]; c.shape = sh; c.position = e[0]; b.add_child(c)

func _sillas(r: Node3D, c: Vector3) -> void:
	# 212 sillas en anillos. La que falta deja un hueco.
	var ts: Array[Transform3D] = []; var n := 0; var anillo := 0; nodos["sillas"] = []
	while n < 213 and anillo < 9:
		var rad := 2.5 + anillo * 0.93; var k := int(TAU * rad / 0.72)
		for i in k:
			var a := TAU * i / k + anillo * 0.13; var p := c + Vector3(cos(a), 0, sin(a) * 0.98) * rad
			if absf(p.x - c.x) > 9.4 or p.z > c.z + 8.2 or p.z < c.z - 8.4 or n >= 213: continue
			var pu := Vector3(13.5, c.y, c.z + 9.0); if p.distance_to(Geometry3D.get_closest_point_to_segment(p, c, pu)) < 0.8: continue # el pasillo hasta la puerta
			n += 1; if n == 20: nodos["hueco_silla"] = p; continue
			ts.append(Transform3D(Basis(Vector3.UP, -a - PI * 0.5 + sin(n * 7.3) * 0.07), p))
	if n < 213: push_warning("faltan sillas %d" % n)
	for q in 4: # cuadrantes, para el recorte
		var l := ts.filter(func(t): return (int(t.origin.x > c.x) + 2 * int(t.origin.z > c.z)) == q); var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = Modelos.malla("silla"); mm.instance_count = l.size(); for i in l.size(): mm.set_instance_transform(i, l[i])
		var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; r.add_child(mi)
	var b := StaticBody3D.new(); r.add_child(b); for t in ts: var cs := CollisionShape3D.new(); var sh := CylinderShape3D.new(); sh.radius = 0.2; sh.height = 0.9; cs.shape = sh; cs.position = t.origin + Vector3(0, 0.45, 0); b.add_child(cs)

func _exterior(r: Node3D) -> void:
	for m in [Constructor.fachada()] + Constructor.suelo_ext(): var a: ArrayMesh = m.malla(); var mi := MeshInstance3D.new(); mi.mesh = a; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; r.add_child(mi); for i in a.get_surface_count(): a.surface_set_material(i, Materiales.de(a.surface_get_name(i) + "|PUERTA"))
	var b := StaticBody3D.new(); b.set_meta("paso", "tierra"); add_child(b); var cajas := []
	for e in [[-60, 12.12, 60, 70], [-60, -36, -34.12, 12.12], [-34.2, -9.88, -1.72, -0.12], [-34.2, -0.2, -26.12, 12.2]]: cajas.append([Vector3((e[0] + e[2]) * 0.5, -0.2, (e[1] + e[3]) * 0.5), Vector3(e[2] - e[0], 0.4, e[3] - e[1])])
	var f := Constructor.fachada().malla(); var cc := CollisionShape3D.new(); var cs := ConcavePolygonShape3D.new(); var pts := PackedVector3Array(); for i in f.get_surface_count(): var a := f.surface_get_arrays(i); for j in a[Mesh.ARRAY_INDEX]: pts.append(a[Mesh.ARRAY_VERTEX][j])
	cs.set_faces(pts); cs.backface_collision = true; cc.shape = cs; var bf := StaticBody3D.new(); bf.add_child(cc); add_child(bf)
	# cerca perimetral
	var p := MallaP.new()
	for e in [[Vector3(-46, 0, -24), Vector3(-46, 0, 52)], [Vector3(-46, 0, 52), Vector3(-2.15, 0, 52)], [Vector3(2.15, 0, 52), Vector3(40, 0, 52)], [Vector3(40, 0, 12.3), Vector3(40, 0, 52)], [Vector3(14.12, 0, 12.3), Vector3(40, 0, 12.3)], [Vector3(-46, 0, -24), Vector3(-34.12, 0, -24)], [Vector3(-34.2, 0, -24), Vector3(-34.2, 0, -22.4)]]:
		var a: Vector3 = e[0]; var c: Vector3 = e[1]; var l := a.distance_to(c); var n := maxi(1, int(l / 3.0)); var d := (c - a) / n; var nn := d.normalized().cross(Vector3.UP); cajas.append([(a + c) * 0.5 + Vector3(0, 1.6, 0), (c - a).abs().max(Vector3(0.16, 0, 0.16)) + Vector3(0, 3.6, 0)])
		for i in n + 1: p.cil("oxido", a + d * i, a + d * i + Vector3(0, 2.4, 0), 0.03, 0.03, 6); if i < n: var q := a + d * i; p.quad("malla", q + Vector3(0, 2.3, 0), q + d + Vector3(0, 2.3, 0), q + d + Vector3(0, 0.03, 0), q + Vector3(0, 0.03, 0), nn, [Vector2(0, 0), Vector2(d.length() * 1.4, 0), Vector2(d.length() * 1.4, 3.2), Vector2(0, 3.2)]); p.cil("oxido", q + Vector3(0, 2.32, 0), q + d + Vector3(0, 2.32, 0), 0.018, 0.018, 5, false)
	var am := p.malla(); var mi2 := MeshInstance3D.new(); mi2.mesh = am; r.add_child(mi2); for i in am.get_surface_count(): var k: String = am.surface_get_name(i); am.surface_set_material(i, Materiales.de(k if k == "malla" else k + "|PUERTA"))
	for e in cajas: var c := CollisionShape3D.new(); var sh := BoxShape3D.new(); sh.size = e[1]; c.shape = sh; c.position = e[0]; b.add_child(c)
	var vb := StaticBody3D.new(); vb.name = "TopeVerja"; var vc := CollisionShape3D.new(); var vs := BoxShape3D.new(); vs.size = Vector3(4.4, 3, 0.3); vc.shape = vs; vc.position = Vector3(0, 1.5, 52); vb.add_child(vc); add_child(vb); nodos["tope_verja"] = vb
	_bosque(r, b)

func _arbol(sem: int) -> ArrayMesh:
	var g := RandomNumberGenerator.new(); g.seed = sem; var p := MallaP.new(); var H := g.randf_range(9.0, 14.0); p.cil("corteza", Vector3(0, -0.4, 0), Vector3(g.randf_range(-0.2, 0.2), H, 0), g.randf_range(0.17, 0.26), 0.03, 8, false); var y := g.randf_range(1.9, 3.4)
	while y < H:
		var k := (H - y) / H; var L := 0.55 + 3.1 * pow(k, 0.8); var n := 5 if y < H * 0.7 else 4; var a0 := g.randf() * TAU
		for i in n:
			var a := a0 + TAU * i / n + g.randf_range(-0.25, 0.25); var d := Vector3(cos(a), 0, sin(a)); var lat := Vector3(-d.z, 0, d.x) * L * 0.36; var o := Vector3(0, y, 0); var f := o + d * L * g.randf_range(0.8, 1.1) - Vector3(0, L * g.randf_range(0.22, 0.42), 0); var nn := (lat.cross(f - o)).normalized(); nn *= signf(nn.y)
			p.quad("rama", f - lat, f + lat, o + lat, o - lat, (nn + d * 0.5).normalized(), [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)], 1.0)
		y += 0.42 + 0.75 * k
	return p.malla()

func _bosque(r: Node3D, cuerpo: StaticBody3D) -> void:
	var g := RandomNumberGenerator.new(); g.seed = 1979; var tr := [[], [], []]; var intentos := 0; var puestos := []
	while puestos.size() < 330 and intentos < 6000:
		intentos += 1; var x := g.randf_range(-66, 62); var z := g.randf_range(-44, 72); var dentro := x > -46 and x < 40 and z > 12 and z < 52 or x > -46 and x < -34 and z > -24 and z < 13
		if x > -35.5 and x < 34.5 and z > -60 and z < 14.5 and not (z < -24.5 and x < -15) and not (x > 15.5 and z > 13): continue
		if Constructor.camino(x, z) > 0.02 or absf(x) < 5.5 and z > 11: continue
		if dentro and (g.randf() > 0.34 or absf(x + 30) < 5 and absf(z - 30.5) < 5 or absf(x - 12) < 4.5 and absf(z - 38) < 4.5 or x < -34 and x > -38 or absf(x + 11) < 4 and absf(z - 28) < 5): continue
		if x > 28 and z > 52 and absf(x - 34 - (z - 62) * 0.55) < 3.4 and z < 62: continue
		var ok := true
		for q in puestos: if q.distance_squared_to(Vector2(x, z)) < 4.6: ok = false; break
		if not ok: continue
		puestos.append(Vector2(x, z)); var e := g.randf_range(0.8, 1.35); tr[g.randi() % 3].append(Transform3D(Basis(Vector3.UP, g.randf() * TAU).scaled(Vector3(e, e * g.randf_range(0.9, 1.15), e)), Vector3(x, Constructor.altura(x, z), z)))
		if dentro: var c := CollisionShape3D.new(); var sh := CylinderShape3D.new(); sh.radius = 0.28 * e; sh.height = 4; c.shape = sh; c.position = Vector3(x, 2, z); cuerpo.add_child(c)
	for i in 3:
		var m := _arbol(40 + i * 7); for j in m.get_surface_count(): m.surface_set_material(j, Materiales.de(m.surface_get_name(j)))
		var grupos := {}; for t in tr[i]: grupos.get_or_add(Vector2i(int(floor(t.origin.x / 32)), int(floor(t.origin.z / 32))), []).append(t)
		for k in grupos: veg.append(_mm(m, grupos[k], r))
	var hm := MallaP.new(); for a in [0.0, 1.05, 2.1]: var d := Vector3(cos(a), 0, sin(a)) * 0.42; hm.quad("hierba", -d + Vector3(0, 0.62, 0), d + Vector3(0, 0.62, 0), d - Vector3(0, 0.03, 0), -d - Vector3(0, 0.03, 0), Vector3(0, 1, 0.01).normalized(), [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)], 0.6)
	var hmm := hm.malla(); hmm.surface_set_material(0, Materiales.de("hierba")); var gr := {}
	for i in 2600:
		var x := g.randf_range(-50, 44); var z := g.randf_range(-26, 58)
		if x > -26.5 and x < 34.5 and z > -60 and z < 12.6 and not (x < -1.8 and z > -9.7 and z < -0.3) or x > -34.4 and x <= -26.5 and z < -9.7 or Constructor.camino(x, z) > 0.1 or absf(x + 30) < 3.1 and absf(z - 30.5) < 2.6 or absf(x - 12) < 2.1 and absf(z - 38) < 2.1: continue
		var e := g.randf_range(0.5, 1.25); gr.get_or_add(Vector2i(int(floor(x / 16)), int(floor(z / 16))), []).append(Transform3D(Basis(Vector3.UP, g.randf() * TAU).scaled(Vector3(e, e, e)), Vector3(x, Constructor.altura(x, z), z)))
	for k in gr: var mi := _mm(hmm, gr[k], r); mi.visibility_range_end = 22; mi.visibility_range_end_margin = 3; hierba.append(mi)
	# helechos cerca de los troncos
	var he := []; for q in puestos: if g.randf() < 0.4 and q.x > -48 and q.x < 42 and q.y < 54: var x: float = q.x + g.randf_range(-1, 1); var z: float = q.y + g.randf_range(-1, 1); he.append(Transform3D(Basis(Vector3.UP, g.randf() * TAU).scaled(Vector3.ONE * g.randf_range(0.8, 1.4)), Vector3(x, Constructor.altura(x, z), z)))
	var hh := _mm(Modelos.malla("helecho"), he, r); hierba.append(hh)
	for i in 34:
		var b := MeshInstance3D.new(); var q := QuadMesh.new(); q.size = Vector2.ONE; b.mesh = q; var mt := ShaderMaterial.new(); mt.shader = load("res://shaders/bruma.gdshader"); mt.set_shader_parameter("tex", Materiales.tx("res://assets/tex/bruma")); mt.set_shader_parameter("densidad", g.randf_range(0.25, 0.6)); b.material_override = mt; b.scale = Vector3.ONE * g.randf_range(11, 19); b.position = Vector3(g.randf_range(-46, 40), g.randf_range(0.8, 2.4), g.randf_range(14, 56) if i < 26 else g.randf_range(-9, 10)); if i >= 26: b.position.x = g.randf_range(-44, -28)
		b.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; b.extra_cull_margin = 12; r.add_child(b); brumas.append(b)

func _mm(m: Mesh, l: Array, r: Node3D) -> MultiMeshInstance3D:
	# el origen del nodo queda dentro del exterior: el shader busca la sala por el origen de cada instancia
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = m; mm.instance_count = l.size()
	for i in l.size(): mm.set_instance_transform(i, l[i])
	var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; r.add_child(mi); return mi

func _polvo() -> void:
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true; var q := QuadMesh.new(); q.size = Vector2.ONE; mm.mesh = q; mm.instance_count = 260
	for i in 260: mm.set_instance_transform(i, Transform3D()); mm.set_instance_custom_data(i, Color(randf(), randf(), randf(), randf()))
	polvo = MultiMeshInstance3D.new(); polvo.multimesh = mm; polvo.custom_aabb = AABB(Vector3(-999, -999, -999), Vector3(1998, 1998, 1998)); polvo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; var mt := ShaderMaterial.new(); mt.shader = load("res://shaders/polvo.gdshader"); Materiales._luz(mt); polvo.material_override = mt; add_child(polvo)

func calidad(c: int) -> void:
	Materiales.recalidad(c); polvo.visible = c > 0
	for h in haces: h.visible = c > 0
	for i in brumas.size(): brumas[i].visible = c == 2 or c == 1 and i % 2 == 0
	for i in hierba.size(): hierba[i].multimesh.visible_instance_count = -1 if c == 2 else int(hierba[i].multimesh.instance_count * (0.6 if c == 1 else 0.25))

func distancia(k: float) -> void:
	for h in hierba: h.visibility_range_end = 24.0 * k; h.visibility_range_end_margin = 3.0
	for a in veg: a.visibility_range_end = 95.0 * k; a.visibility_range_end_margin = 6.0
	if camara: camara.far = 130.0 * maxf(k, 0.7)

# --- consultas -------------------------------------------------------------
func sala_de(p: Vector3) -> String:
	for id in Plano.orden:
		if id == "EXT": continue
		var s: Dictionary = Plano.salas[id]
		if p.x >= s.x0 and p.x <= s.x1 and p.z >= s.z0 and p.z <= s.z1 and p.y > s.y - 0.6 and p.y < s.y + s.h: return id
	return "EXT"

## recorre los huecos desde la sala del oyente hasta la del sonido
func camino_sonido(p: Vector3) -> Dictionary:
	var o := sala_de(p)
	if camara == null or o == sala_j: return {"pos": p, "db": 0.0, "cut": 20500.0}
	var dist := {sala_j: 0.0}; var previo := {}; var cola := [sala_j]; var pos := {sala_j: camara.global_position}
	while cola.size():
		cola.sort_custom(func(a, b): return dist[a] < dist[b]); var a: String = cola.pop_front()
		if a == o: break
		for q in vecinos[a]:
			if q.h.b == "" or q.h.tipo in ["tapiada"]: continue
			var b: String = q.h.b if q.h.a == a else q.h.a; var c: Vector3 = q.global_position + Vector3(0, 1.3, 0); var co: float = pos[a].distance_to(c) + (0.0 if q.ang > 0.05 or q.h.tipo in ["arco", "reja"] else 9.0)
			if not dist.has(b) or dist[a] + co < dist[b]: dist[b] = dist[a] + co; previo[b] = [a, q]; pos[b] = c; if not b in cola: cola.append(b)
	if not previo.has(o): return {"pos": p, "db": -10.0, "cut": 900.0}
	return _res_sonido(p, o, previo)

func _res_sonido(p: Vector3, o: String, previo: Dictionary) -> Dictionary:
	var x := o; var cerr := 0; var pr: Puerta = null; var saltos := 0
	while x != sala_j and saltos < 30:
		pr = previo[x][1]; saltos += 1
		if pr.ang <= 0.05 and not pr.h.tipo in ["arco", "reja"]: cerr += 1
		x = previo[x][0]
	var c: Vector3 = pr.global_position + Vector3(0, 1.3, 0); var o2 := camara.global_position; var total := o2.distance_to(p); var dir := (c - o2).normalized()
	return {"pos": o2 + dir * maxf(total, o2.distance_to(c)), "db": -3.5 * cerr - 0.8 * saltos, "cut": 20500.0 if cerr == 0 else maxf(3200.0 / cerr, 700.0)}

func dist_salas(a: String, b: String) -> int:
	if a == b: return 0
	var d := {a: 0}; var c := [a]
	while c.size():
		var x: String = c.pop_front()
		for q in vecinos[x]:
			if q.h.b == "": continue
			var y: String = q.h.b if q.h.a == x else q.h.a
			if d.has(y): continue
			d[y] = d[x] + 1; c.append(y)
			if y == b: return d[y]
	return 99

func se_ve(p: Vector3, r := 0.5) -> bool:
	if camara == null or not camara.is_position_in_frustum(p): return false
	var q := PhysicsRayQueryParameters3D.create(camara.global_position, p, 1); q.exclude = [jugador.get_rid()]; var h := get_world_3d().direct_space_state.intersect_ray(q); return h.is_empty() or h.position.distance_to(p) < r

# --- luz -------------------------------------------------------------------
func rafaga(id: String, seg := 1.2) -> void: luz[_zona(id)].rafaga = seg
func fuerza(id: String, x: float) -> void: forzado[_zona(id)] = x
func suelta(id: String) -> void: forzado.erase(_zona(id))
func _zona(id: String) -> String: return Plano.salas[id].zona
func encendida(id: String) -> bool: return luz[_zona(id)].r > 0.25

func _objetivo(id: String, s: Dictionary) -> float:
	var r := 1.0
	match int(s.pot):
		0: r = 1.0
		1: r = 1.0 if Partida.energia >= 1 else 0.0
		2: r = 1.0 if Partida.energia >= 2 else 0.0
		5: r = 1.0 if Partida.m("teatro_luz") else 0.0
		9: r = 0.0
	if id == "C1" or id == "C0" and Partida.energia == 0: r *= 0.8
	if apagados.get(id, false): r = 0.0
	if modo_f and s.sector != "G": r = 0.0
	return r * forzado.get(s.zona, 1.0)

func _luces(dt: float) -> void:
	for id in Plano.orden:
		var s: Dictionary = Plano.salas[id]
		if s.zona != id: continue
		var l: Dictionary = luz[id]; l.t -= dt; var o := _objetivo(id, s); l.r = move_toward(l.r, o, dt * (5.0 if o > l.r else 7.0))
		if l.rafaga > 0: l.rafaga -= dt; l.par = 0.15 if randf() < 0.35 else randf_range(0.6, 1.1)
		elif l.t < 0:
			if s.fallo > 0 and randf() < s.fallo * 0.5:
				l.rafaga = randf_range(0.12, 0.7); l.t = randf_range(2, 9); if o > 0.3 and dist_salas(sala_j, id) <= 1: Sonido.en("luz_enciende", centro(id) + Vector3(0, s.h * 0.4, 0), -20, randf_range(0.9, 1.1))
			else: l.t = randf_range(1.5, 6)
			l.par = 1.0
		else: l.par = 1.0 + 0.02 * sin(_t * 31.0 + s.i)
	for id in Plano.orden:
		var s: Dictionary = Plano.salas[id]; var l: Dictionary = luz[s.zona]; var r: float = l.r * l.par * s.nivel; var cr: Color = s.cr; var cg: Color = s.cg; var ca: Color = s.ca; var g := 1.0
		if modo_f and s.sector != "G" and s.sector != "F": g = 1.0
		cr = cr.lerp(Color(1.0, 0.78, 0.5), calidez * 0.5); cg = cg.lerp(Color(1.0, 0.85, 0.66) * 1.7, calidez)
		var am := AMB * (1.0 + calidez * 1.5)
		estado.set_pixel(s.i, 0, Color(cr.r * r, cr.g * r, cr.b * r)); estado.set_pixel(s.i, 1, Color(cg.r * g, cg.g * g, cg.b * g)); estado.set_pixel(s.i, 2, Color(ca.r * am, ca.g * am, ca.b * am))
	tex_estado.update(estado)

func centro(id: String) -> Vector3: var s: Dictionary = Plano.salas[id]; return Vector3((s.x0 + s.x1) * 0.5, s.y + 1.2, (s.z0 + s.z1) * 0.5)

## luminosidad aproximada donde esta el jugador, para adaptar la exposicion
func claridad(p: Vector3) -> float:
	var s: Dictionary = Plano.salas[sala_j]; var r := 0.0
	for l in s.luces: if not l.t.ends_with("_x"): r += (luz[s.zona].r if l.g == 0 else 0.35) * l.i / (1.0 + Vector2(s.x0 + l.x - p.x, s.z0 + l.z - p.z).length_squared() * 0.12)
	return clampf(r, 0, 1)

# --- visibilidad por portales ----------------------------------------------
func _process(dt: float) -> void:
	if camara == null: return
	_t += dt; _luces(dt); _vis_t -= dt
	var s := sala_de(jugador.global_position + Vector3(0, 0.6, 0))
	if s != sala_j: sala_j = s; sucia = true; cambio_sala.emit(s)
	_portales()

func _portales() -> void:
	var cp := camara.global_position; var sc := sala_de(cp); var vis := {sc: true}; var cola := [[sc, Rect2(-1, -1, 2, 2), 0]]; var inv := camara.global_transform.affine_inverse(); var pr := camara.get_camera_projection()
	if sala_j != sc: vis[sala_j] = true; cola.append([sala_j, Rect2(-1, -1, 2, 2), 0])
	while cola.size():
		var e: Array = cola.pop_front()
		if e[2] > 8: continue
		for q: Puerta in vecinos[e[0]]:
			if q.h.b == "" or not q.transparente(): continue
			var b: String = q.h.b if q.h.a == e[0] else q.h.a; var c: Vector3 = q.global_position
			if b == "EXT" and q.h.tipo in ["ventana", "tapiada"] and cp.distance_squared_to(c) > 420: continue
			var ax: Vector3 = (Vector3.RIGHT if q.h.eje == "z" else Vector3.BACK) * (q.h.w * 0.5 + 0.1); var r: Rect2; var cerca := cp.distance_to(c + Vector3(0, q.h.h * 0.5, 0)) < 1.6; var prim := true; var detras := 0; var cruza := false
			for k in 4:
				var w := inv * (c + ax * (1 if k & 1 else -1) + Vector3(0, q.h.h if k & 2 else 0.0, 0))
				if w.z > -0.05: detras += 1; cruza = true; continue
				var v := pr * Vector4(w.x, w.y, w.z, 1); var n := Vector2(v.x, v.y) / v.w
				if prim: r = Rect2(n, Vector2.ZERO); prim = false
				else: r = r.expand(n)
			if detras == 4 and not cerca: continue
			if cerca or cruza: r = e[1]
			else: r = r.intersection(e[1])
			if r.size.x <= 0.0 or r.size.y <= 0.0: continue
			if vis.has(b) and e[2] > 0 and vis[b] is Rect2 and (vis[b] as Rect2).encloses(r): continue
			vis[b] = r; cola.append([b, r, e[2] + 1])
			if cola.size() > 60: break
	if ascensor and ascensor.dentro: vis["ELV"] = true
	for id in salas: var v := vis.has(id); if salas[id].visible != v: salas[id].visible = v
	visibles = vis
	for id in puertas: var q: Puerta = puertas[id]; q.visible = vis.has(q.h.a) or vis.has(q.h.b)
