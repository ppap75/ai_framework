# Push to GitHub script for ai_framework_wb project
# This script will initialize git (if needed), add the remote, and push to GitHub

$ErrorActionPreference = "Continue"
$RepoUrl = "https://github.com/ppap75/ai_framework.git"
$Branch = "main"

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "GitHub Push Script" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Step 1: Check if git is installed
Write-Host "[Step 1] Checking if git is installed..." -ForegroundColor Yellow
try {
    $gitVersion = git --version 2>&1
    Write-Host "Success: Git is installed: $gitVersion" -ForegroundColor Green
} catch {
    Write-Host "Error: Git is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Git from: https://git-scm.com/downloads" -ForegroundColor Yellow
    exit 1
}

# Step 2: Check if .git directory exists
Write-Host ""
Write-Host "[Step 2] Checking if git repository is initialized..." -ForegroundColor Yellow
if (-not (Test-Path ".git")) {
    Write-Host "Git repository not initialized. Initializing now..." -ForegroundColor Yellow

    git init
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Error: Failed to initialize git repository" -ForegroundColor Red
        exit 1
    }

    Write-Host "Success: Git repository initialized" -ForegroundColor Green

    # Rename branch to main if needed
    $currentBranch = git branch --show-current 2>$null
    if ($currentBranch -and $currentBranch -ne "main") {
        git branch -M main
        Write-Host "Success: Renamed branch to 'main'" -ForegroundColor Green
    }

    Write-Host ""
    Write-Host "[Step 3] Adding files to git..." -ForegroundColor Yellow
    git add .
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Error: Failed to add files" -ForegroundColor Red
        exit 1
    }
    Write-Host "Success: Files added to staging" -ForegroundColor Green

    Write-Host ""
    Write-Host "[Step 4] Creating initial commit..." -ForegroundColor Yellow
    git commit -m "Initial commit: AI Framework Workbench with orchestration library and PDF utilities"
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Error: Failed to create commit" -ForegroundColor Red
        exit 1
    }
    Write-Host "Success: Initial commit created" -ForegroundColor Green
} else {
    Write-Host "Success: Git repository already initialized" -ForegroundColor Green

    # Check current branch
    $currentBranch = git branch --show-current 2>$null
    if ($currentBranch -ne "main") {
        Write-Host "Current branch is '$currentBranch', renaming to 'main'..." -ForegroundColor Yellow
        git branch -M main
        Write-Host "Success: Renamed to 'main'" -ForegroundColor Green
    }

    # Check if there are uncommitted changes
    Write-Host ""
    Write-Host "[Step 3] Checking for uncommitted changes..." -ForegroundColor Yellow
    $status = git status --porcelain 2>$null
    if ($status) {
        Write-Host "Uncommitted changes detected. Committing..." -ForegroundColor Yellow
        git add .
        git commit -m "Update: Latest changes before push"
        if ($LASTEXITCODE -ne 0) {
            Write-Host "Error: Failed to commit changes" -ForegroundColor Red
            exit 1
        }
        Write-Host "Success: Changes committed" -ForegroundColor Green
    } else {
        Write-Host "Success: No uncommitted changes" -ForegroundColor Green
    }
}

# Step 5: Configure remote
Write-Host ""
Write-Host "[Step 5] Configuring remote repository..." -ForegroundColor Yellow
$remotes = git remote 2>$null
if ($remotes -match "origin") {
    Write-Host "Remote 'origin' exists. Updating URL..." -ForegroundColor Yellow
    git remote set-url origin $RepoUrl
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Error: Failed to update remote URL" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "Adding remote 'origin'..." -ForegroundColor Yellow
    git remote add origin $RepoUrl
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Error: Failed to add remote" -ForegroundColor Red
        exit 1
    }
}
Write-Host "Success: Remote configured: $RepoUrl" -ForegroundColor Green

# Step 6: Push to GitHub
Write-Host ""
Write-Host "[Step 6] Pushing to GitHub..." -ForegroundColor Yellow
Write-Host "Repository: $RepoUrl" -ForegroundColor Cyan
Write-Host "Branch: $Branch" -ForegroundColor Cyan
Write-Host ""

git push -u origin $Branch

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "Success: Pushed to GitHub!" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Repository URL: https://github.com/ppap75/ai_framework" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "[Remote Information]" -ForegroundColor Yellow
    git remote -v
} else {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Red
    Write-Host "Push Failed" -ForegroundColor Red
    Write-Host "========================================" -ForegroundColor Red
    Write-Host ""
    Write-Host "Common issues:" -ForegroundColor Yellow
    Write-Host "  1. Repository does not exist on GitHub" -ForegroundColor White
    Write-Host "     Create it at: https://github.com/new" -ForegroundColor Gray
    Write-Host "  2. Authentication required" -ForegroundColor White
    Write-Host "     Use a Personal Access Token (PAT) instead of password" -ForegroundColor Gray
    Write-Host "     Create PAT at: https://github.com/settings/tokens" -ForegroundColor Gray
    Write-Host "  3. No internet connection" -ForegroundColor White
    Write-Host ""
    Write-Host "Manual push command:" -ForegroundColor Yellow
    Write-Host "  git push -u origin main" -ForegroundColor White
    Write-Host ""
    exit 1
}


