#!/usr/bin/env bash
# Publishes final/video.mp4 as a GitHub release (download link, auto-deleted after 3 days) and tells the owner on Telegram.
set -euo pipefail
TAG="video-${GITHUB_RUN_ID}"
gh release delete "$TAG" --cleanup-tag -y >/dev/null 2>&1 || true
gh release create "$TAG" final/video.mp4 --title "Video $TAG" --notes "Rendered by run #${GITHUB_RUN_NUMBER}. Deleted automatically after 3 days."
export RELEASE_LINK="https://github.com/${GITHUB_REPOSITORY}/releases/download/${TAG}/video.mp4"
gh release list --limit 100 --json tagName,createdAt -q '.[] | select(.tagName|startswith("video-")) | select((now - (.createdAt|fromdateiso8601)) > 259200) | .tagName' | while read -r t; do gh release delete "$t" --cleanup-tag -y || true; done
python3 bot/finish.py final
