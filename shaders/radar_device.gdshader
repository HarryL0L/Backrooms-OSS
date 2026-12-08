// The first-person radar's case and the hand holding it (assets/radar,
// tools/blender/radar_device.py): one atlas each, both in the device's frame
// (radar.gd: screen centre SCREEN_C, radius SCREEN_R). Lit like the hazmat
// suit (hazmat_suit.gdshader) and so like the world: `env_light` is the light
// where you stand, under L.U.C.I.D. the probe grid's ambient cube (radar.gd
// set_env_light / set_env_cube), stronger on surfaces facing the ceiling,
// with the overhead tubes' soft highlight; dark rooms leave it dark.
// Unshaded, no real-time lights: your own torch (`torch`), the screen's faint
// green spill on the glove and case (`glow`) and the status LED (`led`) are
// faked here. nrm_tex: rg = OpenGL normal xy, b = roughness.
shader_type spatial;
render_mode unshaded, cull_back;
#include "res://shaders/common.gdshaderinc"
#include "res://shaders/ps1.gdshaderinc"

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D nrm_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 env_light = vec3(0.0);
// L.U.C.I.D.: the probe grid's ambient cube where you stand (env_cube_light).
uniform mat3 env_pos = mat3(0.0);
uniform mat3 env_neg = mat3(0.0);
// 1 while your flashlight is on: it sits at the camera, pointing ahead.
uniform float torch = 0.0;
// How much of the torch this part takes: black rubber reflects little of it.
uniform float torch_gain = 1.0;
// The screen's brightness (its green spill on what is in front of it).
uniform float glow = 1.0;
// 1 on the device: its status LED glows.
uniform float led = 0.0;
// Albedo gain: the case's dark olive (with its baked occlusion) came out
// darker than the suit's black boots in the same light and read black on a
// phone, so the device gets a little more (radar.gd); the hand keeps 1.
uniform float gain = 1.0;

// Device frame (radar.gd, tools/blender/radar_device.py).
const vec3 SCREEN_C = vec3(0.0, 0.022, 0.0151);
const float SCREEN_R = 0.036;
const vec2 LED_C = vec2(0.0345, -0.0285);
const float FRONT_Z = 0.0165;

varying vec3 v_obj;
varying vec3 v_onrm;
varying vec3 v_wpos;

void vertex() {
	v_obj = VERTEX;
	v_onrm = NORMAL;
	v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	POSITION = ps1_snap(PROJECTION_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX, 1.0));
}

void fragment() {
	vec3 alb = texture(albedo_tex, UV).rgb * gain;
	vec3 nr = texture(nrm_tex, UV).rgb;
	vec2 xy = nr.rg * 2.0 - 1.0;
	vec3 n = normalize(TANGENT * xy.x + BINORMAL * xy.y + NORMAL * sqrt(max(1.0 - dot(xy, xy), 0.0)));
	vec3 nw = normalize((INV_VIEW_MATRIX * vec4(n, 0.0)).xyz);
	vec3 vw = normalize(CAMERA_POSITION_WORLD - v_wpos);
	float rough = nr.b;
	float gloss = 1.0 - rough;
	// As the suit: light from the ceiling, the tubes' highlight and the lit
	// hall's sheen at grazing angles (the occlusion is in the albedo).
	float up = nw.y * 0.5 + 0.5;
	float shade = 0.3 + 1.0 * pow(up, 1.4);
	vec3 h = normalize(vec3(0.0, 1.0, 0.0) + vw);
	float fres = pow(1.0 - max(dot(nw, vw), 0.0), 5.0);
	float spec = pow(max(dot(nw, h), 0.0), mix(6.0, 160.0, gloss * gloss)) * gloss * gloss * (0.5 + 0.5 * fres) * 0.9;
	float rim = fres * gloss * 0.10 * up;
	vec3 light = env_light + env_cube_light(env_pos, env_neg, nw) * lucid_exposure.rgb;
	vec3 col = alb * light * shade + light * (spec + rim);
	// Your torch, from the camera (view space: at the origin, along -z), as
	// the shader flashlight but as if 2 m away, about as bright as the floor
	// it lights (the hand is at the beam's edge, and with the exposure set
	// for the dark anything nearer burns white). A dielectric's faint
	// highlight (the light is behind the eye).
	if (torch > 0.5) {
		vec3 l = normalize(-VERTEX);
		float cone = smoothstep(flash_params.z, flash_params.w, l.z);
		float d = 2.0;
		vec3 tl = lucid_exposure.a > 0.5 ? lucid_flash.rgb * lucid_exposure.rgb / (d * d) : vec3(1.0, 0.93, 0.80) * 5.0 / (1.0 + d * d * 0.06);
		float ndl = max(dot(n, l), 0.0);
		float ts = 0.025 * pow(ndl, mix(8.0, 96.0, gloss)) * gloss;
		col += tl * cone * ndl * (alb + ts) * torch_gain;
	}
	// The screen's green light on what is in front of it (the thumb, the
	// bezel's lip): a disc facing +z, mostly seen as a sheen on the rubber.
	vec3 ts = SCREEN_C - v_obj;
	float ds = length(ts);
	vec3 ls = ts / max(ds, 0.0001);
	float emit = clamp(-ls.z * 1.5, 0.0, 1.0);
	float recv = max(dot(normalize(v_onrm), ls), 0.0);
	float fall = SCREEN_R * SCREEN_R / (SCREEN_R * SCREEN_R + ds * ds);
	col += vec3(0.25, 1.0, 0.45) * glow * emit * recv * fall * (alb + 0.2 * gloss);
	// Status LED: the dome glows, a faint halo on the case round it.
	if (led > 0.5) {
		float r = length(v_obj.xy - LED_C);
		float dome = (1.0 - smoothstep(0.0013, 0.0018, r)) * step(FRONT_Z + 0.0006, v_obj.z);
		float halo = 0.12 * exp(-r * r / 0.0000105) * step(FRONT_Z - 0.0004, v_obj.z);
		col += vec3(0.25, 1.0, 0.4) * (1.5 * dome + halo);
	}
	ALBEDO = col + dither(FRAGCOORD.xy);
}
