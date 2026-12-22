#!/bin/bash
cd "$(dirname "$0")" || exit 1
PYTHON_BIN="python3"
if [ -x ".venv/bin/python3" ]; then
  PYTHON_BIN=".venv/bin/python3"
fi
DATEN_DIR=$("$PYTHON_BIN" -c 'import plattform; print(plattform.arbeits_ordner())') || exit 1
mkdir -p "$DATEN_DIR" || exit 1
"$PYTHON_BIN" job_scout.py >> "$DATEN_DIR/lauf.log" 2>&1
