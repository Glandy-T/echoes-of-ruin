// Keep a small cool toe beneath the darkest baked surfaces.
vec3 room_shadow_toe(vec3 lit) {
	vec3 black_level = vec3(4.0, 8.0, 10.0) / 255.0;
	float y = dot(lit, vec3(0.2126, 0.7152, 0.0722));
	return lit + black_level * exp(-5.0 * y);
}
