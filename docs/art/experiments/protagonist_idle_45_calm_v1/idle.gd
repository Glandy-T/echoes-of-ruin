extends "res://docs/art/experiments/room1_direction_d_whole_v3/runtime/review.gd"

const TRIAL := "res://docs/art/experiments/protagonist_idle_45_calm_v1/"
const OPTIONS := ["A · 自然眨眼", "B · 衣褶明暗与眨眼", "C · 衣褶、眨眼与垂眼"]
const CAPTURE_PATH := "res://.delivery_uploads/calm_frames/"
var variants := {}
var mode := 0
var clock := 0.0
var blink_start := 0.0
var blink_twice := false
var breath_start := 0.0
var breath_period := 4.1
var glance_start := 0.0
var glance_duration := 1.4
var rng := RandomNumberGenerator.new()
var selected_frame := ""
var recording := false

func _ready() -> void:
	super._ready()
	for b in 3:
		for g in 3:
			for eye in 2:
				var key := "%d_%d_%d" % [b,g,eye]
				var frame_image := Image.load_from_file(TRIAL + "art/frames/" + key + ".png")
				assert(frame_image != null)
				variants[key] = ImageTexture.create_from_image(frame_image)
	rng.randomize()
	reset_idle_clock()
	start_calm.call_deferred()

func start_calm() -> void:
	while not d_ready:
		await get_tree().process_frame
	finish_exit()
	review_ui.close_dialogue()
	teleport_player(AISLE)
	update_follow_camera()
	paper_facing_left = true
	info.get_parent().hide()
	update_title()
	if "--capture-calm" in OS.get_cmdline_user_args():
		await capture_review()

func update_title() -> void:
	get_window().title = "Room 1 · 45° 待机   |   1 / 2 / 3   |   " + OPTIONS[mode]

func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode in [KEY_1, KEY_2, KEY_3]:
			mode = event.keycode - KEY_1
			update_title()
			get_viewport().set_input_as_handled()

func plan_blink() -> void:
	blink_twice = rng.randf() < 0.2

func reset_idle_clock() -> void:
	clock = 0.0
	breath_start = 0.0
	breath_period = rng.randf_range(3.8,4.4)
	blink_start = rng.randf_range(3.0,6.0)
	plan_blink()
	glance_start = rng.randf_range(7.0,10.0)
	glance_duration = rng.randf_range(1.2,1.6)

func advance_idle(dt: float) -> void:
	clock += dt
	while clock >= breath_start + breath_period:
		breath_start += breath_period
		breath_period = rng.randf_range(3.8,4.4)
	while clock >= blink_start + 0.44:
		blink_start += rng.randf_range(3.0,6.0)
		plan_blink()
	while clock >= glance_start + glance_duration:
		glance_start += rng.randf_range(7.0,10.0)
		glance_duration = rng.randf_range(1.2,1.6)
	var breath_phase := (clock - breath_start) / breath_period
	var breath := 0
	if mode >= 1 and breath_phase > 0.18 and breath_phase < 0.8:
		breath = 2 if breath_phase > 0.39 and breath_phase < 0.59 else 1
	var glance_phase := (clock - glance_start) / glance_duration
	var glance := 0
	if mode == 2 and glance_phase >= 0.0 and glance_phase < 1.0:
		glance = 2 if glance_phase >= 0.25 and glance_phase < 0.75 else 1
	var t := clock - blink_start
	var closed := (t >= 0 and t < 0.11) or (blink_twice and t >= 0.33 and t < 0.44)
	selected_frame = "%d_%d_%d" % [breath,glance,int(closed)]
	paper_hero.texture = variants[selected_frame]
	bloom_paper_hero.texture = paper_hero.texture
	paper_light_material.set_shader_parameter("paper_texture",paper_hero.texture)
	paper_hero.flip_h = not paper_facing_left
	_sync_paper_hero()

func _update_paper_animation(delta: float) -> void:
	if variants.size() != 18 or not is_instance_valid(player) or walk_drawings.is_empty():
		super._update_paper_animation(delta)
		return
	if Vector2(player.velocity.x,player.velocity.z).length() > 0.03:
		super._update_paper_animation(delta)
		return
	if paper_walking:
		reset_idle_clock()
	paper_walking = false
	stride_phase = 0.0
	foot_contacts = IDLE_CONTACT
	if not recording:
		advance_idle(delta)

func capture_review() -> void:
	for i in 80:
		await get_tree().process_frame
	recording = true
	set_process(false)
	set_physics_process(false)
	capture_camera_lock = true
	if review_ui.get("pause_button"):
		review_ui.pause_button.hide()
	assert(render_viewport.size == Vector2i(640,360))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(CAPTURE_PATH))
	var locked_camera := render_camera.global_transform
	var locked_fov := render_camera.fov
	get_node("PixelPresentation").set_process(false)
	var tracks := []
	for trial in 3:
		var key := InputEventKey.new()
		key.keycode = KEY_1 + trial
		key.pressed = true
		get_viewport().push_input(key,true)
		assert(mode == trial)
		rng.seed = 45
		reset_idle_clock()
		var track := []
		for i in 300:
			advance_idle(0.0 if i == 0 else 0.05)
			await get_tree().process_frame
			render_camera.global_transform = locked_camera
			render_camera.fov = locked_fov
			await RenderingServer.frame_post_draw
			var frame_image := render_viewport.get_texture().get_image()
			assert(frame_image.get_size() == Vector2i(640,360))
			frame_image.resize(1280,720,Image.INTERPOLATE_NEAREST)
			assert(render_viewport.size == Vector2i(640,360))
			if i % 100 == 0:
				print(trial, " ", i, " viewport ", render_viewport.size, " player ", player.position, " camera ",render_camera.position)
			if i == 0 and trial == 0:
				assert(frame_image.save_png(TRIAL+"room.png") == OK)
			var crop := frame_image.get_region(Rect2i(480,200,320,340))
			assert(crop.save_png(CAPTURE_PATH+"%d_%03d.png"%[trial,i]) == OK)
			track.append(selected_frame)
		tracks.append(track)
	FileAccess.open(TRIAL+"capture.json",FileAccess.WRITE).store_string(JSON.stringify({"fps":20,"seconds":15,"seed":45,"tracks":tracks}))
	get_tree().quit()
