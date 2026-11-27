# Levanta ERP API, ERP Legacy y el tunel de Cloudflare en ventanas separadas.
# Uso: .\start.ps1
# Uso con ngrok en lugar de cloudflared: .\start.ps1 -Tunel ngrok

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
        Write-Host "  [AVISO] ${Nombre}: no existe .env, copiando desde .env.example..." -ForegroundColor Yellow
        Copy-Item $example_path $env_path
        Write-Host "  Edita $env_path antes de continuar." -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "=== Nodo Cargo — Inicio del entorno de demo ===" -ForegroundColor Cyan
Write-Host ""

# Verificar archivos .env
Verificar-Env (Join-Path $Root "erp-api")    "ERP API"
Verificar-Env (Join-Path $Root "erp-legacy") "ERP Legacy"
Verificar-Env (Join-Path $Root "crm-events") "CRM Events"

Write-Host ""
Write-Host "Levantando servicios..." -ForegroundColor Cyan

# ERP API en puerto 8000
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$Root\erp-api'; Write-Host 'ERP API — http://localhost:8000/docs' -ForegroundColor Green; .\.venv\Scripts\uvicorn app.main:app --reload --port 8000"
) -WindowStyle Normal

Start-Sleep -Seconds 2

# ERP Legacy en puerto 8001
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$Root\erp-legacy'; Write-Host 'ERP Legacy — http://localhost:8001' -ForegroundColor Green; if (-not (Test-Path 'legacy_erp.db')) { .\.venv\Scripts\python seed.py }; .\.venv\Scripts\python app.py"
) -WindowStyle Normal

Start-Sleep -Seconds 2

# Tunel
if ($Tunel -eq "cloudflared") {
    $cf = Get-Command cloudflared -ErrorAction SilentlyContinue
    if ($cf) {
        Start-Process powershell -ArgumentList @(
            "-NoExit",
            "-Command",
            "Write-Host 'Cloudflare Tunnel — copia la URL https://*.trycloudflare.com' -ForegroundColor Yellow; cloudflared tunnel --url http://localhost:8000"
        ) -WindowStyle Normal
    } else {
        Write-Host "  [AVISO] cloudflared no encontrado en PATH. Descargalo desde:" -ForegroundColor Yellow
        Write-Host "  https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/" -ForegroundColor Yellow
    }
} elseif ($Tunel -eq "ngrok") {
    $ng = Get-Command ngrok -ErrorAction SilentlyContinue
    if ($ng) {
        Start-Process powershell -ArgumentList @(
            "-NoExit",
            "-Command",
            "Write-Host 'ngrok — copia la URL https://*.ngrok-free.app' -ForegroundColor Yellow; ngrok http 8000"
        ) -WindowStyle Normal
    } else {
        Write-Host "  [AVISO] ngrok no encontrado en PATH. Descargalo desde https://ngrok.com/download" -ForegroundColor Yellow
    }
} else {
    Write-Host "  Tunel omitido. Recuerda exponer el puerto 8000 manualmente." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Servicios iniciados:" -ForegroundColor Green
Write-Host "  ERP API     -> http://localhost:8000"
Write-Host "  ERP API doc -> http://localhost:8000/docs"
Write-Host "  ERP Monitor -> http://localhost:8000/monitor"
Write-Host "  ERP Legacy  -> http://localhost:8001  (operador / Nodo2026)"
Write-Host ""
Write-Host "Cuando el tunel este activo, copia la URL publica y actualiza"
Write-Host "la variable de entorno 'erp_api_url' en tu Solucion de Power Automate."
Write-Host ""
