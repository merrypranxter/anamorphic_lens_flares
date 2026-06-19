// lens_cap_ring_flare.frag
//
// The "lens cap" / "donut" flare: a circular (or, for anamorphic optics,
// slightly elliptical) ring that appears when a strong source hits the
// lens at a specific angle, caused by internal reflections bouncing
// between lens element surfaces.

#version 300 es
precision highp float;

uniform vec2  u_resolution;
uniform vec2  u_source_position; // uv coords of the light source
uniform vec2  u_screen_center;   // usually (0.5, 0.5)
uniform float u_ring_radius;     // base ring radius, uv units
uniform float u_ring_thickness;  // ring band thickness, uv units
uniform float u_ellipse_ratio;   // ring squeeze ratio (1.0 = circular)
uniform float u_intensity;
uniform int   u_ghost_count;     // number of secondary internal-reflection ghosts

in vec2 v_uv;
out vec4 fragColor;

const vec3 RING_AMBER = vec3(1.0, 0.533, 0.0); // #FF8800

float ringMask(vec2 uv, vec2 center, float radius, float thickness, float ellipseRatio) {
    vec2 d = uv - center;
    d.x /= ellipseRatio; // stretch sampling horizontally for anamorphic ovalness
    float dist = length(d);
    float band = abs(dist - radius);
    return 1.0 - smoothstep(0.0, thickness, band);
}

void main() {
    vec2 uv = v_uv;
    vec3 flare = vec3(0.0);

    // Vector from screen center through the source, extended for ghosts.
    vec2 axis = u_source_position - u_screen_center;

    // Primary ring sits directly opposite the source through center.
    vec2 primaryCenter = u_screen_center - axis * 0.8;
    float primaryRing = ringMask(uv, primaryCenter, u_ring_radius, u_ring_thickness, u_ellipse_ratio);

    // Internal reflection structure inside the ring band.
    float innerGlow = exp(-length((uv - primaryCenter) * vec2(1.0 / u_ellipse_ratio, 1.0)) / max(u_ring_radius * 0.6, 1e-4)) * 0.3;

    flare += RING_AMBER * (primaryRing + innerGlow) * u_intensity;

    // Secondary ghost rings along the same axis, shrinking and dimming
    // with each successive internal bounce.
    for (int i = 1; i <= u_ghost_count; i++) {
        float t = float(i) / float(u_ghost_count + 1);
        vec2 ghostCenter = mix(u_screen_center, primaryCenter, t);
        float ghostRadius = u_ring_radius * mix(1.0, 0.35, t);
        float ghostThickness = u_ring_thickness * mix(1.0, 0.5, t);
        float ghostFade = pow(1.0 - t, 2.0);

        float ghostRing = ringMask(uv, ghostCenter, ghostRadius, ghostThickness, u_ellipse_ratio);
        vec3 ghostColor = mix(RING_AMBER, vec3(0.267, 0.667, 0.4), t); // drift toward Panavision green

        flare += ghostColor * ghostRing * u_intensity * ghostFade * 0.5;
    }

    fragColor = vec4(flare, max(max(flare.r, flare.g), flare.b));
}
