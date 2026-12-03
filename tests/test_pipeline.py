"""Automated unit tests for MidnightPOV Shorts Factory."""

import tempfile
import unittest
from pathlib import Path

from src.generate_script import POV_PILLARS
from src.render_video import build_nostalgic_ambient_bgm


class TestMidnightPovBot(unittest.TestCase):
    def test_five_pov_pillars_ready(self):
        self.assertEqual(len(POV_PILLARS), 5)
        self.assertIn("classic_deep_nostalgia", POV_PILLARS)

    def test_nostalgic_ambient_bgm_synthesizes_valid_wav(self):
        with tempfile.TemporaryDirectory() as td:
            wav = build_nostalgic_ambient_bgm(8.0, Path(td) / "ambient.wav")
            self.assertTrue(wav.exists())
            self.assertGreater(wav.stat().st_size, 100_000)


if __name__ == "__main__":
    unittest.main()
