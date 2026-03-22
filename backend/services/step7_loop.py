"""Step 7: Seamless video looping using FILM + Kling v2.5 + FFmpeg."""

from __future__ import annotations

import logging
import subprocess
import tempfile
import time
from pathlib import Path

import fal_client
import requests

from backend.config import (
    FILM_MODEL,
    FILM_NUM_FRAMES,
    FILM_FPS,
    KLING_LOOP_MODEL,
    KLING_LOOP_PROMPT,
    KLING_LOOP_NEGATIVE_PROMPT,
    KLING_OUTRO_DURATION,
    INTRO_XFADE,
    OUTRO_XFADE,
)

logger = logging.getLogger(__name__)


def _upload_file(file_path: str | Path, max_retries: int = 3) -> str:
    for attempt in range(1, max_retries + 1):
        try:
            return fal_client.upload_file(str(file_path))
        except Exception as e:
            if attempt == max_retries:
                raise
            logger.warning("Upload attempt %d failed: %s", attempt, e)
            time.sleep(attempt * 10)
    raise RuntimeError("Upload failed")


def _download_file(url: str, output_path: str | Path) -> Path:
    output_path = Path(output_path)
    resp = requests.get(url, timeout=300, stream=True)
    resp.raise_for_status()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "wb") as f:
        for chunk in resp.iter_content(chunk_size=8192):
            f.write(chunk)
    return output_path


def _extract_frame(video_path: Path, frame_num: int, output_path: Path) -> Path:
    """Extract a specific frame from a video."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(video_path),
            "-vf", f"select=eq(n\\,{frame_num})",
            "-frames:v", "1", "-vsync", "vfr",
            str(output_path),
        ],
        check=True, capture_output=True,
    )
    return output_path


def _get_video_info(video_path: Path) -> tuple[int, int, float]:
    """Get video width, height, and duration."""
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=width,height,duration",
            "-show_entries", "format=duration",
            "-of", "csv=p=0",
            str(video_path),
        ],
        capture_output=True, text=True, check=True,
    )
    lines = result.stdout.strip().split("\n")
    parts = lines[0].split(",")
    w, h = int(parts[0]), int(parts[1])
    dur = float(parts[2]) if len(parts) > 2 and parts[2] else 0
    if dur == 0 and len(lines) > 1:
        dur = float(lines[1].strip())
    return w, h, dur


def _crop_scale(input_path: Path, w: int, h: int, output_path: Path) -> Path:
    """Crop and scale video to match target resolution."""
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(input_path),
            "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}",
            "-c:v", "libx264", "-crf", "18", "-preset", "slow",
            "-pix_fmt", "yuv420p",
            str(output_path),
        ],
        check=True, capture_output=True,
    )
    return output_path


def _xfade_join(video_a: Path, video_b: Path, fade_dur: float, offset: float, output_path: Path) -> Path:
    """Join two videos with cross-fade transition."""
    fc = (
        f"[0:v]fps=30[v0];[1:v]fps=30[v1];"
        f"[v0][v1]xfade=transition=fade:duration={fade_dur}:offset={offset}"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(video_a), "-i", str(video_b),
            "-filter_complex", fc,
            "-c:v", "libx264", "-crf", "18", "-preset", "slow",
            "-pix_fmt", "yuv420p",
            str(output_path),
        ],
        check=True, capture_output=True,
    )
    return output_path


def loop_video(
    video_path: str | Path,
    default_video_path: str | Path,
    pose: str,
    output_path: str | Path,
) -> Path:
    """Create a seamlessly looping video.

    For default poses: original → Kling outro → cross-fade back to start.
    For other poses: FILM intro (anchor→first) + original + Kling outro (last→anchor).
    """
    video_path = Path(video_path)
    default_video_path = Path(default_video_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    w, h, duration = _get_video_info(video_path)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)

        # Extract frames
        first_frame = _extract_frame(video_path, 0, tmp / "first.png")
        last_frame = _extract_frame(video_path, -1, tmp / "last.png")
        # For last frame, use a high number and let ffmpeg pick the actual last
        # Re-extract last frame properly
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-sseof", "-0.1", "-i", str(video_path),
                "-frames:v", "1", "-vsync", "vfr",
                str(last_frame),
            ],
            check=True, capture_output=True,
        )

        if pose == "default":
            # Default pose: Kling outro from last → first frame
            last_url = _upload_file(last_frame)
            first_url = _upload_file(first_frame)

            logger.info("Generating Kling outro for default pose")
            result = fal_client.subscribe(
                KLING_LOOP_MODEL,
                arguments={
                    "prompt": KLING_LOOP_PROMPT,
                    "negative_prompt": KLING_LOOP_NEGATIVE_PROMPT,
                    "image_url": last_url,
                    "tail_image_url": first_url,
                    "duration": KLING_OUTRO_DURATION,
                },
                with_logs=False,
            )

            outro_url = result.get("video", {}).get("url")
            if not outro_url:
                raise RuntimeError("No video from Kling outro")

            outro_raw = _download_file(outro_url, tmp / "outro_raw.mp4")
            outro_scaled = _crop_scale(outro_raw, w, h, tmp / "outro.mp4")

            # Xfade: original + outro
            offset = duration - OUTRO_XFADE
            _xfade_join(video_path, outro_scaled, OUTRO_XFADE, offset, output_path)

        else:
            # Non-default: anchor frame from default video
            anchor = _extract_frame(default_video_path, 0, tmp / "anchor.png")

            # FILM intro: anchor → first frame
            anchor_url = _upload_file(anchor)
            first_url = _upload_file(first_frame)

            logger.info("Generating FILM intro")
            film_result = fal_client.subscribe(
                FILM_MODEL,
                arguments={
                    "start_image_url": anchor_url,
                    "end_image_url": first_url,
                    "num_frames": FILM_NUM_FRAMES,
                    "output_type": "video",
                    "fps": FILM_FPS,
                    "include_start": True,
                    "include_end": True,
                    "video_quality": "maximum",
                },
                with_logs=False,
            )

            intro_url = film_result.get("video", {}).get("url")
            if not intro_url:
                raise RuntimeError("No video from FILM intro")

            intro_raw = _download_file(intro_url, tmp / "intro_raw.mp4")
            intro_scaled = _crop_scale(intro_raw, w, h, tmp / "intro.mp4")

            # Kling outro: last frame → anchor
            last_url = _upload_file(last_frame)

            logger.info("Generating Kling outro")
            kling_result = fal_client.subscribe(
                KLING_LOOP_MODEL,
                arguments={
                    "prompt": KLING_LOOP_PROMPT,
                    "negative_prompt": KLING_LOOP_NEGATIVE_PROMPT,
                    "image_url": last_url,
                    "tail_image_url": anchor_url,
                    "duration": KLING_OUTRO_DURATION,
                },
                with_logs=False,
            )

            outro_url = kling_result.get("video", {}).get("url")
            if not outro_url:
                raise RuntimeError("No video from Kling outro")

            outro_raw = _download_file(outro_url, tmp / "outro_raw.mp4")
            outro_scaled = _crop_scale(outro_raw, w, h, tmp / "outro.mp4")

            # 3-way xfade: intro + original + outro
            intro_dur = FILM_NUM_FRAMES / FILM_FPS
            intro_offset = intro_dur - INTRO_XFADE
            joined_intro = _xfade_join(intro_scaled, video_path, INTRO_XFADE, intro_offset, tmp / "joined_intro.mp4")

            _, _, joined_dur = _get_video_info(joined_intro)
            outro_offset = joined_dur - OUTRO_XFADE
            _xfade_join(joined_intro, outro_scaled, OUTRO_XFADE, outro_offset, output_path)

    logger.info("Looped video saved to %s", output_path)
    return output_path
