$ErrorActionPreference = "Stop"

docker compose --profile tunnel up -d cloudflared
Write-Host "Cloudflare quick tunnel logs:"
docker logs -f ai-cloudflared
