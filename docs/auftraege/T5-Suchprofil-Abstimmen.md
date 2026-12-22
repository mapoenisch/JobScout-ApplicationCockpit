# T5 – Suchprofil mit der Scoring-Engine abstimmen

Grundlage ist der [Gesamtplan](../Plan-Einrichtung-Scoring-Desktop.md#t5-suchprofil-mit-der-scoring-engine-abstimmen).

## Umsetzung

- Unter **Einstellungen → Suchprofil** werden positiv bewertete Wunschrollen und Orte aus dem aktiven Scoring vorgeschlagen. Der persönliche Umkreis lässt sich mit einem Ort oder einzeln übernehmen.
- Der Abgleich meldet vorhandene und gerade eingetippte Suchbegriffe, die einer negativen Regel oder einem Ausschluss entsprechen. Schreibvarianten und Synonyme der Begriffsdatenbank werden berücksichtigt. Unter **Scoring-Engine** und **Ausschlüsse** erscheint der umgekehrte Hinweis bei einer Regeländerung.
- Die betroffene Suche lässt sich entfernen oder die Abwertung beziehungsweise der Ausschluss neutralisieren. Änderungen befinden sich bis zum Speichern in der Arbeitskopie.
- Ein ausdrücklicher Remote-Ausschluss deaktiviert die bundesweite Remote-Suche. Die reine Remote-Quelle Himalayas wird dann beim Suchlauf übersprungen. Die übrigen Quellen und die ursprüngliche Quellenauswahl bleiben nutzbar.
- Suchbegriffe mit eindeutiger gemeinsamer Schreibweise oder Synonymgruppe werden beim Abrufen der Quellen zusammengefasst. Die gespeicherte Liste lässt sich zusätzlich per Klick bereinigen.

## Abnahme

- Beide Scoring-Modi, manuelle Feinwerte, Synonyme, Abgleich beim Tippen und Ortsvorschläge werden berücksichtigt.
- Der Suchlauf und das Speichern berücksichtigen eine harte Remote-Sperre. Eine bloße Abwertung von Remote führt nicht zur Deaktivierung.
- Mit synthetischen Einstellungen wird die Bedienung im Browser einschließlich der Konfliktentscheidungen und der ungespeicherten Arbeitskopie geprüft.
