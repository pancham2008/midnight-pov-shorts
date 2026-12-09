"""Generate v7 Anti-Repetition & Character-First MidnightPOV Shorts — High-Replay Visual Twists & Relatable 2AM POVs."""

from __future__ import annotations

import random
import re
from pathlib import Path
from typing import Any

from src.anti_repetition import HARD_COOLDOWN_TERMS, sanitize_header_text, sanitize_title
from src.llm_router import call_llm_json
from src.utils import atomic_write_json, get_logger, safe_read_json

logger = get_logger("pov_script")

POV_PILLARS: dict[str, dict[str, Any]] = {
    "visual_reveal_twist": {
        "weight": 0.30,
        "desc": (
            "VISUAL-REVEAL DOUBLE-MEANING TWIST: The top caption sounds confusing, ironic, or surprising on its own, "
            "and ONE glance at the anime character in the image instantly reveals the hidden meaning "
            "(e.g., Text: 'I finally found someone who always looks back at me.' -> Image: a lone anime commuter at 2 AM "
            "leaning against a rainy train window staring at their own reflection)."
        ),
        "comment_hint": "Ask a quick reaction question like 'How many seconds did it take you to realize? 👀🌙'",
    },
    "visual_reveal_comedy": {
        "weight": 0.20,
        "desc": (
            "CLEVER VISUAL-REVEAL COMEDY TWIST: The top caption sounds dramatic or heroic for 1 second, "
            "then the anime character image immediately flips it into a hilarious relatable 2 AM reality "
            "(e.g., Text: 'Me staring at the villain who ruined my sleep schedule.' -> Image: an anime character under a blanket "
            "at 3 AM squinting at a glowing phone with messy hair and dark circles)."
        ),
        "comment_hint": "Ask a playful relatable question like 'Be honest, what time are you watching this? 💀👇'",
    },
    "midnight_dark_comedy": {
        "weight": 0.25,
        "desc": (
            "SAFE MIDNIGHT DRY / DARK HUMOR: Deadpan, sarcastic, painfully relatable 2 AM humor about overthinking, "
            "canceling plans, pretending life is under control, or replaying a 5-year-old awkward conversation "
            "(ALWAYS featuring an expressive anime character in a cozy night setting — NO empty food bowls or blank rooms)."
        ),
        "comment_hint": "Ask a funny check-in like 'Who else felt personally attacked by this? 😭👇'",
    },
    "dark_side_chills": {
        "weight": 0.15,
        "desc": (
            "SAFE DARK SIDE / EERIE REALIZATION: A haunting, goosebump-inducing single sentence that sounds sweet or ordinary "
            "until the moody midnight anime scene reveals the quiet eerie twist "
            "(e.g., an anime traveler on an empty subway platform noticing their own shadow facing the wrong direction). "
            "Strictly NO gore, NO violence, NO self-harm."
        ),
        "comment_hint": "Ask an intriguing question like 'Did you notice the detail in the picture? 👁️🌙'",
    },
    "classic_deep_nostalgia": {
        "weight": 0.10,
        "desc": (
            "CLASSIC DEEP RELATABLE / NOSTALGIA: Quiet 2 AM realizations about growing up, outgrowing old friends, "
            "working silently to make family proud, or riding home at sunset with headphones on "
            "(ALWAYS featuring a clearly visible anime protagonist in frame)."
        ),
        "comment_hint": "Ask a nostalgic question like 'Be honest — what year do you miss the most? 🌙👇'",
    },
}


def load_used_topics(path: Path) -> list[str]:
    data = safe_read_json(path, {"topics": []})
    if isinstance(data, list):
        return list(data)
    return list((data or {}).get("topics", []))


def save_used_topic(path: Path, topic: str) -> None:
    topics = load_used_topics(path)
    if topic and topic not in topics:
        topics.append(topic)
    atomic_write_json(path, {"topics": topics[-200:]})


def choose_pillar_rotated(
    history: list[dict[str, Any]] | None = None,
    exclude_pillars: set[str] | None = None,
) -> str:
    """Weighted pillar rotation: NEVER repeats the immediately previous pillar."""
    all_keys = list(POV_PILLARS.keys())
    blocked = set(exclude_pillars or set())
    recent: list[str] = []
    if history:
        for item in history[-4:]:
            if isinstance(item, dict) and item.get("pillar") in POV_PILLARS:
                recent.append(str(item["pillar"]))
    if recent:
        blocked.add(recent[-1])
    for k in all_keys:
        if recent.count(k) >= 2:
            blocked.add(k)

    eligible = [k for k in all_keys if k not in blocked]
    if not eligible:
        eligible = [k for k in all_keys if not recent or k != recent[-1]] or all_keys

    if history and len(eligible) > 1 and random.random() < 0.55:
        scores: dict[str, list[float]] = {}
        for item in history:
            p = item.get("pillar")
            v = item.get("views")
            if p in eligible and isinstance(v, (int, float)) and v > 0:
                scores.setdefault(str(p), []).append(float(v))
        if len(scores) >= 2:
            best = max(scores.items(), key=lambda kv: sum(kv[1]) / len(kv[1]))[0]
            logger.info("Rotated analytics selected eligible MidnightPOV pillar: %s", best)
            return best

    weights = [float(POV_PILLARS[k]["weight"]) for k in eligible]
    chosen = random.choices(eligible, weights=weights, k=1)[0]
    logger.info("Rotated MidnightPOV pillar selected: %s (blocked=%s)", chosen, sorted(blocked))
    return chosen


def generate_pov_short(
    used_topics: list[str],
    feedback: str = "",
    history: list[dict[str, Any]] | None = None,
    ceo_directives: dict[str, Any] | None = None,
    banned_stories: list[str] | None = None,
    exclude_pillars: set[str] | None = None,
) -> dict[str, Any]:
    pillar = choose_pillar_rotated(history=history, exclude_pillars=exclude_pillars)
    pinfo = POV_PILLARS[pillar]
    avoid = "\n".join(f"- {t}" for t in used_topics[-60:]) if used_topics else "None yet."
    ceo = ceo_directives or {}

    extra_blocks: list[str] = [
        f"HARD COOLDOWN — STRICTLY FORBIDDEN TROPES/OBJECTS: {', '.join(HARD_COOLDOWN_TERMS)}.",
    ]
    if banned_stories:
        extra_blocks.append(f"REJECTED DRAFTS FROM THIS RUN (pick a COMPLETELY different concept): {'; '.join(banned_stories)}")
    if ceo.get("banned_topics"):
        extra_blocks.append(f"CEO BANNED TOPICS: {', '.join(str(x) for x in ceo['banned_topics'][:10])}")
    if ceo.get("avoid_lessons"):
        extra_blocks.append(f"CEO AVOID LESSONS: {', '.join(str(x) for x in ceo['avoid_lessons'][:6])}")
    if ceo.get("radar_hint"):
        extra_blocks.append(f"CEO OPPORTUNITY RADAR HINT: {ceo['radar_hint']}")

    prompt = f"""Write ONE unforgettable, viral 9.5-second MUSIC-ONLY YouTube Short for @MidnightPOV!
Remember: There is NO voiceover — the entire magic happens between ONE ultra-crisp caption at the top ("header_text") and ONE moody Japanese anime image ("visual_prompt_1") playing over atmospheric midnight music.

SELECTED PILLAR: {pillar}
STYLE BRIEF: {pinfo["desc"]}

PREVIOUSLY COVERED (NEVER REPEAT):
{avoid}
{feedback}
{chr(10).join(extra_blocks)}

STRICT VIRAL, HUMAN AUTHORSHIP & SAFETY RULES:
1. "header_text": ONE punchy, ultra-readable sentence for the top bar — STRICTLY 8 to 13 words MAX (under 78 characters so it NEVER clips!).
   - Use crisp everyday USA English (no repetitive "When the last..." clichés).
2. "visual_prompt_1": ONE breathtaking Japanese anime-cinema scene that MUST prominently feature a **clearly visible expressive anime character** (e.g., young anime woman/man on a rainy bus, anime student leaning on a rooftop rail with headphones, anime commuter by a vending machine at 2 AM).
   - NEVER generate an empty room, empty jar, empty bowl, or landscape without a human anime character!
   - Strictly NO text, NO words, NO letters, NO logos, NO watermarks inside the image.
3. "visual_prompt_2": Backup moody anime scene with a visible anime character (NO text).
4. "spoken_line_1" & "spoken_line_2": Short 10-14 word companion thoughts (kept for schema compatibility).
5. "atmosphere": one of "rain", "embers", "stars", "none".
6. "title": Short curiosity-gap title + 1 subtle emoji + " #Shorts" (max 64 chars, zero snake_case).
7. "pinned_comment": {pinfo["comment_hint"]}
8. "description": 1 short bonus midnight thought + 1 comment question + 8 targeted hashtags.
9. "tags": 12-15 USA YouTube search tags (NO #).
10. HARD MONETIZATION SAFETY: Strictly NO self-harm, NO suicide, NO gore, NO violence, NO hate speech, NO illegal acts.

Return ONLY strictly valid JSON:
{{
  "pillar": "{pillar}",
  "topic": "short-unique-topic-slug",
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
        user_prompt=prompt,
        temperature=0.90,
        max_tokens=2200,
        tag="PovScript",
    )
    for k in ("topic", "header_text", "spoken_line_1", "spoken_line_2", "visual_prompt_1", "visual_prompt_2", "title"):
        if not str(data.get(k, "")).strip():
            raise ValueError(f"Missing required field: {k}")

    data["pillar"] = pillar
    data["header_text"] = sanitize_header_text(str(data["header_text"]), max_chars=82)
    data["spoken_line_1"] = re.sub(r"[—–;]+", ", ", str(data["spoken_line_1"]).strip())
    data["spoken_line_2"] = re.sub(r"[—–;]+", ", ", str(data["spoken_line_2"]).strip())
    data["full_script"] = f"{data['spoken_line_1']} {data['spoken_line_2']}"
    data["title"] = sanitize_title(str(data["title"]))
    return data
