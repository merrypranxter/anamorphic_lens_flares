// oval_bokeh.frag
//
// Anamorphic depth-of-field: out-of-focus highlights are ellipses, not
// circles, stretched horizontally by the lens squeeze ratio. The aperture
// kernel's aspect ratio drifts with focus distance to simulate "breathing"
// as the anamorphic front element shifts during focus pulls.

#version 300 es
precision highp float;

uniform sampler2D u_color;       // scene color buffer
uniform sampler2D u_depth;       // linear scene depth, [0,1]
uniform vec2      u_resolution;
uniform float     u_focus_plane;  // focus distance, [0,1] normalized depth
uniform float     u_aperture;     // aperture size -> max blur radius, uv units
uniform float     u_squeeze_ratio;// anamorphic squeeze, typically 2.0

in vec2 v_uv;
out vec4 fragColor;

const int   BOKEH_SAMPLES = 32;
const float TAU = 6.28318530718;

// Circle-of-confusion radius from defocus amount, before squeeze is applied.
float circleOfConfusion(float depth) {
    float defocus = abs(depth - u_focus_plane);
    return defocus * u_aperture;
}

// Focus breathing: as focus distance changes, the apparent aspect ratio of
// the bokeh kernel shifts slightly because the anamorphic element's
// effective squeeze is geometry-dependent rather than constant.
float breathingSqueeze(float depth) {
    float defocus = abs(depth - u_focus_plane);
    return u_squeeze_ratio + defocus * 0.15;
}

void main() {
    vec2 uv = v_uv;
    float centerDepth = texture(u_depth, uv).r;
    float coc = circleOfConfusion(centerDepth);
    float squeeze = breathingSqueeze(centerDepth);

    vec3 accum = vec3(0.0);
    float weightSum = 0.0;

    for (int i = 0; i < BOKEH_SAMPLES; i++) {
        float angle = TAU * float(i) / float(BOKEH_SAMPLES);

        // Stretch the sampling disc horizontally by the squeeze ratio --
        // this is what turns a circular aperture sweep into an oval kernel.
        vec2 discOffset = vec2(cos(angle) * squeeze, sin(angle));

        for (int r = 1; r <= 3; r++) {
            float radiusT = float(r) / 3.0;
            vec2 offset = discOffset * coc * radiusT;
            vec2 sampleUv = uv + offset / u_resolution * 100.0;

            float sampleDepth = texture(u_depth, sampleUv).r;
            float sampleCoc = circleOfConfusion(sampleDepth);

            // Only blend samples whose own CoC would actually reach this pixel.
            float contribution = step(coc * radiusT - 0.001, sampleCoc);
            vec3 sampleColor = texture(u_color, clamp(sampleUv, 0.0, 1.0)).rgb;

            accum += sampleColor * contribution;
            weightSum += contribution;
        }
    }

    vec3 blurred = weightSum > 0.0 ? accum / weightSum : texture(u_color, uv).rgb;
    vec3 sharp = texture(u_color, uv).rgb;

    float blendFactor = smoothstep(0.0, 0.02, coc);
    fragColor = vec4(mix(sharp, blurred, blendFactor), 1.0);
}
