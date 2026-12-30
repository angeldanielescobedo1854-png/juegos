extends Node3D
## Visor de camaras para revisar salas: -- <salida> x,y,z,guinada,cabeceo[,energia] ...
func _ready() -> void:
	var a := OS.get_cmdline_user_args(); Partida.energia = 0; var w := Mundo.new(); add_child(w); Sonido.mundo = w; Materiales.calidad = 2; var t0 := Time.get_ticks_msec()
	await w.montar(); print("montaje ms ", Time.get_ticks_msec() - t0)
	var e := WorldEnvironment.new(); e.environment = Mundo.crea_entorno(2); add_child(e); w.entorno = e.environment
	if OS.has_environment("EXPO"): e.environment.tonemap_exposure = float(OS.get_environment("EXPO"))
	var j := Jugador.new(); add_child(j); j.mundo = w; w.jugador = j; w.camara = j.cam; j.set_physics_process(false); j.set_process(false); Partida.marcas["linterna"] = OS.has_environment("LIN"); j.linterna.light_energy = Jugador.LUZ if OS.has_environment("LIN") else 0.0; j.relleno.light_energy = j.linterna.light_energy * 0.075; j.linterna.visible = OS.has_environment("LIN"); j.linterna.shadow_enabled = true; j.mano_r.visible = OS.has_environment("LIN"); j.mano_r.position = Vector3(0.215, -0.215, -0.30); j.mano_r.rotation = Vector3(0.05, 0.1, 0)
	if OS.has_environment("FIG"): # figura para las fotografias: pose,x,y,z,giro
		var f := OS.get_environment("FIG").split(","); var n := Modelos.nodo("figura_" + f[0]); n.position = Vector3(float(f[1]), float(f[2]), float(f[3])); n.rotation.y = deg_to_rad(float(f[4])); add_child(n)
	for i in range(1, a.size()):
		var p := a[i].split_floats(","); Partida.energia = int(p[5]) if p.size() > 5 else 0; j.ojos = 1.6; j.global_position = Vector3(p[0], p[1], p[2]); j.guinada = deg_to_rad(p[3]); j.cabeceo = deg_to_rad(p[4]); j._camara(0.0); j._giro_l = Vector2(j.guinada, j.cabeceo); j.linterna.rotation = Vector3.ZERO
		if OS.has_environment("GARRA"): var gg := OS.get_environment("GARRA").split(";")[i - 1].split_floats(","); j.agarre(gg[0], gg[1], gg[2]); Partida.marca("linterna"); j.activo = true; for q in 30: j._manos(0.1)
		if OS.has_environment("MANO"): j._mano_t = 0.5; j._manos(0.0)
		for k in Plano.orden: w.luz[k].t = 99.0; w.luz[k].rafaga = 0.0
		w.niebla(9.0)
		# dibujo apagado mientras se asienta: requiere --fixed-fps si hubiera particulas
		RenderingServer.render_loop_enabled = false
		for f in 14: await get_tree().process_frame
		RenderingServer.render_loop_enabled = true
		for f in 3: await get_tree().process_frame
		if OS.has_environment("ESPERA"): await get_tree().create_timer(1.0).timeout
		await RenderingServer.frame_post_draw; get_viewport().get_texture().get_image().save_jpg("%s_%02d.jpg" % [a[0], i], 0.9)
		print(i, " sala ", w.sala_j, " vis ", w.visibles.keys().size(), " draws ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " prims ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	get_tree().quit()
