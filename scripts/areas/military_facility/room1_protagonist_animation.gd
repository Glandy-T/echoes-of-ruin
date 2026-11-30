extends RefCounted

const ART := "res://assets/art/protagonist/"
const WALK_SPEED := 1.1
const RUN_SPEED := 2.5
const WALK_CYCLE_METRES := 1.188
const RUN_CYCLE_METRES := 1.584
const BREATH_SECONDS := 3.4
const BREATH_ENDS := [1.05, 1.8, 2.75, BREATH_SECONDS]
const LOOK := [
	Vector2i(0, 180), Vector2i(1, 200), Vector2i(2, 200), Vector2i(3, 200),
	Vector2i(4, 200), Vector2i(6, 750), Vector2i(7, 200), Vector2i(8, 200),
	Vector2i(9, 200), Vector2i(10, 750), Vector2i(12, 200), Vector2i(14, 200),
	Vector2i(16, 200), Vector2i(0, 180),
]
const TOUCH := [
	Vector2i(0, 440), Vector2i(15, 260), Vector2i(13, 400), Vector2i(8, 620),
	Vector2i(13, 400), Vector2i(15, 260), Vector2i(0, 480),
]
# Texture x coordinates and contact weights for the two feet of each gait frame.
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

var static_views: Dictionary[int, Texture2D] = {}
var breath: Array[Texture2D] = []
var closed_eyes: Array[Texture2D] = []
var walk: Array[Texture2D] = []
var run: Array[Texture2D] = []
var rest: Texture2D
var fidgets: Array[Dictionary] = []
var rng := RandomNumberGenerator.new()
var idle_time := 0.0
var breath_start := 0.0
var breath_scale := 1.0
var blink_at := 0.0
var double_blink := false
var fidget_at := 0.0
var fidget := -1
var fidget_time_ms := 0.0
var stride_phase := 0.0
var stride_index := 0
var moving := false
var running := false


func _init() -> void:
	for angle: int in [0, 45, 90, 135, 180]:
		static_views[angle] = load(ART + "static/%d.png" % angle)
	rest = load(ART + "idle/base.png")
	breath = _load_frames("idle/B", 4)
	closed_eyes = _load_frames("idle/B_blink", 4)
	walk = _load_frames("walk/side", WALK_CONTACTS.size())
	run = _load_frames("run/side", RUN_CONTACTS.size())
	fidgets = [_action("look", LOOK), _action("touch", TOUCH)]
	_reset_idle()


func _load_frames(folder: String, count: int) -> Array[Texture2D]:
	var frames: Array[Texture2D] = []
	for i in range(1, count + 1):
		frames.append(load(ART + "%s/%02d.png" % [folder, i]))
	return frames


func _action(folder: String, exposures: Array) -> Dictionary:
	var ends: Array[int] = []
	var frames: Array[Texture2D] = []
	var elapsed := 0
	for exposure: Vector2i in exposures:
		elapsed += exposure.y
		ends.append(elapsed)
		frames.append(rest if exposure.x == 0 else load(ART + "fidget/%s/%s1_%02d.png" % [folder, folder, exposure.x]))
	return {"ends": ends, "frames": frames}


func _schedule_blink() -> void:
	blink_at = idle_time + rng.randf_range(3.0, 6.0)
	double_blink = rng.randf() < 0.2


func _reset_idle() -> void:
	idle_time = 0.0
	breath_start = 0.0
	breath_scale = rng.randf_range(0.88, 1.12)
	fidget = -1
	fidget_at = rng.randf_range(7.0, 10.0)
	_schedule_blink()


func advance(delta: float, speed: float, sprint: bool) -> Texture2D:
	if speed > 0.03:
		moving = true
		running = sprint
		var frames := run if running else walk
		var length_m := RUN_CYCLE_METRES if running else WALK_CYCLE_METRES
		stride_phase = fposmod(stride_phase + speed * delta / length_m, 1.0)
		stride_index = int(stride_phase * frames.size())
		return frames[stride_index]
	if moving:
		moving = false
		stride_phase = 0.0
		_reset_idle()
	if fidget >= 0:
		fidget_time_ms += delta * 1000.0
		var action := fidgets[fidget]
		for i in action.ends.size():
			if fidget_time_ms < action.ends[i]:
				return action.frames[i]
		fidget = -1
		return rest
	idle_time += delta
	if idle_time >= fidget_at:
		fidget = rng.randi_range(0, 1)
		fidget_time_ms = 0.0
		fidget_at = idle_time + rng.randf_range(7.0, 10.0)
		return rest
	while idle_time - breath_start >= BREATH_SECONDS * breath_scale:
		breath_start += BREATH_SECONDS * breath_scale
		breath_scale = rng.randf_range(0.88, 1.12)
	if idle_time >= blink_at + 0.44:
		_schedule_blink()
	var since_blink := idle_time - blink_at
	var blinking := (since_blink >= 0.0 and since_blink < 0.11) \
		or (double_blink and since_blink >= 0.33 and since_blink < 0.44)
	var cycle_time := (idle_time - breath_start) / breath_scale
	for i in BREATH_ENDS.size():
		if cycle_time < BREATH_ENDS[i]:
			return closed_eyes[i] if blinking else breath[i]
	return breath.back()
