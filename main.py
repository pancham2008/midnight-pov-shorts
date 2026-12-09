"""@MidnightPOV v7 — Anti-Repetition, Character-First Anime POV Shorts Factory with assets/music/ Auto-Rotation."""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.anti_repetition import load_ceo_directives, sanitize_header_text, sanitize_title, validate_pov_candidate
from src.anti_slop_engine import choose_visual_style, inspect_frame_with_gemini_vision
from src.channel_ceo_agent import run_ceo_channel_audit
from src.generate_art import generate_single_pov_frame
from src.generate_script import generate_pov_short, load_used_topics, save_used_topic
from src.notify_telegram import send_failure_alert, send_telegram_report
from src.render_video import render_pov_video
from src.reply_comments import auto_reply_recent_comments
from src.upload_youtube import get_authenticated_service, upload_short
from src.utils import atomic_write_json, cleanup_temp_outputs, get_logger, safe_read_json

logger = get_logger("main")


def _refresh_history_views(history: list[dict[str, Any]]) -> None:
    ids = [str(h.get("video_id", "")).strip() for h in history[-20:] if h.get("video_id")]
    if not ids:
        return
    try:
        yt = get_authenticated_service()
        resp = yt.videos().list(part="statistics", id=",".join(ids)).execute()
        stats = {item["id"]: int((item.get("statistics") or {}).get("viewCount", 0)) for item in resp.get("items", [])}
        for h in history:
            if h.get("video_id") in stats:
                h["views"] = stats[h["video_id"]]
    except Exception as exc:
        logger.warning("View stats sync skipped: %s", exc)


def _post_first_engagement_comment(video_id: str, comment_text: str) -> None:
    if not video_id or not comment_text.strip():
        return
    try:
        yt = get_authenticated_service()
        yt.commentThreads().insert(
            part="snippet",
            body={"snippet": {"videoId": video_id, "topLevelComment": {"snippet": {"textOriginal": comment_text.strip()}}}},
        ).execute()
        logger.info("Posted MidnightPOV first engagement comment on %s", video_id)
    except Exception as exc:
        logger.warning("First comment skipped: %s", exc)


def _generate_unique_pov_short(
    used_topics: list[str],
    history: list[dict[str, Any]],
    directives: dict[str, Any],
    max_attempts: int = 3,
) -> dict[str, Any]:
    """3x fast pre-render retry loop enforcing zero burned tropes and visible anime character."""
    banned_stories: list[str] = []
    excluded_pillars: set[str] = set()
    last_meta: dict[str, Any] | None = None
    for attempt in range(1, max_attempts + 1):
        cand = generate_pov_short(
            used_topics=used_topics,
            history=history,
            ceo_directives=directives,
            banned_stories=banned_stories,
            exclude_pillars=excluded_pillars,
        )
        cand["title"] = sanitize_title(cand.get("title", ""))
        cand["header_text"] = sanitize_header_text(cand.get("header_text", ""), max_chars=82)
        ok, reason = validate_pov_candidate(cand, history=history, used_topics=used_topics, directives=directives)
        last_meta = cand
        if ok:
            logger.info("Anti-repetition gate PASSED on attempt %d/%d: %s", attempt, max_attempts, cand["title"])
            return cand
        logger.warning("Anti-repetition gate REJECTED attempt %d/%d (%s): %s", attempt, max_attempts, reason, cand.get("title"))
        banned_stories.append(f"{cand.get('title')} ({reason})")
        if reason.startswith("burned_trope:") and cand.get("pillar"):
            excluded_pillars.add(str(cand["pillar"]))
    if last_meta is None:
        raise RuntimeError("Failed to generate MidnightPOV script.")
    return last_meta


def main() -> None:
    parser = argparse.ArgumentParser(description="MidnightPOV v7 Shorts Factory")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--config", default="config.json")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    config = safe_read_json(root / args.config, {})
    used_topics_path = root / "used_topics.json"
    history_path = root / "video_history.json"
    replied_path = root / "replied_comments.json"
    ceo_log_path = root / "ceo_decisions.json"
    out_dir = root / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    directives = load_ceo_directives(root)

    stage = "init"
    try:
        history = safe_read_json(history_path, [])
        if not isinstance(history, list):
            history = []

        stage = "comments"
        auto_reply_recent_comments(
            history,
            replied_path,
            max_replies_per_run=int(config.get("comment_moderation", {}).get("max_replies_per_run", 8)),
            enabled=bool(config.get("comment_moderation", {}).get("enabled", True)),
        )

        stage = "ceo_audit"
        ceo_res = run_ceo_channel_audit(history, ceo_log_path, config.get("ceo_agent", {}), dry_run=args.dry_run)
        if ceo_res["actions"] and not args.dry_run:
            atomic_write_json(history_path, history)

        stage = "pov_script"
        used_topics = load_used_topics(used_topics_path)
        if not args.dry_run and history:
            _refresh_history_views(history)
        meta = _generate_unique_pov_short(used_topics=used_topics, history=history, directives=directives, max_attempts=3)
        visual_style = choose_visual_style(history)

        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        mp4_path = out_dir / f"short_{stamp}.mp4"

        stage = "anime_art"
        art_dir = root / "remotion" / "public" / "art"
        img1 = generate_single_pov_frame(meta["visual_prompt_1"], art_dir, style_suffix=visual_style["prompt_suffix"])

        stage = "vision_qa"
        vision_report = inspect_frame_with_gemini_vision(art_dir / Path(img1).name, title=meta["title"], style_id=visual_style["id"])

        stage = "render_video"
        vcfg = config.get("video", {})
        last_bgm = str(history[-1].get("bgm_track", "")) if history and isinstance(history[-1], dict) else None
        render_pov_video(
            audio_path=None,
            duration_sec=float(vcfg.get("music_only_duration_sec", 9.5)),
            split_sec=9.5,
            header_text=meta["header_text"],
            line1="",
            line2="",
            img1=img1,
            img2="",
            atmosphere=meta.get("atmosphere", "rain"),
            brand_tag=vcfg.get("brand_tag", config.get("channel_handle", "@MidnightPOV")),
            output_mp4=mp4_path,
            bgm_volume=0.90,
            gl_renderer=str(vcfg.get("gl_renderer", "swangle")),
            avoid_track_name=last_bgm,
        )

        if args.dry_run:
            logger.info("Dry-run complete -> %s (style=%s, vision=%s)", mp4_path.name, visual_style["id"], vision_report.get("slop_risk"))
            cleanup_temp_outputs(out_dir, keep_latest=2)
            return

        stage = "youtube_upload"
        wait_mins = int(os.environ.get("UNLISTED_WAIT_MINUTES", str(config.get("unlisted_wait_minutes", 10))))
        tags = list(dict.fromkeys(list(meta.get("tags", [])) + list(config.get("default_tags", []))))[:15]
        result = upload_short(
            video_path=mp4_path,
            title=meta["title"],
            description=meta.get("description", meta["header_text"]),
            tags=tags,
            privacy_status=config.get("privacy_status", "public"),
            category_id=str(config.get("category_id", "24")),
            made_for_kids=bool(config.get("made_for_kids", False)),
            unlisted_wait_minutes=wait_mins,
            schedule_ist_hour=None,
            history=history,
            topic=meta["topic"],
        )
        pin_txt = str(meta.get("pinned_comment", "")).strip() or "Be honest — what year do you miss the most? 🌙👇"
        _post_first_engagement_comment(str(result.get("video_id", "")), pin_txt)
        save_used_topic(used_topics_path, meta["topic"])
        history.append(
            {
                "video_id": result.get("video_id", ""),
                "url": result.get("url", ""),
                "topic": meta["topic"],
                "title": meta["title"],
                "pillar": meta.get("pillar", ""),
                "visual_style": visual_style["id"],
                "vision_slop_risk": vision_report.get("slop_risk", "unknown"),
                "uploaded_at": datetime.now(timezone.utc).isoformat(),
                "privacy_status": result.get("privacy_status", "public"),
            }
        )
        atomic_write_json(history_path, history[-200:])

        stage = "telegram_report"
        send_telegram_report(
            title=f"[POV v7] {meta['title']}",
            topic=f"[{meta.get('pillar')}|{visual_style['id']}|QA:{vision_report.get('slop_risk')}] {meta['topic']}",
            url=result.get("url", ""),
            hook_style=meta.get("pillar", "pov"),
            is_part2=False,
            best_hook=meta.get("pillar", "pov"),
            totals={"total_videos": len(history), "total_views": 0, "total_likes": 0, "total_comments": 0},
            privacy_status=result.get("privacy_status", "public"),
        )
        cleanup_temp_outputs(out_dir, keep_latest=2)
    except Exception as exc:
        logger.error("Pipeline failed at '%s': %s", stage, exc)
        send_failure_alert(stage, str(exc))
        sys.exit(1)


if __name__ == "__main__":
    main()
