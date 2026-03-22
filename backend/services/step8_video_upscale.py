"""Step 8: Video upscale using ByteDance upscaler."""

from __future__ import annotations

import logging
import time
from pathlib import Path

import fal_client
import requests

from backend.config import BYTEDANCE_VIDEO_MODEL, VIDEO_UPSCALE_RESOLUTION, VIDEO_UPSCALE_FPS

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


def _download_video(url: str, output_path: str | Path) -> Path:
    output_path = Path(output_path)
    resp = requests.get(url, timeout=600, stream=True)
    resp.raise_for_status()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "wb") as f:
        for chunk in resp.iter_content(chunk_size=8192):
            f.write(chunk)
    return output_path


def upscale_video(
    video_path: str | Path,
    output_path: str | Path,
    resolution: str = VIDEO_UPSCALE_RESOLUTION,
    fps: str = VIDEO_UPSCALE_FPS,
) -> Path:
    """Upscale a video to 4K using ByteDance upscaler.

    Returns path to the upscaled video.
    """
    logger.info("Upscaling video %s to %s", video_path, resolution)

    video_url = _upload_file(video_path)

    result = fal_client.subscribe(
        BYTEDANCE_VIDEO_MODEL,
        arguments={
            "video_url": video_url,
            "target_resolution": resolution,
            "target_fps": fps,
        },
        with_logs=True,
    )

    result_url = result.get("video", {}).get("url")
    if not result_url:
        raise RuntimeError("No video returned from upscale")

    output_file = _download_video(result_url, output_path)
    logger.info("Upscaled video saved to %s", output_file)
    return output_file
