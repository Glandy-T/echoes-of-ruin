extends "res://scripts/dev/room1_style_unify_hero_trial_v1.gd"

## Independent A/B controller for the three-piece style-unification test.
## No frozen map is changed on disk: copies of only the affected runtime
## materials receive a world-space 3.2m patch, and only P15's three exterior
## map parameters are swapped.

const ROOT := "res://docs/art/experiments/room1_style_unify_sample_v1/"
const WALL := ROOT + "final/wall.png"
const FLOOR := ROOT + "final/floor.png"
const LID := ROOT + "final/lid.png"
const SIDE := ROOT + "final/shell_side.png"
const END := ROOT + "final/shell_end.png"

var style_building_enabled := false
var style_ready := false
var style_mesh_snapshots: Array[Dictionary] = []
var p15_snapshots: Array[Dictionary] = []
var style_assets: Dictionary = {}
var capture_camera_lock := false

func _ready() -> void:
	# The trial is playable without command-line flags and starts in the exact
	# formal-material/hero-light baseline.
	preview_character = true
	super._ready()
	if Engine.is_editor_hint():
		return
	call_deferred("_build_style_unify_trial")

func _build_style_unify_trial() -> void:
	for path: String in [WALL, FLOOR, LID, SIDE, END]:
		var image := Image.load_from_file(path)
		if image == null:
			push_error("Style-unify trial missing final input: " + path)
			return
		style_assets[path] = ImageTexture.create_from_image(image)
	var shell := get_node_or_null("Shell") as Node
	if shell == null:
		push_error("Style-unify trial cannot find Room 1 shell")
		return
	# Patch copies of the existing full atlases in memory. This deliberately
	# reuses the frozen r24/r26 shader, UV2 irradiance, and sampler budget.
	_capture_and_patch_full_maps()
	_capture_p15()
	style_ready = not style_mesh_snapshots.is_empty() and not p15_snapshots.is_empty()
	set_style_unify_sample(false)
	# Enter at the common review station; no intro/door interaction is required.
	corridor_view = false
	teleport_player(Vector3(8.25, 0.05, -4.75))
	player.velocity = Vector3.ZERO
	update_follow_camera()
	_sync_render_camera()
	_sync_bloom_camera()

func _capture_and_patch_full_maps() -> void:
	for material: ShaderMaterial in complete_shell_materials:
		var kind := int(material.get_shader_parameter("full_surface_kind"))
		var parameter := ""
		var patch: Texture2D
		var offset := Vector2i.ZERO
		if kind == 5:
			parameter = "full_wall_rear_map"
			patch = style_assets[WALL]
			# Exact frozen r24 atlas rectangle: 256×272 texels. Upscale the
			# 176×187 authored source by nearest neighbour, retaining its 55px/m
			# pixel rhythm as alternating 1/2 source-pixel texel runs.
			offset = Vector2i(431, 0)
		elif kind == 1:
			parameter = "full_floor_leaks_map"
			patch = style_assets[FLOOR]
			# Exact frozen r26 atlas rectangle: 256×256 texels.
			offset = Vector2i(558, 236)
		else:
			continue
		var original := material.get_shader_parameter(parameter) as Texture2D
		if original == null:
			continue
		var image := original.get_image().duplicate()
		if image.is_compressed() and image.decompress() != OK:
			push_error("Cannot unpack frozen Room 1 atlas: " + parameter)
			return
		if image.get_format() != Image.FORMAT_RGBA8:
			image.convert(Image.FORMAT_RGBA8)
		var patch_image := patch.get_image().duplicate()
		if patch_image.is_compressed() and patch_image.decompress() != OK:
			push_error("Cannot unpack review texture: " + parameter)
			return
		if patch_image.get_format() != Image.FORMAT_RGBA8:
			patch_image.convert(Image.FORMAT_RGBA8)
		patch_image.resize(256, 272 if kind == 5 else 256, Image.INTERPOLATE_NEAREST)
		image.blit_rect(patch_image, Rect2i(Vector2i.ZERO, patch_image.get_size()), offset)
		style_mesh_snapshots.append({"material": material, "parameter": parameter, "original": original, "patched": ImageTexture.create_from_image(image)})

func _capture_p15() -> void:
	var finish := room_pod_finishes.get("P15") as RefCounted
	if finish == null:
		push_error("Style-unify trial cannot find P15 finish")
		return
	for entry: Dictionary in finish.entries:
		var role := str(entry.role)
		if role not in ["lid", "shell_side", "shell_end"]:
			continue
		var material := entry.material as ShaderMaterial
		p15_snapshots.append({"role": role, "material": material, "color_map": material.get_shader_parameter("color_map")})
	assert(p15_snapshots.size() == 3, "P15 must expose lid, shell side and end maps")

func set_style_unify_sample(enabled: bool) -> void:
	if not style_ready and enabled:
		return
	style_building_enabled = enabled
	set_style_unify_enabled(enabled)
	for item: Dictionary in style_mesh_snapshots:
		(item.material as ShaderMaterial).set_shader_parameter(str(item.parameter), item.patched if enabled else item.original)
	for item: Dictionary in p15_snapshots:
		var texture: Texture2D = item.color_map
		if enabled:
			match str(item.role):
				"lid": texture = style_assets[LID]
				"shell_side": texture = style_assets[SIDE]
				"shell_end": texture = style_assets[END]
		(item.material as ShaderMaterial).set_shader_parameter("color_map", texture)
	get_window().title = "Room 1 · %s  |  U 切换对照   WASD 移动   Shift 小跑" % ("统一画风小样" if enabled else "原版")
	_update_info()

func style_unify_trial_report() -> Dictionary:
	var hashes := {}
	for path: String in [WALL, FLOOR, LID, SIDE, END]:
		hashes[path.get_file()] = FileAccess.get_sha256(path)
	return {
		"toggle": "U",
		"enabled": style_building_enabled,
		"wall_world_pair": [5.5875, 8.7875],
		"floor_world_rect": [7.175, 10.375, -6.35, -3.15],
		"building_inputs": {"wall": WALL, "floor": FLOOR, "lid": LID, "shell_side": SIDE, "shell_end": END},
		"final_texture_sha256": hashes,
		"p15_bindings": p15_snapshots.size(),
		"patched_receiver_maps": style_mesh_snapshots.size(),
		"atlas_resample": "176px/3.2m source nearest-upscaled into frozen 256px atlas rectangles; retained source pixels appear as 1-or-2 atlas texel runs",
		"hero": style_unify_motion_report(),
	}

func style_unify_roundtrip_ok() -> bool:
	set_style_unify_sample(false)
	for item: Dictionary in style_mesh_snapshots:
		if (item.material as ShaderMaterial).get_shader_parameter(str(item.parameter)) != item.original:
			return false
	for item: Dictionary in p15_snapshots:
		if (item.material as ShaderMaterial).get_shader_parameter("color_map") != item.color_map:
			return false
	return true

func update_follow_camera() -> void:
	if capture_camera_lock:
		return
	super.update_follow_camera()

func _update_info() -> void:
	if info:
		info.text = "Room 1 画风统一小样 v1\nU：原版 / 新标准三件套＋主角融光  ·  WASD移动  ·  Shift小跑\n当前：" + ("新标准（墙板＋地坪＋P15）" if style_building_enabled else "原版基线")

func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_U:
		if review_ui and review_ui.is_modal_open():
			return
		set_style_unify_sample(not style_building_enabled)
		get_viewport().set_input_as_handled()
		return
	super._unhandled_key_input(event)
