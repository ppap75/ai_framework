# Manual Git Commands for Pushing to GitHub

If the automated scripts give errors, follow these manual steps in PowerShell:

## Step-by-Step Commands

### 1. Initialize Git Repository
```powershell
git init
```

### 2. Check Git Status (see what files will be added)
```powershell
git status
```

### 3. Add All Files to Staging
```powershell
git add .
```

### 4. Create Initial Commit
```powershell
git commit -m "Initial commit: AI Framework Workbench"
```

### 5. Rename Branch to Main (if needed)
```powershell
git branch -M main
```

### 6. Add Remote Repository
```powershell
git remote add origin https://github.com/ppap75/ai_framework.git
```

**If you get "remote origin already exists" error, use:**
```powershell
git remote set-url origin https://github.com/ppap75/ai_framework.git
```

### 7. Verify Remote is Added
```powershell
git remote -v
```

### 8. Push to GitHub
```powershell
git push -u origin main
```

## Common Issues and Solutions

### Issue 1: "Repository not found" or "403 error"
**Solution:** Make sure the repository exists on GitHub
- Go to https://github.com/new
- Create a new repository named "ai_framework"
- Leave "Initialize with README" UNCHECKED
- Click "Create repository"

### Issue 2: "Authentication failed"
**Solution:** Use a Personal Access Token (PAT)
1. Go to: https://github.com/settings/tokens
2. Click "Generate new token (classic)"
3. Give it a name: "ai_framework_push"
4. Select scope: **repo** (full control)
5. Click "Generate token"
6. Copy the token
7. When pushing, use:
   - Username: your GitHub username
   - Password: paste the token (NOT your GitHub password)

### Issue 3: "Git is not recognized"
**Solution:** Install Git
- Download from: https://git-scm.com/downloads
- Run installer
- Restart PowerShell after installation

### Issue 4: "Nothing to commit"
**Solution:** This is fine if you already committed. Just push:
```powershell
git push -u origin main
```

### Issue 5: "Branch 'main' does not exist"
**Solution:** Create the branch:
```powershell
git checkout -b main
```

## Verify Success

After successful push, verify by visiting:
https://github.com/ppap75/ai_framework

## Need to Start Over?

If you need to completely reset:
```powershell
# Remove .git directory
Remove-Item -Recurse -Force .git

# Start from step 1 again
```

## Check Current Status Anytime

```powershell
# See current branch
git branch

# See remote URL
git remote -v

# See commit history
git log --oneline

# See uncommitted changes
git status
```

