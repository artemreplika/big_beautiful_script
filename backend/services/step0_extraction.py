"""Step 0: Outfit extraction using Nano Banana 2."""

from __future__ import annotations

import time
import logging
from pathlib import Path

import fal_client
import requests

from backend.config import NANO_BANANA_MODEL, EXTRACTION_PROMPT, EXTRACTION_PROMPT_WITH_ACCESSORIES

logger = logging.getLogger(__name__)


def _upload_file(file_path: str | Path, max_retries: int = 3) -> str:
    for attempt in range(1, max_retries + 1):
        try:
            url = fal_client.upload_file(str(file_path))
            return url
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


def extract_outfit(
    reference_image_path: str | Path,
    output_path: str | Path,
    include_accessories: bool = False,
) -> Path:
    """Extract outfit from a reference image onto white background.

    Returns path to the extracted outfit image.
    """
    logger.info("Extracting outfit from %s (accessories=%s)", reference_image_path, include_accessories)

    prompt = EXTRACTION_PROMPT_WITH_ACCESSORIES if include_accessories else EXTRACTION_PROMPT

    image_url = _upload_file(reference_image_path)

    result = fal_client.subscribe(
        NANO_BANANA_MODEL,
        arguments={
            "prompt": prompt,
            "image_urls": [image_url],
            "num_images": 1,
            "output_format": "png",
            "resolution": "2K",
            "aspect_ratio": "9:16",
        },
        with_logs=True,
    )

    images = result.get("images", [])
    if not images:
        raise RuntimeError("No images returned from extraction")

    result_url = images[0]["url"]
    output_file = _download_image(result_url, output_path)
    logger.info("Extracted outfit saved to %s", output_file)
    return output_file
