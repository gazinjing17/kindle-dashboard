#!/bin/sh
# FIRST-TEST script for the Kindle. It downloads the dashboard picture once and
# draws it on the screen once. It does NOT stop the Kindle's normal software,
# so touching the screen or waiting will bring the normal Kindle screen back.
# That is intentional: it is the safe way to prove the download + drawing work.
#
# EDIT the URL below, then copy this file to the "documents" folder on the Kindle.

URL="https://YOUR-USERNAME.github.io/YOUR-REPO/YOUR-IMAGE-NAME.png"

FBINK=/mnt/us/libkh/bin/fbink
OUT=/tmp/dashboard.png
LOG=/mnt/us/dashboard-test.log

{
  echo "== $(date) =="
  echo "fbink present: $([ -x "$FBINK" ] && echo yes || echo NO)"

  rm -f "$OUT"
  if command -v curl >/dev/null 2>&1; then
    echo "using curl"
    curl -fsSL -o "$OUT" "$URL" || curl -fsSLk -o "$OUT" "$URL"
  else
    echo "using wget"
    wget -q -O "$OUT" "$URL" || wget -q --no-check-certificate -O "$OUT" "$URL"
  fi
  echo "download exit: $?"
  ls -l "$OUT" 2>&1

  if [ -s "$OUT" ]; then
    "$FBINK" -c -f -g file="$OUT"
    echo "fbink exit: $?"
  else
    echo "NO IMAGE DOWNLOADED"
  fi
} >> "$LOG" 2>&1
