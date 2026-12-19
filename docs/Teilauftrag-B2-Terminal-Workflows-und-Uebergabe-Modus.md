# Teilauftrag B2 – Terminal-Workflows, Übergabe-Modus und `AGENTS.md`

> **Gesamtplan:** [Plan-Multi-Agent-und-Cross-Platform.md](Plan-Multi-Agent-und-Cross-Platform.md) · **Aufwand:** Mittel · **Abhängigkeiten:** A1, B1

**Ziel:** Interaktive Workflows (Bewerbungs-Workflow, Skill-Gap-Live-Suche, Interview-Coach-Schritte) vom festen `claude` + `osascript`-Aufruf lösen, den Übergabe-Modus für Antigravity & Co. (sowie Headless-Linux ohne Terminal) sauber ausbauen und mit `AGENTS.md` eine agentenübergreifende Arbeitsanleitung ins Repo legen.

## Betroffene Dateien

- **Erstellen:** `AGENTS.md` (kompakte Anleitung für Codex, OpenCode, Antigravity, Gemini CLI, Claude Code u. a.: Projektstruktur, `skills/`, Daten-Regeln `<<<DATEN … >>>`, `interview/coaching_state.md`, Fakten-Treue, keine Änderungen an persönlichen Daten ohne Freigabe)
- **Erstellen:** `tests/test_agent_terminal.py`
- **Ändern:** `jobscout_app.py`:
  - `oeffne_agent_im_terminal(prompt: str, kennung: str, modus: str | None = None) -> dict`
  - `oeffne_claude_im_terminal` bleibt als Alias auf `oeffne_agent_im_terminal` erhalten
  - Neue Routen: `POST /api/agent/bewerbung`, `POST /api/agent/workflow`, `GET /api/agent/status`
  - Bestehende Routen `/api/claude/bewerbung`, `/api/claude/workflow` bleiben als Aliase erhalten
- **Ändern:** `interview_coach.py` (`starte()` unverändert über `starte_fn`, liefert `gestartet`/`befehl`/`prompt_datei` sauber durch)
- **Ändern:** `run_bewerbungs_workflow.sh`, `run_skill_gap_analyse.sh` (relative Pfade `dirname "$0"`, optionaler Agenten-Parameter `${1:-claude}`) + optional `run_agent_workflow.py` (plattformübergreifender Starter für Windows/Linux/macOS)

## Verhalten von `oeffne_agent_im_terminal()`

1. Schreibt den Prompt wie bisher sicher per `plattform.pfad_in()` nach `.cockpit/prompt_<kennung>_<timestamp>.txt`.
2. Fragt `ki_provider.baue_interaktiv_cmd(modus, prompt_datei, prompt)` ab:
   - **Wenn `None` (z. B. `handoff` / Antigravity, `lokal`, `aus`, oder CLI fehlt):**
     Startet kein Terminal, gibt zurück:
     ```json
     {"ok": true, "gestartet": false, "modus": "handoff",
      "prompt_datei": ".cockpit/prompt_bewerbung_123.txt",
      "prompt": "...", "hinweis": "Prompt bereit – in Antigravity/deinen Agenten kopieren."}
     ```
   - **Wenn `cmd` vorhanden:**
     Ruft `plattform.oeffne_im_terminal(cmd, BASIS, prompt_datei)` auf.
     - Bei `gestartet: true` → `{"ok": true, "gestartet": true, "agent": modus, "terminal": "...", "prompt_datei": "..."}`.
     - Bei `gestartet: false` (z. B. Linux ohne GUI-Terminal) → ergänzt `befehl` und `prompt` zum Kopieren statt Fehler zu werfen.
3. **Hinweis für lange Prompts unter Windows:** Überschreitet der Prompt die Windows-Befehlszeilenlänge (~7.000 Zeichen), wird nur eine kurze Startanweisung mit Verweis auf `prompt_datei` als CLI-Argument übergeben („Lies die Datei `.cockpit/prompt_...txt` vollständig und führe den Auftrag darin aus“). Das funktioniert für `claude`, `codex`, `opencode`, `gemini` und `custom` gleichermaßen!

## Schritte

- [ ] **Step 1: `tests/test_agent_terminal.py` mit Fehlschlag-Tests anlegen**
  - `test_oeffne_agent_startet_codex_und_claude_ueber_plattform_adapter`
  - `test_handoff_startet_kein_terminal_und_liefert_prompt_datei`
  - `test_linux_ohne_terminal_liefert_kopierbaren_befehl`
  - `test_langer_prompt_verweist_auf_prompt_datei` (kein Überlauf der Windows-Argumentlänge)
  - `test_kennung_wird_auf_sichere_zeichen_reduziert` (kein Path Traversal)
  - `test_api_claude_routen_bleiben_alias_auf_agent`
- [ ] **Step 2: Tests ausführen und Fehlschlagen bestätigen**
  Run: `python3 -m unittest tests/test_agent_terminal.py -v`
  Expected: FAIL (`oeffne_agent_im_terminal` fehlt)
- [ ] **Step 3: `oeffne_agent_im_terminal()`, Routen und `run_agent_workflow.py` umsetzen**
  - Bestehende `_applescript_string` / `_shell_quote` in `jobscout_app.py` entfallen bzw. liegen sauber in `plattform.py`.
  - `run_bewerbungs_workflow.sh` und `run_skill_gap_analyse.sh` auf relative Pfade umstellen und optional den Agenten-Befehl (`claude`, `codex`, `opencode`, `gemini`) als `$1` akzeptieren.
- [ ] **Step 4: `AGENTS.md` im Repo-Wurzelverzeichnis anlegen**
  - Beschreibt kurz: Zweck von JobScout, Ordnerlayout (`skills/`, `bewerbungen/`, `interview/coaching_state.md`), Sicherheitsregeln (`<<<DATEN … >>>`, keine erfundenen Fakten, keine Änderungen ohne Freigabe) und Testbefehl (`python3 -m unittest`).
- [ ] **Step 5: Tests ausführen**
  Run: `python3 -m unittest tests/test_agent_terminal.py tests/test_interview_coach.py tests/test_bewerbungsablauf.py -v`
  Expected: PASS (alle grün).
- [ ] **Step 6: Commit** (`feat: generalize terminal workflows, add handoff mode and AGENTS.md`).

## Abnahme

- Kein `osascript`-Aufruf mehr in `jobscout_app.py`.
- Im Modus `handoff` (z. B. für Antigravity) entsteht eine Prompt-Datei + Rückgabe zum Kopieren ohne Prozessstart.
- Alte Routen `/api/claude/*` funktionieren weiter.
- `run_bewerbungs_workflow.sh` und `run_skill_gap_analyse.sh` enthalten keine hardcodierten `/Users/marcpoenisch/...`-Pfade mehr.
