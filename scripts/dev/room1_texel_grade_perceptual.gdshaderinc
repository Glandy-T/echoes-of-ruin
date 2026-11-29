// The EXR is a linear light multiplier, not an sRGB colour texture.
// Compare on a perceptual axis, then return one scalar gain for all channels.
float room_light_to_perceptual(float light) {
	return light <= 0.0031308 ? 12.92 * light : 1.055 * pow(light, 1.0 / 2.4) - 0.055;
}

float room_light_to_linear(float perceived) {
	return perceived <= 0.04045 ? perceived / 12.92 : pow((perceived + 0.055) / 1.055, 2.4);
}

vec3 texel_grade_light(vec3 light, vec3 surface_color, int levels) {
	const vec3 luminance = vec3(0.2126, 0.7152, 0.0722);
	float energy = dot(light, luminance);
	if (energy <= 0.00001) {
		return light;
	}
	// Span the useful range of the emergency bake. The small material bias
	// affects which side of a boundary receives a texel, not its output hue.
	float low = room_light_to_perceptual(0.050);
	float high = room_light_to_perceptual(0.290);
	float spacing = (high - low) / float(levels - 1);
	float perceived = room_light_to_perceptual(energy);
	float material_bias = (dot(surface_color, luminance) - 0.55) * 0.30 * spacing;
	float band = clamp(floor((perceived + material_bias - low) / spacing + 0.5), 0.0, float(levels - 1));
	// Preserve true contact blacks and over-range highlights in the tails.
	float stepped = low + band * spacing + min(perceived - low, 0.0) + max(perceived - high, 0.0);
	return light * (room_light_to_linear(stepped) / energy);
}
