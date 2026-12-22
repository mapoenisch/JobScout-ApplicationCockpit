# T3 – Persönliche Scoring-Engine

Grundlage: [Gesamtplan](../Plan-Einrichtung-Scoring-Desktop.md#t3-persönliche-scoring-engine).

1. Präferenzen getrennt von den bisherigen Einstellungen validieren und speichern. Die neue Bewertung wird nur nach Aktivierung verwendet.
2. Job-Merkmale aus vorhandenen strukturierten Angaben und eindeutigen Formulierungen ableiten. Unbekannte Angaben bleiben neutral.
3. Bewertung pro Gruppe begrenzen, Synonyme berücksichtigen und jeden Treffer begründen. Geschätzte Gehälter dürfen keinen Ausschluss erzeugen.
4. Dieselbe Engine für Suche, Import, Neubewertung und Live-Vorschau einsetzen.
5. Den Fragebogen und Feinregler in die bestehende Scoring-Ansicht integrieren; vor der Übernahme eine Vorschau anbieten.
6. Testprofile für Vertrieb, Pflege und Softwareentwicklung sowie Regressionen zum bisherigen Scoring, Ausschlüssen, fehlenden Angaben und Speicherung prüfen.

## Umsetzung

- Unter **Einstellungen → Scoring-Engine** lässt sich ein persönliches Profil für beliebige Berufe bearbeiten und aktivieren. Vor dem Speichern zeigt die Live-Vorschau die geänderte Rangfolge. Die bisherigen Regeln werden bei deaktiviertem Profil weiterhin angewendet.
- Gewichte je Gruppe lassen sich begrenzen. Manuelle Feinwerte (−20 bis +20) werden separat vom Fragebogenwert gespeichert. Synonyme werden über die Begriffsdatenbank abgeglichen, Ausschlüsse lassen sich für eigene oder bewusst behaltene Stellen übergehen.
- `praeferenzen.json` und `einstellungen.json` sind in `.gitignore` eingetragen. Einstellungen und Präferenzen werden lokal gespeichert. Alte Stellenlisten bleiben lesbar.
- Die Merkmale stehen zusätzlich in der CSV-Spalte `Merkmale`. Werte aus alten Listen ohne Metadaten werden, soweit eindeutig, aus den vorhandenen Beschreibungen abgeleitet.

## Quellenprüfung

Am 21.12.2026 wurden öffentliche Beispielantworten von Arbeitsagentur, Arbeitnow und Himalayas mit neutralen Testanfragen geprüft. Für Adzuna wurden die [offiziellen Antwortbeispiele](https://developer.adzuna.com/docs/search) herangezogen.

| Quelle | Übernommene strukturierte Informationen |
|---|---|
| Arbeitsagentur | Voll-/Teilzeit, Befristung, Quereinstieg, Entfernung zum Suchort, 100 % Remote bei der entsprechenden Suche |
| Arbeitnow | Jobtypen und Tags, soweit als Arbeitszeit, Vertrag oder Tätigkeitsfeld erkennbar |
| Adzuna | Gehaltsspanne, Schätzkennzeichen, Vertragsart, Arbeitszeit und Kategorie |
| Himalayas | Remote, Beschäftigungsart, Kategorien, Gehalt nur bei Jahresbetrag in Euro |

Die Suche liefert keine vollständigen Angaben für alle Quellen. Stunden- und Bürotage werden aus eindeutigen Formulierungen abgeleitet. Umkreise lassen sich gegen eine gelieferte Entfernung zum passenden Suchort bewerten; für Treffer ohne Entfernung wird der Ortsname geprüft. Ein allgemeiner Remote-Hinweis kennzeichnet kein gesichertes 100-%-Remote-Modell. Fremdwährungen, Monats- und Stundensätze sowie fehlende Angaben bleiben für Gehaltsregeln neutral. Bei einer offenen Gehaltsspanne ohne Obergrenze oder geschätztem Gehalt erfolgt kein gehaltsbedingter Ausschluss.

## Abnahme

- Drei Berufstests mit Vertrieb, Pflege und Softwareentwicklung verwenden denselben Stellensatz und erhalten jeweils die passende Rolle auf Platz 1.
- Geprüft sind auch das bisherige Scoring vor Aktivierung, Synonyme, Gruppenobergrenzen, manuelle Werte, Gehaltsgrenzen, Verneinungen, Ortsumkreis, Arbeitszeit und Bürotage, bewusst behaltene Stellen, Quellendaten und CSV-Kompatibilität.
- Im isolierten Chromium-Test mit synthetischen Anzeigen wurden Begriffsvorschläge, Aktivierung, Live-Vorschau, manuelle Feinwerte, Speichern und Wiederladen ausgeführt. Die mobile Ansicht wurde bei 390 px auf horizontales Überlaufen geprüft.
- Vollständige Testsuite: `python3 -m unittest discover -s tests` (396 Tests, davon 12 neue T3-Tests, alle bestanden).
- Vorhandene Stellen: Bei 1.578 gelisteten und aussortierten Stellen waren Scores und Begründungen mit dem deaktivierten persönlichen Profil exakt gleich wie mit den bisherigen Regeln. Der Prüfvergleich hat keine Daten geschrieben.
- Ein beispielhaftes Vertriebsprofil erreichte bei diesen Bestandsstellen 16 Treffer ab 50 Punkten, alle mit Rollen-Treffer. Kein Treffer erreichte 100 Punkte. Das ist eine Stichprobe für die Gruppenobergrenzen, keine allgemeine Qualitätsmessung.

## Review und CI-Nachbesserung

- Gehaltsangaben mit der Jahresabkürzung `p.a.` werden auch am Textende oder vor einem Satzzeichen korrekt erkannt. Die Formulierungen „Quereinstieg möglich“ und „Quereinsteiger willkommen“ werden einheitlich bewertet. Zwei neue Regressionstests decken die Review-Befunde ab.
- Die beiden macOS-GitHub-Jobs des ersten PR-Laufs wurden vor Testbeginn abgebrochen. Die automatische Testmatrix umfasst deshalb Linux und Windows. macOS wird mit der vollständigen Testsuite lokal geprüft.
- Nach der Nachbesserung bestanden lokal auf macOS alle 398 Tests mit Python 3.12 und 3.15 (14 T3-Tests).
- Zweite Review-Nachbesserung: Die strukturierte Vertragsdauer und ausdrücklich im Text genannte Beschäftigungsarten werden gemeinsam ausgewertet. Zeitarbeit, Arbeitnehmerüberlassung und Leiharbeit greifen auch bei unbefristeten Verträgen. Verneinungen und die Vorrangregel für die strukturierte Vertragsdauer sind in zwei weiteren Regressionstests abgesichert. Alle 400 Tests bestanden lokal auf macOS mit Python 3.12 und 3.15 (16 T3-Tests).
