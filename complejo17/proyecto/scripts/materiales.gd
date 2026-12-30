class_name Materiales
## Biblioteca de materiales. Cada material se crea una vez y se comparte.
## El nivel de calidad se inyecta como #define: en Bajo no se leen mapas de normales ni reflejos.

static var calidad := 1
static var tex_estado: ImageTexture
static var tex_ids: ImageTexture
static var tex_vol: ImageTexture3D
static var tex_lm: Texture2D
static var _sh := {}
static var _mat := {}
static var _info := {}

const T := "res://assets/tex/"
# base, bajo, escala, alto, bajo, zocalo, pelado, humedad, mugre
const PAREDES := {
	"verde_oliva": ["yeso", "yeso_roto", 0.5, Color(0.80, 0.79, 0.66), Color(0.27, 0.36, 0.29), 1.22, 0.52, 0.62, 0.8],
	"verde_f": ["yeso", "hormigon", 0.5, Color(0.86, 0.85, 0.71), Color(0.27, 0.38, 0.30), 1.22, 0.0, 0.05, 0.25],
	"ocre": ["yeso", "yeso_roto", 0.5, Color(0.78, 0.71, 0.55), Color(0.40, 0.29, 0.18), 1.1, 0.38, 0.5, 0.8],
	"crema": ["yeso", "yeso_roto", 0.5, Color(0.80, 0.75, 0.60), Color(0.50, 0.36, 0.22), 1.1, 0.5, 0.66, 0.8],
	"crema_f": ["yeso", "hormigon", 0.5, Color(0.84, 0.80, 0.68), Color(0.56, 0.46, 0.32), 1.1, 0.0, 0.0, 0.2],
	"azulejo": ["azulejo", "hormigon", 1.0, Color(0.90, 0.92, 0.86), Color(0.72, 0.80, 0.74), 1.5, 0.30, 0.55, 1.0],
	"papel70": ["papel", "yeso_roto", 0.72, Color(0.84, 0.80, 0.74), Color(0.36, 0.25, 0.17), 0.86, 0.36, 0.66, 0.8],
	"papel_f": ["papel", "yeso", 0.72, Color(0.95, 0.88, 0.80), Color(0.36, 0.24, 0.16), 0.86, 0.0, 0.0, 0.2],
	"azul_gris": ["yeso", "yeso_roto", 0.5, Color(0.62, 0.68, 0.68), Color(0.28, 0.34, 0.38), 1.0, 0.42, 0.5, 0.8],
	"rosa": ["yeso", "yeso_roto", 0.5, Color(0.80, 0.66, 0.58), Color(0.48, 0.32, 0.30), 0.9, 0.42, 0.5, 0.8],
	"mural": ["yeso", "yeso_roto", 0.5, Color(0.80, 0.74, 0.54), Color(0.30, 0.46, 0.46), 0.95, 0.40, 0.5, 0.8],
	"granate": ["yeso", "ladrillo", 0.5, Color(0.58, 0.50, 0.42), Color(0.30, 0.11, 0.09), 1.5, 0.42, 0.6, 0.8],
	"clinica": ["yeso", "hormigon", 0.5, Color(0.78, 0.83, 0.80), Color(0.38, 0.54, 0.51), 1.3, 0.40, 0.55, 0.8],
	"gris": ["yeso", "hormigon", 0.5, Color(0.58, 0.60, 0.58), Color(0.32, 0.35, 0.36), 1.2, 0.36, 0.5, 0.8],
	"hormigon": ["hormigon", "ladrillo", 0.4, Color(0.80, 0.79, 0.74), Color(1, 1, 1), 0.0, 0.10, 0.85, 1.0],
	"ladrillo": ["ladrillo", "hormigon", 0.5, Color(0.72, 0.66, 0.60), Color(0.42, 0.44, 0.40), 1.3, 0.16, 0.7, 1.0],
	"tablas": ["tablas", "madera", 0.6, Color(0.85, 0.78, 0.68), Color(1, 1, 1), 0.0, 0.0, 0.5, 1.0],
}
# base, escala, color, mugre, mojado, brillo
const SUELOS := {
	"damero": ["suelo_damero", 0.42, Color(0.74, 0.74, 0.70), 0.85, 0.06, 0.55], "loseta": ["suelo_loseta", 0.55, Color(1.15, 1.15, 1.08), 0.6, 0.20, 0.4],
	"lino": ["suelo_lino", 0.5, Color(0.66, 0.60, 0.52), 0.85, 0.0, 0.45], "lino2_marron": ["suelo_lino2", 0.6, Color(0.62, 0.43, 0.30), 0.9, 0.0, 0.4],
	"lino2_verde": ["suelo_lino2", 0.6, Color(0.48, 0.60, 0.53), 0.85, 0.05, 0.65], "madera": ["madera", 0.55, Color(1.25, 1.15, 1.05), 0.7, 0.0, 0.25],
	"moqueta": ["moqueta", 0.7, Color(1.5, 1.2, 1.0), 0.6, 0.0, 0.0], "horm": ["suelo_horm", 0.4, Color(1.25, 1.22, 1.15), 0.7, 0.24, 0.25], "chapa": ["chapa", 0.8, Color(1.2, 1.15, 1.1), 0.7, 0.05, 0.3],
}
const TECHOS := {"placa_f": ["placa", 0.8333, Color(0.86, 0.86, 0.80), 0.1, 0.0], "yeso_f": ["yeso", 0.4, Color(0.80, 0.78, 0.70), 0.1, 0.0], "placa": ["placa", 0.8333, Color(0.80, 0.80, 0.75), 0.75, 0.22], "yeso_techo": ["yeso", 0.4, Color(0.72, 0.70, 0.63), 0.8, 0.50], "horm_techo": ["hormigon", 0.35, Color(0.60, 0.59, 0.56), 0.8, 0.1], "tablas_techo": ["tablas", 0.5, Color(0.7, 0.62, 0.54), 0.4, 0.0]}
# tex, escala uv, color, rugosidad, metal, modos
const LISOS := {
	"madera": ["madera", 0.8, Color(1.25, 1.1, 0.95), 1.0, 0.0], "madera_clara": ["madera", 0.9, Color(2.1, 1.75, 1.35), 0.9, 0.0], "puerta_madera": ["madera", 0.5, Color(1.55, 1.18, 0.86), 0.75, 0.0],
	"tablas": ["tablas", 0.8, Color(1.0, 0.92, 0.8), 1.0, 0.0], "contra": ["tablas", 0.7, Color(1.9, 1.5, 1.1), 1.0, 0.0],
	"metal_verde": ["metal_verde", 0.6, Color(1.15, 1.1, 1.05), 0.8, 0.3], "oxido": ["metal_oxido", 0.7, Color(0.52, 0.44, 0.38), 1.0, 0.4], "metal_gris": ["metal_oxido", 0.35, Color(0.42, 0.45, 0.45), 0.7, 0.5],
	"acero": ["", 1.0, Color(0.42, 0.43, 0.42), 0.35, 0.8], "cromo": ["", 1.0, Color(0.55, 0.56, 0.55), 0.2, 0.9], "negro": ["", 1.0, Color(0.035, 0.035, 0.035), 0.55, 0.0], "goma": ["", 1.0, Color(0.05, 0.05, 0.05), 0.9, 0.0],
	"blanco": ["yeso", 0.7, Color(0.86, 0.88, 0.84), 0.45, 0.0], "loza": ["azulejo", 0.02, Color(0.98, 0.98, 0.94), 0.22, 0.0], "clinica": ["yeso", 0.5, Color(0.58, 0.68, 0.64), 0.5, 0.0], "plastico": ["", 1.0, Color(0.62, 0.60, 0.50), 0.5, 0.0],
	"hormigon": ["hormigon", 0.4, Color(0.85, 0.84, 0.79), 1.0, 0.0], "suelo_horm": ["suelo_horm", 0.4, Color(1.25, 1.22, 1.15), 1.0, 0.0], "ladrillo": ["ladrillo", 0.5, Color(0.78, 0.74, 0.70), 1.0, 0.0], "ladrillo_pared": ["ladrillo", 0.62, Color(1.0, 0.92, 0.86), 1.0, 0.0],
	"tela_beige": ["yeso", 1.6, Color(0.62, 0.56, 0.44), 1.0, 0.0], "tela_gris": ["yeso", 1.6, Color(0.40, 0.40, 0.39), 1.0, 0.0], "tela_azul": ["yeso", 1.6, Color(0.20, 0.27, 0.36), 1.0, 0.0], "tela_rojo": ["yeso", 1.6, Color(0.42, 0.10, 0.08), 1.0, 0.0], "tela_blanco": ["yeso", 1.6, Color(0.74, 0.72, 0.66), 1.0, 0.0], "tela_verde": ["yeso", 1.6, Color(0.26, 0.34, 0.27), 1.0, 0.0],
	"rojo": ["yeso", 0.6, Color(0.62, 0.15, 0.12), 0.6, 0.0], "azul": ["yeso", 0.6, Color(0.17, 0.30, 0.50), 0.6, 0.0], "amarillo": ["yeso", 0.6, Color(0.80, 0.60, 0.16), 0.6, 0.0], "verde": ["yeso", 0.6, Color(0.20, 0.42, 0.26), 0.6, 0.0], "naranja": ["yeso", 0.6, Color(0.76, 0.36, 0.12), 0.6, 0.0], "blancop": ["yeso", 0.6, Color(0.88, 0.87, 0.80), 0.6, 0.0],
	"laton": ["", 1.0, Color(0.52, 0.40, 0.20), 0.35, 0.7], "asfalto": ["asfalto", 0.25, Color(0.85, 0.85, 0.88), 1.0, 0.0], "bosque": ["bosque", 0.3, Color(0.85, 0.85, 0.8), 1.0, 0.0], "corteza": ["corteza", 1.0, Color(0.55, 0.52, 0.48), 1.0, 0.0], "alfombra": ["moqueta", 1.0, Color(2.6, 1.1, 0.8), 1.0, 0.0], "cristal_negro": ["", 1.0, Color(0.02, 0.025, 0.03), 0.08, 0.0], "arena": ["suelo_horm", 0.8, Color(2.0, 1.75, 1.3), 1.0, 0.0],
	"piel": ["yeso", 3.0, Color(0.33, 0.245, 0.205), 0.75, 0.0], "manga": ["moqueta", 1.0, Color(0.75, 0.74, 0.68), 1.0, 0.0],
	"presencia": ["", 1.0, Color(0.020, 0.018, 0.018), 0.95, 0.0], "peluche": ["moqueta", 6.0, Color(4.2, 2.7, 1.6), 1.0, 0.0],
}

static func shader(nombre: String, defs: Array = [], modos := "") -> Shader:
	var k := "%s|%s|%s|%d" % [nombre, ",".join(defs), modos, calidad]
	if _sh.has(k): return _sh[k]
	var c: String = load("res://shaders/%s.gdshader" % nombre).code
	var d := "#define CALIDAD %d\n" % calidad
	for x in defs: d += "#define %s\n" % x
	c = c.replace("//@CALIDAD", d).replace("/*@MODOS*/", modos)
	var s := Shader.new(); s.code = c; _sh[k] = s; return s

static func _luz(m: ShaderMaterial) -> void:
	m.set_shader_parameter("estado", tex_estado); m.set_shader_parameter("ids", tex_ids); m.set_shader_parameter("volumen", tex_vol)

static func tx(n: String) -> Texture2D:
	for e in [".jpg", ".png"]:
		if ResourceLoader.exists(n + e): return load(n + e)
	push_warning("textura ausente: " + n); return null

static func superficie(clase: String, n: String) -> ShaderMaterial:
	var k := clase + ":" + n
	if _mat.has(k): return _mat[k]
	var m := ShaderMaterial.new(); m.shader = shader("superficie"); _luz(m); m.set_shader_parameter("luzmapa", tex_lm); m.set_shader_parameter("suciedad", tx(T + "suciedad"))
	var p := {}
	match clase:
		"pared":
			var d: Array = PAREDES[n]; p = {"modo": 0, "base_c": tx(T + d[0] + "_c"), "base_n": tx(T + d[0] + "_n"), "bajo_c": tx(T + d[1] + "_c"), "escala": d[2], "color_alto": d[3], "color_bajo": d[4], "zocalo": d[5], "pelado": d[6], "humedad": d[7], "mugre": d[8]}
		"suelo":
			var d: Array = SUELOS[n]; p = {"modo": 1, "base_c": tx(T + d[0] + "_c"), "base_n": tx(T + d[0] + "_n"), "bajo_c": tx(T + "hormigon_c"), "escala": d[1], "color_alto": d[2], "mugre": d[3], "mojado": d[4], "brillo": d[5]}
		"techo":
			var d: Array = TECHOS[n]; p = {"modo": 2, "base_c": tx(T + d[0] + "_c"), "base_n": tx(T + d[0] + "_n"), "bajo_c": tx(T + "hormigon_c"), "escala": d[1], "color_alto": d[2], "humedad": d[3], "pelado": d[4]}
	for q in p: m.set_shader_parameter(q, p[q])
	_mat[k] = m; return m

## clave: "liso", "liso|PUERTA", "prop:clave", "papel:img", "luz:g", "vidrio", "agua", "charco"
static func de(k: String) -> Material:
	if _mat.has(k): return _mat[k]
	var m := ShaderMaterial.new(); _mat[k] = m
	var a := k.split("|"); var n := a[0]; var extra := a[1] if a.size() > 1 else ""
	if n.begins_with("luz:"):
		m.shader = shader("emisor"); _luz(m); m.set_shader_parameter("grupo", int(n.get_slice(":", 1))); m.set_shader_parameter("fuerza", float(n.get_slice(":", 2)) if n.get_slice_count(":") > 2 else 2.2)
	elif n.begins_with("haz:"):
		m.shader = shader("haz"); _luz(m); m.set_shader_parameter("ruido", tx(T + "suciedad")); m.set_shader_parameter("grupo", int(n.get_slice(":", 1))); m.set_shader_parameter("fuerza", float(n.get_slice(":", 2)))
	elif n == "vidrio" or n == "espejo" or n == "vidrio_claro":
		m.shader = shader("vidrio"); _luz(m); m.set_shader_parameter("tex", tx(T + "vidrio")); m.set_shader_parameter("opaco", 1.0 if n == "vidrio" else 0.45); m.set_shader_parameter("espejo", 0.85 if n == "espejo" else 0.0)
	elif n == "agua" or n == "charco":
		m.shader = shader("agua"); _luz(m); m.set_shader_parameter("ruido", tx(T + "suciedad")); m.set_shader_parameter("charco", n == "charco"); m.render_priority = -1
	elif n.begins_with("papel:"):
		var img := n.trim_prefix("papel:"); var t := papel(img); var al: bool = t != null and (img.begins_with("w_") or img in ["mancha", "chorreo", "n_pasillo", "simbolo"])
		m.shader = shader("objeto", ["MEZCLA"] if al else [], ", depth_draw_never" if al else ""); _luz(m); m.set_shader_parameter("tex_c", t); m.set_shader_parameter("rug", 0.9); m.set_shader_parameter("tinte", Color(0.86, 0.85, 0.82))
	elif n.begins_with("prop:"):
		_carga_info(); var c := n.trim_prefix("prop:"); var i: Dictionary = _info.mats.get(c, {"tex": 0, "ntex": 0, "color": [0.5, 0.5, 0.5, 1], "rough": 0.6, "metal": 0.0})
		m.shader = shader("objeto", (["RECORTE", "CARAS"] if i.tex == 2 else []), ", cull_disabled" if i.tex == 2 else ""); _luz(m)
		if i.tex: m.set_shader_parameter("tex_c", tx("res://assets/props/%s_c" % c))
		if i.ntex: m.set_shader_parameter("tex_n", tx("res://assets/props/%s_n" % c)); m.set_shader_parameter("con_n", true)
		var col := Color(i.color[0], i.color[1], i.color[2]); m.set_shader_parameter("tinte", Color(0.92, 0.90, 0.86) if i.tex else (Color(0.10, 0.12, 0.12) if i.alpha == "BLEND" else col))
		m.set_shader_parameter("rug", 1.0 if i.ntex else maxf(i.rough, 0.15)); m.set_shader_parameter("metal", minf(i.metal, 0.6))
	elif n == "rama" or n == "hierba" or n == "malla":
		m.shader = shader("objeto", ["RECORTE", "CARAS"] + (["VIENTO"] if n != "malla" else ["POR_NORMAL"]), ", cull_disabled"); _luz(m); m.set_shader_parameter("tex_c", tx(T + n)); m.set_shader_parameter("tinte", Color(0.8, 0.85, 0.8))
	else:
		var d: Array = LISOS[n]; m.shader = shader("objeto", ["POR_NORMAL"] if extra == "PUERTA" else []); _luz(m)
		if d[0] != "": m.set_shader_parameter("tex_c", tx(T + d[0] + "_c")); m.set_shader_parameter("tex_n", tx(T + d[0] + "_n")); m.set_shader_parameter("con_n", true)
		m.set_shader_parameter("uvesc", d[1]); m.set_shader_parameter("rug", d[3]); m.set_shader_parameter("metal", d[4])
		var c: Color = d[2]; m.set_shader_parameter("tinte", c)
	return m

static func papel(img: String) -> Texture2D:
	if img in ["mancha", "chorreo"]: return tx(T + img)
	return tx("res://assets/papel/" + img)

static func _carga_info() -> void:
	if _info.is_empty(): _info = JSON.parse_string(FileAccess.get_file_as_string("res://assets/props/info.json"))

static func dims(m: String) -> Array:
	_carga_info(); return _info.dims.get(m, [])

static func recalidad(c: int) -> void:
	if c == calidad: return
	calidad = c
	# mismas instancias, shader de la nueva calidad
	for k in _mat:
		var m: ShaderMaterial = _mat[k]; var viejo: Shader = m.shader
		for s in _sh:
			if _sh[s] == viejo:
				var p: PackedStringArray = s.split("|"); m.shader = shader(p[0], Array(p[1].split(",", false)), p[2]); break
