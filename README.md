# anamorphic_lens_flares

A repository dedicated to the horizontal streak light blooms and oval bokeh characteristic of anamorphic lenses. These lenses squeeze the image horizontally by 2x during capture, requiring a corresponding desqueeze in post. The optical artifacts — horizontal flares, oval bokeh, breathing focus — are some of the most cinematic visual effects in existence.

## The Aesthetic

- **Horizontal streak flares**: Light sources bloom into long horizontal lines, often with layered color fringes
- **Oval/breathing bokeh**: Out-of-focus highlights are oval (stretched horizontally) and change shape as focus shifts
- **Anamorphic streak artifacts**: The "blue line" streak across the frame from strong point sources
- **Barrel distortion**: Slight horizontal squeeze distortion at frame edges, creating a cylindrical feel
- **Focus breathing**: The image appears to zoom slightly as focus changes, because the anamorphic element moves
- **Lens cap flare**: The distinctive circular ring flare when the sun hits the lens at the right angle
- **Veiling glare**: A hazy, washed-out look from internal reflections in the anamorphic element

## Core Concepts

- **Squeeze ratio**: Anamorphic lenses typically squeeze 2x horizontally. The optical formula creates this by using a cylindrical lens element that only compresses one axis.
- **Cylindrical optics**: A standard lens is rotationally symmetric. An anamorphic lens has a cylindrical (or more complex) front element that behaves differently in X and Y.
- **Bokeh aspect ratio**: The out-of-focus circle of confusion is not a circle — it's an ellipse with a 2:1 aspect ratio (or whatever the squeeze ratio is). When the lens is out of focus, the anamorphic element dominates the blur shape.
- **Flare streak mechanism**: Horizontal flares come from light reflecting off the cylindrical lens surfaces and creating an extended streak. The length of the streak is proportional to the brightness of the source and the number of lens elements.
- **Anamorphic mumps**: A distortion where the center of the image is slightly squeezed more than the edges, causing faces to look "puffy" in the center. This is a defect that has become an aesthetic.

## Repository Structure

```
├── shaders/
│   ├── horizontal_streak_flare.frag    # Classic anamorphic light streak
│   ├── oval_bokeh.frag                 # Elliptical out-of-focus highlights
│   ├── anamorphic_blue_line.frag       # The signature blue streak flare
│   ├── lens_cap_ring_flare.frag        # Circular ring flare from lens reflections
│   ├── veiling_glare.frag              # Hazy atmospheric wash from internal reflections
│   ├── anamorphic_mumps.frag           # Center-pinch distortion characteristic of anamorphic lenses
│   └── anamorphic_squeeze_sim.frag     # Full 2x squeeze + desqueeze pipeline
├── notebooks/
│   ├── anamorphic_lens_simulator.ipynb  # Simulate a cylindrical lens optical system
│   ├── bokeh_shape_generator.ipynb      # Generate anamorphic bokeh kernels from lens parameters
│   └── flare_streak_analyzer.ipynb      # Analyze the physics of horizontal streak formation
├── tools/
│   ├── anamorphic_flare_generator.py    # Generate anamorphic flare overlays from point sources
│   ├── oval_bokeh_renderer.py           # Render oval bokeh from depth maps and HDR images
│   ├── squeeze_desqueeze.py             # Apply or remove 2x anamorphic squeeze to video
│   └── lens_reflection_profiler.py      # Measure lens reflection patterns from real footage
├── references/
│   ├── anamorphic_lens_history.md       # History of anamorphic lenses (CinemaScope, Panavision, Hawk)
│   ├── cylindrical_optics.md            # Physics of cylindrical and toric lens elements
│   ├── anamorphic_cinematography.md     # How cinematographers use anamorphic artifacts intentionally
│   └── lens_flare_optics.md             # The optical physics of lens flare and ghosting
├── gallery/
│   └── (output renders)
└── README.md
```

## File Contents

### shaders/horizontal_streak_flare.frag
The classic anamorphic light streak. Point sources bloom into long horizontal lines with a layered internal structure. The shader uses a Gaussian blur in the X direction only, with multiple passes to create the "layered" look. The streak color is typically warm (gold/amber) with a cool (blue) core. Uniforms: `u_flare_intensity`, `u_streak_length`, `u_source_position`, `u_layer_count`.

### shaders/oval_bokeh.frag
Out-of-focus highlights are not circles — they are ellipses stretched horizontally by the squeeze ratio. The shader simulates a depth-of-field effect where the bokeh kernel is an ellipse. The aspect ratio of the ellipse changes with focus distance ("breathing"). Uniforms: `u_focus_plane`, `u_aperture`, `u_squeeze_ratio`.

### shaders/anamorphic_blue_line.frag
The signature "blue line" streak that appears across the frame from strong point sources. This is a specific type of flare that appears as a sharp, thin horizontal line, often with a blue/violet tint. The shader creates a thin, bright horizontal line through the light source, with chromatic separation.

### shaders/lens_cap_ring_flare.frag
When the sun hits a lens at a specific angle, a circular ring appears. In anamorphic lenses, this ring is often elliptical. The shader creates a circular/elliptical ring flare with internal reflections, giving the "lens cap" or "donut" flare look.

### shaders/veiling_glare.frag
A hazy, washed-out look that reduces contrast and adds a dreamy atmosphere. This comes from internal reflections in the anamorphic element scattering light across the image. The shader adds a subtle, uniform brightness increase with a color tint (usually warm).

### shaders/anamorphic_mumps.frag
The "mumps" distortion: the center of the image is squeezed slightly more than the edges, creating a subtle pincushion in the center that transitions to barrel at the edges. This is a geometric distortion that real anamorphic lenses exhibit. The shader uses a radial warp that is non-uniform.

### shaders/anamorphic_squeeze_sim.frag
A full pipeline that simulates the 2x horizontal squeeze and desqueeze. Pass 1 squeezes the image horizontally. Pass 2 applies the optical effects (flare, bokeh, distortion) in the squeezed space. Pass 3 desqueezes back. This is how real anamorphic post-production works.

### notebooks/anamorphic_lens_simulator.ipynb
Simulates a simplified cylindrical lens system using ray tracing. Shows how the cylindrical element creates the squeeze, how off-axis rays create the streak flare, and how the bokeh ellipse forms. Users can adjust the lens curvature, thickness, and refractive index.

### notebooks/bokeh_shape_generator.ipynb
Generates anamorphic bokeh kernels from lens parameters. Input: squeeze ratio, aperture shape, number of aperture blades. Output: a 2D bokeh kernel image that can be used in convolution-based depth of field. The kernel is elliptical and can have blade notches.

### notebooks/flare_streak_analyzer.ipynb
Analyzes the physics of horizontal streak formation. Models the streak as the convolution of a point source with a horizontal line spread function (LSF). The LSF is derived from the cylindrical lens surface reflections. Users can see how lens coatings and element count affect the streak.

### tools/anamorphic_flare_generator.py
Generates anamorphic flare overlays from point source images. Input: an HDR image with bright point sources. Output: a flare overlay with horizontal streaks, blue lines, and veiling glare. The tool uses the actual pixel brightness to drive the flare intensity.

### tools/oval_bokeh_renderer.py
Renders oval bokeh from depth maps and HDR images. Uses the bokeh kernels generated by the notebook. The tool can process video frames to create anamorphic depth-of-field with proper oval bokeh and focus breathing.

### tools/squeeze_desqueeze.py
Applies or removes a 2x anamorphic squeeze to video. Uses FFmpeg with proper scaling. Can also apply the "anamorphic look" to spherical footage by squeezing, adding optical effects, and desqueezing — the "fake anamorphic" workflow.

### tools/lens_reflection_profiler.py
Analyzes real footage to measure the lens reflection patterns (flare, ghosting, veiling glare). Outputs a "flare profile" that can be used to match the shader parameters to a specific lens.

## Design Prompts

- **"Create an anamorphic lens flare shader that responds to the brightness of the input. The brightest point in the image should generate a horizontal streak that spans the entire frame, with secondary internal reflections creating fainter streaks. The bokeh should be oval and the overall image should feel like a 1970s Panavision film."**
- **"Design a 'broken anamorphic' shader where the squeeze ratio is inconsistent across the frame — 2x in the center, 1.5x at the edges. The result should be a geometrically unstable image that feels like a lens about to shatter."**
- **"Build a night city scene where every streetlight has an anamorphic flare. The flares should have the blue line streak, the oval bokeh should appear in the rain puddles, and the overall image should have veiling glare that washes out the blacks into a deep blue."**

## References
- Panavision C-Series and E-Series anamorphic lens specifications
- Hawk anamorphic lenses (Vantage Film)
- Kowa Prominar anamorphic lenses (vintage Japanese)
- Cooke anamorphic/i lenses (modern "Cooke look" with anamorphic)
- "The Cinematic Look: Anamorphic Lenses" by Matthew Duclos
- CinemaScope history (20th Century Fox, 1953)
- "Anamorphic Lenses: The Key to Widescreen Cinematography" by John G. Fray

## Color Palette
- **Anamorphic gold**: `#FFAA33` (the warm streak flare)
- **Anamorphic blue**: `#3366FF` (the signature blue line streak)
- **CinemaScope amber**: `#FF8800` (the amber tint of vintage anamorphic coatings)
- **Panavision green**: `#44AA66` (the subtle green bias of Panavision lenses)
- **Veiling haze**: `#E8D5B0` (the warm, washed-out look of veiling glare)

## Mood
Every light becomes a sword. The night is horizontal. The city is a blade of gold and blue. The lens is a cathedral, and every photon is a stained glass window. This is the look of cinema itself.
