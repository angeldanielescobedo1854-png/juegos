class_name Constructor
## Convierte Plano en geometria: envolventes de sala con UV de luz, fachadas, terreno y luminarias.
## Es determinista: el horneador y el juego obtienen exactamente la misma distribucion de luz.
const ATLAS := 2048
const DENS := 9.0
const VOL := Vector3i(256, 6, 192)
const T := Plano.T

var cartas: Array[Dictionary] = []   # {sala, o, u, v, n, w, h, px, py, pw, ph}
var bloques: Array[Dictionary] = []  # por sala: {off, esc, n:Vector2i, at:Vector2i}
var paredes := {}                    # sala -> {N,S,E,W,suelo,techo: indice de carta}

func _init() -> void:
	Plano.preparar(); _cartas(); _empaqueta(); _volumen()

static func interior(s: Dictionary) -> Array: return [s.x0 + T, s.z0 + T, s.x1 - T, s.z1 - T]

func _cartas() -> void:
	for id in Plano.orden:
		if id == "EXT": continue
		var s: Dictionary = Plano.salas[id]; var q := interior(s); var w: float = q[2] - q[0]; var d: float = q[3] - q[1]; var y: float = s.y; var h: float = s.h; var p := {}
		p["N"] = _carta(s.i, Vector3(q[0], y, q[1]), Vector3.RIGHT, Vector3.UP, Vector3.BACK, w, h)
		p["S"] = _carta(s.i, Vector3(q[0], y, q[3]), Vector3.RIGHT, Vector3.UP, Vector3.FORWARD, w, h)
		p["W"] = _carta(s.i, Vector3(q[0], y, q[1]), Vector3.BACK, Vector3.UP, Vector3.RIGHT, d, h)
		p["E"] = _carta(s.i, Vector3(q[2], y, q[1]), Vector3.BACK, Vector3.UP, Vector3.LEFT, d, h)
		p["suelo"] = _carta(s.i, Vector3(q[0], y, q[1]), Vector3.RIGHT, Vector3.BACK, Vector3.UP, w, d)
		p["techo"] = _carta(s.i, Vector3(q[0], y + h, q[1]), Vector3.RIGHT, Vector3.BACK, Vector3.DOWN, w, d)
		paredes[id] = p

func _carta(sala: int, o: Vector3, u: Vector3, v: Vector3, n: Vector3, w: float, h: float) -> int:
	cartas.append({"sala": sala, "o": o, "u": u, "v": v, "n": n, "w": w, "h": h, "pw": int(ceil(w * DENS)) + 1, "ph": int(ceil(h * DENS)) + 1, "px": 0, "py": 0}); return cartas.size() - 1

func _empaqueta() -> void:
	var o := range(cartas.size()); o.sort_custom(func(a, b): return cartas[a].ph > cartas[b].ph if cartas[a].ph != cartas[b].ph else a < b)
	var x := 1; var y := 1; var fila := 0
	for i in o:
		var c := cartas[i]
		if x + c.pw + 2 > ATLAS: x = 1; y += fila + 2; fila = 0
		c.px = x; c.py = y; x += c.pw + 2; fila = maxi(fila, c.ph)
	if y + fila > ATLAS: push_error("atlas lleno: %d" % (y + fila))

func _volumen() -> void:
	var o := []; 
	for id in Plano.orden:
		var s: Dictionary = Plano.salas[id]; var nx := int(ceil((s.x1 - s.x0) / s.celda)); var nz := int(ceil((s.z1 - s.z0) / s.celda)); bloques.append({"n": Vector2i(nx, nz), "at": Vector2i()}); o.append(s.i)
	o.sort_custom(func(a, b): return bloques[a].n.y > bloques[b].n.y if bloques[a].n.y != bloques[b].n.y else a < b)
	var x := 0; var z := 0; var fila := 0
	for i in o:
		var b := bloques[i]
		if x + b.n.x + 2 > VOL.x: x = 0; z += fila; fila = 0
		b.at = Vector2i(x + 1, z + 1); x += b.n.x + 2; fila = maxi(fila, b.n.y + 2)
		var s: Dictionary = Plano.salas[Plano.orden[i]]; var e := Vector3(b.n.x / (s.x1 - s.x0) / VOL.x, 4.0 / s.h / VOL.y, b.n.y / (s.z1 - s.z0) / VOL.z)
		b.esc = e; b.off = Vector3(float(b.at.x) / VOL.x, 1.0 / VOL.y, float(b.at.y) / VOL.z) - Vector3(s.x0, s.y, s.z0) * e
	if z + fila > VOL.z: push_error("volumen lleno: %d" % (z + fila))

func uv2(ci: int, p: Vector3) -> Vector2:
	var c := cartas[ci]; var d: Vector3 = p - c.o; var a := clampf(d.dot(c.u) / c.w, 0, 1); var b := clampf(d.dot(c.v) / c.h, 0, 1)
	return Vector2(c.px + 0.5 + a * (c.pw - 1), c.py + 0.5 + b * (c.ph - 1)) / ATLAS

# --- envolvente ------------------------------------------------------------
class Sup:
	var v := PackedVector3Array(); var n := PackedVector3Array(); var u := PackedVector2Array(); var u2 := PackedVector2Array(); var t := PackedFloat32Array(); var c := PackedColorArray(); var i := PackedInt32Array()
	func quad(P: Array, nn: Vector3, U: Array, U2: Array, tg: Vector3, w: float, col: Color) -> void:
		var k := v.size()
		for j in 4: v.append(P[j]); n.append(nn); u.append(U[j]); u2.append(U2[j]); t.append_array([tg.x, tg.y, tg.z, w]); c.append(col)
		if (P[1] - P[0]).cross(P[2] - P[0]).dot(nn) < 0: i.append_array([k, k + 1, k + 2, k, k + 2, k + 3])
		else: i.append_array([k, k + 2, k + 1, k, k + 3, k + 2])
	func arrays() -> Array:
		var a := []; a.resize(Mesh.ARRAY_MAX); a[Mesh.ARRAY_VERTEX] = v; a[Mesh.ARRAY_NORMAL] = n; a[Mesh.ARRAY_TEX_UV] = u; a[Mesh.ARRAY_TEX_UV2] = u2; a[Mesh.ARRAY_TANGENT] = t; a[Mesh.ARRAY_COLOR] = c; a[Mesh.ARRAY_INDEX] = i; return a

## huecos de una pared: [{p0,p1,y0,y1}] a lo largo del eje, en coordenadas de mundo
func _huecos_de(id: String, lado: String) -> Array:
	var s: Dictionary = Plano.salas[id]; var r := []
	for h in Plano.huecos:
		if h.a != id and h.b != id: continue
		var ok := false
		match lado:
			"N": ok = h.eje == "z" and is_equal_approx(h.en, s.z0)
			"S": ok = h.eje == "z" and is_equal_approx(h.en, s.z1)
			"W": ok = h.eje == "x" and is_equal_approx(h.en, s.x0)
			"E": ok = h.eje == "x" and is_equal_approx(h.en, s.x1)
		if ok: r.append({"p0": h.pos - h.w * 0.5, "p1": h.pos + h.w * 0.5, "y0": h.y + h.alf, "y1": h.y + h.alf + h.h, "h": h})
	r.sort_custom(func(a, b): return a.p0 < b.p0 if not is_equal_approx(a.p0, b.p0) else a.y0 < b.y0); return r

func sala(id: String) -> Dictionary:
	var s: Dictionary = Plano.salas[id]; var q := interior(s); var pa := Sup.new(); var su := Sup.new(); var te := Sup.new(); var col := Color(s.i / 255.0, 0, 0); var pc: Dictionary = paredes[id]; var y0: float = s.y; var y1: float = s.y + s.h
	for lado in ["N", "S", "W", "E"]:
		var ci: int = pc[lado]; var c := cartas[ci]; var hz: bool = lado in ["N", "S"]; var fijo: float = {"N": q[1], "S": q[3], "W": q[0], "E": q[2]}[lado]; var a0: float = q[0] if hz else q[1]; var a1: float = q[2] if hz else q[3]
		var P := func(a: float, y: float) -> Vector3: return Vector3(a, y, fijo) if hz else Vector3(fijo, y, a)
		var tg: Vector3 = c.u; var w := signf(c.n.cross(tg).dot(Vector3.UP))
		var pieza := func(a: float, b: float, ya: float, yb: float) -> void:
			if b - a < 0.002 or yb - ya < 0.002: return
			var pp := [P.call(a, yb), P.call(b, yb), P.call(b, ya), P.call(a, ya)]; var U := []; var U2 := []
			for p in pp: U.append(Vector2((p.x if hz else p.z), -(p.y - y0))); U2.append(uv2(ci, p))
			pa.quad(pp, c.n, U, U2, tg, w, col)
		var x := a0
		var hs := _huecos_de(id, lado)
		for i in hs.size(): # puede haber huecos apilados en la misma vertical (el ascensor)
			var h: Dictionary = hs[i]
			if i == 0 or not is_equal_approx(hs[i - 1].p0, h.p0): pieza.call(x, h.p0, y0, y1); pieza.call(h.p0, h.p1, y0, h.y0)
			pieza.call(h.p0, h.p1, h.y1, hs[i + 1].y0 if i + 1 < hs.size() and is_equal_approx(hs[i + 1].p0, h.p0) else y1); x = h.p1
			if h.h.a == id: # jambas, dintel y umbral los pone la sala A
				var prof: float = T * 2; var sg: float = -1.0 if lado in ["N", "W"] else 1.0; var f2: float = fijo + prof * sg
				var Q := func(a: float, y: float, f: float) -> Vector3: return Vector3(a, y, f) if hz else Vector3(f, y, a)
				for e in [[h.p0, 1.0], [h.p1, -1.0]]:
					var pp := [Q.call(e[0], h.y1, fijo), Q.call(e[0], h.y1, f2), Q.call(e[0], h.y0, f2), Q.call(e[0], h.y0, fijo)]; var nn: Vector3 = (Vector3.RIGHT if hz else Vector3.BACK) * e[1]; var lm := uv2(ci, P.call(e[0] - e[1] * 0.12, clampf(h.y0 + 1.0, y0, y1)))
					var tt: Vector3 = (pp[1] - pp[0]).normalized(); pa.quad(pp, nn, [Vector2(0, y0 - h.y1), Vector2(prof, y0 - h.y1), Vector2(prof, y0 - h.y0), Vector2(0, y0 - h.y0)], [lm, lm, lm, lm], tt, signf(nn.cross(tt).y), col)
				var pd := [Q.call(h.p0, h.y1, fijo), Q.call(h.p1, h.y1, fijo), Q.call(h.p1, h.y1, f2), Q.call(h.p0, h.y1, f2)]; var ld := uv2(ci, P.call((h.p0 + h.p1) * 0.5, h.y1 + 0.1)); pa.quad(pd, Vector3.DOWN, [Vector2(h.p0, -2), Vector2(h.p1, -2), Vector2(h.p1, -2.2), Vector2(h.p0, -2.2)], [ld, ld, ld, ld], tg, 1, col)
				var pu := [Q.call(h.p0, h.y0, fijo), Q.call(h.p1, h.y0, fijo), Q.call(h.p1, h.y0, f2), Q.call(h.p0, h.y0, f2)]
				if h.h.alf > 0: var lu := uv2(ci, P.call((h.p0 + h.p1) * 0.5, h.y0 - 0.1)); pa.quad(pu, Vector3.UP, [Vector2(h.p0, -2), Vector2(h.p1, -2), Vector2(h.p1, -2.2), Vector2(h.p0, -2.2)], [lu, lu, lu, lu], tg, 1, col)
				if h.h.alf <= 0: var cs: int = pc["suelo"]; var U := []; var U2 := []; _uvs(pu, cs, U, U2); su.quad(pu, Vector3.UP, U, U2, Vector3.RIGHT, -1, col)
		pieza.call(x, a1, y0, y1)
	for e in [[su, "suelo", y0, Vector3.UP], [te, "techo", y1, Vector3.DOWN]]:
		var pp := [Vector3(q[0], e[2], q[1]), Vector3(q[2], e[2], q[1]), Vector3(q[2], e[2], q[3]), Vector3(q[0], e[2], q[3])]; var U := []; var U2 := []; _uvs(pp, pc[e[1]], U, U2); e[0].quad(pp, e[3], U, U2, Vector3.RIGHT, -1.0 if e[3] == Vector3.UP else 1.0, col)
	return {"pared": pa, "suelo": su, "techo": te}

func _uvs(pp: Array, ci: int, U: Array, U2: Array) -> void:
	for p in pp: U.append(Vector2(p.x, p.z)); U2.append(uv2(ci, p))

func malla_sala(id: String) -> ArrayMesh:
	var d := sala(id); var s: Dictionary = Plano.salas[id]; var m := ArrayMesh.new()
	for k in ["pared", "suelo", "techo"]: m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, d[k].arrays()); m.surface_set_material(m.get_surface_count() - 1, Materiales.superficie(k, s[k]))
	return m

# --- exterior --------------------------------------------------------------
## fachadas: contorno de la union de plantas sobre rasante
static func fachada() -> MallaP:
	var R := []; var xs := []; var zs := []
	for id in Plano.orden:
		var s: Dictionary = Plano.salas[id]
		if id == "EXT" or (s.y < -1 and id not in ["D8", "ELV"]): continue
		var r := [s.x0 - T, s.z0 - T, s.x1 + T, s.z1 + T, maxf(s.y + s.h + 0.45, 3.2), id]; R.append(r); xs.append_array([r[0], r[2]]); zs.append_array([r[1], r[3]])
	# macizos sin sala (habitacion 3) para que no se vea un agujero en la planta
	R.append([-14 - T, -15 - T, -9 + T, -10 + T, 3.2, ""]); xs.append_array([-14 - T, -9 + T]); zs.append_array([-15 - T, -10 + T])
	xs.sort(); zs.sort(); var X := [xs[0]]; var Z := [zs[0]]
	for v in xs: if v - X[-1] > 0.001: X.append(v)
	for v in zs: if v - Z[-1] > 0.001: Z.append(v)
	var alt := func(i: int, j: int) -> float:
		if i < 0 or j < 0 or i >= X.size() - 1 or j >= Z.size() - 1: return 0.0
		var cx: float = (X[i] + X[i + 1]) * 0.5; var cz: float = (Z[j] + Z[j + 1]) * 0.5; var h := 0.0
		for r in R: if cx > r[0] and cx < r[2] and cz > r[1] and cz < r[3]: h = maxf(h, r[4])
		return h
	var p := MallaP.new(); var H := []
	for h in Plano.huecos:
		if h.b == "EXT": H.append(h)
	for i in X.size() - 1:
		for j in Z.size() - 1:
			var a: float = alt.call(i, j)
			if a <= 0: continue
			p.quad("hormigon", Vector3(X[i], a, Z[j]), Vector3(X[i + 1], a, Z[j]), Vector3(X[i + 1], a, Z[j + 1]), Vector3(X[i], a, Z[j + 1]), Vector3.UP)
			for e in [[-1, 0, "x", X[i], Vector3.LEFT], [1, 0, "x", X[i + 1], Vector3.RIGHT], [0, -1, "z", Z[j], Vector3.FORWARD], [0, 1, "z", Z[j + 1], Vector3.BACK]]:
				var b: float = alt.call(i + e[0], j + e[1])
				if b >= a: continue
				var a0: float = Z[j] if e[2] == "x" else X[i]; var a1: float = Z[j + 1] if e[2] == "x" else X[i + 1]; _cara(p, e[2], e[3], a0, a1, b, a, e[4], H)
	return p

static func _cara(p: MallaP, eje: String, f: float, a0: float, a1: float, y0: float, y1: float, n: Vector3, H: Array) -> void:
	var P := func(a: float, y: float) -> Vector3: return Vector3(f, y, a) if eje == "x" else Vector3(a, y, f)
	var pz := func(a: float, b: float, ya: float, yb: float) -> void:
		if b - a < 0.002 or yb - ya < 0.002: return
		if yb > y1 - 0.01 and yb - ya > 0.35: p.quad("hormigon", P.call(a, yb), P.call(b, yb), P.call(b, yb - 0.25), P.call(a, yb - 0.25), n); yb -= 0.25
		p.quad("ladrillo_pared", P.call(a, yb), P.call(b, yb), P.call(b, ya), P.call(a, ya), n, [Vector2(a, -yb), Vector2(b, -yb), Vector2(b, -ya), Vector2(a, -ya)])
	var hs := []
	for h in H:
		if h.eje == eje and absf(h.en - f) < 0.2 and h.pos + h.w * 0.5 > a0 and h.pos - h.w * 0.5 < a1: hs.append(h)
	hs.sort_custom(func(a, b): return a.pos < b.pos); var x := a0
	for h in hs:
		var h0 := maxf(h.pos - h.w * 0.5, a0); var h1 := minf(h.pos + h.w * 0.5, a1); pz.call(x, h0, y0, y1); pz.call(h0, h1, y0, h.alf); pz.call(h0, h1, h.alf + h.h, y1); x = h1
	pz.call(x, a1, y0, y1)

static func camino(x: float, z: float) -> float: # 1 = asfalto
	var d := absf(x - sin(z * 0.11) * 0.5) - 2.9; var e := maxf(absf(x + 13) - 9.5, absf(z - 28) - 7.0); var g := maxf(absf(z - 28) - 2.6, maxf(-x - 5, x - 1)); var c := maxf(absf(x - 0) - 6.5, absf(z - 14) - 2.6)
	var m := minf(minf(d if z > 12 else 9.0, e), minf(g, c)); return clampf(0.5 - m * 0.9 + sin(x * 2.1 + z) * 0.12 + sin(z * 1.7 - x * 0.6) * 0.12, 0, 1)

static func altura(x: float, z: float) -> float:
	var fuera := maxf(maxf(-x - 47, x - 41), maxf(z - 56, -z - 27)); var a := clampf(fuera / 14.0, 0, 1); return a * a * (5.0 + 3.0 * sin(x * 0.11) * cos(z * 0.13)) + (0.035 * sin(x * 0.9) * sin(z * 0.8) - 0.03 if z > 12.6 or x < -34.4 else -0.03)

static func suelo_ext() -> Array:
	var s := []
	for tipo in ["bosque", "asfalto"]:
		var m := MallaP.new(); var paso := 2.0 if tipo == "bosque" else 0.8
		var x0 := -70.0; var x1 := 66.0; var z0 := -46.0; var z1 := 74.0
		if tipo == "asfalto": x0 = -23.6; x1 = 8.0; z0 = 12.0; z1 = 62.4
		var nx := int((x1 - x0) / paso); var nz := int((z1 - z0) / paso)
		for i in nx: for j in nz:
			var q := []; var ok: bool = tipo == "bosque"
			for e in [[0, 0], [1, 0], [1, 1], [0, 1]]:
				var x: float = x0 + (i + e[0]) * paso; var z: float = z0 + (j + e[1]) * paso; q.append(Vector3(x, altura(x, z) + (0.0 if tipo == "bosque" else (0.012 if camino(x, z) > 0.45 else -0.06)), z)); if tipo == "asfalto" and camino(x, z) > 0.45: ok = true
			if not ok: continue
			if tipo == "bosque" and _dentro((q[0] + q[2]) * 0.5): continue
			var n: Vector3 = (q[3] - q[0]).cross(q[1] - q[0]).normalized(); m.quad(tipo, q[0], q[1], q[2], q[3], n, [Vector2(q[0].x, q[0].z), Vector2(q[1].x, q[1].z), Vector2(q[2].x, q[2].z), Vector2(q[3].x, q[3].z)])
		s.append(m)
	return s

static func _dentro(p: Vector3) -> bool:
	for id in Plano.orden:
		var s: Dictionary = Plano.salas[id]
		var g := 1.2 if s.y > -1 else -1.6
		if id != "EXT" and (s.y > -1 or id in ["D8", "ELV"]) and p.x > s.x0 + g and p.x < s.x1 - g and p.z > s.z0 + g and p.z < s.z1 - g: return true
	return false

# --- luminarias ------------------------------------------------------------
## emisores para el horneador: {t, p, u, v, n, i, g, sala}
static func emisores() -> Array:
	var r := []
	for id in Plano.orden:
		var s: Dictionary = Plano.salas[id]
		for l in s.luces:
			if l.t.ends_with("_x") or l.get("muerta", false): continue
			var y: float = s.y + (l.y if l.y >= 0 else s.h); var p := Vector3(s.x0 + l.x, y, s.z0 + l.z); var b := Basis(Vector3.UP, deg_to_rad(l.rot)); var e := {"sala": s.i, "g": l.g, "i": l.i, "t": 1, "p": p, "u": Vector3.ZERO, "v": Vector3.ZERO, "n": Vector3.DOWN}
			match l.t:
				"tubo": e.t = 0; e.p.y -= 0.12; e.u = b * Vector3(0.62, 0, 0); e.v = b * Vector3(0, 0, 0.06); e.i *= 26.0
				"plafon": e.t = 0; e.p.y -= 0.14; e.u = Vector3(0.16, 0, 0); e.v = Vector3(0, 0, 0.16); e.i *= 24.0
				"bombilla": e.p.y -= 0.52; e.i *= 1.7
				"jaula": e.p.y -= 0.16; e.i *= 1.9
				"aplique", "aplique_ext": e.t = 5; e.n = b * Vector3.BACK; e.p += e.n * 0.16; e.i *= 1.5
				"flexo_luz", "lampara_suelo": e.i *= 1.2; e.p.y += 0.09 if l.t == "lampara_suelo" else 0.0
				"salida": e.t = 0; e.n = b * Vector3.BACK; e.p += e.n * 0.1; e.u = b * Vector3(0.3, 0, 0); e.v = Vector3(0, 0.1, 0); e.i *= 14.0
				"tv_luz", "cristal_luz", "negatoscopio": e.t = 0; e.n = b * (Vector3.BACK if l.t == "negatoscopio" else (Vector3.LEFT if l.t == "tv_luz" and id == "BS" or l.t == "cristal_luz" else Vector3.BACK)); var lat := Vector3.UP.cross(e.n); e.u = lat * (0.6 if l.t == "negatoscopio" else 0.3); e.v = Vector3(0, 0.22, 0); e.i *= 5.0
				"foco": e.t = 4; e.p.y -= 0.22; e.i *= 22.0
				"farola", "farola_x": e.p += b * Vector3(0, 0, 0.1)
				"luna": e.t = 3; e.i = 0.5
			r.append(e)
	for h in Plano.huecos:
		if h.b != "EXT" or h.tipo not in ["ventana", "doble"] : continue
		var s: Dictionary = Plano.salas[h.a]; var hz: bool = h.eje == "z"; var dentro := Vector3(0, 0, 1 if h.en < (s.z0 + s.z1) * 0.5 else -1) if hz else Vector3(1 if h.en < (s.x0 + s.x1) * 0.5 else -1, 0, 0); var c := Vector3(h.pos, s.y + h.alf + h.h * 0.5, h.en) if hz else Vector3(h.en, s.y + h.alf + h.h * 0.5, h.pos)
		if h.tipo == "doble": c.y = s.y + 1.75; r.append({"sala": s.i, "g": 1, "i": 0.25, "t": 0, "p": c + dentro * 0.13, "u": Vector3(0.7, 0, 0), "v": Vector3(0, 0.3, 0), "n": dentro}); continue
		r.append({"sala": s.i, "g": 1, "i": 0.42, "t": 0, "p": c + dentro * 0.13, "u": (Vector3.RIGHT if hz else Vector3.BACK) * h.w * 0.5, "v": Vector3(0, h.h * 0.5, 0), "n": dentro})
		r.append({"sala": s.i, "g": 1, "i": 1.5, "t": 2, "p": c, "u": (Vector3.RIGHT if hz else Vector3.BACK) * h.w * 0.5, "v": Vector3(0, h.h * 0.5, 0), "n": dentro})
	return r

static func modelo_luz(l: Dictionary) -> String:
	match l.t:
		"tubo": return "tubo:%d" % l.g
		"tubo_x", "negatoscopio", "lampara_suelo", "salida": return l.t
		"bombilla", "jaula", "foco", "plafon": return "%s:%d" % [l.t, l.g]
		"aplique", "aplique_ext": return "aplique"
	return ""
