// What floats in the Flooded Basement (the cartons, the jugs, the chair,
// the timber; the shape in coveralls): no bake (they move), so each is lit
// by the light where it floats (`prop_light`, or per instance in a
// MultiMesh's custom data: E / pi in engine units from SideLevel.light_at),
// facing up the most, plus the torch and the arcing, as the walls are.
// Albedo: the texture times `albedo` times the vertex colour.
shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
#include "res://shaders/common.gdshaderinc"

uniform vec3 albedo : source_color = vec3(1.0);
uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float roughness = 0.8;
uniform bool multimesh = false;
uniform bool use_vcol = false;
uniform vec4 arcs[4];
uniform vec3 arc_rgb = vec3(0.70, 0.82, 1.0);
instance uniform vec4 prop_light = vec4(0.0);
uniform float dither_k = 1.0;
uniform float gain = 1.0;

varying vec3 v_wpos;
varying vec3 v_light;

void vertex() {
	v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_light = multimesh ? INSTANCE_CUSTOM.rgb : prop_light.rgb;
}

void fragment() {
	vec3 col = albedo * texture(albedo_tex, UV).rgb;
	if (use_vcol) {
		col *= COLOR.rgb;
	}
	vec3 n_world = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 light = v_light * (0.55 + 0.45 * max(n_world.y, 0.0));
	for (int i = 0; i < 4; i++) {
		if (arcs[i].w > 0.0) {
			vec3 l = arcs[i].xyz - v_wpos;
			float d2 = dot(l, l);
			light += arc_rgb * arcs[i].w * max(dot(n_world, l * inversesqrt(max(d2, 1e-4))), 0.0) / max(d2, 0.04);
		}
	}
	ALBEDO = col;
	ROUGHNESS = roughness;
	SPECULAR = 0.35;
	EMISSION = (col * light + col * flashlight(v_wpos, n_world, CAMERA_POSITION_WORLD, 1.0 - roughness)) * gain
			+ dither(FRAGCOORD.xy) * dither_k;
}
