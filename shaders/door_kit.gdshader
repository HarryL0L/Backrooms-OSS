// The door kit (DoorKit: frames, leaves, hardware, signs; modelled by
// tools/blender/props_kit.py, ambientCG maps). Self-lit like the rest of the
// Backrooms: `light` x the vertex/instance colour is the light where it
// stands, shaded a little by which way the surface faces, plus the
// flashlight; real lights (the Field's sky, a level's lamps) add on top.
// albedo_tex.a says where the paint goes: the paint colour tints it there,
// `hardware` tints the rest (brushed steel; brass on the odd door).
// nrm_tex: rg = OpenGL normal xy, b = roughness.
shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
#include "res://shaders/common.gdshaderinc"
#include "res://shaders/ps1.gdshaderinc"

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D nrm_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 paint = vec3(0.3);           // linear (DoorKit.material converts)
uniform vec3 hardware = vec3(1.0);        // linear multiplier on the unpainted parts
uniform vec3 light = vec3(0.5);           // self-light (engine units, x COLOR)
uniform float exposure = 0.0;             // 1: `light` is L.U.C.I.D. light (apply the camera)
uniform float instanced = 0.0;            // 1: the paint colour is INSTANCE_CUSTOM.rgb (MultiMesh)
uniform float gloss = 0.6;

varying vec3 v_col;
varying vec3 v_paint;
varying vec3 v_wpos;

void vertex() {
	v_col = COLOR.rgb * light * mix(vec3(1.0), lucid_exposure.rgb, exposure);
	v_paint = instanced > 0.5 ? INSTANCE_CUSTOM.rgb : paint;
	v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	POSITION = ps1_snap(PROJECTION_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX, 1.0));
}

void fragment() {
	vec4 a = texture(albedo_tex, UV);
	vec3 alb = a.rgb * mix(hardware, v_paint, a.a);
	vec3 nr = texture(nrm_tex, UV).rgb;
	mat3 tbn = uv_frame(NORMAL, VERTEX, UV);
	vec3 n = nmap_normal(vec3(nr.rg, 1.0), 1.0, tbn);
	vec3 nw = normalize((INV_VIEW_MATRIX * vec4(n, 0.0)).xyz);
	// Light from the lamps overhead: tops brighter, undersides darker.
	float shade = 0.62 + 0.38 * clamp(nw.y * 0.5 + 0.5, 0.0, 1.0);
	ALBEDO = alb;
	ROUGHNESS = nr.b;
	NORMAL = n;
	EMISSION = alb * v_col * shade + alb * flashlight(v_wpos, nw, CAMERA_POSITION_WORLD, (1.0 - nr.b) * gloss) + dither(FRAGCOORD.xy);
}
