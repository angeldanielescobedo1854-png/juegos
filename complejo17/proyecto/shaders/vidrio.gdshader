shader_type spatial;
render_mode cull_disabled, depth_draw_never, specular_schlick_ggx, shadows_disabled;
#include "res://shaders/luz.gdshaderinc"
uniform sampler2D tex : source_color, filter_linear_mipmap;
uniform float opaco = 1.0;
uniform float espejo = 0.0;
varying flat vec3 v_cr; varying flat vec3 v_cg; varying vec3 v_uvw; varying flat vec3 v_ca;
void vertex() {
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 ca = CAMERA_POSITION_WORLD - p; vec3 n = normalize(MODEL_MATRIX[2].xyz);
	int id = sala_en(p + n * 0.3 * sign(dot(ca, n)));
	v_cr = texelFetch(estado, ivec2(id, 0), 0).rgb; v_cg = texelFetch(estado, ivec2(id, 1), 0).rgb; v_ca = texelFetch(estado, ivec2(id, 2), 0).rgb;
	v_uvw = p * texelFetch(estado, ivec2(id, 4), 0).xyz + texelFetch(estado, ivec2(id, 3), 0).xyz;
}
void fragment() {
	vec4 t = texture(tex, UV);
	vec3 l = decodifica(texture(volumen, v_uvw).rgb);
	vec3 luz = v_cr * l.r + v_cg * l.g + v_ca * l.b;
	float fr = pow(1.0 - abs(dot(NORMAL, VIEW)), 3.0);
	ALBEDO = t.rgb * 0.5; ROUGHNESS = 0.12; SPECULAR = 0.6;
	EMISSION = t.rgb * luz * (0.7 + espejo) + vec3(0.012, 0.016, 0.02) * fr;
	ALPHA = clamp(t.a * opaco + fr * 0.3 + espejo, 0.0, 1.0);
}
