extends "res://scripts/dev/room1_style_unify_sample_v2.gd"

## v3 is an isolated atlas comparison.  It inherits the accepted v2 soft
## static-light path and its contact-shadow-only receiver policy unchanged.
const V1_ROOT := "res://docs/art/experiments/room1_style_unify_sample_v1/final/"
const V3_ROOT := "res://docs/art/experiments/room1_style_unify_sample_v3/final/"
const LABELS_V3 := ["v1 空大板", "v2 PixelLab 斑驳版", "v3 干净工业模块版"]

var variant_index := 2
var v3_ready := false

func _build() -> void:
	# First build the complete v2 review rig. This preserves the demonstrated
	# v2 soft shader, P15 binding, frozen U behaviour and contact shadow.
	super._build()
	if not style_ready:
		return
	var sources := [V1_ROOT + "wall.png", V1_ROOT + "floor.png", V3_ROOT + "wall_v3.png", V3_ROOT + "floor_v3.png"]
	for path in sources:
		var image := Image.load_from_file(path)
		if image == null:
			push_error("v3 needs source texture: " + path)
			return
		style_assets[path] = ImageTexture.create_from_image(image)
	for item in patches:
		var original := item.original as Texture2D
		var parameter := str(item.parameter)
		var is_wall := parameter == "full_wall_rear_map"
		var paths: Array[String] = [V1_ROOT + ("wall.png" if is_wall else "floor.png"), WALL if is_wall else FLOOR, V3_ROOT + ("wall_v3.png" if is_wall else "floor_v3.png")]
		var offset := Vector2i(431, 0) if is_wall else Vector2i(558, 236)
		var size := Vector2i(256, 272) if is_wall else Vector2i(256, 256)
		var variants: Array[Texture2D] = []
		for path in paths:
			var atlas := original.get_image().duplicate()
			if atlas.is_compressed(): atlas.decompress()
			atlas.convert(Image.FORMAT_RGBA8)
			var patch := (style_assets[path] as Texture2D).get_image().duplicate()
			if patch.is_compressed(): patch.decompress()
			patch.convert(Image.FORMAT_RGBA8)
			patch.resize(size.x, size.y, Image.INTERPOLATE_NEAREST)
			atlas.blit_rect(patch, Rect2i(Vector2i.ZERO, size), offset)
			variants.append(ImageTexture.create_from_image(atlas))
		item["variants"] = variants
	v3_ready = true
	# The inherited builder initializes its v2 light grade at 0. v3's initial
	# selection is deliberately the new texture while retaining that same soft
	# grade internally.
	set_light_grade(2)

func _apply_variant() -> void:
	if not v3_ready or not style_building_enabled:
		return
	for item in patches:
		(item.material as ShaderMaterial).set_shader_parameter(item.parameter, (item.variants as Array[Texture2D])[variant_index])

func set_light_grade(index: int) -> void:
	# V is a texture comparison in v3, never a light-grade switch. Force the
	# inherited shader to grade 0 (v2's accepted static soft) every time.
	variant_index = clampi(index, 0, 2)
	light_grade = 0
	super.set_light_grade(0)
	light_grade = variant_index
	_apply_variant()
	get_window().title = "Room 1 · " + (LABELS_V3[variant_index] if style_building_enabled else "原冻结对照") + " | U 冻结版 V 三件套"
	_update_info()

func set_style_unify_sample(enabled: bool) -> void:
	# During the inherited _build this runs before v3 variants exist; allow v2
	# to establish all shader/P15 state, then substitute only our atlas patches.
	super.set_style_unify_sample(enabled)
	_apply_variant()

func _update_info() -> void:
	if info:
		info.text = "Room 1 统一画风 v3\nU：原冻结对照 · V：v1／v2／v3 三件套\n当前：" + (LABELS_V3[variant_index] if style_building_enabled else "原冻结对照")
