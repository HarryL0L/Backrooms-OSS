shader_type spatial;
render_mode unshaded, cull_back, fog_disabled;
// Hand-held radar screen: range rings, a rotating sweep, and blips for the
// other players. blips[i] = (x, y in -1..1 with +y = ahead, alpha, at rim).
// On the device (assets/radar) the screen disc's UV*2-1 has length 1 at its
// edge (radar.gd SCREEN_R). There is no glass mesh (a transparent pass is
// dear on phones): its reflection of the room, a soft sheen and the bezel's
// shadow round the edge are faked here, the reflection scaled by the light
// where you stand (env_light / env_up as on the case, radar.gd).

uniform vec4 blips[4];
uniform float sweep = 0.0;
uniform float brightness = 1.0;
uniform vec3 env_light = vec3(0.0);
// L.U.C.I.D.: the probe cube's light from above (scaled by the exposure).
uniform vec3 env_up = vec3(0.0);
global uniform vec4 lucid_exposure;

varying vec3 v_wpos;

void vertex() {
	v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	p.y = -p.y;
	float r = length(p);
	vec3 green = vec3(0.25, 1.0, 0.45);
	vec3 col = vec3(0.012, 0.04, 0.02);
	if (r > 1.0) {
		// Bezel.
		col = vec3(0.03, 0.032, 0.035) * (1.0 - smoothstep(1.0, 1.08, r) * 0.4);
	} else {
		float w = fwidth(r) * 1.2;
		col += green * 0.22 * (1.0 - smoothstep(0.0, w + 0.006, abs(r - 0.333)));
		col += green * 0.22 * (1.0 - smoothstep(0.0, w + 0.006, abs(r - 0.667)));
		col += green * 0.35 * (1.0 - smoothstep(0.0, w + 0.008, abs(r - 0.985)));
		col += green * 0.12 * (1.0 - smoothstep(0.0, 0.008, min(abs(p.x), abs(p.y))));
		float a = atan(p.x, p.y);
		float behind = mod(sweep - a, 6.2831853);
		col += green * 0.42 * exp(-behind * 2.6);
		for (int i = 0; i < 4; i++) {
			vec4 b = blips[i];
			if (b.z > 0.0) {
				float d = length(p - b.xy);
				// Brighter just after the sweep passes over it.
				float hit = 0.55 + 0.45 * exp(-mod(sweep - atan(b.x, b.y), 6.2831853) * 1.5);
				col += vec3(1.0, 0.82, 0.25) * b.z * hit * (1.0 - smoothstep(0.045, 0.085, d));
			}
		}
		// You, in the middle.
		col += vec3(0.85) * (1.0 - smoothstep(0.025, 0.045, r));
		col *= 1.0 - 0.35 * r * r;
	}
	// The window's vignette: the bezel's lip shades the edge of the screen.
	col *= mix(0.45, 1.0, smoothstep(1.0, 0.86, r));
	col *= brightness;
	// The glass: the lit hall reflected, bright towards the ceiling, more at
	// grazing angles (Schlick), plus a soft diagonal sheen across the window
	// that drifts as you tilt it. Nothing of it in the dark.
	vec3 nw = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 vw = normalize(CAMERA_POSITION_WORLD - v_wpos);
	vec3 rw = reflect(-vw, nw);
	float f = 0.04 + 0.96 * pow(1.0 - max(dot(nw, vw), 0.0), 5.0);
	vec3 room = env_light + env_up * lucid_exposure.rgb;
	float sky = 0.25 + 0.75 * smoothstep(-0.2, 0.7, rw.y);
	float drift = dot(rw.xy, vec2(0.6, 0.8)) * 0.6;
	float band = exp(-pow((p.x * 0.7 + p.y * 0.7 - 0.35 + drift) / 0.22, 2.0));
	float edge = smoothstep(0.86, 1.0, r) * 0.6;
	vec3 glass = room * (f * sky * 1.6 + 0.05 * band * (1.0 - edge) + 0.02 * edge);
	ALBEDO = col + glass;
}
