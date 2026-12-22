# Changelog

Semua perubahan penting pada proyek **yt-dlp-ae-workflow** dicatat di sini.

## [2.0.0] - 2026-12-22

### Added
- **CLI/TUI Python bergaya minimalis ala Hermes** (`rich` + `questionary`) dengan warna aksen amber/emas, garis pemisah rapi, spinner metadata, dan progress bar satu baris tanpa spam log mentah `yt-dlp`.
- **Dukungan instalasi lewat `pip` / `pipx`** melalui `pyproject.toml` dengan dua perintah global: `ytdl` dan `ytdl-ae`.
- **Preset khusus After Effects (`ae`)** yang memprioritaskan video H.264 (`avc1`/`h264`) dan audio AAC (`m4a`) dalam kontainer MP4 agar aman diimpor ke After Effects, serta opsi audio **WAV 48kHz** untuk sinkronisasi beat.
- **Proteksi anti-`bytevc2` otomatis** untuk unduhan TikTok agar file tidak gagal diputar atau error saat masuk timeline.
- **Mode Batch** (tempel banyak link sekaligus atau baca dari file `.txt`) dengan ringkasan tabel hasil akhir.
- **Konfigurasi persisten** di `~/.ytdl-ae/config.json` (folder output, preset default, `cookies.txt`, browser cookies, buka folder otomatis, mode ASCII untuk CMD lawas).
- **Diagnostik lingkungan (`ytdl --check`)** untuk memeriksa Python, `yt-dlp`, FFmpeg, FFprobe, `cookies.txt`, dan sisa ruang disk tujuan.
- **Unit test suite** (`tests/test_core.py`) berbasis `unittest` bawaan Python.

### Changed
- `yt-dl.ps1` diselaraskan ke struktur folder per platform v2.0.0 (`YouTube`, `TikTok`, `Instagram`, `Other`) sebagai alternatif ringan tanpa Python di Windows.
- `README.md` diperbarui penuh dengan panduan instalasi `pipx`/`pip`, mode CLI cepat, batch, dan troubleshooting.
