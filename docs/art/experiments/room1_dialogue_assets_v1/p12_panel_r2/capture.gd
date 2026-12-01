extends SceneTree
## Compose the concept typography and capture it in the real P12 dialogue.
## Append -- --pod-shaped to capture the r3 concept.

const TITLE := "res://scenes/core/title_screen.tscn"
const ROOM := "res://scenes/areas/military_facility/cryo_room_4f_01_3d.tscn"
const REVIEW := "res://docs/art/experiments/room1_dialogue_assets_v1/"
const LINES := preload("res://scripts/areas/military_facility/room1_investigation_dialogue.gd")
const SIZE := Vector2i(320, 210)


func _initialize() -> void:
	create_timer(30.0, true).timeout.connect(func() -> void: quit(1))
	call_deferred("_capture")


func _set_screen_text(
	canvas: SubViewport, font: FontFile, value: String, origin: Vector2, point_size: int, color: Color
) -> void:
	var label := Label.new()
	label.text = value
	label.position = origin
	label.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	label.add_theme_font_override("font", font)
	label.add_theme_font_size_override("font_size", point_size)
	label.add_theme_color_override("font_color", color)
	canvas.add_child(label)


func _compose_panel(directory: String, pod_shaped: bool) -> Image:
	var art := Image.load_from_file(ProjectSettings.globalize_path(directory + "input/concept_panel.png"))
	assert(art != null)
	art.resize(SIZE.x, SIZE.y, Image.INTERPOLATE_NEAREST)

	var canvas := SubViewport.new()
	canvas.size = SIZE
	canvas.disable_3d = true
	canvas.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(canvas)

	var shell := TextureRect.new()
	shell.texture = ImageTexture.create_from_image(art)
	shell.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	shell.size = Vector2(SIZE)
	canvas.add_child(shell)

	var source: FontFile = load("res://assets/fonts/DotGothic16-Regular.ttf")
	var font := source.duplicate() as FontFile
	font.antialiasing = TextServer.FONT_ANTIALIASING_NONE
	font.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
	if pod_shaped:
		_set_screen_text(canvas, font, "P12", Vector2(206, 91), 16, Color("#819f9d"))
		_set_screen_text(canvas, font, "グラン", Vector2(86, 91), 16, Color("#b5d0cb"))
		_set_screen_text(canvas, font, "緊急覚醒完了", Vector2(86, 111), 16, Color("#98b8b5"))
	else:
		_set_screen_text(canvas, font, "P12", Vector2(45, 62), 16, Color("#8baead"))
		_set_screen_text(canvas, font, "グラン", Vector2(45, 84), 32, Color("#b5d6d0"))
		_set_screen_text(canvas, font, "緊急覚醒完了", Vector2(45, 132), 16, Color("#91b6b3"))
	await RenderingServer.frame_post_draw
	var panel := canvas.get_texture().get_image()
	assert(panel.get_size() == SIZE)
	assert(panel.save_png(directory + "p12_panel_concept.png") == OK)
	canvas.queue_free()
	return panel


func _capture() -> void:
	var pod_shaped := OS.get_cmdline_user_args().has("--pod-shaped")
	var directory := REVIEW + ("p12_panel_r3/" if pod_shaped else "p12_panel_r2/")
	var panel := await _compose_panel(directory, pod_shaped)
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
	for cue in LINES.OPENING:
		ui._advance_dialogue()

	for point in room._investigation_panels:
		if point.id == "P12":
			var position: Vector3 = point.pod.to_global(point.panel + Vector3(0, 0, 0.68))
			position.y = 0.05
			room.teleport_player(position)
			break
	for frame in 12:
		await physics_frame
	var target: Dictionary = room._investigation_target()
	assert(target.get("id") == "P12" and not target.glass)
	room._investigate(target)
	ui._advance_dialogue()
	assert(ui.dialogue_text.text == LINES.P12_FIRST[1][0])
	var detail: TextureRect = ui.detail_texture_rect
	assert(detail.size == Vector2(640, 420))
	assert(detail.texture.resource_path.ends_with("/pod_p12_panel.png"))

	paused = true
	await _save_frame(directory, "game_previous")
	detail.texture = ImageTexture.create_from_image(panel)
	await _save_frame(directory, "game_concept")
	quit()


func _save_frame(directory: String, label: String) -> void:
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	assert(image.get_size() == Vector2i(1280, 720))
	assert(image.save_png(directory + "evidence/" + label + ".png") == OK)
