# U5 · Nutzen einer Browser-Erweiterung vor dem Bau prüfen

[Umbauplan](../Plan-Umbau-Produkt-Audit.md) · Erst validieren · möglicher Mehrwert · Nutzen 4/5 angenommen · Aufwand S für die Studie

**Offene Frage.** Der Textimport funktioniert. Wie oft Bewerber zwischen Portal und JobScout wechseln und wie viel Zeit sie durch vorausgefüllte Felder sparen, ist offen.

## Versuch

1. Den Aufbau aus `ea46786` mit [R5](R5-Browser-Import-validieren.md) abgleichen. Nach Übernahme die Anleitung in `tests/importstudie/README.md` befolgen. Testlauf und Auswertung mit künstlichen Messwerten prüfen. Diese Werte von der eigentlichen Studie ausschließen.
2. Fünf Personen bearbeiten jeweils sechs synthetische Anzeigen. Je drei Aufgaben führen über den heutigen Textimport und über eine simulierte Vorbelegung. Reihenfolge gemäß R5 wechseln. Dieselben Zielfelder und dieselbe Prüfung vor dem Speichern verwenden.
3. Pro Aufgabe Zeit, Korrekturen, falsche Übernahmen und Abbrüche anonym erfassen. Je Person den Zeitgewinn gegenüber dem bisherigen Weg berechnen. Fehlende Aufgaben offen ausweisen. Keine echten Portalzugänge, Anzeigen oder Bewerberdaten sammeln.
4. Ergebnisse als Entscheidung mit Teilnehmerzahl, Zeitvergleich je Person, Fehlern je Weg und Grenzen festhalten. Eine unvollständige Studie bleibt offen.

## Entscheidung und Rückweg

| Beobachtung | Folgeschritt |
|---|---|
| Mindestens vier von fünf Personen jeweils mindestens 30 % schneller, mindestens 14 von 15 Aufgaben mit Vorbelegung korrekt, keine zusätzlichen Fehlübernahmen gegenüber dem Textimport | Separaten technischen Versuch für die zwei häufigsten Seiten und einen Browser planen. |
| Zeitgewinn mit wiederkehrenden Feldfehlern | Betroffene Felder im Textimport verbessern und einmal erneut vergleichen. |
| Zu wenig Zeitgewinn oder überwiegend interne Suche | Textimport beibehalten und Erweiterung zurückstellen. |

Bei positivem Ergebnis die markierte Anzeige nach Nutzeraktion einmalig vom Browser an die lokale Importvorschau übertragen. Vorhandene Prüfung und Dublettenkontrolle wiederverwenden. Geschlossene App, Wiederholung und Abbruch ohne Doppelanlage testen. Änderungen an Portalseiten verursachen laufende Pflege. Die Simulation belegt keine zuverlässige Erkennung auf echten Websites.

Zum Beenden den lokalen Versuchsserver stoppen. Produktion, Suchprofil und Tracker bleiben unverändert. Eine Erweiterung oder dauerhafte Synchronisierung gehört nicht zu U5.
