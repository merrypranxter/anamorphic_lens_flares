#!/usr/bin/env python3
"""Apply or remove a 2x anamorphic squeeze to video using FFmpeg.

Three modes:
  squeeze    - compress spherical footage horizontally (simulate what an
               anamorphic lens does optically at capture time)
  desqueeze  - stretch squeezed footage horizontally back to normal
               proportions (what happens in projection/post for footage
               actually shot anamorphic)
  fake-anamorphic - the "fake anamorphic" workflow: squeeze spherical
               footage, hand off to optical-effects tooling in the
               squeezed domain (anamorphic_flare_generator.py,
               oval_bokeh_renderer.py), then desqueeze -- matching the
               three-pass pipeline in shaders/anamorphic_squeeze_sim.frag.

Requires ffmpeg on PATH.

Usage:
    python squeeze_desqueeze.py squeeze input.mp4 output.mp4 --ratio 2.0
    python squeeze_desqueeze.py desqueeze input.mp4 output.mp4 --ratio 2.0
    python squeeze_desqueeze.py fake-anamorphic input.mp4 output.mp4 \\
        --ratio 2.0 --effects-cmd "python anamorphic_flare_generator.py {in} {out}"
"""

from __future__ import annotations

import argparse
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path


def probe_resolution(path: str) -> tuple[int, int]:
    cmd = [
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height",
        "-of", "csv=p=0", path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    width_str, height_str = result.stdout.strip().split(",")
    return int(width_str), int(height_str)


def run_ffmpeg(args: list[str]) -> None:
    cmd = ["ffmpeg", "-y", *args]
    print("Running:", " ".join(shlex.quote(a) for a in cmd))
    subprocess.run(cmd, check=True)


def squeeze_video(input_path: str, output_path: str, ratio: float) -> None:
    """Compress horizontally by `ratio`: new_width = width / ratio."""
    width, height = probe_resolution(input_path)
    new_width = max(int(round(width / ratio)), 2)
    new_width -= new_width % 2  # keep even for most codecs

    run_ffmpeg([
        "-i", input_path,
        "-vf", f"scale={new_width}:{height}:flags=lanczos",
        "-c:a", "copy",
        output_path,
    ])


def desqueeze_video(input_path: str, output_path: str, ratio: float) -> None:
    """Stretch horizontally by `ratio`: new_width = width * ratio."""
    width, height = probe_resolution(input_path)
    new_width = max(int(round(width * ratio)), 2)
    new_width -= new_width % 2

    run_ffmpeg([
        "-i", input_path,
        "-vf", f"scale={new_width}:{height}:flags=lanczos",
        "-c:a", "copy",
        output_path,
    ])


def fake_anamorphic_workflow(input_path: str, output_path: str, ratio: float, effects_cmd: str | None) -> None:
    """Squeeze -> apply optical effects in squeezed space -> desqueeze.

    This mirrors the real anamorphic post pipeline: optical artifacts
    (streak flare, oval bokeh, mumps) are physically formed by the lens
    while the image is in its squeezed state, not after desqueezing.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        squeezed_path = str(Path(tmpdir) / "squeezed.mp4")
        effected_path = str(Path(tmpdir) / "effected.mp4")

        print("Pass 1/3: squeezing...")
        squeeze_video(input_path, squeezed_path, ratio)

        if effects_cmd:
            print("Pass 2/3: applying optical effects in squeezed space...")
            cmd = effects_cmd.format(**{"in": squeezed_path, "out": effected_path})
            subprocess.run(shlex.split(cmd), check=True)
        else:
            print("Pass 2/3: no --effects-cmd given, skipping optical effects pass.")
            effected_path = squeezed_path

        print("Pass 3/3: desqueezing...")
        desqueeze_video(effected_path, output_path, ratio)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["squeeze", "desqueeze", "fake-anamorphic"])
    parser.add_argument("input", help="Input video path")
    parser.add_argument("output", help="Output video path")
    parser.add_argument("--ratio", type=float, default=2.0, help="Squeeze ratio (default 2.0)")
    parser.add_argument(
        "--effects-cmd", default=None,
        help="Shell command template for fake-anamorphic mode's optical effects pass, "
             "using {in} and {out} placeholders for the squeezed/effected video paths",
    )
    args = parser.parse_args()

    if args.ratio <= 0:
        sys.exit("--ratio must be positive")

    if args.mode == "squeeze":
        squeeze_video(args.input, args.output, args.ratio)
    elif args.mode == "desqueeze":
        desqueeze_video(args.input, args.output, args.ratio)
    else:
        fake_anamorphic_workflow(args.input, args.output, args.ratio, args.effects_cmd)

    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
