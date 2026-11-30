extends "res://docs/art/experiments/room1_direction_d_whole_v3/runtime/capture.gd"

const OUT_V4 := "res://docs/art/experiments/room1_direction_d_whole_v4/evidence/"
var view_records := {}

func save_image(frame: Image, path: String) -> void:
	assert(frame.get_size() == Vector2i(1280, 720), path)
	assert(frame.save_png(OUT_V4 + path + ".png") == OK, path)

func image() -> Image:
	sync_room()
	room._sync_paper_lighting()
	await frames(4)
	await RenderingServer.frame_post_draw
	var frame: Image = room.render_viewport.get_texture().get_image()
	assert(frame.get_size() in [Vector2i(640, 360), Vector2i(1280, 720)])
	if frame.get_width() == 640:
		frame.resize(1280, 720, Image.INTERPOLATE_NEAREST)
	return frame

func art_pair(tag: String) -> void:
	room.set_reference_v3(true)
	room.set_light_grade(1)
	await shot_v3(tag + "_v3")
	room.set_reference_v3(false)
	room.set_light_grade(0)
	await shot_v3(tag + "_v4")

func sequence(tag: String) -> void:
	room._set_entry(room.sequences.B[0], false)
	await art_pair(tag)
	await press(KEY_U)
	checks[tag + "_frozen_native"] = not room.style_building_enabled and room.render_viewport.size == Vector2i(1280, 720)
	await shot_v3(tag + "_frozen")
	await press(KEY_U)
	checks[tag + "_v4_low"] = room.style_building_enabled and room.render_viewport.size == Vector2i(640, 360)
	view_records[tag] = {"camera": str(camera.global_transform), "fov": camera.fov}

func pod_detail(id: String, front_row: bool) -> void:
	var pod := room.room_pods[id] as Node3D
	var base := pod.global_position
	var aisle_side := -1.0 if front_row else 1.0
	var near_z := base.z + 2.85 * aisle_side
	look(Vector3(base.x + 0.60, 1.32, near_z), Vector3(base.x, 0.44, base.z + 0.22 * aisle_side), 52.0)
	await art_pair("details/" + id)
	if front_row:
		room.set_light_grade(1)
		await shot_v3("details/" + id + "_seven")
		room.set_light_grade(0)

func action_review() -> void:
	room.automatic_fidgets = false
	room.rng.seed = 29076
	room._reset_timeline()
	for index in 270:
		if index in [95, 185]:
			var letter := KEY_Q if index == 95 else KEY_E
			var event := InputEventKey.new()
			event.keycode = letter
			event.physical_keycode = letter
			event.pressed = true
			get_viewport().push_input(event, true)
			var release := event.duplicate() as InputEventKey
			release.pressed = false
			get_viewport().push_input(release, true)
			var expected := "look" if index == 95 else "touch"
			checks[expected + "_key_switch"] = room.active_action == expected
		room._advance_idle(0.05)
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var frame: Image = room.render_viewport.get_texture().get_image()
		assert(frame.get_size() == Vector2i(640,360))
		assert(frame.save_png(OUT_V4 + "idle/%03d.png" % index) == OK)

func walk_take(output_folder: String) -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT_V4 + output_folder))
	await place(Vector3(11.05,.05,-3.25))
	room.capture_camera_lock = false
	room.set_physics_process(true)
	room.set_process(true)
	room.test_input = Vector2(1,0)
	var origin: float = room.player.global_position.x
	for tick in 144:
		await get_tree().physics_frame
		if tick % 6 == 5:
			await RenderingServer.frame_post_draw
			var frame: Image = room.render_viewport.get_texture().get_image()
			assert(frame.get_size() == Vector2i(640, 360))
			assert(frame.save_png(OUT_V4 + "%s/%03d.png" % [output_folder, tick / 6]) == OK)
			walk_data.append({"t": (tick + 1) / 60.0,
				"x": room.player.global_position.x, "gait_frame": room.stride_index})
	checks.walk_distance = room.player.global_position.x - origin

func capture_grade_preview() -> void:
	room.set_light_grade(0)
	await shot_v3("grades/soft")
	await press(KEY_V)
	assert(room.light_grade == 2)
	await shot_v3("grades/fine")
	await press(KEY_V)
	assert(room.light_grade == 1)
	await shot_v3("grades/seven")
	await press(KEY_V)
	assert(room.light_grade == 0)
	await press(KEY_V)
	await press(KEY_U)
	assert(not room.style_building_enabled)
	await press(KEY_U)
	assert(room.style_building_enabled and room.light_grade == 2)
	await shot_v3("grades/fine_restored")
	await walk_take("grades/walk")
	room.test_input = Vector2.ZERO
	get_tree().quit()
func capture() -> void:
	room = get_parent()
	await frames(125)
	assert(room and room.d_ready)
	for folder in ["qa", "walk", "idle", "details", "occlusion"]:
		DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT_V4 + folder))
	room.finish_exit()
	room.review_ui.close_dialogue()
	room.info.get_parent().hide()
	if room.review_ui.get("pause_button"):
		room.review_ui.pause_button.hide()
	camera = room.get_node("ReviewCamera")
	freeze_overlays()
	room.recording = true
	room.standard.set_open_immediate(false)
	await place(Vector3(10.5,.05,-4.75))
	set_closed_idle()
	if "--v4-fine-preview" in OS.get_cmdline_user_args():
		DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT_V4 + "grades"))
		await capture_grade_preview()
		return
	if "--v4-edge-probe" in OS.get_cmdline_user_args():
		await pod_detail("P05", true)
		get_tree().quit()
		return
	await sequence("center")
	await press(KEY_V)
	checks.V_fine = room.light_grade == 2
	await shot_v3("center_fine")
	await press(KEY_V)
	checks.V_seven = room.light_grade == 1
	await shot_v3("center_seven")
	await press(KEY_V)
	checks.V_soft = room.light_grade == 0
	await press(KEY_B)
	checks.B_native = room.render_viewport.size == Vector2i(1280, 720)
	await press(KEY_B)
	checks.B_low = room.render_viewport.size == Vector2i(640, 360)
	await place(Vector3(4.57,.05,-4.75))
	room.standard.set_open_immediate(true)
	await sequence("p12")
	look(Vector3(1.7,1.55,-6.9), Vector3(3.525,0.82,-7.65),52.0)
	await art_pair("details/P12_interior")
	room.standard.set_open_immediate(false)
	await place(Vector3(15.06,.05,-4.75))
	await sequence("p17")
	await place(Vector3(10.5,.05,-6.5))
	set_open(1.0)
	await sequence("pass")
	set_closed_idle()
	var front = room.get_node("Shell").find_child("Wall_front", true, false)
	var old_cast = front.cast_shadow
	front.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	look(Vector3(10.5,27.,-4.74), Vector3(10.5,0.,-4.75), 60.)
	await shot_v3("qa/all_pods")
	for lr in [["left",.22,3.4],["right",20.78,17.6]]:
		for fb in [["front",-.22,-3.4],["rear",-9.28,-6.0]]:
			look(Vector3(lr[2],2.1,fb[2]), Vector3(lr[1],1.4,fb[1]), 70.0)
			await shot_v3("qa/"+lr[0]+"_"+fb[0])
	for x in [3.5,10.5,17.5]:
		look(Vector3(x,2.8,-7.8), Vector3(x,.95,-1.6), 63.0)
		await shot_v3("qa/front_%02d" % int(x))
	front.cast_shadow = old_cast
	for id in ["P12", "P14", "P15", "P16", "P17", "P18"]:
		await pod_detail(id, false)
	for id in ["P05", "P06", "P07", "P08", "P09", "P10"]:
		await pod_detail(id, true)
		await occlusion(id)
	await place(Vector3(10.5,.05,-4.75))
	if room.lamp_profile_v4.size() > 0:
		room.set_complete_lightmaps(true)
		room.panel_material.set_shader_parameter("door_light", room._lightmap("door_closed"))
		room.panel_material.set_shader_parameter("door_light_open", room._lightmap("door_open"))
		await shot_v3("qa/center_raw")
		room.set_complete_lightmaps(false)
		room.panel_material.set_shader_parameter("door_light", room._lightmap("door_closed"))
		room.panel_material.set_shader_parameter("door_light_open", room._lightmap("door_open"))
	var first := await image()
	await press(KEY_U)
	await press(KEY_U)
	var restored := await image()
	checks.material_restore_identical = first.get_data() == restored.get_data()
	await action_review()
	await walk_take("walk")
	room.capture_camera_lock = true
	room.paper_hero.hide()
	room.bloom_paper_hero.hide()
	room.contact_shadow.hide()
	room.door_glow_actor.hide()
	room.actor_mesh.hide()
	room.bloom_actor.hide()
	room._sync_actor_shadow()
	room.bloom_overlay.hide()
	await frames(8)
	var room_before := await image()
	var old_x: float = room.player.global_position.x
	room.test_input = Vector2(-1,0)
	await frames(40)
	var room_after := await image()
	checks.static_receivers_exact = room_before.get_data() == room_after.get_data()
	checks.isolated_move_distance = absf(room.player.global_position.x - old_x)
	room.test_input = Vector2.ZERO
	FileAccess.open(OUT_V4+"capture.json",FileAccess.WRITE).store_string(JSON.stringify({
		"checks":checks, "walk":walk_data, "views":view_records,
		"lamp_station_count":room.lamp_profile_v4.size()}, "\t"))
	get_tree().quit()
