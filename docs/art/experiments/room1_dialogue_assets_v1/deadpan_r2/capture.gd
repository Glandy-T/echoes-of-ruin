extends SceneTree
## Run with --script and this file's absolute path. Append -- --eye-review for r3
## or -- --aligned-eye-review for r4.

const TITLE := "res://scenes/core/title_screen.tscn"
const ROOM := "res://scenes/areas/military_facility/cryo_room_4f_01_3d.tscn"
const REVIEW := "res://docs/art/experiments/room1_dialogue_assets_v1/"
const DIALOGUE := preload("res://scripts/areas/military_facility/room1_investigation_dialogue.gd")


func _initialize() -> void:
	create_timer(35.0, true).timeout.connect(func() -> void: quit(1))
	call_deferred("_capture")


func _candidate(path: String) -> ImageTexture:
	var image := Image.load_from_file(ProjectSettings.globalize_path(REVIEW + path))
	assert(image != null and image.get_size() == Vector2i(72, 72))
	return ImageTexture.create_from_image(image)


func _capture() -> void:
	assert(change_scene_to_file(TITLE) == OK)
	await process_frame
	await process_frame
	current_scene.start_button.pressed.emit()
	for frame in 35:
		await physics_frame
	await process_frame
	var room = current_scene
	assert(room.scene_file_path == ROOM)
	var ui = room.review_ui
	assert(ui.is_dialogue_open())
	for line in DIALOGUE.OPENING:
		ui._advance_dialogue()

	root.get_node("GameState").set_flag(&"checked_dark_pod", true)
	room.teleport_player(Vector3(10.5, 0.05, -8.2))
	for frame in 12:
		await physics_frame
	var press := InputEventAction.new()
	press.action = &"interact"
	press.pressed = true
	Input.parse_input_event(press)
	await process_frame
	press = InputEventAction.new()
	press.action = &"interact"
	Input.parse_input_event(press)
	for frame in 310:
		await physics_frame
	assert(room.door_fraction >= 0.99 and ui.is_dialogue_open())
	ui._advance_dialogue()
	assert(ui.dialogue_text.text == DIALOGUE.DOOR_AFTER_DARK[1][0])
	var portrait: TextureRect = ui.portrait_texture
	assert(portrait.texture.resource_path.ends_with("/deadpan.png"))
	assert(portrait.size == Vector2(144, 144))

	var textures: Array[Texture2D] = [
		load("res://assets/art/protagonist/portraits/neutral.png"),
		_candidate("confused_r2/confused_r2.png"),
		_candidate("uneasy_r4/uneasy_r4.png"),
		portrait.texture,
		_candidate("deadpan_r2/deadpan_r2.png"),
	]
	var revision := "r2"
	var arguments := OS.get_cmdline_user_args()
	if arguments.has("--eye-review"):
		revision = "r3"
		textures = [_candidate("deadpan_r2/deadpan_r2.png"), _candidate("deadpan_r3/deadpan_r3.png")]
	elif arguments.has("--aligned-eye-review"):
		revision = "r4"
		textures = [
			load("res://assets/art/protagonist/portraits/neutral.png"),
			_candidate("deadpan_r3/deadpan_r3.png"),
			_candidate("deadpan_r4/deadpan_r4.png"),
		]
	var output_dir := REVIEW + "deadpan_" + revision + "/evidence/"
	var bounds := Rect2i(portrait.get_global_rect())
	var strip := Image.create_empty(textures.size() * bounds.size.x, bounds.size.y, false, Image.FORMAT_RGB8)
	paused = true
	for index in textures.size():
		portrait.texture = textures[index]
		await RenderingServer.frame_post_draw
		var image := root.get_texture().get_image()
		assert(image.get_size() == Vector2i(1280, 720))
		image.convert(Image.FORMAT_RGB8)
		strip.blit_rect(image, bounds, Vector2i(index * bounds.size.x, 0))
		if index == textures.size() - 2:
			assert(image.save_png(output_dir + "game_previous.png") == OK)
		if index == textures.size() - 1:
			assert(image.save_png(output_dir + "game_" + revision + ".png") == OK)
	assert(strip.save_png(output_dir + "portraits_game_size.png") == OK)
	quit()
