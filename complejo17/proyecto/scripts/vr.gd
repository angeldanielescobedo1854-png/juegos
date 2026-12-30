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
var _signo := 1.0
var _reloj := 0
var _x := Vector3.ZERO      # altura (0 es de pie), velocidad y error del acelerometro
var _p := Basis()           # lo que se duda de cada uno (covarianza)
var _ult: Array[Vector2] = [] # ultimas medidas (valor, duracion): 0.35 s
var _med := 0.0             # medida media de los ultimos instantes y cuanto varia
var _var := 0.0
var _temblor := 0.0         # lo que varia estando quieto
var _quieto := 0.0
var _calma_t := 0.0         # tramo sin tirones: donde empezo y entre que medidas se ha movido
var _calma_y := 0.0
var _calma_r := Vector2.ZERO
var _pose := Vector3.UP
var _vista_y := 0.0
var _por_cuerpo := false
var _q_ant := Quaternion.IDENTITY
var _gira := 0.0            # lo que gira el movil, rad/s
var _inclino := 0.0         # cuanto se ha inclinado hace poco: entonces cambia el error del acelerometro
var _empuja := 0.0          # segundos que lleva notando un empuje: moverse no dura mucho en un sentido, el error del sensor si
var _pose_q := Vector3.UP   # como estaba inclinado la ultima vez que estuvo quieto
var _inmovil := 0.0         # segundos que lleva sin moverse: ni gira ni se sacude. Asi la camara no se mueve, diga lo que diga la cuenta
# posicion real del movil, seguida con su camara (ARCore, solo Android). Mientras la hay, manda sobre el calculo de arriba
const SUELTA := 0.6         # hasta donde se aparta la cabeza del cuerpo; mas alla, el centro se arrastra
var _ar: Object
var ar_estado := 0          # los de PosicionVR.java: 3 siguiendo, 4 camara tapada o a oscuras, negativos: no se puede
var _ar_n := -1             # numero de la ultima medida
var _ar_p := Vector3.ZERO   # ultima posicion, su velocidad y hace cuanto llego
var _ar_v := Vector3.ZERO
var _ar_t := 0.0
var _ar_giro := 0.0         # giro entre su norte y el del giroscopio
var _ar_ancla := Vector3.ZERO # donde esta el movil al estar de pie en el sitio
var _ar_lista := false      # hay ancla
var _ar_fijo := false       # parada: se queda en _ar_fija, la media de las ultimas medidas
var _ar_fija := Vector3.ZERO
var _ar_n_media := 0
var _ar_quieta := false     # no se ha movido desde que la camara dejo de seguirlo
var _ar_y := 0.0
var _ar_xz := Vector3.ZERO

## segunda pasada del cuadro: coloca los dos ojos cuando la cabeza ya esta en su sitio
class Pasada extends Node:
	var vr: ModoVR
	func _process(_dt: float) -> void: vr._coloca_ojos()

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS; process_priority = -50; _web = OS.has_feature("web")
	var s := Pasada.new(); s.vr = self; s.process_mode = Node.PROCESS_MODE_ALWAYS; s.process_priority = 100; add_child(s)

# --- encender y apagar -----------------------------------------------------
func pide(si: bool, insiste := true) -> void:
	if not si: apaga(""); return
	if estado != APAGADO: return
	_hay = false; _t = 0.0; _q = Quaternion.IDENTITY; _qs = _q; _montura = _q; _sesgo = Vector3.ZERO; _calma = 0.0; _enlaza = true; _sube = NAN; _peso_t = 0.0; _x = Vector3.ZERO; _de_pie(); mensaje = "Buscando los sensores…"; estado = PROBANDO; _ar_empieza(insiste)
	if _web and not fuente.is_valid(): JavaScriptBridge.eval("window.sensorVR && window.sensorVR.empieza()", true)
	estado_cambiado.emit()

func apaga(motivo: String) -> void:
	var antes := estado; estado = APAGADO; mensaje = motivo; _oculta(); if _ar: _ar.para()
	ar_estado = 0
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
	var ya := Time.get_ticks_usec(); _altura(minf(dt if fuente.is_valid() else (ya - _reloj) * 0.000001, 0.3)); _ar_lee(paso); _reloj = ya # reloj real: el del motor se frena si faltan cuadros
	if not get_tree().paused: _mueve_cabeza(paso); _situa(paso)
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

func _de_pie() -> void: _x = Vector3(0, 0, _x.z); _p = Basis.from_scale(Vector3(0.0, 0.0004, 0.0025)); _quieto = 0.0; _calma_t = 0.0; _vista_y = 0.0

## El movil no mide a que altura esta, pero si el tiron al arrancar y al frenar. Un filtro de Kalman lleva la cuenta de altura, velocidad y
## error del sensor, y de cuanto fiarse de cada una. Que no haya tirones no significa estar quieto (bajar despacio tampoco los da): solo se
## da por quieto si la velocidad calculada es cero dentro de lo que se duda. La altura no vuelve sola a ningun sitio: se queda.
func _altura(dt: float) -> void:
	if is_nan(_sube) or dt <= 0.0: return
	var j := P.jugador; var pose := _q.inverse() * Vector3.UP
	if _peso_t < 1.0: # el primer segundo mide el peso (y el signo: iPhone lo da al reves)
		if _peso_t == 0.0: _ult.clear(); _peso = _sube; _med = _sube; _var = 0.0; _temblor = 0.03; _x = Vector3.ZERO
		_peso = lerpf(_peso, _sube, minf(dt * 5.0, 1.0)); _peso_t += dt; _signo = signf(_peso); _de_pie(); _p.z.z = 0.04
	_ult.append(Vector2(_sube, dt)); var tot := 0.0; _med = 0.0; _var = 0.0
	for u in _ult: tot += u.y
	while _ult.size() > 3 and tot - _ult[0].y >= 0.35: tot -= _ult[0].y; _ult.remove_at(0)
	for u in _ult: _med += u.x / _ult.size()
	for u in _ult: _var += (u.x - _med) * (u.x - _med) / _ult.size()
	var sd := sqrt(_var)
	if _peso_t < 1.0: _temblor = lerpf(_temblor, sd, 0.05); _pose = pose; return
	var dq := _q_ant.inverse() * _q; _q_ant = _q; _gira += (2.0 * Vector3(dq.x, dq.y, dq.z).length() / dt - _gira) * (1.0 - exp(-dt / 0.15))
	var empuje := absf((_med - _peso) * _signo - _x.z) # un empuje sostenido sin haberlo inclinado es que se mueve, aunque no gire nada
	_empuja = _empuja + dt if empuje >= 0.08 else 0.0
	_inmovil = _inmovil + dt if _gira < 0.04 and sd < clampf(2.5 * _temblor, 0.06, 0.15) and (empuje < 0.08 or _pose_q.distance_to(pose) > 0.1 or _empuja > 3.0) else 0.0
	if _inmovil > 0.6: _pose_q = pose
	_inclino = _inclino * exp(-dt / 1.5) + (pose - _pose).length()
	# prediccion
	var a := (_sube - _peso) * _signo - _x.z; var f := Basis(Vector3(1, 0, 0), Vector3(dt, 1, 0), Vector3(-dt * dt * 0.5, -dt, 1))
	_x.x += _x.y * dt + a * dt * dt * 0.5; _x.y += a * dt; _p = f * _p * f.transposed()
	_p.x.x += 0.0000001; _p.y.y += (0.0009 + pow(0.04 * a, 2)) * dt; _p.z.z += 0.0000005 * dt + 0.0144 * minf((pose - _pose).length(), 0.3); _pose = pose # al inclinarlo, el error cambia
	# correccion
	var media := (_med - _peso) * _signo - _x.z; var suave := sd < clampf(3.0 * _temblor, 0.09, 0.3)
	if _calma_t > 0.0:
		_calma_r = Vector2(minf(_calma_r.x, _med), maxf(_calma_r.y, _med)); if _calma_r.y - _calma_r.x > 0.12: _calma_t = 0.0
	if suave and _calma_t == 0.0: _calma_y = _x.x; _calma_r = Vector2(_med, _med)
	_calma_t = _calma_t + dt if suave else 0.0
	if _calma_t > 4.0 and absf(_x.y) > 0.05: _rebobina(media) # tanto rato sin un solo tiron: estaba quieto y el error era del sensor
	if _inmovil > (0.1 if _inclino > 0.25 else 0.35): # quieto de verdad: todo lo que mida de mas es error del sensor
		var m := minf(dt / 0.1, 1.0); _corrige(2, media, 0.0016 / m); _corrige(1, -_x.y, 0.0001 / m) # corrige tambien la altura que ese error haya movido
		if _inmovil > 0.8: _x.y = 0.0; _p = Basis.from_scale(Vector3(_p.x.x, 0.0004, _p.z.z))
		_quieto += dt; _calma_t = 0.0
	elif suave and _x.y * _x.y < maxf(1.44 * (_p.y.y + 0.000625), 0.0064) and media * media < maxf(9.0 * (_p.z.z + 0.0004), 0.0064):
		_quieto += dt
		if _quieto > 0.15:
			var m := minf(dt / 0.1, 1.0); _corrige(1, -_x.y, 0.000625 / m); _corrige(2, media, (0.0016 if _gira < 0.04 or _inclino > 0.25 else 0.016) / m) # si la cabeza se mueve puede ser el principio de una bajada lenta; _temblor = lerpf(_temblor, sd, minf(dt * 0.5, 1.0))
	else: _quieto = 0.0
	if _quieto > 1.5 and absf(_x.x) < 0.15: _x.x = move_toward(_x.x, 0.0, dt * 0.04) # de pie y quieto: limpia los restos poco a poco
	if _quieto > 0.6 and _x.x > 0.25: _x.x = 0.0 # nadie se queda tan alto: esa es la altura de estar de pie
	if _x.x > 1.2 or _x.x < -1.6: _rebobina(media)
	if _cuenta > 0.0: _de_pie()
	_vista_y += (clampf(_x.x, -1.4, 0.3) - _vista_y) * (1.0 - exp(-dt / lerpf(0.05, 0.14, smoothstep(0.2, 0.5, _inclino)))); j.sigue_cuerpo = true # recien inclinado la cuenta es menos de fiar

## lleva la cabeza del juego a donde esta el movil: con la camara si se puede, y si no con lo que calcula _altura()
func _situa(dt: float) -> void:
	var j := P.jugador; var sigue := ar_estado == 3 and _ar_lista
	if sigue:
		var q := _ar_fija if _ar_fijo else _ar_p + _ar_v * minf(_ar_t + 0.03, 0.08) - _ar_ancla; if _cuenta > 0.0: q = Vector3.ZERO
		var k := 1.0 - exp(-dt / 0.03); _ar_y += (q.y - _ar_y) * k
		var h := Vector3(q.x, 0, q.z); if h.length() > SUELTA: _ar_ancla += h - h.limit_length(SUELTA); h = h.limit_length(SUELTA)
		_ar_xz += (h - _ar_xz) * k; j.asoma = Basis(Vector3.UP, _ar_giro + _desvio) * _ar_xz
		_x = Vector3(_ar_y, _ar_v.y, _x.z); _p = Basis.from_scale(Vector3(0.0001, 0.0004, maxf(_p.z.z, 0.0001))); _calma_t = 0.0; _vista_y = _ar_y # si la camara se pierde, sigue desde aqui
	else: j.asoma = j.asoma.lerp(Vector3.ZERO, 1.0 - exp(-dt * 2.0))
	if _por_cuerpo and not j.agacha_tactil: # se levanto con el boton
		_por_cuerpo = false; if not sigue: _de_pie() # sin camara, vuelve a contar desde aqui
	if sigue or not is_nan(_sube) and _peso_t >= 1.0: j.sigue_cuerpo = true
	j.cuerpo = clampf(_vista_y, 0.3 - j.alto_vr, 0.3)
	if not P.jugando(): return
	if j.cuerpo < LIMITE and not _por_cuerpo: j.agacha_tactil = true; _por_cuerpo = true
	elif j.cuerpo > VUELVE and _por_cuerpo: j.agacha_tactil = false; _por_cuerpo = false
	j.por_cuerpo = _por_cuerpo

func _ar_empieza(insiste: bool) -> void:
	_ar_n = -1; _ar_lista = false; _ar_v = Vector3.ZERO; ar_estado = 0
	if Engine.has_singleton("PosicionVR"): _ar = Engine.get_singleton("PosicionVR"); _ar.empieza(insiste); Ajustes.pon("vr_camara", true) # al arrancar solo pide permiso la primera vez

func _ar_lee(dt: float) -> void:
	var antes := ar_estado; var n := -1; var pos := Vector3.ZERO; var giro := Quaternion.IDENTITY
	if fuente.is_valid():
		var d: Dictionary = fuente.call(); ar_estado = int(d.get("ar", 0)); if ar_estado == 3: n = d.ar_n; pos = d.ar_p; giro = d.ar_q
	elif _ar:
		var m: PackedFloat32Array = _ar.lee(); if m.size() < 9: return
		ar_estado = int(m[0]); n = int(m[1]); pos = Vector3(m[2], m[3], m[4]); giro = Quaternion(m[5], m[6], m[7], m[8]).normalized()
	if ar_estado != antes: estado_cambiado.emit()
	_ar_t += dt
	if antes == 3 and ar_estado != 3: _ar_quieta = true
	if _inmovil < 0.8: _ar_quieta = false; _ar_fijo = false
	if _inmovil < 0.35 or _cuenta > 0.0: _ar_n_media = 0; _ar_fija = Vector3.ZERO; _ar_fijo = false
	if ar_estado != 3: _ar_v = Vector3.ZERO; return
	if n == _ar_n: return
	# los dos sistemas tienen el mismo arriba; hacia donde mira el movil en cada uno dice cuanto estan girados
	var a := _q * Vector3.FORWARD; var b := giro * Vector3.FORWARD; a.y = 0.0; b.y = 0.0
	if a.length() > 0.3 and b.length() > 0.3:
		var g := b.signed_angle_to(a, Vector3.UP); _ar_giro = lerp_angle(_ar_giro, g, 0.05) if _ar_lista else g
	var salto := pos - _ar_p
	if not _ar_lista or _cuenta > 0.0: _ar_ancla = pos - Vector3(0, 0.0 if _cuenta > 0.0 else _vista_y, 0); _ar_y = pos.y - _ar_ancla.y; _ar_xz = Vector3.ZERO; _ar_lista = true; _ar_v = Vector3.ZERO
	elif _inmovil > 0.8 and (antes == 3 or _ar_quieta): # el movil no se mueve: si la medida cambia es ARCore corrigiendose
		if not _ar_fijo and _ar_n_media == 0: _ar_fija = Vector3(_ar_xz.x, _ar_y, _ar_xz.z)
		_ar_fijo = true
		var nueva := pos - _ar_fija; _ar_ancla = nueva if nueva.distance_to(_ar_ancla) > 0.03 else _ar_ancla.lerp(nueva, 0.1); _ar_v = Vector3.ZERO
	elif antes == 3 and _ar_n >= 0:
		var vel := salto / maxf(_ar_t, 0.01)
		if salto.length() > 0.05 and (vel - _ar_v).length() > 2.0: _ar_ancla += salto - _ar_v * _ar_t # nadie se mueve asi de golpe: se ha resituado
		else: _ar_v = _ar_v.lerp(vel, 0.6)
	if _inmovil > 0.35 and _inmovil <= 0.8 and antes == 3 and _cuenta <= 0.0: _ar_n_media += 1; _ar_fija += (pos - _ar_ancla - _ar_fija) / _ar_n_media
	_ar_n = n; _ar_p = pos; _ar_t = 0.0

func texto_posicion() -> String:
	if ar_estado == 3: return "La cámara del móvil sigue tu posición."
	if ar_estado == 4: return "La cámara trasera no ve bien: destápala o enciende la luz."
	if ar_estado in [1, 2]: return "Preparando el seguimiento con la cámara…"
	if ar_estado == -1: return "Sin permiso de cámara: la altura es aproximada."
	if ar_estado == -2: return "Este móvil no es compatible con ARCore: la altura es aproximada."
	if ar_estado == -3: return "Falta instalar «Servicios de Google Play para RA»: la altura es aproximada."
	if ar_estado == -4: return "La cámara no está disponible: la altura es aproximada."
	return ""

func _corrige(i: int, error: float, duda: float) -> void:
	var c := _p[i]; var g := c / (c[i] + duda); _x += g * error; _p = Basis(_p.x - g * c.x, _p.y - g * c.y, _p.z - g * c.z)
func _rebobina(media: float) -> void:
	_x = Vector3((_calma_y if _calma_t > 0.0 and _calma_y > -1.3 and _calma_y < 0.3 else 0.0), 0.0, _x.z + clampf(media, -0.6, 0.6)); _p = Basis.from_scale(Vector3(0.0001, 0.001, 0.01)); _calma_t = 0.0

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
	j.sigue_cuerpo = false; j.por_cuerpo = false; j.cuerpo = 0.0; j.asoma = Vector3.ZERO; _de_pie()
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
	if _cuenta > 0.0: _linea(o, "Ponte de pie y mira al frente\n%d" % ceili(_cuenta), x, 0.26, 0.05, 1.0); _linea(o, texto_posicion(), x, 0.56, 0.032, 1.0); _linea(o, "Para abrir el menú, mantén un dedo en la pantalla", x, 0.68, 0.032, 0.8); return
	if ar_estado == 4 and P.jugando(): _linea(o, texto_posicion(), x, 0.86, 0.028, 0.8)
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
