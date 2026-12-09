"""Automated unit tests for MidnightPOV v7 Anti-Repetition & Character-First Shorts Factory."""

import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from src.anti_repetition import sanitize_header_text, sanitize_title, validate_pov_candidate
from src.anti_slop_engine import POV_VISUAL_STYLES, choose_visual_style, inspect_frame_with_gemini_vision
from src.generate_art import _get_cf_accounts
from src.generate_script import POV_PILLARS, choose_pillar_rotated
from src.render_video import build_nostalgic_ambient_bgm, pick_bgm_track


class TestMidnightPovBot(unittest.TestCase):
    def test_five_pov_pillars_ready(self) -> None:
        self.assertEqual(len(POV_PILLARS), 5)
        self.assertIn("classic_deep_nostalgia", POV_PILLARS)

    def test_nostalgic_ambient_bgm_synthesizes_valid_wav(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            wav = build_nostalgic_ambient_bgm(8.0, Path(td) / "ambient.wav")
            self.assertTrue(wav.exists())
            self.assertGreater(wav.stat().st_size, 100_000)

    def test_burned_tropes_and_empty_frame_blocked(self) -> None:
        burned = {
            "title": "Forgotten firefly glow #Shorts",
            "header_text": "When the last firefly fades away",
            "topic": "firefly-glow",
            "visual_prompt_1": "anime girl holding a glowing jar in the rain",
        }
        ok, reason = validate_pov_candidate(burned, history=[], used_topics=[])
        self.assertFalse(ok)
        self.assertTrue(reason.startswith("burned_trope:"), reason)

        empty_room = {
            "title": "Rainy Subway Window #Shorts",
            "header_text": "The train ride home feels quieter every winter",
            "topic": "subway-winter-ride",
            "visual_prompt_1": "empty subway seat with rain on the glass window",
        }
        ok2, reason2 = validate_pov_candidate(empty_room, history=[], used_topics=[])
        self.assertFalse(ok2)
        self.assertEqual(reason2, "missing_anime_character_in_visual")

        good = {
            "title": "2 AM Bus Window Reflection #Shorts",
            "header_text": "I finally found someone who stares back at 2 AM",
            "topic": "bus-window-reflection",
            "visual_prompt_1": "lone anime commuter leaning against a rainy bus window watching their reflection",
        }
        ok3, _ = validate_pov_candidate(good, history=[], used_topics=[])
        self.assertTrue(ok3)

    def test_header_and_title_sanitizers_prevent_clipping(self) -> None:
        long_hdr = "When the late night bus passes your old high school and you suddenly remember every single summer evening you swore would never end"
        clean = sanitize_header_text(long_hdr, max_chars=82)
        self.assertLessEqual(len(clean), 82)
        t = sanitize_title("Deep visual_reveal_twist Moment")
        self.assertNotIn("visual_reveal_twist", t)
        self.assertIn("#Shorts", t)

    def test_pillar_and_visual_style_rotation(self) -> None:
        self.assertEqual(len(POV_VISUAL_STYLES), 4)
        hist = [
            {"pillar": "classic_deep_nostalgia", "visual_style": "rainy_neon_lofi", "uploaded_at": datetime.now(timezone.utc).isoformat()},
            {"pillar": "midnight_dark_comedy", "visual_style": "golden_sunset_shinkai", "uploaded_at": datetime.now(timezone.utc).isoformat()},
        ]
        for _ in range(20):
            self.assertNotEqual(choose_pillar_rotated(hist), "midnight_dark_comedy")
            self.assertNotIn(choose_visual_style(hist)["id"], {"rainy_neon_lofi", "golden_sunset_shinkai"})

    def test_assets_music_and_bgm_avoid_repeat(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            m_dir = Path(td) / "assets" / "music"
            b_dir = Path(td) / "bgm"
            m_dir.mkdir(parents=True)
            b_dir.mkdir(parents=True)
            t1 = m_dir / "track_a.mp3"
            t2 = b_dir / "track_b.mp3"
            t1.write_bytes(b"ID3" + b"\x00" * 8000)
            t2.write_bytes(b"ID3" + b"\x00" * 8000)
            for _ in range(10):
                picked = pick_bgm_track(m_dir, extra_dirs=[b_dir], avoid_track_name="track_a.mp3")
                self.assertEqual(picked, t2)

    def test_three_cloudflare_accounts_and_vision_skip(self) -> None:
        env = {
            "CLOUDFLARE_ACCOUNT_ID": "a1", "CLOUDFLARE_API_TOKEN": "t1",
            "CLOUDFLARE_ACCOUNT_ID_2": "a2", "CLOUDFLARE_API_TOKEN_2": "t2",
            "CLOUDFLARE_ACCOUNT_ID_3": "a3", "CLOUDFLARE_API_TOKEN_3": "t3",
            "GEMINI_API_KEY": "",
        }
        with mock.patch.dict(os.environ, env, clear=False):
            self.assertEqual([a[0] for a in _get_cf_accounts()], ["CF#1", "CF#2", "CF#3"])
            res = inspect_frame_with_gemini_vision(Path("/nonexistent.jpg"), title="Test", style_id="rainy_neon_lofi")
            self.assertEqual(res["status"], "skipped")


if __name__ == "__main__":
    unittest.main()
