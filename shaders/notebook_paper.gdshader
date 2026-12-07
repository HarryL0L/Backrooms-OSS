// A torn notebook page for the UI (PageView) and the worn index cards of
// the Found Levels page (FoundLevelsMenu): off-white paper with fibre and
// mottling, faded rules and a margin (ruled = 1), the top edge torn from
// the binding (torn = 1), damp stains and grime towards the edges, a crease.
// Drawn on a ColorRect (UV 0..1 over it); `aspect` = width / height.
shader_type canvas_item;

uniform vec4 paper : source_color = vec4(0.86, 0.84, 0.76, 1.0);
uniform vec4 rule : source_color = vec4(0.5, 0.58, 0.72, 1.0);
uniform vec4 margin_col : source_color = vec4(0.78, 0.42, 0.40, 1.0);
uniform float ruled = 1.0;
uniform float torn = 1.0;
uniform float aspect = 0.75;
// Rule spacing as a share of the height, and where the first rule is.
uniform float rule_step = 0.047;
uniform float rule_top = 0.12;
uniform float margin_x = 0.1;
uniform float wear = 1.0;
uniform float seed = 0.0;
// > 0: draw only the sheet's shadow (its torn shape, black at this alpha).
uniform float shadow = 0.0;

float h21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21) + seed * 0.013);
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = h21(i);
	float b = h21(i + vec2(1.0, 0.0));
	float c = h21(i + vec2(0.0, 1.0));
	float d = h21(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p) {
	float s = 0.0;
	float a = 0.5;
	for (int i = 0; i < 4; i++) {
		s += vnoise(p) * a;
		p *= 2.03;
		a *= 0.5;
	}
	return s;
}

void fragment() {
	vec2 uv = UV;
	vec2 q = vec2(uv.x * aspect, uv.y);
	vec3 c = paper.rgb;
	// fibre and mottling
	c *= 0.94 + 0.08 * fbm(q * 9.0) + 0.03 * (h21(floor(q * 420.0)) - 0.5);
	// damp stains: a faint tide line or two, mostly towards the edges
	float st = fbm(q * 1.6 + 3.1);
	float ring = smoothstep(0.6, 0.615, st) * (1.0 - smoothstep(0.615, 0.65, st));
	float edge_bias = 0.5 + 0.5 * smoothstep(0.15, 0.5, distance(uv, vec2(0.5)));
	c *= 1.0 - wear * edge_bias * (0.025 * smoothstep(0.58, 0.78, st) + 0.035 * ring);
	// grime towards the edges
	float e = min(min(uv.x * aspect, (1.0 - uv.x) * aspect), min(uv.y, 1.0 - uv.y));
	c *= 1.0 - wear * 0.22 * (1.0 - smoothstep(0.0, 0.06, e)) * (0.6 + 0.4 * fbm(q * 14.0));
	// a crease across, a third of the way down
	float cr = abs(uv.y - 0.36 - 0.01 * sin(uv.x * 7.0));
	c *= 1.0 - wear * 0.05 * (1.0 - smoothstep(0.0, 0.004, cr)) + wear * 0.025 * (1.0 - smoothstep(0.004, 0.012, cr)) * step(uv.y, 0.36);
	if (ruled > 0.5) {
		float y = (uv.y - rule_top) / rule_step;
		float px = rule_step * 0.06;
		float d = abs(fract(y + 0.5) - 0.5) * rule_step;
		float line = (1.0 - smoothstep(0.0, max(fwidth(uv.y) * 0.9, px * 0.3), d)) * step(rule_top - rule_step * 0.5, uv.y);
		c = mix(c, rule.rgb, line * 0.42 * (0.75 + 0.25 * vnoise(vec2(uv.x * 40.0, y))));
		float mx = abs(uv.x - margin_x);
		c = mix(c, margin_col.rgb, (1.0 - smoothstep(0.0, max(fwidth(uv.x) * 1.2, 0.0012), mx)) * 0.45);
	}
	float a = 1.0;
	if (torn > 0.5) {
		// the top edge, torn out of the binding: ragged, a few deeper bites
		float t = 0.012 + 0.02 * fbm(vec2(uv.x * 26.0, 1.0)) + 0.012 * step(0.8, vnoise(vec2(uv.x * 9.0, 4.0)));
		a = smoothstep(t, t + fwidth(uv.y) * 1.5, uv.y);
		c *= 1.0 - 0.18 * (1.0 - smoothstep(t, t + 0.01, uv.y));
	}
	COLOR = mix(vec4(c, a * COLOR.a), vec4(0.0, 0.0, 0.0, a * shadow), step(0.0001, shadow));
}
