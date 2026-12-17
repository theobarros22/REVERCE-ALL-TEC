$env:npm_config_cache = 'L:\temp\npm-cache'
$env:TEMP = 'L:\temp\reverce-cinema'
$env:TMP = $env:TEMP
$env:HYPERFRAMES_CACHE_DIR = 'L:\temp\hyperframes-cache'
$env:HYPERFRAMES_BROWSER_PATH = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
$env:HYPERFRAMES_FFMPEG_PATH = (Get-Command ffmpeg -ErrorAction Stop).Source
$env:HYPERFRAMES_FFPROBE_PATH = (Get-Command ffprobe -ErrorAction Stop).Source
$env:HYPERFRAMES_PYTHON = 'L:\temp\reverce-media-venv\Scripts\python.exe'
New-Item -ItemType Directory -Force -Path $env:TEMP, $env:npm_config_cache, $env:HYPERFRAMES_CACHE_DIR | Out-Null
