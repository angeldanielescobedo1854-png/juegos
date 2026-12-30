extends Node
func _ready() -> void:
	for f in DirAccess.get_files_at("res://scripts"): if f.ends_with(".gd"): load("res://scripts/" + f)
	get_tree().quit()
