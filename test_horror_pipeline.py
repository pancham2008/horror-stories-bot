"""Unit tests for The Pancham Horror Shorts Factory."""

import tempfile
import unittest
from pathlib import Path

from src.generate_art import _clean_prompt
from src.generate_script import HORROR_PILLARS
from src.generate_voice import _clean_tts_text
from src.render_video import build_eerie_horror_drone, pick_bgm_track


class TestHorrorFactory(unittest.TestCase):
    def test_five_horror_pillars_configured(self) -> None:
        self.assertEqual(len(HORROR_PILLARS), 5)

    def test_bgm_picker_and_drone_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bgm = Path(td) / "bgm"
            bgm.mkdir()
            self.assertIsNone(pick_bgm_track(bgm))
            track = bgm / "the_awakening.mp3"
            track.write_bytes(b"ID3" + b"\x00" * 10000)
            self.assertEqual(pick_bgm_track(bgm), track)

            wav_out = Path(td) / "drone.wav"
            build_eerie_horror_drone(12.0, 9.0, wav_out)
            self.assertTrue(wav_out.exists())
            self.assertGreater(wav_out.stat().st_size, 50_000)

    def test_prompt_and_tts_sanitization(self) -> None:
        self.assertGreater(len(_clean_prompt("")), 20)
        self.assertEqual(_clean_tts_text("Don\u2019t look back\u2014run!"), "Don't look back, run!")


if __name__ == "__main__":
    unittest.main()
