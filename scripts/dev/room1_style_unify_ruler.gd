extends RefCounted

## Use the review camera's projection at the gameplay station. A floor or lid
## texel has two different projected dimensions at a grazing viewing angle.
static func footprint(camera: Camera3D, center: Vector3, u: Vector3, v: Vector3) -> Dictionary:
	var screen := camera.unproject_position(center)
	return {
		"center_screen": [screen.x, screen.y],
		"u_screen_px": screen.distance_to(camera.unproject_position(center + u)),
		"v_screen_px": screen.distance_to(camera.unproject_position(center + v)),
		"u_texels_per_m": 1.0 / u.length(),
		"v_texels_per_m": 1.0 / v.length(),
	}


static func face(camera: Camera3D, mesh: MeshInstance3D, surface: int, size: Vector2) -> Dictionary:
	var data := mesh.mesh.surface_get_arrays(surface)
	var vertices: PackedVector3Array = data[Mesh.ARRAY_VERTEX]
	var uv: PackedVector2Array = data[Mesh.ARRAY_TEX_UV]
	var normals: PackedVector3Array = data[Mesh.ARRAY_NORMAL]
	var indices: PackedInt32Array
	if data[Mesh.ARRAY_INDEX] != null:
		indices = data[Mesh.ARRAY_INDEX]
	if indices.is_empty():
		indices.resize(vertices.size())
		for i in vertices.size():
			indices[i] = i
	var largest := 0.0
	var result := {}
	for start in range(0, indices.size(), 3):
		var i := indices[start]
		var j := indices[start + 1]
		var k := indices[start + 2]
		var p := mesh.to_global(vertices[i])
		var q := mesh.to_global(vertices[j])
		var r := mesh.to_global(vertices[k])
		var center := (p + q + r) / 3
		var normal := mesh.global_basis.inverse().transposed() * (normals[i] + normals[j] + normals[k])
		if normal.dot(camera.global_position - center) <= 0:
			continue
		var duv1 := uv[j] - uv[i]
		var duv2 := uv[k] - uv[i]
		var determinant := duv1.cross(duv2)
		if absf(determinant) < 0.000001:
			continue
		var a := camera.unproject_position(p)
		var area := absf((camera.unproject_position(q) - a).cross(camera.unproject_position(r) - a))
		if area <= largest:
			continue
		largest = area
		var u := ((q - p) * duv2.y - (r - p) * duv1.y) / (determinant * size.x)
		var v := ((r - p) * duv1.x - (q - p) * duv2.x) / (determinant * size.y)
		result = footprint(camera, center, u, v)
		result["triangle_index"] = start / 3
	return result


static func measure(room: Node, camera: Camera3D, out_dir: String) -> void:
	var pixel: float = room.paper_hero.pixel_size
	var sprite: Sprite3D = room.paper_hero
	var hero := footprint(camera, sprite.global_position, sprite.global_basis.x * pixel, sprite.global_basis.y * pixel)
	var results := {
		"hero": hero,
		"wall": footprint(camera, Vector3(7.1875, 1.7, -9.295), Vector3.RIGHT/55.0, Vector3.UP/55.0),
		"floor": footprint(camera, Vector3(8.775, 0, -4.75), Vector3.RIGHT/55.0, Vector3.BACK/55.0),
	}
	# r19 hides the legacy Pods/P15 node and installs the live v8 instance
	# under P15_StandardV8; use the room's authoritative runtime registry.
	var pod: Node = room.room_pods["P15"]
	for binding: Dictionary in room.room_pod_finishes["P15"].entries:
		if binding.role in ["lid", "shell_side", "shell_end"]:
			var mesh := pod.get_model_root().find_child(binding.mesh, true, false) as MeshInstance3D
			var texture: Texture2D = binding.material.get_shader_parameter("color_map")
			results[binding.role] = face(camera, mesh, binding.surface, texture.get_size())
	var file := FileAccess.open(out_dir + "projection.json", FileAccess.WRITE)
	file.store_string(JSON.stringify(results, "\t", true, true))
