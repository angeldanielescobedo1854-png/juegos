class_name Director extends Node
## Director de tension. Decide cuando ocurre algo y, sobre todo, cuando no ocurre nada.
## Cada suceso comprueba que tiene sentido en ese lugar y momento; si no, se descarta.
var mundo: Mundo
var pres: Presencia
var tension := 0.0
var espera := 70.0
var vacio := 0.0             # silencio planificado
var _hist: Array[String] = []
var _cuenta := {}
var _pend := 0.0             # busca sitio para la presencia
var _salida := {}            # sala -> instante en que se abandono
var _ant := "EXT"
var _t := 0.0
var _eco := 0.0
var _pasos_eco := 0
var _colum := 0.0
var _escena := false
var log := []                # para las pruebas
const PA := ["Atención. Las actividades terminan a las diecinueve horas.", "Se ruega a las familias que permanezcan en…", "Por favor, no respondan si…", "Recuento de la tarde. Falta… no. No falta nadie.", "Sobra uno.", "Doscientos once. Doscientos doce.", "Buenas noches. Gracias por quedarse."]
# id: [peso, energia minima, sectores, maximo por partida]
const SUCESOS := {
	"nada": [9.0, 0, "ABCDEFG", 99], "silencio": [4.0, 0, "ABCDEF", 6], "luz_tiembla": [5.0, 0, "ABCDEF", 8], "luz_muere": [3.0, 0, "ABCDE", 4], "puerta_lejos": [6.0, 0, "ABCDE", 6], "pasos_arriba": [4.0, 0, "ABD", 3], "puerta_mueve": [5.0, 0, "ABCDE", 5],
	"golpe_pared": [4.0, 0, "ABCDEF", 4], "megafonia": [3.0, 1, "ABCDEF", 4], "sala_vacia": [6.0, 0, "ABCDEF", 6], "silueta": [3.2, 0, "ABCDEFG", 4], "ventana_lejana": [4.0, 0, "G", 2], "columpio": [4.0, 0, "GAB", 3], "ascensor": [3.0, 2, "AE", 2], "telefono": [2.0, 0, "AG", 1],
	"eco_pasos": [3.0, 0, "BDEF", 3], "manilla": [3.0, 0, "BCD", 2], "pelota": [3.0, 0, "BCE", 2], "globo": [2.5, 0, "C", 2], "metal": [5.0, 0, "ADE", 5], "rama": [5.0, 0, "GAB", 5], "correteo": [2.0, 0, "BC", 2], "susurro": [0.7, 1, "BCDEF", 1], "linterna": [0.9, 0, "ABCDE", 1],
	"mecedora": [3.0, 0, "BC", 2], "camilla": [2.0, 1, "D", 1], "reloj": [0.6, 0, "A", 1], "radio": [2.0, 0, "ABG", 2], "sillas_cara_pared": [2.0, 1, "ABD", 1], "television": [2.0, 0, "B", 1], "pasillo_mas_largo": [1.2, 1, "ABD", 1]}

func monta(w: Mundo) -> void:
	mundo = w; pres = Presencia.new(); pres.monta(w); w.cambio_sala.connect(_cambia); Partida.cambio.connect(_marca)

func empieza() -> void:
	tension = 0.0; espera = randf_range(55, 85); vacio = 0; _hist.clear(); _cuenta.clear(); _pend = 0; _salida.clear(); _ant = mundo.sala_j; _escena = false; pres.quita(); mundo.forzado.clear(); mundo.apagados.clear(); Sonido.silencio = 1.0
	for id in Partida.movidos: if mundo.nodos.has(id): _aplica_mov(id, Partida.movidos[id])
	if Partida.energia >= 2: _directorio(); _generadores()

func _process(dt: float) -> void:
	if not mundo.principal.jugando(): return
	_t += dt; _ambiente(); _columpio(dt)
	tension = clampf(tension - dt * 0.004, 0.0, 1.0); vacio = maxf(0.0, vacio - dt); Sonido.silencio = move_toward(Sonido.silencio, 0.0 if vacio > 0 else 1.0, dt * 0.25)
	if _pend > 0.0: _pend -= dt; if fmod(_t, 0.4) < dt and pres.busca_sitio(): _pend = 0.0; _anota("silueta")
	if _eco > 0.0: _eco -= dt
	if _escena: return
	espera -= dt
	if espera <= 0.0: _turno()

func _turno() -> void:
	var prog := (Partida.energia * 0.25 + (0.25 if Partida.m("recuento") else 0.0) + minf(Partida.tiempo / 2400.0, 0.35)); espera = lerpf(randf_range(48, 125), randf_range(28, 85), prog) * (1.35 if tension > 0.6 else 1.0)
	var sec: String = Plano.salas[mundo.sala_j].sector; var cs := {}; var tot := 0.0
	for k in SUCESOS:
		var s: Array = SUCESOS[k]
		if Partida.energia < s[1] or not sec in s[2] or _cuenta.get(k, 0) >= s[3] or k in _hist.slice(-3) and k != "nada": continue
		var w: float = s[0] / (1.0 + 0.35 * float(Partida.memoria.vistos.get(k, 0))) # lo visto en otras partidas pesa menos
		if k == "nada": w *= 1.6 if tension > 0.55 else 0.8
		cs[k] = w; tot += w
	for intento in 7:
		var r := randf() * tot; var k := ""
		for q in cs: r -= cs[q]; if r <= 0: k = q; break
		if k == "" or not cs.has(k): continue
		if lanza(k): _hist.append(k); return
		tot -= cs[k]; cs.erase(k)

func lanza(k: String) -> bool:
	if k == "nada": return true
	var ok: bool = call("_s_" + k)
	if ok: _cuenta[k] = _cuenta.get(k, 0) + 1; if k != "silueta": _anota(k)
	return ok
func _anota(k: String) -> void:
	log.append(k); tension = minf(1.0, tension + {"silueta": 0.5, "susurro": 0.5, "luz_muere": 0.3, "correteo": 0.35}.get(k, 0.16)); Partida.memoria.vistos[k] = int(Partida.memoria.vistos.get(k, 0)) + 1; Partida.guarda_memoria()

func la_vio() -> void: vacio = maxf(vacio, 14.0); espera = maxf(espera, 60.0); if randf() < 0.45: Sonido.ui("subgrave", -12)

# --- utilidades ------------------------------------------------------------
func _yo() -> Vector3: return mundo.camara.global_position
func _cerca(mn: int, mx: int, pred := Callable()) -> Array:
	var r := []
	for id in Plano.orden: if id != "EXT" and id != "ELV": var d := mundo.dist_salas(mundo.sala_j, id); if d >= mn and d <= mx and (not pred.is_valid() or pred.call(id)): r.append(id)
	return r
func _oculta(id: String) -> bool: return not mundo.visibles.has(id)
func altavoz() -> Vector3:
	var m := 1e9; var r := _yo() + Vector3(0, 1, -3)
	for k in mundo.nodos: if k.begins_with("alt_"): var p: Vector3 = mundo.nodos[k].global_position; var d := p.distance_to(_yo()) + 7.0 * mundo.dist_salas(mundo.sala_j, k.trim_prefix("alt_").to_upper()); if d < m: m = d; r = p
	return r
func megafono(n: int, db := 0.0) -> void: Sonido.voz("pa_%d" % n, altavoz(), PA[n - 1], db)

# --- sucesos ---------------------------------------------------------------
func _s_silencio() -> bool: vacio = randf_range(22, 45); return true
func _s_luz_tiembla() -> bool:
	if not mundo.encendida(mundo.sala_j): return false
	mundo.rafaga(mundo.sala_j, randf_range(0.6, 2.2)); Sonido.en("luz_enciende", mundo.centro(mundo.sala_j) + Vector3.UP, -18); return true
func _s_luz_muere() -> bool:
	var c := _cerca(1, 1, func(i): return mundo.encendida(i) and mundo.visibles.has(i) and i != mundo.sala_j)
	if c.is_empty(): c = [mundo.sala_j] if mundo.encendida(mundo.sala_j) and Partida.m("linterna") else []
	if c.is_empty(): return false
	_muere(c.pick_random()); return true
func _muere(id: String) -> void:
	mundo.rafaga(id, 1.1); await _s(1.1); mundo.fuerza(id, 0.0); Sonido.en("luz_muere", mundo.centro(id) + Vector3.UP, -6); get_tree().create_timer(randf_range(45, 100)).timeout.connect(func(): mundo.suelta(id))
func _s(t: float) -> Signal: return get_tree().create_timer(t, false).timeout
func _s_puerta_lejos() -> bool:
	var c := _cerca(2, 4); if c.is_empty(): return false
	Sonido.en("puerta_lejos", mundo.centro(c.pick_random()), 2, randf_range(0.9, 1.05)); return true
func _s_pasos_arriba() -> bool:
	if mundo.sala_j in ["D8", "EXT"]: return false
	Sonido.en("pasos_arriba" if randf() < 0.5 else "pasos_arriba_2", _yo() + Vector3(randf_range(-2, 2), 3.2, randf_range(-2, 2)), 0, 1.0, "Efectos", true); return true
func _s_puerta_mueve() -> bool:
	var c := []
	for id in mundo.puertas:
		var p: Puerta = mundo.puertas[id]
		if p.fija or p.bloqueada or p.es_ascensor() or p.h.get("muro", false) or p.h.b == "" or not Partida.puertas.has(id): continue
		var d := p.global_position.distance_to(_yo()); if d > 5 and d < 24 and not mundo.camara.is_position_in_frustum(p.global_position + Vector3.UP): c.append(p)
	if c.is_empty(): return false
	var p: Puerta = c.pick_random(); if p.meta > 0.3: p.cierra(randf_range(0.5, 0.8)) if randf() < 0.7 else p.cierra(1.8, "puerta_golpe")
	else: p.abre(0.35)
	return true
func _s_golpe_pared() -> bool:
	var s: Dictionary = Plano.salas[mundo.sala_j]; if mundo.sala_j == "EXT": return false
	var y := _yo(); var ps := [Vector3(s.x0, y.y, y.z), Vector3(s.x1, y.y, y.z), Vector3(y.x, y.y, s.z0), Vector3(y.x, y.y, s.z1)]; ps.sort_custom(func(a, b): return a.distance_to(y) < b.distance_to(y)); Sonido.en("golpe_pared" if randf() < 0.5 else "golpe_pared_1", ps[randi() % 2], -3, randf_range(0.85, 1.0), "Efectos", true); return true
func _s_megafonia() -> bool: megafono([1, 2, 3, 4, 5].pick_random() if Partida.energia >= 2 else [1, 2, 3].pick_random()); return true
func _s_sala_vacia() -> bool:
	var c := _cerca(1, 1, func(i): return _oculta(i)); if c.is_empty(): return false
	var id: String = c.pick_random(); var n: String = {"B": ["silla_mueve", "canica", "caja_musica"], "C": ["canica", "caja_musica", "silla_mueve"], "D": ["silla_mueve", "arrastre", "cristal"], "E": ["metal_lejos_1", "arrastre", "gota_1"]}.get(Plano.salas[id].sector, ["silla_mueve", "arrastre"]).pick_random(); Sonido.en(n, mundo.centro(id), 0, randf_range(0.92, 1.05)); return true
func _s_silueta() -> bool:
	if Partida.tiempo < 150 or pres.activa: return false
	_pend = 45.0; return true
func _s_ventana_lejana() -> bool:
	var n: Node3D = mundo.nodos.luz_lejana; if n.visible: return false
	n.visible = true; get_tree().create_timer(randf_range(25, 50)).timeout.connect(func(): n.visible = false); return true
func _s_columpio() -> bool:
	if _colum > 0 or _yo().distance_to(mundo.nodos.columpio.global_position) > 26: return false
	_colum = 24.0; return true
func _s_ascensor() -> bool: return mundo.ascensor.solo()
func _s_telefono() -> bool:
	if not mundo.sala_j in ["H1", "HX", "A4", "EXT"]: return false
	var o := "G1" if mundo.sala_j == "EXT" else "A2"; var p := Sonido.en("telefono", mundo.centro(o), 1); if p == null: return false
	_calla_al_llegar(p, o); return true
func _calla_al_llegar(p: AudioStreamPlayer3D, o: String) -> void:
	for i in 40:
		await _s(0.25)
		if mundo.sala_j == o or mundo.visibles.has(o) and mundo.centro(o).distance_to(_yo()) < 3.2: p.stop(); return
func _s_eco_pasos() -> bool: _eco = 14.0; return true
func _s_manilla() -> bool:
	for id in ["h3", "h9", "archivo", "c_verde", "recreo"]:
		var p: Puerta = mundo.puertas[id]; if p.bloqueada and p.global_position.distance_to(_yo()) < 7 and p.global_position.distance_to(_yo()) > 1.8: Sonido.en("puerta_bloq", p.global_position + Vector3.UP, -4); get_tree().create_timer(1.5).timeout.connect(func(): Sonido.en("puerta_bloq", p.global_position + Vector3.UP, -9, 0.95)); return true
	return false
func _s_pelota() -> bool:
	for e in [["pelota_b0", "B0", Vector3(-3.0, 0, 0)], ["pelota_e3", "E3", Vector3(1.6, 0, 1.4)]]:
		var n: Node3D = mundo.nodos[e[0]]; if mundo.visibles.has(e[1]) and n.global_position.distance_to(_yo()) < 14 and not Partida.movidos.has(e[0]): var t := create_tween().set_parallel(); t.tween_property(n, "global_position", n.global_position + e[2], 5.5).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT); t.tween_property(n, "rotation:z", 14.0, 5.5).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_SINE); Sonido.en("canica", n.global_position, -14, 0.55); Partida.movidos[e[0]] = [e[2].x, e[2].z, 0.0]; return true
	return false
func _s_globo() -> bool:
	# siempre un poco mas cerca que la ultima vez que se miro
	var n: Node3D = mundo.nodos.globo; if mundo.se_ve(n.global_position + Vector3(0, 0.2, 0)) or mundo.sala_j == "C0": return false
	var m: Array = Partida.movidos.get("globo", [0.0, 0.0, 0.0]); Partida.movidos["globo"] = [m[0] + 0.35, m[1] - 4.2, 0.0]; _aplica_mov("globo", Partida.movidos["globo"]); return true
func _s_metal() -> bool: Sonido.en("metal_lejos_%d" % randi_range(1, 3), _yo() + Vector3(randf_range(-14, 14), 2, randf_range(-14, 14)), 0, randf_range(0.85, 1.05), "Efectos", true); return true
func _s_rama() -> bool: Sonido.en("rama" if randf() < 0.6 else "rafaga", _yo() + Vector3(randf_range(-9, 9), 0, randf_range(-9, 9)), -4 if mundo.sala_j == "EXT" else -12, 1.0, "Efectos", true); return true
func _s_correteo() -> bool:
	var c := _cerca(1, 2, func(i): return _oculta(i)); if c.is_empty(): return false
	Sonido.en("correteo", mundo.centro(c.pick_random()), 3); return true
func _s_susurro() -> bool:
	if mundo.jugador.quieto < 2.5: return false
	Sonido.en("susurro_b" if randf() < 0.6 else "susurro_c", _yo() + mundo.camara.global_basis.z * 0.9, -14, 1.0, "Voces", true); return true
func _s_linterna() -> bool:
	if not Partida.m("linterna") or not mundo.jugador.encendida or mundo.encendida(mundo.sala_j): return false
	mundo.jugador.parpadeo = 1.6; return true
func _s_mecedora() -> bool:
	for k in ["mecedora", "mecedora_c3"]:
		var n: Node3D = mundo.nodos[k]; if n.global_position.distance_to(_yo()) > 11 or mundo.se_ve(n.global_position + Vector3(0, 0.6, 0)): continue
		var b := n.transform; var t := create_tween(); t.tween_method(func(q: float): n.transform = b * Transform3D(Basis(Vector3.RIGHT, 0.13 * exp(-q * 0.16) * sin(q * 2.6)), Vector3.ZERO), 0.0, 22.0, 22.0); t.tween_callback(func(): n.transform = b); for i in 5: get_tree().create_timer(0.6 + i * 2.4).timeout.connect(func(): Sonido.en("crujido_%d" % (i % 4 + 1), n.global_position, -10 - i * 3))
		return true
	return false
func _s_camilla() -> bool:
	var n: Node3D = mundo.nodos.camilla_d0; if mundo.sala_j == "D0" or mundo.se_ve(n.global_position + Vector3(0, 0.8, 0)): return false
	Partida.movidos["camilla_d0"] = [7.0, -1.3, 78.0]; _aplica_mov("camilla_d0", Partida.movidos["camilla_d0"]); Sonido.en("arrastre", mundo.centro("D0"), 0); return true
func _s_reloj() -> bool:
	var n: MeshInstance3D = mundo.nodos.reloj_rec; if mundo.se_ve(n.global_position): return false
	n.mesh = Modelos.malla("reloj_1901"); get_tree().create_timer(70).timeout.connect(func(): if not mundo.se_ve(n.global_position): n.mesh = Modelos.malla("reloj_19")); return true
func _s_radio() -> bool:
	var o: String = {"A": "A1", "B": "B1", "G": "G1"}.get(Plano.salas[mundo.sala_j].sector, ""); if o == "" or mundo.centro(o).distance_to(_yo()) > 18 or mundo.sala_j == o: return false
	var p := Sonido.en("estatica", mundo.centro(o), -4); if p == null: return false
	get_tree().create_timer(3.4).timeout.connect(p.stop); return true
func _s_sillas_cara_pared() -> bool:
	if Partida.m("sillas_giradas") or mundo.visibles.has("A4") or not Partida.salas.has("A4"): return false
	Partida.marca("sillas_giradas"); for id in ["silla_com_100", "silla_com_110", "silla_sola"]: Partida.movidos[id] = [0.0, 0.0, 180.0]; _aplica_mov(id, Partida.movidos[id])
	return true
func _s_television() -> bool:
	if mundo.visibles.has("BS"): return false
	var m := (mundo.nodos.tv_estar_p as MeshInstance3D).material_override as ShaderMaterial; m.set_shader_parameter("foto", Materiales.papel("foto_monitor")); m.set_shader_parameter("mezcla", 0.85); return true
func _s_pasillo_mas_largo() -> bool:
	if mundo.sala_j == "EXT": return false
	vacio = 20.0; Sonido.en("pasos_lejos", mundo.centro(_cerca(2, 5).pick_random()), 4); return true
func _columpio(dt: float) -> void:
	if _colum <= 0.0: return
	var a := _colum; _colum -= dt; var k := minf(1.0, _colum / 8.0); mundo.nodos.columpio_0.rotation.x = 0.36 * k * sin(_t * 2.1); if fmod(a, 3.0) < fmod(_colum, 3.0): Sonido.en("columpio", mundo.nodos.columpio.global_position + Vector3(-0.8, 2, 0), 0)

# --- objetos que no estan donde estaban ------------------------------------
func _aplica_mov(id: String, m: Array) -> void:
	var n: Node3D = mundo.nodos[id]; var b: Transform3D = n.get_meta("base"); n.transform = Transform3D(Basis(Vector3.UP, deg_to_rad(m[2])) * b.basis, b.origin + Vector3(m[0], 0, m[1])); n.reset_physics_interpolation()

func _cambia(id: String) -> void:
	if not mundo.principal.jugando(): return
	Partida.salas[id] = int(Partida.salas.get(id, 0)) + 1; _salida[_ant] = _t; _ant = id; _recoloca(); _escenas(id)

func _recoloca() -> void:
	if randf() > 0.34 or Partida.tiempo < 200: return
	var c := []
	for m in Plano.muebles: if m.mov and m.id != "" and not m.id in ["globo", "pelota_b0", "pelota_e3", "camilla_d0", "silla_escena", "silla_d2"] and Partida.salas.has(m.sala) and _oculta(m.sala) and _t - _salida.get(m.sala, _t) > 25 and not Partida.movidos.has(m.id): c.append(m)
	if c.is_empty(): return
	var m: Dictionary = c.pick_random(); var a := randf() * TAU; var r := randf_range(0.0, 0.28); Partida.movidos[m.id] = [cos(a) * r, sin(a) * r, [180.0, 90.0, -70.0, 35.0].pick_random()]; _aplica_mov(m.id, Partida.movidos[m.id]); _anota("mueble_movido")

# --- escenas ligadas al avance ---------------------------------------------
func _escenas(id: String) -> void:
	match id:
		"C4": if not Partida.m("teatro_luz"): _teatro()
		"D1": if Partida.energia >= 1 and not Partida.m("cristal"): Partida.marca("cristal"); pres.pon("sentada", Vector3(13.6, 0, -18.8), 180.0, 0.0, true); _cristal()
		"A1": if Partida.energia >= 1 and Partida.m("cogido_llave_recreo") and not Partida.m("sofa_rec"): Partida.marca("sofa_rec"); Partida.movidos["silla_rec_2"] = [1.2, 0.4, 90.0]; _aplica_mov("silla_rec_2", Partida.movidos["silla_rec_2"])
		"F0": if not Partida.m("vio_f"): Partida.marca("vio_f"); vacio = 60.0; Sonido.musica("musica_b", -20, 9.0)
		"F2": if Partida.m("recuento") and not Partida.m("adios"): Partida.marca("adios"); megafono(7)
		"F5": if not Partida.m("en_f5"): Partida.marca("en_f5"); Sonido.en("susurro_a", mundo.centro("F5") + Vector3(-6, 0, -5), -8)
		"B9": if not Partida.m("en_nueve"): Partida.marca("en_nueve"); vacio = 40.0; Sonido.musica("musica_a", -21, 6.0)
		"E7": pass

func _teatro() -> void:
	# solo cuando se ha caminado hasta la mitad del patio
	for i in 400:
		await _s(0.3)
		if not is_inside_tree() or mundo.sala_j != "C4" and i > 6: return
		if mundo.jugador.global_position.z < -40.4: break
	Partida.marca("teatro_luz"); Sonido.en("palanca", Vector3(0, 4, -46), 2, 0.8); vacio = 30; await _s(2.6); Sonido.en("silla_mueve", Vector3(0, 0.9, -47.4), -4); Partida.movidos["silla_escena"] = [0.0, 0.5, 180.0]; if not mundo.se_ve(Vector3(0, 1.2, -47.4)): _aplica_mov("silla_escena", Partida.movidos["silla_escena"])

func _cristal() -> void:
	var t0 := _t
	while _t - t0 < 60 and is_inside_tree():
		await _s(0.1)
		if mundo.sala_j == "D2" or mundo.puertas.obs2.ang > 0.05: break
		if mundo.sala_j != "D1" and _t - t0 > 1.0 and not pres.se_ve(): break
		if pres.se_ve():
			pres.vista += 0.1
			if pres.vista > 5.0: mundo.rafaga("D2", 0.8); mundo.fuerza("D2", 0.0); await _s(0.7); break
	pres.quita(); mundo.suelta("D2"); mundo.rafaga("D2", 0.4); Partida.movidos["silla_d2"] = [0.0, 0.0, 180.0]; _aplica_mov("silla_d2", Partida.movidos["silla_d2"])

func _directorio() -> void:
	var n: MeshInstance3D = mundo.nodos.directorio; n.mesh = Modelos.malla("papel:c_sectores_f"); mundo.puertas.c_blanca.quita_muro()
func _generadores() -> void:
	for g in ["gen1", "gen2"]: if mundo.nodos[g].get_node_or_null("Bucle") == null: var p := Sonido.bucle("generador", mundo.nodos[g], -2, 30, 4.0); p.name = "Bucle"

func energia(n: int) -> void:
	_escena = true
	if n == 1:
		Partida.energia = 1; vacio = 0; for id in ["A1", "HX", "H1", "A4", "D0"]: mundo.rafaga(id, randf_range(1.0, 2.6))
		Sonido.en("luz_enciende", mundo.centro("A1") + Vector3.UP * 2, -2); mundo.puertas.medicina.bloqueada = false; await _s(3.2); megafono(1, 2); await _s(9.0); Sonido.en("puerta_golpe", mundo.centro("D0"), 0); espera = 45
	else:
		Sonido.en("generador_arranca", mundo.centro("E1"), 4); mundo.jugador.sacude(0.01); await _s(3.4); Partida.energia = 2; _generadores()
		for id in ["E0", "E1", "E2", "E3", "E5", "E6", "D8"]: mundo.rafaga(id, randf_range(0.8, 2.4))
		for o in mundo.objetos.values(): o.refresca()
		_directorio(); Partida.marca("generador"); await _s(5.0); megafono(4, 2); await _s(10.0); Sonido.en("correteo", mundo.centro("E0"), 2); espera = 50
	for o in mundo.objetos.values(): o.refresca()
	_escena = false; Partida.guardar()

func corcho() -> void: vacio = 25; Sonido.musica("musica_a", -16, 3.0); mundo.rafaga("F3", 0.6)

## el ultimo recuento
func recuento() -> void:
	_escena = true; vacio = 90; Sonido.musica("", 0, 2.0); var j: Jugador = mundo.jugador; var otro: bool = Partida.m("corcho"); var al: Vector3 = mundo.nodos.alt_f5.global_position; await _s(2.4)
	Sonido.subtitulo.emit("Recuento.", 2.0); mundo.rafaga("F5", 0.8); await _s(3.0)
	var p := Sonido.en("pa_6", al, 6, 1.0, "Voces"); Sonido.subtitulo.emit("Doscientos once.", 2.2); await _s(2.6); Sonido.subtitulo.emit("Doscientos doce.", 2.2); await _s(2.0)
	if otro:
		if p: p.stop()
		await _s(6.0); Sonido.subtitulo.emit("…", 3.0); await _s(4.0); Partida.marca("final_b"); Sonido.musica("musica_a", -14, 5.0); create_tween().tween_property(mundo, "calidez", 1.0, 14.0)
	else:
		mundo.modo_f = true; Sonido.en("luz_muere", al, 2); j.parpadeo = 1.2; await _s(1.2); mundo.modo_f_final = true; await _s(2.4); Sonido.subtitulo.emit("Doscientos trece.", 2.5); await _s(3.0)
		var h: Vector3 = mundo.nodos.hueco_silla; var d := j.global_position - h; pres.pon("pie", h, rad_to_deg(atan2(d.x, d.z)), 0.0, true); mundo.modo_f_final = false; j.encendida = true; j.parpadeo = 0.9
		for i in 60: await _s(0.1); if pres.se_ve() and pres.vista_s(0.1) > 1.6 or j.global_position.distance_to(h) < 2.2: break
		j.parpadeo = 0.5; await _s(0.3); pres.quita(); var s := Modelos.nodo("silla"); s.position = h; s.rotation.y = atan2(-d.x, -d.z); mundo.salas.F5.add_child(s); s.name = "SillaNueva"; Partida.marca("final_a")
	Partida.marca("recuento"); mundo.puertas.f_salida.bloqueada = false; await _s(3.0); mundo.modo_f = false; mundo.rafaga("F1", 2.0); _escena = false; Partida.aviso.emit("Lejos, una puerta se abre."); Sonido.en("puerta_metal", mundo.centro("F1"), 0); mundo.puertas.f_salida.abre(0.5)

func _marca(k: String) -> void:
	if k == "cogido_llave_oficina": Sonido.en("pasos_arriba", mundo.jugador.global_position + Vector3(0, 4.6, 0), 0, 1.0, "Efectos", true)
	elif k == "cogido_llave_tecnica": get_tree().create_timer(4.0).timeout.connect(func(): mundo.puertas.archivo.cierra(1.7, "puerta_golpe"))
	elif k == "cogido_fusible":
		get_tree().create_timer(3.0).timeout.connect(func(): Sonido.en("caja_musica", mundo.centro("C3"), 2)); Partida.movidos["globo"] = [1.0, -1.6, 0.0]; if not mundo.visibles.has("C0"): _aplica_mov("globo", Partida.movidos["globo"])
	elif k == "vio_muro_c_blanca": Partida.aviso.emit("Ladrillo. Detrás de la puerta no hay nada.")

# --- paisaje sonoro --------------------------------------------------------
var _u := ""
func _ambiente() -> void:
	var s: Dictionary = Plano.salas[mundo.sala_j]; var c := "%s%d%s" % [mundo.sala_j, Partida.energia, mundo.modo_f]
	if c == _u: return
	_u = c; var d := {}
	if s.amb != "" and not (s.amb in ["zumbido", "tv_hum"] and (not mundo.encendida(mundo.sala_j) and s.pot > Partida.energia)): d[s.amb] = s.ambv * 0.8
	if s.sector in "ABD" and s.amb != "viento_int": d["viento_int"] = 0.10
	if s.sector == "E": d["tuberia"] = maxf(d.get("tuberia", 0.0), 0.2)
	if mundo.modo_f: d = {}
	Sonido.ambiente(d)

func paso() -> void:
	if _eco > 0.0: _pasos_eco += 1; get_tree().create_timer(0.34).timeout.connect(_paso_eco)
func _paso_eco() -> void: var j: Jugador = mundo.jugador; Sonido.en("paso_%s_%d" % [j.suelo_de(), randi_range(1, 4)], j.global_position + Basis(Vector3.UP, j.guinada) * Vector3(0.4, 0.2, 5.0), -8, 0.93, "Efectos", true)
