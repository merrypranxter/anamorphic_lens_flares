// horizontal_streak_flare.frag
//
// Classic anamorphic light streak. Bright point sources bloom into long
// horizontal lines with a layered internal structure: a warm gold/amber
// outer streak wrapped around a cooler blue core, formed by compositing
// several X-only Gaussian blur passes at increasing radii.
//
// Intended use: run as a post-process pass over a scene's HDR luminance
// buffer (or downsampled bright-pass) using a quad covering the screen.

#version 300 es
precision highp float;

uniform sampler2D u_brightPass;     // pre-thresholded bright-pass buffer
uniform vec2      u_resolution;     // render target resolution, px
uniform vec2      u_source_position;// brightest point source, in [0,1] uv
uniform float     u_flare_intensity;// overall streak brightness multiplier
uniform float     u_streak_length;  // streak half-length in uv units (x axis)
uniform int   u_layer_count;         // number of layered blur passes (e.g. 4-8)

in vec2 v_uv;
out vec4 fragColor;

const vec3 STREAK_GOLD = vec3(1.0, 0.667, 0.2);   // #FFAA33
const vec3 STREAK_BLUE = vec3(0.2,  0.4, 1.0);    // #3366FF

// 1D Gaussian sample, horizontal-only blur centered on the source.
float gaussianWeight(float x, float sigma) {
    return exp(-(x * x) / (2.0 * sigma * sigma));
}

// Accumulate a single streak layer: a horizontal Gaussian blur of the
// bright-pass buffer, sampled only along the X axis through the source row.
vec3 sampleStreakLayer(vec2 uv, float sigma, int taps) {
    vec3 sum = vec3(0.0);
    float weightSum = 0.0;
    float texelX = 1.0 / u_resolution.x;

    for (int i = -taps; i <= taps; i++) {
        float offset = float(i) * sigma * 0.5;
        vec2 sampleUv = vec2(uv.x + offset * texelX * 8.0, u_source_position.y);
        float w = gaussianWeight(offset, sigma);
        sum += texture(u_brightPass, clamp(sampleUv, 0.0, 1.0)).rgb * w;
        weightSum += w;
    }
    return sum / max(weightSum, 1e-5);
}

void main() {
    vec2 uv = v_uv;

    // Distance along the streak row controls falloff envelope.
    float distFromSource = abs(uv.x - u_source_position.x);
    float rowProximity = 1.0 - smoothstep(0.0, 0.05, abs(uv.y - u_source_position.y));

    vec3 streak = vec3(0.0);
    float layerNorm = 1.0 / float(max(u_layer_count, 1));

    for (int layer = 0; layer < u_layer_count; layer++) {
        float t = float(layer) * layerNorm;
        float sigma = mix(0.01, u_streak_length, t);
        int taps = 12 + layer * 4;

        vec3 layerColor = sampleStreakLayer(uv, sigma, taps);

        // Inner layers (small sigma) skew blue, outer layers (large sigma)
        // skew gold -- this produces the characteristic blue-core/gold-wrap look.
        vec3 tint = mix(STREAK_BLUE, STREAK_GOLD, t);
        float layerFalloff = exp(-distFromSource / max(sigma * u_streak_length, 1e-4));

        streak += layerColor * tint * layerFalloff * (1.0 - t * 0.5);
    }

    streak *= rowProximity * u_flare_intensity;

    vec3 base = texture(u_brightPass, uv).rgb;
    fragColor = vec4(base + streak, 1.0);
}
