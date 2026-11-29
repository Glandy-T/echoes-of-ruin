shader_type spatial;
render_mode blend_mix, depth_prepass_alpha, cull_disabled, unshaded;

// Review-only dynamic Sprite3D lighting.  The static room uses baked light;
// this keeps the sprite in that same continuous, low-power light language.
uniform sampler2D paper_texture : source_color, filter_nearest, repeat_disable;
uniform float strip_on = 1.0;
uniform float dim_fill = 0.0;
uniform vec3 screen_position;
uniform vec3 screen_tint = vec3(0.0);
uniform vec3 environment_tint = vec3(0.64, 0.72, 0.70);
uniform float environment_tint_strength = 0.10;

varying vec3 paper_world_position;

void vertex() {
	paper_world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec4 pixel = texture(paper_texture, UV);
	float ribbon = 0.0;
	for (int i = 0; i < 8; i++) {
		float x = mix(0.205, 20.795, (float(i) + 0.5) / 8.0);
		vec3 front = vec3(x, 3.05, -0.205) - paper_world_position;
		vec3 rear = vec3(x, 3.05, -9.295) - paper_world_position;
		ribbon += 1.0 / (1.0 + 0.18 * dot(front, front));
		ribbon += 1.0 / (1.0 + 0.18 * dot(rear, rear));
	}
	float light_level = 0.10 + strip_on * (0.13 + 0.38 * clamp(ribbon * 0.5, 0.0, 1.0));
	vec3 cool_light = vec3(0.78, 0.91, 1.0) * (light_level + (1.0 - strip_on) * dim_fill);
	// Smoothly favour the ceiling side of the character; there is deliberately
	// no source-pixel-grid quantisation here, so no horizontal colour bands.
	float top_fill = mix(0.93, 1.04, smoothstep(0.12, 1.68, paper_world_position.y));
	float screen_distance = distance(paper_world_position, screen_position);
	float spill = 1.0 - smoothstep(0.15, 1.2, screen_distance);
	vec3 lit = pixel.rgb * (cool_light * top_fill + screen_tint * spill);
	// Ten percent of Room 1's cold grey-green ambient character.  Mixing the
	// multiplier, rather than replacing source colours, retains the warm-white
	// sleepwear as the readable local accent.
	ALBEDO = lit * mix(vec3(1.0), environment_tint, environment_tint_strength);
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	ALPHA = pixel.a;
}
