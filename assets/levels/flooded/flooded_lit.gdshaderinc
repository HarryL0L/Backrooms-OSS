// The Flooded Basement's surfaces: the side levels' shader
// (shaders/level_lit.gdshaderinc, copied here: regenerate from it if it
// changes) with the basement's own light and water:
//  - The bake (tools/blender/levels/flooded.py): no colour lightmap except
//    the pump room's (the Backrooms' light through the hatch); the group map
//    holds the three energisable circuits' jelly jars (R, G, B: groups 0..2)
//    and everything on battery (A: group 3), each times its global
//    level_light_N (SideLevel.set_light_group), so a circuit's lamps
//    stutter, burn and die with the circuit.
//  - Lamps in the merged "paint" surface (kit_vcol): the vertex colour's
//    alpha codes a lamp (code = a * 20: 2, 4, 6 a jelly jar on circuit 0, 1,
//    2; 8 an emergency head, RGB its charge; 10 a stair fixture's lens, RGB
//    its 22 %; 12 the hatch), its luminance `lamp_emit` (engine units:
//    jar, emergency lens, stair lens, hatch) times its group's light.
//  - The water line: the wall wet and dark for a hand's breadth over the
//    water (wicked up the block), an old tide mark higher up where it stood
//    for a while (world height over `water_y`).
//  - The torch off the water: its beam mirrored in the surface throws a
//    moving caustic on the walls and slab over it (torch_* set every frame
//    by the level, whichever flashlight the preset uses).
//  - Arcing: up to four arc points (`arcs`: position, intensity in engine
//    units of E / pi at 1 m) flicker blue-white on what faces them.
// L.U.C.I.D. engine units (cd/m2 / 153.6). Measured colours come in as
// Vector3 (a Color would be sRGB-decoded).
render_mode diffuse_burley, specular_schlick_ggx;
#include "res://shaders/common.gdshaderinc"
#include "res://shaders/ps1.gdshaderinc"

uniform vec3 albedo : source_color = vec3(0.6);
uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rough_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform bool use_normal = false;
uniform float normal_depth = 1.0;
uniform int uv_mode = 0;              // 0 mesh UV * uv_scale, 1 world projection (uv_scale m per repeat)
uniform vec2 uv_scale = vec2(1.0);
uniform float roughness = 0.7;
uniform float metallic = 0.0;
uniform float specular = 0.4;
uniform float emit = 0.0;
uniform int emit_group = -1;
uniform bool has_lightmap = false;
uniform vec3 const_light = vec3(0.0);
uniform float flat_shade = 0.0;
uniform float lm_scale = 4.0;
uniform sampler2D group_map : hint_default_black, filter_linear, repeat_disable;
uniform bool has_group_map = false;
uniform float group_scale = 4.0;
uniform vec4 group_mix = vec4(0.0);
uniform float alpha_cut = 0.5;
uniform bool kit_vcol = false;
uniform bool vcol = false;
uniform vec4 lamp_emit = vec4(65.4, 92.6, 20.2, 0.31);
uniform float water_y = 0.0;
uniform float wet = 1.0;              // the water line's marks (0 for things that float or hang)
uniform vec3 torch_pos = vec3(0.0);
uniform vec3 torch_dir = vec3(0.0, 0.0, -1.0);
uniform vec4 torch = vec4(0.0, 12.0, 0.9, 0.97);   // intensity (E / pi at 1 m), range, cos outer, cos inner
uniform vec4 arcs[4];
uniform vec3 arc_rgb = vec3(0.70, 0.82, 1.0);
uniform float dither_k = 1.0;
uniform float gain = 1.0;             // the body cam's exposure, applied here (a dark scene would band in the
                                      // phone's 10-bit buffer if it were left to the tone mapper)
uniform vec3 hatch_tint = vec3(1.0, 0.82, 0.42);   // the light through the hatch: off yellow walls
global uniform vec4 level_light_0;
global uniform vec4 level_light_1;
global uniform vec4 level_light_2;
global uniform vec4 level_light_3;

varying vec3 v_wpos;
varying vec3 v_wn;

vec3 group_light(int g) {
	vec4 l = g == 0 ? level_light_0 : (g == 1 ? level_light_1 : (g == 2 ? level_light_2 : level_light_3));
	return l.rgb * l.a;
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash12(i);
	float b = hash12(i + vec2(1.0, 0.0));
	float c = hash12(i + vec2(0.0, 1.0));
	float d = hash12(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

// The torch's beam bounced off the moving surface: bright cords that
// wander (mean about 1).
float caustic(vec2 p, float t) {
	vec2 q = p * 2.6;
	for (int i = 0; i < 3; i++) {
		float fi = float(i);
		q += vec2(sin(q.y * 1.3 + t * 0.7 + fi * 1.9), cos(q.x * 1.1 - t * 0.55 + fi * 2.7)) * 0.42;
	}
	float c = abs(sin(q.x) * sin(q.y));
	return 0.25 + 2.2 * pow(1.0 - c, 6.0);
}

void vertex() {
	v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	POSITION = ps1_snap(PROJECTION_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX, 1.0));
}

void fragment() {
	vec3 wn = normalize(v_wn);
	vec2 uv;
	if (uv_mode == 1) {
		vec2 pp = abs(wn.y) > 0.6 ? v_wpos.xz : (abs(wn.x) > abs(wn.z) ? v_wpos.zy : v_wpos.xy);
		uv = pp / max(uv_scale, vec2(0.001));
	} else {
		uv = UV * uv_scale;
	}
	if (ps1_grid.x > 0.0) {
		vec2 ts = max(vec2(textureSize(albedo_tex, 0)) * 0.125, vec2(4.0));
		uv = (floor(uv * ts) + 0.5) / ts;
	}
	vec4 tex = texture(albedo_tex, uv);
	vec3 col = albedo * tex.rgb;
	vec3 lamp = vec3(0.0);
	bool is_lamp = false;
	if (vcol) {
		col *= COLOR.rgb;
	} else if (kit_vcol) {
		int code = int(COLOR.a * 20.0 + 0.5);
		if (code >= 2 && code <= 12) {
			is_lamp = true;
			if (code <= 6) {
				lamp = COLOR.rgb * lamp_emit.x * group_light(code / 2 - 1);
			} else if (code == 8) {
				lamp = COLOR.rgb * lamp_emit.y * group_light(3);
			} else if (code == 10) {
				lamp = COLOR.rgb * lamp_emit.z * group_light(3);
			} else {
				lamp = COLOR.rgb * hatch_tint * lamp_emit.w;
			}
			col = vec3(0.32, 0.31, 0.29);          // (the glass, when it's dark)
		} else {
			col *= COLOR.rgb;
		}
	}
	float rough = clamp(roughness * texture(rough_tex, uv).g, 0.02, 1.0);
	// The water line: wet block for a hand's breadth over the water, the
	// tide mark where it stood higher for a while, silt under it.
	float h = v_wpos.y - water_y;
	if (wet > 0.0 && !is_lamp && h < 0.75) {
		vec2 hp = vec2(v_wpos.x + v_wpos.z, v_wpos.y);
		float nz = vnoise(hp * vec2(3.0, 9.0)) * 0.6 + vnoise(hp * vec2(11.0, 23.0)) * 0.4;
		float band = 1.0 - smoothstep(0.02, 0.16 + 0.12 * nz, h);
		float tide = smoothstep(0.30, 0.37, h + 0.04 * nz) * (1.0 - smoothstep(0.38, 0.46, h + 0.04 * nz));
		float silt = 1.0 - smoothstep(0.36, 0.44, h + 0.05 * nz);
		col *= mix(vec3(1.0), vec3(0.88, 0.84, 0.76), silt * wet);
		col *= mix(vec3(1.0), vec3(0.62, 0.55, 0.43), tide * wet * 0.85);
		col *= mix(1.0, 0.42, band * wet);
		rough = mix(rough, rough * 0.35, band * wet);
	}
	vec3 n_view = NORMAL;
	if (use_normal) {
		n_view = nmap_normal(texture(normal_tex, uv).rgb, normal_depth, uv_frame(NORMAL, VERTEX, uv));
		NORMAL = n_view;
	}
	vec3 n_world = normalize((INV_VIEW_MATRIX * vec4(n_view, 0.0)).xyz);
	vec3 light = const_light * mix(1.0, 0.72 + 0.28 * (wn.y * 0.5 + 0.5) - 0.08 * abs(wn.x), flat_shade);
	if (has_lightmap) {
		vec3 lm = texture(lightmap, UV2).rgb;
		light = lm * lm * lm_scale;
	}
	vec4 g = group_mix;
	if (has_group_map) {
		vec4 gm = texture(group_map, UV2);
		g = gm * gm * group_scale;
	}
	light += g.r * group_light(0) + g.g * group_light(1) + g.b * group_light(2) + g.a * group_light(3);
	// arcing at the junction boxes
	for (int i = 0; i < 4; i++) {
		if (arcs[i].w > 0.0) {
			vec3 l = arcs[i].xyz - v_wpos;
			float d2 = dot(l, l);
			light += arc_rgb * arcs[i].w * max(dot(n_world, l * inversesqrt(max(d2, 1e-4))), 0.0) / max(d2, 0.04);
		}
	}
	// the torch off the water (surfaces over it, the torch over it)
	if (torch.x > 0.0 && h > 0.01 && torch_pos.y > water_y + 0.05) {
		vec3 pm = vec3(v_wpos.x, 2.0 * water_y - v_wpos.y, v_wpos.z);
		vec3 d = pm - torch_pos;
		float dl = length(d);
		vec3 dn = d / max(dl, 1e-4);
		vec3 w = torch_pos + d * ((water_y - torch_pos.y) / min(d.y, -1e-4));
		float cone = smoothstep(torch.z, torch.w, dot(normalize(w - torch_pos), torch_dir));
		if (cone > 0.0 && dl < torch.y * 1.4) {
			float ci = abs(dn.y);
			float refl = 0.02 + 0.98 * pow(1.0 - ci, 5.0);
			vec3 lw = normalize(w - v_wpos);
			float ndl = max(dot(n_world, lw), 0.0);
			float win = 1.0 - smoothstep(torch.y * 0.6, torch.y * 1.4, dl);
			light += vec3(1.0, 0.93, 0.82) * torch.x * cone * refl * caustic(w.xz, TIME) * ndl * win / max(dl * dl, 0.25);
		}
	}
	float lum = dot(light, vec3(0.3, 0.59, 0.11));
	light += vec3(1.0, 0.95, 0.84) * dark_lift * (1.0 - smoothstep(0.0, 0.45, lum));
	vec3 own = emit > 0.0 ? col * emit * (emit_group >= 0 ? group_light(emit_group) : vec3(1.0)) : vec3(0.0);
	ALBEDO = col;
	ROUGHNESS = rough;
	METALLIC = metallic;
	SPECULAR = specular;
	EMISSION = (col * light + own + lamp + col * flashlight(v_wpos, n_world, CAMERA_POSITION_WORLD, 1.0 - rough)) * gain
			+ dither(FRAGCOORD.xy) * dither_k;
}
