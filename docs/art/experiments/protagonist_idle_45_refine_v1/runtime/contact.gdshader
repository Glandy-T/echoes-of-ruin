shader_type spatial;
render_mode unshaded, shadows_disabled, depth_draw_never, cull_disabled;

uniform vec2 left_xz;
uniform vec2 right_xz;
varying vec2 local_ground;

void vertex() {
    local_ground = VERTEX.xz;
}

float contact_patch(vec2 cell, vec2 centre) {
    vec2 delta = (cell - centre) / vec2(0.115, 0.085);
    return 1.0 - step(1.0, dot(delta, delta));
}

void fragment() {
    vec2 cell = (floor(local_ground * 37.0) + 0.5) / 37.0;
    ALBEDO = vec3(0.0);
    ALPHA = 0.74 * max(contact_patch(cell, left_xz), contact_patch(cell, right_xz));
}
