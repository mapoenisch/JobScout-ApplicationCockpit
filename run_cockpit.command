#!/bin/bash
# JobScout Cockpit starten (Doppelklick im Finder / Terminal)
cd "$(dirname "$0")" || exit 1
PY="$(command -v python3 || true)"
if [ -z "$PY" ]; then
  echo "Fehler: python3 wurde nicht gefunden." >&2
  exit 1
fi
exec "$PY" jobscout_app.py
