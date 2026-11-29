extends "res://docs/art/experiments/room1_direction_d_whole_v2/runtime/review.gd"

const COARSE_ART := "res://docs/art/experiments/room1_direction_d_whole_v3/art/final/"
const WALL_SHADER := preload("res://docs/art/experiments/room1_direction_d_whole_v3/runtime/shell.gdshader")
const ARMOUR_SHADER := preload("res://docs/art/experiments/room1_direction_d_whole_v3/runtime/pod.gdshader")
const LEAF_SHADER := preload("res://docs/art/experiments/room1_direction_d_whole_v3/runtime/door.gdshader")

func _tex(relative: String) -> Texture2D:
	if not relative.begins_with("art/final/"):
		return super._tex(relative)
	if not d_cache.has(relative):
		var path := COARSE_ART + relative.trim_prefix("art/final/")
		var image := Image.load_from_file(path)
		assert(image != null, "Missing native v3 surface: " + path)
		d_cache[relative] = ImageTexture.create_from_image(image)
	return d_cache[relative]

func _remember(mat: ShaderMaterial, replacement: Shader, overrides: Dictionary) -> void:
	if replacement == SHELL_D:
		replacement = WALL_SHADER
	elif replacement == POD_D:
		replacement = ARMOUR_SHADER
	elif replacement == DOOR_D:
		replacement = LEAF_SHADER
	super._remember(mat,replacement,overrides)

func set_light_grade(index: int) -> void:
	super.set_light_grade(index)
	get_window().title = get_window().title.replace("方向 D v2", "方向 D v3") + " / B 分辨率"
	_update_info()

const TRIM_V3 := preload("res://docs/art/experiments/room1_direction_d_whole_v3/runtime/trim.gdshader")
var trim_sources := {}
const SCREEN_V3 := preload("res://docs/art/experiments/room1_direction_d_whole_v3/runtime/screen.gdshader")
var sleeping_displays := {}

func set_style_unify_sample(enabled: bool) -> void:
	super.set_style_unify_sample(enabled)
	if not d_ready:
		return
	if sleeping_displays.is_empty():
		for id: String in room_pods:
			if id not in ["P02","P12","P17"]:
				var display: MeshInstance3D = room_pods[id].get_display_mesh()
				var surface := display.get_active_material(0) as ShaderMaterial
				sleeping_displays[surface] = surface.shader
	for screen: ShaderMaterial in sleeping_displays:
		screen.shader = SCREEN_V3 if enabled else sleeping_displays[screen]
	for material: ShaderMaterial in [neutral_leaf_side,neutral_reveal]:
		if material == null:
			continue
		if not trim_sources.has(material):
			trim_sources[material]=material.shader
		material.shader=TRIM_V3 if enabled else trim_sources[material]

func _enter_tree() -> void:
	add_to_group("v3_room")
