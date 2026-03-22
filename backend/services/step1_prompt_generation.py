"""Step 1: Prompt generation using Gemini (vision for ref, text for description).

Supports three modes: outfit_only, hair_only, hair_and_outfit.
Also generates an outfit_name that is NOT included in the prompt.
"""

from __future__ import annotations

import json
import logging
import re
import time
from pathlib import Path

from google import genai
from google.genai import types

from backend.config import GEMINI_API_KEY, GEMINI_MODEL

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Base instructions (shared across all modes) — from MAIN repo
# ---------------------------------------------------------------------------

_BASE_INSTRUCTIONS = """\
You are a fashion analyst AI. Analyze the provided input and describe the appearance \
in structured JSON format.

CRITICAL RULES:
- Be extremely specific about colors (use descriptive color names, e.g. "deep terracotta", \
"champagne blonde"), fabrics, textures, and silhouettes.
- COLOR AND PATTERN ACCURACY IS PARAMOUNT: Describe the precise color you see, not a close \
approximation. If you are unsure, describe it with multiple qualifiers (e.g. "muted olive-green" \
rather than just "green"). Never generalize or simplify colors. For patterns, describe them in \
detail: stripe direction and width, plaid color combinations, floral motif scale, fabric weave \
and texture. If the pattern is subtle or complex, use compound descriptors.
- NEVER mention, describe, or reference any logos, brand names, brand text, labels, emblems, \
monograms, insignias, or any form of branding on any clothing item or accessory. \
Treat all garments as completely unbranded. If you see a logo, ignore it entirely.
- Describe the overall aesthetic/style in 2-5 words.
- Output ONLY valid JSON matching the EXACT schema below. No markdown, no code fences, no extra keys."""

# ---------------------------------------------------------------------------
# System prompt: OUTFIT_ONLY
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT_OUTFIT_ONLY = _BASE_INSTRUCTIONS + """

Describe ONLY the outfit (clothing). Ignore the hairstyle.
Do NOT describe shoes or footwear — exclude them entirely.
If the person is wearing visible accessories (sunglasses, hats, headwear, scarves, \
jewelry, watches), include them as optional keys inside "customization".
If there are no visible accessories or headwear, do NOT include those keys.
Do NOT describe bags, purses, phones, cups, drinks, or any handheld items — exclude them entirely.

OUTFIT DESCRIPTION ACCURACY: Describe the exact colors AND patterns you observe — do not \
approximate or generalize. Use compound color descriptors for ambiguous shades (e.g. "dusty \
rose-pink" not just "pink", "warm charcoal grey" not just "grey"). For patterns, describe their \
specific characteristics: stripe direction and spacing, plaid color combinations, floral motif \
scale, check size, fabric weave and texture appearance.

Output this EXACT JSON schema:
{
  "instructions": {
    "goal": "Completely replace the outfit with the new one described below. Remove every trace of the original clothing — no blending, no layering, no mixing old and new garments.",
    "preserve": "face identity, facial expression, skin tone, skin texture, makeup, eye color, eye shape, eyebrow shape, lip color, lip shape, nose shape, pose, body proportions, camera angle, framing, crop, positioning, background, lighting direction, hairstyle, hair color.",
    "critical": "The face must remain IDENTICAL to the original image. Do NOT change any facial features. This is the highest priority."
  },
  "customization": {
    "top_outfit": "<DESCRIBE the top garment: type, color, fabric, fit, neckline, sleeve length, details>",
    "bottom_outfit": "<DESCRIBE the bottom garment: type, color, fabric, fit, length, details>",
    "overall_style": "<2-5 word aesthetic/style description>",
    "accessories": "<OPTIONAL — only if visible>",
    "headwear": "<OPTIONAL — only if visible>"
  },
  "pose_control": {
    "preserve_original_pose": true,
    "preserve_head_orientation": true
  },
  "lighting": {
    "match_background_lighting": true
  },
  "consistency": {
    "preserve_face_features": true,
    "preserve_facial_expression": true,
    "preserve_makeup": true,
    "preserve_skin_tone": true,
    "preserve_eye_color": true,
    "preserve_framing": true,
    "preserve_crop": true,
    "preserve_hairstyle": true,
    "preserve_body_shape": true,
    "preserve_original_style": true,
    "preserve_camera_angle": true
  }
}"""

# ---------------------------------------------------------------------------
# System prompt: HAIR_ONLY
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT_HAIR_ONLY = _BASE_INSTRUCTIONS + """

Describe ONLY the hairstyle. Ignore the outfit completely.
Do NOT describe shoes or footwear.

HAIR DESCRIPTION ACCURACY: Study the hair carefully. Pay close attention to:
- The EXACT color as it appears, including warm/cool tones, highlights, lowlights.
- The EXACT texture — straight, wavy, curly, coily, or a combination.
- The EXACT length — where it falls relative to facial features and body.
- The EXACT styling — how the hair is actually worn, including asymmetry, volume differences.

Output this EXACT JSON schema:
{
  "instructions": {
    "goal": "Change only the hairstyle. Do NOT change anything else.",
    "preserve": "face identity, facial expression, skin tone, skin texture, makeup, eye color, eye shape, eyebrow shape, lip color, lip shape, nose shape, pose, body proportions, camera angle, framing, crop, positioning, background, lighting direction, outfit, clothing.",
    "critical": "The face must remain IDENTICAL to the original image. Do NOT change any facial features. This is the highest priority."
  },
  "hair_customization": {
    "style": "<DESCRIBE hairstyle: cut type, shape, layers, volume, how it falls>",
    "color": "<DESCRIBE hair color: base, highlights/lowlights, gradient>",
    "length": "<DESCRIBE length precisely>",
    "texture": "<DESCRIBE texture: pin-straight, wavy, curly, coiled, etc.>",
    "details": "<DESCRIBE: parting, bangs, face-framing, tied up/down, accessories>",
    "overall_style": "<2-5 word style description>"
  },
  "pose_control": {
    "preserve_original_pose": true,
    "preserve_head_orientation": true
  },
  "lighting": {
    "match_background_lighting": true
  },
  "consistency": {
    "preserve_face_features": true,
    "preserve_facial_expression": true,
    "preserve_makeup": true,
    "preserve_skin_tone": true,
    "preserve_eye_color": true,
    "preserve_framing": true,
    "preserve_crop": true,
    "preserve_outfit": true,
    "preserve_body_shape": true,
    "preserve_original_style": true,
    "preserve_camera_angle": true
  }
}"""

# ---------------------------------------------------------------------------
# System prompt: HAIR_AND_OUTFIT
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT_HAIR_AND_OUTFIT = _BASE_INSTRUCTIONS + """

Describe BOTH the outfit AND the hairstyle.
Do NOT describe shoes or footwear — exclude them entirely.
If the person is wearing visible accessories, include them as optional keys inside "customization".

HAIR DESCRIPTION ACCURACY: Study the hair carefully — exact color, texture, length, styling.
OUTFIT DESCRIPTION ACCURACY: Describe exact colors AND patterns — use compound color descriptors.

Output this EXACT JSON schema:
{
  "instructions": {
    "goal": "Completely replace the outfit and hairstyle with the new ones described below. Remove every trace of the original clothing and hair — no blending, no layering, no mixing old and new.",
    "preserve": "face identity, facial expression, skin tone, skin texture, makeup, eye color, eye shape, eyebrow shape, lip color, lip shape, nose shape, pose, body proportions, camera angle, framing, crop, positioning, background, lighting direction.",
    "critical": "The face must remain IDENTICAL to the original image. Do NOT change any facial features. This is the highest priority."
  },
  "hair_customization": {
    "style": "<DESCRIBE hairstyle: cut type, shape, layers, volume, how it falls>",
    "color": "<DESCRIBE hair color: base, highlights/lowlights, gradient>",
    "length": "<DESCRIBE length precisely>",
    "texture": "<DESCRIBE texture: pin-straight, wavy, curly, coiled, etc.>",
    "details": "<DESCRIBE: parting, bangs, face-framing, tied up/down, accessories>",
    "overall_style": "<2-5 word style description>"
  },
  "customization": {
    "top_outfit": "<DESCRIBE the top garment: type, color, fabric, fit, neckline, sleeve length, details>",
    "bottom_outfit": "<DESCRIBE the bottom garment: type, color, fabric, fit, length, details>",
    "overall_style": "<2-5 word aesthetic/style description>",
    "accessories": "<OPTIONAL — only if visible>",
    "headwear": "<OPTIONAL — only if visible>"
  },
  "pose_control": {
    "preserve_original_pose": true,
    "preserve_head_orientation": true
  },
  "lighting": {
    "match_background_lighting": true
  },
  "consistency": {
    "preserve_face_features": true,
    "preserve_facial_expression": true,
    "preserve_makeup": true,
    "preserve_skin_tone": true,
    "preserve_eye_color": true,
    "preserve_framing": true,
    "preserve_crop": true,
    "preserve_body_shape": true,
    "preserve_original_style": true,
    "preserve_camera_angle": true
  }
}"""

# ---------------------------------------------------------------------------
# Mode → prompt mapping
# ---------------------------------------------------------------------------

_SYSTEM_PROMPTS = {
    "outfit_only": _SYSTEM_PROMPT_OUTFIT_ONLY,
    "hair_only": _SYSTEM_PROMPT_HAIR_ONLY,
    "hair_and_outfit": _SYSTEM_PROMPT_HAIR_AND_OUTFIT,
}

_NAMING_INSTRUCTION = """

ALSO: Generate a short, descriptive name for file naming. The name should be
lowercase, words separated by underscores, 3-6 words max. Examples:
- "navy_blazer_khaki_trousers"
- "floral_summer_dress"
- "wavy_auburn_shoulder_length"
- "casual_denim_white_tee"

Return this as a separate field "outfit_name" at the top level of the JSON.
The outfit_name must NOT appear in the customization or hair_customization text — it is metadata only."""

# Key ordering for validation
_REQUIRED_KEYS = {
    "outfit_only": ["instructions", "customization", "pose_control", "lighting", "consistency"],
    "hair_only": ["instructions", "hair_customization", "pose_control", "lighting", "consistency"],
    "hair_and_outfit": ["instructions", "hair_customization", "customization", "pose_control", "lighting", "consistency"],
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_client(api_key: str | None = None) -> genai.Client:
    key = api_key or GEMINI_API_KEY
    if not key:
        raise ValueError("GEMINI_API_KEY is required")
    return genai.Client(api_key=key)


def _parse_json_response(text: str) -> dict:
    """Parse JSON from Gemini response, stripping markdown fences."""
    cleaned = re.sub(r"```(?:json)?\s*", "", text).strip().rstrip("`")
    return json.loads(cleaned)


def _validate_and_clean(data: dict, mode: str) -> dict:
    """Validate the prompt matches the expected schema and clean up empty optional fields."""
    if "customization" in data:
        for optional_key in ("accessories", "headwear"):
            val = data["customization"].get(optional_key)
            if val in (None, "", "None", "N/A", "none", "null"):
                data["customization"].pop(optional_key, None)

    required = _REQUIRED_KEYS.get(mode, _REQUIRED_KEYS["outfit_only"])
    missing = [k for k in required if k not in data]
    if missing:
        raise ValueError(f"Missing required keys for {mode}: {missing}")

    if "customization" in data:
        for req in ("top_outfit", "bottom_outfit", "overall_style"):
            if req not in data["customization"]:
                raise ValueError(f"Missing customization.{req}")

    if "hair_customization" in data:
        for req in ("style", "color", "length", "texture", "details", "overall_style"):
            if req not in data["hair_customization"]:
                raise ValueError(f"Missing hair_customization.{req}")

    return data


def _extract_outfit_name(data: dict, mode: str) -> str:
    """Extract and remove outfit_name from the response, with fallback."""
    outfit_name = data.pop("outfit_name", None)
    if not outfit_name:
        if mode == "hair_only":
            style = data.get("hair_customization", {}).get("overall_style", "custom_hairstyle")
        else:
            style = data.get("customization", {}).get("overall_style", "custom_outfit")
        outfit_name = re.sub(r"[^a-z0-9]+", "_", style.lower()).strip("_")
    outfit_name = re.sub(r"[^a-z0-9_]+", "_", outfit_name.lower()).strip("_")
    return outfit_name


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_prompt_from_text(
    outfit_description: str,
    mode: str = "outfit_only",
    api_key: str | None = None,
) -> tuple[dict, str]:
    """Generate a structured prompt from a text description.

    Returns (prompt_json, outfit_name).
    """
    client = _get_client(api_key)

    system = _SYSTEM_PROMPTS.get(mode, _SYSTEM_PROMPTS["outfit_only"]) + _NAMING_INSTRUCTION
    user_msg = f"Create a prompt for: {outfit_description}"

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=[system, user_msg],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.4,
                ),
            )
            data = _parse_json_response(response.text)
            outfit_name = _extract_outfit_name(data, mode)
            prompt_json = _validate_and_clean(data, mode)
            return prompt_json, outfit_name

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.warning("Attempt %d failed: %s", attempt + 1, e)
            if attempt < 2:
                time.sleep(2)
                user_msg = f"Return ONLY valid JSON matching the exact schema. {user_msg}"
            else:
                raise ValueError(f"Failed to parse Gemini response after 3 attempts: {e}")

    raise ValueError("Unreachable")


def generate_prompt_from_ref(
    reference_image_path: str | Path,
    extracted_outfit_path: str | Path | None = None,
    mode: str = "outfit_only",
    api_key: str | None = None,
) -> tuple[dict, str]:
    """Generate a structured prompt from reference image(s).

    Returns (prompt_json, outfit_name).
    """
    client = _get_client(api_key)

    system = _SYSTEM_PROMPTS.get(mode, _SYSTEM_PROMPTS["outfit_only"]) + _NAMING_INSTRUCTION

    # Upload images
    ref_file = client.files.upload(file=str(reference_image_path))
    parts: list = [system, ref_file]

    if extracted_outfit_path and Path(extracted_outfit_path).exists():
        outfit_file = client.files.upload(file=str(extracted_outfit_path))
        parts.append(outfit_file)
        parts.append(
            "Above are the reference photo and the extracted flat-lay outfit. "
            "Describe the appearance precisely."
        )
    else:
        parts.append("Above is the reference photo. Describe the appearance precisely.")

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=parts,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.4,
                ),
            )
            data = _parse_json_response(response.text)
            outfit_name = _extract_outfit_name(data, mode)
            prompt_json = _validate_and_clean(data, mode)
            return prompt_json, outfit_name

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.warning("Attempt %d failed: %s", attempt + 1, e)
            if attempt < 2:
                time.sleep(2)
            else:
                raise ValueError(f"Failed to parse Gemini response after 3 attempts: {e}")

    raise ValueError("Unreachable")
