class_name Principal extends Node
## Arranque, estados del juego, guardado, calidad grafica y finales.
enum {CARGA, TITULO, JUEGO, MENU, FINAL}
var estado := CARGA
var mundo: Mundo
var jugador: Jugador
var director: Director
var ui: Interfaz
var amb: Environment
var giro_vel := Vector2.ZERO
var _g_ant := Vector2.ZERO
var _expo := 3.0
var _t := 0.0
var _lento := 0.0
var _rapido := 0.0
var _escala := 1.0
var _cam_t: Camera3D
var _guard := 0.0
var _fin := false
var vr: ModoVR
var mando: Mando

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS; get_tree().auto_accept_quit = false; var acepta := InputEventJoypadButton.new(); acepta.device = -1; acepta.button_index = JOY_BUTTON_A; InputMap.action_add_event("ui_accept", acepta); # A pulsa los botones de los menus
	Materiales.calidad = Ajustes.v.calidad; mando = Mando.new(); mando.P = self; add_child(mando); vr = ModoVR.new(); vr.P = self; add_child(vr); ui = Interfaz.new(); ui.P = self; add_child(ui); ui.negro.color.a = 0.0; ui.carga(0.02); await get_tree().process_frame; await get_tree().process_frame
	mundo = Mundo.new(); mundo.principal = self; mundo.process_mode = Node.PROCESS_MODE_PAUSABLE; add_child(mundo); Sonido.mundo = mundo; mundo.montaje.connect(ui.carga); var we := WorldEnvironment.new(); amb = Mundo.crea_entorno(Ajustes.v.calidad); we.environment = amb; add_child(we); mundo.entorno = amb; await mundo.montar()
	jugador = Jugador.new(); jugador.mundo = mundo; jugador.process_mode = Node.PROCESS_MODE_PAUSABLE; mundo.jugador = jugador; add_child(jugador); mundo.camara = jugador.cam; ui.tactil.jugador = jugador; director = Director.new(); director.process_mode = Node.PROCESS_MODE_PAUSABLE; add_child(director); director.monta(mundo); jugador.paso_dado.connect(director.paso)
	_cam_t = Camera3D.new(); _cam_t.fov = 52; _cam_t.far = 130; add_child(_cam_t); Ajustes.cambiado.connect(_ajuste); Ajustes.v.calidad = clampi(int(Ajustes.v.calidad), 0, 2); _aplica_todo(); mundo.cambio_sala.connect(func(_s): _guard = maxf(_guard, 2.0)); titulo(); if Ajustes.v.vr: vr.pide(true)

func jugando() -> bool: return estado == JUEGO

# --- estados ---------------------------------------------------------------
func titulo() -> void:
	estado = TITULO; jugador.activo = false; get_tree().paused = false; Input.mouse_mode = Input.MOUSE_MODE_VISIBLE; director.pres.quita(); mundo.modo_f = false; mundo.modo_f_final = false; mundo.calidez = 0.0; Partida.energia = 0; Partida.marcas = {}; _reinicia(); jugador.coloca(Vector3(3.4, 0.05, 28), Vector2.ZERO); _cam_t.current = true; mundo.camara = _cam_t; _cam_t.global_position = Vector3(3.2, 1.7, 33); Sonido.para_todo(); Sonido.ambiente({"viento_ext": 0.5}); Sonido.musica("musica_a", -18, 5.0)
	# lo que no se explica: tras un final, alguien ha dejado una luz encendida
	mundo.nodos.luz_lejana.visible = not Partida.memoria.finales.is_empty(); if "a" in Partida.memoria.finales: director.pres.pon("pie", Vector3(-5.0, 0, 10.9), 0.0, 0.0, true)
	ui.negro.color.a = 1.0; ui.abre_titulo(); ui.funde(0.0, 1.6)

func _reinicia() -> void:
	for h in Plano.huecos: var p: Puerta = mundo.puertas[h.id]; if not p.fija: p.pon(clampf(h.get("abre", 0.0) / Puerta.APERTURA, 0, 1), p.s0, h.llave != "")
	for k in mundo.nodos: if mundo.nodos[k] is Node3D and mundo.nodos[k].has_meta("base"): mundo.nodos[k].transform = mundo.nodos[k].get_meta("base")
	(mundo.nodos.directorio as MeshInstance3D).mesh = Modelos.malla("papel:c_sectores"); (mundo.nodos.reloj_rec as MeshInstance3D).mesh = Modelos.malla("reloj_19"); mundo.puertas.c_blanca.pon_muro(); mundo.nodos.luz_lejana.visible = false; mundo.ascensor.coloca(0.0)
	for g in ["gen1", "gen2"]: var b: Node = mundo.nodos[g].get_node_or_null("Bucle"); if b: b.free()
	var s: Node = mundo.salas.F5.get_node_or_null("SillaNueva"); if s: s.free()
	_verja(false); for o in mundo.objetos.values(): o.refresca()

func _verja(abierta: bool) -> void:
	for e in [["verja_i", -1.52, -1.3], ["verja_d", 1.52, 1.3]]: # cada hoja gira sobre su pilar
		var n: Node3D = mundo.nodos[e[0]]; var b: Transform3D = n.get_meta("base"); var g := Vector3(e[1], 0, 0)
		n.transform = b * Transform3D(Basis(Vector3.UP, e[2]), g - Basis(Vector3.UP, e[2]) * g) if abierta else b
	for c in mundo.nodos.tope_verja.get_children(): c.disabled = abierta

func nueva() -> void: Partida.borra(); Partida.nueva(); await _entra(true)
func continua() -> void:
	if not Partida.cargar(): nueva(); return
	await _entra(false)

func _entra(primera: bool) -> void:
	await ui.funde(1.0, 0.9); ui.cierra(); Sonido.musica("", 0, 2.0); _reinicia(); _fin = false; mundo.modo_f = false; mundo.modo_f_final = false; mundo.calidez = 1.0 if Partida.m("final_b") else 0.0
	for id in Partida.puertas: var d: Dictionary = Partida.puertas[id]; var p: Puerta = mundo.puertas[id]; if not p.fija and not p.es_ascensor(): p.pon(d.a, d.s, d.b)
	if Partida.energia >= 1: mundo.puertas.medicina.bloqueada = false
	if Partida.m("botones"): mundo.puertas.c_verde.bloqueada = false
	if Partida.m("codigo"): mundo.puertas.archivo.bloqueada = false
	if Partida.m("recuento"): mundo.puertas.f_salida.bloqueada = false
	mundo.ascensor.coloca(float(Partida.marcas.get("asc", 0.0)))
	for o in mundo.objetos.values(): o.refresca()
	if Partida.m("afuera"): _verja(true)
	jugador.agacha_tactil = false; jugador.encendida = true; jugador.coloca(Partida.pos, Partida.giro); jugador.cam.current = true; mundo.camara = jugador.cam; mundo.sala_j = mundo.sala_de(Partida.pos + Vector3(0, 0.6, 0)); director.empieza(); estado = JUEGO; jugador.activo = true; _raton(true)
	if primera:
		await ui.tarjeta("«Le devolvemos la llave que dejó aquí de niño.\nPuede venir a recoger el resto cuando quiera.\nLa puerta estará abierta.»", 4.2)
		Sonido.en("puerta_metal_cierra", Vector3(0, 1, 52), 0)
	await ui.funde(0.0, 2.2); if vr.toca(): return # sin instrucciones de controles dentro del visor
	if primera and not Ajustes.tactil(): ui.aviso("W A S D para caminar. E para usar lo que tengas delante.")
	elif primera: ui.aviso("Izquierda para caminar, derecha para mirar.")

func _raton(cap: bool) -> void: Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if cap and not Ajustes.tactil() else Input.MOUSE_MODE_VISIBLE
func menu_abierto() -> void: if estado == JUEGO: estado = MENU; jugador.activo = false; ui.tactil.suelta_todo(); jugador.mov_tactil = Vector2.ZERO; _raton(false)
func cierra_menu() -> void: ui.cierra(); get_tree().paused = false; if estado == MENU: estado = JUEGO; jugador.activo = true; _raton(true)
func pausa() -> void: if estado == JUEGO: menu_abierto(); get_tree().paused = true; ui.abre_pausa()
func reanuda() -> void: cierra_menu()
func alterna_inventario() -> void:
	if ui.nombre == "inventario": cierra_menu()
	elif estado == JUEGO: menu_abierto(); Sonido.ui("recoger", -16); ui.abre_inventario()
func inspecciona(d: Dictionary) -> void:
	if d.tipo == "cinta": cierra_menu(); mundo.objetos[d.id].toca_cinta(d.n, jugador.global_position + Vector3.UP)
	else: ui.abre_doc(d)
func cierra_doc() -> void:
	Sonido.ui("papel", -14, 0.9)
	if ui.menu and ui.menu.get_meta("inv", false): ui.abre_inventario()
	else: cierra_menu()
func al_menu() -> void: guarda(); await ui.funde(1.0, 0.6); ui.cierra(); titulo()

func guarda() -> void:
	if estado == TITULO or estado == CARGA or _fin or mundo.ascensor.moviendo or director._escena or mundo.modo_f: return
	Partida.pos = jugador.global_position + Vector3(0, 0.03, 0); Partida.giro = Vector2(jugador.guinada, 0); Partida.guardar()

func da_energia(n: int) -> void: director.energia(n)

func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed("pausa"): atras()
	elif e is InputEventJoypadButton and e.pressed and e.button_index == JOY_BUTTON_B and ui.nombre != "": atras(); get_viewport().set_input_as_handled() # B sale de cualquier menu
	elif e.is_action_pressed("inventario"): alterna_inventario(); get_viewport().set_input_as_handled()
	elif e is InputEventMouseButton and e.pressed and estado == JUEGO and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED: _raton(true)
func atras() -> void:
	match ui.nombre:
		"": pausa()
		"pausa", "teclado": cierra_menu()
		"inventario": alterna_inventario()
		"doc": cierra_doc()
		"ajustes", "editor": ui.menu.get_meta("atras").call()
		"creditos", "confirma": ui.abre_titulo()

func _notification(q: int) -> void:
	if q == NOTIFICATION_WM_CLOSE_REQUEST: guarda(); get_tree().quit()
	elif q == NOTIFICATION_WM_GO_BACK_REQUEST: atras()
	elif q == NOTIFICATION_APPLICATION_PAUSED or q == NOTIFICATION_APPLICATION_FOCUS_OUT: if estado == JUEGO and not OS.has_environment("C17_PRUEBA"): guarda(); pausa()

# --- cada cuadro -----------------------------------------------------------
func _process(dt: float) -> void:
	if estado == CARGA or jugador == null or director == null: return
	_t += dt
	if estado == TITULO: _cam_t.global_position = Vector3(3.2 + sin(_t * 0.05) * 1.4, 1.7 + sin(_t * 0.21) * 0.05, 33.0 - 3.0 * (1.0 - cos(_t * 0.03))); _cam_t.look_at(Vector3(-3.6, 2.1, 12)); mundo.jugador.global_position = Vector3(3.4, 0.05, 28)
	var g := Vector2(jugador.guinada, jugador.cabeceo); giro_vel = giro_vel.lerp(Vector2(-wrapf(g.x - _g_ant.x, -PI, PI), -(g.y - _g_ant.y)).limit_length(0.12) * 0.35, 0.6); _g_ant = g
	mundo.niebla(dt); var cl := mundo.claridad(jugador.global_position); if jugador.linterna.visible and estado == JUEGO: cl = maxf(cl, 0.55)
	_expo = lerpf(_expo, lerpf(4.6, 2.7, smoothstep(0.0, 0.8, cl)), 1.0 - exp(-dt * (1.6 if cl > 0.5 else 0.5))); amb.tonemap_exposure = _expo * float(Ajustes.v.brillo)
	if estado == JUEGO:
		if _guard > 0.0: _guard -= dt; if _guard <= 0.0: guarda()
		_salida()
	_adapta(dt)

## baja la resolucion interna si el equipo no llega, y la recupera despacio
func _adapta(dt: float) -> void:
	var tope: float = Ajustes.v.escala; if not Ajustes.v.resolucion_auto: _pon_escala(tope); return
	if estado != JUEGO or dt > 0.4: return
	var obj := 1.0 / float(mini(int(Ajustes.v.fps) if Ajustes.v.fps else 60, 60)); if dt > obj * 1.22: _lento += dt; _rapido = 0.0
	else: _rapido += dt; _lento = maxf(0.0, _lento - dt * 0.6)
	if _lento > 1.2: _lento = 0.0; _pon_escala(maxf(_escala - 0.08, 0.45))
	elif _rapido > 14.0 and _escala < tope: _rapido = 0.0; _pon_escala(minf(_escala + 0.05, tope))
func _pon_escala(e: float) -> void:
	if is_equal_approx(e, _escala): return
	_escala = e; get_viewport().scaling_3d_scale = e

func _aplica_todo() -> void: for k in ["calidad", "escala", "fov", "distancia"]: _ajuste(k)
func _ajuste(k: String) -> void:
	var v: Dictionary = Ajustes.v
	match k:
		"calidad":
			var c := int(v.calidad); mundo.calidad(c); amb.glow_enabled = c > 0 and v.bloom; jugador.linterna.shadow_enabled = c > 0; get_viewport().msaa_3d = Viewport.MSAA_2X if c == 2 else Viewport.MSAA_DISABLED; get_viewport().screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED; get_viewport().mesh_lod_threshold = [3.0, 1.6, 1.0][c]; RenderingServer.directional_shadow_atlas_set_size(1024, true); get_viewport().positional_shadow_atlas_size = [512, 1024, 2048][c]; _ajuste("distancia")
		"bloom": amb.glow_enabled = v.bloom and v.calidad > 0
		"escala": _escala = 0.0; _pon_escala(v.escala)
		"fov": jugador.cam.fov = v.fov
		"distancia": mundo.distancia(float(v.distancia) * [0.62, 0.85, 1.0][int(v.calidad)])

# --- salida y finales ------------------------------------------------------
func _salida() -> void:
	if _fin: return
	var p := jugador.global_position
	if Partida.m("recuento") and not Partida.m("afuera") and mundo.puertas.f_salida.ang > 0.4 and p.z > -22.3 and absf(p.x - 21) < 1.4 and p.x > 15: _fin = true; _sal()
	elif Partida.m("afuera") and p.z > 52.8: _fin = true; _final()

func _sal() -> void:
	jugador.activo = false; await ui.funde(1.0, 0.5); Partida.marca("afuera"); mundo.puertas.entrada.pon(0.0); mundo.modo_f = false; _verja(true); jugador.coloca(Vector3(0, 0.05, 13.6), Vector2(PI, 0)); Partida.energia = 0 if Partida.m("final_a") else 2; mundo.calidez = 1.0 if Partida.m("final_b") else 0.0
	Sonido.en("puerta_cerrar_1", Vector3(0, 1, 12), 0); if Partida.m("final_a"): director.pres.pon("pie", Vector3(5.0, 0, 10.9), 0.0, 0.0, true); mundo.apagados["A1"] = false; mundo.nodos.luz_lejana.visible = true; Partida.marca("ventana_a1")
	else: director._colum = 9.0
	director.vacio = 30; await get_tree().create_timer(1.6).timeout; _fin = false; guarda(); jugador.activo = true; _raton(true); ui.funde(0.0, 2.5); if Partida.m("final_b"): Sonido.musica("musica_fin", -14, 6.0)

func _final() -> void:
	var b: bool = Partida.m("final_b"); jugador.activo = false; estado = FINAL; Input.mouse_mode = Input.MOUSE_MODE_VISIBLE; Partida.marca("final"); if not b: Sonido.musica("musica_fin", -14, 4.0)
	await ui.funde(1.0, 3.0); Sonido.ambiente({}); director.pres.quita(); var k := "b" if b else "a"; if not k in Partida.memoria.finales: Partida.memoria.finales.append(k)
	Partida.guarda_memoria(); await get_tree().create_timer(1.0).timeout
	var ts := ["14 de noviembre de 1979. 19:01.", "Presentes: doscientos trece.\nFalta: nadie.", "La silla vacía era la tuya."] if not b else ["14 de noviembre de 1979. 19:00.", "Presentes: doscientos doce.", "Los dibujos están firmados. Los siete con el mismo nombre.\nNo es el tuyo."]
	for t in ts: await ui.tarjeta(t, 3.6)
	await ui.tarjeta("COMPLEJO N.º 17", 3.0, ui.ft, 54); await ui.tarjeta("Entonces, ¿quién contaba?" if b else "Libro de visitas: %d entradas. Una salida." % (int(Partida.memoria.partidas) + 1), 3.6); Partida.borra(); Sonido.musica("", 0, 3.0); titulo()
