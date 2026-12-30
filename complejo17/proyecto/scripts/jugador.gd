class_name Jugador extends CharacterBody3D
## Primera persona: paso con inercia leve, balanceo discreto, linterna que va un poco por detras de la mirada.
const ANDA := 3.1
const CORRE := 5.6
const AGACHA := 1.15
const ALTO := 1.72
const BAJO := 1.02
const LUZ := 3.0
const ALCANCE := 1.95
var mundo: Mundo
var cam: Camera3D
var linterna: SpotLight3D
var relleno: OmniLight3D
var mano_r: Node3D
var mano_l: Node3D
var capsula: CapsuleShape3D
var _cs: CollisionShape3D
var guinada := 0.0
var cabeceo := 0.0
var activo := false          # acepta ordenes
var encendida := true
var agachado := false
var objetivo: Object = null
var objetivo_sub := -1
var ojos := 1.6
var mov_tactil := Vector2.ZERO
var corre_tactil := false
var agacha_tactil := false
var pasos := 0.0
var quieto := 0.0
var distancia := 0.0
var parpadeo := 0.0          # el director puede hacer fallar la linterna
var _balance := 0.0
var _giro_l := Vector2.ZERO
var _sacudida := Vector3.ZERO
var _desv := Vector3.ZERO
var _aire := 0.0
var _mano_t := 0.0
var _tw: Tween
signal paso_dado
signal miro(o)

func _ready() -> void:
	collision_layer = 4; collision_mask = 1; platform_floor_layers = 0; floor_max_angle = deg_to_rad(46); floor_snap_length = 0.35; safe_margin = 0.01
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
	_cs = CollisionShape3D.new(); capsula = CapsuleShape3D.new(); capsula.radius = 0.25; capsula.height = ALTO; _cs.shape = capsula; _cs.position.y = ALTO * 0.5; add_child(_cs)
	cam = Camera3D.new(); cam.near = 0.04; cam.far = 130; cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; cam.top_level = true; add_child(cam); cam.current = true
	linterna = SpotLight3D.new(); linterna.spot_range = 17; linterna.spot_angle = 38; linterna.spot_angle_attenuation = 2.4; linterna.light_cull_mask = 1; linterna.spot_attenuation = 1.15; linterna.light_energy = 0.0; linterna.light_color = Color(1.0, 0.93, 0.80); linterna.light_specular = 0.35; linterna.shadow_bias = 0.04; linterna.shadow_normal_bias = 1.2; linterna.shadow_blur = 1.2; linterna.position = Vector3(0.20, -0.20, -0.05); linterna.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; cam.add_child(linterna)
	relleno = OmniLight3D.new(); relleno.omni_range = 7.0; relleno.omni_attenuation = 0.8; relleno.light_energy = 0.0; relleno.light_color = Color(1, 0.92, 0.8); relleno.light_specular = 0.0; relleno.position = Vector3(0, 0.1, 0.1); cam.add_child(relleno)
	mano_r = Node3D.new(); cam.add_child(mano_r); var m := _parte("mano_agarra", mano_r); var g := _parte("manga", mano_r); var l := Modelos.nodo("linterna_t")
	l.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; l.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; l.layers = 2; mano_r.add_child(l); _puno = [m, g]; agarre(72, 152, -14)
	mano_l = Node3D.new(); cam.add_child(mano_l); var m2 := _parte("mano_abre", mano_l); m2.scale.x = -1; m2.rotation.z = -0.5; _parte("manga", mano_l); mano_l.visible = false; mano_r.visible = false

var _bajo := 0.0
var alabeo := 0.0            # inclinacion lateral de la cabeza; solo la usa el modo VR
var sigue_cuerpo := false    # modo VR: la altura de la camara es la del movil
var por_cuerpo := false      # agachado porque se ha agachado el jugador, no por el boton
var cuerpo := 0.0            # metros respecto a estar de pie
var alto_vr: float:          # altura de los ojos estando de pie en el modo VR
	get: return clampf(Ajustes.v.vr_altura, 140.0, 200.0) * 0.01
var asoma := Vector3.ZERO    # modo VR: lo que se aparta la cabeza del centro del cuerpo
var _tope := ALTO - 0.12     # lo mas alto que pueden estar los ojos en VR: boton de agacharse o techo bajo
var _puno := []
## coloca el puno alrededor del tubo: giro, alabeo y caida del antebrazo en grados
func agarre(gy: float, al: float, ca: float) -> void:
	var b := Basis(Vector3.UP, deg_to_rad(gy)) * Basis(Vector3.RIGHT, deg_to_rad(ca)) * Basis(Vector3.BACK, deg_to_rad(al)); for n in _puno: n.transform = Transform3D(b, -(b * Vector3(-0.008, -0.030, -0.062)))
func _parte(k: String, p: Node3D) -> MeshInstance3D:
	var n := Modelos.nodo(k); n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; n.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; n.layers = 2; p.add_child(n)
	# las manos toman la luz de la sala donde esta el jugador, no la de su propio origen
	return n

func coloca(p: Vector3, g: Vector2) -> void: global_position = p; guinada = g.x; cabeceo = g.y; velocity = Vector3.ZERO; reset_physics_interpolation(); _camara(0.0); _giro_l = Vector2(guinada, cabeceo)

func mira(rel: Vector2) -> void:
	if not activo: return
	guinada = wrapf(guinada - rel.x, -PI, PI); cabeceo = clampf(cabeceo - rel.y * (-1.0 if Ajustes.v.invertir else 1.0), -1.45, 1.45)

func _unhandled_input(e: InputEvent) -> void:
	if not activo: return
	if e is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED: mira(e.relative * 0.0021 * Ajustes.v.sens)
	elif e.is_action_pressed("interactuar"): interactua()
	elif e.is_action_pressed("linterna"): alterna_linterna()
	elif e.is_action_pressed("agachar") and Ajustes.v.agachar_fijo: agacha_tactil = not agacha_tactil

func alterna_linterna() -> void:
	if not Partida.m("linterna"): return
	encendida = not encendida; Sonido.ui("linterna", -10, randf_range(0.96, 1.04))

func interactua() -> void:
	if not activo or objetivo == null: return
	var o := objetivo; var s := objetivo_sub
	if o is Puerta:
		o.usar(self); if o.meta != o.ang: mano()
	else: o.usar(self, s)

## la mano izquierda se extiende hacia lo que se toca
func mano() -> void:
	_mano_t = 1.0; _desv += Vector3(-0.012, 0.01, 0.0)
func empuja_mano() -> void: mano(); _sacudida += Vector3(0.006, 0.0, 0.0)
func sacude(f: float) -> void: _sacudida += Vector3(randf_range(-1, 1), randf_range(-1, 1), 0) * f
func coge(_o: Node) -> void: mano()

func _physics_process(dt: float) -> void:
	if mundo == null: return
	var ent := Vector2.ZERO
	if activo:
		ent = Input.get_vector("izquierda", "derecha", "delante", "atras")
		if mov_tactil.length() > 0.05: ent = mov_tactil
	var quiere: bool = agacha_tactil or (Input.is_action_pressed("agachar") and not Ajustes.v.agachar_fijo)
	if quiere != agachado: if quiere or _cabe(): agachado = quiere
	var h := BAJO if agachado else ALTO; capsula.height = move_toward(capsula.height, h, dt * 3.2); _cs.position.y = capsula.height * 0.5; ojos = capsula.height - 0.12
	if sigue_cuerpo: _tope = move_toward(_tope, alto_vr + 0.3 if not agachado or por_cuerpo and _cabe() else BAJO - 0.12, dt * 3.2)
	else: _tope = ojos
	var corre: bool = (Input.is_action_pressed("correr") or corre_tactil or Ajustes.v.correr_fijo) and not agachado and ent.y < 0.2
	var v := (AGACHA if agachado else (CORRE if corre else ANDA)) * minf(ent.length(), 1.0); var dir := (Basis(Vector3.UP, guinada) * Vector3(ent.x, 0, ent.y)).normalized() * v
	var ac := 9.0 if ent != Vector2.ZERO else 11.0; velocity.x = lerpf(velocity.x, dir.x, 1.0 - exp(-ac * dt)); velocity.z = lerpf(velocity.z, dir.z, 1.0 - exp(-ac * dt))
	if is_on_floor() or mundo.ascensor.dentro and mundo.ascensor.moviendo: velocity.y = 0.0; _aire = 0.0
	else: velocity.y -= 11.0 * dt; _aire += dt
	var a := global_position; if is_on_floor() and v > 0.1: _escalon(dir)
	move_and_slide(); var d := Vector2(global_position.x - a.x, global_position.z - a.z).length()
	if global_position.y < -20: global_position = Partida.pos + Vector3(0, 0.3, 0)
	distancia += d; quieto = 0.0 if d > 0.003 else quieto + dt
	if is_on_floor() and d > 0.004:
		pasos += d; var zan := 0.62 if agachado else (1.35 if corre else 0.96); _balance += d / zan * PI
		if pasos > zan: pasos = fmod(pasos, zan); _pisa(corre)
	Partida.tiempo += dt if activo else 0.0

func suelo_de() -> String:
	var s: Dictionary = Plano.salas[mundo.sala_j]; var p: String = s.paso
	var q := PhysicsRayQueryParameters3D.create(global_position + Vector3(0, 0.3, 0), global_position - Vector3(0, 0.6, 0), 1, [get_rid()]); var h := get_world_3d().direct_space_state.intersect_ray(q)
	if not h.is_empty():
		if h.collider is AnimatableBody3D: return "metal"
		if h.collider.has_meta("paso"): p = h.collider.get_meta("paso")
		elif h.collider.has_meta("mueble"): p = "madera" if h.collider.get_meta("mueble") in ["tarima", "escalera_t"] else "horm"
	if mundo.sala_j == "EXT": p = "horm" if Constructor.camino(global_position.x, global_position.z) > 0.5 else "tierra"
	return p

func _pisa(corre: bool) -> void:
	var db := -23.0 if agachado else (-9.0 if corre else -14.5); Sonido.ui("paso_%s_%d" % [suelo_de(), randi_range(1, 4)], db, randf_range(0.92, 1.07)); paso_dado.emit()

func _cabe() -> bool:
	var q := PhysicsRayQueryParameters3D.create(global_position + Vector3(0, 0.5, 0), global_position + Vector3(0, ALTO + 0.04, 0), 1, [get_rid()]); return get_world_3d().direct_space_state.intersect_ray(q).is_empty()

func _process(dt: float) -> void:
	if mundo == null: return
	if activo:
		var g := Input.get_vector("mira_izq", "mira_der", "mira_arr", "mira_aba")
		if g != Vector2.ZERO: mira(g * dt * 2.4 * Ajustes.v.sens)
	_camara(dt); _luz(dt); _manos(dt); _busca()

## sube bordillos y peldanos sueltos de hasta 28 cm
func _escalon(dir: Vector3) -> void:
	var av := dir.normalized() * 0.07; var t := global_transform; var c := KinematicCollision3D.new()
	if not test_move(t, av, c) or c.get_normal().y > 0.72: return
	var up := Vector3(0, 0.28, 0); if test_move(t, up): return
	t.origin += up
	for k in [2.0, 4.0]:
		if test_move(t, av * k): return
		var t2 := t; t2.origin += av * k; if not test_move(t2, -up, c) or c.get_normal().y < 0.72: continue
		var s := 0.28 + c.get_travel().y; if s < 0.02: return
		global_position.y += s + 0.004; _bajo -= s; return

func _camara(dt: float) -> void:
	var p := get_global_transform_interpolated().origin if is_inside_tree() and dt > 0 else global_position
	var vel := Vector2(velocity.x, velocity.z).length(); var f := clampf(vel / ANDA, 0.0, 1.5) * float(Ajustes.v.balanceo); _sacudida = _sacudida.lerp(Vector3.ZERO, 1.0 - exp(-7.0 * dt)); _desv = _desv.lerp(Vector3.ZERO, 1.0 - exp(-5.0 * dt))
	var res := sin(Time.get_ticks_msec() * 0.0014) * 0.0022 * float(Ajustes.v.balanceo); var o := Vector3(cos(_balance) * 0.011 * f, -absf(sin(_balance)) * 0.024 * f + res, 0)
	_bajo = lerpf(_bajo, 0.0, 1.0 - exp(-11.0 * dt)); p.y += _bajo
	cam.global_transform = Transform3D(Basis(Vector3.UP, guinada) * Basis(Vector3.RIGHT, cabeceo) * Basis.from_euler(Vector3(_sacudida.x + _desv.x, _sacudida.y, cos(_balance) * 0.0022 * f + alabeo)), p + Vector3(0, minf(_tope, alto_vr + cuerpo) if sigue_cuerpo else ojos, 0) + _asomado(p) + Basis(Vector3.UP, guinada) * o)

## la cabeza se asoma lo que se asome el jugador, pero no atraviesa las paredes
func _asomado(p: Vector3) -> Vector3:
	var l := asoma.length(); if not sigue_cuerpo or l < 0.001 or not is_inside_tree(): return Vector3.ZERO
	var de := p + Vector3(0, minf(_tope, alto_vr + cuerpo), 0); var u := asoma / l
	var q := PhysicsRayQueryParameters3D.create(de, de + u * (l + 0.18), 1, [get_rid()]); var c := get_world_3d().direct_space_state.intersect_ray(q)
	return u * (l if c.is_empty() else clampf(de.distance_to(c.position) - 0.18, 0.0, l))

func _luz(dt: float) -> void:
	var on := encendida and Partida.m("linterna") and not mundo.modo_f_final; var k := 1.0
	if parpadeo > 0.0: parpadeo -= dt; k = 0.0 if randf() < 0.45 else randf_range(0.2, 1.0)
	linterna.light_energy = lerpf(linterna.light_energy, (LUZ if on else 0.0) * k, 1.0 - exp(-30.0 * dt)); linterna.visible = linterna.light_energy > 0.02; relleno.light_energy = linterna.light_energy * 0.075; relleno.visible = linterna.visible
	_giro_l.x = lerp_angle(_giro_l.x, guinada, 1.0 - exp(-11.0 * dt)); _giro_l.y = lerpf(_giro_l.y, cabeceo, 1.0 - exp(-11.0 * dt)); var dg := Vector2(wrapf(_giro_l.x - guinada, -PI, PI), _giro_l.y - cabeceo).limit_length(0.3)
	linterna.rotation = Vector3(dg.y + 0.012 + sin(_balance) * 0.007, dg.x + 0.018 + cos(_balance * 0.5) * 0.008, 0)
	if mundo.polvo: var mt := mundo.polvo.material_override as ShaderMaterial; mt.set_shader_parameter("foco", linterna.light_energy / LUZ); mt.set_shader_parameter("foco_dir", -linterna.global_basis.z)

func _manos(dt: float) -> void:
	mano_r.visible = Partida.m("linterna") and activo; var f := clampf(Vector2(velocity.x, velocity.z).length() / ANDA, 0.0, 1.4); var baja := 0.0 if encendida else -0.2
	var o := Vector3(0.215 + cos(_balance) * 0.008 * f, -0.215 + baja - absf(sin(_balance)) * 0.010 * f, -0.30); mano_r.position = mano_r.position.lerp(o, 1.0 - exp(-9.0 * dt)); mano_r.rotation = Vector3(linterna.rotation.x * 1.1 + 0.05, linterna.rotation.y * 1.1 + 0.10, 0)
	if _mano_t > 0.0:
		_mano_t -= dt * 1.9; var k := sin(PI * clampf(1.0 - _mano_t, 0, 1)); mano_l.visible = true; mano_l.position = Vector3(-0.20 + 0.07 * k, -0.46 + 0.26 * k, -0.20 - 0.20 * k); mano_l.rotation = Vector3(0.75 - 0.35 * k, -0.28, 0.25)
	else: mano_l.visible = false

func _busca() -> void:
	var o: Object = null; var s := -1
	if activo:
		var a := cam.global_position; var q := PhysicsRayQueryParameters3D.create(a, a - cam.global_basis.z * ALCANCE, 3, [get_rid()]); var h := get_world_3d().direct_space_state.intersect_ray(q)
		if not h.is_empty():
			if h.collider.has_meta("obj"): o = h.collider.get_meta("obj"); s = h.collider.get_meta("sub", -1)
			else: # margen de tolerancia para objetos pequenos junto al punto de mira
				var sh := SphereShape3D.new(); sh.radius = 0.13; var pq := PhysicsShapeQueryParameters3D.new(); pq.shape = sh; pq.collision_mask = 2; pq.transform.origin = h.position; for r in get_world_3d().direct_space_state.intersect_shape(pq, 4): if r.collider.has_meta("obj") and not r.collider.get_meta("obj") is Puerta: o = r.collider.get_meta("obj"); s = r.collider.get_meta("sub", -1); break
		if o == null and not h.is_empty() and h.collider.has_meta("mueble"): # lo que descansa dentro de un estante
			var q2 := PhysicsRayQueryParameters3D.create(h.position, h.position - cam.global_basis.z * 0.55, 2); var h2 := get_world_3d().direct_space_state.intersect_ray(q2)
			if not h2.is_empty() and h2.collider.has_meta("obj") and not h2.collider.get_meta("obj") is Puerta: o = h2.collider.get_meta("obj"); s = h2.collider.get_meta("sub", -1)
	if o and not o is Puerta and o.texto(s) == "": o = null
	if o != objetivo or s != objetivo_sub: objetivo = o; objetivo_sub = s; miro.emit(o)
func texto_objetivo() -> String:
	if objetivo == null: return ""
	return objetivo.texto() if objetivo is Puerta else objetivo.texto(objetivo_sub)
