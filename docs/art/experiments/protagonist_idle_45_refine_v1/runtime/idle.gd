extends "res://docs/art/experiments/protagonist_idle_45_pixellab_v1/runtime/idle.gd"

const REFINE := "res://docs/art/experiments/protagonist_idle_45_refine_v1/"
const DUMP := "res://.delivery_uploads/protagonist_idle_45_refine_v1/"
const CONTACT_REFINED := preload("contact.gdshader")
const DURATIONS := [1050, 750, 950, 650]
const PERIOD := 3.4
# Source exposure and hold in milliseconds. Zero is the accepted resting pose.
const LOOK_TIMING := [
	Vector2i(0, 180), Vector2i(1, 200), Vector2i(2, 200), Vector2i(3, 200),
	Vector2i(4, 200), Vector2i(6, 750), Vector2i(7, 200), Vector2i(8, 200),
	Vector2i(9, 200), Vector2i(10, 750), Vector2i(12, 200), Vector2i(14, 200),
	Vector2i(16, 200), Vector2i(0, 180),
]

var phase_start := 0.0
var cycle_scale := 1.0
var old_shadow := false
var comparison_material: ShaderMaterial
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
	var rest: String = sequences.look[0].file
	var look_frames: Array = []
	for exposure: Vector2i in LOOK_TIMING:
		var file := rest if exposure.x == 0 else "look1_%02d.png" % exposure.x
		look_frames.append({"file":file, "ms":exposure.y})
	sequences.look = look_frames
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

func _stride_envelope(contact: Vector4) -> Vector2:
	var flip := -1.0 if paper_hero.flip_h else 1.0
	var left := (contact.x - 64.0) * paper_hero.pixel_size * flip if contact.z > 0.0 else 0.0
	var right := (contact.y - 64.0) * paper_hero.pixel_size * flip if contact.w > 0.0 else 0.0
	return Vector2((left + right) * 0.29, clampf(0.27 + absf(right - left) * 0.27, 0.29, 0.46))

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
		comparison_material = ShaderMaterial.new()
		comparison_material.shader = preload("contact_before.gdshader")
	var unified := style_building_enabled and not corridor_view
	var original_gait := old_shadow and paper_walking
	var use_plane := unified and not original_gait
	contact_shadow.mesh = idle_plane if use_plane else gait_plane
	contact_shadow.material_override = (comparison_material if old_shadow else new_shadow_material) if use_plane else contact_material
	if not use_plane or not contact_shadow.visible:
		return
	var left := _sole_centre(Vector2(51.0, 124.0))
	var right := _sole_centre(Vector2(66.5, 127.0))
	var weights := Vector2.ONE
	if paper_walking:
		weights = Vector2(foot_contacts.z, foot_contacts.w)
		var flip := -1.0 if paper_hero.flip_h else 1.0
		var scale_x := paper_hero.pixel_size * flip
		left = Vector2((foot_contacts.x - 64.0) * scale_x, -0.025)
		right = Vector2((foot_contacts.y - 64.0) * scale_x, 0.025)
		# A missing contact is stored as x=0 in the gait table. Keep the
		# airborne side near the body's axis; never expand toward that sentinel.
		if weights.y <= 0.0:
			right.x = 0.0
		if weights.x <= 0.0:
			left.x = 0.0
	var active := comparison_material if old_shadow else new_shadow_material
	active.set_shader_parameter("left_xz", left)
	active.set_shader_parameter("right_xz", right)
	if not old_shadow:
		active.set_shader_parameter("stance_weight", weights)
		var centre := (left + right) * 0.5
		var radius := Vector2(0.169, 0.145) + (right-left).abs()*Vector2(0.5,0.45)
		if paper_walking:
			var gait := RUN_CONTACTS if run_drawings.has(paper_hero.texture) else WALK_CONTACTS
			var t := fposmod(stride_phase,1.0) * gait.size()
			var i := floori(t) % gait.size()
			var envelope := _stride_envelope(gait[i]).lerp(_stride_envelope(gait[(i+1)%gait.size()]), smoothstep(0.0,1.0,t-floorf(t)))
			centre = Vector2(envelope.x, 0.0)
			radius = Vector2(envelope.y, 0.176)
		active.set_shader_parameter("body_xz", centre)
		active.set_shader_parameter("body_radius", radius)

func _measure_blob(label: String) -> void:
	# Reveal the full ground shape for connectivity checks; beauty stills keep the actor.
	var sprites := [paper_hero, bloom_paper_hero, door_glow_actor]
	var visibility := []
	for sprite: Sprite3D in sprites:
		visibility.append(sprite.visible)
		sprite.hide()
	await _snapshot(label + "_mask_on")
	contact_shadow.hide()
	await _snapshot(label + "_mask_off")
	for i in sprites.size():
		sprites[i].visible = visibility[i]
	_sync_character_grounding()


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
	var report := {"viewport":[640,360], "fps":20, "poses":[], "cycles_s":cycle_lengths, "look_sequence":sequences.look}
	for key in ["left_xz","right_xz"]:
		var xz: Vector2 = new_shadow_material.get_shader_parameter(key)
		var uv := render_camera.unproject_position(contact_shadow.to_global(Vector3(xz.x, 0, xz.y)))
		report[key] = [xz.x,xz.y]
		report[key + "_screen"] = [uv.x,uv.y]
	await _measure_blob("standing")
	var saved_velocity := player.velocity
	var samples := 0
	for gait in [WALK_CONTACTS, RUN_CONTACTS]:
		for i in gait.size():
			paper_walking = true
			var running: bool = gait.size() == RUN_CONTACTS.size()
			paper_hero.texture = run_drawings[i] if running else walk_drawings[i]
			bloom_paper_hero.texture = paper_hero.texture
			paper_light_material.set_shader_parameter("paper_texture", paper_hero.texture)
			stride_phase = (float(i) + 0.05) / gait.size()
			foot_contacts = gait[i]
			_sync_character_grounding()
			assert(contact_shadow.material_override == new_shadow_material)
			var weights: Vector2 = new_shadow_material.get_shader_parameter("stance_weight")
			assert(weights == Vector2(foot_contacts.z, foot_contacts.w))
			await _measure_blob(("run_check_%02d" if running else "walk_check_%02d") % i)
			samples += 1
	report["gait_weights_checked"] = samples
	# Take three exposures through the normal walk drawing / contact selection.
	player.velocity = Vector3(-1.1,0,0)
	for index in [0,3,6]:
		stride_phase = (index + 0.1) / WALK_CONTACTS.size()
		_update_paper_animation(0.0)
		assert(paper_walking and stride_index == index and foot_contacts == WALK_CONTACTS[index])
		# The evidence camera pauses _process, which normally binds the active drawing.
		paper_light_material.set_shader_parameter("paper_texture", paper_hero.texture)
		for legacy in [true,false]:
			old_shadow = legacy
			_sync_character_grounding()
			await _snapshot("walk_%02d_%s" % [index, "before" if legacy else "after"])
		await _measure_blob("walk_%02d" % index)
	player.velocity = saved_velocity
	paper_walking = false
	reset_after_movement = false
	foot_contacts = IDLE_CONTACT
	_set_entry(sequences.B[0], false)
	_sync_character_grounding()
	if "--probe-feet" in OS.get_cmdline_user_args():
		get_tree().quit()
		return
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
