// Level 1's real props (PropLib: Poly Haven scans, one shared atlas),
// merged into the chunk mesh by ChunkBuilder. Lit from the bake like the
// rest of the chunk: each vertex carries the light its prop's ambient cube
// gives a surface facing its way (CUSTOM0, as baked_light reads it: rgb,
// a = flicker share, UV2.x = the lamp's seed). The normal map tilts it a
// little (bumps facing up catch more of the light from the lamps above)
// and shapes the flashlight. nrm_tex: rg = OpenGL normal xy, b = roughness.
shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;
#include "res://shaders/common.gdshaderinc"
#include "res://shaders/ps1.gdshaderinc"

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D nrm_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;

varying vec3 v_light;
varying vec3 v_wpos;

void vertex() {
	VERTEX = clip_below_water(VERTEX, CAMERA_POSITION_WORLD);
	v_light = baked_light(CUSTOM0, UV2.x, world_time);
	v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	POSITION = ps1_snap(PROJECTION_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX, 1.0));
}

void fragment() {
	vec4 a = texture(albedo_tex, UV);
	if (a.a < 0.5) {
		discard;     // the plastic crates' holes
	}
	vec3 nr = texture(nrm_tex, UV).rgb;
	vec3 ng = FRONT_FACING ? NORMAL : -NORMAL;
	mat3 tbn = uv_frame(ng, VERTEX, UV);
	vec3 n = nmap_normal(vec3(nr.rg, 1.0), 1.0, tbn);
	vec3 nw = normalize((INV_VIEW_MATRIX * vec4(n, 0.0)).xyz);
	vec3 gw = normalize((INV_VIEW_MATRIX * vec4(ng, 0.0)).xyz);
	// (back faces of the thin shelf boards: the light of their front, a bit less)
	float relief = clamp(1.0 + 0.6 * (nw.y - gw.y), 0.6, 1.4) * (FRONT_FACING ? 1.0 : 0.75);
	float rough = nr.b;
	ALBEDO = a.rgb;
	ROUGHNESS = rough;
	EMISSION = a.rgb * v_light * relief + a.rgb * flashlight(v_wpos, nw, CAMERA_POSITION_WORLD, (1.0 - rough) * 0.6) + dither(FRAGCOORD.xy);
}
