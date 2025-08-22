"""
Optional hook to generate a small illustrative AI image given a short prompt.
Illustrates: separation of optional features and fail-safe behavior.
IMPLEMENTATION NOTE: This is a stub. Implement with your preferred image API
(e.g., OpenAI image generation, DALL·E, Stable Diffusion endpoint) and return a
path to the saved image file.
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


def create_ai_image_for_section(title: str, prompt: str) -> Optional[str]:
    """
    Given a short prompt, generate and save an image; return local filepath.
    Currently a stub — return None to skip.
    """
    logger.info("create_ai_image_for_section stub called for title=%s", title)
    # Example: call your image API here, save as ./images/{safe_title}.png and return path
    return None
