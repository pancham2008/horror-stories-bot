"""Render 38-45s Psychological Horror Short with YouTube Audio Library bgm/ + cinematic twist sub-bass boom."""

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


def build_twist_boom_sfx(duration: float, twist_sec: float, out_wav: Path, sr: int = 22050, cut_times: list[float] | None = None) -> Path:
    """Subtle deep cinematic sub-bass tension boom placed right on the final plot twist."""
    n = int((duration + 1.0) * sr)
    buf = np.zeros(n, dtype=np.float32)
    idx = int(max(0.0, twist_sec - 0.12) * sr)
    boom_len = int(1.8 * sr)
    if idx + boom_len < n:
        bt = np.linspace(0.0, 1.8, boom_len, endpoint=False, dtype=np.float32)
        boom = 0.85 * np.sin(2.0 * np.pi * (68.0 - 28.0 * bt / 1.8) * bt) * np.exp(-2.4 * bt)
        buf[idx : idx + boom_len] += boom
    # Skill #4 Pattern Interrupt: subtle low horror thump on scene transitions
    thump_len = int(0.24 * sr)
    tt = np.linspace(0.0, 0.24, thump_len, endpoint=False, dtype=np.float32)
    thump = 0.28 * np.sin(2.0 * np.pi * (95.0 - 45.0 * tt / 0.24) * tt) * np.exp(-9.0 * tt)
    for ct in (cut_times or []):
        if 0.6 < ct < max(0.7, twist_sec - 0.5):
            c_idx = int(max(0.0, ct - 0.04) * sr)
            if c_idx + thump_len < n:
                buf[c_idx : c_idx + thump_len] += thump
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes((np.clip(buf, -0.95, 0.95) * 32767).astype(np.int16).tobytes())
    return out_wav


def build_eerie_horror_drone(duration: float, twist_sec: float, out_wav: Path, sr: int = 22050) -> Path:
    """100% original eerie low sub-bass horror drone + twist boom fallback."""
    n = int((duration + 1.5) * sr)
    t = np.linspace(0.0, n / float(sr), n, endpoint=False, dtype=np.float32)
    lfo = 0.55 + 0.45 * np.sin(2.0 * np.pi * 0.14 * t)
    drone = (
        0.45 * np.sin(2.0 * np.pi * 55.0 * t)
        + 0.30 * np.sin(2.0 * np.pi * 56.2 * t)
        + 0.18 * np.sin(2.0 * np.pi * 82.4 * t) * lfo
        + 0.08 * np.sin(2.0 * np.pi * 164.8 * t) * np.sin(2.0 * np.pi * 0.09 * t)
    )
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


def _mix_audio_with_sfx(
    audio_path: Path,
    bgm_path: Path,
    sfx_path: Path | None,
    mixed_audio: Path,
    duration_sec: float,
    bgm_volume: float,
    start_offset: float = 0.0,
) -> None:
    fade_out_start = max(0.5, round(duration_sec - 1.2, 2))
    cmd = ["ffmpeg", "-y", "-i", str(audio_path)]
    if start_offset > 0.0:
        cmd.extend(["-ss", f"{start_offset:.2f}"])
    cmd.extend(["-stream_loop", "-1", "-i", str(bgm_path)])
    if sfx_path is not None:
        cmd.extend(["-i", str(sfx_path)])
        fc = (
            f"[0:a]apad=pad_dur=1.1,asplit=2[vo][sc];"
            f"[1:a]volume={bgm_volume},afade=t=in:st=0:d=0.8,afade=t=out:st={fade_out_start}:d=1.0[bg];"
            f"[bg][sc]sidechaincompress=threshold=0.04:ratio=4:attack=30:release=320[bgd];"
            f"[2:a]volume=0.32[sfx];"
            f"[vo][bgd][sfx]amix=inputs=3:duration=first:normalize=0[aout]"
        )
    else:
        fc = (
            f"[0:a]apad=pad_dur=1.1,asplit=2[vo][sc];"
            f"[1:a]volume={bgm_volume},afade=t=in:st=0:d=0.8,afade=t=out:st={fade_out_start}:d=1.0[bg];"
            f"[bg][sc]sidechaincompress=threshold=0.04:ratio=4:attack=30:release=320[bgd];"
            f"[vo][bgd]amix=inputs=2:duration=first:normalize=0[aout]"
        )
    cmd.extend(["-filter_complex", fc, "-map", "[aout]", "-t", str(duration_sec), "-c:a", "libmp3lame", "-b:a", "192k", str(mixed_audio)])
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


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


def render_horror_video(
    audio_path: Path,
    duration_sec: float,
    twist_start_sec: float,
    hook_text: str,
    twist_line: str,
    scenes_payload: list[dict[str, Any]],
    captions_payload: list[dict[str, Any]],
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
        tmp_sfx = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        tmp_sfx.close()
        try:
            build_twist_boom_sfx(duration_sec, twist_start_sec, Path(tmp_sfx.name), cut_times=[float(s.get('start', 0.0)) for s in scenes_payload[1:]])
            track_dur = _probe_audio_duration(custom_bgm)
            offset = round(random.uniform(8.0, track_dur - duration_sec - 5.0), 2) if track_dur > duration_sec + 18.0 else 0.0
            _mix_audio_with_sfx(audio_path, custom_bgm, Path(tmp_sfx.name), mixed_audio, duration_sec, min(bgm_volume, 0.17), offset)
            mixed_ok = True
        except Exception as exc:
            logger.warning("Custom bgm/ mix failed (%s); falling back to eerie drone.", exc)
        finally:
            Path(tmp_sfx.name).unlink(missing_ok=True)

    if not mixed_ok:
        tmp_bgm = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        tmp_bgm.close()
        try:
            build_eerie_horror_drone(duration_sec, twist_start_sec, Path(tmp_bgm.name))
            _mix_audio_with_sfx(audio_path, Path(tmp_bgm.name), None, mixed_audio, duration_sec, bgm_volume, 0.0)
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
            "captions": captions_payload,
            "brandTag": brand_tag,
        },
        create_backup=False,
    )
    subprocess.run(
        ["npx", "remotion", "render", "src/index.ts", "HorrorShort", str(output_mp4.resolve()), f"--props={props_file.resolve()}", f"--gl={gl_renderer}"],
        cwd=str(remotion_dir),
        check=True,
    )
    meta = validate_rendered_video(output_mp4)
    logger.info("Rendered Horror Short v2: %.2fs (%.2f MB)", meta["duration"], meta["size_bytes"] / (1024 * 1024))
    return output_mp4
