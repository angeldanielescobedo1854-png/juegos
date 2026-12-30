extends SceneTree
## Convierte los GLB de origen en mallas .res con LOD automaticos. godot --headless -s tools/importar_modelos.gd
func _init() -> void:
	DirAccess.make_dir_recursive_absolute("res://assets/modelos")
	var d := DirAccess.get_files_at("res://assets/models_src"); var n := 0
	for f in d:
		if not f.ends_with(".glb"): continue
		var g := GLTFDocument.new(); var st := GLTFState.new(); st.handle_binary_image = GLTFState.HANDLE_BINARY_DISCARD_TEXTURES
		if g.append_from_file("res://assets/models_src/" + f, st) != OK: push_error(f); continue
		var im := ImporterMesh.new(); var k := f.get_basename()
		for gm in st.get_meshes():
			var s: ImporterMesh = gm.mesh
			for i in s.get_surface_count():
				var a: Array = s.get_surface_arrays(i); var mt := s.get_surface_material(i)
				var vis: String = mt.resource_name if mt else k
				if a[Mesh.ARRAY_TANGENT] == null and a[Mesh.ARRAY_TEX_UV] != null:
					var t := SurfaceTool.new(); t.create_from_arrays(a); t.generate_tangents(); a = t.commit_to_arrays()
				var nm := "prop:" + vis
				if k.begins_with("figura"): nm = "presencia"
				if k.begins_with("mano"): nm = "piel"
				if k == "manga": nm = "manga"
				if k == "oso": nm = "peluche"
				im.add_surface(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, null, nm)
		im.generate_lods(60, 25, [])
		var m := im.get_mesh()
		ResourceSaver.save(m, "res://assets/modelos/%s.res" % k, ResourceSaver.FLAG_COMPRESS); n += 1
	print("modelos: ", n); quit()
