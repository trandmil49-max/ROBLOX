#!/usr/bin/env bash
# Prepares a GitHub runner.   bash gh/setup_env.sh [blender|noblender]
# Installs system + Python packages (with retries: the Ubuntu servers sometimes return 503) and, for "blender",
# downloads the newest Blender. Writes BLENDER=<path> to $GITHUB_ENV.
set -uo pipefail
WITH_BLENDER="${1:-blender}"
sudo sed -i 's#https\?://security.ubuntu.com#http://azure.archive.ubuntu.com#g; s#https\?://archive.ubuntu.com#http://azure.archive.ubuntu.com#g' /etc/apt/sources.list /etc/apt/sources.list.d/* 2>/dev/null || true
PKGS="ffmpeg xvfb xauth libgl1 libegl1 libglx-mesa0 libgl1-mesa-dri mesa-utils libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 fonts-dejavu-core fonts-noto-core"
ok=0
for i in 1 2 3 4 5 6; do
  if sudo apt-get update -qq && sudo apt-get install -y -qq --fix-missing -o Acquire::Retries=5 -o Acquire::http::Timeout=30 $PKGS; then ok=1; break; fi
  echo "apt failed (try $i), waiting 20s"; sleep 20
done
[ "$ok" = 1 ] || { echo "apt install failed"; exit 1; }
pipok=0
for i in 1 2 3 4; do
  if python3 -m pip install -q --disable-pip-version-check numpy scipy pillow opencv-python-headless soundfile pocketsphinx edge-tts requests; then pipok=1; break; fi
  echo "pip failed (try $i), waiting 15s"; sleep 15
done
[ "$pipok" = 1 ] || { echo "pip install failed"; exit 1; }
if [ "$WITH_BLENDER" = "blender" ]; then
  if ! ls ~/blender-cache/blender-*-linux-x64.tar.xz >/dev/null 2>&1; then sleep $((RANDOM % 40)); fi   # no cached download: do not hit blender.org with 20 machines in the same second
  SKIP="${BLENDER_SKIP:-0}"
  EXE=$(python3 gh/get_blender.py --skip "$SKIP") || exit 1
  echo "BLENDER=$EXE" >> "${GITHUB_ENV:-/dev/null}"
  export BLENDER="$EXE"
  "$EXE" --version | head -1
fi
