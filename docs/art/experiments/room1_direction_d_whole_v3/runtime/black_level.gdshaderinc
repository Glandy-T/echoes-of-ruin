// OpenGL Compatibility uses display-space RGB here. Lift the scene's darkest
// pigments continuously while preserving hue and the separation of near-blacks.
vec3 room_shadow_toe(vec3 lit) {
	vec3 floor_rgb = vec3(20.0, 29.0, 33.0) / 255.0;
	float luminance = dot(lit, vec3(0.2126, 0.7152, 0.0722));
	return lit + floor_rgb * exp(-3.0 * luminance);
}
