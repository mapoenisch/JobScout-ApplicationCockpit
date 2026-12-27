# R1 – Bewerbungsdaten aus der Versionsverwaltung lösen

[Gesamtplan](../Plan-Produktroadmap-1-5.md) · Jetzt · essenziell · Nutzen 5/5 · Aufwand S–M

**Nutzerziel:** Nach einem Update bleiben meine Bewerbungen, Notizen, Termine und Wiedervorlagen vollständig erhalten. Neue Einträge tauchen in keinem normalen Git-Commit auf.

## Ausgangslage

`git ls-files -- bewerbungen_tracker.csv` liefert auf dem Ausgangsstand einen Treffer. Die [Datenschutzübersicht](../../README.md#dateien--datenschutz) dokumentiert dies. [jobscout_app.py](../../jobscout_app.py) liest die CSV aus dem Arbeitsordner und ersetzt sie beim Speichern über eine temporäre Datei. Fehlt die CSV, liefert der Leser eine leere Liste. [datenverwaltung.py](../../datenverwaltung.py) berücksichtigt CSV-Dateien bereits bei Sicherung und Umzug. Der [Desktop-Build](../../desktop/JobScout.spec) wählt Programmressourcen separat aus.

**Kritischer Übergang:** Eine bereits versionierte Datei kann beim Einspielen eines Commits, der sie aus dem Index entfernt, aus einem sauberen Checkout verschwinden. Eine zusätzliche Ignore-Regel schützt davor allein nicht. Die Umstellung braucht daher zwei zeitlich getrennte Schritte.

## Umsetzung

### A. Daten vor dem Wechsel sichern

1. Alle Leser und Schreiber der Tracker-Datei erfassen, einschließlich Agenten, Kalender, Interview, Auswertungen und Tests. Dateiname, Semikolonformat, Spalten und bisherige Reihenfolge erhalten. Testaufbauten mit echten Projektdateien auf synthetische Daten umstellen.
2. Einen vorbereitenden Hinweis für Nutzer des Projektstarts ausliefern, solange die Datei noch versioniert ist. Aktiven Ordner, Anzahl der Einträge und Ziel der Sicherung anzeigen. Desktop-Nutzer mit getrenntem Ordner anhand des aktiven Pfads erkennen.
3. Bei beendetem Cockpit und ruhenden Workflows eine geprüfte Kopie außerhalb des Checkouts vorsehen. Den vorhandenen [T9-Umzug](T9-Datenordner.md) für vollständige Datenbestände nutzen. Für bestehende Zielordner eine getrennte Sicherung anbieten. Bei Platzmangel oder abweichender Prüfung den Wechsel abbrechen.
4. Den Wechsel für Nutzer dokumentieren, die die Vorbereitungsversion überspringen. Vor dem Aktualisieren eine Kopie außerhalb des Projekts erstellen und prüfen. Ein späterer Programmstart kann eine durch Git entfernte CSV allein nicht zurückholen.
5. Mit einem isolierten Alt-Checkout einschließlich lokal geänderter CSV prüfen, wie das Update reagiert. Bei Konflikten Daten zuerst kopieren, die bestehende Arbeitskopie erhalten und eine verständliche Anleitung geben.

### B. Künftige Änderungen aus Git heraushalten

1. Nach separater Freigabe für den Tracker die Datei nur aus dem Index nehmen. Root-Regeln für `/bewerbungen_tracker.csv` und `/bewerbungen_tracker.csv.tmp` in [.gitignore](../../.gitignore) aufnehmen. Für Tests bei Bedarf eine synthetische Vorlage unter einem anderen Namen verwenden.
2. Den Quellstart ohne CSV mit leerer Pipeline prüfen. Der erste Speichervorgang erzeugt die Datei mit genau einer Kopfzeile. Ein bestehender Tracker behält Einträge, Datumsfelder, Notizen und Reihenfolge.
3. Bei vorhandener Sicherung und fehlendem Tracker den Wiederherstellungsweg vor dem Anlegen neuer Daten zeigen. Bei zwei vorhandenen Beständen die Auswahl der Datenquelle verlangen. Niemals still zusammenführen oder überschreiben.
4. README, Hinweise für Agenten und Datenschutzbeschreibung abgleichen. Darauf hinweisen, dass alte Commits weiterhin frühere Inhalte enthalten können. Eine Bereinigung der Historie erfordert eine eigene Entscheidung.

## Abnahme und Rückweg

| Test in einer temporären Kopie | Erwartung |
|---|---|
| Frischer Checkout, erste Bewerbung speichern, Status wechseln | Tracker entsteht lokal, Git meldet keine Tracker-Änderung, auch für die temporäre Datei |
| Update mit sauberer und mit lokal geänderter Altdatei | Gesicherte Datensätze sind vollständig wieder lesbar, lokale Änderungen bleiben erhalten |
| Datenordner bereits belegt oder Sicherungsziel schreibgeschützt | Abbruch mit konkretem nächsten Schritt, beide Bestände bleiben lesbar |
| Bewerbung mit Umlaut, Semikolon und mehrzeiliger Notiz sichern und wiederherstellen | Alle Felder, zugehöriger Termin und Verlauf stimmen nach Neustart überein |
| Build-Inhalt und Git-Index prüfen | Keine aktive Tracker-Datei im Paket oder im neuen Index, synthetische Tests lauffähig |

Tests in [Tracker](../../tests/test_tracker_aktion.py) und [Datenverwaltung](../../tests/test_datenverwaltung.py) ergänzen. Den Git-Übergang in einem temporären Repository mit zwei Versionen nachstellen. Bei einem Fehler den vorherigen Datenordner wieder auswählen oder die geprüfte Kopie in einen **leeren** Ordner zurückspielen. Eine Rückkehr zur vorherigen Programmversion darf keine persönlichen Daten wieder in Git aufnehmen.

**Warnung zum Zurückwechseln:** Nach der Entfernung aus dem Git-Index ist die CSV eine ignorierte Datei. Ein Wechsel auf einen älteren Commit, der sie noch enthält, überschreibt den lokalen Tracker ohne Rückfrage. Vor jedem Zurückwechseln `update-kopie` ausführen oder die ältere Version in einem getrennten Ordner starten.
