#!/usr/bin/env python3
"""Render oval bokeh from depth maps and HDR images.

Builds elliptical (anamorphic) bokeh kernels per the model in
shaders/oval_bokeh.frag and notebooks/bokeh_shape_generator.ipynb, then
convolves them across an image using a depth map to drive per-pixel blur
radius. Supports focus breathing (the bokeh aspect ratio drifting with
defocus amount) and can process a directory of video frames.

Usage:
    python oval_bokeh_renderer.py color.png depth.png output.png \\
        --focus-plane 0.4 --aperture 0.04 --squeeze-ratio 2.0
"""

from __future__ import annotations

import argparse
import os

import numpy as np
from PIL import Image
from scipy.signal import fftconvolve


def make_oval_bokeh_kernel(radius_px: int, squeeze_ratio: float, blades: int = 0) -> np.ndarray:
    """Elliptical bokeh kernel: a disc stretched horizontally by squeeze_ratio.

    If blades > 0, the disc is faceted into a polygon with that many sides
    (matching physical aperture blade count) before being stretched.
    """
    size = max(int(radius_px * 2 * squeeze_ratio) | 1, 3)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    cy = cx = size / 2.0

    dx = (xx - cx) / max(squeeze_ratio, 1e-4)
    dy = yy - cy
    dist = np.sqrt(dx ** 2 + dy ** 2)

    kernel = (dist <= radius_px).astype(np.float32)

    if blades >= 3:
        angle = np.arctan2(dy, dx)
        blade_angle = np.pi / blades
        local_angle = np.mod(angle + blade_angle, 2 * blade_angle) - blade_angle
        blade_radius = radius_px * np.cos(blade_angle) / np.cos(local_angle)
        kernel = (dist <= blade_radius).astype(np.float32)

    total = kernel.sum()
    if total > 0:
        kernel /= total
    return kernel


def breathing_squeeze_ratio(base_ratio: float, defocus: float, breathing_amount: float = 0.15) -> float:
    """Aspect ratio drift with defocus, matching the breathingSqueeze() in oval_bokeh.frag."""
    return base_ratio + defocus * breathing_amount


def render_bokeh(
    color: np.ndarray,
    depth: np.ndarray,
    focus_plane: float,
    aperture: float,
    squeeze_ratio: float,
    blades: int,
    depth_buckets: int = 8,
) -> np.ndarray:
    """Layered depth-of-field: bucket pixels by defocus amount and blend
    per-bucket convolutions, each with its own kernel radius and aspect
    ratio (to approximate breathing without per-pixel kernel evaluation).
    """
    h, w = depth.shape
    defocus = np.abs(depth - focus_plane)
    max_radius_px = int(aperture * max(h, w))

    result = color.copy()
    bucket_edges = np.linspace(0.0, defocus.max() + 1e-6, depth_buckets + 1)

    for i in range(depth_buckets):
        lo, hi = bucket_edges[i], bucket_edges[i + 1]
        bucket_mask = (defocus >= lo) & (defocus < hi)
        if not bucket_mask.any():
            continue

        bucket_defocus = (lo + hi) / 2.0
        radius_px = max(int(bucket_defocus * max_radius_px), 0)
        if radius_px < 1:
            continue

        squeeze = breathing_squeeze_ratio(squeeze_ratio, bucket_defocus)
        kernel = make_oval_bokeh_kernel(radius_px, squeeze, blades)

        blurred = np.stack(
            [fftconvolve(color[..., c], kernel, mode="same") for c in range(color.shape[-1])],
            axis=-1,
        )
        result = np.where(bucket_mask[..., None], blurred, result)

    return np.clip(result, 0.0, 1.0)


def process_video_frames(
    color_dir: str,
    depth_dir: str,
    output_dir: str,
    focus_plane: float,
    aperture: float,
    squeeze_ratio: float,
    blades: int,
) -> None:
    """Process a directory of matching color/depth frame pairs."""
    os.makedirs(output_dir, exist_ok=True)
    frame_names = sorted(os.listdir(color_dir))

    for name in frame_names:
        color_path = os.path.join(color_dir, name)
        depth_path = os.path.join(depth_dir, name)
        if not os.path.exists(depth_path):
            print(f"Skipping {name}: no matching depth frame")
            continue

        color = np.asarray(Image.open(color_path).convert("RGB"), dtype=np.float32) / 255.0
        depth = np.asarray(Image.open(depth_path).convert("L"), dtype=np.float32) / 255.0

        out = render_bokeh(color, depth, focus_plane, aperture, squeeze_ratio, blades)
        Image.fromarray((out * 255.0).astype(np.uint8)).save(os.path.join(output_dir, name))
        print(f"Rendered {name}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("color", help="Path to color image, or directory of frames with --video")
    parser.add_argument("depth", help="Path to depth map, or directory of depth frames with --video")
    parser.add_argument("output", help="Path to output image, or output directory with --video")
    parser.add_argument("--focus-plane", type=float, default=0.4, help="Normalized focus distance, [0,1]")
    parser.add_argument("--aperture", type=float, default=0.04, help="Aperture size, fraction of frame's longest side")
    parser.add_argument("--squeeze-ratio", type=float, default=2.0, help="Bokeh ellipse aspect ratio")
    parser.add_argument("--blades", type=int, default=0, help="Aperture blade count (0 = round)")
    parser.add_argument("--video", action="store_true", help="Treat color/depth/output as frame directories")
    args = parser.parse_args()

    if args.video:
        process_video_frames(args.color, args.depth, args.output, args.focus_plane, args.aperture, args.squeeze_ratio, args.blades)
        return

    color = np.asarray(Image.open(args.color).convert("RGB"), dtype=np.float32) / 255.0
    depth = np.asarray(Image.open(args.depth).convert("L"), dtype=np.float32) / 255.0

    result = render_bokeh(color, depth, args.focus_plane, args.aperture, args.squeeze_ratio, args.blades)
    Image.fromarray((result * 255.0).astype(np.uint8)).save(args.output)
    print(f"Wrote oval bokeh render to {args.output}")


if __name__ == "__main__":
    main()
