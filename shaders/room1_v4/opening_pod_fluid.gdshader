shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled;

// Subtle frosted glass mist + slow nutrient-fluid caustic shimmer & soft internal cryo glow for Opening Shot 3.
uniform vec3 mist_color : source_color = vec3(0.24, 0.35, 0.39);
uniform vec3 glow_color : source_color = vec3(0.46, 0.72, 0.76);
uniform float base_alpha : hint_range(0.0, 1.0) = 0.30;
uniform float fluid_strength : hint_range(0.0, 1.0) = 0.24;
uniform float glow_pulse : hint_range(0.0, 2.0) = 1.0;

void fragment() {
	// Snap UV onto a coarse pixel grid so fluid shimmer matches Room 1's retro pixel scale!
	vec2 p_uv = floor(UV * vec2(72.0, 32.0)) / vec2(72.0, 32.0);
	float t = TIME * 0.85;

	// Two gentle interfering fluid/caustic waves drifting slowly lengthwise across the cryo chamber
	float w1 = sin(p_uv.x * 13.0 + p_uv.y * 6.0 - t * 1.15);
	float w2 = sin(p_uv.x * 8.5 - p_uv.y * 10.5 + t * 0.78);
	float w3 = cos((p_uv.x - p_uv.y) * 16.0 + t * 0.55);
	float caustic = clamp((w1 * 0.45 + w2 * 0.35 + w3 * 0.20) * 0.5 + 0.5, 0.0, 1.0);
	// Stepped 细分阶 feel (4 crisp bands instead of smooth CG water)
	float stepped = floor(caustic * 4.0) / 4.0;

	// Soft cold internal light strongest near center-sides (from P12's internal cryo tubes)
	vec2 d = (p_uv - vec2(0.5, 0.52)) * vec2(1.4, 1.8);
	float inner_glow = clamp(1.0 - dot(d, d) * 0.65, 0.0, 1.0) * glow_pulse;

	vec3 col = mix(mist_color, glow_color, stepped * fluid_strength * 1.35 + inner_glow * 0.30);
	// Subtle vertical rim condensation darkening
	float edge = smoothstep(0.0, 0.14, p_uv.x) * smoothstep(0.0, 0.14, 1.0 - p_uv.x)
		* smoothstep(0.0, 0.16, p_uv.y) * smoothstep(0.0, 0.16, 1.0 - p_uv.y);
	float alpha = base_alpha + (1.0 - edge) * 0.14 + stepped * fluid_strength * 0.16;

	ALBEDO = col;
	ALPHA = clamp(alpha, 0.0, 0.62);
}
