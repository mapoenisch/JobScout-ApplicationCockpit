# T4 – Scoring-Prüflauf

Grundlage ist der [Gesamtplan](../Plan-Einrichtung-Scoring-Desktop.md#t4-prüflauf-für-das-scoring).

## Umsetzung

- Nach der Stellensuche werden Auffälligkeiten automatisch im Suchprotokoll ausgegeben. Unter **Einstellungen → Scoring-Engine → Scoring-Prüflauf** steht die aktuelle Auswertung bereit und kann auf Klick mit den Arbeitsregeln neu berechnet werden.
- Der Prüflauf umfasst Wunschtitel unter 50 Punkten, Spitzenreiter ohne Wunschtitel, dominante Regeln, fehlende Begriffstreffer, doppelte Synonymbeiträge, widersprüchliche Regeln und häufige Ausschlüsse. Ein vollständig aussortierter Bestand erhält einen gesonderten Hinweis.
- Die Stichprobe enthält bis zu zwölf Stellen aus den Top-Treffern, der Gruppe unter der Schwelle und den ausgeschlossenen Stellen. Für jedes Urteil wird mit dem regulären Scorer verglichen, ob der Score die persönliche Auswahl abbildet.
- Verbessert eine einzelne Regeländerung die Übereinstimmung innerhalb der Stichprobe, erscheint ein Vorschlag mit vorherigen und neuen Scores. Marc kann den Vorschlag in die Änderungsvorschau übernehmen und erst anschließend ausdrücklich speichern.

## Prüfkriterien

- Beide Scoring-Modi werden geprüft. Begriffsvarianten und die tatsächlichen positiven Beiträge werden berücksichtigt. Bei Ausschlüssen werden die übrigen Treffer ohne dauerhafte Änderung der Stelle ermittelt.
- Ein Ausschluss gilt als auffällig, wenn er auf mindestens 20 % aller Stellen trifft. Eine Regel gilt als dominant, wenn ohne sie mindestens 70 % der bis zu zehn besten Treffer unter 50 Punkte fallen.
- Die Auswertung arbeitet lokal und ohne KI. Die Urteile werden für die laufende Ansicht im Browser gehalten.
- Die Volltests und die Browser-Abnahme müssen den bestehenden Scoring-Ablauf und die Vorschau bestätigen.
