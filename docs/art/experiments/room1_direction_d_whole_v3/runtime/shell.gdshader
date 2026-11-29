shader_type spatial;
uniform sampler2D surface_map : source_color, filter_nearest, repeat_disable;
uniform sampler2D lens_map : filter_nearest, repeat_disable;
uniform sampler2D strip_irradiance : filter_linear, repeat_disable;
uniform sampler2D strip_irradiance_open : filter_linear, repeat_disable;
uniform float room_pose_blend = 0.;
uniform float baked_energy = 1.2;
uniform float strip_surface_energy = 0.7;
uniform int full_surface_kind = 1;
uniform int lighting_mode = 1;
varying vec3 surface_world;
#include "res://docs/art/experiments/room1_direction_d_whole_v1/runtime/light.gdshaderinc"

void vertex(){ surface_world=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz; }

#include "res://docs/art/experiments/room1_direction_d_whole_v3/runtime/black_level.gdshaderinc"

void fragment() {
	vec2 uv;
	if (full_surface_kind == 1) uv=(surface_world.xz-vec2(.2,-9.3))/vec2(20.6,9.1);
	else {
		float horizontal = full_surface_kind <= 3 ? (-surface_world.z-.2)/9.1 : (surface_world.x-.2)/20.6;
		uv=vec2(horizontal, 1.-surface_world.y/3.4);
	}
	vec2 sample_uv=light_chart_cell(uv,vec2(textureSize(surface_map,0)),UV2);
	vec2 light_uv=lighting_mode>0 ? sample_uv : UV2;
	vec3 irradiance=mix(texture(strip_irradiance,light_uv).rgb,texture(strip_irradiance_open,light_uv).rgb,room_pose_blend);
	vec3 color=texture(surface_map,uv).rgb;
	ALBEDO=color;
	ROUGHNESS=1.;
	SPECULAR=0.;
	EMISSION=room_shadow_toe(color*direction_light(irradiance*baked_energy,lighting_mode));
	if(full_surface_kind>=2){
		float lens=texture(lens_map,uv).r;
		// An active diffuser is the source. Do not add its own wall bake again.
		if(lens>0.0 && strip_surface_energy>0.0){
			EMISSION=vec3(.89,1.08,1.14)*lens*strip_surface_energy;
		}
	}
}


