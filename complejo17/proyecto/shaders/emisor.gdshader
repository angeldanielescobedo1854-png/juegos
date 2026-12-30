shader_type spatial;
render_mode unshaded;
#include "res://shaders/luz.gdshaderinc"
uniform int grupo = 0;
uniform float fuerza = 2.2;
uniform sampler2D tex : source_color, hint_default_white;
varying flat vec3 v_c;
void vertex() {
	int id = sala_en(MODEL_MATRIX[3].xyz);
	v_c = texelFetch(estado, ivec2(id, grupo), 0).rgb;
}
void fragment() {
	vec3 t = texture(tex, UV).rgb;
	float n = max(v_c.r, max(v_c.g, v_c.b));
	ALBEDO = t * (v_c * fuerza + vec3(0.025, 0.027, 0.026) * (1.0 - clamp(n, 0.0, 1.0)));
}
