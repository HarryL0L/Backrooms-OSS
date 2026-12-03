// The Flooded Basement's water: one opaque sheet over every room and
// corridor (it lets nothing through: cold, silted, black under the torch).
// What you see on it is what it reflects and what the torch finds in it:
//  - the lamps near you mirrored in it (`lamps`: up to eight, the level
//    picks the nearest burning ones every frame: position, luminance in
//    engine units; `lamp_rgb`, `lamp_r` their colour and size), broken up by
//    the ripples;
//  - the walls round you mirrored in it: the reflected ray is traced to the
//    walls and slab of the space you're in (a box, `refl_box`, `refl_ceil`,
//    box-projected as a cube map would be), and the light there worked out
//    (the torch's beam on them, the lamps' light `env_light`), so the torch's
//    spot on the wall shows in the water under it, broken by the ripples;
//  - the torch: its beam scattered back out of the silt (a dim brown disc)
//    and its hot spot mirrored where it would bounce back to you;
//  - ripples: a slow shiver everywhere, rings spreading from where things
//    move or drip (`rings`: x, z, start time on the level's clock `now`,
//    strength), and, over an energised run (`zones`: x0, z0, x1, z1 in
//    world x/z; `zone_amt`), a fine fast tremble and pin-points of
//    reflected arc light.
// No reflection pass, no screen texture: one draw, cheap on phones.
// L.U.C.I.D. engine units; colours as Vector3.
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_opaque;
#include "res://shaders/common.gdshaderinc"

uniform float now = 0.0;
uniform vec4 rings[16];
uniform vec4 zones[4];
uniform vec4 zone_amt = vec4(0.0);
uniform vec4 lamps[8];
uniform vec3 lamp_rgb[8];
uniform float lamp_r[8];
uniform vec4 lamp_axis[8];        // xyz a directional lamp's beam axis, w 1 (else omni)
uniform vec3 env_light = vec3(0.0);
uniform vec3 torch_pos = vec3(0.0);
uniform vec3 torch_dir = vec3(0.0, 0.0, -1.0);
uniform vec4 torch = vec4(0.0, 12.0, 0.9, 0.97);
uniform vec3 deep = vec3(0.0012, 0.0013, 0.0010);
uniform vec3 murk = vec3(0.030, 0.028, 0.019);     // the silt's albedo, as the torch shows it
uniform vec4 refl_box = vec4(0.0);           // x0, z0, x1, z1 (world)
uniform float refl_ceil = 0.0;
uniform vec3 wall_alb = vec3(0.40, 0.385, 0.35);
uniform vec4 arcs[4];
uniform float dither_k = 1.0;
uniform float gain = 1.0;             // the body cam's exposure (as flooded_lit)
uniform vec3 arc_rgb = vec3(0.70, 0.82, 1.0);

varying vec3 v_wpos;

void vertex() {
	v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

vec2 shiver(vec2 p, float t) {
	vec2 g = vec2(0.0);
	g += vec2(0.8, 0.3) * cos(dot(p, vec2(4.1, 1.7)) + t * 0.7) * 0.014;
	g += vec2(-0.4, 0.9) * cos(dot(p, vec2(-2.1, 5.3)) - t * 1.1) * 0.011;
	g += vec2(0.6, -0.7) * cos(dot(p, vec2(8.0, -6.5)) + t * 1.6) * 0.005;
	g += vec2(0.2, 1.0) * cos(dot(p, vec2(15.0, 10.0)) - t * 2.3) * 0.003;
	return g;
}

float vn2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash12(i), hash12(i + vec2(1.0, 0.0)), f.x), mix(hash12(i + vec2(0.0, 1.0)), hash12(i + vec2(1.0, 1.0)), f.x), f.y);
}

float hash3(vec3 p) {
	return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
}

void fragment() {
	vec2 p = v_wpos.xz;
	vec2 g = shiver(p, now);
	// rings: a train of waves going out at 0.35 m/s, dying as they spread
	for (int i = 0; i < 16; i++) {
		vec4 r = rings[i];
		float age = now - r.z;
		if (r.w <= 0.0 || age < 0.0 || age > 5.0) {
			continue;
		}
		vec2 dv = p - r.xy;
		float d = length(dv);
		float front = age * 0.35;
		float x = d - front;
		float env = exp(-x * x / (0.02 + age * 0.04)) * r.w / (1.0 + d * 4.0) * (1.0 - age / 5.0);
		g += dv / max(d, 1e-3) * cos(x * 38.0) * env * 0.07;
	}
	// an energised run: the surface trembling (fine, fast, mains-locked)
	float zt = 0.0;
	for (int i = 0; i < 4; i++) {
		vec4 z = zones[i];
		float a = zone_amt[i];
		if (a <= 0.0) {
			continue;
		}
		vec2 e = min(p - z.xy, z.zw - p);
		float inside = smoothstep(-0.05, 0.25, min(e.x, e.y));
		zt = max(zt, inside * a);
	}
	if (zt > 0.0) {
		float k = now * 37.7;
		g += vec2(cos(p.x * 61.0 + k) + cos(p.y * 47.0 - k * 1.3), sin(p.y * 57.0 + k * 0.9) + sin(p.x * 43.0 - k)) * 0.010 * zt;
	}
	vec3 n = normalize(vec3(-g.x, 1.0, -g.y));
	vec3 v = normalize(CAMERA_POSITION_WORLD - v_wpos);
	float nv = max(dot(n, v), 0.0);
	float fres = 0.02 + 0.98 * pow(1.0 - nv, 5.0);
	vec3 r = reflect(-v, n);
	// the lamps in it
	vec3 refl = vec3(0.0);
	for (int i = 0; i < 8; i++) {
		vec4 l = lamps[i];
		if (l.w <= 0.0) {
			continue;
		}
		vec3 tl = l.xyz - v_wpos;
		float d = length(tl);
		// In slope space: the facet that would mirror the lamp to you (the
		// half vector's slope) against the ripples' slope here. The lamp's
		// size and the ripples' spread are round in slope space, so on the
		// screen its image draws out into a broken streak toward you, as a
		// lamp on rippled water does.
		vec3 hv = normalize(v + tl / max(d, 1e-3));
		vec2 err = hv.xz / max(hv.y, 0.05) + g;
		float ang = 0.5 * lamp_r[i] / max(d, 0.1);
		float sig = ang + 0.006;
		float e2 = length(err);
		float disc = smoothstep(sig * 1.8, sig * 0.7, e2);
		float halo = exp(-e2 * e2 / (sig * sig * 8.0)) * 0.005;
		refl += lamp_rgb[i] * l.w * (disc * min(ang * ang / (sig * sig) * 1.6, 1.0) + halo);
	}
	for (int i = 0; i < 4; i++) {
		if (arcs[i].w > 0.0) {
			vec3 tl = arcs[i].xyz - v_wpos;
			float d = length(tl);
			float ca = dot(r, tl / max(d, 1e-3));
			refl += arc_rgb * arcs[i].w * (smoothstep(cos(0.09 / max(d, 0.1) * 3.0), cos(0.09 / max(d, 0.1)), ca) * 40.0
					+ pow(max(ca, 0.0), 80.0) * 2.0);
		}
	}
	refl *= fres;
	// the walls and slab round you, mirrored
	vec3 sheen = vec3(0.0);
	vec2 bx0 = refl_box.xy;
	vec2 bx1 = refl_box.zw;
	bool inside = all(greaterThan(p, bx0 - 0.4)) && all(lessThan(p, bx1 + 0.4));
	if (inside && r.y > 0.0 && refl_ceil > v_wpos.y) {
		float tx = r.x > 0.0 ? (bx1.x - v_wpos.x) / r.x : (bx0.x - v_wpos.x) / min(r.x, -1e-4);
		float tz = r.z > 0.0 ? (bx1.y - v_wpos.z) / r.z : (bx0.y - v_wpos.z) / min(r.z, -1e-4);
		float ty = (refl_ceil - v_wpos.y) / r.y;
		float t = max(min(min(tx, tz), ty), 0.0);
		vec3 q = v_wpos + r * t;
		vec3 nq = t == ty ? vec3(0.0, -1.0, 0.0) : (t == tx ? vec3(-sign(r.x), 0.0, 0.0) : vec3(0.0, 0.0, -sign(r.z)));
		// the light on that wall: the lamps near it (each as a small disc:
		// E / pi = L r^2 cos / d^2), a little bounce
		vec3 rad = env_light * 0.08;
		for (int i = 0; i < 8; i++) {
			vec4 l = lamps[i];
			if (l.w <= 0.0) {
				continue;
			}
			vec3 lq = l.xyz - q;
			float dq2 = max(dot(lq, lq), 0.09);
			vec3 ln = lq * inversesqrt(dq2);
			float beam = lamp_axis[i].w > 0.5 ? 2.0 * pow(max(dot(-ln, lamp_axis[i].xyz), 0.0), 2.0) : 1.0;
			rad += lamp_rgb[i] * l.w * lamp_r[i] * lamp_r[i] * beam * max(dot(nq, ln), 0.0) / dq2;
		}
		if (torch.x > 0.0) {
			vec3 tq = torch_pos - q;
			float dq = length(tq);
			vec3 lq = tq / max(dq, 1e-3);
			float beam = smoothstep(torch.z, torch.w, dot(-lq, torch_dir));
			float win = 1.0 - smoothstep(torch.y * 0.7, torch.y * 1.3, dq);
			rad += vec3(1.0, 0.93, 0.82) * torch.x * beam * win * max(dot(nq, lq), 0.0) / max(dq * dq, 0.2);
		}
		float hq = q.y - v_wpos.y;
		float wetk = mix(0.42, 1.0, smoothstep(0.03, 0.25, hq));
		// the block wall's courses and joints (8 x 16 in), the slab's boards
		float along = abs(nq.x) > 0.5 ? q.z : q.x;
		float course = floor((q.y - v_wpos.y + 1.05) / 0.2032);
		float ju = abs(fract((along + course * 0.2032) / 0.4064) - 0.5);
		float jv = abs(fract((q.y - v_wpos.y + 1.05) / 0.2032) - 0.5);
		float joint = nq.y < -0.5 ? 1.0 : 1.0 - 0.35 * (smoothstep(0.47, 0.5, ju) + smoothstep(0.42, 0.5, jv));
		float grain = (0.88 + 0.24 * hash12(floor(vec2(along, q.y) * vec2(2.4, 4.9)))) * joint;
		sheen = wall_alb * wetk * grain * rad * fres * 0.9;
	} else {
		sheen = env_light * wall_alb * fres * 0.15;
	}
	// what the lamps' light shows of the silt in it (very little)
	vec3 body = deep * 0.1 + murk * env_light * 0.08;   // (no fixed floor: the exposure would lift it to grey)
	// the torch: scattered back out of the silt (a dim disc), its hot spot
	// mirrored back at you
	vec3 tor = vec3(0.0);
	if (torch.x > 0.0) {
		vec3 tf = torch_pos - v_wpos;
		float df = length(tf);
		vec3 lf = tf / max(df, 1e-3);
		float beam = smoothstep(torch.z, torch.w, dot(-lf, torch_dir));
		float win = 1.0 - smoothstep(torch.y * 0.7, torch.y * 1.3, df);
		float e = torch.x * beam * win / max(df * df, 0.2);
		// (silt hanging in it, in drifting clouds: the beam only just shows)
		vec2 sp = p * 1.7 + vec2(now * 0.03, -now * 0.02);
		float cloud = 0.45 + 0.9 * vn2(sp) * vn2(sp * 2.3 + 3.1);
		tor += murk * e * max(lf.y, 0.0) * 0.05 * cloud;
		// (its own reflection broken up by the fine ripples: a glitter, not a disc)
		vec2 g2 = g + shiver(p * 4.3 + 7.0, now * 1.9) * 2.2;
		vec3 r2 = reflect(-v, normalize(vec3(-g2.x, 1.0, -g2.y)));
		float cf = dot(r2, lf);
		tor += vec3(1.0, 0.93, 0.82) * e * (pow(max(cf, 0.0), 1200.0) * 6.0 + pow(max(cf, 0.0), 60.0) * 0.03) * fres;
	}
	// pin-points of arc light glittering on a trembling run
	float spark = 0.0;
	if (zt > 0.0) {
		float s = hash3(vec3(floor(p * 24.0), floor(now * 30.0)));
		spark = step(0.9975 - 0.0015 * zt, s) * zt;
	}
	vec3 col = body + sheen + refl + tor + arc_rgb * spark * fres * 4.0;
	ALBEDO = col * gain + vec3(dither(FRAGCOORD.xy) * dither_k);
}
