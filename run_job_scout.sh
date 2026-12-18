#!/bin/bash
cd "$(dirname "$0")" || exit 1
PYTHON_BIN="python3"
if [ -x ".venv/bin/python3" ]; then
  PYTHON_BIN=".venv/bin/python3"
fi
"$PYTHON_BIN" job_scout.py >> lauf.log 2>&1
