# Simple GitHub Push Script - Step by Step
# Run each section manually if you encounter issues

Write-Host "AI Framework - GitHub Push (Simple Mode)" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

# Set repository URL
$RepoUrl = "https://github.com/ppap75/ai_framework.git"

Write-Host "Step 1: Initialize Git Repository" -ForegroundColor Yellow
Write-Host "Command: git init`n" -ForegroundColor Gray
git init

Write-Host "`nStep 2: Add All Files" -ForegroundColor Yellow
Write-Host "Command: git add .`n" -ForegroundColor Gray
git add .

Write-Host "`nStep 3: Create Initial Commit" -ForegroundColor Yellow
Write-Host "Command: git commit -m 'Initial commit'`n" -ForegroundColor Gray
git commit -m "Initial commit: AI Framework Workbench"

Write-Host "`nStep 4: Rename Branch to Main" -ForegroundColor Yellow
Write-Host "Command: git branch -M main`n" -ForegroundColor Gray
git branch -M main

Write-Host "`nStep 5: Add Remote Repository" -ForegroundColor Yellow
Write-Host "Command: git remote add origin $RepoUrl`n" -ForegroundColor Gray
git remote add origin $RepoUrl

Write-Host "`nStep 6: Push to GitHub" -ForegroundColor Yellow
Write-Host "Command: git push -u origin main`n" -ForegroundColor Gray
Write-Host "NOTE: You may be prompted for username and password" -ForegroundColor Cyan
Write-Host "      Use your GitHub username and a Personal Access Token (not password)`n" -ForegroundColor Cyan

git push -u origin main

Write-Host "`n========================================" -ForegroundColor Green
Write-Host "Done! Check status above for any errors." -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green

