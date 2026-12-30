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
# altura del cuerpo: aceleracion vertical -> velocidad -> altura. La camara baja y sube lo mismo que el movil
const LIMITE := -0.45       # metros por debajo de estar de pie a partir de los que se esta agachado (pasos, velocidad, cuerpo)
const VUELVE := -0.30       # y por encima de los que se deja de estarlo
var _sube := NAN            # fuerza vertical medida, m/s2; en reposo vale el peso. NAN: sin acelerometro
var _peso := 0.0
var _peso_t := 0.0
var _f := 0.0               # medida suavizada
var _media := 0.0
var _reloj := 0
var _h := 0.0               # altura al empezar el movimiento actual; 0 es de pie
var _y := 0.0               # lo recorrido en el
var _vy := 0.0
var _tm := 0.0
var _resto := 0.0           # correccion pendiente, que se reparte para que no se note
var _parado := 0.0
var _llano := 0.0           # tiempo con una medida constante, aunque no coincida con el peso
var _ini_p := Vector3.ZERO  # recorrido, velocidad y tiempo al empezar a estar parado
var _ini_l := Vector3.ZERO
var _por_cuerpo := false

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
	_hay = false; _t = 0.0; _q = Quaternion.IDENTITY; _qs = _q; _montura = _q; _sesgo = Vector3.ZERO; _calma = 0.0; _enlaza = true; _sube = NAN; _peso_t = 0.0; _de_pie(); mensaje = "Buscando los sensores…"; estado = PROBANDO
	if _web and not fuente.is_valid(): JavaScriptBridge.eval("window.sensorVR && window.sensorVR.empieza()", true)
	estado_cambiado.emit()

func apaga(motivo: String) -> void:
	var antes := estado; estado = APAGADO; mensaje = motivo; _oculta()
	if _web and antes != APAGADO: JavaScriptBridge.eval("window.sensorVR && window.sensorVR.para()", true)
	if Ajustes.v.vr: Ajustes.pon("vr", false)
	estado_cambiado.emit()

func toca() -> bool: return estado == ENCENDIDO and P.estado in [Principal.JUEGO, Principal.MENU, Principal.FINAL]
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
	var ya := Time.get_ticks_usec(); _altura(minf(dt if fuente.is_valid() else (ya - _reloj) * 0.000001, 0.3)); _reloj = ya # reloj real: el del motor se frena si faltan cuadros
	if not get_tree().paused: _mueve_cabeza(paso)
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

func _de_pie() -> void: _h = 0.0; _y = 0.0; _vy = 0.0; _tm = 0.0; _resto = 0.0; _parado = 0.0; _llano = 0.0

## El movil no mide a que altura esta, pero si el tiron al bajar y al subir: integrandolo dos veces sale lo recorrido. En cada pausa se
## sabe que la velocidad es cero, y con eso se corrige el error de lo que se acaba de medir.
func _altura(dt: float) -> void:
	if is_nan(_sube): return
	if _peso_t < 1.0: # el primer segundo mide el peso (y el signo: iPhone lo da al reves)
		_peso = _sube if _peso_t == 0.0 else lerpf(_peso, _sube, minf(dt * 5.0, 1.0)); _media = _sube; _f = _sube; _peso_t += dt; _de_pie(); return
	_f = lerpf(_f, _sube, 1.0 - exp(-dt / 0.03)); var a := (_f - _peso) * signf(_peso)
	if absf(a) < 0.22: if _parado == 0.0: _ini_p = Vector3(_y, _vy, _tm)
	_parado = _parado + dt if absf(a) < 0.22 else 0.0
	var igual := absf(_f - _media) < 0.16; if igual and _llano == 0.0: _ini_l = Vector3(_y, _vy, _tm)
	_llano = _llano + dt if igual else 0.0; _media = lerpf(_media, _f, 1.0 - exp(-dt * 8.0))
	if _parado > 0.3 and absf(_vy) < 0.35 or _parado > 0.9: _peso = lerpf(_peso, _f, minf(dt * 2.0, 1.0)); _asienta(_ini_p)
	elif _llano > 0.6: _peso = _media; _asienta(_ini_l) # nadie acelera igual tanto rato: es error del sensor
	elif _tm > 5.0: _peso = _media; _asienta(Vector3.ZERO)
	else: _vy += a * dt; _y += _vy * dt; _tm += dt
	if _tm == 0.0: # en reposo, los restos pequenos vuelven a cero sin que se note
		if _h > VUELVE * 0.75: _h = move_toward(_h, 0.0, dt * 0.06)
	_resto *= exp(-dt * 4.0); if _cuenta > 0.0: _de_pie()
	var j := P.jugador; if _por_cuerpo and not j.agacha_tactil: _por_cuerpo = false; _de_pie() # se levanto con el boton: vuelve a contar desde aqui
	j.cuerpo = clampf(_h + _y + _resto, -1.2, 0.12); j.sigue_cuerpo = true
	if not P.jugando(): return
	if j.cuerpo < LIMITE and not _por_cuerpo: j.agacha_tactil = true; _por_cuerpo = true
	elif j.cuerpo > VUELVE and _por_cuerpo: j.agacha_tactil = false; _por_cuerpo = false
	j.por_cuerpo = _por_cuerpo

## fin de un movimiento: la velocidad que sobra delata el error de lo recorrido
func _asienta(ini: Vector3) -> void:
	if _tm == 0.0: return
	var ve := _h + _y + _resto; var fin := _h + ini.x - clampf(ini.y * ini.z * 0.5, -0.3, 0.3)
	if _h < VUELVE and fin - _h > absf(_h) * 0.7 or fin > 0.0: fin = 0.0 # se ha puesto de pie
	_h = clampf(fin, -1.2, 0.0); _resto = clampf(ve, -1.2, 0.12) - _h; _y = 0.0; _vy = 0.0; _tm = 0.0

## lo que se mira ahora pasa a ser el frente nivelado
func _fija_frente() -> void:
	var y := Basis(_qs).get_euler(EULER_ORDER_YXZ).y; var inc := Quaternion(Vector3.UP, y).inverse() * _qs
	_montura = inc.inverse() if inc.get_angle() < deg_to_rad(35) else Quaternion.IDENTITY; _enlaza = true

# --- sensores --------------------------------------------------------------
func _lee(dt: float) -> bool:
	if fuente.is_valid():
		var d: Dictionary = fuente.call(); if d.has("q"): _q = d.q; return true
		if d.has("sube"): _sube = -(_q * (d.sube as Vector3)).y
		if d.has("giro"): return _integra(d.giro, d.abajo, dt)
		return false
	if _web: return _lee_web()
	var g := Input.get_gravity(); if g.length() < 1.0: g = Input.get_accelerometer()
	var ok := _integra(Input.get_gyroscope(), g, dt); var ac := Input.get_accelerometer(); if ac != Vector3.ZERO: _sube = -(_q * ac).y
	return ok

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
	if n.size() > 4: _sube = n[4]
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
	P.ui.tactil.suelta_todo(); _enlaza = true; _zona = Rect2(); get_viewport().disable_3d = true; P.ui._aplica(); _coloca_ojos()

func _oculta() -> void:
	if not vista: return
	vista = false; _dedo = -1; get_viewport().disable_3d = false; _panel.queue_free(); for s in _sv: s.queue_free()
	_sv.clear(); _cam.clear(); _ojo.clear(); _tex.clear(); var j := P.jugador; if _por_cuerpo: j.agacha_tactil = false; _por_cuerpo = false
	j.sigue_cuerpo = false; j.por_cuerpo = false; j.cuerpo = 0.0; _de_pie()
	j.alabeo = 0.0; j.cabeceo = clampf(j.cabeceo, -1.45, 1.45); j.cam.fov = Ajustes.v.fov
	P.ui._aplica(); P._ajuste("escala")

func _coloca_ojos() -> void:
	if not vista: return
	var j := P.jugador; var r := P.ui.raiz.size; var pv := get_viewport(); j.cam.fov = CAMPO_CABEZA
	# zona util: toda la pantalla, salvo proporciones extremas
	var zona := Vector2(minf(r.x, r.y * 2.4), minf(r.y, r.x / 1.6)); var ini := (r - zona) * 0.5; var mitad := Vector2(zona.x * 0.5, zona.y); var u := zona.y * 0.5
	var fuera := lente(mitad.x * LENTE / u * FOCO); var dentro := lente(mitad.x * (1.0 - LENTE) / u * FOCO); var alto := lente(FOCO)
	if _zona != Rect2(ini, zona):
		_zona = Rect2(ini, zona); _d = zona.y
		for i in 2:
			var cx := mitad.x * (LENTE if i == 0 else 1.0 - LENTE); var m: ShaderMaterial = _ojo[i].material
			_ojo[i].position = ini + Vector2(mitad.x * i, 0); _ojo[i].size = mitad; _tex[i].size = Vector2(_d, _d); _tex[i].position = _ojo[i].position + Vector2(cx - u, 0)
			m.set_shader_parameter("medida", mitad); m.set_shader_parameter("centro", Vector2(cx, u)); m.set_shader_parameter("unidad", u); m.set_shader_parameter("foco", FOCO); m.set_shader_parameter("k", Vector2(K1, K2)); m.set_shader_parameter("borde", Vector3(fuera, dentro, alto) if i == 0 else Vector3(dentro, fuera, alto))
	var den: float = u / FOCO * get_window().size.x / maxf(r.x, 1.0) * P._escala * NITIDEZ; var px := Vector2i(maxi(roundi((fuera + dentro) * den), 64), maxi(roundi(2.0 * alto * den), 64))
	var sep: float = clampf(Ajustes.v.vr_ipd, 55.0, 75.0) * 0.001; var quieto: bool = get_tree().paused or P.ui.menu != null
	for i in 2:
		if _sv[i].size != px: _sv[i].size = px
		_sv[i].msaa_3d = pv.msaa_3d; _sv[i].mesh_lod_threshold = pv.mesh_lod_threshold; _sv[i].positional_shadow_atlas_size = mini(pv.positional_shadow_atlas_size, 1024)
		_sv[i].render_target_update_mode = SubViewport.UPDATE_DISABLED if quieto else SubViewport.UPDATE_ALWAYS
		var n := j.cam.near; _cam[i].set_frustum(2.0 * alto * n, Vector2((dentro - fuera) * (0.5 if i == 0 else -0.5) * n, 0), n, j.cam.far)
		_cam[i].global_transform = j.cam.global_transform.translated_local(Vector3((float(i) - 0.5) * sep, 0, 0)) # paralelas: misma orientacion
		_tex[i].queue_redraw()

## desplazamiento en pantalla de algo situado a z metros, para que los textos no se vean dobles
func disparidad(z: float) -> float: return Ajustes.v.vr_ipd * 0.0005 / z / FOCO * _d * 0.5
## tangente del angulo que se ve, a traves de la lente, en un punto de la pantalla
static func lente(x: float) -> float: return x * (1.0 + x * x * (K1 + K2 * x * x))

func _dibuja(i: int) -> void:
	if get_tree().paused or P.ui.menu != null or P.estado != Principal.JUEGO: return
	var u := P.ui; var o := _tex[i]; var s := 1.0 if i == 0 else -1.0; var j := P.jugador; var c := Vector2(_d, _d) * 0.5
	var z := 2.5; if j.objetivo is Node3D: z = clampf((j.objetivo as Node3D).global_position.distance_to(j.cam.global_position), 0.5, 3.0)
	var m := c + Vector2(disparidad(z) * s, 0)
	if j.objetivo: o.draw_arc(m, _d * 0.011, 0, TAU, 20, Color(Interfaz.CREMA, 0.8), 1.5, true)
	else: o.draw_circle(m, maxf(_d * 0.003, 1.2), Color(Interfaz.CREMA, 0.45))
	var x := disparidad(TEXTO_M) * s
	if _cuenta > 0.0: _linea(o, "Mira al frente\n%d" % ceili(_cuenta), x, 0.30, 0.05, 1.0); _linea(o, "Para abrir el menú, mantén un dedo en la pantalla", x, 0.68, 0.032, 0.8); return
	_linea(o, j.texto_objetivo(), x, 0.56, 0.036, 1.0); _linea(o, u._aviso.text, x, 0.66, 0.034, u._aviso.modulate.a)
	if u._sub.text != "": _linea(o, u._sub.text, x, 0.75, 0.034 * float(Ajustes.v.tam_sub), u._sub.modulate.a)
func _linea(o: Control, t: String, x: float, y: float, tam: float, a: float) -> void:
	if t == "" or a < 0.01: return
	var f := maxi(int(_d * tam), 8); var an := _d * 0.60; var p := Vector2((_d - an) * 0.5 + x, _d * y + f)
	o.draw_multiline_string_outline(P.ui.fx, p, t, HORIZONTAL_ALIGNMENT_CENTER, an, f, 4, 5, Color(0, 0, 0, 0.75 * a)); o.draw_multiline_string(P.ui.fx, p, t, HORIZONTAL_ALIGNMENT_CENTER, an, f, 4, Color(Interfaz.CREMA, a))

# dejar un dedo quieto abre el menu: es la unica salida sin quitar los controles de siempre (mando, teclado)
func _input(e: InputEvent) -> void:
	if not vista or not e is InputEventScreenTouch: return
	if e.pressed and P.jugando(): _dedo = e.index; _pulsado = 0.0
	elif not e.pressed and e.index == _dedo: _dedo = -1
