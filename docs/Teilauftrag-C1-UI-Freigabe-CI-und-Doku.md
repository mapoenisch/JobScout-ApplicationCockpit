# Teilauftrag C1 – Oberfläche, Freigabe-Check, CI-Matrix und Dokumentation

> **Gesamtplan:** [Plan-Multi-Agent-und-Cross-Platform.md](Plan-Multi-Agent-und-Cross-Platform.md) · **Aufwand:** Mittel · **Abhängigkeiten:** A1, A2, B1, B2, B3

**Ziel:** Alle sichtbaren Texte und Einstellungen im Cockpit agenten- und plattformneutral machen, den Freigabe-Check auf die neuen Modi und Betriebssysteme umstellen, eine GitHub-Actions-Testmatrix (`ubuntu`/`windows`) und lokale macOS-Prüfung ergänzen und die Dokumentation für macOS, Windows, Linux sowie alle unterstützten Agenten abschließen.

## Betroffene Dateien

- **Erstellen:** `.github/workflows/tests.yml` (CI-Matrix für `ubuntu-latest` und `windows-latest` mit Python 3.11 & 3.12, führt `python -m unittest discover -s tests -v` aus — ohne Ollama/Downloads/Agenten-CLIs!)
- **Ändern:** `freigabe.py` & `tests/test_freigabe.py`
  - Prüft aktiven Agenten aus `ki_provider.agent_info()` statt nur `claude` / `lokal` / `aus`.
  - Meldet bei `handoff` klar „Prompt-Übergabe bereit (Antigravity / IDE-Agenten)“.
  - Zeigt für `poppler`, `ocr`, `word`/LibreOffice, `chrome` und `ollama` plattformbezogene Next-Steps aus `plattform.hinweis_install(...)` statt fest `brew install poppler` / `Xcode Command Line Tools` / `/Applications/Microsoft Word.app`.
  - Interview-Chat und Skill-Gap-Katalogempfehlungen gelten für alle CLI-Agenten und `lokal` als im Cockpit verfügbar (bei `handoff`: Hinweis auf Übergabe-Prompt).
- **Ändern:** `app/einstellungen.js`
  - KI-Modus-Auswahl zeigt die Agenten übersichtlich (CLI-Agenten mit erkanntem Status: installiert / fehlt, `custom` mit Feldern für Befehl + interaktiven Befehl, `handoff` für Antigravity/IDE-Agenten, `lokal` wie bisher mit Ollama-Dialog, `aus`).
  - Optionales Feld `Modell` für CLI-Agenten (leer = Agenten-Standard).
  - Plattformneutrale Beschriftungen (`Desktop-Mitteilung ab Score` statt `macOS-Mitteilung ab Score`, `auf diesem Rechner` statt `auf diesem Mac`).
- **Ändern:** `app/app.js` & `app/analyse.js`
  - Alle hartcodierten `"Claude"` / `"Claude Code"`-Labels durch den aktiven Agentennamen (`kiName()`) ersetzen.
  - `"Im Finder zeigen"` → plattformabhängig (`Im Finder zeigen` auf macOS, `Im Explorer zeigen` auf Windows, `Im Ordner zeigen` auf Linux) über `GET /api/status` → `os`.
  - Gemeinsamer Übergabe-Dialog (`zeigeHandoffDialog(r)`): Wenn `/api/agent/bewerbung`, `/api/agent/workflow` oder `/api/interview/start` `gestartet: false` zurückgibt (bei `handoff` oder Linux ohne Terminal), zeigt das Cockpit Prompt-Dateipfad, optional den CLI-Befehl und einen **„Prompt kopieren“**-Button (`navigator.clipboard.writeText`).
  - Skill-Radar-Seite: zeigt für CLI-Agenten sowohl **„Kurse aus Katalog empfehlen“** (im Cockpit) als auch **„Live-Kurssuche im Terminal“** (optional).
  - Interview-Seite: Chat ist für `lokal` **und** alle CLI-Agenten aktiv; bei `handoff` erscheint ein kurzer Übergabe-Hinweis mit Prompt-Button.
- **Ändern:** `README.md`, `docs/Installationsguide.md` (macOS + Windows + Linux Schnellstart, Tabelle der unterstützten Agenten inkl. Antigravity-Übergabe-Modus, optionale Werkzeuge pro OS: Poppler, Chrome/Edge, LibreOffice, Tesseract, Ollama).
- **Prüfen:** `tests/test_cv_formulieren.py` (weiterhin kein `.claude/skills`-Verweis im Repo).

## Schritte

- [ ] **Step 1: `freigabe.py` und `tests/test_freigabe.py` anpassen**
  - Tests für `codex` (fehlt / vorhanden), `handoff`, `custom` (leerer Befehl = `fehlt`), sowie Windows-/Linux-Installationshinweise hinzufügen.
  - Run: `python3 -m unittest tests/test_freigabe.py -v`
- [ ] **Step 2: Frontend (`app/einstellungen.js`, `app/app.js`, `app/analyse.js`) umstellen**
  - Nur die bestehenden UI-Muster/CSS-Klassen weiterverwenden (`ki-option`, `hinweis`, `dialog`, `btn`, `chip`).
  - `/api/status` liefert zusätzlich `os: plattform.os_name()` und `agenten: ki_provider.alle_agenten_status()`.
  - Kein automatischer Status-Start oder Download beim Öffnen von Einstellungen → KI.
- [ ] **Step 3: GitHub-Actions-CI-Matrix anlegen (`.github/workflows/tests.yml`)**
  - Matrix: `os: [ubuntu-latest, windows-latest]`, `python-version: ["3.11", "3.12"]`.
  - Einziger Schritt nach Checkout/Setup: `python -m unittest discover -s tests -v`.
  - Tests, die optionale System-Tools voraussetzen (z. B. `test_cv_formulieren.py` mit Chrome), sind bereits mit `skipUnless` geschützt.
- [ ] **Step 4: Dokumentation aktualisieren (`README.md`, `docs/Installationsguide.md`)**
  - Schnellstart-Abschnitte für **macOS**, **Windows** (`start_cockpit.bat` / `py -3 jobscout_app.py`) und **Linux** (`python3 jobscout_app.py`).
  - Agenten-Übersicht (Claude Code, Codex CLI, OpenCode, Gemini CLI, eigener Befehl, Antigravity/IDE-Übergabe, Lokal/Ollama, Aus).
  - Transparente Grenzen: Word-Dateien ohne LibreOffice (`.doc` braucht LibreOffice), Scans ohne Tesseract/Vision, Live-Websuche im Katalog-Modus.
- [ ] **Step 5: Gesamte Testsuite lokal & Syntaxcheck JS ausführen**
  Run: `python3 -m unittest discover -s tests -v && node --check app/app.js && node --check app/analyse.js && node --check app/einstellungen.js`
  Expected: PASS (alle Python-Tests grün, keine JS-Syntaxfehler).
- [ ] **Step 6: Commit** (`feat: update cockpit UI, readiness check, CI matrix, and docs for multi-agent cross-platform`).

## Abnahme

- Im Cockpit lassen sich `claude`, `codex`, `opencode`, `gemini`, `custom`, `handoff`, `lokal` und `aus` auswählen und prüfen.
- Bei `handoff` (Antigravity & Co.) und auf Linux ohne GUI-Terminal erscheint der Übergabe-Dialog mit kopierbarem Prompt und Dateipfad.
- `freigabe.py` nennt keine macOS-spezifischen `brew`/Xcode-Anweisungen mehr auf Windows oder Linux.
- Die GitHub-Actions-Matrix läuft auf `ubuntu-latest` und `windows-latest` grün. Die vollständige Testsuite besteht zusätzlich lokal auf macOS.

Die ursprünglich mit C1 eingeführten macOS-Runner wurden im Rahmen von T3 (PR #38) aus der automatischen Matrix entfernt, weil GitHub beide macOS-Jobs vor Testbeginn abgebrochen hatte.
