# Teilauftrag B3 – Interview-Chat und Skill-Gap-Katalog für alle CLI-Agenten

> **Gesamtplan:** [Plan-Multi-Agent-und-Cross-Platform.md](Plan-Multi-Agent-und-Cross-Platform.md) · **Aufwand:** Mittel · **Abhängigkeiten:** B1

**Ziel:** Die bisherige v3.0-Sperre aufheben, durch die der **Interview-Chat im Cockpit** (`interview_coach.chat_senden`) und die **Katalog-Kursempfehlungen im Cockpit** (`skill_gap.erzeuge_empfehlungen`) ausschließlich im Modus `lokal` liefen – ab jetzt funktionieren beide auch mit `claude`, `codex`, `opencode`, `gemini` und `custom`. Die bestehenden interaktiven Terminal-Workflows (Coach-Schritte & Live-Kurssuche) bleiben parallel voll erhalten.

## Betroffene Dateien

- **Ändern:** `interview_coach.py` (`chat_senden()`, Modusprüfung, Kontextbudget pro Agententyp)
- **Ändern:** `skill_gap.py` (`erzeuge_empfehlungen()`, Modusprüfung, Status-Payload)
- **Ändern:** `tests/test_interview_chat.py` (erwartete Fehlermeldungen für `claude` anpassen + Tests für CLI-Agenten & `handoff` ergänzen)
- **Ändern:** `tests/test_skill_gap.py` (analog anpassen + Tests für CLI-Agenten & `handoff` ergänzen)

## Verhalten nach Modus

### 1. Interview-Chat im Cockpit (`interview_coach.chat_senden`)

| Modus | Verhalten |
|---|---|
| `lokal` | Unverändert über `lokale_ki.chat(nachrichten, schema=CHAT_SCHEMA)` (Ollama). |
| `claude`, `codex`, `opencode`, `gemini`, `custom` | Nutzt `ki_provider.chat_json(nachrichten, CHAT_SCHEMA)`. Dieselben Validierungen (`antwort` nicht leer, `vorschlaege` nur erlaubte Bereiche `einwand`/`frage`/`positionierung`/`notiz`), derselbe atomare Verlauf in `interview/chat_verlaeufe.json`, dieselbe manuelle „Übernehmen“-Freigabe in `interview/coaching_state.md`. |
| `handoff` | Keine stille Fehlermeldung, sondern klarer Hinweis: Coach-Prompt per Übergabe-Button kopieren oder auf einen CLI-Agenten / `lokal` wechseln. |
| `aus` | Unverändert abgelehnt mit Hinweis auf Einstellungen → KI. |

**Kontextbudget:** Für `lokal` bleibt das bisherige kompakte Qwen-Budget erhalten; für CLI-Agenten kann es großzügiger gewählt werden (oder identisch bleiben, solange die Kürzung weiterhin transparent gemeldet wird).

**Kein Datenverlust bei CLI-Fehlern:** Timeout, Exitcode ≠ 0 oder kaputtes JSON lassen `interview/chat_verlaeufe.json` und `interview/coaching_state.md` unverändert und melden die Ursache klar zurück.

### 2. Skill-Gap-Katalogempfehlungen im Cockpit (`skill_gap.erzeuge_empfehlungen`)

| Modus | Verhalten |
|---|---|
| `lokal` | Unverändert über `lokale_ki.chat_json(prompt, schema)`. |
| `claude`, `codex`, `opencode`, `gemini`, `custom` | Nutzt `ki_provider.chat_json([{"role": "user", "content": prompt}], schema)` (bzw. `ki_provider.frage_json`). **Derselbe Fakten-Check gegen erfundene Kurse/Links:** Anbieter, Kosten, Dauer, Anerkennung und URL werden ausschließlich aus `skill_gap_kurse.csv` oder den vom Nutzer eingefügten Treffern übernommen – nie ungeprüft aus der Agenten-Antwort! |
| `handoff` | Erzeugt auf Wunsch den Prompt für eine Live-Kurssuche zum Kopieren in Antigravity & Co.; keine stille Exception. |
| `aus` | Unverändert abgelehnt (Radar und manuelle Katalog-Einsicht bleiben nutzbar). |

**Zusätzliche Option:** Auf der Skill-Radar-Seite bleiben beide Wege für CLI-Agenten erreichbar:
- **Primär im Cockpit:** „Kurse aus Katalog empfehlen“ (läuft sofort mit dem aktiven CLI-Agenten oder `lokal`).
- **Optional im Terminal:** „Live-Kurssuche im Terminal starten“ (wie bisher `prompt_skill_gap_analyse.txt` über `oeffne_agent_im_terminal()`).

## Schnittstellen

- `interview_coach.chat_senden(daten: dict) -> dict` (unveränderte Signatur und Response-Struktur; ergänzt optional `"agent": modus` im Rückgabeobjekt)
- `skill_gap.erzeuge_empfehlungen(daten: dict | None = None) -> dict` (unveränderte Signatur und Response-Struktur; ergänzt `"agent": modus`)
- `skill_gap.status() -> dict` (gibt `ki.modus`, `ki.typ`, `ki.bereit` statt nur `ki.modus` zurück)

## Schritte

- [ ] **Step 1: Bestehende Tests aktualisieren & neue Tests ergänzen**
  - In `tests/test_interview_chat.py`:
    - `test_modus_aus_und_handoff_lehnen_ab`
    - `test_cli_agent_nutzt_ki_provider_chat_json_und_speichert_verlauf` (parametrisiert über `claude`, `codex`, `opencode`, `custom`)
    - `test_cli_fehler_veraendert_verlauf_und_state_nicht`
  - In `tests/test_skill_gap.py`:
    - `test_modus_aus_und_handoff_verweigern`
    - `test_cli_agent_nutzt_ki_provider_und_prueft_katalog_fakten` (erfundener Kurs vom CLI-Agenten wird genauso verworfen wie bei `lokal`!)
- [ ] **Step 2: Tests ausführen und Fehlschlagen bestätigen**
  Run: `python3 -m unittest tests/test_interview_chat.py tests/test_skill_gap.py -v`
  Expected: FAIL (alte Sperre `if modus == "claude"` greift noch)
- [ ] **Step 3: Sperren in `interview_coach.py` und `skill_gap.py` durch `ki_provider` ersetzen**
  - `interview_coach.chat_senden()`: prüft `modus == "aus"` / `modus == "handoff"`, routet `lokal` weiter über `lokale_ki.chat` (oder intern durch `ki_provider.chat_json`) und CLI-Modi über `ki_provider.chat_json`.
  - `skill_gap.erzeuge_empfehlungen()`: analog, ohne die bestehende Katalog-/URL-Validierung anzufassen.
  - `skill_gap.py`: bestehende Terminal-Option (`prompt_skill_gap_analyse.txt`) bleibt unangetastet.
- [ ] **Step 4: Tests ausführen**
  Run: `python3 -m unittest tests/test_interview_chat.py tests/test_skill_gap.py tests/test_interview_coach.py -v`
  Expected: PASS (alle grün).
- [ ] **Step 5: Commit** (`feat: enable cockpit interview chat and skill-gap recommendations for CLI agents`).

## Abnahme

- Interview-Chat und Katalog-Empfehlungen funktionieren im Cockpit mit `lokal`, `claude`, `codex`, `opencode`, `gemini` und `custom`.
- Der Fakten-Check gegen erfundene Kurse/Links und der atomare Schreibschutz greifen für **alle** Agenten.
- `handoff` und `aus` verhalten sich transparent ohne Datenverlust.
- Die Terminal-Schritte im Interview-Coach und die Live-Kurssuche bleiben für alle CLI-Agenten weiter nutzbar.
