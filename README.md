# yt-dlp & FFmpeg Multi-Platform Workflow for After Effects

Kumpulan perintah dan skrip PowerShell untuk mengunduh video dari **YouTube, TikTok, Instagram, X (Twitter), Facebook, Reddit, Vimeo, SoundCloud**, dan ratusan situs lain menggunakan `yt-dlp` dan `FFmpeg` di Windows. Dilengkapi pengelompokan folder otomatis per platform dan preset H.264 + AAC siap edit di Adobe After Effects.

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

## Struktur Folder Otomatis

Secara default hasil unduhan disimpan di `D:\Download\Media\` dan otomatis dikelompokkan berdasarkan platform asal menggunakan template `%(extractor)s/%(title).80s [%(id)s].%(ext)s`:

```text
D:\Download\Media\
├── youtube\
├── tiktok\
└── instagram\
```

Potongan `.80s` membatasi panjang judul maksimal 80 karakter agar caption panjang dari TikTok/Instagram tidak memicu error nama file di Windows.

## Dukungan Platform & Catatan

* **YouTube:** Mendukung hingga 4K/8K. Untuk edit langsung di After Effects, preset H.264 memprioritaskan kualitas terbaik H.264 (umumnya mentok di 1080p pada YouTube).
* **TikTok:** Video publik langsung bisa diunduh dan umumnya mengambil stream bersih tanpa watermark jika tersedia.
* **Instagram (Reels, video post, Stories):** Konten publik sering berjalan langsung, tetapi jika muncul error *login required* atau ingin mengunduh Stories/akun privat yang diikuti, gunakan cookies browser. *(Tidak mendukung postingan foto atau carousel gambar.)*
* **X (Twitter), Facebook, Reddit, Vimeo, SoundCloud:** Lancar untuk tautan publik; gunakan cookies browser bila video dibatasi umur atau login.

## Cara Pakai Skrip Interaktif (`yt-dl.ps1`)

```powershell
powershell -ExecutionPolicy Bypass -File .\yt-dl.ps1
```

Contoh dengan folder tujuan khusus dan cookies Firefox langsung:

```powershell
powershell -ExecutionPolicy Bypass -File .\yt-dl.ps1 -OutputDir "D:\BahanEdit" -Browser firefox
```

## Cara Pakai Cepat (Command Line)

Ganti `LINK_VIDEO` dengan URL asli.

* **Kualitas terbaik H.264 MP4 (siap After Effects):**
  ```powershell
  yt-dlp -P "D:\Download\Media" -o "%(extractor)s/%(title).80s [%(id)s].%(ext)s" -S "vcodec:h264,res,acodec:m4a" --merge-output-format mp4 "LINK_VIDEO"
  ```
* **Resolusi tertinggi asli (1440p / 4K / 8K, VP9/AV1/HEVC):**
  ```powershell
  yt-dlp -P "D:\Download\Media" -o "%(extractor)s/%(title).80s [%(id)s].%(ext)s" "LINK_VIDEO"
  ```
* **Potong durasi tertentu (contoh `01:20`–`01:45`):**
  ```powershell
  yt-dlp -P "D:\Download\Media" -o "%(extractor)s/%(title).80s [%(id)s].%(ext)s" --download-sections "*01:20-01:45" --force-keyframes-at-cuts -S "vcodec:h264,res,acodec:m4a" --merge-output-format mp4 "LINK_VIDEO"
  ```
* **Audio saja (MP3):**
  ```powershell
  yt-dlp -P "D:\Download\Media" -o "%(extractor)s/%(title).80s [%(id)s].%(ext)s" -x --audio-format mp3 "LINK_VIDEO"
  ```
* **Dengan cookies browser (untuk Instagram / X / video terbatas login):**
  ```powershell
  yt-dlp --cookies-from-browser firefox -P "D:\Download\Media" -o "%(extractor)s/%(title).80s [%(id)s].%(ext)s" -S "vcodec:h264,res,acodec:m4a" --merge-output-format mp4 "LINK_VIDEO"
  ```
* **Lihat daftar format & resolusi yang tersedia:**
  ```powershell
  yt-dlp -F "LINK_VIDEO"
  ```

## Convert Video 4K (VP9/AV1) ke H.264 untuk After Effects

```powershell
ffmpeg -i "D:\Download\Media\youtube\nama_file.mkv" -c:v libx264 -crf 18 -preset fast -pix_fmt yuv420p -c:a aac "D:\Download\Media\youtube\siap_edit.mp4"
```

## Pemeliharaan & Troubleshooting

* **Gagal download setelah platform memperbarui sistem:**
  ```powershell
  winget upgrade yt-dlp.yt-dlp
  ```
* **Kendala cookies browser di Windows:** `firefox` umumnya paling stabil. Jika memakai `chrome` atau `edge`, tutup dulu browser tersebut saat perintah berjalan agar database cookies tidak terkunci. Jangan pernah mengunggah file cookies ke repository publik.

## Catatan

Gunakan alat ini secara bijak untuk keperluan pribadi dan hormati hak cipta serta ketentuan layanan masing-masing platform.