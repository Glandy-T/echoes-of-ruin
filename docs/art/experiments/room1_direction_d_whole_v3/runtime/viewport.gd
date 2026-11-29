extends Node

## The inherited Room 1 pixel-resolution controller already owns the shared
## render_viewport/render_camera pipeline. This component presents that world
## through a SubViewportContainer and switches the outer window presentation.

const WINDOW_SIZE := Vector2i(1280, 720)
const PIXEL_SIZE := Vector2i(640, 360)
const HERO_V3_SCALE := 1.05983

enum Presentation { NATIVE, PIXEL_640 }

var room: Node3D
var scene_layer: CanvasLayer
var scene_container: SubViewportContainer
var presentation := Presentation.PIXEL_640
var previous_style_enabled := true
var ready_for_presentation := false
var hero_base := {}
var last_source_position := Vector3.INF
var last_snapped_position := Vector3.ZERO


func _ready() -> void:
	call_deferred("_install")


func _install() -> void:
	room = get_parent() as Node3D
	assert(room != null, "Pixel presentation must be a child of the Direction D room.")
	assert(is_instance_valid(room.render_viewport), "Inherited pixel viewport is missing.")
	assert(is_instance_valid(room.render_camera), "Inherited pixel camera is missing.")
	assert(is_instance_valid(room.presentation), "Inherited pixel presentation is missing.")

	var old_presentation := room.presentation as TextureRect
	scene_layer = old_presentation.get_parent() as CanvasLayer
	assert(scene_layer != null, "Inherited presentation must stay in a CanvasLayer.")

	scene_container = SubViewportContainer.new()
	scene_container.name = "DirectionD3DPixelPresentation"
	scene_container.stretch = true
	scene_container.stretch_shrink = 2
	scene_container.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	scene_container.mouse_filter = Control.MOUSE_FILTER_IGNORE
	scene_layer.add_child(scene_container)
	room.render_viewport.reparent(scene_container)
	# Retain the inherited TextureRect for its established camera/layout calls,
	# while this scene displays the container directly.
	old_presentation.hide()

	previous_style_enabled = _style_enabled()
	_remember_hero_base()
	_apply_hero_scale(previous_style_enabled)
	ready_for_presentation = true
	set_presentation(Presentation.PIXEL_640)


func _exit_tree() -> void:
	if not is_instance_valid(room):
		return
	room.get_viewport().disable_3d = false


func _process(_delta: float) -> void:
	if not ready_for_presentation:
		return
	var enabled := _style_enabled()
	if enabled != previous_style_enabled:
		# U changes the inherited pixel viewport between native 1280×720 and
		# 640×360. Both remain in the same compositor, including bloom and UI.
		set_presentation(Presentation.PIXEL_640 if enabled else Presentation.NATIVE)
		previous_style_enabled = enabled
		_apply_hero_scale(enabled)
		room._sync_character_grounding()
	_apply_hero_scale(enabled)
	_sync_pixel_camera()
	_layout()


func _unhandled_key_input(event: InputEvent) -> void:
	if not ready_for_presentation or not event.pressed or event.echo:
		return
	if event.physical_keycode == KEY_B and _style_enabled():
		set_presentation(Presentation.NATIVE if presentation == Presentation.PIXEL_640 else Presentation.PIXEL_640)
		get_viewport().set_input_as_handled()


func set_presentation(mode: Presentation) -> void:
	presentation = mode
	if not ready_for_presentation:
		return
	var use_pixel := presentation == Presentation.PIXEL_640
	room.get_viewport().disable_3d = true
	scene_container.visible = true
	scene_container.stretch_shrink = 2 if use_pixel else 1
	var old_back := room.presentation_back as CanvasItem
	if is_instance_valid(old_back):
		old_back.visible = true
	_sync_pixel_camera()
	_layout()
	_update_room_label()


func set_pixel_viewport(enabled: bool) -> void:
	set_presentation(Presentation.PIXEL_640 if enabled else Presentation.NATIVE)


func is_pixel_viewport() -> bool:
	return presentation == Presentation.PIXEL_640


func presentation_report() -> Dictionary:
	return {
		"mode": "640x360 nearest" if is_pixel_viewport() else "1280x720 native",
		"render_viewport": [room.render_viewport.size.x, room.render_viewport.size.y],
		"stretch_shrink": scene_container.stretch_shrink,
		"msaa": "disabled",
		"texture_filter": "nearest",
	}


func _style_enabled() -> bool:
	return bool(room.get("style_building_enabled"))


func _sync_pixel_camera() -> void:
	var source := room.get_node_or_null("ReviewCamera") as Camera3D
	if source == null or room.render_camera == null or not is_pixel_viewport():
		return
	# Parent set_pixel_mode already copies all projection fields. The lateral
	# offset moves in one actual 360p pixel at the sprite depth, preventing slow
	# edge crawl during a follow-camera walk.
	var source_position := source.global_position
	if source_position.distance_to(last_source_position) < 0.00001:
		room.render_camera.global_position = last_snapped_position
		return
	var actor := room.get("paper_hero") as Sprite3D
	if actor == null:
		return
	var depth := absf(source.to_local(actor.global_position).z)
	if depth < 0.01:
		return
	var metres_per_pixel := 2.0 * depth * tan(deg_to_rad(source.fov) * 0.5) / float(PIXEL_SIZE.y)
	var right := source.global_basis.x.normalized()
	var position: Vector3 = room.render_camera.global_position
	var lateral: float = position.dot(right)
	last_source_position = source_position
	last_snapped_position = position + right * (round(lateral / metres_per_pixel) * metres_per_pixel - lateral)
	room.render_camera.global_position = last_snapped_position


func _remember_hero_base() -> void:
	for name in ["paper_hero", "bloom_paper_hero", "door_glow_actor"]:
		var sprite := room.get(name) as Sprite3D
		if sprite != null:
			hero_base[name] = {"pixel_size": sprite.pixel_size, "position": sprite.position}


func _apply_hero_scale(v3_enabled: bool) -> void:
	if hero_base.is_empty():
		_remember_hero_base()
	var multiplier := HERO_V3_SCALE if v3_enabled else 1.0
	for name: String in hero_base:
		var sprite := room.get(name) as Sprite3D
		if sprite == null:
			continue
		var base: Dictionary = hero_base[name]
		sprite.pixel_size = float(base.pixel_size) * multiplier
		var local: Vector3 = base.position
		local.y *= multiplier
		sprite.position = local

func _layout() -> void:
	if scene_container != null:
		scene_container.size = room.get_viewport().get_visible_rect().size


func _update_room_label() -> void:
	if room.has_method("_update_info"):
		room.call("_update_info")
