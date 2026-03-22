"""Step 3: Nightification using Nano Banana 2."""

from __future__ import annotations

import logging
import time
from pathlib import Path

import fal_client
import requests

from backend.config import NANO_BANANA_MODEL, NIGHTIFY_PROMPT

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


def nightify_image(
    day_image_path: str | Path,
    output_path: str | Path,
) -> Path:
    """Convert a day avatar image to night version with warm 2700K lighting.

    Returns path to the night image.
    """
    logger.info("Nightifying %s", day_image_path)

    image_url = _upload_file(day_image_path)

    result = fal_client.subscribe(
        NANO_BANANA_MODEL,
        arguments={
            "prompt": NIGHTIFY_PROMPT,
            "image_urls": [image_url],
            "num_images": 1,
            "output_format": "png",
            "resolution": "2K",
            "aspect_ratio": "2:3",
        },
        with_logs=True,
    )

    images = result.get("images", [])
    if not images:
        raise RuntimeError("No images returned from nightification")

    result_url = images[0]["url"]
    output_file = _download_image(result_url, output_path)
    logger.info("Night image saved to %s", output_file)
    return output_file
