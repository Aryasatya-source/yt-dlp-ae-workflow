"""Hermes-style CLI/TUI entrypoint for yt-dlp-ae-workflow v2.0.0."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import questionary
from rich.console import Console
from rich.progress import (
    BarColumn,
    DownloadColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeRemainingColumn,
    TransferSpeedColumn,
)
from rich.rule import Rule
from rich.table import Table

from . import __version__
from .config import (
    CONFIG_FILE,
    DEFAULT_OUTPUT_DIR,
    VALID_BROWSERS,
    AppConfig,
    load_config,
    save_config,
)
from .core import (
    PRESETS,
    FormatPreset,
    check_environment,
    detect_platform,
    format_bytes,
    format_duration,
    get_free_space_bytes,
    get_preset,
    is_playlist_url,
    load_urls_from_file,
    parse_urls_from_text,
    validate_url,
)
from .downloader import (
    DependencyError,
    DownloadFailedError,
    DownloadResult,
    VideoMeta,
    download_media,
    fetch_info,
)
from .theme import (
    ACCENT,
    MUTED,
    Glyphs,
    get_glyphs,
    make_console,
    make_prompt_style,
    print_header,
)


def _status_summary(cfg: AppConfig, g: Glyphs) -> str:
    env = check_environment(cfg.output_path(), cfg.cookies_file)
    ff_mark = f"[success]{g.ok}[/success]" if env["ffmpeg"] else f"[warning]{g.fail}[/warning]"
    ck_text = "aktif" if (env["cookies"] or cfg.cookies_browser != "none") else "kosong"
    free = format_bytes(env["free_bytes"])  # type: ignore[arg-type]
    return (
        f"Output: [text]{cfg.output_dir}[/text] ({free})  {g.bullet}  "
        f"FFmpeg: {ff_mark}  {g.bullet}  Cookies: {ck_text}"
    )


def _open_folder(path: Path) -> None:
    target = path if path.is_dir() else path.parent
    try:
        if sys.platform.startswith("win"):
            os.startfile(str(target))  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(target)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.Popen(["xdg-open", str(target)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass


def _render_meta(console: Console, meta: VideoMeta, output_dir: Path, g: Glyphs) -> None:
    dest = output_dir / meta.platform
    tbl = Table(show_header=False, box=None, padding=(0, 2, 0, 2))
    tbl.add_column(style=MUTED, no_wrap=True)
    tbl.add_column(style="text")
    tbl.add_row("Platform", f"[accent.soft]{meta.platform}[/accent.soft]  [muted]{g.arrow}  {dest}[/muted]")
    tbl.add_row("Judul", meta.title)
    if meta.is_playlist:
        tbl.add_row("Playlist", f"{meta.entry_count} item")
    else:
        tbl.add_row("Channel", meta.uploader)
        dur = format_duration(meta.duration)
        res = f"{meta.max_height}p" if meta.max_height else "-"
        tbl.add_row("Info", f"{dur}  {g.bullet}  Maks {res}  {g.bullet}  Codec sumber: {meta.vcodec_sample}")
    console.print(tbl)
    console.print()


def _prompt_preset(default_key: str, g: Glyphs, qstyle: Any) -> FormatPreset | None:
    choices = [
        questionary.Choice(
            title=f"{p.label}" + ("  [default]" if p.key == default_key else ""),
            value=p.key,
        )
        for p in PRESETS
    ]
    default_choice = default_key if any(p.key == default_key for p in PRESETS) else "ae"
    picked = questionary.select(
        "Pilih format:",
        choices=choices,
        default=default_choice,
        pointer=g.pointer,
        style=qstyle,
        qmark="?",
    ).ask()
    if picked is None:
        return None
    return get_preset(str(picked))


def _execute_download(
    console: Console,
    url: str,
    cfg: AppConfig,
    preset: FormatPreset,
    g: Glyphs,
    *,
    allow_playlist: bool = False,
    open_after: bool = False,
) -> DownloadResult | None:
    """Run a single download with a clean single-line Rich progress bar."""
    progress = Progress(
        SpinnerColumn(spinner_name=g.spinner, style=ACCENT),
        TextColumn("[text]{task.description}[/text]"),
        BarColumn(bar_width=28, complete_style=ACCENT, finished_style="success", pulse_style=ACCENT),
        TextColumn("[accent.soft]{task.percentage:>3.0f}%[/accent.soft]"),
        DownloadColumn(),
        TransferSpeedColumn(),
        TimeRemainingColumn(),
        console=console,
        transient=True,
    )

    task_id = progress.add_task("Mengunduh", total=None)

    def on_progress(d: dict[str, Any]) -> None:
        status = d.get("status")
        if status == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            done = d.get("downloaded_bytes") or 0
            progress.update(
                task_id,
                description="Mengunduh",
                total=total if total else None,
                completed=done,
            )
        elif status == "finished":
            progress.update(task_id, description="Menyelesaikan file...")

    def on_postprocess(d: dict[str, Any]) -> None:
        status = d.get("status")
        if status == "started":
            progress.update(task_id, description="Memproses FFmpeg...", total=None)

    try:
        with progress:
            res = download_media(
                url,
                cfg.output_path(),
                preset,
                allow_playlist=allow_playlist,
                configured_cookies=cfg.cookies_file,
                cookies_browser=cfg.cookies_browser,
                save_thumbnail=cfg.save_thumbnail,
                save_subtitles=cfg.save_subtitles,
                on_progress=on_progress,
                on_postprocess=on_postprocess,
            )
    except DependencyError as exc:
        console.print(f"  [error]{g.fail}[/error] {exc}")
        return None
    except DownloadFailedError as exc:
        console.print(f"  [error]{g.fail}[/error] {exc}")
        if exc.hint:
            console.print(f"    [muted]{g.arrow} {exc.hint}[/muted]")
        return None

    elapsed = f"{res.elapsed_seconds:.1f}s"
    if len(res.saved_paths) == 1:
        saved = res.saved_paths[0]
        console.print(f"  [success]{g.ok}[/success] Tersimpan [muted]({elapsed})[/muted] {g.arrow} [text]{saved}[/text]")
    else:
        console.print(
            f"  [success]{g.ok}[/success] Selesai {len(res.saved_paths)} file "
            f"[muted]({elapsed})[/muted] {g.arrow} [text]{cfg.output_path() / res.platform}[/text]"
        )

    if res.warnings:
        for w in res.warnings[:2]:
            console.print(f"    [warning]{g.warn}[/warning] [muted]{w}[/muted]")

    if open_after or cfg.open_folder_after:
        _open_folder(res.saved_paths[0] if res.saved_paths else cfg.output_path() / res.platform)

    return res


def _show_env_check(console: Console, cfg: AppConfig, g: Glyphs) -> None:
    env = check_environment(cfg.output_path(), cfg.cookies_file)
    console.print(Rule("Diagnostik Lingkungan", characters=g.rule, style=MUTED))
    tbl = Table(show_header=False, box=None, padding=(0, 2, 0, 2))
    tbl.add_column(style=MUTED, no_wrap=True)
    tbl.add_column(style="text")

    ff_ok = bool(env["ffmpeg"])
    fp_ok = bool(env["ffprobe"])
    ck = env["cookies"] or (f"browser:{cfg.cookies_browser}" if cfg.cookies_browser != "none" else "")
    free_str = format_bytes(env["free_bytes"])  # type: ignore[arg-type]

    tbl.add_row("Sistem", str(env["os"]))
    tbl.add_row("Python", str(env["python"]))
    tbl.add_row("yt-dlp", f"{env['yt_dlp']}")
    tbl.add_row("rich / questionary", f"{env['rich']}  {g.bullet}  {env['questionary']}")
    tbl.add_row(
        "FFmpeg",
        f"[success]{g.ok}[/success] {env['ffmpeg']}" if ff_ok else f"[error]{g.fail}[/error] Belum terpasang (winget install Gyan.FFmpeg)",
    )
    tbl.add_row(
        "FFprobe",
        f"[success]{g.ok}[/success] {env['ffprobe']}" if fp_ok else f"[warning]{g.warn}[/warning] Belum terbaca di PATH",
    )
    tbl.add_row("Cookies", f"[success]{g.ok}[/success] {ck}" if ck else "[muted]Tidak dipakai (opsional)[/muted]")
    tbl.add_row("Folder Output", f"{env['output_dir']}  [muted](kosong: {free_str})[/muted]")
    tbl.add_row("File Config", str(CONFIG_FILE))

    console.print(tbl)
    console.print()


def _flow_single(console: Console, cfg: AppConfig, g: Glyphs, qstyle: Any) -> None:
    while True:
        raw = questionary.text(
            "Tempel URL video (kosong = kembali):",
            qmark="?",
            style=qstyle,
        ).ask()
        if raw is None or not raw.strip():
            return

        urls = parse_urls_from_text(raw)
        if not urls:
            ok, msg = validate_url(raw)
            console.print(f"  [error]{g.fail}[/error] {msg if not ok else 'Tidak ada URL valid.'}\n")
            continue

        if len(urls) > 1:
            console.print(f"  [info]{g.bullet}[/info] Terdeteksi {len(urls)} URL — masuk mode batch otomatis.\n")
            preset = _prompt_preset(cfg.default_preset, g, qstyle)
            if preset is None:
                return
            _run_batch(console, urls, cfg, preset, g)
            return

        url = urls[0]
        allow_playlist = False
        if is_playlist_url(url):
            pl_pick = questionary.confirm(
                "URL mengandung daftar playlist. Unduh seluruh playlist?",
                default=False,
                qmark="?",
                style=qstyle,
            ).ask()
            if pl_pick is None:
                return
            allow_playlist = bool(pl_pick)

        console.print()
        with console.status("[muted]Mengambil info video...[/muted]", spinner=g.spinner, spinner_style=ACCENT):
            try:
                meta = fetch_info(
                    url,
                    allow_playlist=allow_playlist,
                    configured_cookies=cfg.cookies_file,
                    cookies_browser=cfg.cookies_browser,
                )
            except DownloadFailedError as exc:
                console.print(f"  [error]{g.fail}[/error] {exc}")
                if exc.hint:
                    console.print(f"    [muted]{g.arrow} {exc.hint}[/muted]")
                console.print()
                continue

        _render_meta(console, meta, cfg.output_path(), g)
        preset = _prompt_preset(cfg.default_preset, g, qstyle)
        if preset is None:
            return

        console.print()
        _execute_download(console, url, cfg, preset, g, allow_playlist=allow_playlist)
        console.print(Rule(characters=g.rule, style=MUTED))
        again = questionary.confirm("Unduh link lain?", default=True, qmark="?", style=qstyle).ask()
        if not again:
            return
        console.print()


def _run_batch(
    console: Console,
    urls: list[str],
    cfg: AppConfig,
    preset: FormatPreset,
    g: Glyphs,
    *,
    allow_playlist: bool = False,
) -> tuple[int, int]:
    ok_count = 0
    fail_count = 0
    rows: list[tuple[str, str, str]] = []

    console.print()
    for idx, url in enumerate(urls, start=1):
        plat = detect_platform(url)
        console.print(f"[accent][{idx}/{len(urls)}][/accent] [accent.soft]{plat}[/accent.soft] [muted]{g.bullet}[/muted] {url}")
        res = _execute_download(console, url, cfg, preset, g, allow_playlist=allow_playlist, open_after=False)
        if res is not None:
            ok_count += 1
            rows.append((plat, f"[success]{g.ok} OK[/success]", res.title[:48]))
        else:
            fail_count += 1
            rows.append((plat, f"[error]{g.fail} Gagal[/error]", url[:48]))
        console.print()

    console.print(Rule("Ringkasan Batch", characters=g.rule, style=ACCENT))
    tbl = Table(show_header=True, header_style=f"bold {ACCENT}", box=None, padding=(0, 2, 0, 1))
    tbl.add_column("Platform")
    tbl.add_column("Status")
    tbl.add_column("Item")
    for plat, st, desc in rows:
        tbl.add_row(plat, st, desc)
    console.print(tbl)
    console.print(f"\n  Berhasil: [success]{ok_count}[/success]  {g.bullet}  Gagal: [error]{fail_count}[/error]\n")
    return ok_count, fail_count


def _flow_batch(console: Console, cfg: AppConfig, g: Glyphs, qstyle: Any) -> None:
    mode = questionary.select(
        "Sumber daftar link:",
        choices=[
            questionary.Choice("Tempel banyak URL langsung (pisah spasi/koma)", value="paste"),
            questionary.Choice("Baca dari file teks (.txt)", value="file"),
            questionary.Choice("Kembali", value="back"),
        ],
        pointer=g.pointer,
        style=qstyle,
        qmark="?",
    ).ask()
    if mode in (None, "back"):
        return

    urls: list[str] = []
    if mode == "paste":
        raw = questionary.text("Tempel semua URL:", qmark="?", style=qstyle).ask()
        if not raw:
            return
        urls = parse_urls_from_text(raw)
    else:
        default_file = str(Path.cwd() / "links.txt") if (Path.cwd() / "links.txt").is_file() else ""
        fpath = questionary.text("Path file .txt:", default=default_file, qmark="?", style=qstyle).ask()
        if not fpath:
            return
        p = Path(fpath.strip().strip('"')).expanduser()
        if not p.is_file():
            console.print(f"  [error]{g.fail}[/error] File tidak ditemukan: {p}\n")
            return
        urls = load_urls_from_file(p)

    if not urls:
        console.print(f"  [warning]{g.warn}[/warning] Tidak ada URL valid yang ditemukan.\n")
        return

    console.print(f"  [success]{g.ok}[/success] Ditemukan {len(urls)} URL valid.\n")
    preset = _prompt_preset(cfg.default_preset, g, qstyle)
    if preset is None:
        return
    _run_batch(console, urls, cfg, preset, g)


def _flow_settings(console: Console, cfg: AppConfig, g: Glyphs, qstyle: Any) -> AppConfig:
    while True:
        console.print(Rule("Pengaturan", characters=g.rule, style=MUTED))
        choice = questionary.select(
            "Pilih pengaturan yang ingin diubah:",
            choices=[
                questionary.Choice(f"Folder output      : {cfg.output_dir}", value="output"),
                questionary.Choice(f"Preset default     : {get_preset(cfg.default_preset).short_label}", value="preset"),
                questionary.Choice(f"File cookies.txt   : {cfg.cookies_file or '(auto-detect)'}", value="cookies_file"),
                questionary.Choice(f"Cookies browser    : {cfg.cookies_browser}", value="cookies_browser"),
                questionary.Choice(f"Buka folder selesai: {'Ya' if cfg.open_folder_after else 'Tidak'}", value="open"),
                questionary.Choice(f"Simpan thumbnail   : {'Ya' if cfg.save_thumbnail else 'Tidak'}", value="thumb"),
                questionary.Choice(f"Simpan subtitle    : {'Ya' if cfg.save_subtitles else 'Tidak'}", value="subs"),
                questionary.Choice(f"Mode ASCII (CMD)   : {'Ya' if cfg.ascii_mode else 'Tidak'}", value="ascii"),
                questionary.Choice("Reset ke default", value="reset"),
                questionary.Choice("Kembali", value="back"),
            ],
            pointer=g.pointer,
            style=qstyle,
            qmark="?",
        ).ask()
        if choice in (None, "back"):
            return cfg

        if choice == "output":
            val = questionary.text(
                "Folder output baru (contoh: D:\\Footage\\Downloads):",
                default=cfg.output_dir,
                qmark="?",
                style=qstyle,
            ).ask()
            if val and val.strip():
                candidate = Path(val.strip().strip('"')).expanduser()
                free = get_free_space_bytes(candidate)
                if free is not None and free < 2 * 1024**3:
                    console.print(f"  [warning]{g.warn}[/warning] Ruang kosong pada drive tujuan mepet ({format_bytes(free)}).")
                cfg.output_dir = str(candidate)
                save_config(cfg)
                console.print(f"  [success]{g.ok}[/success] Folder output diperbarui.\n")
        elif choice == "preset":
            p = _prompt_preset(cfg.default_preset, g, qstyle)
            if p:
                cfg.default_preset = p.key
                save_config(cfg)
                console.print(f"  [success]{g.ok}[/success] Preset default: {p.short_label}\n")
        elif choice == "cookies_file":
            val = questionary.text(
                "Path cookies.txt (kosongkan untuk auto-detect):",
                default=cfg.cookies_file,
                qmark="?",
                style=qstyle,
            ).ask()
            if val is not None:
                cleaned = val.strip().strip('"')
                if cleaned and not Path(cleaned).expanduser().is_file():
                    console.print(f"  [warning]{g.warn}[/warning] File belum ditemukan di path tersebut, tetap disimpan.")
                cfg.cookies_file = cleaned
                save_config(cfg)
                console.print(f"  [success]{g.ok}[/success] Konfigurasi cookies diperbarui.\n")
        elif choice == "cookies_browser":
            val = questionary.select(
                "Ambil cookies langsung dari browser:",
                choices=[questionary.Choice(b, value=b) for b in VALID_BROWSERS],
                default=cfg.cookies_browser,
                pointer=g.pointer,
                style=qstyle,
                qmark="?",
            ).ask()
            if val:
                cfg.cookies_browser = str(val)
                save_config(cfg)
                console.print(f"  [success]{g.ok}[/success] Browser cookies: {cfg.cookies_browser}\n")
        elif choice == "open":
            cfg.open_folder_after = not cfg.open_folder_after
            save_config(cfg)
        elif choice == "thumb":
            cfg.save_thumbnail = not cfg.save_thumbnail
            save_config(cfg)
        elif choice == "subs":
            cfg.save_subtitles = not cfg.save_subtitles
            save_config(cfg)
        elif choice == "ascii":
            cfg.ascii_mode = not cfg.ascii_mode
            save_config(cfg)
            g = get_glyphs(cfg.ascii_mode)
        elif choice == "reset":
            confirm = questionary.confirm("Reset semua pengaturan ke nilai awal?", default=False, qmark="?", style=qstyle).ask()
            if confirm:
                cfg = AppConfig(output_dir=str(DEFAULT_OUTPUT_DIR))
                save_config(cfg)
                console.print(f"  [success]{g.ok}[/success] Pengaturan direset.\n")


def run_interactive(cfg: AppConfig, console: Console, g: Glyphs) -> int:
    qstyle = make_prompt_style()
    print_header(console, __version__, _status_summary(cfg, g), g)

    while True:
        action = questionary.select(
            "Pilih tindakan:",
            choices=[
                questionary.Choice("Unduh Video / Audio", value="single"),
                questionary.Choice("Unduh Banyak Link (Batch)", value="batch"),
                questionary.Choice("Cek Lingkungan (FFmpeg, yt-dlp, Cookie)", value="check"),
                questionary.Choice("Pengaturan", value="settings"),
                questionary.Choice("Keluar", value="exit"),
            ],
            pointer=g.pointer,
            style=qstyle,
            qmark="?",
        ).ask()

        if action in (None, "exit"):
            console.print("\n  [muted]Sampai jumpa.[/muted]\n")
            return 0

        console.print()
        if action == "single":
            _flow_single(console, cfg, g, qstyle)
        elif action == "batch":
            _flow_batch(console, cfg, g, qstyle)
        elif action == "check":
            _show_env_check(console, cfg, g)
        elif action == "settings":
            cfg = _flow_settings(console, cfg, g, qstyle)
            g = get_glyphs(cfg.ascii_mode)
            console = make_console(cfg.ascii_mode)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ytdl",
        description="yt-dlp-ae-workflow v2.0.0 — Downloader multi-platform siap After Effects.",
    )
    parser.add_argument("urls", nargs="*", help="Satu atau lebih URL untuk langsung diunduh.")
    parser.add_argument(
        "-f",
        "--preset",
        choices=[p.key for p in PRESETS],
        help="Pilih preset format: ae, best, 1080p, 720p, wav, mp3.",
    )
    parser.add_argument("--audio", action="store_true", help="Shortcut untuk audio MP3 320kbps.")
    parser.add_argument("--wav", action="store_true", help="Shortcut untuk audio WAV 48kHz (AE Ready).")
    parser.add_argument("-o", "--output", help="Override folder output untuk sesi ini.")
    parser.add_argument("-b", "--batch", help="Baca daftar URL dari file teks (.txt).")
    parser.add_argument("--playlist", action="store_true", help="Izinkan mengunduh seluruh isi playlist.")
    parser.add_argument("--cookies", help="Path file cookies.txt.")
    parser.add_argument(
        "--cookies-from-browser",
        choices=[b for b in VALID_BROWSERS if b != "none"],
        help="Ambil cookies langsung dari browser.",
    )
    parser.add_argument("--open", action="store_true", help="Buka folder hasil setelah selesai.")
    parser.add_argument("--ascii", action="store_true", help="Gunakan simbol ASCII (untuk CMD klasik).")
    parser.add_argument("--check", action="store_true", help="Tampilkan diagnostik lingkungan.")
    parser.add_argument("-V", "--version", action="version", version=f"yt-dlp-ae-workflow {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    cfg = load_config()
    if args.output:
        cfg.output_dir = str(Path(args.output).expanduser())
    if args.cookies:
        cfg.cookies_file = str(Path(args.cookies).expanduser())
    if args.cookies_from_browser:
        cfg.cookies_browser = args.cookies_from_browser
    if args.ascii:
        cfg.ascii_mode = True

    g = get_glyphs(cfg.ascii_mode)
    console = make_console(cfg.ascii_mode)

    try:
        if args.check:
            print_header(console, __version__, _status_summary(cfg, g), g)
            _show_env_check(console, cfg, g)
            return 0

        cli_urls: list[str] = []
        if args.urls:
            cli_urls.extend(parse_urls_from_text(" ".join(args.urls)))
        if args.batch:
            batch_path = Path(args.batch).expanduser()
            if not batch_path.is_file():
                console.print(f"[error]{g.fail}[/error] File batch tidak ditemukan: {batch_path}")
                return 1
            cli_urls.extend(load_urls_from_file(batch_path))

        if cli_urls:
            print_header(console, __version__, _status_summary(cfg, g), g)
            preset_key = args.preset
            if args.wav:
                preset_key = "wav"
            elif args.audio:
                preset_key = "mp3"

            if preset_key:
                preset = get_preset(preset_key)
            else:
                preset = _prompt_preset(cfg.default_preset, g, make_prompt_style())
                if preset is None:
                    return 0

            if len(cli_urls) == 1:
                url = cli_urls[0]
                with console.status("[muted]Mengambil info video...[/muted]", spinner=g.spinner, spinner_style=ACCENT):
                    try:
                        meta = fetch_info(
                            url,
                            allow_playlist=args.playlist,
                            configured_cookies=cfg.cookies_file,
                            cookies_browser=cfg.cookies_browser,
                        )
                    except DownloadFailedError as exc:
                        console.print(f"  [error]{g.fail}[/error] {exc}")
                        if exc.hint:
                            console.print(f"    [muted]{g.arrow} {exc.hint}[/muted]")
                        return 1
                _render_meta(console, meta, cfg.output_path(), g)
                res = _execute_download(
                    console,
                    url,
                    cfg,
                    preset,
                    g,
                    allow_playlist=args.playlist,
                    open_after=args.open,
                )
                return 0 if res is not None else 1

            ok_count, fail_count = _run_batch(console, cli_urls, cfg, preset, g, allow_playlist=args.playlist)
            if args.open and ok_count > 0:
                _open_folder(cfg.output_path())
            return 0 if fail_count == 0 else 1

        # Default: interactive Hermes-style TUI
        return run_interactive(cfg, console, g)

    except KeyboardInterrupt:
        console.print("\n  [muted]Dibatalkan oleh pengguna.[/muted]\n")
        return 130
