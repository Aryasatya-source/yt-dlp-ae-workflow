param(
    [string]$OutputDir = "D:\Download\Media",
    [string]$Browser = ""
)

if (-not (Get-Command yt-dlp -ErrorAction SilentlyContinue)) {
    Write-Host "yt-dlp belum terpasang. Jalankan: winget install yt-dlp.yt-dlp" -ForegroundColor Red
    exit 1
}

Write-Host "=== yt-dlp Multi-Platform Helper (Siap Edit AE) ===" -ForegroundColor Cyan
Write-Host "Mendukung YouTube, TikTok, Instagram (video/Reels/Stories), X, Facebook, dll."
Write-Host "Folder tujuan: $OutputDir\<platform>\" -ForegroundColor DarkGray

$url = (Read-Host "`nMasukkan URL video").Trim()
if ([string]::IsNullOrWhiteSpace($url)) {
    Write-Host "URL kosong, dibatalkan." -ForegroundColor Yellow
    exit
}

if ([string]::IsNullOrWhiteSpace($Browser)) {$browserInput = (Read-Host "Pakai cookies browser? (Enter = skip, atau: firefox / chrome / edge)").Trim().ToLower()
    if (-not [string]::IsNullOrWhiteSpace($browserInput)) {
        $Browser =$browserInput
    }
}

$cookieArgs = @()
if (-not [string]::IsNullOrWhiteSpace($Browser)) {
    $cookieArgs = @("--cookies-from-browser", $Browser)
}

$commonArgs = @(
    "-P", $OutputDir,
    "-o", "%(extractor)s/%(title).80s [%(id)s].%(ext)s"
) + $cookieArgs

Write-Host "`nPilih mode download:"
Write-Host "1. Kualitas terbaik H.264 MP4 (siap After Effects)"
Write-Host "2. Resolusi tertinggi asli (1440p / 4K / 8K / VP9 / AV1)"
Write-Host "3. Potong durasi tertentu (H.264 MP4)"
Write-Host "4. Audio saja (MP3)"
Write-Host "5. Lihat daftar format/resolusi (-F)"
$choice = (Read-Host "Pilihan (1-5)").Trim()

switch ($choice) {
    "1" {
        yt-dlp @commonArgs -S "vcodec:h264,res,acodec:m4a" --merge-output-format mp4 $url
    }
    "2" {
        yt-dlp @commonArgs $url
    }
    "3" {
        $start = (Read-Host "Mulai (MM:SS atau HH:MM:SS, misal 01:20)").Trim()
        $end = (Read-Host "Selesai (MM:SS atau HH:MM:SS, misal 01:45)").Trim()
        if ([string]::IsNullOrWhiteSpace($start) -or [string]::IsNullOrWhiteSpace($end)) {
            Write-Host "Waktu mulai/selesai tidak boleh kosong." -ForegroundColor Yellow
            break
        }
        yt-dlp @commonArgs --download-sections "*$start-$end" --force-keyframes-at-cuts -S "vcodec:h264,res,acodec:m4a" --merge-output-format mp4 $url
    }
    "4" {
        yt-dlp @commonArgs -x --audio-format mp3 $url
    }
    "5" {
        yt-dlp @cookieArgs -F $url
    }
    default {
        Write-Host "Pilihan tidak valid." -ForegroundColor Red
    }
}