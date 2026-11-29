extends Node

## Reproducible 1280x720 A/B capture runner for the isolated style sample.
## Invoked by the companion scene; never loads the formal F5 entry.
const OUT := "res://docs/art/experiments/room1_style_unify_sample_v1/evidence/"
const RULER := preload("res://scripts/dev/room1_style_unify_ruler.gd")
var room: Node3D
var camera: Camera3D
var records: Array[Dictionary] = []

func _ready() -> void:
	call_deferred("capture")

func _settle() -> void:
	for _i in 8:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw

func _press_u() -> void:
	for pressed in [true, false]:
		var key := InputEventKey.new()
		key.keycode = KEY_U
		key.physical_keycode = KEY_U
		key.pressed = pressed
		get_viewport().push_input(key)

func _look(position: Vector3, target: Vector3, fov: float = 50.0) -> void:
	camera.global_position = position
	camera.look_at(target, Vector3.UP)
	camera.fov = fov
	room.call("_sync_render_camera")
	room.call("_sync_bloom_camera")

func _shot(name: String, enabled: bool) -> void:
	room.call("set_style_unify_sample", enabled)
	await _settle()
	# Freeze an explicit approved animation phase after the scene has settled.
	# This prevents the normal animation process from silently replacing a walk
	# frame with idle between the baseline and style captures.
	if name.contains("_walk"):
		room.player.velocity = Vector3.ZERO
		room.set_process(false)
		room.set_physics_process(false)
		room.paper_hero.texture = room.walk_drawings[6]
		room.bloom_paper_hero.texture = room.walk_drawings[6]
		room.foot_contacts = room.WALK_CONTACTS[6]
		room.paper_light_material.set_shader_parameter("paper_texture", room.walk_drawings[6])
	else:
		room.player.velocity = Vector3.ZERO
		room.set_process(true)
		room.set_physics_process(true)
		room.paper_hero.texture = room.idle_drawings[0]
		room.bloom_paper_hero.texture = room.idle_drawings[0]
		room.foot_contacts = room.IDLE_CONTACT
		room.paper_light_material.set_shader_parameter("paper_texture", room.idle_drawings[0])
	room.call("_sync_paper_hero")
	room.call("_sync_character_grounding")
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	assert(image.get_width() == 1280 and image.get_height() == 720, "Capture must remain 1280x720")
	var saved := image.save_png(OUT + name + ".png")
	assert(saved == OK)
	records.append({"file": name + ".png", "style_unify": enabled, "camera": [camera.global_position.x, camera.global_position.y, camera.global_position.z], "fov": camera.fov, "drawing": "walk_07" if name.ends_with("_walk") else "idle_01"})

func _standing_pose() -> void:
	room.player.velocity = Vector3.ZERO
	room.call("_update_paper_animation", 0.0)

func _walking_pose() -> void:
	# _shot assigns the recorded 12-frame phase after settling.
	room.player.velocity = Vector3.ZERO

func capture() -> void:
	DirAccess.make_dir_recursive_absolute(OUT)
	room = get_parent() as Node3D
	await _settle()
	camera = room.get_node("ReviewCamera") as Camera3D
	(room.get("info") as Label).get_parent().hide()
	var ui := room.get("review_ui") as Node
	if ui and ui.get("pause_button"):
		(ui.get("pause_button") as Control).hide()
	# The common station places P15, its 3.2m floor patch and both rear bays
	# around the 1280×720 gameplay frame without moving any room geometry.
	room.call("teleport_player", Vector3(8.25, 0.05, -4.75))
	room.corridor_view = false
	room.capture_camera_lock = false
	_standing_pose()
	room.call("update_follow_camera")
	room.blink_in = 120.0
	await _shot("game_overview_baseline_stand", false)
	_press_u()
	assert(room.style_building_enabled, "U did not enable the interactive sample")
	_press_u()
	assert(not room.style_building_enabled, "U did not return to baseline")
	await _settle()
	var restored := get_viewport().get_texture().get_image()
	var baseline := Image.load_from_file(OUT + "game_overview_baseline_stand.png")
	baseline.convert(restored.get_format())
	var same := restored.get_data() == baseline.get_data()
	FileAccess.open(OUT + "keyboard_toggle.json", FileAccess.WRITE).store_string(JSON.stringify({"key":"U", "enabled_then_restored":true, "identical_frame":same}))
	await _shot("game_overview_style_stand", true)
	RULER.measure(room, camera, OUT)
	_walking_pose()
	await _shot("game_overview_baseline_walk", false)
	await _shot("game_overview_style_walk", true)
	# Close inspection keeps the normal perspective camera and strictly moves
	# only the review camera; it is not stored back into gameplay defaults.
	_standing_pose()
	room.capture_camera_lock = true
	_look(Vector3(8.775, 1.46, -1.55), Vector3(8.775, 1.10, -6.55), 44.0)
	await _shot("detail_baseline_stand", false)
	await _shot("detail_style_stand", true)
	_walking_pose()
	await _shot("detail_baseline_walk", false)
	await _shot("detail_style_walk", true)
	# The corridor pass validates the low near-black backdrop in the same scene.
	room.call("review_teleport", Vector3(10.5, 0.05, -10.7))
	room.capture_camera_lock = false
	_standing_pose()
	room.call("update_follow_camera")
	await _shot("corridor_baseline_stand", false)
	await _shot("corridor_style_stand", true)
	# Explicit U-equivalent B→A restore check: all runtime uniforms must point
	# back to their original Texture2D objects, not merely look similar.
	room.call("set_style_unify_sample", false)
	assert(room.call("style_unify_roundtrip_ok"), "Style-unify B→A runtime restore changed a map binding")
	FileAccess.open(OUT + "capture_record.json", FileAccess.WRITE).store_string(JSON.stringify(records, "\t"))
	FileAccess.open(OUT + "runtime_report.json", FileAccess.WRITE).store_string(JSON.stringify(room.call("style_unify_trial_report"), "\t"))
	get_tree().quit()
