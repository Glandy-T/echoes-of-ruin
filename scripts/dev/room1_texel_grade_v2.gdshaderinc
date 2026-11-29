float v2_to_perceptual(float value) {
	return value <= 0.0031308 ? value * 12.92 : 1.055 * pow(value, 1.0 / 2.4) - 0.055;
}

float v2_to_linear(float value) {
	return value <= 0.04045 ? value / 12.92 : pow((value + 0.055) / 1.055, 2.4);
}

float v2_bayer4(ivec2 cell) {
	int table[16] = int[](0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5);
	return (float(table[(cell.y & 3) * 4 + (cell.x & 3)]) + 0.5) / 16.0 - 0.5;
}

vec3 v2_quantize_static(vec3 light, vec3 color, ivec2 cell, bool dither) {
	float luma = dot(light, vec3(0.2126,0.7152,0.0722));
	if (luma <= 0.00001) return light;
	float low = v2_to_perceptual(0.050);
	float high = v2_to_perceptual(0.290);
	float spacing = (high-low)/6.0;
	float material_bias = (dot(color,vec3(0.2126,0.7152,0.0722))-0.55)*0.22*spacing;
	float perceived = v2_to_perceptual(luma);
	// Only texels within ~8% of either side of a boundary may change band.
	float threshold = dither ? v2_bayer4(cell)*0.18*spacing : 0.0;
	float band = clamp(floor((perceived+material_bias+threshold-low)/spacing+0.5),0.0,6.0);
	float stepped = low+band*spacing+min(perceived-low,0.0)+max(perceived-high,0.0);
	return light*(v2_to_linear(stepped)/luma);
}
