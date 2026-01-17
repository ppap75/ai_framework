# Azure AI Foundry Agent Installation Script
# Run this script to install all required packages for Azure AI Foundry Agent Service

Write-Host "================================================" -ForegroundColor Cyan
Write-Host "Azure AI Foundry Agent - Installation Script" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# Check if pip is available
Write-Host "Checking pip installation..." -ForegroundColor Yellow
try {
    $pipVersion = pip --version
    Write-Host "✓ pip is installed: $pipVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ pip is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Python and pip first" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Installing required packages..." -ForegroundColor Yellow
Write-Host ""

# Install packages
$packages = @(
    "azure-ai-projects",
    "azure-identity",
    "python-dotenv"
)

foreach ($package in $packages) {
    Write-Host "Installing $package..." -ForegroundColor Cyan
    pip install $package
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ $package installed successfully" -ForegroundColor Green
    } else {
        Write-Host "✗ Failed to install $package" -ForegroundColor Red
    }
    Write-Host ""
}

Write-Host "================================================" -ForegroundColor Cyan
Write-Host "Installation Complete!" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Yellow
Write-Host "1. Copy .env.template to .env:" -ForegroundColor White
Write-Host "   Copy-Item .env.template .env" -ForegroundColor Gray
Write-Host ""
Write-Host "2. Edit .env and add your credentials:" -ForegroundColor White
Write-Host "   notepad .env" -ForegroundColor Gray
Write-Host ""
Write-Host "3. Get connection string from Azure AI Foundry portal:" -ForegroundColor White
Write-Host "   https://ai.azure.com -> Your Project -> Settings -> Project Properties" -ForegroundColor Gray
Write-Host ""
Write-Host "4. Run the test script:" -ForegroundColor White
Write-Host "   python test_foundry_agent.py" -ForegroundColor Gray
Write-Host ""
Write-Host "For detailed instructions, see SETUP_GUIDE.md" -ForegroundColor Cyan
Write-Host ""

