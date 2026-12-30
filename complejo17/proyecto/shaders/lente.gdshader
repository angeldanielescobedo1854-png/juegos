shader_type canvas_item;
// Grano, vineta y desenfoque de giro opcional en una sola pasada.
uniform sampler2D pantalla : hint_screen_texture, filter_linear, repeat_disable;
uniform sampler2D ruido : filter_nearest, repeat_enable;
uniform float grano = 0.05;
uniform float vineta = 0.5;
uniform vec2 giro = vec2(0.0);
uniform bool usa_pantalla = false;
uniform float negro = 0.0;
void fragment() {
	vec2 q = UV - 0.5; float v = smoothstep(0.30, 0.95, length(q * vec2(1.05, 1.0)) * 1.25) * vineta;
	float n = texture(ruido, FRAGCOORD.xy / 256.0 + vec2(fract(TIME * 7.13), fract(TIME * 5.37))).r - 0.5;
	if (usa_pantalla) {
		vec3 c = vec3(0.0); for (int i = 0; i < 6; i++) c += textureLod(pantalla, SCREEN_UV + giro * (float(i) / 5.0 - 0.5), 0.0).rgb;
		c /= 6.0; c += n * grano; COLOR = vec4(mix(c * (1.0 - v), vec3(0.0), negro), 1.0);
	} else {
		// sin leer la pantalla: oscurece con la vineta y anade el grano encima
		float g = abs(n) * grano * 1.6 * (1.0 - v); float o = 1.0 - (1.0 - v) * (1.0 - negro); float a = clamp(o + g * (1.0 - o), 0.0, 1.0);
		COLOR = vec4(vec3(step(0.0, n)) * g / max(a, 0.001), a);
	}
}
