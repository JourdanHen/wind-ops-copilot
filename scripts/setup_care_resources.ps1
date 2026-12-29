<#
.SYNOPSIS
    Configura localmente os repositórios oficiais (EnergyFaultDetector + OpenWindSCADA),
    os 8 artigos acadêmicos Open Access e o Wind Farm A do CARE to Compare v6 (Zenodo 15846963).
.DESCRIPTION
    Script idempotente para preparar uma nova máquina em 1 comando após clonar o repositório,
    mantendo os arquivos brutos pesados (~800 MB WF-A / ~20 GB total) e os PDFs fora do histórico Git.
#>
param(
    [switch]$AllFarms
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$EfdRepo = Join-Path $ProjectRoot "external\EnergyFaultDetector"
$OwsRepo = Join-Path $ProjectRoot "external\OpenWindSCADA"
$OfficialDocsDir = Join-Path $ProjectRoot "docs\references\care_official"

Write-Host "==> [1/4] Verificando toolkit oficial AEFDI/EnergyFaultDetector..." -ForegroundColor Cyan
if (-not (Test-Path (Join-Path $EfdRepo ".git"))) {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $EfdRepo) | Out-Null
    git clone --depth 1 https://github.com/AEFDI/EnergyFaultDetector.git $EfdRepo
} else {
    Write-Host "    Clone já presente em external/EnergyFaultDetector." -ForegroundColor Gray
}

Write-Host "==> [2/4] Verificando catálogo acadêmico sltzgs/OpenWindSCADA..." -ForegroundColor Cyan
if (-not (Test-Path (Join-Path $OwsRepo ".git"))) {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $OwsRepo) | Out-Null
    git clone --depth 1 https://github.com/sltzgs/OpenWindSCADA.git $OwsRepo
} else {
    Write-Host "    Clone já presente em external/OpenWindSCADA." -ForegroundColor Gray
}

Write-Host "==> [3/4] Copiando documentação técnica oficial para docs/references/care_official..." -ForegroundColor Cyan
New-Item -ItemType Directory -Force -Path $OfficialDocsDir | Out-Null
foreach ($doc in @("care2compare_guide.rst", "care2compare_faq.rst", "arcana.rst", "criticality.rst")) {
    $src = Join-Path $EfdRepo "docs\$doc"
    if (Test-Path $src) { Copy-Item $src $OfficialDocsDir -Force }
}
$owsReadme = Join-Path $OwsRepo "README.md"
if (Test-Path $owsReadme) { Copy-Item $owsReadme (Join-Path $OfficialDocsDir "OPENWINDSCADA_CATALOG.md") -Force }

Write-Host "==> [4/4] Baixando 8 PDFs essenciais + CARE to Compare v6 (Wind Farm A)..." -ForegroundColor Cyan
$PythonExe = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $PythonExe)) { $PythonExe = "python" }
$DownloadScript = Join-Path $PSScriptRoot "download_care_v6.py"
if ($AllFarms) {
    & $PythonExe $DownloadScript --all-farms
} else {
    & $PythonExe $DownloadScript
}

$CareReadme = Join-Path $ProjectRoot "data\raw\CARE_To_Compare\README.md"
if (Test-Path $CareReadme) { Copy-Item $CareReadme (Join-Path $OfficialDocsDir "CARE_DATASET_README.md") -Force }

Write-Host "Concluído! Ambiente de dados e referências do Wind Ops Copilot pronto." -ForegroundColor Green
