#!/bin/bash
set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR" || exit 1
AGENT="${1:-claude}"
if [ -n "$JOBSCOUT_DATA_DIR" ]; then
  exec python3 run_agent_workflow.py bewerbung "$AGENT"
fi
PROMPT_FILE="prompt_bewerbungs_workflow.txt"

case "$AGENT" in
  claude|codex)
    exec "$AGENT" "$(cat "$PROMPT_FILE")"
    ;;
  gemini)
    exec gemini -i "$(cat "$PROMPT_FILE")"
    ;;
  opencode)
    exec opencode
    ;;
  *)
    echo "Unbekannter Agent: $AGENT (erlaubt: claude, codex, opencode, gemini)" >&2
    exit 1
    ;;
esac
