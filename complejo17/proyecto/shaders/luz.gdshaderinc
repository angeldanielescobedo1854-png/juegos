// Luz horneada: r = luminarias, g = emergencia/luna, b = ambiente. El color y la
// intensidad de cada grupo viven en una textura de estado (una columna por sala).
uniform sampler2D estado : filter_nearest, repeat_disable;
uniform sampler2D ids : filter_nearest, repeat_disable;
uniform sampler3D volumen : filter_linear, repeat_disable;
const vec2 ID_ORG = vec2(-56.0, -36.0);
const float ID_ESC = 4.0;
const int ID_ANCHO = 432;
int sala_en(vec3 p) {
	ivec2 c = ivec2((p.xz - ID_ORG) * ID_ESC);
	c = clamp(c, ivec2(0), ivec2(ID_ANCHO - 1, 383));
	if (p.y < -0.6) c.x += ID_ANCHO;
	return int(texelFetch(ids, c, 0).r * 255.0 + 0.5);
}
vec3 decodifica(vec3 c) { return c * c * 4.0; }
