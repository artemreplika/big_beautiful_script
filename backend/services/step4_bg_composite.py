"""Step 4: Background removal (BiRefNet v2) + composite on day/night backgrounds."""

from __future__ import annotations

import logging
import time
from pathlib import Path

import fal_client
import requests
from PIL import Image

from backend.config import BIREFNET_MODEL, SMALL_BG_DIR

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


def remove_background(image_path: str | Path, output_path: str | Path) -> Path:
    """Remove background using BiRefNet v2. Returns path to transparent PNG."""
    logger.info("Removing background from %s", image_path)

    image_url = _upload_file(image_path)

    result = fal_client.subscribe(
        BIREFNET_MODEL,
        arguments={
            "image_url": image_url,
            "model": "General Use (Light)",
            "operating_resolution": "1024x1024",
            "output_format": "png",
        },
        with_logs=True,
    )

    result_url = result.get("image", {}).get("url")
    if not result_url:
        raise RuntimeError("No image returned from background removal")

    return _download_image(result_url, output_path)


def composite_on_background(
    fg_path: str | Path,
    lighting: str,
    output_path: str | Path,
) -> Path:
    """Composite a transparent foreground onto a day/night background."""
    bg_filename = "day_small_bg.png" if lighting == "day" else "night_small_bg.png"
    bg_path = SMALL_BG_DIR / bg_filename

    bg = Image.open(bg_path).convert("RGBA")
    fg = Image.open(str(fg_path)).convert("RGBA")

    scale = bg.height / fg.height
    new_w = int(fg.width * scale)
    fg_resized = fg.resize((new_w, bg.height), Image.LANCZOS)

    x_offset = (bg.width - new_w) // 2
    composite = bg.copy()
    composite.paste(fg_resized, (x_offset, 0), fg_resized)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    composite.convert("RGB").save(str(output_path), "PNG")
    logger.info("Composite saved to %s", output_path)
    return output_path


def process_bg_composite(
    image_path: str | Path,
    lighting: str,
    no_bg_output: str | Path,
    composite_output: str | Path,
) -> tuple[Path, Path]:
    """Full step 4: remove bg + composite. Returns (no_bg_path, composite_path)."""
    no_bg = remove_background(image_path, no_bg_output)
    comp = composite_on_background(no_bg, lighting, composite_output)
    return no_bg, comp
