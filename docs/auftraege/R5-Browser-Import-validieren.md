# R5 – Prüfen, ob eine Browser-Erweiterung den Stellenimport erleichtert

[Gesamtplan](../Plan-Produktroadmap-1-5.md) · Erst validieren · möglicher Mehrwert · Nutzen 4/5 angenommen · Aufwand S für Validierung, M für möglichen Prototyp

**Entscheidungsfrage:** Wie viel Zeit und Korrekturarbeit spart die Übernahme einer extern gefundenen Anzeige gegenüber dem heutigen Textimport mit Vorschau?

## Bestehender Weg und Vergleich

Unter „Stellen → Text einfügen“ kann man bereits Text und Metadaten eingeben, die erkannten Felder korrigieren, die Bewertung prüfen und die Anzeige speichern. [T7](T7-Stellen-Import-Korrektur.md) und [stellen_import.py](../../stellen_import.py) liefern dafür die Grundlage. Im Audit funktionierte dieser Weg. Die Zeitersparnis einer Erweiterung ist offen.

Teal und Huntr beschreiben das Übernehmen einer geöffneten Anzeige in ihren Tracker. Bei unterstützten Seiten sind Felder vorbelegt und vor dem Speichern korrigierbar. Der Vergleich betrifft die Erfassung, weitere Abofunktionen spielen für den Test keine Rolle. Dokumentationsstand 24.12.2026, Bedienung der Wettbewerber anhand ihrer Anleitungen beurteilt. [Teal Job Search Companion](https://help.tealhq.com/en/articles/9524956-teal-job-search-companion-bookmark-jobs) und [Huntr Job Clipper](https://help.huntr.co/en/articles/11479680-saving-jobs-to-huntr)

[Lokale Studie starten, moderieren und auswerten](../../tests/importstudie/README.md). Der technische Probelauf mit sechs Anzeigen ist abgeschlossen. Die fünf Nutzertests stehen aus.

## A. Kleiner Vergleich vor der Entwicklung

1. Fünf Personen einbeziehen, die regelmäßig außerhalb von JobScout Stellen speichern. Vorab erfragen, wie viele eigene Anzeigen sie zuletzt übernommen haben, welche Browser sie verwenden und bei welchen Feldern sie nacharbeiten.
2. Drei Paare vergleichbarer synthetischer Anzeigen vorbereiten. Ein Paar stammt aus einer typischen Jobbörse, eines aus einer Firmenkarriereseite, eines enthält unvollständige Angaben. Titel, Firma, Ort, Link und relevante Textabschnitte als geprüfte Referenz festhalten.
3. Weg A ist der heutige Textimport. Weg B ist eine lokale Simulation mit vorausgefüllter Importvorschau nach einer bewussten Browseraktion. Die Simulation macht die angenommene Felderkennung transparent. Bei fehlenden Angaben müssen beide Wege dieselbe Korrektur erlauben.
4. Jede Person bearbeitet drei Anzeigen je Weg. Reihenfolge von A und B sowie Zuordnung der Anzeigen abwechseln. Die Zeit beginnt bei der geöffneten Anzeige und endet mit dem korrekt gespeicherten Datensatz. Hilfe, abgebrochene Aufgaben, Korrekturen und falsche Übernahmen separat zählen.
5. Einen zweiten Import derselben Anzeige und einen abgebrochenen Import als zusätzliche Fehlerfälle prüfen. Pro Person nur anonyme Kennung, Weg, Testfall, Dauer, Fehler und kurze Begründung der Präferenz erfassen.
6. Pro Person die mittlere der drei gemessenen Zeiten je Weg vergleichen. Zeitgewinn als Anteil der Zeit von A berechnen. Abbrüche separat ausweisen und bei der Erfolgsquote mitzählen. Die kleine Stichprobe dient der Entscheidung über einen Prototyp.

## B. Vorab vorgeschlagene Entscheidungsregeln

| Ergebnis | Entscheidung |
|---|---|
| Mindestens vier von fünf Personen sind jeweils mindestens 30 % schneller, insgesamt mindestens 14 von 15 Aufgaben auf Weg B korrekt, höchstens so viele falsche Übernahmen wie bei A | Technische Machbarkeit auf den zwei häufigsten Seiten mit einem Browser prüfen |
| Zeitgewinn vorhanden, Fehler häufen sich bei denselben Feldern | Diese Felder im bestehenden Import verbessern und den Vergleich einmal wiederholen |
| Geringer Zeitgewinn oder die meisten Personen nutzen vorwiegend die interne Suche | Ergebnis dokumentieren und den Textimport beibehalten |

Die Schwellen sind Vorschläge für den Test. Ein Erfolg der Simulation belegt den Wert vorausgefüllter Felder. Wie zuverlässig die Felder auf echten Webseiten erkannt werden, prüft erst der technische Versuch.

## C. Technischer Versuch nach positiver Entscheidung

1. **Datenrichtung:** Nur die vom Nutzer gewählte aktive Anzeige aus dem Browser an die lokale JobScout-Vorschau übertragen. Vorgesehen sind Titel, Firma, Ort, bereinigter Link, Anzeigentext und gegebenenfalls Veröffentlichungsdatum. Keine Bewerbungsdaten zurück auf das Portal schreiben.
2. **Übergabe vergleichen:** Zuerst eine vom Nutzer ausgelöste Kopie und das Einfügen in den vorhandenen Dialog testen. Falls der zusätzliche Wechsel den Zeitgewinn aufzehrt, eine lokale, explizit gekoppelte Übergabe untersuchen. Wechselnde Desktop-Ports, geschlossene App und mehrere Datenordner berücksichtigen. Keine pauschale Freigabe der Cockpit-API für Webseiten.
3. **Verarbeitung wiederverwenden:** Die vorhandenen Schritte `/api/stellen/import/vorbereiten`, `/api/stellen/import/pruefen` und `/api/stellen/import/speichern` innerhalb des Cockpits weiterverwenden. Vor jeder Speicherung Titel, Firma, Quelle, Score und Dubletten zeigen. Übertragenen Text wie beim bisherigen Import als Rohdaten behandeln. Keine automatische KI-Verarbeitung.
4. **Fehler abfangen:** Fehlen Felder, den markierten Text zur Korrektur anbieten. Ist JobScout geschlossen, eine verständliche Startanleitung mit Wiederholungsmöglichkeit zeigen. Abbruch legt keine Stelle an. Ein erneuter Versuch nach Verbindungsabbruch prüft zuerst den Bestand.
5. **Pflege kalkulieren:** Pro unterstützter Quelle eine synthetische Beispielseite und ein Beispiel mit geändertem Aufbau testen. Für Browserupdates, Berechtigungsprüfung, Verteilung und defekte Seitenerkennung einen Verantwortlichen und ein Wartungsbudget festlegen. Bei unzuverlässiger Erkennung den Textimport als Rückweg anbieten.

## Ergebnis für die Entscheidung

Den heutigen [Importdialog](../../app/app.js), die [Importtests](../../tests/test_stellen_import.py) und die vorgeschlagene Übergabe mit identischen Fällen vergleichen. Im späteren PR die anonymen Ergebnisse je Aufgabe, Fehlerquoten, unterstützten Browser und offenen Wartungskosten ausweisen. Als Abschluss reicht eine begründete Entscheidung für den bestehenden Import, eine kleinere Verbesserung im Cockpit oder einen eigenen Entwicklungsauftrag für die Erweiterung.
