extends "res://scripts/dev/cryo_4f_camera_compare_v6.gd"

const ART := "res://docs/art/experiments/"
const IDLE_D := ART + "protagonist_idle_45_breath_r3/45/01.png"
const CLOSED_EYES := ART + "protagonist_idle_45_breath_r3/advisor_blink/blink.png"
const WALK_FRAMES := ART + "protagonist_walk_side_r3/cycle12/arm_fix/pass_fix/frames/%02d.png"
const RUN_FRAMES := ART + "protagonist_run_side_r1/run8_skeleton_rotated/arm_visibility/depth_only/frames/%02d.png"
const WALK_CYCLE_METRES := 1.188
const RUN_CYCLE_METRES := 1.584
const RUN_SPEED := 2.5
const AISLE := Vector3(10.5, 0.05, -4.75)
const CONTACT_SHADER := preload("res://scripts/dev/room1_hero_contact_shadow.gdshader")
const REAR_WALL_SAMPLE := ART + "room1_rear_wall_coarse_preview/pixellab_rear_wall.png"
# Foot x positions from the bottom rows of the approved left-facing drawings.
# Weaker values cover toe-off or the shadow just below a lifted foot.
const IDLE_CONTACT := Vector4(51.0, 66.5, 0.75, 1.0)
const WALK_CONTACTS := [
	Vector4(43, 78, 1, 0.65), Vector4(46, 82, 1, 0.25), Vector4(54, 0, 1, 0),
	Vector4(62, 0, 1, 0), Vector4(65, 0, 1, 0), Vector4(41, 74, 0.25, 1),
	Vector4(43, 79, 1, 1), Vector4(42, 82, 1, 0.3), Vector4(53, 0, 1, 0),
	Vector4(62, 0, 1, 0), Vector4(65, 0, 1, 0), Vector4(41, 70, 0.25, 1),
]
const RUN_CONTACTS := [
	Vector4(52, 106, 1, 0.2), Vector4(62, 0, 1, 0), Vector4(89, 0, 0.65, 0), Vector4(50, 0, 0.2, 0),
	Vector4(50, 108, 1, 0.2), Vector4(59, 0, 1, 0), Vector4(85, 0, 0.65, 0), Vector4(50, 0, 0.2, 0),
]
@export var preview_character := false
var lighting_capture_setup := false
var idle_drawings: Array[Texture2D] = []
var walk_drawings: Array[Texture2D] = []
var run_drawings: Array[Texture2D] = []
var blink_in := 3.5
var stride_phase := 0.0
var stride_index := 0
var character_grounding := true
var foot_contacts := IDLE_CONTACT
var contact_shadow: MeshInstance3D
var contact_material: ShaderMaterial
var rear_wall_sample: Texture2D
var rear_wall_originals: Dictionary[ShaderMaterial, Texture2D] = {}
var rear_wall_sample_on := false

func _ready() -> void:
	preview_character = preview_character or "--protagonist-preview" in OS.get_cmdline_user_args()
	super._ready()
	if not preview_character:
		return
	for path in [IDLE_D, CLOSED_EYES]:
		idle_drawings.append(ImageTexture.create_from_image(Image.load_from_file(path)))
	for i in range(1, 13):
		walk_drawings.append(ImageTexture.create_from_image(Image.load_from_file(WALK_FRAMES % i)))
	for i in range(1, 9):
		run_drawings.append(ImageTexture.create_from_image(Image.load_from_file(RUN_FRAMES % i)))
	for sprite in [paper_hero, bloom_paper_hero, door_glow_actor]:
		if is_instance_valid(sprite):
			sprite.hframes = 1
			sprite.vframes = 1
			sprite.frame = 0
	paper_facing_left = true
	apply_hero_size()
	_build_contact_shadow()
	_start_light_trial.call_deferred()

func _build_contact_shadow() -> void:
	var plane := PlaneMesh.new()
	plane.size = Vector2(1.6, 0.32)
	contact_material = ShaderMaterial.new()
	contact_material.shader = CONTACT_SHADER
	contact_shadow = MeshInstance3D.new()
	contact_shadow.mesh = plane
	contact_shadow.material_override = contact_material
	contact_shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(contact_shadow)
	contact_shadow.hide()

func _start_light_trial() -> void:
	if lighting_capture_setup:
		finish_exit()
		review_ui.close_dialogue()
		teleport_player(AISLE)
	_update_paper_animation(0.0)
	paper_light_material.set_shader_parameter("dim_fill", 0.075)
	_sync_paper_lighting()
	if "--wall-style-preview" in OS.get_cmdline_user_args():
		set_rear_wall_sample(true)
	get_window().title = "Echoes of Ruin · Room 1 / 4F   |   E 互动   Shift 小跑   J 人物光影   U 后墙对照"
	info.get_parent().hide()

func set_rear_wall_sample(enabled: bool) -> void:
	if enabled and rear_wall_sample == null:
		var image := Image.load_from_file(REAR_WALL_SAMPLE)
		if image == null:
			return
		for entry: Dictionary in r24_map_snapshots:
			if entry.kind == 5:
				var material := entry.material as ShaderMaterial
				rear_wall_originals[material] = material.get_shader_parameter("full_wall_rear_map")
		if rear_wall_originals.is_empty():
			return
		rear_wall_sample = ImageTexture.create_from_image(image)
	for material: ShaderMaterial in rear_wall_originals:
		material.set_shader_parameter("full_wall_rear_map", rear_wall_sample if enabled else rear_wall_originals[material])
	rear_wall_sample_on = enabled and rear_wall_sample != null

func _sync_paper_lighting() -> void:
	super._sync_paper_lighting()
	if not paper_light_material or idle_drawings.is_empty():
		return
	var nearest: OmniLight3D
	var closest := INF
	for id in ["P02", "P12", "P17"]:
		var screen := screen_proxies.get(id) as OmniLight3D
		if screen and screen.is_visible_in_tree():
			var distance_sq := screen.global_position.distance_squared_to(paper_hero.global_position)
			if distance_sq < closest:
				nearest = screen
				closest = distance_sq
	var tint := Vector3.ZERO
	if nearest:
		var color := nearest.light_color
		tint = Vector3(color.r, color.g, color.b) * 0.16
		paper_light_material.set_shader_parameter("screen_position", nearest.global_position)
	paper_light_material.set_shader_parameter("screen_tint", tint)
	_sync_character_grounding()

func _sync_character_grounding() -> void:
	var right := render_camera.global_basis.x.slide(Vector3.UP).normalized()
	var flip := -1.0 if paper_hero.flip_h else 1.0
	var key := Vector2.ZERO
	if character_grounding and strip_on and not corridor_view:
		var position := paper_hero.global_position
		var light_x := clampf(position.x, 0.8, 20.2)
		var front := Vector3(light_x, 3.05, -0.205) - position
		var rear := Vector3(light_x, 3.05, -9.295) - position
		var light_direction := front / front.length_squared() + rear / rear.length_squared()
		key = Vector2(right.dot(light_direction) * 1.7, -0.48)
	paper_light_material.set_shader_parameter("character_key", key)
	paper_light_material.set_shader_parameter("character_uv_sign", flip)
	if not is_instance_valid(contact_shadow):
		return
	contact_shadow.visible = character_grounding and actor_shadow_on and not exit_active \
		and paper_hero.visible and player.is_on_floor()
	if contact_shadow.visible:
		var feet := paper_hero.global_position
		feet.y = player.global_position.y + 0.012
		contact_shadow.global_transform = Transform3D(Basis(right, Vector3.UP, right.cross(Vector3.UP)), feet)
		var offsets := (Vector2(foot_contacts.x, foot_contacts.y) - Vector2(64.0, 64.0)) * paper_hero.pixel_size * flip
		contact_material.set_shader_parameter("contacts", offsets)
		contact_material.set_shader_parameter("weights", Vector2(foot_contacts.z, foot_contacts.w))

func apply_hero_size() -> void:
	if idle_drawings.is_empty():
		super.apply_hero_size()
		return
	var height := CANDIDATE_HEIGHT if smaller_hero else ORIGINAL_HEIGHT
	for sprite in [paper_hero, bloom_paper_hero, door_glow_actor]:
		if is_instance_valid(sprite):
			sprite.pixel_size = height / 124.0
			sprite.position.y = (127.0 - 64.0) * sprite.pixel_size
	_sync_paper_hero()

func _movement_speed() -> float:
	return RUN_SPEED if preview_character and Input.is_physical_key_pressed(KEY_SHIFT) else super._movement_speed()

func _update_paper_animation(delta: float) -> void:
	if walk_drawings.is_empty():
		super._update_paper_animation(delta)
		return
	var speed := Vector2(player.velocity.x, player.velocity.z).length()
	paper_walking = speed > 0.03
	if absf(player.velocity.x) > 0.03:
		paper_facing_left = player.velocity.x < 0.0
	var drawing: Texture2D
	if paper_walking:
		var running := Input.is_physical_key_pressed(KEY_SHIFT)
		var drawings := run_drawings if running else walk_drawings
		var cycle_metres := RUN_CYCLE_METRES if running else WALK_CYCLE_METRES
		stride_phase = fposmod(stride_phase + speed * delta / cycle_metres, 1.0)
		stride_index = int(stride_phase * drawings.size())
		drawing = drawings[stride_index]
		foot_contacts = RUN_CONTACTS[stride_index] if running else WALK_CONTACTS[stride_index]
	else:
		foot_contacts = IDLE_CONTACT
		stride_phase = 0.0
		blink_in -= delta
		if blink_in < -0.11:
			blink_in = randf_range(3.0, 5.0)
		drawing = idle_drawings[1 if blink_in <= 0.0 else 0]
	paper_hero.texture = drawing
	bloom_paper_hero.texture = drawing
	paper_hero.flip_h = not paper_facing_left
	_sync_paper_hero()

func handle_character_preview_key(event: InputEvent) -> void:
	if not preview_character or not event is InputEventKey or not event.pressed or event.echo:
		return
	if review_ui.is_modal_open() or switching_view:
		return
	if event.physical_keycode in [KEY_U, KEY_J, KEY_K, KEY_L, KEY_B] or (lighting_capture_setup and event.physical_keycode in [KEY_1, KEY_2]):
		match event.physical_keycode:
			KEY_U: set_rear_wall_sample(not rear_wall_sample_on)
			KEY_J: character_grounding = not character_grounding
			KEY_1: teleport_player(AISLE)
			KEY_2:
				var screen: Vector3 = screen_proxies["P17"].global_position
				teleport_player(Vector3(screen.x + 0.42, AISLE.y, screen.z + 0.6))
			KEY_K:
				actor_shadow_on = not actor_shadow_on
				_sync_actor_shadow()
			KEY_L:
				strip_on = not strip_on
				apply_sample_state()
			KEY_B:
				screens_on = not screens_on
				apply_sample_state()
		_update_info()
		get_viewport().set_input_as_handled()
