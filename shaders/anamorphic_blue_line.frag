// anamorphic_blue_line.frag
//
// The signature "blue line" streak: a sharp, thin horizontal line of
// blue/violet light cutting across the entire frame from a strong point
// source. Distinct from horizontal_streak_flare.frag's soft layered bloom --
// this is a hard, narrow line with chromatic separation at its edges.

#version 300 es
precision highp float;

uniform sampler2D u_brightPass;
uniform vec2      u_resolution;
uniform vec2      u_source_position;   // uv coords of triggering source
uniform float     u_source_brightness; // luminance of the source, drives intensity
uniform float     u_line_width;        // line thickness in uv units
uniform float     u_chromatic_spread;  // rgb channel separation, uv units

in vec2 v_uv;
out vec4 fragColor;

const vec3 LINE_BLUE = vec3(0.2, 0.4, 1.0); // #3366FF

// Sharp horizontal line profile: near-binary core with a soft falloff skirt.
float lineProfile(float distFromRow, float width) {
    float core = 1.0 - smoothstep(0.0, width, abs(distFromRow));
    float skirt = exp(-abs(distFromRow) / (width * 4.0)) * 0.15;
    return core + skirt;
}

void main() {
    vec2 uv = v_uv;
    float dy = uv.y - u_source_position.y;

    // Chromatic separation: red and blue channels are sampled at a small
    // horizontal offset from each other to fake a thin spectral fringe.
    float redLine  = lineProfile(dy, u_line_width);
    float blueLine = lineProfile(dy - u_chromatic_spread * 0.3, u_line_width);
    float greenLine = lineProfile(dy + u_chromatic_spread * 0.15, u_line_width);

    vec3 fringe = vec3(redLine * 0.3, greenLine * 0.5, blueLine * 1.0);

    // The line spans the full frame width but fades slightly toward edges
    // far from the source, as real internal reflections lose coherence.
    float distFromSourceX = abs(uv.x - u_source_position.x);
    float edgeFalloff = 1.0 - smoothstep(0.4, 0.9, distFromSourceX);

    vec3 lineColor = LINE_BLUE * fringe * edgeFalloff * u_source_brightness;

    vec3 base = texture(u_brightPass, uv).rgb;
    fragColor = vec4(base + lineColor, 1.0);
}
