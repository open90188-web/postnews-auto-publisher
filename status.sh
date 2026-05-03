#!/usr/bin/env bash

set -eu

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PID_FILE="$SCRIPT_DIR/logs/tg_panel_bot.pid"
LOG_FILE="$SCRIPT_DIR/logs/tg_panel_bot.log"

cd "$SCRIPT_DIR"

RUNNING_PID=""

if [ -f "$PID_FILE" ]; then
  PID="$(cat "$PID_FILE")"
  if [ -n "$PID" ] && kill -0 "$PID" >/dev/null 2>&1; then
    RUNNING_PID="$PID"
  else
    rm -f "$PID_FILE"
  fi
fi

if [ -z "$RUNNING_PID" ]; then
  RUNNING_PID="$(pgrep -f 'python3 bot/tg_panel_bot.py' | head -n 1 || true)"
  if [ -n "$RUNNING_PID" ]; then
    mkdir -p logs
    echo "$RUNNING_PID" > "$PID_FILE"
  fi
fi

if [ -n "$RUNNING_PID" ]; then
  echo "tg_panel_bot.py is running with PID $RUNNING_PID"
else
  echo "tg_panel_bot.py is not running"
fi

echo
echo "Recent log lines:"
if [ -f "$LOG_FILE" ]; then
  tail -n 30 "$LOG_FILE"
else
  echo "No log file yet: $LOG_FILE"
fi
