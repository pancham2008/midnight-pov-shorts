"""Unit tests for YouTube Audio Library bgm/ auto-picker."""

import tempfile
import unittest
from pathlib import Path

from src.render_video import pick_bgm_track


class TestBgmPicker(unittest.TestCase):
    def test_empty_or_missing_bgm_dir_returns_none(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            missing = Path(td) / "no_bgm"
            self.assertIsNone(pick_bgm_track(missing))

            empty = Path(td) / "bgm"
            empty.mkdir()
            (empty / "README.txt").write_text("drop mp3s here", encoding="utf-8")
            self.assertIsNone(pick_bgm_track(empty))

    def test_picks_valid_mp3_and_ignores_tiny_or_non_audio(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bgm = Path(td) / "bgm"
            bgm.mkdir()
            (bgm / "notes.txt").write_bytes(b"0" * 10000)
            (bgm / "corrupt.mp3").write_bytes(b"0" * 100)
            valid = bgm / "elegy_asher_fulero.mp3"
            valid.write_bytes(b"ID3" + b"\x00" * 10000)
            self.assertEqual(pick_bgm_track(bgm), valid)


if __name__ == "__main__":
    unittest.main()
