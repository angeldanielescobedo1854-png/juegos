class_name Puerta extends Node3D
## Un hueco del plano: puerta batiente, corredera, reja, ventana o arco.
var h: Dictionary
var id: String
var hojas: Array[Node3D] = []
var signos: Array[float] = []
var ang := 0.0          # 0 cerrada .. 1 abierta
var meta := 0.0
var sentido := 1.0
var s0 := 1.0
var _auto := true
var bloqueada := false
var fija := false
var muro: Node3D = null
var _vel := 0.0
var _mov := false
var mundo: Node

const APERTURA := 1.72

func monta(d: Dictionary, w: Node) -> void:
	h = d; id = d.id; mundo = w; name = "P_" + id
	position = Vector3(d.pos, d.y + d.alf, d.en) if d.eje == "z" else Vector3(d.en, d.y + d.alf, d.pos)
	if d.eje == "x": rotation.y = PI * 0.5
	var t: String = d.tipo; bloqueada = d.llave != ""
	var p := MallaP.new(); var W: float = d.w; var H: float = d.h
	if t == "arco": _marco(p, "madera", 0.05); _pon(p.malla(), self); fija = true; return
	if t in ["ventana", "tapiada", "espejo"]: _ventana(t); fija = true; return
	if t == "reja": _reja(p); fija = true; return
	if t == "ascensor": _ascensor(); return
	var mm := "metal_verde" if t.begins_with("metal") else ("blanco" if t.begins_with("clinica") else ("tablas" if t == "tablon" else "madera"))
	_marco(p, mm, 0.06); _pon(p.malla(), self)
	var doble: bool = t in ["doble", "doble_v", "clinica2", "metal2"]
	for s in ([-1.0, 1.0] if doble else [-1.0]):
		var n := AnimatableBody3D.new(); n.sync_to_physics = false; n.collision_layer = 3; n.collision_mask = 0; n.position.x = s * (W * 0.5 - 0.012); add_child(n)
		var lw := (W * 0.5 if doble else W) - 0.024; var lp := MallaP.new(); _hoja(lp, t, lw, H - 0.02, -s); _pon(lp.malla(), n); if t == "clinica" or t == "clinica2" or t == "vaiven" or t == "doble": _cristal(n, t, lw, H, -s)
		var c := CollisionShape3D.new(); var b := BoxShape3D.new(); b.size = Vector3(lw, H - 0.03, 0.06); c.shape = b; c.position = Vector3(-s * lw * 0.5, H * 0.5, 0); n.add_child(c); n.set_meta("obj", self); hojas.append(n); signos.append(s)
	# por defecto se abre hacia la segunda sala, nunca hacia el pasillo
	var sa: Dictionary = Plano.salas[d.a]; s0 = -1.0 if ((sa.z0 + sa.z1) * 0.5 < d.en if d.eje == "z" else (sa.x0 + sa.x1) * 0.5 < d.en) else 1.0
	sentido = s0
	if d.has("n"): _placa(d.n)
	if d.get("abre", 0.0) > 0: ang = clampf(d.abre / APERTURA, 0, 1); meta = ang
	pon_muro()
	_aplica()

## el tabique de ladrillo que hay detras de algunas puertas
func pon_muro() -> void:
	if muro or not h.get("muro", false): return
	var W: float = h.w; var H: float = h.h; var d := h
	muro = StaticBody3D.new(); var mp := MallaP.new(); mp.quad("ladrillo", Vector3(-W * 0.5, H, 0), Vector3(W * 0.5, H, 0), Vector3(W * 0.5, 0, 0), Vector3(-W * 0.5, 0, 0), Vector3.BACK); _pon(mp.malla(), muro)
	muro.position = (Vector3(0, 0, -0.1) if d.eje == "x" and d.a == "C0" and d.b == "" else Vector3(0, 0, 0.1)); muro.rotation.y = 0.0 if muro.position.z < 0 else PI
	var c := CollisionShape3D.new(); var b := BoxShape3D.new(); b.size = Vector3(W, H, 0.1); c.shape = b; c.position.y = H * 0.5; muro.add_child(c); add_child(muro)

func _pon(m: ArrayMesh, padre: Node3D) -> MeshInstance3D:
	var n := MeshInstance3D.new(); n.mesh = m
	for i in m.get_surface_count():
		var k := m.surface_get_name(i); m.surface_set_material(i, Materiales.de(k if k in ["vidrio", "vidrio_claro", "espejo"] or k.begins_with("papel") else k + "|PUERTA"))
	padre.add_child(n); return n

func _marco(p: MallaP, m: String, g: float) -> void:
	var W: float = h.w; var H: float = h.h
	for z in [-0.125, 0.125]:
		for s in [-1, 1]: p.caja(m, Vector3(s * (W * 0.5 + 0.035), H * 0.5 + 0.03, z), Vector3(0.09, H + 0.06, 0.03))
		p.caja(m, Vector3(0, H + 0.035, z), Vector3(W + 0.16, 0.09, 0.03))

func _hoja(p: MallaP, t: String, w: float, H: float, s: float) -> void:
	var x := s * w * 0.5; var g := 0.045
	if t.begins_with("color:"):
		var c := t.get_slice(":", 1); var m: String = {"blanco": "blancop"}.get(c, c); p.caja(m, Vector3(x, H * 0.5, 0), Vector3(w, H, g)); for z in [-1, 1]: p.caja("blancop", Vector3(x, H * 0.72, z * 0.024), Vector3(w * 0.62, 0.02, 0.004)); p.caja("blancop", Vector3(x, H * 0.30, z * 0.024), Vector3(w * 0.62, 0.02, 0.004))
	elif t.begins_with("metal"):
		p.caja("metal_verde", Vector3(x, H * 0.5, 0), Vector3(w, H, 0.05)); for y in [0.25, 0.75]: p.caja("metal_verde", Vector3(x, H * y, 0), Vector3(w * 0.8, H * 0.36, 0.062))
		for y in [0.3, H - 0.3]: p.caja("oxido", Vector3(s * 0.05, y, 0), Vector3(0.12, 0.1, 0.07))
	elif t.begins_with("clinica"):
		p.caja("blanco", Vector3(x, 0.6, 0), Vector3(w, 1.2, g)); p.caja("blanco", Vector3(x, 1.75 + (H - 2.03) * 0.5, 0), Vector3(w, H - 1.72, g)); var o := 0.17
		p.caja("blanco", Vector3(s * (w * 0.5 - (w * 0.5 + o) * 0.5) , 1.46, 0), Vector3(w * 0.5 - o, 0.52, g)); p.caja("blanco", Vector3(s * (w * 0.5 + (w * 0.5 + o) * 0.5), 1.46, 0), Vector3(w * 0.5 - o, 0.52, g))
		for z in [-1, 1]: p.caja("acero", Vector3(x, 0.17, z * 0.025), Vector3(w * 0.96, 0.3, 0.004))
	elif t == "tablon": for i in 5: p.caja("tablas", Vector3(s * w * (i + 0.5) / 5, H * 0.5, 0), Vector3(w / 5 - 0.006, H, 0.03)); p.caja("tablas", Vector3(x, 0.4 + (i % 2) * 1.25, 0.028), Vector3(w * 0.94, 0.12, 0.025))
	elif t in ["doble", "vaiven"]:
		var y0 := 1.05; var y1 := H - 0.18; p.caja("puerta_madera", Vector3(x, y0 * 0.5, 0), Vector3(w, y0, g)); p.caja("puerta_madera", Vector3(x, (y1 + H) * 0.5, 0), Vector3(w, H - y1, g)); for k in [0.06, w - 0.06]: p.caja("puerta_madera", Vector3(s * k, (y0 + y1) * 0.5, 0), Vector3(0.12, y1 - y0, g))
		p.caja("laton", Vector3(x, 0.14, 0), Vector3(w * 0.94, 0.2, g + 0.006))
	else:
		p.caja("puerta_madera", Vector3(x, H * 0.5, 0), Vector3(w, H, 0.032)); for k in [0.055, w - 0.055]: p.caja("puerta_madera", Vector3(s * k, H * 0.5, 0), Vector3(0.11, H, g))
		for y in [0.1, H * 0.47, H - 0.06]: p.caja("puerta_madera", Vector3(x, y, 0), Vector3(w - 0.2, 0.2 if y < 1.5 else 0.12, g))
	# manilla
	if t in ["doble_v", "clinica2", "vaiven", "doble", "metal2"]:
		for z in [-1, 1]: p.tubo("laton" if t != "clinica2" else "cromo", [Vector3(s * (w - 0.09), 0.92, z * 0.03), Vector3(s * (w - 0.09), 0.92, z * 0.075), Vector3(s * (w - 0.09), 1.22, z * 0.075), Vector3(s * (w - 0.09), 1.22, z * 0.03)], 0.011, 6)
	else:
		for z in [-1, 1]: p.caja("laton", Vector3(s * (w - 0.07), 1.0, z * 0.028), Vector3(0.045, 0.17, 0.008)); p.tubo("laton", [Vector3(s * (w - 0.07), 1.02, z * 0.03), Vector3(s * (w - 0.07), 1.02, z * 0.07), Vector3(s * (w - 0.19), 1.02, z * 0.07)], 0.009, 6)

func _cristal(n: Node3D, t: String, w: float, H: float, s: float) -> void:
	var p := MallaP.new(); var x := s * w * 0.5; var a := 0.17; var y0 := 1.2; var y1 := 1.72
	if t in ["doble", "vaiven"]: a = w * 0.5 - 0.12; y0 = 1.05; y1 = H - 0.2
	p.quad("vidrio", Vector3(x - a, y1, 0), Vector3(x + a, y1, 0), Vector3(x + a, y0, 0), Vector3(x - a, y0, 0), Vector3.BACK, [Vector2(0, 0), Vector2(0.5, 0), Vector2(0.5, 1), Vector2(0, 1)]); _pon(p.malla(), n).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func _placa(n: String) -> void:
	var g := 0.15 if n.length() <= 2 else 0.5; var q := Modelos.nodo("papel:p_" + n); var a: Dictionary = Plano.salas[h.a]
	var z := 1.0 if (h.eje == "z" and a.z0 >= h.en - 0.01) or (h.eje == "x" and a.x0 >= h.en - 0.01) else -1.0
	q.scale = Vector3.ONE * g; q.position = Vector3(0, h.h - 0.36, z * 0.03) if n.length() <= 2 else Vector3(0, h.h + 0.22, z * 0.146); q.rotation.y = 0.0 if z > 0 else PI
	if n.length() <= 2 and hojas.size() > 0: hojas[0].add_child(q); q.position.x = h.w * 0.5
	else: add_child(q)

func _ventana(t: String) -> void:
	var W: float = h.w; var H: float = h.h; var p := MallaP.new(); var m := "madera" if t != "espejo" else "metal_gris"
	for s in [-1, 1]: p.caja(m, Vector3(s * (W * 0.5 - 0.025), H * 0.5, 0), Vector3(0.05, H, 0.09))
	for y in [0.025, H - 0.025]: p.caja(m, Vector3(0, y, 0), Vector3(W, 0.05, 0.09))
	if t == "ventana": for i in 2: p.caja(m, Vector3(-W / 6 + i * W / 3, H * 0.5, 0), Vector3(0.035, H, 0.05)); p.caja(m, Vector3(0, H * 0.5, 0), Vector3(W, 0.035, 0.05))
	if t == "tapiada": for i in 5: p.caja("contra", Vector3(0.02 * (i % 3 - 1), H * (i + 0.5) / 5, 0.08 * (1 if i % 2 == 0 else -1)), Vector3(W + 0.1, H / 5 - 0.025, 0.022), Basis(Vector3.BACK, [0.03, -0.02, 0.05, -0.04, 0.015][i])); 
	_pon(p.malla(), self); var g := MallaP.new(); g.quad("vidrio" if t != "espejo" else "vidrio_claro", Vector3(-W * 0.5, H, 0), Vector3(W * 0.5, H, 0), Vector3(W * 0.5, 0, 0), Vector3(-W * 0.5, 0, 0), Vector3.BACK, [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]); _pon(g.malla(), self).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var b := StaticBody3D.new(); var c := CollisionShape3D.new(); var bs := BoxShape3D.new(); bs.size = Vector3(W, H, 0.12); c.shape = bs; c.position.y = H * 0.5; b.add_child(c); add_child(b)

func _reja(p: MallaP) -> void:
	for i in 13: p.cil("oxido", Vector3(-h.w * 0.5 + h.w * i / 12, 0, 0), Vector3(-h.w * 0.5 + h.w * i / 12, h.h, 0), 0.014, 0.014, 6)
	for y in [0.15, 1.1, 2.05]: p.caja("oxido", Vector3(0, y, 0), Vector3(h.w, 0.05, 0.025))
	_pon(p.malla(), self); var b := StaticBody3D.new(); var c := CollisionShape3D.new(); var bs := BoxShape3D.new(); bs.size = Vector3(h.w, h.h, 0.08); c.shape = bs; c.position.y = h.h * 0.5; b.add_child(c); add_child(b)

func _ascensor() -> void:
	var p := MallaP.new(); _marco(p, "acero", 0.06); _pon(p.malla(), self)
	for s in [-1.0, 1.0]:
		var n := AnimatableBody3D.new(); n.sync_to_physics = false; n.collision_layer = 1; n.collision_mask = 0; add_child(n); var lp := MallaP.new(); var w: float = h.w * 0.5; lp.caja("metal_gris", Vector3(s * w * 0.5, h.h * 0.5, 0), Vector3(w, h.h, 0.04)); lp.caja("negro", Vector3(s * 0.006, h.h * 0.5, 0), Vector3(0.012, h.h, 0.044)); _pon(lp.malla(), n)
		var c := CollisionShape3D.new(); var b := BoxShape3D.new(); b.size = Vector3(w, h.h, 0.05); c.shape = b; c.position = Vector3(s * w * 0.5, h.h * 0.5, 0); n.add_child(c); hojas.append(n); signos.append(s)

# --- estado ----------------------------------------------------------------
func cerrada() -> bool: return not fija and ang < 0.02
func transparente() -> bool: return fija or ang > 0.02 or h.tipo in ["doble", "clinica", "clinica2", "vaiven"]
func es_ascensor() -> bool: return h.tipo == "ascensor"

func quita_muro() -> void: if muro: muro.queue_free(); muro = null

func texto() -> String:
	if fija or es_ascensor(): return ""
	return "Cerrar" if meta > 0.3 else "Abrir"

func usar(j: Node3D) -> void:
	if fija or es_ascensor(): return
	if bloqueada and not _desbloquea(): return
	if meta > 0.3: cierra(); return
	var l := to_local(j.global_position); sentido = 1.0 if l.z > 0 else -1.0
	_auto = false; abre(); _auto = true; if h.get("muro", false) and muro: Partida.marca("vio_muro_" + id)

func _desbloquea() -> bool:
	var L: String = h.llave
	if L == "barra": 
		var l := to_local(mundo.jugador.global_position)
		if (l.z < 0) == (h.eje == "z") and false: return false
		if mundo.sala_j != "EXT": bloqueada = false; Sonido.en("puerta_metal", global_position, -2); Partida.aviso.emit("La barra cede. Ahora se puede salir por aquí."); return true
	elif L.begins_with("llave_") and Partida.tiene(L): bloqueada = false; Sonido.en("llaves", global_position); Partida.marca("abrio_" + id); return true
	elif L == "recuento" and Partida.m("recuento"): return true
	Sonido.en("puerta_bloq", global_position, -3, randf_range(0.94, 1.06)); mundo.jugador.empuja_mano()
	var t := {"nunca": "No cede. Hay algo pesado apoyado al otro lado.", "energia": "Cerradura eléctrica. Sin corriente.", "botones": "Una cerradura infantil: cuatro botones de colores.", "codigo": "Cerrada. Hay un teclado al lado.", "barra": "Sólo abre desde dentro.", "recuento": "Cerrada. El cristal está pintado por fuera."}
	Partida.aviso.emit(t.get(L, "Cerrada con llave.")); Partida.marca("probo_" + id); return false

func abre(vel := 1.0) -> void:
	if fija or meta >= 1.0: return
	if _auto and ang < 0.02: sentido = s0
	meta = 1.0; _vel = vel; _mov = true; var m: bool = h.tipo.begins_with("metal")
	Sonido.en("puerta_metal" if m else ("ascensor_puerta" if es_ascensor() else "puerta_abrir_%d" % randi_range(1, 2)), global_position + Vector3.UP, -5, randf_range(0.9, 1.08)); mundo.sucia = true; Partida.puertas[id] = {"a": 1.0, "s": sentido, "b": bloqueada}

func cierra(vel := 1.0, son := "") -> void:
	if fija or meta <= 0.0: return
	meta = 0.0; _vel = vel; _mov = true; var m: bool = h.tipo.begins_with("metal")
	Sonido.en(son if son != "" else ("puerta_metal_cierra" if m else ("ascensor_puerta" if es_ascensor() else "puerta_cerrar_%d" % randi_range(1, 2))), global_position + Vector3.UP, -4, randf_range(0.92, 1.06)); Partida.puertas[id] = {"a": 0.0, "s": sentido, "b": bloqueada}

func pon(a: float, s := 1.0, b := false) -> void: ang = a; meta = a; sentido = s; bloqueada = b; _aplica()

func _physics_process(dt: float) -> void:
	if not _mov: return
	var d := meta - ang; var v := (1.25 if es_ascensor() else 1.5) * _vel * (0.35 + 1.1 * sin(PI * clampf(ang, 0.04, 0.96)))
	ang = move_toward(ang, meta, v * dt); _aplica()
	if absf(d) < 0.001: _mov = false; mundo.sucia = true

func _aplica() -> void:
	# abierta no estorba: solo sigue respondiendo a la mano
	for x in hojas: if x is AnimatableBody3D and not es_ascensor(): x.collision_layer = 3 if ang < 0.22 else 2
	for i in hojas.size():
		if es_ascensor(): hojas[i].position.x = signos[i] * ang * h.w * 0.47
		else: hojas[i].rotation.y = -signos[i] * sentido * ang * APERTURA
