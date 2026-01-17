# Install missing dependencies for AzureOCR_2.py
# Run this script from PowerShell in the project directory

Write-Host "Installing missing packages for AzureOCR_2.py..." -ForegroundColor Cyan

# Install Azure AI packages and pandas
pip install azure-ai-formrecognizer azure-ai-documentintelligence pandas

Write-Host "`nPackages installed successfully!" -ForegroundColor Green
Write-Host "`nInstalled packages:" -ForegroundColor Yellow
Write-Host "  - azure-ai-formrecognizer" -ForegroundColor White
Write-Host "  - azure-ai-documentintelligence" -ForegroundColor White
Write-Host "  - pandas" -ForegroundColor White

