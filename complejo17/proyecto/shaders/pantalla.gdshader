shader_type spatial;
render_mode unshaded;
uniform sampler2D foto : source_color, hint_default_black;
uniform float mezcla = 0.0;
uniform vec3 tono : source_color = vec3(0.62, 0.78, 1.0);
uniform float fuerza = 1.0;
uniform float curva = 0.0;
float rnd(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
void fragment() {
	vec2 u = UV; float t = floor(TIME * 18.0);
	float sal = step(0.985, rnd(vec2(floor(u.y * 24.0), t))) * 0.06; u.x += sal;
	float n = rnd(floor(u * vec2(160.0, 120.0)) + fract(t * 0.137) * 91.0);
	vec3 f = texture(foto, u).rgb;
	vec3 c = mix(vec3(n * n * 0.55), f * (0.75 + 0.35 * n), mezcla);
	c *= 0.78 + 0.22 * sin(UV.y * 420.0); c += 0.10 * smoothstep(0.08, 0.0, abs(fract(UV.y - TIME * 0.11) - 0.5));
	vec2 q = UV * 2.0 - 1.0; c *= clamp(1.25 - dot(q * q, q * q) * 0.9, 0.0, 1.0);
	ALBEDO = c * tono * fuerza;
}
