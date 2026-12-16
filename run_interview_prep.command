#!/bin/bash
# Interview-Workspace im JobScout-Cockpit öffnen.
# Ersetzt die alte Interview-Prep (ein Briefing-Dokument) durch den
# Interview-Coach (skills/interview-coach-cockpitversion).
cd "/Users/marcpoenisch/Projekte/JobScout" || exit 1
URL="http://127.0.0.1:${JOBSCOUT_PORT:-8765}"

if ! /usr/bin/curl -sf -o /dev/null --max-time 1 "$URL/api/status"; then
  echo "Das JobScout-Cockpit läuft nicht."
  read -p "Jetzt starten? [j/N] " JA
  [ "$JA" = "j" ] || exit 1
  mkdir -p .cockpit
  nohup python3 jobscout_app.py --kein-browser > .cockpit/server.log 2>&1 &
  for i in $(seq 1 20); do
    /usr/bin/curl -sf -o /dev/null --max-time 1 "$URL/api/status" && break
    sleep 0.3
  done
fi

open "$URL/#interview"
