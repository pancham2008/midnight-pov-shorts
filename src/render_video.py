"""Render 10-15s Nostalgic White-Header Anime POV Short with warm ambient piano BGM (100% Copyright-Free)."""

from __future__ import annotations

import json
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np

from src.utils import atomic_write_json, get_logger

logger = get_logger("render_pov")


def build_nostalgic_ambient_bgm(duration: float, out_wav: Path, sr: int = 22050) -> Path:
    """Warm, emotional slow minor-chord ambient piano pad (100% original & copyright-free)."""
    n = int((duration + 1.0) * sr)
    t = np.linspace(0.0, n / float(sr), n, endpoint=False, dtype=np.float32)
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


def validate_rendered_video(video_path: Path) -> dict[str, Any]:
    if not video_path.exists() or video_path.stat().st_size < 40_000:
        raise ValueError(f"Rendered video missing or too small: {video_path}")
    info = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type", "-of", "json", str(video_path)],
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

    tmp_bgm = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    tmp_bgm.close()
    mixed_audio = public_dir / "mixed_audio.mp3"
    try:
        build_nostalgic_ambient_bgm(duration_sec, Path(tmp_bgm.name))
        fc = f"[0:a]apad=pad_dur=1.4,asplit=2[vo][sc];[1:a]volume={bgm_volume}[bg];[bg][sc]sidechaincompress=threshold=0.04:ratio=4:attack=30:release=300[bgd];[vo][bgd]amix=inputs=2:duration=first[aout]"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(audio_path), "-stream_loop", "-1", "-i", tmp_bgm.name, "-filter_complex", fc, "-map", "[aout]", "-t", str(duration_sec), "-c:a", "libmp3lame", "-b:a", "192k", str(mixed_audio)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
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
        ["npx", "remotion", "render", "src/index.ts", "PovShort", str(output_mp4.resolve()), f"--props={props_file.resolve()}", f"--gl={gl_renderer}"],
        cwd=str(remotion_dir),
        check=True,
    )
    meta = validate_rendered_video(output_mp4)
    logger.info("Rendered MidnightPOV Short: %.2fs (%.2f MB)", meta["duration"], meta["size_bytes"] / (1024 * 1024))
    return output_mp4
