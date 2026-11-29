extends "res://scripts/dev/room1_style_unify_hero_trial_v1.gd"

## Independent v2 trial. It only replaces two temporary atlas rectangles.
const ROOT := "res://docs/art/experiments/room1_style_unify_sample_v2/"
const WALL := ROOT + "final/wall_v2.png"
const FLOOR := ROOT + "final/floor_v2.png"
const P15_LID := "res://docs/art/experiments/room1_style_unify_sample_v1/final/lid.png"
const P15_SIDE := "res://docs/art/experiments/room1_style_unify_sample_v1/final/shell_side.png"
const P15_END := "res://docs/art/experiments/room1_style_unify_sample_v1/final/shell_end.png"
const SURFACE_SHADER := preload("res://scripts/dev/room1_style_unify_surface_v2.gdshader")
const POD_SHADER := preload("res://scripts/dev/room1_style_unify_pod_v2.gdshader")
const LABELS := ["档1 柔光配脆像素", "档2 静态7阶", "档3 静态7阶＋Bayer"]
const SURFACE_UNIFORMS := ["color_map", "emission_map", "strip_irradiance", "strip_irradiance_open", "room_pose_blend", "wall_structure_map", "floor_structure_map", "full_wall_left_map", "full_wall_right_map", "full_wall_front_map", "full_wall_rear_map", "full_floor_aged_map", "full_floor_leaks_map", "base_color", "has_emission_map", "uniform_strip_emission", "diffuser_radiance_scale", "strip_surface_energy", "baked_energy", "structure_kind", "structure_enabled", "base_color_preview", "full_surface_mode", "full_surface_kind"]
const POD_UNIFORMS := ["color_map", "closed_irradiance", "open_irradiance", "base_color", "baked_energy", "has_baked_maps", "pose_blend", "tube_powered", "tube_flux", "receive_tubes", "chamber_from_world"]

var style_building_enabled := false
var style_ready := false
var light_grade := 0
var style_assets := {}
var patches: Array[Dictionary] = []
var p15: Array[Dictionary] = []
var grade_materials: Array[Dictionary] = []
var capture_camera_lock := false
var receivers_static := false

func _ready() -> void:
	preview_character = true
	super._ready()
	if not Engine.is_editor_hint(): call_deferred("_build")

func _build() -> void:
	for path in [WALL, FLOOR, P15_LID, P15_SIDE, P15_END]:
		var image := Image.load_from_file(path)
		if image == null:
			push_error("v2 needs PixelLab source: " + path)
			return
		style_assets[path] = ImageTexture.create_from_image(image)
	for material: ShaderMaterial in complete_shell_materials:
		var kind := int(material.get_shader_parameter("full_surface_kind"))
		var parameter := ""
		var source: Texture2D
		var offset := Vector2i.ZERO
		var target_size := Vector2i.ZERO
		if kind == 5:
			parameter = "full_wall_rear_map"; source = style_assets[WALL]; offset = Vector2i(431, 0); target_size = Vector2i(256,272)
		elif kind == 1:
			parameter = "full_floor_leaks_map"; source = style_assets[FLOOR]; offset = Vector2i(558,236); target_size = Vector2i(256,256)
		else: continue
		var original := material.get_shader_parameter(parameter) as Texture2D
		var atlas := original.get_image().duplicate()
		if atlas.is_compressed(): atlas.decompress()
		atlas.convert(Image.FORMAT_RGBA8)
		var patch := source.get_image().duplicate()
		if patch.is_compressed(): patch.decompress()
		patch.convert(Image.FORMAT_RGBA8); patch.resize(target_size.x,target_size.y,Image.INTERPOLATE_NEAREST)
		atlas.blit_rect(patch,Rect2i(Vector2i.ZERO,target_size),offset)
		patches.append({"material":material,"parameter":parameter,"original":original,"patched":ImageTexture.create_from_image(atlas)})
		_capture_grade(material,SURFACE_UNIFORMS,SURFACE_SHADER)
	var finish := room_pod_finishes.get("P15") as RefCounted
	for entry: Dictionary in finish.entries:
		if str(entry.role) not in ["lid","shell_side","shell_end"]: continue
		var mat := entry.material as ShaderMaterial
		p15.append({"role":str(entry.role),"material":mat,"original":mat.get_shader_parameter("color_map")})
		_capture_grade(mat,POD_UNIFORMS,POD_SHADER)
	# The base scene exposes several material instances for each of the two
	# atlas roles. All are patched, so readiness checks coverage rather than
	# incorrectly assuming a single material instance per role.
	style_ready = patches.size() >= 2 and p15.size() == 3
	set_style_unify_sample(true)
	corridor_view = false
	teleport_player(Vector3(8.25,0.05,-4.75))
	update_follow_camera()

func _capture_grade(material: ShaderMaterial, uniforms: Array, shader: Shader) -> void:
	grade_materials.append({"material": material, "original_shader": material.shader, "review_shader": shader, "uniforms": uniforms})

func set_light_grade(index: int) -> void:
	light_grade = clampi(index,0,2)
	for item in grade_materials:
		var mat: ShaderMaterial = item.material
		var target: Shader = item.review_shader if style_building_enabled else item.original_shader
		if mat.shader != target:
			var current := {}
			for uniform in item.uniforms:
				current[uniform] = mat.get_shader_parameter(uniform)
			mat.shader = target
			for uniform in current:
				mat.set_shader_parameter(uniform, current[uniform])
		if style_building_enabled:
			mat.set_shader_parameter("lighting_mode",light_grade)
	get_window().title = "Room 1 · v2 " + (LABELS[light_grade] if style_building_enabled else "原冻结对照") + " | U 对照 V 光照"
	_update_info()

func set_style_unify_sample(enabled: bool) -> void:
	if enabled and not style_ready: return
	style_building_enabled = enabled
	set_style_unify_enabled(enabled)
	for item in patches: item.material.set_shader_parameter(item.parameter,item.patched if enabled else item.original)
	for item in p15:
		var texture: Texture2D = item.original
		if enabled:
			match str(item.role):
				"lid": texture = style_assets[P15_LID]
				"shell_side": texture = style_assets[P15_SIDE]
				"shell_end": texture = style_assets[P15_END]
		item.material.set_shader_parameter("color_map",texture)
	set_light_grade(light_grade)
	_sync_actor_shadow()

func _sync_actor_shadow() -> void:
	if not style_building_enabled:
		receivers_static = false
		super._sync_actor_shadow()
		return
	if receivers_static:
		return
	# Contact shadow is a separate transparent plane updated by
	# _sync_character_grounding(). Do not call the parent chain here: it first
	# enables the 6m ribbon occlusion on every receiver and this function would
	# then have to undo it every physics tick.
	for material in baked_receivers:
		material.set_shader_parameter("actor_shadow_enabled", 0.0)
	if not complete_ready:
		return
	for material in complete_shell_materials:
		material.set_shader_parameter("actor_shadow_enabled", 0.0)
	for id in room_pods:
		room_pods[id].set_actor_shadow_parameters(Vector3.ZERO, Vector3.ZERO, Vector3.UP, false)
	receivers_static = true

func update_follow_camera() -> void:
	if not capture_camera_lock: super.update_follow_camera()

func _update_info() -> void:
	if info: info.text = "Room 1 统一画风 v2\nU：原冻结对照 · V：三种静态光照\n当前：" + (LABELS[light_grade] if style_building_enabled else "原冻结对照")

func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if review_ui and review_ui.is_modal_open():
			super._unhandled_key_input(event)
			return
		if event.physical_keycode == KEY_U:
			set_style_unify_sample(not style_building_enabled); get_viewport().set_input_as_handled(); return
		if event.physical_keycode == KEY_V and style_building_enabled:
			set_light_grade((light_grade+1)%3); get_viewport().set_input_as_handled(); return
	super._unhandled_key_input(event)
