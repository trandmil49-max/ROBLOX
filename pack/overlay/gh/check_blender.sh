#!/usr/bin/env bash
# Proves that the newest Blender can draw on this machine; falls back to the previous version if it cannot.
# Writes blender_skip=<n> to $GITHUB_OUTPUT (the drawing machines use the same version) and BLENDER=<path> to $GITHUB_ENV.
set -uo pipefail
PINNED="${BLENDER_VERSION:-}"
if [ -n "$PINNED" ]; then TRIES=("$PINNED" ""); else TRIES=(""); fi
for TRY in "${TRIES[@]}"; do
 for SKIP in 0 1; do
  EXE=$(BLENDER_VERSION="$TRY" python3 gh/get_blender.py --skip "$SKIP") || continue
  echo "Blender candidate: $EXE"
  RES=$(LIBGL_ALWAYS_SOFTWARE=1 timeout 300 xvfb-run -a -s "-screen 0 1280x1024x24" "$EXE" -b --factory-startup --python gh/blender_test.py -- /tmp/bt.png 2>&1 | grep -E "BLENDER_(OK|FAIL)" | head -1)
  echo "$RES"
  if [[ "$RES" == BLENDER_OK* ]]; then
    echo "BLENDER=$EXE" >> "${GITHUB_ENV:-/dev/null}"
    echo "blender_skip=$SKIP" >> "${GITHUB_OUTPUT:-/dev/null}"
    echo "blender_ver=$(basename "$(dirname "$EXE")")" >> "${GITHUB_OUTPUT:-/dev/null}"
    echo "blender_info=$RES" >> "${GITHUB_OUTPUT:-/dev/null}"
    exit 0
  fi
 done
done
echo "No Blender version could draw on this machine"
exit 1
