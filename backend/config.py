"""Pipeline configuration — all model IDs, paths, prompts, and constants."""

from __future__ import annotations

import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Load .env
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
_env_path = PROJECT_ROOT / ".env"
if _env_path.exists():
    with open(_env_path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                k = key.strip()
                if not os.environ.get(k):
                    os.environ[k] = value.strip().strip('"')

# ---------------------------------------------------------------------------
# Secrets (from env)
# ---------------------------------------------------------------------------
FAL_KEY = os.environ.get("FAL_KEY", "")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

# ---------------------------------------------------------------------------
# Concurrency
# ---------------------------------------------------------------------------
FAL_CONCURRENCY_LIMIT = int(os.environ.get("FAL_CONCURRENCY_LIMIT", "4"))

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ASSETS_DIR = PROJECT_ROOT / "assets"
AVATARS_DIR = ASSETS_DIR / "avatars"
POSES_DIR = ASSETS_DIR / "avatars_all_poses"
BACKGROUNDS_DIR = ASSETS_DIR / "backgrounds"
SMALL_BG_DIR = ASSETS_DIR / "small_bg"
PORTRAIT_BG_PATH = ASSETS_DIR / "portrait_bg.png"
OUTPUT_DIR = PROJECT_ROOT / "output"
DATABASE_PATH = PROJECT_ROOT / "data" / "jobs.db"

# ---------------------------------------------------------------------------
# Avatar registry
# ---------------------------------------------------------------------------
AVATAR_REGISTRY: dict[str, dict[str, str]] = {
    "alan": {"gender": "male", "display_name": "Alan"},
    "dawn": {"gender": "female", "display_name": "Dawn"},
    "elena": {"gender": "female", "display_name": "Elena"},
    "lancelot": {"gender": "male", "display_name": "Lancelot"},
    "mia": {"gender": "female", "display_name": "Mia"},
    "ousmane": {"gender": "male", "display_name": "Ousmane"},
    "rama": {"gender": "female", "display_name": "Rama"},
    "wilhelm": {"gender": "male", "display_name": "Wilhelm"},
    "yoon": {"gender": "male", "display_name": "Yoon"},
    "yuna": {"gender": "female", "display_name": "Yuna"},
}

ALL_POSES = ["default", "scratch", "smile", "wave"]
LIGHTINGS = ["day", "night"]

# ---------------------------------------------------------------------------
# fal.ai model IDs
# ---------------------------------------------------------------------------
NANO_BANANA_MODEL = "fal-ai/nano-banana-2/edit"
BIREFNET_MODEL = "fal-ai/birefnet/v2"
SEEDVR_IMAGE_MODEL = "fal-ai/seedvr/upscale/image"
KLING_VIDEO_MODEL = "fal-ai/kling-video/v2.6/standard/motion-control"
FILM_MODEL = "fal-ai/film"
KLING_LOOP_MODEL = "fal-ai/kling-video/v2.5-turbo/pro/image-to-video"
BYTEDANCE_VIDEO_MODEL = "fal-ai/bytedance-upscaler/upscale/video"

# Gemini
GEMINI_MODEL = "gemini-2.5-flash"

# ---------------------------------------------------------------------------
# Image upscale params
# ---------------------------------------------------------------------------
UPSCALE_FACTOR = 2.0
UPSCALE_NOISE_SCALE = 0.1
TARGET_IMAGE_WIDTH = 2352
TARGET_IMAGE_HEIGHT = 3504

# ---------------------------------------------------------------------------
# Video params
# ---------------------------------------------------------------------------
VIDEO_UPSCALE_RESOLUTION = "4k"
VIDEO_UPSCALE_FPS = "30fps"

# ---------------------------------------------------------------------------
# Loop params
# ---------------------------------------------------------------------------
FILM_NUM_FRAMES = 30
FILM_FPS = 30
KLING_OUTRO_DURATION = "5"
KLING_LOOP_PROMPT = (
    "smooth natural transition between poses, same person, same lighting, "
    "same background, arms close to body"
)
KLING_LOOP_NEGATIVE_PROMPT = (
    "arms spread wide, arms outstretched, T-pose, arms apart"
)
INTRO_XFADE = 0.3
OUTRO_XFADE = 0.3

# ---------------------------------------------------------------------------
# Composite params
# ---------------------------------------------------------------------------
COMPOSITE_FEATHER = 300
COMPOSITE_TARGET_MB = 8.0
COMPOSITE_AUDIO_BITRATE = 192
COMPOSITE_TARGET_WIDTH = 2366

# ---------------------------------------------------------------------------
# Pose prompts
# ---------------------------------------------------------------------------
POSE_PROMPTS: dict[str, str] = {
    "default": (
        "A person stands in one place, gently shifting their weight, "
        "looking directly at the camera with soft natural casual relaxed movements. "
        "CRITICAL: The background MUST be completely frozen and still — absolutely zero motion, "
        "zero camera movement, zero parallax in the background. Only the person moves."
    ),
    "wave": (
        "A person casually waves with their left hand in a friendly greeting, "
        "soft natural relaxed movements, warm and approachable expression. "
        "CRITICAL: The background MUST be completely frozen and still — absolutely zero motion, "
        "zero camera movement, zero parallax in the background. Only the person moves."
    ),
    "smile": (
        "A person smiles emotionally and shyly, a gentle heartfelt expression, "
        "natural relaxed movements, subtle and authentic. "
        "CRITICAL: The background MUST be completely frozen and still — absolutely zero motion, "
        "zero camera movement, zero parallax in the background. Only the person moves."
    ),
    "scratch": (
        "A person adjusts their hair with a quick soft casual motion, "
        "natural relaxed movements, effortless and spontaneous. "
        "CRITICAL: The background MUST be completely frozen and still — absolutely zero motion, "
        "zero camera movement, zero parallax in the background. Only the person moves."
    ),
}

AVATAR_POSE_OVERRIDES: dict[tuple[str, str], str] = {
    ("alan", "scratch"): (
        "A person adjusts their glasses with a quick soft casual motion, "
        "natural relaxed movements, effortless and spontaneous. "
        "CRITICAL: The background MUST be completely frozen and still — absolutely zero motion, "
        "zero camera movement, zero parallax in the background. Only the person moves."
    ),
}

# ---------------------------------------------------------------------------
# Nightification prompt
# ---------------------------------------------------------------------------
NIGHTIFY_PROMPT = """{
  "lighting_transformation": {
    "time_of_day": "late evening, 8-9 PM",
    "primary_light_source": "warm golden-orange light coming through the window",
    "color_temperature": "2700K (tungsten warmth)",
    "shadows": "deeper and more pronounced, soft falloff, natural gradient",
    "ambient_light": "dim, warm ambient interior glow — NOT bright, NOT studio-lit",
    "key_direction": "from the window, casting gentle directional light across the subject"
  },
  "preservation_rules": {
    "face": "IDENTICAL — same expression, same identity, same features",
    "pose": "IDENTICAL — same body position, same hand placement",
    "clothing": "IDENTICAL — same outfit, same colors (adjusted only by warm lighting tint)",
    "room_layout": "IDENTICAL — same furniture, same objects, same composition"
  },
  "critical": "Change ONLY the lighting. The scene must look like the exact same moment, but photographed at evening instead of daytime. No structural changes whatsoever."
}"""

# ---------------------------------------------------------------------------
# Extraction prompt
# ---------------------------------------------------------------------------
EXTRACTION_PROMPT = (
    "Extract the complete outfit from this image and display it on a pure white background. "
    "Show the full top garment and the full bottom garment including any belt or waistband, "
    "laid flat as if photographed from above for a fashion catalog. "
    "Exclude all accessories, jewelry, shoes, watches, hats, and bags. "
    "Do NOT include any body parts, skin, or hair — only the clothing items. "
    "Preserve the exact colors, patterns, fabrics, and details from the reference image. "
    "ABSOLUTELY NO TEXT, WORDS, LETTERS, NUMBERS, SYMBOLS, LOGOS or BRAND NAMES. "
    "Clean white background with no shadows or gradients."
)

EXTRACTION_PROMPT_WITH_ACCESSORIES = (
    "Extract the complete outfit and accessories from this image and display them on a pure white background. "
    "Show the full top garment, the full bottom garment including any belt or waistband, "
    "and any visible accessories such as hats, headwear, scarves, sunglasses, jewelry, watches, and bags. "
    "Exclude all shoes and footwear. "
    "Lay everything flat as if photographed from above for a fashion catalog. "
    "Do NOT include any body parts, skin, or hair — only the clothing items and accessories. "
    "Preserve the exact colors, patterns, fabrics, and details from the reference image. "
    "ABSOLUTELY NO TEXT, WORDS, LETTERS, NUMBERS, SYMBOLS, LOGOS or BRAND NAMES. "
    "Clean white background with no shadows or gradients."
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def get_available_poses(avatar_name: str) -> list[str]:
    """Return poses that have reference videos for the given avatar."""
    poses = []
    for pose in ALL_POSES:
        video = POSES_DIR / avatar_name / "day" / f"{avatar_name}_day_{pose}.mp4"
        if video.exists():
            poses.append(pose)
    return poses


def get_job_dir(job_id: str) -> Path:
    """Return the output directory for a specific job."""
    return OUTPUT_DIR / job_id


def get_step_dir(job_id: str, step_name: str) -> Path:
    """Return the step-specific output directory for a job."""
    d = OUTPUT_DIR / job_id / step_name
    d.mkdir(parents=True, exist_ok=True)
    return d


def get_pose_prompt(avatar_name: str, pose: str) -> str:
    """Return the pose-specific prompt, with avatar overrides if any."""
    override = AVATAR_POSE_OVERRIDES.get((avatar_name, pose))
    if override:
        return override
    return POSE_PROMPTS.get(pose, POSE_PROMPTS["default"])
