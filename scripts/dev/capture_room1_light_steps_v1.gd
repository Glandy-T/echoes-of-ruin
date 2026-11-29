extends Node

## Native GL Compatibility capture for the three texture-grid lighting grades.
## This companion scene never writes Room 1 assets.  Stills use the canonical
## v1 gameplay station, and walk frames use a fixed 1.1 m/s path across the
## rear edge of the sampled floor beside P15.
const OUT := "res://docs/art/experiments/room1_light_steps_v1/evidence/"
const WALK_ROOT := "res://.delivery_uploads/room1_steps_frames/"
const GRADES := ["A", "B", "C"]
const WALK_TICKS := 120 # 2.0 seconds at the fixed 60 Hz runner.
const CAPTURE_EVERY_TICKS := 5 # 24 frames per lighting grade.
const FIXED_WALL := Vector3(7.0, 1.50, -9.295)
const FIXED_FLOOR := Vector3(8.60, 0.0, -4.00)
const PATH_FLOOR := Vector3(8.85, 0.0, -5.95)
const P15_FRONT := Vector3(8.775, 0.30, -6.65)

var room: Node3D
var camera: Camera3D
var records: Dictionary = {"stills": {}, "walks": {}, "keys": {}}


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


func _set_grade(index: int) -> void:
	room.call("set_light_grade", index)
	await _settle()
	assert(int(room.get("light_grade")) == index, "Lighting grade setter did not retain %d" % index)


func _save_still(grade: String) -> void:
	var image := get_viewport().get_texture().get_image()
	assert(image.get_size() == Vector2i(1280, 720), "Stills must be 1280×720")
	assert(image.save_png(OUT + grade + ".png") == OK)
	records.stills[grade] = _metadata(0)


func _reset_standing_pose() -> void:
	# Do not let an immediately preceding walking pass leak its facing, stride,
	# blink or in-between frame into a supposedly same-station A/B/C still.
	room.test_input = Vector2.ZERO
	room.test_mode = true
	room.player.velocity = Vector3.ZERO
	# Canonical v1 review-station orientation: the hero's original unmirrored
	# sprite faces left.  (The Sprite3D convention flips when this is false.)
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


func _reset_walking_pose() -> void:
	room.set_process(true)
	room.set_physics_process(true)
	room.teleport_player(Vector3(10.15, 0.05, -5.90))
	room.test_mode = true
	room.test_input = Vector2.LEFT
	room.paper_facing_left = true
	room.stride_phase = 0.0
	room.stride_index = 0
	room.blink_in = 120.0


func _metadata(tick: int) -> Dictionary:
	var wall := camera.unproject_position(FIXED_WALL)
	var floor := camera.unproject_position(FIXED_FLOOR)
	var path_floor := camera.unproject_position(PATH_FLOOR)
	var p15_front := camera.unproject_position(P15_FRONT)
	return {
		"tick": tick,
		"seconds": tick / 60.0,
		"camera_position": [camera.global_position.x, camera.global_position.y, camera.global_position.z],
		"camera_basis": [
			camera.global_basis.x.x, camera.global_basis.x.y, camera.global_basis.x.z,
			camera.global_basis.y.x, camera.global_basis.y.y, camera.global_basis.y.z,
			camera.global_basis.z.x, camera.global_basis.z.y, camera.global_basis.z.z,
		],
		"wall_screen_xy": [wall.x, wall.y],
		"floor_screen_xy": [floor.x, floor.y],
		"path_floor_screen_xy": [path_floor.x, path_floor.y],
		"p15_front_screen_xy": [p15_front.x, p15_front.y],
		"player_position": [room.player.global_position.x, room.player.global_position.y, room.player.global_position.z],
		"style_enabled": room.style_building_enabled,
		"grade": room.get("light_grade"),
		"contact_shadow_visible": room.contact_shadow.visible,
	}


func _walk(grade: String) -> void:
	var directory := ProjectSettings.globalize_path(WALK_ROOT + grade)
	DirAccess.make_dir_recursive_absolute(directory)
	# Two seconds stays on the 3.2 m review floor, while travelling immediately
	# beside P15 rather than through the centre aisle.
	_reset_walking_pose()
	var frames: Array[Dictionary] = []
	for tick in range(1, WALK_TICKS + 1):
		await get_tree().physics_frame
		await RenderingServer.frame_post_draw
		if tick % CAPTURE_EVERY_TICKS != 0:
			continue
		var frame := frames.size()
		var image := get_viewport().get_texture().get_image()
		assert(image.get_size() == Vector2i(1280, 720))
		assert(image.save_png(WALK_ROOT + grade + "/%03d.png" % frame) == OK)
		frames.append(_metadata(tick))
	room.test_input = Vector2.ZERO
	room.test_mode = true
	records.walks[grade] = frames


func capture() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	room = get_parent() as Node3D
	await _settle(120)
	camera = room.get_node("ReviewCamera") as Camera3D
	(room.get("info") as Label).get_parent().hide()
	if room.review_ui and room.review_ui.get("pause_button"):
		(room.review_ui.get("pause_button") as Control).hide()
	room.corridor_view = false
	room.capture_camera_lock = false
	room.teleport_player(Vector3(8.25, 0.05, -4.75))
	room.update_follow_camera()
	room.set_style_unify_sample(true)
	await _settle()
	# Lock the very same grounded idle pose used by the evidence stills before
	# keyboard round-trips, allowing a strict frozen-baseline pixel comparison.
	room.set_process(false)
	room.set_physics_process(false)
	_reset_standing_pose()
	await _settle()
	# Exercise real keyboard input: A -> B -> C -> A, then U off/on from B.
	await _set_grade(0)
	var v_cycle: Array[int] = []
	for _i in 3:
		_key(KEY_V)
		await _settle()
		v_cycle.append(int(room.get("light_grade")))
	records.keys["V_cycle_from_A"] = v_cycle
	await _set_grade(1)
	records.keys["grade_before_U"] = room.get("light_grade")
	_key(KEY_U)
	await _settle()
	records.keys["U_to_frozen"] = not room.style_building_enabled
	var frozen := get_viewport().get_texture().get_image()
	var historic_frozen := Image.load_from_file("res://docs/art/experiments/room1_style_unify_sample_v1/evidence/game_overview_baseline_stand.png")
	if historic_frozen != null:
		historic_frozen.convert(frozen.get_format())
		records.keys["frozen_matches_historic_baseline"] = frozen.get_data() == historic_frozen.get_data()
	else:
		records.keys["frozen_matches_historic_baseline"] = false
	_key(KEY_U)
	await _settle()
	records.keys["U_back_to_sample"] = room.style_building_enabled
	records.keys["grade_after_U"] = room.get("light_grade")
	# Each station reset is allowed to settle under the inherited physics first:
	# freezing immediately after teleport preserves the .05m spawn height rather
	# than yesterday's canonical grounded camera/player pose.
	for index in 3:
		await _set_grade(index)
		room.set_process(true)
		room.set_physics_process(true)
		room.teleport_player(Vector3(8.25, 0.05, -4.75))
		await _settle()
		room.update_follow_camera()
		room.set_process(false)
		room.set_physics_process(false)
		_reset_standing_pose()
		await _settle()
		await _save_still(GRADES[index])
	for index in 3:
		await _set_grade(index)
		await _walk(GRADES[index])
	FileAccess.open(OUT + "capture_record.json", FileAccess.WRITE).store_string(JSON.stringify(records, "\t") + "\n")
	get_tree().quit()
