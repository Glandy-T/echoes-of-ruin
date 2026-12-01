extends "res://scripts/dev/cryo_4f_camera_compare_v6.gd"

const ROOM_ART := "res://assets/art/room1_v4/"
const WALL_SHADER_V4 := preload("res://shaders/room1_v4/shell.gdshader")
const ARMOUR_SHADER_V4 := preload("res://shaders/room1_v4/pod.gdshader")
const DOOR_SHADER_V4 := preload("res://shaders/room1_v4/door.gdshader")
const TRIM_SHADER_V4 := preload("res://shaders/room1_v4/trim.gdshader")
const SCREEN_SHADER_V4 := preload("res://shaders/room1_v4/screen.gdshader")
const HERO_SHADER_V4 := preload("res://shaders/room1_v4/hero.gdshader")
const CONTACT_SHADER_V4 := preload("res://shaders/room1_v4/contact.gdshader")
const LAMPS := preload("res://scripts/areas/military_facility/room1_v4_lamps.gd")
const HERO_ANIMATION := preload("res://scripts/areas/military_facility/room1_protagonist_animation.gd")
const LINES := preload("res://scripts/areas/military_facility/room1_investigation_dialogue.gd")
const OPENING_CUTSCENE := preload("res://scripts/areas/military_facility/room1_opening_cutscene.gd")
const OPENING_CUTSCENE_FLAG := &"room1_opening_cutscene_seen"
const OPENING_SPAWN := Vector3(2.74, 0.05, -7.65)
const POWERED_POD_IDS := ["P12", "P17"]
const REQUIRED_CLUES := [&"checked_p12", &"checked_p17", &"checked_dark_pod"]
const FIRST_DOOR_FLAG := &"room1_first_door_monologue_seen"
const FACES := ["", "floor", "left", "right", "front", "rear"]
const COVER_TEXTURES := {
	"PodLidInterior": "P12_lid_interior", "PodLidBacking": "P12_lid_backing",
	"PodWindowSeal": "P12_lid_window_seal", "PodWindowFrame": "P12_lid_window_frame",
}
const LIGHT_ENERGY := 0.54
const ROOM_PIXELS := Vector2(640, 360)
const HERO_PIXEL_SCALE := 1.05983

## A future opening cutscene can defer the monologue and call play_opening_monologue().
@export var skip_if_opening_cutscene := false
@export var opening_cutscene_enabled := true

var animation: HERO_ANIMATION
var opening_cutscene: Node
var contact_shadow: MeshInstance3D
var contact_material: ShaderMaterial
var pixel_container: SubViewportContainer
var inside_background: Color
var v4_ready := false
var _investigation_panels: Array[Dictionary] = []
var _investigation_hint := ""
var _opening_door_for_monologue := false
var _closeups: Dictionary[StringName, Texture2D] = {}


func _ready() -> void:
	GameState.set_flag(&"room1_play_mode", true)
	opening_dialogue_enabled = true
	var should_play_opening: bool = opening_cutscene_enabled \
			and not bool(GameState.get_flag(OPENING_CUTSCENE_FLAG)) \
			and not bool(GameState.get_flag(OPENING_FLAG))
	if should_play_opening:
		skip_if_opening_cutscene = true
		GameState.set_flag(&"room1_opening_cutscene_playing", true)
	super._ready()
	_install_room_finish()
	_install_investigation_points()
	standard.set_screen_state("グラン", "緊急覚醒完了", standard.screen_progress)
	animation = HERO_ANIMATION.new()
	paper_facing_left = true
	teleport_player(OPENING_SPAWN)
	_install_pixel_view()
	_install_protagonist()
	update_follow_camera()
	info.get_parent().hide()
	if should_play_opening:
		opening_cutscene = OPENING_CUTSCENE.new()
		opening_cutscene.name = "OpeningCutscene"
		add_child(opening_cutscene)
		opening_cutscene.finished.connect(play_opening_monologue)
		opening_cutscene.start(self)


func position_structure_review() -> void:
	finish_exit()
	teleport_player(OPENING_SPAWN)
	paper_facing_left = true
	if not GameState.get_flag(&"room1_opening_cutscene_playing"):
		update_follow_camera()
		_sync_render_camera()
		_sync_bloom_camera()


func _start_opening_dialogue() -> void:
	if skip_if_opening_cutscene and GameState.get_flag(&"room1_opening_cutscene_playing"):
		return
	play_opening_monologue()


func play_opening_monologue() -> void:
	if not opening_dialogue_enabled or GameState.get_flag(OPENING_FLAG):
		return
	GameState.set_flag(OPENING_FLAG, true)
	_say(LINES.OPENING)


func _say(lines: Array) -> void:
	var pages: Array[String] = []
	var expressions: Array[StringName] = []
	var details: Array[Texture2D] = []
	for cue: Array in lines:
		pages.append(cue[0])
		expressions.append(cue[1])
		var closeup_id: StringName = cue[2]
		if not closeup_id.is_empty() and not _closeups.has(closeup_id):
			var path := ROOM_ART + "closeups/" + String(closeup_id) + ".png"
			if ResourceLoader.exists(path):
				_closeups[closeup_id] = load(path)
		details.append(_closeups.get(closeup_id))
	review_ui.start_dialogue(pages, expressions, details)


func _install_investigation_points() -> void:
	for id: String in room_pods:
		var pod: Node3D = room_pods[id]
		var display: MeshInstance3D = pod.get_display_mesh()
		var panel := pod.to_local(display.to_global(display.get_aabb().get_center()))
		_investigation_panels.append({"id": id, "pod": pod, "panel": panel})


func _investigation_target() -> Dictionary:
	if corridor_view or switching_view or exit_active or not _interaction_door_target().is_empty():
		return {}
	var front := {}
	var glass := {}
	var best_front := INF
	var best_glass := INF
	for point in _investigation_panels:
		var pod: Node3D = point.pod
		var panel: Vector3 = point.panel
		var relative := pod.to_local(player.global_position) - panel
		var side := absf(relative.x)
		if side <= 0.56 and relative.z >= 0.20 and relative.z <= 1.16:
			var distance := Vector2(relative.x, relative.z).length_squared()
			if distance < best_front:
				best_front = distance
				front = {"id": point.id, "glass": false, "anchor": pod.to_global(panel)}
		elif point.id != "P12" and side >= 0.55 and side <= 1.02 \
				and relative.z >= -1.78 and relative.z <= -0.34:
			var distance := Vector2(side - 0.52, relative.z + 0.87).length_squared()
			if distance < best_glass:
				best_glass = distance
				var anchor := panel + Vector3(signf(relative.x) * 0.52, 0.10, -0.87)
				glass = {"id": point.id, "glass": true, "anchor": pod.to_global(anchor)}
	return glass if front.is_empty() else front


func _refresh_pod_interaction() -> void:
	# This formal scene resolves all pods in one place after the camera update.
	pass


func _can_use_exit() -> bool:
	# The shared 4F portal handles both directions, including the clue gate.
	return false


func _process(delta: float) -> void:
	super._process(delta)
	if GameState.get_flag(&"room1_opening_cutscene_playing"):
		return
	if not is_instance_valid(interaction_area):
		return
	if _opening_door_for_monologue and not corridor_view and door_fraction >= 0.99 \
			and _near_authentication_door() and review_ui.can_accept_world_interaction():
		_play_first_door_monologue()
	var target := _investigation_target()
	player_near = target.get("id", "") == "P12"
	var hint := ""
	if not target.is_empty() and review_ui.can_accept_world_interaction():
		hint = "E：ガラス越しに見る" if target.glass else "E：情報パネル"
		label_anchor.global_position = $ReviewCamera.unproject_position(target.anchor)
	if hint != _investigation_hint:
		_investigation_hint = hint
		if hint.is_empty():
			review_ui.hide_interaction_name(interaction_area)
		else:
			review_ui.show_interaction_name(interaction_area, hint, label_anchor, Vector2(0, -38))


func _investigate(target: Dictionary) -> void:
	var id: String = target.id
	if target.glass:
		_say(LINES.P17_GLASS if id == "P17" else LINES.DARK_GLASS)
		return
	var flag: StringName
	var first: Array
	var repeat: Array
	match id:
		"P12":
			flag = &"checked_p12"
			first = LINES.P12_FIRST
			repeat = LINES.P12_REPEAT
		"P17":
			flag = &"checked_p17"
			first = LINES.P17_FIRST
			repeat = LINES.P17_REPEAT
		_:
			flag = &"checked_dark_pod"
			first = LINES.DARK_FIRST
			repeat = LINES.DARK_REPEAT
	if GameState.get_flag(flag):
		_say(repeat)
	else:
		GameState.set_flag(flag, true)
		_say(first)


func _play_first_door_monologue() -> void:
	_opening_door_for_monologue = false
	if GameState.get_flag(FIRST_DOOR_FLAG):
		return
	GameState.set_flag(FIRST_DOOR_FLAG, true)
	_say(LINES.DOOR_AFTER_DARK if GameState.get_flag(&"checked_dark_pod") else LINES.DOOR_BEFORE_DARK)


func _has_required_clues() -> bool:
	for clue: StringName in REQUIRED_CLUES:
		if not GameState.get_flag(clue):
			return false
	return true


func _unhandled_input(event: InputEvent) -> void:
	if GameState.get_flag(&"room1_opening_cutscene_playing"):
		return
	if not event.is_action_pressed("interact") or switching_view \
			or not review_ui.can_accept_world_interaction():
		return
	if corridor_view:
		super._unhandled_input(event)
		return
	if _near_authentication_door():
		if door_fraction < 0.99:
			_opening_door_for_monologue = not GameState.get_flag(FIRST_DOOR_FLAG)
			super._unhandled_input(event)
			return
		if _opening_door_for_monologue:
			_play_first_door_monologue()
		elif not _has_required_clues():
			_say(LINES.DOOR_BLOCKED)
		else:
			super._unhandled_input(event)
			return
		get_viewport().set_input_as_handled()
		return
	var target := _investigation_target()
	if not target.is_empty():
		_investigate(target)
		get_viewport().set_input_as_handled()


func _unhandled_key_input(_event: InputEvent) -> void:
	# Normal play consumes inputs through actions and the door/dialogue handlers.
	# Keep the inherited review-mode shortcuts out of the main scene.
	pass


func _room_texture(name: String) -> Texture2D:
	return load(ROOM_ART + "textures/final/" + name + ".png")


func _lightmap(name: String) -> Texture2D:
	# Construction still records the shared corridor review's frozen baseline.
	if not v4_ready:
		return super._lightmap(name)
	return load(ROOM_ART + "bake/lighting/" + name + ".exr")


func _set_receiver(material: ShaderMaterial, shader: Shader, overrides: Dictionary) -> void:
	var saved := {}
	for uniform: Dictionary in material.shader.get_shader_uniform_list():
		saved[uniform.name] = material.get_shader_parameter(uniform.name)
	material.shader = shader
	for uniform: Dictionary in shader.get_shader_uniform_list():
		var key: String = uniform.name
		var value: Variant = overrides.get(key, saved.get(key))
		if value != null:
			material.set_shader_parameter(key, value)


func _install_room_finish() -> void:
	continuous_baked_energy = LIGHT_ENERGY
	for material: ShaderMaterial in baked_receivers:
		material.set_shader_parameter("actor_shadow_enabled", 0.0)
	for material: ShaderMaterial in complete_shell_materials:
		var kind := int(material.get_shader_parameter("full_surface_kind"))
		var face: String = FACES[kind]
		var maps := {"surface_map": _room_texture("floor" if kind == 1 else "wall_" + face),
			"full_surface_kind": kind, "lighting_mode": 2, "baked_energy": LIGHT_ENERGY}
		if kind != 1:
			maps.lens_map = _room_texture("wall_" + face + "_emission")
		_set_receiver(material, WALL_SHADER_V4, maps)

	var cover_maps := {}
	for part: String in COVER_TEXTURES:
		var mesh := standard.find_child(part, true, false) as MeshInstance3D
		cover_maps[mesh.get_surface_override_material(0)] = _room_texture(COVER_TEXTURES[part])
	for id: String in room_pods:
		var skins := cover_maps.duplicate() if id == "P12" else {}
		for entry: Dictionary in room_pod_finishes[id].entries:
			var role: String = entry.role
			if role in ["lid", "shell_end", "shell_side"]:
				skins[entry.material] = _room_texture("pods/" + id + "_" + role)
		for material: ShaderMaterial in room_pods[id]._surface_materials:
			var overrides := {"lighting_mode": 0}
			if skins.has(material):
				overrides.color_map = skins[material]
			_set_receiver(material, ARMOUR_SHADER_V4, overrides)
		if id not in POWERED_POD_IDS:
			var display: MeshInstance3D = room_pods[id].get_display_mesh()
			(display.get_active_material(0) as ShaderMaterial).shader = SCREEN_SHADER_V4

	v4_ready = true
	_set_receiver(panel_material, DOOR_SHADER_V4, {
		"pixel_map": _room_texture("door_front"), "lighting_mode": 2, "baked_energy": LIGHT_ENERGY,
		"door_light": _lightmap("door_closed"), "door_light_open": _lightmap("door_open"),
	})
	for material: ShaderMaterial in [neutral_leaf_side, neutral_reveal]:
		if material != null:
			material.shader = TRIM_SHADER_V4
	set_complete_lightmaps(false)
	apply_sample_state()


func apply_sample_state() -> void:
	super.apply_sample_state()
	if not complete_ready:
		return
	# In the formal script, only P12 and P17 still have powered screens.
	var pod: Node3D = room_pods["P02"]
	pod.set_screen_powered(false)
	pod.set_tube_powered(false)
	screen_proxies["P02"].visible = false
	_sync_complete_screen_sources()


func _sync_complete_room_pose() -> void:
	super._sync_complete_room_pose()
	if v4_ready:
		panel_material.set_shader_parameter("room_pose_blend",
			complete_shell_materials[0].get_shader_parameter("room_pose_blend"))


func _sync_actor_shadow() -> void:
	# The continuous body/foot contact shadow is a separate ground surface.
	# Never feed moving capsule occlusion into the static baked-light bands.
	if not v4_ready:
		super._sync_actor_shadow()


func _install_pixel_view() -> void:
	pixel_container = SubViewportContainer.new()
	pixel_container.name = "Room1PixelPresentation"
	pixel_container.stretch = true
	pixel_container.stretch_shrink = 2
	pixel_container.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	pixel_container.mouse_filter = Control.MOUSE_FILTER_IGNORE
	presentation.get_parent().add_child(pixel_container)
	render_viewport.msaa_3d = Viewport.MSAA_DISABLED
	render_viewport.reparent(pixel_container)
	presentation.hide()
	_layout_presentation()
	inside_background = get_world_3d().environment.background_color


func _layout_presentation() -> void:
	if pixel_container == null:
		super._layout_presentation()
		return
	var available := get_viewport().get_visible_rect().size
	var scale := maxf(1.0, floorf(minf(available.x / ROOM_PIXELS.x, available.y / ROOM_PIXELS.y)))
	pixel_container.size = ROOM_PIXELS * scale
	pixel_container.position = ((available - pixel_container.size) * 0.5).floor()
	# Stretch shrink is defined relative to the integer scale of the container.
	pixel_container.stretch_shrink = int(scale)
	presentation_back.size = available


func _sync_render_camera() -> void:
	if GameState.get_flag(&"room1_opening_cutscene_playing"):
		return
	super._sync_render_camera()
	if pixel_container == null or not is_instance_valid(paper_hero):
		return
	var source := $ReviewCamera as Camera3D
	var depth := absf(source.to_local(paper_hero.global_position).z)
	if depth < 0.01:
		return
	var metres_per_pixel := 2.0 * depth * tan(deg_to_rad(source.fov) * 0.5) / ROOM_PIXELS.y
	var right := source.global_basis.x.normalized()
	var lateral := render_camera.global_position.dot(right)
	render_camera.global_position += right * (round(lateral / metres_per_pixel) * metres_per_pixel - lateral)


func _exit_tree() -> void:
	get_viewport().disable_3d = false


func _switch_view(outside: bool) -> void:
	super._switch_view(outside)
	if pixel_container != null:
		get_world_3d().environment.background_color = Color("06090a") if outside else inside_background


func _install_protagonist() -> void:
	var size_m := (CANDIDATE_HEIGHT if smaller_hero else ORIGINAL_HEIGHT) * HERO_PIXEL_SCALE
	for sprite: Sprite3D in [paper_hero, bloom_paper_hero, door_glow_actor]:
		if is_instance_valid(sprite):
			sprite.hframes = 1
			sprite.vframes = 1
			sprite.frame = 0
			sprite.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
			sprite.pixel_size = size_m / 124.0
			sprite.position.y = 63.0 * sprite.pixel_size
	paper_light_material.shader = HERO_SHADER_V4
	paper_light_material.set_shader_parameter("dim_fill", 0.075)
	var plane := PlaneMesh.new()
	plane.size = Vector2(1.6, 1.0)
	contact_material = ShaderMaterial.new()
	contact_material.shader = CONTACT_SHADER_V4
	contact_shadow = MeshInstance3D.new()
	contact_shadow.name = "ProtagonistContactShadow"
	contact_shadow.mesh = plane
	contact_shadow.material_override = contact_material
	contact_shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(contact_shadow)
	contact_shadow.hide()
	_update_paper_animation(0.0)
	_sync_paper_lighting()


func _movement_speed() -> float:
	return HERO_ANIMATION.RUN_SPEED if Input.is_physical_key_pressed(KEY_SHIFT) else HERO_ANIMATION.WALK_SPEED


func _update_paper_animation(delta: float) -> void:
	if animation == null or GameState.get_flag(&"room1_opening_cutscene_playing"):
		return
	var speed := Vector2(player.velocity.x, player.velocity.z).length()
	paper_walking = speed > 0.03
	if absf(player.velocity.x) > 0.03:
		paper_facing_left = player.velocity.x < 0.0
	var drawing := animation.advance(0.0 if input_locked else delta, speed, Input.is_physical_key_pressed(KEY_SHIFT))
	paper_hero.texture = drawing
	bloom_paper_hero.texture = drawing
	paper_hero.flip_h = not paper_facing_left
	_sync_paper_hero()


func _sync_paper_lighting() -> void:
	super._sync_paper_lighting()
	if animation == null:
		return
	var factor := LAMPS.light_at(player.global_position + Vector3.UP)
	var nearest: OmniLight3D
	var closest := INF
	for id: String in POWERED_POD_IDS:
		var screen := screen_proxies.get(id) as OmniLight3D
		if screen and screen.is_visible_in_tree():
			var squared := screen.global_position.distance_squared_to(paper_hero.global_position)
			if squared < closest:
				nearest = screen
				closest = squared
	var tint := Vector3.ZERO
	if nearest:
		var color := nearest.light_color
		tint = Vector3(color.r, color.g, color.b) * 0.16
		paper_light_material.set_shader_parameter("screen_position", nearest.global_position)
	paper_light_material.set_shader_parameter("screen_tint", tint)
	paper_light_material.set_shader_parameter("segment_light", factor)
	_sync_contact_shadow()


func _sole_centre(pixel: Vector2, size_m: float) -> Vector2:
	var point := paper_hero.global_position + contact_shadow.global_basis.x * ((pixel.x - 64.0) * size_m)
	point += Vector3.UP * ((64.0 - pixel.y) * absf(size_m))
	var screen := render_camera.unproject_position(point)
	var ray := render_camera.project_ray_normal(screen)
	var origin := render_camera.project_ray_origin(screen)
	var hit := origin + ray * ((contact_shadow.global_position.y - origin.y) / ray.y)
	var local := contact_shadow.to_local(hit)
	return Vector2(local.x, local.z)


func _stride_envelope(contact: Vector4, size_m: float) -> Vector2:
	var left := (contact.x - 64.0) * size_m if contact.z > 0.0 else 0.0
	var right := (contact.y - 64.0) * size_m if contact.w > 0.0 else 0.0
	return Vector2((left + right) * 0.29, clampf(0.27 + absf(right - left) * 0.27, 0.29, 0.46))


func _sync_contact_shadow() -> void:
	contact_shadow.visible = actor_shadow_on and not exit_active and paper_hero.visible and player.is_on_floor()
	if not contact_shadow.visible:
		return
	var right_axis := render_camera.global_basis.x.slide(Vector3.UP).normalized()
	var feet := Vector3(paper_hero.global_position.x, player.global_position.y + 0.012, paper_hero.global_position.z)
	contact_shadow.global_transform = Transform3D(Basis(right_axis, Vector3.UP, right_axis.cross(Vector3.UP)), feet)
	var size_m := paper_hero.pixel_size * (-1.0 if paper_hero.flip_h else 1.0)
	var left: Vector2
	var right: Vector2
	var centre: Vector2
	var radius: Vector2
	var weights := Vector2.ONE
	if paper_walking:
		var gait := HERO_ANIMATION.RUN_CONTACTS if animation.running else HERO_ANIMATION.WALK_CONTACTS
		var contact: Vector4 = gait[animation.stride_index]
		weights = Vector2(contact.z, contact.w)
		left = Vector2((contact.x - 64.0) * size_m if weights.x > 0.0 else 0.0, -0.025)
		right = Vector2((contact.y - 64.0) * size_m if weights.y > 0.0 else 0.0, 0.025)
		var t := animation.stride_phase * gait.size()
		var next := (animation.stride_index + 1) % gait.size()
		var envelope := _stride_envelope(contact, size_m).lerp(_stride_envelope(gait[next], size_m),
			smoothstep(0.0, 1.0, t - floorf(t)))
		centre = Vector2(envelope.x, 0.0)
		radius = Vector2(envelope.y, 0.176)
	else:
		left = _sole_centre(Vector2(51.0, 124.0), size_m)
		right = _sole_centre(Vector2(66.5, 127.0), size_m)
		centre = (left + right) * 0.5
		radius = Vector2(0.169, 0.145) + (right - left).abs() * Vector2(0.5, 0.45)
	contact_material.set_shader_parameter("left_xz", left)
	contact_material.set_shader_parameter("right_xz", right)
	contact_material.set_shader_parameter("stance_weight", weights)
	contact_material.set_shader_parameter("body_xz", centre)
	contact_material.set_shader_parameter("body_radius", radius)
