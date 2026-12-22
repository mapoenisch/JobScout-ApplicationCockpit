# T6 – Einrichtungsassistent, Touren und Startseite

Grundlage ist der [Gesamtplan](../Plan-Einrichtung-Scoring-Desktop.md#t6-einrichtungsassistent-touren-und-startseite).

## Umsetzung

- Beim ersten Start führt ein optionaler Assistent durch Willkommen, Profil, Präferenzen, Suchprofil, KI und Stellensuche. Jeder Schritt kann übersprungen werden. Fortschritt und Arbeitskopien bleiben in der ignorierten lokalen Laufzeitablage erhalten. Bestandsnutzer mit Profil und Stellen gelangen direkt ins Cockpit.
- Das Profil kann direkt eingegeben oder ein Lebenslauf lokal für den späteren Import bereitgelegt werden. Erst durch die ausdrückliche Auswahl eines KI-Werkzeugs und „Mit gewählter KI auslesen“ beginnt der Import. Die vorhandene Importprüfung mit Belegwarnungen und Übernahmeentscheidung wird wiederverwendet.
- Die Kurzfassung der Scoring-Engine speichert Titel, Arbeitsmodell, Wunschorte, Umkreis, Gehalt und No-Gos. Das Suchprofil übernimmt diese Vorschläge und prüft Konflikte mit den aktiven Regeln aus T5.
- Die KI-Auswahl zeigt installierte Werkzeuge und den Ollama-Status. Neue Nutzer können ohne KI fortfahren.
- Die erste Suche zeigt den Fortschritt je Quelle, fehlgeschlagene Abfragen und bis zu fünf bewertete Treffer mit Gründen. Bei einer fehlgeschlagenen Suche bleiben alle Eingaben gespeichert.
- Die Startseite zeigt bis zur ersten Suche den Einrichtungsstand und eine nächste Aktion. Danach erscheinen Meilensteine für tatsächlich gefundene Stellen und neue Bewerbungen. Bereits vorhandene Trackerzeilen zählen dabei nicht als neu erreichte Meilensteine.
- Für Stellen, Analyse, Pipeline, Lebenslauf, Unterlagen, Interview und Skill-Radar gibt es kurze kontextbezogene Hinweise. Sie erscheinen einmal automatisch, sind über „?“ erneut aufrufbar und lassen sich in den Einstellungen ausschalten. Dort kann auch der Assistent neu gestartet werden.

## Prüfung

- Lokale Zustandsübergänge, Wiederaufnahme, Upload-Validierung, ausdrückliche KI-Auswahl, Bestandsnutzer, Suchprofil, Remote-Ausschlüsse, Touren und Fortschrittsmeldungen werden mit Unit- und Integrationstests geprüft.
- Die Browser-Abnahme verwendet isolierte synthetische Daten und eine simulierte Stellensuche, um keine echten Stellenquellen oder KI-Dienste aufzurufen. Desktop und Mobilansicht werden im bestehenden Designsystem geprüft.
