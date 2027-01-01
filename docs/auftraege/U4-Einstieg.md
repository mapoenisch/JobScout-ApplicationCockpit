# U4 · Ohne KI und ohne Vertriebsbezug zur ersten Mappe

[Umbauplan](../Plan-Umbau-Produkt-Audit.md) · Als Nächstes · Mehrwert · Nutzen 4/5 · Aufwand S–M

**B4 und B5, reproduziert.** Nach übersprungener Einrichtung fällt der fehlende Name erst beim PDF-Export auf. Das Profil nennt Vertrieb und Claude auch bei einer Logistikstelle mit deaktivierter KI.

**Voraussetzungen.** [R2](R2-Bewerbung-ohne-KI.md) und [R4](R4-Neutraler-Start-und-Aktualitaet.md) auf dem Zielstand prüfen. Einen leeren Datenordner und einen synthetischen Bestandsnutzer getrennt testen.

## Umsetzung

1. In [app/analyse.js](../../app/analyse.js) die bestehenden Exportprüfungen beim Einstieg in die manuelle Vorbereitung wiederverwenden. Fehlende Angaben wie Name oder berufliche Station und die Verfügbarkeit des PDF-Werkzeugs früh anzeigen. Entwürfe ohne vollständiges Profil zulassen. Keine neuen Pflichtfelder erfinden.
2. Für den Namen eine kurze Ergänzung direkt im Ablauf anbieten. Bei Wechsel zum Profil zuerst den Entwurf sichern. Fall und Schritt merken, nach Rückkehr Voraussetzungen neu prüfen und Fokus zurücksetzen. Bei Speicherfehler Eingaben erhalten. Abbrechen verändert keine Profildaten.
3. In [app/lebenslauf.js](../../app/lebenslauf.js) und [app/einrichtung.js](../../app/einrichtung.js) neutrale Hinweise einsetzen, etwa „Welche Aufgaben interessieren dich besonders?“. Rollenspezifische Beispiele nur bei gewählter Rolle zeigen. Anbieter nur im tatsächlich verwendeten Modus erwähnen. Beispiele nie speichern oder als Bewerberfakten exportieren.

## Abnahme und Rückweg

- Einrichtung pausieren, Logistikstelle ohne Veröffentlichungsdatum aufnehmen, KI auslassen. Fehlende Angaben sind vor dem Export erkennbar. Kein Aktualitätsbonus für das Erfassungsdatum.
- Per Tastatur den Namen ergänzen, zurückkehren, eine Station und einen Brief erfassen. Die PDF enthält die eigenen Angaben. Die Pipeline übernimmt die Stelle genau einmal.
- Bei Abbruch und Neuladen bleiben gespeicherte Entwürfe erhalten. Bei fehlendem PDF-Werkzeug erscheint eine konkrete Hilfestellung. Bei bestehendem Profil bleiben individuelle Eingaben und Bewertungsregeln unverändert.
- Bei Problemen mit der direkten Eingabe den bestehenden Profilweg mit Rücksprung zum Fall verwenden. Frühe Hinweise und bisherige Exportprüfung erhalten.
