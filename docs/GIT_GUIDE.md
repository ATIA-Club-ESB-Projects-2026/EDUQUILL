# 🐙 Git Guide for EduQuill Team

This guide covers the essential Git commands you'll need for contributing to EduQuill. Use this as a quick reference for your daily workflow.

## 🚀 Getting Started

### Clone the Repository

Download the project to your local machine.

```bash
git clone https://github.com/thecr0wm4n/EduQuill.git
cd EduQuill
```

## 🔄 Daily Workflow

### 1. Check Status

See which files have changed or are untracked.

```bash
git status
```

### 2. Pull Latest Changes

**Always** pull the latest changes from the main branch before starting new work to avoid conflicts.

```bash
git checkout main
git pull origin main
```

### 3. Create a Branch

Never work directly on `main`. Create a feature branch for your task.

```bash
# Create and switch to a new branch
git checkout -b feature/your-feature-name

# Example
git checkout -b feature/quiz-generator
```

### 4. Stage Changes

Prepare your files for committing.

```bash
# Add a specific file
git add backend/api/routes/quiz.py

# Add all changed files in the current directory
git add .
```

### 5. Commit Changes

Save your changes with a clear, descriptive message.

```bash
git commit -m "Implement quiz generation logic"
```

### 6. Push to Remote

Upload your branch to GitHub so others can see it.

```bash
# The first time you push a new branch
git push -u origin feature/your-feature-name

# Subsequent pushes
git push
```

## 🔀 Merging & Updates

### Update Your Branch with Main

If `main` has moved forward, update your branch to keep it compatible.

```bash
# 1. Switch to main and pull latest
git checkout main
git pull origin main

# 2. Switch back to your branch
git checkout feature/your-feature-name

# 3. Merge main into your branch
git merge main
```

### Resolve Conflicts

If Git reports conflicts during a merge:

1. Open the conflicting files in VS Code.
2. Look for `<<<<<<<`, `=======`, `>>>>>>>` markers.
3. Choose "Accept Current Change", "Accept Incoming Change", or edit manually.
4. Save the file.
5. Stage and commit the resolution.

```bash
git add .
git commit -m "Resolve merge conflicts"
```

## 🛠️ Essential Commands Cheat Sheet

| Command | Description |
|---------|-------------|
| `git branch` | List all local branches |
| `git checkout <branch>` | Switch to an existing branch |
| `git log` | View commit history (press `q` to exit) |
| `git diff` | See changes in files that haven't been staged yet |
| `git restore <file>` | Discard local changes in a file (be careful!) |
| `git stash` | Temporarily save changes to switch branches cleanly |
| `git stash pop` | Restore your temporarily saved changes |

## 💡 Best Practices

1. **Commit Often**: Small, frequent commits are easier to debug than one massive commit.
2. **Descriptive Messages**: Write messages that explain *what* you changed and *why*.
   - ❌ "Fix stuff"
   - ✅ "Fix validation error in quiz submission endpoint"
3. **One Feature, One Branch**: Keep branches focused on a single task.
4. **Review Before Pushing**: Run `git diff` or check your changes in VS Code before staging.

---
Happy Coding! 🚀
