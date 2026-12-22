"""Unit tests for core logic, config persistence, and yt-dlp option builder."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ytdl_ae.config import AppConfig, load_config, save_config  # noqa: E402
from ytdl_ae.core import (  # noqa: E402
    detect_platform,
    format_bytes,
    format_duration,
    get_preset,
    is_playlist_url,
    load_urls_from_file,
    parse_urls_from_text,
    validate_url,
)
from ytdl_ae.downloader import build_ydl_opts, friendly_error_hint  # noqa: E402


class TestCore(unittest.TestCase):
    def test_detect_platform(self) -> None:
        self.assertEqual(detect_platform("https://www.youtube.com/watch?v=abc"), "YouTube")
        self.assertEqual(detect_platform("https://youtu.be/abc123"), "YouTube")
        self.assertEqual(detect_platform("https://m.youtube.com/shorts/xyz"), "YouTube")
        self.assertEqual(detect_platform("https://vm.tiktok.com/ZM12345/"), "TikTok")
        self.assertEqual(detect_platform("https://www.tiktok.com/@user/video/123"), "TikTok")
        self.assertEqual(detect_platform("https://www.instagram.com/reel/Cxyz123/"), "Instagram")
        # Query string mentioning another domain must not fool host detection
        self.assertEqual(detect_platform("https://example.com/?ref=youtube.com"), "Other")

    def test_validate_and_normalize(self) -> None:
        ok, url = validate_url("youtu.be/abc123")
        self.assertTrue(ok)
        self.assertEqual(url, "https://youtu.be/abc123")
        ok2, _ = validate_url("bukan url sama sekali")
        self.assertFalse(ok2)

    def test_parse_urls_deduplicates(self) -> None:
        raw = "https://youtu.be/a, https://www.tiktok.com/@u/video/1 https://youtu.be/a"
        self.assertEqual(
            parse_urls_from_text(raw),
            ["https://youtu.be/a", "https://www.tiktok.com/@u/video/1"],
        )

    def test_load_urls_from_file_ignores_comments(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "links.txt"
            p.write_text("# comment\n\nhttps://youtu.be/abc\nhttps://www.instagram.com/reel/xyz/\n", encoding="utf-8")
            self.assertEqual(
                load_urls_from_file(p),
                ["https://youtu.be/abc", "https://www.instagram.com/reel/xyz/"],
            )

    def test_playlist_detection(self) -> None:
        self.assertTrue(is_playlist_url("https://www.youtube.com/watch?v=abc&list=PL123"))
        self.assertTrue(is_playlist_url("https://www.youtube.com/playlist?list=PL123"))
        self.assertFalse(is_playlist_url("https://www.youtube.com/watch?v=abc"))

    def test_formatters(self) -> None:
        self.assertEqual(format_duration(34), "00:34")
        self.assertEqual(format_duration(3723), "01:02:03")
        self.assertEqual(format_duration(None), "-")
        self.assertEqual(format_bytes(0), "0 B")
        self.assertEqual(format_bytes(1024 * 1024), "1.0 MB")

    def test_config_roundtrip_and_sanitize(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cfg_path = Path(td) / "config.json"
            cfg = AppConfig(output_dir=str(Path(td) / "out"), default_preset="invalid", cookies_browser="bad")
            save_config(cfg, cfg_path)
            loaded = load_config(cfg_path)
            self.assertEqual(loaded.default_preset, "ae")
            self.assertEqual(loaded.cookies_browser, "none")

    def test_build_ydl_opts_ae_and_wav(self) -> None:
        out = Path("/tmp/ytdl_test")
        ae_opts = build_ydl_opts(out, "TikTok", get_preset("ae"))
        self.assertIn("bytevc2", ae_opts["format"])
        self.assertEqual(ae_opts["merge_output_format"], "mp4")
        self.assertTrue(ae_opts["windowsfilenames"])
        self.assertTrue(ae_opts["noplaylist"])
        self.assertTrue(ae_opts["outtmpl"].endswith("%(title).100B [%(id)s].%(ext)s"))

        wav_opts = build_ydl_opts(out, "YouTube", get_preset("wav"))
        self.assertEqual(wav_opts["postprocessors"][0]["preferredcodec"], "wav")
        self.assertEqual(wav_opts["postprocessor_args"]["extractaudio"], ["-ar", "48000"])

    def test_friendly_error_hint(self) -> None:
        msg, hint = friendly_error_hint("Sign in to confirm you're not a bot")
        self.assertIn("login", msg.lower())
        self.assertIn("cookies", hint.lower())


if __name__ == "__main__":
    unittest.main()
