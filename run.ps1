# ImageGene Local Testing Server
# Run this script to start the server for user testing

Write-Host "🚀 Starting ImageGene for User Testing..." -ForegroundColor Green

# Set environment variables
$env:PORT = "8000"
$env:SUKUSUKU_BASE_URL = "https://sukusuku.ai"
$env:SUKUSUKU_API_BASE = "https://sukusuku.ai/api"
$env:SHARED_AUTH_SECRET = "4b331df7421b0673dbf715b523e6eef5e6fd06ca234b2df4d8ddfe3c5856876f"
$env:CORS_ORIGIN = "https://sukusuku.ai"

Write-Host "✓ Environment configured" -ForegroundColor Cyan
Write-Host "  Port: 8000" -ForegroundColor Gray
Write-Host "  SukuSuku Auth: Enabled" -ForegroundColor Gray
Write-Host ""

# Activate virtual environment if it exists
if (Test-Path ".venv\Scripts\Activate.ps1") {
    Write-Host "✓ Activating virtual environment..." -ForegroundColor Cyan
    & .venv\Scripts\Activate.ps1
}

Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray
Write-Host "  Server will start on: http://localhost:8000" -ForegroundColor Yellow
Write-Host "  Test page: http://localhost:8000/test" -ForegroundColor Yellow
Write-Host "  Health check: http://localhost:8000/api/test/health" -ForegroundColor Yellow
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor DarkGray
Write-Host ""

# Start the server
python main.py
