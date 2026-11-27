"""Synthesize chilling, slow-burn English horror narration with 5-step Edge-TTS retry + scene timing."""

from __future__ import annotations

import asyncio
import re
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any


from src.utils import get_logger

logger = get_logger("horror_voice")


def _clean_tts_text(text: str) -> str:
    txt = str(text or "")
    txt = txt.replace("\u2014", ", ").replace("\u2013", ", ").replace("\u2018", "'").replace("\u2019", "'")
    txt = txt.replace("\u201c", '"').replace("\u201d", '"').replace("...", ".")
    txt = re.sub(r"[^\x20-\x7E]", " ", txt)
    txt = re.sub(r"\s{2,}", " ", txt).strip()
    return txt or "Listen closely before the lights go out."


def _probe_duration(path: Path) -> float:
    return max(
        1.5,
        float(
            subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
                text=True,
            ).strip()
        ),
    )


async def _synth_once(text: str, voice: str, rate: str, pitch: str, out_mp3: Path) -> None:
    import edge_tts
    await edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch).save(str(out_mp3))


def _synth_with_retry(text: str, voice: str, rate: str, pitch: str, out_mp3: Path) -> None:
    clean = _clean_tts_text(text)
    attempts = [
        (voice, rate, pitch),
        (voice, rate, "+0Hz"),
        ("en-US-ChristopherNeural", "-8%", "+0Hz"),
        ("en-US-AndrewNeural", "-8%", "+0Hz"),
        ("en-US-GuyNeural", "-6%", "+0Hz"),
    ]
    last_err: Exception | None = None
    for idx, (v, r, p) in enumerate(attempts, start=1):
        try:
            if idx > 1:
                time.sleep(1.5)
            asyncio.run(_synth_once(clean, v, r, p, out_mp3))
            if out_mp3.exists() and out_mp3.stat().st_size > 1000:
                if idx > 1:
                    logger.info("Horror TTS succeeded on fallback #%d (%s)", idx, v)
                return
        except Exception as exc:
            last_err = exc
            logger.warning("Edge-TTS attempt #%d (%s) failed: %s", idx, v, exc)
    raise RuntimeError(f"Edge-TTS failed across all fallback voices: {last_err}")


def generate_horror_voiceover(
    segments: list[str],
    mp3_path: Path,
    voice: str = "en-US-ChristopherNeural",
    rate: str = "-9%",
    pitch: str = "-4Hz",
) -> dict[str, Any]:
    """Synthesize each segment (hook + scenes + twist) with eerie pauses and return exact scene timings."""
    mp3_path.parent.mkdir(parents=True, exist_ok=True)
    timings: list[dict[str, float]] = []
    with tempfile.TemporaryDirectory(prefix="horror_tts_") as td:
        tmp = Path(td)
        gap_short = tmp / "gap_short.wav"
        gap_twist = tmp / "gap_twist.wav"
        subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "0.35", str(gap_short)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "0.75", str(gap_twist)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        concat_lines: list[str] = []
        cursor = 0.0
        for i, seg_text in enumerate(segments):
            p_mp3 = tmp / f"s_{i}.mp3"
            p_wav = tmp / f"s_{i}.wav"
            _synth_with_retry(seg_text, voice, rate, pitch, p_mp3)
            subprocess.run(["ffmpeg", "-y", "-i", str(p_mp3), "-ar", "24000", "-ac", "1", str(p_wav)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            dur = _probe_duration(p_wav)
            timings.append({"start": round(cursor, 2), "end": round(cursor + dur, 2), "duration": round(dur, 2)})
            concat_lines.append(f"file '{p_wav.as_posix()}'")
            cursor += dur
            if i < len(segments) - 1:
                is_before_twist = (i == len(segments) - 2)
                g_file = gap_twist if is_before_twist else gap_short
                concat_lines.append(f"file '{g_file.as_posix()}'")
                cursor += 0.75 if is_before_twist else 0.35

        concat = tmp / "concat.txt"
        concat.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat), "-c:a", "libmp3lame", "-b:a", "192k", str(mp3_path)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )

    total_sec = round(cursor + 1.2, 2)
    twist_start = timings[-1]["start"] if timings else max(1.0, total_sec - 5.0)
    logger.info("Synthesized horror narration: %.1fs total (%d segments, twist at %.1fs)", total_sec, len(segments), twist_start)
    return {"durationSec": total_sec, "twistStartSec": twist_start, "timings": timings}
