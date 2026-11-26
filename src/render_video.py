"""Render 10-15s Nostalgic White-Header Anime POV Short with YouTube Audio Library bgm/ auto-picker + ambient fallback."""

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

logger = get_logger("render_pov")

SUPPORTED_BGM_EXTS = {".mp3", ".wav", ".m4a", ".ogg", ".flac"}


def pick_bgm_track(bgm_dir: Path) -> Path | None:
    """Randomly select a valid audio track from repo's bgm/ folder, or return None if empty."""
    if not bgm_dir.exists() or not bgm_dir.is_dir():
        return None
    candidates = [
        p
        for p in sorted(bgm_dir.iterdir())
        if p.is_file() and p.suffix.lower() in SUPPORTED_BGM_EXTS and p.stat().st_size > 4096
    ]
    if not candidates:
        return None
    chosen = random.choice(candidates)
    logger.info("Picked bgm/ track: %s (from %d available)", chosen.name, len(candidates))
    return chosen


def _probe_audio_duration(audio_path: Path) -> float:
    try:
        out = subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(audio_path),
            ],
            text=True,
        ).strip()
        return max(0.0, float(out))
    except Exception:
        return 0.0


def build_nostalgic_ambient_bgm(duration: float, out_wav: Path, sr: int = 22050) -> Path:
    """Warm, emotional slow minor-chord ambient piano pad (100% original & copyright-free fallback)."""
    n = int((duration + 1.0) * sr)
    chords = [
        [220.00, 261.63, 329.63, 440.00],  # Am
        [174.61, 220.00, 261.63, 349.23],  # F
        [130.81, 196.00, 261.63, 329.63],  # C
        [196.00, 246.94, 293.66, 392.00],  # G
    ]
    bar = 3.5
    buf = np.zeros(n, dtype=np.float32)
    for ci, notes in enumerate(chords):
        start_s = ci * bar
        while start_s < duration + 0.5:
            p0 = int(start_s * sr)
            p1 = min(n, int((start_s + bar) * sr))
            if p1 > p0:
                lt = np.linspace(0.0, (p1 - p0) / float(sr), p1 - p0, endpoint=False, dtype=np.float32)
                env = np.minimum(1.0, lt / 0.35) * np.exp(-0.55 * lt)
                chord_w = sum(np.sin(2.0 * np.pi * f * lt) for f in notes) * 0.22 * env
                buf[p0:p1] += chord_w
            start_s += bar * len(chords)

    buf = np.convolve(buf, np.ones(9, dtype=np.float32) / 9.0, mode="same")
    fade = min(n // 5, int(1.2 * sr))
    buf[:fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)
    buf[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    buf = np.clip(buf / max(1e-5, float(np.max(np.abs(buf)))) * 0.82, -0.95, 0.95)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes((buf * 32767).astype(np.int16).tobytes())
    return out_wav


def _mix_voice_and_bgm(
    audio_path: Path,
    bgm_path: Path,
    mixed_audio: Path,
    duration_sec: float,
    bgm_volume: float,
    start_offset: float = 0.0,
) -> None:
    fade_out_start = max(0.5, round(duration_sec - 1.0, 2))
    fc = (
        f"[0:a]apad=pad_dur=1.4,asplit=2[vo][sc];"
        f"[1:a]volume={bgm_volume},afade=t=in:st=0:d=0.7,afade=t=out:st={fade_out_start}:d=0.9[bg];"
        f"[bg][sc]sidechaincompress=threshold=0.04:ratio=4:attack=30:release=300[bgd];"
        f"[vo][bgd]amix=inputs=2:duration=first[aout]"
    )
    cmd = ["ffmpeg", "-y", "-i", str(audio_path)]
    if start_offset > 0.0:
        cmd.extend(["-ss", f"{start_offset:.2f}"])
    cmd.extend(
        [
            "-stream_loop",
            "-1",
            "-i",
            str(bgm_path),
            "-filter_complex",
            fc,
            "-map",
            "[aout]",
            "-t",
            str(duration_sec),
            "-c:a",
            "libmp3lame",
            "-b:a",
            "192k",
            str(mixed_audio),
        ]
    )
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def validate_rendered_video(video_path: Path) -> dict[str, Any]:
    if not video_path.exists() or video_path.stat().st_size < 40_000:
        raise ValueError(f"Rendered video missing or too small: {video_path}")
    info = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration:stream=codec_type",
                "-of",
                "json",
                str(video_path),
            ],
            text=True,
        )
    )
    dur = float(info.get("format", {}).get("duration", 0.0))
    return {"duration": round(dur, 2), "size_bytes": video_path.stat().st_size}


def render_pov_video(
    audio_path: Path,
    duration_sec: float,
    split_sec: float,
    header_text: str,
    line1: str,
    line2: str,
    img1: str,
    img2: str,
    atmosphere: str,
    brand_tag: str,
    output_mp4: Path,
    bgm_volume: float = 0.24,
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
            offset = 0.0
            if track_dur > duration_sec + 18.0:
                offset = round(random.uniform(8.0, track_dur - duration_sec - 5.0), 2)
            # Keep YouTube Audio Library tracks slightly softer under voiceover
            custom_vol = min(bgm_volume, 0.18)
            _mix_voice_and_bgm(
                audio_path=audio_path,
                bgm_path=custom_bgm,
                mixed_audio=mixed_audio,
                duration_sec=duration_sec,
                bgm_volume=custom_vol,
                start_offset=offset,
            )
            mixed_ok = True
        except Exception as exc:
            logger.warning("Custom bgm/ mix failed for %s (%s); falling back to ambient piano.", custom_bgm.name, exc)

    if not mixed_ok:
        tmp_bgm = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        tmp_bgm.close()
        try:
            build_nostalgic_ambient_bgm(duration_sec, Path(tmp_bgm.name))
            _mix_voice_and_bgm(
                audio_path=audio_path,
                bgm_path=Path(tmp_bgm.name),
                mixed_audio=mixed_audio,
                duration_sec=duration_sec,
                bgm_volume=bgm_volume,
                start_offset=0.0,
            )
        finally:
            Path(tmp_bgm.name).unlink(missing_ok=True)

    props_file = remotion_dir / "render_props.json"
    atomic_write_json(
        props_file,
        {
            "durationSec": duration_sec,
            "splitSec": split_sec,
            "audioUrl": "mixed_audio.mp3",
            "headerText": header_text,
            "line1": line1,
            "line2": line2,
            "img1": img1,
            "img2": img2,
            "atmosphere": atmosphere,
            "brandTag": brand_tag,
        },
        create_backup=False,
    )
    subprocess.run(
        [
            "npx",
            "remotion",
            "render",
            "src/index.ts",
            "PovShort",
            str(output_mp4.resolve()),
            f"--props={props_file.resolve()}",
            f"--gl={gl_renderer}",
        ],
        cwd=str(remotion_dir),
        check=True,
    )
    meta = validate_rendered_video(output_mp4)
    logger.info("Rendered MidnightPOV Short: %.2fs (%.2f MB)", meta["duration"], meta["size_bytes"] / (1024 * 1024))
    return output_mp4
