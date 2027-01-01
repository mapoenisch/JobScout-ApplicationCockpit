# JobScout 🔍

Ein lokales Bewerbungs-Cockpit: JobScout sammelt Stellenanzeigen aus mehreren
Job-APIs, bewertet sie per regelbasiertem Scoring gegen ein persönliches Profil
und begleitet den ganzen Bewerbungsprozess – vom Lebenslauf über Zertifikate und
Zeugnisse bis zur fertigen Bewerbungsmappe als PDF.

Entstanden als persönliches Projekt während meiner Weiterbildung zum
**Digital Sales Manager**. Die Scoring-Logik folgt demselben Prinzip wie Lead
Scoring in CRM-Systemen (HubSpot, Salesforce), nur angewendet auf
Stellenanzeigen statt Leads.

![Dashboard](docs/screenshots/01-dashboard.png)

> Alle Screenshots zeigen erfundene Demo-Daten („Max Mustermann“).

---

## Inhalt

- [Neu in Version 3.0](#neu-in-version-30)
- [Schnellstart](#schnellstart)
  - [Bebilderter Installationsguide (macOS)](docs/Installationsguide.md)
  - [Lokale KI ohne Claude-Abo einrichten](#optional-lokale-ki-ohne-claude-abo-einrichten)
  - [Adzuna-Zugang beantragen und einrichten](#optional-adzuna-zugang-beantragen-und-einrichten)
- [Funktionen im Überblick](#funktionen-im-überblick)
- [Lokales Modell und Claude Code im Vergleich](#lokales-modell-und-claude-code-im-vergleich)
- [Jobquellen](#jobquellen)
- [Cockpit – alle Seiten im Detail](#cockpit--alle-seiten-im-detail)
- [Kommandozeile & Skripte](#kommandozeile--skripte)
- [Dateien & Datenschutz](#dateien--datenschutz)
- [Architektur & Tech-Stack](#architektur--tech-stack)
- [Tests](#tests)

---

## Neu in Version 3.0

- **Multi-Agent & Cross-Platform:** Unterstützt neben Claude Code auch Codex CLI,
  OpenCode, Gemini CLI, eigene CLI-Befehle, einen Übergabe-Modus (`handoff`) für
  Antigravity & andere IDE-Agenten, die lokale KI (Qwen3.5 4B über Ollama) und
  den manuellen Modus (`aus`) – lauffähig auf **macOS**, **Windows** und **Linux**.
- **KI ohne Bezahlabo:** Qwen läuft nach dem einmaligen Download lokal auf deinem
  Rechner. Der Modelldownload startet erst nach ausdrücklichem Klick
- **Dokumente lokal auswerten:** Zertifikate, Lebensläufe, mehrseitige Scans und
  Arbeitszeugnisse importieren, prüfen und übernehmen
- **Analyse und Entwürfe lokal:** Stellenanalyse, CV-Vorschläge und Anschreiben
  im Cockpit erstellen und bearbeiten
- **Interview-Coaching im Cockpit:** Chat mit gespeichertem Verlauf je
  Bewerbung, nach einem Neustart fortsetzbar
- **Kompletter Bewerbungsablauf lokal:** von der ausgewählten Stelle bis zur
  Bewerbungsmappe, dazu Skill-Gap-Analyse mit Kursempfehlungen
- **Freigabe-Check:** zeigt unter Einstellungen → KI, welche Einstiege, Werkzeuge
  und Webquellen im gewählten Modus bereitstehen
- **Modellvergleich dokumentiert:**
  [Lokales Modell und Claude Code im Vergleich](#lokales-modell-und-claude-code-im-vergleich)
  mit Stichprobe und Grenzen der lokalen Ergebnisse

Alle Änderungen stehen in den
[Releases](https://github.com/mapoenisch/JobScout-ApplicationCockpit/releases).

---

## Schnellstart

> **Neu hier?** Im **[bebilderten Installationsguide (macOS)](docs/Installationsguide.md)** findest du jeden Schritt vom GitHub-Download bis zur ersten Stellensuche mit markierten Screenshots.

JobScout läuft auf deinem Rechner. Für macOS (Apple Silicon) und Windows gibt es
einen Desktop-Build mit eingebettetem Python und eigenem Fenster. Die Pakete
werden im GitHub-Actions-Workflow **Desktop-Pakete** erstellt. Hinweise zum
[Desktop-Build, zur Datenübernahme und Installation](docs/auftraege/T10-Desktop-App.md).

Alternativ öffnet sich JobScout beim Start aus dem Projektordner im Browser.
Für diesen Start brauchst du Python 3 und einen Browser. Claude Code, LinkedIn und
Adzuna-Zugangsdaten kannst du später für die jeweiligen Zusatzfunktionen
einrichten.

### 1. Projekt herunterladen

1. Klicke oben auf der GitHub-Seite auf **Code** und dann auf **Download ZIP**.
2. Öffne die ZIP-Datei im Finder. Verschiebe den entpackten Ordner bei Bedarf
   an einen Ort, an dem du ihn behalten möchtest. Im Ordner muss die Datei
   `jobscout_app.py` liegen.

### 2. Terminal im Projektordner öffnen

1. Öffne auf dem Mac die App **Terminal** über Spotlight.
2. Tippe `cd` mit einem Leerzeichen dahinter. Ziehe den entpackten **Ordner**
   aus dem Finder ins Terminal und drücke Enter. So übernimmt das Terminal
   den Ordnerpfad auch dann, wenn er Leerzeichen enthält.
3. Gib `python3 --version` ein. Falls der Befehl fehlt oder du eine aktuelle
   Python-Version brauchst, installiere [Python 3 für macOS](https://www.python.org/downloads/macos/)
   und öffne das Terminal anschließend erneut im Projektordner.

### 3. Cockpit starten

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

Der Browser öffnet sich normalerweise automatisch. Falls das ausbleibt,
öffne [http://127.0.0.1:8765](http://127.0.0.1:8765). Lass das Terminalfenster
geöffnet, solange du das Cockpit nutzt. Mit **Ctrl+C** beendest du den Server.

### Datenordner und Sicherungen

In der Desktop-App kannst du beim ersten Start **Vorhandene Daten übernehmen**
wählen. Unter **Einstellungen → Datensicherung** lässt sich die Auswahl für den
nächsten Start erneut öffnen. Die App kopiert den gewählten alten Ordner geprüft
in einen neuen Bestand und zeigt dir den aktiven Pfad. [Desktop-Anleitung](docs/auftraege/T10-Desktop-App.md)


**Vor einem Git-Update beim Start aus dem Projekt:** Beende JobScout und externe
Workflows. Führe im bisherigen Projektordner `python3 datenverwaltung.py update-kopie`
aus (Windows: `py -3 datenverwaltung.py update-kopie`). Dies kopiert die aktiven
Projektdateien einschließlich des Trackers in einen neuen Nachbarordner. Die Kopie
enthält auch persönliche Daten und ggf. Zugangsdaten. Prüfe Ziel und Dateianzahl.
Bei getrenntem Datenordner verwende zusätzlich `--quelle "Pfad zum aktiven Ordner"`.
Bei Platzmangel oder einem belegten Ziel wähle mit `--ziel` einen neuen, privaten
Ordner außerhalb des Projekts. Aktualisiere erst nach erfolgreicher Prüfung.

Enthält die Kopie einen Tracker, merkt sich JobScout den Zielpfad lokal in
`.jobscout-sicherungen/.update-kopie` im bisherigen Datenordner. Fehlt dort
später der Tracker, zeigt **Einstellungen → Datensicherung** den Pfad an und
das Cockpit blockiert neue Einträge. Prüfe den Ordner vor der Übernahme.
Verschobene und mit älteren Versionen erstellte Kopien musst du selbst lokalisieren.

Auch beim Überspringen dieser Version zuerst den bisherigen Datenordner extern
kopieren. Eine spätere Entfernung der CSV aus Git kann sie beim Update löschen.
Bei lokalen Konflikten den alten Checkout behalten und die neue Version getrennt
starten. Wähle die geprüfte Kopie über `JOBSCOUT_DATA_DIR` oder die Datenübernahme
der Desktop-App. Bei zwei Beständen prüfe beide getrennt und wähle den richtigen.
**Vor dem Wechsel auf eine ältere Version:** Sobald die CSV aus Git entfernt ist,
überschreibt `git checkout` oder `git switch` auf einen älteren Stand den lokalen
Tracker **ohne Warnung** mit der alten Fassung. Neuere Einträge gehen dabei verloren.
Lege deshalb auch vor jedem Zurückwechseln eine `update-kopie` an oder starte die
ältere Version in einem getrennten Ordner.

Frühere Commits können weiterhin Tracker-Inhalte enthalten. Bis zur getrennten
Freigabe der Entfernung bleibt die bisherige CSV versioniert. Vor einem Commit
die vorgemerkten Dateien kontrollieren und nur Programmdateien aufnehmen.

Beim Start aus dem Projekt bleiben die Daten im Projektordner. In den Einstellungen
unter **Datensicherung** kannst du lokale Sicherungen erstellen und wiederherstellen.
Vor der Wiederherstellung wird der aktuelle Datenstand zusätzlich gesichert.
Beende zuvor laufende Suchen und externe Agenten-Workflows. Die Sicherungen liegen
im Unterordner `.jobscout-sicherungen` und enthalten auch persönliche Daten sowie
gegebenenfalls Zugangsdaten aus der `.env`.

Für die getrennte Ablage kannst du bei beendetem Cockpit deine Daten kopieren:

```bash
python3 datenverwaltung.py umziehen
```

Der Befehl kopiert in den plattformüblichen Datenordner und prüft Anzahl, Größe
und Prüfsummen der Dateien. Die Originaldaten bleiben erhalten. Der Zielordner
darf noch nicht existieren. Du kannst einen anderen Zielordner mit `--ziel` wählen.

| System | Standard-Datenordner |
| --- | --- |
| macOS | `~/Library/Application Support/JobScout` |
| Windows | `%APPDATA%\JobScout` |
| Linux | `~/.local/share/jobscout` (bzw. `$XDG_DATA_HOME/jobscout`) |

Setze beim nächsten Start die Umgebungsvariable `JOBSCOUT_DATA_DIR` auf den
gewählten Datenordner. Beispiel für macOS:

```bash
JOBSCOUT_DATA_DIR="$HOME/Library/Application Support/JobScout" python3 jobscout_app.py
```

Unter Windows in PowerShell:

```powershell
$env:JOBSCOUT_DATA_DIR = "$env:APPDATA\JobScout"
py -3 jobscout_app.py
```

### Unterstützte KI-Agenten & Modi

Unter **Einstellungen → KI** wählst du jederzeit, welches Werkzeug KI-Aktionen ausführt. Der Wechsel lädt nichts herunter und startet keinen Hintergrunddienst:

| Modus | Typ | Hinweis |
|---|---|---|
| **Claude Code** (`claude`) | CLI | Headless- & Terminal-Workflows, Datei-Read & Web-Fetch |
| **Codex CLI** (`codex`) | CLI | OpenAI Codex CLI (inkl. Bild-Eingabe) |
| **OpenCode** (`opencode`) | CLI | OpenCode CLI (headless & Terminal) |
| **Gemini CLI** (`gemini`) | CLI | Google Gemini CLI (headless & Terminal) |
| **Eigener CLI-Agent** (`custom`) | CLI | Frei konfigurierbare Argumentliste (`custom_cmd`, `custom_interactive_cmd`) ohne Shell-Expansion |
| **Übergabe (`handoff`)** | Übergabe | Für **Antigravity** & IDE-Agenten: speichert Prompts unter `.cockpit/` mit Kopier-Dialog |
| **Lokal (Qwen3.5 4B)** (`lokal`) | Lokal | Läuft über Ollama auf deinem Rechner – ohne Cloud-Konto |
| **Aus** (`aus`) | Manuell | Keine KI-Aufrufe; Suche, Pipeline und Editoren bleiben nutzbar |

Alle CLI-Agenten und **Lokal** unterstützen den Interview-Chat sowie Katalog-Kursempfehlungen direkt im Cockpit. Für CLI-Agenten steht im Skill-Radar zusätzlich optional die **Live-Kurssuche im Terminal** bereit.

### Optionale Werkzeuge & transparente Grenzen

| Werkzeug | macOS | Windows | Linux |
|---|---|---|---|
| **Poppler** (`pdftotext`) | `brew install poppler` | `winget install oschwartz10612.Poppler` | `sudo apt install poppler-utils` |
| **Chrome / Chromium / Edge** | `brew install --cask google-chrome` | `winget install Google.Chrome` | `sudo apt install chromium` |
| **LibreOffice** (Word-Export) | `brew install --cask libreoffice` | `winget install TheDocumentFoundation.LibreOffice` | `sudo apt install libreoffice` |
| **Tesseract OCR** (Scans) | `brew install tesseract tesseract-lang` | `winget install UB-Mannheim.TesseractOCR` | `sudo apt install tesseract-ocr tesseract-ocr-deu` |
| **Ollama** (lokale KI) | `brew install --cask ollama` | `winget install Ollama.Ollama` | `curl -fsSL https://ollama.com/install.sh \| sh` |

**Transparente Grenzen:**
- **Word-Dateien:** `.docx` wird auf allen Systemen auch ohne LibreOffice gelesen; für altes `.doc` und originalgetreuen Word→PDF-Export ist LibreOffice (oder Microsoft Word auf macOS) nötig.
- **Scans & Bilder:** Ohne Tesseract (bzw. Vision/Xcode CLT auf macOS) werden gescannte PDFs und Bilder nicht per OCR ausgelesen.
- **Live-Websuche:** Im lokalen und im Katalog-Modus werden Kurse aus `skill_gap_kurse.csv` empfohlen; für Live-Webrecherche den Terminal-Workflow eines CLI-Agenten nutzen.

### 4. Stellensuche direkt im Cockpit starten

Stell im geöffneten Cockpit unter **Einstellungen → Suchprofil** deine
Suchbegriffe, deinen Ort und die gewünschten Quellen ein und klicke auf
**Speichern & Suche starten** (oder jederzeit auf **Neue Stellen suchen** in der
Seitenleiste, **Neu suchen** im Dashboard bzw. **Neue Suche starten** unter
**Stellen**). Das Cockpit startet den Suchlauf im Hintergrund, zeigt den
Fortschritt und aktualisiert die Stellenliste automatisch.

Bundesagentur für Arbeit, Arbeitnow und Himalayas lassen sich ohne eigene
API-Zugangsdaten abfragen (kein separates `.venv` oder `pip install` nötig).
Optional kannst du die Suche auch jederzeit direkt im Terminal per
`python3 job_scout.py` anstoßen.

### Optional: Lokale KI ohne Claude-Abo einrichten

Das Cockpit kennt drei KI-Modi: **Claude Code**, **Lokal (Qwen3.5 4B)** und
**Aus**. Claude Code und Aus funktionieren ohne Ollama, ohne Modelldateien und
ohne Modellprüfung – beim Start, beim Update und beim Öffnen der Einstellungen
beginnt kein Download. Der lokale Modus ist optional:

1. Öffne **Einstellungen → KI** und wähle **Lokal (Qwen3.5 4B)** bzw. klicke auf
   **Lokal einrichten …**.
2. Ist Ollama nicht installiert, zeigt das Cockpit den offiziellen
   [Installationslink](https://ollama.com/download). Läuft Ollama nicht, erklärt
   der Dialog, wie du die App startest.
3. Fehlt das Modell `qwen3.5:4b-q4_K_M`, zeigt der Dialog die Downloadgröße von
   rund **3,3 GB**. Erst der Klick auf **Modell herunterladen** startet den
   Download über Ollama. Ein bereits vorhandenes Modell wird wiederverwendet.
4. Nach erfolgreicher Einrichtung aktivierst du den lokalen Modus. Bis dahin
   bleibt der bisherige Modus aktiv; beim Wechsel zu Claude Code oder Aus
   bleiben vorhandene Modelldateien liegen.

Der lokale Modus wurde auf Apple Silicon (M4 mit 16 GB) geprüft. Windows und
Linux sind ein eigenes Vorhaben, weil dort Texterkennung und Word-Konvertierung
andere Werkzeuge brauchen. Beim Wechsel prüft das Cockpit unter
**Einstellungen → KI → Freigabe-Check**, welche lokalen Einstiege, Werkzeuge und
Webquellen im gewählten Modus bereitstehen. Die Prüfung startet nichts und lädt
nichts herunter.

### Optionale Werkzeuge nach Funktion

| Werkzeug | Wofür du es brauchst |
|---|---|
| Poppler | Text aus PDFs lesen, PDF-Seiten als Bilder verarbeiten und mehrere PDFs zur Bewerbungsmappe zusammenfügen. Mit [Homebrew](https://brew.sh/) installierst du es per `brew install poppler`. |
| [Claude Code](https://code.claude.com/docs/en/setup) (`claude`) | Lebenslauftext beim Import in Editorfelder übernehmen, Zertifikate und Zeugnisse automatisch auswerten, Stellen analysieren sowie Bewerbungs- und Interview-Workflows ausführen. Der Claude-Free-Tarif enthält keinen Claude-Code-Zugang. Für die integrierten KI-Funktionen brauchst du einen Tarif mit Claude Code (für Einzelpersonen ab Claude Pro) oder ein Claude-Console-Konto mit nutzungsbasierter Abrechnung. [Tarife](https://claude.com/pricing) · [Claude-Code-Anmeldung](https://code.claude.com/docs/en/authentication). Alternativ übernimmt die optionale lokale KI (Qwen über Ollama) dieselben Schritte ohne Claude-Konto. |
| Google Chrome | Lebenslauf, Anschreiben und die gerenderten Teile der Bewerbungsmappe als PDF ausgeben sowie Markdown und Bilder in PDF umwandeln. |
| Swift (Xcode Command Line Tools) | Auf dem Mac Text aus Bildern und Scans erkennen. |
| Microsoft Word | Word-Dokumente mit möglichst originalgetreuem Layout in PDF umwandeln. Ohne Word verwendet das Cockpit das macOS-Werkzeug `textutil` und Chrome. |
| Adzuna-Zugangsdaten | Adzuna als zusätzliche Jobquelle aktivieren. Folge dafür der Anleitung unten. |
| LinkedIn-MCP und LinkedIn-Anmeldung | Optional LinkedIn-Treffer manuell über eine Claude-Sitzung importieren. |

### Optional: Adzuna-Zugang beantragen und einrichten

1. Öffne die [Registrierung im Adzuna-Entwicklerportal](https://developer.adzuna.com/signup).
   Lege dort ein Entwicklerkonto mit Benutzername, E-Mail und Passwort an.
2. Gib die auf dich zutreffenden Angaben zu **Organisation/Gruppe** und
   **Website** an. Für deine persönliche Stellensuche im lokalen Cockpit wähle
   bei **Your application of the Adzuna API** den Eintrag **Personal job search**.
   Bei **Average Monthly Visitors** passt für diese lokale Nutzung **N/A**.
   Bei **Primary Geographic Market** wähle für Stellen in Deutschland **Europe**.
   Das Feld **Primary Industry** ist optional. Lies die Nutzungsbedingungen
   und sende das Formular ab. Falls Adzuna eine Bestätigung per E-Mail
   schickt, folge dem Link darin.
3. Melde dich über [Login im Entwicklerportal](https://developer.adzuna.com/login)
   an. Dort findest du den Zugang zum API-Dashboard. Kopiere die beiden
   getrennten Werte **Application ID** (`app_id`) und **Application Key**
   (`app_key`). Die [Adzuna-Übersicht](https://developer.adzuna.com/overview)
   erklärt, wofür die beiden Werte bei API-Abfragen stehen.
4. Öffne ein Terminal im Projektordner, also neben `job_scout.py`. Gib
   `nano .env` ein. Füge diese zwei Zeilen ein und ersetze nur die Werte hinter
   dem Gleichheitszeichen durch deine echten Zugangsdaten:

   ```dotenv
   ADZUNA_APP_ID=DEINE_APP_ID
   ADZUNA_APP_KEY=DEIN_APP_KEY
   ```

   Verwende keine Anführungszeichen. Speichere mit **Ctrl+O** und **Enter**.
   Mit **Ctrl+X** schließt du den Editor. Der Punkt am Anfang macht `.env`
   im Finder standardmäßig unsichtbar. Lass die Datei lokal und teile den
   Schlüssel nicht.
5. Prüfe unter **Einstellungen → Suchprofil**, dass Adzuna aktiv ist. Starte
   die Suche im Terminal wie in Schritt 4 des Schnellstarts. JobScout lädt
   `.env` beim Start der Suche. Fehlt einer der beiden Werte, überspringt es
   Adzuna und fragt die übrigen aktivierten Quellen weiter ab.

---

## Funktionen im Überblick

**Stellen finden & bewerten**
- 4 automatische Quellen: Bundesagentur für Arbeit (offizielle Jobsuche-API),
  Adzuna, Arbeitnow, Himalayas – plus optional LinkedIn über eine Claude-Brücke
  (Details unter [Jobquellen](#jobquellen))
- Suchlauf nur auf Knopfdruck im Cockpit, kein Zeitplan
- Regelbasiertes Scoring (0–100) mit Titel- und Text-Keywords, Malus,
  Ausschlüssen, Remote-/Lokal-Bonus und Frische-Bonus
- Verneinungs-Erkennung: „keine Kaltakquise“ wird zum Bonus statt zum Malus,
  „keine Zeitarbeit“ löst keinen Ausschluss aus
- Aussortierte Stellen bleiben mit Grund einsehbar und lassen sich einzeln
  zurückholen
- Wortgrenzen-Matching: „KI“ trifft nicht „Logistik“
- NEU-Erkennung seit dem letzten Lauf (SQLite), macOS-Mitteilung ab Wunsch-Score
- HTML-Report mit Score-Ampel und Begründung je Stelle, CSV-Export

**Bewerben**
- Stellen im Cockpit auswählen → Claude oder das lokale Modell recherchiert
  die Firma und schreibt Lebenslauf und Anschreiben (Claude Code im Terminal
  oder Schritt für Schritt im Cockpit)
- Kanban-Pipeline mit Drag & Drop und Follow-up-Erinnerungen
- Interview-Workspace: Research, Decode, Einwände, Fragen, Storybank,
  Mock/Drill, Debrief, Gehalt – pro Firma mit gemeinsamem Coach-Zustand

**Analysieren & gezielt bewerben**
- Analyse-Ebene: Stelle (automatisch gefunden, als Datei hochgeladen oder als
  Text eingefügt) → KI-Analyse → Vergleich mit bis zu 3 Lebensläufen →
  Lebenslauf-Vorschläge → Anschreiben → Bewerbungsmappe
- Bibliothek mit bis zu 10 Lebensläufen
- Verbindliches Schema der Job-Coach: laufende Weiterbildung und „Berufliche Neuorientierung, Ziel: Positionierung als …“ stehen oben in der Berufserfahrung (echte Zeiträume), die Weiterbildung zusätzlich einzeilig in der Ausbildung; Lücken über 2 Monate werden mit Grund benannt. Code: `cv_editor.wende_schema_an` und `SCHEMA_REGELN` (auch in den Claude-Prompts), Tests: `python3 tests/test_cv_schema.py`

**CV neu formulieren** (zweite Ebene im Lebenslauf-Editor, drei Einstiege: „CV-Entwurf umformulieren“,
„Von Grund auf neu formulieren“ und „Basis-CV erstellen“)
- Aus losen Stichpunkten in Feldern oder einem optionalen CV-Entwurf entsteht für
  eine konkrete Stelle ein bewerbungsfertiger Lebenslauf; eigene Texte lassen sich
  je Eintrag wörtlich übernehmen
- Abgleich mit der Anzeige, gezielte Rückfragen, optionales Kurzprofil mit Belegen,
  Faktencheck, Prüfbericht und Faktenregister; nichts wird erfunden
- Regeln aus `skills/lebenslauf-stellenanpassung-cockpitversion` (eigenständige, nur im Cockpit
  gültige Version des globalen Skills `lebenslauf-stellenanpassung`; der Original-Skill
  liegt nicht im Repo), Code in `cv_formulieren.py` und `app/formulieren.js`,
  Entwürfe lokal unter `formulieren/`. Tests: `python3 tests/test_cv_formulieren.py`
- **Basis-CV erstellen** (Modus `basis`): vollständiger, ehrlicher Lebenslauf ohne Stelle, mit Feld
  „Zielrichtung“ statt Stellenanzeige. Regeln aus `skills/cv-from-little-or-nothing-cockpitversion`
  (eigenständige, nur im Cockpit gültige Version des globalen Skills `cv-from-little-or-nothing`;
  Renderer und gemeinsame Referenzen kommen aus der Stellenanpassungs-Version)

**Profil & Unterlagen**
- Profilseite als zentrale Quelle für alle persönlichen Daten
- Lebenslauf-Editor mit Live-Vorschau, ATS-Check und PDF-Export
- PDF-Import: bestehende Lebensläufe (auch LinkedIn-Export) werden von
  Claude oder dem lokalen Modell strukturiert übernommen
- Zertifikate, Zeugnisse und Nachweise mit Datei-Upload, Miniaturansicht und
  automatischer Auswertung
- Bewerbungsmappe auf Knopfdruck: Deckblatt + Dokumente als ein PDF

**Weiterentwickeln**
- Skill-Radar: Marktnachfrage je Skill vs. eigenes Profil, Lücken und Trend
- Skill-Editor für eigene Skills samt Synonymen
- Skill-Gap-Analyse mit Kurssuche über Claude oder das lokale Modell; die
  Empfehlungen (`kurs_empfehlungen_<JAHR-MONAT>.md`) bleiben lokal

---

## Lokales Modell und Claude Code im Vergleich

Qwen3.5 4B läuft nach dem einmaligen Download auf dem Mac – ohne KI-Abo.
Claude Code braucht dagegen eine Claude-Code-Anmeldung und je nach Nutzung
einen passenden Tarif. Unabhängig vom Modell gilt: Ergebnisse vor der
Übernahme prüfen. Die folgende Tabelle ist eine Stichprobe aus dem
Modellvergleich, kein Qualitätsversprechen.

| Aufgabe | Ergebnis mit Claude Code | Ergebnis mit Qwen3.5 4B lokal |
|---|---|---|
| Zertifikatsimport | 60 von 60 Feldern korrekt, einschließlich der Felder aus beiden Scans. | 55 von 60 Feldern korrekt. Acht von zwölf Dokumenten vollständig korrekt. |
| Anschreiben | Alle drei Entwürfe lagen bei 220–280 Wörtern und nutzten die passende Anrede. Ein Entwurf hatte fünf statt höchstens vier Absätze. | 153–171 Wörter bei gleicher Zielvorgabe. Einzelne Entwürfe enthielten unbelegte oder falsch dargestellte Angaben zur Berufserfahrung. |
| Interview-Coaching | Riet ausdrücklich, die unbelegte 30-Prozent-Angabe wegzulassen, und formulierte eine belegtreue Alternative. | Fragte gezielt nach und benannte die fehlende Grundlage für die Zahl. Bezeichnete sie zunächst dennoch als quantitativen Effekt. |

Der vollständige Prüfbericht steht in
[Pruefergebnis-Modellvergleich.md](docs/Pruefergebnis-Modellvergleich.md).

---

## Jobquellen

Der Suchlauf fragt je Suchbegriff alle aktiven Quellen ab, entfernt Dubletten und
bewertet die Treffer. Quellen lassen sich unter *Einstellungen → Suchprofil*
einzeln abschalten.

| Quelle | Anbindung | Was abgefragt wird | Grenzen |
|---|---|---|---|
| **Bundesagentur für Arbeit**, Umkreis | offizielle API, öffentlicher Key | Wunschort + Umkreis, inkl. Hybrid-Stellen | höchstens 3 Seiten à 50 Treffer je Begriff |
| **Bundesagentur für Arbeit**, Remote | offizielle API, öffentlicher Key | bundesweit, nur 100 % Homeoffice (`homeoffice=prozentual_100`) | hängt von der Angabe des Arbeitgebers ab |
| **Adzuna** | API, Keys in `.env` | Wunschort + Umkreis, zusätzlich bundesweit mit dem Wort „remote“ im Suchbegriff | „remote“ ist kein echter Filter, Treffer können vor Ort sein; ohne Keys wird Adzuna übersprungen |
| **Himalayas** | offene API, kein Key | Remote-Stellen, die für Deutschland offen sind | höchstens 2 Seiten à 20 Treffer je Begriff |
| **Arbeitnow** | offene API, kein Key | aktuelle Stellen ohne Suchbegriff, gefiltert wird erst über das Scoring | keine Keyword-Suche |
| **LinkedIn** | manuell, nur in einer Claude-Session | Claude holt Treffer über den LinkedIn-MCP-Server, `linkedin_bridge.py` schreibt sie in `linkedin_treffer.json` | läuft nie automatisch; braucht eine gültige LinkedIn-Anmeldung |

Die Suche der Bundesagentur liefert keinen Anzeigentext. Der Suchlauf lädt ihn
für die besten BA-Stellen nach (Standard: 40 je Lauf), bewertet neu und
verwendet gespeicherte Texte wieder. Stellen ohne Text sind im Cockpit mit
„Bewertung unvollständig“ gekennzeichnet. Bei vielen Anfragen können
Adzuna (503) und Himalayas (429) vorübergehend ablehnen; der Lauf geht dann
weiter, die Warnung steht in `lauf.log`.

---

## Cockpit – alle Seiten im Detail

Das Cockpit (`jobscout_app.py`) ist eine lokale Weboberfläche ohne
Zusatzpakete („Stempelkarte“-Design mit lokal eingebundenen Schriften *Archivo*
und *Spline Sans Mono* – ohne externe Font-Anfragen). Es lauscht nur auf
`127.0.0.1` und nimmt schreibende Anfragen nur mit dem Header `X-JobScout: 1`
an (Schutz gegen fremde Webseiten). Dateizugriffe sind auf den Projektordner
(und Zwischendateien im Temp-Ordner) beschränkt. Die Darstellung lässt sich in
der Seitenleiste zwischen `Auto`, `Hell` und `Dunkel` umschalten.

### Dashboard
- Begrüßung mit Datum, Stand des letzten Suchlaufs und Hinweisbanner bei
  fälligen Wiedervorlagen
- Kennzahlen: neue Stellen, Stellen mit Score ≥ 50 (gesamt und neu/offen),
  laufende Bewerbungen, Interviews
- **Stempelkarte · Bewerbungen:** tabellarische Übersicht über Erstellt-,
  Bewerbungs- und Wiedervorlage-Datum sowie offene Tage je Bewerbung
- **Top-Stellen** mit Direkt-Auswahl und aufklappbaren Score-Details
- **Schnellstart:** Bewerbungs-Workflow starten, Interview vorbereiten,
  Skill-Lücken prüfen
- Seitenleiste: „Neue Stellen suchen“ startet `job_scout.py` mit Live-Status

### Stellen

![Stellen](docs/screenshots/02-stellen.png)

- Suche, Mindest-Score (Schieberegler), „Nur neue“ sowie „Weitere Filter“
  (Quelle, Remote, Tracker-Status)
- Aufklappbare Scoring-Gründe („Warum?“), Direktstart in die **Analyse**
  („Analysieren“) und `+ Stellenanzeige hochladen`
- Merkliste: Stellen auswählen und gesammelt an den Bewerbungs-Workflow
  übergeben

### Analyse

![Analyse](docs/screenshots/12-analyse.png)

Die Analyse-Ebene führt eine einzelne Stelle in sechs Schritten zur fertigen Bewerbung – egal ob sie aus der automatischen Suche (Button *Analysieren*), als **hochgeladene Anzeige** (PDF, Word, Markdown oder Bild) oder als eingefügter Text kommt.

1. **Stelle** – Anzeige prüfen und bei Bedarf ergänzen.
2. **Analyse** – Die KI extrahiert Rolle, Aufgaben, Anforderungen (muss/kann/persönlich), Konditionen (Gehalt, Remote/Hybrid/Vor Ort, Vertrag, Benefits …) und priorisiert die wichtigsten Fakten gegen deine Wünsche aus dem Profil.
3. **Vergleich** – bis zu 3 deiner Lebensläufe werden der Stelle gegenübergestellt; die KI empfiehlt den passendsten.
4. **Lebenslauf** – KI-Vorschläge einzeln annehmen/ablehnen (nichts wird erfunden, Lücken werden nur gemeldet) oder den gesamten Lebenslauf frei bearbeiten.
5. **Anschreiben** – automatisch erstellen (Geschäftsbriefnorm, Sie-Form), danach den gesamten Text frei bearbeiten.
6. **Abschluss** – PDFs speichern/herunterladen, Bewerbungsmappe bauen (inkl. Zertifikate/Nachweise), Tracker-Eintrag anlegen oder den Lebenslauf als Stammdaten übernehmen.

**Formatierung der Unterlagen (deutscher Standard):** Das Anschreiben folgt DIN 5008 (genau eine A4-Seite, Ränder links 25 / rechts 20 / oben 25 / unten 25 mm (Anschrift links, Absender rechts auf gleicher Höhe), Arial/Helvetica 11 pt, Zeilenabstand 1,15, linksbündig, definierte Leerzeilen vor Datum, Betreff, Anrede und Unterschrift). Der Lebenslauf nutzt dieselben Ränder (oben 2,0–2,5 cm je nach Textmenge) und Schrift, ist antichronologisch und zweispaltig (links ca. 30 % Zeitraum, rechts ca. 70 % Inhalt), maximal 2 Seiten. Die Vorschau zeigt das echte PDF mit Seitenumbrüchen. Dateinamen: `Vorname_Nachname_Anschreiben_<Firma>.pdf` und `Vorname_Nachname_Lebenslauf[_<Firma>].pdf`.

Der Tab **Meine Lebensläufe** verwaltet die Bibliothek (bis zu 10 Uploads in beliebigem unterstütztem Format oder der Master aus dem Editor). Alles liegt lokal in `analyse/` (nicht im Repo). Kein Text im Bild? Dann hilft die Texterkennung; Scans mit schlechter Qualität solltest du kurz gegenprüfen.

Überall, wo das Cockpit PDFs annimmt (Lebensläufe, Stellenanzeigen, Zertifikate, Nachweise, Editor-Import), kannst du auch **Word-Dateien (docx/doc)**, **Markdown/Text (md, txt)** und **Bilder (png, jpg)** hochladen – sie werden automatisch in PDF umgewandelt (Word mit Microsoft Word, sonst `textutil` + Chrome; Markdown und Bilder per Chrome). Bilder ohne Text werden per macOS-Texterkennung (`ocr.swift`, Vision) ausgelesen.

### Pipeline

![Pipeline](docs/screenshots/11-pipeline.png)

- Kanban-Board **und** Listenansicht (`Board` / `Liste`, auf schmalen
  Bildschirmen automatisch Liste) für `bewerbungen_tracker.csv`: vorbereitet →
  beworben → nachgefasst → interview → absage/angebot
- Filter-Leiste (`Alle`, `Fällig`, Statusfilter), Karten per Drag & Drop
  verschieben oder Status direkt an der Karte umschalten, Unterlagen je Firma
  öffnen
- „Als beworben markieren“ setzt Bewerbungsdatum und Wiedervorlage (Standard
  12 Tage, unter Einstellungen anpassbar); fällige Wiedervorlagen werden
  hervorgehoben und lassen sich per „Nachgefasst“ festhalten
- Karte **Score vs. Rücklauf:** wertet den Statusverlauf
  (`pipeline_status_log.csv`) nach Score aus

### Mein Profil

![Profil](docs/screenshots/03-profil.png)

- Persönliches: Name, berufliche Überschrift, Geburtsdatum/-ort,
  Staatsangehörigkeit, Familienstand
- Kontakt: E-Mail, Telefon, Adresse, LinkedIn, XING, Website
- Beruflich: Wunschrollen, verfügbar ab, Kündigungsfrist, Gehaltswunsch,
  Arbeitsmodell, Reisebereitschaft, Führerschein, Umzugsbereitschaft
- Sprachen mit Niveau, Stärken, Interessen
- Kurzprofil (Vorlage für die CV-Zusammenfassung) und „Motivation & Notizen“
  für Anschreiben
- Vollständigkeits-Anzeige, automatisches Speichern, Übernahme aus Lebenslauf/PDF
- **Eine Quelle für alles:** Bewerbungs- und Interview-Workflows lesen
  `profil.json` und `lebenslauf.json` automatisch mit

### Lebenslauf-Editor

![Lebenslauf-Editor](docs/screenshots/04-lebenslauf-editor.png)

- Zwei Ebenen: **ATS-Editor** und **CV neu formulieren**
- 6 Schritte: Profil · Erfahrung · Bildung · Skills · Extras · Check
- Live-Vorschau auf A4, Vorlage „Klassisch“ – zweispaltig (links Zeitraum,
  rechts Inhalt), antichronologisch, echter Text, Standard-Überschriften
- Design: Akzentfarbe, Schrift (Sans/Serif), Überschriften Deutsch/Englisch,
  „Auf eine Seite“ (verkleinert automatisch, bis es passt)
- Stationen, Bildung, Skill-Gruppen, Zertifikate, Projekte und eigene
  Abschnitte hinzufügen, löschen, sortieren
- „Aus Skill-Profil übernehmen“ und „Kurzprofil aus dem Profil übernehmen“
- **CV importieren:** PDFs, Word, Markdown oder Bilder hineinziehen oder aus
  dem Projektordner wählen; `pdftotext` / Vision OCR liest, die KI strukturiert
  und repariert kaputte Zeichen (z. B. „KommunikaQonsstärke“ →
  „Kommunikationsstärke“). Wahlweise Lebenslauf ersetzen, Profil ergänzen oder
  überschreiben
- **PDF speichern & öffnen** über Chrome headless nach
  `bewerbungen/Lebenslauf_<Name>[_<Firma>].pdf`; Fallback: Drucken

#### ATS-Check

![ATS-Check](docs/screenshots/05-ats-check.png)

- Score 0–100 mit Einzelwertung: Kontaktdaten, Zusammenfassung,
  Berufserfahrung, aktive Formulierungen, messbare Erfolge, Skills, Bildung,
  keine Ich-Form, Länge
- **Passung zur Stelle:** Stellenanzeige einfügen → Schlüsselbegriffe werden
  extrahiert und grün/rot gegen den Lebenslauf geprüft
- Reihenfolge der Abschnitte frei sortierbar

### CV neu formulieren

![CV neu formulieren](docs/screenshots/13-formulieren.png)

Zweite Ebene im Lebenslauf-Editor. Sie braucht Claude Code oder den lokalen KI-Modus.

**Drei Einstiege**
- **CV-Entwurf umformulieren:** vorhandenen Lebenslauf hochladen oder aus dem
  Editor holen und auf die Stelle zuschneiden
- **Von Grund auf neu formulieren:** alles in Felder eintragen, gern als lose
  Stichpunkte
- **Basis-CV erstellen:** ohne Stelle, mit „Zielrichtung“ statt Stellenanzeige,
  als Grundlage für spätere Bewerbungen

**Acht Schritte:** Stelle (bzw. Zielrichtung) · Profil · Erfahrung · Bildung ·
Kenntnisse · Fragen · Kurzprofil · Ergebnis

**Was das Modul unabhängig vom Modell erzwingt**
- Persönliche Daten kommen nur aus dem Profil
- Als „wörtlich“ markierte Einträge bleiben buchstabengetreu
- Keine Station geht verloren
- Nur beantwortete Rückfragen werden zu Fakten

**Ergebnis:** Lebenslauf als PDF, Faktenregister und Prüfbericht, lokal unter
`formulieren/<id>/`. Entwürfe bleiben gespeichert und lassen sich fortsetzen.

### Unterlagen

Sechs Reiter:

1. **Stammdaten** – Vorschau des aktuellen Lebenslaufs, „Als PDF in
   Unterlagen speichern“ (mit Dateizusatz, z. B. Firma), gespeicherte
   Lebensläufe, Master-Dateien, Profil-Kurzkarte
2. **Zertifikate, Projekte, Eigene Abschnitte** – dieselben Daten wie im
   Lebenslauf-Editor unter „Extras“

   ![Zertifikate](docs/screenshots/06-zertifikate.png)

   - Upload von PNG, JPG, PDF, Word oder Markdown per Drag & Drop (mehrere auf einmal)
   - Miniaturansicht (PDF: erste Seite), Klick öffnet die Datei
   - Felder: Zertifikat, Aussteller, Datum, Zertifikats-Nummer,
     Zertifikats-URL, erlernte Skills
   - „Auslesen“: Claude füllt alle Felder aus der Datei
3. **Zeugnisse & Nachweise**

   ![Zeugnisse & Nachweise](docs/screenshots/07-zeugnisse.png)

   - Arten: Arbeitszeugnis, Abschlusszeugnis, Schulzeugnis,
     Weiterbildungsnachweis, Referenz, Bewerbungsfoto, Arbeitsprobe, Sonstiges
     (wird aus dem Dateinamen geraten)
   - Felder: Titel, Aussteller, Datum, Note, Notiz; bei Referenzen Name,
     Position, Telefon und E-Mail der Kontaktperson
   - „Auswerten“: Claude entschlüsselt die Zeugnissprache, nennt die
     Gesamtnote und warnt vor versteckten negativen Formulierungen
   - Hinweis, welche typischen Unterlagen noch fehlen
4. **Anschreiben** – alle Anschreiben aus dem Workflow plus „Bausteine für
   Anschreiben“ (Motivation, Wechselgrund, No-Gos), die Claude mitliest
5. **Bewerbungsmappe**

   ![Bewerbungsmappe](docs/screenshots/08-bewerbungsmappe.png)

   - Firma wählen → passendes Anschreiben, aktueller Lebenslauf und Position
     (aus der Pipeline) werden vorausgewählt
   - Zeugnisse, Zertifikate und weitere Dateien anhaken, Reihenfolge ändern
   - Optionales Deckblatt mit Name, Position, Firma, Kontakt und
     Inhaltsverzeichnis
   - Ergebnis: `bewerbungen/Bewerbungsmappe_<Firma>.pdf` mit Seitenzahl,
     Dateigröße und Warnung ab 5 MB
   - DOCX wird über Microsoft Word umgewandelt (Fallback `textutil` + Chrome),
     Bilder werden auf A4 gesetzt, alles mit `pdfunite` zusammengeführt
6. **Nach Bewerbung** – alle Dokumente nach Firma gruppiert mit Pipeline-Status

### Interview-Workspace
- Firma aus Tracker oder Analyse wählen (oder direkt eingeben)
- Coach-Schritte pro Firma: Research → Decode → Einwände → Fragen →
  Storybank → Mock/Drill → Debrief → Dank-Mail → Gehalt → Verhandlung
- Jeder Schritt startet Claude Code im Terminal mit Skill, Befehl, JD-Kontext,
  Profil und Lebenslauf; der gemeinsame Zustand liegt in
  `interview/coaching_state.md`
- Positionierung, Einwände und Stories lassen sich per Knopfdruck ins Profil
  übernehmen (`profil.json` → Mein Profil → Interview-Coach)
- Basis: `interview-coach-skill` (MIT, Noam Segal) – siehe
  `THIRD_PARTY_NOTICES.md`

### Skill-Radar
- Wertet alle gesammelten Stellenbeschreibungen aus (ab Score 20)
- Nachfrage je Skill, Abgleich mit dem eigenen Status
  (vorhanden / Weiterbildung / Lücke), Trend über die Zeit
- Report direkt im Cockpit, Neuberechnung per Klick
- Top-Lücken mit Marktanteil direkt auf der Seite
- Kursempfehlungen aus der Skill-Gap-Analyse werden angezeigt; im lokalen
  Modus wählt Qwen Kurse aus `skill_gap_kurse.csv` (Fakten kommen aus dem
  Katalog), im Claude-Modus startet die Recherche im Terminal

### Einstellungen

![Scoring-Engine](docs/screenshots/10-scoring.png)

- **Suchprofil:** Suchbegriffe, Ort, Umkreis, bundesweite Remote-Suche,
  Quellen an/aus, Feintuning (BA-Details, Mitteilungs-Schwelle)
- **Scoring-Engine:** Persönliche Präferenzen für Rollen, Tätigkeiten, Branchen,
  Arbeitsmodell, Ort, Arbeitszeit, Vertrag, Erfahrungsstufe und Gehalt bewerten.
  Feinregler und Gruppenobergrenzen lassen sich einstellen. Die neue Bewertung
  gilt nach Aktivierung und Speichern, inklusive **Live-Vorschau** und
  Neubewertung ohne Suchlauf. Die bisherigen Rollen-, Keyword-, Malus- und
  Bonusregeln sind weiterhin verfügbar.
- **Ausschlüsse:** Ausschluss-Begriffe und gesperrte Firmen
- **Skill-Profil** mit **Skill-Editor**

  ![Skill-Editor](docs/screenshots/09-skill-editor.png)

  - Status je Skill: vorhanden / Weiterbildung / Lücke
  - Eigene Skills mit Kategorie und Synonymen anlegen und entfernen –
    sie fließen sofort ins Skill-Radar ein
- **Bewerbung:** Tonfall (wie die Anzeige / förmlich / locker), Sprache,
  eigene Anweisungen, Kurzliste ab Score, maximale Stellen, Follow-up-Tage
- **KI:** Modus (Claude Code / Lokal / Aus), lokale Einrichtung mit Download
  erst nach Klick und ein Freigabe-Check für lokale Einstiege, Werkzeuge,
  Webquellen und Daten
- „Standard wiederherstellen“ (alte Datei bleibt als `.bak` erhalten)

### Automatisierungen
- Alle Bausteine auf einer Seite startbar: Job-Scraping, Skill-Radar,
  Bewerbungs-Workflow, Skill-Gap-Analyse, Interview-Workspace
- Live-Status und Log-Ausgabe laufender Aufgaben
- Alles startet nur auf Klick, nichts läuft nach Zeitplan

---

## Kommandozeile & Skripte

| Befehl | Was passiert |
|---|---|
| `python3 job_scout.py` | Suchlauf über alle aktiven Quellen, Scoring, `jobs_report.html` + `jobs_ranked.csv` |
| `python3 skill_radar.py` | Skill-Analyse → `skill_report.html` |
| `python3 ops_summary.py` | rein lesende Kurzfassung des Betriebsstands (Pipeline, Jobs, DB, Kurse) |
| `./run_job_scout.sh` | Suchlauf mit Logging nach `lauf.log` |
| `./run_bewerbungs_workflow.sh` | Bewerbungs-Workflow mit Claude Code |
| `./run_skill_gap_analyse.sh` | Skill-Gap-Analyse + Kurssuche mit Claude Code |
| `run_interview_prep.command` | Interview-Workspace im Cockpit öffnen (Interview-Coach) |

- **LinkedIn-Brücke** (`linkedin_bridge.py`): Claude ruft den LinkedIn-MCP-Server
  auf, die Treffer landen in `linkedin_treffer.json` und fließen beim nächsten
  Lauf ein
- **Kein Zeitplan:** Der Suchlauf wird manuell im Cockpit gestartet (*Neue
  Stellen suchen*). Die früheren launchd-Jobs sind seit dem 31.08.2026
  stillgelegt und liegen nur noch als Archiv in `launchagents-archiv/`
- **Claude-Skills** zum Bewerbungsprozess liegen in `skills/` (siehe
  `skills/README.md`). Aktiv im Cockpit sind
  `lebenslauf-stellenanpassung-cockpitversion` und
  `cv-from-little-or-nothing-cockpitversion`

---

## Dateien & Datenschutz

| Datei / Ordner | Inhalt | Im Repo? |
|---|---|---|
| `einstellungen.json` | Einstellungen aus dem Cockpit, inkl. eigener Skills | **nein** (`.gitignore`) |
| `praeferenzen.json` | persönliches Scoring-Profil und manuelle Feinwerte | **nein** |
| `profil.json` | persönliche Daten | **nein** (`.gitignore`) |
| `lebenslauf.json` | Lebenslauf-Inhalte | **nein** |
| `nachweise.json` | Zeugnisse & Nachweise | **nein** |
| `unterlagen/` | hochgeladene Zertifikate, Zeugnisse, Miniaturen | **nein** |
| `analyse/` | Stellenanalysen, Lebenslauf-Bibliothek, hochgeladene Anzeigen | **nein** |
| `formulieren/` | Entwürfe aus „CV neu formulieren“ | **nein** |
| `kurs_empfehlungen_*.md` | monatliche Kursempfehlungen (persönliche Skill-Lücken) | **nein** |
| `.env` | Adzuna-API-Keys | **nein** |
| `bewerbungen/` | Lebensläufe, Anschreiben, Bewerbungsmappen | teilweise |
| `bewerbungen_tracker.csv` | Bewerbungs-Pipeline | ja |
| `jobs_ranked.csv`, `jobs_aussortiert.csv`, `jobs_behalten.json`, `jobs_gesehen.db`, `lauf.log`, Reports | Ergebnisse und Protokoll der Suchläufe | nein |

Die Standardwerte für Profil und Scoring stehen am Anfang von `job_scout.py`
(`PROFIL`, `SCORE_REGELN`) und `skill_radar.py` (`SKILL_KATALOG`,
`MEIN_STATUS`). `einstellungen.json` überschreibt sie – auch bei Läufen ohne
Cockpit. Ein aktiviertes persönliches Scoring-Profil wird aus `praeferenzen.json`
übernommen.

JobScout nutzt für die Stellensuche ausschließlich offizielle, öffentliche
APIs – kein Scraping. Alle Daten bleiben lokal; die KI läuft über die lokale
Claude-Code-CLI oder als lokales Modell über Ollama auf demselben Rechner.

---

## Architektur & Tech-Stack

```
job_scout.py        Fetcher (BA, Adzuna, Arbeitnow, Himalayas, LinkedIn-Datei) → Scoring → Report/CSV/SQLite
skill_radar.py      Skill-Katalog + Status → Nachfrage-Analyse → skill_report.html
skill_gap.py        Lokale Kurs-Empfehlungen: Radar-Lücken + Kurskatalog → geprüfte Markdown-Empfehlung
freigabe.py         Freigabe-Check: KI-Modi, lokale Einstiege, Werkzeuge, Webquellen, Daten
jobscout_app.py     HTTP-Server (Standardbibliothek) + API für das Cockpit
cv_editor.py        Profil, Lebenslauf, PDF-Import/-Export, Datei-Umwandlung (Word/MD/Bild → PDF), Uploads
unterlagen.py       Zeugnisse & Nachweise, Bewerbungsmappe
analyse.py          Analyse-Ebene: Stellenanalyse, Lebenslauf-Bibliothek, Vergleich, Anschreiben
posting_guard.py    Bereinigt Stellenanzeigen (verstecktes HTML, unsichtbare Zeichen, Prompt-Injection)
cv_formulieren.py   Ebene „CV neu formulieren“: Rückfragen, Kurzprofil, Faktencheck, Prüfbericht, Basis-CV
interview_coach.py  Interview-Workspace: Coach-Schritte pro Firma, gemeinsamer Zustand, Profil-Rückfluss
pipeline_log.py     Append-only Statusverlauf der Bewerbungen + Score-Kalibrierung
ops_summary.py      Rein lesende Betriebs-Kurzfassung über Pipeline, Jobs, Archiv und Kurse
linkedin_bridge.py  Wandelt LinkedIn-Treffer aus einer Claude-Session in linkedin_treffer.json um
ocr.swift           Texterkennung für Bilder/Scans (macOS Vision)
start_cockpit.sh    Lokaler Serverstarter für das separate macOS-Applet
skills/             Claude-Skills, darunter die beiden Cockpit-Versionen samt render_cv.py
app/                Frontend: index.html, app.css, app.js, analyse.js, einstellungen.js, lebenslauf.js, formulieren.js, fonts/
tests/              Tests für BA-Remote-Suche, Job-Coach-Schema, „CV neu formulieren“, Tracker-Aktionen,
                    posting_guard, Pipeline-Kalibrierung, Interview-Workspace, Skill-Gap und Freigabe-Check
```

Verwendete Fremdbausteine (MIT): interview-coach-skill (Noam Segal), career-ops
(Santiago Fernández de Valderrama) und ai-job-search (Mads Lorentzen) – Details
in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

**Produkt und Design:** [PRODUCT.md](PRODUCT.md) beschreibt Zweck und Zielgruppe,
[DESIGN.md](DESIGN.md) das Design-System („Stempelkarte“ – Farben, Typografie,
Komponenten, Barrierefreiheit).

**Ablaufdiagramm:** Funktion und Arbeitsweise im Detail (12 Spalten, vom
Start bis zur Bewerbungsmappe) – [PNG](docs/Architektur/JobScout-Ablaufdiagramm.png) ·
[draw.io-Quelle](docs/Architektur/JobScout-Ablaufdiagramm.drawio) ·
[Scoring-Engine](docs/Architektur/job_scout_scoring_engine.png)

**Tech-Stack:** Python 3.9+ (nur Standardbibliothek + `requests` für den
Scraper) · SQLite · Vanilla JavaScript ohne Build-Schritt · Selbst gehostete
Schriften (*Archivo*, *Spline Sans Mono*) · Poppler (`pdftotext`, `pdftoppm`,
`pdfunite`) · macOS Vision (OCR) · Chrome headless · Claude Code CLI ·
optional Ollama mit Qwen3.5 4B (lokale KI)

---

## Tests

```bash
python3 -m unittest discover -s tests
```

GitHub Actions führt die Testsuite auf Linux und Windows mit Python 3.11 und
3.12 aus. Auf macOS wird dieselbe Testsuite lokal ausgeführt.

Die Unit-Tests laufen vollständig offline: Die Abfragen der BA-Remote-Suche
werden simuliert (inkl. Fallback-Stub, falls `requests` in der aktiven
Python-Umgebung nicht installiert ist), das lokale Modell wird in den
KI-Tests durch Attrappen ersetzt, und der PDF-Export-Test nutzt Google
Chrome headless (mit automatischem `--no-sandbox`-Fallback in verschachtelten
Sandbox-Umgebungen; fehlt Chrome, wird er übersprungen).
