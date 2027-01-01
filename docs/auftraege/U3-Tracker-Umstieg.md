# U3 · Persönlichen Tracker sicher aus der Versionsverwaltung lösen

[Umbauplan](../Plan-Umbau-Produkt-Audit.md) · Jetzt · essenziell · Nutzen 5/5 · Aufwand S–M

**B3, beobachtet.** Die CSV ist auf dem Planungsstand im Git-Index. Die vorhandenen Ignore-Regeln allein ändern das nicht. Ein späterer Versionswechsel kann die Datei aus einem sauberen Arbeitsordner entfernen.

Dieser Auftrag konkretisiert [R1](R1-Tracker-Datenschutz.md). Die Freigabe für den Plan umfasst weder eine Indexänderung noch die Bearbeitung persönlicher Daten oder früherer Commits.

## Zwei getrennte Auslieferungen

1. **Schutz zuerst.** In [datenverwaltung.py](../../datenverwaltung.py), [jobscout_app.py](../../jobscout_app.py) und [Einstellungen](../../app/einstellungen.js) die Änderungen aus `fda8c51` und `b0f878e` gegen master prüfen. Externe Kopie samt Verweis, lokale Sicherung und beschädigte CSV getrennt testen. Bei fehlendem Tracker mit Sicherung neue Einträge verhindern und die richtige Wiederherstellung anbieten. Alle schreibenden Programmwege erfassen. Unbekannte Zielpfade niemals automatisch öffnen.
2. **Übernahme proben.** Zwei temporäre Arbeitsordner mit synthetischen Daten verwenden. App und Hintergrundabläufe vor dem Kopieren beenden. Bestand, Termine und mehrzeilige Notizen vor und nach dem Wechsel vergleichen. Fehlenden Zugriff, verschobene Kopie und zwei abweichende Bestände simulieren. Bei Unsicherheit Auswahl verlangen. Kopien außerhalb des Projekts aufbewahren. Einen Weg für übersprungene Vorbereitungsversionen dokumentieren.
3. **Freigabepunkt.** Erst nach ausgeliefertem Schutz, erfolgreicher Probe und Marcs eigener Freigabe für das Entfernen der CSV aus dem Index einen separaten PR dafür erstellen. Keine Historie umschreiben. Keine persönliche CSV zum Testen oder als Vorlage verwenden.
4. **Nachkontrolle.** In einem frischen Test-Checkout ohne Tracker die erste Bewerbung speichern, Status ändern und neu starten. Die CSV besitzt eine Kopfzeile. CSV und temporäre Datei fehlen in Index, Git-Status und Auslieferungspaket. Den Updatefall mit bereits vorhandenem Testbestand wiederholen.

## Abnahme und Rückweg

Der Umstieg erhält alle Testeinträge, Zuordnungen, Wiedervorlagen und Termine. Bei nicht lesbarer CSV bleiben Sicherungen erreichbar. Eine fehlende oder beschädigte Kopie löst keine automatische Übernahme aus. Vor der Desktop-Freigabe zusätzlich [R3](R3-Desktop-Auslieferung.md) auf macOS und Windows prüfen.

Bei Abweichungen die zweite Auslieferung stoppen. Den geprüften externen Datenordner mit der kompatiblen Vorbereitungsversion verwenden. Eine ältere Git-Version nur in einem getrennten Programmordner starten. Persönliche Daten bleiben außerhalb der Versionsverwaltung.
