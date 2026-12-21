# T7 – Nachbesserung beim Stellen-Import

Bezugsauftrag: [Gesamtplan Einrichtung, Scoring und Desktop](../Plan-Einrichtung-Scoring-Desktop.md), Teilauftrag T7.

## Umsetzung

- Importierte Stellen behalten ihren NEU-Status bei der ersten Neubewertung.
- Der Score wird vor dem Schreiben in die Gesehen-Datenbank berechnet, damit der Skill-Radar den tatsächlichen Wert erhält.
- Ein Regressionstest prüft beide Werte nach dem Import.

## Prüfung

Die vollständige Testsuite war in einer isolierten Kopie mit der offenen T2-Korrektur aus PR #33 grün (367 Tests). Auf `master` besteht der bekannte T2-Fehler `test_ausschluss_mit_bindestrich`.

Die CI-Fehler in PR #35 betrafen den T2-Ausschluss-Test. Die Testquelle wurde entsprechend PR #33 von `Eigene` auf `Stepstone` geändert, damit der Test den Ausschluss einer externen Stelle prüft. Anschließend bestanden alle 365 Tests in der isolierten Arbeitskopie.
