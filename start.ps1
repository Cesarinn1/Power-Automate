param(
    [ValidateSet("cloudflared", "ngrok", "ninguno")]
    [string]$Tunel = "cloudflared"
)

$Root = $PSScriptRoot

function Verificar-Env {
    param([string]$Directorio, [string]$Nombre)
    $env_path = Join-Path $Directorio ".env"
    $example_path = Join-Path $Directorio ".env.example"
    if (-not (Test-Path $env_path)) {
        Write-Host "  [AVISO] ${Nombre}: copiando .env.example a .env..." -ForegroundColor Yellow
        Copy-Item $example_path $env_path
    }
}

Verificar-Env (Join-Path $Root "erp-api")    "ERP API"
Verificar-Env (Join-Path $Root "erp-legacy") "ERP Legacy"
Verificar-Env (Join-Path $Root "crm-events") "CRM Events"

Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "cd '$Root\erp-api'; .\.venv\Scripts\uvicorn app.main:app --reload --port 8000"
) -WindowStyle Normal

Start-Sleep -Seconds 2

Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "cd '$Root\erp-legacy'; if (-not (Test-Path 'legacy_erp.db')) { .\.venv\Scripts\python seed.py }; .\.venv\Scripts\python app.py"
) -WindowStyle Normal

Start-Sleep -Seconds 2

if ($Tunel -eq "cloudflared") {
    $cf = Get-Command cloudflared -ErrorAction SilentlyContinue
    if ($cf) {
        Start-Process powershell -ArgumentList @(
            "-NoExit", "-Command", "cloudflared tunnel --url http://localhost:8000"
        ) -WindowStyle Normal
    } else {
        Write-Host "  cloudflared no encontrado. Descargalo desde https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/" -ForegroundColor Yellow
    }
} elseif ($Tunel -eq "ngrok") {
    $ng = Get-Command ngrok -ErrorAction SilentlyContinue
    if ($ng) {
        Start-Process powershell -ArgumentList @(
            "-NoExit", "-Command", "ngrok http 8000"
        ) -WindowStyle Normal
    } else {
        Write-Host "  ngrok no encontrado. Descargalo desde https://ngrok.com/download" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "ERP API     -> http://localhost:8000/docs"
Write-Host "ERP Monitor -> http://localhost:8000/monitor"
Write-Host "ERP Legacy  -> http://localhost:8001  (operador / Nodo2026)"
Write-Host ""
