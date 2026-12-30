shader_type canvas_item;
render_mode unshaded, blend_premul_alpha;
// Menus, notas y bolsa en el modo VR: una pantalla plana que flota delante, vista por la lente de cada ojo.
uniform sampler2D menu : filter_linear, repeat_disable;
uniform vec2 medida = vec2(1000.0, 900.0);
uniform vec2 centro = vec2(610.0, 450.0);
uniform float unidad = 450.0;
uniform float foco = 0.8;
uniform vec2 k = vec2(0.441, 0.156);
uniform vec3 c = vec3(0.0, 0.0, -1.6); // centro de la pantalla visto desde el ojo
uniform vec3 x = vec3(1.0, 0.0, 0.0);  // de su centro a su borde derecho
uniform vec3 y = vec3(0.0, 0.75, 0.0); // y al de arriba
uniform float tapa = 0.7;              // cuanto oscurece lo de detras
void fragment() {
	vec2 p = (UV * medida - centro) / unidad * foco; float r = dot(p, p);
	vec2 t = p * (1.0 + r * (k.x + k.y * r));
	vec3 d = vec3(t.x, -t.y, -1.0); vec3 n = cross(x, y); float e = dot(d, n); float s = dot(c, n) / (abs(e) < 0.0001 ? 0.0001 : e);
	vec3 v = d * s - c; vec2 q = vec2(dot(v, x) / dot(x, x), -dot(v, y) / dot(y, y)) * 0.5 + 0.5;
	vec4 m = textureLod(menu, q, 0.0);
	if (s <= 0.0 || q.x < 0.0 || q.y < 0.0 || q.x > 1.0 || q.y > 1.0) m = vec4(0.0);
	COLOR = vec4(m.rgb, 1.0 - (1.0 - m.a) * (1.0 - tapa)); // el menu llega con el color ya multiplicado por su opacidad
}
