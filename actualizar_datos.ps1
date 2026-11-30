# actualizar_datos.ps1 - Reemplaza el CSV de ejemplo por el historico real descargado.
# Uso, desde la carpeta del proyecto (despues de instalar.ps1):
#   powershell -ExecutionPolicy Bypass -File .\actualizar_datos.ps1
# Opcional: -Crudo "C:\ruta\a\quini6_crudo_q6r_2026-11-30.jsonl"

param([string]$Crudo = "")

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot
$vpy = ".\venv\Scripts\python.exe"
if (-not (Test-Path $vpy)) {
    Write-Host "Primero corre instalar.ps1" -ForegroundColor Red
    exit 1
}

if (-not $Crudo) {
    $cands = @(
        (Join-Path $PSScriptRoot "data\raw\quini6_crudo_q6r_2026-11-30.jsonl"),
        (Join-Path $env:USERPROFILE "Downloads\quini6_crudo_q6r_2026-11-30.jsonl"),
        (Join-Path $env:USERPROFILE "Descargas\quini6_crudo_q6r_2026-11-30.jsonl")
    )
    foreach ($c in $cands) { if (Test-Path $c) { $Crudo = $c; break } }
}
if (-not $Crudo -or -not (Test-Path $Crudo)) {
    Write-Host "No encontre quini6_crudo_q6r_2026-11-30.jsonl en Descargas ni en data\raw." -ForegroundColor Red
    Write-Host "Copialo a data\raw\ o indica la ruta con -Crudo."
    exit 1
}
Write-Host "Archivo crudo: $Crudo" -ForegroundColor Cyan

# Guardar una copia del crudo dentro del proyecto (procedencia)
$destCrudo = Join-Path $PSScriptRoot "data\raw\quini6_crudo_q6r_2026-11-30.jsonl"
if ((Resolve-Path $Crudo).Path -ne $destCrudo) { Copy-Item $Crudo $destCrudo -Force }

& $vpy -I herramientas\construir_dataset.py $destCrudo data\processed data\verificacion\extracto_oficial_3405_3430.txt 2026-11-30
if ($LASTEXITCODE -ne 0) { Write-Host "Fallo la construccion del dataset." -ForegroundColor Red; exit 1 }

$viejo = "data\raw\quini6_historico.csv"
$backup = "data\raw\quini6_historico_ANTERIOR_ejemplo.csv"
if ((Test-Path $viejo) -and -not (Test-Path $backup)) {
    Copy-Item $viejo $backup
    Write-Host "CSV anterior guardado como $backup" -ForegroundColor Yellow
}
Copy-Item "data\processed\quini6_historico.csv" $viejo -Force

Write-Host ""
Write-Host "Listo. data\raw\quini6_historico.csv ahora tiene el historico real." -ForegroundColor Green
Write-Host "Informe de calidad: data\processed\calidad_dataset.md"
