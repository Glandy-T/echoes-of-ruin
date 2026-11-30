#include "res://shaders/room1_v4/static_light.gdshaderinc"

// Fine shading bands take their width from display-space luminance. Quantize
// the result of the original soft curve, rather than packing light into the
// older seven irradiance stops. The ratio preserves the cool light's hue.
vec3 fine_room_tones(vec3 color, float band_width) {
	float y = dot(color, vec3(0.2126, 0.7152, 0.0722));
	if (y < 0.001) return color;
	float band = floor(y / band_width + 0.5) * band_width;
	float amount = smoothstep(0.047, 0.088, y);
	return color * (mix(y, band, amount) / y);
}
