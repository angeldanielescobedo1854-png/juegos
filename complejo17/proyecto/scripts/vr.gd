class_name ModoVR extends Node
## Modo VR para visores moviles: dos camaras paralelas y seguimiento de la cabeza con los sensores del telefono.
## Es una capa aparte: con el modo apagado no hay vistas, ni sensores activos, ni nada que cambie el juego.
##
## Proyeccion: cada ojo llena su mitad de la pantalla. El centro de la lente no es el de la mitad: queda hacia la nariz, por eso
## el frustum es asimetrico (mas campo hacia fuera). Las dos camaras son paralelas, asi que lo que esta en el infinito cae en el
## centro de ambas lentes y la profundidad sale solo de la distancia entre camaras (1 unidad = 1 m).
signal estado_cambiado
enum {APAGADO, PERMISO, PROBANDO, ENCENDIDO}
const FOCO := 0.8            # media altura de pantalla / distancia a la lente
const K1 := 0.441            # distorsion de la lente (visor Cardboard)
const K2 := 0.156
const LENTE := 0.61          # centro de la lente dentro de cada mitad, contando desde fuera
const NITIDEZ := 0.8         # resolucion de cada ojo respecto a la pantalla en el centro
const CAMPO_CABEZA := 104.0  # la camara central solo decide que salas son visibles: algo mas ancha que los ojos
const PRUEBA_SEG := 2.0
const TEXTO_M := 1.6         # distancia aparente de los textos
var P: Principal
var estado := APAGADO
var mensaje := ""
var vista := false           # se esta mostrando la imagen doble
var fuente := Callable()     # solo para pruebas: devuelve {giro, abajo} o {q}
var _sv: Array[SubViewport] = []
var _cam: Array[Camera3D] = []
var _ojo: Array[TextureRect] = []
var _tex: Array[Control] = []
var _panel: Control
# menus: se dibujan una vez en _sv_m y cada ojo los ve en una pantalla que flota delante
const HOJA := Vector2(840, 640) # medida del menu
const HOJA_M := 2.1              # ancho aparente, a TEXTO_M metros
var _sv_m: SubViewport
var _pan: Array[ColorRect] = []
var _ancla := Basis.IDENTITY     # hacia donde esta la pantalla
var _centra := false
var _menu_ant := ""
var _d := 0.0
var _zona := Rect2()
var _t := 0.0
var _web := false
var _q := Quaternion.IDENTITY       # movil -> mundo
var _qs := Quaternion.IDENTITY      # suavizada
var _montura := Quaternion.IDENTITY # inclinacion del movil dentro del visor
var _hay := false
var _sesgo := Vector3.ZERO
var _calma := 0.0
var _desvio := 0.0
var _ultima := 0.0
var _enlaza := false
var _cuenta := 0.0
var _dedo := -1
var _pulsado := 0.0

## segunda pasada del cuadro: coloca los dos ojos cuando la cabeza ya esta en su sitio
class Pasada extends Node:
	var vr: ModoVR
	func _process(_dt: float) -> void: vr._coloca_ojos()

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS; process_priority = -50; _web = OS.has_feature("web")
	var s := Pasada.new(); s.vr = self; s.process_mode = Node.PROCESS_MODE_ALWAYS; s.process_priority = 100; add_child(s)

# --- encender y apagar -----------------------------------------------------
func pide(si: bool) -> void:
	if not si: apaga(""); return
	if estado != APAGADO: return
	_hay = false; _t = 0.0; _q = Quaternion.IDENTITY; _qs = _q; _montura = _q; _sesgo = Vector3.ZERO; _calma = 0.0; _enlaza = true; mensaje = "Buscando los sensores…"; estado = PROBANDO
	if _web and not fuente.is_valid(): JavaScriptBridge.eval("window.sensorVR && window.sensorVR.empieza()", true)
	estado_cambiado.emit()

func apaga(motivo: String) -> void:
	var antes := estado; estado = APAGADO; mensaje = motivo; _oculta()
	if _web and antes != APAGADO: JavaScriptBridge.eval("window.sensorVR && window.sensorVR.para()", true)
	if Ajustes.v.vr: Ajustes.pon("vr", false)
	estado_cambiado.emit()

func toca() -> bool: return estado == ENCENDIDO and P.estado != Principal.CARGA
func calibra() -> void: _cuenta = 5.0

func _listo() -> void:
	estado = ENCENDIDO; mensaje = "Activado. Coloca el móvil en el visor y mira al frente."; calibra(); Ajustes.pon("vr", true); estado_cambiado.emit()

# --- cada cuadro -----------------------------------------------------------
func _process(dt: float) -> void:
	if estado == APAGADO: return
	var paso := minf(dt, 0.1); var bien := _lee(paso)
	if estado != ENCENDIDO:
		if bien: _listo()
		elif estado == PERMISO and P.jugando(): apaga("Faltó permitir los sensores. El modo VR sigue desactivado.")
		elif estado == PROBANDO:
			_t += dt; if _t > PRUEBA_SEG: apaga("Este dispositivo no tiene giroscopio o no deja usarlo. El modo VR sigue desactivado.")
		return
	var ver := toca()
	if ver and not vista: _muestra()
	elif vista and not ver: _oculta()
	if not vista: return
	# suavizado adaptable: quieto filtra el temblor, en movimiento no anade retraso
	var a := _qs.angle_to(_q); _qs = _qs.slerp(_q, 1.0 - exp(-paso * lerpf(16.0, 75.0, smoothstep(0.002, 0.035, a)))).normalized()
	_mueve_cabeza(paso); _mueve_menu(paso)
	if _dedo >= 0:
		_pulsado += dt
		if _pulsado > 0.8 and P.jugando(): _dedo = -1; P.pausa()

func _mueve_cabeza(dt: float) -> void:
	var j := P.jugador
	if _cuenta > 0.0 and P.jugando() and P.ui.negro.color.a < 0.1:
		_cuenta -= dt; if _cuenta <= 0.0: _fija_frente()
	var e := Basis(_qs * _montura).get_euler(EULER_ORDER_YXZ)
	if _enlaza: _desvio = j.guinada - e.y; _enlaza = false
	else: _desvio += angle_difference(_ultima, j.guinada) # giros del propio juego o del mando
	_ultima = wrapf(e.y + _desvio, -PI, PI); j.guinada = _ultima; j.cabeceo = e.x; j.alabeo = e.z

## lo que se mira ahora pasa a ser el frente nivelado
func _fija_frente() -> void:
	var y := Basis(_qs).get_euler(EULER_ORDER_YXZ).y; var inc := Quaternion(Vector3.UP, y).inverse() * _qs
	_montura = inc.inverse() if inc.get_angle() < deg_to_rad(35) else Quaternion.IDENTITY; _enlaza = true

# --- sensores --------------------------------------------------------------
func _lee(dt: float) -> bool:
	if fuente.is_valid():
		var d: Dictionary = fuente.call(); if d.has("q"): _q = d.q; return true
		if d.has("giro"): return _integra(d.giro, d.abajo, dt)
		return false
	if _web: return _lee_web()
	var g := Input.get_gravity(); if g.length() < 1.0: g = Input.get_accelerometer()
	return _integra(Input.get_gyroscope(), g, dt)

## integra el giroscopio y usa la gravedad para que arriba y abajo no deriven
func _integra(w: Vector3, abajo: Vector3, dt: float) -> bool:
	if w == Vector3.ZERO and not _hay: return false # un giroscopio real siempre tiene algo de ruido
	var grav := abajo.length() > 7.0 and abajo.length() < 12.5
	if not _hay: _hay = true; _q = Quaternion(abajo.normalized(), Vector3.DOWN) if grav and abajo.normalized().dot(Vector3.UP) < 0.999 else Quaternion.IDENTITY; _qs = _q
	if (w - _sesgo).length() < 0.025: _calma += dt
	else: _calma = 0.0
	if _calma > 1.0: _sesgo = _sesgo.lerp(w, minf(dt * 0.5, 1.0)).limit_length(0.05)
	w -= _sesgo; var a := w.length() * dt
	if a > 0.000001: _q = (_q * Quaternion(w.normalized(), a)).normalized()
	if grav:
		var v := _q * abajo.normalized(); var eje := v.cross(Vector3.DOWN)
		if eje.length() > 0.0005: _q = (Quaternion(eje.normalized(), v.angle_to(Vector3.DOWN) * minf(dt * 0.7, 1.0)) * _q).normalized()
	return true

func _lee_web() -> bool:
	var s := str(JavaScriptBridge.eval("window.sensorVR ? window.sensorVR.lee() : ''", true))
	if s == "permiso":
		if estado == PROBANDO: estado = PERMISO; mensaje = "Toca «Permitir sensores»."; estado_cambiado.emit()
		return false
	if s == "negado": apaga("El navegador no dio permiso para usar los sensores. El modo VR sigue desactivado."); return false
	if s == "espera" and estado == PERMISO: estado = PROBANDO; _t = 0.0
	var n := s.split_floats(","); if n.size() < 4: return false
	var q := Quaternion(Basis.from_euler(Vector3(deg_to_rad(n[1]), deg_to_rad(n[0]), -deg_to_rad(n[2])), EULER_ORDER_YXZ)) # ejes del navegador
	_q = (q * Quaternion(Vector3.RIGHT, -PI * 0.5) * Quaternion(Vector3.BACK, -deg_to_rad(n[3]))).normalized()
	if not _hay: _hay = true; _qs = _q
	return true

# --- imagen ----------------------------------------------------------------
func _muestra() -> void:
	vista = true; _panel = ColorRect.new(); _panel.color = Color.BLACK; _panel.set_anchors_preset(Control.PRESET_FULL_RECT); _panel.mouse_filter = Control.MOUSE_FILTER_IGNORE; P.ui.raiz.add_child(_panel); P.ui.raiz.move_child(_panel, 0)
	for i in 2:
		var s := SubViewport.new(); s.render_target_update_mode = SubViewport.UPDATE_ALWAYS; s.gui_disable_input = true; s.size = Vector2i(64, 64); add_child(s); _sv.append(s)
		var c := Camera3D.new(); c.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; c.keep_aspect = Camera3D.KEEP_HEIGHT; s.add_child(c); c.current = true; _cam.append(c)
		var t := TextureRect.new(); t.texture = s.get_texture(); t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; t.stretch_mode = TextureRect.STRETCH_SCALE; t.mouse_filter = Control.MOUSE_FILTER_IGNORE; var m := ShaderMaterial.new(); m.shader = load("res://shaders/ojo.gdshader"); t.material = m; _panel.add_child(t); _ojo.append(t)
		var o := Control.new(); o.mouse_filter = Control.MOUSE_FILTER_IGNORE; o.draw.connect(_dibuja.bind(i)); _panel.add_child(o); _tex.append(o)
	for i in 2:
		var f := ColorRect.new(); f.mouse_filter = Control.MOUSE_FILTER_IGNORE; f.visible = false; var m := ShaderMaterial.new(); m.shader = load("res://shaders/panel_vr.gdshader"); f.material = m; _panel.add_child(f); _panel.move_child(f, _tex[i].get_index()); _pan.append(f)
	_sv_m = SubViewport.new(); _sv_m.size = Vector2i(HOJA * 1.75); _sv_m.size_2d_override = Vector2i(HOJA); _sv_m.size_2d_override_stretch = true; _sv_m.transparent_bg = true; _sv_m.disable_3d = true; _sv_m.render_target_update_mode = SubViewport.UPDATE_DISABLED; add_child(_sv_m)
	var mesa := Control.new(); mesa.set_anchors_preset(Control.PRESET_FULL_RECT); mesa.mouse_filter = Control.MOUSE_FILTER_IGNORE; mesa.theme = P.ui.raiz.theme; _sv_m.add_child(mesa)
	for f in _pan: (f.material as ShaderMaterial).set_shader_parameter("menu", _sv_m.get_texture())
	_menu_ant = ""; P.ui.muda(mesa)
	P.ui.tactil.suelta_todo(); _enlaza = true; _zona = Rect2(); get_viewport().disable_3d = true; P.ui._aplica(); _coloca_ojos()

func _oculta() -> void:
	if not vista: return
	vista = false; _dedo = -1; P.ui.muda(null); _sv_m.queue_free(); _sv_m = null; _pan.clear(); P._cam_t.fov = 52; get_viewport().disable_3d = false; _panel.queue_free(); for s in _sv: s.queue_free()
	_sv.clear(); _cam.clear(); _ojo.clear(); _tex.clear(); var j := P.jugador; j.alabeo = 0.0; j.cabeceo = clampf(j.cabeceo, -1.45, 1.45); j.cam.fov = Ajustes.v.fov
	P.ui._aplica(); P._ajuste("escala")

func _coloca_ojos() -> void:
	if not vista: return
	var j := P.jugador; var r := P.ui.raiz.size; var pv := get_viewport(); j.cam.fov = CAMPO_CABEZA; P._cam_t.fov = CAMPO_CABEZA
	var cab := _cabeza(); var de := P._cam_t if P.estado == Principal.TITULO else j.cam
	if P.estado == Principal.TITULO or get_tree().paused: de.global_basis = cab; if get_tree().paused: P.mundo._portales()
	_coloca_menu(cab)
	# zona util: toda la pantalla, salvo proporciones extremas
	var zona := Vector2(minf(r.x, r.y * 2.4), minf(r.y, r.x / 1.6)); var ini := (r - zona) * 0.5; var mitad := Vector2(zona.x * 0.5, zona.y); var u := zona.y * 0.5
	var fuera := lente(mitad.x * LENTE / u * FOCO); var dentro := lente(mitad.x * (1.0 - LENTE) / u * FOCO); var alto := lente(FOCO)
	if _zona != Rect2(ini, zona):
		_zona = Rect2(ini, zona); _d = zona.y
		for i in 2:
			var cx := mitad.x * (LENTE if i == 0 else 1.0 - LENTE); var m: ShaderMaterial = _ojo[i].material
			_ojo[i].position = ini + Vector2(mitad.x * i, 0); _ojo[i].size = mitad; _tex[i].size = Vector2(_d, _d); _tex[i].position = _ojo[i].position + Vector2(cx - u, 0)
			m.set_shader_parameter("medida", mitad); m.set_shader_parameter("centro", Vector2(cx, u)); m.set_shader_parameter("unidad", u); m.set_shader_parameter("foco", FOCO); m.set_shader_parameter("k", Vector2(K1, K2)); m.set_shader_parameter("borde", Vector3(fuera, dentro, alto) if i == 0 else Vector3(dentro, fuera, alto))
			var h: ShaderMaterial = _pan[i].material; _pan[i].position = _ojo[i].position; _pan[i].size = mitad; for k in ["medida", "centro", "unidad", "foco", "k"]: h.set_shader_parameter(k, m.get_shader_parameter(k))
	var den: float = u / FOCO * get_window().size.x / maxf(r.x, 1.0) * P._escala * NITIDEZ; var px := Vector2i(maxi(roundi((fuera + dentro) * den), 64), maxi(roundi(2.0 * alto * den), 64))
	var sep: float = clampf(Ajustes.v.vr_ipd, 55.0, 75.0) * 0.001
	for i in 2:
		if _sv[i].size != px: _sv[i].size = px
		_sv[i].msaa_3d = pv.msaa_3d; _sv[i].mesh_lod_threshold = pv.mesh_lod_threshold; _sv[i].positional_shadow_atlas_size = mini(pv.positional_shadow_atlas_size, 1024)
		var n := j.cam.near; _cam[i].set_frustum(2.0 * alto * n, Vector2((dentro - fuera) * (0.5 if i == 0 else -0.5) * n, 0), n, j.cam.far)
		_cam[i].global_transform = de.global_transform.translated_local(Vector3((float(i) - 0.5) * sep, 0, 0)) # paralelas: misma orientacion
		_tex[i].queue_redraw()

## desplazamiento en pantalla de algo situado a z metros, para que los textos no se vean dobles
func disparidad(z: float) -> float: return Ajustes.v.vr_ipd * 0.0005 / z / FOCO * _d * 0.5
## tangente del angulo que se ve, a traves de la lente, en un punto de la pantalla
static func lente(x: float) -> float: return x * (1.0 + x * x * (K1 + K2 * x * x))

func _dibuja(i: int) -> void:
	if get_tree().paused or P.estado == Principal.TITULO: return
	var su := P.ui._sub; if su.text != "": _linea(_tex[i], su.text, disparidad(TEXTO_M) * (1.0 if i == 0 else -1.0), 0.75 if P.ui.menu == null else 0.84, 0.034 * float(Ajustes.v.tam_sub), su.modulate.a)
	if P.ui.menu != null or P.estado != Principal.JUEGO: return
	var u := P.ui; var o := _tex[i]; var s := 1.0 if i == 0 else -1.0; var j := P.jugador; var c := Vector2(_d, _d) * 0.5
	var z := 2.5; if j.objetivo is Node3D: z = clampf((j.objetivo as Node3D).global_position.distance_to(j.cam.global_position), 0.5, 3.0)
	var m := c + Vector2(disparidad(z) * s, 0)
	if j.objetivo: o.draw_arc(m, _d * 0.011, 0, TAU, 20, Color(Interfaz.CREMA, 0.8), 1.5, true)
	else: o.draw_circle(m, maxf(_d * 0.003, 1.2), Color(Interfaz.CREMA, 0.45))
	var x := disparidad(TEXTO_M) * s
	if _cuenta > 0.0: _linea(o, "Mira al frente\n%d" % ceili(_cuenta), x, 0.30, 0.05, 1.0); _linea(o, "Para abrir el menú, mantén un dedo en la pantalla", x, 0.68, 0.032, 0.8); return
	_linea(o, j.texto_objetivo(), x, 0.56, 0.036, 1.0); _linea(o, u._aviso.text, x, 0.66, 0.034, u._aviso.modulate.a)
	_linea(o, u._guarda.text, x, 0.16, 0.028, u._guarda.modulate.a)
func _linea(o: Control, t: String, x: float, y: float, tam: float, a: float) -> void:
	if t == "" or a < 0.01: return
	var f := maxi(int(_d * tam), 8); var an := _d * 0.60; var p := Vector2((_d - an) * 0.5 + x, _d * y + f)
	o.draw_multiline_string_outline(P.ui.fx, p, t, HORIZONTAL_ALIGNMENT_CENTER, an, f, 4, 5, Color(0, 0, 0, 0.75 * a)); o.draw_multiline_string(P.ui.fx, p, t, HORIZONTAL_ALIGNMENT_CENTER, an, f, 4, Color(Interfaz.CREMA, a))

# --- menus -----------------------------------------------------------------
func _cabeza() -> Basis: var j := P.jugador; return Basis.from_euler(Vector3(j.cabeceo, j.guinada, j.alabeo), EULER_ORDER_YXZ)
## el menu se abre delante de donde se mira y se queda ahi, para poder recorrerlo con la cabeza; si se deja atras, vuelve
func _mueve_menu(dt: float) -> void:
	var u := P.ui; if u.menu == null: _menu_ant = ""; return
	var hacia := Basis.from_euler(Vector3(clampf(P.jugador.cabeceo, -0.45, 0.45), P.jugador.guinada, 0), EULER_ORDER_YXZ)
	if _menu_ant == "" or u.nombre == "titulo" and _menu_ant != "titulo": _ancla = hacia; _centra = false
	_menu_ant = u.nombre; var a := _ancla.get_rotation_quaternion().angle_to(hacia.get_rotation_quaternion())
	if a > 0.85: _centra = true
	elif a < 0.06: _centra = false
	if _centra: _ancla = Basis(_ancla.get_rotation_quaternion().slerp(hacia.get_rotation_quaternion(), 1.0 - exp(-dt * 4.0)))
	var y := Input.get_joy_axis(0, JOY_AXIS_RIGHT_Y) # la palanca derecha recorre las listas largas
	if absf(y) > 0.25: for s in u.menu.find_children("*", "ScrollContainer", true, false): s.scroll_vertical += int(y * dt * 900.0)

## la pantalla vista desde un ojo: centro, medio ancho y medio alto
func _hoja(i: int, cab: Basis) -> Array:
	var b := cab.inverse() * _ancla; var an := HOJA_M * 0.5 * (1.15 if P.ui.nombre == "doc" else 1.0); var ojo: float = (float(i) - 0.5) * clampf(Ajustes.v.vr_ipd, 55.0, 75.0) * 0.001
	return [b * Vector3(0, 0, -TEXTO_M) - Vector3(ojo, 0, 0), b.x * an, b.y * an * HOJA.y / HOJA.x]
func _coloca_menu(cab: Basis) -> void:
	var hay := P.ui.menu != null; _sv_m.render_target_update_mode = SubViewport.UPDATE_ALWAYS if hay else SubViewport.UPDATE_DISABLED
	for i in 2:
		_pan[i].visible = hay; if not hay: continue
		var h := _hoja(i, cab); var m: ShaderMaterial = _pan[i].material
		m.set_shader_parameter("c", h[0]); m.set_shader_parameter("x", h[1]); m.set_shader_parameter("y", h[2]); m.set_shader_parameter("tapa", 0.45 if P.ui.nombre == "titulo" else 0.78)

## punto de la pantalla del movil -> punto del menu, el mismo que se ve bajo el dedo
func _en_menu(p: Vector2) -> Vector2:
	var i := 0 if p.x < _ojo[1].position.x else 1; var u := _d * 0.5; var t := (p - _tex[i].position - Vector2(u, u)) / u * FOCO; var r := t.length_squared(); t *= 1.0 + r * (K1 + K2 * r)
	var h := _hoja(i, _cabeza()); var d := Vector3(t.x, -t.y, -1); var n: Vector3 = h[1].cross(h[2]); var e := d.dot(n); if absf(e) < 0.0001: return -HOJA
	var s: float = h[0].dot(n) / e; if s <= 0.0: return -HOJA
	var v: Vector3 = d * s - h[0]; return (Vector2(v.dot(h[1]) / h[1].length_squared(), -v.dot(h[2]) / h[2].length_squared()) * 0.5 + Vector2(0.5, 0.5)) * HOJA
func _pasa_al_menu(e: InputEvent) -> void:
	if e is InputEventMouse or e is InputEventScreenTouch or e is InputEventScreenDrag:
		var p := _en_menu(e.position); var n: InputEvent = e.duplicate()
		if e is InputEventMouse: n.global_position = p
		if e is InputEventMouseMotion or e is InputEventScreenDrag: n.relative = p - _en_menu(e.position - e.relative)
		n.position = p; _sv_m.push_input(n, true); get_viewport().set_input_as_handled()
	elif e is InputEventJoypadButton or e is InputEventJoypadMotion or e is InputEventKey:
		var v := get_viewport(); _sv_m.push_input(e, true); if _sv_m and _sv_m.is_input_handled(): v.set_input_as_handled()

# dejar un dedo quieto abre el menu: es la unica salida sin quitar los controles de siempre (mando, teclado)
func _input(e: InputEvent) -> void:
	if vista and P.ui.menu: _pasa_al_menu(e); return
	if not vista or not e is InputEventScreenTouch: return
	if e.pressed and P.jugando(): _dedo = e.index; _pulsado = 0.0
	elif not e.pressed and e.index == _dedo: _dedo = -1
