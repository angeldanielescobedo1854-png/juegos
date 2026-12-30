shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/luz.gdshaderinc"
uniform sampler2D ruido : filter_linear_mipmap, repeat_enable;
uniform int grupo = 0;
uniform float fuerza = 0.05;
varying flat vec3 v_c; varying vec3 v_p;
void vertex() { int id = sala_en(MODEL_MATRIX[3].xyz); v_c = texelFetch(estado, ivec2(id, grupo), 0).rgb; v_p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	float c = pow(abs(dot(normalize(NORMAL), VIEW)), 1.6);
	float n = texture(ruido, vec2(v_p.x + v_p.z, v_p.y) * 0.18 + vec2(TIME * 0.008, -TIME * 0.004)).r;
	ALBEDO = v_c * fuerza * c * (0.45 + 0.8 * n) * pow(1.0 - UV.y, 1.5) * smoothstep(0.0, 0.08, UV.y);
}
