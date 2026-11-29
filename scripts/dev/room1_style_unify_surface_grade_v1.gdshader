shader_type spatial;
#include "res://scripts/dev/room1_texel_grade_perceptual.gdshaderinc"

// Dedicated B/C review shader. It retains r19's material, bake-pose, lamp and
// capsule paths; only the selected wall/floor sample rectangles are quantized.
uniform sampler2D color_map : source_color, filter_nearest, repeat_disable;
uniform sampler2D emission_map : source_color, filter_nearest, repeat_disable;
uniform sampler2D strip_irradiance : filter_linear, repeat_disable;
uniform sampler2D strip_irradiance_open : filter_linear, repeat_disable;
uniform float room_pose_blend = 1.0;
uniform sampler2D wall_structure_map : source_color, filter_nearest, repeat_disable;
uniform sampler2D floor_structure_map : source_color, filter_nearest, repeat_disable;
uniform sampler2D full_wall_left_map : source_color, filter_nearest, repeat_disable;
uniform sampler2D full_wall_right_map : source_color, filter_nearest, repeat_disable;
uniform sampler2D full_wall_front_map : source_color, filter_nearest, repeat_disable;
uniform sampler2D full_wall_rear_map : source_color, filter_nearest, repeat_disable;
uniform sampler2D full_floor_aged_map : source_color, filter_nearest, repeat_disable;
uniform sampler2D full_floor_leaks_map : source_color, filter_nearest, repeat_disable;
uniform vec4 base_color : source_color = vec4(1.0);
uniform float has_emission_map = 0.0;
uniform float uniform_strip_emission = 0.0;
uniform float diffuser_radiance_scale = 1.0;
uniform float strip_surface_energy = 0.7;
uniform float baked_energy = 1.2;
uniform vec3 actor_feet = vec3(10.5, 0.0, -4.75);
uniform float actor_shadow_enabled = 1.0;
uniform vec3 capsule_a;
uniform vec3 capsule_b;
uniform int structure_kind = 0;
uniform float structure_enabled = 0.0;
uniform float base_color_preview = 0.0;
uniform int full_surface_mode = 0;
uniform int full_surface_kind = 0;
uniform int grade_steps = 5;
varying vec3 world_position;
varying vec3 world_normal;

void vertex() {
	world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

float capsule_visibility(vec3 origin, vec3 destination) {
	vec3 d1 = destination - origin;
	vec3 d2 = capsule_b - capsule_a;
	vec3 r = origin - capsule_a;
	float aa = dot(d1,d1); float ee = dot(d2,d2); float ff = dot(d2,r);
	float cc = dot(d1,r); float bb = dot(d1,d2);
	float denominator = max(aa * ee - bb * bb, 0.000001);
	float s = clamp((bb * ff - cc * ee) / denominator, 0.0, 1.0);
	float t = (bb * s + ff) / ee;
	if (t < 0.0) { t = 0.0; s = clamp(-cc / aa, 0.0, 1.0); }
	else if (t > 1.0) { t = 1.0; s = clamp((bb - cc) / aa, 0.0, 1.0); }
	return smoothstep(0.19, 0.25, length(origin + d1 * s - capsule_a - d2 * t));
}

#include "res://scripts/dev/room1_texel_grade_ribbon.gdshaderinc"

// v1 embeds a nearest-neighbour copy of each 55 px/m source in an
// 80 px/m atlas. Reproduce Godot Image.resize's exact integer lookup so
// a 1- or 2-atlas-texel colour run always shares a single light sample.
vec2 authored_cell_centre(vec2 local_metres, vec2 native_size) {
	vec2 atlas_size = vec2(256.0, native_size.y > 176.0 ? 272.0 : 256.0);
	vec2 atlas_index = clamp(floor(local_metres * 80.0), vec2(0.0), atlas_size - 1.0);
	vec2 native_index = floor((atlas_index + 0.5) * native_size / atlas_size);
	return (native_index + 0.5) / 55.0;
}

bool graded_receiver() {
	bool rear_wall = full_surface_kind == 5 && world_position.x >= 5.5875 && world_position.x < 8.7875
			&& world_position.z < -9.28 && world_position.y >= 0.0 && world_position.y <= 3.4;
	bool floor_patch = full_surface_kind == 1 && world_normal.y > 0.9
			&& world_position.x >= 7.175 && world_position.x < 10.375
			&& world_position.z >= -6.35 && world_position.z < -3.15;
	return rear_wall || floor_patch;
}

vec3 snapped_world() {
	if (full_surface_kind == 1) {
		vec2 origin = vec2(7.175, -6.35);
		vec2 centre = origin + authored_cell_centre(world_position.xz - origin, vec2(176.0));
		return vec3(centre.x, world_position.y, centre.y);
	}
	vec2 local = vec2(world_position.x - 5.5875, 3.4 - world_position.y);
	vec2 centre = authored_cell_centre(local, vec2(176.0, 187.0));
	return vec3(5.5875 + centre.x, 3.4 - centre.y, world_position.z);
}

vec2 snapped_uv2(vec3 snapped, vec2 current_uv2) {
	vec2 delta = world_normal.y > 0.9 ? snapped.xz - world_position.xz : snapped.xy - world_position.xy;
	vec2 basis_u = vec2(dFdx(world_position.x), dFdy(world_position.x));
	vec2 basis_v = world_normal.y > 0.9 ? vec2(dFdx(world_position.z), dFdy(world_position.z)) : vec2(dFdx(world_position.y), dFdy(world_position.y));
	float det = basis_u.x * basis_v.y - basis_u.y * basis_v.x;
	if (abs(det) < 0.000001) return current_uv2;
	vec2 coeff = vec2((delta.x * basis_v.y - delta.y * basis_u.y) / det, (basis_u.x * delta.y - basis_v.x * delta.x) / det);
	return current_uv2 + coeff.x * dFdx(current_uv2) + coeff.y * dFdy(current_uv2);
}

void fragment() {
	vec3 color = texture(color_map, UV).rgb * base_color.rgb;
	if (structure_enabled > 0.5) {
		vec2 patch_uv = vec2(-2.0);
		if (structure_kind == 1 && world_normal.y > 0.9) patch_uv = (world_position.xz - vec2(0.2,-6.4)) / vec2(3.2);
		else if (structure_kind == 2 && world_normal.x > 0.9) patch_uv = vec2((-world_position.z-3.2)/3.2,1.0-world_position.y/3.4);
		if (all(greaterThanEqual(patch_uv,vec2(0))) && all(lessThanEqual(patch_uv,vec2(1)))) {
			float edge = structure_kind == 1 ? smoothstep(0.0,0.06,min(min(patch_uv.x,patch_uv.y),min(1.0-patch_uv.x,1.0-patch_uv.y))) : smoothstep(0.0,0.015,min(patch_uv.x,1.0-patch_uv.x));
			if (structure_kind == 1) color = mix(color, texture(floor_structure_map,patch_uv).rgb * base_color.rgb, edge);
			else color = mix(color, texture(wall_structure_map,patch_uv).rgb * base_color.rgb, edge);
		}
	}
	if (full_surface_mode >= 1 && full_surface_kind >= 2) {
		float v = 1.0 - world_position.y / 3.4; vec2 wall_uv = full_surface_kind <= 3 ? vec2((-world_position.z-0.2)/9.1,v) : vec2((world_position.x-0.2)/20.6,v);
		if (all(greaterThanEqual(wall_uv,vec2(0))) && all(lessThanEqual(wall_uv,vec2(1)))) {
			if (full_surface_kind == 2) color = texture(full_wall_left_map,wall_uv).rgb * base_color.rgb;
			else if (full_surface_kind == 3) color = texture(full_wall_right_map,wall_uv).rgb * base_color.rgb;
			else if (full_surface_kind == 4) color = texture(full_wall_front_map,wall_uv).rgb * base_color.rgb;
			else color = texture(full_wall_rear_map,wall_uv).rgb * base_color.rgb;
		}
	}
	if (full_surface_mode >= 2 && full_surface_kind == 1 && world_normal.y > 0.9) {
		vec2 floor_uv = vec2((world_position.x-0.2)/20.6,(world_position.z+9.3)/9.1);
		if (all(greaterThanEqual(floor_uv,vec2(0))) && all(lessThanEqual(floor_uv,vec2(1)))) color = (full_surface_mode >= 3 ? texture(full_floor_leaks_map,floor_uv) : texture(full_floor_aged_map,floor_uv)).rgb * base_color.rgb;
	}
	if (base_color_preview > 0.5) { ALBEDO=vec3(0); EMISSION=color; ROUGHNESS=1.0; SPECULAR=0.0; }
	else {
		ALBEDO=color; ROUGHNESS=0.95; SPECULAR=0.08;
		bool grade = graded_receiver(); vec3 origin = grade ? snapped_world() : world_position;
		vec2 light_uv = grade ? snapped_uv2(origin, UV2) : UV2;
		vec3 baked = mix(texture(strip_irradiance,light_uv).rgb,texture(strip_irradiance_open,light_uv).rgb,room_pose_blend) * baked_energy * actor_visibility_at(origin,world_normal);
		EMISSION = color * (grade ? texel_grade_light(baked, color, grade_steps) : baked);
		vec3 diffuser=texture(emission_map,UV).rgb*has_emission_map;
		float diffuser_mask=uniform_strip_emission*step(0.00001,max(diffuser.r,max(diffuser.g,diffuser.b)));
		EMISSION *= 1.0-diffuser_mask;
		vec3 lamp_radiance=diffuser*strip_surface_energy*mix(1.0,diffuser_radiance_scale,uniform_strip_emission);
		if(full_surface_mode>=1 && full_surface_kind>=2){ vec3 clean_diffuser=vec3(0.60382734,0.72305513,0.77582222); vec3 pixel_ratio=clamp(color/clean_diffuser,vec3(0.35),vec3(1.15)); lamp_radiance*=pixel_ratio; lamp_radiance=lamp_radiance/(vec3(1.0)+lamp_radiance); }
		EMISSION+=lamp_radiance;
	}
}
