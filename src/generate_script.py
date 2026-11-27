"""Generate chilling, 100% monetization-safe 45-55s psychological horror Shorts scripts."""

from __future__ import annotations

import random
from typing import Any

from src.llm_router import call_llm_json
from src.utils import get_logger

logger = get_logger("horror_script")

HORROR_PILLARS: dict[str, str] = {
    "perception_glitch": "Uncanny human perception or sensory glitch (like saccade blind spots, tinnitus hiding a whisper, headphone latency revealing lost autonomy, or mirror lag).",
    "midnight_rules": "Eerie 3 AM survival rules for an ordinary place (apartment hallway, night-shift diner, empty elevator, rural highway) where breaking Rule #3 reveals a chilling twist.",
    "liminal_encounters": "Unsettling late-night encounter in an empty liminal space (last subway car, 24-hour laundromat, fog-covered parking garage, empty hotel corridor).",
    "found_audio_logs": "Chilling short audio/voicemail discovery (a baby monitor recording, a voicemail from your own number, a 30-second room-tone recording that erases a voice).",
    "two_twist_micro_horror": "Tight first-person psychological horror story with an eerie middle clue and a jaw-dropping final 3-second plot twist that forces an instant re-watch.",
}

SYSTEM_PROMPT = """You are an elite psychological horror YouTube Shorts writer for @ThePancham (USA/Global adult audience).
Write an ORIGINAL, chilling, 100% monetization-safe psychological horror micro-story (strictly NO graphic gore, NO blood, NO self-harm, NO real crimes, NO children in danger).
Focus on dread, eerie silence, uncanny logic, and a killer final twist.

Output STRICT JSON with these exact keys:
{
  "title": "Curiosity-gap horror title under 58 chars + 1 subtle emoji + #Shorts",
  "hook": "Opening 2-second spoken hook (8-14 words) that stops the scroll immediately",
  "scenes": [
    {
      "narration": "1-2 short, tense spoken sentences (16-24 words)",
      "caption": "Punchy 4-7 word on-screen subtitle highlight",
      "image_prompt": "Dark atmospheric graphic-novel horror scenery description (NO gore, NO blood, NO children, NO text in image)"
    }
  ],
  "twist_line": "Final chilling 1-sentence twist (10-18 words) that loops back to the hook",
  "description": "2-sentence eerie YouTube Shorts description + 5 relevant horror hashtags",
  "tags": ["psychological horror", "scary stories", "horror shorts", "creepy", "thriller"],
  "topic_slug": "short-unique-kebab-slug"
}

Rules:
- Provide EXACTLY 6 scenes in "scenes". Total spoken words (hook + 6 scene narrations + twist_line) must be 115-145 words (~45-55 seconds).
- Every image_prompt must describe pure atmospheric horror environments/silhouettes (misty corridor, glowing red exit sign, dim elevator, foggy window, shadow silhouette) with zero graphic violence so image filters never reject it.
"""


def generate_horror_story(used_topics: list[str], preferred_pillar: str | None = None) -> dict[str, Any]:
    pillar = preferred_pillar if preferred_pillar in HORROR_PILLARS else random.choice(list(HORROR_PILLARS.keys()))
    recent = ", ".join(used_topics[-25:]) if used_topics else "none yet"
    user_prompt = (
        f"Pillar: {pillar} — {HORROR_PILLARS[pillar]}\n"
        f"Already used topics (DO NOT repeat): {recent}\n"
        "Create a brand-new, bone-chilling psychological horror Short with 6 visual scenes and an unforgettable final twist."
    )
    data = call_llm_json(SYSTEM_PROMPT, user_prompt, temperature=0.82, max_tokens=2600, tag="horror_script")
    scenes = data.get("scenes") or []
    if len(scenes) < 6:
        raise ValueError(f"Expected 6 horror scenes, got {len(scenes)}")
    data["scenes"] = scenes[:6]
    data["pillar"] = pillar
    if "#Shorts" not in str(data.get("title", "")):
        data["title"] = f"{str(data.get('title', 'Midnight Warning')).strip()[:85]} #Shorts"
    logger.info("Generated horror story [%s]: %s", pillar, data["title"])
    return data
