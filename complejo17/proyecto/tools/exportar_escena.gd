extends SceneTree
## Vuelca cartas, volumen, emisores y triangulos para tools/hornear.cpp
func _init() -> void:
	var ini := Time.get_ticks_msec(); var K := Constructor.new(); var f := FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE); var v3 := func(p: Vector3) -> void: f.store_float(p.x); f.store_float(p.y); f.store_float(p.z)
	f.store_32(Plano.orden.size())
	for id in Plano.orden:
		var s: Dictionary = Plano.salas[id]; var b := K.bloques[s.i]; f.store_32(Plano.salas[s.zona].i if Plano.salas.has(s.zona) else s.i); f.store_32(1 if id == "EXT" else 0)
		for q in [s.x0, s.y, s.z0, s.x1, s.y + s.h, s.z1]: f.store_float(q)
		for q in [b.n.x, b.n.y, b.at.x, b.at.y]: f.store_32(q)
	f.store_32(K.cartas.size())
	for c in K.cartas:
		f.store_32(c.sala); v3.call(c.o); v3.call(c.u); v3.call(c.v); v3.call(c.n); f.store_float(c.w); f.store_float(c.h)
		for q in [c.px, c.py, c.pw, c.ph]: f.store_32(q)
	var em := Constructor.emisores(); f.store_32(em.size())
	for e in em: f.store_32(e.t); f.store_32(e.sala); f.store_32(e.g); f.store_float(e.i); v3.call(e.p); v3.call(e.u); v3.call(e.v); v3.call(e.n)
	# triangulos: envolventes (con carta) + mobiliario (carta -1)
	var tr := PackedFloat32Array(); var id_c := PackedInt32Array()
	for id in Plano.orden:
		if id == "EXT": continue
		var d := K.sala(id); var pc: Dictionary = K.paredes[id]
		for k in d:
			var s: Constructor.Sup = d[k]
			for i in range(0, s.i.size(), 3):
				var n: Vector3 = s.n[s.i[i]]; var c := -1
				if k == "suelo": c = pc.suelo
				elif k == "techo": c = pc.techo
				else: c = pc[{Vector3.BACK: "N", Vector3.FORWARD: "S", Vector3.RIGHT: "W", Vector3.LEFT: "E"}.get(n, "N")]
				for j in 3: var p: Vector3 = s.v[s.i[i + j]]; tr.append_array([p.x, p.y, p.z])
				id_c.append(c)
	var nenv := id_c.size()
	for m in Plano.muebles:
		if m.m.begins_with("papel") or m.m.begins_with("charco") or m.m.begins_with("mancha") or m.m.begins_with("alfombra") or m.m in ["sillas_recuento", "agua", "salida", "altavoz", "tendedero"]: continue
		if m.mov or m.id in ["verja_i", "verja_d"]: continue
		var t := Plano.trans(m); var me := Modelos.malla(m.m)
		for si in me.get_surface_count():
			var a := me.surface_get_arrays(si); var vv: PackedVector3Array = a[Mesh.ARRAY_VERTEX]; var ii: PackedInt32Array = a[Mesh.ARRAY_INDEX]
			var nm := (me as ArrayMesh).surface_get_name(si)
			if nm.begins_with("luz") or nm.begins_with("haz"): continue
			for i in ii: var p := t * vv[i]; tr.append_array([p.x, p.y, p.z])
			for i in ii.size() / 3: id_c.append(-1)
	var fa := Constructor.fachada().malla()
	for si in fa.get_surface_count():
		var a := fa.surface_get_arrays(si)
		for i in a[Mesh.ARRAY_INDEX]: var p: Vector3 = a[Mesh.ARRAY_VERTEX][i]; tr.append_array([p.x, p.y, p.z])
		for i in a[Mesh.ARRAY_INDEX].size() / 3: id_c.append(-2)
	f.store_32(id_c.size()); f.store_buffer(id_c.to_byte_array()); f.store_buffer(tr.to_byte_array()); f.close()
	var plano := []
	for id in Plano.orden: var s: Dictionary = Plano.salas[id]; plano.append([id, s.x0, s.z0, s.x1, s.z1, s.y])
	var hj := []
	for h in Plano.huecos: hj.append([h.a, h.b, h.eje, h.en, h.pos, h.w, h.tipo])
	var g := FileAccess.open(OS.get_cmdline_user_args()[0] + ".json", FileAccess.WRITE); g.store_string(JSON.stringify([plano, hj])); g.close()
	print("cartas ", K.cartas.size(), " tris ", id_c.size(), " env ", nenv, " luces ", em.size(), " ms ", Time.get_ticks_msec() - ini); quit()
