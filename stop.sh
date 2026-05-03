#!/usr/bin/env bash

set -eu

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PID_FILE="$SCRIPT_DIR/logs/tg_panel_bot.pid"

cd "$SCRIPT_DIR"

STOPPED=0

if [ -f "$PID_FILE" ]; then
  PID="$(cat "$PID_FILE")"
  if [ -n "$PID" ] && kill -0 "$PID" >/dev/null 2>&1; then
    kill "$PID"
    echo "Stopped tg_panel_bot.py (PID $PID)"
    STOPPED=1
  fi
  rm -f "$PID_FILE"
fi

for PID in $(pgrep -f 'python3 bot/tg_panel_bot.py' || true); do
  kill "$PID"
  echo "Stopped tg_panel_bot.py (PID $PID)"
  STOPPED=1
done

if [ "$STOPPED" -eq 0 ]; then
  echo "tg_panel_bot.py is not running"
fi
