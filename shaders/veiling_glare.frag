// veiling_glare.frag
//
// Veiling glare: a hazy, washed-out look that lifts blacks and reduces
// contrast, caused by light scattering across internal lens element
// surfaces inside the anamorphic block. Modeled as a wide, low-frequency
// scatter of scene luminance tinted toward a warm haze color.

#version 300 es
precision highp float;

uniform sampler2D u_color;
uniform vec2      u_resolution;
uniform float     u_glare_strength;  // overall haze amount, 0-1
uniform float     u_scatter_radius;  // how far brightness scatters, uv units
uniform vec2      u_source_position; // dominant bright source driving the glare

in vec2 v_uv;
out vec4 fragColor;

const vec3 VEILING_HAZE = vec3(0.910, 0.835, 0.690); // #E8D5B0

// Crude wide-radius scatter approximation: average a sparse ring of taps
// at increasing radii to estimate "how much bright light is nearby."
float scatterLuminance(vec2 uv, float radius) {
    const int TAPS = 16;
    float lumSum = 0.0;
    for (int i = 0; i < TAPS; i++) {
        float angle = 6.28318530718 * float(i) / float(TAPS);
        vec2 offset = vec2(cos(angle), sin(angle)) * radius;
        vec3 c = texture(u_color, clamp(uv + offset, 0.0, 1.0)).rgb;
        lumSum += dot(c, vec3(0.2126, 0.7152, 0.0722));
    }
    return lumSum / float(TAPS);
}

void main() {
    vec2 uv = v_uv;
    vec3 base = texture(u_color, uv).rgb;

    // Glare intensifies with proximity to the dominant source, but never
    // drops to zero -- veiling glare washes the whole frame, just unevenly.
    float distToSource = distance(uv, u_source_position);
    float proximityBoost = exp(-distToSource * 1.5);

    float ambientScatter = scatterLuminance(uv, u_scatter_radius);
    float glareAmount = u_glare_strength * (0.4 + 0.6 * proximityBoost) * (0.5 + 0.5 * ambientScatter);

    // Lift blacks (additive haze) and gently compress contrast.
    vec3 hazed = base + VEILING_HAZE * glareAmount;
    vec3 contrastReduced = mix(hazed, vec3(dot(hazed, vec3(0.333))), glareAmount * 0.25);

    fragColor = vec4(contrastReduced, 1.0);
}
