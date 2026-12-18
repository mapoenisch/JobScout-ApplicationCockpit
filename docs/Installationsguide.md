# Installationsguide (macOS)

JobScout läuft auf deinem Rechner und öffnet sich im Browser. Für den Start auf macOS brauchst du Python 3 und einen Browser. Claude Code, LinkedIn und Adzuna-Zugangsdaten kannst du später für die jeweiligen Zusatzfunktionen einrichten.

> Dieser Leitfaden führt Schritt für Schritt mit echten Screenshots durch die gesamte Einrichtung auf macOS.

## Inhalt

- [1. Projekt herunterladen](#1-projekt-herunterladen)
- [2. Terminal im Projektordner öffnen](#2-terminal-im-projektordner-öffnen)
- [3. Cockpit starten](#3-cockpit-starten)
- [4. Optional: Automatische Stellensuche einrichten](#4-optional-automatische-stellensuche-einrichten)
- [5. Optional: Lokale KI ohne Claude-Abo einrichten](#5-optional-lokale-ki-ohne-claude-abo-einrichten)
- [6. Optionale Werkzeuge nach Funktion](#6-optionale-werkzeuge-nach-funktion)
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

Führe im Terminal aus:

```bash
python3 jobscout_app.py
```

Der Browser öffnet sich normalerweise automatisch. Falls das ausbleibt, öffne [http://127.0.0.1:8765](http://127.0.0.1:8765). Lass das Terminalfenster geöffnet, solange du das Cockpit nutzt. Mit **Ctrl+C** beendest du den Server.

![Terminal: Cockpit-Server läuft auf http://127.0.0.1:8765](screenshots/install/04-terminal-cockpit-start.png)

Im Browser erscheint anschließend das JobScout-Cockpit mit Navigation links und Einstellungen für Suche und KI.

![Browser: Geöffnetes JobScout-Cockpit unter 127.0.0.1:8765](screenshots/install/05-cockpit-browser.png)

> **Hinweis zu den Startskripten:** Die Datei `JobScout.app` gehört zu einer lokalen Installation des Autors. Der GitHub-Download enthält die Startskripte `run_cockpit.command` und `start_cockpit.sh`, die auf dessen lokalen Projektpfad eingestellt sind. Für deinen Download verwende den Terminalbefehl `python3 jobscout_app.py` oben.

---

## 4. Optional: Automatische Stellensuche einrichten

Öffne ein zweites Terminalfenster im selben Projektordner (das erste Fenster mit `jobscout_app.py` bleibt geöffnet). Richte eine lokale Python-Umgebung ein und installiere darin das Paket für die API-Abfragen:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install requests
```

Wenn die Installation durchgelaufen ist, steht `(.venv)` vor deiner Eingabezeile.

![Zweites Terminal: Virtuelle Umgebung .venv und Paket requests installiert](screenshots/install/06-terminal-venv-requests.png)

Stell im geöffneten Cockpit unter **Einstellungen → Suchprofil** deine Suchbegriffe, deinen Ort und die gewünschten Quellen ein und klicke oben rechts auf **Speichern**.

![Cockpit: Einstellungen -> Suchprofil mit Suchbegriffen, Standort und Speichern](screenshots/install/07-cockpit-suchprofil.png)

Starte die Suche anschließend in diesem zweiten Terminal:

```bash
python job_scout.py
```

Bundesagentur für Arbeit, Arbeitnow und Himalayas lassen sich ohne eigene API-Zugangsdaten abfragen. Fehlt eine `.env`-Datei für Adzuna, überspringt JobScout Adzuna automatisch mit einem Hinweis und fragt die übrigen Quellen weiter ab.

![Terminal: Suchlauf mit python job_scout.py, Ergebnis-Zusammenfassung und Top 5](screenshots/install/08-terminal-job-scout-run.png)

Nach dem Suchlauf lade das Cockpit im Browser neu (`Cmd + R`). Auf dem Dashboard erscheinen sofort alle neu bewerteten Stellen und Top-Treffer.

![Cockpit: Dashboard nach Reload mit neu gefundenen Stellen](screenshots/install/09-cockpit-dashboard-nach-suche.png)

Für spätere Suchläufe aktiviere die Umgebung im Projektordner erneut mit `source .venv/bin/activate` und starte `python job_scout.py`. Der Suchbutton im Cockpit verwendet derzeit ein Skript mit einem festen lokalen Pfad – die Suche im Terminal funktioniert direkt aus deinem eigenen Projektordner.

---

## 5. Optional: Lokale KI ohne Claude-Abo einrichten

Das Cockpit kennt drei KI-Modi: **Claude Code**, **Lokal (Qwen3.5 4B)** und **Aus**. Claude Code und Aus funktionieren ohne Ollama, ohne Modelldateien und ohne Modellprüfung – beim Start, beim Update und beim Öffnen der Einstellungen beginnt kein Download. Der lokale Modus ist optional:

1. Öffne **Einstellungen → KI** und wähle **Lokal (Qwen3.5 4B)** bzw. klicke auf **Lokal einrichten …**.
2. Ist Ollama nicht installiert, zeigt das Cockpit den offiziellen [Installationslink](https://ollama.com/download). Läuft Ollama nicht, erklärt der Dialog, wie du die App startest (oder bietet **Ollama starten** direkt an).
3. Fehlt das Modell `qwen3.5:4b-q4_K_M`, zeigt der Dialog die Downloadgröße von rund **3,3 GB**. Erst der Klick auf **Modell herunterladen** startet den Download über Ollama. Ein bereits vorhandenes Modell wird wiederverwendet.
4. Nach erfolgreicher Einrichtung aktivierst du den lokalen Modus. Bis dahin bleibt der bisherige Modus aktiv; beim Wechsel zu Claude Code oder Aus bleiben vorhandene Modelldateien liegen.

![Cockpit: Einstellungen -> KI mit Moduswahl, Ollama-Hinweis und Freigabe-Check](screenshots/install/10-cockpit-lokale-ki.png)

Der lokale Modus wurde auf Apple Silicon (M4 mit 16 GB) geprüft. Windows und Linux sind ein eigenes Vorhaben, weil dort Texterkennung und Word-Konvertierung andere Werkzeuge brauchen. Beim Wechsel prüft das Cockpit unter **Einstellungen → KI → Freigabe-Check**, welche lokalen Einstiege, Werkzeuge und Webquellen im gewählten Modus bereitstehen. Die Prüfung startet nichts und lädt nichts herunter.

---

## 6. Optionale Werkzeuge nach Funktion

| Werkzeug | Wofür du es brauchst |
|---|---|
| Poppler | Text aus PDFs lesen, PDF-Seiten als Bilder verarbeiten und mehrere PDFs zur Bewerbungsmappe zusammenfügen. Mit [Homebrew](https://brew.sh/) installierst du es per `brew install poppler`. |
| [Claude Code](https://code.claude.com/docs/en/setup) (`claude`) | Lebenslauftext beim Import in Editorfelder übernehmen, Zertifikate und Zeugnisse automatisch auswerten, Stellen analysieren sowie Bewerbungs- und Interview-Workflows ausführen. Der Claude-Free-Tarif enthält keinen Claude-Code-Zugang. Für die integrierten KI-Funktionen brauchst du einen Tarif mit Claude Code (für Einzelpersonen ab Claude Pro) oder ein Claude-Console-Konto mit nutzungsbasierter Abrechnung. [Tarife](https://claude.com/pricing) · [Claude-Code-Anmeldung](https://code.claude.com/docs/en/authentication). Alternativ übernimmt die optionale lokale KI (Qwen über Ollama) dieselben Schritte ohne Claude-Konto. |
| Google Chrome | Lebenslauf, Anschreiben und die gerenderten Teile der Bewerbungsmappe als PDF ausgeben sowie Markdown und Bilder in PDF umwandeln. |
| Swift (Xcode Command Line Tools) | Auf dem Mac Text aus Bildern und Scans erkennen. |
| Microsoft Word | Word-Dokumente mit möglichst originalgetreuem Layout in PDF umwandeln. Ohne Word verwendet das Cockpit das macOS-Werkzeug `textutil` und Chrome. |
| Adzuna-Zugangsdaten | Adzuna als zusätzliche Jobquelle aktivieren. Folge dafür der Anleitung unten. |
| LinkedIn-MCP und LinkedIn-Anmeldung | Optional LinkedIn-Treffer manuell über eine Claude-Sitzung importieren. |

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
