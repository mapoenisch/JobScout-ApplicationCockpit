#!/usr/bin/env bash
# Orca-Automation: startet einen Builder-Agenten, wenn ein offener PR
# Review-Befunde auf dem aktuellen Head-Commit oder fehlgeschlagene Checks hat.
#
# Aufruf:  bash .orca/autofix.sh
# Dry-Run: DRY_RUN=1 bash .orca/autofix.sh
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"

ORCA="${ORCA_CLI_COMMAND:-$(command -v orca || echo /Applications/Orca.app/Contents/Resources/bin/orca)}"
AGENT="${AUTOFIX_AGENT:-opencode}"
MODEL="${AUTOFIX_MODEL:-opencode/subq-savant-1.4-free}"
MAX_ROUNDS="${AUTOFIX_MAX_ROUNDS:-3}"
DRY_RUN="${DRY_RUN:-0}"
LOCK_DIR=".orca/autofix.lock"
STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/orca-autofix"
STATE_FILE="$STATE_DIR/state.json"

mkdir -p .orca "$STATE_DIR"
[ -f "$STATE_FILE" ] || echo '{}' > "$STATE_FILE"

# Kein paralleler Lauf
if ! mkdir "$LOCK_DIR" 2>/dev/null; then
  echo "Autofix läuft bereits – übersprungen."
  exit 0
fi
trap 'rmdir "$LOCK_DIR" 2>/dev/null || true' EXIT

REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)

# Aufräumen: Autofix-Worktrees zu gemergten oder geschlossenen PRs entfernen
cleanup_closed_worktrees() {
  local wt_id wt_name n state pr_states
  pr_states=$(gh pr list --state all --limit 1000 --json number,state \
    | jq -r '.[] | "\(.number) \(.state)"')
  if [ -z "$pr_states" ]; then
    echo "PR-Status nicht ladbar – überspringe Aufräumen."
    return
  fi

  while IFS=$'\t' read -r wt_id wt_name; do
    [[ $wt_name =~ ^autofix-pr-([0-9]+)$ ]] || continue
    n=${BASH_REMATCH[1]}
    state=$(awk -v n="$n" '$1 == n {print $2}' <<<"$pr_states")

    case "$state" in
      MERGED|CLOSED|"")
        echo "PR #$n (${state:-nicht mehr vorhanden}) – räume Worktree $wt_name ab."
        if [ "$DRY_RUN" = "1" ]; then
          echo "  [dry-run] $ORCA worktree rm --worktree id:$wt_id --force --json"
        elif "$ORCA" worktree rm --worktree "id:$wt_id" --force --json >/dev/null 2>&1; then
          jq --arg n "$n" 'del(.[$n])' "$STATE_FILE" > "$STATE_FILE.tmp" && mv "$STATE_FILE.tmp" "$STATE_FILE"
        else
          echo "  Abräumen fehlgeschlagen – nächster Versuch beim nächsten Lauf."
        fi
        ;;
    esac
  done < <("$ORCA" worktree list --json \
    | jq -r '.result.worktrees[] | select(.displayName | startswith("autofix-pr-")) | [.id, .displayName] | @tsv')
}

cleanup_closed_worktrees

# Aufräumen: Autofix-Worktrees zu gemergten/geschlossenen PRs entfernen
"$ORCA" worktree list --json \
| jq -r '.result.worktrees[] | select(.displayName | startswith("autofix-pr-")) | [.id, .displayName] | @tsv' \
| while IFS=$'\t' read -r wt_id wt_name; do
    n="${wt_name#autofix-pr-}"
    pr_state=$(gh pr view "$n" --json state -q .state 2>/dev/null || echo "UNKNOWN")
    case "$pr_state" in
      MERGED|CLOSED)
        if [ "$DRY_RUN" = "1" ]; then
          echo "[dry-run] PR #$n ist $pr_state – würde Worktree $wt_name entfernen"
        else
          echo "PR #$n ist $pr_state – entferne Worktree $wt_name"
          "$ORCA" worktree rm --worktree "id:$wt_id" --force --json \
            || echo "Konnte Worktree $wt_name nicht entfernen"
          jq --arg n "$n" 'del(.[$n])' "$STATE_FILE" > "$STATE_FILE.tmp" \
            && mv "$STATE_FILE.tmp" "$STATE_FILE"
        fi
        ;;
    esac
  done

gh pr list --state open --limit 50 \
  --json number,headRefName,headRefOid,isDraft,isCrossRepository,labels \
| jq -c '.[] | select(.isDraft == false and .isCrossRepository == false)' \
| while read -r pr; do
    n=$(jq -r .number <<<"$pr")
    branch=$(jq -r .headRefName <<<"$pr")
    head=$(jq -r .headRefOid <<<"$pr")

    # Opt-out per Label
    if jq -e 'any(.labels[]; .name == "autofix-paused")' <<<"$pr" >/dev/null; then
      continue
    fi

    # Für diesen Head-Commit schon gestartet?
    if [ "$(jq -r --arg n "$n" '.[$n].launchedFor // ""' "$STATE_FILE")" = "$head" ]; then
      continue
    fi

    # Runden zählen (Commits mit [autofix]-Prefix)
    rounds=$(gh pr view "$n" --json commits \
      --jq '[.commits[].messageHeadline] | map(select(startswith("[autofix]"))) | length')
    if [ "$rounds" -ge "$MAX_ROUNDS" ]; then
      continue
    fi

    # Befunde auf dem aktuellen Head-Commit?
    comments=$(gh api "repos/$REPO/pulls/$n/comments" --paginate \
      | jq -s --arg h "$head" '[.[][] | select(.commit_id == $h)] | length')
    changes=$(gh api "repos/$REPO/pulls/$n/reviews" --paginate \
      | jq -s --arg h "$head" '[.[][] | select(.commit_id == $h and .state == "CHANGES_REQUESTED")] | length')
    failed=$(gh pr checks "$n" --json state \
      --jq '[.[] | select(.state == "FAILURE")] | length' 2>/dev/null) || failed=0

    if [ $((comments + changes + failed)) -eq 0 ]; then
      continue
    fi

    prompt="PR #$n ($branch) im Repo $REPO hat auf Commit $head:
- $comments Review-Kommentar(e)
- $changes Changes-Requested-Review(s)
- $failed fehlgeschlagene Check(s)

Vorgehen:
1. Stelle sicher, dass der PR-Branch ausgecheckt ist (git fetch origin $branch && git switch $branch).
2. Behebe nur substanzielle Befunde; Style-Nits ignorieren.
3. Tests laufen lassen.
4. Commit mit Prefix \"[autofix]\" und Push auf origin/$branch.
5. Bei Unsicherheit nichts ändern und begründen."

    echo "PR #$n: Runde $((rounds + 1))/$MAX_ROUNDS – starte Builder ($AGENT / $MODEL)"

    if [ "$DRY_RUN" = "1" ]; then
      echo "[dry-run] $ORCA worktree create --name autofix-pr-$n --no-parent --agent $AGENT --model $MODEL ..."
      continue
    fi

    # Existierenden Worktree für diesen PR-Branch wiederverwenden, sonst neu anlegen
    wt_id=$("$ORCA" worktree list --json \
      | jq -r --arg b "$branch" '.result.worktrees[] | select(.branch == $b and .isArchived == false) | .id' \
      | head -1)
    if [ -z "$wt_id" ]; then
      wt_id=$("$ORCA" worktree list --json \
        | jq -r --arg w "autofix-pr-$n" '.result.worktrees[] | select(.displayName == $w and .isArchived == false) | .id' \
        | head -1)
    fi

    if [ -n "$wt_id" ]; then
      "$ORCA" agent launch --agent "$AGENT" --model "$MODEL" \
        --worktree "id:$wt_id" --prompt "$prompt" --json
    else
      "$ORCA" worktree create --name "autofix-pr-$n" --no-parent \
        --agent "$AGENT" --model "$MODEL" \
        --reference "https://github.com/$REPO/pull/$n" \
        --prompt "$prompt" --json
    fi

    jq --arg n "$n" --arg h "$head" \
      '.[$n] = {launchedFor: $h, launchedAt: (now | todate)}' \
      "$STATE_FILE" > "$STATE_FILE.tmp" && mv "$STATE_FILE.tmp" "$STATE_FILE"
  done
