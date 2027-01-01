# T10 – Desktop-App ohne Terminal

Grundlage ist der [Gesamtplan](../Plan-Einrichtung-Scoring-Desktop.md#t10-desktop-app-ohne-terminal).

## Umsetzung

1. Der Desktop-Starter startet den bestehenden Cockpit-Server auf der Loopback-Adresse und zeigt die bestehende Oberfläche mit pywebview in einem eigenen Fenster. Bei belegtem Port wird ein freier Port gewählt. Beim Schließen werden laufende Anfragen und Hintergrundaufgaben zu Ende geführt. Eine betriebssystemseitige Sperre verhindert zwei Desktop-Prozesse im selben Datenordner. Ein Zweitstart aktiviert das vorhandene Fenster.
2. Die gepackten Worker für Stellensuche, Skill-Radar und CV-Renderer nutzen das eingebettete Python. Windows verwendet für die Ausgabe der internen Aufgaben eine eigene Konsolen-EXE, die JobScout ohne sichtbares Konsolenfenster startet.
3. Der Freigabe-Check unter Einstellungen → KI verlinkt die Installation fehlender Zusatzprogramme und des ausgewählten CLI-Agenten. Externe Links öffnen sich im Standardbrowser.
4. GitHub Actions baut und prüft das Programm auf macOS (Apple Silicon) und Windows (x64) und stellt eine DMG-Datei bzw. einen Inno-Setup-Installer als Workflow-Artefakt bereit. Der Build übernimmt ausschließlich versionierte Programmressourcen. Die Python-Abhängigkeiten für die Desktop-Oberfläche und Paketierung werden separat installiert.
5. Vor dem Start einer neuen Build-Version nutzt JobScout die bereits in T9 eingeführte Datensicherung.
6. Der versionierte Kurskatalog steht als Programmressource auch auf einer frischen Installation bereit. Ein eigener `skill_gap_kurse.csv` im Datenordner hat Vorrang, auch wenn er leer ist.

## Installation und Datenübernahme

- macOS (Apple Silicon): `JobScout.dmg` öffnen und JobScout in den Programme-Ordner ziehen.
- Windows (x64): `JobScout-Setup.exe` starten. Ein Eintrag im Startmenü wird angelegt, optional auch eine Desktop-Verknüpfung. Die Oberfläche benötigt die Microsoft Edge WebView2 Runtime (in aktuellen Windows-Installationen in der Regel vorhanden).
- Die Pakete sind lokal bzw. in GitHub Actions erstellt und nicht mit einem Apple-/Microsoft-Entwicklerzertifikat signiert. Beim ersten Start kann das Betriebssystem eine Sicherheitswarnung anzeigen. Für die Weitergabe ist eine signierte und auf dem Mac notarisiert ausgelieferte Fassung sinnvoll.
- PDF-Export benötigt weiterhin Chrome oder Edge, der Import und die Bewerbungsmappe gegebenenfalls Poppler. KI-Werkzeuge werden separat eingerichtet. Interaktive Agenten-Workflows können weiterhin ein Terminal öffnen.

Die Desktop-App arbeitet standardmäßig in `~/Library/Application Support/JobScout` (macOS) bzw. `%APPDATA%\JobScout` (Windows). Beende das alte Cockpit und alle externen Abläufe. Wähle im ersten Fenster **Vorhandene Daten übernehmen** und öffne den bisherigen Datenordner. Auf dem Mac öffnet sich die Ordnerwahl mit dem Finder, unter Windows mit dem Explorer. Prüfe Quelle, Ziel und Umfang. Vergleiche nach dem Kopieren die angezeigte Anzahl mit dem bisherigen Stand. Nach der Bestätigung startet JobScout aus der geprüften Kopie.

Über **Einstellungen → Datensicherung → Datenübernahme beim nächsten Start öffnen** kannst du den Ordner später wechseln. Beende die App vollständig und starte sie neu. Bei einem Wechsel bleiben die Bestände getrennt. Für die Rückkehr zur vorherigen Version wähle vor dem Wechsel den alten Ordner und stelle bei Bedarf die Sicherung vor dem Update wieder her. Beim Start aus Git beachte die [Update-Kopie](../../README.md#datenordner-und-sicherungen).

## Freigabekandidaten

Die automatischen Pakete heißen **Testpaket**. Für einen freigabefähigen Kandidaten auf einem vorbereiteten Build-Rechner `python desktop/build.py --freigabekandidat` verwenden. Der Modus erzwingt Paketbau und Starttest. Der Entwicklerzugang muss lokal eingerichtet sein. Unter macOS stehen `JOBSCOUT_MAC_ID` für die Developer-ID-Identität und `JOBSCOUT_NOTAR_PROFIL` für das hinterlegte Schlüsselbundprofil. Unter Windows braucht es SignTool, `JOBSCOUT_WIN_ZERTIFIKAT` für die Zertifikatkennung und `JOBSCOUT_ZEITSTEMPEL` für den Zeitstempeldienst. Fehlende Angaben oder ein Fehler beim Signieren, Notarisieren oder Prüfen stoppen den Vorgang.

Vor der Weitergabe das tatsächlich heruntergeladene Paket auf den [Zielgeräten nach R3](R3-Desktop-Auslieferung.md) abnehmen. Für jede Plattform Commit, Betriebssystemversion, Paketprüfsumme, Signaturergebnis, Erststart, Datenübernahme, Suche, PDF, Update und Wiederherstellung festhalten. Die allgemeine Freigabe setzt beide erfolgreichen Geräteprüfungen voraus.

## Eigener Build

Auf dem jeweiligen Zielbetriebssystem mit Python 3.12 in einer separaten Build-Umgebung:

```sh
python -m pip install -r desktop/requirements-build.txt
python desktop/build.py --smoke-test --paket
```

Windows benötigt zusätzlich Inno Setup 6. Dateien entstehen unter `dist/desktop/`. Der Workflow kann auch manuell in GitHub Actions gestartet werden. Ein Release-Tag löst die Paketierung aus. Die Pakete stehen anschließend als GitHub-Actions-Artefakte bereit.

## Prüfung und Abnahme

- Lokale Unittests prüfen unter anderem Zweitstart/Sperren, Portkollisionen und die gebündelte Worker-Befehlsbildung.
- Der Smoke-Test startet den tatsächlich gepackten Server mit temporären Daten, prüft Oberfläche und API, startet Suche und Radar über die API, prüft den mitgelieferten Kurskatalog und rendert einen Lebenslauf als HTML. Er verwendet eine synthetische eigene Stelle und deaktiviert die Internetquellen. Der Windows-Build prüft diesen Pfad zusätzlich nach Ausführung des Installers.
- Auf dem Mac wurde das gepackte Fenster mit dem Einrichtungsassistenten geöffnet. Ein zweiter Start blieb beim vorhandenen Server. Die DMG-Datei wurde lokal erstellt.
- Die abschließende Geräteabnahme mit einer heruntergeladenen Installation auf einem Windows-PC ohne separat installiertes Python bleibt erforderlich. Ein echter Suchlauf mit externen Quellen gehört zur Geräteabnahme.
