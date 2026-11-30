extends "res://docs/art/experiments/protagonist_idle_45_refine_v1/runtime/idle.gd"

const V4 := "res://docs/art/experiments/room1_direction_d_whole_v4/"
const V4_WALL := preload("shell.gdshader")
const V4_POD := preload("pod.gdshader")
const V4_DOOR := preload("door.gdshader")
const V4_TRIM := preload("trim.gdshader")
var textures_v4 := {}
var reference_v3 := false
var lamp_profile_v4: Array = []

func _tex(relative: String) -> Texture2D:
	var path := V4 + relative
	if reference_v3:
		return super._tex(relative)
	if not FileAccess.file_exists(path):
		assert(not relative.begins_with("bake/lighting/"), "Missing v4 bake: " + relative)
		return super._tex(relative)
	if not textures_v4.has(relative):
		var image := Image.load_from_file(path)
		assert(image != null, path)
		if path.ends_with(".exr"):
			image.convert(Image.FORMAT_RGBH)
		textures_v4[relative] = ImageTexture.create_from_image(image)
	return textures_v4[relative]

func _remember(mat: ShaderMaterial, replacement: Shader, overrides: Dictionary) -> void:
	super._remember(mat, replacement, overrides)
	var slot := d_bindings.back() as Dictionary
	slot.reference_shader = slot.shader
	slot.reference_params = slot.params.duplicate()
	for key in slot.reference_params:
		var file = textures_v4.find_key(slot.reference_params[key])
		if file != null:
			slot.reference_params[key] = super._tex(file)
	slot.candidate_params = slot.params
	if replacement == SHELL_D:
		slot.shader = V4_WALL
	elif replacement == POD_D:
		slot.shader = V4_POD
	elif replacement == DOOR_D:
		slot.shader = V4_DOOR
	slot.candidate_shader = slot.shader

func _build() -> void:
	if not complete_ready:
		call_deferred("_build")
		return
	var path := V4 + "bake/lamp_segments.json"
	var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	lamp_profile_v4 = manifest.segments
	super._build()
	set_light_grade(0)

func light_at(p: Vector3) -> float:
	if reference_v3 or lamp_profile_v4.is_empty():
		return super.light_at(p)
	var irradiance := 0.0
	for lamp: Dictionary in lamp_profile_v4:
		var point: Array = lamp.center
		var delta := Vector3(point[0], point[1], point[2]) - p
		var normal_distance := absf(delta.x) if lamp.wall in ["left", "right"] else absf(delta.z)
		var squared := 0.3 + delta.length_squared()
		irradiance += float(lamp.length) * float(lamp.scale) * normal_distance / (squared * sqrt(squared))
	return 0.17 + 0.38 * (1.0 - exp(-2.2 * irradiance))

func set_style_unify_sample(enabled: bool) -> void:
	super.set_style_unify_sample(enabled)
	if not d_ready or not enabled or reference_v3:
		return
	for material: ShaderMaterial in [neutral_leaf_side, neutral_reveal]:
		if material != null:
			material.shader = V4_TRIM

func set_reference_v3(enabled: bool) -> void:
	reference_v3 = enabled
	for slot in d_bindings:
		slot.shader = slot.reference_shader if enabled else slot.candidate_shader
		slot.params = slot.reference_params if enabled else slot.candidate_params
	set_style_unify_sample(true)

func _sync_character_grounding() -> void:
	super._sync_character_grounding()
	if reference_v3 and is_instance_valid(contact_shadow) and idle_plane != null:
		contact_shadow.mesh = gait_plane
		contact_shadow.material_override = contact_material

func _update_title() -> void:
	var name_in_use := "冻结版"
	if style_building_enabled:
		name_in_use = "方向 D v3" if reference_v3 else "方向 D v4"
	var grade: String = ["柔光", "七阶", "细分阶"][light_grade]
	get_window().title = "Room 1 · %s · %s | U 冻结 · V 光照 · B 分辨率 · Q 环顾 · E 抚臂" % [name_in_use, grade]

func set_light_grade(index: int) -> void:
	if index == 2 and not reference_v3:
		light_grade = 2
		if style_building_enabled:
			for slot in d_bindings:
				var fine_receiver: bool = slot.shader in [V4_WALL, V4_DOOR]
				slot.mat.set_shader_parameter("lighting_mode", 2 if fine_receiver else 0)
	else:
		super.set_light_grade(index)
	_update_title()
	_update_info()

func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and not review_ui.is_modal_open():
		if event.physical_keycode == KEY_V and style_building_enabled and not reference_v3:
			set_light_grade([2, 0, 1][light_grade])
			get_viewport().set_input_as_handled()
			return
	super._unhandled_key_input(event)
