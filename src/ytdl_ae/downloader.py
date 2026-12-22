"""Clean yt-dlp wrapper with silent logging, progress hooks, and friendly error hints."""

from __future__ import annotations

import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from .core import FormatPreset, detect_platform, find_cookies_file

ProgressCallback = Callable[[dict[str, Any]], None]


class DependencyError(RuntimeError):
    """Raised when a required external binary (e.g., FFmpeg) is missing."""


class DownloadFailedError(RuntimeError):
    """Raised when yt-dlp fails with a user-friendly Indonesian hint."""

    def __init__(self, message: str, hint: str = "", raw_error: str = "") -> None:
        super().__init__(message)
        self.hint = hint
        self.raw_error = raw_error


@dataclass
class VideoMeta:
    url: str
    platform: str
    title: str
    uploader: str
    duration: float | None
    max_height: int | None
    vcodec_sample: str
    ext: str
    is_playlist: bool = False
    entry_count: int = 1


@dataclass
class DownloadResult:
    url: str
    platform: str
    title: str
    preset_key: str
    saved_paths: list[Path] = field(default_factory=list)
    elapsed_seconds: float = 0.0
    warnings: list[str] = field(default_factory=list)


class _SilentLogger:
    """Capture yt-dlp log messages so raw output never pollutes the Hermes-style UI."""

    def __init__(self) -> None:
        self.warnings: list[str] = []
        self.errors: list[str] = []

    def debug(self, msg: str) -> None:
        return None

    def info(self, msg: str) -> None:
        return None

    def warning(self, msg: str) -> None:
        cleaned = str(msg).strip()
        if cleaned and cleaned not in self.warnings:
            self.warnings.append(cleaned)

    def error(self, msg: str) -> None:
        cleaned = str(msg).strip()
        if cleaned and cleaned not in self.errors:
            self.errors.append(cleaned)


def friendly_error_hint(error_text: str) -> tuple[str, str]:
    """Translate common yt-dlp errors into concise Indonesian explanation + action hint."""
    low = error_text.lower()
    if "ffmpeg" in low or "ffprobe" in low:
        return (
            "FFmpeg belum terpasang atau tidak terbaca di PATH.",
            "Pasang FFmpeg di Windows dengan: winget install Gyan.FFmpeg lalu restart terminal.",
        )
    if "login required" in low or "sign in" in low or "not a bot" in low or "cookies" in low:
        return (
            "Platform meminta verifikasi login / cookies.",
            "Tambahkan file cookies.txt di folder kerja (atau ~/.ytdl-ae/cookies.txt), atau aktifkan opsi browser cookies di Pengaturan.",
        )
    if "private" in low or "members-only" in low or "unavailable" in low:
        return (
            "Video bersifat privat, dibatasi member, atau sudah tidak tersedia.",
            "Pastikan link bisa dibuka secara publik di browser.",
        )
    if "age" in low and "restrict" in low:
        return (
            "Video dibatasi usia.",
            "Gunakan cookies.txt dari akun yang sudah login.",
        )
    if "unsupported url" in low:
        return (
            "URL tidak didukung oleh yt-dlp.",
            "Periksa kembali link atau jalankan update: pip install -U yt-dlp.",
        )
    if "http error 429" in low or "too many requests" in low:
        return (
            "Terlalu banyak permintaan ke server (HTTP 429).",
            "Tunggu beberapa menit sebelum mencoba lagi atau kurangi ukuran batch.",
        )
    if "no space left" in low:
        return (
            "Ruang disk pada folder tujuan tidak cukup.",
            "Pindahkan folder output di menu Pengaturan ke drive yang lebih lega.",
        )
    return (
        error_text.strip() or "Gagal mengunduh media.",
        "Coba perbarui yt-dlp (pip install -U yt-dlp) atau cek koneksi internet.",
    )


def build_ydl_opts(
    output_dir: Path,
    platform_name: str,
    preset: FormatPreset,
    *,
    allow_playlist: bool = False,
    cookies_file: Path | None = None,
    cookies_browser: str = "none",
    save_thumbnail: bool = False,
    save_subtitles: bool = False,
    progress_hooks: list[ProgressCallback] | None = None,
    postprocessor_hooks: list[ProgressCallback] | None = None,
    logger: Any = None,
) -> dict[str, Any]:
    """Build deterministic yt-dlp options dictionary (easy to unit-test)."""
    target_dir = output_dir / platform_name
    opts: dict[str, Any] = {
        "format": preset.format_selector,
        "outtmpl": str(target_dir / "%(title).100B [%(id)s].%(ext)s"),
        "windowsfilenames": True,
        "noplaylist": not allow_playlist,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "overwrites": False,
        "continuedl": True,
        "retries": 3,
        "fragment_retries": 3,
        "concurrent_fragment_downloads": 4,
    }

    if preset.format_sort:
        opts["format_sort"] = list(preset.format_sort)

    if preset.merge_output_format:
        opts["merge_output_format"] = preset.merge_output_format

    postprocessors: list[dict[str, Any]] = []
    if preset.is_audio and preset.audio_codec:
        pp: dict[str, Any] = {
            "key": "FFmpegExtractAudio",
            "preferredcodec": preset.audio_codec,
        }
        if preset.audio_quality:
            pp["preferredquality"] = preset.audio_quality
        postprocessors.append(pp)
        if preset.audio_sample_rate:
            opts["postprocessor_args"] = {
                "extractaudio": ["-ar", str(preset.audio_sample_rate)],
            }

    if save_thumbnail:
        opts["writethumbnail"] = True
    if save_subtitles:
        opts["writesubtitles"] = True
        opts["writeautomaticsub"] = True
        opts["subtitleslangs"] = ["id", "en"]
        opts["subtitlesformat"] = "srt/best"

    if postprocessors:
        opts["postprocessors"] = postprocessors

    if cookies_file and cookies_file.is_file():
        opts["cookiefile"] = str(cookies_file)
    elif cookies_browser and cookies_browser != "none":
        opts["cookiesfrombrowser"] = (cookies_browser,)

    if progress_hooks:
        opts["progress_hooks"] = progress_hooks
    if postprocessor_hooks:
        opts["postprocessor_hooks"] = postprocessor_hooks
    if logger is not None:
        opts["logger"] = logger

    return opts


def _extract_max_height(info: dict[str, Any]) -> int | None:
    heights = [
        f.get("height")
        for f in (info.get("formats") or [])
        if isinstance(f, dict) and isinstance(f.get("height"), int) and f.get("vcodec") != "none"
    ]
    if heights:
        return max(heights)
    h = info.get("height")
    return int(h) if isinstance(h, (int, float)) else None


def _pick_sample_vcodec(info: dict[str, Any]) -> str:
    formats = info.get("formats") or []
    best_h = -1
    best_codec = str(info.get("vcodec") or "")
    for f in formats:
        if not isinstance(f, dict):
            continue
        vc = str(f.get("vcodec") or "none")
        if vc == "none":
            continue
        h = f.get("height") or 0
        if isinstance(h, int) and h >= best_h:
            best_h = h
            best_codec = vc
    return best_codec if best_codec != "none" else "-"


def fetch_info(
    url: str,
    *,
    allow_playlist: bool = False,
    configured_cookies: str = "",
    cookies_browser: str = "none",
) -> VideoMeta:
    """Fetch metadata without downloading media."""
    import yt_dlp

    logger = _SilentLogger()
    cookies_file = find_cookies_file(configured_cookies)
    opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": not allow_playlist,
        "extract_flat": "in_playlist" if allow_playlist else False,
        "logger": logger,
    }
    if cookies_file:
        opts["cookiefile"] = str(cookies_file)
    elif cookies_browser and cookies_browser != "none":
        opts["cookiesfrombrowser"] = (cookies_browser,)

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as exc:
        msg, hint = friendly_error_hint(str(exc))
        raise DownloadFailedError(msg, hint=hint, raw_error=str(exc)) from exc

    if not info:
        raise DownloadFailedError("Metadata video tidak ditemukan.")

    platform_name = detect_platform(url)
    is_pl = info.get("_type") == "playlist"
    entries = list(info.get("entries") or []) if is_pl else []
    return VideoMeta(
        url=url,
        platform=platform_name,
        title=str(info.get("title") or "Tanpa Judul"),
        uploader=str(info.get("uploader") or info.get("channel") or "-"),
        duration=info.get("duration"),
        max_height=_extract_max_height(info) if not is_pl else None,
        vcodec_sample=_pick_sample_vcodec(info) if not is_pl else "-",
        ext=str(info.get("ext") or "mp4"),
        is_playlist=is_pl,
        entry_count=len(entries) if is_pl else 1,
    )


def _collect_saved_paths(info: dict[str, Any], ydl: Any, preset: FormatPreset) -> list[Path]:
    found: list[Path] = []

    def _inspect(node: dict[str, Any]) -> None:
        if not isinstance(node, dict):
            return
        if node.get("_type") == "playlist" and node.get("entries"):
            for entry in node["entries"]:
                if isinstance(entry, dict):
                    _inspect(entry)
            return
        req = node.get("requested_downloads") or []
        added = False
        for item in req:
            fp = item.get("filepath") if isinstance(item, dict) else None
            if fp:
                p = Path(fp)
                if p not in found:
                    found.append(p)
                    added = True
        if not added:
            try:
                guess = Path(ydl.prepare_filename(node))
                if preset.is_audio and preset.audio_codec:
                    guess = guess.with_suffix(f".{preset.audio_codec}")
                elif preset.merge_output_format:
                    guess = guess.with_suffix(f".{preset.merge_output_format}")
                if guess not in found:
                    found.append(guess)
            except Exception:
                pass

    _inspect(info)
    return found


def download_media(
    url: str,
    output_dir: Path,
    preset: FormatPreset,
    *,
    allow_playlist: bool = False,
    configured_cookies: str = "",
    cookies_browser: str = "none",
    save_thumbnail: bool = False,
    save_subtitles: bool = False,
    on_progress: ProgressCallback | None = None,
    on_postprocess: ProgressCallback | None = None,
) -> DownloadResult:
    """Download a URL into output_dir/<Platform>/ with clean callbacks."""
    import yt_dlp

    if preset.needs_ffmpeg and not shutil.which("ffmpeg"):
        raise DependencyError(
            "FFmpeg belum terpasang. Pasang dengan: winget install Gyan.FFmpeg lalu restart terminal."
        )

    platform_name = detect_platform(url)
    target_dir = output_dir / platform_name
    target_dir.mkdir(parents=True, exist_ok=True)

    cookies_file = find_cookies_file(configured_cookies)
    logger = _SilentLogger()

    opts = build_ydl_opts(
        output_dir,
        platform_name,
        preset,
        allow_playlist=allow_playlist,
        cookies_file=cookies_file,
        cookies_browser=cookies_browser,
        save_thumbnail=save_thumbnail,
        save_subtitles=save_subtitles,
        progress_hooks=[on_progress] if on_progress else None,
        postprocessor_hooks=[on_postprocess] if on_postprocess else None,
        logger=logger,
    )

    started = time.monotonic()
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            saved_paths = _collect_saved_paths(info or {}, ydl, preset)
    except DependencyError:
        raise
    except Exception as exc:
        msg, hint = friendly_error_hint(str(exc))
        raise DownloadFailedError(msg, hint=hint, raw_error=str(exc)) from exc

    elapsed = time.monotonic() - started
    title = str((info or {}).get("title") or url)
    return DownloadResult(
        url=url,
        platform=platform_name,
        title=title,
        preset_key=preset.key,
        saved_paths=saved_paths,
        elapsed_seconds=elapsed,
        warnings=logger.warnings,
    )
