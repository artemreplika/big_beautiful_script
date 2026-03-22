"""Step 11: Two-pass H.265 video compression."""

from __future__ import annotations

import logging
import subprocess
import tempfile
from pathlib import Path

from backend.config import COMPOSITE_TARGET_MB, COMPOSITE_AUDIO_BITRATE

logger = logging.getLogger(__name__)


def _get_duration(video_path: Path) -> float:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(video_path)],
        capture_output=True, text=True, check=True,
    )
    return float(result.stdout.strip())


def _has_audio(video_path: Path) -> bool:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a",
         "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(video_path)],
        capture_output=True, text=True,
    )
    return bool(result.stdout.strip())


def _two_pass_encode(
    input_path: Path,
    output_path: Path,
    video_bitrate_kbps: int,
    has_audio: bool,
    scale_filter: str | None = None,
) -> Path:
    """Run two-pass H.265 encoding."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmpdir:
        passlog = Path(tmpdir) / "passlog"

        vf = ["-vf", scale_filter] if scale_filter else []

        # Pass 1
        cmd1 = [
            "ffmpeg", "-y", "-i", str(input_path),
            *vf,
            "-c:v", "libx265", "-b:v", f"{video_bitrate_kbps}k",
            "-pass", "1", "-passlogfile", str(passlog),
            "-an", "-f", "null", "-pix_fmt", "yuv420p",
            "/dev/null",
        ]
        subprocess.run(cmd1, check=True, capture_output=True)

        # Pass 2
        audio_args = ["-c:a", "aac", "-b:a", f"{COMPOSITE_AUDIO_BITRATE}k"] if has_audio else ["-an"]
        cmd2 = [
            "ffmpeg", "-y", "-i", str(input_path),
            *vf,
            "-c:v", "libx265", "-b:v", f"{video_bitrate_kbps}k",
            "-pass", "2", "-passlogfile", str(passlog),
            *audio_args,
            "-tag:v", "hvc1", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            str(output_path),
        ]
        subprocess.run(cmd2, check=True, capture_output=True)

    return output_path


def compress_video(
    video_path: str | Path,
    output_path: str | Path,
    output_2160_path: str | Path,
    target_mb: float = COMPOSITE_TARGET_MB,
) -> tuple[Path, Path]:
    """Compress video to H.265 at target file size.

    Produces two outputs: original resolution and 2160x2160.
    Returns (original_res_path, 2160_path).
    """
    video_path = Path(video_path)
    output_path = Path(output_path)
    output_2160_path = Path(output_2160_path)

    duration = _get_duration(video_path)
    audio = _has_audio(video_path)

    target_bits = target_mb * 8 * 1024 * 1024
    audio_bits = (COMPOSITE_AUDIO_BITRATE * 1000 * duration) if audio else 0
    video_bits = target_bits - audio_bits
    video_bitrate_kbps = max(500, int(video_bits / duration / 1000))

    logger.info(
        "Compressing %s: %.1fs, %d kbps target, audio=%s",
        video_path.name, duration, video_bitrate_kbps, audio,
    )

    # Original resolution
    _two_pass_encode(video_path, output_path, video_bitrate_kbps, audio)

    # 2160x2160 variant
    _two_pass_encode(
        video_path, output_2160_path, video_bitrate_kbps, audio,
        scale_filter="scale=2160:2160",
    )

    logger.info("Compressed videos saved: %s, %s", output_path, output_2160_path)
    return output_path, output_2160_path
