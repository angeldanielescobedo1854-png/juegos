extends Node
## Reproduccion espacial. Si el sonido nace en otra sala, llega por la puerta que lo conecta
## y pierde fuerza por cada puerta cerrada: nunca suena "a traves" de la pared sin motivo.
signal subtitulo(texto: String, seg: float)
var mundo: Node = null
var _cache := {}
var _p3: Array[AudioStreamPlayer3D] = []
var _p2: Array[AudioStreamPlayer] = []
var _amb := {}          # nombre -> AudioStreamPlayer
var _amb_obj := {}
var _mus: AudioStreamPlayer
var silencio := 1.0     # el director puede vaciar el ambiente

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for i in 18:
		var p := AudioStreamPlayer3D.new(); p.bus = "Efectos"; p.max_distance = 46; p.unit_size = 3.2; p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE; p.max_polyphony = 1; add_child(p); _p3.append(p)
	for i in 8: var p := AudioStreamPlayer.new(); p.bus = "Efectos"; add_child(p); _p2.append(p)
	_mus = AudioStreamPlayer.new(); _mus.bus = "Musica"; add_child(_mus)

func carga(n: String) -> AudioStream:
	if not _cache.has(n):
		var r := "res://assets/audio/%s.ogg" % n
		if not ResourceLoader.exists(r): push_warning("sonido ausente: " + n); return null
		_cache[n] = load(r)
	return _cache[n]

func ui(n: String, db := 0.0, tono := 1.0, bus := "Efectos") -> AudioStreamPlayer:
	var s := carga(n); if s == null: return null
	for p in _p2: if not p.playing: p.stream = s; p.volume_db = db; p.pitch_scale = tono; p.bus = bus; p.play(); return p
	return null

func en(n: String, pos: Vector3, db := 0.0, tono := 1.0, bus := "Efectos", directo := false) -> AudioStreamPlayer3D:
	var s := carga(n); if s == null: return null
	var libre: AudioStreamPlayer3D = null
	for p in _p3: if not p.playing: libre = p; break
	if libre == null: return null
	var q := pos; var cut := 20500.0
	if mundo and not directo: var c: Dictionary = mundo.camino_sonido(pos); q = c.pos; db += c.db; cut = c.cut
	libre.stream = s; libre.global_position = q; libre.volume_db = db; libre.pitch_scale = tono; libre.bus = bus; libre.attenuation_filter_cutoff_hz = cut; libre.attenuation_filter_db = -24.0 if cut < 20000 else 0.0; libre.play(); return libre

## bucle anclado a un nodo (generador, television)
func bucle(n: String, padre: Node3D, db := 0.0, dist := 16.0, un := 1.6) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new(); p.stream = carga(n); p.bus = "Ambiente"; p.volume_db = db; p.max_distance = dist; p.unit_size = un; padre.add_child(p); p.play(); return p

func voz(n: String, pos, texto: String, db := 0.0) -> void:
	var s := carga(n); if s == null: return
	if pos == null: ui(n, db, 1.0, "Voces")
	else: en(n, pos, db + 4.0, 1.0, "Voces")
	if texto != "": subtitulo.emit(texto, s.get_length())

func ambiente(d: Dictionary) -> void: _amb_obj = d # nombre -> volumen lineal

func musica(n: String, db := -10.0, seg := 4.0) -> void:
	var t := create_tween()
	if n == "": t.tween_property(_mus, "volume_db", -60.0, seg); t.tween_callback(_mus.stop); return
	_mus.stream = carga(n); _mus.volume_db = -50.0; _mus.play(); t.tween_property(_mus, "volume_db", db, seg)

func _process(dt: float) -> void:
	for n in _amb_obj:
		if n != "" and not _amb.has(n): var p := AudioStreamPlayer.new(); p.stream = carga(n); p.bus = "Ambiente"; p.volume_db = -60; add_child(p); p.play(randf() * 4.0); _amb[n] = p
	for n in _amb.keys():
		var p: AudioStreamPlayer = _amb[n]; var o: float = _amb_obj.get(n, 0.0) * silencio; var a := db_to_linear(p.volume_db); a = move_toward(a, o, dt * 0.45)
		p.volume_db = linear_to_db(maxf(a, 0.0008))
		if o <= 0.0 and a <= 0.001: p.queue_free(); _amb.erase(n)

func para_todo() -> void:
	for p in _p3: p.stop()
	for p in _p2: p.stop()
	_amb_obj = {}
