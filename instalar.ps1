# instalar.ps1 - Prepara quini6_lab para usar en VS Code (Windows).
# Uso, desde la carpeta del proyecto:
#   powershell -ExecutionPolicy Bypass -File .\instalar.ps1

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

Write-Host "== 1/4 Buscando Python 3.11 o superior ==" -ForegroundColor Cyan
$py = $null
foreach ($cand in @("py -3.13", "py -3.12", "py -3.11", "python")) {
    try {
        $ver = Invoke-Expression "$cand -c `"import sys; print(sys.version_info[:2] >= (3, 11))`"" 2>$null
        if ($ver -eq "True") { $py = $cand; break }
    } catch { }
}
if (-not $py) {
    Write-Host "No se encontro Python 3.11 o superior." -ForegroundColor Red
    Write-Host "Instalalo desde python.org (marcar 'Add python.exe to PATH') y volve a correr este script."
    exit 1
}
Write-Host "Usando: $py"

Write-Host "== 2/4 Creando entorno virtual en .\venv ==" -ForegroundColor Cyan
if (-not (Test-Path ".\venv\Scripts\python.exe")) {
    Invoke-Expression "$py -m venv venv"
} else {
    Write-Host "Ya existe, se reutiliza."
}
$vpy = ".\venv\Scripts\python.exe"

Write-Host "== 3/4 Instalando dependencias (puede tardar unos minutos) ==" -ForegroundColor Cyan
& $vpy -m pip install --upgrade pip
& $vpy -m pip install -e ".[dev]"

Write-Host "== 4/4 Corriendo los tests ==" -ForegroundColor Cyan
& $vpy -m pytest tests/ -q
Write-Host ""
Write-Host "Resultado esperado: todos los tests en verde (254 passed)." -ForegroundColor Yellow
Write-Host ""
Write-Host "Listo. En VS Code: Ctrl+Shift+P > 'Python: Select Interpreter' > .\venv\Scripts\python.exe" -ForegroundColor Green
