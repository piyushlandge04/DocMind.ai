#!/usr/bin/env bash
# ==============================================================================
# DocMind.AI — One-Command Startup Script
# Usage: ./start.sh
# ==============================================================================

set -e

# Find Python executable
if [ -d ".venv" ]; then
    PYTHON_BIN=".venv/bin/python"
elif [ -f "/opt/anaconda3/bin/python" ]; then
    PYTHON_BIN="/opt/anaconda3/bin/python"
elif command -v python3 &>/dev/null; then
    PYTHON_BIN="python3"
else
    PYTHON_BIN="python"
fi

echo "🚀 Starting DocMind.AI with $PYTHON_BIN..."
exec "$PYTHON_BIN" run.py
