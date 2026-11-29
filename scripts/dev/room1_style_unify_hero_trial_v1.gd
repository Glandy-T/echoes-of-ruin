@tool
extends "res://scripts/dev/room1_protagonist_light_trial.gd"

## Independent Room 1 style-unify sample.  It keeps all r2/frozen assets
## untouched and exposes a single mode setter for the trial controller.
const STYLE_UNIFY_SHADER := preload("res://scripts/dev/room1_style_unify_hero_lighting_v1.gdshader")
const BASE_SHADER := preload("res://docs/art/experiments/room1_style_unify_sample_v1/baseline_strip_lighting.gdshader")
const WALK_SPEED := 1.1
const CORRIDOR_BACKGROUND := Color("06090a")

@export var style_unify_enabled := false

var _saved_background_color := Color.BLACK
var _saved_background_valid := false

func _ready() -> void:
	super._ready()
	if Engine.is_editor_hint() or not preview_character:
		return
	set_style_unify_enabled(style_unify_enabled)

func set_style_unify_enabled(enabled: bool) -> void:
	style_unify_enabled = enabled
	if paper_light_material:
		paper_light_material.shader = STYLE_UNIFY_SHADER if enabled else BASE_SHADER
		# Set explicitly after the shader assignment; Godot drops uniform state
		# when a material changes shader. Keep the established emergency fill in
		# both modes so U changes only the intended style variables.
		paper_light_material.set_shader_parameter("dim_fill", 0.075)
		paper_light_material.set_shader_parameter("environment_tint", Vector3(0.64, 0.72, 0.70))
		paper_light_material.set_shader_parameter("environment_tint_strength", 0.10)
		_sync_paper_lighting()
	_sync_style_unify_background()

func _process(delta: float) -> void:
	super._process(delta)
	_sync_style_unify_background()

func _movement_speed() -> float:
	if not preview_character:
		return super._movement_speed()
	if Input.is_physical_key_pressed(KEY_SHIFT):
		return RUN_SPEED
	return WALK_SPEED if style_unify_enabled else super._movement_speed()

func _sync_style_unify_background() -> void:
	var environment := get_viewport().world_3d.environment
	if environment == null:
		return
	if not _saved_background_valid:
		_saved_background_color = environment.background_color
		_saved_background_valid = true
	var use_corridor_backdrop := style_unify_enabled and corridor_view
	if use_corridor_backdrop:
		environment.background_color = CORRIDOR_BACKGROUND
	elif _saved_background_valid:
		environment.background_color = _saved_background_color

func style_unify_motion_report() -> Dictionary:
	var walk_seconds := WALK_CYCLE_METRES / WALK_SPEED
	var run_seconds := RUN_CYCLE_METRES / RUN_SPEED
	return {
		"walk_speed_mps": WALK_SPEED,
		"walk_cycle_metres": WALK_CYCLE_METRES,
		"walk_cycle_seconds": walk_seconds,
		"walk_frames": walk_drawings.size(),
		"walk_fps": float(walk_drawings.size()) / walk_seconds,
		"walk_metres_per_frame": WALK_CYCLE_METRES / float(walk_drawings.size()),
		"walk_step_metres": WALK_CYCLE_METRES * 0.5,
		"run_speed_mps": RUN_SPEED,
		"run_cycle_seconds": run_seconds,
		"run_frames": run_drawings.size(),
		"run_fps": float(run_drawings.size()) / run_seconds,
		"run_metres_per_frame": RUN_CYCLE_METRES / float(run_drawings.size()),
	}

func style_unify_visible_contact_report() -> Dictionary:
	# These are the approved source-frame lower-contour anchors, not inferred
	# skeletal feet.  Primary contact stays weight 1.0 through frames 01–05;
	# its 3/8/8/3 px changes make toe roll visible rather than a frozen shoe.
	# At the trial cadence, body advance per source frame is measured against the
	# actual Sprite3D pixel size, rather than assuming its configured height.
	var primary_anchor_px := [43.0, 46.0, 54.0, 62.0, 65.0]
	var local_delta_px := PackedFloat32Array([3.0, 8.0, 8.0, 3.0])
	var pixel_size := paper_hero.pixel_size if is_instance_valid(paper_hero) else (1.65 / 124.0)
	var body_advance_px := (WALK_CYCLE_METRES / 12.0) / pixel_size
	var net_screen_space_px := PackedFloat32Array()
	for value in local_delta_px:
		net_screen_space_px.append(value - body_advance_px)
	return {
		"source": "WALK_CONTACTS primary, frames 01-05",
		"primary_anchor_px": primary_anchor_px,
		"local_delta_px": local_delta_px,
		"actual_sprite_pixel_size_m": pixel_size,
		"body_advance_per_frame_px": body_advance_px,
		"net_anchor_delta_px": net_screen_space_px,
		"conclusion": "Anchor changes document toe-roll/transition; cadence proves no accumulated phase slip, not zero visible foot motion.",
	}
