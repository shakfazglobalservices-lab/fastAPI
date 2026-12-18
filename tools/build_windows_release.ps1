param(
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"
$projectRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $projectRoot

& $Python -m PyInstaller --clean --noconfirm shakfaz_store.spec
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller failed with exit code $LASTEXITCODE"
}

$releaseRoot = Join-Path $projectRoot "release"
New-Item -ItemType Directory -Force -Path $releaseRoot | Out-Null
Copy-Item (Join-Path $projectRoot "dist\ShakfazStore.exe") $releaseRoot -Force
Copy-Item (Join-Path $projectRoot ".env.example") $releaseRoot -Force
Copy-Item (Join-Path $projectRoot "README.md") $releaseRoot -Force
Write-Host "Release staged at $releaseRoot"
