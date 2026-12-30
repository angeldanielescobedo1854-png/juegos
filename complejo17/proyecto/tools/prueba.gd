extends Node
## Recorrido automatico: juega de principio a fin andando, abriendo puertas y usando objetos como lo haria una persona.
## godot --headless --fixed-fps 60 res://tools/prueba.tscn -- [a|b] [semilla]
var P: Principal
var J: Jugador
var M: Mundo
var fallo := false
const C := 0.22
var veto := {}
var sin_vista := false
var celdas := 0
func _ready() -> void:
	OS.set_environment("C17_PRUEBA", "1"); var a := OS.get_cmdline_user_args(); var modo := a[0] if a.size() else "a"; seed(int(a[1]) if a.size() > 1 else 7); process_mode = Node.PROCESS_MODE_ALWAYS
	if modo in ["v", "vr"]: RenderingServer.render_loop_enabled = false # solo con --fixed-fps; se vuelve a encender en foto()
	P = Principal.new(); add_child(P); while P.estado != Principal.TITULO: await get_tree().process_frame
	Ajustes.v.correr_fijo = OS.has_environment("CORRER")
	J = P.jugador; M = P.mundo; P.nueva(); while not P.jugando(): await get_tree().physics_frame
	await espera(9.0); print("inicio ", J.global_position)
	match modo:
		"s":
			for k in ["archivo"]: M.puertas[k].bloqueada = false
			var ln := a[2].split_floats(","); for i in 24: var q := Vector3(ln[0], ln[1], ln[2]).lerp(Vector3(ln[3], ln[4], ln[5]), i / 23.0); var y := _alt(q.x, q.z, q.y); var s := CapsuleShape3D.new(); s.radius = 0.27; s.height = 1.3; var pq := PhysicsShapeQueryParameters3D.new(); pq.shape = s; pq.collision_mask = 1; pq.exclude = [J.get_rid()]; pq.transform.origin = Vector3(q.x, y + 1.02, q.z); print(q, " y ", y, " ", _libre(q.x, q.z, y), " ", M.get_world_3d().direct_space_state.intersect_shape(pq, 8).map(func(h): return [h.collider.name, h.collider.get_parent().name, h.collider.get_meta_list()]))
		"a", "b": await camino(modo)
		"p": puertas_libres()
		"e": await sucesos()
		"v": await capturas(a[2])
		"vr": await prueba_vr()
		"g": await guardado()
	var c := {}; for k in P.director.log: c[k] = c.get(k, 0) + 1
	print("sucesos ", c); print("tiempo de juego ", int(Partida.tiempo), " s"); print("FALLO" if fallo else "OK"); get_tree().quit(1 if fallo else 0)

func espera(t: float) -> void: for i in int(t * 60): await get_tree().physics_frame
func mal(t: String) -> void: if not fallo: print("!! ", t, " | rayo ", _rayo(), " en ", J.global_position, " sala ", M.sala_j); fallo = true

func _rayo() -> String:
	var a := J.cam.global_position; var h := M.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a, a - J.cam.global_basis.z * 3.0, 3, [J.get_rid()])); return "nada" if h.is_empty() else "%s/%s a %.2f %s" % [h.collider.get_parent().name, h.collider.name, a.distance_to(h.position), h.collider.get_meta_list()]
func camino(modo: String) -> void:
	var pasos := ["linterna"]
	if modo == "b": pasos += ["dib1", "visitas", "n_pasillo", "dib2", "oso", "cinta_2", "n_gemelos", "dib4", "llave_9", "!h9", "n_carta"]
	pasos += ["llave_oficina", "llave_recreo", "n_fusible", "panel?"]
	if modo == "b": pasos += ["cinta_1", "dib3"]
	pasos += ["botones#0", "botones#1", "botones#2", "botones#3", "fusible", "panel"]
	if modo == "b": pasos += ["dib7", "cinta_3", "n_dieta", "@A4", "n_uno"]
	pasos += ["n_ficha", "teclado", "llave_tecnica"]
	if modo == "b": pasos += ["dib5", "foto_v"]
	pasos += ["valvula", "br_1", "br_2", "br_3", "br_4", "n_valvula", "br_0", "arranque"]
	if modo == "b": pasos += ["cinta_4", "dib6"]
	pasos += ["ascensor_b1", "^sube", "@F0", "@F1"]
	if modo == "b": pasos += ["corcho", "@F4", "visitas2"]
	pasos += ["micro", "^recuento", "^salir", "^verja"]
	var a := OS.get_cmdline_user_args(); var desde := pasos.find(a[2]) if a.size() > 2 else -1
	for i in maxi(desde, 0): # lo anterior se resuelve sin andar
		var p: String = pasos[i]
		if p[0] in "@!^" or p.ends_with("?"): continue
		var q := p.split("#"); var o: Interactivo = M.objetos[q[0]]; J.global_position = o.global_position + Vector3(0, 0.1, 0) + o.global_basis.z.normalized() * 0.8
		if q[0] == "teclado": Partida.marca("codigo"); M.puertas.archivo.bloqueada = false
		else: o.usar(J, int(q[1]) if q.size() > 1 else -1)
		await espera(0.3); if P.ui.nombre != "": P.cierra_doc()
		if q[0] in ["panel", "arranque"]: await espera(18.0)
		if q[0] == "valvula": await espera(3.0)
	if desde > 0:
		var o0 := J.global_position; var y0: float = Plano.salas[M.sala_de(o0)].y; var hecho := false
		for rr in range(1, 14):
			for a2 in 12:
				var q0 := Vector3(o0.x + cos(a2 * TAU / 12) * rr * 0.2, y0 + 0.05, o0.z + sin(a2 * TAU / 12) * rr * 0.2)
				if not hecho and M.sala_de(q0 + Vector3.UP) == M.sala_de(o0) and absf(_alt(q0.x, q0.z, y0) - y0) < 0.05 and _libre(q0.x, q0.z, y0) == 1:
					ruta(q0, Vector3(300, y0, 0), 0.123); if celdas >= 400: J.global_position = q0; hecho = true
	print("   archivo bloqueada ", M.puertas.archivo.bloqueada, " energia ", Partida.energia)
	if desde > 0: var id: String = M.sala_de(J.global_position); J.coloca(J.global_position + Vector3(0, 0.1, 0), Vector2.ZERO); print("salto a ", id); await espera(0.5); pasos = pasos.slice(desde)
	for p in pasos:
		if fallo: return
		await hace(p)

func hace(p: String) -> void:
	print("[%4d s] %s" % [int(Partida.tiempo), p])
	match p[0]:
		"@": await ve(M.centro(p.substr(1)) - Vector3(0, 1.2, 0), 1.6); if M.sala_j != p.substr(1): mal("no llega a " + p)
		"!": var pp: Puerta = M.puertas[p.substr(1)]; await ve(pp.global_position + Vector3.UP, 1.3); await puerta(M.puertas[p.substr(1)])
		"^":
			match p:
				"^sube":
					for v in 5:
						if M.puertas.ascensor1.ang < 0.9 or absf(M.ascensor.y + 5.4) > 0.05: print("   cabina ", M.ascensor.y, " ", M.ascensor.moviendo); M.objetos.ascensor_b1.usar(J); await espera(9.0)
					await recto(Vector3(5.5, -5.4, -1.5)); if not M.ascensor.dentro: mal("no entra al ascensor"); return
					var b: Vector3 = M.ascensor.cab.global_position + Vector3(1.22, 1.38, 0.55); await mira(b); if J.objetivo != M.ascensor: mal("no ve el boton")
					J.interactua(); await espera(30.0); if absf(J.global_position.y) > 0.3: mal("el ascensor no sube"); return
					await recto(Vector3(5.5, 0, 1.4))
				"^recuento": await espera(34.0); if not Partida.m("recuento"): mal("sin recuento"); return
				"^salir":
					await ve(Vector3(21, 0, -23.4), 0.5); await puerta(M.puertas.f_salida); await recto(Vector3(21, 0, -21.2)); await espera(6.0); if not Partida.m("afuera"): mal("no sale")
				"^verja": await ve(Vector3(0, 0, 51.0), 0.6); await recto(Vector3(0, 0, 53.4)); await espera(1.0); if P.estado != Principal.FINAL: mal("sin final"); return
						  
				_: pass
			if p == "^verja": await espera(60.0); print("finales ", Partida.memoria.finales, " titulo ", P.estado == Principal.TITULO); if P.estado != Principal.TITULO: mal("no vuelve al titulo")
		_:
			var q := p.trim_suffix("?").split("#"); var o: Interactivo = M.objetos[q[0]]; var pt := o.global_position; if o.d.tipo in ["palanca", "micro"]: pt.y += 0.9
			if q.size() > 1: pt = o._partes[int(q[1])].global_position
			if o.d.get("pared", false): var q3 := pt + o.global_basis.z.normalized() * 0.85; await ve(Vector3(q3.x, Plano.salas[o.d.sala].y, q3.z), 0.35, o, true)
			else: await ve(pt, 1.35, o)
			await mira(pt)
			if J.objetivo != o: await acerca(o, pt)
			if J.objetivo != o or q.size() > 1 and J.objetivo_sub != int(q[1]): mal("no alcanza %s (ve %s)" % [p, J.objetivo]); return
			J.interactua(); await espera(0.5)
			if q[0] == "teclado":
				for k in "1411": P.ui.menu.get_meta("pulsa").call(k)
				await espera(1.0); if not Partida.m("codigo"): mal("codigo")
			if P.ui.nombre == "doc": P.cierra_doc()
			if P.ui.nombre != "": mal("menu abierto " + P.ui.nombre)
			if o.d.tipo == "coger" and not Partida.m("cogido_" + q[0]): mal("no coge " + p)
			if q[0] == "arranque": await espera(8.0); if Partida.energia != 2: mal("sin energia 2")
			if q[0] == "panel" and p == "panel": await espera(5.0); if Partida.energia != 1: mal("sin energia 1")
			if q[0] == "valvula": await espera(3.0)

func mira(p: Vector3) -> void:
	for i in 40:
		var d := p - J.cam.global_position; J.guinada = lerp_angle(J.guinada, atan2(-d.x, -d.z), 0.25); J.cabeceo = lerpf(J.cabeceo, atan2(d.y, Vector2(d.x, d.z).length()), 0.25); await get_tree().physics_frame
	await get_tree().process_frame; await get_tree().process_frame
func acerca(o: Interactivo, pt: Vector3) -> void:
	if fallo: return
	for a in 10:
		var q := pt + Vector3(cos(a * TAU / 10), 0, sin(a * TAU / 10)) * 0.95; await ve(Vector3(q.x, J.global_position.y, q.z), 0.3, null, true); await mira(pt)
		if J.objetivo == o: return
	J.agacha_tactil = true; await espera(0.7); await mira(pt); J.agacha_tactil = false

func recto(p: Vector3) -> bool:
	var t := 0.0; var ant := J.global_position; var par := 0.0
	while Vector2(p.x - J.global_position.x, p.z - J.global_position.z).length() > 0.14:
		var d := p - J.global_position; J.guinada = lerp_angle(J.guinada, atan2(-d.x, -d.z), 0.3); J.cabeceo = lerpf(J.cabeceo, 0.0, 0.1); J.mov_tactil = Vector2(0, -1) if absf(wrapf(atan2(-d.x, -d.z) - J.guinada, -PI, PI)) < 0.5 else Vector2(0, -0.2)
		await get_tree().physics_frame; t += 1.0 / 60; par = par + 1.0 / 60 if J.global_position.distance_to(ant) < 0.004 else 0.0; ant = J.global_position
		if par > 0.7 or t > 12: J.mov_tactil = Vector2.ZERO; return false
		if not P.jugando(): break
	J.mov_tactil = Vector2.ZERO; return true

func puerta(p: Puerta) -> void:
	if p.meta > 0.8 and p.ang > 0.6 or p.fija: return
	await mira(p.to_global(Vector3(p.h.w * (0.0 if p.hojas.size() < 2 else 0.25), 1.1, 0)))
	if p.meta < 0.5 or p.meta < 0.99:
		if J.objetivo != p: await mira(p.to_global(Vector3(p.h.w * -0.2, 1.1, 0)))
		if J.objetivo == p: J.interactua(); await espera(0.1); if p.meta < 0.5 and not p.bloqueada: await espera(1.2); J.interactua()
	if p.bloqueada: mal("puerta cerrada " + p.id); return
	await espera(1.4); print("   puerta ", p.id, " ", p.ang)

# A* por celdas, comprobando la capsula contra las colisiones reales
func _alt(x: float, z: float, y: float) -> float:
	var q := PhysicsRayQueryParameters3D.create(Vector3(x, y + 0.9, z), Vector3(x, y - 0.9, z), 1, [J.get_rid()]); var h := M.get_world_3d().direct_space_state.intersect_ray(q); return h.position.y if not h.is_empty() else -99.0
func _libre(x: float, z: float, y: float) -> int: # 0 no, 1 si, 2 puerta
	var s := CapsuleShape3D.new(); s.radius = 0.27; s.height = 1.3; var q := PhysicsShapeQueryParameters3D.new(); q.shape = s; q.collision_mask = 1; q.exclude = [J.get_rid()]; q.transform.origin = Vector3(x, y + 1.02, z); var r := 1
	for h in M.get_world_3d().direct_space_state.intersect_shape(q, 8):
		if h.collider is AnimatableBody3D and h.collider.has_meta("obj"):
			var p: Puerta = h.collider.get_meta("obj"); if p.bloqueada and not (p.h.llave.begins_with("llave_") and Partida.tiene(p.h.llave)): return 0
		elif h.collider is AnimatableBody3D: return 0
		else: return 0
		r = 2
	if r == 1:
		if veto.has(Vector2i(roundi(x / C), roundi(z / C))): return 0
		s.height = 1.5; q.transform.origin.y = y + 0.86
		if not M.get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty(): r = 3
	return r
func ruta(a: Vector3, b: Vector3, cerca: float) -> Array:
	var ab := {}; var ini := Vector3i(roundi(a.x / C), roundi(a.y * 10), roundi(a.z / C)); var g := {ini: 0.0}; var de := {}; var mont := [[0.0, ini]]; var alt := {ini: a.y}; var n := 0; var cel := {}; var mejor := 1e9; var mp := a
	while mont.size() and n < (500 if cerca == 0.123 else 90000):
		var e: Array = _saca(mont); var u: Vector3i = e[1]; if ab.has(u): continue
		ab[u] = 1; n += 1; var p := Vector3(u.x * C, alt[u], u.z * C)
		if p.distance_to(b) < mejor: mejor = p.distance_to(b); mp = p
		if Vector2(p.x - b.x, p.z - b.z).length() < cerca and absf(p.y - b.y) < 1.9 and (cerca < 0.7 or sin_vista or _vista(p, b)):
			var r := [p]; while de.has(u): u = de[u]; r.push_front(Vector3(u.x * C, alt[u], u.z * C))
			return r
		for d in [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]:
			var x: float = (u.x + d[0]) * C; var z: float = (u.z + d[1]) * C; var k2 := Vector3i(u.x + d[0], roundi(p.y * 2.0), u.z + d[1]); var v: Array
			if cel.has(k2): v = cel[k2]
			else: var y := _alt(x, z, p.y); v = [y, 0 if y < -50 or absf(y - p.y) > 0.42 else _libre(x, z, y)]; cel[k2] = v
			if v[1] == 0: continue
			var w := Vector3i(u.x + d[0], roundi(v[0] * 10), u.z + d[1]); var ng: float = g[u] + (1.0 if d[0] == 0 or d[1] == 0 else 1.42) + [0.0, 0.0, 1.5, 4.0][v[1]]
			if not g.has(w) or ng < g[w] - 0.001: g[w] = ng; de[w] = u; alt[w] = v[0]; _mete(mont, [ng + Vector2(x - b.x, z - b.z).length() / C + absf(v[0] - b.y) * 4.0, w])
	celdas = n; if n < 400 or cerca == 0.123: return []
	print("   lo mas cerca ", mp, " celdas ", n); return []
func _vista(p: Vector3, b: Vector3) -> bool:
	var q := PhysicsRayQueryParameters3D.create(p + Vector3(0, 1.55, 0), b, 1, [J.get_rid()]); var h := M.get_world_3d().direct_space_state.intersect_ray(q); return h.is_empty() or h.position.distance_to(b) < 0.16
func _mete(h: Array, e: Array) -> void:
	h.append(e); var i := h.size() - 1
	while i > 0:
		var p := (i - 1) >> 1
		if h[p][0] <= h[i][0]: break
		var t = h[p]; h[p] = h[i]; h[i] = t; i = p
func _saca(h: Array) -> Array:
	var r: Array = h[0]; var u: Array = h.pop_back(); if h.is_empty(): return r
	h[0] = u; var i := 0
	while true:
		var c := 2 * i + 1; if c >= h.size(): break
		if c + 1 < h.size() and h[c + 1][0] < h[c][0]: c += 1
		if h[i][0] <= h[c][0]: break
		var t = h[c]; h[c] = h[i]; h[i] = t; i = c
	return r

func ve(b: Vector3, cerca: float, _o = null, suave := false) -> void:
	for intento in 5:
		var r := ruta(J.global_position, b, cerca)
		if r.is_empty() and cerca > 0.7: r = ruta(J.global_position, b, cerca + 0.45)
		if r.is_empty() and cerca > 0.7: sin_vista = true; r = ruta(J.global_position, b, cerca + 0.3); sin_vista = false
		if r.is_empty():
			if not suave: mal("sin ruta a %s" % b)
			return
		var i := 0; var bien := true
		while i < r.size():
			var pd := _puerta_en(r, i); if pd and pd.ang < 0.6 and pd.global_position.distance_to(J.global_position) < 1.9: await puerta(pd); if fallo: return
			var paso: Vector3 = r[mini(i + 2, r.size() - 1)]; if not await recto(paso):
				bien = false
				for vx in range(-1, 2): for vz in range(-1, 2): veto[Vector2i(roundi(lerpf(J.global_position.x, paso.x, 0.6) / C) + vx, roundi(lerpf(J.global_position.z, paso.z, 0.6) / C) + vz)] = 1
				break
			i += 3
			if not P.jugando(): return
		if bien: return
		if not suave: print("   tropiezo ", J.global_position, " piso ", J.is_on_floor(), " ", range(J.get_slide_collision_count()).map(func(k): var c := J.get_slide_collision(k); return [c.get_collider().get_parent().name, c.get_normal().snapped(Vector3.ONE * 0.01), c.get_collider().get_meta_list()]))
		await espera(0.3)
	if not suave: mal("atascado hacia %s" % b)
func _puerta_en(r: Array, i: int) -> Puerta:
	for k in range(i, mini(i + 8, r.size())):
		for id in M.puertas: var p: Puerta = M.puertas[id]; if not p.fija and p.hojas.size() and not p.es_ascensor() and absf(p.global_position.y - r[k].y) < 1 and absf(p.to_local(r[k]).x) < p.h.w * 0.5 and absf(p.to_local(r[k]).z) < 0.3: return p
	return null

func guardado() -> void:
	await hace("linterna"); await hace("llave_oficina"); await hace("llave_recreo"); await espera(3.0); P.guarda(); var a := [Partida.inventario.duplicate(), Partida.marcas.size(), J.global_position]; P.al_menu(); await espera(2.0); if P.estado != Principal.TITULO: mal("menu")
	if not Partida.hay(): mal("sin archivo")
	P.continua(); await espera(4.0); print(a, " / ", Partida.inventario, " ", J.global_position); if Partida.inventario != a[0] or J.global_position.distance_to(a[2]) > 0.3: mal("carga distinta")
	await hace("botones#0")

func puertas_libres() -> void:
	for id in M.puertas:
		var p: Puerta = M.puertas[id]
		if p.fija or p.hojas.is_empty(): continue
		for l in [-1.0, 1.0]:
			var c := p.to_global(Vector3(0, 0, l * 0.62)); var y := _alt(c.x, c.z, p.global_position.y); var s := CapsuleShape3D.new(); s.radius = 0.27; s.height = 1.3; var q := PhysicsShapeQueryParameters3D.new(); q.shape = s; q.collision_mask = 1; q.transform.origin = Vector3(c.x, y + 1.02, c.z)
			for h in M.get_world_3d().direct_space_state.intersect_shape(q, 8): if not h.collider is AnimatableBody3D: print("tapada ", id, " lado ", l, " ", h.collider.get_parent().name, " ", h.collider.get_meta_list())

## cada suceso debe poder ocurrir en algun sitio del sector que le corresponde
func sucesos() -> void:
	Partida.marca("linterna"); Partida.marca("asc_todavia"); Partida.energia = 2; Partida.tiempo = 900; M.puertas.medicina.bloqueada = false; for id in M.puertas: if not M.puertas[id].fija: Partida.puertas[id] = {"a": 0.0, "s": 1.0, "b": M.puertas[id].bloqueada}
	for id in Plano.orden: Partida.salas[id] = 1
	var hecho := {}; var pend := Director.SUCESOS.keys(); pend.erase("nada")
	for vuelta in 2:
		for id in Plano.orden:
			if id == "ELV": continue
			var c := M.centro(id); if id == "EXT": c = Vector3(0, 1, 16)
			var y: float = Plano.salas[id].y; J.coloca(Vector3(c.x, y + 0.05, c.z), Vector2(randf() * TAU, 0)); await espera(0.4); P.director._t += 60
			for k in pend.duplicate():
				if not Plano.salas[id].sector in Director.SUCESOS[k][2]: continue
				if P.director.lanza(k): hecho[k] = id; pend.erase(k); await espera(0.5 if k != "silueta" else 8.0); if k == "silueta": print("   silueta activa ", P.director.pres.activa, " ", P.director.pres.position if P.director.pres.activa else "")
				if k == "ascensor" and hecho.has(k): await espera(1.0)
	print("ocurren ", hecho); if pend.size(): print("!! nunca ocurren ", pend); fallo = true
	await espera(6.0)

func foto(n: String) -> void:
	if DisplayServer.get_name() == "headless": return
	RenderingServer.render_loop_enabled = true; for i in 5: await get_tree().process_frame
	await RenderingServer.frame_post_draw; get_viewport().get_texture().get_image().save_jpg("%s_%s.jpg" % [OS.get_environment("FOTOS"), n], 0.9); RenderingServer.render_loop_enabled = false
func quieto(t: float) -> void: # avanza el juego sin dibujar
	RenderingServer.render_loop_enabled = false; await espera(t)
func capturas(que: String) -> void:
	match que:
		"ui":
			await foto("a_inicio"); for k in ["linterna", "llave_oficina", "fusible", "oso"]: M.objetos[k].usar(J, -1)
			P.pausa(); await foto("b_pausa"); for i in 4: P.ui._pest = i; P.ui.abre_ajustes(P.ui.abre_pausa); await foto("c_ajustes%d" % i)
			P.reanuda(); M.objetos.n_pasillo.usar(J, -1); await foto("d_doc"); P.cierra_doc(); P.alterna_inventario(); await foto("e_inv"); P.cierra_menu(); Partida.energia = 1; M.objetos.teclado.usar(J, -1); await foto("f_teclado"); P.cierra_menu()
		"perfiles":
			Ajustes.v.resolucion_auto = false; M.objetos.linterna.usar(J, -1); Partida.energia = 2
			for c in 3:
				Ajustes.v.calidad = c; P._ajuste("calidad"); var li := ""
				for e in [["exterior", 0.4, 40, 0.0], ["recepcion", 4, 10, 0.7], ["pasillo", -6, -16.2, 1.57], ["teatro", 0, -37, 0.0]]:
					J.coloca(Vector3(e[1], 0.05, e[2]), Vector2(e[3], 0)); await quieto(0.5); RenderingServer.render_loop_enabled = true; for i in 3: await get_tree().process_frame
					var t := Time.get_ticks_usec(); for i in 10: await get_tree().process_frame
					li += "%s %.0f ms %d llam %dk tri | " % [e[0], (Time.get_ticks_usec() - t) / 10000.0, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1000]
				printerr("ERROR perfil ", ["bajo", "medio", "alto"][c], ": ", li, " vram ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576, " MB")
				await foto("p_%d" % c)
			var t0 := Time.get_ticks_usec(); RenderingServer.render_loop_enabled = false; for i in 600: await get_tree().process_frame
			printerr("ERROR logica por cuadro %.2f ms" % ((Time.get_ticks_usec() - t0) / 600000.0))
		"titulo": P.al_menu(); await quieto(5.0); await foto("g_titulo"); P.ui.abre_creditos(); await foto("h_creditos")
		"juego":
			for k in ["linterna", "llave_oficina"]: M.objetos[k].usar(J, -1)
			J.coloca(Vector3(2, 0.05, 9), Vector2(0.3, 0)); await quieto(2.0); await foto("i_rec"); J.coloca(Vector3(0, 0.05, -4), Vector2(0, 0)); await quieto(2.0); await foto("j_pas"); P.ui.subtitulo("Atención. Las actividades terminan a las diecinueve horas.", 5); Ajustes.v.tactil = "si"; P.ui._aplica(); await quieto(0.3); await foto("k_tactil"); P._final(); await quieto(4.5); await foto("l_final"); get_tree().quit()

# --- modo VR con sensores simulados ----------------------------------------
var _giro := Vector3.ZERO    # velocidad angular que "mide" el telefono
var _real := Basis.IDENTITY  # orientacion verdadera del telefono
var _ruido := 0.0
var _error := 0.0            # acelerometro mal calibrado
var _ay := 0.0               # aceleracion vertical de la cabeza
var _cabeza_y := 0.0              # altura verdadera de la cabeza
var _peor := 0.0             # mayor diferencia entre la camara y la cabeza
var _pasa := 9.0             # altura a la que empezo a contar como agachado
func desliza(m: float, seg: float) -> void: # arranca, va a velocidad constante y frena
	var a0 := _cabeza_y; _peor = 0.0; var ar := 0.35; var v := m / (seg - ar)
	for i in int(seg * 60) + 90:
		tiembla(i); var t := i / 60.0; _ay = v / ar if t < ar else (-v / ar if t >= seg - ar and t < seg else 0.0); await get_tree().process_frame
		t += 1.0 / 60.0; _cabeza_y = a0 + v * (t * t / ar * 0.5 if t < ar else (t - ar * 0.5 if t < seg - ar else (seg - ar - pow(maxf(seg - t, 0.0), 2) / ar * 0.5))); _peor = maxf(_peor, 0.0)
	sin_temblor()
func desplaza(m: float, seg: float) -> void: # sube o baja la cabeza como lo hace una persona: arranca y frena suave
	var a0 := _cabeza_y; _peor = 0.0; _pasa = 9.0; var ag := J.agachado; var n := int(seg * 60)
	for i in n + 54:
		tiembla(i); var t := minf(i / float(n), 1.0); _ay = m / (seg * seg) * (60.0 * t - 180.0 * t * t + 120.0 * t * t * t) if i < n else 0.0; await get_tree().process_frame
		_cabeza_y = a0 + m * (10.0 * t * t * t - 15.0 * t * t * t * t + 6.0 * t * t * t * t * t); _peor = maxf(_peor, 0.0)
		if J.agachado != ag and _pasa == 9.0: _pasa = 0.0
	sin_temblor()
func gatillo(eje: int, v: Array) -> void:
	for x in v: var e := InputEventJoypadMotion.new(); e.axis = eje; e.axis_value = x; Input.parse_input_event(e); await get_tree().process_frame; await get_tree().process_frame
func boton_m(b: int) -> void:
	for x in [true, false]: var e := InputEventJoypadButton.new(); e.button_index = b; e.pressed = x; Input.parse_input_event(e); await get_tree().process_frame; await get_tree().process_frame
func prueba_mando() -> void:
	J.coloca(Vector3(0, 0.05, -4), Vector2(0.3, 0)); await espera(0.4); var l := J.encendida
	await gatillo(JOY_AXIS_TRIGGER_RIGHT, [0.2, 0.55, 0.7, 0.9, 1.0, 0.8, 0.0]); comp("RT cambia la linterna una sola vez", float(J.encendida), float(not l), 0); await espera(0.3); await gatillo(JOY_AXIS_TRIGGER_RIGHT, [0.6, 1.0, 0.0]); comp("RT otra vez la devuelve", float(J.encendida), float(l), 0)
	await gatillo(JOY_AXIS_TRIGGER_RIGHT, [0.5]); l = J.encendida # esquema con reposo a medias, el que fallaba
	for i in 2: await espera(0.3); await gatillo(JOY_AXIS_TRIGGER_RIGHT, [0.7, 1.0, 0.8, 0.5]); comp("RT con reposo a medias, pulsacion %d" % (i + 1), float(J.encendida), float(l if i else not l), 0)
	await gatillo(JOY_AXIS_TRIGGER_RIGHT, [0.0]); await espera(0.3)
	var p: Puerta = M.puertas.values().filter(func(x): return not x.bloqueada and x.ang < 0.05 and x.meta < 0.05)[0]; J.set_process(false); J.objetivo = p; var m0: float = p.meta
	await gatillo(JOY_AXIS_TRIGGER_LEFT, [0.5, 0.9, 1.0, 0.9]); comp("LT abre la puerta apuntada", float(p.meta != m0), 1, 0); var m1: float = p.meta; await gatillo(JOY_AXIS_TRIGGER_LEFT, [1.0, 0.95, 1.0]); comp("y mantenido no la vuelve a cerrar", p.meta, m1, 0); await gatillo(JOY_AXIS_TRIGGER_LEFT, [0.5, 0.0]); await espera(0.3)
	# mando generico de Android: gatillos como boton, con los ejes cambiados de lado
	P.mando.genericos[0] = true; l = J.encendida; m1 = p.meta; await gatillo(JOY_AXIS_TRIGGER_RIGHT, [0.8]); await boton_m(JOY_BUTTON_MISC1); await gatillo(JOY_AXIS_TRIGGER_RIGHT, [1.0, 0.0]); await espera(0.3); comp("LT como boton con ejes cambiados usa la puerta", float(p.meta != m1), 1, 0); comp("   y no toca la linterna", float(J.encendida), float(l), 0)
	await gatillo(JOY_AXIS_TRIGGER_LEFT, [0.8]); await boton_m(JOY_BUTTON_PADDLE1); await gatillo(JOY_AXIS_TRIGGER_LEFT, [0.0]); await espera(0.3); comp("RT como boton cambia la linterna", float(J.encendida), float(not l), 0)
	P.mando._olvida(0); await gatillo(JOY_AXIS_TRIGGER_RIGHT, [1.0, 0.0]); await espera(0.3); comp("generico solo con ejes", float(J.encendida), float(l), 0); P.mando.genericos.clear(); J.objetivo = null; J.set_process(true); await espera(0.2)
	Input.add_joy_mapping("0123456789abcdef0123456789abcdef,Prueba," + Mando.ESQUEMA); l = J.encendida
	await boton_m(JOY_BUTTON_B); comp("B abre la bolsa", float(P.ui.nombre == "inventario"), 1, 0); await boton_m(JOY_BUTTON_B); comp("B la cierra", float(P.ui.nombre == ""), 1, 0)
	await boton_m(JOY_BUTTON_START); comp("Start abre el menu", float(P.ui.nombre == "pausa"), 1, 0); get_viewport().gui_release_focus(); await boton_m(JOY_BUTTON_DPAD_DOWN); comp("en el movil la cruceta elige", float(get_viewport().gui_get_focus_owner() != null), 1, 0); await boton_m(JOY_BUTTON_START); comp("Start lo cierra", float(P.ui.nombre == ""), 1, 0)
	for b in [JOY_BUTTON_A, JOY_BUTTON_Y, JOY_BUTTON_BACK]: await boton_m(b)
	comp("los botones de antes ya no actuan", float(P.ui.nombre == "" and J.encendida == l), 1, 0)
	await gatillo(JOY_AXIS_LEFT_Y, [-1.0]); await espera(0.8); var v1 := Vector2(J.velocity.x, J.velocity.z).length(); var e := InputEventJoypadButton.new(); e.button_index = JOY_BUTTON_LEFT_STICK; e.pressed = true; Input.parse_input_event(e); await espera(0.5); var v2 := Vector2(J.velocity.x, J.velocity.z).length(); e = e.duplicate(); e.pressed = false; Input.parse_input_event(e); await gatillo(JOY_AXIS_LEFT_Y, [0.0]); comp("palanca izquierda camina", v1, 3.1, 0.2); comp("su clic corre", v2, 5.6, 0.3); await espera(0.5)
var _tem := 0.0
var _recto := false
func tiembla(i: int) -> void:
	if _recto: return
	_real = (_real * Basis(Vector3(1, 0.4, 0.2).normalized(), -_tem)).orthonormalized(); _tem = 0.012 * sin(i * 0.17); _real = (_real * Basis(Vector3(1, 0.4, 0.2).normalized(), _tem)).orthonormalized()
	_giro_t = Vector3(1, 0.4, 0.2).normalized() * 0.012 * 0.17 * 60.0 * cos(i * 0.17)
func sin_temblor() -> void: _real = (_real * Basis(Vector3(1, 0.4, 0.2).normalized(), -_tem)).orthonormalized(); _tem = 0.0; _giro_t = Vector3.ZERO
var _giro_t := Vector3.ZERO
var _deriva := Vector3.ZERO  # error de ARCore: se mueve su medida sin moverse el movil
## mirar abajo de verdad: la cabeza gira sobre el cuello y el movil, que va delante y algo por encima, baja con ella
func alto_cam() -> float: return J.cam.global_position.y - J.global_position.y
func prueba_altura() -> void: # nada de lo que haga el movil cambia la altura; solo LB
	var ini := J.global_position; Ajustes.v.balanceo = 0.0; await espera(0.6); var h0 := alto_cam(); comp("de pie", h0, 1.6, 0.01); var w := 0.0; var ag := false
	for c in [[-0.7, 0.6], [0.7, 0.6], [-0.7, 3.0], [0.7, 1.0]]:
		var fin := [false]; var g := func(): await desplaza(c[0], c[1]); await espera(2.0); fin[0] = true
		g.call(); while not fin[0]: await get_tree().process_frame; w = maxf(w, absf(alto_cam() - h0)); ag = ag or J.agachado
	comp("bajar y subir el movil no mueve la camara", w, 0, 0.005); w = 0.0
	for k in [-80.0, 80.0, 60.0, -60.0]: _ay = 2.0; await gira(Vector3.RIGHT, k, 0.6); _ay = 0.0; await espera(1.0); w = maxf(w, absf(alto_cam() - h0)); ag = ag or J.agachado
	comp("mirar abajo y arriba tampoco", w, 0, 0.005); comp("   ni agacha", float(ag), 0, 0); comp("   ni desplaza", J.global_position.distance_to(ini), 0, 0.001)
	await boton_m(JOY_BUTTON_LEFT_SHOULDER); await espera(1.0); comp("LB agacha", alto_cam(), 0.9, 0.01); comp("   con sus efectos", float(J.agachado), 1, 0); await gira(Vector3.RIGHT, -60, 0.6); await espera(4.0); comp("   y se queda", alto_cam(), 0.9, 0.01); await gira(Vector3.RIGHT, 60, 0.6)
	await boton_m(JOY_BUTTON_LEFT_SHOULDER); await espera(1.0); comp("LB levanta", alto_cam(), 1.6, 0.01); comp("LB no abre la bolsa", float(P.ui.nombre == ""), 1, 0)
	await boton_m(JOY_BUTTON_B); comp("B abre la bolsa en VR", float(P.ui.nombre == "inventario"), 1, 0); await boton_m(JOY_BUTTON_B); comp("   la cierra y no agacha", float(P.ui.nombre == "" and not J.agachado), 1, 0); Ajustes.v.balanceo = 1.0
func foco_m() -> Control: return P.vr._sv_m.gui_get_focus_owner()
func pantalla(c: Control, i: int) -> Vector2: # donde se ve en el movil, con el ojo i, el centro de un control del menu
	var obj := c.get_global_rect().get_center(); var V := P.vr; var p := V._tex[i].position + V._tex[i].size * 0.5
	for k in 60: var err := obj - V._en_menu(p); p += err * 0.4
	return p
func toca_p(p: Vector2) -> void:
	var f := get_viewport().get_final_transform()
	for x in [true, false]: var e := InputEventMouseButton.new(); e.button_index = MOUSE_BUTTON_LEFT; e.pressed = x; e.position = f * p; e.global_position = f * p; Input.parse_input_event(e); await get_tree().process_frame; await get_tree().process_frame
func en_vr(n: String) -> void: comp("%s se ve en los dos ojos" % n, float(P.ui.menu != null and P.vr._sv_m.is_ancestor_of(P.ui.menu) and P.vr._pan[0].visible and P.vr._pan[1].visible and range(2).all(func(i): return P.vr._pan[i].get_index() > P.vr._ojo[i].get_index() and P.vr._pan[i].size == P.vr._ojo[i].size)), 1, 0); comp("   con algo elegido para el mando", float(foco_m() != null), 1, 0)
func boton(t: String) -> Button: return P.ui.menu.find_children("*", "Button", true, false).filter(func(b): return b.text == t)[0]
func prueba_menus() -> void:
	var V := P.vr; for k in ["llave_oficina", "fusible", "oso"]: M.objetos[k].usar(J, -1)
	await espera(0.3); M.objetos.n_pasillo.usar(J, -1); await espera(0.3); en_vr("la nota"); await foto("vm_1nota"); await boton_m(JOY_BUTTON_B); comp("   B la cierra y vuelve al juego", float(P.ui.nombre == "" and P.jugando()), 1, 0); await espera(0.2); comp("   y desaparece de los ojos", float(V._pan[0].visible), 0, 0)
	await boton_m(JOY_BUTTON_B); await espera(0.2); en_vr("la bolsa"); await foto("vm_2bolsa"); var f0 := foco_m(); await boton_m(JOY_BUTTON_DPAD_DOWN); comp("   la cruceta se mueve", float(foco_m() != f0), 1, 0)
	var d: Button = null; for b in P.ui.menu.find_children("*", "Button", true, false): if b.text == Partida.fichas.n_pasillo.get("nombre", "?"): d = b
	comp("   el papel esta en la bolsa", float(d != null), 1, 0); d.grab_focus(); await boton_m(JOY_BUTTON_A); await espera(0.2); comp("   A lo abre", float(P.ui.nombre == "doc"), 1, 0); en_vr("el papel de la bolsa"); await boton_m(JOY_BUTTON_B); comp("   B vuelve a la bolsa", float(P.ui.nombre == "inventario"), 1, 0); await boton_m(JOY_BUTTON_B); comp("   y B otra vez al juego", float(P.ui.nombre == "" and P.jugando()), 1, 0)
	for k in M.objetos: # todos los papeles y dibujos
		var o: Interactivo = M.objetos[k]; if not Partida.fichas.has(k) or not Partida.fichas[k].has("img"): continue
		P.ui.abre_doc(Partida.fichas[k]); await get_tree().process_frame; await get_tree().process_frame; if not (V._sv_m.is_ancestor_of(P.ui.menu) and foco_m()): comp("papel " + k, 0, 1, 0)
		if k == "dib1" or k == "dibujo_1": await foto("vm_3dibujo")
		await boton_m(JOY_BUTTON_B); if P.ui.nombre != "": comp("B cierra " + k, 0, 1, 0)
	Partida.energia = 1; M.objetos.teclado.usar(J, -1); await espera(0.2); en_vr("el teclado"); await foto("vm_4teclado"); await boton_m(JOY_BUTTON_B); comp("   B lo cierra", float(P.ui.nombre == ""), 1, 0); Partida.energia = 0
	await boton_m(JOY_BUTTON_START); await espera(0.2); en_vr("la pausa"); await foto("vm_5pausa"); var g := J.guinada; var c0: Vector3 = V._hoja(0, V._cabeza())[0]; await gira(Vector3.UP, 20, 0.4); await espera(0.3); comp("   se puede mirar alrededor", rad_to_deg(angle_difference(g, J.guinada)), 20, 1.5); var c1: Vector3 = V._hoja(0, V._cabeza())[0]; comp("   y el menu se queda en su sitio", rad_to_deg(c0.angle_to(c1)), 20, 2.0)
	comp("   el fondo gira igual", rad_to_deg(V._cam[0].global_basis.get_rotation_quaternion().angle_to(V._cabeza().get_rotation_quaternion())), 0, 0.5); await foto("vm_6pausa_girada"); await gira(Vector3.UP, 60, 0.6); await espera(2.0); c1 = V._hoja(0, V._cabeza())[0]; comp("   si se deja atras, vuelve delante (grados)", rad_to_deg(c1.angle_to(Vector3.FORWARD)), 0, 6.0); await gira(Vector3.UP, -80, 0.6); await espera(2.0)
	for i in 2: var b := boton("Ajustes"); var p := pantalla(b, i); comp("   el dedo acierta en el ojo %d" % i, V._en_menu(p).distance_to(b.get_global_rect().get_center()), 0, 1.0); await toca_p(p); await espera(0.2); comp("   y abre los ajustes", float(P.ui.nombre == "ajustes"), 1, 0); await boton_m(JOY_BUTTON_B); comp("   B vuelve a la pausa", float(P.ui.nombre == "pausa"), 1, 0)
	for i in 5: P.ui._pest = i; P.ui.abre_ajustes(P.ui.abre_pausa); await espera(0.2); en_vr("ajustes %d" % i); await foto("vm_7ajustes%d" % i)
	P.ui._pest = 0; P.ui.abre_ajustes(P.ui.abre_pausa); await espera(0.1); await toca_p(pantalla(boton("Sonido"), 0)); await espera(0.1); comp("   el dedo cambia de pestana", P.ui._pest, 1, 0)
	await boton_m(JOY_BUTTON_B); await boton_m(JOY_BUTTON_B); comp("B, B: de ajustes al juego", float(P.ui.nombre == "" and P.jugando() and not get_tree().paused), 1, 0)
	await boton_m(JOY_BUTTON_START); await P.al_menu(); await espera(2.0); en_vr("el titulo"); await foto("vm_8titulo"); P.ui.abre_creditos(); await espera(0.2); en_vr("los creditos"); await foto("vm_9creditos"); await boton_m(JOY_BUTTON_B); comp("   B vuelve al titulo", float(P.ui.nombre == "titulo"), 1, 0); await boton_m(JOY_BUTTON_B); comp("   y en el titulo B no hace nada", float(P.ui.nombre == "titulo"), 1, 0)
	await toca_p(pantalla(boton("Ajustes"), 0)); await espera(0.2); P.ui._pest = 4; P.ui.abre_ajustes(P.ui.abre_titulo); await espera(0.2); await toca_p(pantalla(boton("OFF"), 1)); await espera(0.3); comp("apagar desde el visor", float(V.vista), 0, 0); comp("   el menu vuelve a la pantalla normal", float(P.ui.raiz.is_ancestor_of(P.ui.menu) and P.ui.nombre == "ajustes"), 1, 0); await foto("vm_a_apagado")
	V.fuente = _sensor; V.pide(true); await espera(0.5); en_vr("los ajustes al encender"); P.ui.abre_titulo(); await P.continua(); await espera(1.0); comp("se sigue jugando", float(P.jugando() and V.vista), 1, 0); await espera(6.0)
func _sensor() -> Dictionary:
	var r := func(): return Vector3(randfn(0, 1), randfn(0, 1), randfn(0, 1)) * _ruido
	return {"giro": _giro + _giro_t + r.call() + Vector3.ONE * 0.0001, "abajo": _real.inverse() * Vector3(0, -9.81, 0) + r.call() * 8.0, "sube": _real.inverse() * Vector3(0, -9.93 - _ay - _error * _real.z.y - (randf_range(-0.4, 0.4) if _giro.length() > 0.1 else 0.0), 0) + r.call() * 12.0}
func gira(eje: Vector3, grados: float, seg: float) -> void: # eje del telefono, como lo daria el giroscopio
	_giro = eje * deg_to_rad(grados) / seg
	for i in int(seg * 60): _real = (_real * Basis(eje, deg_to_rad(grados) / seg / 60.0)).orthonormalized(); await get_tree().process_frame
	await get_tree().process_frame; _giro = Vector3.ZERO; await espera(0.4)
func comp(n: String, real: float, esp: float, tol: float) -> void:
	print("   %s %-46s %.4f (esperado %.4f)" % ["ok" if absf(real - esp) <= tol else "MAL", n, real, esp]); if absf(real - esp) > tol: fallo = true
func prueba_vr() -> void:
	if OS.get_environment("TACTIL") != "": Ajustes.pon("tactil", "si"); await espera(0.2)
	var V := P.vr; var sin_giro := func(): return {}; Ajustes.v.vr_ipd = 63.0
	J.coloca(Vector3(0, 0.05, -4), Vector2(0.3, 0)); M.objetos.linterna.usar(J, -1); await espera(1.0); var antes := [get_viewport().disable_3d, J.cam.fov, get_viewport().scaling_3d_scale, P.ui.lente.visible, P.ui.tactil.visible, P.ui.raiz.get_child_count(), J.cam.global_transform.basis]; await foto("vr_0antes")
	V.fuente = sin_giro; V.pide(true); await espera(2.6); comp("sin sensores no se activa", V.estado, 0, 0); print("   aviso: ", V.mensaje)
	comp("y no queda guardado", float(Ajustes.v.vr), 0, 0)
	_ruido = 0.004; V.fuente = _sensor; V.pide(true); await espera(0.5); comp("con sensores se activa", float(V.vista), 1, 0); comp("vistas", V._sv.size(), 2, 0); await foto("vr_1cuenta"); await espera(5.5)
	var g0 := J.guinada; comp("al activarse conserva la direccion", rad_to_deg(angle_difference(0.3, g0)), 0, 1.0)
	await gira(Vector3.UP, 60, 0.6); comp("girar a la izquierda", rad_to_deg(angle_difference(g0, J.guinada)), 60, 1.5); await gira(Vector3.UP, -100, 0.7); comp("girar a la derecha", rad_to_deg(angle_difference(g0, J.guinada)), -40, 1.5); await gira(Vector3.UP, 40, 0.5)
	await gira(Vector3.RIGHT, 30, 0.5); comp("inclinar arriba", rad_to_deg(J.cabeceo), 30, 1.5); await gira(Vector3.RIGHT, -55, 0.6); comp("inclinar abajo", rad_to_deg(J.cabeceo), -25, 1.5); await gira(Vector3.RIGHT, 25, 0.5)
	var p0 := J.global_position; var mn := 9.0; var mx := -9.0; for i in 240: await get_tree().process_frame; mn = minf(mn, J.guinada); mx = maxf(mx, J.guinada)
	comp("temblor en reposo (grados)", rad_to_deg(mx - mn), 0, 0.3); comp("el personaje no se mueve", J.global_position.distance_to(p0), 0, 0.001)
	for d in [55.0, 63.0, 75.0]:
		Ajustes.pon("vr_ipd", d); await espera(0.1); var a: Camera3D = V._cam[0]; var b: Camera3D = V._cam[1]; comp("distancia entre camaras a %d mm" % d, a.global_position.distance_to(b.global_position) * 1000.0, d, 0.05); comp("   camaras paralelas", a.global_basis.get_rotation_quaternion().angle_to(b.global_basis.get_rotation_quaternion()), 0, 0.001); comp("   campo de vision igual", a.size, b.size, 0); comp("   frustums en espejo", a.frustum_offset.x, -b.frustum_offset.x, 0.00001); var pa := a.get_camera_projection(); var tot := 2.0 / pa.x.x
		for z in [1.0, 10.0, 1000.0]: var q := J.cam.global_transform * Vector3(0, 0, -z); var dx := (a.unproject_position(q).x - a.unproject_position(a.global_transform * Vector3(0, 0, -z)).x - b.unproject_position(q).x + b.unproject_position(b.global_transform * Vector3(0, 0, -z)).x) / V._sv[0].size.x; comp("   desfase a %d m (%% del ancho)" % z, dx * 100, d * 0.001 / z / tot * 100, 0.02)
	var L: TextureRect = V._ojo[0]; var R: TextureRect = V._ojo[1]; var w := P.ui.raiz.size.x; comp("mismo ancho", L.size.x, R.size.x, 0.01); comp("mismo alto", L.size.y, R.size.y, 0.01); comp("izquierda empieza en el borde", L.position.x, 0, 0.01); comp("se tocan en el centro", L.position.x + L.size.x, w * 0.5, 0.01); comp("lentes simetricas", V._tex[0].position.x + V._d / 2, w - V._tex[1].position.x - V._d / 2, 0.01)
	Ajustes.pon("vr_ipd", 63.0); await foto("vr_2pasillo"); await gira(Vector3.BACK, 20, 0.4); await foto("vr_3ladeada"); await gira(Vector3.BACK, -20, 0.4)
	await prueba_altura(); await prueba_menus()
	J.coloca(Vector3(11.6, 0.05, 9.4), Vector2(-1.2, 0)); await espera(0.6); comp("respeta los giros del propio juego", rad_to_deg(J.guinada), rad_to_deg(-1.2), 1.0); await foto("vr_4oficina"); P.ui.subtitulo("Se ruega a las familias que permanezcan en…", 9); J.coloca(Vector3(0.4, 0.05, 40), Vector2(0, 0)); await espera(0.6); await foto("vr_5fuera")
	P.pausa(); P.ui._pest = 4; P.ui.abre_ajustes(P.ui.abre_pausa); await foto("vr_6menu"); P.ui._pest = 2; P.ui.abre_ajustes(P.ui.abre_pausa); await gatillo(JOY_AXIS_TRIGGER_LEFT, [1.0, 0.0]); for n in P.ui.menu.find_children("*", "ScrollContainer", true, false): n.scroll_vertical = 9999
	await foto("vr_8mando"); P.reanuda(); await espera(0.2)
	J.coloca(Vector3(0, 0.05, -4), Vector2(0.3, 0)); await espera(0.3); V.pide(false); J.coloca(Vector3(0, 0.05, -4), Vector2(0.3, 0)); await espera(1.0)
	var desp := [get_viewport().disable_3d, J.cam.fov, get_viewport().scaling_3d_scale, P.ui.lente.visible, P.ui.tactil.visible, P.ui.raiz.get_child_count(), J.cam.global_transform.basis]
	for i in 6: comp("al apagar se restaura %s" % ["la vista 3D", "el campo de vision", "la resolucion", "el filtro", "lo tactil", "la interfaz"][i], float(desp[i]), float(antes[i]), 0.0001)
	comp("al apagar vuelve la altura normal", J.cam.global_position.y - J.global_position.y, 1.6, 0.03)
	comp("sin ojos residuales", V._sv.size(), 0, 0); comp("sin inclinacion", J.alabeo, 0, 0); var g1 := J.guinada; await gira(Vector3.UP, 50, 0.5); comp("el sensor ya no mueve la camara", J.guinada, g1, 0.00001); J.mira(Vector2(-0.2, 0)); comp("el raton vuelve a mandar", J.guinada, g1 + 0.2, 0.0001); await foto("vr_7despues")
	await prueba_mando()
