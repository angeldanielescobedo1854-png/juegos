class_name Plano
## Datos del complejo: salas, huecos, luces, mobiliario y objetos.
## Lo usan tanto el juego como el horneador de luz: la geometria sale siempre de aqui.
## Unidades en metros. +X este, +Z sur. En cada sala, x/z locales desde su esquina noroeste.

static var salas: Dictionary = {}
static var orden: Array[String] = []
static var huecos: Array[Dictionary] = []
static var muebles: Array[Dictionary] = []
static var objetos: Array[Dictionary] = []
static var _hecho := false

const T := 0.12 # media pared

static func preparar() -> void:
	if _hecho: return
	_hecho = true
	_salas(); _huecos()
	_rec(); _dorm(); _recreo(); _medica(); _tecnica(); _restringido(); _exterior()

static func trans(m: Dictionary) -> Transform3D:
	var b := Basis(Vector3.UP, deg_to_rad(m.rot)) * Basis(Vector3.RIGHT, deg_to_rad(m.rx)) * Basis(Vector3.BACK, deg_to_rad(m.rz)); return Transform3D(b.scaled_local(Vector3.ONE * m.esc), m.pos)

# --- ayudantes -------------------------------------------------------------
static func S(id: String, x0: float, z0: float, x1: float, z1: float, y: float, h: float, pared: String, suelo: String, techo: String, o := {}) -> void:
	var d := {"id": id, "x0": x0, "z0": z0, "x1": x1, "z1": z1, "y": y, "h": h, "pared": pared, "suelo": suelo, "techo": techo,
		"zona": id, "sector": id.left(1), "luces": [], "cr": Color(0.86, 0.95, 0.88), "cg": Color(0.42, 0.55, 0.72), "ca": Color(0.012, 0.014, 0.016),
		"pot": 0, "nivel": 1.0, "celda": 0.5, "amb": "sala", "ambv": 0.5, "eco": 0, "paso": "loseta", "fallo": 0.0}
	d.merge(o, true); d["i"] = orden.size(); orden.append(id); salas[id] = d

static func H(id: String, a: String, b: String, eje: String, en: float, pos: float, w: float, h: float, tipo: String, o := {}) -> void:
	var d := {"id": id, "a": a, "b": b, "eje": eje, "en": en, "pos": pos, "w": w, "h": h, "alf": 0.0, "tipo": tipo, "llave": "", "y": salas[a].y}
	d.merge(o, true); huecos.append(d)

static func M(sala: String, modelo: String, x: float, z: float, rot := 0.0, o := {}) -> void:
	var s: Dictionary = salas[sala]; var d := {"sala": sala, "m": modelo, "pos": Vector3(s.x0 + x, s.y + o.get("y", 0.0), s.z0 + z), "rot": rot, "esc": o.get("esc", 1.0), "col": o.get("col", true), "id": o.get("id", ""), "mov": o.get("mov", false), "rx": o.get("rx", 0.0), "rz": o.get("rz", 0.0)}
	muebles.append(d)

## sobre la pared: lado N/S/E/W, a = metros a lo largo desde la esquina noroeste, y = altura
static func _enpared(sala: String, lado: String, a: float, y: float, sep := 0.012) -> Array:
	var s: Dictionary = salas[sala]; var t := T + sep
	match lado:
		"N": return [Vector3(s.x0 + a, s.y + y, s.z0 + t), 0.0]
		"S": return [Vector3(s.x0 + a, s.y + y, s.z1 - t), 180.0]
		"W": return [Vector3(s.x0 + t, s.y + y, s.z0 + a), 90.0]
	return [Vector3(s.x1 - t, s.y + y, s.z0 + a), -90.0]

static func PM(sala: String, lado: String, a: float, y: float, modelo: String, o := {}) -> void:
	var p := _enpared(sala, lado, a, y, o.get("sep", 0.0))
	muebles.append({"sala": sala, "m": modelo, "pos": p[0], "rot": p[1], "esc": o.get("esc", 1.0), "col": o.get("col", false), "id": o.get("id", ""), "mov": false, "rx": 0.0, "rz": o.get("rz", 0.0)})

## papel, cartel o pintada: w = ancho en metros
static func C(sala: String, lado: String, a: float, y: float, img: String, w: float, o := {}) -> void:
	var p := _enpared(sala, lado, a, y, o.get("sep", 0.006))
	muebles.append({"sala": sala, "m": "papel:" + img, "pos": p[0], "rot": p[1], "esc": w, "col": false, "id": o.get("id", ""), "mov": false, "rx": 0.0, "rz": o.get("rz", 0.0)})

static func L(sala: String, tipo: String, x: float, z: float, rot := 0.0, o := {}) -> void:
	var d := {"t": tipo, "x": x, "z": z, "rot": rot, "g": 0, "i": 1.0, "y": -1.0}; d.merge(o, true); salas[sala].luces.append(d)

## objeto interactivo en coordenadas locales
static func O(id: String, tipo: String, sala: String, x: float, y: float, z: float, rot := 0.0, o := {}) -> void:
	var s: Dictionary = salas[sala]; var d := {"id": id, "tipo": tipo, "sala": sala, "pos": Vector3(s.x0 + x, s.y + y, s.z0 + z), "rot": rot}; d.merge(o, true); objetos.append(d)

static func OP(id: String, tipo: String, sala: String, lado: String, a: float, y: float, o := {}) -> void:
	var p := _enpared(sala, lado, a, y, o.get("sep", 0.008)); var d := {"id": id, "tipo": tipo, "sala": sala, "pos": p[0], "rot": p[1], "pared": true}; d.merge(o, true); objetos.append(d)

# --- salas -----------------------------------------------------------------
static func _salas() -> void:
	var frio := Color(0.74, 0.92, 1.0); var calido := Color(1.0, 0.74, 0.42); var verde := Color(0.80, 1.0, 0.80); var roja := Color(1.0, 0.20, 0.12)
	S("A1", -8, 0, 8, 12, 0, 4.2, "verde_oliva", "damero", "placa", {"cr": verde, "pot": 1, "amb": "viento_int", "ambv": 0.55, "eco": 2})
	S("A2", 8, 6, 14, 12, 0, 3.0, "ocre", "lino2_marron", "placa", {"cr": calido, "pot": 0, "amb": "sala", "nivel": 0.8, "paso": "madera"})
	S("A3", 8, 0, 14, 6, 0, 3.0, "azulejo", "loseta", "yeso_techo", {"cr": verde, "pot": 1, "amb": "sala", "fallo": 0.5, "eco": 1})
	S("A4", -18, 0, -8, 12, 0, 3.4, "crema", "damero", "placa", {"cr": verde, "pot": 1, "amb": "viento_int", "ambv": 0.4, "eco": 1})
	S("A5", -26, 2, -18, 12, 0, 3.0, "azulejo", "loseta", "yeso_techo", {"cr": frio, "pot": 1, "amb": "tuberia", "ambv": 0.35, "eco": 1, "fallo": 0.3})
	S("H1", -1.6, -12, 1.6, 0, 0, 2.9, "verde_oliva", "damero", "placa", {"zona": "HX", "sector": "A", "cr": verde, "amb": "zumbido", "ambv": 0.22, "eco": 1})
	S("HX", -4, -20, 4, -12, 0, 3.2, "verde_oliva", "damero", "placa", {"sector": "A", "cr": verde, "amb": "zumbido", "ambv": 0.25, "eco": 1, "fallo": 0.25})
	S("ELV", 4, -3, 7, 0, -5.4, 8.6, "hormigon", "horm", "horm_techo", {"sector": "A", "amb": "ventilador", "ambv": 0.2})
	S("B0", -34, -17.5, -4, -15, 0, 2.7, "papel70", "moqueta", "yeso_techo", {"cr": calido, "amb": "sala", "ambv": 0.6, "eco": 0, "paso": "moqueta", "fallo": 0.2, "nivel": 0.85})
	S("B1", -9, -15, -4, -10, 0, 2.7, "azul_gris", "madera", "yeso_techo", {"cr": calido, "paso": "madera", "nivel": 0.9})
	S("B2", -9, -22.5, -4, -17.5, 0, 2.7, "papel70", "madera", "yeso_techo", {"cr": calido, "paso": "madera", "pot": 1})
	S("B4", -14, -22.5, -9, -17.5, 0, 2.7, "ocre", "madera", "yeso_techo", {"cr": calido, "paso": "madera", "pot": 9})
	S("BD", -19, -22.5, -14, -17.5, 0, 2.7, "azulejo", "loseta", "yeso_techo", {"cr": frio, "amb": "agua", "ambv": 0.35, "eco": 2, "fallo": 0.6, "pot": 1})
	S("B8", -24, -22.5, -19, -17.5, 0, 2.7, "rosa", "madera", "yeso_techo", {"cr": calido, "paso": "madera", "nivel": 0.7})
	S("BS", -34, -22.5, -24, -17.5, 0, 2.7, "papel70", "madera", "yeso_techo", {"cr": Color(0.62, 0.78, 1.0), "paso": "madera", "amb": "viento_int", "ambv": 0.4, "pot": 1})
	S("B5", -19, -15, -14, -10, 0, 2.7, "azul_gris", "madera", "yeso_techo", {"cr": calido, "paso": "madera", "pot": 1})
	S("B7", -24, -15, -19, -10, 0, 2.7, "ocre", "madera", "yeso_techo", {"cr": calido, "paso": "madera", "pot": 9})
	S("B9", -29, -15, -24, -10, 0, 2.7, "papel70", "madera", "yeso_techo", {"cr": calido, "paso": "madera", "amb": "", "nivel": 1.1})
	S("BL", -34, -15, -29, -10, 0, 2.7, "azulejo", "loseta", "yeso_techo", {"cr": frio, "amb": "tuberia", "ambv": 0.3, "eco": 1, "pot": 1})
	S("C0", -1.6, -36, 1.6, -20, 0, 2.8, "crema", "lino", "yeso_techo", {"cr": Color(1.0, 0.86, 0.58), "amb": "", "eco": 1, "nivel": 0.9, "fallo": 0.12})
	S("C1", -13, -36, -1.6, -29.5, 0, 3.0, "mural", "lino", "placa", {"cr": Color(1.0, 0.86, 0.58), "amb": "viento_int", "ambv": 0.3, "eco": 1, "nivel": 0.85})
	S("C2", -13, -29.5, -1.6, -23.5, 0, 3.0, "mural", "lino", "placa", {"cr": Color(1.0, 0.86, 0.58), "amb": "", "pot": 1})
	S("C3", 1.6, -29.5, 10, -23.5, 0, 2.8, "rosa", "lino", "yeso_techo", {"cr": Color(1.0, 0.7, 0.45), "amb": "", "nivel": 0.6, "paso": "moqueta"})
	S("C5", 1.6, -36, 8, -29.5, 0, 2.8, "mural", "madera", "yeso_techo", {"cr": Color(1.0, 0.8, 0.5), "amb": "", "paso": "madera", "pot": 0})
	S("C4", -9, -50, 9, -36, 0, 5.2, "granate", "madera", "yeso_techo", {"cr": Color(1.0, 0.72, 0.42), "amb": "viento_int", "ambv": 0.35, "eco": 2, "paso": "madera", "pot": 5})
	S("D0", 4, -17.3, 30, -14.7, 0, 2.6, "clinica", "lino2_verde", "placa", {"cr": frio, "pot": 1, "amb": "zumbido", "ambv": 0.4, "eco": 1, "fallo": 0.18})
	S("D1", 6, -20.3, 11, -17.3, 0, 2.5, "gris", "lino2_verde", "placa", {"cr": Color(0.6, 0.8, 1.0), "pot": 9, "amb": "", "cg": Color(0.6, 0.85, 1.0)})
	S("D2", 11, -20.3, 16, -17.3, 0, 2.5, "clinica", "lino2_verde", "placa", {"cr": frio, "pot": 1, "amb": "zumbido", "ambv": 0.3})
	S("D3", 16, -20.3, 21, -17.3, 0, 2.5, "clinica", "lino2_verde", "placa", {"cr": frio, "pot": 1, "fallo": 0.4, "amb": "zumbido", "ambv": 0.3})
	S("D4", 21, -20.3, 30, -17.3, 0, 2.5, "gris", "lino2_verde", "placa", {"cr": Color(1.0, 0.3, 0.2), "pot": 1, "amb": "tv_hum", "ambv": 0.4})
	S("D5", 4, -14.7, 10, -8, 0, 2.7, "clinica", "lino2_verde", "placa", {"cr": frio, "pot": 1, "amb": "sala"})
	S("D6", 10, -14.7, 20, -7, 0, 2.8, "azulejo", "lino2_verde", "placa", {"cr": frio, "pot": 1, "amb": "zumbido", "ambv": 0.3, "eco": 1, "fallo": 0.3})
	S("D7", 20, -14.7, 28, -7, 0, 2.7, "gris", "lino2_marron", "placa", {"cr": Color(1.0, 0.85, 0.6), "pot": 1, "amb": "", "nivel": 0.7})
	S("D8", 30, -19, 34, -4.6, -5.4, 8.1, "hormigon", "horm", "horm_techo", {"cr": frio, "cg": roja, "pot": 2, "amb": "viento_int", "ambv": 0.6, "eco": 2, "paso": "horm"})
	S("E0", 4, -7.2, 30, -4.6, -5.4, 2.6, "hormigon", "horm", "horm_techo", {"cr": Color(1.0, 0.8, 0.5), "cg": roja, "pot": 2, "amb": "tuberia", "ambv": 0.7, "eco": 2, "paso": "horm", "fallo": 0.2})
	S("E1", 12, -20, 26, -7.2, -5.4, 4.2, "ladrillo", "horm", "horm_techo", {"cr": Color(1.0, 0.82, 0.55), "cg": roja, "pot": 2, "amb": "tuberia", "ambv": 0.6, "eco": 2, "paso": "horm"})
	S("E2", 26, -14, 30, -7.2, -5.4, 2.7, "hormigon", "chapa", "horm_techo", {"cr": Color(1.0, 0.8, 0.5), "cg": roja, "pot": 2, "amb": "zumbido", "ambv": 0.5, "eco": 1, "paso": "metal"})
	S("E3", -2, -20, 12, -7.2, -5.4, 4.2, "hormigon", "horm", "horm_techo", {"cr": Color(0.7, 0.95, 0.8), "cg": Color(0.4, 0.75, 0.6), "pot": 2, "amb": "agua", "ambv": 0.8, "eco": 3, "paso": "agua"})
	S("E4", 7.3, -4.6, 10, 0, -5.4, 2.5, "hormigon", "horm", "horm_techo", {"zona": "E0", "cr": Color(1.0, 0.8, 0.5), "cg": roja, "pot": 2, "amb": "tuberia", "ambv": 0.5, "eco": 1, "paso": "horm"})
	S("E5", 1, 0, 10, 6, -5.4, 2.7, "ladrillo", "horm", "horm_techo", {"cr": Color(1.0, 0.8, 0.5), "cg": roja, "pot": 2, "amb": "ventilador", "ambv": 0.45, "eco": 1, "paso": "horm"})
	S("E6", 12, -4.6, 24, 3, -5.4, 2.9, "ladrillo", "horm", "horm_techo", {"cr": Color(1.0, 0.8, 0.5), "cg": Color(1.0, 0.7, 0.4), "pot": 2, "amb": "sala", "ambv": 0.6, "eco": 1, "paso": "horm"})
	S("E7", -26, -7.2, 4, -4.6, -5.4, 2.6, "hormigon", "horm", "horm_techo", {"cr": Color(1.0, 0.8, 0.5), "cg": Color(1.0, 0.7, 0.4), "pot": 0, "amb": "viento_int", "ambv": 0.9, "eco": 3, "paso": "agua"})
	S("F0", 1.6, -23.5, 12, -20.5, 0, 2.8, "crema_f", "lino", "yeso_f", {"cr": Color(1.0, 0.92, 0.72), "pot": 0, "amb": "", "nivel": 1.15, "eco": 1})
	S("F1", 12, -40, 15, -20.5, 0, 2.5, "papel_f", "moqueta", "yeso_f", {"cr": Color(1.0, 0.8, 0.55), "pot": 0, "amb": "musica_b", "ambv": 0.16, "paso": "moqueta"})
	S("F2", 15, -32, 27, -22, 0, 4.2, "verde_f", "damero", "placa_f", {"cr": Color(0.95, 1.0, 0.86), "pot": 0, "amb": "", "nivel": 1.2, "eco": 2})
	S("F3", 15, -40, 21, -32, 0, 2.7, "papel_f", "madera", "yeso_f", {"cr": Color(1.0, 0.76, 0.48), "pot": 0, "amb": "", "paso": "madera"})
	S("F4", 21, -40, 30, -32, 0, 2.7, "gris", "lino2_marron", "horm_techo", {"cr": Color(0.55, 0.75, 1.0), "pot": 0, "amb": "tv_hum", "ambv": 0.7, "fallo": 0.4})
	S("F5", 10, -58, 30, -40, 0, 6.0, "hormigon", "horm", "horm_techo", {"cr": Color(1.0, 0.86, 0.66), "pot": 0, "amb": "sala", "ambv": 0.7, "eco": 3, "paso": "horm"})
	S("G1", 10, 36, 14, 40, 0, 2.6, "ocre", "lino2_marron", "yeso_techo", {"cr": calido, "pot": 0, "amb": "estatica", "ambv": 0.05, "paso": "madera", "nivel": 0.8})
	S("G2", -33, 28, -27, 33, 0, 2.7, "tablas", "horm", "tablas_techo", {"cr": calido, "pot": 9, "amb": "viento_int", "ambv": 0.7, "paso": "horm"})
	S("EXT", -56, -36, 52, 60, 0, 9.0, "", "", "", {"sector": "G", "celda": 1.0, "cr": Color(1.0, 0.72, 0.38), "cg": Color(0.36, 0.47, 0.62), "ca": Color(0.020, 0.026, 0.034), "amb": "viento_ext", "ambv": 0.8, "paso": "tierra", "pot": 0})

static func _huecos() -> void:
	# A
	H("entrada", "A1", "EXT", "z", 12, 0, 2.0, 2.35, "doble")
	H("arco_com", "A1", "A4", "x", -8, 6, 3.2, 2.7, "arco")
	H("cocina", "A4", "A5", "x", -18, 7, 1.0, 2.1, "vaiven")
	H("oficina", "A1", "A2", "x", 8, 9, 0.95, 2.1, "madera", {"llave": "llave_oficina"})
	H("aseos", "A1", "A3", "x", 8, 3, 0.95, 2.1, "madera", {"abre": 0.5})
	H("pasillo", "A1", "H1", "z", 0, 0, 1.9, 2.2, "doble_v")
	H("ascensor0", "A1", "ELV", "z", 0, 5.5, 1.3, 2.15, "ascensor")
	H("arco_hx", "H1", "HX", "z", -12, 0, 2.7, 2.5, "arco")
	for i in 2: H("v_a1_%d" % i, "A1", "EXT", "z", 12, -5.0 + i * 10, 2.8, 1.9, "ventana", {"alf": 0.9})
	for i in 3: H("v_a4_%d" % i, "A4", "EXT", "z", 12, -16.2 + i * 3.2, 1.9, 1.5, "ventana", {"alf": 1.0})
	H("v_a4_n", "A4", "EXT", "z", 0, -13, 2.4, 1.5, "ventana", {"alf": 1.0})
	H("v_a5", "A5", "EXT", "x", -26, 8, 1.6, 1.0, "ventana", {"alf": 1.35})
	H("v_a2", "A2", "EXT", "z", 12, 11, 1.4, 1.3, "tapiada", {"alf": 1.0})
	# B
	H("dormitorios", "HX", "B0", "x", -4, -16.25, 1.7, 2.15, "doble_v")
	H("h1", "B0", "B1", "z", -15, -6.5, 0.95, 2.1, "madera", {"n": "1", "abre": 0.35})
	H("h2", "B0", "B2", "z", -17.5, -6.5, 0.95, 2.1, "madera", {"n": "2"})
	H("h3", "B0", "", "z", -15, -11.5, 0.95, 2.1, "madera", {"n": "3", "llave": "nunca"})
	H("h4", "B0", "B4", "z", -17.5, -11.5, 0.95, 2.1, "madera", {"n": "4", "abre": 1.5})
	H("h5", "B0", "B5", "z", -15, -16.5, 0.95, 2.1, "madera", {"n": "5"})
	H("duchas", "B0", "BD", "z", -17.5, -16.5, 0.95, 2.1, "madera", {"n": "duchas"})
	H("h7", "B0", "B7", "z", -15, -21.5, 0.95, 2.1, "madera", {"n": "7", "abre": 0.9})
	H("h8", "B0", "B8", "z", -17.5, -21.5, 0.95, 2.1, "madera", {"n": "8"})
	H("h9", "B0", "B9", "z", -15, -26.5, 0.95, 2.1, "madera", {"n": "9", "llave": "llave_9"})
	H("estar", "B0", "BS", "z", -17.5, -29, 1.7, 2.1, "arco")
	H("lavanderia", "B0", "BL", "z", -15, -31.5, 0.95, 2.1, "madera", {"n": "lavanderia"})
	H("emergencia", "B0", "EXT", "x", -34, -16.25, 1.0, 2.1, "metal", {"llave": "barra"})
	for a in [["B1", -6.5], ["B5", -16.5], ["B7", -21.5], ["B9", -26.5]]: H("v_" + a[0], a[0], "EXT", "z", -10, a[1], 1.5, 1.2, "ventana", {"alf": 0.95})
	for a in [["B2", -6.5], ["B4", -11.5], ["B8", -21.5], ["BS", -29.0]]: H("v_" + a[0], a[0], "EXT", "z", -22.5, a[1], 1.5 if a[0] != "BS" else 3.0, 1.2, "ventana" if a[0] != "B4" else "tapiada", {"alf": 0.95})
	# C
	H("recreo", "HX", "C0", "z", -20, 0, 1.8, 2.15, "doble", {"llave": "llave_recreo"})
	H("c_amarilla", "C0", "C2", "x", -1.6, -26.5, 0.95, 2.1, "color:amarillo")
	H("c_roja", "C0", "C1", "x", -1.6, -32.5, 0.95, 2.1, "color:rojo", {"abre": 0.25})
	H("c_azul", "C0", "C3", "x", 1.6, -26.5, 0.95, 2.1, "color:azul")
	H("c_verde", "C0", "C5", "x", 1.6, -32.5, 0.95, 2.1, "color:verde", {"llave": "botones"})
	H("c_naranja", "C0", "", "x", -1.6, -22.0, 0.95, 2.1, "color:naranja", {"muro": true})
	H("c_blanca", "C0", "F0", "x", 1.6, -22.0, 0.95, 2.1, "color:blanco", {"muro": true})
	H("teatro", "C0", "C4", "z", -36, 0, 1.8, 2.15, "doble_v")
	H("v_c1", "C1", "EXT", "x", -13, -32.7, 2.6, 1.3, "ventana", {"alf": 1.0})
	H("v_c2", "C2", "EXT", "x", -13, -26.5, 2.6, 1.3, "tapiada", {"alf": 1.0})
	# D
	H("medicina", "HX", "D0", "x", 4, -16, 1.6, 2.15, "clinica2", {"llave": "energia"})
	H("obs1", "D0", "D1", "z", -17.3, 8.5, 0.95, 2.05, "clinica", {"n": "obs1"})
	H("obs2", "D0", "D2", "z", -17.3, 13.5, 0.95, 2.05, "clinica", {"n": "obs2"})
	H("farmacia", "D0", "D3", "z", -17.3, 18.5, 0.95, 2.05, "clinica", {"n": "farmacia", "abre": 0.7})
	H("radiologia", "D0", "D4", "z", -17.3, 26, 1.1, 2.05, "metal", {"n": "radiologia"})
	H("consulta", "D0", "D5", "z", -14.7, 7, 0.95, 2.05, "clinica", {"n": "consulta"})
	H("enfermeria", "D0", "D6", "z", -14.7, 15, 1.7, 2.1, "clinica2", {"n": "enfermeria"})
	H("archivo", "D0", "D7", "z", -14.7, 24, 0.95, 2.05, "metal", {"n": "archivo", "llave": "codigo"})
	H("cristal", "D1", "D2", "x", 11, -18.8, 2.0, 1.05, "espejo", {"alf": 0.95})
	H("escalera", "D0", "D8", "x", 30, -16, 1.0, 2.1, "metal", {"llave": "llave_tecnica", "n": "tecnico"})
	# E
	H("e_escalera", "D8", "E0", "x", 30, -5.9, 1.1, 2.1, "metal", {"abre": 1.2})
	H("generadores", "E0", "E1", "z", -7.2, 19, 1.7, 2.2, "metal2", {"n": "generadores"})
	H("cuadro", "E0", "E2", "z", -7.2, 28, 0.95, 2.1, "metal", {"n": "cuadro"})
	H("aljibe", "E0", "E3", "z", -7.2, 9, 1.0, 2.1, "metal", {"n": "aljibe"})
	H("e_con", "E0", "E4", "z", -4.6, 8.65, 1.8, 2.2, "arco")
	H("e_con2", "E4", "E5", "z", 0, 8.65, 1.8, 2.2, "arco")
	H("taller", "E0", "E6", "z", -4.6, 18, 1.0, 2.1, "metal", {"n": "taller", "abre": 0.4})
	H("ascensor1", "E5", "ELV", "z", 0, 5.5, 1.3, 2.15, "ascensor")
	H("reja_tunel", "E0", "E7", "x", 4, -5.9, 1.9, 2.2, "reja")
	# F
	H("f_a", "F0", "F1", "x", 12, -22, 1.9, 2.2, "arco")
	H("f_rec", "F1", "F2", "x", 15, -27, 1.7, 2.15, "doble_v")
	H("f_nueve", "F1", "F3", "x", 15, -36, 0.95, 2.1, "madera", {"n": "9"})
	H("f_mon", "F3", "F4", "x", 21, -36, 0.95, 2.1, "madera")
	H("f_rec5", "F1", "F5", "z", -40, 13.5, 1.7, 2.15, "metal2", {"n": "recuento"})
	H("f_salida", "F2", "", "z", -22, 21, 2.0, 2.35, "doble", {"llave": "recuento"})
	# G
	H("caseta", "G1", "EXT", "x", 10, 38, 0.95, 2.05, "madera", {"n": "caseta", "abre": 0.6})
	H("v_g1a", "G1", "EXT", "z", 40, 12, 2.0, 1.0, "ventana", {"alf": 1.0})
	H("v_g1b", "G1", "EXT", "z", 36, 12, 2.0, 1.0, "ventana", {"alf": 1.0})
	H("cobertizo", "G2", "EXT", "x", -27, 30.5, 1.1, 2.1, "tablon", {"abre": 0.8})

# --- A. Recepcion ----------------------------------------------------------
static func _rec() -> void:
	L("A1", "tubo", 4, 3.2); L("A1", "tubo", 12, 3.2); L("A1", "tubo", 4, 8.8); L("A1", "tubo_x", 12, 8.8); L("A1", "aplique", 7.9, 0.2, 0, {"g": 1, "i": 0.55, "y": 2.9})
	M("A1", "mostrador", 12.4, 5.6, -90); M("A1", "caja_reg", 12.5, 7.3, -115, {"y": 1.1, "col": false}); M("A1", "flexo", 12.6, 4.0, -60, {"y": 1.1, "col": false})
	M("A1", "banco_alto", 14.0, 5.4, 0, {"mov": true, "id": "banco_rec"})
	PM("A1", "E", 6.2, 2.65, "reloj_19", {"esc": 1.6, "id": "reloj_rec"})
	for i in 4: M("A1", "silla", 0.62, 1.6 + i * 0.72, 90, {"mov": i == 2, "id": "silla_rec_%d" % i})
	M("A1", "mesa_lat", 0.6, 4.75, 90); M("A1", "planta", 0.6, 4.75, 0, {"y": 0.55, "col": false})
	M("A1", "sofa", 5.2, 11.2, 180); M("A1", "sillon", 2.9, 10.3, 120, {"mov": true, "id": "sillon_rec"}); M("A1", "mesa_centro", 5.0, 9.6, 0)
	M("A1", "silla_ruedas", 14.6, 10.7, -140, {"mov": true, "id": "ruedas_rec"})
	M("A1", "maleta", 1.0, 11.1, 60); M("A1", "aviso_piso", 9.6, 7.9, 30)
	M("A1", "extintor", 6.3, 0.42, 0, {"col": false}); M("A1", "radio", 12.55, 6.4, -90, {"y": 1.1, "col": false})
	M("A1", "alfombra:2.2:3.4", 8, 10.0, 0, {"col": false})
	C("A1", "N", 3.6, 1.75, "c_actividades", 1.25); C("A1", "N", 10.6, 1.6, "c_sectores", 0.8, {"id": "directorio"}); C("A1", "W", 10.2, 1.7, "c_conocemos", 0.75, {"rz": 1.2})
	C("A1", "N", 8.0, 2.55, "p_medicina", 0.01); C("A1", "S", 13.0, 0.6, "mancha", 1.4); C("A1", "E", 1.0, 2.7, "chorreo", 1.0); C("A1", "W", 1.2, 3.0, "chorreo", 1.5)
	OP("i_a1", "interruptor", "A1", "E", 10.3, 1.25)
	O("linterna", "coger", "A1", 12.35, 1.13, 4.9, 250, {"modelo": "linterna_t", "nombre": "Linterna", "desc": "Estaba encendida. Las pilas son nuevas."})
	O("visitas", "nota", "A1", 12.3, 1.108, 5.7, -90, {"img": "n_visitas", "nombre": "Registro de visitas", "w": 0.36})
	OP("dib1", "dibujo", "A1", "N", 5.2, 1.35, {"img": "d_1", "nombre": "Dibujo: la casa", "w": 0.42, "rz": -3.0})
	OP("ascensor_b0", "llamar", "A1", "N", 14.45, 1.2)
	# pasillo y cruce
	L("H1", "tubo", 1.6, 3.4, 90); L("H1", "tubo_x", 1.6, 8.6, 90); L("HX", "tubo", 4, 4, 0); L("HX", "tubo_x", 6.3, 1.6, 0); L("HX", "salida", 4, 0.16, 0, {"g": 1, "i": 0.35, "y": 2.55})
	M("HX", "banca", 1.6, 7.45, 180, {"mov": true, "id": "banca_hx"}); M("HX", "pizarra", 6.9, 6.7, -35); M("HX", "cubeta", 5.6, 2.1, 10, {"mov": true, "id": "cubeta_hx"}); M("HX", "charco:1.6", 5.5, 2.2, 0, {"col": false})
	C("HX", "W", 1.4, 2.4, "p_dormitorios", 0.9); C("HX", "N", 1.6, 2.4, "p_recreo", 0.8); C("HX", "E", 5.7, 2.4, "p_medicina", 0.8)
	C("HX", "N", 6.4, 1.6, "c_nombre", 0.62); C("H1", "W", 3.4, 1.65, "c_conocemos", 0.6, {"rz": -2.0}); C("H1", "E", 7.7, 2.0, "chorreo", 1.4); C("HX", "S", 7.0, 1.5, "mancha", 1.5)
	OP("n_pasillo", "nota", "H1", "E", 2.6, 1.5, {"img": "n_pasillo", "nombre": "Nota rota", "w": 0.34, "rz": 4.0})
	PM("H1", "W", 9.4, 0.0, "gabinete1", {"sep": 0.22, "col": true}); PM("H1", "E", 5.0, 2.3, "altavoz", {"id": "alt_h1"}); PM("HX", "S", 1.2, 2.6, "altavoz", {"id": "alt_hx"})
	PM("A1", "W", 0.9, 3.2, "altavoz", {"id": "alt_a1"})
	# oficina
	L("A2", "bombilla", 3, 3, 0, {"i": 1.1})
	M("A2", "escritorio", 3.6, 2.4, 180); M("A2", "sillon", 3.7, 1.25, 10, {"mov": true, "id": "sillon_ofi"}); M("A2", "archivador", 0.95, 0.42, 0); M("A2", "archivador", 2.15, 0.42, 0); M("A2", "librero", 5.5, 3.4, -90); M("A2", "estante", 5.65, 5.0, -90)
	M("A2", "flexo", 4.25, 2.35, 200, {"y": 0.79, "col": false}); M("A2", "cuaderno", 3.3, 2.5, 20, {"y": 0.79, "col": false}); M("A2", "despertador", 2.85, 2.2, 170, {"y": 0.79, "col": false}); M("A2", "caja_carton", 0.6, 5.2, 20); M("A2", "caja_carton", 0.62, 5.15, 45, {"y": 0.34}); M("A2", "basura", 5.3, 5.5, 0)
	C("A2", "S", 1.5, 1.55, "plano", 1.15); C("A2", "W", 1.2, 1.6, "c_actividades", 0.7)
	OP("panel", "panel", "A2", "W", 4.6, 1.5)
	O("llave_recreo", "coger", "A2", 3.75, 0.795, 2.7, 60, {"modelo": "llave:rojo", "nombre": "Llave «Recreo»", "desc": "Etiqueta de plástico rojo, mordida."})
	O("n_fusible", "nota", "A2", 3.05, 0.795, 2.72, 190, {"img": "n_fusible", "nombre": "Nota del panel", "w": 0.24})
	OP("i_a2", "interruptor", "A2", "W", 2.3, 1.25)
	O("cinta_1", "cinta", "A2", 4.4, 0.79, 2.65, 165, {"n": 1})
	# aseos
	L("A3", "tubo", 3, 2.6)
	for i in 3: M("A3", "lavabo", 1.2 + i * 1.3, 0.42, 0)
	C("A3", "N", 2.5, 1.6, "espejo_a", 3.6)
	for i in 3: M("A3", "cabina", 1.5 + i * 1.5, 5.05, 180); M("A3", "inodoro", 1.5 + i * 1.5, 5.45, 180)
	M("A3", "charco:2.2", 3.6, 2.6, 40, {"col": false}); M("A3", "escoba", 5.55, 0.7, 200, {"col": false}); C("A3", "E", 2.6, 1.7, "w_teveo", 1.6)
	# comedor
	for i in 2: L("A4", "tubo", 2.8 + i * 4.4, 3.2, 90, {"g": 0}); L("A4", "tubo_x", 2.8 + i * 4.4, 8.6, 90)
	for i in 2:
		for j in 2:
			var x := 2.7 + i * 4.3; var z := 3.0 + j * 5.4
			M("A4", "mesa", x, z, 0)
			for k in 2:
				M("A4", "silla", x - 0.6 + k * 1.2, z - 0.75, 0, {"mov": i == 1 and k == 0, "id": "silla_com_%d%d%d" % [i, j, k]})
				if not (i == 0 and j == 1 and k == 1): M("A4", "silla", x - 0.6 + k * 1.2, z + 0.8, 180)
			if i == 0 or j == 0:
				for k in 2: M("A4", "plato", x - 0.6 + k * 1.2, z - 0.28, 0, {"y": 0.96, "col": false}); M("A4", "plato", x - 0.6 + k * 1.2, z + 0.28, 0, {"y": 0.96, "col": false})
	M("A4", "silla", 5.0, 11.2, 0, {"id": "silla_sola", "mov": true}); M("A4", "carro", 8.9, 10.6, 0); M("A4", "tv1", 9.1, 1.2, -45, {"y": 0.62, "col": false}); M("A4", "buro", 9.1, 1.2, -45)
	C("A4", "W", 3.6, 1.6, "c_menu", 0.7); C("A4", "N", 8.4, 1.6, "c_nombre", 0.62); C("A4", "E", 1.6, 2.7, "chorreo", 1.4); PM("A4", "W", 10.4, 2.6, "altavoz", {"id": "alt_a4"})
	# cocina
	L("A5", "tubo", 4, 5)
	M("A5", "cocina", 2.0, 0.55, 0); M("A5", "cocina", 2.55, 0.55, 0); M("A5", "encimera", 4.7, 0.5, 0); M("A5", "olla", 2.05, 0.5, 0, {"y": 0.86, "col": false}); M("A5", "alacena", 7.2, 0.55, 0); M("A5", "mesa", 4.0, 5.2, 0); M("A5", "latas", 3.6, 5.1, 20, {"y": 0.96, "esc": 1.7, "col": false}); M("A5", "olla", 4.6, 5.3, 0, {"y": 0.96, "col": false})
	M("A5", "nevera", 0.6, 3.0, 90); M("A5", "rack", 0.6, 9.2, 90); M("A5", "bidon2", 7.3, 9.2, 0); M("A5", "basura", 6.6, 9.3, 40); M("A5", "charco:1.8", 5.2, 3.0, 0, {"col": false}); C("A5", "S", 4.0, 2.0, "chorreo", 1.6)
	O("n_uno", "nota", "A5", 4.3, 0.966, 4.85, 15, {"img": "n_uno", "nombre": "Nota de cocina", "w": 0.24})

# --- B. Dormitorios --------------------------------------------------------
static func _dorm() -> void:
	for i in 5: L("B0", "aplique", 3 + i * 6.0, 0.13 if i % 2 == 0 else 2.37, 0 if i % 2 == 0 else 180, {"y": 1.95, "i": 0.75, "g": 1 if i == 1 else 0, "muerta": i == 3})
	salas.B0.cg = Color(1.0, 0.70, 0.38)
	C("B0", "N", 20.0, 1.55, "c_actividades", 0.8); C("B0", "S", 10.0, 1.5, "c_nombre", 0.55); C("B0", "N", 9.8, 1.5, "w_puerta", 1.9); C("B0", "S", 25.0, 1.6, "chorreo", 1.3)
	M("B0", "silla_ruedas", 1.7, 0.62, 80, {"mov": true, "id": "ruedas_b0"}); M("B0", "pelota", 13.6, 2.15, 0, {"mov": true, "id": "pelota_b0", "col": false}); M("B0", "mesita", 24.9, 0.42, 0); M("B0", "maleta", 16.4, 2.2, 175)
	PM("B0", "N", 27.7, 2.25, "altavoz", {"id": "alt_b0"}); PM("B0", "W", 1.25, 2.38, "salida", {})
	# hab 1: el vigilante de noche
	L("B1", "flexo_luz", 4.3, 3.0, 0, {"y": 1.3, "i": 0.55}); M("B1", "divan", 0.75, 3.3, 90); M("B1", "escritorio_m", 4.35, 3.0, -90); M("B1", "silla", 3.45, 3.0, 90, {"mov": true, "id": "silla_b1"}); M("B1", "flexo", 4.4, 3.5, -100, {"y": 0.83, "col": false}); M("B1", "alacena", 4.35, 0.6, -90); M("B1", "botas", 1.7, 4.5, 200, {"col": false}); M("B1", "radio", 4.45, 2.6, -90, {"y": 0.83, "col": false})
	O("n_ronda", "nota", "B1", 4.05, 0.836, 3.05, -80, {"img": "n_ronda", "nombre": "Ronda nocturna", "w": 0.24}); OP("tablero", "deco:tablero", "B1", "W", 1.2, 1.5); OP("llave_oficina", "coger", "B1", "W", 1.33, 1.43, {"modelo": "llave:verde", "nombre": "Llave «Oficina»", "desc": "La única que queda en el tablero.", "sep": 0.05}); C("B1", "N", 1.2, 1.6, "w_palotes", 1.3)
	# hab 2: perfecta
	L("B2", "plafon", 2.5, 2.5); M("B2", "cama", 1.0, 1.25, 0); M("B2", "colchon:beige", 1.0, 1.25, 0, {"col": false}); M("B2", "almohada_c", 1.0, 0.5, 0, {"y": 0.62, "col": false}); M("B2", "cama", 3.9, 1.25, 0); M("B2", "colchon:beige", 3.9, 1.25, 0, {"col": false}); M("B2", "almohada_c", 3.9, 0.5, 0, {"y": 0.62, "col": false}); M("B2", "buro", 2.45, 0.45, 0); M("B2", "despertador", 2.45, 0.45, 0, {"y": 0.62, "col": false}); M("B2", "comoda", 0.5, 3.6, 90); M("B2", "marco", 0.5, 3.4, 90, {"y": 1.18, "col": false}); M("B2", "silla", 4.4, 4.2, -135)
	# hab 4: huida
	M("B4", "cama", 1.1, 1.6, 24); M("B4", "colchon:gris", 1.75, 2.9, 70, {"col": false, "y": -0.34, "rz": 4.0}); M("B4", "comoda", 4.45, 1.5, -90); M("B4", "maleta", 2.9, 3.7, 40); M("B4", "caja_carton", 3.9, 3.9, 15); M("B4", "silla", 2.6, 0.9, 200, {"rx": -90.0, "y": 0.25, "col": false}); M("B4", "mancha_s:1.8", 2.7, 2.5, 0, {"col": false}); C("B4", "W", 2.6, 1.6, "w_numero", 1.2)
	# duchas
	L("BD", "tubo", 2.5, 2.4); for i in 3: M("BD", "ducha", 0.9 + i * 1.6, 0.6, 0)
	M("BD", "lavabo", 0.45, 3.0, 90); M("BD", "lavabo", 0.45, 4.1, 90); M("BD", "charco:2.6", 2.6, 1.5, 0, {"col": false}); M("BD", "pato", 4.1, 0.62, 200, {"col": false, "mov": true, "id": "pato"}); M("BD", "banca", 4.45, 3.6, -90)
	# hab 8: ninos
	L("B8", "lampara_suelo", 0.6, 4.2, 0, {"y": 0.9, "i": 0.6}); M("B8", "litera", 0.95, 1.3, 0); M("B8", "litera", 4.05, 1.3, 0); M("B8", "buro", 0.5, 4.2, 90); M("B8", "canasta", 2.5, 3.6, 0, {"col": false}); M("B8", "pelota", 2.55, 3.62, 0, {"y": 0.08, "col": false}); M("B8", "bloques", 3.3, 3.1, 25, {"col": false, "mov": true, "id": "bloques"}); M("B8", "repisa", 4.55, 4.2, -90); M("B8", "mecedora", 2.5, 1.2, 0, {"mov": true, "id": "mecedora"})
	C("B8", "S", 1.0, 1.5, "mural_puertas", 1.1); C("B8", "E", 3.2, 1.6, "w_ventana", 1.6)
	OP("dib2", "dibujo", "B8", "W", 3.2, 1.45, {"img": "d_2", "nombre": "Dibujo: el escondite", "w": 0.42, "rz": 3.0})
	O("oso", "coger", "B8", 4.62, 0.76, 4.2, -90, {"modelo": "oso", "nombre": "Oso de felpa", "desc": "Le falta un ojo. En la etiqueta: «hab. 9»."})
	# sala comun
	L("BS", "tv_luz", 9.2, 2.6, 0, {"y": 0.9, "i": 0.5}); M("BS", "buro", 9.35, 2.6, -90); M("BS", "tv1", 9.35, 2.6, -90, {"y": 0.62, "col": false, "id": "tv_estar"}); M("BS", "sofa", 6.4, 2.6, 90); M("BS", "sillon", 7.0, 4.2, 120, {"mov": true, "id": "sillon_bs"}); M("BS", "sillon", 7.1, 1.0, 60); M("BS", "mesa_centro", 7.7, 2.6, 90); M("BS", "ajedrez", 7.7, 2.5, 5, {"y": 0.55, "col": false}); M("BS", "librero", 1.0, 0.5, 0); M("BS", "librero", 2.45, 0.5, 0); M("BS", "mesa_comedor", 2.5, 3.2, 0); M("BS", "silla", 1.6, 2.2, 0); M("BS", "silla", 3.4, 4.2, 180, {"mov": true, "id": "silla_bs"}); C("BS", "W", 2.5, 1.6, "foto_comedor", 0.5)
	# hab 5: gemelos
	L("B5", "plafon", 2.5, 2.5); for i in 2: M("B5", "cama", 0.8 + i * 3.4, 3.7, 180); M("B5", "colchon:azul", 0.8 + i * 3.4, 3.7, 180, {"col": false}); M("B5", "almohada_c", 0.8 + i * 3.4, 4.45, 180, {"y": 0.62, "col": false}); M("B5", "gato", 1.75 + i * 1.5, 4.5, 180, {"y": 0.62, "col": false}); M("B5", "buro", 1.75 + i * 1.5, 4.5, 180); M("B5", "pupitre", 0.7 + i * 3.6, 0.9, 0); M("B5", "pelota", 1.6 + i * 1.8, 1.7, 0, {"col": false})
	O("n_gemelos", "nota", "B5", 0.72, 0.80, 0.85, 8, {"img": "n_gemelos", "nombre": "Carta de los gemelos", "w": 0.24, "rxe": 0.0}); C("B5", "N", 4.2, 1.5, "w_213", 0.7)
	# hab 7
	M("B7", "cama", 4.1, 3.6, 180); M("B7", "colchon:gris", 4.1, 3.6, 180, {"col": false}); M("B7", "maleta", 2.6, 2.9, 80); M("B7", "alacena", 0.55, 3.6, 90); M("B7", "silla", 2.4, 4.55, 180, {"mov": true, "id": "silla_b7"}); M("B7", "caja_carton", 0.7, 1.0, 0); M("B7", "reloj_caido", 3.0, 1.4, 0, {"col": false})
	O("cinta_2", "cinta", "B7", 2.45, 0.52, 4.5, 170, {"n": 2})
	# hab 9: la tuya
	L("B9", "plafon", 2.5, 2.5, 0, {"i": 1.1}); M("B9", "cama", 1.0, 3.7, 180); M("B9", "colchon:rojo", 1.0, 3.7, 180, {"col": false}); M("B9", "almohada_c", 1.0, 4.45, 180, {"y": 0.62, "col": false}); M("B9", "pupitre", 4.3, 1.0, -90); M("B9", "silla_esc", 3.6, 1.0, 90, {"mov": true, "id": "silla_b9"}); M("B9", "repisa", 4.8, 3.4, -90); M("B9", "gnomo", 4.55, 3.4, -90, {"y": 0.76, "esc": 0.5, "col": false}); M("B9", "alfombra:1.8:1.4", 2.9, 2.8, 0, {"col": false}); C("B9", "W", 1.4, 1.5, "foto_nueve", 0.44)
	O("n_carta", "nota", "B9", 1.0, 0.64, 3.1, 170, {"img": "n_carta", "nombre": "Una carta para ti", "w": 0.26})
	# lavanderia
	L("BL", "tubo", 2.5, 2.4); for i in 3: M("BL", "lavadora", 0.6 + i * 0.8, 4.5, 180)
	M("BL", "estanteria", 4.4, 2.6, -90); M("BL", "canasta", 2.9, 3.6, 0); M("BL", "tendedero", 2.4, 1.6, 0, {"col": false}); M("BL", "cubeta", 0.7, 0.8, 0); M("BL", "charco:1.6", 1.6, 3.3, 0, {"col": false})
	O("dib4", "dibujo", "BL", 2.2, 0.925, 4.4, 172, {"img": "d_4", "nombre": "Dibujo: la nueve", "w": 0.38})
	O("llave_9", "coger", "BL", 4.4, 1.08, 2.7, 20, {"modelo": "llave:blanco", "nombre": "Llave «9»", "desc": "Alguien la lavó en un bolsillo. Pesa como si fuera tuya."})

# --- C. Recreo -------------------------------------------------------------
static func _recreo() -> void:
	L("C0", "tubo", 1.6, 3.0, 90); L("C0", "tubo_x", 1.6, 8.0, 90); L("C0", "tubo", 1.6, 13.4, 90, {"g": 1, "i": 0.8}); salas.C0.cg = Color(1.0, 0.86, 0.58)
	C("C0", "W", 13.6, 1.3, "mural_manos", 0.01); C("C0", "E", 6.2, 1.05, "w_quieto", 1.7); C("C0", "W", 9.6, 0.95, "mural_manos", 3.0); C("C0", "N", 0.9, 2.4, "p_teatro", 0.01)
	M("C0", "silla_esc", 1.2, 8.6, 60, {"mov": true, "id": "silla_c0"}); M("C0", "globo:rojo", 0.6, 15.3, 0, {"col": false, "mov": true, "id": "globo"}); PM("C0", "E", 13.0, 2.4, "altavoz", {"id": "alt_c0"})
	OP("dib3", "dibujo", "C0", "W", 5.0, 1.15, {"img": "d_3", "nombre": "Dibujo: las puertas", "w": 0.42, "rz": 2.0}); OP("botones", "botones", "C0", "E", 4.25, 1.2)
	# juegos
	L("C1", "tubo", 3.4, 3.2, 90); L("C1", "tubo_x", 8.2, 3.2, 90)
	C("C1", "S", 5.7, 1.45, "mural_globos", 4.2); C("C1", "N", 5.0, 1.3, "mural_manos", 3.6)
	M("C1", "mesa_nino", 3.2, 2.4, 0); for a in [[2.5, 1.9, 40], [3.9, 1.9, -40], [2.5, 3.0, 140], [3.9, 3.0, -140]]: M("C1", "taburete", a[0], a[1], a[2], {"esc": 0.72, "mov": a[2] == 40, "id": "tab_%d" % a[2]})
	M("C1", "bloques", 3.2, 2.3, 10, {"y": 0.52, "col": false}); M("C1", "gnomo", 10.6, 0.7, -40, {"mov": true, "id": "gnomo_c1"}); M("C1", "pelota_d", 6.9, 4.9, 0, {"col": false}); M("C1", "pato", 8.4, 1.6, 50, {"col": false, "mov": true, "id": "pato_c1"}); M("C1", "alfombra:3.0:2.2", 7.6, 3.4, 0, {"col": false}); M("C1", "tobogan", 9.9, 3.6, 180); M("C1", "canasta", 6.4, 2.6, 0); M("C1", "repisa", 0.32, 5.2, 90); M("C1", "caja_carton", 0.6, 0.8, 0)
	# dibujo
	L("C2", "tubo", 5.6, 3.0)
	for i in 3:
		for j in 2: M("C2", "pupitre", 2.6 + i * 2.6, 2.4 + j * 1.9, 180, {}); M("C2", "silla_esc", 2.6 + i * 2.6, 3.0 + j * 1.9, 180, {"mov": i == 1, "id": "sesc_%d%d" % [i, j], "esc": 0.85})
	M("C2", "pizarra", 5.4, 0.8, 0); C("C2", "N", 2.6, 1.5, "d_5", 0.45, {"rz": 2}); C("C2", "N", 3.3, 1.35, "d_3", 0.4, {"rz": -4}); C("C2", "N", 8.0, 1.5, "d_2", 0.45, {"rz": -2}); C("C2", "N", 8.8, 1.4, "d_1", 0.42, {"rz": 5}); C("C2", "S", 5.6, 1.3, "w_ventana", 2.4); C("C2", "E", 1.2, 1.4, "mural_puertas", 1.5)
	M("C2", "estante", 10.9, 5.2, 180)
	# siesta: doce camitas y una de mas
	L("C3", "aplique", 4.2, 0.13, 0, {"y": 2.0, "i": 0.7}); for i in 6: M("C3", "camita", 1.0 + i * 1.28, 1.3, 0); M("C3", "camita", 1.0 + i * 1.28, 4.75, 180)
	M("C3", "camita", 7.65, 3.0, -90, {"id": "camita_13"}); M("C3", "mecedora", 6.3, 3.0, 90, {"mov": true, "id": "mecedora_c3"}); C("C3", "E", 3.0, 1.5, "w_213", 0.6)
	# juguetes
	L("C5", "bombilla", 3.2, 3.2, 0, {"i": 0.8}); M("C5", "estanteria", 0.7, 1.3, 90); M("C5", "estanteria", 0.7, 2.6, 90); M("C5", "estanteria", 5.9, 1.4, -90); M("C5", "rack", 5.9, 3.0, -90)
	M("C5", "pato", 0.7, 1.2, 80, {"y": 1.1, "col": false}); M("C5", "pelota", 0.7, 2.5, 0, {"y": 1.1, "col": false}); M("C5", "gnomo", 0.65, 2.9, 95, {"y": 0.5, "esc": 0.8, "col": false}); M("C5", "gato", 5.85, 1.3, -90, {"y": 1.1, "col": false}); M("C5", "caja_carton", 2.0, 0.6, 0); M("C5", "caja_carton", 2.5, 0.65, 20); M("C5", "caja_carton", 2.2, 0.62, 8, {"y": 0.34, "col": false}); M("C5", "llanta", 4.6, 6.0, 0, {"rx": -80.0, "y": 0.1}); M("C5", "cajon", 3.4, 5.6, 170); M("C5", "proyector", 5.85, 2.8, -90, {"y": 0.93, "col": false})
	O("fusible", "coger", "C5", 3.4, 0.36, 5.55, 30, {"modelo": "fusible", "nombre": "Fusible de 60 A", "desc": "Envuelto en un pañuelo con iniciales bordadas: A."})
	# teatro
	L("C4", "foco", 6.0, 6.2, 0, {"y": 4.6, "i": 1.1}); L("C4", "foco", 12.0, 6.2, 0, {"y": 4.6, "i": 1.1}); L("C4", "aplique", 0.13, 10, 90, {"y": 2.3, "g": 1, "i": 0.35}); L("C4", "aplique", 17.87, 10, -90, {"y": 2.3, "g": 1, "i": 0.35}); salas.C4.cg = Color(1.0, 0.6, 0.3)
	M("C4", "tarima", 9, 2.4, 0); M("C4", "telon", 9, 4.35, 0, {"y": 0.0, "col": false}); 
	for f in 4:
		for k in 4: M("C4", "banca", 3.6 + k * 1.35 + (5.4 if k > 1 else 0.0), 7.0 + f * 1.45, 180, {"mov": f == 2 and k == 2, "id": "banca_%d%d" % [f, k]})
	M("C4", "silla_esc", 9, 2.6, 0, {"y": 0.8, "mov": true, "id": "silla_escena"}); M("C4", "pantalla_p", 5.0, 2.2, 10, {"y": 0.8}); M("C4", "caja_carton", 14.6, 1.4, 20, {"y": 0.8}); M("C4", "escalera_t", 3.1, 5.2, 0); PM("C4", "E", 6.0, 3.4, "altavoz", {"id": "alt_c4"})
	O("cinta_3", "cinta", "C4", 9.0, 1.26, 2.55, 10, {"n": 3})

# --- D. Medicina -----------------------------------------------------------
static func _medica() -> void:
	for i in 5: L("D0", "tubo" if i != 3 else "tubo_x", 3 + i * 5.2, 1.3)
	L("D0", "salida", 25.82, 1.3, -90, {"g": 1, "i": 0.3, "y": 2.35}); salas.D0.cg = Color(0.3, 1.0, 0.5)
	M("D0", "camilla", 9.6, 2.05, 90, {"mov": true, "id": "camilla_d0"}); M("D0", "silla_ruedas", 17.6, 0.62, 60, {"mov": true, "id": "ruedas_d0"}); M("D0", "suero", 10.9, 2.1, 0, {"col": false}); M("D0", "charco:1.4", 21.6, 1.3, 0, {"col": false}); C("D0", "S", 6.4, 1.5, "c_silencio", 0.8); C("D0", "N", 14.6, 1.7, "chorreo", 1.2); PM("D0", "S", 14.0, 2.25, "altavoz", {"id": "alt_d0"})
	OP("teclado", "teclado", "D0", "S", 20.95, 1.3)
	# observacion
	L("D1", "cristal_luz", 4.7, 1.5, 0, {"g": 1, "y": 1.4, "i": 0.35}); M("D1", "banco", 3.5, 1.3, 0, {"mov": true, "id": "banco_d1"}); M("D1", "mesa_lat", 4.2, 0.6, 0); M("D1", "grabadora", 4.2, 0.6, 0, {"y": 0.55, "esc": 1.3, "col": false}); C("D1", "N", 1.6, 1.4, "w_palotes", 1.6)
	O("n_dieta", "nota", "D1", 4.05, 0.558, 0.72, 20, {"img": "n_dieta", "nombre": "Instrucciones de observación", "w": 0.24})
	L("D2", "tubo", 2.5, 1.5); M("D2", "silla", 2.6, 1.5, 0, {"mov": true, "id": "silla_d2"}); C("D2", "N", 2.6, 1.5, "w_213", 0.01)
	# farmacia
	L("D3", "tubo", 2.5, 1.5); M("D3", "estanteria", 0.42, 1.0, 90); M("D3", "estanteria", 4.58, 1.6, -90); M("D3", "rack", 3.0, 0.45, 0); M("D3", "botiquin", 0.45, 1.0, 90, {"y": 1.1, "col": false}); M("D3", "microscopio", 4.55, 1.5, -90, {"y": 1.1, "col": false}); M("D3", "botiquin", 3.0, 0.45, 0, {"y": 0.93, "col": false}); M("D3", "aviso_piso", 1.6, 2.2, 0)
	# radiologia
	L("D4", "plafon", 2.0, 1.5, 0, {"i": 0.7}); L("D4", "negatoscopio", 6.4, 0.16, 0, {"g": 1, "y": 1.6, "i": 0.8}); salas.D4.cg = Color(0.75, 0.9, 1.0); M("D4", "camilla", 6.6, 1.5, 90); M("D4", "gabinete2", 1.0, 0.5, 0); M("D4", "banco", 7.9, 2.2, 0); C("D4", "N", 6.4, 1.6, "radio_x", 1.2, {"sep": 0.06}); M("D4", "compresor", 3.3, 0.75, 90)
	# consulta
	L("D5", "tubo", 3, 2.6); M("D5", "escritorio", 3.2, 4.4, 180); M("D5", "sillon", 3.2, 5.5, 180); M("D5", "silla", 2.8, 3.1, 0, {"mov": true, "id": "silla_d5"}); M("D5", "camilla", 0.75, 2.2, 0); M("D5", "biombo", 1.55, 2.3, 90); M("D5", "archivador", 5.4, 3.6, -90); M("D5", "microscopio", 2.6, 4.4, 180, {"y": 0.79, "col": false}); M("D5", "flexo", 4.0, 4.4, 160, {"y": 0.79, "col": false}); M("D5", "lentes", 3.3, 4.2, 200, {"y": 0.79, "col": false})
	C("D5", "E", 1.6, 1.55, "c_calendario", 0.62); C("D5", "S", 4.6, 1.5, "c_conocemos", 0.5); M("D5", "pizarra", 1.1, 5.6, 140)
	O("n_ficha", "nota", "D5", 3.1, 0.796, 4.55, 185, {"img": "n_ficha", "nombre": "Ficha de ingreso", "w": 0.26})
	# enfermeria
	for i in 2: L("D6", "tubo", 2.8 + i * 4.6, 3.8)
	for i in 4: M("D6", "cama", 1.3 + i * 2.4, 6.4, 180); M("D6", "colchon:blanco", 1.3 + i * 2.4, 6.4, 180, {"col": false}); M("D6", "almohada_c", 1.3 + i * 2.4, 7.15, 180, {"y": 0.62, "col": false}); if i < 3: M("D6", "biombo", 2.5 + i * 2.4, 6.4, 90)
	M("D6", "suero", 2.0, 7.0, 0, {"col": false}); M("D6", "suero", 6.8, 7.0, 0, {"col": false, "mov": true, "id": "suero_d6"}); M("D6", "carro", 1.2, 1.0, 0); M("D6", "silla_ruedas", 8.9, 1.2, -130, {"mov": true, "id": "ruedas_d6"}); M("D6", "muletas", 9.6, 3.0, -90, {"col": false, "rx": -9.0}); M("D6", "lavabo", 9.55, 4.2, -90)
	O("n_archivo", "nota", "D6", 1.2, 0.966, 1.0, 12, {"img": "n_archivo", "nombre": "Nota del archivo", "w": 0.24})
	# archivo
	L("D7", "tubo", 4, 2.4); L("D7", "tubo_x", 4, 5.6)
	for f in 2:
		for k in 4: M("D7", "archivador", 1.4 + k * 1.16, 3.1 + f * 2.2, 0)
	M("D7", "archivador", 7.45, 2.0, -90); M("D7", "mesa", 6.25, 0.85, 0); M("D7", "flexo", 7.0, 0.7, -30, {"y": 0.96, "col": false}); M("D7", "caja_carton", 0.6, 0.7, 0); M("D7", "caja_carton", 0.62, 0.7, 14, {"y": 0.34, "col": false}); C("D7", "W", 5.6, 1.5, "w_pasillo", 1.8)
	O("llave_tecnica", "coger", "D7", 6.15, 0.965, 0.8, 80, {"modelo": "llave:negro", "nombre": "Llave «Técnico»", "desc": "Pegada con cinta a una carpeta: RESIDENTE 213."})
	OP("dib5", "dibujo", "D7", "E", 6.2, 1.4, {"img": "d_5", "nombre": "Dibujo: las sillas", "w": 0.42, "rz": -2.0}); O("foto_v", "nota", "D7", 5.55, 0.965, 0.9, -12, {"img": "foto_vestibulo", "nombre": "Fotografía, 1979", "w": 0.28})
	# escalera
	L("D8", "tubo", 2, 2.2, 0, {"y": 7.9}); L("D8", "tubo", 2, 12.9, 0, {"y": 2.5}); L("D8", "aplique", 3.87, 9.0, -90, {"g": 1, "y": 4.6, "i": 0.5}); M("D8", "escalera_d8", 0, 0, 0, {"y": 5.4}); C("D8", "E", 12.6, 1.6, "w_puerta", 0.01)

# --- E. Tecnica ------------------------------------------------------------
static func _tecnica() -> void:
	for i in 4: L("E0", "jaula", 3.5 + i * 6.4, 1.3, 0, {"muerta": i == 2}); if i % 2 == 1: L("E0", "aplique", 3.5 + i * 6.4, 2.47, 180, {"g": 1, "y": 2.0, "i": 0.45})
	M("E0", "tubos:26", 13, 0.32, 0, {"y": 2.2, "col": false}); M("E0", "charco:2.4", 11, 1.3, 0, {"col": false}); M("E0", "bidon", 24.8, 0.6, 0); M("E0", "charco:1.8", 21.5, 1.7, 0, {"col": false}); C("E0", "S", 22.0, 1.45, "c_arranque", 0.9); C("E0", "S", 9.0, 1.5, "w_pasillo", 0.01); PM("E0", "S", 15.8, 2.2, "altavoz", {"id": "alt_e0"})
	L("E4", "jaula", 1.35, 2.3)
	# generadores
	for i in 2: L("E1", "jaula", 4.0 + i * 6, 6.4)
	L("E1", "aplique", 13.87, 9.5, -90, {"g": 1, "y": 2.4, "i": 0.7}); L("E1", "aplique", 0.13, 5.0, 90, {"g": 1, "y": 2.4, "i": 0.5})
	M("E1", "generador", 4.2, 5.2, 0, {"id": "gen1"}); M("E1", "generador", 9.8, 5.2, 0, {"id": "gen2"}); M("E1", "compresor", 12.6, 1.6, 90); M("E1", "bidon", 1.0, 11.6, 0); M("E1", "bidon", 1.7, 11.9, 40); M("E1", "bidon2", 1.05, 10.8, 0); M("E1", "tubos:14", 7, 0.34, 0, {"y": 3.2, "col": false}); M("E1", "tubos:14", 7, 12.4, 0, {"y": 3.5, "col": false}); M("E1", "herramientas", 11.6, 10.6, 30); M("E1", "carretilla", 13.0, 11.6, -100); C("E1", "W", 8.0, 1.8, "c_tension", 0.9); M("E1", "charco:2.0", 7.0, 8.8, 0, {"col": false}); M("E1", "mancha_s:2.4", 4.4, 7.6, 0, {"col": false})
	O("arranque", "palanca", "E1", 7.0, 0.0, 6.0, 0, {"col": true})
	# cuadro
	L("E2", "tubo", 2, 3.2, 90); L("E2", "aplique", 2, 0.13, 0, {"g": 1, "y": 2.2, "i": 0.5}); PM("E2", "E", 2.4, 0.0, "gabinete2", {"sep": 0.22, "col": true}); PM("E2", "E", 3.5, 0.0, "gabinete2", {"sep": 0.22, "col": true}); PM("E2", "W", 4.9, 0.0, "gabinete1", {"sep": 0.22, "col": true}); M("E2", "banco", 1.0, 1.2, 0, {"mov": true, "id": "banco_e2"}); C("E2", "W", 1.6, 1.6, "c_tension", 0.7)
	for i in 5: OP("br_%d" % i, "interruptor_g", "E2", "N", 0.8 + i * 0.6, 1.35, {"n": i})
	C("E2", "E", 5.3, 1.5, "plano_mod", 0.95); O("n_valvula", "nota", "E2", 3.55, 1.125, 3.5, -90, {"img": "n_valvula", "nombre": "Pasos de arranque", "w": 0.24})
	# aljibe
	L("E3", "jaula", 4.5, 6.4); L("E3", "jaula", 10, 6.4); L("E3", "aplique", 13.87, 10.4, -90, {"g": 1, "y": 2.3, "i": 0.6}); L("E3", "aplique", 0.13, 3.0, 90, {"g": 1, "y": 2.3, "i": 0.35}); M("E3", "agua", 7, 6.4, 0, {"y": 0.09, "col": false})
	for i in 2: for j in 2: M("E3", "pilar", 4.6 + i * 5.0, 4.4 + j * 4.4, 0)
	M("E3", "pasarela", 11, 11.3, 0); M("E3", "tanque", 2.0, 3.2, 0); M("E3", "tanque", 2.0, 8.6, 0); M("E3", "bidon", 7.4, 2.0, 0, {"rx": 88.0, "y": 0.3}); M("E3", "tubos:14", 7, 0.36, 0, {"y": 2.4, "col": false}); M("E3", "pelota", 6.6, 7.5, 0, {"y": 0.0, "col": false, "mov": true, "id": "pelota_e3"})
	O("valvula", "valvula", "E3", 2.0, 1.05, 4.62, 0); C("E3", "N", 9.0, 1.9, "w_213", 1.0)
	# vestibulo del montacargas
	L("E5", "jaula", 4.5, 3.6); L("E5", "aplique", 8.87, 3.0, -90, {"g": 1, "y": 2.0, "i": 0.5}); M("E5", "cajon", 1.2, 5.0, 10); M("E5", "cajon", 1.25, 5.0, 25, {"y": 0.34}); M("E5", "carretilla", 7.9, 5.2, 200); OP("ascensor_b1", "llamar", "E5", "N", 5.45, 1.2)
	OP("dib6", "dibujo", "E5", "W", 3.4, 1.35, {"img": "d_6", "nombre": "Dibujo: la escalera", "w": 0.42, "rz": 2.0})
	# taller
	L("E6", "jaula", 6, 3.8); L("E6", "flexo_luz", 2.2, 6.6, 0, {"g": 1, "y": 1.5, "i": 0.5}); M("E6", "mesa", 2.2, 6.9, 180); M("E6", "herramientas", 1.6, 6.9, 170, {"y": 0.96, "col": false}); M("E6", "flexo", 2.9, 6.9, 180, {"y": 0.96, "col": false}); M("E6", "generador_p", 5.0, 6.8, 180); M("E6", "estanteria2", 8.6, 7.1, 180); M("E6", "rack", 11.3, 3.0, -90); M("E6", "llanta", 10.6, 6.9, 180, {"rx": -12.0}); M("E6", "perchero", 6.4, 3.0, 0); M("E6", "silla", 2.2, 5.9, 0, {"mov": true, "id": "silla_e6"})
	O("cinta_4", "cinta", "E6", 2.4, 0.96, 6.75, 170, {"n": 4})
	# tunel oeste
	L("E7", "jaula", 28, 1.3, 0, {"muerta": true}); L("E7", "jaula", 3.0, 1.3, 0, {"i": 0.6}); M("E7", "tubos:30", 15, 0.32, 0, {"y": 2.2, "col": false}); M("E7", "silla", 2.2, 1.3, 90, {"id": "silla_e7"})

# --- F. Restringido --------------------------------------------------------
static func _restringido() -> void:
	for i in 2: L("F0", "tubo", 2.6 + i * 5.2, 1.5)
	C("F0", "N", 3.4, 1.5, "w_nohabia", 2.6); C("F0", "S", 7.4, 0.95, "mural_manos", 3.0)
	M("F0", "banca", 9.4, 0.5, 0)
	for i in 3: L("F1", "aplique", 0.13 if i % 2 == 0 else 2.87, 3.0 + i * 6.6, 90 if i % 2 == 0 else -90, {"y": 1.95, "i": 0.75})
	for i in 7: C("F1", "W", 2.0 + i * 2.6, 1.5, "foto_%s" % ["vestibulo", "comedor", "nueve", "vestibulo", "comedor", "nueve", "vestibulo"][i], 0.34, {"rz": [0, 1, -1, 2, -2, 6, 180][i]})
	# replica del vestibulo: todo en espejo y un poco mas pequeno
	L("F2", "tubo", 3, 3); L("F2", "tubo", 9, 3); L("F2", "tubo", 3, 7.5); L("F2", "tubo", 9, 7.5)
	M("F2", "mostrador", 2.9, 6.8, 90, {"esc": 0.94}); PM("F2", "W", 7.6, 2.6, "reloj_1901", {"esc": 1.6}); for i in 4: M("F2", "silla", 11.4, 1.4 + i * 0.72, 90)
	M("F2", "sofa", 7.4, 0.75, 180); M("F2", "sillon", 9.4, 1.5, 200); M("F2", "maleta", 10.9, 9.1, -60); M("F2", "alfombra:2.2:3.4", 6, 8.0, 0, {"col": false}); M("F2", "planta", 10.9, 5.0, 0); C("F2", "E", 6.8, 1.75, "c_actividades", 1.25); C("F2", "N", 2.4, 1.6, "c_sectores_f", 0.8); M("F2", "silla_ruedas", 1.3, 1.4, 40)
	O("visitas2", "nota", "F2", 3.0, 1.045, 6.6, 90, {"img": "n_visitas2", "nombre": "Registro de visitas", "w": 0.36})
	# replica de la 9
	L("F3", "plafon", 3, 4); M("F3", "cama", 1.2, 6.6, 180); M("F3", "colchon:rojo", 1.2, 6.6, 180, {"col": false}); M("F3", "almohada_c", 1.2, 7.4, 180, {"y": 0.62, "col": false}); M("F3", "cama", 4.8, 6.6, 180); M("F3", "colchon:azul", 4.8, 6.6, 180, {"col": false}); M("F3", "almohada_c", 4.8, 7.4, 180, {"y": 0.62, "col": false}); M("F3", "pupitre", 0.8, 1.0, 90); M("F3", "silla_esc", 1.5, 1.0, -90); M("F3", "repisa", 3.0, 7.55, 180); M("F3", "alfombra:1.8:1.4", 3.0, 4.6, 0, {"col": false})
	OP("corcho", "corcho", "F3", "N", 3.0, 1.5)
	# monitores
	L("F4", "tv_luz", 4.5, 1.2, 0, {"y": 1.3, "i": 0.9}); for i in 3:
		for j in 3: M("F4", "monitor:%d" % (i * 3 + j), 3.6 + i * 0.75, 0.55, 0, {"y": 0.45 + j * 0.5, "col": false})
	M("F4", "estanteria", 3.75, 0.4, 0, {"y": 0.0}); M("F4", "estanteria", 5.0, 0.4, 0); M("F4", "sillon", 4.4, 3.0, 180); M("F4", "mesa_lat", 3.3, 3.0, 0); M("F4", "grabadora", 3.3, 3.0, 0, {"y": 0.55, "col": false}); C("F4", "E", 4.0, 1.5, "w_palotes", 2.4); C("F4", "S", 4.6, 1.5, "plano_mod", 1.4)
	# recuento
	L("F5", "foco", 10, 9, 0, {"y": 5.6, "i": 3.0}); L("F5", "bombilla", 10, 9, 0, {"y": 5.6, "i": 7.0, "oculta": true})
	for k in 4: L("F5", "jaula", 4.0 + (k % 2) * 12, 4.0 + int(k / 2.0) * 10, 0, {"i": 1.3})
	L("F5", "aplique", 10, 17.87, 180, {"g": 1, "y": 2.4, "i": 0.3}); salas.F5.cg = Color(1.0, 0.25, 0.15)
	M("F5", "sillas_recuento", 10, 9, 0, {"col": false}); O("micro", "micro", "F5", 10, 0, 9, 0, {"col": true}); C("F5", "N", 10, 2.4, "w_numero", 3.4); C("F5", "W", 9, 1.6, "w_palotes", 4.4); C("F5", "E", 9, 1.6, "w_palotes", 4.4); PM("F5", "N", 4.0, 3.6, "altavoz", {"id": "alt_f5"}); PM("F5", "N", 16.0, 3.6, "altavoz", {})

# --- G. Exterior -----------------------------------------------------------
static func _exterior() -> void:
	# locales a EXT: x+56, z+36
	L("EXT", "farola", 56 + 4.2, 36 + 17.5, 0, {"y": 3.5, "i": 7.0}); L("EXT", "farola_x", 56 - 14, 36 + 35, 0, {"y": 3.5}); L("EXT", "farola", 56 + 4.2, 36 + 44, 0, {"y": 3.5, "i": 6.0, "g": 0})
	L("EXT", "luna", 0, 0, 0, {"g": 1}); L("EXT", "aplique_ext", 56 + 2.0, 36 + 12.14, 0, {"y": 2.7, "i": 3.0})
	var q := func(m: String, x: float, z: float, r := 0.0, o := {}): M("EXT", m, x + 56, z + 36, r, o)
	q.call("auto", -11, 28, 8); q.call("farola", 4.2, 17.5, 90); q.call("farola", -14, 35, 20); q.call("farola", 4.2, 44, 90)
	q.call("banca", -5.2, 14.2, 90, {"mov": true, "id": "banca_ext"}); q.call("banca", 5.2, 14.2, -90); q.call("columpio", -17, -5, 0, {"id": "columpio"}); q.call("tobogan", -23, -4.6, 90); q.call("pelota_d", -14.2, -3.4, 0, {"col": false}); q.call("arenero", -9.5, -5.5, 0)
	q.call("tocon", -30, 20, 0); q.call("tronco", -38, 24, 40); q.call("tocon", 24, 26, 30); q.call("bidon2", -26.6, 27.2, 0); q.call("llanta", 14.8, 36.4, 90, {"rx": -80.0}); q.call("cartel_ent", 3.4, 48.5, 180); q.call("basura", 9.4, 13.0, 0); q.call("basura", 10.1, 13.1, 70); q.call("contenedor", 11.6, 13.3, 0); q.call("ramas", 7, 25, 20, {"col": false}); q.call("ramas", -20, 18, 80, {"col": false}); q.call("silla_ruedas", -39.5, 2, 100, {"mov": true, "id": "ruedas_ext"})
	q.call("reja_i", 0, 52, 0, {"id": "verja_i", "esc": 1.0}); q.call("reja_d", 0, 52, 0, {"id": "verja_d", "esc": 1.0}); q.call("pilares_verja", 0, 52, 0); q.call("torre_luz", 34, 62, 180, {"id": "edificio_lejano", "col": false})
	C("EXT", "N", 0, 0, "c_actividades", 0.01)
	# caseta
	L("G1", "bombilla", 2, 2, 0, {"i": 0.8}); M("G1", "escritorio_m", 2.0, 0.5, 0); M("G1", "silla", 2.0, 1.4, 180, {"mov": true, "id": "silla_g1"}); M("G1", "radio", 2.4, 0.45, 5, {"y": 0.83, "col": false}); M("G1", "archivador", 3.5, 2.6, -90); C("G1", "E", 1.2, 1.5, "c_sectores", 0.45)
	# cobertizo
	M("G2", "rack", 0.6, 1.4, 90); M("G2", "carretilla", 5.2, 0.7, -30); M("G2", "escoba", 0.5, 3.2, 90, {"col": false}); M("G2", "caja_carton", 2.6, 0.6, 0); M("G2", "llanta", 3.6, 0.5, 0, {"rx": -10.0}); M("G2", "mecedora", 2.6, 3.4, 60, {"mov": true, "id": "mecedora_g2"}); M("G2", "cajon", 0.7, 4.3, 90); C("G2", "S", 2.6, 1.5, "w_puerta", 1.6)
	O("dib7", "dibujo", "G2", 2.62, 0.52, 3.42, 60, {"img": "d_7", "nombre": "Dibujo: ya viene", "w": 0.36})
