// The hazmat suit (assets/hazmat, tools/blender/hazmat_suit.py): one mesh,
// one atlas. Self-lit like the world: `env_light` is the light level where
// the wearer stands (set per instance), under L.U.C.I.D. the probe grid's
// ambient cube. The baked normal map makes the folds catch that light: the
// Backrooms are lit from the ceiling, so surfaces facing up get more of it
// and a soft highlight off the overhead tubes shows on the PVC, the rubber
// and the visor. Plus the shader flashlight and real lights (other players'
// torches). nrm_tex: rg = OpenGL normal xy, b = roughness. Vertex colour:
// r = the chest torch's lens (glows), g = the mask's visor (glassy).
shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
#include "res://shaders/common.gdshaderinc"
#include "res://shaders/ps1.gdshaderinc"

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D nrm_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 env_light = vec3(0.0);
// L.U.C.I.D.: the probe grid's ambient cube where they stand (env_cube_light).
uniform mat3 env_pos = mat3(0.0);
uniform mat3 env_neg = mat3(0.0);

varying vec3 v_wpos;
varying vec2 v_mark;

void vertex() {
	v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_mark = COLOR.rg;
	POSITION = ps1_snap(PROJECTION_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX, 1.0));
}

void fragment() {
	vec3 alb = texture(albedo_tex, UV).rgb;
	vec3 nr = texture(nrm_tex, UV).rgb;
	vec2 xy = nr.rg * 2.0 - 1.0;
	vec3 n = normalize(TANGENT * xy.x + BINORMAL * xy.y + NORMAL * sqrt(max(1.0 - dot(xy, xy), 0.0)));
	NORMAL = n;
	vec3 nw = normalize((INV_VIEW_MATRIX * vec4(n, 0.0)).xyz);
	vec3 vw = normalize(CAMERA_POSITION_WORLD - v_wpos);
	float rough = nr.b;
	float visor = v_mark.g;
	rough = mix(rough, 0.05, visor);
	float gloss = 1.0 - rough;
	// Light from the ceiling: tops brighter, undersides and the insides of
	// folds darker (the occlusion is in the albedo).
	float up = nw.y * 0.5 + 0.5;
	float shade = 0.3 + 1.0 * pow(up, 1.4);
	// The overhead tubes' highlight: a broad soft one on the PVC, sharp on
	// the visor and the rubber's wet-looking sheen.
	vec3 h = normalize(vec3(0.0, 1.0, 0.0) + vw);
	float fres = pow(1.0 - max(dot(nw, vw), 0.0), 5.0);
	float spec = pow(max(dot(nw, h), 0.0), mix(6.0, 160.0, gloss * gloss)) * gloss * gloss * (0.5 + 0.5 * fres);
	spec *= mix(0.9, 2.2, visor);
	// The sky-ish reflection of the lit hall at grazing angles (PVC sheen).
	float rim = fres * gloss * mix(0.10, 0.35, visor) * up;
	vec3 light = env_light + env_cube_light(env_pos, env_neg, nw) * lucid_exposure.rgb;
	ALBEDO = alb;
	ROUGHNESS = rough;
	SPECULAR = 0.5;
	EMISSION = alb * light * shade + light * (spec + rim)
			+ alb * flashlight(v_wpos, nw, CAMERA_POSITION_WORLD, gloss)
			+ vec3(1.0, 0.93, 0.78) * 2.2 * v_mark.r + dither(FRAGCOORD.xy);
}
