extends "res://docs/art/experiments/room1_direction_d_whole_v2/runtime/capture.gd"

const OUT_V3 := "res://docs/art/experiments/room1_direction_d_whole_v3/evidence/"

func save_image(frame: Image, path: String) -> void:
	assert(frame.get_size() == Vector2i(1280,720))
	assert(frame.save_png(OUT_V3+path+".png") == OK)

func shot_v3(path: String) -> void:
	save_image(await image(), path)

func press(code: Key) -> void:
	var event := InputEventKey.new()
	event.physical_keycode=code
	event.keycode=code
	event.pressed=true
	get_viewport().push_input(event,true)
	var released:=event.duplicate() as InputEventKey
	released.pressed=false
	get_viewport().push_input(released,true)
	await frames(5)

func sequence(tag: String) -> void:
	await press(KEY_U)
	await shot_v3(tag+"_frozen")
	checks[tag+"_frozen_native"]=room.render_viewport.size==Vector2i(1280,720) and not room.style_building_enabled
	await press(KEY_U)
	await shot_v3(tag+"_v3")
	checks[tag+"_low"]=room.render_viewport.size==Vector2i(640,360) and room.style_building_enabled

func occlusion(id: String) -> void:
	var pod: Node3D=room.room_pods[id]
	await place(Vector3(pod.global_position.x,.05,-3.15))
	var bloom: bool=room.bloom_paper_hero.visible
	await shot_v3("occlusion/"+id+"_both")
	room.paper_hero.hide()
	room.bloom_paper_hero.hide()
	await shot_v3("occlusion/"+id+"_pod")
	pod.hide()
	await shot_v3("occlusion/"+id+"_empty")
	room.paper_hero.show()
	room.bloom_paper_hero.visible=bloom
	await shot_v3("occlusion/"+id+"_actor")
	pod.show()

func capture() -> void:
	room=get_tree().get_first_node_in_group("v3_room")
	await frames(120)
	assert(room and room.d_ready)
	for folder in ["qa","walk","occlusion"]:
		DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT_V3+folder))
	room.finish_exit()
	room.review_ui.close_dialogue()
	room.info.get_parent().hide()
	if room.review_ui.get("pause_button"):room.review_ui.pause_button.hide()
	camera=room.get_node("ReviewCamera")
	freeze_overlays()
	room.standard.set_open_immediate(false)
	await place(Vector3(10.5,.05,-4.75))
	set_closed_idle()
	await sequence("center")
	var bloom:bool=room.bloom_paper_hero.visible
	room.paper_hero.hide()
	room.bloom_paper_hero.hide()
	await shot_v3("qa/center_no_actor")
	room.paper_hero.show()
	room.bloom_paper_hero.visible=bloom
	await press(KEY_V)
	await shot_v3("center_soft")
	checks.V_soft=room.light_grade==0
	room.set_complete_lightmaps(true)
	room.panel_material.set_shader_parameter("door_light",room._lightmap("door_closed"))
	room.panel_material.set_shader_parameter("door_light_open",room._lightmap("door_open"))
	await shot_v3("qa/soft_raw")
	room.set_complete_lightmaps(false)
	room.panel_material.set_shader_parameter("door_light",room._lightmap("door_closed"))
	room.panel_material.set_shader_parameter("door_light_open",room._lightmap("door_open"))
	await press(KEY_V)
	checks.V_seven=room.light_grade==1
	await press(KEY_B)
	await shot_v3("center_native")
	checks.B_native=room.render_viewport.size==Vector2i(1280,720)
	await press(KEY_B)
	checks.B_low=room.render_viewport.size==Vector2i(640,360)
	await place(Vector3(4.57,.05,-4.75))
	room.standard.set_open_immediate(true)
	await sequence("p12")
	await place(Vector3(15.06,.05,-4.75))
	await sequence("p17")
	await place(Vector3(10.5,.05,-6.5))
	set_open(1.)
	await sequence("pass")
	set_closed_idle()
	var original_camera:=camera.global_transform
	var original_fov:=camera.fov
	var front=room.get_node("Shell").find_child("Wall_front",true,false)
	var old_cast=front.cast_shadow
	front.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	look(Vector3(10.5,27.,-4.74),Vector3(10.5,0.,-4.75),60.)
	await shot_v3("qa/all_pods")
	for lr in [["left",.22,3.4],["right",20.78,17.6]]:
		for fb in [["front",-.22,-3.4],["rear",-9.28,-6.0]]:
			look(Vector3(lr[2],2.1,fb[2]),Vector3(lr[1],1.4,fb[1]),70.)
			await shot_v3("qa/"+lr[0]+"_"+fb[0])
	front.cast_shadow=old_cast
	camera.global_transform=original_camera
	camera.fov=original_fov
	for id in ["P05","P06","P07","P08","P09","P10"]:
		await occlusion(id)
	room.standard.set_open_immediate(false)
	await place(Vector3(11.05,.05,-3.25))
	room.capture_camera_lock=false
	room.set_physics_process(true)
	room.set_process(true)
	room.test_input=Vector2(1,0)
	var anchor:=Vector3(12.4,2.55,-9.28)
	for tick in 144:
		await get_tree().physics_frame
		if tick%6==5:
			await RenderingServer.frame_post_draw
			save_image(get_viewport().get_texture().get_image(),"walk/%03d"%(tick/6))
			var anchor_px:Vector2=room.render_camera.unproject_position(anchor)
			walk_data.append({"t":(tick+1)/60., "x":room.player.position.x,"wall_x":anchor_px.x,"wall_y":anchor_px.y,"camera_x":room.render_camera.global_position.x})
	room.test_input=Vector2.ZERO
	room.capture_camera_lock=true
	room.paper_hero.hide()
	room.contact_shadow.hide()
	room.bloom_paper_hero.hide()
	room.door_glow_actor.hide()
	room.actor_mesh.hide()
	room.bloom_actor.hide()
	room._sync_actor_shadow()
	# Isolate static receivers from the independently composited live alarm halo.
	room.bloom_overlay.hide()
	await frames(8)
	var locked_x:float=room.render_camera.global_position.x
	var before:=await image()
	var first:=before.get_data()
	save_image(before,"qa/static_a")
	room.test_input=Vector2(-1,0)
	await frames(40)
	var after:=await image()
	save_image(after,"qa/static_b")
	checks.static_receivers_exact=first==after.get_data()
	print("V3_STATIC camera x ",locked_x," -> ",room.render_camera.global_position.x)
	room.test_input=Vector2.ZERO
	FileAccess.open(OUT_V3+"capture.json",FileAccess.WRITE).store_string(JSON.stringify({"checks":checks,"walk":walk_data},"\t"))
	get_tree().quit()
