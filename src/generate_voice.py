"""Synthesize deep, calm, reflective English voiceover for 10-15s POV Shorts (with Edge-TTS retry + voice fallback)."""

from __future__ import annotations

import asyncio
import re
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

import edge_tts

from src.utils import get_logger

logger = get_logger("pov_voice")


def _clean_tts_text(text: str) -> str:
    txt = str(text or "")
    txt = txt.replace("\u2014", ", ").replace("\u2013", ", ").replace("\u2018", "'").replace("\u2019", "'")
    txt = txt.replace("\u201c", '"').replace("\u201d", '"').replace("...", ".")
    txt = re.sub(r"[^\x20-\x7E]", " ", txt)
    txt = re.sub(r"\s{2,}", " ", txt).strip()
    return txt or "Some quiet nights stay with you forever."


def _probe_duration(path: Path) -> float:
    return max(
        2.0,
        float(
            subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration",
                    "-of",
                    "default=noprint_wrappers=1:nokey=1",
                    str(path),
                ],
                text=True,
            ).strip()
        ),
    )


async def _synth_once(text: str, voice: str, rate: str, pitch: str, out_mp3: Path) -> None:
    await edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch).save(str(out_mp3))


def _synth_with_retry(text: str, voice: str, rate: str, pitch: str, out_mp3: Path) -> None:
    clean = _clean_tts_text(text)
    attempts = [
        (voice, rate, pitch),
        (voice, rate, "+0Hz"),
        ("en-US-AndrewNeural", rate, "+0Hz"),
        ("en-US-ChristopherNeural", "-6%", "+0Hz"),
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
                    logger.info("Voiceover succeeded on fallback #%d (%s)", idx, v)
                return
        except Exception as exc:
            last_err = exc
            logger.warning("Edge-TTS attempt #%d (%s) failed: %s", idx, v, exc)
    raise RuntimeError(f"Edge-TTS failed across all fallback voices: {last_err}")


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
        _synth_with_retry(line1, voice, rate, pitch, p1)
        _synth_with_retry(line2, voice, rate, pitch, p2)

        for src_m, dst_w in ((p1, w1), (p2, w2)):
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(src_m), "-ar", "24000", "-ac", "1", str(dst_w)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        subprocess.run(
            ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "0.55", str(gap)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        d1 = _probe_duration(w1)
        d2 = _probe_duration(w2)
        concat = tmp / "c.txt"
        concat.write_text(f"file '{w1.as_posix()}'\nfile '{gap.as_posix()}'\nfile '{w2.as_posix()}'\n", encoding="utf-8")
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat), "-c:a", "libmp3lame", "-b:a", "192k", str(mp3_path)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    split_sec = round(d1 + 0.35, 2)
    total_sec = round(max(10.0, d1 + 0.55 + d2 + 1.4), 2)
    logger.info("Synthesized reflective POV voiceover (%.1fs total, split at %.1fs)", total_sec, split_sec)
    return {"durationSec": total_sec, "splitSec": split_sec}
