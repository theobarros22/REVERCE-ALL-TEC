# Copyright (c) 2026 THEO BARROS. Licenca MIT: ../LICENSE.
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\filme\ambiente.ps1"
$master = Join-Path $env:TEMP 'reverce-master.mp4'
$video = Join-Path $PSScriptRoot 'video'
New-Item -ItemType Directory -Force -Path $video | Out-Null
Push-Location "$PSScriptRoot\filme"
try {
    & npx.cmd --yes hyperframes@0.10.46 render --quality high --fps 30 --workers 1 --low-memory-mode --frames-cache-dir L:\temp\reverce-frames --output $master
    if ($LASTEXITCODE -ne 0) { throw 'Falha na renderizacao.' }
    $poster = Join-Path $video 'poster.png'
    & ffmpeg -y -hide_banner -loglevel error -ss 2 -i $master -frames:v 1 $poster
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao extrair o poster.' }
    & ffmpeg -y -hide_banner -loglevel error -i $master -loop 1 -i $poster -filter_complex "[0:v][1:v]overlay=enable='lt(t,0.02)':shortest=1[v]" -map '[v]' -map 0:a:0 -t 24 -r 30 -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -c:a copy -movflags +faststart (Join-Path $video 'reverce-cinema-1080p.mp4')
    if ($LASTEXITCODE -ne 0) { throw 'Falha no acabamento do MP4.' }
} finally {
    Pop-Location
}
