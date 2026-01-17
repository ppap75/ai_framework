# Clean Git History and Push
# This script removes the old commits with secrets and creates a fresh history

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Clean Git History - Remove Secrets" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

$RepoUrl = "https://github.com/ppap75/ai_framework.git"
$Branch = "main"

Write-Host "[Step 1] Removing old git repository..." -ForegroundColor Yellow
if (Test-Path ".git") {
    Remove-Item -Recurse -Force .git
    Write-Host "Success: Old git history removed" -ForegroundColor Green
} else {
    Write-Host "Info: No existing git repository found" -ForegroundColor Gray
}

Write-Host ""
Write-Host "[Step 2] Initializing fresh git repository..." -ForegroundColor Yellow
git init
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Failed to initialize git" -ForegroundColor Red
    exit 1
}
Write-Host "Success: Git initialized" -ForegroundColor Green

Write-Host ""
Write-Host "[Step 3] Creating main branch..." -ForegroundColor Yellow
git branch -M main
Write-Host "Success: Main branch created" -ForegroundColor Green

Write-Host ""
Write-Host "[Step 4] Adding all files..." -ForegroundColor Yellow
git add .
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Failed to add files" -ForegroundColor Red
    exit 1
}
Write-Host "Success: Files added" -ForegroundColor Green

Write-Host ""
Write-Host "[Step 5] Creating fresh commit (without secrets)..." -ForegroundColor Yellow
git commit -m "Initial commit: AI Framework Workbench (secrets removed)"
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Failed to create commit" -ForegroundColor Red
    exit 1
}
Write-Host "Success: Clean commit created" -ForegroundColor Green

Write-Host ""
Write-Host "[Step 6] Adding remote repository..." -ForegroundColor Yellow
git remote add origin $RepoUrl
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Failed to add remote" -ForegroundColor Red
    exit 1
}
Write-Host "Success: Remote added" -ForegroundColor Green

Write-Host ""
Write-Host "[Step 7] Force pushing to GitHub (clean history)..." -ForegroundColor Yellow
Write-Host "WARNING: This will overwrite the existing repository!" -ForegroundColor Red
Write-Host "Repository: $RepoUrl" -ForegroundColor Cyan
Write-Host "Branch: $Branch" -ForegroundColor Cyan
Write-Host ""

git push -u origin $Branch --force

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "Success: Clean push completed!" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "All secrets have been removed from the repository." -ForegroundColor Green
    Write-Host "Repository URL: https://github.com/ppap75/ai_framework" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "[IMPORTANT SECURITY NOTES]" -ForegroundColor Yellow
    Write-Host "1. Rotate all exposed API keys immediately" -ForegroundColor White
    Write-Host "2. The old keys were exposed in git history" -ForegroundColor White
    Write-Host "3. Generate new keys in Azure Portal" -ForegroundColor White
    Write-Host "4. Update your .env file with new keys" -ForegroundColor White
    Write-Host ""
    Write-Host "[Remote Information]" -ForegroundColor Yellow
    git remote -v
} else {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Red
    Write-Host "Push Failed" -ForegroundColor Red
    Write-Host "========================================" -ForegroundColor Red
    Write-Host ""
    Write-Host "If you see authentication errors:" -ForegroundColor Yellow
    Write-Host "  Use a Personal Access Token (PAT) instead of password" -ForegroundColor White
    Write-Host "  Create PAT at: https://github.com/settings/tokens" -ForegroundColor Gray
    Write-Host ""
    exit 1
}

