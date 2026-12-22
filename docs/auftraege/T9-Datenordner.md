# T9 – Daten vom Programm trennen

Bezugsauftrag: [Gesamtplan Einrichtung, Scoring und Desktop](../Plan-Einrichtung-Scoring-Desktop.md), Teilauftrag T9.

## Detailplan

1. Plattformpfade und aktive Datenbasis definieren. Code, Oberfläche, Begriffskatalog, Skills und Workflow-Vorlagen bleiben im Programmordner.
2. Alle Datenzugriffe sowie Suchlauf, Radar und Terminal-Workflows auf die aktive Datenbasis ausrichten.
3. Migration bei beendetem Cockpit in einen freien Zielordner ermöglichen. Dateien anhand von Anzahl, Größe und Prüfsumme verifizieren.
4. Lokale Sicherungen mit Wiederherstellung und vorheriger Sicherheitskopie über die Einstellungen anbieten. Eine Versionswechsel-Funktion stellt den späteren Desktop-Updates die Sicherung bereit.
5. Tests der Plattformpfade, Migration, Sicherung, Wiederherstellung und des Cockpits mit getrenntem Datenordner durchführen.

## Umsetzung

- Quellcode-Starts verwenden standardmäßig den Projektordner. `JOBSCOUT_DATA_DIR` wählt ausdrücklich einen anderen Datenordner. Die spätere gebündelte App verwendet automatisch den plattformüblichen Ordner.
- `python3 datenverwaltung.py umziehen` kopiert in einen neuen Zielordner und verifiziert die Dateien. Eine explizite Zielauswahl ist mit `--ziel` möglich. Der aktive Serverlog bleibt als reine Laufzeitdatei von der Wiederherstellung ausgenommen.
- Sicherungen sind unter Einstellungen abrufbar. Die Wiederherstellung prüft die Sicherung und erstellt eine Sicherheitskopie, bevor sie Daten ersetzt. Laufende Such- und Radar-Prozesse verhindern eine Sicherungsaktion. Das Cockpit pausiert während des Austauschs andere Datenzugriffe.
- Der Desktop-Starter kann `JOBSCOUT_APP_VERSION` beim Start setzen. Bei einer geänderten Version sichert das Cockpit vorhandene Daten vor dem Serverstart. Die Anbindung des tatsächlichen Desktop-Updates gehört zu T10.

## Prüfung

- 434 lokale Unittests bestanden, darunter neun neue T9-Tests und zwei Regressionstests für die Bildreferenzen.
- Temporäre Migration des vorhandenen Datenbestands: 46 Dateien, 19.416.747 Bytes, vollständiger Größen- und Prüfsummenabgleich sowie SQLite-Integritätsprüfung bestanden. Der lokale Testserver lieferte die API-Antworten für Lebenslauf, Tracker, Stellen, Einstellungen, Dokumente, Unterlagen und Dashboard aus der Kopie.
- Sicherung und Wiederherstellung mit synthetischen Testdaten in der Browseroberfläche geprüft. Das Layout der Sicherung bei 390 px hatte nach der Anpassung keinen horizontalen Überlauf. Die Sicherheitskopie enthielt den Stand vor der Wiederherstellung.
- Review-Korrektur: gespeicherte Lebenslaufentwürfe verwenden portable Bilddateinamen. Auch ältere absolute Pfade werden für Vorschau, Faktencheck und PDF-Export aus dem aktiven Entwurfsordner aufgelöst. Die Regression prüft beide Bildarten nach einem Datenumzug ohne verfügbare Originalbilder.
