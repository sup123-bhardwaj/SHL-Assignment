#!/bin/bash
# Push fresh clean history to GitHub (only sup123-bhardwaj as contributor).
#
# BEFORE running this script:
# 1. Delete old repo: https://github.com/sup123-bhardwaj/SHL-Assignment/settings
#    → Danger Zone → Delete this repository
# 2. Create NEW empty repo: https://github.com/new
#    Name: SHL-Assignment | Public | NO README/license/gitignore
#
# Then run: ./fresh_push.sh

set -e
cd "$(dirname "$0")"

echo "Pushing clean commit to GitHub..."
git remote set-url origin https://github.com/sup123-bhardwaj/SHL-Assignment.git
git push -u origin main --force

echo ""
echo "Done! Verify contributors:"
echo "https://github.com/sup123-bhardwaj/SHL-Assignment"
echo "Should show ONLY @sup123-bhardwaj"
