extends Node
## Estado de la partida: progreso, inventario, documentos y guardado.
signal cambio(que: String)
signal aviso(texto: String)
signal documento(d: Dictionary)
const RUTA := "user://partida.json"
const RUTA_MEM := "user://memoria.json"
var marcas := {}
var inventario: Array = []      # ids de objetos
var documentos: Array = []      # ids
var fichas := {}                # id -> datos del objeto
var energia := 0
var puertas := {}
var salas := {}                 # visitas por sala
var tiempo := 0.0
var pos := Vector3.ZERO
var giro := Vector2.ZERO
var movidos := {}               # objetos desplazados entre visitas
var memoria := {"vistos": {}, "finales": [], "partidas": 0} # persiste entre partidas

func _ready() -> void:
	Plano.preparar()
	for o in Plano.objetos: fichas[o.id] = o
	var t := _lee(RUTA_MEM); if not t.is_empty(): memoria.merge(t, true)

func nueva() -> void:
	marcas = {}; inventario = []; documentos = []; energia = 0; puertas = {}; salas = {}; tiempo = 0.0; movidos = {}; pos = Vector3(0.4, 0.05, 49.2); giro = Vector2(0, 0)
	memoria.partidas += 1; guarda_memoria()

func hay() -> bool: return FileAccess.file_exists(RUTA)
func m(k: String) -> bool: return marcas.get(k, false)
func marca(k: String, x = true) -> void:
	if marcas.get(k) == x: return
	marcas[k] = x; cambio.emit(k)

func tiene(id: String) -> bool: return id in inventario
func dibujos() -> int:
	var n := 0
	for d in documentos: if d.begins_with("dib"): n += 1
	return n

func guardar() -> void:
	if m("final"): return
	var d := {"marcas": marcas, "inv": inventario, "docs": documentos, "energia": energia, "puertas": puertas, "salas": salas, "tiempo": tiempo, "pos": [pos.x, pos.y, pos.z], "giro": [giro.x, giro.y], "movidos": movidos}
	var f := FileAccess.open(RUTA, FileAccess.WRITE); if f: f.store_string(JSON.stringify(d)); cambio.emit("guardado")

func cargar() -> bool:
	var d := _lee(RUTA)
	if d.is_empty(): return false
	marcas = d.marcas; inventario = d.inv; documentos = d.docs; energia = int(d.energia); puertas = d.puertas; salas = d.salas; tiempo = d.tiempo; pos = Vector3(d.pos[0], d.pos[1], d.pos[2]); giro = Vector2(d.giro[0], d.giro[1]); movidos = d.movidos
	return true

func borra() -> void:
	if hay(): DirAccess.remove_absolute(RUTA)

func guarda_memoria() -> void:
	var f := FileAccess.open(RUTA_MEM, FileAccess.WRITE); if f: f.store_string(JSON.stringify(memoria))

func _lee(r: String) -> Dictionary:
	if not FileAccess.file_exists(r): return {}
	var j = JSON.parse_string(FileAccess.get_file_as_string(r)); return j if j is Dictionary else {}

## una linea discreta en el inventario; nunca en pantalla
func pendiente() -> String:
	if not m("linterna"): return "Entrar. La carta decía que la puerta estaría abierta."
	if not tiene("llave_oficina"): return "La oficina de recepción está cerrada. Alguien guardaría las llaves: el vigilante dormía en la 1."
	if not tiene("llave_recreo"): return "Abrir la oficina de recepción."
	if energia == 0 and not tiene("fusible"): return "Al panel de la oficina le falta un fusible. La nota habla de JUGUETES, en Recreo."
	if energia == 0: return "Poner el fusible en el panel de la oficina."
	if not tiene("llave_tecnica"): return "Medicina ya tiene luz. La llave de la zona técnica debe de estar en el archivo."
	if energia < 2: return "Bajar por la escalera de Medicina y arrancar el generador. Hay un cartel con los pasos."
	if not m("recuento"): return "En el pasillo de colores de Recreo había una puerta blanca que daba a un muro." if not m("vio_f") else "Encontrar la sala de recuento."
	return "Salir por la recepción. Por la que sea."
