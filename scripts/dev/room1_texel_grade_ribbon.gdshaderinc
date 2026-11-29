// Four existing Room 1 ceiling strips, sampled at the receiver's texel centre.
void ribbon_sample(vec3 origin, vec3 normal, vec3 light_position, vec3 emitter_normal, inout float visible_weight, inout float weight_sum) {
	vec3 ray = light_position - origin;
	float distance_squared = max(dot(ray,ray), 0.01);
	vec3 direction = ray / sqrt(distance_squared);
	float weight = max(dot(normalize(normal), direction), 0.0) * abs(dot(emitter_normal, -direction)) / distance_squared;
	visible_weight += weight * capsule_visibility(origin + normalize(normal) * 0.004, light_position);
	weight_sum += weight;
}

float actor_visibility_at(vec3 origin, vec3 normal) {
	if (actor_shadow_enabled < 0.5 || distance(origin.xz, actor_feet.xz) > 6.0 || origin.y > actor_feet.y + 1.7) return 1.0;
	float visible_weight = 0.0; float weight_sum = 0.0;
	for (int i = 0; i < 16; i++) {
		float u = (float(i) + 0.5) / 16.0;
		float x = mix(0.205, 20.795, u); float z = mix(-0.205, -9.295, u);
		ribbon_sample(origin, normal, vec3(x,3.05,-0.205), vec3(0,0,-1), visible_weight, weight_sum);
		ribbon_sample(origin, normal, vec3(x,3.05,-9.295), vec3(0,0,1), visible_weight, weight_sum);
		float saved_visible = visible_weight; float saved_sum = weight_sum;
		ribbon_sample(origin, normal, vec3(0.205,3.05,z), vec3(1,0,0), visible_weight, weight_sum);
		ribbon_sample(origin, normal, vec3(20.795,3.05,z), vec3(-1,0,0), visible_weight, weight_sum);
		visible_weight = saved_visible + (visible_weight - saved_visible) * 0.441;
		weight_sum = saved_sum + (weight_sum - saved_sum) * 0.441;
	}
	if (weight_sum < 0.000001) return 1.0;
	return mix(0.18, 1.0, visible_weight / weight_sum);
}
