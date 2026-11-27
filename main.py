"""The Pancham — Autonomous Psychological Horror YouTube Shorts Factory (1/Day Anti-Throttle)."""

from __future__ import annotations

import argparse
import json
import os
import traceback
from datetime import datetime, timezone
from pathlib import Path

from src.generate_art import generate_horror_frames
from src.generate_script import generate_horror_story
from src.generate_voice import generate_horror_voiceover
from src.notify_telegram import _post_telegram, send_failure_alert
from src.render_video import render_horror_video
from src.upload_youtube import upload_short
from src.utils import atomic_write_json, get_logger, safe_read_json

logger = get_logger("main")
REPO_ROOT = Path(__file__).resolve().parent


def run_pipeline(dry_run: bool = False) -> None:
    cfg = json.loads((REPO_ROOT / "config.json").read_text(encoding="utf-8"))
    used_topics = safe_read_json(REPO_ROOT / "used_topics.json", default=[])
    if not isinstance(used_topics, list):
        used_topics = []
    history = safe_read_json(REPO_ROOT / "video_history.json", default=[])
    if not isinstance(history, list):
        history = []

    stage = "script"
    try:
        story = generate_horror_story(used_topics)
        scenes = story["scenes"]

        stage = "voiceover"
        segments = [story["hook"]] + [s["narration"] for s in scenes] + [story["twist_line"]]
        audio_out = REPO_ROOT / "output" / "narration.mp3"
        voice_meta = generate_horror_voiceover(
            segments=segments,
            mp3_path=audio_out,
            voice=cfg.get("voice", "en-US-ChristopherNeural"),
            rate=cfg.get("voice_rate", "-9%"),
            pitch=cfg.get("voice_pitch", "-4Hz"),
        )

        stage = "horror_art"
        art_dir = REPO_ROOT / "remotion" / "public" / "art"
        img_paths = generate_horror_frames([s["image_prompt"] for s in scenes], art_dir)

        timings = voice_meta["timings"]
        scenes_payload = []
        for idx, s in enumerate(scenes):
            t_seg = timings[idx + 1] if (idx + 1) < len(timings) else {"start": idx * 6.0, "end": (idx + 1) * 6.0}
            scenes_payload.append(
                {
                    "img": img_paths[idx],
                    "caption": s.get("caption") or s["narration"][:65],
                    "start": t_seg["start"],
                    "end": t_seg["end"],
                }
            )
        if scenes_payload:
            scenes_payload[0]["start"] = 0.0
            scenes_payload[-1]["end"] = voice_meta["durationSec"]

        stage = "render"
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        output_mp4 = REPO_ROOT / "output" / f"horror_short_{stamp}.mp4"
        render_horror_video(
            audio_path=audio_out,
            duration_sec=voice_meta["durationSec"],
            twist_start_sec=voice_meta["twistStartSec"],
            hook_text=story["hook"],
            twist_line=story["twist_line"],
            scenes_payload=scenes_payload,
            brand_tag=cfg.get("brand_tag", "@ThePancham"),
            output_mp4=output_mp4,
            bgm_volume=float(cfg.get("bgm_volume", 0.20)),
        )

        if dry_run:
            logger.info("DRY RUN complete: %s", output_mp4)
            _post_telegram(
                f"🧪 The Pancham DRY-RUN Ready!\n"
                f"Title: {story['title']}\n"
                f"Duration: {voice_meta['durationSec']}s\n"
                f"Check GitHub Artifacts -> horror-short-preview"
            )
            return

        stage = "upload"
        wait_min = int(os.environ.get("UNLISTED_WAIT_MINUTES", str(cfg.get("unlisted_wait_minutes", 10))))
        slug = story.get("topic_slug") or story["title"]
        res = upload_short(
            video_path=output_mp4,
            title=story["title"],
            description=story["description"],
            tags=story.get("tags", ["psychological horror", "scary stories", "horror shorts"]),
            privacy_status="unlisted_then_public",
            category_id="24",
            made_for_kids=False,
            unlisted_wait_minutes=wait_min,
            schedule_ist_hour=None,
            history=history,
            topic=slug,
            contains_synthetic_media=bool(cfg.get("contains_synthetic_media", False)),
        )
        video_id = res.get("video_id", "")
        video_url = res.get("url") or (f"https://www.youtube.com/shorts/{video_id}" if video_id else "")

        used_topics.append(slug)
        history.append(
            {
                "video_id": video_id,
                "title": story["title"],
                "pillar": story.get("pillar"),
                "topic": slug,
                "published_at": datetime.now(timezone.utc).isoformat(),
            }
        )
        atomic_write_json(REPO_ROOT / "used_topics.json", used_topics[-200:], create_backup=False)
        atomic_write_json(REPO_ROOT / "video_history.json", history[-200:], create_backup=False)

        _post_telegram(
            f"🩸 The Pancham Horror Short LIVE!\n"
            f"Title: {story['title']}\n"
            f"Pillar: {story.get('pillar')}\n"
            f"Link: {video_url}"
        )
    except Exception as exc:
        logger.error("Pipeline failed at '%s': %s", stage, exc)
        logger.debug(traceback.format_exc())
        send_failure_alert(stage, str(exc))
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    run_pipeline(dry_run=args.dry_run)
