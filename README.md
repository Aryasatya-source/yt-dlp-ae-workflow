# yt-dlp-ae-workflow v2.0.1

Downloader video dan audio multi-platform (**YouTube, TikTok, Instagram**) yang dirancang khusus untuk alur kerja editing **Adobe After Effects** — kini hadir dengan antarmuka terminal minimalis ala Hermes lengkap dengan **logo ASCII sayap-play emas**, dapat dipasang global lewat `pip` / `pipx`, sekaligus tetap menyertakan `yt-dl.ps1` sebagai alternatif ringan tanpa Python.

## Fitur Utama

- **Tampilan CLI/TUI Minimalis:** Dibangun dengan `rich` dan `questionary` menggunakan palet amber/emas kalem, logo ASCII sayap-play (otomatis tersembunyi di terminal sempit < 57 kolom), garis pemisah rapi, *spinner* metadata, dan *progress bar* satu baris (tanpa spam log mentah `yt-dlp`).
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
1. Pasang `pipx` lalu daftarkan folder script-nya ke `PATH`:
   ```powershell
   pip install --user pipx
   python -m pipx ensurepath
   ```
2. **Tutup lalu buka ulang terminal**, kemudian pasang `yt-dlp-ae-workflow`:
   ```powershell
   python -m pipx install git+https://github.com/Aryasatya-source/yt-dlp-ae-workflow.git
   ```
3. Jika muncul peringatan `.local\bin` (atau folder bin `pipx`) belum ada di `PATH`, tutup lalu buka ulang terminal sekali lagi. Setelah itu, `ytdl` bisa dipanggil dari folder mana pun.

> **Tips pengguna Windows (Drive C: terbatas):** Sebelum menjalankan langkah `ensurepath` & `install`, kamu bisa memindahkan folder instalasi `pipx` ke drive lain (misal `D:\`) dengan:
> ```cmd
> setx PIPX_HOME "D:\pipx"
> setx PIPX_BIN_DIR "D:\pipx\bin"
> setx PIP_CACHE_DIR "D:\pip-cache"
> ```
> Tutup dan buka ulang terminal, lanjutkan dengan `python -m pipx ensurepath`, restart terminal, lalu jalankan perintah install di atas.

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

## Update ke Versi Terbaru

### 1. Pengguna `pipx` (instalasi dari GitHub)
Karena paket ini dipasang dari URL GitHub (belum melalui PyPI), perintah `pipx upgrade yt-dlp-ae-workflow` **tidak** akan mengecek atau menarik commit terbaru. Gunakan `--force` lengkap dengan URL GitHub-nya:
```powershell
python -m pipx install --force git+https://github.com/Aryasatya-source/yt-dlp-ae-workflow.git
```
> **Penting:** Jangan jalankan `pipx install --force yt-dlp-ae-workflow` tanpa URL `git+https://...` karena akan mencari paket di PyPI dan gagal.
> Pengaturan pribadimu di `~/.ytdl-ae/config.json` (folder output, preset default, cookies) tetap aman dan tidak terhapus.

### 2. Pengguna `pip install -e .` (clone lokal)
Masuk ke folder repo lalu tarik perubahan terbaru:
```powershell
cd path\to\yt-dlp-ae-workflow
git pull
```
*(Jalankan `pip install -e .` ulang hanya jika ada dependency baru yang ditambahkan di `pyproject.toml`.)*

### 3. Pengguna `yt-dl.ps1` (tanpa Python)
Unduh dan timpa file `yt-dl.ps1` dengan versi terbaru dari GitHub (atau jalankan `git pull` jika memakai clone lokal).

### 4. Update `yt-dlp` Saja (Saat YouTube/TikTok/Instagram Error)
Kamu tidak perlu menunggu rilis baru dari repo ini jika error berasal dari perubahan sistem platform:
```powershell
# Untuk instalasi via pipx
python -m pipx runpip yt-dlp-ae-workflow install -U yt-dlp

# Untuk instalasi pip biasa / PowerShell (yt-dl.ps1)
python -m pip install -U yt-dlp
```

---

## Cara Penggunaan

### 1. Mode Interaktif (Hermes-style TUI)
Cukup ketik perintah tanpa argumen (bisa dari folder mana saja):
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

- **`'pipx' is not recognized` atau `'ytdl' is not recognized`:** Gunakan awalan `python -m pipx ...`, jalankan `python -m pipx ensurepath`, lalu **tutup dan buka ulang terminal**.
- **`pipx upgrade` bilang `unchanged ... because it is installed from the local source`:** Instalasi dari URL GitHub perlu diperbarui memakai `python -m pipx install --force git+https://github.com/Aryasatya-source/yt-dlp-ae-workflow.git`.
- **Simbol garis/ikon terlihat kotak di CMD klasik:** Jalankan di **Windows Terminal**, atau gunakan flag `ytdl --ascii` (bisa juga diaktifkan permanen di menu **Pengaturan → Mode ASCII**).
- **Instagram/YouTube gagal ("login required" / bot check):** Perbarui `yt-dlp` (`python -m pipx runpip yt-dlp-ae-workflow install -U yt-dlp` untuk pengguna `pipx`, atau `python -m pip install -U yt-dlp`), lalu gunakan `cookies.txt` atau `--cookies-from-browser`.
- **Error `FFmpeg belum terpasang`:** Jalankan `winget install Gyan.FFmpeg` lalu buka ulang terminal.

---

## Menjalankan Unit Test

```powershell
python -m unittest discover -s tests -v
```

## Lisensi

[MIT](LICENSE) © 2026 M. Arya Satya