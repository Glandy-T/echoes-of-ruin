shader_type spatial;
render_mode unshaded, shadows_disabled, depth_draw_never, cull_disabled;

// Coordinates in metres on the character's ground plane.
uniform vec2 left_xz;
uniform vec2 right_xz;
uniform vec2 stance_weight = vec2(1.0);
uniform vec2 body_xz;
uniform vec2 body_radius;
varying vec2 local_ground;

float ellipse(vec2 p, vec2 radius) {
	vec2 q = p / radius;
	return 1.0 - step(1.0, dot(q, q));
}

void vertex() {
	local_ground = VERTEX.xz;
}

void fragment() {
	vec2 p = (floor(local_ground * 37.0) + 0.5) / 37.0;
	float body = ellipse(p - body_xz, body_radius);
	vec2 contact_size = vec2(0.090, 0.068);
	float soles = max(ellipse(p-left_xz, contact_size) * stance_weight.x,
		ellipse(p-right_xz, contact_size) * stance_weight.y);
	ALBEDO = vec3(0.036, 0.071, 0.082);
	ALPHA = body * mix(0.33, 0.51, soles);
}
