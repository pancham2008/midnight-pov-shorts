"""Synthesize deep, calm, reflective English voiceover for 10-15s POV Shorts."""

from __future__ import annotations

import asyncio
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import edge_tts

from src.utils import get_logger

logger = get_logger("pov_voice")


def _probe_duration(path: Path) -> float:
    return max(
        2.0,
        float(
            subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
                text=True,
            ).strip()
        ),
    )


async def _synth(text: str, voice: str, rate: str, pitch: str, out_mp3: Path) -> None:
    await edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch).save(str(out_mp3))


def generate_pov_voiceover(
    line1: str,
    line2: str,
    mp3_path: Path,
    voice: str = "en-US-AndrewMultilingualNeural",
    rate: str = "-8%",
    pitch: str = "-4Hz",
) -> dict[str, Any]:
    mp3_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="pov_tts_") as td:
        tmp = Path(td)
        p1, p2 = tmp / "l1.mp3", tmp / "l2.mp3"
        w1, w2, gap = tmp / "l1.wav", tmp / "l2.wav", tmp / "gap.wav"
        asyncio.run(_synth(line1, voice, rate, pitch, p1))
        asyncio.run(_synth(line2, voice, rate, pitch, p2))

        for src_m, dst_w in ((p1, w1), (p2, w2)):
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(src_m), "-ar", "24000", "-ac", "1", str(dst_w)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        subprocess.run(
            ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "0.55", str(gap)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        d1 = _probe_duration(w1)
        d2 = _probe_duration(w2)
        concat = tmp / "c.txt"
        concat.write_text(f"file '{w1.as_posix()}'\nfile '{gap.as_posix()}'\nfile '{w2.as_posix()}'\n", encoding="utf-8")
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat), "-c:a", "libmp3lame", "-b:a", "192k", str(mp3_path)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )

    split_sec = round(d1 + 0.35, 2)
    total_sec = round(max(10.0, d1 + 0.55 + d2 + 1.4), 2)
    logger.info("Synthesized reflective POV voiceover (%.1fs total, split at %.1fs)", total_sec, split_sec)
    return {"durationSec": total_sec, "splitSec": split_sec}
