# Complete installation script for ai_framework_wb
# This script installs all required Python packages

Write-Host "Installing Python dependencies for AI Framework Workbench..." -ForegroundColor Cyan

# Check if pip is available
if (!(Get-Command pip -ErrorAction SilentlyContinue)) {
    Write-Host "Error: pip not found. Please ensure Python is installed and pip is available." -ForegroundColor Red
    exit 1
}

# Upgrade pip
Write-Host "`nUpgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip

# Install requirements
Write-Host "`nInstalling packages from requirements.txt..." -ForegroundColor Yellow
pip install -r requirements.txt

# Verify installations
Write-Host "`nVerifying installations..." -ForegroundColor Yellow
$packages = @(
    "pdfkit",
    "PyPDF2",
    "azure-ai-formrecognizer",
    "azure-ai-documentintelligence",
    "pandas",
    "openai",
    "anthropic",
    "python-dotenv"
)

$allInstalled = $true
foreach ($package in $packages) {
    $installed = pip show $package 2>$null
    if ($installed) {
        Write-Host "✓ $package installed" -ForegroundColor Green
    } else {
        Write-Host "✗ $package NOT installed" -ForegroundColor Red
        $allInstalled = $false
    }
}

if ($allInstalled) {
    Write-Host "`nAll packages installed successfully!" -ForegroundColor Green
} else {
    Write-Host "`nSome packages failed to install. Please check the errors above." -ForegroundColor Red
}

Write-Host "`nNote: If you need to use pdfkit, you also need to install wkhtmltopdf separately:" -ForegroundColor Cyan
Write-Host "  Download from: https://wkhtmltopdf.org/downloads.html" -ForegroundColor Yellow

