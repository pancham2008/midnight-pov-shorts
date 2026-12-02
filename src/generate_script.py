"""Generate 9.5s High-Replay MidnightPOV Shorts — Visual-Reveal Twists, Safe Midnight Dark Humor & Deep Relatable POVs."""

from __future__ import annotations

import random
import re
from pathlib import Path
from typing import Any

from src.llm_router import call_llm_json
from src.utils import atomic_write_json, get_logger, safe_read_json

logger = get_logger("pov_script")

# Balanced pillar system:
# - 50% Visual-Reveal Double-Meaning Twists (confusing at first glance -> image unlocks the punchline!)
# - 25% Safe Midnight Dry / Dark Humor (deadpan 2 AM irony, adulting, overthinking)
# - 15% Safe Dark Side / Eerie Psychological Realization (goosebumps without gore/violence)
# - 10% Classic Deep Relatable / Nostalgic Midnight POV (proven baseline)
POV_PILLARS: dict[str, dict[str, Any]] = {
    "visual_reveal_twist": {
        "weight": 0.30,
        "desc": (
            "VISUAL-REVEAL DOUBLE-MEANING TWIST: The top caption sounds confusing, ironic, or surprising on its own, "
            "and ONE glance at the single anime image instantly reveals the hidden meaning (e.g., Text: 'I finally found "
            "someone who always looks at me the way I look at them.' -> Image: a lone anime character at 2 AM staring at "
            "their own reflection in a rainy train window)."
        ),
        "comment_hint": "Ask a quick reaction question like 'How many seconds did it take you to realize? 👀🌙'",
    },
    "visual_reveal_comedy": {
        "weight": 0.20,
        "desc": (
            "CLEVER VISUAL-REVEAL COMEDY TWIST: The top caption sounds dramatic, heroic, or romantic for 1 second, "
            "then the anime picture immediately flips it into a hilarious relatable 2 AM reality (e.g., Text: 'Me watching "
            "the person who ruined my entire sleep schedule.' -> Image: an anime character lying under a blanket at 3:47 AM "
            "staring straight at their own glowing phone screen with dark circles)."
        ),
        "comment_hint": "Ask a playful relatable question like 'Be honest, what time are you watching this? 💀👇'",
    },
    "midnight_dark_comedy": {
        "weight": 0.25,
        "desc": (
            "SAFE MIDNIGHT DRY / DARK HUMOR: Deadpan, sarcastic, painfully relatable 2 AM humor about adulting, "
            "empty bank accounts, fake motivation, overthinking old awkward moments, or pretending life is under control "
            "(e.g., Text: 'Me checking my bank account after saying money comes back, memories don\\'t.' -> Image: anime character "
            "eating plain instant noodles by a single candle in a dark room while staring blankly at a glowing phone)."
        ),
        "comment_hint": "Ask a funny check-in like 'Who else felt personally attacked by this? 😭👇'",
    },
    "dark_side_chills": {
        "weight": 0.15,
        "desc": (
            "SAFE DARK SIDE / EERIE REALIZATION: A haunting, goosebump-inducing single sentence that sounds sweet or ordinary "
            "until the moody midnight image reveals the quiet eerie twist (e.g., Text: 'My childhood friend still waits for me "
            "at our favorite bench every night.' -> Image: a misty midnight park bench under one flickering streetlamp with a "
            "worn teddy bear alone on one side and an empty leaf-covered seat beside it). Strictly NO gore, NO violence, NO self-harm."
        ),
        "comment_hint": "Ask an intriguing question like 'Did you notice the detail in the picture? 👁️🌙'",
    },
    "classic_deep_nostalgia": {
        "weight": 0.10,
        "desc": (
            "CLASSIC DEEP RELATABLE / NOSTALGIA: Quiet 2 AM realizations about growing up, outgrowing old friends, "
            "working silently to make family proud, or missing simpler childhood summers."
        ),
        "comment_hint": "Ask a nostalgic question like 'Be honest — what year do you miss the most? 🌙👇'",
    },
}


def load_used_topics(path: Path) -> list[str]:
    return list(safe_read_json(path, {"topics": []}).get("topics", []))


def save_used_topic(path: Path, topic: str) -> None:
    topics = load_used_topics(path)
    if topic and topic not in topics:
        topics.append(topic)
    atomic_write_json(path, {"topics": topics})


def _weighted_random_pillar() -> str:
    keys = list(POV_PILLARS.keys())
    weights = [float(POV_PILLARS[k]["weight"]) for k in keys]
    return random.choices(keys, weights=weights, k=1)[0]


def _choose_pillar_80_20(history: list[dict[str, Any]] | None = None) -> str:
    # Once at least 3 of the new pillars have real view data, let 80/20 analytics favor winners
    if history and random.random() < 0.75:
        scores: dict[str, list[float]] = {}
        for item in history:
            p = item.get("pillar")
            v = item.get("views")
            if p in POV_PILLARS and isinstance(v, (int, float)) and v > 0:
                scores.setdefault(p, []).append(float(v))
        if len(scores) >= 3:
            best = max(scores.items(), key=lambda kv: sum(kv[1]) / len(kv[1]))[0]
            logger.info("Analytics selected winning MidnightPOV pillar: %s", best)
            return best
    return _weighted_random_pillar()



def get_ceo_radar_hint() -> str:
    """Reads Master Empire CEO v6.0 directives & 8-Niche Competitor Radar angle (crash-safe)."""
    try:
        import json as _json
        from pathlib import Path as _Path
        p = _Path("config/ceo_directives.json")
        if not p.exists():
            return ""
        d = _json.loads(p.read_text(encoding="utf-8"))
        parts: list[str] = []
        angle = str((d.get("radar_opportunity") or {}).get("recommended_angle") or "").strip()
        if angle:
            parts.append(f"TRENDING NICHE DEMAND (100% original late-night aesthetic POV short, NEVER copy): {angle}")
        winners = [str(w) for w in (d.get("winner_hooks") or [])[-3:] if w]
        if winners:
            parts.append("PROVEN WINNER HOOKS TO EMULATE: " + " | ".join(winners))
        avoids = [str(a) for a in (d.get("avoid_lessons") or [])[-3:] if a]
        if avoids:
            parts.append("AVOID: " + " | ".join(avoids))
        return ("\n" + "\n".join(parts)) if parts else ""
    except Exception:
        return ""


def generate_pov_short(
    used_topics: list[str],
    feedback: str = "",
    history: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    pillar = _choose_pillar_80_20(history)
    pinfo = POV_PILLARS[pillar]
    avoid = "\n".join(f"- {t}" for t in used_topics[-60:]) if used_topics else "None yet."

    prompt = f"""Write ONE unforgettable, viral 9.5-second MUSIC-ONLY YouTube Short for @MidnightPOV!
Remember: There is NO voiceover — the entire magic happens between ONE razor-sharp caption at the top ("header_text") and ONE moody Japanese anime image ("visual_prompt_1") playing over atmospheric midnight music.

SELECTED PILLAR: {pillar}
STYLE BRIEF: {pinfo["desc"]}

PREVIOUSLY COVERED (NEVER REPEAT):
{avoid}
{feedback}

STRICT VIRAL & SAFETY RULES:
1. "header_text": ONE punchy, ultra-readable line for the white top bar (9 to 17 words MAX).
   - For twist/comedy/dark-side pillars: make the sentence slightly intriguing or double-meaning on its own so the viewer pauses for 2 seconds, looks at the picture, and immediately gets the "OHHH!!" realization!
   - Use simple everyday USA English (no complex vocabulary, no clichés).
2. "visual_prompt_1": ONE breathtaking, crystal-clear **moody Japanese anime-cinema scene** (Makoto Shinkai / Lo-fi midnight cinema style) designed to deliver the visual punchline immediately!
   - MUST focus on ONE unmistakable visual focal object/clue (e.g., reflection in a rainy window, single candle + instant noodles, glowing phone in dark room, empty chair beside a cake, lone shadow under a streetlamp).
   - NEVER rely on tiny hidden text, readable screens, or crowded multi-character scenes (AI image generators fail on tiny text).
   - Strictly NO text, NO words, NO letters, NO logos, NO watermarks inside the image.
3. "visual_prompt_2": Backup moody anime scene matching the same mood (NO text).
4. "spoken_line_1" & "spoken_line_2": Short 10-14 word companion thoughts (kept for schema compatibility even in music-only mode).
5. "atmosphere": one of "rain", "embers", "stars", "none".
6. "title": Short curiosity-gap title + 1 subtle emoji + " #Shorts" (max 64 chars).
7. "pinned_comment": {pinfo["comment_hint"]}
8. "description": 1 short bonus midnight thought + 1 comment question + 8 targeted hashtags.
9. "tags": 12-15 USA YouTube search tags (NO #).
10. HARD MONETIZATION SAFETY: Strictly NO self-harm, NO suicide, NO gore, NO violence, NO hate speech, NO illegal acts. Keep dark humor and dark side 100% advertiser-friendly (relatable irony, psychological chills, 2 AM overthinking).

Return ONLY strictly valid JSON:
{{
  "pillar": "{pillar}",
  "topic": "short unique topic slug",
  "header_text": "...",
  "pinned_comment": "...",
  "spoken_line_1": "...",
  "spoken_line_2": "...",
  "visual_prompt_1": "...",
  "visual_prompt_2": "...",
  "atmosphere": "rain",
  "title": "... #Shorts",
  "description": "...",
  "tags": ["pov", "midnightpov", "relatable", "plottwist", "..."]
}}"""

    data = call_llm_json(
        system_prompt=(
            "You are a viral minimalist YouTube Shorts writer specializing in visual-reveal plot twists, "
            "deadpan midnight dark humor, and deep relatable anime POVs. Return ONLY valid JSON."
        ),
        user_prompt=prompt + get_ceo_radar_hint(),
        temperature=0.92,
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
