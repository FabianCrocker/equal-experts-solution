#!/bin/bash
# Push to New GitHub Repository - Quick Guide

# This script helps you push your Equal Experts work to a new GitHub repository

set -e

echo "════════════════════════════════════════════════════════════════"
echo "  Push Equal Experts Work to New GitHub Repository"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Step 1: Create Repository
echo "📝 STEP 1: Create New Repository on GitHub"
echo "─────────────────────────────────────────"
echo ""
echo "Go to: https://github.com/new"
echo ""
echo "Fill in:"
echo "  Repository name: equal-experts-solution"
echo "  Description: Equal Experts Data Engineering Exercise - Complete Solution"
echo "  Visibility: Public"
echo "  Click: Create repository"
echo ""
echo "Press Enter when done..."
read

# Step 2: Get repository URL
echo ""
echo "📋 STEP 2: Enter Your New Repository URL"
echo "────────────────────────────────────────"
echo ""
echo "Your new repository URL (e.g., https://github.com/FabianCrocker/equal-experts-solution.git):"
read NEW_REPO_URL

if [ -z "$NEW_REPO_URL" ]; then
    echo "❌ Repository URL cannot be empty!"
    exit 1
fi

# Step 3: Update remote and push
echo ""
echo "⚙️  STEP 3: Configuring Git Remote"
echo "──────────────────────────────────"
echo ""
echo "Updating remote to: $NEW_REPO_URL"

cd "/Users/QXZ2ZS4/Library/CloudStorage/OneDrive-BMWGroup/Documents/GitHub/equal-experts-fascinating-observant-astonishing-vacation-7dc951523c43"

# Remove old origin
git remote remove origin 2>/dev/null || true

# Add new origin
git remote add origin "$NEW_REPO_URL"

echo "✓ Remote configured"
echo ""

# Step 4: Push
echo "🚀 STEP 4: Pushing Code to GitHub"
echo "──────────────────────────────────"
echo ""
echo "This will push all commits to your new repository..."
echo ""

if git push -u origin solution; then
    echo ""
    echo "════════════════════════════════════════════════════════════════"
    echo "  ✅ SUCCESS! Your work is now on GitHub!"
    echo "════════════════════════════════════════════════════════════════"
    echo ""
    echo "Repository: $NEW_REPO_URL"
    echo "Branch: solution"
    echo ""
    echo "View your code:"
    NEW_REPO_WEB=$(echo "$NEW_REPO_URL" | sed 's/.git$//')
    echo "$NEW_REPO_WEB/tree/solution"
    echo ""
    echo "Your work includes:"
    echo "  ✓ Core implementation (3 modules)"
    echo "  ✓ 24 comprehensive unit tests"
    echo "  ✓ Complete documentation"
    echo "  ✓ Database explorer tools"
    echo "  ✓ Quick SQL query scripts"
    echo "  ✓ DuckDB database with 40,299 records"
    echo ""
else
    echo "❌ Push failed. Please check:"
    echo "  1. Repository URL is correct"
    echo "  2. GitHub credentials are valid"
    echo "  3. Repository exists and is accessible"
    exit 1
fi
