// anamorphic_mumps.frag
//
// "Anamorphic mumps": the center of frame is squeezed slightly more than
// the edges, producing a subtle pincushion at the center that relaxes into
// barrel distortion toward the edges. Originally a defect of early
// anamorphic adapters, now an intentional aesthetic choice that makes faces
// near center look gently "puffy."

#version 300 es
precision highp float;

uniform sampler2D u_color;
uniform vec2      u_resolution;
uniform float     u_mumps_strength; // 0 = no effect, ~0.15 = classic vintage mumps
uniform float     u_transition_radius; // normalized radius where pincushion -> barrel

in vec2 v_uv;
out vec4 fragColor;

void main() {
    vec2 uv = v_uv;
    vec2 centered = uv - 0.5;

    // Aspect-correct radius so the distortion field is circular in screen
    // space rather than skewed by the viewport aspect ratio.
    float aspect = u_resolution.x / u_resolution.y;
    vec2 aspectCorrected = vec2(centered.x * aspect, centered.y);
    float radius = length(aspectCorrected);

    // Non-uniform radial warp: near center the displacement is pincushion
    // (pulls inward, more squeeze), past u_transition_radius it eases into
    // barrel (pushes outward, less squeeze) -- the signature mumps profile.
    float pincushion = -u_mumps_strength * smoothstep(u_transition_radius, 0.0, radius);
    float barrel = u_mumps_strength * 0.5 * smoothstep(u_transition_radius, 1.0, radius);
    float warpAmount = pincushion + barrel;

    // Mumps acts predominantly on the horizontal axis, since it is a
    // side-effect of the anamorphic element's horizontal squeeze varying
    // non-uniformly across the field.
    vec2 warpedCentered = centered;
    warpedCentered.x *= 1.0 + warpAmount;
    warpedCentered.y *= 1.0 + warpAmount * 0.2;

    vec2 warpedUv = warpedCentered + 0.5;

    vec3 color = texture(u_color, clamp(warpedUv, 0.0, 1.0)).rgb;

    // Outside the valid sample area, fade to black rather than clamping
    // garbage edge pixels.
    float inBounds = step(0.0, warpedUv.x) * step(warpedUv.x, 1.0) *
                      step(0.0, warpedUv.y) * step(warpedUv.y, 1.0);

    fragColor = vec4(color * inBounds, 1.0);
}
