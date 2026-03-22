"""Step 6: Video generation using Kling v2.6 motion-control."""

from __future__ import annotations

import logging
import subprocess
import time
from pathlib import Path

import fal_client
import requests

from backend.config import KLING_VIDEO_MODEL, POSES_DIR, get_pose_prompt

logger = logging.getLogger(__name__)

MAX_FILE_SIZE_MB = 95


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


def _download_video(url: str, output_path: str | Path) -> Path:
    output_path = Path(output_path)
    resp = requests.get(url, timeout=300, stream=True)
    resp.raise_for_status()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "wb") as f:
        for chunk in resp.iter_content(chunk_size=8192):
            f.write(chunk)
    return output_path


def _compress_if_needed(video_path: Path) -> Path:
    """Compress video if it exceeds MAX_FILE_SIZE_MB."""
    size_mb = video_path.stat().st_size / (1024 * 1024)
    if size_mb <= MAX_FILE_SIZE_MB:
        return video_path

    logger.info("Compressing %s (%.1f MB)", video_path.name, size_mb)
    compressed = video_path.with_suffix(".compressed.mp4")
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(video_path),
            "-c:v", "libx264", "-crf", "23", "-preset", "medium",
            "-vf", "scale=1080:-2",
            "-c:a", "aac", "-b:a", "128k",
            str(compressed),
        ],
        check=True, capture_output=True,
    )
    video_path.unlink()
    compressed.rename(video_path)
    return video_path


def _get_pose_ref_path(avatar_name: str, lighting: str, pose: str) -> Path | None:
    """Find the pose reference video."""
    path = POSES_DIR / avatar_name / lighting / f"{avatar_name}_{lighting}_{pose}.mp4"
    return path if path.exists() else None


def generate_video(
    avatar_name: str,
    image_path: str | Path,
    lighting: str,
    pose: str,
    output_path: str | Path,
) -> Path:
    """Generate a single pose video using Kling v2.6.

    Returns path to the generated video.
    """
    logger.info("Generating video: %s %s %s", avatar_name, lighting, pose)

    pose_ref = _get_pose_ref_path(avatar_name, lighting, pose)
    if not pose_ref:
        raise FileNotFoundError(
            f"Pose reference not found: {avatar_name}/{lighting}/{pose}"
        )

    image_url = _upload_file(image_path)
    video_url = _upload_file(pose_ref)

    prompt = get_pose_prompt(avatar_name, pose)

    result = fal_client.subscribe(
        KLING_VIDEO_MODEL,
        arguments={
            "image_url": image_url,
            "video_url": video_url,
            "character_orientation": "image",
            "keep_original_sound": False,
            "prompt": prompt,
        },
        with_logs=True,
    )

    result_url = result.get("video", {}).get("url")
    if not result_url:
        raise RuntimeError("No video returned from generation")

    output_file = _download_video(result_url, output_path)
    output_file = _compress_if_needed(output_file)
    logger.info("Generated video saved to %s", output_file)
    return output_file
