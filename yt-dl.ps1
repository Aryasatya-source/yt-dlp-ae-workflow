<#
.SYNOPSIS
    yt-dl.ps1 — Alternatif ringan (tanpa Python) untuk yt-dlp-ae-workflow v2.0.0.
    Mendukung YouTube, TikTok, dan Instagram dengan pengelompokan folder otomatis per platform.
.EXAMPLE
    .\yt-dl.ps1
    .\yt-dl.ps1 -Url "https://www.tiktok.com/@user/video/123" -Mode ae
    .\yt-dl.ps1 -Url "https://youtu.be/xxxx" -Mode wav -OutputDir "D:\Footage\Downloads"
#>
param(
    [string]$Url = "",
    [ValidateSet("", "ae", "best", "1080p", "720p", "wav", "mp3")]
    [string]$Mode = "",
    [string]$OutputDir = "$HOME\Downloads\ytdl-ae",
    [string]$CookiesFile = ""
)

$ErrorActionPreference = "Stop"

function Write-Rule {
    Write-Host ("-" * 60) -ForegroundColor DarkYellow
}

function Get-PlatformFolder {
    param([string]$InputUrl)
    try {
        $hostName = ([System.Uri]$InputUrl).Host.ToLower()
    } catch {
        return "Other"
    }
    if ($hostName -eq "youtu.be" -or $hostName -like "*youtube.com" -or $hostName -like "*youtube-nocookie.com") {
        return "YouTube"
    }
    if ($hostName -like "*tiktok.com") {
        return "TikTok"
    }
    if ($hostName -like "*instagram.com" -or $hostName -eq "instagr.am") {
        return "Instagram"
    }
    return "Other"
}

if (-not (Get-Command yt-dlp -ErrorAction SilentlyContinue)) {
    Write-Host "[ERR] yt-dlp tidak ditemukan. Pasang dengan: winget install yt-dlp.yt-dlp" -ForegroundColor Red
    exit 1
}

$hasFfmpeg = [bool](Get-Command ffmpeg -ErrorAction SilentlyContinue)
$cookiePath = ""
if ($CookiesFile -and (Test-Path $CookiesFile)) {
    $cookiePath = $CookiesFile
} elseif (Test-Path ".\cookies.txt") {
    $cookiePath = (Resolve-Path ".\cookies.txt").Path
} elseif (Test-Path "$HOME\.ytdl-ae\cookies.txt") {
    $cookiePath = "$HOME\.ytdl-ae\cookies.txt"
}

Write-Rule
Write-Host "  yt-dl.ps1 v2.0.0  |  YouTube / TikTok / Instagram" -ForegroundColor Yellow
Write-Host ("  Output: {0}  |  FFmpeg: {1}" -f $OutputDir, ($(if ($hasFfmpeg) { "OK" } else { "BELUM ADA" }))) -ForegroundColor DarkGray
Write-Rule

if (-not $Url) {
    $Url = Read-Host "? Tempel URL video"
}
$Url = $Url.Trim().Trim('"').Trim("'")
if (-not $Url) {
    Write-Host "[!] URL kosong. Keluar." -ForegroundColor Yellow
    exit 0
}

if (-not $Mode) {
    Write-Host ""
    Write-Host "  [1] AE Ready (MP4 H.264 / AAC terbaik)" -ForegroundColor White
    Write-Host "  [2] Kualitas Tertinggi (MP4)" -ForegroundColor White
    Write-Host "  [3] Full HD 1080p (MP4)" -ForegroundColor White
    Write-Host "  [4] HD 720p (MP4)" -ForegroundColor White
    Write-Host "  [5] Audio Saja (WAV 48kHz - AE Ready)" -ForegroundColor White
    Write-Host "  [6] Audio Saja (MP3 320kbps)" -ForegroundColor White
    $pick = Read-Host "? Pilih format [1-6, default 1]"
    switch ($pick) {
        "2" { $Mode = "best" }
        "3" { $Mode = "1080p" }
        "4" { $Mode = "720p" }
        "5" { $Mode = "wav" }
        "6" { $Mode = "mp3" }
        default { $Mode = "ae" }
    }
}

$platform = Get-PlatformFolder -InputUrl $Url
$targetDir = Join-Path $OutputDir $platform
if (-not (Test-Path $targetDir)) {
    New-Item -ItemType Directory -Path $targetDir -Force | Out-Null
}

$outTemplate = Join-Path $targetDir "%(title).100B [%(id)s].%(ext)s"
$argsList = @(
    "--windows-filenames",
    "--no-playlist",
    "-o", $outTemplate
)

if ($cookiePath) {
    $argsList += @("--cookies", $cookiePath)
}

switch ($Mode) {
    "ae" {
        $argsList += @(
            "-f", "bv*[vcodec^=avc1]+ba[acodec^=mp4a]/bv*[vcodec^=h264]+ba[acodec^=mp4a]/bv*[vcodec^=h264]+ba/bv*[ext=mp4][vcodec!*=bytevc2][vcodec!*=bvc2]+ba[ext=m4a]/b[ext=mp4][vcodec!*=bytevc2][vcodec!*=bvc2]/b",
            "-S", "res,fps,vcodec:h264,acodec:aac",
            "--merge-output-format", "mp4"
        )
    }
    "best" {
        $argsList += @(
            "-f", "bv*[vcodec!*=bytevc2][vcodec!*=bvc2]+ba/b[vcodec!*=bytevc2][vcodec!*=bvc2]/b",
            "-S", "res,fps,hdr:12,vcodec:h264,ext:mp4:m4a",
            "--merge-output-format", "mp4"
        )
    }
    "1080p" {
        $argsList += @(
            "-f", "bv*[height<=1080][vcodec!*=bytevc2][vcodec!*=bvc2]+ba/b[height<=1080][vcodec!*=bytevc2][vcodec!*=bvc2]/b",
            "-S", "res:1080,fps,vcodec:h264,ext:mp4:m4a",
            "--merge-output-format", "mp4"
        )
    }
    "720p" {
        $argsList += @(
            "-f", "bv*[height<=720][vcodec!*=bytevc2][vcodec!*=bvc2]+ba/b[height<=720][vcodec!*=bytevc2][vcodec!*=bvc2]/b",
            "-S", "res:720,fps,vcodec:h264,ext:mp4:m4a",
            "--merge-output-format", "mp4"
        )
    }
    "wav" {
        $argsList += @("-x", "--audio-format", "wav", "--postprocessor-args", "ffmpeg:-ar 48000")
    }
    "mp3" {
        $argsList += @("-x", "--audio-format", "mp3", "--audio-quality", "320K")
    }
}

$argsList += $Url
Write-Host ""
Write-Host ("  -> Platform: {0}  |  Folder: {1}" -f $platform, $targetDir) -ForegroundColor DarkGray
& yt-dlp @argsList
