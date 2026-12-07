// Real props instanced in the Lobby (PropLib: the wall clock, the fire
// alarm, wet floor signs). Self-lit like everything in the Backrooms: the
// instance colour is the light where it stands (LobbyDetails, relit from
// the probe grid under L.U.C.I.D.), shaded a little by which way the
// surface faces, plus the flashlight. nrm_tex: rg = OpenGL normal xy,
// b = roughness.
shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
#include "res://shaders/common.gdshaderinc"
#include "res://shaders/ps1.gdshaderinc"

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D nrm_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float gloss = 0.5;

varying vec3 v_col;
varying vec3 v_wpos;

void vertex() {
	v_col = COLOR.rgb * lucid_exposure.rgb;
	v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	POSITION = ps1_snap(PROJECTION_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX, 1.0));
}

void fragment() {
	vec3 alb = texture(albedo_tex, UV).rgb;
	vec3 nr = texture(nrm_tex, UV).rgb;
	mat3 tbn = uv_frame(NORMAL, VERTEX, UV);
	vec3 n = nmap_normal(vec3(nr.rg, 1.0), 1.0, tbn);
	vec3 nw = normalize((INV_VIEW_MATRIX * vec4(n, 0.0)).xyz);
	// Light from the lamps overhead: tops brighter, undersides darker.
	float shade = 0.62 + 0.38 * clamp(nw.y * 0.5 + 0.5, 0.0, 1.0);
	// A darker band near the floor (scuffs, the floor's own shadow).
	shade *= mix(0.75, 1.0, smoothstep(0.0, 0.06, v_wpos.y));
	ALBEDO = alb;
	ROUGHNESS = nr.b;
	EMISSION = alb * v_col * shade + alb * flashlight(v_wpos, nw, CAMERA_POSITION_WORLD, (1.0 - nr.b) * gloss) + dither(FRAGCOORD.xy);
}
