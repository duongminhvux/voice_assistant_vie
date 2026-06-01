$ErrorActionPreference = "Stop"

if (-not (Test-Path ".env")) {
  Copy-Item ".env.example" ".env"
  Write-Host "Created .env from .env.example"
}

$net = docker network ls --format "{{.Name}}" | Select-String -Pattern "^ai-voice-net$"
if (-not $net) {
  docker network create ai-voice-net | Out-Host
}

$vie = docker ps --format "{{.Names}}" | Select-String -Pattern "^vieneu-tts$"
if ($vie) {
  Write-Host "Connecting existing vieneu-tts container to ai-voice-net..."
  docker network connect ai-voice-net vieneu-tts 2>$null
}
else {
  Write-Host "VieNeu container named 'vieneu-tts' is not running. Backend TTS will work after you start/connect it."
}

docker compose up -d --build
Write-Host "Open: http://localhost:8080"
Write-Host "Backend health: http://localhost:8080/api/health"
