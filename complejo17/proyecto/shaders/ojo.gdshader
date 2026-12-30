shader_type canvas_item;
// Recorta la imagen de un ojo en un circulo exacto (el control siempre es cuadrado).
void fragment() {
	float r = length(UV - 0.5); float b = fwidth(r);
	COLOR = vec4(texture(TEXTURE, UV).rgb * (1.0 - smoothstep(0.497 - b, 0.497, r)), 1.0);
}
