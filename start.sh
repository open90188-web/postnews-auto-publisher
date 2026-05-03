#!/usr/bin/env bash

set -eu

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PID_FILE="$SCRIPT_DIR/logs/tg_panel_bot.pid"
LOG_FILE="$SCRIPT_DIR/logs/tg_panel_bot.log"

cd "$SCRIPT_DIR"
mkdir -p logs data

if [ -f "$PID_FILE" ]; then
  EXISTING_PID="$(cat "$PID_FILE")"
  if [ -n "$EXISTING_PID" ] && kill -0 "$EXISTING_PID" >/dev/null 2>&1; then
    echo "tg_panel_bot.py is already running with PID $EXISTING_PID"
    exit 0
  fi
  rm -f "$PID_FILE"
fi

RUNNING_PID="$(pgrep -f 'python3 bot/tg_panel_bot.py' | head -n 1 || true)"
if [ -n "$RUNNING_PID" ]; then
  echo "$RUNNING_PID" > "$PID_FILE"
  echo "tg_panel_bot.py is already running with PID $RUNNING_PID"
  exit 0
fi

nohup python3 bot/tg_panel_bot.py >> "$LOG_FILE" 2>&1 &
BOT_PID=$!
echo "$BOT_PID" > "$PID_FILE"

sleep 1

if kill -0 "$BOT_PID" >/dev/null 2>&1; then
  echo "Started tg_panel_bot.py with PID $BOT_PID"
  echo "Log file: $LOG_FILE"
  exit 0
fi

rm -f "$PID_FILE"
echo "Failed to start tg_panel_bot.py"
exit 1
