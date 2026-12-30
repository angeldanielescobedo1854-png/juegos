class_name Presencia extends Node3D
## No persigue. Esta, y despues no esta. Casi siempre de cara a la pared, contando.
var mundo: Mundo
var poses := {}
var activa := false
var pose := ""
var vista := 0.0          # segundos que se la ha mirado
var edad := 0.0
var limite := 6.0         # distancia a la que se va
var fija := false         # la gobierna una escena, no se va sola
var _yendo := false

# sala, posicion, rumbo, pose, distancia minima para aparecer
const SITIOS := [
	["B0", Vector3(-33.35, 0, -16.95), -90.0, "pared", 11.0], ["B0", Vector3(-4.6, 0, -17.0), 180.0, "pared", 13.0], ["HX", Vector3(-3.4, 0, -19.45), 180.0, "pared", 7.0], ["H1", Vector3(1.05, 0, -11.4), 90.0, "pared", 8.0],
	["C0", Vector3(-1.2, 0, -35.45), 180.0, "pared", 9.0], ["D0", Vector3(29.4, 0, -15.1), 90.0, "pared", 12.0], ["D0", Vector3(29.2, 0, -16.9), -90.0, "pie", 16.0], ["A4", Vector3(-17.4, 0, 1.1), -90.0, "pared", 8.0], ["A1", Vector3(-7.4, 0, 0.7), 180.0, "pared", 9.0],
	["C4", Vector3(3.0, 0.8, -49.35), 180.0, "pared", 8.0], ["E7", Vector3(-6.0, -5.4, -5.9), 90.0, "pie", 9.0], ["E0", Vector3(29.3, -5.4, -6.7), 90.0, "pared", 12.0], ["E3", Vector3(-1.4, -5.31, -19.4), 180.0, "pared", 8.0], ["BS", Vector3(-33.4, 0, -21.9), 180.0, "pared", 6.0], ["D6", Vector3(19.4, 0, -7.7), 0.0, "pared", 7.0],
	["EXT", Vector3(-41, 0, 29), 100.0, "pie", 18.0], ["EXT", Vector3(25, 0, 33), -110.0, "pie", 18.0], ["EXT", Vector3(0.4, 0, 57), 180.0, "pie", 16.0], ["EXT", Vector3(-20.5, 0, -8.9), 180.0, "pared", 8.0], ["EXT", Vector3(-26.9, 0, 10.8), 90.0, "pared", 12.0],
	["F1", Vector3(14.5, 0, -39.4), 180.0, "pared", 9.0], ["F2", Vector3(15.6, 0, -31.4), 180.0, "pared", 7.0]]

func monta(w: Mundo) -> void:
	mundo = w; w.add_child(self); visible = false
	for p in ["pared", "pie", "sentada"]: var n := Modelos.nodo("figura_" + p); n.visible = false; add_child(n); poses[p] = n

func pon(p: String, pos: Vector3, rot: float, lim := 6.0, f := false) -> void:
	for k in poses: poses[k].visible = k == p
	pose = p; position = pos; rotation = Vector3(0, deg_to_rad(rot), 0); limite = lim; fija = f; activa = true; visible = true; vista = 0.0; edad = 0.0; _yendo = false; reset_physics_interpolation()

func quita() -> void: activa = false; visible = false; fija = false
func vista_s(x: float) -> float: vista += x; return vista
func cabeza() -> Vector3: return global_position + Vector3(0, 1.75 if pose != "sentada" else 1.3, 0)
func se_ve() -> bool: return activa and (mundo.se_ve(cabeza(), 0.4) or mundo.se_ve(global_position + Vector3(0, 1.0, 0), 0.4))

## intenta aparecer donde el jugador pueda encontrarla al girarse, nunca delante de sus ojos
func busca_sitio() -> bool:
	if activa: return false
	var cs := []
	for s in SITIOS:
		if not mundo.visibles.has(s[0]): continue
		var d: float = mundo.camara.global_position.distance_to(s[1])
		if d < s[4] or d > 38.0 or mundo.camara.is_position_in_frustum(s[1] + Vector3(0, 1.4, 0)): continue
		var q := PhysicsRayQueryParameters3D.create(mundo.camara.global_position, s[1] + Vector3(0, 1.5, 0), 1, [mundo.jugador.get_rid()])
		if get_world_3d().direct_space_state.intersect_ray(q).is_empty() and Partida.marcas.get("ultimo_sitio") != SITIOS.find(s): cs.append(s)
	if cs.is_empty(): return false
	var s: Array = cs.pick_random(); Partida.marcas["ultimo_sitio"] = SITIOS.find(s); pon(s[3], s[1], s[2], s[4] * 0.62); return true

func _process(dt: float) -> void:
	if not activa or mundo.jugador == null: return
	edad += dt; rotation.x = sin(edad * 0.8) * 0.004; rotation.z = sin(edad * 0.53) * 0.005
	if fija or _yendo: return
	var v := se_ve(); var d := mundo.camara.global_position.distance_to(global_position)
	if v:
		if vista == 0.0: Partida.marca("vista"); mundo.principal.director.la_vio()
		vista += dt
		if d < limite or vista > 9.0: _apaga()
	elif vista > 0.7 or edad > 75.0 or d < limite * 0.7: quita()

## un parpadeo, y el pasillo vuelve a estar vacio
func _apaga() -> void:
	_yendo = true; var z: String = mundo.sala_de(global_position); mundo.jugador.parpadeo = 0.5
	if z != "EXT": mundo.fuerza(z, 0.0); Sonido.en("luz_muere", global_position + Vector3(0, 2, 0), -14)
	mundo.jugador.linterna.light_energy = 0.0; await get_tree().create_timer(0.22).timeout; quita(); await get_tree().create_timer(0.5).timeout
	if z != "EXT": mundo.suelta(z)
