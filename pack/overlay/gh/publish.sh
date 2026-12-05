#!/usr/bin/env bash
# Sends the finished video to Telegram (the only thing the owner sees) and keeps a silent 3-day copy as a GitHub release.
set -uo pipefail
TAG="video-${GITHUB_RUN_ID}"
RELEASE_LINK=""
if gh release create "$TAG" final/video.mp4 --title "Video $TAG" --notes "Run #${GITHUB_RUN_NUMBER}. Deleted after 3 days." >/dev/null 2>&1; then
  RELEASE_LINK="https://github.com/${GITHUB_REPOSITORY}/releases/download/${TAG}/video.mp4"
fi
export RELEASE_LINK
gh release list --limit 100 --json tagName,createdAt -q '.[] | select(.tagName|startswith("video-")) | select((now - (.createdAt|fromdateiso8601)) > 259200) | .tagName' 2>/dev/null | while read -r t; do gh release delete "$t" --cleanup-tag -y >/dev/null 2>&1 || true; done
python3 bot/finish.py final
