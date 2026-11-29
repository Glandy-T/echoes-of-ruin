extends SceneTree

## Records one genuine 12-frame walk cycle in the final style trial. It does
## not alter source art, pose, or the parent capture scripts.
const SCENE := "res://scenes/dev/room1_style_unify_sample_v1.tscn"
const OUT := "res://docs/art/experiments/room1_style_unify_sample_v1/evidence/gait_cycle"
const TILE_SIZE := Vector2i(256, 300)
const SCALE := 3

var room: Node
var failed := false
var captures: Dictionary = {}
var capture_meta: Dictionary = {}

func _initialize() -> void:
	_record.call_deferred()

func _check(condition: bool, label: String) -> void:
	print("PASS " if condition else "FAIL ", label)
	failed = failed or not condition

func _crop_hero(image: Image) -> Image:
	var feet: Vector2 = room.render_camera.unproject_position(room.player.global_position)
	var origin := Vector2i(roundi(feet.x) - TILE_SIZE.x / 2, roundi(feet.y) - TILE_SIZE.y + 28)
	origin.x = clampi(origin.x, 0, image.get_width() - TILE_SIZE.x)
	origin.y = clampi(origin.y, 0, image.get_height() - TILE_SIZE.y)
	var crop := image.get_region(Rect2i(origin, TILE_SIZE))
	crop.resize(TILE_SIZE.x * SCALE, TILE_SIZE.y * SCALE, Image.INTERPOLATE_NEAREST)
	return crop

func _record() -> void:
	room = load(SCENE).instantiate()
	room.preview_character = true
	room.lighting_capture_setup = true
	root.add_child(room)
	for _i in 120:
		await physics_frame
	room.set_style_unify_sample(true)
	room.teleport_player(Vector3(10.15, 0.05, -4.75))
	room.test_mode = true
	room.test_input = Vector2.LEFT
	room.blink_in = 120.0
	for _i in 90:
		await physics_frame
	room.stride_phase = 0.0
	var guard := 0
	while captures.size() < 12 and guard < 180:
		await physics_frame
		await RenderingServer.frame_post_draw
		var index: int = room.stride_index
		if not captures.has(index):
			var image := root.get_texture().get_image()
			if image == null:
				_check(false, "render target is available for frame capture")
				break
			captures[index] = _crop_hero(image)
			capture_meta[str(index)] = {
				"world_position": [room.player.global_position.x, room.player.global_position.y, room.player.global_position.z],
				"stride_phase": room.stride_phase,
				"foot_contacts": [room.foot_contacts.x, room.foot_contacts.y, room.foot_contacts.z, room.foot_contacts.w],
			}
		guard += 1
	room.test_input = Vector2.ZERO
	_check(captures.size() == 12, "twelve distinct rendered walk frames captured")
	var directory := ProjectSettings.globalize_path(OUT)
	DirAccess.make_dir_recursive_absolute(directory)
	var sheet := Image.create(TILE_SIZE.x * SCALE * 4, TILE_SIZE.y * SCALE * 3, false, Image.FORMAT_RGBA8)
	for index in 12:
		if not captures.has(index):
			continue
		var image: Image = captures[index]
		var cell := Vector2i((index % 4) * image.get_width(), (index / 4) * image.get_height())
		sheet.blit_rect(image, Rect2i(Vector2i.ZERO, image.get_size()), cell)
		image.save_png(OUT.path_join("walk_%02d.png" % index))
	var sheet_path := OUT.path_join("walk_contact_sheet_3x.png")
	_check(sheet.save_png(sheet_path) == OK, "nearest-neighbour 3x contact sheet saved")
	var record := {
		"scene": SCENE,
		"style_sample_enabled": room.style_building_enabled,
		"walk_speed_mps": room.WALK_SPEED,
		"cycle_metres": room.WALK_CYCLE_METRES,
		"frames": captures.size(),
		"camera": "Room 1 final style sample; player remained over style floor rect",
		"capture_meta": capture_meta,
		"contact_sheet": sheet_path,
	}
	var file := FileAccess.open(OUT.path_join("capture_record.json"), FileAccess.WRITE)
	_check(file != null, "gait capture metadata opened")
	if file:
		file.store_string(JSON.stringify(record, "\t") + "\n")
	quit(1 if failed else 0)
