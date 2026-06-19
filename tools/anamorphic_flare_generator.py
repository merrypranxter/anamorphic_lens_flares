#!/usr/bin/env python3
"""Generate anamorphic flare overlays from point source images.

Takes an HDR (or regular, with --threshold) image, finds bright point
sources, and renders a flare overlay combining a horizontal streak, the
signature blue-line streak, and a veiling glare wash -- the three effects
implemented in shaders/horizontal_streak_flare.frag,
shaders/anamorphic_blue_line.frag, and shaders/veiling_glare.frag,
reproduced here as a standalone CPU/numpy pipeline for offline use.

Usage:
    python anamorphic_flare_generator.py input.hdr output.png \\
        --threshold 0.9 --streak-length 0.35 --intensity 1.0
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass

import numpy as np
from PIL import Image


@dataclass
class PointSource:
    x: int
    y: int
    brightness: float


def load_image_linear(path: str) -> np.ndarray:
    """Load an image and return float32 RGB in [0, 1] linear-ish space."""
    img = Image.open(path).convert("RGB")
    arr = np.asarray(img, dtype=np.float32) / 255.0
    return arr


def find_point_sources(image: np.ndarray, threshold: float, max_sources: int = 8) -> list[PointSource]:
    """Find bright point sources via simple luminance thresholding + peak picking."""
    luminance = image[..., 0] * 0.2126 + image[..., 1] * 0.7152 + image[..., 2] * 0.0722
    mask = luminance >= threshold

    sources: list[PointSource] = []
    working = luminance.copy()
    working[~mask] = 0.0

    h, w = working.shape
    suppress_radius = max(h, w) // 20 or 1

    for _ in range(max_sources):
        peak_idx = np.argmax(working)
        py, px = np.unravel_index(peak_idx, working.shape)
        brightness = working[py, px]
        if brightness <= 0.0:
            break
        sources.append(PointSource(x=int(px), y=int(py), brightness=float(brightness)))

        y0, y1 = max(0, py - suppress_radius), min(h, py + suppress_radius)
        x0, x1 = max(0, px - suppress_radius), min(w, px + suppress_radius)
        working[y0:y1, x0:x1] = 0.0

    return sources


def render_horizontal_streak(shape: tuple[int, int], source: PointSource, streak_length: float, intensity: float) -> np.ndarray:
    """Layered horizontal streak: blue core wrapped in a gold/amber bloom."""
    h, w = shape
    streak = np.zeros((h, w, 3), dtype=np.float32)

    gold = np.array([1.0, 0.667, 0.2], dtype=np.float32)
    blue = np.array([0.2, 0.4, 1.0], dtype=np.float32)

    xs = np.arange(w, dtype=np.float32)
    dist_x = np.abs(xs - source.x) / w

    layer_count = 6
    for layer in range(layer_count):
        t = layer / max(layer_count - 1, 1)
        sigma = max(streak_length * t, 1e-3)
        falloff = np.exp(-dist_x / sigma)
        tint = (1.0 - t) * blue + t * gold

        row_profile = np.zeros(h, dtype=np.float32)
        row_sigma = max(h * 0.01 * (1.0 + layer * 0.5), 1.0)
        ys = np.arange(h, dtype=np.float32)
        row_profile = np.exp(-((ys - source.y) ** 2) / (2.0 * row_sigma ** 2))

        layer_img = np.outer(row_profile, falloff)[..., None] * tint[None, None, :]
        streak += layer_img * source.brightness * intensity * (1.0 - t * 0.5)

    return streak


def render_blue_line(shape: tuple[int, int], source: PointSource, intensity: float) -> np.ndarray:
    """Sharp, thin blue-violet line through the source, spanning the frame width."""
    h, w = shape
    line = np.zeros((h, w, 3), dtype=np.float32)

    line_width = max(h * 0.003, 1.0)
    ys = np.arange(h, dtype=np.float32)
    row_profile = np.exp(-((ys - source.y) ** 2) / (2.0 * line_width ** 2))

    xs = np.arange(w, dtype=np.float32)
    dist_x = np.abs(xs - source.x) / w
    edge_falloff = np.clip(1.0 - dist_x / 0.9, 0.0, 1.0)

    blue = np.array([0.2, 0.4, 1.0], dtype=np.float32)
    profile_2d = np.outer(row_profile, edge_falloff)
    line = profile_2d[..., None] * blue[None, None, :] * source.brightness * intensity

    return line


def render_veiling_glare(shape: tuple[int, int], sources: list[PointSource], strength: float) -> np.ndarray:
    """Diffuse warm haze, stronger near bright sources but present across the frame."""
    h, w = shape
    haze_color = np.array([0.910, 0.835, 0.690], dtype=np.float32)

    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    glare = np.zeros((h, w), dtype=np.float32)

    for source in sources:
        dist = np.sqrt(((xs - source.x) / w) ** 2 + ((ys - source.y) / h) ** 2)
        glare += source.brightness * np.exp(-dist * 1.5)

    glare = 0.15 + 0.85 * np.clip(glare, 0.0, 1.0)
    return glare[..., None] * haze_color[None, None, :] * strength


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="Path to input HDR/bright-source image")
    parser.add_argument("output", help="Path to write the flare overlay")
    parser.add_argument("--threshold", type=float, default=0.85, help="Luminance threshold for point-source detection")
    parser.add_argument("--streak-length", type=float, default=0.3, help="Streak half-length, fraction of frame width")
    parser.add_argument("--intensity", type=float, default=1.0, help="Overall flare intensity multiplier")
    parser.add_argument("--glare-strength", type=float, default=0.3, help="Veiling glare strength")
    parser.add_argument("--max-sources", type=int, default=4, help="Maximum number of point sources to flare")
    args = parser.parse_args()

    image = load_image_linear(args.input)
    h, w = image.shape[:2]

    sources = find_point_sources(image, args.threshold, args.max_sources)
    if not sources:
        print(f"No point sources found above threshold {args.threshold}; lower --threshold.")
        return

    overlay = np.zeros((h, w, 3), dtype=np.float32)
    for source in sources:
        overlay += render_horizontal_streak((h, w), source, args.streak_length, args.intensity)
        overlay += render_blue_line((h, w), source, args.intensity)

    overlay += render_veiling_glare((h, w), sources, args.glare_strength)

    composited = np.clip(image + overlay, 0.0, 1.0)
    out_img = Image.fromarray((composited * 255.0).astype(np.uint8))
    out_img.save(args.output)
    print(f"Wrote flare overlay with {len(sources)} source(s) to {args.output}")


if __name__ == "__main__":
    main()
