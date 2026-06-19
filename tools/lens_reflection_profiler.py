#!/usr/bin/env python3
"""Measure lens reflection patterns (flare, ghosting, veiling glare) from real footage.

Implements the calibration workflow described in
references/lens_flare_optics.md: given a sequence of calibration images
(a bright point source shot at varying frame positions and intensities
against a dark background), measure:

  - ghost chain geometry: positions of secondary ghosts relative to the
    source-to-center axis
  - streak length vs. source brightness scaling
  - veiling glare floor lift in shadow regions far from the source

and emit a JSON "flare profile" that can be used to set shader uniforms
(u_streak_length, u_flare_intensity, u_ghost_count, u_glare_strength, etc.)
to match a specific real lens.

Usage:
    python lens_reflection_profiler.py calib_frames/*.png --output profile.json
"""

from __future__ import annotations

import argparse
import glob
import json
from dataclasses import asdict, dataclass

import numpy as np
from PIL import Image


@dataclass
class GhostMeasurement:
    source_pos: tuple[float, float]
    ghost_pos: tuple[float, float]
    ghost_radius: float
    ghost_brightness: float


@dataclass
class StreakMeasurement:
    source_brightness: float
    streak_length: float


@dataclass
class FlareProfile:
    lens_name: str
    ghost_count: int
    avg_ghost_spacing_ratio: float
    streak_length_vs_brightness_slope: float
    streak_length_vs_brightness_intercept: float
    veiling_glare_floor: float
    veiling_glare_falloff: float


def to_luminance(image: np.ndarray) -> np.ndarray:
    return image[..., 0] * 0.2126 + image[..., 1] * 0.7152 + image[..., 2] * 0.0722


def find_brightest_point(luminance: np.ndarray) -> tuple[int, int, float]:
    idx = np.argmax(luminance)
    y, x = np.unravel_index(idx, luminance.shape)
    return int(x), int(y), float(luminance[y, x])


def measure_ghosts(luminance: np.ndarray, source_xy: tuple[int, int], threshold: float = 0.05) -> list[GhostMeasurement]:
    """Find secondary bright blobs along the source-to-center axis.

    Walks outward from the screen center along the axis through the
    source, in both directions, looking for local luminance peaks above
    `threshold` that are not the source itself.
    """
    h, w = luminance.shape
    center = np.array([w / 2.0, h / 2.0])
    source = np.array(source_xy, dtype=np.float64)
    axis = source - center
    axis_len = np.linalg.norm(axis)
    if axis_len < 1e-3:
        return []
    axis_dir = axis / axis_len

    ghosts: list[GhostMeasurement] = []
    steps = 200
    max_extent = axis_len * 2.5

    prev_val = 0.0
    rising = False
    for i in range(steps):
        t = (i / steps) * max_extent
        point = center - axis_dir * t  # walk opposite side from source through center
        px, py = int(round(point[0])), int(round(point[1]))
        if not (0 <= px < w and 0 <= py < h):
            continue

        val = luminance[py, px]
        dist_to_source = np.linalg.norm(point - source)

        if val > prev_val and not rising and val > threshold and dist_to_source > axis_len * 0.1:
            rising = True
        elif val < prev_val and rising:
            rising = False
            ghosts.append(GhostMeasurement(
                source_pos=(float(source[0]) / w, float(source[1]) / h),
                ghost_pos=(float(point[0]) / w, float(point[1]) / h),
                ghost_radius=float(t / max_extent),
                ghost_brightness=float(prev_val),
            ))
        prev_val = val

    return ghosts


def measure_streak_length(luminance: np.ndarray, source_xy: tuple[int, int], floor: float = 0.02) -> float:
    """Walk horizontally from the source until luminance drops below `floor`."""
    h, w = luminance.shape
    x0, y0 = source_xy
    row = luminance[y0, :]

    right_extent = x0
    for x in range(x0, w):
        if row[x] < floor:
            right_extent = x
            break
    else:
        right_extent = w - 1

    return float(abs(right_extent - x0) / w)


def measure_veiling_glare(luminance: np.ndarray, source_xy: tuple[int, int]) -> tuple[float, float]:
    """Fit floor lift and falloff rate of background luminance vs. distance from source."""
    h, w = luminance.shape
    ys, xs = np.mgrid[0:h, 0:w]
    dist = np.sqrt(((xs - source_xy[0]) / w) ** 2 + ((ys - source_xy[1]) / h) ** 2)

    far_mask = dist > 0.6
    if not far_mask.any():
        return 0.0, 0.0

    far_dist = dist[far_mask].ravel()
    far_lum = luminance[far_mask].ravel()

    order = np.argsort(far_dist)
    far_dist, far_lum = far_dist[order], far_lum[order]

    floor = float(np.median(far_lum))

    if len(far_dist) > 10:
        slope, _ = np.polyfit(far_dist, far_lum, 1)
        falloff = float(-slope)
    else:
        falloff = 0.0

    return floor, falloff


def build_profile(frame_paths: list[str], lens_name: str) -> FlareProfile:
    all_ghosts: list[GhostMeasurement] = []
    all_streaks: list[StreakMeasurement] = []
    glare_floors: list[float] = []
    glare_falloffs: list[float] = []

    for path in frame_paths:
        image = np.asarray(Image.open(path).convert("RGB"), dtype=np.float32) / 255.0
        luminance = to_luminance(image)

        source_x, source_y, brightness = find_brightest_point(luminance)
        ghosts = measure_ghosts(luminance, (source_x, source_y))
        streak_length = measure_streak_length(luminance, (source_x, source_y))
        floor, falloff = measure_veiling_glare(luminance, (source_x, source_y))

        all_ghosts.extend(ghosts)
        all_streaks.append(StreakMeasurement(source_brightness=brightness, streak_length=streak_length))
        glare_floors.append(floor)
        glare_falloffs.append(falloff)

    avg_ghost_spacing_ratio = float(np.mean([g.ghost_radius for g in all_ghosts])) if all_ghosts else 0.0

    if len(all_streaks) > 1:
        brightness_arr = np.array([s.source_brightness for s in all_streaks])
        length_arr = np.array([s.streak_length for s in all_streaks])
        slope, intercept = np.polyfit(brightness_arr, length_arr, 1)
    else:
        slope, intercept = 0.0, all_streaks[0].streak_length if all_streaks else 0.0

    return FlareProfile(
        lens_name=lens_name,
        ghost_count=len(all_ghosts) // max(len(frame_paths), 1),
        avg_ghost_spacing_ratio=avg_ghost_spacing_ratio,
        streak_length_vs_brightness_slope=float(slope),
        streak_length_vs_brightness_intercept=float(intercept),
        veiling_glare_floor=float(np.mean(glare_floors)) if glare_floors else 0.0,
        veiling_glare_falloff=float(np.mean(glare_falloffs)) if glare_falloffs else 0.0,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames", nargs="+", help="Calibration frame paths or glob patterns")
    parser.add_argument("--output", default="flare_profile.json", help="Output JSON path")
    parser.add_argument("--lens-name", default="unknown_lens", help="Label for this lens in the profile")
    args = parser.parse_args()

    frame_paths: list[str] = []
    for pattern in args.frames:
        matches = glob.glob(pattern)
        frame_paths.extend(matches if matches else [pattern])

    if not frame_paths:
        raise SystemExit("No calibration frames found.")

    profile = build_profile(frame_paths, args.lens_name)

    with open(args.output, "w") as f:
        json.dump(asdict(profile), f, indent=2)

    print(f"Wrote flare profile for '{args.lens_name}' ({len(frame_paths)} frames) to {args.output}")
    print(json.dumps(asdict(profile), indent=2))


if __name__ == "__main__":
    main()
