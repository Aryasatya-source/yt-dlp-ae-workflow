"""Persistent user configuration for yt-dlp-ae-workflow."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

CONFIG_DIR = Path.home() / ".ytdl-ae"
CONFIG_FILE = CONFIG_DIR / "config.json"
DEFAULT_OUTPUT_DIR = Path.home() / "Downloads" / "ytdl-ae"

VALID_PRESETS = ("ae", "best", "1080p", "720p", "wav", "mp3")
VALID_BROWSERS = ("none", "chrome", "edge", "firefox", "brave", "opera", "vivaldi")


@dataclass
class AppConfig:
    output_dir: str = str(DEFAULT_OUTPUT_DIR)
    default_preset: str = "ae"
    cookies_file: str = ""
    cookies_browser: str = "none"
    save_thumbnail: bool = False
    save_subtitles: bool = False
    open_folder_after: bool = False
    ascii_mode: bool = False

    def output_path(self) -> Path:
        return Path(self.output_dir).expanduser()

    def sanitized(self) -> "AppConfig":
        """Normalize invalid values back to safe defaults."""
        if not self.output_dir or not str(self.output_dir).strip():
            self.output_dir = str(DEFAULT_OUTPUT_DIR)
        if self.default_preset not in VALID_PRESETS:
            self.default_preset = "ae"
        if self.cookies_browser not in VALID_BROWSERS:
            self.cookies_browser = "none"
        self.cookies_file = str(self.cookies_file or "").strip()
        self.save_thumbnail = bool(self.save_thumbnail)
        self.save_subtitles = bool(self.save_subtitles)
        self.open_folder_after = bool(self.open_folder_after)
        self.ascii_mode = bool(self.ascii_mode)
        return self


def load_config(config_path: Path | None = None) -> AppConfig:
    """Load config from disk, falling back to defaults on missing or invalid JSON."""
    path = config_path or CONFIG_FILE
    if not path.is_file():
        return AppConfig()
    try:
        raw: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return AppConfig()
        allowed = set(asdict(AppConfig()).keys())
        filtered = {k: v for k, v in raw.items() if k in allowed}
        return AppConfig(**filtered).sanitized()
    except (OSError, ValueError, TypeError):
        return AppConfig()


def save_config(cfg: AppConfig, config_path: Path | None = None) -> Path:
    """Persist config as formatted UTF-8 JSON."""
    path = config_path or CONFIG_FILE
    cfg = cfg.sanitized()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(asdict(cfg), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path
