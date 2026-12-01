extends SceneTree
## Run from the repository with --script and this file's absolute path.

const TITLE := "res://scenes/core/title_screen.tscn"
const ROOM := "res://scenes/areas/military_facility/cryo_room_4f_01_3d.tscn"
const REVIEW_ROOT := "res://docs/art/experiments/room1_dialogue_assets_v1/"
const EVIDENCE := REVIEW_ROOT + "uneasy_r3/evidence/"


func _initialize() -> void:
	create_timer(30.0, true).timeout.connect(func() -> void: quit(1))
	call_deferred("_capture")


func _candidate(path: String) -> ImageTexture:
	var image := Image.load_from_file(ProjectSettings.globalize_path(REVIEW_ROOT + path))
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
	assert(current_scene.scene_file_path == ROOM)
	var ui = current_scene.review_ui
	assert(ui.is_dialogue_open())
	ui._advance_dialogue()
	assert(ui.dialogue_text.text == "寒っ……ここ、どこ？")
	var portrait: TextureRect = ui.portrait_texture
	assert(portrait.texture.resource_path.ends_with("/uneasy.png"))
	assert(portrait.size == Vector2(144, 144))

	var textures: Array[Texture2D] = [
		load("res://assets/art/protagonist/portraits/neutral.png"),
		_candidate("confused_r2/confused_r2.png"),
		_candidate("uneasy_r2/uneasy_r2.png"),
		_candidate("uneasy_r3/uneasy_r3.png"),
	]
	var bounds := Rect2i(portrait.get_global_rect())
	var strip := Image.create_empty(4 * bounds.size.x, bounds.size.y, false, Image.FORMAT_RGB8)
	paused = true
	for index in textures.size():
		portrait.texture = textures[index]
		await RenderingServer.frame_post_draw
		var image := root.get_texture().get_image()
		assert(image.get_size() == Vector2i(1280, 720))
		image.convert(Image.FORMAT_RGB8)
		strip.blit_rect(image, bounds, Vector2i(index * bounds.size.x, 0))
		if index >= 2:
			var label := "r2" if index == 2 else "r3"
			assert(image.save_png(EVIDENCE + "game_" + label + ".png") == OK)
	assert(strip.save_png(EVIDENCE + "portraits_game_size.png") == OK)
	quit()
