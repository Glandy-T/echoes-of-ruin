extends "res://docs/art/experiments/room1_direction_d_whole_v3/runtime/review.gd"

## Only PixelLab-selected frames are displayed. The one permitted runtime
## change is the established nine-pixel closed-eye delta, copied from the
## approved reference onto an otherwise untouched generated idle frame.
const TRIAL := "res://docs/art/experiments/protagonist_idle_45_pixellab_v1/"
const MANIFEST := TRIAL + "selected.json"
const CAPTURE_DIR := "res://.delivery_uploads/protagonist_idle_45_pixellab_v1/"
const MODES := ["A · Animate with text", "B · Animate with Skeleton"]
const FIDGET_IDLE_RANGE := Vector2(7.0, 10.0)

var sequences := {}
var textures := {}
var blink_textures := {}
var blink_delta := []
var mode := 0
var idle_time := 0.0
var blink_at := 3.4
var double_blink := false
var next_fidget := 8.5
var active_action := ""
var action_time := 0.0
var recording := false
var automatic_fidgets := true
var reset_after_movement := false
var rng := RandomNumberGenerator.new()
var selected_frame := ""

func _ready() -> void:

	super._ready()
	_load_selection()
	rng.randomize()
	_reset_timeline()
	start_trial.call_deferred()


func _load_selection() -> void:

	assert(FileAccess.file_exists(MANIFEST), "Missing PixelLab selection manifest.")
	var parsed: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(MANIFEST))
	assert(parsed.get("schema") == 1, "Unexpected selected.json schema.")
	for name: String in ["A", "B", "look", "touch"]:
		var entries: Array = parsed.get(name, [])
		assert(not entries.is_empty(), "No selected PixelLab frames for " + name)
		sequences[name] = entries
		for entry: Dictionary in entries:
			var path := TRIAL + String(entry.file)
			var image := Image.load_from_file(path)
			assert(image != null and image.get_size() == Vector2i(128, 128), "Invalid frame: " + path)
			textures[path] = ImageTexture.create_from_image(image)
	var base := Image.load_from_file(TRIAL + String(parsed.base))
	var blink := Image.load_from_file(TRIAL + String(parsed.blink))
	assert(base != null and blink != null and base.get_size() == blink.get_size())
	for y in base.get_height():
		for x in base.get_width():
			if base.get_pixel(x, y) != blink.get_pixel(x, y):
				blink_delta.append({"point": Vector2i(x, y), "colour": blink.get_pixel(x, y)})
	assert(blink_delta.size() == 9, "The approved blink must remain a nine-pixel delta.")


func start_trial() -> void:

	while not d_ready:
		await get_tree().process_frame
	finish_exit()
	review_ui.close_dialogue()
	teleport_player(AISLE)
	update_follow_camera()
	paper_facing_left = true
	info.get_parent().hide()
	_update_title()
	if "--capture-pixellab-idle" in OS.get_cmdline_user_args():
		await capture_review()


func _input(event: InputEvent) -> void:

	if not event is InputEventKey or not event.pressed or event.echo:
		return
	if event.keycode in [KEY_1, KEY_2]:
		mode = event.keycode - KEY_1
		_update_title()
		get_viewport().set_input_as_handled()
	elif event.keycode == KEY_Q:
		_start_action("look")
		get_viewport().set_input_as_handled()
	elif event.keycode == KEY_E:
		_start_action("touch")
		get_viewport().set_input_as_handled()


func _update_title() -> void:

	get_window().title = "Room 1 · 45° PixelLab 待机 | 1 / 2 呼吸 · Q 环顾 · E 轻抚手臂 | " + MODES[mode]


func _schedule_blink() -> void:

	blink_at = idle_time + rng.randf_range(3.0, 6.0)
	double_blink = rng.randf() < 0.2


func _reset_timeline() -> void:

	idle_time = 0.0
	active_action = ""
	action_time = 0.0
	_schedule_blink()
	next_fidget = rng.randf_range(FIDGET_IDLE_RANGE.x, FIDGET_IDLE_RANGE.y)


func _start_action(name: String) -> void:

	if sequences[name].is_empty():
		return
	active_action = name
	action_time = 0.0


func _entry_at(name: String, time: float) -> Dictionary:

	var entries: Array = sequences[name]
	var total := 0.0
	for entry: Dictionary in entries:
		total += float(entry.ms) / 1000.0
		if time < total:
			return entry
	return entries.back()


func _idle_entry() -> Dictionary:

	var name := "A" if mode == 0 else "B"
	var entries: Array = sequences[name]
	var total_ms := 0
	for entry: Dictionary in entries:
		total_ms += int(entry.ms)
	var time_ms := int(fposmod(idle_time * 1000.0, float(total_ms)))
	var elapsed := 0
	for entry: Dictionary in entries:
		elapsed += int(entry.ms)
		if time_ms < elapsed:
			return entry
	return entries.back()


func _blinking() -> bool:

	var offset := idle_time - blink_at
	return (offset >= 0.0 and offset < 0.11) or (double_blink and offset >= 0.33 and offset < 0.44)


func _texture_for(entry: Dictionary, blink: bool) -> Texture2D:

	var path := TRIAL + String(entry.file)
	if not blink:
		return textures[path]
	if blink_textures.has(path):
		return blink_textures[path]
	var image := Image.load_from_file(path)
	for delta: Dictionary in blink_delta:
		image.set_pixel(delta.point.x, delta.point.y, delta.colour)
	var texture := ImageTexture.create_from_image(image)
	blink_textures[path] = texture
	return texture


func _set_entry(entry: Dictionary, blink: bool) -> void:

	selected_frame = String(entry.file) + ("#blink" if blink else "")
	paper_hero.texture = _texture_for(entry, blink)
	bloom_paper_hero.texture = paper_hero.texture
	paper_light_material.set_shader_parameter("paper_texture", paper_hero.texture)
	paper_hero.flip_h = not paper_facing_left
	_sync_paper_hero()


func _advance_idle(delta: float) -> void:

	if not active_action.is_empty():
		action_time += delta
		var entries: Array = sequences[active_action]
		var total_ms := 0
		for entry: Dictionary in entries:
			total_ms += int(entry.ms)
		_set_entry(_entry_at(active_action, action_time), false)
		if action_time >= float(total_ms) / 1000.0:
			active_action = ""
			action_time = 0.0
		return
	idle_time += delta
	if automatic_fidgets and idle_time >= next_fidget:
		_start_action("look" if rng.randi() % 2 == 0 else "touch")
		next_fidget = idle_time + rng.randf_range(FIDGET_IDLE_RANGE.x, FIDGET_IDLE_RANGE.y)
		return
	while idle_time >= blink_at + 0.44:
		_schedule_blink()
	_set_entry(_idle_entry(), _blinking())


func _update_paper_animation(delta: float) -> void:

	if sequences.is_empty() or Vector2(player.velocity.x, player.velocity.z).length() > 0.03:
		reset_after_movement = true
		super._update_paper_animation(delta)
		return
	if reset_after_movement:
		_reset_timeline()
		reset_after_movement = false
	paper_walking = false
	stride_phase = 0.0
	foot_contacts = IDLE_CONTACT
	if not recording:
		_advance_idle(delta)


func capture_review() -> void:

	for _i in 80:
		await get_tree().process_frame
	recording = true
	set_process(false)
	set_physics_process(false)
	capture_camera_lock = true
	get_node("PixelPresentation").set_process(false)
	assert(render_viewport.size == Vector2i(640, 360))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(CAPTURE_DIR))
	var camera_transform := render_camera.global_transform
	var camera_fov := render_camera.fov
	var capture := {"fps": 20, "tracks": {"A": [], "B": [], "fidget": []}}
	automatic_fidgets = false
	for mode_index in 2:
		mode = mode_index
		rng.seed = 4500
		_reset_timeline()
		for index in 180:
			_advance_idle(0.05)
			await get_tree().process_frame
			render_camera.global_transform = camera_transform
			render_camera.fov = camera_fov
			await RenderingServer.frame_post_draw
			var image := render_viewport.get_texture().get_image()
			assert(image.get_size() == Vector2i(640, 360))
			image.resize(1280, 720, Image.INTERPOLATE_NEAREST)
			assert(image.save_png(CAPTURE_DIR + ("ab_%d_%03d.png" % [mode_index, index])) == OK)
			capture["tracks"]["A" if mode_index == 0 else "B"].append(selected_frame)
	# Full idle starts with A, triggers look then touch, and returns to A.
	mode = 0
	rng.seed = 4500
	_reset_timeline()
	for index in 300:
		if index == 90:
			_start_action("look")
		elif index == 190:
			_start_action("touch")
		_advance_idle(0.05)
		await get_tree().process_frame
		render_camera.global_transform = camera_transform
		render_camera.fov = camera_fov
		await RenderingServer.frame_post_draw
		var image := render_viewport.get_texture().get_image()
		image.resize(1280, 720, Image.INTERPOLATE_NEAREST)
		assert(image.save_png(CAPTURE_DIR + ("fidget_%03d.png" % index)) == OK)
		capture["tracks"]["fidget"].append(selected_frame)
	FileAccess.open(TRIAL + "capture.json", FileAccess.WRITE).store_string(JSON.stringify(capture, "\t"))
	get_tree().quit()
