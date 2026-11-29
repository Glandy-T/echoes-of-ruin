shader_type spatial;
render_mode unshaded, shadows_disabled, depth_draw_never, cull_disabled;

uniform vec2 contacts = vec2(0.0);
uniform vec2 weights = vec2(0.0);

float footprint(vec2 point, float x) {
	point=(floor(point*55.0)+0.5)/55.0;
	vec2 offset = (point - vec2(x, 0.0)) / vec2(0.115, 0.085);
	return 1.0 - step(1.0, dot(offset, offset));
}

void fragment() {
	// The foot planes are composited independently of all baked receivers.
	vec2 point = (UV - 0.5) * vec2(1.6, 0.32);
	float shadow = max(footprint(point, contacts.x) * weights.x,
		footprint(point, contacts.y) * weights.y);
	ALBEDO = vec3(0.0);
	ALPHA = shadow * 0.74;
}


