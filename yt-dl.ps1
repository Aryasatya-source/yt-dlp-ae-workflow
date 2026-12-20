param(
    [string]$OutputDir = "D:\Download\YouTube"
)

Write-Host "=== yt-dlp Helper (Siap Edit AE) ===" -ForegroundColor Cyan
$url = Read-Host "Masukkan URL YouTube"
if ([string]::IsNullOrWhiteSpace($url)) {
    Write-Host "URL kosong, dibatalkan." -ForegroundColor Yellow
    exit
}

Write-Host "`nPilih mode download:"
Write-Host "1. 1080p MP4 (H.264 + AAC, siap After Effects)"
Write-Host "2. Resolusi tertinggi asli (1440p / 4K / 8K)"
Write-Host "3. Potong durasi tertentu (1080p MP4)"
Write-Host "4. Audio saja (MP3)"
Write-Host "5. Lihat daftar format/resolusi (-F)"
$choice = Read-Host "Pilihan (1-5)"

switch ($choice) {
    "1" {
        yt-dlp -P $OutputDir -S "vcodec:h264,res,acodec:m4a" --merge-output-format mp4 $url
    }
    "2" {
        yt-dlp -P $OutputDir $url
    }
    "3" {
        $start = Read-Host "Mulai (MM:SS atau HH:MM:SS, misal 01:20)"
        $end = Read-Host "Selesai (MM:SS atau HH:MM:SS, misal 01:45)"
        yt-dlp -P $OutputDir --download-sections "*$start-$end" --force-keyframes-at-cuts -S "vcodec:h264,res,acodec:m4a" --merge-output-format mp4 $url
    }
    "4" {
        yt-dlp -P $OutputDir -x --audio-format mp3 $url
    }
    "5" {
        yt-dlp -F $url
    }
    default {
        Write-Host "Pilihan tidak valid." -ForegroundColor Red
    }
}