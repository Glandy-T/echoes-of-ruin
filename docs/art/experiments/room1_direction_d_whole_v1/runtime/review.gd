extends "res://scripts/dev/room1_style_unify_sample_v2.gd"

const DROOT := "res://docs/art/experiments/room1_direction_d_whole_v1/"
const SHELL_D := preload("res://docs/art/experiments/room1_direction_d_whole_v1/runtime/shell.gdshader")
const POD_D := preload("res://docs/art/experiments/room1_direction_d_whole_v1/runtime/pod.gdshader")
const DOOR_D := preload("res://docs/art/experiments/room1_direction_d_whole_v1/runtime/door.gdshader")
const HERO_D := preload("res://docs/art/experiments/room1_direction_d_whole_v1/runtime/hero.gdshader")
const CONTACT_D := preload("res://docs/art/experiments/room1_direction_d_whole_v1/runtime/contact.gdshader")
const FACES := ["", "floor", "left", "right", "front", "rear"]
var d_bindings: Array[Dictionary] = []
var d_cache := {}
var d_ready := false
var segments: Array = []
var lamp_base := 20.0
var hero_factor := 0.0
const LIVE_UNIFORMS := ["pose_blend", "room_pose_blend", "baked_energy", "tube_powered", "tube_flux", "strip_surface_energy", "strip_on", "chamber_from_world"]

func _tex(relative: String) -> Texture2D:
	if not d_cache.has(relative):
		var img := Image.load_from_file(DROOT + relative)
		if img == null:
			push_error("Direction D requires " + relative)
			return null
		d_cache[relative] = ImageTexture.create_from_image(img)
	return d_cache[relative]

func _remember(mat: ShaderMaterial, replacement: Shader, overrides: Dictionary) -> void:
	var params := {}
	for entry: Dictionary in mat.shader.get_shader_uniform_list():
		params[entry.name] = mat.get_shader_parameter(entry.name)
	d_bindings.append({"mat": mat, "source": mat.shader, "original": params, "shader": replacement, "params": overrides})

func _build() -> void:
	if not complete_ready:
		call_deferred("_build")
		return
	var lamps: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DROOT + "bake/lamp_segments.json"))
	segments = lamps.segments
	lamp_base = lamps.base_emission_strength
	for mat: ShaderMaterial in complete_shell_materials:
		var kind := int(mat.get_shader_parameter("full_surface_kind"))
		var face: String = FACES[kind]
		var tex_name := "floor" if kind == 1 else "wall_" + face
		var params := {"surface_map": _tex("art/final/" + tex_name + ".png"), "full_surface_kind":kind}
		if kind != 1: params.lens_map = _tex("art/final/wall_" + face + "_emission.png")
		_remember(mat,SHELL_D,params)
	for id: String in room_pods:
		var skins := {}
		for entry: Dictionary in room_pod_finishes[id].entries:
			var role := str(entry.role)
			if role in ["lid","shell_end","shell_side"]:
				skins[entry.material] = _tex("art/final/pods/" + id + "_" + role + ".png")
		for mat: ShaderMaterial in room_pods[id]._surface_materials:
			var params := {}
			if skins.has(mat): params.color_map = skins[mat]
			_remember(mat,POD_D,params)
	_remember(panel_material,DOOR_D,{"pixel_map":_tex("art/final/door_front.png")})
	d_ready=true
	style_ready=true
	light_grade=1
	set_style_unify_sample(true)
	corridor_view=false
	teleport_player(AISLE)
	update_follow_camera()

func _lightmap(name: String) -> Texture2D:
	if d_ready and style_building_enabled:
		return _tex("bake/lighting/"+name+("_raw" if complete_raw_lightmaps else "")+".exr")
	return super._lightmap(name)

func set_style_unify_sample(enabled: bool) -> void:
	if not d_ready: return
	style_building_enabled=enabled
	set_style_unify_enabled(enabled)
	if enabled:
		paper_light_material.shader=HERO_D
		paper_light_material.set_shader_parameter("dim_fill",.075)
	contact_material.shader=CONTACT_D if enabled else CONTACT_SHADER
	for slot in d_bindings:
		var mat: ShaderMaterial=slot.mat
		var live := {}
		for key: String in LIVE_UNIFORMS:
			var value = mat.get_shader_parameter(key)
			if value != null: live[key] = value
		mat.shader=slot.shader if enabled else slot.source
		for uniform: Dictionary in mat.shader.get_shader_uniform_list():
			var key: String=uniform.name
			if enabled and slot.params.has(key): mat.set_shader_parameter(key,slot.params[key])
			elif live.has(key): mat.set_shader_parameter(key,live[key])
			elif slot.original.has(key): mat.set_shader_parameter(key,slot.original[key])
	set_complete_lightmaps(false)
	if enabled:
		panel_material.set_shader_parameter("door_light",_lightmap("door_closed"))
		panel_material.set_shader_parameter("door_light_open",_lightmap("door_open"))
	apply_sample_state()
	_sync_actor_shadow()
	set_light_grade(light_grade)
	_sync_paper_lighting()

func set_light_grade(index: int) -> void:
	light_grade=clampi(index,0,1)
	if style_building_enabled:
		for slot in d_bindings:
			slot.mat.set_shader_parameter("lighting_mode",light_grade)
	get_window().title = "Room 1 · " + (("方向 D 七阶" if light_grade==1 else "方向 D 柔光") if style_building_enabled else "原冻结版") + "   U 原版 / V 光照"
	_update_info()

func _update_info() -> void:
	if info: info.text=get_window().title

func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and not review_ui.is_modal_open():
		if event.physical_keycode==KEY_V:
			if style_building_enabled: set_light_grade(1-light_grade)
			get_viewport().set_input_as_handled()
			return
	super._unhandled_key_input(event)

func _sync_paper_lighting() -> void:
	super._sync_paper_lighting()
	if not d_ready or not style_building_enabled: return
	hero_factor=light_at(player.global_position+Vector3.UP*1.0)
	paper_light_material.set_shader_parameter("segment_light",hero_factor)
	paper_light_material.set_shader_parameter("paper_texture",paper_hero.texture)

func light_at(p:Vector3) -> float:
	var irradiance:=0.0
	for lamp: Dictionary in segments:
		var c: Array=lamp.center
		var delta:=Vector3(c[0],c[1],c[2])-p
		var normal_distance:=absf(delta.z) if lamp.wall in ["front","rear"] else absf(delta.x)
		var solid_angle:=float(lamp.length)*normal_distance/pow(.3+delta.length_squared(),1.5)
		irradiance+=float(lamp.power)/lamp_base*solid_angle
	return .12+.48*(1.-exp(-2.2*irradiance))

func _sync_complete_room_pose() -> void:
	super._sync_complete_room_pose()
	if d_ready and style_building_enabled and not complete_shell_materials.is_empty():
		panel_material.set_shader_parameter("room_pose_blend",complete_shell_materials[0].get_shader_parameter("room_pose_blend"))


