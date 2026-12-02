"""Generate 9-Skill + Kallaway Storytelling 40-46s Psychological Horror Shorts for @ThePancham."""

from __future__ import annotations

import random
from typing import Any

from src.llm_router import call_llm_json
from src.utils import get_logger

logger = get_logger("horror_script")

HORROR_PILLARS: dict[str, str] = {
    "smart_home_dread": "Everyday modern tech revealing an intruder or uncanny glitch (smart doorbell motion alert at 3:12 AM, baby monitor whisper, AirDrop photo from inside your closet).",
    "perception_glitch": "Scientific/sensory psychological horror grounded in real life (40ms saccade blind spot, tinnitus masking a voice, headphone latency, mirror blinking 0.3s late).",
    "midnight_rules": "Concrete eerie 3 AM rules left by a landlord or night-shift coworker for an apartment, elevator, or highway — where Rule 3 is terrifying.",
    "liminal_encounters": "Realistic late-night encounter in a quiet everyday place (last subway car, 24-hour laundromat, empty hotel floor, foggy garage) with one impossible detail.",
    "found_audio_logs": "Chilling voicemail, dashcam clip, or room-tone audio recording where replaying the last 3 seconds exposes a terrifying realization.",
}

SYSTEM_PROMPT = """You are an elite USA psychological horror YouTube Shorts scriptwriter for @ThePancham.
Follow the EXACT Short-Form Storytelling Framework (zero poetic fluff, concrete timestamps/objects, simple everyday words):

CRITICAL STYLE RULES:
- BAN vague dreamy cliches (NEVER write "walls whispered my name", "door of my own mind", "endless void").
- Strictly 100% advertiser-friendly (NO graphic gore, NO blood, NO self-harm, NO children in danger).
- Total spoken script: 100-122 words (~40-46 seconds).

MANDATORY 6-SCENE STRUCTURE:
- "hook" (Four S's: Subject in line 1, clear Stakes, Simple words, Superclear): 8-13 words with a concrete time or object.
- Scene 1 (LOCK-IN ZONE): Double down on the eerie proof or contrast so the viewer thinks "I have to hear what happened."
- Scene 2 & Scene 3 (BODY BLOCK 1 — Dread Hit #1): First chilling, concrete discovery.
- Scene 4 (20-25s REHOOK — Attention Reset): 1 clean contrast pivot ("I thought it was just a glitch—until I zoomed in...") to reset attention.
- Scene 5 & Scene 6 (BODY BLOCK 2 — Dread Hit #2): Escalate tension right to the edge of the reveal.
- "twist_line": Jaw-dropping 1-sentence twist that recontextualizes the hook + ultra-short YES/NO question & subscribe CTA.

CAPTIONS THAT CONVERT:
- "description": Add 1 chilling bonus clue/detail not spoken in the video + 5 horror hashtags.
- "pinned_comment": 1 short, eerie question comment with 1 emoji to post immediately after upload.

Output STRICT JSON with these exact keys:
{
  "title": "Curiosity-gap horror title under 56 chars + 1 subtle emoji + #Shorts",
  "hook": "Four S's 2-second concrete horror hook (8-13 words)",
  "scenes": [
    {
      "role": "lock_in | body_1 | rehook | body_2",
      "narration": "1-2 crisp, concrete spoken sentences (12-17 words)",
      "image_prompt": "Dark atmospheric graphic-novel horror scene matching the exact object/place (NO gore, NO blood, NO children, NO text)"
    }
  ],
  "twist_line": "Chilling final twist + ultra-short comment question & subscribe CTA (14-22 words)",
  "description": "Bonus chilling clue + 5 horror hashtags",
  "pinned_comment": "Short eerie 1-line comment with 1 emoji",
  "tags": ["psychological horror", "scary stories", "horror shorts", "true scary story", "creepy"],
  "topic_slug": "short-unique-kebab-slug"
}

Provide EXACTLY 6 scenes in "scenes".
"""


def choose_pillar_80_20(history: list[dict[str, Any]] | None = None, preferred_pillar: str | None = None) -> str:
    if preferred_pillar in HORROR_PILLARS:
        return preferred_pillar
    if history and random.random() < 0.80:
        scores: dict[str, list[float]] = {}
        for item in history:
            p = item.get("pillar")
            v = item.get("views")
            if p in HORROR_PILLARS and isinstance(v, (int, float)) and v > 0:
                scores.setdefault(p, []).append(float(v))
        if scores:
            best = max(scores.items(), key=lambda kv: sum(kv[1]) / len(kv[1]))[0]
            logger.info("80/20 Analytics selected winning horror pillar: %s", best)
            return best
    return random.choice(list(HORROR_PILLARS.keys()))



def get_ceo_radar_hint() -> str:
    """Reads Master Empire CEO v6.0 directives & 8-Niche Competitor Radar angle (crash-safe)."""
    try:
        import json as _json
        from pathlib import Path as _Path
        p = _Path("config/ceo_directives.json")
        if not p.exists():
            return ""
        d = _json.loads(p.read_text(encoding="utf-8"))
        parts: list[str] = []
        angle = str((d.get("radar_opportunity") or {}).get("recommended_angle") or "").strip()
        if angle:
            parts.append(f"TRENDING NICHE DEMAND (100% original psychological horror story, NEVER copy): {angle}")
        winners = [str(w) for w in (d.get("winner_hooks") or [])[-3:] if w]
        if winners:
            parts.append("PROVEN WINNER HOOKS TO EMULATE: " + " | ".join(winners))
        avoids = [str(a) for a in (d.get("avoid_lessons") or [])[-3:] if a]
        if avoids:
            parts.append("AVOID: " + " | ".join(avoids))
        return ("\n" + "\n".join(parts)) if parts else ""
    except Exception:
        return ""


def generate_horror_story(
    used_topics: list[str],
    preferred_pillar: str | None = None,
    history: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    pillar = choose_pillar_80_20(history, preferred_pillar)
    recent = ", ".join(used_topics[-25:]) if used_topics else "none yet"
    user_prompt = (
        f"Pillar: {pillar} — {HORROR_PILLARS[pillar]}\n"
        f"Already used topics (DO NOT repeat): {recent}\n"
        "Apply Four S's Hook -> Lock-In Zone -> Body Block 1 -> 20s Rehook -> Body Block 2 -> Twist + Direct CTA."
    )
    user_prompt = user_prompt + get_ceo_radar_hint()
    data = call_llm_json(SYSTEM_PROMPT, user_prompt, temperature=0.80, max_tokens=2600, tag="horror_script")
    scenes = data.get("scenes") or []
    if len(scenes) < 6:
        raise ValueError(f"Expected 6 horror scenes, got {len(scenes)}")
    data["scenes"] = scenes[:6]
    data["pillar"] = pillar
    if "#Shorts" not in str(data.get("title", "")):
        data["title"] = f"{str(data.get('title', '3 AM Warning')).strip()[:85]} #Shorts"
    logger.info("Generated 9-skill horror story [%s]: %s", pillar, data["title"])
    return data
