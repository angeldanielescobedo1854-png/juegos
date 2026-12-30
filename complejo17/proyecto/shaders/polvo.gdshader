shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/luz.gdshaderinc"
// Motas en un cubo que se repite alrededor de la camara; solo brillan donde hay luz.
uniform vec3 foco_dir = vec3(0.0, 0.0, -1.0);
uniform float foco = 0.0;
varying vec3 v_col;
void vertex() {
	vec3 c = CAMERA_POSITION_WORLD; vec3 s = INSTANCE_CUSTOM.xyz * 6.0;
	s += vec3(sin(TIME * 0.11 + s.y * 3.0), -TIME * 0.035 + sin(TIME * 0.2 + s.x), cos(TIME * 0.13 + s.x * 2.0)) * 0.4;
	vec3 p = c + mod(s - c, 6.0) - 3.0; vec3 d = p - c; float l = length(d);
	int id = sala_en(c); vec3 uvw = p * texelFetch(estado, ivec2(id, 4), 0).xyz + texelFetch(estado, ivec2(id, 3), 0).xyz;
	vec3 v = decodifica(textureLod(volumen, uvw, 0.0).rgb);
	v_col = (texelFetch(estado, ivec2(id, 0), 0).rgb * v.r + texelFetch(estado, ivec2(id, 1), 0).rgb * v.g) * 0.20;
	v_col += vec3(1.0, 0.92, 0.78) * foco * smoothstep(0.90, 0.985, dot(d / l, foco_dir)) * 0.22 / (0.4 + l * l * 0.5);
	v_col *= smoothstep(0.25, 0.8, l) * smoothstep(3.0, 2.0, l) * (0.4 + INSTANCE_CUSTOM.w);
	float t = 0.0035 + 0.003 * INSTANCE_CUSTOM.w;
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * t, INV_VIEW_MATRIX[1] * t, INV_VIEW_MATRIX[2] * t, vec4(p, 1.0));
}
void fragment() { float r = length(UV - 0.5) * 2.0; ALBEDO = v_col * smoothstep(1.0, 0.2, r); }
