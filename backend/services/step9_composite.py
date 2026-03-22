"""Step 9: Video composite onto 3840x3840 backgrounds with feathered edges."""

from __future__ import annotations

import logging
import subprocess
from pathlib import Path

from backend.config import BACKGROUNDS_DIR, COMPOSITE_FEATHER, COMPOSITE_TARGET_WIDTH

logger = logging.getLogger(__name__)


def _get_video_info(video_path: Path) -> tuple[int, int, float]:
    """Get width, height, duration."""
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=width,height",
            "-show_entries", "format=duration",
            "-of", "csv=p=0",
            str(video_path),
        ],
        capture_output=True, text=True, check=True,
    )
    lines = result.stdout.strip().split("\n")
    parts = lines[0].split(",")
    w, h = int(parts[0]), int(parts[1])
    dur = float(lines[1].strip()) if len(lines) > 1 else 10.0
    return w, h, dur


def composite_video(
    video_path: str | Path,
    lighting: str,
    output_path: str | Path,
    feather: int = COMPOSITE_FEATHER,
) -> Path:
    """Overlay video onto 3840x3840 background with feathered edges.

    Returns path to the composited video.
    """
    video_path = Path(video_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    bg_filename = "bg_night.png" if lighting == "night" else "bg_day.png"
    bg_path = BACKGROUNDS_DIR / bg_filename

    vid_w, vid_h, duration = _get_video_info(video_path)

    # Scale to target width on 3840x3840 canvas
    scale = COMPOSITE_TARGET_WIDTH / vid_w
    scaled_w = int(vid_w * scale)
    scaled_h = int(vid_h * scale)
    scaled_w += scaled_w % 2
    scaled_h += scaled_h % 2

    # Read bg dimensions
    bg_w, bg_h = 3840, 3840
    offset_x = (bg_w - scaled_w) // 2
    offset_y = bg_h - scaled_h

    # Build filter chain
    vid_chain = f"[1:v]scale={scaled_w}:{scaled_h}:flags=lanczos"

    if feather > 0:
        f = feather
        alpha_expr = (
            f"min(min(X/{f}\\,1)*255\\,"
            f"min(min((W-1-X)/{f}\\,1)\\,"
            f"min(Y/{f}\\,1))*255)"
        )
        vid_chain += (
            f",format=rgba,"
            f"geq=r=r(X\\,Y):g=g(X\\,Y):b=b(X\\,Y):a={alpha_expr}"
        )

    filter_complex = f"{vid_chain}[vid];[0:v][vid]overlay={offset_x}:{offset_y}:shortest=1:format=auto"

    logger.info("Compositing %s onto %s background", video_path.name, lighting)

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-i", str(bg_path),
        "-i", str(video_path),
        "-filter_complex", filter_complex,
        "-c:v", "libx264", "-qp", "0", "-preset", "ultrafast",
        "-pix_fmt", "yuv444p",
        "-t", str(duration),
        str(output_path),
    ]

    subprocess.run(cmd, check=True, capture_output=True)
    logger.info("Composited video saved to %s", output_path)
    return output_path
