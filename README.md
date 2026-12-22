# yt-dlp-ae-workflow v2.0.0

Downloader video dan audio multi-platform (**YouTube, TikTok, Instagram**) yang dirancang khusus untuk alur kerja editing **Adobe After Effects** — kini hadir dalam **versi 2.0.0** dengan antarmuka terminal minimalis ala Hermes, dapat dipasang global lewat `pip` / `pipx`, sekaligus tetap menyertakan `yt-dl.ps1` sebagai alternatif ringan tanpa Python.

## Fitur Utama v2.0.0

- **Tampilan CLI/TUI Minimalis:** Dibangun dengan `rich` dan `questionary` menggunakan palet amber/emas kalem, garis pemisah rapi, *spinner* metadata, dan *progress bar* satu baris (tanpa spam log mentah `yt-dlp`).
- **Siap Pasang Global (`pipx` / `pip`):** Cukup ketik `ytdl` atau `ytdl-ae` dari folder mana pun di terminal.
- **Preset Ramah After Effects (`ae`):** Memprioritaskan codec **H.264 + AAC (MP4)** agar mudah diimpor tanpa lag atau error codec, serta opsi audio **WAV 48kHz** untuk *beat sync*.
- **Anti-`bytevc2` TikTok:** Filter format otomatis menghindari codec `bytevc2`/`bvc2` milik TikTok yang sering gagal diputar di software editing.
- **Folder Otomatis per Platform:** Semua hasil unduhan otomatis dirapikan ke `<OutputDir>/YouTube`, `TikTok`, `Instagram`, atau `Other`.
- **Mode Batch & Pengaturan Persisten:** Tempel banyak link sekaligus (atau baca dari file `.txt`), serta simpan preferensi folder output (misal ke drive `D:\`) di `~/.ytdl-ae/config.json`.
- **Diagnostik Sistem (`ytdl --check`):** Cek versi Python, `yt-dlp`, FFmpeg, FFprobe, `cookies.txt`, dan sisa ruang kosong pada drive output.

---

## Prasyarat

1. **Python 3.10+** (untuk CLI/TUI `ytdl`).
2. **FFmpeg** (wajib untuk menggabungkan video + audio resolusi tinggi dan ekspor WAV/MP3):
   ```powershell
   winget install Gyan.FFmpeg
   ```
   Setelah instalasi selesai, tutup lalu buka ulang terminal.

---

## Instalasi

### Opsi 1 — Pasang Langsung dari GitHub (Direkomendasikan via `pipx`)
```powershell
pip install --user pipx
pipx install git+https://github.com/Aryasatya-source/yt-dlp-ae-workflow.git
```

### Opsi 2 — Instalasi Lokal / Pengembangan (`pip install -e .`)
```powershell
git clone https://github.com/Aryasatya-source/yt-dlp-ae-workflow.git
cd yt-dlp-ae-workflow
pip install -e .
```
Dengan flag `-e`, setiap perubahan kode di repo langsung aktif pada perintah `ytdl` tanpa perlu install ulang.

### Opsi 3 — Tanpa Python (`yt-dl.ps1`)
Jika hanya ingin menjalankan skrip PowerShell langsung (dengan `yt-dlp` dan FFmpeg sudah terpasang):
```powershell
.\yt-dl.ps1
```

---

## Cara Penggunaan

### 1. Mode Interaktif (Hermes-style TUI)
Cukup ketik perintah tanpa argumen:
```powershell
ytdl
```
*(Alias alternatif: `ytdl-ae`)*

### 2. Mode CLI Cepat (Satu Baris)
```powershell
# Pilih format secara interaktif untuk link tertentu
ytdl "https://www.tiktok.com/@username/video/1234567890"

# Langsung unduh preset AE Ready (H.264/AAC MP4)
ytdl "https://youtu.be/xxxx" -f ae

# Langsung unduh audio WAV 48kHz atau MP3 320kbps
ytdl "https://youtu.be/xxxx" --wav
ytdl "https://youtu.be/xxxx" --audio

# Override folder output (misal ke drive D:) dan buka folder setelah selesai
ytdl "https://www.instagram.com/reel/xxxx/" -f 1080p -o "D:\Footage\Downloads" --open

# Unduh banyak link dari file teks
ytdl --batch links.txt -f ae

# Cek FFmpeg, versi yt-dlp, cookies, dan sisa ruang disk
ytdl --check
```

---

## Daftar Preset Format

| Key | Deskripsi | Keterangan |
| --- | --- | --- |
| `ae` | AE Ready (MP4 H.264 / AAC terbaik) | Paling aman untuk After Effects 2022+ |
| `best` | Kualitas Tertinggi (MP4) | Resolusi & FPS maksimal (hindari `bytevc2`) |
| `1080p` | Full HD 1080p (MP4) | Seimbang antara kualitas dan ukuran file |
| `720p` | HD 720p (MP4) | Ringan untuk referensi cepat |
| `wav` | Audio Saja (WAV 48kHz) | Sample rate standar video / After Effects |
| `mp3` | Audio Saja (MP3 320kbps) | Kompak untuk arsip & preview |

---

## Pengaturan & Cookies (Instagram / Age-Restricted)

- Lokasi konfigurasi: `~/.ytdl-ae/config.json` (dapat diubah langsung dari menu **Pengaturan** di dalam `ytdl`).
- Deteksi `cookies.txt` otomatis memeriksa urutan berikut:
  1. Path yang disetel pada menu Pengaturan atau flag `--cookies`
  2. `./cookies.txt` di folder aktif
  3. `~/.ytdl-ae/cookies.txt`
- Atau aktifkan opsi **Cookies browser** (`chrome`, `edge`, `firefox`, `brave`, dll.) lewat menu Pengaturan atau `--cookies-from-browser`.

> Jangan pernah mengunggah `cookies.txt` ke GitHub (sudah otomatis diabaikan lewat `.gitignore`).

---

## Struktur Proyek

```text
yt-dlp-ae-workflow/
├── pyproject.toml
├── yt-dl.ps1
├── links.example.txt
├── CHANGELOG.md
├── LICENSE
├── .gitignore
├── src/
│   └── ytdl_ae/
│       ├── __init__.py
│       ├── __main__.py
│       ├── config.py
│       ├── core.py
│       ├── downloader.py
│       ├── theme.py
│       └── app.py
└── tests/
    └── test_core.py
```

---

## Troubleshooting Cepat

- **Simbol garis/ikon terlihat kotak di CMD klasik:** Jalankan di **Windows Terminal**, atau gunakan flag `ytdl --ascii` (bisa juga diaktifkan permanen di menu **Pengaturan → Mode ASCII**).
- **Instagram/YouTube gagal ("login required" / bot check):** Perbarui `yt-dlp` (`pip install -U yt-dlp`) lalu gunakan `cookies.txt` atau `--cookies-from-browser`.
- **Error `FFmpeg belum terpasang`:** Jalankan `winget install Gyan.FFmpeg` lalu buka ulang terminal.

---

## Menjalankan Unit Test

```powershell
python -m unittest discover -s tests -v
```

## Lisensi

[MIT](LICENSE) © 2026 M. Arya Satya
