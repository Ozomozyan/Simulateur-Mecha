<#
MSPR 2 MECHA - Local CI runner

Objectif
--------
Ce script exécute localement les mêmes étapes principales que GitHub Actions.

Il permet de vérifier avant un push que :
- le dataset se génère ;
- la préparation fonctionne ;
- les modèles s'entraînent ;
- le moteur hybride fonctionne ;
- les tests passent ;
- les tests PostgreSQL passent si Docker est lancé ;
- l'image Docker de l'API IA se construit.

Usage depuis la racine du projet :

.\scripts\run_ci_local.ps1

Options :

.\scripts\run_ci_local.ps1 -SkipIntegration
.\scripts\run_ci_local.ps1 -SkipDockerBuild
.\scripts\run_ci_local.ps1 -SkipIntegration -SkipDockerBuild
#>

param(
    [switch]$SkipIntegration,
    [switch]$SkipDockerBuild
)

$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)

    Write-Host ""
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host $Message -ForegroundColor Cyan
    Write-Host "============================================================" -ForegroundColor Cyan
}

Write-Step "1. Python environment"
python --version
pip --version

Write-Step "2. Install dependencies"
python -m pip install --upgrade pip
pip install -r ai/requirements.txt

Write-Step "3. Generate AI dataset"
python ai/src/generate_ai_dataset.py --days 14 --freq-min 60 --seed 42

Write-Step "4. Prepare dataset"
python ai/src/prepare_dataset.py

Write-Step "5. Train simple ML models"
python ai/src/train_models.py

Write-Step "6. Train MECHA Hybrid Risk Engine"
python -m ai.src.train_risk_engine

Write-Step "7. Run tests without PostgreSQL integration"
pytest -m "not integration"

if (-not $SkipIntegration) {
    Write-Step "8. Start PostgreSQL and run integration tests"

    Push-Location stack
    docker compose -f docker-compose.yml -f docker-compose.ai.yml up -d postgres
    Pop-Location

    Start-Sleep -Seconds 5

    pytest ai/tests/test_prediction_db.py -m integration
}
else {
    Write-Step "8. PostgreSQL integration tests skipped"
}

if (-not $SkipDockerBuild) {
    Write-Step "9. Build AI API Docker image"

    Push-Location stack
    docker compose -f docker-compose.yml -f docker-compose.ai.yml build ai-api
    Pop-Location
}
else {
    Write-Step "9. Docker build skipped"
}

Write-Step "Local CI completed successfully"