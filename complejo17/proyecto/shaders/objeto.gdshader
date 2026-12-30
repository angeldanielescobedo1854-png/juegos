shader_type spatial;
render_mode diffuse_lambert, specular_schlick_ggx/*@MODOS*/;
//@CALIDAD
#include "res://shaders/luz.gdshaderinc"
uniform sampler2D tex_c : source_color, filter_linear_mipmap, repeat_enable, hint_default_white;
uniform sampler2D tex_n : filter_linear_mipmap, repeat_enable;
uniform bool con_n = false;
uniform vec4 tinte : source_color = vec4(1.0);
uniform float rug = 1.0;
uniform float metal = 0.0;
uniform float uvesc = 1.0;
uniform float absorbe = 1.0;
uniform float opacidad = 1.0;
uniform vec3 emite = vec3(0.0);
varying flat vec3 v_cr; varying flat vec3 v_cg; varying flat vec3 v_ca;
varying vec3 v_uvw; varying flat vec3 v_esc; varying vec3 v_nw;
void vertex() {
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_nw = normalize(mat3(MODEL_MATRIX) * NORMAL);
#ifdef POR_NORMAL
	int id = sala_en(p + v_nw * 0.2);
#else
	int id = sala_en(MODEL_MATRIX[3].xyz + vec3(0.0, 0.05, 0.0));
#endif
	v_cr = texelFetch(estado, ivec2(id, 0), 0).rgb; v_cg = texelFetch(estado, ivec2(id, 1), 0).rgb; v_ca = texelFetch(estado, ivec2(id, 2), 0).rgb;
	v_esc = texelFetch(estado, ivec2(id, 4), 0).xyz;
	v_uvw = p * v_esc + texelFetch(estado, ivec2(id, 3), 0).xyz;
#ifdef VIENTO
	VERTEX.x += sin(TIME * 0.9 + p.x * 0.7 + p.z) * 0.05 * UV2.x; VERTEX.z += cos(TIME * 0.7 + p.z * 0.6) * 0.04 * UV2.x;
#endif
}
void fragment() {
	vec4 t = texture(tex_c, UV * uvesc) * tinte;
#ifdef RECORTE
	if (t.a < 0.45) discard;
#endif
	vec3 nw = normalize(v_nw);
#ifdef CARAS
	if (!FRONT_FACING) nw = -nw;
#endif
	float r = rug, det = 1.0;
#if CALIDAD > 0
	if (con_n) {
		vec3 nm = texture(tex_n, UV * uvesc).rgb; r *= nm.z;
		NORMAL_MAP = vec3(nm.xy, 1.0);
		det += (nm.y - 0.5) * 1.1 + (nm.x - 0.5) * 0.5;
	}
#endif
	vec3 l = decodifica(texture(volumen, v_uvw + nw * 0.38 * v_esc).rgb);
	vec3 luz = (v_cr * l.r + v_cg * l.g + v_ca * l.b) * det * (0.82 + 0.26 * nw.y);
	ALBEDO = t.rgb * absorbe; METALLIC = metal * 0.6; ROUGHNESS = clamp(r, 0.08, 1.0); SPECULAR = 0.35 * absorbe;
	EMISSION = t.rgb * luz * absorbe + emite;
#ifdef MEZCLA
	ALPHA = t.a * opacidad;
#endif
}
