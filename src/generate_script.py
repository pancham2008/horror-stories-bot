"""Generate grounded, bone-chilling 38-45s modern psychological horror Shorts scripts (100% monetization-safe)."""

from __future__ import annotations

import random
from typing import Any

from src.llm_router import call_llm_json
from src.utils import get_logger

logger = get_logger("horror_script")

HORROR_PILLARS: dict[str, str] = {
    "smart_home_dread": "Everyday modern tech revealing an intruder or uncanny glitch (smart doorbell motion alert at 3:12 AM, baby monitor whisper, AirDrop photo from inside your dark closet, smart thermostat changing by itself).",
    "perception_glitch": "Scientific/sensory psychological horror grounded in real life (40ms saccadic eye-movement blind spot, tinnitus masking a voice, headphone latency revealing your body moved before you decided, mirror blinking 0.3s late).",
    "midnight_rules": "Concrete, eerie 3 AM rules left by a landlord or night-shift coworker for an apartment, elevator, or empty highway — where following Rules 1 and 2 makes Rule 3 terrifying.",
    "liminal_encounters": "Realistic late-night encounter in a quiet everyday place (last subway car, 24-hour laundromat, empty hotel floor, foggy parking garage) with one impossible detail.",
    "found_audio_logs": "Chilling voicemail, dashcam clip, or room-tone audio recording where replaying the last 3 seconds exposes a terrifying realization.",
}

SYSTEM_PROMPT = """You are an elite USA psychological horror YouTube Shorts writer for @ThePancham.
Write a CONCRETE, REALISTIC, BONE-CHILLING first-person horror micro-story (strictly NO graphic gore, NO blood, NO self-harm, NO children in danger).

CRITICAL STYLE RULES (DO NOT VIOLATE):
- BAN vague poetic/dreamy cliches (NEVER write "walls whispered my name", "pot that never boiled", "door of my own mind", "endless void", "shadows danced").
- Use CONCRETE everyday realism: timestamps ("3:14 AM"), real objects (smart doorbell, deadbolt lock, phone notification, elevator mirror, hallway camera, voicemail, baby monitor).
- Keep the total spoken script TIGHT: 95 to 115 words total (~38 to 45 seconds) so pacing stays electric and viewers re-watch.
- The final twist_line MUST recontextualize the entire story in 1 chilling sentence and seamlessly loop back to the hook.

Output STRICT JSON with these exact keys:
{
  "title": "Curiosity-gap horror title under 56 chars + 1 subtle emoji + #Shorts",
  "hook": "Punchy 2-second spoken hook (8-13 words) with a concrete creepy fact or timestamp",
  "scenes": [
    {
      "narration": "1-2 crisp, realistic spoken sentences (12-18 words, concrete visual action)",
      "image_prompt": "Dark atmospheric graphic-novel horror scene matching the exact object/place in narration (NO gore, NO blood, NO children, NO text)"
    }
  ],
  "twist_line": "Final jaw-dropping 1-sentence twist (10-16 words) that chills the spine",
  "description": "2-sentence eerie YouTube Shorts description + 5 horror hashtags",
  "tags": ["psychological horror", "scary stories", "horror shorts", "true scary story", "creepy"],
  "topic_slug": "short-unique-kebab-slug"
}

Provide EXACTLY 6 scenes in "scenes". Every image_prompt must be dark atmospheric scenery/objects/silhouettes with zero graphic violence.
"""


def generate_horror_story(used_topics: list[str], preferred_pillar: str | None = None) -> dict[str, Any]:
    pillar = preferred_pillar if preferred_pillar in HORROR_PILLARS else random.choice(list(HORROR_PILLARS.keys()))
    recent = ", ".join(used_topics[-25:]) if used_topics else "none yet"
    user_prompt = (
        f"Pillar: {pillar} — {HORROR_PILLARS[pillar]}\n"
        f"Already used topics (DO NOT repeat): {recent}\n"
        "Write a grounded, modern, ultra-realistic 40-second psychological horror Short with 6 concrete scenes and a spine-chilling final twist."
    )
    data = call_llm_json(SYSTEM_PROMPT, user_prompt, temperature=0.80, max_tokens=2400, tag="horror_script")
    scenes = data.get("scenes") or []
    if len(scenes) < 6:
        raise ValueError(f"Expected 6 horror scenes, got {len(scenes)}")
    data["scenes"] = scenes[:6]
    data["pillar"] = pillar
    if "#Shorts" not in str(data.get("title", "")):
        data["title"] = f"{str(data.get('title', '3 AM Warning')).strip()[:85]} #Shorts"
    logger.info("Generated grounded horror story [%s]: %s", pillar, data["title"])
    return data
