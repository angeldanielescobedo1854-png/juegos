shader_type canvas_item;
// Pantalla -> lente: deforma la imagen de un ojo en barril para que la lente del visor la enderece.
uniform vec2 medida = vec2(1000.0, 900.0); // tamano del control
uniform vec2 centro = vec2(610.0, 450.0);  // donde queda el centro de la lente
uniform float unidad = 450.0;              // pixeles que equivalen a "foco" en tangente
uniform float foco = 0.8;
uniform vec2 k = vec2(0.441, 0.156);
uniform vec3 borde = vec3(1.9, 0.87, 1.08); // tangentes: izquierda, derecha, alto
void fragment() {
	vec2 p = (UV * medida - centro) / unidad * foco; float r = dot(p, p);
	vec2 t = p * (1.0 + r * (k.x + k.y * r));
	vec2 q = vec2((t.x + borde.x) / (borde.x + borde.y), t.y / (2.0 * borde.z) + 0.5);
	vec2 m = min(q, 1.0 - q) / max(fwidth(q), vec2(0.00001));
	COLOR = vec4(texture(TEXTURE, q).rgb * clamp(min(m.x, m.y), 0.0, 1.0), 1.0);
}
