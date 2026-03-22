"""Step 13: Sort and archive final deliverables."""

from __future__ import annotations

import logging
import re
import shutil
import zipfile
from pathlib import Path

from PIL import Image

logger = logging.getLogger(__name__)


def _to_webp(src: Path, dst: Path) -> Path:
    """Convert an image to WebP format."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    img = Image.open(src)
    img.save(str(dst), "WEBP", quality=90, lossless=True)
    return dst


def sort_and_archive(
    job_id: str,
    avatar_name: str,
    outfit_name: str,
    job_dir: Path,
    output_dir: Path,
) -> Path:
    """Organize all outputs into final delivery structure and create ZIP.

    Directory structure:
    {avatar_name}/{outfit_name}/
    ├── videos/           ← H.265 original resolution
    ├── 2160_videos/      ← H.265 2160x2160
    ├── preview_images/   ← Default frames (WebP)
    ├── portrait_images/  ← Portrait crops (WebP)
    └── no_bg_images/     ← Day no-bg images (WebP)

    Returns path to the ZIP archive.
    """
    final_dir = output_dir / avatar_name / outfit_name
    final_dir.mkdir(parents=True, exist_ok=True)

    subdirs = {
        "videos": final_dir / "videos",
        "2160_videos": final_dir / "2160_videos",
        "preview_images": final_dir / "preview_images",
        "portrait_images": final_dir / "portrait_images",
        "no_bg_images": final_dir / "no_bg_images",
    }
    for d in subdirs.values():
        d.mkdir(parents=True, exist_ok=True)

    # Copy compressed videos (step11)
    step11_dir = job_dir / "step11_compress"
    if step11_dir.exists():
        for f in step11_dir.glob("*.mp4"):
            if "_2160" in f.stem or "2160" in f.stem:
                shutil.copy2(f, subdirs["2160_videos"] / f.name)
            else:
                shutil.copy2(f, subdirs["videos"] / f.name)

    # Convert preview images to WebP (step10)
    step10_dir = job_dir / "step10_default_frame"
    if step10_dir.exists():
        for f in step10_dir.glob("*.png"):
            _to_webp(f, subdirs["preview_images"] / f"{f.stem}.webp")

    # Convert portrait images to WebP (step12)
    step12_dir = job_dir / "step12_portrait_crop"
    if step12_dir.exists():
        for f in step12_dir.glob("*.png"):
            _to_webp(f, subdirs["portrait_images"] / f"{f.stem}.webp")

    # Convert no-bg images to WebP (step4 no_bg day)
    step4_nobg = job_dir / "step4_bg_composite" / "no_bg" / "day"
    if step4_nobg.exists():
        for f in step4_nobg.glob("*.png"):
            _to_webp(f, subdirs["no_bg_images"] / f"{f.stem}.webp")

    # Create ZIP archive
    zip_path = output_dir / f"{avatar_name}_{outfit_name}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for file_path in final_dir.rglob("*"):
            if file_path.is_file():
                arcname = file_path.relative_to(output_dir)
                zf.write(file_path, arcname)

    logger.info("Archive created: %s", zip_path)
    return zip_path
