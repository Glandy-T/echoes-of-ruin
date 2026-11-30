extends "res://docs/art/experiments/protagonist_idle_45_pixellab_v1/runtime/idle.gd"

const REFINE := "res://docs/art/experiments/protagonist_idle_45_refine_v1/"
const DUMP := "res://.delivery_uploads/protagonist_idle_45_refine_v1/"
const CONTACT_REFINED := preload("contact.gdshader")
const DURATIONS := [1050, 750, 950, 650]
const PERIOD := 3.4

var phase_start := 0.0
var cycle_scale := 1.0
var old_shadow := false
var idle_plane: PlaneMesh
var gait_plane: Mesh
var new_shadow_material: ShaderMaterial
var cycle_lengths := []

func _load_selection() -> void:
	super._load_selection()
	sequences.erase("A")
	for i in DURATIONS.size():
		sequences.B[i].ms = DURATIONS[i]
	if "--probe-feet" in OS.get_cmdline_user_args():
		return
	for action in ["look", "touch"]:
		for entry: Dictionary in sequences[action]:
			var file := String(entry.file).get_file()
			if file == "base.png":
				continue
			entry.file = "../protagonist_idle_45_refine_v1/refined/" + file
			var path := TRIAL + String(entry.file)
			if not textures.has(path):
				var image := Image.load_from_file(path)
				assert(image != null and image.get_size() == Vector2i(128, 128), path)
				textures[path] = ImageTexture.create_from_image(image)

func _reset_timeline() -> void:
	super._reset_timeline()
	phase_start = 0.0
	_new_cycle()

func _new_cycle() -> void:
	cycle_scale = rng.randf_range(0.88, 1.12)
	if recording:
		cycle_lengths.append(PERIOD * cycle_scale)

func _idle_entry() -> Dictionary:
	while idle_time - phase_start >= PERIOD * cycle_scale:
		phase_start += PERIOD * cycle_scale
		_new_cycle()
	return _entry_at("B", (idle_time - phase_start) / cycle_scale)

func _input(event: InputEvent) -> void:
	if sequences.is_empty() or not event is InputEventKey or not event.pressed or event.echo:
		return
	if event.keycode in [KEY_Q, KEY_E]:
		_start_action("look" if event.keycode == KEY_Q else "touch")
		get_viewport().set_input_as_handled()

func _update_title() -> void:
	get_window().title = "Room 1 · 慢速呼吸 B ｜ Q 环顾 · E 抚臂"

func _sole_centre(pixel: Vector2) -> Vector2:
	var flip := -1.0 if paper_hero.flip_h else 1.0
	var size_m := paper_hero.pixel_size
	var point := paper_hero.global_position + contact_shadow.global_basis.x * ((pixel.x - 64.0) * size_m * flip)
	point += Vector3.UP * ((64.0 - pixel.y) * size_m)
	var screen := render_camera.unproject_position(point)
	var ray := render_camera.project_ray_normal(screen)
	var origin := render_camera.project_ray_origin(screen)
	var hit := origin + ray * ((contact_shadow.global_position.y - origin.y) / ray.y)
	var local := contact_shadow.to_local(hit)
	return Vector2(local.x, local.z)

func _sync_character_grounding() -> void:
	super._sync_character_grounding()
	if not is_instance_valid(contact_shadow):
		return
	if idle_plane == null:
		gait_plane = contact_shadow.mesh
		idle_plane = PlaneMesh.new()
		idle_plane.size = Vector2(1.6, 1.0)
		new_shadow_material = ShaderMaterial.new()
		new_shadow_material.shader = CONTACT_REFINED
	var use_idle := not old_shadow and style_building_enabled and not paper_walking and not corridor_view
	contact_shadow.mesh = idle_plane if use_idle else gait_plane
	contact_shadow.material_override = new_shadow_material if use_idle else contact_material
	if use_idle and contact_shadow.visible:
		new_shadow_material.set_shader_parameter("left_xz", _sole_centre(Vector2(51.0, 124.0)))
		new_shadow_material.set_shader_parameter("right_xz", _sole_centre(Vector2(66.5, 127.0)))

func _snapshot(name: String) -> void:
	await RenderingServer.frame_post_draw
	var image := render_viewport.get_texture().get_image()
	assert(image.get_size() == Vector2i(640, 360))
	assert(image.save_png(DUMP + name + ".png") == OK)

func capture_review() -> void:
	for i in 80:
		await get_tree().process_frame
	recording = true
	set_process(false)
	set_physics_process(false)
	capture_camera_lock = true
	get_node("PixelPresentation").set_process(false)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(DUMP))
	rng.seed = 514
	_reset_timeline()
	automatic_fidgets = false
	_set_entry(sequences.B[0], false)
	for legacy in [true, false]:
		old_shadow = legacy
		_sync_character_grounding()
		await _snapshot("foot_before" if legacy else "foot_after")
	contact_shadow.hide()
	await _snapshot("foot_no_shadow")
	_sync_character_grounding()
	var report := {"viewport":[640,360], "fps":20, "poses":[], "cycles_s":cycle_lengths}
	for key in ["left_xz","right_xz"]:
		var xz: Vector2 = new_shadow_material.get_shader_parameter(key)
		var uv := render_camera.unproject_position(contact_shadow.to_global(Vector3(xz.x, 0, xz.y)))
		report[key] = [xz.x,xz.y]
		report[key + "_screen"] = [uv.x,uv.y]
	if "--probe-feet" in OS.get_cmdline_user_args():
		FileAccess.open(DUMP + "feet.json", FileAccess.WRITE).store_string(JSON.stringify(report))
		get_tree().quit()
		return
	var gait_samples := 0
	paper_walking = true
	for gait in [WALK_CONTACTS, RUN_CONTACTS]:
		for contact: Vector4 in gait:
			foot_contacts = contact
			_sync_character_grounding()
			assert(contact_shadow.mesh == gait_plane and contact_shadow.material_override == contact_material)
			var sign_x := -1.0 if paper_hero.flip_h else 1.0
			var centres: Vector2 = contact_material.get_shader_parameter("contacts")
			assert(centres.is_equal_approx((Vector2(contact.x,contact.y)-Vector2(64,64))*paper_hero.pixel_size*sign_x))
			var weights: Vector2 = contact_material.get_shader_parameter("weights")
			assert(weights.is_equal_approx(Vector2(contact.z, contact.w)))
			gait_samples += 1
	report["original_gait_contacts_checked"] = gait_samples
	paper_walking = false
	foot_contacts = IDLE_CONTACT
	_sync_character_grounding()
	for i in 400:
		if i in [115, 245]:
			var key := InputEventKey.new()
			key.keycode = KEY_Q if i == 115 else KEY_E
			key.pressed = true
			_input(key)
		_advance_idle(0.05)
		await get_tree().process_frame
		await _snapshot("idle_%03d" % i)
		report.poses.append(selected_frame)
	FileAccess.open(REFINE + "capture.json", FileAccess.WRITE).store_string(JSON.stringify(report, "\t"))
	get_tree().quit()
