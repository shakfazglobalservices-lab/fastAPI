# Jafash Store POS - Dependency Installation Script
# Run this to install all required dependencies

Write-Host "===========================================" -ForegroundColor Cyan
Write-Host "Jafash Store POS - Setup Dependencies" -ForegroundColor Cyan
Write-Host "===========================================" -ForegroundColor Cyan
Write-Host ""

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
.\venv\Scripts\Activate.ps1

Write-Host ""
Write-Host "Installing core dependencies..." -ForegroundColor Yellow
Write-Host "(This may take several minutes)" -ForegroundColor Gray
Write-Host ""

# Install in stages to avoid timeout
$packages = @(
    "pydantic",
    "pydantic-settings",
    "python-dotenv",
    "SQLAlchemy",
    "alembic",
    "bcrypt",
    "cryptography",
    "PyJWT",
    "psycopg2-binary",
    "python-dateutil"
)

foreach ($package in $packages) {
    Write-Host "Installing $package..." -ForegroundColor Yellow
    pip install $package --no-cache-dir --quiet
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Warning: $package installation had issues" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "Installing UI framework (PySide6)..." -ForegroundColor Yellow
pip install PySide6 --no-cache-dir --quiet

Write-Host ""
Write-Host "===========================================" -ForegroundColor Green
Write-Host "Dependency installation complete!" -ForegroundColor Green
Write-Host "===========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Next: Run 'python main.py'" -ForegroundColor Cyan
