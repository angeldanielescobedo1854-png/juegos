shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
uniform sampler2D tex : repeat_disable;
uniform vec3 color : source_color = vec3(0.09, 0.115, 0.14);
uniform float densidad = 0.5;
varying float v_a;
void vertex() {
	float s = length(MODEL_MATRIX[0].xyz); vec3 o = MODEL_MATRIX[3].xyz;
	o.x += sin(TIME * 0.05 + o.z) * 2.5; o.z += cos(TIME * 0.04 + o.x * 0.3) * 1.5;
	vec3 d = o - CAMERA_POSITION_WORLD; float l = length(d.xz);
	v_a = smoothstep(2.5, 9.0, l) * smoothstep(46.0, 26.0, l);
	mat4 mv = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * s, INV_VIEW_MATRIX[1] * s * 0.42, INV_VIEW_MATRIX[2] * s, vec4(o, 1.0));
	MODELVIEW_MATRIX = mv;
}
void fragment() { ALBEDO = color; ALPHA = texture(tex, UV).a * densidad * v_a; }
