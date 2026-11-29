extends SceneTree

## Headless verification for the independent style-unify hero trial.
const SCENE := "res://scenes/dev/room1_style_unify_sample_v1.tscn"

var room: Node
var failed := false

func _initialize() -> void:
	_run.call_deferred()

func _check(condition: bool, label: String) -> void:
	print("PASS " if condition else "FAIL ", label)
	failed = failed or not condition

func _run() -> void:
	room = load(SCENE).instantiate()
	room.preview_character = true
	room.lighting_capture_setup = true
	root.add_child(room)
	for _i in 120:
		await physics_frame
	room.test_mode = true
	room.test_input = Vector2.LEFT
	for _i in 90:
		await physics_frame
	_check(is_equal_approx(room.player.velocity.x, -2.0), "original mode keeps 2.0 m/s walk")
	room.set_style_unify_enabled(true)
	_check(room.paper_light_material.shader.resource_path.ends_with("room1_style_unify_hero_lighting_v1.gdshader"), "smooth hero shader enabled")
	room.corridor_view = true
	room._sync_style_unify_background()
	_check(room.get_viewport().world_3d.environment.background_color.to_html(false) == "06090a", "corridor backdrop is #06090A")
	room.corridor_view = false
	room._sync_style_unify_background()
	for _i in 90:
		await physics_frame
	_check(is_equal_approx(room.player.velocity.x, -1.1), "walk target speed is 1.1 m/s")
	var report: Dictionary = room.style_unify_motion_report()
	var contacts: Dictionary = room.style_unify_visible_contact_report()
	_check(is_equal_approx(float(report.walk_cycle_seconds), 1.08), "12-frame walk duration is 1.080 s")
	_check(is_equal_approx(float(report.walk_fps), 12.0 / 1.08), "walk cadence is 11.111 fps")
	room.stride_phase = 0.0
	var start: Vector3 = room.player.global_position
	var previous_phase: float = room.stride_phase
	var seen: Dictionary = {}
	var wrapped := false
	for _i in 90:
		await physics_frame
		seen[room.stride_index] = true
		if room.stride_phase < previous_phase:
			wrapped = true
			break
		previous_phase = room.stride_phase
	var travelled: float = absf(start.x - room.player.global_position.x)
	# One 60 Hz tick crosses the phase boundary (1.1 / 60 = 0.0184 m).
	_check(wrapped, "walk phase wraps after a full 12-frame stride")
	_check(seen.size() == 12, "all 12 walk frames reached during one stride")
	_check(absf(travelled - 1.188) <= 0.02, "walk cycle travels 1.188 m (no phase slip)")
	room.test_input = Vector2.ZERO
	for _i in 30:
		await physics_frame
	room.set_style_unify_enabled(false)
	_check(room.paper_light_material.shader.resource_path.ends_with("baseline_strip_lighting.gdshader"), "portable baseline shader restores after style toggle")
	var evidence := {
		"pass": not failed,
		"measured_phase_travel_m": travelled,
		"expected_cycle_travel_m": 1.188,
		"phase_travel_error_m": travelled - 1.188,
		"phase_frames_seen": seen.keys(),
		"motion": report,
		"visible_contacts": contacts,
	}
	var evidence_dir := "res://docs/art/experiments/room1_style_unify_sample_v1/evidence"
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(evidence_dir))
	var evidence_file := FileAccess.open(evidence_dir.path_join("hero_motion_test.json"), FileAccess.WRITE)
	_check(evidence_file != null, "motion evidence JSON opened")
	if evidence_file != null:
		evidence_file.store_string(JSON.stringify(evidence, "\t") + "\n")
	print("MOTION_REPORT ", JSON.stringify(report))
	print("VISIBLE_CONTACT_REPORT ", JSON.stringify(contacts))
	print("EVIDENCE ", JSON.stringify(evidence))
	quit(1 if failed else 0)
