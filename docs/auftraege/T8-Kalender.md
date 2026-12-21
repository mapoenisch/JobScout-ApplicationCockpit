# T8 – Kalender und Stufenwechsel

1. Statuswerte zentral definieren, das alte CSV-Kürzel `follow-up` weiterhin lesen.
2. Termine in einer lokalen JSON-Datei speichern. CRUD, Verknüpfung über Firma und Position, Terminübersicht und ICS-Export implementieren.
3. Fälligkeit als reine Funktion prüfen. Automatische Wechsel einzeln protokollieren, bestätigungspflichtige Wechsel anbieten und manuelle Entscheidungen respektieren.
4. Kalender als dritte Pipeline-Ansicht (Monat und Agenda) und Terminübersicht im Dashboard ergänzen.
5. Regressionstests für vergangene Termine, mehrere Gespräche, Wiedervorlage, Verschieben, Absagen, Zeitumstellung und Export durchführen.

## Umsetzung und Prüfung

- Pipeline-Stufen werden vom Backend geliefert. Der CSV-Wert `follow-up` bleibt kompatibel und wird als „Nachgefasst“ angezeigt.
- Fällige Wiedervorlagen im Bewerbungsablauf werden gemeldet. Eine Statusänderung erfolgt gemäß der Kalenderregel oder nach bestätigtem Kontakt.
- Termine arbeiten mit lokaler Uhrzeit. Der ICS-Export schreibt UTC-Zeitpunkte für Termine mit Uhrzeit und Ganztageswerte für Wiedervorlagen.
- Kalenderdaten, Regelwahl und Meldungen bleiben in der ignorierten lokalen Datei `termine.json`.
- 10 Kalender-Tests decken Einladungen, Beginn, Ende, Ausfall am Termintag, mehrere Gespräche, Verschieben, Absagen, Wiedervorlagen, Rückgängig, Umbenennen, Löschen und Zeitumstellung ab.
- Die Monats- und Agendaansicht wurden auf einem lokalen Testserver mit synthetischen Bewerbungen bei 1200 px und 390 px geprüft. Ein Termin wurde über die Oberfläche angelegt.
- Die vollständige Testsuite war mit der offenen Korrektur aus PR #33 in einer temporären Kopie grün (376 Tests). Auf dem derzeitigen `master` besteht der bekannte T2-Fehler `test_ausschluss_mit_bindestrich`.

- Die CI-Fehler in PR #36 betrafen den T2-Ausschluss-Test. Die Testquelle wurde entsprechend PR #33 von `Eigene` auf `Stepstone` geändert. Danach bestanden alle 374 Tests in der isolierten Arbeitskopie.
