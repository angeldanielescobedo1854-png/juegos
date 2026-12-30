class_name Tactil extends Control
## Controles tactiles: palanca izquierda flotante, mirada a la derecha, botones que se pueden mover y escalar.
const BASE := {"usar": [Vector2(-0.17, -0.40), 62.0, "USAR"], "correr": [Vector2(-0.085, -0.60), 44.0, "CORRER"], "agachar": [Vector2(-0.075, -0.20), 44.0, "AGACHAR"], "linterna": [Vector2(-0.285, -0.17), 40.0, "LUZ"], "inventario": [Vector2(-0.17, -0.90), 32.0, "BOLSA"], "pausa": [Vector2(-0.055, -0.90), 32.0, "PAUSA"]}
var jugador: Jugador
var editando := false
var _dedos := {}            # indice -> {t:"palanca"/"mira"/boton, o, p}
var _pal := Vector2.ZERO
var _pal_o := Vector2.ZERO
var _fuente: Font
var correr := false
signal boton(n: String)
signal editado

func _ready() -> void: set_anchors_and_offsets_preset(PRESET_FULL_RECT); mouse_filter = MOUSE_FILTER_IGNORE; _fuente = load("res://assets/fonts/titulo.ttf")
func esc() -> float: return float(Ajustes.v.tam_botones) * clampf(size.y / 720.0, 0.8, 1.6)
func pos(n: String) -> Vector2:
	var q = Ajustes.v.pos_botones.get(n); var b: Vector2 = Vector2(q[0], q[1]) if q else BASE[n][0]; return Vector2(size.x + b.x * size.x, size.y + b.y * size.y)
func radio(n: String) -> float: return BASE[n][1] * esc()
func _en(p: Vector2) -> String:
	for n in BASE: if p.distance_to(pos(n)) < radio(n) * 1.18: return n
	return ""
func suelta_todo() -> void: _dedos.clear(); _pal = Vector2.ZERO; correr = false; if jugador: jugador.mov_tactil = Vector2.ZERO; jugador.corre_tactil = false

func _input(e: InputEvent) -> void:
	if not is_visible_in_tree() or not (e is InputEventScreenTouch or e is InputEventScreenDrag): return
	var p: Vector2 = e.position
	if e is InputEventScreenTouch:
		if e.pressed:
			var n := _en(p)
			if editando:
				if n != "": _dedos[e.index] = {"t": n}; get_viewport().set_input_as_handled()
			elif n != "": _dedos[e.index] = {"t": n}; _pulsa(n); get_viewport().set_input_as_handled()
			elif p.x < size.x * 0.42 and p.y > size.y * 0.18: _dedos[e.index] = {"t": "palanca"}; _pal_o = p; _pal = Vector2.ZERO
			else: _dedos[e.index] = {"t": "mira"}
		else: _suelta(e.index)
	elif _dedos.has(e.index):
		var t: String = _dedos[e.index].t
		if editando: Ajustes.v.pos_botones[t] = [clampf(p.x / size.x, 0.03, 0.97) - 1.0, clampf(p.y / size.y, 0.05, 0.95) - 1.0]; get_viewport().set_input_as_handled()
		elif t == "palanca":
			var r := 78.0 * esc(); _pal = (p - _pal_o) / r
			if _pal.length() > 1.0: _pal_o = p - _pal.normalized() * r; _pal = _pal.normalized()
			jugador.mov_tactil = _pal * smoothstep(0.08, 0.35, _pal.length())
		elif t == "mira": jugador.mira(e.relative * 0.0046 * float(Ajustes.v.sens_tactil) * (720.0 / maxf(size.y, 1.0)))
	queue_redraw()

func _pulsa(n: String) -> void:
	match n:
		"correr": correr = not correr; jugador.corre_tactil = correr
		"agachar": jugador.agacha_tactil = not jugador.agacha_tactil
		"usar": jugador.interactua()
		"linterna": jugador.alterna_linterna()
		_: boton.emit(n)
	Input.vibrate_handheld(12)
func _suelta(i: int) -> void:
	if not _dedos.has(i): return
	if _dedos[i].t == "palanca": _pal = Vector2.ZERO; jugador.mov_tactil = Vector2.ZERO; if correr: correr = false; jugador.corre_tactil = false
	if editando: Ajustes.guardar(); editado.emit()
	_dedos.erase(i)

func _process(_dt: float) -> void: if visible: queue_redraw()
func _draw() -> void:
	var a: float = Ajustes.v.op_botones; var cr := Color(0.86, 0.82, 0.70)
	for n in BASE:
		if not editando and (n == "usar" and (jugador == null or jugador.objetivo == null) or n == "linterna" and not Partida.m("linterna")): continue
		var p := pos(n); var r := radio(n); var on: bool = n == "correr" and correr or n == "agachar" and jugador and jugador.agacha_tactil or n == "usar"
		draw_circle(p, r, Color(0.04, 0.055, 0.05, 0.55 * a + 0.1)); draw_arc(p, r, 0, TAU, 40, Color(cr, a * (1.0 if on else 0.55)), 2.5 if on else 1.5, true); draw_arc(p, r * 0.88, 0, TAU, 40, Color(cr, a * 0.22), 1.0, true)
		var t: String = BASE[n][2]; var f := int(r * 0.34); var w := _fuente.get_string_size(t, 0, -1, f).x; if w > r * 1.6: f = int(f * r * 1.6 / w); w = r * 1.6
		draw_string(_fuente, p + Vector2(-w * 0.5, f * 0.36), t, 0, -1, f, Color(cr, minf(1.0, a * (1.5 if on else 1.15))))
	if editando: return
	var o := _pal_o if _pal != Vector2.ZERO or _dedos.values().any(func(d): return d.t == "palanca") else Vector2(size.x * 0.14, size.y * 0.74); var R := 78.0 * esc(); draw_arc(o, R, 0, TAU, 48, Color(cr, a * 0.4), 1.5, true); draw_circle(o + _pal * R, R * 0.40, Color(cr, a * 0.30)); draw_arc(o + _pal * R, R * 0.40, 0, TAU, 32, Color(cr, a * 0.7), 1.5, true)
