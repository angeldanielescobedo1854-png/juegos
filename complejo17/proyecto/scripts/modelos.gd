class_name Modelos
## Catalogo de mallas: las importadas (.res) y las construidas por codigo.
static var _c := {}
static var _lado := Vector3(1, 1, 1)

static func malla(k: String) -> Mesh:
	if _c.has(k): return _c[k]
	var r := "res://assets/modelos/%s.res" % k; var m: Mesh
	if ResourceLoader.exists(r): m = load(r)
	else: m = _proc(k)
	if m == null: push_warning("modelo desconocido: " + k); m = ArrayMesh.new()
	for i in m.get_surface_count(): m.surface_set_material(i, Materiales.de((m as ArrayMesh).surface_get_name(i)))
	_c[k] = m; return m

static func nodo(k: String) -> MeshInstance3D:
	var n := MeshInstance3D.new(); n.mesh = malla(k); n.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	if k.begins_with("papel:") or k.begins_with("charco") or k.begins_with("luz") or k in ["agua"]: n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return n

static func _papel(img: String) -> Mesh:
	var t := Materiales.papel(img); var h := 0.5 if t == null else 0.5 * t.get_height() / t.get_width(); var p := MallaP.new()
	p.quad("papel:" + img, Vector3(-0.5, h, 0), Vector3(0.5, h, 0), Vector3(0.5, -h, 0), Vector3(-0.5, -h, 0), Vector3.BACK, [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
	return p.malla()

static func _proc(k: String) -> Mesh:
	var a := k.split(":"); var p := MallaP.new(); var f := func(i: int, d := 1.0) -> float: return float(a[i]) if a.size() > i else d
	var V := func(x: float, y: float, z: float) -> Vector3: return Vector3(x, y, z)
	match a[0]:
		"papel": return _papel(a[1])
		# --- luminarias
		"tubo", "tubo_x":
			var g: String = a[1] if a.size() > 1 else "0"; p.caja("blanco", V.call(0, -0.03, 0), V.call(1.32, 0.06, 0.24))
			p.caja("blanco", V.call(0, -0.075, 0.11), V.call(1.3, 0.05, 0.015), Basis(Vector3.RIGHT, 0.5)); p.caja("blanco", V.call(0, -0.075, -0.11), V.call(1.3, 0.05, 0.015), Basis(Vector3.RIGHT, -0.5))
			for z in [-0.05, 0.05]:
				if a[0] == "tubo_x" and z > 0: p.cil("plastico", V.call(-0.6, -0.16, z), V.call(0.58, -0.075, z), 0.016, -1, 8)
				else: p.cil(("luz:%s:4.0" % g) if a[0] == "tubo" else "plastico", V.call(-0.62, -0.08, z), V.call(0.62, -0.08, z), 0.016, -1, 8)
		"bombilla": p.cil("negro", V.call(0, 0, 0), V.call(0, -0.42, 0), 0.006, -1, 5, false).cil("negro", V.call(0, -0.40, 0), V.call(0, -0.47, 0), 0.02).esfera("luz:%s:6" % a[1], V.call(0, -0.52, 0), V.call(0.036, 0.048, 0.036), 10)
		"plafon": p.cil("blanco", V.call(0, 0, 0), V.call(0, -0.04, 0), 0.19, 0.19, 18).esfera("luz:%s:2.2" % a[1], V.call(0, -0.05, 0), V.call(0.165, 0.075, 0.165), 16)
		"jaula":
			p.cil("metal_gris", V.call(0, 0, 0), V.call(0, -0.09, 0), 0.085, 0.085, 12).esfera("luz:%s:4" % a[1], V.call(0, -0.15, 0), V.call(0.06, 0.08, 0.06), 10)
			for i in 6: var t := TAU * i / 6; p.tubo("negro", [V.call(cos(t) * 0.08, -0.08, sin(t) * 0.08), V.call(cos(t) * 0.085, -0.17, sin(t) * 0.085), V.call(0, -0.25, 0)], 0.004, 4)
		"foco": p.cil("negro", V.call(0, 0.7, 0), V.call(0, 0.0, 0), 0.02).cil("negro", V.call(0, 0.05, 0), V.call(0, -0.25, 0), 0.10, 0.15, 14, false).cil("luz:%s:5" % a[1], V.call(0, -0.20, 0), V.call(0, -0.21, 0), 0.13, 0.13, 14)
		"negatoscopio": p.caja("metal_gris", V.call(0, 0, 0.025), V.call(1.3, 0.56, 0.05)); p.quad("luz:1:1.6", V.call(-0.6, 0.24, 0.052), V.call(0.6, 0.24, 0.052), V.call(0.6, -0.24, 0.052), V.call(-0.6, -0.24, 0.052), Vector3.BACK)
		"lampara_suelo": p.cil("tela_beige", V.call(0, 0.0, 0), V.call(0, 0.2, 0), 0.14, 0.09, 14, false).cil("madera", V.call(0, -0.28, 0), V.call(0, 0.03, 0), 0.05, 0.02, 10).esfera("luz:0:5", V.call(0, 0.09, 0), V.call(0.035, 0.05, 0.035), 8)
		"haz_foco": p.cil("haz:0:0.10", V.call(0, 0, 0), V.call(0, -3.9, 0), 0.14, 1.35, 24, false)
		"haz_tubo": p.quad("haz:0:0.05", V.call(-0.7, 0, 0), V.call(0.7, 0, 0), V.call(1.1, -2.0, 0), V.call(-1.1, -2.0, 0), Vector3.BACK, [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
		"haz_vent":
			for i in 3: var x := -0.35 + i * 0.35; p.quad("haz:1:0.16", V.call(x, 0.5, 0), V.call(x, -0.4, 0), V.call(x + 0.9, -1.9, 1.7), V.call(x + 0.9, -0.9, 1.7), Vector3(0.88, 0, -0.47), [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
		"salida": p.caja("negro", V.call(0, 0, 0.03), V.call(0.62, 0.2, 0.06)); p.quad("papel:p_salida", V.call(-0.3, 0.09, 0.062), V.call(0.3, 0.09, 0.062), V.call(0.3, -0.09, 0.062), V.call(-0.3, -0.09, 0.062), Vector3.BACK, [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]); p.caja("luz:1:1.5", V.call(0, -0.105, 0.03), V.call(0.56, 0.012, 0.04))
		# --- recepcion
		"mostrador":
			p.caja("puerta_madera", V.call(0, 0.53, 0.28), V.call(4.4, 1.0, 0.05)); p.caja("negro", V.call(0, 0.05, 0.30), V.call(4.4, 0.1, 0.05)); p.caja("madera_clara", V.call(0, 1.08, 0.12), V.call(4.6, 0.045, 0.62)); p.caja("madera", V.call(0, 0.72, -0.12), V.call(4.3, 0.03, 0.62))
			for x in [-2.17, -0.7, 0.7, 2.17]: p.caja("puerta_madera", V.call(x, 0.53, 0.0), V.call(0.05, 1.04, 0.6))
			for i in 7: p.caja("laton", V.call(-1.95 + i * 0.65, 0.55, 0.31), V.call(0.018, 0.86, 0.012))
		"reloj_19", "reloj_1901", "reloj_caido":
			var g := MallaP.new(); var base: ArrayMesh = load("res://assets/modelos/reloj.res"); var h := 19.0 if a[0] != "reloj_1901" else 19.0 + 1.0 / 60
			var ah := -TAU * fmod(h, 12.0) / 12.0; var am := -TAU * fmod(h, 1.0)
			for e in [[ah, 0.075, 0.008, 0.036], [am, 0.115, 0.005, 0.039]]: var b := Basis(Vector3.BACK, e[0]); g.caja("negro", b * V.call(0, e[1] * 0.42, e[3]), V.call(e[2], e[1], 0.002), b)
			var m := ArrayMesh.new()
			for s in [base, g.malla()]: for i in s.get_surface_count(): m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, s.surface_get_arrays(i)); m.surface_set_name(m.get_surface_count() - 1, s.surface_get_name(i))
			if a[0] == "reloj_caido": var n := ArrayMesh.new(); for i in m.get_surface_count(): var st := SurfaceTool.new(); st.append_from(m, i, Transform3D(Basis(Vector3.RIGHT, -PI / 2), V.call(0, 0.012, 0))); st.commit(n); n.surface_set_name(i, m.surface_get_name(i))
				
			return m
		"alfombra": var w: float = f.call(1); var l: float = f.call(2); p.caja("alfombra", V.call(0, 0.006, 0), V.call(w, 0.012, l)); p.caja("tela_beige", V.call(0, 0.0065, 0), V.call(w - 0.24, 0.0125, l - 0.24)); p.caja("alfombra", V.call(0, 0.007, 0), V.call(w - 0.3, 0.013, l - 0.3))
		"charco": var r: float = f.call(1) * 0.5; p.quad("charco", V.call(-r, 0.006, -r), V.call(r, 0.006, -r), V.call(r, 0.006, r), V.call(-r, 0.006, r), Vector3.UP, [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
		"mancha_s": var r: float = f.call(1) * 0.5; p.quad("papel:mancha", V.call(-r, 0.004, -r), V.call(r, 0.004, -r), V.call(r, 0.004, r), V.call(-r, 0.004, r), Vector3.UP, [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
		"altavoz":
			p.caja("plastico", V.call(0, 0, 0.055), V.call(0.30, 0.22, 0.11)); for i in 6: p.caja("negro", V.call(0, -0.075 + i * 0.03, 0.111), V.call(0.25, 0.012, 0.004))
			p.tubo("negro", [V.call(0.1, 0.11, 0.02), V.call(0.1, 0.3, 0.01)], 0.006, 5)
		# --- sanitarios y cocina
		"lavabo": p.caja("loza", V.call(0, 0.80, 0), V.call(0.52, 0.05, 0.42)); p.caja("loza", V.call(0, 0.72, 0.19), V.call(0.52, 0.16, 0.03)); p.caja("loza", V.call(0.245, 0.72, 0), V.call(0.03, 0.16, 0.42)); p.caja("loza", V.call(-0.245, 0.72, 0), V.call(0.03, 0.16, 0.42)); p.cil("negro", V.call(0, 0.826, 0.02), V.call(0, 0.828, 0.02), 0.15, 0.15, 14); p.cil("loza", V.call(0, 0, -0.05), V.call(0, 0.68, -0.05), 0.09, 0.07, 12); p.tubo("cromo", [V.call(0, 0.82, -0.16), V.call(0, 0.96, -0.16), V.call(0, 0.97, -0.04)], 0.012); 
		"inodoro": p.cil("loza", V.call(0, 0, 0.12), V.call(0, 0.36, 0.14), 0.11, 0.19, 14).cil("negro", V.call(0, 0.40, 0.15), V.call(0, 0.402, 0.15), 0.12, 0.12, 14).cil("plastico", V.call(0, 0.37, 0.15), V.call(0, 0.40, 0.15), 0.20, 0.19, 16); p.caja("loza", V.call(0, 0.56, -0.13), V.call(0.40, 0.36, 0.17)); p.caja("loza", V.call(0, 0.2, -0.05), V.call(0.18, 0.4, 0.2))
		"cabina":
			for x in [-0.72, 0.72]: p.caja("clinica", V.call(x, 1.05, 0.0), V.call(0.03, 1.8, 1.5))
			p.caja("clinica", V.call(-0.62, 1.05, 0.74), V.call(0.2, 1.8, 0.03)); p.caja("clinica", V.call(0.62, 1.05, 0.74), V.call(0.2, 1.8, 0.03)); var b := Basis(Vector3.UP, -0.9 - 0.4); p.caja("clinica", V.call(-0.52, 1.05, 0.74) + b * V.call(0.5, 0, 0) * -1.0 * V.call(-1, 1, 1), V.call(1.0, 1.7, 0.025), b)
		"plato": p.cil("loza", V.call(0, 0, 0), V.call(0, 0.018, 0), 0.07, 0.12, 18).cil("cromo", V.call(0.16, 0.004, -0.08), V.call(0.16, 0.004, 0.08), 0.006, 0.006, 5)
		"encimera": p.caja("clinica", V.call(0, 0.42, 0), V.call(2.4, 0.8, 0.58)); p.caja("acero", V.call(0, 0.87, 0), V.call(2.44, 0.05, 0.62)); p.caja("negro", V.call(-0.5, 0.897, 0), V.call(0.6, 0.002, 0.42)); p.tubo("cromo", [V.call(-0.5, 0.89, -0.25), V.call(-0.5, 1.15, -0.25), V.call(-0.5, 1.15, -0.05)], 0.013); for i in 4: p.caja("negro", V.call(-0.9 + i * 0.6, 0.42, 0.292), V.call(0.012, 0.76, 0.004)); 
		"nevera": p.caja("blanco", V.call(0, 0.85, 0), V.call(0.72, 1.66, 0.66)); p.caja("negro", V.call(0, 1.25, 0.332), V.call(0.72, 0.012, 0.004)); p.caja("cromo", V.call(-0.28, 1.05, 0.35), V.call(0.03, 0.26, 0.03)); p.caja("negro", V.call(0, 0.03, 0), V.call(0.68, 0.06, 0.6))
		"lavadora": p.caja("blanco", V.call(0, 0.45, 0), V.call(0.64, 0.9, 0.6)); p.cil("acero", V.call(0, 0.45, 0.29), V.call(0, 0.45, 0.33), 0.21, 0.19, 20).cil("cristal_negro", V.call(0, 0.45, 0.325), V.call(0, 0.45, 0.335), 0.15, 0.13, 18); p.caja("plastico", V.call(0, 0.82, 0.302), V.call(0.6, 0.1, 0.01)); p.cil("negro", V.call(0.2, 0.82, 0.3), V.call(0.2, 0.82, 0.33), 0.03)
		"tendedero":
			p.tubo("cromo", [V.call(-1.9, 2.0, 0), V.call(1.9, 2.0, 0)], 0.006, 5); for i in 4: var x := -1.3 + i * 0.85; p.caja(["tela_blanco", "tela_beige", "tela_blanco", "tela_gris"][i], V.call(x, 1.45 + (i % 2) * 0.12, 0), V.call(0.66, 1.1 - (i % 2) * 0.24, 0.012), Basis(Vector3.UP, 0.06 * (i - 1)))
		"ducha": p.caja("loza", V.call(0, 0.05, 0), V.call(0.9, 0.1, 0.9)); p.tubo("cromo", [V.call(0, 1.0, -0.43), V.call(0, 2.1, -0.43), V.call(0, 2.12, -0.2)], 0.012); p.cil("cromo", V.call(0, 2.12, -0.2), V.call(0, 2.06, -0.2), 0.03, 0.08, 12); p.caja("clinica", V.call(0.62, 1.05, 0), V.call(0.04, 1.9, 0.96)); 
		# --- dormitorios
		"colchon": p.caja("tela_" + a[1], V.call(0, 0.53, 0.02), V.call(0.80, 0.15, 1.84)); p.caja("tela_blanco", V.call(0, 0.612, -0.62), V.call(0.81, 0.02, 0.4))
		"almohada_c": p.esfera("tela_blanco", V.call(0, 0.05, 0), V.call(0.29, 0.075, 0.17), 14)
		"litera":
			for y in [0.0, 1.05]: p.caja("madera_clara", V.call(0, 0.30 + y, 0), V.call(0.88, 0.09, 1.95)); p.caja(["tela_azul", "tela_verde"][int(y > 0)], V.call(0, 0.41 + y, 0), V.call(0.80, 0.14, 1.86)); p.esfera("tela_blanco", V.call(0, 0.52 + y, -0.72), V.call(0.27, 0.07, 0.15), 12)
			for x in [-0.42, 0.42]:
				for z in [-0.96, 0.96]: p.caja("madera_clara", V.call(x, 0.85, z), V.call(0.07, 1.7, 0.07))
			for i in 4: p.caja("madera_clara", V.call(0, 0.45 + i * 0.3, 1.0), V.call(0.78, 0.045, 0.03))
			p.caja("madera_clara", V.call(0.43, 1.58, -0.2), V.call(0.025, 0.07, 1.4))
		"camita":
			p.caja("madera_clara", V.call(0, 0.2, 0), V.call(0.62, 0.06, 1.25)); p.caja("tela_blanco", V.call(0, 0.28, 0), V.call(0.56, 0.1, 1.18)); p.caja("tela_azul", V.call(0, 0.30, 0.2), V.call(0.60, 0.1, 0.8)); p.esfera("tela_blanco", V.call(0, 0.35, -0.44), V.call(0.18, 0.05, 0.11), 10)
			for z in [-0.63, 0.63]: p.caja("madera_clara", V.call(0, 0.42, z), V.call(0.62, 0.34, 0.035)); for x in [-0.29, 0.29]: p.caja("madera_clara", V.call(x, 0.31, z), V.call(0.05, 0.62, 0.05))
		"linterna_t": p.cil("negro", Vector3(0, 0, 0.05), Vector3(0, 0, -0.075), 0.0165, 0.0165, 16); p.cil("metal_gris", Vector3(0, 0, -0.066), Vector3(0, 0, -0.074), 0.0185, 0.0185, 16); p.cil("negro", Vector3(0, 0, -0.074), Vector3(0, 0, -0.112), 0.018, 0.029, 18); p.cil("metal_gris", Vector3(0, 0, -0.112), Vector3(0, 0, -0.121), 0.030, 0.030, 18); p.cil("metal_gris", Vector3(0, 0, 0.05), Vector3(0, 0, 0.058), 0.0175, 0.015, 16); p.caja("rojo", Vector3(0, 0.017, -0.045), Vector3(0.008, 0.006, 0.014))
		"marco": p.caja("madera", V.call(0, 0.13, 0), V.call(0.2, 0.26, 0.02), Basis(Vector3.RIGHT, -0.2)); p.quad("papel:foto_nueve", V.call(-0.08, 0.23, -0.008), V.call(0.08, 0.23, -0.008), V.call(0.08, 0.04, 0.03), V.call(-0.08, 0.04, 0.03), Vector3(0, 0.2, 0.98), [Vector2(0.2, 0), Vector2(0.8, 0), Vector2(0.8, 1), Vector2(0.2, 1)])
		"bloques":
			var cs := ["rojo", "azul", "amarillo", "verde"]; for i in 9: var x := sin(i * 2.4) * 0.05 * i; var z := cos(i * 2.4) * 0.05 * i; p.caja(cs[i % 4], V.call(x if i > 2 else 0.0, 0.035 + (i * 0.07 if i < 3 else 0.0), z if i > 2 else 0.0), V.call(0.07, 0.07, 0.07), Basis(Vector3.UP, i * 0.8))
		"globo": p.esfera(a[1], V.call(0, 0.16, 0), V.call(0.13, 0.16, 0.13), 16).cil(a[1], V.call(0, 0.0, 0), V.call(0, -0.02, 0), 0.008, 0.016, 6).tubo("tela_blanco", [V.call(0, -0.02, 0), V.call(0.12, 0.005, 0.1), V.call(0.5, 0.004, 0.05)], 0.002, 4)
		"mesa_nino":
			p.cil("amarillo", V.call(0, 0.49, 0), V.call(0, 0.52, 0), 0.58, 0.58, 24); for i in 4: var t := TAU * (i + 0.5) / 4; p.cil("madera_clara", V.call(cos(t) * 0.48, 0, sin(t) * 0.48), V.call(cos(t) * 0.40, 0.49, sin(t) * 0.40), 0.024)
		"tobogan":
			for x in [-0.24, 0.24]: p.tubo("rojo", [V.call(x, 0, -0.75), V.call(x, 1.75, -0.45)], 0.02); p.tubo("rojo", [V.call(x, 0.0, -0.05), V.call(x, 1.2, -0.2)], 0.02); p.caja("azul", V.call(x, 0.72, 0.62), V.call(0.03, 0.14, 2.0), Basis(Vector3.RIGHT, 0.62))
			p.caja("acero", V.call(0, 0.66, 0.62), V.call(0.46, 0.015, 2.02), Basis(Vector3.RIGHT, 0.62)); for i in 5: p.cil("rojo", V.call(-0.24, 0.22 + i * 0.24, -0.71 + i * 0.041), V.call(0.24, 0.22 + i * 0.24, -0.71 + i * 0.041), 0.014)
		"tarima":
			p.caja("madera_clara", V.call(0, 0.4, 0), V.call(17.7, 0.8, 4.4)); for i in 3: p.caja("madera_clara", V.call(-5.9, 0.13 + i * 0.0, 2.4 + 0.0), V.call(1.2, 0.26, 0.4)) if i == 0 else p.caja("madera_clara", V.call(-5.9, 0.26 + 0.0, 2.25), V.call(1.2, 0.52, 0.25))
		"telon":
			for lado in [-1, 1]:
				var x0: float = 8.8 * lado; var n := 26; for i in n: var xa: float = lerpf(x0, 3.4 * lado, float(i) / n); var xb: float = lerpf(x0, 3.4 * lado, float(i + 1) / n); var za := sin(i * 1.9) * 0.13; var zb := sin((i + 1) * 1.9) * 0.13; var nn := Vector3(zb - za, 0, -(xb - xa)).normalized(); nn *= signf(nn.z); p.quad("tela_rojo", V.call(xa, 5.1, za), V.call(xb, 5.1, zb), V.call(xb, 0.82, zb * 1.3), V.call(xa, 0.82, za * 1.3), nn); p.quad("tela_rojo", V.call(xa, 5.1, za), V.call(xb, 5.1, zb), V.call(xb, 0.82, zb * 1.3), V.call(xa, 0.82, za * 1.3), -nn)
			p.caja("tela_rojo", V.call(0, 4.8, 0.05), V.call(17.7, 0.75, 0.12))
		"escalera_t": for i in 3: p.caja("madera_clara", V.call(0, 0.13 * (i + 1), 0.45 - i * 0.3), V.call(1.2, 0.26 * (i + 1), 0.3))
		"perchero": p.cil("madera", V.call(0, 0, 0), V.call(0, 1.85, 0), 0.025).cil("madera", V.call(0, 0, 0), V.call(0, 0.05, 0), 0.22, 0.18, 14); p.cil("negro", V.call(0, 0.55, 0), V.call(0, 1.52, 0), 0.24, 0.19, 12, false).cil("negro", V.call(0, 1.52, 0), V.call(0, 1.68, 0), 0.19, 0.05, 12, false).esfera("negro", V.call(0, 1.86, 0), V.call(0.13, 0.08, 0.15), 10)
		# --- clinica
		"camilla":
			p.caja("tela_gris", V.call(0, 0.80, 0.1), V.call(0.62, 0.08, 1.5)); p.caja("tela_gris", V.call(0, 0.93, -0.86), V.call(0.62, 0.08, 0.62), Basis(Vector3.RIGHT, 0.5)); for x in [-0.29, 0.29]: p.tubo("cromo", [V.call(x, 0.74, -0.9), V.call(x, 0.74, 0.85)], 0.016); p.tubo("cromo", [V.call(x, 0.12, -0.7), V.call(x, 0.74, 0.6)], 0.013); p.tubo("cromo", [V.call(x, 0.12, 0.7), V.call(x, 0.74, -0.6)], 0.013); for z in [-0.7, 0.7]: p.cil("goma", V.call(x - 0.015, 0.065, z), V.call(x + 0.015, 0.065, z), 0.065, 0.065, 12)
		"suero": p.cil("cromo", V.call(0, 0.05, 0), V.call(0, 1.9, 0), 0.011).tubo("cromo", [V.call(-0.12, 1.86, 0), V.call(0, 1.9, 0), V.call(0.12, 1.86, 0)], 0.007, 6); for i in 5: var t := TAU * i / 5; p.tubo("cromo", [V.call(0, 0.09, 0), V.call(cos(t) * 0.27, 0.04, sin(t) * 0.27)], 0.01, 6)
			
		"biombo":
			for i in 3: var b := Basis(Vector3.UP, 0.35 * (1 if i % 2 == 0 else -1)); var c: Vector3 = V.call(-0.62 + i * 0.62, 0.95, 0); p.caja("tela_blanco", c, V.call(0.58, 1.45, 0.008), b); for s in [-1, 1]: p.caja("cromo", c + b * V.call(0.3 * s, -0.02, 0), V.call(0.022, 1.78, 0.022), b)
		"pilar": p.caja("hormigon", V.call(0, 2.1, 0), V.call(0.6, 4.2, 0.6))
		"escalera_d8":
			# local a la esquina noroeste de D8: rellano a cota 0 y tramo hasta -5.4
			p.caja("suelo_horm", V.call(2, -0.12, 2.4), V.call(3.76, 0.24, 4.56)); var n := 30
			for i in n: p.caja("suelo_horm", V.call(1.3, -0.18 * (i + 1) + 0.09 - 0.15, 4.68 + 0.25 * i + 0.125), V.call(2.3, 0.48 - 0.18 + 0.18, 0.25)); p.caja("amarillo", V.call(1.3, -0.18 * (i + 1) + 0.0912 + 0.09, 4.68 + 0.25 * i + 0.225), V.call(2.3, 0.004, 0.035))
			for s in [0.2, 2.45]: p.tubo("metal_verde", [V.call(s, 0.9, 4.7), V.call(s, -4.45, 12.2)], 0.025); 
			for i in 8: p.cil("metal_verde", V.call(2.45, -0.7 * i - 0.1, 4.8 + i * 0.98), V.call(2.45, -0.7 * i + 0.86, 4.8 + i * 0.98), 0.014)
			p.tubo("metal_verde", [V.call(2.45, 0.95, 4.65), V.call(3.86, 0.95, 4.65)], 0.025); p.tubo("metal_verde", [V.call(2.45, 0.5, 4.65), V.call(3.86, 0.5, 4.65)], 0.018); p.tubo("metal_verde", [V.call(2.45, 0.0, 4.65), V.call(2.45, 0.95, 4.65)], 0.025)
		# --- tecnica
		"tubos":
			var l: float = f.call(1) * 0.5 - 0.15; p.cil("metal_verde", V.call(-l, 0, 0), V.call(l, 0, 0), 0.085, 0.085, 10).cil("oxido", V.call(-l, 0.18, 0.02), V.call(l, 0.18, 0.02), 0.05, 0.05, 8).cil("metal_gris", V.call(-l, -0.15, 0.0), V.call(l, -0.15, 0.0), 0.03, 0.03, 6); var q := -l + 0.8
			while q < l: p.cil("oxido", V.call(q, 0, 0), V.call(q + 0.06, 0, 0), 0.115, 0.115, 10).caja("negro", V.call(q + 0.03, 0.03, -0.1), V.call(0.03, 0.5, 0.12)); q += 2.35
			p.cil("metal_verde", V.call(-l * 0.4, -0.08, 0.0), V.call(-l * 0.4, -0.45, 0.0), 0.05).cil("rojo", V.call(-l * 0.4 - 0.0, -0.3, 0.05), V.call(-l * 0.4, -0.3, 0.09), 0.09, 0.09, 12)
		"generador":
			p.caja("hormigon", V.call(0, 0.1, 0), V.call(2.7, 0.2, 1.5)); p.cil("metal_verde", V.call(-1.15, 0.78, 0), V.call(0.15, 0.78, 0), 0.52, 0.52, 22); for i in 6: p.cil("oxido", V.call(-1.05 + i * 0.21, 0.78, 0), V.call(-1.0 + i * 0.21, 0.78, 0), 0.545, 0.545, 22)
			p.caja("metal_verde", V.call(0.68, 0.75, 0), V.call(1.0, 1.1, 0.86)); for i in 4: p.cil("oxido", V.call(0.32 + i * 0.24, 1.3, 0), V.call(0.32 + i * 0.24, 1.46, 0), 0.09, 0.08, 10)
			p.tubo("oxido", [V.call(0.7, 1.4, 0.3), V.call(0.7, 2.6, 0.3), V.call(0.7, 4.1, 0.3)], 0.09); p.cil("negro", V.call(-1.32, 0.78, 0), V.call(-1.15, 0.78, 0), 0.26, 0.40, 16); p.caja("metal_gris", V.call(-0.5, 1.45, 0.0), V.call(0.5, 0.32, 0.36)); for i in 3: p.cil("blancop", V.call(-0.64 + i * 0.14, 1.47, 0.18), V.call(-0.64 + i * 0.14, 1.47, 0.19), 0.05, 0.05, 12)
		"agua": p.quad("agua", V.call(-6.86, 0, -6.26), V.call(6.86, 0, -6.26), V.call(6.86, 0, 6.26), V.call(-6.86, 0, 6.26), Vector3.UP)
		"pasarela": p.caja("suelo_horm", V.call(0, 0.09, 0.6), V.call(2.4, 0.18, 1.8)); 
		"tanque": p.cil("oxido", V.call(0, 0, 0), V.call(0, 2.9, 0), 1.25, 1.25, 26).cil("oxido", V.call(0, 2.9, 0), V.call(0, 3.15, 0), 1.25, 0.6, 26); for i in 4: p.cil("metal_gris", V.call(0, 0.4 + i * 0.75, 0), V.call(0, 0.46 + i * 0.75, 0), 1.28, 1.28, 26)
			
		"monitor":
			p.caja("plastico", V.call(0, 0, -0.02), V.call(0.62, 0.46, 0.34)); p.caja("negro", V.call(-0.05, 0.01, 0.151), V.call(0.48, 0.40, 0.006)); p.quad("negro", V.call(-0.26, 0.18, 0.156), V.call(0.16, 0.18, 0.156), V.call(0.16, -0.16, 0.156), V.call(-0.26, -0.16, 0.156), Vector3.BACK, [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]); for i in 2: p.cil("negro", V.call(0.25, 0.1 - i * 0.1, 0.15), V.call(0.25, 0.1 - i * 0.1, 0.17), 0.025)
		# --- exterior
		"columpio":
			for x in [-1.7, 1.7]: for s in [-1, 1]: p.tubo("oxido", [V.call(x, 0, 0.95 * s), V.call(x, 2.4, 0)], 0.035)
			p.tubo("oxido", [V.call(-1.8, 2.4, 0), V.call(1.8, 2.4, 0)], 0.04)
		"columpio_a": for s in [-1, 1]: p.tubo("negro", [V.call(0.22 * s, 0, 0), V.call(0.22 * s, -1.9, 0)], 0.008, 5)
			
		"arenero": p.caja("arena", V.call(0, 0.09, 0), V.call(2.6, 0.18, 2.6)); for s in [-1, 1]: p.caja("tablas", V.call(1.35 * s, 0.14, 0), V.call(0.1, 0.28, 2.8)); p.caja("tablas", V.call(0, 0.14, 1.35 * s), V.call(2.8, 0.28, 0.1))
			
		"cartel_ent": for x in [-0.9, 0.9]: p.caja("tablas", V.call(x, 1.0, -0.06), V.call(0.12, 2.1, 0.12))
			
		"contenedor": p.caja("metal_verde", V.call(0, 0.62, 0), V.call(1.8, 1.0, 1.0)); p.caja("metal_gris", V.call(0, 1.16, -0.05), V.call(1.86, 0.06, 1.1), Basis(Vector3.RIGHT, 0.1))
		"pilares_verja": for x in [-1.85, 1.85]: p.caja("ladrillo", V.call(x, 1.55, 0), V.call(0.6, 3.1, 0.6)); p.caja("hormigon", V.call(x, 3.16, 0), V.call(0.76, 0.12, 0.76))
			
		"torre_luz": p.caja("hormigon", V.call(0, 3.0, 0), V.call(11, 6.0, 5)); for i in 4: p.caja("cristal_negro", V.call(-4 + i * 2.6, 4.2, 2.51), V.call(1.3, 1.3, 0.03))
			
		"ventana_enc": p.quad("luz_ext", V.call(-0.6, 0.6, 0), V.call(0.6, 0.6, 0), V.call(0.6, -0.6, 0), V.call(-0.6, -0.6, 0), Vector3.BACK)
		# --- objetos
		"llave": p.cil("laton", V.call(0, 0.006, 0), V.call(0, 0.006, 0.07), 0.005, 0.005, 6); p.caja("laton", V.call(0.009, 0.006, 0.062), V.call(0.016, 0.004, 0.012)); p.caja("laton", V.call(0.008, 0.006, 0.045), V.call(0.012, 0.004, 0.008)); p.cil("laton", V.call(0, 0.003, -0.012), V.call(0, 0.009, -0.012), 0.017, 0.017, 12); p.caja({"rojo": "rojo", "verde": "verde", "blanco": "blancop", "negro": "negro"}[a[1]], V.call(0.012, 0.005, -0.06), V.call(0.034, 0.006, 0.06), Basis(Vector3.UP, 0.3))
		"fusible": p.cil("blancop", V.call(-0.05, 0.028, 0), V.call(0.05, 0.028, 0), 0.026, 0.026, 14).cil("laton", V.call(-0.075, 0.028, 0), V.call(-0.05, 0.028, 0), 0.029, 0.029, 14).cil("laton", V.call(0.05, 0.028, 0), V.call(0.075, 0.028, 0), 0.029, 0.029, 14)
		"tablero": p.caja("madera", V.call(0, 0, 0.01), V.call(0.62, 0.42, 0.02)); for i in 12: p.cil("laton", V.call(-0.24 + (i % 6) * 0.096, 0.08 - (i / 6) * 0.17, 0.02), V.call(-0.24 + (i % 6) * 0.096, 0.09 - (i / 6) * 0.17, 0.045), 0.004, 0.004, 5)
			
		_: return null
	return p.malla()

static func _tranf(m: Mesh, t: Transform3D) -> ArrayMesh:
	var n := ArrayMesh.new()
	for i in m.get_surface_count(): var st := SurfaceTool.new(); st.append_from(m, i, t); st.commit(n); n.surface_set_name(i, (m as ArrayMesh).surface_get_name(i))
	return n
