# Check if all required packages are installed
# Run this script from PowerShell in the project directory

Write-Host "Checking installed packages..." -ForegroundColor Cyan
Write-Host ""

$packages = @(
    "pdfkit",
    "PyPDF2",
    "azure-ai-formrecognizer",
    "azure-ai-documentintelligence",
    "pandas"
)

$allInstalled = $true

foreach ($package in $packages) {
    $result = pip show $package 2>$null
    if ($LASTEXITCODE -eq 0) {
        $version = ($result | Select-String -Pattern "^Version:").ToString().Split(":")[1].Trim()
        Write-Host "[OK] $package ($version)" -ForegroundColor Green
    } else {
        Write-Host "[MISSING] $package" -ForegroundColor Red
        $allInstalled = $false
    }
}

Write-Host ""
if ($allInstalled) {
    Write-Host "All packages are installed!" -ForegroundColor Green
} else {
    Write-Host "Some packages are missing. Install them with:" -ForegroundColor Yellow
    Write-Host "pip install -r requirements.txt" -ForegroundColor White
}

