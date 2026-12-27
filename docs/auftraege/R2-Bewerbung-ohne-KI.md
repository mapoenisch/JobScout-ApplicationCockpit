# R2 – Eine Bewerbung ohne KI bis zum Abschluss vorbereiten

[Gesamtplan](../Plan-Produktroadmap-1-5.md) · Jetzt · essenziell · Nutzen 5/5 · Aufwand M

**Nutzerziel:** Ich kann eine gespeicherte Anzeige mit einem eigenen Lebenslauf bearbeiten, ein Anschreiben verfassen und meinen Bewerbungsstatus verfolgen. Wenn ich bereits fertige Unterlagen habe, kann ich sofort den Status pflegen.

## Reproduktion und vorhandene Bausteine

1. Mit leerem Testordner starten, bei KI „Später entscheiden“ wählen und die Suche verschieben.
2. Unter „Stellen“ eine eigene Anzeige per Text speichern und „Analysieren“ öffnen.
3. „Stelle analysieren“ verweist auf KI-Einstellungen. Schritt 2 bietet erneut die Analyse an. Ab Schritt 3 sperrt [schrittFrei](../../app/analyse.js) den weiteren Weg. Der Abschluss verlangt Lebenslauf und Anschreiben.
4. Über „Pipeline → Bewerbung hinzufügen“ lassen sich Firma und Position von Hand erneut eingeben.

[analyse.py](../../analyse.py) bietet bereits `fall_cv_waehlen` für die Arbeitskopie, `fall_cv_speichern`, `anschreiben_speichern` für freien Text sowie `tracker_vorschlag`. [jobscout_app.py](../../jobscout_app.py) verarbeitet den Tracker über `tracker_aktion`. Diese Bausteine zuerst mit einem Fall ohne Analyseergebnis prüfen.

## Umsetzung

### A. Status sofort erfassen

1. In der Stellenansicht des Falls „In Pipeline übernehmen“ anbieten. Den bestehenden Dialog mit Firma, Position, Link und „Vorbereitet“ vorbelegen. Fehlende Firma direkt im Dialog ergänzen lassen. Der Status „Beworben“ bleibt eine bewusste Auswahl.
2. Dieselbe Trefferprüfung beim frühen Einstieg und im Abschluss verwenden. Bei eindeutigem Link den bestehenden Eintrag öffnen. Bei fehlendem Link Firma und Position als Hinweis nutzen. Bei mehreren Treffern die Zuordnung bestätigen lassen, unterschiedliche Anzeigen derselben Firma getrennt halten.
3. Nach erfolgreicher Anlage aus dem Fall direkt zur Karte springen und die Rückkehr zum Fall ermöglichen. Wiederholtes Speichern, Doppelklick und Wiederholung nach einem Verbindungsfehler dürfen keinen zweiten Eintrag erzeugen. Vorhandene Notizen, Termine und fortgeschrittene Status bewahren.
4. Die Zuordnung nach Neuladen und nach Sortieren der CSV nachprüfen. Eine veränderliche Zeilennummer eignet sich nur für die aktuelle Anzeige. Vor einer dauerhaften Verknüpfung die vorhandene Identifikation von Tracker und Kalender abgleichen.

### B. Unterlagen eigenständig bearbeiten

1. Bei ausgeschalteter KI im ersten Schritt die Hauptaktion „Manuell vorbereiten“ zeigen. Für den Wechsel aus einem laufenden KI-Fall die gespeicherten Ergebnisse anbieten und eigene Änderungen übernehmen. Ungespeicherte Eingaben vor dem Wechsel sichern.
2. Einen manuellen Weg **Stelle → Lebenslauf → Anschreiben → Abschluss** anbieten. Analyse und Vergleich dürfen offen bleiben. Fortschrittsanzeige, Tastaturreihenfolge und Fortsetzen nach Neustart bilden den gewählten Weg ab. Keine künstlichen Analyseergebnisse eintragen.
3. Ohne Bibliothekseintrag zu „Lebenslauf anlegen“ oder „Vorhandenen Lebenslauf wählen“ führen. Einen tatsächlich KI-freien Einstieg über den bestehenden Editor prüfen. Die Arbeitskopie bearbeiten, den ursprünglichen Lebenslauf nur nach ausdrücklicher Übernahme aktualisieren.
4. Leeres Anschreiben als editierbaren Entwurf öffnen. Eigene Texte einfügen, speichern und erneut bearbeiten können. Vor einer späteren KI-Neuerstellung den vorhandenen Text schützen. Fehlende Kontaktdaten oder leere Texte am betroffenen Feld erklären.
5. Einzelne PDFs unabhängig voneinander freigeben, sobald das jeweilige Dokument vollständig ist. Für die komplette Mappe die vorhandenen Voraussetzungen und Nachweise prüfen. Bei fehlendem PDF-Werkzeug den Entwurf erhalten und nach Einrichtung des Werkzeugs erneut exportieren lassen.
6. Bei bestehendem KI-Modus die bisherigen Analyse-, Vergleichs- und Vorschlagsfunktionen beibehalten. Manuelle Schritte lösen keine Anbieteranfrage aus. Inhalte einer Stellenanzeige bleiben Rohdaten.

## Abnahme

| Ausgangslage und Handlung | Erwartetes Ergebnis |
|---|---|
| KI aus, neue Anzeige, leerer CV-Bestand | Ein eigener Lebenslauf und ein selbst geschriebenes Anschreiben lassen sich nach Neustart weiterbearbeiten und als PDFs öffnen |
| Bereits extern beworben, keine Unterlagen in JobScout | Eintrag direkt aus dem Fall mit korrektem Datum und Wiedervorlage anlegbar |
| Gleiche Stelle erneut öffnen, Doppelklick, Antwort beim Speichern verloren | Genau eine Karte, Status und Termin erhalten, Zuordnung erkennbar |
| Zwei unterschiedliche Stellen beim gleichen Arbeitgeber | Beide bleiben getrennt, ein Zweifelsfall ist korrigierbar |
| Speichern schlägt fehl, danach Ansicht wechseln und zurückkehren | Fehler lesbar, Entwurf wiederherstellbar, erneuter Versuch erfolgreich |
| Alter KI-Fall mit bearbeitetem Text, Modus wechseln und zurück | Eigene Änderungen bleiben erhalten, bisherige Vorschläge sind weiterhin nachvollziehbar |

[Analyse-Tests](../../tests/test_analyse_lokal.py) mit gesperrten Anbieteraufrufen und [Tracker-Tests](../../tests/test_tracker_aktion.py) ergänzen. Im Browser die Strecke per Tastatur durchspielen, beide exportierten PDFs öffnen und auf Inhalt, abgeschnittene Zeilen und Seitenumbrüche prüfen. Bei Rückkehr zur vorherigen Version müssen gespeicherte Texte und Tracker-Einträge lesbar bleiben. Automatisches Versenden ist außerhalb dieses Auftrags.
