extends Node

## Native 1280x720 still capture for the v3 texture-only comparison.
const OUT := "res://docs/art/experiments/room1_style_unify_sample_v3/evidence/"
const HISTORIC_V2 := "res://docs/art/experiments/room1_style_unify_sample_v2/evidence/soft.png"
const HISTORIC_FROZEN := "res://docs/art/experiments/room1_style_unify_sample_v1/evidence/game_overview_baseline_stand.png"
const NAMES := ["v1", "v2", "v3"]

var room: Node3D
var records: Dictionary = {"stills": {}, "keys": {}, "verification": {}}

func _ready() -> void:
	call_deferred("capture")

func _settle(frames := 8) -> void:
	for _i in frames:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw

func _key(keycode: Key) -> void:
	for pressed in [true, false]:
		var event := InputEventKey.new()
		event.keycode = keycode
		event.physical_keycode = keycode
		event.pressed = pressed
		get_viewport().push_input(event)

func _ground_idle() -> void:
	room.set_process(true)
	room.set_physics_process(true)
	room.teleport_player(Vector3(8.25, 0.05, -4.75))
	await _settle()
	room.update_follow_camera()
	room.set_process(false)
	room.set_physics_process(false)
	room.test_mode = true
	room.test_input = Vector2.ZERO
	room.player.velocity = Vector3.ZERO
	room.paper_facing_left = true
	room.stride_phase = 0.0
	room.stride_index = 0
	room.blink_in = 120.0
	room.paper_hero.texture = room.idle_drawings[0]
	room.bloom_paper_hero.texture = room.idle_drawings[0]
	room.paper_hero.flip_h = false
	room.bloom_paper_hero.flip_h = false
	room.foot_contacts = room.IDLE_CONTACT
	room.paper_light_material.set_shader_parameter("paper_texture", room.idle_drawings[0])
	room._sync_paper_hero()
	room._sync_character_grounding()
	await _settle()

func _save_png(path: String) -> PackedByteArray:
	var image := get_viewport().get_texture().get_image()
	assert(image.get_size() == Vector2i(1280, 720))
	assert(image.save_png(path) == OK)
	return image.get_data()

func _same_as(path: String, data: PackedByteArray) -> bool:
	var historic := Image.load_from_file(path)
	if historic == null:
		return false
	var current := get_viewport().get_texture().get_image()
	historic.convert(current.get_format())
	return historic.get_data() == data

func _set_variant(index: int) -> void:
	room.call("set_light_grade", index)
	await _settle()
	assert(int(room.get("light_grade")) == index)

func _verified_lighting_modes() -> Array:
	var modes: Array = []
	for item in room.grade_materials:
		var mode := int((item.material as ShaderMaterial).get_shader_parameter("lighting_mode"))
		assert(mode == 0)
		modes.append(mode)
	return modes

func capture() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	room = get_parent() as Node3D
	await _settle(120)
	(room.get("info") as Label).get_parent().hide()
	if room.review_ui and room.review_ui.get("pause_button"):
		(room.review_ui.get("pause_button") as Control).hide()
	room.corridor_view = false
	room.capture_camera_lock = false
	room.set_style_unify_sample(true)
	await _ground_idle()
	records.keys["initial_variant_is_v3"] = int(room.get("light_grade")) == 2
	assert(records.keys["initial_variant_is_v3"])

	# Prove V cycles the three texture variants while keeping soft lighting.
	await _set_variant(0)
	var cycle: Array[int] = []
	for _i in 3:
		_key(KEY_V)
		await _settle()
		cycle.append(int(room.get("light_grade")))
	records.keys["V_cycle_from_v1"] = cycle

	# U must still reveal the pre-existing frozen Room 1, then come back to v2.
	await _set_variant(1)
	_key(KEY_U)
	await _settle()
	records.keys["U_to_frozen"] = not room.style_building_enabled
	var frozen_data := get_viewport().get_texture().get_image().get_data()
	records.verification["U_matches_historic_frozen"] = _same_as(HISTORIC_FROZEN, frozen_data)
	_key(KEY_U)
	await _settle()
	records.keys["U_back_to_sample"] = room.style_building_enabled
	records.keys["variant_after_U"] = int(room.get("light_grade"))

	for index in 3:
		await _set_variant(index)
		await _ground_idle()
		var data := _save_png(OUT + NAMES[index] + ".png")
		records.stills[NAMES[index]] = {"variant": int(room.get("light_grade")), "lighting_modes": _verified_lighting_modes(), "contact_shadow_visible": room.contact_shadow.visible}
		if index == 1:
			records.verification["v2_soft_matches_historic"] = _same_as(HISTORIC_V2, data)
	FileAccess.open(OUT + "capture_record.json", FileAccess.WRITE).store_string(JSON.stringify(records, "\t") + "\n")
	get_tree().quit()
