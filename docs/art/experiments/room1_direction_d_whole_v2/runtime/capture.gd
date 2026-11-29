extends "res://scripts/dev/capture_room1_door_shader_r31.gd"

const EVIDENCE := "res://docs/art/experiments/room1_direction_d_whole_v2/evidence/"
var walk_data: Array=[]
var checks: Dictionary={}

func image() -> Image:
	sync_room()
	await frames(4)
	await RenderingServer.frame_post_draw
	return get_viewport().get_texture().get_image()

func save_image(frame: Image, path: String) -> void:
	assert(frame.get_size()==Vector2i(1280,720))
	assert(frame.save_png(EVIDENCE+path+".png")==OK)

func place(pos: Vector3) -> void:
	room.capture_camera_lock=false
	room.test_mode=true
	room.test_input=Vector2.ZERO
	room.set_physics_process(true)
	room.set_process(true)
	room.teleport_player(pos)
	await frames(15)
	room.update_follow_camera()
	room.set_process(false)
	room.set_physics_process(false)
	room.capture_camera_lock=true
	room.blink_in=3600.
	room._update_paper_animation(0.)
	room._sync_paper_lighting()

func pair(tag:String) -> void:
	room.set_style_unify_sample(false)
	var frozen:=await image()
	save_image(frozen,tag+"_frozen")
	room.set_style_unify_sample(true)
	save_image(await image(),tag+"_d")
	var p12_surface:ShaderMaterial=room.standard._surface_materials[0]
	checks[tag+"_p12_pose"]=p12_surface.get_shader_parameter("pose_blend")
	checks[tag+"_shell_pose"]=room.complete_shell_materials[0].get_shader_parameter("room_pose_blend")
	room.set_style_unify_sample(false)
	var returned:=await image()
	checks[tag+"_frozen_restored"]=frozen.get_data()==returned.get_data()
	room.set_style_unify_sample(true)

func press_key(code:Key) -> void:
	for pressed in [true,false]:
		var event:=InputEventKey.new()
		event.physical_keycode=code
		event.keycode=code
		event.pressed=pressed
		get_viewport().push_input(event)
	await frames(2)

func capture() -> void:
	room=get_parent()
	await frames(100)
	if not room.d_ready:
		push_error("Direction D build incomplete")
		get_tree().quit(1)
		return
	for sub in ["walk","qa"]:
		DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(EVIDENCE+sub))
	room.finish_exit()
	room.review_ui.close_dialogue()
	room.info.get_parent().hide()
	if room.review_ui.get("pause_button"):room.review_ui.pause_button.hide()
	camera=room.get_node("ReviewCamera")
	freeze_overlays()
	await press_key(KEY_U)
	checks["U_to_frozen"]=not room.style_building_enabled
	await press_key(KEY_U)
	checks["U_to_direction"]=room.style_building_enabled
	await press_key(KEY_V)
	checks["V_to_soft"]=room.light_grade==0
	await press_key(KEY_V)
	checks["V_to_seven"]=room.light_grade==1
	room.standard.set_open_immediate(false)
	await place(Vector3(10.5,.05,-4.75))
	set_closed_idle()
	await pair("center")
	var old_paper:bool=room.paper_hero.visible
	var old_bloom:bool=room.bloom_paper_hero.visible
	room.paper_hero.hide()
	room.bloom_paper_hero.hide()
	save_image(await image(),"qa/center_no_sprite")
	room.paper_hero.visible=old_paper
	room.bloom_paper_hero.visible=old_bloom
	room.set_light_grade(0)
	save_image(await image(),"center_soft")
	room.set_complete_lightmaps(true)
	room.panel_material.set_shader_parameter("door_light",room._lightmap("door_closed"))
	room.panel_material.set_shader_parameter("door_light_open",room._lightmap("door_open"))
	save_image(await image(),"qa/center_soft_raw")
	room.set_complete_lightmaps(false)
	room.panel_material.set_shader_parameter("door_light",room._lightmap("door_closed"))
	room.panel_material.set_shader_parameter("door_light_open",room._lightmap("door_open"))
	room.set_light_grade(1)
	await place(Vector3(4.57,.05,-4.75))
	room.standard.set_open_immediate(true)
	await frames(4)
	await pair("p12")
	var game_camera:=camera.global_transform
	var game_fov:=camera.fov
	look(Vector3(1.7,1.55,-6.9), Vector3(3.525,0.82,-7.65),52.0)
	save_image(await image(),"qa/p12_inner")
	checks["moving_cover_maps"]=room.cover_maps.size()
	for mat: ShaderMaterial in room.cover_maps:
		assert(mat.get_shader_parameter("color_map")==room.cover_maps[mat])
	camera.global_transform=game_camera
	camera.fov=game_fov
	await place(Vector3(15.06,.05,-4.75))
	await pair("p17")
	await place(Vector3(10.5,.05,-6.5))
	set_open(1.0)
	await pair("pass")
	set_closed_idle()
	# Keep the technical cameras and cutaway changes strictly inside this capture.
	var front=room.get_node("Shell").find_child("Wall_front",true,false)
	var old_cast=front.cast_shadow
	front.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	look(Vector3(10.5,27.,-4.74),Vector3(10.5,0.,-4.75),60.)
	save_image(await image(),"qa/all_pods")
	for lr in [["left",.22,3.4],["right",20.78,17.6]]:
		for fb in [["front",-.22,-3.4],["rear",-9.28,-6.0]]:
			look(Vector3(lr[2],1.73,fb[2]),Vector3(lr[1],1.65,fb[1]),67.)
			save_image(await image(),"qa/"+lr[0]+"_"+fb[0])
			look(Vector3(lr[2],1.5,fb[2]),Vector3(lr[1],.15,fb[1]),64.)
			save_image(await image(),"qa/base_"+lr[0]+"_"+fb[0])
	for side in ["front","rear"]:
		for x in [3.5,10.5,17.5]:
			var toward_front:bool=side=="front"
			look(Vector3(x,2.8,-7.8 if toward_front else -1.7),Vector3(x,.95,-1.6 if toward_front else -7.8),63.)
			save_image(await image(),"qa/%s_%02d" % [side,int(x)])
	front.cast_shadow=old_cast
	# The visible sprite traverses a measured 2.64-m light-to-dark interval.
	# Select that interval from the actual emitter map rather than guessing
	# a game coordinate before the new bake is loaded.
	var best_drop:=-INF
	var start_x:=10.5
	var walk_dir:=1.
	var z:=-6.05
	for i in 145:
		var x:=2.+i*.10
		for sign_x in [-1.,1.]:
			var end_x:float=x+2.64*sign_x
			if end_x<1. or end_x>20.:continue
			var drop:float=room.light_at(Vector3(x,1.,z))-room.light_at(Vector3(end_x,1.,z))
			if drop>best_drop:
				best_drop=drop
				start_x=x
				walk_dir=sign_x
	await place(Vector3(start_x,.05,z))
	room.capture_camera_lock=false
	room.teleport_player(Vector3(start_x+walk_dir*1.32,.05,z))
	room.update_follow_camera()
	room.capture_camera_lock=true
	room.teleport_player(Vector3(start_x,.05,z))
	room.set_process(true)
	room.set_physics_process(true)
	room.test_mode=true
	room.test_input=Vector2(walk_dir,0)
	for tick in 144:
		await get_tree().physics_frame
		if tick%6==5:
			await RenderingServer.frame_post_draw
			save_image(get_viewport().get_texture().get_image(),"walk/%03d" % (tick/6))
			walk_data.append({"t":(tick+1)/60.,"x":room.player.position.x,"light":room.hero_factor})
	room.test_input=Vector2.ZERO
	room.paper_hero.visible=false
	room.bloom_paper_hero.visible=false
	room.contact_shadow.visible=false
	room.door_glow_actor.visible=false
	await frames(7)
	var a:=(await image()).get_data()
	room.test_input=Vector2(-walk_dir,0)
	await frames(40)
	checks["static_receivers_exact_during_walk"]=a==(await image()).get_data()
	# Under the overhead camera, all twenty receivers remain in frame while
	# the hidden actor changes ends of the room. Screen clocks stay frozen.
	room.test_input=Vector2.ZERO
	look(Vector3(10.5,27.,-4.74),Vector3(10.5,0.,-4.75),60.)
	room.teleport_player(Vector3(2.4,.05,-4.75))
	await frames(10)
	var whole_left:=(await image()).get_data()
	room.teleport_player(Vector3(18.2,.05,-4.75))
	await frames(10)
	checks["whole_room_static_with_actor_at_opposite_ends"]=whole_left==(await image()).get_data()
	checks["pod_count"]=room.room_pods.size()
	checks["shader_receivers"]=room.d_bindings.size()
	FileAccess.open(EVIDENCE+"capture.json",FileAccess.WRITE).store_string(JSON.stringify({"checks":checks,"walk":walk_data},"\t"))
	get_tree().quit()




