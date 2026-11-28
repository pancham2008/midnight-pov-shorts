"""Generate 10-15s High-Replay Deep Relatable / Nostalgic POV Shorts (Gemini 3.8 Flash -> Groq Fallback)."""

from __future__ import annotations

import random
import re
from pathlib import Path
from typing import Any

from src.llm_router import call_llm_json
from src.utils import atomic_write_json, get_logger, safe_read_json

logger = get_logger("pov_script")

POV_PILLARS = {
    "nostalgia_time_shift": "Nostalgic realizations about growing up, childhood summers, old friends, or how fast time quietly slipped away.",
    "modern_phone_ai_reality": "Deep, hauntingly relatable realizations about scrolling our dreams away, being the last generation before AI, or digital loneliness.",
    "quiet_stoic_growth": "Silent resilience — struggling quietly to make family proud, walking alone at sunset, or realizing why older people enjoy quiet walks.",
    "unspoken_friendship_truth": "Bittersweet truths about outgrowing friends, hearing an old gaming username from 6 years ago, or deciding mid-conversation to let someone go.",
    "late_night_perspective": "2 AM existential yet comforting thoughts that hit viewers in the chest and make them pause, replay, and comment their own story.",
}


def load_used_topics(path: Path) -> list[str]:
    return list(safe_read_json(path, {"topics": []}).get("topics", []))


def save_used_topic(path: Path, topic: str) -> None:
    topics = load_used_topics(path)
    if topic and topic not in topics:
        topics.append(topic)
    atomic_write_json(path, {"topics": topics})


def _choose_pillar_80_20(history: list[dict[str, Any]] | None = None) -> str:
    if history and random.random() < 0.80:
        scores: dict[str, list[float]] = {}
        for item in history:
            p = item.get("pillar")
            v = item.get("views")
            if p in POV_PILLARS and isinstance(v, (int, float)) and v > 0:
                scores.setdefault(p, []).append(float(v))
        if scores:
            best = max(scores.items(), key=lambda kv: sum(kv[1]) / len(kv[1]))[0]
            logger.info("80/20 Analytics selected winning POV pillar: %s", best)
            return best
    return random.choice(list(POV_PILLARS.keys()))


def generate_pov_short(used_topics: list[str], feedback: str = "", history: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    pillar = _choose_pillar_80_20(history)
    avoid = "\n".join(f"- {t}" for t in used_topics[-60:]) if used_topics else "None yet."

    prompt = f"""Write ONE unforgettable, viral 10-15 second YouTube Short in the style of deep relatable / nostalgic POV Shorts!

PILLAR: {pillar} — {POV_PILLARS[pillar]}

PREVIOUSLY COVERED (NEVER REPEAT):
{avoid}
{feedback}

STRICT VIRAL RULES:
1. "header_text": ONE razor-sharp, emotionally hitting relatable POV line for the white top header bar (10 to 18 words max — e.g., "POV: you finally understand why old people go for quiet walks alone" or "Do you realize we are the last generation that remembers life before AI?").
2. "spoken_line_1": Calm, reflective opening narration (10-15 words) that mirrors or deepens the header.
3. "spoken_line_2": A hauntingly resonant 2nd sentence (10-16 words) that lands an emotional punch and makes viewers replay the Short! (Total spoken script = 22 to 32 words = ~10-14 seconds!).
4. "visual_prompt_1" & "visual_prompt_2": Two distinct, breathtaking **moody Japanese anime-cinema background scenes** (Makoto Shinkai / Ghibli sunset / rainy Tokyo alley / lone silhouette walking toward golden horizon / quiet bedroom window at 2 AM — strictly NO text, NO logos, NO watermarks).
5. "atmosphere": one of "rain", "embers", "stars", "none".
6. "title": Short intriguing title + 1 subtle emoji + " #Shorts" (max 64 chars).
7. "description": 1 reflective question encouraging viewers to share their memory/feeling in the comments + 10 targeted hashtags.
8. "tags": 12-15 USA YouTube search tags (NO #).

Return ONLY strictly valid JSON:
{{
  "pillar": "{pillar}",
  "topic": "short unique topic slug",
  "header_text": "... (Four S's: clear subject, deep emotional stakes, ultra-simple words, instant 1-glance punch)",
  "pinned_comment": "1 short nostalgic question with 1 emoji to spark replies (e.g. What year do you miss the most? 🌙👇)",
  "spoken_line_1": "...",
  "spoken_line_2": "...",
  "visual_prompt_1": "...",
  "visual_prompt_2": "...",
  "atmosphere": "rain",
  "title": "... #Shorts",
  "description": "1 bonus reflective midnight thought not shown on screen + 1 short question + 8 nostalgic hashtags",
  "tags": ["pov", "relatable", "nostalgia", "..."]
}}"""

    data = call_llm_json(
        system_prompt="You are a viral minimalist POV & nostalgic storytelling writer for USA YouTube Shorts. Return ONLY valid JSON.",
        user_prompt=prompt,
        temperature=0.88,
        max_tokens=2200,
        tag="PovScript",
    )
    for k in ("topic", "header_text", "spoken_line_1", "spoken_line_2", "visual_prompt_1", "visual_prompt_2", "title"):
        if not str(data.get(k, "")).strip():
            raise ValueError(f"Missing required field: {k}")

    data["spoken_line_1"] = re.sub(r"[—–;]+", ", ", str(data["spoken_line_1"]).strip())
    data["spoken_line_2"] = re.sub(r"[—–;]+", ", ", str(data["spoken_line_2"]).strip())
    data["full_script"] = f"{data['spoken_line_1']} {data['spoken_line_2']}"
    if "#shorts" not in str(data["title"]).lower():
        data["title"] = f"{str(data['title'])[:62].strip()} #Shorts"
    return data
