shader_type spatial;
uniform sampler2D pixel_map : source_color, filter_nearest, repeat_disable;
uniform sampler2D door_light : filter_linear, repeat_disable;
uniform sampler2D door_light_open : filter_linear, repeat_disable;
uniform float room_pose_blend = 0.0;
uniform int lighting_mode=1;
uniform float strip_on=1.;
uniform float baked_energy=1.2;
#include "res://docs/art/experiments/room1_direction_d_whole_v4/runtime/light.gdshaderinc"
varying float door_x_offset;

void vertex(){
	door_x_offset = MODEL_MATRIX[3].x - 10.5;
}

#include "res://docs/art/experiments/room1_direction_d_whole_v4/runtime/black_level.gdshaderinc"

void fragment() {
	vec2 size=vec2(textureSize(pixel_map,0));
	vec2 uv=lighting_mode>0 ? (floor(UV*size)+.5)/size : UV;
	uv.x=clamp(uv.x+door_x_offset/1.37,0.,1.);
	vec3 base=texture(pixel_map,UV).rgb;
	ALBEDO=base; ROUGHNESS=.95; SPECULAR=0.;
	int light_curve = lighting_mode == 2 ? 0 : lighting_mode;
	EMISSION=base*direction_light(mix(texture(door_light,uv).rgb,texture(door_light_open,uv).rgb,room_pose_blend)*baked_energy,light_curve)*strip_on;
	EMISSION = room_shadow_toe(EMISSION);
	if (lighting_mode == 2) EMISSION = fine_room_tones(EMISSION, 4.0 / 255.0);
}




