# JobScout · Produktroadmap 1–5

Stand 24.12.2026 · Planung nach [T1–T10](Plan-Einrichtung-Scoring-Desktop.md) · Basis `410234b` (master nach PR #44)

**Ziel:** Wer eine Stelle gefunden hat, kann sie auf dem eigenen Rechner bewerten, Unterlagen vorbereiten und den nächsten Termin verfolgen. Das soll auch ohne KI, Terminalkenntnisse oder Erfahrung im Vertrieb funktionieren.

Der Produkt-Audit auf `76c1140` hat die Browseroberfläche mit synthetischen Daten geprüft. Der Programmstand entspricht dem Merge von T10. Die 439 erfolgreichen Tests sind der damalige Ausgangsstand. Externe Stellenquellen, generierte Texte und die Installation auf frischen Zielgeräten brauchen eine eigene Abnahme. Für die Häufigkeit der beobachteten Probleme fehlen Nutzungsdaten.

## Reihenfolge und Abhängigkeiten

Jeder Auftrag hat einen eigenen Detailplan, einen eigenen späteren PR und beobachtbare Abnahmekriterien. Die Reihenfolge folgt der Dringlichkeit. Der Aufwand ist relativ geschätzt. S bedeutet klein, M mittel und L groß. Der erwartete Nutzen reicht von 1 für eine kleine Erleichterung bis 5 für einen wieder zugänglichen Kernablauf oder den Schutz vor schwerem Schaden.

| Rang | Priorität und Auftrag | Nutzerergebnis | Nutzen | Aufwand | Voraussetzung |
|---|---|---|---:|---|---|
| 1 | Jetzt · [R1 – Tracker lokal halten](auftraege/R1-Tracker-Datenschutz.md) | Eigene Einträge bleiben beim Update erhalten und künftig aus Git heraus | 5 | S für Git-Regeln, M mit Umzug | Übergang für bestehende Checkouts vor der Entfernung klären |
| 2 | Jetzt · [R2 – Bewerbung ohne KI](auftraege/R2-Bewerbung-ohne-KI.md) | Stellenbezogene Unterlagen vorbereiten und den Status ohne Doppelerfassung pflegen | 5 | M | Bestehende Analysefälle und Tracker von R1 berücksichtigen |
| 3 | Als Nächstes · [R3 – Desktop-Auslieferung](auftraege/R3-Desktop-Auslieferung.md) | Installation und Übernahme bestehender Daten ohne Terminal | 5 | L | T9/T10, R1 für Altbestände, Zertifikate für signierte Pakete |
| 4 | Als Nächstes · [R4 – Suchprofil und Aktualität](auftraege/R4-Neutraler-Start-und-Aktualitaet.md) | Eigene Suchziele bestimmen die Treffer und die Punkte sind erklärbar | 4 | M | T3–T6 und T7, unabhängig von der Paketierung testbar |
| 5 | Erst validieren · [R5 – Stellen aus dem Browser](auftraege/R5-Browser-Import-validieren.md) | Weniger Übertragungsarbeit bei extern gefundenen Anzeigen | 4 angenommen | S für Test, M für möglichen Prototyp | T7 als Vergleich, Entscheidung nach Messung |

Die Aufwände sind Planungsschätzungen. S umfasst eine eng begrenzte Änderung oder einen Vergleichstest, M mehrere zusammenhängende Arbeitsschritte und L die Abnahme auf mehreren Systemen mit externen Voraussetzungen. Vor dem Start jedes Auftrags den aktuellen Stand gegen die genannten Funktionen prüfen.

## Lieferfolge

1. **Daten schützen.** R1 in einer Wegwerfkopie durchspielen. Vor dem Wechsel auf eine Version ohne versionierte CSV müssen Bestandsnutzer ihren Tracker sichern und prüfen können. Die Umstellung erst nach dem erfolgreichen Update-Test freigeben.
2. **Bewerbung durchgängig machen.** R2 kann parallel zur Umzugsvorbereitung entstehen. Die Abnahme verwendet den künftigen lokalen Tracker und einen bestehenden Eintrag. Der Status darf beim erneuten Öffnen des Falls nicht zurückspringen.
3. **Desktop und Suchprofil abnehmen.** Für R3 die Geräteprüfung und Signierung früh vorbereiten. R4 kann während der Wartezeit umgesetzt werden. Für die allgemeine Freigabe beide Änderungen im selben installierten Kandidaten prüfen.
4. **Browser-Import entscheiden.** R5 misst zuerst den heutigen Textimport gegen einen einfachen Prototyp. Die Entscheidung über Entwicklung und Verteilung der Erweiterung erfolgt danach.

## Gemeinsame Abnahme

Als durchgängiges Beispiel dient eine fiktive Person aus dem Einkauf. Eine zweite Testperson besitzt bereits ein Vertriebsprofil, einen bearbeiteten Analysefall, einen Tracker-Eintrag und einen Gesprächstermin. Alle Beispiele sind synthetisch.

| Prüffall | Erwartung | Verantwortlicher Auftrag |
|---|---|---|
| Bestehende Installation aktualisieren | Tracker, Notizen und Termin bleiben zusammen, die Arbeitsdatei ist in Git unsichtbar | R1, R3 |
| Frische Installation ohne KI | Eigene Rolle eingeben, pausieren, fortsetzen und erste eigene Anzeige nachvollziehbar bewerten | R3, R4 |
| Anzeige bis zur Bewerbung bearbeiten | Lebenslauf anpassen, eigenes Anschreiben speichern, PDFs erzeugen und denselben Eintrag wieder öffnen | R2, R3 |
| Interview verschieben, sichern und wiederherstellen | Nach Neustart erscheinen genau ein Termin und der erwartete Bewerbungsstatus | R1, R2, R3 |
| Dieselbe Anzeige erneut importieren | Vor dem Speichern ist eine mögliche Dublette erkennbar, Abbrechen erhält den alten Stand | R4, R5 |

**Für jeden Umsetzungs-PR:** Ausgangsstand und Testdaten benennen, passende Regressionstests ergänzen, `python3 -m unittest` ausführen und den betroffenen Weg in der Oberfläche prüfen. Zu jedem neuen Dialog gehören Tastatur, Fokus, Abbruch, Ladezustand, verständliche Fehler und erneuter Versuch. Für Datenänderungen auch Neustart, Wiederherstellung und bisherige Dateiformate prüfen. Testdaten liegen in einem temporären `JOBSCOUT_DATA_DIR`. Protokolle enthalten nur synthetische Beispiele.

**Freigabe:** Jeder PR nennt seinen Auftrag, geprüfte Systeme, offene Grenzen und Rückweg. Marc entscheidet über den Merge. R3 dokumentiert separat, welche Pakete auf echten Geräten geprüft wurden. Für R5 ist auch ein begründetes Ende nach dem Nutzertest ein vollständiges Ergebnis.

## Bewusst zurückgestellt

- **Kalender in beide Richtungen synchronisieren.** Der [ICS-Export](../app/kalender.js) deckt die Übergabe an einen externen Kalender ab. Erst bei belegten Konflikten durch veraltete Termine prüfen, ob lesender Zugriff auf belegte Zeiten genügt.
- **Bewerbungen automatisch versenden.** Die geprüfte Hürde tritt bereits beim Vorbereiten der Unterlagen auf. R2 bringt zuerst die eigene Prüfung und Freigabe der Texte bis zum Abschluss.
- **Weitere KI-Anbieter.** Zusätzliche Anbieter lösen die Sperre bei ausgeschalteter KI nicht. R2 nutzt vorhandene manuelle Editoren.
