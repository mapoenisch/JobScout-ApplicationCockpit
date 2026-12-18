# Teilauftrag 5 – Bewerbungsablauf, Skill-Gap und Freigabe im Cockpit

## Ziel

Den letzten offenen Weg des lokalen Modus schließen: von der im Cockpit ausgewählten Stelle über vorbereitete Analysefälle bis zur Bewerbungsmappe, dazu die Skill-Gap-Analyse mit Kursempfehlungen ohne Claude und eine abschließende Freigabe-Prüfung. Das lokale Modell (Qwen3.5 4B über Ollama) formuliert; JobScout legt Fälle an, verbindet Fakten und speichert nur nachvollziehbare Ergebnisse. **Claude Code** bleibt für dieselben Abläufe wählbar, **Aus** lässt die manuelle Bearbeitung offen.

## Umsetzung

1. **Bewerbungsablauf aus der Auswahl.** `bewerbungsablauf` in `jobscout_app.py` übernimmt die im Stellen-Tab ausgewählten Anzeigen. Je Stelle legt es über `analyse.fall_anlegen` einen Analysefall an oder verwendet den vorhandenen weiter; doppelte Auswahlen und bereits im Tracker stehende Firmen oder Links werden übersprungen. Die Antwort nennt angelegte und übersprungene Stellen und den ersten Fall zum Öffnen.
2. **Wiedervorlagen wie im Terminal-Workflow.** Fällige Tracker-Zeilen (`beworben`, länger als die eingestellten Tage her, ohne Ergebnis) werden auf `follow-up` gesetzt und zu Beginn gemeldet. Schreibzugriffe laufen unter dem Tracker-Lock.
3. **Analyse-Ansicht statt Terminal.** Im lokalen Modus öffnet das Cockpit nach der Vorbereitung den ersten Fall in der Analyse-Ansicht; dort laufen Stellenanalyse, Lebenslaufvergleich, Vorschläge, Anschreiben, PDFs, Bewerbungsmappe und Tracker-Eintrag wie in Teilauftrag 3 und 4 weiter. Im Claude-Modus bleibt der bisherige Terminal-Workflow erhalten, bei **Aus** werden nur Fälle und Tracker-Einträge vorbereitet.
4. **Skill-Gap lokal.** `skill_gap.py` liest die Radar-Ergebnisse (`skill_radar.analysiere`) und übergibt die Top-Lücken mit Kategorie, Anteil und Anzahl an das lokale Modell. Ohne Stellenbeschreibungen oder ohne offene Lücken erscheint ein Hinweis statt eines leeren Modellaufrufs.
5. **Kurs-Fakten nur aus geprüften Quellen.** Das Modell wählt Kurse aus `skill_gap_kurse.csv` oder aus Treffern, die der Nutzer selbst einfügt (`Lücke | Kurs | Anbieter | Kosten | Dauer | Link`). Anbieter, Kosten, Dauer, Anerkennung und Link werden nach der Antwort aus diesen Quellen übernommen – nie aus dem Modelltext. Unbekannte Kurse, falsch zugeordnete Lücken und ungültige Links werden verworfen und als Warnung gemeldet.
6. **Empfehlungsdatei.** Das Ergebnis wird als `kurs_empfehlungen_<JAHR-MONAT>.md` atomar gespeichert: Kurzfassung, je Lücke ein Kurs mit Faktenblock und getrennter Einschätzung, Startempfehlung und Hinweise. Die Datei erscheint auf der Skill-Radar-Seite.
7. **Freigabe-Check.** `freigabe.py` prüft die KI-Modi (aktiver Modus, Wechsel zu Claude Code/Aus ohne Ollama, lokales Modell), die lokalen Einstiege, Werkzeuge (Chrome, Poppler, OCR, Word, Claude-CLI), Webquellen (Bundesagentur, Adzuna-Zugangsdaten, Arbeitnow, Himalayas, Stellen-Link) und Daten (Profil, Lebenslauf, Tracker, Kurskatalog). Jeder Punkt hat Status `bereit`, `Hinweis` oder `fehlt` samt nächstem Schritt; die Prüfung startet nichts und lädt nichts herunter.
8. **Oberfläche und Modi.** Die Skill-Radar-Seite zeigt Modus, Top-Lücken und den passenden Kurs-Button (lokal, Claude-Terminal oder Hinweis bei Aus). Der Bewerbungsdialog passt Text und Aktion an den Modus an. Einstellungen → KI zeigt den Freigabe-Check mit „Erneut prüfen“.

## Abnahmekriterien

| Prüfung | Erwartetes Ergebnis |
|---|---|
| Auswahl vorbereiten | Aus mehreren Stellen entstehen Analysefälle; der erste Fall öffnet sich, doppelte Auswahlen werden einmal angelegt. |
| Tracker-Abgleich | Firmen oder Links, die schon im Tracker stehen, werden übersprungen und mit Grund gemeldet. |
| Follow-ups | Fällige „beworben“-Einträge wechseln zu `follow-up`; ist keiner fällig, wird der Tracker nicht geschrieben. |
| Fehler je Stelle | Scheitert eine Stelle, erscheint sie unter „übersprungen“; die übrigen Fälle werden trotzdem angelegt. |
| Skill-Gap lokal | Mit Radar-Ergebnissen und Katalog wählt das lokale Modell Kurse; die Markdown-Datei enthält Katalog-Fakten und getrennte Einschätzungen. |
| Erfundene Angaben | Ein Kurs, der nicht in Katalog oder eingefügten Treffern steht, wird verworfen; ohne gültige Empfehlung gibt es einen Fehler statt einer leeren Datei. |
| Eingefügte Treffer | Eigene Kurs-Treffer erscheinen mit ihren Angaben; Links werden nur als http(s) übernommen. |
| Modus **Aus** | Kursempfehlungen werden ohne Modellaufruf mit Hinweis abgelehnt; das Radar und die manuelle Bearbeitung bleiben nutzbar. |
| Modus **Claude** | Die Kurssuche startet wie bisher im Terminal; der Chat im Cockpit verweist auf den lokalen Modus. |
| Freigabe-Check | Lokal ohne Modell meldet fehlende Einstiege mit nächstem Schritt; Claude ohne Ollama blockiert nicht; fehlendes Chrome blockiert die Mappe. |
| Wechsel der Modi | Claude Code und Aus benötigen weder Ollama noch Modelldateien; nur der lokale Modus verlangt die lokale Einrichtung. |

Der PR für diesen Teilauftrag endet bei Bewerbungsablauf, Skill-Gap-Analyse und Freigabe-Check. Die README beschreibt die drei KI-Modi und den lokalen Ablauf; das Setzen des Tags `v3.0` und das GitHub-Release stehen im [Gesamtplan](Plan-Cockpit-ohne-Bezahlabo.md#abschluss-mit-readme-und-release-v30).
