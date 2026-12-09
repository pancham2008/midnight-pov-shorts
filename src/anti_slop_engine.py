"""Anti-AI-Slop Engine for @MidnightPOV: 4 rotating anime cinema palettes + Gemini Vision QA."""

from __future__ import annotations

import base64
import json
import os
import random
import urllib.request
from pathlib import Path
from typing import Any

from src.utils import get_logger

logger = get_logger("pov_antislop")

# 4 rotating anime-cinema aesthetics with mandatory expressive character presence
POV_VISUAL_STYLES: list[dict[str, str]] = [
    {
        "id": "rainy_neon_lofi",
        "label": "Rainy Neon Lo-Fi",
        "prompt_suffix": (
            "high-detail modern Japanese anime film still, rain-slicked neon city reflections in cyan and magenta, "
            "expressive anime character clearly visible in mid-shot, crisp cel shading with atmospheric rain glow, "
            "vertical 9:16 composition, strictly no text, no letters, no watermark"
        ),
    },
    {
        "id": "golden_sunset_shinkai",
        "label": "Shinkai Golden Twilight",
        "prompt_suffix": (
            "breathtaking Makoto Shinkai anime cinema film still, luminous golden-orange sunset fading into violet dusk clouds, "
            "expressive anime character clearly framed against glowing skyline, volumetric sunbeams, "
            "vertical 9:16 composition, strictly no text, no letters, no watermark"
        ),
    },
    {
        "id": "cozy_amber_desk_lamp",
        "label": "Warm 2AM Study Glow",
        "prompt_suffix": (
            "Studio Ghibli meets modern lo-fi anime film still, warm amber desk-lamp light contrasting deep indigo night outside the window, "
            "expressive anime character clearly visible in frame, painterly texture and soft dust motes, "
            "vertical 9:16 composition, strictly no text, no letters, no watermark"
        ),
    },
    {
        "id": "moonlit_train_indigo",
        "label": "Moonlit Train Indigo",
        "prompt_suffix": (
            "cinematic late-night Japanese anime movie still, cool silver moonlight and warm passing station lights, "
            "expressive anime character clearly visible by window or platform, moody depth of field, "
            "vertical 9:16 composition, strictly no text, no letters, no watermark"
        ),
    },
]


def choose_visual_style(history: list[dict[str, Any]] | None = None) -> dict[str, str]:
    """Rotate anime visual palette, avoiding the last 2 styles used in video_history.json."""
    recent_ids = {
        str(h.get("visual_style") or "").strip()
        for h in (history or [])[-2:]
        if isinstance(h, dict) and h.get("visual_style")
    }
    candidates = [s for s in POV_VISUAL_STYLES if s["id"] not in recent_ids]
    chosen = random.choice(candidates or POV_VISUAL_STYLES)
    logger.info("Selected MidnightPOV visual style: %s", chosen["id"])
    return chosen


def inspect_frame_with_gemini_vision(
    frame_path: Path,
    title: str,
    style_id: str,
) -> dict[str, Any]:
    """Pre-upload Gemini Vision QA check verifying visible anime character, zero garbled text, and low slop risk."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key or api_key.startswith("gsk_"):
        return {"status": "skipped", "reason": "no_valid_gemini_key", "slop_risk": "unknown"}

    if not frame_path.exists() or not frame_path.is_file():
        return {"status": "skipped", "reason": "no_frame", "slop_risk": "unknown"}

    b64 = base64.b64encode(frame_path.read_bytes()).decode("ascii")
    mime = "image/png" if frame_path.suffix.lower() == ".png" else "image/jpeg"
    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "text": (
                            f"You are a YouTube Shorts visual auditor for an anime POV channel. "
                            f"Title: '{title}'. Target style: '{style_id}'. "
                            "Check if an expressive anime character is clearly visible, there is no garbled text, and the artwork looks crisp. "
                            'Return STRICT JSON: {"slop_risk": "low|medium|high", "has_character": true/false, "has_garbled_text": true/false, "notes": "short 1-sentence verdict"}.'
                        )
                    },
                    {"inline_data": {"mime_type": mime, "data": b64}},
                ]
            }
        ],
        "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=25) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        text = (
            (((raw.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [{}])[0].get("text") or "{}"
        )
        parsed = json.loads(text)
        result = {
            "status": "checked",
            "slop_risk": str(parsed.get("slop_risk") or "low").lower(),
            "has_character": bool(parsed.get("has_character", True)),
            "has_garbled_text": bool(parsed.get("has_garbled_text", False)),
            "notes": str(parsed.get("notes") or "").strip()[:180],
        }
        logger.info("Gemini Vision QA: risk=%s char=%s garbled=%s — %s", result["slop_risk"], result["has_character"], result["has_garbled_text"], result["notes"])
        return result
    except Exception as exc:
        logger.warning("Gemini Vision QA skipped gracefully: %s", exc)
        return {"status": "skipped", "reason": str(exc)[:120], "slop_risk": "unknown"}
