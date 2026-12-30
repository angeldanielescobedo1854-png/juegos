class_name Mando extends Node
## Gatillos del mando. LT interactua y RT usa lo que se lleva en la mano.
## En Android cada mando los envia a su manera: como eje, como boton o de las dos formas, a veces con los ejes cambiados de lado, y el
## esquema generico de Godot deja el eje a medias en reposo y descarta los botones. Aqui se aceptan todos los casos y se evita que
## una pulsacion cuente dos veces.
const LT := 0
const RT := 1
const PULSA := 0.75          # en algunos esquemas el reposo es 0.5
const SUELTA := 0.6
const ESPERA := 0.07         # margen para que llegue el boton, que no confunde los lados
## como el generico de Godot, pero con medio eje en los gatillos y con sus botones (15 y 16) visibles
const ESQUEMA := "leftx:a0,lefty:a1,rightx:a2,righty:a3,lefttrigger:+a4,righttrigger:+a5,misc1:b15,paddle1:b16,a:b0,b:b1,x:b2,y:b3,back:b4,start:b6,leftstick:b7,rightstick:b8,leftshoulder:b9,rightshoulder:b10,dpup:h0.1,dpright:h0.2,dpdown:h0.4,dpleft:h0.8"
signal recibido(texto: String)
var P: Principal
var genericos := {}          # mandos con ESQUEMA
var _boton := {}             # mandos cuyos gatillos llegan como boton: se ignoran sus ejes
var _hundido := {}
var _pend := {}
var _ult := [-10.0, -10.0]
var _t := 0.0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Input.joy_connection_changed.connect(func(d, si): if si: prepara(d) else: _olvida(d))
	for d in Input.get_connected_joypads(): prepara(d)

func prepara(d: int) -> void:
	if not OS.has_feature("android") or Input.is_joy_known(d): return
	var g := Input.get_joy_guid(d); if g == "": return
	genericos[d] = true; Input.add_joy_mapping("%s,%s,%s" % [g, Input.get_joy_name(d).replace(",", " "), ESQUEMA], true)
func _olvida(d: int) -> void:
	_boton.erase(d)
	for l in 2: _hundido.erase([d, l]); _pend.erase([d, l])

func _input(e: InputEvent) -> void:
	if e is InputEventJoypadMotion:
		if e.axis != JOY_AXIS_TRIGGER_LEFT and e.axis != JOY_AXIS_TRIGGER_RIGHT: return
		var k := [e.device, LT if e.axis == JOY_AXIS_TRIGGER_LEFT else RT]
		if e.axis_value < SUELTA: _hundido.erase(k)
		elif e.axis_value >= PULSA and not _hundido.has(k):
			_hundido[k] = true
			if _boton.has(e.device): return
			if genericos.has(e.device): _pend[k] = ESPERA
			else: _dispara(k[1])
	elif e is InputEventJoypadButton and e.pressed:
		if genericos.has(e.device) and e.button_index in [JOY_BUTTON_MISC1, JOY_BUTTON_PADDLE1]:
			_boton[e.device] = true
			for l in 2: _pend.erase([e.device, l])
			_dispara(LT if e.button_index == JOY_BUTTON_MISC1 else RT)
		else: recibido.emit({JOY_BUTTON_A: "A", JOY_BUTTON_B: "B", JOY_BUTTON_X: "X", JOY_BUTTON_Y: "Y", JOY_BUTTON_BACK: "Atrás", JOY_BUTTON_START: "Start", JOY_BUTTON_LEFT_STICK: "clic izquierdo", JOY_BUTTON_RIGHT_STICK: "clic derecho", JOY_BUTTON_LEFT_SHOULDER: "LB", JOY_BUTTON_RIGHT_SHOULDER: "RB"}.get(e.button_index, "botón %d" % e.button_index))

func _process(dt: float) -> void:
	_t += dt
	for k in _pend.keys():
		_pend[k] -= dt
		if _pend[k] <= 0.0: _pend.erase(k); _dispara(k[1])

func _dispara(lado: int) -> void:
	if Ajustes.v.gatillos_inv: lado = 1 - lado
	if _t - _ult[lado] < 0.2: return # el mismo gatillo, avisado por dos caminos
	_ult[lado] = _t; recibido.emit("LT" if lado == LT else "RT")
	if not P.jugando() or not P.jugador.activo or get_tree().paused: return
	if lado == LT: P.jugador.interactua()
	else: P.jugador.alterna_linterna()
