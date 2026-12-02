$ErrorActionPreference = "Stop"

Write-Host "Resetting the Docker demo state..."
docker compose down -v --remove-orphans
docker compose up --build -d

Write-Host "`nWaiting for MarketMind AI..."
$ready = $false
for ($attempt = 1; $attempt -le 30; $attempt++) {
    try {
        $health = Invoke-RestMethod -Uri "http://localhost:8000/health" -TimeoutSec 2
        if ($health.ok) {
            $ready = $true
            break
        }
    } catch {
        Start-Sleep -Seconds 2
    }
}

docker compose ps

if (-not $ready) {
    Write-Host "`nThe app did not become healthy. Inspect logs with:" -ForegroundColor Red
    Write-Host "docker compose logs --tail=100 app"
    exit 1
}

Write-Host "`nDemo app is ready: http://localhost:8000" -ForegroundColor Green
Write-Host "API documentation: http://localhost:8000/docs"
Write-Host "Metrics: http://localhost:8000/metrics"

try {
    $ollama = Invoke-RestMethod -Uri "http://localhost:11434/api/tags" -TimeoutSec 3
    $qwen = $ollama.models | Where-Object { $_.name -like "qwen3:4b*" }
    if ($qwen) {
        Write-Host "Qwen3:4b is ready on the host." -ForegroundColor Green
    } else {
        Write-Host "Ollama is reachable, but qwen3:4b is not installed." -ForegroundColor Yellow
        Write-Host "Install with: ollama pull qwen3:4b"
    }
} catch {
    Write-Host "Ollama host service is not reachable. Use the deterministic demo." -ForegroundColor Yellow
}
