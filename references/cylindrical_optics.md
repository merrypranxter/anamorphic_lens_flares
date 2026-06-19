# Cylindrical Optics

## Rotational vs. Cylindrical Symmetry

A standard ("spherical") lens element has rotational symmetry: its surface
is a section of a sphere, so it bends light identically regardless of the
azimuthal angle around the optical axis. A point source produces a
circular blur disc when out of focus, and the lens's focal length is the
same in every direction.

A **cylindrical lens element** breaks this symmetry. Its surface is a
section of a cylinder rather than a sphere — curved in one axis (typically
horizontal) and flat in the perpendicular axis. This gives the element two
distinct focal lengths: one for the curved axis, one for the flat axis.

## How the Squeeze Is Formed

An anamorphic lens system places a cylindrical (or compound cylindrical)
element in front of or behind a conventional spherical lens group. Light
traveling in the horizontal plane is refracted by both the cylindrical
element and the spherical group; light traveling in the vertical plane is
refracted only by the spherical group, since the cylindrical element is
optically flat in that axis.

The result: horizontal field of view is compressed relative to vertical
field of view by a fixed ratio — the **squeeze ratio**, conventionally 2x,
though Hawk and others produce 1.3x and 1.5x variants. The image projected
onto the film plane or sensor looks "squeezed," with circles appearing as
vertical ellipses. Desqueezing in projection or post (stretching
horizontally by the same ratio) restores natural proportions.

## Toric and Compound Elements

Pure cylindrical elements are mathematically simple but optically
imperfect — they introduce significant aberration away from the center of
field. Modern anamorphic lenses (Panavision E-Series onward) use **toric**
elements: surfaces with two different radii of curvature along
perpendicular axes (like the surface of a donut, hence "toric"), which
better correct for field curvature and astigmatism while still producing
the anamorphic squeeze.

Many real lens designs use multiple cylindrical/toric elements in front
and rear anamorphic groups, with spherical elements interspersed, to
balance squeeze fidelity against aberration control. This is also where
**anamorphic mumps** originates: the correction is rarely perfect across
the whole field, so the effective squeeze ratio varies slightly from
center to edge.

## Why the Bokeh Becomes an Ellipse

The circle of confusion (CoC) for an out-of-focus point is determined by
the aperture shape as projected through the lens. In a spherical lens,
the aperture (roughly circular, with possible blade facets) is reproduced
faithfully as the CoC shape.

In an anamorphic lens, the cylindrical/toric element compresses the CoC
along the same axis it compresses the image — horizontally. A
circular aperture, viewed through the anamorphic element, projects as a
horizontally-stretched ellipse with the same aspect ratio as the lens's
squeeze factor. This is why anamorphic bokeh is consistently oval at the
*same* ratio as the squeeze (2:1 for a 2x lens), rather than some
independent shape parameter.

## Why the Streak Flare Is Horizontal

The cylindrical surface of the anamorphic element has much greater
curvature gradient along its curved axis than a spherical element does
along any axis. Internal reflections (light bouncing between coated lens
surfaces before reaching the sensor — see `lens_flare_optics.md`) are
guided preferentially along this axis of curvature, smearing the
reflected light into a horizontal line rather than scattering it
symmetrically. The streak length scales with source brightness because
brighter sources push more light into higher-order internal reflections,
which travel further along the cylindrical guide before attenuating.

## Refractive Index and Coating Effects

The strength and color of these effects depends on:
- **Refractive index** of the cylindrical element glass — higher index
  bends light more per unit curvature, producing tighter squeeze for less
  physical curvature (and less aberration), but with different reflection
  characteristics at element surfaces.
- **Anti-reflective coatings** — modern coatings (E-Series onward, Hawk,
  Cooke) suppress internal reflections and reduce streak/glare intensity.
  Vintage and uncoated/under-coated elements (C-Series, Kowa Prominar)
  produce much stronger streaks and veiling glare, which is precisely why
  they remain popular for their "vintage anamorphic" character.
