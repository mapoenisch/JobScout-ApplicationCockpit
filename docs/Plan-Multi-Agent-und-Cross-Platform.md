# JobScout Multi-Agent & Cross-Platform (macOS, Windows, Linux)

> **Für agentische Umsetzer:** Erforderlicher Sub-Skill für die Ausführung: `superpowers:subagent-driven-development` (empfohlen) oder `superpowers:executing-plans`. Jeder Teilauftrag ist als eigener PR geplant und nutzt Checkbox-Schritte (`- [ ]`).

**Ziel:** Das JobScout-Bewerbungscockpit ohne Bezahlabo-Zwang und ohne feste Claude- oder macOS-Bindung mit weiteren KI-Agenten (`claude`, `codex`, `opencode`, `gemini`, eigener CLI-Befehl, Übergabe-Modus für Antigravity & Co., sowie `lokal` und `aus`) und auf macOS, Windows sowie Linux betreibbar machen – inklusive Interview-Chat und Skill-Gap-Katalogempfehlungen im Cockpit für alle CLI-Agenten.

**Architektur:** Zwei neue, schlanke Standardbibliothek-Module entkoppeln die bisherigen Direktzugriffe: `plattform.py` bündelt Betriebssystem-Unterschiede (PATH, Werkzeugsuche, Datei/Ordner/Terminal öffnen, Python-venv, Ollama, Benachrichtigungen) und `ki_provider.py` bündelt alle KI- und Agenten-Aufrufe (Registry, Headless-JSON, Mehrrunden-Chat, Datei-/Textübergabe, interaktiver Startbefehl). Bestehende Datenformate und `einstellungen.json` mit `"ki": {"modus": "claude"}` bleiben abwärtskompatibel.

**Tech-Stack:** Python 3.10+ (reine Standardbibliothek, kein `pip install` für den Kern), Vanilla JS/HTML/CSS im Cockpit, `unittest`, optionale externe Werkzeuge (Poppler, Chrome/Edge/Chromium, Ollama, LibreOffice, Tesseract, Agenten-CLIs).

---

## Global Constraints

- **Keine neuen Pflicht-Abhängigkeiten:** Der Kern von `jobscout_app.py`, `plattform.py` und `ki_provider.py` nutzt ausschließlich die Python-Standardbibliothek.
- **Keine automatischen Downloads oder Installationen:** Weder beim Start noch beim Status-Check noch beim Moduswechsel wird etwas heruntergeladen oder installiert.
- **Keine `shell=True`-Ausführung** für dynamische Daten oder benutzerdefinierte Agenten-Befehle (`custom`); Argumente werden als Liste an `subprocess.run` / `Popen` übergeben.
- **Abwärtskompatibilität:** Eine fehlende oder alte `einstellungen.json` (`{"ki": {"modus": "claude"}}`) verhält sich weiterhin wie bisher (Standard: `claude`). Bestehende Routen `/api/claude/bewerbung` und `/api/claude/workflow` bleiben als Aliase erhalten.
- **Sicherheit vor Komfort:** Die Freigabeliste in `oeffne_datei()` und `sicher_in()` bleibt strikt aktiv (auf Windows zusätzlich Case-Insensitivity und Laufwerksbuchstaben prüfen).
- **Antwort-/Prompt-Schutz:** `<<<DATEN … >>>`-Markierungen und der Fakten-Check in `cv_editor.py`, `cv_formulieren.py`, `interview_coach.py` und `skill_gap.py` gelten für **jeden** Agenten identisch.
- **Geprüfte CLI-Flags:** Die Standard-Adapter nutzen die im Projektumfeld verifizierten Flags von `claude`, `codex exec`, `opencode run` und `gemini`; keine erfundenen Optionen.
- **Kein Referenzieren von `~/.claude/skills`:** Alle Cockpit-Skills liegen im Repo unter `skills/` (bestehender Test in `tests/test_cv_formulieren.py` bleibt grün).

## Gewählte Variante & Abwägung

| Variante | Beschreibung | Abwägung |
|---|---|---|
| **A) Agenten-CLIs + eigener Befehl + Übergabe-Modus (gewählt)** | Adapter für `claude`, `codex`, `opencode`, `gemini`, einen frei konfigurierbaren CLI-Befehl (`custom`) und einen ehrlichen Übergabe-Modus (`handoff`: Prompt-Datei + Zwischenablage) für IDE-/Desktop-Agenten ohne stabiles Headless-CLI wie Antigravity. Zusätzlich werden Interview-Chat und Skill-Gap-Katalogempfehlungen im Cockpit für alle CLI-Agenten geöffnet. | Zero-Dependency bleibt erhalten, keine API-Key-Verwaltung oder Abrechnungslogik nötig, deckt sowohl Terminal- als auch IDE-Agenten sauber ab. |
| B) Wie A + direkte Provider-APIs (OpenAI/Anthropic/Gemini/OpenRouter) | Ergänzt HTTP-Clients gegen Cloud-APIs. | Stabilere Headless-Aufrufe, aber neue Schlüsselverwaltung, Kosten-/Datenschutz-Hinweise und deutlich höherer Pflegeaufwand. Bewusst nicht Teil dieses Plans; `ki_provider.py` hält die Schnittstelle aber offen für einen späteren Ausbau. |

## Aufwand & Reihenfolge (Teilaufträge)

Jeder Teilauftrag ist als eigener PR umsetzbar und unabhängig testbar. Aufwandsstufen im Verhältnis zueinander:

| Teilauftrag | Bereich | Aufwand | Hängt ab von | Kern-Ergebnis / Abnahme |
|---|---|---|---|---|
| **[A1 – Plattform-Adapter & Dateizugriffe](Teilauftrag-A1-Plattform-Adapter-und-Dateizugriffe.md)** | Cross-Platform | Mittel | – | `plattform.py` ersetzt alle direkten `osascript`/`open`/macOS-`PATH`/`.venv/bin`-Stellen; `oeffne_datei`, Python-Suche, Chrome-Suche, Ollama-Erkennung und Benachrichtigungen arbeiten auf macOS, Windows und Linux. |
| **[A2 – Word, OCR & Miniaturen](Teilauftrag-A2-Word-OCR-und-Miniaturen-Cross-Platform.md)** | Cross-Platform | Mittel | A1 | Word → PDF via LibreOffice oder stdlib-`.docx`-Fallback (auf macOS weiterhin zuerst Word/textutil), OCR via Tesseract (auf macOS weiterhin zuerst Vision), Bild-Miniaturen ohne `sips`-Zwang. |
| **[B1 – Agenten-Adapter & Konfiguration](Teilauftrag-B1-Agenten-Adapter-und-Konfiguration.md)** | Multi-Agent | Mittel–Hoch | A1 (besser nach A2) | `ki_provider.py` kapselt `claude`, `codex`, `opencode`, `gemini`, `custom`, `handoff`, `lokal`, `aus`. `analyse.py`, `cv_editor.py`, `unterlagen.py` und `cv_formulieren.py` sprechen nur noch mit `ki_provider`. |
| **[B2 – Terminal-Workflows & Übergabe-Modus](Teilauftrag-B2-Terminal-Workflows-und-Uebergabe-Modus.md)** | Multi-Agent | Mittel | A1, B1 | `oeffne_agent_im_terminal()` startet den gewählten CLI-Agenten im System-Terminal (oder liefert Prompt + Kopierbefehl bei `handoff`/Headless-Linux). `AGENTS.md` dokumentiert den Einstieg für alle Agenten; Startskripte werden portabel. |
| **[B3 – Chat & Katalog-Empfehlungen für CLI-Agenten](Teilauftrag-B3-Chat-und-Katalog-fuer-CLI-Agenten.md)** | Multi-Agent | Mittel | B1 | `interview_coach.chat_senden()` und `skill_gap.erzeuge_empfehlungen()` funktionieren im Cockpit mit **allen** CLI-Agenten (nicht mehr nur `lokal`). Bestehende Terminal-Workflows bleiben erhalten. |
| **[C1 – UI, Freigabe-Check, CI & Doku](Teilauftrag-C1-UI-Freigabe-CI-und-Doku.md)** | Abschluss | Mittel | A1–B3 | Agenten- und plattformneutrale Texte/Einstellungen im Cockpit, aktualisierter `freigabe.py`-Check, GitHub-Actions-CI-Matrix (`ubuntu`/`windows`), lokale macOS-Prüfung, Doku für macOS, Windows, Linux & alle Agenten. |

```mermaid
flowchart LR
    A1["A1: plattform.py & Basis"] --> A2["A2: Word, OCR, Miniaturen"]
    A1 --> B1["B1: ki_provider.py & Headless"]
    A2 -.->|"bessere PDF/Scan-Texte"| B1
    B1 --> B2["B2: Terminal-Workflows & Handoff"]
    B1 --> B3["B3: Chat & Skill-Gap im Cockpit"]
    A2 --> C1["C1: UI, Freigabe, CI & Doku"]
    B2 --> C1
    B3 --> C1
```

**Parallelisierbarkeit:** Nach `A1` können `A2` und `B1` parallel laufen. Nach `B1` können `B2` und `B3` parallel laufen. `C1` bündelt am Ende den Stand.

## Bewertete Risiken & Review Focus

Die fünf Fehlerklassen, die im Alltag am ehesten zuschlagen (jede ist als Test im zuständigen Teilauftrag verankert):

1. **Windows-Pfade mit Leerzeichen, Backslashes oder anderem Laufwerksbuchstaben** in `sicher_in()`, `oeffne_datei()` und beim Terminal-Start → Case-Insensitivity/`os.path.normcase`, sicheres Quoting pro Plattform (`plattform.py`).
2. **CLI-Agent hängt im Headless-Modus** (z. B. wartet auf Vertrauensabfrage, interaktive Bestätigung oder liest `stdin` nicht) → `timeout`, `stdin=DEVNULL` bzw. explizite Übergabe, Read-only-/Plan-Flags (`--sandbox read-only`, `--approval-mode plan`, `--standalone --archived`) und klare Fehlermeldung bei Timeout/Exitcode ≠ 0 (`ki_provider.py`).
3. **PDFs/Scans für Nicht-Claude-Agenten** (`codex exec` unterstützt `-i` für Bilder, keine PDFs; `gemini`/`opencode` arbeiten zuverlässiger mit vorab extrahiertem Text) → Zentrale `datei_zu_json()`-Pipeline extrahiert Text vorab per `dokument_text()`; nur wenn ein Agent es unterstützt (oder `claude` Read / `codex -i` bei Bildern), geht die Datei direkt mit.
4. **Abweichende oder kaputte JSON-Antworten** (JSONL-Streaming bei `codex`/`opencode`, Markdown-Codefences, leere Antwort) → Striktes Auslesen pro Adapter + gemeinsames `_json_aus_antwort()` + Schema-Validierung in `interview_coach` / `skill_gap` / `cv_editor`; bei Fehler werden keine Daten überschrieben.
5. **Headless-Linux oder Desktop ohne erkanntes Terminal** bzw. **fehlendes Poppler/LibreOffice/Tesseract** → Kein Crash, sondern strukturierte Rückgabe (`modus: "handoff"`, Prompt-Datei + kopierbarer Befehl bzw. verständlicher plattformbezogener Installationshinweis statt `brew install poppler`).

## Prüfstrategie (ohne eigenes Windows/Linux-Gerät)

1. **Lokal (macOS):** `python3 -m unittest discover -s tests` führt die gesamte Testsuite auf dem Mac aus. Unit-Tests mit `sys.platform`-/PATH-/`subprocess`-Mocks decken Windows- und Linux-Zweige in `tests/test_plattform.py`, `tests/test_dokumente_cross_platform.py`, `tests/test_ki_provider.py`, `tests/test_interview_chat.py` und `tests/test_skill_gap.py` ab.
2. **Automatisiert in CI (Teilauftrag C1):** Eine GitHub-Actions-Matrix (`ubuntu-latest`, `windows-latest`) prüft die gesamte Python-Testsuite ohne externe CLIs oder Downloads, inklusive echter Pfad-, `sicher_in`- und Launcher-Tests unter Windows. Die ursprünglich geplanten macOS-Runner wurden nach wiederholt abgebrochenen Warteschlangen durch die lokale macOS-Prüfung ersetzt.
3. **Manueller Stichproben-Check (macOS):** Mit den lokal installierten CLIs (`claude`, `codex`, `opencode`, `gemini`) je einmal einen Headless-Zertifikatstest, einen Interview-Chat-Turn und eine Katalog-Empfehlung prüfen; Ergebnisse knapp im PR festhalten.
