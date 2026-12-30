class_name Interfaz extends CanvasLayer
## Toda la interfaz: indicador, avisos, subtitulos, menus. Senaletica industrial: chapa esmaltada, letra de estarcido.
const CREMA := Color(0.86, 0.81, 0.68)
const TENUE := Color(0.60, 0.59, 0.50)
const CHAPA := Color(0.075, 0.105, 0.095)
const ROJO := Color(0.68, 0.22, 0.14)
const AMAR := Color(0.80, 0.63, 0.24)
var P: Node                 # principal
var ft: Font
var fx: Font
var fm: Font
var raiz: Control
var lente: ColorRect
var hud: Control
var _punto: Control
var _accion: Label
var _tecla: Label
var _caja_acc: HBoxContainer
var _aviso: Label
var _sub: Label
var _guarda: Label
var tactil: Tactil
var menu: Control = null    # panel abierto
var mesa: Control = null    # modo VR: donde van los paneles, para que los vean los dos ojos
var nombre := ""
var _pila: Array = []
var _twa: Tween
var _tws: Tween
var negro: ColorRect
var _teclado_o: Interactivo
var ventana_carga: Control
var _barra: ColorRect
var _fps: Label

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS; layer = 5; ft = load("res://assets/fonts/titulo.ttf"); fx = load("res://assets/fonts/texto.ttf"); fm = load("res://assets/fonts/maquina.ttf")
	raiz = Control.new(); raiz.set_anchors_preset(Control.PRESET_FULL_RECT); raiz.mouse_filter = Control.MOUSE_FILTER_IGNORE; raiz.theme = _tema(); add_child(raiz)
	lente = ColorRect.new(); lente.set_anchors_preset(Control.PRESET_FULL_RECT); lente.mouse_filter = Control.MOUSE_FILTER_IGNORE; var m := ShaderMaterial.new(); m.shader = load("res://shaders/lente.gdshader"); m.set_shader_parameter("ruido", load("res://assets/ui/grano.png")); lente.material = m; raiz.add_child(lente); _hud()
	negro = ColorRect.new(); negro.color = Color.BLACK; negro.set_anchors_preset(Control.PRESET_FULL_RECT); negro.mouse_filter = Control.MOUSE_FILTER_IGNORE; raiz.add_child(negro)
	Partida.aviso.connect(aviso); Partida.documento.connect(abre_doc); Sonido.subtitulo.connect(subtitulo); Partida.cambio.connect(func(k): if k == "guardado": _destello()); Ajustes.cambiado.connect(func(_k): _aplica())
	_aplica()

func _tema() -> Theme:
	var t := Theme.new(); t.default_font = fx; t.default_font_size = 19
	for c in ["Label", "Button", "CheckButton", "OptionButton"]: t.set_color("font_color", c, CREMA)
	var sb := func(bg: Color, bor: Color, izq := 0) -> StyleBoxFlat: var s := StyleBoxFlat.new(); s.bg_color = bg; s.border_color = bor; s.border_width_left = izq; s.content_margin_left = 18; s.content_margin_right = 18; s.content_margin_top = 9; s.content_margin_bottom = 9; return s
	t.set_stylebox("normal", "Button", sb.call(Color(0, 0, 0, 0.0), Color(CREMA, 0.12), 3)); t.set_stylebox("hover", "Button", sb.call(Color(CREMA, 0.07), AMAR, 3)); t.set_stylebox("pressed", "Button", sb.call(Color(CREMA, 0.13), ROJO, 6)); t.set_stylebox("focus", "Button", sb.call(Color(CREMA, 0.05), AMAR, 6)); t.set_stylebox("disabled", "Button", sb.call(Color(0, 0, 0, 0), Color(CREMA, 0.05), 3))
	t.set_color("font_hover_color", "Button", Color(1, 0.95, 0.8)); t.set_color("font_focus_color", "Button", Color(1, 0.95, 0.8)); t.set_color("font_pressed_color", "Button", AMAR); t.set_color("font_disabled_color", "Button", Color(CREMA, 0.28))
	var g := StyleBoxFlat.new(); g.bg_color = Color(CREMA, 0.16); g.content_margin_top = 3; g.content_margin_bottom = 3; var r := StyleBoxFlat.new(); r.bg_color = AMAR; r.content_margin_top = 3; r.content_margin_bottom = 3; t.set_stylebox("slider", "HSlider", g); t.set_stylebox("grabber_area", "HSlider", r); t.set_stylebox("grabber_area_highlight", "HSlider", r); var im := Image.create(14, 26, false, Image.FORMAT_RGBA8); im.fill(CREMA); var tx := ImageTexture.create_from_image(im)
	for k in ["grabber", "grabber_highlight", "grabber_disabled"]: t.set_icon(k, "HSlider", tx)
	var sc := StyleBoxFlat.new(); sc.bg_color = Color(CREMA, 0.05); sc.content_margin_left = 4; sc.content_margin_right = 4; var sg := StyleBoxFlat.new(); sg.bg_color = Color(CREMA, 0.35); t.set_stylebox("scroll", "VScrollBar", sc); for k in ["grabber", "grabber_highlight", "grabber_pressed"]: t.set_stylebox(k, "VScrollBar", sg)
	return t

func _l(t: String, f: Font, n: int, c := CREMA) -> Label: var l := Label.new(); l.text = t; l.add_theme_font_override("font", f); l.add_theme_font_size_override("font_size", n); l.add_theme_color_override("font_color", c); l.mouse_filter = Control.MOUSE_FILTER_IGNORE; return l
func _sombra(l: Label) -> Label: l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.75)); l.add_theme_constant_override("outline_size", 6); return l

# --- en juego --------------------------------------------------------------
func _hud() -> void:
	hud = Control.new(); hud.set_anchors_preset(Control.PRESET_FULL_RECT); hud.mouse_filter = Control.MOUSE_FILTER_IGNORE; raiz.add_child(hud)
	_punto = Control.new(); _punto.set_anchors_preset(Control.PRESET_CENTER); _punto.mouse_filter = Control.MOUSE_FILTER_IGNORE; _punto.draw.connect(func(): var o: bool = P and P.jugador and P.jugador.objetivo != null; _punto.draw_arc(Vector2.ZERO, 7.0, 0, TAU, 24, Color(CREMA, 0.8), 1.6, true) if o else _punto.draw_circle(Vector2.ZERO, 1.8, Color(CREMA, 0.45))); hud.add_child(_punto)
	_caja_acc = HBoxContainer.new(); _caja_acc.set_anchors_preset(Control.PRESET_CENTER); _caja_acc.grow_horizontal = Control.GROW_DIRECTION_BOTH; _caja_acc.position.y = 34; _caja_acc.add_theme_constant_override("separation", 10); hud.add_child(_caja_acc)
	_tecla = _l(" E ", ft, 19, Color(0.06, 0.07, 0.065)); var sb := StyleBoxFlat.new(); sb.bg_color = Color(CREMA, 0.9); sb.set_content_margin_all(1); sb.content_margin_left = 4; sb.content_margin_right = 4; _tecla.add_theme_stylebox_override("normal", sb); _caja_acc.add_child(_tecla); _accion = _sombra(_l("", fx, 20)); _caja_acc.add_child(_accion)
	_aviso = _sombra(_l("", fx, 21)); _aviso.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM, Control.PRESET_MODE_MINSIZE, 150); _aviso.grow_horizontal = Control.GROW_DIRECTION_BOTH; _aviso.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; _aviso.modulate.a = 0; hud.add_child(_aviso)
	_sub = _sombra(_l("", fx, 22, Color(0.92, 0.89, 0.80))); _sub.set_anchors_preset(Control.PRESET_BOTTOM_WIDE); _sub.offset_left = 120; _sub.offset_right = -120; _sub.offset_top = -120; _sub.offset_bottom = -48; _sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; _sub.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM; _sub.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; _sub.mouse_filter = Control.MOUSE_FILTER_IGNORE; raiz.add_child(_sub)
	_guarda = _l("REGISTRADO", ft, 15, Color(CREMA, 0.7)); _guarda.set_anchors_and_offsets_preset(Control.PRESET_TOP_LEFT, Control.PRESET_MODE_MINSIZE, 26); _guarda.modulate.a = 0; hud.add_child(_guarda)
	_fps = _l("", fx, 14, TENUE); _fps.set_anchors_and_offsets_preset(Control.PRESET_TOP_LEFT, Control.PRESET_MODE_MINSIZE, 6); _fps.visible = false; raiz.add_child(_fps)
	tactil = Tactil.new(); hud.add_child(tactil); tactil.visible = false; tactil.boton.connect(func(n): P.alterna_inventario() if n == "inventario" else P.pausa()); hud.visible = false

func aviso(t: String) -> void:
	if _twa: _twa.kill()
	_aviso.text = t; _twa = create_tween(); _twa.tween_property(_aviso, "modulate:a", 1.0, 0.25); _twa.tween_interval(1.6 + t.length() * 0.045); _twa.tween_property(_aviso, "modulate:a", 0.0, 0.8)
func subtitulo(t: String, seg: float) -> void:
	if _tws: _tws.kill()
	_sub.text = t if Ajustes.v.subtitulos else ""; _sub.modulate.a = 1.0; if t == "": return
	_tws = create_tween(); _tws.tween_interval(maxf(seg, 1.6)); _tws.tween_property(_sub, "modulate:a", 0.0, 0.5)
func _destello() -> void: var t := create_tween(); t.tween_property(_guarda, "modulate:a", 0.8, 0.3); t.tween_interval(0.9); t.tween_property(_guarda, "modulate:a", 0.0, 0.8)

func _aplica() -> void:
	var m := lente.material as ShaderMaterial; m.set_shader_parameter("grano", 0.045 if Ajustes.v.grano else 0.0); m.set_shader_parameter("usa_pantalla", Ajustes.v.desenfoque and Ajustes.v.calidad > 0); m.set_shader_parameter("vineta", 0.55); _sub.add_theme_font_size_override("font_size", int(22 * Ajustes.v.tam_sub)); get_window().content_scale_factor = 1.28 if Ajustes.tactil() else 1.0; tactil.visible = Ajustes.tactil() and not P.vr.vista; lente.visible = not P.vr.vista; _sub.visible = not P.vr.vista; _tecla.visible = not Ajustes.tactil()

func _process(_dt: float) -> void:
	if P == null or P.jugador == null: return
	var j: Jugador = P.jugador; hud.visible = P.jugando() and not P.vr.vista; var t := j.texto_objetivo(); _caja_acc.visible = t != ""; if _accion.text != t: _accion.text = t; _caja_acc.reset_size(); _caja_acc.position.x = raiz.size.x * 0.5 - _caja_acc.size.x * 0.5
	_punto.queue_redraw(); if _fps.visible: _fps.text = "%d fps · escala %d%% · %d llamadas" % [Engine.get_frames_per_second(), int(get_viewport().scaling_3d_scale * 100), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)]
	if Ajustes.v.desenfoque: (lente.material as ShaderMaterial).set_shader_parameter("giro", P.giro_vel)

func funde(a: float, seg: float) -> Signal: var t := create_tween(); t.tween_property(negro, "color:a", a, seg); return t.finished

# --- paneles ---------------------------------------------------------------
class Chapa extends PanelContainer:
	var borde := Color(0.86, 0.81, 0.68, 0.5); var tornillos := true
	func _init() -> void: var s := StyleBoxFlat.new(); s.bg_color = Color(0.062, 0.085, 0.078, 0.96); s.content_margin_left = 42; s.content_margin_right = 42; s.content_margin_top = 34; s.content_margin_bottom = 34; add_theme_stylebox_override("panel", s)
	func _draw() -> void:
		draw_rect(Rect2(Vector2(9, 9), size - Vector2(18, 18)), borde, false, 2.0)
		if tornillos: for p in [Vector2(21, 21), Vector2(size.x - 21, 21), Vector2(21, size.y - 21), size - Vector2(21, 21)]: draw_circle(p, 5, Color(0.55, 0.53, 0.46)); draw_line(p - Vector2(3.4, 2.2), p + Vector2(3.4, 2.2), Color(0.1, 0.11, 0.1), 1.6)

func _abre(n: String, c: Control) -> void:
	if menu: menu.queue_free()
	menu = c; nombre = n; c.set_anchors_preset(Control.PRESET_FULL_RECT); _pon_menu(); if mesa: _elige.call_deferred()
func _pon_menu() -> void:
	if mesa: mesa.add_child(menu)
	else: raiz.add_child(menu); raiz.move_child(menu, negro.get_index()); raiz.move_child(_sub, -1)
func lienzo() -> Vector2: return ModoVR.HOJA if mesa else raiz.size
## al encender o apagar el modo VR con un menu abierto, el menu cambia de sitio
func muda(m: Control) -> void:
	mesa = m; if menu == null: return
	match nombre:
		"titulo": abre_titulo()
		"pausa": abre_pausa()
		"ajustes": abre_ajustes(menu.get_meta("atras"))
		_: menu.get_parent().remove_child(menu); _pon_menu()
## dentro del visor siempre hay algo elegido, para usarlo con el mando
func _elige() -> void:
	if mesa == null or menu == null or menu.is_queued_for_deletion() or not menu.is_inside_tree(): return
	var f := menu.get_viewport().gui_get_focus_owner(); if f and menu.is_ancestor_of(f): return
	f = menu.get_meta("foco") if menu.has_meta("foco") else menu.find_next_valid_focus(); if f and menu.is_ancestor_of(f): f.grab_focus()
func cierra() -> void:
	if menu: menu.queue_free()
	menu = null; nombre = ""; _pila.clear(); tactil.editando = false
func _fondo(a := 0.62) -> Control: a = 0.0 if mesa else a; var c := Control.new(); var f := ColorRect.new(); f.color = Color(0.008, 0.012, 0.011, a); f.set_anchors_preset(Control.PRESET_FULL_RECT); c.add_child(f); return c
func _centro(c: Control, ancho: float, alto := 0.0) -> VBoxContainer:
	var cc := CenterContainer.new(); cc.set_anchors_preset(Control.PRESET_FULL_RECT); c.add_child(cc); var p := Chapa.new(); p.custom_minimum_size = Vector2(minf(ancho, lienzo().x - 24), minf(alto, lienzo().y - 20)); cc.add_child(p); var v := VBoxContainer.new(); v.add_theme_constant_override("separation", 8); p.add_child(v); return v
func _b(t: String, f: Callable, ancho := 0.0) -> Button:
	var b := Button.new(); b.text = t; b.alignment = HORIZONTAL_ALIGNMENT_LEFT; b.add_theme_font_override("font", ft); b.add_theme_font_size_override("font_size", 25); b.custom_minimum_size = Vector2(ancho, 48); b.pressed.connect(func(): Sonido.ui("boton", -14); f.call()); b.mouse_entered.connect(func(): Sonido.ui("tecla", -26, 1.3)); return b
func _titulo(v: Control, t: String) -> void:
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 14); var r := ColorRect.new(); r.color = ROJO; r.custom_minimum_size = Vector2(10, 34); h.add_child(r); h.add_child(_l(t, ft, 34)); v.add_child(h); var s := Control.new(); s.custom_minimum_size.y = 8; v.add_child(s)

# titulo
func abre_titulo() -> void:
	hud.visible = false; var c := Control.new(); var g := TextureRect.new(); var gr := Gradient.new(); gr.colors = [Color(0.01, 0.015, 0.014, 0.93), Color(0.01, 0.015, 0.014, 0.0)]; var gt := GradientTexture2D.new(); gt.gradient = gr; gt.fill_to = Vector2(1, 0); g.texture = gt; g.set_anchors_preset(Control.PRESET_FULL_RECT); g.anchor_right = 0.72; g.stretch_mode = TextureRect.STRETCH_SCALE; c.add_child(g); g.visible = mesa == null
	var v := VBoxContainer.new(); v.set_anchors_preset(Control.PRESET_LEFT_WIDE); v.offset_left = maxf(36, lienzo().x * (0.27 if mesa else 0.07)); v.offset_right = v.offset_left + 470; v.offset_top = 24; v.offset_bottom = -24; v.alignment = BoxContainer.ALIGNMENT_CENTER; v.add_theme_constant_override("separation", 3); c.add_child(v)
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 18); var s := TextureRect.new(); s.texture = load("res://assets/ui/simbolo.png"); s.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; s.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED; s.custom_minimum_size = Vector2(84, 84); s.modulate = CREMA; h.add_child(s); var tv := VBoxContainer.new(); tv.add_theme_constant_override("separation", -6); tv.add_child(_l("COMPLEJO N.º 17", ft, 52)); tv.add_child(_l("LAS INSTALACIONES", ft, 27, AMAR)); h.add_child(tv); v.add_child(h); var e := Control.new(); e.custom_minimum_size.y = 26; v.add_child(e)
	var pr: Button
	if Partida.hay(): pr = _b("Continuar", func(): P.continua()); v.add_child(pr); v.add_child(_b("Nueva visita", func(): _confirma("Se borrará la visita en curso.", "Empezar de nuevo", func(): P.nueva(), abre_titulo)))
	else: pr = _b("Entrar", func(): P.nueva()); v.add_child(pr)
	v.add_child(_b("Ajustes", func(): abre_ajustes(abre_titulo))); v.add_child(_b("Créditos", abre_creditos))
	if not OS.has_feature("web"): v.add_child(_b("Salir", func(): P.get_tree().quit()))
	var f: Array = Partida.memoria.finales; var pie := "Registro: %d visitas. %d salidas." % [int(Partida.memoria.partidas), f.size()] if int(Partida.memoria.partidas) > 0 else "Se recomienda usar auriculares."; e = Control.new(); e.custom_minimum_size.y = 20; v.add_child(e); v.add_child(_l(pie, fm, 15, TENUE)); _abre("titulo", c); if not Ajustes.tactil(): pr.grab_focus()

func _confirma(t: String, si: String, f: Callable, atras: Callable) -> void:
	var c := _fondo(); var v := _centro(c, 520); _titulo(v, "ATENCIÓN"); v.add_child(_l(t, fx, 20)); v.add_child(_b(si, f)); v.add_child(_b("Volver", atras)); _abre("confirma", c)

func abre_creditos() -> void:
	var c := _fondo(0.8); var v := _centro(c, 760); _titulo(v, "CRÉDITOS")
	var l := _l("Modelos y texturas: Poly Haven (CC0).\nTipografías: licencia SIL Open Font.\nVoces de megafonía: síntesis de voz (ElevenLabs).\nMotor: Godot Engine (MIT).\nEfectos, música, edificio e iluminación: hechos para este juego.\n\nTodos los lugares y personas son ficticios.\nCualquier parecido con el sitio donde creciste es cosa del edificio.", fx, 19); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; v.add_child(l); v.add_child(_b("Volver", abre_titulo)); _abre("creditos", c)

func abre_pausa() -> void:
	var c := _fondo(); var v := _centro(c, 460); _titulo(v, "PAUSA"); var pr := _b("Seguir", func(): P.reanuda()); v.add_child(pr); v.add_child(_b("Inventario", func(): P.reanuda(); P.alterna_inventario())); v.add_child(_b("Ajustes", func(): abre_ajustes(abre_pausa))); v.add_child(_b("Guardar y salir al menú", func(): P.al_menu())); _abre("pausa", c); if not Ajustes.tactil(): pr.grab_focus()

# ajustes
var _pest := 0
func abre_ajustes(atras: Callable) -> void:
	var c := _fondo(0.8); var v := _centro(c, 900, 640); _titulo(v, "AJUSTES"); var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 2); v.add_child(h); var ns := ["Imagen", "Sonido", "Controles", "Táctil", "VR"]
	for i in ns.size(): var b := _b(ns[i], func(): _pest = i; abre_ajustes(atras)); b.add_theme_font_size_override("font_size", 22); b.modulate = Color.WHITE if i == _pest else Color(1, 1, 1, 0.55); b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(b)
	var sc := ScrollContainer.new(); sc.size_flags_vertical = Control.SIZE_EXPAND_FILL; sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED; v.add_child(sc); var g := VBoxContainer.new(); g.size_flags_horizontal = Control.SIZE_EXPAND_FILL; g.add_theme_constant_override("separation", 4); sc.add_child(g); sc.follow_focus = mesa != null; c.set_meta("foco", h.get_child(_pest))
	match _pest:
		0:
			_op(g, "Calidad gráfica", "calidad", {0: "Baja", 1: "Media", 2: "Alta"}); _op(g, "Resolución interna", "escala", {0.5: "50 %", 0.65: "65 %", 0.8: "80 %", 1.0: "100 %"}); _si(g, "Bajar la resolución si va lento", "resolucion_auto"); _op(g, "Límite de imágenes", "fps", {30: "30", 60: "60", 120: "120", 0: "Sin límite"}); _des(g, "Distancia de dibujado", "distancia", 0.5, 1.5); _des(g, "Brillo", "brillo", 0.6, 1.8); _des(g, "Campo de visión", "fov", 55, 95, 1); _si(g, "Resplandor de las luces", "bloom"); _si(g, "Desenfoque al girar", "desenfoque"); _si(g, "Grano de película", "grano"); _des(g, "Balanceo al caminar", "balanceo", 0, 1)
			if not Ajustes.movil: _bot(g, "Pantalla completa", func(): var w := DisplayServer.window_get_mode(); DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if w == DisplayServer.WINDOW_MODE_FULLSCREEN else DisplayServer.WINDOW_MODE_FULLSCREEN))
			_bot(g, "Mostrar rendimiento", func(): _fps.visible = not _fps.visible)
		1: for e in [["General", "vol_general"], ["Ambiente", "vol_ambiente"], ["Efectos", "vol_efectos"], ["Voces", "vol_voces"], ["Música", "vol_musica"]]: _des(g, e[0], e[1], 0, 1)
		2:
			_des(g, "Sensibilidad del ratón", "sens", 0.2, 3.0); _si(g, "Invertir eje vertical", "invertir"); _si(g, "Correr siempre", "correr_fijo"); _si(g, "Agacharse con una pulsación", "agachar_fijo"); _si(g, "Intercambiar LT y RT del mando", "gatillos_inv")
			var ul := _l("Pulsa un botón del mando para comprobarlo.", fx, 18, AMAR); g.add_child(ul); var rec := func(x): ul.text = "Botón recibido: %s" % x
			P.mando.recibido.connect(rec); ul.tree_exiting.connect(func(): P.mando.recibido.disconnect(rec))
			for e in [["", "Teclado", "Mando"], ["Moverse", "W A S D", "Palanca izq."], ["Interactuar", "E", "LT"], ["Usar linterna", "F", "RT"], ["Correr", "Mayús", "Clic palanca izq."], ["Agacharse", "Ctrl / C", "LB"], ["Bolsa / volver", "Tab / I", "B"], ["Elegir en menús", "Intro", "A"], ["Menú", "Esc / P", "Start"]]:
				var r := HBoxContainer.new(); var c1 := TENUE if e[0] != "" else AMAR
				for k in 3: var a := _l(e[k], fx if k == 0 else fm, 18 if k == 0 else 17, c1 if k == 0 or e[0] == "" else CREMA); a.size_flags_horizontal = Control.SIZE_EXPAND_FILL; a.size_flags_stretch_ratio = 1.0; a.custom_minimum_size.x = 10; a.clip_text = true; r.add_child(a)
				g.add_child(r)
		3: _op(g, "Controles en pantalla", "tactil", {"auto": "Automático", "si": "Siempre", "no": "Nunca"}); _des(g, "Sensibilidad de la mirada", "sens_tactil", 0.3, 3.0); _des(g, "Tamaño de los botones", "tam_botones", 0.7, 1.6); _des(g, "Opacidad", "op_botones", 0.15, 1.0); _bot(g, "Colocar los botones", func(): _editor(atras)).disabled = mesa != null; _bot(g, "Restaurar posiciones", func(): Ajustes.pon("pos_botones", {}); aviso("Posiciones restauradas."))
	if _pest == 4: _pestana_vr(g)
	if _pest == 1: _si(g, "Subtítulos", "subtitulos"); _des(g, "Tamaño de los subtítulos", "tam_sub", 0.8, 1.8)
	v.add_child(_b("Volver", atras)); _abre("ajustes", c); c.set_meta("atras", atras)

func _pestana_vr(g: Control) -> void:
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 4); var bs := []
	for e in [["OFF", false], ["ON", true]]: var b := Button.new(); b.text = e[0]; b.toggle_mode = true; b.add_theme_font_size_override("font_size", 17); b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; b.pressed.connect(func(): Sonido.ui("tecla", -14); P.vr.pide(e[1])); bs.append(b); h.add_child(b)
	_fila(g, "Modo VR", h); _des(g, "Separación de ojos", "vr_ipd", 55, 75, 1, " mm"); var ca := _bot(g, "Calibrar la orientación", func(): P.vr.calibra(); P.vr.mensaje = "Al volver al juego, mira al frente durante cinco segundos."; P.vr.estado_cambiado.emit())
	if OS.has_feature("web") and Ajustes.movil: _bot(g, "Pantalla completa", func(): DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN else DisplayServer.WINDOW_MODE_FULLSCREEN))
	var l := _l("", fx, 18, AMAR); l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; g.add_child(l)
	var a := _l("Para visores en los que se mete el móvil. Al mover la cabeza cambia hacia dónde miras. Para caminar y agacharte (LB) hace falta un mando. Con B se sale de los menús y las notas. Para volver a este menú, pulsa Start o mantén un dedo en la pantalla.", fx, 17, TENUE); a.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; g.add_child(a)
	var f := func(): l.text = P.vr.mensaje; ca.disabled = P.vr.estado != ModoVR.ENCENDIDO; bs[0].set_pressed_no_signal(P.vr.estado == ModoVR.APAGADO); bs[1].set_pressed_no_signal(P.vr.estado != ModoVR.APAGADO)
	f.call(); P.vr.estado_cambiado.connect(f); l.tree_exiting.connect(func(): P.vr.estado_cambiado.disconnect(f))

func _fila(g: Control, t: String, w: Control) -> void:
	var r := HBoxContainer.new(); r.custom_minimum_size.y = 44; var a := _l(t, fx, 19); a.size_flags_horizontal = Control.SIZE_EXPAND_FILL; a.vertical_alignment = VERTICAL_ALIGNMENT_CENTER; r.add_child(a); w.custom_minimum_size.x = 330; w.size_flags_vertical = Control.SIZE_SHRINK_CENTER; r.add_child(w); g.add_child(r)
func _des(g: Control, t: String, k: String, a: float, b: float, paso := 0.05, unidad := "") -> void:
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 12); var s := HSlider.new(); s.min_value = a; s.max_value = b; s.step = paso; s.value = Ajustes.v[k]; s.size_flags_horizontal = Control.SIZE_EXPAND_FILL; s.size_flags_vertical = Control.SIZE_SHRINK_CENTER; s.custom_minimum_size.y = 30; var f := func(x: float) -> String: return str(int(x)) + unidad if paso >= 1 else "%d %%" % roundi(x * 100)
	var l := _l(f.call(s.value), fm, 16, TENUE); l.custom_minimum_size.x = 62; l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT; s.value_changed.connect(func(x): Ajustes.pon(k, x); l.text = f.call(x)); h.add_child(s); h.add_child(l); _fila(g, t, h)
func _op(g: Control, t: String, k: String, o: Dictionary) -> void:
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 4); var bs := []
	for x in o: var b := Button.new(); b.text = o[x]; b.add_theme_font_size_override("font_size", 17); b.toggle_mode = true; b.button_pressed = Ajustes.v[k] == x; b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; bs.append(b); b.pressed.connect(func(): Ajustes.pon(k, x); Sonido.ui("tecla", -14); for q in bs: q.set_pressed_no_signal(q == b)); h.add_child(b)
	_fila(g, t, h)
func _si(g: Control, t: String, k: String) -> void: _op(g, t, k, {false: "No", true: "Sí"})
func _bot(g: Control, t: String, f: Callable) -> Button: var b := Button.new(); b.text = t; b.add_theme_font_size_override("font_size", 18); b.alignment = HORIZONTAL_ALIGNMENT_LEFT; b.custom_minimum_size.y = 42; b.pressed.connect(f); g.add_child(b); return b
func _editor(atras: Callable) -> void:
	var c := _fondo(0.7); var v := VBoxContainer.new(); v.set_anchors_and_offsets_preset(Control.PRESET_CENTER_LEFT, Control.PRESET_MODE_MINSIZE, 60); v.add_child(_l("Arrastra cada botón a su sitio.", fx, 22)); var ed := Tactil.new(); ed.jugador = P.jugador; ed.editando = true; v.add_child(_b("Hecho", func(): Ajustes.guardar(); abre_ajustes(atras))); c.add_child(v); _abre("editor", c); c.add_child(ed); c.set_meta("atras", func(): abre_ajustes(atras))

# inventario
var _sel := 0
func abre_inventario() -> void:
	var c := _fondo(0.72); var v := _centro(c, 1040, 600); _titulo(v, "INVENTARIO"); var h := HBoxContainer.new(); h.add_theme_constant_override("separation", 34); h.size_flags_vertical = Control.SIZE_EXPAND_FILL; v.add_child(h); var iz := ScrollContainer.new(); iz.custom_minimum_size.x = minf(380, lienzo().x * 0.36); iz.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED; h.add_child(iz); var li := VBoxContainer.new(); li.size_flags_horizontal = Control.SIZE_EXPAND_FILL; iz.add_child(li)
	var de := VBoxContainer.new(); de.size_flags_horizontal = Control.SIZE_EXPAND_FILL; h.add_child(de); var vis := Visor.new(); vis.size_flags_vertical = Control.SIZE_EXPAND_FILL; vis.custom_minimum_size.y = 180; de.add_child(vis); var nom := _l("", ft, 26); var des := _l("", fx, 18, TENUE); des.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; des.custom_minimum_size.y = 52; de.add_child(nom); de.add_child(des)
	var pr: Button = null; var elige := func(id: String): var d: Dictionary = Partida.fichas[id]; vis.muestra(d.modelo); nom.text = d.nombre; des.text = d.get("desc", "")
	for id in Partida.inventario: var b := _b(Partida.fichas[id].nombre, elige.bind(id)); b.add_theme_font_size_override("font_size", 20); li.add_child(b); if pr == null: pr = b; elige.call(id)
	if Partida.inventario.is_empty(): li.add_child(_l("Las manos vacías.", fx, 18, TENUE)); nom.text = "La carta"; des.text = "«Le devolvemos la llave que dejó aquí de niño. Puede venir a recoger el resto cuando quiera. La puerta estará abierta.» No hay llave en el sobre."
	if not Partida.documentos.is_empty():
		li.add_child(_l("PAPELES", ft, 18, AMAR))
		for id in Partida.documentos: var d: Dictionary = Partida.fichas[id]; var b := _b(d.get("nombre", "Cinta %d" % [4, 9, 11, 12][int(d.get("n", 1)) - 1]), func(): P.inspecciona(d)); b.add_theme_font_size_override("font_size", 18); b.custom_minimum_size.y = 38; li.add_child(b)
	var pie := _l(Partida.pendiente(), fm, 17, CREMA); pie.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; v.add_child(pie); v.add_child(_b("Cerrar", func(): P.alterna_inventario())); _abre("inventario", c); if pr and not Ajustes.tactil(): pr.grab_focus()

# documentos
func abre_doc(d: Dictionary) -> void:
	if not d.has("img"): return
	var c := _fondo(0.80); var t := TextureRect.new(); t.texture = Materiales.papel(d.img); t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED; t.set_anchors_preset(Control.PRESET_FULL_RECT); t.offset_top = 28; t.offset_bottom = -74; t.offset_left = 20; t.offset_right = -20; t.modulate = Color(0.93, 0.91, 0.86); c.add_child(t); var b := _b("Dejar" if nombre != "inventario" else "Volver", func(): P.cierra_doc()); b.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM, Control.PRESET_MODE_MINSIZE, 14); c.add_child(b); var desde := nombre == "inventario"; _abre("doc", c); c.set_meta("inv", desde); P.menu_abierto(); if not Ajustes.tactil(): b.grab_focus()

# teclado numerico
func abre_teclado(o: Interactivo) -> void:
	_teclado_o = o; var c := _fondo(0.5); var v := _centro(c, 340); var dsp := _l("- - - -", fm, 40, AMAR); dsp.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; v.add_child(dsp); var g := GridContainer.new(); g.columns = 3; g.add_theme_constant_override("h_separation", 8); g.add_theme_constant_override("v_separation", 8); v.add_child(g); var cod := [""]; var pinta := func(): dsp.text = " ".join(PackedStringArray(range(4).map(func(i): return cod[0][i] if i < cod[0].length() else "-")))
	var pulsa := func(k: String):
		Sonido.ui("tecla", -8, 1.0 + 0.03 * k.unicode_at(0) / 10.0)
		if k == "C": cod[0] = ""
		elif cod[0].length() < 4: cod[0] += k
		pinta.call()
		if cod[0].length() == 4:
			if cod[0] == "1411": Partida.marca("codigo"); Sonido.en("correcto", o.global_position, -4); P.mundo.puertas.archivo.bloqueada = false; o.refresca(); P.cierra_menu(); P.mundo.puertas.archivo.abre(0.5)
			else: Sonido.en("error", o.global_position, -6); cod[0] = ""; get_tree().create_timer(0.45).timeout.connect(func(): if is_instance_valid(dsp): pinta.call())
	for k in ["1", "2", "3", "4", "5", "6", "7", "8", "9", "C", "0"]: var b := _b(k, pulsa.bind(k), 74); b.alignment = HORIZONTAL_ALIGNMENT_CENTER; b.custom_minimum_size = Vector2(80, 62); g.add_child(b)
	c.set_meta("pulsa", pulsa); v.add_child(_b("Dejar", func(): P.cierra_menu())); _abre("teclado", c); P.menu_abierto()

## con mando y sin nada elegido (menus abiertos en el movil), el primer boton elige el primer elemento
func _input(e: InputEvent) -> void:
	if menu == null or not (e is InputEventJoypadButton and e.pressed or e is InputEventJoypadMotion and e.axis < 2 and absf(e.axis_value) > 0.6): return
	if e is InputEventJoypadButton and not e.button_index in [JOY_BUTTON_A, JOY_BUTTON_DPAD_UP, JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_RIGHT]: return
	var f := menu.get_viewport().gui_get_focus_owner(); if f and menu.is_ancestor_of(f): return
	f = menu.find_next_valid_focus(); if f and menu.is_ancestor_of(f): f.grab_focus(); get_viewport().set_input_as_handled()

func _unhandled_key_input(e: InputEvent) -> void:
	if nombre == "teclado" and e.pressed and not e.echo:
		var k := OS.get_keycode_string(e.keycode).replace("Kp ", "")
		if k.length() == 1 and k in "0123456789": menu.get_meta("pulsa").call(k)
		elif e.keycode == KEY_BACKSPACE: menu.get_meta("pulsa").call("C")

# carga
func carga(p: float) -> void:
	if ventana_carga == null:
		ventana_carga = Control.new(); ventana_carga.set_anchors_preset(Control.PRESET_FULL_RECT); var f := ColorRect.new(); f.color = Color(0.02, 0.026, 0.024); f.set_anchors_preset(Control.PRESET_FULL_RECT); ventana_carga.add_child(f); raiz.add_child(ventana_carga); var l := _l("COMPLEJO N.º 17", ft, 40); l.set_anchors_and_offsets_preset(Control.PRESET_CENTER); l.grow_horizontal = Control.GROW_DIRECTION_BOTH; l.grow_vertical = Control.GROW_DIRECTION_BOTH; ventana_carga.add_child(l); var b := ColorRect.new(); b.color = Color(CREMA, 0.15); b.set_anchors_preset(Control.PRESET_CENTER); b.size = Vector2(300, 3); b.position += Vector2(-150, 40); ventana_carga.add_child(b); _barra = ColorRect.new(); _barra.color = AMAR; _barra.size = Vector2(0, 3); b.add_child(_barra)
	_barra.size.x = 300 * p; if p >= 1.0: ventana_carga.queue_free(); ventana_carga = null

# final
func tarjeta(t: String, seg: float, f: Font = null, n := 26) -> void:
	var c := Control.new(); c.set_anchors_preset(Control.PRESET_FULL_RECT); c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for m in ([[0.135, 0.475], [0.525, 0.865]] if P.vr.toca() else [[0.0, 1.0]]): # en VR, el mismo texto para cada ojo
		var l := _l(t, f if f else fm, n if not P.vr.toca() else int(n * 0.72)); l.set_anchors_preset(Control.PRESET_FULL_RECT); l.anchor_left = m[0]; l.anchor_right = m[1]; l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER; l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; c.add_child(l)
	c.modulate.a = 0; raiz.add_child(c); var w := create_tween(); w.tween_property(c, "modulate:a", 1.0, 1.2); w.tween_interval(seg); w.tween_property(c, "modulate:a", 0.0, 1.2); await w.finished; c.queue_free(); await get_tree().create_timer(0.7).timeout
