extends SceneTree
## Art review harness. Run with --script followed by this file's absolute path.

const TITLE := "res://scenes/core/title_screen.tscn"
const ROOM := "res://scenes/areas/military_facility/cryo_room_4f_01_3d.tscn"
const REVIEW_DIR := "res://docs/art/experiments/room1_dialogue_assets_v1/confused_r2/"


func _initialize() -> void:
	create_timer(30.0, true).timeout.connect(func() -> void: quit(1))
	call_deferred("_capture")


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
	var portrait: TextureRect = ui.portrait_texture
	assert(portrait.size == Vector2(144, 144))
	assert(portrait.texture.resource_path.ends_with("/confused.png"))

	var candidate := Image.load_from_file(ProjectSettings.globalize_path(REVIEW_DIR + "confused_r2.png"))
	assert(candidate != null and candidate.get_size() == Vector2i(72, 72))
	var bounds := Rect2i(portrait.get_global_rect())
	var strip := Image.create_empty(3 * bounds.size.x, bounds.size.y, false, Image.FORMAT_RGB8)
	paused = true
	var previous := await _save_frame("game_previous")
	portrait.texture = load("res://assets/art/protagonist/portraits/neutral.png")
	var neutral := await _save_frame("game_neutral")
	portrait.texture = ImageTexture.create_from_image(candidate)
	var revised := await _save_frame("game_r2")
	for index in 3:
		var image: Image = [neutral, previous, revised][index]
		image.convert(Image.FORMAT_RGB8)
		strip.blit_rect(image, bounds, Vector2i(index * bounds.size.x, 0))
	assert(strip.save_png(REVIEW_DIR + "evidence/portraits_game_size.png") == OK)
	quit()


func _save_frame(label: String) -> Image:
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	assert(image.get_size() == Vector2i(1280, 720))
	assert(image.save_png(REVIEW_DIR + "evidence/" + label + ".png") == OK)
	return image
