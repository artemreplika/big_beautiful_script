"""Step 2: Avatar image generation using Nano Banana 2."""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path

import fal_client
import requests

from backend.config import NANO_BANANA_MODEL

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


def _download_image(url: str, output_path: str | Path) -> Path:
    output_path = Path(output_path)
    resp = requests.get(url, timeout=120)
    resp.raise_for_status()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(resp.content)
    return output_path


def generate_avatar_image(
    avatar_image_path: str | Path,
    prompt_json: dict,
    output_path: str | Path,
    extracted_outfit_path: str | Path | None = None,
) -> Path:
    """Generate a customized avatar image from base avatar + prompt.

    Returns path to the generated image.
    """
    logger.info("Generating avatar image from %s", avatar_image_path)

    image_urls = [_upload_file(avatar_image_path)]

    if extracted_outfit_path and Path(extracted_outfit_path).exists():
        image_urls.append(_upload_file(extracted_outfit_path))

    prompt_text = json.dumps(prompt_json, indent=2)

    result = fal_client.subscribe(
        NANO_BANANA_MODEL,
        arguments={
            "prompt": prompt_text,
            "image_urls": image_urls,
            "num_images": 1,
            "output_format": "png",
            "resolution": "2K",
            "aspect_ratio": "2:3",
        },
        with_logs=True,
    )

    images = result.get("images", [])
    if not images:
        raise RuntimeError("No images returned from generation")

    result_url = images[0]["url"]
    output_file = _download_image(result_url, output_path)
    logger.info("Generated image saved to %s", output_file)
    return output_file
