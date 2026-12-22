"""Core logic: platform detection, presets, URL parsing, and environment diagnostics."""

from __future__ import annotations

import platform
import re
import shutil
import sys
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path
from typing import Iterable
from urllib.parse import urlparse

from .config import CONFIG_DIR

PLATFORM_FOLDERS = ("YouTube", "TikTok", "Instagram", "Other")


@dataclass(frozen=True)
class FormatPreset:
    key: str
    label: str
    short_label: str
    is_audio: bool
    needs_ffmpeg: bool
    format_selector: str
    format_sort: tuple[str, ...] = ()
    merge_output_format: str | None = None
    audio_codec: str | None = None
    audio_quality: str | None = None
    audio_sample_rate: str | None = None


PRESETS: tuple[FormatPreset, ...] = (
    FormatPreset(
        key="ae",
        label="AE Ready (MP4 H.264 / AAC terbaik)",
        short_label="AE Ready MP4",
        is_audio=False,
        needs_ffmpeg=True,
        format_selector=(
            "bv*[vcodec^=avc1]+ba[acodec^=mp4a]/"
            "bv*[vcodec^=h264]+ba[acodec^=mp4a]/"
            "bv*[vcodec^=h264]+ba/"
            "bv*[ext=mp4][vcodec!*=bytevc2][vcodec!*=bvc2]+ba[ext=m4a]/"
            "b[ext=mp4][vcodec!*=bytevc2][vcodec!*=bvc2]/"
            "bv*[vcodec!*=bytevc2][vcodec!*=bvc2]+ba/"
            "b"
        ),
        format_sort=("res", "fps", "vcodec:h264", "acodec:aac"),
        merge_output_format="mp4",
    ),
    FormatPreset(
        key="best",
        label="Kualitas Tertinggi (Resolusi Maksimal, MP4)",
        short_label="Max MP4",
        is_audio=False,
        needs_ffmpeg=True,
        format_selector="bv*[vcodec!*=bytevc2][vcodec!*=bvc2]+ba/b[vcodec!*=bytevc2][vcodec!*=bvc2]/b",
        format_sort=("res", "fps", "hdr:12", "vcodec:h264", "ext:mp4:m4a"),
        merge_output_format="mp4",
    ),
    FormatPreset(
        key="1080p",
        label="Full HD 1080p (MP4)",
        short_label="1080p MP4",
        is_audio=False,
        needs_ffmpeg=True,
        format_selector=(
            "bv*[height<=1080][vcodec!*=bytevc2][vcodec!*=bvc2]+ba/"
            "b[height<=1080][vcodec!*=bytevc2][vcodec!*=bvc2]/"
            "b"
        ),
        format_sort=("res:1080", "fps", "vcodec:h264", "ext:mp4:m4a"),
        merge_output_format="mp4",
    ),
    FormatPreset(
        key="720p",
        label="HD 720p (MP4)",
        short_label="720p MP4",
        is_audio=False,
        needs_ffmpeg=True,
        format_selector=(
            "bv*[height<=720][vcodec!*=bytevc2][vcodec!*=bvc2]+ba/"
            "b[height<=720][vcodec!*=bytevc2][vcodec!*=bvc2]/"
            "b"
        ),
        format_sort=("res:720", "fps", "vcodec:h264", "ext:mp4:m4a"),
        merge_output_format="mp4",
    ),
    FormatPreset(
        key="wav",
        label="Audio Saja (WAV 48kHz — AE Ready)",
        short_label="WAV 48kHz",
        is_audio=True,
        needs_ffmpeg=True,
        format_selector="bestaudio/best",
        audio_codec="wav",
        audio_sample_rate="48000",
    ),
    FormatPreset(
        key="mp3",
        label="Audio Saja (MP3 320kbps)",
        short_label="MP3 320k",
        is_audio=True,
        needs_ffmpeg=True,
        format_selector="bestaudio/best",
        audio_codec="mp3",
        audio_quality="320",
    ),
)

PRESET_MAP: dict[str, FormatPreset] = {p.key: p for p in PRESETS}


def get_preset(key: str) -> FormatPreset:
    return PRESET_MAP.get(key, PRESET_MAP["ae"])


def normalize_url(raw: str) -> str:
    """Trim surrounding quotes/whitespace and prepend https:// when obviously missing."""
    cleaned = raw.strip().strip('"').strip("'")
    if not cleaned:
        return ""
    if cleaned.startswith(("http://", "https://")):
        return cleaned
    if re.match(
        r"^(www\.|youtu\.be/|youtube\.com/|tiktok\.com/|vm\.tiktok\.com/|vt\.tiktok\.com/|instagram\.com/)",
        cleaned,
        re.IGNORECASE,
    ):
        return f"https://{cleaned}"
    return cleaned


def validate_url(raw: str) -> tuple[bool, str]:
    url = normalize_url(raw)
    if not url:
        return False, "URL kosong."
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False, "URL harus diawali http:// atau https://."
    host = (parsed.hostname or "").lower()
    if not host or "." not in host:
        return False, "Domain URL tidak valid."
    return True, url


def _host_matches(host: str, domains: Iterable[str]) -> bool:
    for d in domains:
        if host == d or host.endswith(f".{d}"):
            return True
    return False


def detect_platform(raw_url: str) -> str:
    """Return folder name for a given URL: YouTube, TikTok, Instagram, or Other."""
    url = normalize_url(raw_url)
    host = (urlparse(url).hostname or "").lower()
    if _host_matches(host, ("youtube.com", "youtu.be", "youtube-nocookie.com")):
        return "YouTube"
    if _host_matches(host, ("tiktok.com",)):
        return "TikTok"
    if _host_matches(host, ("instagram.com", "instagr.am")):
        return "Instagram"
    return "Other"


def parse_urls_from_text(text: str) -> list[str]:
    """Extract unique valid URLs separated by whitespace, commas, or semicolons."""
    tokens = re.split(r"[\s,;]+", text.strip())
    result: list[str] = []
    seen: set[str] = set()
    for tok in tokens:
        ok, normalized = validate_url(tok)
        if ok and normalized not in seen:
            seen.add(normalized)
            result.append(normalized)
    return result


def load_urls_from_file(path: Path) -> list[str]:
    """Load unique valid URLs from a text file, ignoring blanks and # comments."""
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    active_lines = [ln.strip() for ln in lines if ln.strip() and not ln.strip().startswith("#")]
    return parse_urls_from_text("\n".join(active_lines))


def find_cookies_file(configured: str = "", cwd: Path | None = None) -> Path | None:
    """Locate cookies.txt from config, current directory, or ~/.ytdl-ae."""
    candidates: list[Path] = []
    if configured:
        candidates.append(Path(configured).expanduser())
    base_cwd = cwd or Path.cwd()
    candidates.append(base_cwd / "cookies.txt")
    candidates.append(CONFIG_DIR / "cookies.txt")
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


def is_playlist_url(url: str) -> bool:
    parsed = urlparse(normalize_url(url))
    return "list=" in parsed.query or "/playlist" in parsed.path.lower()


def format_duration(seconds: int | float | None) -> str:
    if seconds is None:
        return "-"
    try:
        total = max(0, int(round(float(seconds))))
    except (ValueError, TypeError):
        return "-"
    hours, rem = divmod(total, 3600)
    mins, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours:02d}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"


def format_bytes(num: int | float | None) -> str:
    if num is None or num < 0:
        return "-"
    val = float(num)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if val < 1024.0 or unit == "TB":
            return f"{val:.1f} {unit}" if unit != "B" else f"{int(val)} B"
        val /= 1024.0
    return f"{val:.1f} TB"


def get_free_space_bytes(path: Path) -> int | None:
    """Return available bytes on the drive containing path (walking up to nearest existing parent)."""
    probe = path.expanduser()
    try:
        probe = probe.resolve()
    except OSError:
        pass
    while not probe.exists():
        parent = probe.parent
        if parent == probe:
            return None
        probe = parent
    try:
        return shutil.disk_usage(probe).free
    except OSError:
        return None


def _pkg_version(name: str) -> str:
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return "tidak terpasang"


def check_environment(output_dir: Path, configured_cookies: str = "") -> dict[str, object]:
    """Gather runtime diagnostics for the CLI check screen."""
    ffmpeg_path = shutil.which("ffmpeg")
    ffprobe_path = shutil.which("ffprobe")
    cookies = find_cookies_file(configured_cookies)
    free_bytes = get_free_space_bytes(output_dir)
    return {
        "os": f"{platform.system()} {platform.release()}",
        "python": sys.version.split()[0],
        "yt_dlp": _pkg_version("yt-dlp"),
        "rich": _pkg_version("rich"),
        "questionary": _pkg_version("questionary"),
        "ffmpeg": ffmpeg_path or "",
        "ffprobe": ffprobe_path or "",
        "cookies": str(cookies) if cookies else "",
        "output_dir": str(output_dir),
        "free_bytes": free_bytes,
    }
