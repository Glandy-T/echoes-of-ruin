extends "res://docs/art/experiments/room1_direction_d_whole_v1/runtime/review.gd"

const REFINEMENT := "res://docs/art/experiments/room1_direction_d_whole_v2/"
const FACE_LIGHT := preload("res://docs/art/experiments/room1_direction_d_whole_v2/runtime/hero.gdshader")
const ROOM_EXPOSURE := 0.54
var frozen_exposure := 1.2
var cover_maps := {}
var emitter_centers := PackedVector3Array()
var emitter_weights := PackedFloat32Array()
var emitter_on_x := PackedByteArray()

func _tex(relative: String) -> Texture2D:
	# Only the twenty approved exterior armour sets are inherited from v1.
	if relative.begins_with("art/final/pods/"):
		return super._tex(relative)
	if not d_cache.has(relative):
		var image := Image.load_from_file(REFINEMENT + relative)
		assert(image != null, "Missing Direction D v2 texture: " + relative)
		if relative.ends_with(".exr"):
			# Keep HDR precision while fitting both pose maps and raw inspection in VRAM.
			image.convert(Image.FORMAT_RGBH)
		d_cache[relative] = ImageTexture.create_from_image(image)
	return d_cache[relative]

func _build() -> void:
	if not complete_ready:
		call_deferred("_build")
		return
	frozen_exposure = continuous_baked_energy
	var names := {"PodLidInterior":"P12_lid_interior", "PodLidBacking":"P12_lid_backing",
		"PodWindowSeal":"P12_lid_window_seal", "PodWindowFrame":"P12_lid_window_frame"}
	for key: String in names:
		var mesh := standard.find_child(key,true,false) as MeshInstance3D
		assert(mesh != null, "Missing moving cover node " + key)
		cover_maps[mesh.get_surface_override_material(0)] = _tex("art/final/"+names[key]+".png")
	var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(REFINEMENT+"bake/lamp_segments.json"))
	for lamp: Dictionary in manifest.segments:
		var point: Array = lamp.center
		emitter_centers.append(Vector3(point[0],point[1],point[2]))
		emitter_weights.append(float(lamp.length)*float(lamp.scale))
		emitter_on_x.append(int(lamp.wall in ["left","right"]))
	super._build()

func _remember(mat: ShaderMaterial, replacement: Shader, overrides: Dictionary) -> void:
	if cover_maps.has(mat):
		overrides.color_map = cover_maps[mat]
	super._remember(mat,replacement,overrides)

func set_style_unify_sample(enabled: bool) -> void:
	continuous_baked_energy = ROOM_EXPOSURE if enabled else frozen_exposure
	super.set_style_unify_sample(enabled)
	if d_ready and enabled:
		for slot in d_bindings:
			slot.mat.set_shader_parameter("baked_energy",ROOM_EXPOSURE if strip_on else 0.0)
	elif d_ready:
		for slot in d_bindings:
			if slot.original.has("baked_energy"):
				slot.mat.set_shader_parameter("baked_energy",slot.original.baked_energy if strip_on else 0.0)
	if d_ready and enabled:
		paper_light_material.shader = FACE_LIGHT
		_sync_paper_lighting()

func light_at(p: Vector3) -> float:
	var irradiance := 0.0
	for i in emitter_centers.size():
		var delta := emitter_centers[i] - p
		var normal_distance := absf(delta.x) if emitter_on_x[i] else absf(delta.z)
		var squared := 0.3 + delta.length_squared()
		irradiance += emitter_weights[i] * normal_distance / (squared * sqrt(squared))
	return 0.17 + 0.38 * (1.0 - exp(-2.2 * irradiance))

func set_light_grade(index: int) -> void:
	super.set_light_grade(index)
	get_window().title = get_window().title.replace("方向 D ", "方向 D v2 ")
	_update_info()
