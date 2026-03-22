"""Step 5: Image upscale using SeedVR."""

from __future__ import annotations

import logging
import time
from pathlib import Path

import fal_client
import requests
from PIL import Image

from backend.config import (
    SEEDVR_IMAGE_MODEL,
    UPSCALE_FACTOR,
    UPSCALE_NOISE_SCALE,
    TARGET_IMAGE_WIDTH,
    TARGET_IMAGE_HEIGHT,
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


def _download_image(url: str, output_path: str | Path, max_retries: int = 3) -> Path:
    output_path = Path(output_path)
    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.get(url, timeout=120)
            resp.raise_for_status()
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(resp.content)
            return output_path
        except Exception as e:
            if attempt == max_retries:
                raise
            logger.warning("Download attempt %d failed: %s", attempt, e)
            time.sleep(attempt * 5)
    raise RuntimeError("Download failed")


def upscale_image(
    image_path: str | Path,
    output_path: str | Path,
) -> Path:
    """Upscale image with SeedVR then resize to target dimensions (2352x3504).

    Returns path to the upscaled image.
    """
    logger.info("Upscaling %s", image_path)

    image_url = _upload_file(image_path)

    result = fal_client.subscribe(
        SEEDVR_IMAGE_MODEL,
        arguments={
            "image_url": image_url,
            "upscale_factor": UPSCALE_FACTOR,
            "output_format": "png",
            "noise_scale": UPSCALE_NOISE_SCALE,
        },
        with_logs=True,
    )

    images = result.get("image") or result.get("images", [{}])
    if isinstance(images, dict):
        result_url = images.get("url")
    elif isinstance(images, list) and images:
        result_url = images[0].get("url")
    else:
        raise RuntimeError("No image returned from upscale")

    if not result_url:
        raise RuntimeError("No image URL returned from upscale")

    # Download to temp, then resize
    output_path = Path(output_path)
    temp_path = output_path.with_suffix(".tmp.png")
    _download_image(result_url, temp_path)

    # Resize to exact target dimensions
    img = Image.open(temp_path)
    img_resized = img.resize((TARGET_IMAGE_WIDTH, TARGET_IMAGE_HEIGHT), Image.LANCZOS)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img_resized.save(str(output_path), "PNG")

    temp_path.unlink(missing_ok=True)
    logger.info("Upscaled image saved to %s (%dx%d)", output_path, TARGET_IMAGE_WIDTH, TARGET_IMAGE_HEIGHT)
    return output_path
