class_name Ascensor extends Node3D
## Montacargas entre recepcion y sotano. La cabina no tiene puerta: se ve pasar el muro.
const ALTO := 0.0
const BAJO := -5.4
var mundo: Mundo
var cab: AnimatableBody3D
var luz: OmniLight3D
var y := ALTO
var destino := ALTO
var moviendo := false
var dentro := false
var _vel := 0.0
var _parada := 0.0
var _hum: AudioStreamPlayer3D
var _solo := false
var _anda := false
var _t := 0.0

func monta(w: Mundo) -> void:
	mundo = w; cab = AnimatableBody3D.new(); cab.sync_to_physics = false; add_child(cab); var c := Vector3(5.5, 0, -1.5)
	var p := MallaP.new(); p.caja("chapa_c", Vector3(0, -0.06, 0), Vector3(2.7, 0.12, 2.5)); p.caja("metal_gris", Vector3(0, 2.36, 0), Vector3(2.7, 0.08, 2.5)); p.caja("metal_verde", Vector3(-1.31, 1.15, 0), Vector3(0.05, 2.4, 2.5)); p.caja("metal_verde", Vector3(1.31, 1.15, 0), Vector3(0.05, 2.4, 2.5)); p.caja("metal_verde", Vector3(0, 1.15, -1.22), Vector3(2.6, 2.4, 0.05))
	for h in [0.35, 0.95]: p.caja("madera", Vector3(-1.27, h, 0), Vector3(0.03, 0.14, 2.4)); p.caja("madera", Vector3(1.27, h, 0), Vector3(0.03, 0.14, 2.4)); p.caja("madera", Vector3(0, h, -1.18), Vector3(2.5, 0.14, 0.03))
	p.caja("metal_gris", Vector3(1.27, 1.3, 0.55), Vector3(0.04, 0.34, 0.18)); var n := MeshInstance3D.new(); n.mesh = p.malla(); for i in n.mesh.get_surface_count(): var k: String = n.mesh.surface_get_name(i); n.mesh.surface_set_material(i, Materiales.de("suelo_horm" if k == "chapa_c" else k))
	cab.add_child(n); cab.position = c
	for e in [[Vector3(0, -0.06, 0), Vector3(2.7, 0.12, 2.7)], [Vector3(-1.33, 1.2, 0), Vector3(0.12, 2.4, 2.6)], [Vector3(1.33, 1.2, 0), Vector3(0.12, 2.4, 2.6)], [Vector3(0, 1.2, -1.24), Vector3(2.6, 2.4, 0.12)]]: var s := CollisionShape3D.new(); var b := BoxShape3D.new(); b.size = e[1]; s.shape = b; s.position = e[0]; cab.add_child(s)
	for i in 2:
		var b := StaticBody3D.new(); b.collision_layer = 2; b.collision_mask = 0; b.set_meta("obj", self); b.set_meta("sub", i); var s := CollisionShape3D.new(); var x := BoxShape3D.new(); x.size = Vector3(0.1, 0.15, 0.24); s.shape = x; b.add_child(s); b.position = Vector3(1.22, 1.38 - i * 0.15, 0.55); cab.add_child(b)
		var m := MeshInstance3D.new(); var cy := CylinderMesh.new(); cy.top_radius = 0.028; cy.bottom_radius = 0.028; cy.height = 0.02; m.mesh = cy; m.rotation.z = PI * 0.5; m.position = Vector3(1.245, 1.38 - i * 0.15, 0.55); var mt := StandardMaterial3D.new(); mt.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; mt.albedo_color = Color(0.85, 0.5, 0.2); m.material_override = mt; cab.add_child(m)
		var l := Label3D.new(); l.text = ["0", "-1"][i]; l.font = load("res://assets/fonts/titulo.ttf"); l.font_size = 40; l.pixel_size = 0.001; l.modulate = Color(0.1, 0.05, 0.02); l.outline_size = 0; l.position = Vector3(1.232, 1.38 - i * 0.15, 0.55); l.rotation.y = -PI * 0.5; cab.add_child(l)
	luz = OmniLight3D.new(); luz.position = Vector3(0, 2.1, 0); luz.omni_range = 3.6; luz.light_color = Color(1.0, 0.86, 0.62); luz.light_energy = 0.0; luz.shadow_enabled = false; cab.add_child(luz)
	var bo := MeshInstance3D.new(); var sp := SphereMesh.new(); sp.radius = 0.09; sp.height = 0.1; bo.mesh = sp; bo.position = Vector3(0, 2.3, 0); bo.name = "Bombilla"; bo.material_override = StandardMaterial3D.new(); (bo.material_override as StandardMaterial3D).shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; cab.add_child(bo)
	# lo que solo se ve si la cabina se detiene a media altura
	var w2 := Modelos.nodo("papel:w_todavia"); w2.scale = Vector3.ONE * 1.5; w2.position = Vector3(5.5, -1.35, -0.13); w2.rotation.y = PI; mundo.salas["ELV"].add_child(w2)
	_hum = Sonido.bucle("ascensor_mueve", cab, -4, 26, 3.0); _hum.stop(); coloca(Partida.marcas.get("asc", ALTO))

func coloca(v: float) -> void: y = v; destino = v; cab.position.y = v; moviendo = false; _anda = false; _parada = 0.0; _vel = 0.0; if _hum: _hum.stop()

func texto(sub := -1) -> String:
	if Partida.energia < 2: return ""
	return ["Planta 0", "Sótano"][sub]
func usar(_j: Node3D, sub := -1) -> void:
	if Partida.energia < 2 or moviendo: return
	Sonido.en("boton", cab.global_position + Vector3(1.2, 1.3, 0.5), -5); va(ALTO if sub == 0 else BAJO)

func _p(v: float) -> Puerta: return mundo.puertas["ascensor0" if v > -1 else "ascensor1"]

func llama(abajo: bool) -> void:
	if Partida.energia < 2: Partida.aviso.emit("El botón no se enciende."); return
	var v := BAJO if abajo else ALTO
	if moviendo: return
	if absf(y - v) < 0.05: _p(v).abre() if _p(v).meta < 0.5 else null; return
	va(v)

## en vacio, sin que nadie lo llame
func solo() -> bool:
	if moviendo or dentro or Partida.energia < 2: return false
	_solo = true; va(BAJO if y > -1 else ALTO); return true

func va(v: float) -> void:
	if absf(y - v) < 0.05: _p(v).abre(); return
	moviendo = true; _p(y).cierra(); destino = v; await get_tree().create_timer(1.7).timeout
	_anda = true; _hum.play()
	if dentro and not Partida.m("asc_todavia"): _parada = -1.0

func _physics_process(dt: float) -> void:
	var j: Node3D = mundo.jugador
	if j: var q: Vector3 = j.global_position - cab.global_position; dentro = absf(q.x) < 1.3 and absf(q.z) < 1.35 and q.y > -0.4 and q.y < 2.3
	_t += dt; var on := 1.0 if Partida.energia >= 2 else 0.0
	if _parada > 0.0: on = 0.0 if _parada > 3.6 else (0.35 if fmod(_t, 0.23) < 0.13 else 1.0)
	luz.light_energy = 0.9 * on; luz.visible = mundo.visibles.has("ELV") and on > 0; ((cab.get_node("Bombilla") as MeshInstance3D).material_override as StandardMaterial3D).albedo_color = Color(1.6, 1.4, 1.1) * on + Color(0.05, 0.05, 0.04)
	if not _anda: return
	if _parada > 0.0:
		_parada -= dt; _hum.volume_db = -50.0
		if _parada <= 0.0: _hum.volume_db = -4.0; _parada = 0.0
		return
	if _parada < 0.0 and y < -2.0 and y > -3.4: # se detiene donde no hay planta
		_parada = 9.0; _vel = 0.0; Partida.marca("asc_todavia"); Sonido.en("metal_lejos_2", cab.global_position + Vector3(0, 3, 0), -4, 1.0, "Efectos", true); get_tree().create_timer(6.0).timeout.connect(func(): Sonido.en("golpe_pared_1", cab.global_position + Vector3(0, 1.4, 1.5), -8, 1.0, "Efectos", true)); return
	var dist := destino - y; _vel = move_toward(_vel, clampf(dist * 1.6, -0.85, 0.85), dt * 0.6); var dy := _vel * dt
	if absf(dist) < 0.012: dy = dist
	y += dy; cab.position.y = y
	if dentro and j: j.global_position.y += dy
	if absf(destino - y) < 0.001: _llega()

func _llega() -> void:
	moviendo = false; _anda = false; _vel = 0.0; _hum.stop(); Partida.marcas["asc"] = destino; Sonido.en("ascensor_timbre", _p(destino).global_position + Vector3.UP * 2, -6); await get_tree().create_timer(0.6).timeout; _p(destino).abre()
	if _solo: _solo = false; await get_tree().create_timer(14.0).timeout; if not moviendo and not dentro: _p(y).cierra()
