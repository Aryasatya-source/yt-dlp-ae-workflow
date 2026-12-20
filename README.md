# yt-dlp & FFmpeg Workflow for After Effects

Kumpulan perintah dan skrip PowerShell sederhana untuk mengunduh video YouTube kualitas tinggi menggunakan `yt-dlp` dan `FFmpeg` di Windows, termasuk preset siap edit di Adobe After Effects (H.264 + AAC).

## Prasyarat & Instalasi (Windows)

Buka **Windows PowerShell**, lalu jalankan:

```powershell
winget install yt-dlp.yt-dlp
winget install Gyan.FFmpeg
```

Tutup dan buka ulang PowerShell, lalu verifikasi:

```powershell
yt-dlp --version
ffmpeg -version
```

*(Opsional)* Jika muncul error tantangan ekstraksi JavaScript dari YouTube, pasang Deno:

```powershell
winget install DenoLand.Deno
```

## Cara Pakai Cepat (Command Line)

Ganti `LINK_YOUTUBE` dengan URL video asli. Parameter `-P` mengarahkan hasil unduhan ke folder tujuan (otomatis dibuat jika belum ada).

* **1080p siap edit di After Effects (MP4 H.264 + AAC):**
  ```powershell
  yt-dlp -P "D:\Download\YouTube" -S "vcodec:h264,res,acodec:m4a" --merge-output-format mp4 "LINK_YOUTUBE"
  ```
* **Resolusi tertinggi asli (1440p / 4K / 8K, biasanya VP9/AV1):**
  ```powershell
  yt-dlp -P "D:\Download\YouTube" "LINK_YOUTUBE"
  ```
* **Potong durasi tertentu (contoh menit `01:20`–`01:45`):**
  ```powershell
  yt-dlp -P "D:\Download\YouTube" --download-sections "*01:20-01:45" --force-keyframes-at-cuts -S "vcodec:h264,res,acodec:m4a" --merge-output-format mp4 "LINK_YOUTUBE"
  ```
* **Audio saja (MP3):**
  ```powershell
  yt-dlp -P "D:\Download\YouTube" -x --audio-format mp3 "LINK_YOUTUBE"
  ```
* **Lihat daftar resolusi & codec yang tersedia:**
  ```powershell
  yt-dlp -F "LINK_YOUTUBE"
  ```

## Convert Video 4K (VP9/AV1) ke H.264 untuk After Effects

```powershell
ffmpeg -i "D:\Download\YouTube\nama_file.mkv" -c:v libx264 -crf 18 -preset fast -pix_fmt yuv420p -c:a aac "D:\Download\YouTube\siap_edit.mp4"
```

## Cara Pakai Skrip Interaktif (`yt-dl.ps1`)

Agar tidak perlu mengetik perintah panjang setiap kali download:

```powershell
powershell -ExecutionPolicy Bypass -File .\yt-dl.ps1
```

Untuk mengganti folder penyimpanan default (`D:\Download\YouTube`):

```powershell
powershell -ExecutionPolicy Bypass -File .\yt-dl.ps1 -OutputDir "D:\Folder\Lain"
```

## Pemeliharaan & Troubleshooting

* **Gagal download setelah YouTube memperbarui sistem:**
  ```powershell
  winget upgrade yt-dlp.yt-dlp
  ```
* **Video meminta verifikasi login / terbatas umur:** tambahkan `--cookies-from-browser firefox` (atau `chrome` / `edge`). Jangan pernah mengunggah file cookies ke repository publik.

## Catatan

Gunakan alat ini secara bijak untuk keperluan pribadi dan hormati hak cipta serta ketentuan layanan platform terkait.