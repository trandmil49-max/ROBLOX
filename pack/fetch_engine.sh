#!/usr/bin/env bash
# Gets the Town Story Engine (MIT licence) at the exact commit written in pack/engine.txt and lays our own files
# (pack/update-*.tar.gz, applied in name order) over it. Re-running is safe.
set -euo pipefail
read -r REPO SHA < pack/engine.txt
mkdir -p ~/engine-cache
TAR=~/engine-cache/engine-$SHA.tar.gz
if [ ! -s "$TAR" ]; then
  ok=0
  for i in 1 2 3 4 5; do
    if curl -fsSL --retry 3 --retry-delay 5 -o "$TAR" "https://codeload.github.com/$REPO/tar.gz/$SHA"; then ok=1; break; fi
    echo "download failed (try $i)"; sleep 10
  done
  if [ "$ok" != 1 ]; then
    rm -f "$TAR"
    if ls pack/base.tar.xz.part-* >/dev/null 2>&1; then cat pack/base.tar.xz.part-* | tar -xJ; echo "used the engine copy stored in pack/"; ok=2
    else echo "could not download the engine from github.com/$REPO"; exit 1; fi
  fi
fi
[ -s "$TAR" ] && tar -xzf "$TAR" --strip-components=1
for u in $(ls pack/update-*.tar.gz 2>/dev/null | sort); do tar -xzf "$u"; echo "applied $u"; done
