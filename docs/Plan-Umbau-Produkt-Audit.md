# JobScout · Umbau nach dem Produkt-Audit vom 1. Januar 2027

**Ziel** ist eine verlässliche Bewerbung vom ersten Entwurf bis zur Wiedervorlage. Wer in zwei Fenstern arbeitet, behält seine Notizen. Wer eine PDF auswählt, erkennt den Stand. Persönliche Daten überstehen einen Versionswechsel.

## Ausgangslage und Reihenfolge

Dieser Plan ergänzt die [Produktroadmap R1–R5](Plan-Produktroadmap-1-5.md). U1 bis U5 sind die neuen Aufträge. Jeder erhält einen eigenen Umsetzungsschritt mit Tests und PR. Der Plan-PR ändert ausschließlich Dokumentation. Marc entscheidet über den Merge jedes PRs.

| Reihenfolge | Auftrag und Ergebnis | Priorität | Nutzen / Aufwand | Startbedingung |
|---|---|---|---|---|
| 1 | [U1 · Parallele Änderungen schützen](auftraege/U1-Tracker-Konflikte.md) · Keine verlorenen Gesprächsnotizen | Jetzt | 5 / S–M | Plan gemergt |
| 2 | [U2 · Dokumentstand zeigen](auftraege/U2-Dokumentstand.md) · Aktuelle Mappe eindeutig erkennbar | Jetzt | 5 / M | Exportpfade aus R2 abgeglichen |
| 3 | [U3 · Tracker aus Git lösen](auftraege/U3-Tracker-Umstieg.md) · Updates ohne Verlust persönlicher Daten | Jetzt | 5 / S–M | Vorbereitungsstand ausgeliefert, Übernahme geprüft, Index separat freigegeben |
| 4 | [U4 · Einstieg vereinfachen](auftraege/U4-Einstieg.md) · Ohne KI und ohne Vertriebsbezug zur PDF | Als Nächstes | 4 / S–M | R2 und R4 verfügbar |
| 5 | [U5 · Importbedarf prüfen](auftraege/U5-Importentscheidung.md) · Über Browser-Erweiterung entscheiden | Erst validieren | 4 angenommen / S | Versuchsaufbau aus R5 geprüft, fünf Teilnehmende verfügbar |

Nutzen von 1 (kleine Erleichterung) bis 5 (Schutz vor schwerem Schaden). S und M stehen für kleinen und mittleren Entwicklungsaufwand. Die Schätzung für U5 betrifft die Studie. Wartezeit auf Freigaben, Geräte und Teilnehmende ist offen. Die Vorbereitung von U3 kann parallel zu U2 erfolgen. Eine ausstehende Indexfreigabe blockiert U4 und U5 nicht.

## Zwei unterschiedliche Versionsstände

Der Browser-Audit lief auf dem R5-Zweig bei `38dcd1a` einschließlich der anschließend als `b0f878e` gesicherten Änderungen. 458 Tests bestanden dort. Der Plan startet auf `master` bei `a8c85da` mit R1. Die Testergebnisse gelten nur für den geprüften Stand. Die geschlossenen PRs #48–51 belegen keine Übernahme in master.

**Testbasis für U1.** Auf `a8c85da` bestanden 443 Tests in einer temporären Kopie mit gemeinsamem Programm- und Datenordner. Bei getrenntem `JOBSCOUT_DATA_DIR` scheiterten zwei Pfadannahmen in `tests/test_scout_task.py`. Vor der U1-Abnahme die drei Pfadanpassungen aus `b0f878e` separat abgleichen. Der Scout und seine virtuelle Umgebung liegen beim Programm. Beide Testvarianten müssen mit synthetischen Daten bestehen.

Vor jedem Auftrag den aktuellen Stand mit den unten genannten Änderungen vergleichen. Bereits übernommene Funktionen durch einen Verhaltenstest bestätigen. Fehlende Voraussetzungen jeweils separat prüfen, mit den ursprünglichen Tests vorlegen und vor dem abhängigen Schritt integrieren. Den gesamten R5-Zweig pauschal zu übernehmen würde mehrere unabhängige Änderungen vermischen.

| Bisheriger Auftrag | Referenz zur Prüfung | Was erhalten oder nachgeholt werden muss |
|---|---|---|
| [R1](auftraege/R1-Tracker-Datenschutz.md) | `a8c85da`, `fda8c51`, `b0f878e` | Externe Kopie, erreichbare Sicherungen bei defekter CSV und Hinweis bei fehlendem Tracker. Vor U3 alle drei Fälle prüfen. |
| [R2](auftraege/R2-Bewerbung-ohne-KI.md) | `23de0d1` | Manuelle Arbeitskopie, Anschreiben, PDF und direkte Pipeline-Übernahme. Bei der Übernahme U1 erneut testen. |
| [R3](auftraege/R3-Desktop-Auslieferung.md) | `3815417`, `a844f3b` | Desktop-Übernahme und Paketbau separat prüfen. Vor Desktop-Freigabe Erststart und Update mit Testbestand auf macOS und Windows belegen. |
| [R4](auftraege/R4-Neutraler-Start-und-Aktualitaet.md) | `f7debe6` | Neutrale Vorgaben und korrekte Bewertung bei unbekanntem Anzeigendatum bewahren. |
| [R5](auftraege/R5-Browser-Import-validieren.md) | `ea46786` | Lokale Simulation und Auswertung für U5. Es liegen keine belegten Nutzerergebnisse vor. |

## Gemeinsame Abnahme

- Auf einem frischen Branch vom jeweils gemergten master arbeiten. Nur synthetische Daten in einem temporären `JOBSCOUT_DATA_DIR` verwenden. Programm und Datenordner getrennt lassen.
- Den Fehler zuerst reproduzieren. Danach den betroffenen Ablauf im Browser einschließlich Tastatur, Abbruch, Neuladen und Fehlermeldung prüfen. Vorher und nachher gespeicherte Daten vergleichen.
- `python3 -m unittest discover -s tests -v` ausführen und Anzahl dokumentieren. Geänderte Skripte mit `node --check` prüfen. Im PR lokale Ergebnisse, offene Prüfgrenzen und CI getrennt ausweisen.
- Bestehende Bewerbungen, Originaldateien und historische Exporte erhalten. Keine echten Bewerbungen versenden. Für Rückwege den Code zurücknehmen und Nutzerdaten erhalten.
- Erst nach grünem CI und Marcs Merge den nächsten abhängigen Auftrag beginnen. Auch nach U5 bleiben automatischer Versand, Cloud-Synchronisierung, zusätzliche KI-Anbieter und neue Dashboards außerhalb dieses Plans.
