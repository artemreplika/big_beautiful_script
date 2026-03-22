"""Step 12: Portrait crop using OpenCV face detection."""

from __future__ import annotations

import logging
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from backend.config import PORTRAIT_BG_PATH

logger = logging.getLogger(__name__)

PORTRAIT_SIZE = 512
PADDING = 2.0
V_SHIFT = 0.1


def _detect_face(image_path: Path) -> tuple[int, int, int, int] | None:
    """Detect the best face in an image. Returns (x, y, w, h) or None."""
    img = cv2.imread(str(image_path))
    if img is None:
        return None

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_alt2.xml"
    face_cascade = cv2.CascadeClassifier(cascade_path)

    faces = face_cascade.detectMultiScale(
        gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30),
    )

    if len(faces) == 0:
        return None

    img_h = img.shape[0]
    upper_threshold = int(img_h * 0.4)

    upper_faces = [f for f in faces if f[1] < upper_threshold]
    if upper_faces:
        best = max(upper_faces, key=lambda f: f[2] * f[3])
    else:
        best = min(faces, key=lambda f: f[1])

    return tuple(best)


def crop_portrait(
    image_path: str | Path,
    output_portrait_path: str | Path,
    output_portrait_bg_path: str | Path,
    size: int = PORTRAIT_SIZE,
) -> tuple[Path, Path]:
    """Crop a portrait from an avatar image.

    Returns (portrait_transparent_path, portrait_with_bg_path).
    """
    image_path = Path(image_path)
    output_portrait_path = Path(output_portrait_path)
    output_portrait_bg_path = Path(output_portrait_bg_path)

    face = _detect_face(image_path)
    img = Image.open(image_path).convert("RGBA")
    img_w, img_h = img.size

    if face:
        fx, fy, fw, fh = face
        cx = fx + fw // 2
        cy = fy + fh // 2

        crop_size = int(max(fw, fh) * PADDING)
        cy -= int(crop_size * V_SHIFT)

        x1 = max(0, cx - crop_size // 2)
        y1 = max(0, cy - crop_size // 2)
        x2 = min(img_w, x1 + crop_size)
        y2 = min(img_h, y1 + crop_size)

        if x2 - x1 < crop_size:
            x1 = max(0, x2 - crop_size)
        if y2 - y1 < crop_size:
            y1 = max(0, y2 - crop_size)
    else:
        logger.warning("No face detected in %s, using center crop", image_path.name)
        crop_size = min(img_w, img_h) // 2
        x1 = (img_w - crop_size) // 2
        y1 = img_h // 6
        x2 = x1 + crop_size
        y2 = y1 + crop_size

    cropped = img.crop((x1, y1, x2, y2)).resize((size, size), Image.LANCZOS)

    # Save transparent portrait
    output_portrait_path.parent.mkdir(parents=True, exist_ok=True)
    cropped.save(str(output_portrait_path), "PNG")

    # Composite on portrait background
    if PORTRAIT_BG_PATH.exists():
        bg = Image.open(PORTRAIT_BG_PATH).convert("RGBA").resize((size, size), Image.LANCZOS)
        bg.paste(cropped, (0, 0), cropped)
        output_portrait_bg_path.parent.mkdir(parents=True, exist_ok=True)
        bg.convert("RGB").save(str(output_portrait_bg_path), "PNG")
    else:
        cropped.convert("RGB").save(str(output_portrait_bg_path), "PNG")

    logger.info("Portrait crops saved: %s, %s", output_portrait_path, output_portrait_bg_path)
    return output_portrait_path, output_portrait_bg_path
