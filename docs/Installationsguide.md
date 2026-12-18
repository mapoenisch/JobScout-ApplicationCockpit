# Installationsguide (macOS, Windows & Linux)

JobScout läuft auf deinem Rechner und öffnet sich im Browser. Für den Start brauchst du Python 3.10+ und einen Browser (Chrome, Chromium, Edge oder Brave). KI-Agenten, LinkedIn und Adzuna-Zugangsdaten kannst du später für die jeweiligen Zusatzfunktionen einrichten.

> Die Screenshots unten zeigen die Einrichtung auf macOS; die Schritte im Browser sind auf Windows und Linux identisch.

## Inhalt

- [1. Projekt herunterladen](#1-projekt-herunterladen)
- [2. Terminal im Projektordner öffnen](#2-terminal-im-projektordner-öffnen)
- [3. Cockpit starten](#3-cockpit-starten)
- [4. Stellensuche direkt im Cockpit starten](#4-stellensuche-direkt-im-cockpit-starten)
- [5. Optional: Lokale KI ohne Cloud-Abo einrichten](#5-optional-lokale-ki-ohne-cloud-abo-einrichten)
- [6. Unterstützte KI-Agenten & optionale Werkzeuge](#6-unterstützte-ki-agenten--optionale-werkzeuge)
- [7. Optional: Adzuna-Zugang beantragen und einrichten](#7-optional-adzuna-zugang-beantragen-und-einrichten)

---

## 1. Projekt herunterladen

1. Klicke oben auf der GitHub-Seite auf **Code** und dann auf **Download ZIP**.

![GitHub-Repository: Code-Button und Download ZIP](screenshots/install/01-github-download.png)

2. Öffne die ZIP-Datei im Finder (der entpackte Ordner heißt `JobScout-ApplicationCockpit-master`). Verschiebe den entpackten Ordner bei Bedarf an einen Ort, an dem du ihn behalten möchtest. Im Ordner muss die Datei `jobscout_app.py` liegen.

![Finder: Entpackter Projektordner mit jobscout_app.py](screenshots/install/02-finder-ordner.png)

---

## 2. Terminal im Projektordner öffnen

1. Öffne auf dem Mac die App **Terminal** über Spotlight (`Cmd + Leertaste`, dann `Terminal`).
2. Tippe `cd` mit einem Leerzeichen dahinter. Ziehe den entpackten **Ordner** aus dem Finder ins Terminal und drücke Enter. So übernimmt das Terminal den Ordnerpfad auch dann, wenn er Leerzeichen enthält.
3. Gib `python3 --version` ein. Falls der Befehl fehlt oder du eine aktuelle Python-Version brauchst, installiere [Python 3 für macOS](https://www.python.org/downloads/macos/) und öffne das Terminal anschließend erneut im Projektordner.

![Terminal: Projektordner per cd öffnen und Python-3-Version prüfen](screenshots/install/03-terminal-python-version.png)

---

## 3. Cockpit starten

**macOS:**
```bash
python3 jobscout_app.py
```
Alternativ per Doppelklick auf `run_cockpit.command`.

**Windows:**
```bat
py -3 jobscout_app.py
```
Alternativ per Doppelklick auf `start_cockpit.bat`.

**Linux:**
```bash
python3 jobscout_app.py
```

Der Browser öffnet sich normalerweise automatisch. Falls das ausbleibt, öffne [http://127.0.0.1:8765](http://127.0.0.1:8765). Lass das Terminalfenster geöffnet, solange du das Cockpit nutzt. Mit **Ctrl+C** beendest du den Server.

![Terminal: Cockpit-Server läuft auf http://127.0.0.1:8765](screenshots/install/04-terminal-cockpit-start.png)

Im Browser erscheint anschließend das JobScout-Cockpit mit Navigation links und Einstellungen für Suche und KI.

![Browser: Geöffnetes JobScout-Cockpit unter 127.0.0.1:8765](screenshots/install/05-cockpit-browser.png)

> **Hinweis zu den Startskripten:** `run_cockpit.command` (macOS), `start_cockpit.sh` (macOS/Linux) und `start_cockpit.bat` (Windows) liegen portabel im Projektordner und starten den Server über Python 3. Alternativ funktioniert auf allen Systemen der direkte Terminalbefehl oben (`python3 jobscout_app.py` bzw. `py -3 jobscout_app.py`). Die Datei `JobScout.app` gehört zu einer lokalen macOS-Installation des Autors.

---

## 4. Stellensuche direkt im Cockpit starten

Stell im geöffneten Cockpit unter **Einstellungen → Suchprofil** deine Suchbegriffe, deinen Ort und die gewünschten Quellen ein. Klicke anschließend auf **Speichern & Suche starten** – oder nutze jederzeit **Neue Stellen suchen** in der Seitenleiste, **Neu suchen** auf dem Dashboard bzw. **Neue Suche starten** unter **Stellen**.

![Cockpit: Einstellungen -> Suchprofil mit Suchbegriffen, Standort und Speichern](screenshots/install/07-cockpit-suchprofil.png)

Das Cockpit führt die Suche direkt aus deinem Projektordner im Hintergrund aus – ohne zweites Terminalfenster, ohne `.venv` und ohne zusätzliche Paket-Installation. Bundesagentur für Arbeit, Arbeitnow und Himalayas lassen sich ohne eigene API-Zugangsdaten abfragen.

Sobald der Suchlauf fertig ist, aktualisiert sich die Ansicht automatisch und zeigt alle neu bewerteten Stellen und Top-Treffer auf dem Dashboard.

![Cockpit: Dashboard nach Suchlauf mit neu gefundenen Stellen](screenshots/install/09-cockpit-dashboard-nach-suche.png)

> **Optional für die Kommandozeile:** Falls du den Suchlauf lieber im Terminal verfolgen möchtest, kannst du im Projektordner jederzeit `python3 job_scout.py` ausführen (und das Live-Log unter **Automatisierungen → Job-Scraping → Log anzeigen** einsehen).

---

## 5. Optional: Lokale KI ohne Cloud-Abo einrichten

Das Cockpit unterstützt acht KI-Modi (siehe [Abschnitt 6](#6-unterstützte-ki-agenten--optionale-werkzeuge)): fünf CLI-Agenten (**Claude Code**, **Codex CLI**, **OpenCode**, **Gemini CLI**, **Eigener CLI-Agent**), den Übergabe-Modus (**Übergabe / Handoff** für Antigravity & IDE-Agenten), **Lokal (Qwen3.5 4B)** und **Aus**. Alle CLI-Agenten, Übergabe und Aus funktionieren ohne Ollama, ohne Modelldateien und ohne Modellprüfung – beim Start, beim Update und beim Öffnen der Einstellungen beginnt kein Download. Der lokale Modus ist optional:

1. Öffne **Einstellungen → KI** und wähle **Lokal (Qwen3.5 4B)** bzw. klicke auf **Lokal einrichten …**.
2. Ist Ollama nicht installiert, zeigt das Cockpit den offiziellen [Installationslink](https://ollama.com/download). Läuft Ollama nicht, erklärt der Dialog, wie du die App startest (oder bietet **Ollama starten** direkt an).
3. Fehlt das Modell `qwen3.5:4b-q4_K_M`, zeigt der Dialog die Downloadgröße von rund **3,3 GB**. Erst der Klick auf **Modell herunterladen** startet den Download über Ollama. Ein bereits vorhandenes Modell wird wiederverwendet.
4. Nach erfolgreicher Einrichtung aktivierst du den lokalen Modus. Bis dahin bleibt der bisherige Modus aktiv; beim Wechsel zu einem CLI-Agenten, Übergabe oder Aus bleiben vorhandene Modelldateien liegen.

![Cockpit: Einstellungen -> KI mit Moduswahl, Ollama-Hinweis und Freigabe-Check](screenshots/install/10-cockpit-lokale-ki.png)

Der lokale Modus wurde auf Apple Silicon (M4 mit 16 GB) geprüft; auf Windows und Linux nutzt das Cockpit passende Fallbacks für Texterkennung (`tesseract`), Word-Konvertierung (`libreoffice`) und PDF-Export (Chrome/Chromium/Edge). Beim Wechsel prüft das Cockpit unter **Einstellungen → KI → Freigabe-Check**, welche Einstiege, Werkzeuge und Webquellen im gewählten Modus und Betriebssystem bereitstehen. Die Prüfung startet nichts und lädt nichts herunter.

---

## 6. Unterstützte KI-Agenten & optionale Werkzeuge

### KI-Agenten (Einstellungen → KI)

| Modus | Typ | Beschreibung |
|---|---|---|
| **Claude Code** (`claude`) | CLI | Headless- & Terminal-Workflows, Datei-Read & Web-Fetch |
| **Codex CLI** (`codex`) | CLI | OpenAI Codex CLI (inkl. Bild-Eingabe) |
| **OpenCode** (`opencode`) | CLI | OpenCode CLI (headless & Terminal) |
| **Gemini CLI** (`gemini`) | CLI | Google Gemini CLI (headless & Terminal) |
| **Eigener CLI-Agent** (`custom`) | CLI | Konfigurierbare Argumentliste (`custom_cmd`, `custom_interactive_cmd`) |
| **Übergabe (`handoff`)** | Übergabe | Für **Antigravity** & IDE-Agenten: Prompt-Datei unter `.cockpit/` + Kopier-Dialog |
| **Lokal (Qwen3.5 4B)** (`lokal`) | Lokal | Ollama auf deinem Rechner – ohne Cloud-Konto |
| **Aus** (`aus`) | Manuell | Keine KI-Aufrufe |

### Optionale Werkzeuge pro Betriebssystem

| Werkzeug | Wofür du es brauchst | macOS | Windows | Linux |
|---|---|---|---|---|
| **Poppler** (`pdftotext`) | Text aus PDFs lesen, PDF-Seiten rendern, Mappe zusammenfügen | `brew install poppler` | `winget install oschwartz10612.Poppler` | `sudo apt install poppler-utils` |
| **Chrome / Chromium / Edge** | Lebenslauf, Anschreiben und Bewerbungsmappe als PDF ausgeben | `brew install --cask google-chrome` | `winget install Google.Chrome` | `sudo apt install chromium` |
| **LibreOffice** | Word-Dateien (`.doc`/`.docx`) zuverlässig in PDF umwandeln | `brew install --cask libreoffice` | `winget install TheDocumentFoundation.LibreOffice` | `sudo apt install libreoffice` |
| **Tesseract OCR** | Text aus Bildern und Scans erkennen (macOS nutzt alternativ Vision/Xcode CLT) | `brew install tesseract tesseract-lang` | `winget install UB-Mannheim.TesseractOCR` | `sudo apt install tesseract-ocr tesseract-ocr-deu` |
| **Ollama** | Lokales Sprachmodell (Qwen3.5 4B) ohne Cloud-Abo | `brew install --cask ollama` | `winget install Ollama.Ollama` | `curl -fsSL https://ollama.com/install.sh \| sh` |

**Transparente Grenzen:**
- **Word-Dateien:** `.docx` wird auf allen Systemen auch ohne LibreOffice gelesen; für altes `.doc` und originalgetreuen Word→PDF-Export ist LibreOffice (oder Microsoft Word auf macOS) erforderlich.
- **Scans & Bilder:** Ohne Tesseract (bzw. Vision auf macOS) erfolgt keine lokale Texterkennung.
- **Live-Websuche:** Im lokalen und im Katalog-Modus kommen Kursempfehlungen aus `skill_gap_kurse.csv`. Für Live-Webrecherche den Terminal-Workflow eines CLI-Agenten nutzen.
- **Adzuna-Zugangsdaten:** Schalten Adzuna als zusätzliche Jobquelle frei (siehe Abschnitt 7).

---

## 7. Optional: Adzuna-Zugang beantragen und einrichten

1. Öffne die [Registrierung im Adzuna-Entwicklerportal](https://developer.adzuna.com/signup). Lege dort ein Entwicklerkonto mit Benutzername, E-Mail und Passwort an.
2. Gib die auf dich zutreffenden Angaben zu **Organisation/Gruppe** und **Website** an. Für deine persönliche Stellensuche im lokalen Cockpit wähle bei **Your application of the Adzuna API** den Eintrag **Personal job search**. Bei **Average Monthly Visitors** passt für diese lokale Nutzung **N/A**. Bei **Primary Geographic Market** wähle für Stellen in Deutschland **Europe**. Das Feld **Primary Industry** ist optional. Lies die Nutzungsbedingungen und sende das Formular ab. Falls Adzuna eine Bestätigung per E-Mail schickt, folge dem Link darin.

![Adzuna-Entwicklerportal: Pflichtfelder im Registrierungsformular](screenshots/install/11-adzuna-signup.png)

3. Melde dich über [Login im Entwicklerportal](https://developer.adzuna.com/login) an. Dort findest du den Zugang zum API-Dashboard. Kopiere die beiden getrennten Werte **Application ID** (`app_id`) und **Application Key** (`app_key`). Die [Adzuna-Übersicht](https://developer.adzuna.com/overview) erklärt, wofür die beiden Werte bei API-Abfragen stehen.
4. Öffne ein Terminal im Projektordner, also neben `job_scout.py`. Gib `nano .env` ein. Füge diese zwei Zeilen ein und ersetze nur die Werte hinter dem Gleichheitszeichen durch deine echten Zugangsdaten:

```dotenv
ADZUNA_APP_ID=DEINE_APP_ID
ADZUNA_APP_KEY=DEIN_APP_KEY
```

Verwende keine Anführungszeichen. Speichere mit **Ctrl+O** und **Enter**. Mit **Ctrl+X** schließt du den Editor. Der Punkt am Anfang macht `.env` im Finder standardmäßig unsichtbar. Lass die Datei lokal und teile den Schlüssel nicht.

![Terminal: nano .env mit ADZUNA_APP_ID, ADZUNA_APP_KEY und Tastenkürzeln](screenshots/install/12-terminal-nano-env.png)

5. Prüfe unter **Einstellungen → Suchprofil**, dass Adzuna aktiv ist. Starte die Suche im Terminal wie in Schritt 4 des Schnellstarts (`python job_scout.py`). JobScout lädt `.env` beim Start der Suche. Fehlt einer der beiden Werte, überspringt es Adzuna und fragt die übrigen aktivierten Quellen weiter ab.
