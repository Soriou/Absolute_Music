#!/usr/bin/env bash
set -e

# Simple helper to create a venv, install requirements, and start the app (macOS / Linux)
# Usage: ./setup_and_run.sh [--host HOST] [--port PORT] [--no-debug]

PY=python3

# Create venv if missing
if [ ! -d "venv" ]; then
  $PY -m venv venv
fi

# Activate
source venv/bin/activate

# Ensure pip and deps
pip install --upgrade pip
pip install -r requirements.txt

# Forward all args to start.py so users can pass --host/--port/--no-debug
ARGS="$@"
if [ -z "$ARGS" ]; then
  echo "Starting Flask app (default: host=0.0.0.0 port=5000 debug=on). Use --no-debug to disable reloader."
else
  echo "Starting Flask app with args: $ARGS"
fi

$PY start.py $ARGS
