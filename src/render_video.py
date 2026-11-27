"""Render 45-55s Psychological Horror Short with YouTube Audio Library bgm/ auto-picker + eerie sub-bass drone fallback."""

from __future__ import annotations

import json
import random
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np

from src.utils import atomic_write_json, get_logger

logger = get_logger("horror_render")

SUPPORTED_BGM_EXTS = {".mp3", ".wav", ".m4a", ".ogg", ".flac"}


def pick_bgm_track(bgm_dir: Path) -> Path | None:
    if not bgm_dir.exists() or not bgm_dir.is_dir():
        return None
    candidates = [
        p for p in sorted(bgm_dir.iterdir())
        if p.is_file() and p.suffix.lower() in SUPPORTED_BGM_EXTS and p.stat().st_size > 4096
    ]
    if not candidates:
        return None
    chosen = random.choice(candidates)
    logger.info("Picked horror bgm/ track: %s (from %d available)", chosen.name, len(candidates))
    return chosen


def _probe_audio_duration(audio_path: Path) -> float:
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)],
            text=True,
        ).strip()
        return max(0.0, float(out))
    except Exception:
        return 0.0


def build_eerie_horror_drone(duration: float, twist_sec: float, out_wav: Path, sr: int = 22050) -> Path:
    """100% original eerie low sub-bass horror drone + subtle tension hit on the final twist."""
    n = int((duration + 1.5) * sr)
    t = np.linspace(0.0, n / float(sr), n, endpoint=False, dtype=np.float32)
    # Slow detuned dark sub-bass drone (55 Hz + 56.2 Hz + 82.4 Hz)
    lfo = 0.55 + 0.45 * np.sin(2.0 * np.pi * 0.14 * t)
    drone = (
        0.45 * np.sin(2.0 * np.pi * 55.0 * t)
        + 0.30 * np.sin(2.0 * np.pi * 56.2 * t)
        + 0.18 * np.sin(2.0 * np.pi * 82.4 * t) * lfo
        + 0.08 * np.sin(2.0 * np.pi * 164.8 * t) * np.sin(2.0 * np.pi * 0.09 * t)
    )
    # Subtle low-end boom right at the final twist
    twist_idx = int(max(0.0, twist_sec - 0.15) * sr)
    boom_len = int(1.6 * sr)
    if twist_idx + boom_len < n:
        bt = np.linspace(0.0, 1.6, boom_len, endpoint=False, dtype=np.float32)
        boom = 0.75 * np.sin(2.0 * np.pi * (72.0 - 30.0 * bt / 1.6) * bt) * np.exp(-2.8 * bt)
        drone[twist_idx : twist_idx + boom_len] += boom

    fade = min(n // 6, int(1.2 * sr))
    drone[:fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)
    drone[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    drone = np.clip(drone / max(1e-5, float(np.max(np.abs(drone)))) * 0.85, -0.95, 0.95)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes((drone * 32767).astype(np.int16).tobytes())
    return out_wav


def _mix_audio(audio_path: Path, bgm_path: Path, mixed_audio: Path, duration_sec: float, bgm_volume: float, start_offset: float = 0.0) -> None:
    fade_out_start = max(0.5, round(duration_sec - 1.2, 2))
    fc = (
        f"[0:a]apad=pad_dur=1.2,asplit=2[vo][sc];"
        f"[1:a]volume={bgm_volume},afade=t=in:st=0:d=0.8,afade=t=out:st={fade_out_start}:d=1.0[bg];"
        f"[bg][sc]sidechaincompress=threshold=0.04:ratio=4:attack=30:release=320[bgd];"
        f"[vo][bgd]amix=inputs=2:duration=first[aout]"
    )
    cmd = ["ffmpeg", "-y", "-i", str(audio_path)]
    if start_offset > 0.0:
        cmd.extend(["-ss", f"{start_offset:.2f}"])
    cmd.extend(["-stream_loop", "-1", "-i", str(bgm_path), "-filter_complex", fc, "-map", "[aout]", "-t", str(duration_sec), "-c:a", "libmp3lame", "-b:a", "192k", str(mixed_audio)])
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def render_horror_video(
    audio_path: Path,
    duration_sec: float,
    twist_start_sec: float,
    hook_text: str,
    twist_line: str,
    scenes_payload: list[dict[str, Any]],
    brand_tag: str,
    output_mp4: Path,
    bgm_volume: float = 0.20,
    gl_renderer: str = "swangle",
) -> Path:
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    repo_root = Path(__file__).resolve().parent.parent
    remotion_dir = repo_root / "remotion"
    public_dir = remotion_dir / "public"
    public_dir.mkdir(parents=True, exist_ok=True)

    mixed_audio = public_dir / "mixed_audio.mp3"
    custom_bgm = pick_bgm_track(repo_root / "bgm")
    mixed_ok = False
    if custom_bgm is not None:
        try:
            track_dur = _probe_audio_duration(custom_bgm)
            offset = round(random.uniform(8.0, track_dur - duration_sec - 5.0), 2) if track_dur > duration_sec + 18.0 else 0.0
            _mix_audio(audio_path, custom_bgm, mixed_audio, duration_sec, min(bgm_volume, 0.17), offset)
            mixed_ok = True
        except Exception as exc:
            logger.warning("Custom bgm/ mix failed (%s); falling back to eerie drone.", exc)

    if not mixed_ok:
        tmp_bgm = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        tmp_bgm.close()
        try:
            build_eerie_horror_drone(duration_sec, twist_start_sec, Path(tmp_bgm.name))
            _mix_audio(audio_path, Path(tmp_bgm.name), mixed_audio, duration_sec, bgm_volume, 0.0)
        finally:
            Path(tmp_bgm.name).unlink(missing_ok=True)

    props_file = remotion_dir / "render_props.json"
    atomic_write_json(
        props_file,
        {
            "durationSec": duration_sec,
            "twistStartSec": twist_start_sec,
            "audioUrl": "mixed_audio.mp3",
            "hookText": hook_text,
            "twistLine": twist_line,
            "scenes": scenes_payload,
            "brandTag": brand_tag,
        },
        create_backup=False,
    )
    subprocess.run(
        ["npx", "remotion", "render", "src/index.ts", "HorrorShort", str(output_mp4.resolve()), f"--props={props_file.resolve()}", f"--gl={gl_renderer}"],
        cwd=str(remotion_dir),
        check=True,
    )
    if not output_mp4.exists() or output_mp4.stat().st_size < 60_000:
        raise ValueError(f"Rendered horror video missing or too small: {output_mp4}")
    logger.info("Rendered Horror Short: %.2f MB", output_mp4.stat().st_size / (1024 * 1024))
    return output_mp4


def validate_rendered_video(video_path: Path) -> dict[str, Any]:
    if not video_path.exists() or video_path.stat().st_size < 60_000:
        raise ValueError(f"Rendered video missing or too small: {video_path}")
    info = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type", "-of", "json", str(video_path)],
            text=True,
        )
    )
    dur = float(info.get("format", {}).get("duration", 0.0))
    return {"duration": round(dur, 2), "size_bytes": video_path.stat().st_size}
