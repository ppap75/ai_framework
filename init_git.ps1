# Git initialization script for ai_framework_wb project
# Run this script from PowerShell in the project directory

# Initialize git repository
git init

# Add all files to staging
git add .

# Create initial commit
git commit -m "Initial commit: AI Framework Workbench with orchestration library and PDF utilities"

# Show status
git status

Write-Host "`nGit repository initialized successfully!" -ForegroundColor Green
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. Create a repository on GitHub/GitLab/etc." -ForegroundColor Yellow
Write-Host "2. Add remote: git remote add origin <your-repo-url>" -ForegroundColor Yellow
Write-Host "3. Push to remote: git push -u origin main" -ForegroundColor Yellow

