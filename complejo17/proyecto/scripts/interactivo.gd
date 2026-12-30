class_name Interactivo extends Node3D
## Todo lo que se puede tocar y no es una puerta. Cada tipo declara su aspecto, su texto y su accion.
var d: Dictionary
var id: String
var mundo: Mundo
var vis: Node3D
var hecho := false
var _partes: Array[Node3D] = []
var _tw: Tween
const COLORES := ["rojo", "azul", "amarillo", "verde"]
const RAMALES := ["B", "C", "D", "F", "PATIO"]
const PATRON := [true, false, true, true, false]

func monta(o: Dictionary, w: Mundo) -> void:
	d = o; id = o.id; mundo = w; name = "O_" + id
	position = o.pos; rotation.y = deg_to_rad(o.rot); rotate_object_local(Vector3.BACK, deg_to_rad(o.get("rz", 0.0)))
	match o.tipo:
		"coger":
			vis = Modelos.nodo(o.modelo); add_child(vis)
			if o.get("pared", false): vis.rotation.x = -PI * 0.5; vis.position = Vector3(0, -0.02, -0.02)
			_cuerpo(Vector3(0.22, 0.16, 0.22), Vector3(0, 0.05, 0)); if id == "oso": vis.scale = Vector3.ONE
		"nota", "dibujo":
			vis = Modelos.nodo("papel:" + o.img); vis.scale = Vector3.ONE * o.w; add_child(vis); var t := Materiales.papel(o.img); var h: float = o.w * (1.4 if t == null else float(t.get_height()) / t.get_width())
			if o.get("pared", false): _cuerpo(Vector3(o.w, h, 0.05).max(Vector3(0.2, 0.2, 0.05)), Vector3.ZERO)
			else: vis.rotation.x = -PI * 0.5; _cuerpo(Vector3(o.w + 0.05, 0.08, h + 0.05), Vector3(0, 0.02, 0))
		"cinta":
			vis = Modelos.nodo("grabadora"); vis.scale = Vector3.ONE * 1.1; add_child(vis); _cuerpo(Vector3(0.3, 0.16, 0.24), Vector3(0, 0.07, 0))
			var p := MallaP.new(); p.esfera("luz:9", Vector3.ZERO, Vector3.ONE * 0.006, 6); var piloto := MeshInstance3D.new(); piloto.mesh = p.malla(); piloto.material_override = _brillo(Color(1, 0.12, 0.05)); piloto.position = Vector3(0.05, 0.075, 0.07); add_child(piloto); _partes.append(piloto)
		"interruptor":
			var p := MallaP.new(); p.caja("plastico", Vector3(0, 0, 0.008), Vector3(0.085, 0.085, 0.016)); _m(p, self); var q := MallaP.new(); q.caja("blancop", Vector3(0, 0, 0.008), Vector3(0.035, 0.05, 0.016)); var n := _m(q, self); n.position.z = 0.012; _partes.append(n); _cuerpo(Vector3(0.16, 0.2, 0.06), Vector3.ZERO)
		"interruptor_g":
			var p := MallaP.new(); p.caja("negro", Vector3(0, 0, 0.03), Vector3(0.3, 0.46, 0.06)); p.caja("metal_verde", Vector3(0, 0.33, 0.02), Vector3(0.34, 0.14, 0.03)); _m(p, self); var e := Label3D.new(); e.text = RAMALES[o.n]; e.font = load("res://assets/fonts/titulo.ttf"); e.font_size = 52; e.pixel_size = 0.0016; e.position = Vector3(0, 0.33, 0.038); e.modulate = Color(0.62, 0.58, 0.46); e.outline_size = 0; e.shaded = false; add_child(e); _partes.append(e)
			var q := MallaP.new(); q.caja("acero", Vector3(0, 0, 0.05), Vector3(0.045, 0.05, 0.12)); q.caja("rojo", Vector3(0, 0, 0.13), Vector3(0.16, 0.055, 0.045)); var n := _m(q, self); n.position.z = 0.04; _partes.append(n)
			var pi := MallaP.new(); pi.esfera("negro", Vector3.ZERO, Vector3.ONE * 0.014, 8); var l := _m(pi, self); l.position = Vector3(0, 0.18, 0.065); _partes.append(l); _cuerpo(Vector3(0.32, 0.5, 0.2), Vector3(0, 0, 0.06))
		"panel":
			vis = Modelos.nodo("caja_fus"); add_child(vis); var ab: AABB = vis.mesh.get_aabb(); vis.scale = Vector3.ONE * 0.75 / maxf(ab.size.y, 0.1); vis.position = -ab.get_center() * vis.scale + Vector3(0, 0, ab.size.z * 0.5 * vis.scale.z); var fz := ab.size.z * vis.scale.z
			var p := MallaP.new(); p.caja("negro", Vector3(0.42, 0, 0.03), Vector3(0.26, 0.42, 0.06)); for i in 3: p.caja("laton", Vector3(0.35, 0.12 - i * 0.12, 0.065), Vector3(0.02, 0.05, 0.02)); p.caja("laton", Vector3(0.49, 0.12 - i * 0.12, 0.065), Vector3(0.02, 0.05, 0.02))
			_m(p, self); for i in 3: var f := Modelos.nodo("fusible"); f.position = Vector3(0.42, 0.092 - i * 0.12, 0.08); f.scale = Vector3.ONE * 0.95; add_child(f); _partes.append(f)
			_partes[1].visible = false; var l := MeshInstance3D.new(); var s := SphereMesh.new(); s.radius = 0.014; s.height = 0.028; l.mesh = s; l.position = Vector3(0.42, 0.18, 0.065); l.material_override = _brillo(Color(1, 0.1, 0.05)); add_child(l); _partes.append(l); _cuerpo(Vector3(0.95, 0.8, maxf(fz, 0.14)), Vector3(0.15, 0, 0.08))
		"llamar":
			var p := MallaP.new(); p.caja("acero", Vector3(0, 0, 0.008), Vector3(0.11, 0.19, 0.016)); p.cil("negro", Vector3(0, 0, 0.015), Vector3(0, 0, 0.024), 0.026); _m(p, self); var l := MeshInstance3D.new(); var s := SphereMesh.new(); s.radius = 0.016; s.height = 0.02; l.mesh = s; l.position = Vector3(0, 0, 0.024); l.material_override = _brillo(Color(0.1, 0.02, 0.01)); add_child(l); _partes.append(l); _cuerpo(Vector3(0.2, 0.28, 0.08), Vector3.ZERO)
		"botones":
			var p := MallaP.new(); p.caja("madera_clara", Vector3(0, 0, 0.015), Vector3(0.62, 0.2, 0.03)); _m(p, self)
			for i in 4:
				var q := MallaP.new(); q.cil(COLORES[i], Vector3.ZERO, Vector3(0, 0, 0.035), 0.055, 0.05, 18); var n := _m(q, self); n.position = Vector3(-0.225 + [2, 0, 3, 1][i] * 0.15, 0, 0.028); _partes.append(n); _cuerpo(Vector3(0.14, 0.18, 0.08), n.position, i)
		"teclado":
			var p := MallaP.new(); p.caja("metal_gris", Vector3(0, 0, 0.018), Vector3(0.15, 0.24, 0.036)); p.caja("negro", Vector3(0, 0.085, 0.037), Vector3(0.12, 0.04, 0.003)); for i in 12: p.caja("plastico", Vector3(-0.04 + (i % 3) * 0.04, 0.035 - int(i / 3.0) * 0.038, 0.04), Vector3(0.028, 0.026, 0.01))
			_m(p, self); var l := MeshInstance3D.new(); var s := SphereMesh.new(); s.radius = 0.006; s.height = 0.012; l.mesh = s; l.position = Vector3(0.05, 0.085, 0.04); l.material_override = _brillo(Color(1, 0.1, 0.05)); add_child(l); _partes.append(l); _cuerpo(Vector3(0.24, 0.32, 0.1), Vector3.ZERO)
		"palanca":
			var p := MallaP.new(); p.caja("metal_verde", Vector3(0, 0.55, 0), Vector3(0.62, 1.1, 0.42)); p.caja("hormigon", Vector3(0, 0.03, 0), Vector3(0.75, 0.06, 0.55)); for i in 3: p.cil("blancop", Vector3(-0.19 + i * 0.19, 0.93, 0.21), Vector3(-0.19 + i * 0.19, 0.93, 0.222), 0.065, 0.065, 16); p.cil("negro", Vector3(-0.19 + i * 0.19, 0.93, 0.222), Vector3(-0.19 + i * 0.19, 0.975, 0.226), 0.004, 0.004, 4)
			p.caja("amarillo", Vector3(0, 0.76, 0.212), Vector3(0.5, 0.05, 0.004)); p.caja("negro", Vector3(0.34, 0.75, 0), Vector3(0.08, 0.4, 0.3)); _m(p, self); var q := MallaP.new(); q.cil("acero", Vector3.ZERO, Vector3(0, 0.42, 0), 0.018, 0.014, 8); q.cil("rojo", Vector3(0, 0.36, 0), Vector3(0, 0.52, 0), 0.028, 0.026, 12); var n := _m(q, self); n.position = Vector3(0.4, 0.78, 0); n.rotation.x = -0.75; _partes.append(n); _cuerpo(Vector3(0.95, 1.35, 0.6), Vector3(0.05, 0.67, 0)); _solido(Vector3(0.7, 1.1, 0.46), Vector3(0, 0.55, 0))
		"valvula":
			var p := MallaP.new(); p.cil("oxido", Vector3(0, 0, -0.2), Vector3(0, 0, 0.12), 0.09, 0.09, 12); p.cil("metal_gris", Vector3(0, 0, 0.12), Vector3(0, 0, 0.2), 0.03); _m(p, self); var q := MallaP.new(); var ar := []; for i in 21: ar.append(Vector3(cos(TAU * i / 20) * 0.2, sin(TAU * i / 20) * 0.2, 0)); 
			q.tubo("rojo", ar, 0.018, 8); for i in 3: var a := TAU * i / 3; q.cil("rojo", Vector3(cos(a), sin(a), 0) * 0.2, Vector3(cos(a), sin(a), 0) * -0.02, 0.012, 0.012, 6)
			var n := _m(q, self); n.position.z = 0.2; _partes.append(n); _cuerpo(Vector3(0.55, 0.55, 0.35), Vector3(0, 0, 0.12))
		"micro":
			var p := MallaP.new(); p.caja("madera", Vector3(0, 0.55, 0), Vector3(0.6, 1.1, 0.42)); p.caja("madera_clara", Vector3(0, 1.12, 0.02), Vector3(0.68, 0.04, 0.5)); p.tubo("cromo", [Vector3(0, 1.14, -0.08), Vector3(0, 1.38, -0.08), Vector3(0, 1.45, 0.03)], 0.009, 6); p.esfera("negro", Vector3(0, 1.46, 0.06), Vector3(0.03, 0.04, 0.03), 10); p.caja("metal_gris", Vector3(0.2, 1.15, 0.08), Vector3(0.12, 0.04, 0.12)); _m(p, self); var q := MallaP.new(); q.cil("acero", Vector3.ZERO, Vector3(0, 0.1, 0), 0.007); q.esfera("rojo", Vector3(0, 0.11, 0), Vector3.ONE * 0.017, 8); var n := _m(q, self); n.position = Vector3(0.2, 1.17, 0.08); n.rotation.x = -0.6; _partes.append(n); _cuerpo(Vector3(0.75, 1.55, 0.6), Vector3(0, 0.78, 0)); _solido(Vector3(0.62, 1.1, 0.44), Vector3(0, 0.55, 0))
		"corcho":
			var p := MallaP.new(); p.caja("madera", Vector3(0, 0, 0.012), Vector3(2.2, 1.15, 0.024)); p.caja("tela_beige", Vector3(0, 0, 0.018), Vector3(2.1, 1.05, 0.024)); _m(p, self)
			for i in 7: var n := Modelos.nodo("papel:d_%d" % (i + 1)); n.scale = Vector3.ONE * 0.38; n.position = Vector3(-0.78 + (i % 4) * 0.5 + (0.25 if i > 3 else 0.0), 0.24 - int(i / 4.0) * 0.5, 0.034); n.rotation.z = [0.03, -0.05, 0.02, -0.02, 0.05, -0.03, 0.02][i]; n.visible = false; add_child(n); _partes.append(n)
			_cuerpo(Vector3(2.2, 1.2, 0.1), Vector3.ZERO)
		_: if o.tipo.begins_with("deco:"): vis = Modelos.nodo(o.tipo.trim_prefix("deco:")); add_child(vis)
	set_process(o.tipo == "cinta"); refresca()

func _brillo(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; m.albedo_color = c; return m

func _m(p: MallaP, padre: Node3D) -> MeshInstance3D:
	var n := MeshInstance3D.new(); n.mesh = p.malla()
	for i in n.mesh.get_surface_count(): var k: String = n.mesh.surface_get_name(i); if not k.begins_with("luz:9"): n.mesh.surface_set_material(i, Materiales.de(k))
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; padre.add_child(n); return n

func _cuerpo(t: Vector3, c: Vector3, sub := -1) -> void:
	var b := StaticBody3D.new(); b.collision_layer = 2; b.collision_mask = 0; b.set_meta("obj", self); if sub >= 0: b.set_meta("sub", sub)
	var s := CollisionShape3D.new(); var x := BoxShape3D.new(); x.size = t; s.shape = x; s.position = c; b.add_child(s); add_child(b)

func _solido(t: Vector3, c: Vector3) -> void:
	var b := StaticBody3D.new(); var s := CollisionShape3D.new(); var x := BoxShape3D.new(); x.size = t; s.shape = x; s.position = c; b.add_child(s); add_child(b)

## pone el objeto en el aspecto que corresponde al estado de la partida
func refresca() -> void:
	match d.tipo:
		"coger": _quita(Partida.m("cogido_" + id))
		"dibujo": _quita(id in Partida.documentos)
		"interruptor": _partes[0].rotation.x = 0.22 if mundo.apagados.get(d.sala, false) else -0.22
		"interruptor_g": var on := ramal(d.n); _partes[1].rotation.x = -0.6 if on else 0.6; (_partes[2] as MeshInstance3D).material_override = _brillo(Color(0.2, 1.0, 0.35) if on else Color(0.35, 0.03, 0.02))
		"panel": var e := Partida.energia >= 1; _partes[1].visible = e; (_partes[3] as MeshInstance3D).material_override = _brillo(Color(0.2, 1, 0.35) if e else Color(1, 0.1, 0.05))
		"llamar": (_partes[0] as MeshInstance3D).material_override = _brillo(Color(1.0, 0.55, 0.15) if Partida.energia >= 2 else Color(0.08, 0.02, 0.01))
		"teclado": (_partes[0] as MeshInstance3D).material_override = _brillo(Color(0.2, 1, 0.35) if Partida.m("codigo") else (Color(1, 0.1, 0.05) if Partida.energia >= 1 else Color(0.05, 0.01, 0.01)))
		"palanca": _partes[0].rotation.x = 0.75 if Partida.energia >= 2 else -0.75
		"valvula": _partes[0].rotation.z = -7.0 if Partida.m("valvula") else 0.0
		"corcho": for i in 7: _partes[i].visible = Partida.m("corcho")
		"micro": _partes[0].rotation.x = 0.6 if Partida.m("recuento") else -0.6

func _quita(x: bool) -> void:
	visible = not x; hecho = x
	for c in get_children(): if c is StaticBody3D: for s in c.get_children(): s.disabled = x

static func ramal(i: int) -> bool: return Partida.marcas.get("ramal_%d" % i, i in [1, 4])
static func ramales_ok() -> bool:
	for i in 5: if ramal(i) != PATRON[i]: return false
	return true

func texto(sub := -1) -> String:
	if hecho: return ""
	match d.tipo:
		"coger": return "Coger %s" % (d.nombre as String).to_lower()
		"nota": return "Leer"
		"dibujo": return "Coger el dibujo"
		"cinta": return "Escuchar la cinta %d" % [4, 9, 11, 12][d.n - 1]
		"interruptor": return "Interruptor"
		"interruptor_g": return "Ramal %s: %s" % [RAMALES[d.n], "conectado" if ramal(d.n) else "desconectado"]
		"panel": return "" if Partida.energia >= 1 else ("Colocar el fusible" if Partida.tiene("fusible") else "Mirar el panel")
		"llamar": return "Llamar al ascensor"
		"botones": return "" if Partida.m("botones") else "Pulsar el %s" % COLORES[sub]
		"teclado": return "" if Partida.m("codigo") else "Usar el teclado"
		"palanca": return "" if Partida.energia >= 2 else "Bajar la palanca"
		"valvula": return "" if Partida.m("valvula") else "Girar la válvula"
		"micro": return "" if Partida.m("recuento") else "Encender el micrófono"
		"corcho": return "" if Partida.m("corcho") else ("Colgar los dibujos" if Partida.dibujos() >= 7 else "Mirar el corcho")
	return ""

func usar(j: Node3D, sub := -1) -> void:
	if hecho or (_tw and _tw.is_running() and d.tipo != "botones"): return
	match d.tipo:
		"coger":
			j.coge(self); Partida.inventario.append(id); Partida.marca("cogido_" + id); Partida.marca("reciente", id)
			Sonido.ui("llaves" if id.begins_with("llave") else ("linterna" if id == "linterna" else "recoger"), -6)
			_quita(true)
			if id == "linterna": Partida.marca("linterna")
			else: Partida.aviso.emit(d.nombre)
		"nota":
			Sonido.ui("papel", -6); if not id in Partida.documentos: Partida.documentos.append(id)
			Partida.marca("leido_" + id); Partida.documento.emit(d)
		"dibujo":
			Sonido.ui("papel", -6); Partida.documentos.append(id); _quita(true); Partida.marca("leido_" + id); Partida.documento.emit(d)
		"cinta":
			if not id in Partida.documentos: Partida.documentos.append(id)
			Sonido.en("boton", global_position, -4); toca_cinta(d.n, global_position); Partida.marca("oido_" + id)
		"interruptor":
			var z: String = d.sala; mundo.apagados[z] = not mundo.apagados.get(z, false); Sonido.en("interruptor", global_position, -4); refresca(); Partida.marca("toco_luz")
		"interruptor_g":
			Partida.marca("ramal_%d" % d.n, not ramal(d.n)); Sonido.en("palanca", global_position, -8, randf_range(1.2, 1.35)); refresca()
		"panel":
			if Partida.energia >= 1: return
			if Partida.tiene("fusible"): j.mano(); Partida.inventario.erase("fusible"); Sonido.en("fusible", global_position, -2); mundo.principal.da_energia(1)
			else: Partida.aviso.emit("Tres portafusibles. El de en medio está vacío.")
		"llamar": Sonido.en("boton", global_position, -5); mundo.ascensor.llama(id == "ascensor_b1")
		"botones": _boton(sub)
		"teclado":
			if Partida.energia < 1: Partida.aviso.emit("El teclado no tiene corriente."); return
			mundo.principal.ui.abre_teclado(self)
		"palanca":
			j.mano(); Sonido.en("palanca", global_position, -2); _tw = create_tween(); _tw.tween_property(_partes[0], "rotation:x", 0.75, 0.45).set_trans(Tween.TRANS_CUBIC)
			if Partida.m("valvula") and ramales_ok(): _tw.tween_callback(mundo.principal.da_energia.bind(2))
			else:
				_tw.tween_callback(_arranque_falla); _tw.tween_interval(1.1); _tw.tween_property(_partes[0], "rotation:x", -0.75, 0.6)
		"valvula":
			j.mano(); Sonido.en("valvula", global_position, 0); _tw = create_tween(); _tw.tween_property(_partes[0], "rotation:z", -7.0, 2.6).set_trans(Tween.TRANS_SINE); Partida.marca("valvula"); Partida.aviso.emit("El agua cambia de tubería.")
		"micro":
			if Partida.m("recuento"): return
			j.mano(); Sonido.en("palanca", global_position, -8, 1.3); _tw = create_tween(); _tw.tween_property(_partes[0], "rotation:x", 0.6, 0.3); mundo.principal.director.recuento()
		"corcho":
			if Partida.dibujos() >= 7: Partida.marca("corcho"); Sonido.ui("papel", -4); refresca(); mundo.principal.director.corcho()
			else: Partida.aviso.emit("Siete chinchetas. Tienes %d %s." % [Partida.dibujos(), "dibujo" if Partida.dibujos() == 1 else "dibujos"] if Partida.dibujos() else "Un corcho vacío. Siete chinchetas.")

func _arranque_falla() -> void:
	Sonido.en("generador_arranca", mundo.centro("E1"), -8, 0.8)
	Partida.aviso.emit("Tose y se para. Sin agua de refrigeración." if not Partida.m("valvula") else "Salta la protección. Los ramales no están como dice el cartel.")

var _sec: Array = []
func _boton(i: int) -> void:
	if Partida.m("botones"): return
	Sonido.en("boton", global_position, -4, [1.0, 1.12, 1.26, 1.5][i]); var t := create_tween(); var n: Node3D = _partes[i]; t.tween_property(n, "position:z", 0.012, 0.06); t.tween_property(n, "position:z", 0.028, 0.14); _sec.append(i)
	if _sec.size() < 4: return
	if _sec == [0, 1, 2, 3]: Partida.marca("botones"); Sonido.en("correcto", global_position, -8); mundo.puertas.c_verde.bloqueada = false; get_tree().create_timer(0.7).timeout.connect(func(): mundo.puertas.c_verde.abre(0.5))
	else: get_tree().create_timer(0.35).timeout.connect(Sonido.en.bind("error", global_position, -10.0))
	_sec = []

const CINTAS := ["Cinta cuatro. Hemos repetido el recuento tres veces. Siempre sobra uno.|Y todos juran que conocen a todos.", "Cinta nueve. Las familias repiten su día al minuto.|Ya no sé si el edificio aprende de ellas, o al revés.", "Cinta once. Revisé los planos.|Ese pasillo no lo construimos nosotros.", "Última cinta. A las siete apagamos las luces y dejamos que contara.|Si alguien escucha esto: cuando termine, no digas tu número."]
var _pl: AudioStreamPlayer3D
func toca_cinta(n: int, p: Vector3) -> void:
	if _pl and is_instance_valid(_pl) and _pl.playing: _pl.stop(); Sonido.subtitulo.emit("", 0.0); return
	_pl = Sonido.en("cinta_%d" % n, p, 0.0, 1.0, "Voces"); var l := Sonido.carga("cinta_%d" % n).get_length(); var pz: PackedStringArray = CINTAS[n - 1].split("|")
	for i in pz.size(): get_tree().create_timer(0.8 + i * (l - 1.0) * 0.5).timeout.connect(func(): if _pl and _pl.playing: Sonido.subtitulo.emit(pz[i], (l - 1.0) * 0.5))

func _process(_dt: float) -> void: if not _partes.is_empty(): _partes[0].visible = fmod(Time.get_ticks_msec() * 0.001, 1.6) < 0.8
