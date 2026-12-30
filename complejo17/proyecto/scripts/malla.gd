class_name MallaP
## Acumulador de geometria sencilla por material. Las UV salen en metros.
var s := {}

func _b(m: String) -> Dictionary:
	if not s.has(m): s[m] = {"v": PackedVector3Array(), "n": PackedVector3Array(), "u": PackedVector2Array(), "t": PackedFloat32Array(), "i": PackedInt32Array(), "u2": PackedVector2Array()}
	return s[m]

func quad(m: String, a: Vector3, b: Vector3, c: Vector3, d: Vector3, n: Vector3, uv: Array = [], u2 := 0.0) -> void:
	var q := _b(m); var k: int = q.v.size(); var tg := (b - a).normalized()
	if uv.is_empty():
		var bt := n.cross(tg); uv = []
		for p in [a, b, c, d]: uv.append(Vector2(p.dot(tg), p.dot(bt) * (1.0 if bt.y <= 0.0 else -1.0)))
	for p in [a, b, c, d]: q.v.append(p); q.n.append(n); q.t.append_array([tg.x, tg.y, tg.z, 1.0]); q.u2.append(Vector2(u2, 0))
	for w in uv: q.u.append(w)
	if (b - a).cross(c - a).dot(n) < 0: q.i.append_array([k, k + 1, k + 2, k, k + 2, k + 3])
	else: q.i.append_array([k, k + 2, k + 1, k, k + 3, k + 2])

func caja(m: String, c: Vector3, t: Vector3, b := Basis(), sin_base := false) -> MallaP:
	var h := t * 0.5
	for e in [[Vector3.RIGHT, Vector3.BACK, Vector3.UP], [Vector3.LEFT, Vector3.FORWARD, Vector3.UP], [Vector3.UP, Vector3.RIGHT, Vector3.BACK], [Vector3.DOWN, Vector3.RIGHT, Vector3.FORWARD], [Vector3.BACK, Vector3.LEFT, Vector3.UP], [Vector3.FORWARD, Vector3.RIGHT, Vector3.UP]]:
		if sin_base and e[0] == Vector3.DOWN: continue
		var n: Vector3 = e[0]; var u: Vector3 = e[1]; var v: Vector3 = e[2]
		var o := n * h.dot(n.abs()); var hu := u * h.dot(u.abs()); var hv := v * h.dot(v.abs()); var du := h.dot(u.abs()) * 2; var dv := h.dot(v.abs()) * 2
		var sx := c.x * 0.37 + c.z * 0.21 # desfase para no repetir la veta
		quad(m, c + b * (o - hu + hv), c + b * (o + hu + hv), c + b * (o + hu - hv), c + b * (o - hu - hv), b * n, [Vector2(sx, 0), Vector2(sx + du, 0), Vector2(sx + du, dv), Vector2(sx, dv)])
	return self

func cil(m: String, a: Vector3, b: Vector3, r: float, r2 := -1.0, seg := 10, tapas := true) -> MallaP:
	if r2 < 0: r2 = r
	var ax := (b - a).normalized(); var p := ax.cross(Vector3.RIGHT if absf(ax.x) < 0.8 else Vector3.UP).normalized(); var q := ax.cross(p); var l := a.distance_to(b)
	var d := _b(m); var k: int = d.v.size()
	for i in seg + 1:
		var t := TAU * i / seg; var n := p * cos(t) + q * sin(t); var tg := -p * sin(t) + q * cos(t)
		d.v.append(a + n * r); d.v.append(b + n * r2)
		for j in 2: d.n.append(n); d.t.append_array([tg.x, tg.y, tg.z, 1.0]); d.u2.append(Vector2.ZERO)
		d.u.append(Vector2(t * maxf(r, 0.05), 0)); d.u.append(Vector2(t * maxf(r, 0.05), l))
	for i in seg: var o := k + i * 2; d.i.append_array([o, o + 1, o + 2, o + 2, o + 1, o + 3])
	if tapas:
		for e in [[a, -ax, r], [b, ax, r2]]:
			if e[2] < 0.002: continue
			k = d.v.size(); d.v.append(e[0]); d.n.append(e[1]); d.t.append_array([p.x, p.y, p.z, 1.0]); d.u.append(Vector2.ZERO); d.u2.append(Vector2.ZERO)
			for i in seg + 1: var t := TAU * i / seg; var n: Vector3 = p * cos(t) + q * sin(t); d.v.append(e[0] + n * e[2]); d.n.append(e[1]); d.t.append_array([p.x, p.y, p.z, 1.0]); d.u.append(Vector2(cos(t), sin(t)) * e[2]); d.u2.append(Vector2.ZERO)
			for i in seg:
				if (e[1] as Vector3).dot(ax) > 0: d.i.append_array([k, k + 2 + i, k + 1 + i])
				else: d.i.append_array([k, k + 1 + i, k + 2 + i])
	return self

func tubo(m: String, pts: Array, r: float, seg := 8) -> MallaP:
	for i in pts.size() - 1: cil(m, pts[i], pts[i + 1], r, r, seg, i == 0 or i == pts.size() - 2)
	return self

func esfera(m: String, c: Vector3, r: Vector3, seg := 12) -> MallaP:
	var d := _b(m); var k: int = d.v.size(); var an := seg / 2
	for j in an + 1:
		for i in seg + 1:
			var f := PI * j / an; var t := TAU * i / seg; var n := Vector3(sin(f) * cos(t), cos(f), sin(f) * sin(t))
			d.v.append(c + n * r); d.n.append((n / r).normalized()); d.t.append_array([-sin(t), 0, cos(t), 1.0]); d.u.append(Vector2(float(i) / seg, float(j) / an)); d.u2.append(Vector2.ZERO)
	for j in an:
		for i in seg: var a := k + j * (seg + 1) + i; var b := a + seg + 1; d.i.append_array([a, b, a + 1, b, b + 1, a + 1])
	return self

func malla() -> ArrayMesh:
	var am := ArrayMesh.new()
	for m in s:
		var q: Dictionary = s[m]; var a := []; a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = q.v; a[Mesh.ARRAY_NORMAL] = q.n; a[Mesh.ARRAY_TEX_UV] = q.u; a[Mesh.ARRAY_TANGENT] = q.t; a[Mesh.ARRAY_INDEX] = q.i
		if m in ["rama", "hierba"]: a[Mesh.ARRAY_TEX_UV2] = q.u2
		am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a); am.surface_set_name(am.get_surface_count() - 1, m)
	return am
