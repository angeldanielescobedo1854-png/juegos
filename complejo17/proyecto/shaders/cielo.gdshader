shader_type sky;
uniform vec3 niebla : source_color = vec3(0.045, 0.058, 0.072);
uniform sampler2D ruido : filter_linear_mipmap, repeat_enable;
void sky() {
	float h = EYEDIR.y; vec2 p = EYEDIR.xz / max(h + 0.12, 0.05);
	float n = texture(ruido, p * 0.05 + TIME * 0.0006).r * 0.6 + texture(ruido, p * 0.13 - TIME * 0.0009).r * 0.4;
	vec3 c = mix(niebla, vec3(0.022, 0.030, 0.044), smoothstep(0.02, 0.55, h));
	float l = max(dot(EYEDIR, normalize(vec3(-0.45, 0.55, 0.62))), 0.0);
	c += vec3(0.20, 0.25, 0.30) * (pow(l, 14.0) * 0.45 + pow(l, 90.0) * 0.5) * smoothstep(0.75, 0.25, n);
	c *= 0.75 + 0.5 * (1.0 - n) * smoothstep(0.0, 0.3, h);
	COLOR = c;
}
