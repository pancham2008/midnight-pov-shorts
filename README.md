# MidnightPOV — Late-Night Aesthetic Music Shorts Bot

![Cost](https://img.shields.io/badge/Cost-%E2%82%B90%20Free%20Stack-brightgreen)
![Python](https://img.shields.io/badge/Python-3.11-blue)
![Automation](https://img.shields.io/badge/GitHub%20Actions-Automated-2088FF)
![Channel](https://img.shields.io/badge/YouTube-@MidnightPOV-FF0000)

> **Autonomous ₹0 Music-Only Relatable Midnight POV YouTube Shorts Engine**

Part of the **Master Empire CEO v6.0** autonomous multi-channel YouTube ecosystem — engineered to run **100% on ₹0 free-tier infrastructure** with zero manual video editing.

## Architecture & Pipeline

```text
Cloudflare Exact-Time Trigger (0s delay)
        │
        ▼
  1. Read CEO v6.0 Directives & 8-Niche Competitor Radar (config/ceo_directives.json)
        │
        ▼
  2. AI Script & Retention Engine (Gemini Primary → Groq Auto-Fallback)
        │
        ▼
  3. Audio & Visual Synthesis (Music-Only Ambient / Lo-Fi BGM Pipeline (No Voiceover))
        │
        ▼
  4. Automated Video Assembly & Quality Check (1080p FFmpeg / Remotion)
        │
        ▼
  5. YouTube Data API v3 Upload + Telegram Preview + Auto-Memory Commit
```

## Key Features

- Twist-humor & relatable 3 AM POV caption storytelling
- 3 rotating visual layouts with automatic 0-Neuron Pixabay & Pillow fallback
- Smart BGM picker with seamless fade-in/fade-out audio mastering
- Connected to Master Empire CEO v6.0 (`config/ceo_directives.json` + Competitor Radar)

## Technical Stack (₹0 Free Tier)

| Component | Implementation |
| --- | --- |
| **YouTube Channel** | `@MidnightPOV` |
| **Schedule** | Daily at 7:15 PM IST (Exact-Time Cloudflare Cron Trigger) |
| **Voice / Audio** | Music-Only Ambient / Lo-Fi BGM Pipeline (No Voiceover) |
| **Visual Pipeline** | Resilient 429-Backoff Art + 0-Neuron Pixabay/Pillow Fallback + 3-Layout Rotation + 3s Punch-In |
| **Compute** | GitHub Actions (`ubuntu-latest`) |
| **Orchestration** | Master Empire CEO v6.0 + Cloudflare Cron Watchdog |

## Required Repository Secrets

All credentials are stored strictly in **GitHub Actions Encrypted Secrets** (never committed to code):

| Secret Name | Purpose |
| --- | --- |
| `GEMINI_API_KEY / GROQ_API_KEY` | POV script & caption generation |
| `PIXABAY_API_KEY` | Free-tier stock aesthetic visuals fallback |
| `YOUTUBE_CLIENT_ID / SECRET / REFRESH_TOKEN` | YouTube Data API v3 OAuth 2.0 |
| `TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID` | Upload notifications |

## Running Manually or Testing Locally

```bash
pip install -r requirements.txt
python -m unittest discover -s tests -v
python main.py --dry-run
```

To run on GitHub Actions without publishing, trigger **Actions → Run workflow** with `dry_run: true`.

## Security & Governance

- Zero hardcoded API keys, tokens, or credentials in repository history.
- Respects Master Empire CEO v6.0 **Emergency STOP** and **Zero-Cost ₹0 Guardrails**.
- Automated `git pull --rebase --autostash` prevents concurrent memory commit conflicts.

## License

MIT License — built for autonomous, zero-cost AI media engineering.
