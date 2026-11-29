extends Node

## Native 1280x720 capture for the v2 three-lighting-mode comparison.
## It never changes a source texture or a frozen Room 1 material.
const OUT := "res://docs/art/experiments/room1_style_unify_sample_v2/evidence/"
const WALK_ROOT := "res://.delivery_uploads/room1_style_unify_v2_frames/"
const GRADES := ["soft", "steps7", "bayer7"]
const WALK_TICKS := 120
const CAPTURE_EVERY_TICKS := 5
const FIXED_WALL := Vector3(7.0, 1.50, -9.295)
const FIXED_FLOOR := Vector3(8.60, 0.0, -4.00)
const PATH_FLOOR := Vector3(8.85, 0.0, -5.95)
const P15_FRONT := Vector3(8.775, 0.30, -6.65)

var room: Node3D
var camera: Camera3D
var records: Dictionary = {"stills": {}, "walks": {}, "keys": {}, "isolation": {}}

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
	assert(int(room.get("light_grade")) == index)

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

func _metadata(tick: int) -> Dictionary:
	var probes := {}
	var points := {"wall": FIXED_WALL, "floor": FIXED_FLOOR, "path_floor": PATH_FLOOR, "p15_front": P15_FRONT}
	for name in points:
		var p := camera.unproject_position(points[name])
		probes[str(name) + "_screen_xy"] = [p.x, p.y]
	return {"tick": tick, "seconds": tick / 60.0, "camera_position": [camera.global_position.x, camera.global_position.y, camera.global_position.z], "camera_basis": [camera.global_basis.x.x, camera.global_basis.x.y, camera.global_basis.x.z, camera.global_basis.y.x, camera.global_basis.y.y, camera.global_basis.y.z, camera.global_basis.z.x, camera.global_basis.z.y, camera.global_basis.z.z], "player_position": [room.player.global_position.x, room.player.global_position.y, room.player.global_position.z], "grade": room.get("light_grade"), "contact_shadow_visible": room.contact_shadow.visible, "probes": probes}

func _save_png(path: String) -> PackedByteArray:
	var image := get_viewport().get_texture().get_image()
	assert(image.get_size() == Vector2i(1280, 720))
	assert(image.save_png(path) == OK)
	return image.get_data()

func _walk(grade: String) -> void:
	var directory := ProjectSettings.globalize_path(WALK_ROOT + grade)
	DirAccess.make_dir_recursive_absolute(directory)
	room.set_process(true)
	room.set_physics_process(true)
	room.teleport_player(Vector3(10.15, 0.05, -5.90))
	room.test_mode = true
	room.test_input = Vector2.LEFT
	room.paper_facing_left = true
	room.stride_phase = 0.0
	room.stride_index = 0
	room.blink_in = 120.0
	var frames: Array[Dictionary] = []
	for tick in range(1, WALK_TICKS + 1):
		await get_tree().physics_frame
		await RenderingServer.frame_post_draw
		if tick % CAPTURE_EVERY_TICKS == 0:
			_save_png(WALK_ROOT + grade + "/%03d.png" % frames.size())
			frames.append(_metadata(tick))
	room.test_input = Vector2.ZERO
	room.test_mode = true
	records.walks[grade] = frames

func _capture_actor_isolation(grade: String) -> void:
	# With every visual actor contribution hidden, moving its state must leave
	# all receiver pixels unchanged. This catches accidental actor_visibility()
	# paths in a lighting grade without confusing the check with contact shadow.
	var old_paper: bool = room.paper_hero.visible
	var old_bloom: bool = room.bloom_paper_hero.visible
	var old_contact: bool = room.contact_shadow.visible
	room.paper_hero.visible = false
	room.bloom_paper_hero.visible = false
	room.contact_shadow.visible = false
	var old_camera_lock: bool = room.capture_camera_lock
	room.capture_camera_lock = true
	room.set_process(true)
	room.set_physics_process(true)
	room.teleport_player(Vector3(10.15, 0.05, -5.90))
	room.test_mode = true
	room.test_input = Vector2.LEFT
	for _tick in 40:
		await get_tree().physics_frame
	await RenderingServer.frame_post_draw
	var first := _save_png(OUT + "isolation_" + grade + "_a.png")
	for _tick in 40:
		await get_tree().physics_frame
	await RenderingServer.frame_post_draw
	var second := _save_png(OUT + "isolation_" + grade + "_b.png")
	records.isolation[grade + "_hidden_actor_receiver_bytes_identical"] = first == second
	room.test_input = Vector2.ZERO
	room.set_process(false)
	room.set_physics_process(false)
	room.paper_hero.visible = old_paper
	room.bloom_paper_hero.visible = old_bloom
	room.contact_shadow.visible = old_contact
	room.capture_camera_lock = old_camera_lock
	assert(records.isolation[grade + "_hidden_actor_receiver_bytes_identical"])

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
	room.set_style_unify_sample(true)
	await _ground_idle()
	await _set_grade(0)
	var v_cycle: Array[int] = []
	for _i in 3:
		_key(KEY_V)
		await _settle()
		v_cycle.append(int(room.get("light_grade")))
	records.keys["V_cycle_from_soft"] = v_cycle
	await _set_grade(1)
	_key(KEY_U)
	await _settle()
	records.keys["U_to_frozen"] = not room.style_building_enabled
	var frozen := get_viewport().get_texture().get_image()
	var historical := Image.load_from_file("res://docs/art/experiments/room1_style_unify_sample_v1/evidence/game_overview_baseline_stand.png")
	if historical != null:
		historical.convert(frozen.get_format())
		records.keys["frozen_matches_historic_baseline"] = frozen.get_data() == historical.get_data()
	_key(KEY_U)
	await _settle()
	records.keys["U_back_to_sample"] = room.style_building_enabled
	records.keys["grade_after_U"] = room.get("light_grade")
	for index in 3:
		await _set_grade(index)
		await _ground_idle()
		_save_png(OUT + GRADES[index] + ".png")
		records.stills[GRADES[index]] = _metadata(0)
	for index in 3:
		await _set_grade(index)
		await _ground_idle()
		await _capture_actor_isolation(GRADES[index])
	for index in 3:
		await _set_grade(index)
		await _walk(GRADES[index])
	FileAccess.open(OUT + "capture_record.json", FileAccess.WRITE).store_string(JSON.stringify(records, "\t") + "\n")
	get_tree().quit()
