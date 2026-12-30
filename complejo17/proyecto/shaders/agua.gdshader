shader_type spatial;
render_mode depth_draw_never, specular_schlick_ggx;
//@CALIDAD
#include "res://shaders/luz.gdshaderinc"
uniform sampler2D ruido : filter_linear_mipmap, repeat_enable;
uniform float turbio = 0.72;
uniform bool charco = false;
varying flat vec3 v_cr; varying flat vec3 v_cg; varying flat vec3 v_ca; varying flat vec4 v_off; varying flat vec3 v_esc; varying vec3 v_pos;
void vertex() {
	v_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; int id = sala_en(MODEL_MATRIX[3].xyz + vec3(0.0, 0.05, 0.0));
	v_cr = texelFetch(estado, ivec2(id, 0), 0).rgb; v_cg = texelFetch(estado, ivec2(id, 1), 0).rgb; v_ca = texelFetch(estado, ivec2(id, 2), 0).rgb;
	v_off = texelFetch(estado, ivec2(id, 3), 0); v_esc = texelFetch(estado, ivec2(id, 4), 0).xyz;
}
void fragment() {
	vec4 a = texture(ruido, v_pos.xz * 0.21 + TIME * 0.006); vec4 b = texture(ruido, v_pos.zx * 0.17 - TIME * 0.008);
	vec2 d = vec2(a.r - b.r, a.b - b.g) * (charco ? 0.03 : 0.10);
	vec3 V = normalize(v_pos - CAMERA_POSITION_WORLD); vec3 N = normalize(vec3(d.x, 1.0, d.y)); vec3 R = reflect(V, N);
	vec3 h = v_pos + R * min((v_off.w - 0.25 - v_pos.y) / max(R.y, 0.03), 14.0);
	vec3 rl = decodifica(texture(volumen, h * v_esc + v_off.xyz).rgb);
	float fr = 0.05 + 0.95 * pow(1.0 - clamp(-dot(V, N), 0.0, 1.0), 4.0);
	vec3 e = (v_cr * rl.r + v_cg * rl.g + v_ca * rl.b);
	float al = turbio;
	if (charco) { float q = length(UV - 0.5) * 2.0; float w = texture(ruido, UV * 0.7 + v_pos.xz * 0.05).b; al = smoothstep(0.98, 0.86, q + w * 0.42) * 0.62; }
	ALBEDO = vec3(0.012, 0.014, 0.011); ROUGHNESS = 0.05; SPECULAR = 0.6;
	NORMAL = normalize((VIEW_MATRIX * vec4(N, 0.0)).xyz);
	EMISSION = e * fr * 1.5 + e * vec3(0.012, 0.016, 0.012); ALPHA = al;
}
