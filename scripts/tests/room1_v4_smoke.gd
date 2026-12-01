extends SceneTree

const TITLE_SCENE := "res://scenes/core/title_screen.tscn"
const CAPTURE_DIR := "user://room1_dialogue_smoke/"
const SCRIPT := preload("res://scripts/areas/military_facility/room1_investigation_dialogue.gd")
const FORMAL_ROOM_SCENE := "res://scenes/areas/military_facility/cryo_room_4f_01_3d.tscn"


func _initialize() -> void:
	create_timer(120.0, true).timeout.connect(_timeout)
	call_deferred("run_checks")


func _frames(count: int) -> void:
	for _frame in count:
		await process_frame


func _physics_frames(count: int) -> void:
	for _frame in count:
		await physics_frame


func tap(action: StringName) -> void:
	var event := InputEventAction.new()
	event.action = action
	event.pressed = true
	Input.parse_input_event(event)
	await _frames(2)
	event = InputEventAction.new()
	event.action = action
	event.pressed = false
	Input.parse_input_event(event)
	await _frames(1)


func hold(action: StringName, frames: int) -> void:
	var event := InputEventAction.new()
	event.action = action
	event.pressed = true
	Input.parse_input_event(event)
	await _physics_frames(frames)
	event = InputEventAction.new()
	event.action = action
	event.pressed = false
	Input.parse_input_event(event)
	await _physics_frames(2)


func review_key(key: Key) -> void:
	var event := InputEventKey.new()
	event.pressed = true
	event.keycode = key
	event.physical_keycode = key
	Input.parse_input_event(event)
	await _frames(2)
	event = InputEventKey.new()
	event.pressed = false
	event.keycode = key
	event.physical_keycode = key
	Input.parse_input_event(event)
	await _frames(1)


func run_checks() -> void:
	assert(change_scene_to_file(TITLE_SCENE) == OK)
	await _frames(2)
	var title = current_scene
	assert(title.name == "TitleScreen")
	# The formal route must retain the pre-existing settings and hint toggle UI.
	title.settings_button.pressed.emit()
	assert(title.settings_menu.visible and not title.main_menu.visible)
	title.hint_check_box.button_pressed = false
	assert(not root.get_node("GameState").interaction_hints_enabled)
	title.hint_check_box.button_pressed = true
	title.back_button.pressed.emit()
	assert(title.main_menu.visible and not title.settings_menu.visible)

	title.start_button.pressed.emit()
	await _physics_frames(30)
	# The inherited opener is deferred from _ready, so include an idle frame
	# before asserting the dialogue UI rather than relying on physics timing.
	await _frames(2)
	var room = current_scene
	assert(room.scene_file_path == FORMAL_ROOM_SCENE)
	assert(bool(root.get_node("GameState").get_flag(&"room1_play_mode", false)))
	assert(not room.info.get_parent().visible)
	assert(room.review_ui.is_dialogue_open() and room.input_locked)
	await verify_pages(room, SCRIPT.OPENING, {0: "opening"})
	assert(not room.input_locked)
	await check_v4(room)

	# The controller reads physical WASD state.  In headless CI its explicit
	# test vector exercises the same movement branch without claiming that an
	# InputEventAction mutates OS physical-key state.
	var start_position: Vector3 = room.player.global_position
	room.test_mode = true
	room.test_input = Vector2.RIGHT
	await _physics_frames(12)
	room.test_input = Vector2.ZERO
	room.test_mode = false
	assert(room.player.global_position.distance_to(start_position) > 0.02)
	if room.animation != null:
		await check_shift_run(room)

	# Escape/pause must still work in the formal scene.
	await tap(&"pause")
	assert(paused and room.review_ui.pause_menu.visible)
	room.review_ui.resume_button.pressed.emit()
	await _frames(2)
	assert(not paused and not room.review_ui.pause_menu.visible)

	# r19 inherits review shortcuts.  The formal wrapper must make all of these no-ops.
	var glow_before: Variant = room.get("door_glow_on")
	for key in [KEY_F1, KEY_F2, KEY_F3, KEY_F4, KEY_P, KEY_K, KEY_O, KEY_G]:
		await review_key(key)
		assert(current_scene == room)
		assert(not room.review_ui.is_modal_open())
		assert(not room.info.get_parent().visible)
	assert(room.get("door_glow_on") == glow_before)

	# First open without a dark-pod clue. Physical opening precedes the monologue.
	var state := root.get_node("GameState")
	assert(room.room_pods.size() == 20 and room.light_mode == 5 and room.glass_on)
	for id: String in room.room_pods:
		assert(room.room_pods[id].screen_powered == (id in ["P12", "P17"]))
	await open_main_door(room, SCRIPT.DOOR_BEFORE_DARK, "door_prank")
	await tap(&"interact")
	await verify_pages(room, SCRIPT.DOOR_BLOCKED, {0: "blocked"})
	assert(not room.corridor_view and room.portal_events.is_empty())

	# P17 glass is a repeat cue and does not substitute for the panel.
	await approach_pod(room, "P17", true)
	await tap(&"interact")
	await verify_pages(room, SCRIPT.P17_GLASS)
	assert(not state.get_flag(&"checked_p17"))
	await approach_pod(room, "P17")
	await tap(&"interact")
	await verify_pages(room, SCRIPT.P17_FIRST, {0: "p17_panel", 2: "p17_glass", 5: "p17_clear"})
	assert(state.get_flag(&"checked_p17"))
	await tap(&"interact")
	await verify_pages(room, SCRIPT.P17_REPEAT)

	await approach_pod(room, "P12")
	await tap(&"interact")
	await verify_pages(room, SCRIPT.P12_FIRST, {1: "p12", 3: "p12_clear"})
	assert(state.get_flag(&"checked_p12"))
	await tap(&"interact")
	await verify_pages(room, SCRIPT.P12_REPEAT)

	# Even with two clues the exit remains locked. Check a dark side first;
	# the subsequent front check alone sets the shared dark-pod flag.
	await open_main_door(room, [], "")
	await tap(&"interact")
	await verify_pages(room, SCRIPT.DOOR_BLOCKED)
	assert(not room.corridor_view)
	await approach_pod(room, "P01", true)
	await tap(&"interact")
	await verify_pages(room, SCRIPT.DARK_GLASS)
	assert(not state.get_flag(&"checked_dark_pod"))
	await approach_pod(room, "P01")
	await tap(&"interact")
	await verify_pages(room, SCRIPT.DARK_FIRST, {0: "dark_panel", 1: "dark_glass"})
	assert(state.get_flag(&"checked_dark_pod"))
	await approach_pod(room, "P02")
	await tap(&"interact")
	await verify_pages(room, SCRIPT.DARK_REPEAT)

	await open_main_door(room, [], "")
	await tap(&"interact")
	await _physics_frames(65)
	assert(room.corridor_view and not room.switching_view)
	assert(room.portal_events.back().event == "transfer_under_black")
	assert(room.portal_events.back().alpha >= 0.99)
	if room.animation != null:
		await save_character_shot("corridor")
		await check_shift_run(room)
		room.teleport_player(Vector3(10.5, 0.05, -10.7))
		await _physics_frames(4)
	await tap(&"interact")
	await _physics_frames(65)
	assert(not room.corridor_view and room.portal_events.back().alpha >= 0.99)
	room.teleport_player(Vector3(8.0, 0.05, -6.0))
	await _physics_frames(260)
	assert(room.door_fraction == 0.0)

	# Direct scene execution (F6) must receive the same play-mode guard.
	root.get_node("GameState").reset_demo_state()
	assert(change_scene_to_file(FORMAL_ROOM_SCENE) == OK)
	await _physics_frames(20)
	await _frames(2)
	room = current_scene
	assert(bool(root.get_node("GameState").get_flag(&"room1_play_mode", false)))
	assert(not room.info.get_parent().visible)

	await verify_pages(room, SCRIPT.OPENING)
	await approach_pod(room, "P03")
	await tap(&"interact")
	await verify_pages(room, SCRIPT.DARK_FIRST)
	await open_main_door(room, SCRIPT.DOOR_AFTER_DARK, "door_morgue")
	await tap(&"interact")
	await verify_pages(room, SCRIPT.DOOR_BLOCKED)
	assert(not room.corridor_view)

	print("PASS: canonical Room 1 dialogue, page-specific art, 18 dark pods, both door branches, clue gate, and 4F round trip")
	quit()

func verify_pages(room, cues: Array, shots: Dictionary = {}) -> void:
	var ui = room.review_ui
	assert(ui.is_dialogue_open() and room.input_locked)
	for i in cues.size():
		var cue: Array = cues[i]
		assert(ui.is_dialogue_open() and ui.dialogue_text.text == cue[0])
		assert(ui._dialogue_expression_ids[i] == cue[1])
		assert(ui.portrait_texture.texture.resource_path.ends_with("/portraits/" + String(cue[1]) + ".png"))
		assert(ui.portrait_texture.texture.get_size() == Vector2(72, 72))
		assert(ui.portrait_texture.size == Vector2(144, 144))
		if cue[2].is_empty():
			assert(not ui.detail_overlay.visible and ui.detail_texture_rect.texture == null)
		else:
			assert(ui.detail_overlay.visible and ui.detail_texture_rect.size == Vector2(640, 420))
			assert(ui.detail_texture_rect.texture.get_size() == Vector2(320, 210))
			assert(ui.detail_texture_rect.texture.resource_path.ends_with("/closeups/" + String(cue[2]) + ".png"))
		if shots.has(i):
			await save_character_shot(shots[i])
		await tap(&"dialogue_advance")
	assert(not ui.is_dialogue_open() and not ui.detail_overlay.visible and not room.input_locked)


func approach_pod(room, id: String, glass := false) -> void:
	for point in room._investigation_panels:
		if point.id != id:
			continue
		var offset := Vector3(0.84, 0, 0.76) if glass else Vector3(0, 0, 0.68)
		var position: Vector3 = point.pod.to_global(point.panel + offset)
		position.y = 0.05
		room.teleport_player(position)
		await _physics_frames(12)
		if glass:
			# Walk in from the aisle so a side trigger cannot pass by placing
			# the player inside the pod collider.
			var forward: Vector3 = -point.pod.global_basis.z
			room.test_mode = true
			room.test_input = Vector2(forward.x, forward.z)
			await _physics_frames(85)
			room.test_input = Vector2.ZERO
			room.test_mode = false
			await _physics_frames(10)
		var target: Dictionary = room._investigation_target()
		assert(target.get("id") == id and target.glass == glass, "Wrong investigation target for " + id)
		assert(room.review_ui._interaction_targets.size() == 1)
		assert(room.review_ui.interaction_name_label.text == ("E：ガラス越しに見る" if glass else "E：情報パネル"))
		return
	assert(false, "No investigation point " + id)


func open_main_door(room, first_cues: Array, shot: String) -> void:
	room.teleport_player(Vector3(10.5, 0.05, -8.2))
	await _physics_frames(12)
	if room.door_fraction < 0.99:
		await tap(&"interact")
		assert(not room.review_ui.is_dialogue_open())
		await _physics_frames(310)
	assert(room.door_fraction >= 0.99)
	if first_cues.is_empty():
		assert(not room.review_ui.is_dialogue_open())
	else:
		await verify_pages(room, first_cues, {1: shot})


func _timeout() -> void:
	push_error("Room 1 formal-path smoke test timed out.")
	quit(1)


func check_v4(room) -> void:
	assert(room.render_viewport.size == Vector2i(640, 360))
	assert(room.render_viewport.msaa_3d == Viewport.MSAA_DISABLED)
	assert(room.pixel_container.stretch_shrink == 2)
	assert(room.pixel_container.texture_filter == CanvasItem.TEXTURE_FILTER_NEAREST)
	assert(room.review_ui.get_viewport() == root)
	assert(room.complete_room_closed.resource_path.ends_with("room1_v4/bake/lighting/room_closed.exr"))
	assert(room.complete_room_open.resource_path.ends_with("room1_v4/bake/lighting/room_open.exr"))
	for receiver: ShaderMaterial in room.complete_shell_materials:
		assert(receiver.get_shader_parameter("lighting_mode") == 2)
		assert(receiver.get_shader_parameter("surface_map").resource_path.begins_with("res://assets/art/room1_v4/"))
	for id: String in room.room_pods:
		for skin: Dictionary in room.room_pod_finishes[id].entries:
			if skin.role not in ["lid", "shell_end", "shell_side"]:
				continue
			var texture: Texture2D = skin.material.get_shader_parameter("color_map")
			assert(texture.resource_path.begins_with("res://assets/art/room1_v4/textures/final/pods/"))
		var armour: ShaderMaterial = room.room_pods[id]._surface_materials[0]
		assert(armour.get_shader_parameter("closed_irradiance").resource_path.ends_with(id + "_closed.exr"))
	assert(room.animation.static_views.has(180) and room.animation.static_views.size() == 5)
	for drawing: Texture2D in room.animation.static_views.values():
		assert(drawing.get_size() == Vector2(128, 128))
	room.teleport_player(Vector3(10.5, 0.05, -4.75))
	await _physics_frames(12)
	assert(room.contact_shadow.visible)
	await save_character_shot("room")
	await press_key(KEY_D, true)
	await _physics_frames(15)
	assert(is_equal_approx(absf(room.player.velocity.x), 1.1))
	assert(room.paper_hero.texture in room.animation.walk)
	await press_key(KEY_D, false)
	await _physics_frames(18)
	assert(room.paper_hero.texture in room.animation.breath)
	# Reproduce both real automatic fidget branches without waiting on RNG choice.
	for action in [0, 1]:
		room.animation.fidget_at = room.animation.idle_time
		for seed in range(30):
			room.animation.rng.seed = seed
			if room.animation.rng.randi_range(0, 1) == action:
				room.animation.rng.seed = seed
				break
		await _frames(2)
		assert(room.animation.fidget == action)
		await _frames(45)
		assert(room.paper_hero.texture in room.animation.fidgets[action].frames)
		await save_character_shot("look" if action == 0 else "touch")
		await _frames(260)
		assert(room.animation.fidget == -1)
	print("PASS: imported v4 textures and 25 EXRs, fine bands, pixel viewport, external UI, five directions, walk and both idle fidgets")


func press_key(key: Key, pressed: bool) -> void:
	var event := InputEventKey.new()
	event.keycode = key
	event.physical_keycode = key
	event.pressed = pressed
	Input.parse_input_event(event)
	Input.flush_buffered_events()
	await _frames(1)


func check_shift_run(room) -> void:
	await press_key(KEY_SHIFT, true)
	await press_key(KEY_D, true)
	await _physics_frames(25)
	assert(room.paper_hero.texture in room.animation.run)
	assert(is_equal_approx(absf(room.player.velocity.x), 2.5))
	await save_character_shot("corridor_run" if room.corridor_view else "room_run")
	await press_key(KEY_D, false)
	await press_key(KEY_SHIFT, false)
	await _physics_frames(18)
	assert(room.paper_hero.texture in room.animation.breath)


func save_character_shot(label: String) -> void:
	if DisplayServer.get_name() == "headless":
		return
	await RenderingServer.frame_post_draw
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(CAPTURE_DIR))
	var image := root.get_texture().get_image()
	assert(image.save_png(CAPTURE_DIR + label + ".png") == OK)
