$ErrorActionPreference = "Stop"

$net = docker network ls --format "{{.Name}}" | Select-String -Pattern "^ai-voice-net$"
if (-not $net) { docker network create ai-voice-net | Out-Host }

docker network connect ai-voice-net vieneu-tts 2>$null
Write-Host "Connected vieneu-tts to ai-voice-net. Backend should call http://vieneu-tts:23333/v1"
