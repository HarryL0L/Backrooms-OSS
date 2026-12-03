// Arcing at a junction box: sparks thrown out of the open box (thin
// streaks on ballistic paths, white-hot cooling to orange, gone where they
// hit the water) and the arc's glare (a soft disc facing you). One mesh
// each (see FloodedLevel._spark_mesh): UV.x a spark's seed, UV.y 0 at its
// head, 1 at its tail; the glare quad has UV.x < 0. `burst` (instance
// uniform, 0..1): how hard it's arcing right now. Additive, unshaded,
// L.U.C.I.D. engine units (the arc is far brighter than anything here).
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;

uniform float water_y = 0.0;
uniform float now = 0.0;
instance uniform float burst = 0.0;
uniform float gain = 1.0;             // the body cam's exposure (as flooded_lit)

varying float v_a;
varying vec3 v_col;
varying vec2 v_q;

float h1(float x) {
	return fract(sin(x * 127.1) * 43758.5453);
}

void vertex() {
	v_a = 0.0;
	v_col = vec3(0.0);
	v_q = vec2(0.0);
	vec3 cam_r = normalize(INV_VIEW_MATRIX[0].xyz);
	vec3 cam_u = normalize(INV_VIEW_MATRIX[1].xyz);
	if (UV.x < 0.0) {
		// the glare: a quad facing the camera at the box's mouth
		vec3 c = (MODEL_MATRIX * vec4(0.0, 0.0, 0.12, 1.0)).xyz;
		vec2 q = VERTEX.xy;                    // (-1..1 corners)
		float s = 0.35 + 0.25 * burst;
		vec3 w = c + (cam_r * q.x + cam_u * q.y) * s;
		VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz;
		v_q = q;
		v_a = burst;
		v_col = vec3(0.75, 0.85, 1.0);
	} else {
		float seed = UV.x;
		float rate = 1.6 + h1(seed) * 1.4;
		float ph = now * rate + h1(seed * 3.1);
		float cyc = floor(ph);
		float t = fract(ph) * 0.9;
		float live = step(h1(seed * 7.7 + cyc * 1.37), burst * 0.9);
		// thrown out of the box (+z local), up and to the sides, then falling
		vec3 v0 = vec3((h1(seed + cyc) - 0.5) * 2.2, 0.6 + h1(seed * 5.3 + cyc) * 1.8, 0.8 + h1(seed * 9.1 + cyc) * 1.6);
		float tt = t - UV.y * 0.035;
		vec3 lp = vec3(0.0, 0.0, 0.1) + v0 * tt + vec3(0.0, -4.9, 0.0) * tt * tt;
		vec3 w = (MODEL_MATRIX * vec4(lp, 1.0)).xyz;
		vec3 dir = normalize((MODEL_MATRIX * vec4(v0 + vec3(0.0, -9.8, 0.0) * tt, 0.0)).xyz);
		vec3 side = normalize(cross(dir, normalize(CAMERA_POSITION_WORLD - w)));
		w += side * (VERTEX.x * 0.004);
		VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz;
		float cool = clamp(t / 0.6, 0.0, 1.0);
		v_col = mix(vec3(1.0, 0.95, 0.85), vec3(1.0, 0.45, 0.12), cool);
		v_a = live * (1.0 - cool * 0.7) * (1.0 - UV.y) * step(water_y, w.y);
	}
}

void fragment() {
	float a = v_a;
	if (UV.x < 0.0) {
		float r = length(v_q);
		a *= exp(-r * r * 5.0) * 60.0 + exp(-r * r * 40.0) * 400.0;
	} else {
		a *= 180.0;
	}
	ALBEDO = v_col * a * gain;
}
