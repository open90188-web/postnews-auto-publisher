#!/usr/bin/env bash

set -eu

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

cd "$SCRIPT_DIR"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 is not installed."
  exit 1
fi

mkdir -p data logs

echo "Using Python: $(python3 --version)"
echo "Installing Python dependencies..."
python3 -m pip install -r requirements.txt

echo "Installing Playwright Chromium..."
python3 -m playwright install chromium

if [ ! -f data/config.json ]; then
  if [ -f config.example.json ]; then
    cp config.example.json data/config.json
    echo "Created data/config.json from config.example.json"
  else
    echo "Warning: config.example.json not found; data/config.json was not created."
  fi
fi

if [ ! -f data/posted_log.json ]; then
  printf '[]\n' > data/posted_log.json
fi

echo
echo "Install complete."
echo "Next steps:"
echo "1. Run: python3 init_config.py"
echo "2. Start bot: bash start.sh"
echo "3. Check status: bash status.sh"
