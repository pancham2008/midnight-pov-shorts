"""Generate 2 Moody Anime-Cinema Frames per POV Short via Cloudflare FLUX.1-schnell (with HTTP 400 safe-scenery retry)."""

from __future__ import annotations

import base64
import json
import os
import random
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

from src.utils import get_logger

logger = get_logger("pov_art")

ANIME_STYLE = (
    "breathtaking Japanese anime cinema background film still, Makoto Shinkai aesthetic, "
    "moody nostalgic golden-hour sunset and deep twilight shadows, cinematic volumetric glow, "
    "ultra-detailed clouds and atmospheric light, vertical 9:16 composition, strictly no text, no letters, no watermark"
)

SAFE_SCENERY_FALLBACKS = [
    "quiet rain-streaked train window at midnight overlooking blurred warm amber city lights and deep indigo sky",
    "peaceful rooftop railing overlooking a glowing twilight skyline under a bright crescent moon and drifting clouds",
    "empty nostalgic sunset street with glowing streetlamps, soft golden clouds, and long peaceful shadows",
    "serene seaside train platform at dusk with calm ocean reflections, pastel violet horizon, and warm lantern glow",
]


def _get_cf_accounts() -> list[tuple[str, str, str]]:
    accs = []
    if os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip() and os.environ.get("CLOUDFLARE_API_TOKEN", "").strip():
        accs.append(("CF#1", os.environ["CLOUDFLARE_ACCOUNT_ID"].strip(), os.environ["CLOUDFLARE_API_TOKEN"].strip()))
    if os.environ.get("CLOUDFLARE_ACCOUNT_ID_2", "").strip() and os.environ.get("CLOUDFLARE_API_TOKEN_2", "").strip():
        accs.append(("CF#2", os.environ["CLOUDFLARE_ACCOUNT_ID_2"].strip(), os.environ["CLOUDFLARE_API_TOKEN_2"].strip()))
    return accs


def _clean_prompt(raw: str) -> str:
    txt = re.sub(r"[\r\n\t\"`]+", " ", str(raw or "")).strip()
    txt = re.sub(r"\s{2,}", " ", txt)
    if len(txt) < 12:
        return random.choice(SAFE_SCENERY_FALLBACKS)
    return txt[:800]


def _call_flux(acc_id: str, tok: str, prompt: str, steps: int = 6) -> bytes:
    url = f"https://api.cloudflare.com/client/v4/accounts/{acc_id}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    req = urllib.request.Request(
        url,
        data=json.dumps({"prompt": prompt[:1200], "steps": steps}).encode("utf-8"),
        headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json", "User-Agent": "midnight-pov-bot/1.1"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        raw = resp.read()
        if "image/" in resp.headers.get("Content-Type", ""):
            return raw
        b64 = (json.loads(raw.decode("utf-8")).get("result") or {}).get("image")
        if not b64:
            raise RuntimeError("No image returned")
        return base64.b64decode(b64)


def generate_two_pov_frames(prompt1: str, prompt2: str, art_dir: Path) -> tuple[str, str]:
    art_dir.mkdir(parents=True, exist_ok=True)
    accounts = _get_cf_accounts()
    if not accounts:
        raise RuntimeError("CLOUDFLARE_ACCOUNT_ID / CLOUDFLARE_API_TOKEN missing.")

    paths: list[str] = []
    active = 0
    for idx, p in enumerate((prompt1, prompt2), start=1):
        clean_p = _clean_prompt(p)
        full_p = f"{clean_p}, {ANIME_STYLE}"
        fname = f"pov_{idx}.jpg"
        dest = art_dir / fname
        img_bytes: bytes | None = None

        while active < len(accounts) and img_bytes is None:
            label, aid, tok = accounts[active]
            if idx > 1:
                time.sleep(1.5)
            try:
                img_bytes = _call_flux(aid, tok, full_p, steps=6)
                logger.info("POV Frame %d/2 ready via %s (%.1f KB)", idx, label, len(img_bytes) / 1024.0)
            except urllib.error.HTTPError as err:
                if err.code == 429:
                    logger.warning("[%s] 429 on frame %d — switching backup account...", label, idx)
                    active += 1
                elif err.code in (400, 422):
                    body = ""
                    try:
                        body = err.read().decode("utf-8", errors="ignore")[:220]
                    except Exception:
                        pass
                    safe_p = f"{SAFE_SCENERY_FALLBACKS[(idx - 1) % len(SAFE_SCENERY_FALLBACKS)]}, {ANIME_STYLE}"
                    logger.warning("[%s] HTTP %d on frame %d (%s) — retrying with safe scenery prompt...", label, err.code, idx, body)
                    time.sleep(1.5)
                    img_bytes = _call_flux(aid, tok, safe_p, steps=6)
                    logger.info("POV Frame %d/2 ready via %s safe-retry (%.1f KB)", idx, label, len(img_bytes) / 1024.0)
                else:
                    raise
        if not img_bytes:
            raise RuntimeError(f"Failed to generate POV frame {idx} across all Cloudflare accounts.")
        dest.write_bytes(img_bytes)
        paths.append(f"art/{fname}")
    return paths[0], paths[1]


def generate_single_pov_frame(prompt1: str, art_dir: Path) -> str:
    """Generate 1 high-impact matching anime-cinema frame (music-only POV mode, ~100 Neurons/day)."""
    art_dir.mkdir(parents=True, exist_ok=True)
    accounts = _get_cf_accounts()
    if not accounts:
        raise RuntimeError("CLOUDFLARE_ACCOUNT_ID / CLOUDFLARE_API_TOKEN missing.")
    full_p = f"{_clean_prompt(prompt1)}, {ANIME_STYLE}"
    dest = art_dir / "pov_1.jpg"
    img_bytes: bytes | None = None
    active = 0
    while active < len(accounts) and img_bytes is None:
        label, aid, tok = accounts[active]
        try:
            img_bytes = _call_flux(aid, tok, full_p, steps=6)
            logger.info("POV Frame 1/1 ready via %s (%.1f KB)", label, len(img_bytes) / 1024.0)
        except urllib.error.HTTPError as err:
            if err.code == 429:
                logger.warning("[%s] 429 on frame 1 — switching backup account...", label)
                active += 1
            elif err.code in (400, 422):
                safe_p = f"{SAFE_SCENERY_FALLBACKS[0]}, {ANIME_STYLE}"
                logger.warning("[%s] HTTP %d on frame 1 — retrying with safe scenery prompt...", label, err.code)
                time.sleep(1.5)
                img_bytes = _call_flux(aid, tok, safe_p, steps=6)
                logger.info("POV Frame 1/1 ready via %s safe-retry (%.1f KB)", label, len(img_bytes) / 1024.0)
            else:
                raise
    if not img_bytes:
        raise RuntimeError("Failed to generate POV frame 1 across all Cloudflare accounts.")
    dest.write_bytes(img_bytes)
    return "art/pov_1.jpg"
