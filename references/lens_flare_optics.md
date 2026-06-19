# Lens Flare Optics

The general optical physics of lens flare and ghosting, and how the
anamorphic case specializes it.

## What Flare Actually Is

A camera lens is a stack of glass (or glass-and-air) surfaces, each of
which is only *mostly* transparent — every surface reflects a small
percentage of incident light (typically 0.1%–1% per surface even with
modern anti-reflective coatings). When a bright source is in or near the
frame, the light that *doesn't* pass straight through to the sensor
bounces between surfaces before eventually reaching the image plane
anyway, arriving at the wrong position and with the wrong intensity
profile. That stray light is flare.

Two related but distinct phenomena fall under "flare":

- **Ghosting**: discrete, localized blobs of light — bright spots, rings,
  polygons (echoing the aperture blade shape) — each corresponding to one
  specific reflection path through the lens. Ghosts appear in a line
  through the optical center, on the side of frame center opposite the
  source, often in a repeating chain shrinking toward center.
- **Veiling glare**: the aggregate, diffuse scattering from *all* the
  minor reflection and scatter paths combined — it doesn't localize into
  a shape, but instead lifts the brightness floor and reduces contrast
  across the whole frame or a large region of it.

## Why More Elements Means More Flare

Flare intensity and complexity scale with the number of air-glass
surfaces in the lens (each surface is a potential reflection point), and
with element coating quality (lower-quality or vintage coatings reflect a
higher percentage of incident light per surface). A simple lens with few
elements produces sparse, faint ghosting; a complex modern zoom or a
heavily multi-element anamorphic lens produces dense ghost chains and
substantial veiling glare unless very aggressively coated.

## The Ghost Chain Geometry

For a point source at position `S` in frame and an optical center at `C`,
ghosts from internal reflections tend to lie along the line through `S`
and `C`, mirrored through `C` — i.e. a ghost near `S` has a corresponding
ghost near `2C - S`. Real lenses produce a *chain* of ghosts along this
line at varying positions and sizes, because each reflection path
(surface pair) produces a ghost at a slightly different point along the
axis depending on the specific pair of surfaces involved and their
curvatures and spacings.

This is the geometric basis for `shaders/lens_cap_ring_flare.frag`'s ghost
chain: a primary ring opposite the source through center, with secondary
ghosts interpolated along the same axis at shrinking radii.

## The Anamorphic Specialization

In a conventional spherical lens, ghosting tends toward circular or
polygonal shapes (echoing rotationally symmetric or aperture-blade
geometry), and veiling glare scatters roughly isotropically.

The anamorphic cylindrical/toric element changes both:
- **Ghosts elongate or become elliptical** along the squeeze axis,
  because the cylindrical surface's curvature gradient is much steeper in
  one axis than the other (see `cylindrical_optics.md`), so reflected
  light is focused/defocused asymmetrically.
- **A subset of reflections form the horizontal streak and blue line**
  specifically because the cylindrical surface acts almost like a
  one-dimensional waveguide for certain reflection angles — light glances
  along the curved surface and exits smeared into a line rather than
  forming a discrete ghost blob. The "blue line" in particular is
  associated with reflections off the rearmost coated surfaces, where
  coating interference effects bias the reflected spectrum toward blue.
- **Veiling glare is amplified** in many anamorphic designs (especially
  vintage, less-coated glass like Kowa Prominar) because the larger total
  glass volume and additional cylindrical surfaces of the anamorphic
  block add more scattering paths than a comparable spherical lens.

## Practical Flare-Matching Workflow

To match a flare shader's parameters to a specific real lens
(see `tools/lens_reflection_profiler.py`):

1. Shoot a calibration plate: a single bright point source against a dark
   background, at several frame positions and several source intensities.
2. Measure ghost positions relative to the source-to-center axis — this
   calibrates the ghost chain geometry (`u_ghost_count`, spacing).
3. Measure streak length vs. source brightness — streak length should
   scale roughly logarithmically with source intensity for most coated
   anamorphic glass, calibrating `u_streak_length` vs `u_flare_intensity`.
4. Measure the brightness floor lift in shadow regions far from the
   source — this calibrates `u_glare_strength` for the veiling glare pass.
