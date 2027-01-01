# U2 · Aktuelle Bewerbungsunterlagen sicher auswählen

[Umbauplan](../Plan-Umbau-Produkt-Audit.md) · Jetzt · essenziell · Nutzen 5/5 · Aufwand M

**B2, reproduziert.** Nach einer Textänderung verwirft der Abschluss die Verweise auf Anschreiben und Mappe. Unter „Nach Bewerbung“ bleiben die alten PDFs ohne Warnung unter „Sonstiges“ erreichbar. Gleichzeitig meldet die Ansicht, es seien keine Unterlagen vorhanden.

**Voraussetzung.** Den manuellen Weg aus [R2](R2-Bewerbung-ohne-KI.md) auf dem Zielstand bestätigen. U1 bei Übernahme der Tracker-Änderungen aus R2 erneut prüfen.

## Umsetzung

1. In [analyse.py](../../analyse.py) und [app/analyse.js](../../app/analyse.js) die Wege vom Bearbeiten bis zum Export erfassen. Mit [dokumente_api](../../jobscout_app.py) und der Ansicht in [lebenslauf.js](../../app/lebenslauf.js) abgleichen. Auch den separaten Mappenbau und Einzel-Downloads berücksichtigen.
2. Beim Export Fall-ID, Dokumentart, relativen Pfad, Erstellungszeit und Stand der verwendeten Eingaben lokal festhalten. Keine Kopien von Brief- oder Profildaten in Metadaten ablegen. Pfade mit `plattform.pfad_in` prüfen. Dateinamen oder Firma allein reichen zur Zuordnung nicht aus.
3. Abhängigkeiten auswerten. Ein neuer Brief betrifft Brief und Mappe, eine geänderte Station Lebenslauf und Mappe, geänderte Nachweise die betroffenen Mappen. Gemeinsame Kontaktdaten bei allen betroffenen Dokumenten berücksichtigen. Nach externem Austausch oder fehlenden Metadaten „Stand unbekannt“ anzeigen.
4. Überall dieselben Zustände verwenden. Aktuelle Dokumente direkt anbieten, ältere als „Veraltet“ mit „Neu erstellen“ kennzeichnen. Frühere Fassungen auf ausdrückliche Auswahl zugänglich lassen. Keine leere Ansicht melden, solange Dateien vorhanden sind.
5. Neue Ausgaben zunächst separat erstellen. Erst nach erfolgreichem Export zuordnen und den Stand erneut abgleichen. Bei Abbruch, Speicherfehler oder einer Änderung während des Exports darf keine falsche aktuelle Version erscheinen.

## Abnahme und Rückweg

- Mit zwei Positionen derselben Firma drei PDFs je Fall erstellen. Das erste Anschreiben ändern und neu laden. Nur betroffene Dokumente des ersten Falls sind veraltet. Der Lebenslauf bleibt aktuell.
- Nach Neubau den Inhalt der geöffneten PDF prüfen. Der neue Text steht in Brief und Mappe. Frühere Fassungen bleiben erhalten. Abbruch erzeugt keine neue aktuelle Fassung.
- Altdateien, fehlende Dateien und allein vorhandene Dateien unter „Sonstiges“ prüfen. Kein falscher Leerzustand, keine automatische Zuordnung nach Firmenname.
- Bei fehlerhafter Zuordnung auf eine Dateiliste mit „Stand unbekannt“ zurückschalten. Metadaten optional halten und keine Originale löschen.
