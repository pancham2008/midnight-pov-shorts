"""Generate Moody Anime-Cinema Frames per POV Short via Cloudflare FLUX.1-schnell
with v7 Rotating Anti-Slop Palettes, 3-Account CF Failover + Pixabay / Local Atmospheric Rescue."""

from __future__ import annotations

import base64
import json
import os
import random
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from src.utils import get_logger

logger = get_logger("pov_art")

ANIME_STYLE = (
    "breathtaking Japanese anime cinema background film still, Makoto Shinkai aesthetic, "
    "expressive anime character clearly visible in frame, moody nostalgic twilight shadows, cinematic volumetric glow, "
    "vertical 9:16 composition, strictly no text, no letters, no watermark"
)

SAFE_SCENERY_FALLBACKS = [
    "lone anime character wearing headphones sitting by a rain-streaked train window at midnight overlooking warm amber city lights",
    "expressive anime protagonist leaning on a peaceful rooftop railing overlooking a glowing twilight skyline under a crescent moon",
    "anime commuter standing under a glowing vending machine on a nostalgic rainy street at 2 AM with warm lantern reflections",
    "anime student sitting on a quiet seaside train platform at dusk watching calm ocean reflections under pastel violet clouds",
]


def _get_cf_accounts() -> list[tuple[str, str, str]]:
    accs: list[tuple[str, str, str]] = []
    if os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip() and os.environ.get("CLOUDFLARE_API_TOKEN", "").strip():
        accs.append(("CF#1", os.environ["CLOUDFLARE_ACCOUNT_ID"].strip(), os.environ["CLOUDFLARE_API_TOKEN"].strip()))
    if os.environ.get("CLOUDFLARE_ACCOUNT_ID_2", "").strip() and os.environ.get("CLOUDFLARE_API_TOKEN_2", "").strip():
        accs.append(("CF#2", os.environ["CLOUDFLARE_ACCOUNT_ID_2"].strip(), os.environ["CLOUDFLARE_API_TOKEN_2"].strip()))
    if os.environ.get("CLOUDFLARE_ACCOUNT_ID_3", "").strip() and os.environ.get("CLOUDFLARE_API_TOKEN_3", "").strip():
        accs.append(("CF#3", os.environ["CLOUDFLARE_ACCOUNT_ID_3"].strip(), os.environ["CLOUDFLARE_API_TOKEN_3"].strip()))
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
        headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json", "User-Agent": "midnight-pov-bot/7.0"},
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


def _fetch_pixabay_rescue(prompt: str) -> bytes | None:
    """0-Neuron free Pixabay atmospheric photo rescue when Cloudflare hits daily 429 quota."""
    key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if not key:
        return None
    words = [w for w in re.findall(r"[a-zA-Z]{4,}", prompt.lower()) if w not in {"anime", "cinema", "style", "vertical", "still", "background", "text", "watermark"}]
    query = " ".join(words[:3]) if words else random.choice(["night city rain", "sunset street", "midnight sky moon", "neon alley night"])
    try:
        url = (
            f"https://pixabay.com/api/?key={urllib.parse.quote(key)}"
            f"&q={urllib.parse.quote(query)}&image_type=photo&orientation=vertical&safesearch=true&per_page=10"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "midnight-pov-bot/7.0"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            hits = (json.loads(resp.read().decode("utf-8")).get("hits") or [])
        if not hits:
            return None
        pick = random.choice(hits[:5])
        img_url = pick.get("largeImageURL") or pick.get("webformatURL")
        if not img_url:
            return None
        with urllib.request.urlopen(urllib.request.Request(img_url, headers={"User-Agent": "midnight-pov-bot/7.0"}), timeout=25) as r2:
            raw = r2.read()
        if len(raw) > 10_000:
            logger.info("0-Neuron Pixabay rescue image ready for '%s' (%.1f KB)", query, len(raw) / 1024.0)
            return raw
    except Exception as exc:
        logger.warning("Pixabay rescue skipped (%s)", exc)
    return None


def _render_local_midnight_art(dest: Path, seed_str: str) -> None:
    """Zero-dependency guaranteed atmospheric midnight sky + glowing bokeh fallback (never crashes)."""
    from PIL import Image, ImageDraw, ImageFilter

    rng = random.Random(abs(hash(seed_str)) % 999999 + int(time.time()) % 1000)
    W, H = 1080, 1470
    palettes = [
        ((10, 14, 38), (36, 28, 78), (220, 130, 92)),
        ((6, 12, 28), (18, 38, 72), (72, 165, 210)),
        ((18, 10, 30), (62, 24, 68), (235, 110, 140)),
        ((8, 18, 22), (20, 56, 62), (240, 195, 120)),
    ]
    c1, c2, c3 = rng.choice(palettes)
    img = Image.new("RGB", (W, H), c1)
    draw = ImageDraw.Draw(img)
    for y in range(H):
        u = y / float(H)
        if u < 0.62:
            k = u / 0.62
            col = tuple(int(c1[i] + (c2[i] - c1[i]) * k) for i in range(3))
        else:
            k = (u - 0.62) / 0.38
            col = tuple(int(c2[i] + (c3[i] - c2[i]) * k) for i in range(3))
        draw.line([(0, y), (W, y)], fill=col)

    mx, my = rng.randint(240, 840), rng.randint(220, 480)
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.ellipse([mx - 140, my - 140, mx + 140, my + 140], fill=(255, 235, 195, 45))
    hd.ellipse([mx - 58, my - 58, mx + 58, my + 58], fill=(255, 248, 225, 230))
    for _ in range(38):
        bx = rng.randint(0, W)
        by = rng.randint(int(H * 0.58), H)
        br = rng.randint(12, 48)
        bcol = rng.choice([(255, 210, 130, 80), (110, 225, 255, 70), (255, 140, 170, 65)])
        hd.ellipse([bx - br, by - br, bx + br, by + br], fill=bcol)
    halo = halo.filter(ImageFilter.GaussianBlur(radius=14))
    img = Image.alpha_composite(img.convert("RGBA"), halo).convert("RGB")
    sd = ImageDraw.Draw(img)
    for _ in range(90):
        sx, sy = rng.randint(0, W - 1), rng.randint(0, int(H * 0.55))
        r = rng.choice([1, 2])
        sd.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(245, 248, 255))
    img.save(dest, "JPEG", quality=92)
    logger.warning("Rendered 0-Neuron local midnight-cinema fallback art -> %s", dest.name)


def _generate_one_frame(prompt: str, dest: Path, idx: int, style_suffix: str | None = None) -> None:
    accounts = _get_cf_accounts()
    clean_p = _clean_prompt(prompt)
    active_style = (style_suffix or "").strip() or ANIME_STYLE
    full_p = f"{clean_p}, {active_style}"
    img_bytes: bytes | None = None

    for label, aid, tok in accounts:
        if img_bytes is not None:
            break
        for attempt, wait_s in enumerate((0, 4, 12), start=1):
            if wait_s:
                logger.warning("[%s] Retrying frame %d in %ds (attempt %d/3)...", label, idx, wait_s, attempt)
                time.sleep(wait_s)
            try:
                img_bytes = _call_flux(aid, tok, full_p, steps=6)
                logger.info("POV Frame %d ready via %s (%.1f KB)", idx, label, len(img_bytes) / 1024.0)
                break
            except urllib.error.HTTPError as err:
                if err.code == 429:
                    logger.warning("[%s] HTTP 429 on frame %d (attempt %d/3)", label, idx, attempt)
                    continue
                if err.code in (400, 422):
                    safe_p = f"{SAFE_SCENERY_FALLBACKS[(idx - 1) % len(SAFE_SCENERY_FALLBACKS)]}, {active_style}"
                    logger.warning("[%s] HTTP %d on frame %d — retrying safe anime character prompt...", label, err.code, idx)
                    time.sleep(1.5)
                    try:
                        img_bytes = _call_flux(aid, tok, safe_p, steps=6)
                        logger.info("POV Frame %d ready via %s safe-retry (%.1f KB)", idx, label, len(img_bytes) / 1024.0)
                        break
                    except Exception:
                        break
                logger.warning("[%s] HTTP %d on frame %d — trying next fallback...", label, err.code, idx)
                break
            except Exception as exc:
                logger.warning("[%s] Network/timeout on frame %d (%s)", label, idx, exc)
                break

    if img_bytes is None:
        img_bytes = _fetch_pixabay_rescue(clean_p)

    if img_bytes is not None:
        dest.write_bytes(img_bytes)
    else:
        _render_local_midnight_art(dest, clean_p)


def generate_two_pov_frames(prompt1: str, prompt2: str, art_dir: Path, style_suffix: str | None = None) -> tuple[str, str]:
    art_dir.mkdir(parents=True, exist_ok=True)
    paths: list[str] = []
    for idx, p in enumerate((prompt1, prompt2), start=1):
        fname = f"pov_{idx}.jpg"
        _generate_one_frame(p, art_dir / fname, idx, style_suffix=style_suffix)
        paths.append(f"art/{fname}")
    return paths[0], paths[1]


def generate_single_pov_frame(prompt1: str, art_dir: Path, style_suffix: str | None = None) -> str:
    """Generate 1 high-impact character-first anime-cinema frame (music-only POV mode, 3-account 429-proof)."""
    art_dir.mkdir(parents=True, exist_ok=True)
    _generate_one_frame(prompt1, art_dir / "pov_1.jpg", 1, style_suffix=style_suffix)
    return "art/pov_1.jpg"
