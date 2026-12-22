#!/bin/bash
# Startet das JobScout Cockpit (falls nicht schon aktiv) und öffnet es im Browser.
cd "$(dirname "$0")" || exit 1
PORT="${JOBSCOUT_PORT:-8766}"
export JOBSCOUT_PORT="$PORT"
URL="http://127.0.0.1:$PORT"
PY="$(command -v python3 || true)"
if [ -z "$PY" ]; then
  echo "Fehler: python3 wurde nicht gefunden." >&2
  exit 1
fi
CURL="$(command -v curl || true)"
check_status() {
  if [ -n "$CURL" ]; then
    "$CURL" -sf -o /dev/null --max-time 1 "$URL/api/status"
  else
    "$PY" -c "import urllib.request; urllib.request.urlopen('$URL/api/status', timeout=1)" >/dev/null 2>&1
  fi
}
if ! check_status; then
  DATEN_DIR=$("$PY" -c 'import plattform; print(plattform.arbeits_ordner())') || exit 1
  mkdir -p "$DATEN_DIR/.cockpit" || exit 1
  nohup "$PY" jobscout_app.py --kein-browser > "$DATEN_DIR/.cockpit/server.log" 2>&1 &
  for _ in $(seq 1 20); do
    check_status && break
    sleep 0.3
  done
fi
if command -v open >/dev/null 2>&1; then
  open "$URL"
elif command -v xdg-open >/dev/null 2>&1; then
  xdg-open "$URL" >/dev/null 2>&1 &
else
  echo "JobScout Cockpit läuft unter: $URL"
fi
