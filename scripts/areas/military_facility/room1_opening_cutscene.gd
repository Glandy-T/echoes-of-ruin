extends Node

## Real-time 5-shot in-engine opening cutscene for Room 1 (cryo_room_4f_01_3d.tscn).
## Independent dying facility PA broadcast subtitles play across Shots 1-4,
## then fall silent for Shot 5 (barefoot touchdown) before handing off cleanly to Room 1 gameplay.

signal finished

const OPENING_ART := "res://assets/art/room1_v4/opening/"
const FLUID_SHADER := preload("res://shaders/room1_v4/opening_pod_fluid.gdshader")
const SUBTITLE_FONT := preload("res://assets/fonts/DotGothic16-Regular.ttf")

const SHOT1_END := 11.2
const SHOT2_END := 20.0
const SHOT3_END := 29.4
const SHOT4_END := 35.8
const SHOT5_END := 41.6
const FADE_IN_GAMEPLAY := 1.15

## Independent PA broadcast subtitle timeline [start_s, end_s, text]
## Line 1 begins in pitch darkness (1.10s); Shot 1 flickers awake right around its midpoint (~3.90s).
const SUBTITLES := [
	[1.10, 7.10, "当施設……予備電……臨界……ました"],
	[8.80, 15.00, "……内各設備……供……停止……す"],
	[16.80, 23.20, "……区画の収容……緊急覚……ます"],
	[25.00, 31.00, "各担……所定……従い対……ださい"],
]

var _room: Node3D
var _active := false
var _handoff_phase := false
var _elapsed := 0.0
var _handoff_elapsed := 0.0
var _current_shot := 0
var _restored := false

var _saved_player_pos: Vector3
var _saved_hero_pos: Vector3
var _saved_hero_rot: Vector3
var _saved_hero_flip: bool
var _saved_p17_proxy_energy := 0.0
var _saved_p17_bg_energy := 0.8
var _saved_p17_core_energy := 1.0
var _saved_p12_proxy_energy := 0.0

var _p17_display_mat: ShaderMaterial
var _p19_disp: Vector3
var _p17_disp: Vector3

var _supine_sprite: Sprite3D
var _fluid_mesh: MeshInstance3D
var _fluid_mat: ShaderMaterial
var _foot_sprite: Sprite3D
var _foot_shadow: MeshInstance3D

var _tex_supine_closed: Texture2D
var _tex_supine_waking: Texture2D
var _tex_foot_step1: Texture2D
var _tex_foot_step2: Texture2D
var _tex_foot_planted: Texture2D

var _overlay: CanvasLayer
var _fade_rect: ColorRect
var _subtitle_label: Label
var _skip_label: Label


func is_playing() -> bool:
	return _active or _handoff_phase


func start(room: Node3D) -> void:
	_room = room
	process_priority = 10
	_active = true
	_handoff_phase = false
	_restored = false
	_elapsed = 0.0
	_handoff_elapsed = 0.0
	_current_shot = 0

	GameState.set_flag(&"room1_opening_cutscene_playing", true)
	_room.input_locked = true
	if is_instance_valid(_room.review_ui):
		_room.review_ui.visible = false

	# Save formal gameplay state for spotless restoration
	_saved_player_pos = _room.player.global_position
	_saved_hero_pos = _room.paper_hero.global_position
	_saved_hero_rot = _room.paper_hero.rotation_degrees
	_saved_hero_flip = _room.paper_hero.flip_h

	var p17: Node3D = _room.room_pods["P17"]
	_saved_p17_bg_energy = p17.screen_background_energy
	_p17_display_mat = p17.get_display_mesh().get_active_material(0) as ShaderMaterial
	if _p17_display_mat:
		var ce = _p17_display_mat.get_shader_parameter("core_energy")
		_saved_p17_core_energy = float(ce) if ce != null else 1.0
	if _room.screen_proxies.has("P17"):
		_saved_p17_proxy_energy = _room.screen_proxies["P17"].light_energy
	if _room.screen_proxies.has("P12"):
		_saved_p12_proxy_energy = _room.screen_proxies["P12"].light_energy

	_p19_disp = _room.room_pods["P19"].get_display_mesh().to_global(_room.room_pods["P19"].get_display_mesh().get_aabb().get_center())
	_p17_disp = p17.get_display_mesh().to_global(p17.get_display_mesh().get_aabb().get_center())

	# Load pixel assets
	_tex_supine_closed = load(OPENING_ART + "gran_supine_frosted_closed.png")
	_tex_supine_waking = load(OPENING_ART + "gran_supine_frosted_waking.png")
	_tex_foot_step1 = load(OPENING_ART + "gran_foot_step1_lowering.png")
	_tex_foot_step2 = load(OPENING_ART + "gran_foot_step2_second_lowering.png")
	_tex_foot_planted = load("res://assets/art/protagonist/static/45.png")

	# Prepare pre-wakeup room state (P12 closed & dark, protagonist hidden)
	_room.paper_hero.visible = false
	if is_instance_valid(_room.bloom_paper_hero):
		_room.bloom_paper_hero.visible = false
	if is_instance_valid(_room.contact_shadow):
		_room.contact_shadow.visible = false

	_room.standard.set_open_immediate(false)
	_room.standard.set_screen_powered(false)
	_room.standard.set_tube_powered(false)
	if _room.screen_proxies.has("P12"):
		_room.screen_proxies["P12"].visible = false
	_room._sync_complete_screen_sources()
	_room._sync_complete_room_pose()

	_build_shot3_props()
	_build_overlay()
	_update_shot(0.0)


func _build_shot3_props() -> void:
	# Supine Gran lying on P12's mattress underneath the real 3D viewing glass
	_supine_sprite = Sprite3D.new()
	_supine_sprite.name = "OpeningGranSupine"
	_supine_sprite.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	_supine_sprite.shaded = false
	_supine_sprite.alpha_cut = SpriteBase3D.ALPHA_CUT_DISABLED
	_supine_sprite.pixel_size = 0.0068
	_supine_sprite.texture = _tex_supine_closed
	_supine_sprite.rotation_degrees = Vector3(-90.0, 0.0, 0.0)
	_supine_sprite.position = Vector3(3.525, 0.275, -8.17)
	_supine_sprite.visible = false
	_room.add_child(_supine_sprite)

	# Subtle frosted glass + watery/nutrient-fluid shimmer + internal cold glow layer inside P12 window
	_fluid_mesh = MeshInstance3D.new()
	_fluid_mesh.name = "OpeningPodFluidMist"
	var plane := PlaneMesh.new()
	plane.size = Vector2(0.86, 0.36)
	_fluid_mesh.mesh = plane
	_fluid_mat = ShaderMaterial.new()
	_fluid_mat.shader = FLUID_SHADER
	_fluid_mesh.material_override = _fluid_mat
	_fluid_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_fluid_mesh.position = Vector3(3.525, 0.50, -8.28)
	_fluid_mesh.visible = false
	_room.add_child(_fluid_mesh)

	# Dedicated Shot 5 barefoot touchdown sprite & soft floor shadow (never touches formal player/paper_hero transform!)
	_foot_sprite = Sprite3D.new()
	_foot_sprite.name = "OpeningGranFeet"
	_foot_sprite.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	_foot_sprite.shaded = false
	_foot_sprite.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
	_foot_sprite.modulate = Color(0.54, 0.59, 0.61, 1.0)
	_foot_sprite.pixel_size = _room.paper_hero.pixel_size
	_foot_sprite.rotation_degrees = Vector3(0.0, -90.0, 0.0)
	_foot_sprite.texture = _tex_foot_step1
	_foot_sprite.visible = false
	_room.add_child(_foot_sprite)

	_foot_shadow = MeshInstance3D.new()
	_foot_shadow.name = "OpeningFootShadow"
	var sp := PlaneMesh.new()
	sp.size = Vector2(0.70, 0.50)
	_foot_shadow.mesh = sp
	var smat := StandardMaterial3D.new()
	smat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	smat.albedo_color = Color(0.03, 0.05, 0.06, 0.42)
	_foot_shadow.material_override = smat
	_foot_shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_foot_shadow.position = Vector3(2.82, 0.012, -7.65)
	_foot_shadow.visible = false
	_room.add_child(_foot_shadow)


func _build_overlay() -> void:
	_overlay = CanvasLayer.new()
	_overlay.name = "OpeningCutsceneOverlay"
	_overlay.layer = 35
	_room.add_child(_overlay)

	_fade_rect = ColorRect.new()
	_fade_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	_fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fade_rect.color = Color(0.012, 0.016, 0.02, 1.0)
	_overlay.add_child(_fade_rect)

	_subtitle_label = Label.new()
	_subtitle_label.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_subtitle_label.offset_left = 80.0
	_subtitle_label.offset_right = -80.0
	_subtitle_label.offset_top = -94.0
	_subtitle_label.offset_bottom = -34.0
	_subtitle_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_subtitle_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_subtitle_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_subtitle_label.add_theme_font_override("font", SUBTITLE_FONT)
	_subtitle_label.add_theme_font_size_override("font_size", 24)
	_subtitle_label.add_theme_color_override("font_color", Color(0.84, 0.91, 0.90, 1.0))
	_subtitle_label.add_theme_color_override("font_outline_color", Color(0.02, 0.03, 0.04, 0.95))
	_subtitle_label.add_theme_constant_override("outline_size", 4)
	_subtitle_label.text = ""
	_subtitle_label.modulate.a = 0.0
	_overlay.add_child(_subtitle_label)

	_skip_label = Label.new()
	_skip_label.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	_skip_label.offset_left = -220.0
	_skip_label.offset_right = -24.0
	_skip_label.offset_top = -34.0
	_skip_label.offset_bottom = -12.0
	_skip_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_skip_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_skip_label.add_theme_font_override("font", SUBTITLE_FONT)
	_skip_label.add_theme_font_size_override("font_size", 14)
	_skip_label.add_theme_color_override("font_color", Color(0.62, 0.70, 0.72, 0.55))
	_skip_label.text = "Space / Esc：スキップ"
	_overlay.add_child(_skip_label)


func _unhandled_input(event: InputEvent) -> void:
	if not _active or _elapsed < 0.35:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode in [KEY_SPACE, KEY_ESCAPE, KEY_ENTER, KEY_KP_ENTER]:
			get_viewport().set_input_as_handled()
			_begin_handoff()


func _process(delta: float) -> void:
	if _active:
		_elapsed += delta
		if _elapsed >= SHOT5_END:
			_begin_handoff()
			return
		_update_shot(_elapsed)
		_update_subtitles(_elapsed)
	elif _handoff_phase:
		_handoff_elapsed += delta
		var alpha := 1.0 - clampf(_handoff_elapsed / FADE_IN_GAMEPLAY, 0.0, 1.0)
		if is_instance_valid(_fade_rect):
			_fade_rect.color.a = alpha
		if _handoff_elapsed >= FADE_IN_GAMEPLAY:
			_handoff_phase = false
			if is_instance_valid(_overlay):
				_overlay.queue_free()
			finished.emit()
			queue_free()


func _set_room_lamp_energy(energy: float) -> void:
	for material: ShaderMaterial in _room.complete_shell_materials:
		material.set_shader_parameter("baked_energy", energy)
	if _room.panel_material != null:
		_room.panel_material.set_shader_parameter("baked_energy", energy)


func _set_p17_energy(scale: float) -> void:
	var p17: Node3D = _room.room_pods["P17"]
	p17.set_screen_background(p17.screen_background_tint, _saved_p17_bg_energy * scale)
	if _p17_display_mat:
		_p17_display_mat.set_shader_parameter("core_energy", _saved_p17_core_energy * scale)
	if _room.screen_proxies.has("P17"):
		_room.screen_proxies["P17"].light_energy = _saved_p17_proxy_energy * scale


func _apply_camera(pos: Vector3, target: Vector3, fov: float, up := Vector3.UP) -> void:
	var cam: Camera3D = _room.render_camera
	cam.keep_aspect = Camera3D.KEEP_WIDTH
	cam.fov = fov
	cam.look_at_from_position(pos, target, up)
	if is_instance_valid(_room.bloom_camera):
		_room.bloom_camera.keep_aspect = Camera3D.KEEP_WIDTH
		_room.bloom_camera.fov = fov
		_room.bloom_camera.global_transform = cam.global_transform


func _shot_fade_alpha(local_t: float, duration: float, fade_in_s := 0.75, fade_out_s := 0.75) -> float:
	var a := 0.0
	if fade_in_s > 0.0 and local_t < fade_in_s:
		a = maxf(a, 1.0 - clampf(local_t / fade_in_s, 0.0, 1.0))
	if fade_out_s > 0.0 and local_t > duration - fade_out_s:
		a = maxf(a, clampf((local_t - (duration - fade_out_s)) / fade_out_s, 0.0, 1.0))
	return smoothstep(0.0, 1.0, a)


func _update_shot(t: float) -> void:
	if t < SHOT1_END:
		# Phase 0 (0.0..3.90s): Pitch black screen while Line 1 starts playing in the dark.
		# Phase 1 (3.90..4.68s): Fluorescent ballast flickers awake mid-line while camera holds still.
		# Phase 2 (4.68..11.20s): Lamp stabilizes, slowly drifts, then fades gently to black before Shot 2.
		_current_shot = 1
		var raw_u := clampf((t - 4.68) / (SHOT1_END - 4.68), 0.0, 1.0)
		var glide_u := pow(raw_u, 1.15)
		var x := lerpf(3.4, 8.2, glide_u)
		_apply_camera(Vector3(x, 2.72, -4.0), Vector3(x, 2.72, -9.3), 24.0)

		var energy: float = _room.LIGHT_ENERGY
		var fade_a := 0.0
		if t < 3.90:
			# Pure black screen before ballast starts trying to ignite
			fade_a = 1.0
			energy *= 0.25
		elif t < 4.04:
			# First brief weak flash in the dark
			fade_a = 0.42
			energy *= 0.62
		elif t < 4.34:
			# Drops back to darkness
			fade_a = 0.97
			energy *= 0.30
		elif t < 4.48:
			# Second brighter stutter
			fade_a = 0.24
			energy *= 0.78
		elif t < 4.68:
			# Brief dark dip
			fade_a = 0.88
			energy *= 0.40
		elif t < 5.35:
			# Slowly stabilizes into cold fluorescent illumination
			var settle_u := clampf((t - 4.68) / 0.67, 0.0, 1.0)
			fade_a = lerpf(0.88, 0.0, smoothstep(0.0, 1.0, settle_u))
			energy *= lerpf(0.55, 1.0, settle_u)
		else:
			fade_a = _shot_fade_alpha(t, SHOT1_END, 0.0, 0.75)
			# One weary ballast dip partway through the slow ceiling glide
			if (t > 7.45 and t < 7.60) or (t > 7.72 and t < 7.82):
				energy *= 0.70

		_set_room_lamp_energy(energy)
		_fade_rect.color.a = fade_a

	elif t < SHOT2_END:
		# Shot 2 (8.8s): Even, unhurried constant-speed drift past dark pods (P19 -> P18 -> P17 full reveal), then fade out
		if _current_shot != 2:
			_current_shot = 2
			_set_room_lamp_energy(_room.LIGHT_ENERGY)
		var dur := SHOT2_END - SHOT1_END
		var local_t := t - SHOT1_END
		# Uniform pace distributed across the whole shot; once P17 red screen is cleanly centered (~7.55s), brief breath & fade out
		var u := clampf(local_t / 7.55, 0.0, 1.0)
		var start_anchor := _p19_disp + Vector3(0.18, 0.0, 0.0)
		var end_anchor := _p17_disp + Vector3(0.12, 0.0, 0.0)
		var anchor := start_anchor.lerp(end_anchor, u)
		var cam_off := Vector3(0.45, 0.36, 1.50)
		var tgt_off := Vector3(-0.04, -0.02, -0.05)
		_apply_camera(anchor + cam_off, anchor + tgt_off, 25.5)

		# One subtle crimson fault dip as P17's red screen comes fully into view
		var flick := 1.0
		if local_t > 6.85 and local_t < 7.00:
			flick = 0.46
		elif local_t > 7.12 and local_t < 7.22:
			flick = 0.65
		_set_p17_energy(flick)
		_fade_rect.color.a = _shot_fade_alpha(local_t, dur, 0.75, 0.75)

	elif t < SHOT3_END:
		# Shot 3 (9.4s): Slow overhead P12 drift from foot-end lid (12, no screen) -> frosted fluid glass waking up
		if _current_shot != 3:
			_current_shot = 3
			_set_p17_energy(1.0)
			_room.standard.set_tube_powered(true)
			_supine_sprite.visible = true
			_supine_sprite.texture = _tex_supine_closed
			_fluid_mesh.visible = true
		var dur := SHOT3_END - SHOT2_END
		var local_t := t - SHOT2_END
		# Fade in calmly on "12", then unhurried even glide (5.2s) toward the frosted window
		var raw_u := clampf((local_t - 0.75) / 5.20, 0.0, 1.0)
		var u := lerpf(raw_u, smoothstep(0.0, 1.0, raw_u), 0.35)
		var z := lerpf(-7.08, -8.16, u)
		_apply_camera(Vector3(3.525, 2.05, z), Vector3(3.525, 0.55, z), 25.0, Vector3(0.0, 0.0, -1.0))

		# Slow, cold breathing internal light pulse inside the cryo fluid chamber
		var pulse := 0.85 + 0.22 * sin(local_t * 1.15)
		_fluid_mat.set_shader_parameter("glow_pulse", pulse)
		# Rest calmly on closed eyes (~1.4s) before consciousness slowly returns
		if local_t >= 7.35:
			_supine_sprite.texture = _tex_supine_waking
		_fade_rect.color.a = _shot_fade_alpha(local_t, dur, 0.75, 0.80)

	elif t < SHOT4_END:
		# Shot 4 (6.4s): Lower-left oblique closeup of P12 mechanical lid opening heavily and slowly
		if _current_shot != 4:
			_current_shot = 4
			_supine_sprite.visible = false
			_fluid_mesh.visible = false
			_room.standard.set_screen_powered(true)
			if _room.screen_proxies.has("P12"):
				_room.screen_proxies["P12"].visible = true
			_room._sync_complete_screen_sources()
		var dur := SHOT4_END - SHOT3_END
		var local_t := t - SHOT3_END
		var lid_u := clampf((local_t - 0.80) / 3.90, 0.0, 1.0)
		var prog := smoothstep(0.0, 1.0, lid_u)
		_room.standard.set_open_progress(prog)
		_room._sync_complete_room_pose()
		var pos := Vector3(2.34, 0.34, -6.42).lerp(Vector3(2.32, 0.38, -6.48), prog)
		var tgt := Vector3(3.45, 0.48, -7.92).lerp(Vector3(3.52, 0.64, -7.92), prog)
		_apply_camera(pos, tgt, 33.0)
		_fade_rect.color.a = _shot_fade_alpha(local_t, dur, 0.75, 0.75)

	else:
		# Shot 5 (5.8s): Silent macro facing P12's lower side wall — hesitant bare feet touching the cold floor
		if _current_shot != 5:
			_current_shot = 5
			_room.standard.set_open_immediate(true)
			_room.standard.set_screen_powered(false)
			if _room.screen_proxies.has("P12"):
				_room.screen_proxies["P12"].visible = false
			_room._sync_complete_screen_sources()
			_room._sync_complete_room_pose()
			if _room.room_pods.has("P11"):
				_room.room_pods["P11"].visible = false
		var dur := SHOT5_END - SHOT4_END
		var local_t := t - SHOT4_END
		_apply_camera(Vector3(1.52, 0.16, -7.65), Vector3(3.01, 0.13, -7.65), 22.5)

		var base_y: float = 63.0 * _room.paper_hero.pixel_size
		if local_t < 1.25:
			_foot_sprite.visible = false
			_foot_shadow.visible = false
		elif local_t < 2.65:
			var d_u := smoothstep(0.0, 1.0, (local_t - 1.25) / 1.40)
			_foot_sprite.visible = true
			_foot_sprite.texture = _tex_foot_step1
			_foot_sprite.global_position = Vector3(lerpf(2.86, 2.83, d_u), base_y + lerpf(0.13, 0.015, d_u), -7.65)
			_foot_shadow.visible = d_u > 0.72
		elif local_t < 3.65:
			_foot_sprite.visible = true
			_foot_sprite.texture = _tex_foot_step2
			_foot_sprite.global_position = Vector3(2.82, base_y, -7.65)
			_foot_shadow.visible = true
		else:
			_foot_sprite.visible = true
			_foot_sprite.texture = _tex_foot_planted
			_foot_sprite.global_position = Vector3(2.82, base_y, -7.65)
			_foot_shadow.visible = true

		# Fade in softly from Shot 4, then unhurried fade to black after both bare feet settle
		_fade_rect.color.a = _shot_fade_alpha(local_t, dur, 0.75, 1.10)


func _update_subtitles(t: float) -> void:
	var shown := ""
	var alpha := 0.0
	for entry: Array in SUBTITLES:
		var s: float = entry[0]
		var e: float = entry[1]
		if t >= s and t <= e:
			shown = entry[2]
			var fi := clampf((t - s) / 0.55, 0.0, 1.0)
			var fo := clampf((e - t) / 0.65, 0.0, 1.0)
			# Subtle slow dying-radio tremor (calm, never frantic)
			var shimmer := 0.93 + 0.07 * sin(t * 11.0)
			alpha = minf(fi, fo) * shimmer
			break
	_subtitle_label.text = shown
	_subtitle_label.modulate.a = alpha


func _begin_handoff() -> void:
	if not _active:
		return
	_active = false
	_handoff_phase = true
	_handoff_elapsed = 0.0
	if is_instance_valid(_fade_rect):
		_fade_rect.color.a = 1.0
	if is_instance_valid(_subtitle_label):
		_subtitle_label.text = ""
		_subtitle_label.modulate.a = 0.0
	if is_instance_valid(_skip_label):
		_skip_label.visible = false
	_restore_gameplay_state()


func _restore_gameplay_state() -> void:
	if _restored:
		return
	_restored = true

	# Clean up temporary Shot 3 & Shot 5 props
	if is_instance_valid(_supine_sprite):
		_supine_sprite.queue_free()
	if is_instance_valid(_fluid_mesh):
		_fluid_mesh.queue_free()
	if is_instance_valid(_foot_sprite):
		_foot_sprite.queue_free()
	if is_instance_valid(_foot_shadow):
		_foot_shadow.queue_free()

	# Restore Room 1 lighting, P11, P17, and P12 formal post-wakeup state
	_set_room_lamp_energy(_room.LIGHT_ENERGY)
	_set_p17_energy(1.0)
	if _room.room_pods.has("P11"):
		_room.room_pods["P11"].visible = true

	_room.standard.set_open_immediate(true)
	_room.standard.set_screen_powered(true)
	_room.standard.set_tube_powered(true)
	if _room.screen_proxies.has("P12"):
		_room.screen_proxies["P12"].visible = true
		_room.screen_proxies["P12"].light_energy = _saved_p12_proxy_energy
	_room._sync_complete_screen_sources()
	_room._sync_complete_room_pose()

	# Restore Gran cleanly beside P12's -X side wall (exact touchdown spot from Shot 5!)
	_room.teleport_player(_room.OPENING_SPAWN)
	_room.paper_facing_left = true
	_room.paper_hero.visible = true
	if is_instance_valid(_room.bloom_paper_hero):
		_room.bloom_paper_hero.visible = true
	GameState.set_flag(&"room1_opening_cutscene_playing", false)
	GameState.set_flag(&"room1_opening_cutscene_seen", true)
	_room._update_paper_animation(0.0)
	_room.update_follow_camera()
	_room._sync_render_camera()
	_room._sync_bloom_camera()
	_room._sync_paper_lighting()

	if is_instance_valid(_room.review_ui):
		_room.review_ui.visible = true

	_room.input_locked = false
