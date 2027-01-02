# U1 · Parallele Änderungen an Bewerbungen schützen

[Umbauplan](../Plan-Umbau-Produkt-Audit.md) · Jetzt · essenziell · Nutzen 5/5 · Aufwand S–M

**B1, reproduziert.** Zwei Fenster öffnen dieselbe Bewerbung. A speichert eine Gesprächsnotiz. B verschiebt nur die Wiedervorlage. Nach „Gespeichert“ und Neuladen steht wieder die alte Notiz in der CSV. Der Bearbeitungsdialog überträgt das ganze Formular. Die vorhandene Prüfung in `tracker_aktion` bleibt dabei ungenutzt.

## Umsetzung nach dem Plan-Merge

1. In [app.js](../../app/app.js) die Aufrufer von `trackerUpdate` erfassen. In [jobscout_app.py](../../jobscout_app.py) das Verhalten von `lade_tracker`, `tracker_aktion`, Kalender und Verlaufsprotokoll prüfen. Den Fehler als Test in [test_tracker_aktion.py](../../tests/test_tracker_aktion.py) festhalten.
2. Beim Öffnen den ursprünglichen Datensatz und die sichtbaren Formularwerte getrennt festhalten. Beim Speichern nur veränderte Felder senden. Bewusst geleerte Werte mitgeben. Ausgeblendete Felder erhalten. Status, Bewerbungsdatum und Wiedervorlage gemeinsam prüfen, sobald eine Änderung die anderen Werte beeinflusst.
3. Über `pruefen` die ursprünglichen Werte der betroffenen Felder und die Identität mitsenden. Zeilennummern können sich verschieben. Auf master Firma, Position, Link und Erstelldatum abgleichen. Nach Übernahme von R2 zusätzlich die Analyse-ID einbeziehen, sofern vorhanden. Bei mehrdeutiger Zuordnung keine fremde Zeile ändern. Für Löschen den vollständigen Ausgangsstand prüfen, für Rückgängig den Zustand nach der Aktion.
4. Unter der bestehenden Schreibsperre frisch lesen, prüfen und Änderungen auf den aktuellen Eintrag anwenden. Bei Konflikt ohne Schreibvorgang, Kalenderänderung oder Verlaufsereignis abbrechen. Aufrufer ohne Prüfdaten erfassen und Kompatibilität belegen. Kein Umbau des CSV-Formats in U1.
5. Im Konfliktfall den Entwurf sichtbar und kopierbar erhalten. Aktuellen Wert und eigenen Vorschlag gegenüberstellen. Erneutes Speichern erst nach bewusster Auswahl mit aktualisierter Prüfung. Tastaturfokus auf den Hinweis setzen. Kein automatischer Wiederholungsversuch.

## Abnahme

| Versuch mit synthetischen Daten | Erwartetes Ergebnis nach Neuladen |
|---|---|
| A ändert Notiz, B verschiebt Wiedervorlage, beide Speicherreihenfolgen | Beide Änderungen bleiben erhalten. |
| A und B ändern dieselbe Notiz | Zweites Speichern meldet den Konflikt. Der erste Wert bleibt gespeichert, der zweite im Dialog. Abbruch lässt den ersten Wert stehen. |
| A verschiebt Status, B ändert ein davon abhängiges Datum | Kein widersprüchlicher Status und kein unbeabsichtigtes Überschreiben des Termins. |
| Zeile vor dem Ziel entfällt, zwei ähnliche Firmen oder identische Schlüssel | Kein Schreiben auf eine andere Bewerbung. Bei Unsicherheit neu laden lassen. |
| Rückgängig nach weiterer Änderung, veralteter Löschdialog | Neuere Daten bleiben erhalten. Kein falscher Erfolgshinweis. |
| Einzelnes Fenster, leere Notiz, Umlaute, Semikolon und Zeilenumbruch | Beabsichtigte Änderung bleibt nach Neustart erhalten. Kalender und Verlauf ändern sich nur einmal. |

Zwei echte Browserfenster gegen denselben lokalen Testserver verwenden. Ein paralleler externer CSV-Editor liegt außerhalb der Prozesssperre und braucht eine eigene Bewertung.

**Rückweg** bei Problemen mit Teiländerungen den vollständigen Ausgangsstand prüfen und jede Abweichung zur erneuten Bearbeitung melden. Keine Rückmigration der CSV erforderlich.

## Umsetzungsstand (2. Januar 2027)

- Der Dialog sendet nur geänderte Felder, dazu `basis` (vollständiger Ausgangsstand) und `stand` (Prüfsumme der CSV). Diese Angaben ersetzen `pruefen`. Der Server sucht den Eintrag über Analyse-ID oder Firma, Position, Link und Erstelldatum.
- Bei einem Konflikt antwortet der Server mit 409 und schreibt nichts. Der Dialog stellt gespeicherten und eigenen Wert gegenüber. Speichern geht erst nach einer Auswahl.
- Nicht unterscheidbare Einträge lassen sich nur ändern, solange die CSV seit dem Laden unverändert ist.
- Aufrufe ohne `basis` funktionieren wie bisher und sind weiterhin ungeschützt. Das betrifft Fenster, die vor dem Update geöffnet wurden. Die Oberfläche selbst nutzt diesen Weg nicht mehr.
- Zusätzlich: „Rückgängig“ bei automatischen Kalenderwechseln überschreibt keine später geänderte Wiedervorlage mehr.
