class_name Visor extends SubViewportContainer
## Examina un objeto del inventario: se gira arrastrando.
var _sv: SubViewport
var _n: Node3D
var _g := Vector2(0.4, 0.6)
var _auto := true
func _init() -> void:
	stretch = true; _sv = SubViewport.new(); _sv.own_world_3d = true; _sv.transparent_bg = true; _sv.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE; _sv.msaa_3d = Viewport.MSAA_2X; add_child(_sv); var c := Camera3D.new(); c.position = Vector3(0, 0, 3.0); c.fov = 28; _sv.add_child(c)
	for e in [[Vector3(-35, 40, 0), 1.7, Color(1.0, 0.9, 0.75)], [Vector3(-10, -130, 0), 0.7, Color(0.6, 0.75, 0.85)], [Vector3(40, 10, 0), 0.35, Color(0.8, 0.8, 0.8)]]: var l := DirectionalLight3D.new(); l.rotation_degrees = e[0]; l.light_energy = e[1]; l.light_color = e[2]; _sv.add_child(l)
func muestra(modelo: String) -> void:
	if _n: _n.queue_free()
	_n = Node3D.new(); _sv.add_child(_n); var m := Modelos.nodo(modelo); var ab: AABB = m.mesh.get_aabb(); var e := 1.15 / maxf(ab.size.length(), 0.01); m.scale = Vector3.ONE * e; m.position = -ab.get_center() * e; _n.add_child(m); _g = Vector2(0.55, 0.6); _auto = true
func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseMotion and e.button_mask & 1: _g += Vector2(e.relative.y, e.relative.x) * 0.01; _auto = false; accept_event()
func _process(dt: float) -> void:
	if _n == null or not is_visible_in_tree(): return
	if _auto: _g.y += dt * 0.35
	_n.rotation = Vector3(_g.x, _g.y, 0)
