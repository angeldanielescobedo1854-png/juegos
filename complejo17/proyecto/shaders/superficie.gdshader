shader_type spatial;
render_mode diffuse_lambert, specular_schlick_ggx;
//@CALIDAD
#include "res://shaders/luz.gdshaderinc"
uniform sampler2D luzmapa : filter_linear, repeat_disable;
uniform sampler2D base_c : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D base_n : filter_linear_mipmap, repeat_enable;
uniform sampler2D bajo_c : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D suciedad : filter_linear_mipmap, repeat_enable;
uniform float escala = 0.5;
uniform vec3 color_alto : source_color = vec3(0.8);
uniform vec3 color_bajo : source_color = vec3(0.4);
uniform float zocalo = 1.2; // 0 = sin zocalo
uniform float pelado = 0.3;
uniform float humedad = 0.4;
uniform float mugre = 0.5;
uniform float mojado = 0.0;
uniform float brillo = 0.0;
uniform float rug = 1.0;
uniform int modo = 0; // 0 pared, 1 suelo, 2 techo
varying flat vec3 v_cr; varying flat vec3 v_cg; varying flat vec3 v_ca;
varying flat vec3 v_off; varying flat vec3 v_esc; varying flat float v_alto;
varying vec3 v_pos;
void vertex() {
	int id = int(COLOR.r * 255.0 + 0.5);
	v_cr = texelFetch(estado, ivec2(id, 0), 0).rgb; v_cg = texelFetch(estado, ivec2(id, 1), 0).rgb; v_ca = texelFetch(estado, ivec2(id, 2), 0).rgb;
	vec4 o = texelFetch(estado, ivec2(id, 3), 0); v_off = o.xyz; v_alto = o.w; v_esc = texelFetch(estado, ivec2(id, 4), 0).xyz;
	v_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	vec2 uv = UV * escala;
	vec3 c = texture(base_c, uv).rgb;
	vec4 g1 = texture(suciedad, UV * 0.137 + v_off.xz * 3.7);
	vec4 g2 = texture(suciedad, UV * 0.53);
	vec3 nm = vec3(0.5, 0.5, 0.8);
#if CALIDAD > 0
	nm = texture(base_n, uv).rgb;
#endif
	float r = nm.z * rug;
	float alto = -UV.y;
	if (modo == 0) {
		vec3 pint = color_alto;
		if (zocalo > 0.0) {
			float b = smoothstep(zocalo + 0.004, zocalo - 0.004, alto + (g2.a - 0.5) * 0.006);
			pint = mix(color_alto, color_bajo, b);
			pint *= 1.0 - 0.62 * smoothstep(0.028, 0.022, abs(alto - zocalo));
			r = mix(r, r * 0.62, b);
		}
		c *= pint;
		// pintura desprendida: mas cerca del suelo y en las zonas humedas
		float um = 1.02 - pelado * (0.55 + 0.35 * smoothstep(1.0, 0.0, alto) + 0.45 * smoothstep(0.55, 0.9, g1.g));
		float m = g1.b * 0.72 + g2.b * 0.28;
		float roto = smoothstep(um, um + 0.012, m);
		float borde = smoothstep(um - 0.03, um, m) * (1.0 - roto);
		vec3 bajo = texture(bajo_c, UV * 0.42).rgb;
		c = mix(c * (1.0 + borde * 0.22), bajo * 0.72, roto);
		c *= 1.0 - 0.45 * smoothstep(um + 0.035, um, m) * roto;
		r = mix(r, 0.95, roto);
		// humedad que baja del techo y zocalo sucio
		float hum = smoothstep(1.0 - humedad * 0.75, 1.0, g1.g * 0.8 + g2.g * 0.2) * smoothstep(0.2, 2.6, alto);
		c *= mix(vec3(1.0), vec3(0.50, 0.43, 0.32), hum * 0.85);
		c *= 1.0 - mugre * 0.55 * smoothstep(0.34, 0.0, alto) * (0.5 + 0.5 * g2.r);
		c *= 1.0 - mugre * 0.35 * g1.r * g2.a;
	} else if (modo == 1) {
		c *= color_alto;
		c *= 1.0 - mugre * (0.62 * smoothstep(0.35, 0.95, g1.r) + 0.25 * g2.r * g2.a);
		r = clamp(r + 0.25 * g1.r * mugre, 0.05, 1.0);
	} else {
		c *= color_alto;
		float hum = smoothstep(1.0 - humedad * 0.5, 1.0, g1.r * 0.75 + g2.b * 0.25);
		float an = smoothstep(0.0, 0.25, hum) * smoothstep(0.62, 0.3, hum);
		c *= mix(vec3(1.0), vec3(0.56, 0.45, 0.30), clamp(hum * 0.55 + an * 0.5, 0.0, 1.0));
		float um = 1.0 - pelado * 0.5; float roto = smoothstep(um, um + 0.015, g1.b * 0.75 + g2.b * 0.25);
		c = mix(c, texture(bajo_c, UV * 0.42).rgb * 0.6, roto);
	}
	float agua = 0.0;
	if (mojado > 0.0) {
		float w = g1.b * 0.7 + g1.r * 0.3;
		agua = smoothstep(1.0 - mojado, 1.04 - mojado, w);
		c *= mix(1.0, 0.42, smoothstep(0.94 - mojado, 1.02 - mojado, w));
		r = mix(r, 0.04, agua);
	}
	vec3 lm = decodifica(texture(luzmapa, UV2).rgb);
	vec3 luz = v_cr * lm.r + v_cg * lm.g + v_ca * lm.b;
	luz *= 1.0 + ((nm.y - 0.5) * 1.5 + (nm.x - 0.5) * 0.6) * (1.0 - agua) * (modo == 1 ? 0.6 : 1.0);
	vec3 em = c * luz;
#if CALIDAD > 0
	if (modo == 1 && (brillo > 0.0 || mojado > 0.0)) {
		// reflejo economico: el rayo reflejado busca la luz horneada junto al techo
		vec3 V = normalize(v_pos - CAMERA_POSITION_WORLD);
		vec3 N = normalize(vec3((nm.x - 0.5) * 0.22 * (1.0 - agua * 0.8), 1.0, (nm.y - 0.5) * 0.22 * (1.0 - agua * 0.8)));
		vec3 R = reflect(V, N);
		float t = (v_alto - 0.25 - v_pos.y) / max(R.y, 0.03);
		vec3 h = v_pos + R * min(t, 14.0);
		vec3 rl = decodifica(texture(volumen, h * v_esc + v_off).rgb);
		float fr = 0.04 + 0.96 * pow(1.0 - clamp(-dot(V, N), 0.0, 1.0), 5.0);
		float gl = mix(brillo * (1.0 - 0.75 * g1.r) * (1.0 - r * 0.5), 1.0, agua);
		em += (v_cr * rl.r + v_cg * rl.g + v_ca * rl.b) * fr * gl * 1.6;
	}
	NORMAL_MAP = vec3(nm.xy, 1.0);
	NORMAL_MAP_DEPTH = mix(1.0, 0.1, agua);
	SPECULAR = 0.4;
#else
	SPECULAR = 0.2;
#endif
	ALBEDO = c; ROUGHNESS = clamp(r, 0.06, 1.0); EMISSION = em;
}
