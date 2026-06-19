// anamorphic_squeeze_sim.frag
//
// Full anamorphic post pipeline in three conceptual passes, matching how
// real "fake anamorphic" workflows treat spherical footage:
//   Pass 1 - squeeze the image horizontally by u_squeeze_ratio
//   Pass 2 - apply optical effects (streak flare, oval bokeh, mumps
//            distortion, veiling glare) in the squeezed coordinate space,
//            since that's the space where the physical lens elements
//            actually act on the light
//   Pass 3 - desqueeze back to the original aspect ratio
//
// This shader is written as a single fragment program with the three
// passes expressed as helper functions, suitable for engines without
// multi-pass support. For production use, prefer running these as three
// separate render targets so the optical pass can use proper blur kernels.

#version 300 es
precision highp float;

uniform sampler2D u_color;
uniform vec2      u_resolution;
uniform float     u_squeeze_ratio;     // typically 2.0
uniform vec2      u_source_position;   // brightest source, original uv space
uniform float     u_flare_intensity;
uniform float     u_mumps_strength;
uniform float     u_glare_strength;

in vec2 v_uv;
out vec4 fragColor;

const vec3 STREAK_GOLD  = vec3(1.0, 0.667, 0.2);
const vec3 VEILING_HAZE = vec3(0.910, 0.835, 0.690);

// Pass 1: map a squeezed-space uv back to original-space uv for sampling.
// Squeezing horizontally means the squeezed frame covers a narrower slice
// of horizontal content per unit uv, i.e. sampling must widen in x.
vec2 squeeze(vec2 uv, float ratio) {
    vec2 centered = uv - 0.5;
    centered.x *= ratio;
    return centered + 0.5;
}

// Pass 3: inverse of squeeze(), stretches the optically-processed image
// back out so it displays correctly on a normal (desqueezed) viewport.
vec2 desqueeze(vec2 uv, float ratio) {
    vec2 centered = uv - 0.5;
    centered.x /= ratio;
    return centered + 0.5;
}

// Pass 2a: horizontal streak flare, evaluated in squeezed space where the
// cylindrical element's reflections are actually horizontal.
vec3 streakInSqueezedSpace(vec2 squeezedUv, vec2 squeezedSource, vec3 baseColor) {
    float distFromSource = abs(squeezedUv.x - squeezedSource.x);
    float rowProximity = 1.0 - smoothstep(0.0, 0.04, abs(squeezedUv.y - squeezedSource.y));
    float streakFalloff = exp(-distFromSource * 3.0);
    return STREAK_GOLD * streakFalloff * rowProximity * u_flare_intensity;
}

// Pass 2b: mumps-style center pinch, applied in squeezed space.
vec2 mumpsWarp(vec2 squeezedUv) {
    vec2 centered = squeezedUv - 0.5;
    float radius = length(centered);
    float warp = -u_mumps_strength * smoothstep(0.4, 0.0, radius);
    centered.x *= 1.0 + warp;
    return centered + 0.5;
}

// Pass 2c: veiling glare haze, applied in squeezed space.
vec3 glareInSqueezedSpace(vec2 squeezedUv, vec2 squeezedSource, vec3 baseColor) {
    float distToSource = distance(squeezedUv, squeezedSource);
    float proximity = exp(-distToSource * 1.2);
    return VEILING_HAZE * u_glare_strength * proximity;
}

void main() {
    // --- Pass 3 is expressed first here because we render output-space
    // pixels and must look up where they came from in squeezed space. ---
    vec2 outputUv = v_uv;
    vec2 squeezedUv = squeeze(outputUv, u_squeeze_ratio);

    if (squeezedUv.x < 0.0 || squeezedUv.x > 1.0 || squeezedUv.y < 0.0 || squeezedUv.y > 1.0) {
        fragColor = vec4(0.0, 0.0, 0.0, 1.0);
        return;
    }

    // --- Pass 2: optical effects evaluated at the squeezed coordinate. ---
    vec2 warpedSqueezedUv = mumpsWarp(squeezedUv);
    vec2 squeezedSource = squeeze(u_source_position, u_squeeze_ratio);

    // --- Pass 1: the actual scene sample, taken through the squeeze
    // mapping so the source content is correctly compressed horizontally. ---
    vec3 baseColor = texture(u_color, clamp(warpedSqueezedUv, 0.0, 1.0)).rgb;

    vec3 withStreak = baseColor + streakInSqueezedSpace(squeezedUv, squeezedSource, baseColor);
    vec3 withGlare = withStreak + glareInSqueezedSpace(squeezedUv, squeezedSource, withStreak);

    fragColor = vec4(withGlare, 1.0);
}
