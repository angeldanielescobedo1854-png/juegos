extends Node
## Preferencias del jugador. Se guardan aparte de la partida.
signal cambiado(clave: String)
const RUTA := "user://ajustes.cfg"
var v := {"calidad": 1, "escala": 1.0, "fov": 72.0, "brillo": 1.0, "bloom": true, "desenfoque": false, "grano": true, "balanceo": 1.0, "fps": 60, "distancia": 1.0,
	"sens": 1.0, "sens_tactil": 1.0, "invertir": false, "correr_fijo": false, "agachar_fijo": true, "subtitulos": true, "tam_sub": 1.0, "resolucion_auto": true,
	"vol_general": 0.9, "vol_ambiente": 1.0, "vol_efectos": 1.0, "vol_voces": 1.0, "vol_musica": 0.8,
	"tactil": "auto", "tam_botones": 1.0, "op_botones": 0.55, "pos_botones": {},
	"gatillos_inv": false, "vr": false, "vr_ipd": 63.0, "vr_altura": 175.0, "vr_camara": false}
var movil := false
var primera_vez := true

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	movil = OS.has_feature("mobile") or OS.has_feature("web_android") or OS.has_feature("web_ios")
	var c := ConfigFile.new()
	if c.load(RUTA) == OK:
		primera_vez = false
		for k in v: v[k] = c.get_value("a", k, v[k])
	else:
		if movil: v.calidad = 0; v.escala = 0.8; v.fov = 68.0; v.fps = 60
		else:
			var g := RenderingServer.get_video_adapter_name().to_lower()
			for p in ["intel", "llvmpipe", "swiftshader", "uhd", "microsoft"]: if p in g: v.calidad = 0; break
			for p in ["rtx", "gtx 1", "radeon rx", "apple m"]: if p in g: v.calidad = 2; break
	aplicar_audio(); Engine.max_fps = v.fps

func pon(k: String, x) -> void:
	v[k] = x; cambiado.emit(k)
	if k.begins_with("vol_"): aplicar_audio()
	if k == "fps": Engine.max_fps = x
	guardar()

func tactil() -> bool: return v.tactil == "si" or (v.tactil == "auto" and movil)

func aplicar_audio() -> void:
	for e in [["Master", "vol_general"], ["Ambiente", "vol_ambiente"], ["Efectos", "vol_efectos"], ["Voces", "vol_voces"], ["Musica", "vol_musica"]]:
		var i := AudioServer.get_bus_index(e[0])
		if i >= 0: AudioServer.set_bus_volume_db(i, linear_to_db(maxf(v[e[1]], 0.0001)))

func guardar() -> void:
	var c := ConfigFile.new()
	for k in v: c.set_value("a", k, v[k])
	c.save(RUTA)
