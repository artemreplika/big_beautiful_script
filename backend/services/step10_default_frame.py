"""Step 10: Extract first frame from default-pose composite videos."""

from __future__ import annotations

import logging
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)


def extract_default_frame(
    video_path: str | Path,
    output_path: str | Path,
) -> Path:
    """Extract the first frame from a video as PNG.

    Returns path to the extracted frame.
    """
    video_path = Path(video_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    logger.info("Extracting default frame from %s", video_path.name)

    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(video_path),
            "-vf", "select=eq(n\\,0)",
            "-frames:v", "1", "-vsync", "vfr",
            str(output_path),
        ],
        check=True, capture_output=True,
    )

    logger.info("Default frame saved to %s", output_path)
    return output_path
