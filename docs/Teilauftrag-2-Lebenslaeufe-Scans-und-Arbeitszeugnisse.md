# Teilauftrag 2 – Lebensläufe, Scans und Arbeitszeugnisse lokal auslesen

## Ziel

Den im Teilauftrag 1 begonnenen lokalen Modus auf die vorhandenen Dokumentwege ausweiten: Lebenslauf-Import, mehrseitige PDFs und Scans sowie die Auswertung von Arbeitszeugnissen und Nachweisen sollen mit Ollama und Qwen3.5 4B im Cockpit funktionieren – ohne Claude Code. **Claude Code** bleibt für dieselben Abläufe wählbar, **Aus** verweigert KI-Aktionen mit einem verständlichen Hinweis und lässt die manuelle Bearbeitung offen.

## Umsetzung

1. **Lebenslauf-Import lokal.** `importiere_pdfs` in `cv_editor.py` nutzt im lokalen Modus dieselbe Textgewinnung wie bisher (PDF-Text, OCR für Scans, Word/Markdown über die vorhandene Umwandlung) und übergibt den Text an Ollama. Das Modell antwortet strukturiert nach JSON-Schema für Profil und Lebenslauf. Die Antwort wird vor der Anzeige geprüft und normalisiert. Im Modus **Aus** bricht der Import mit einem Hinweis ab, statt stillschweigend Claude aufzurufen.
2. **Mehrseitige Unterlagen.** Die macOS-Texterkennung liest nicht mehr nur die ersten drei Seiten, sondern alle Seiten eines PDFs (mit einer Obergrenze gegen endlose Dokumente). Fehlen Werkzeuge für Textextraktion oder OCR, nennt die Fehlermeldung das fehlende Werkzeug. Der Text wird weiterhin auf eine prüfbare Länge begrenzt.
3. **Arbeitszeugnisse und Nachweise lokal.** `nachweis_auswerten` in `unterlagen.py` wählt wie der Zertifikatsimport nach KI-Modus. Lokal wird das Dokument auf dem Mac ausgelesen und das Modell liefert Titel, Aussteller, Datum, Note und Auswertung nach JSON-Schema. Die Auswertung von Zeugnissprache, Lücken und Stärken bleibt im Prompt erhalten.
4. **Unsichere Angaben vor der Übernahme.** Werte aus der Modellantwort, die sich im Quelltext nicht belegen lassen, werden als Prüfliste zurückgegeben (Feldpfad und Wert). Die Oberfläche zeigt diese Liste im Import-Ergebnis bzw. an der Nachweis-Karte, bevor der Nutzer übernimmt. Leere Felder bleiben leer.
5. **Fehlschläge ändern keine Daten.** Import und Auswertung speichern nie direkt. Bei ungültiger Modellantwort, gestopptem Ollama oder unlesbarem Dokument gibt es einen Fehler im Cockpit; gespeicherte Lebenslauf-, Profil- und Nachweisdaten bleiben unverändert.

## Abnahmekriterien

| Prüfung | Erwartetes Ergebnis |
|---|---|
| Lebenslauf-Import im lokalen Modus | Ein mehrseitiger Lebenslauf mit Textschicht und ein Scan werden ohne Claude-Anmeldung und ohne `claude`-Befehl strukturiert. Das Ergebnis erscheint im vorhandenen Übernahmedialog. |
| Mehrseitige Scans | Die Texterkennung verarbeitet mehr als drei Seiten. Ein rein bildhaftes PDF mit vier Seiten liefert Text aus allen Seiten (bis zur Obergrenze). |
| Fehlende Werkzeuge | Fehlt `pdftotext`, `pdftoppm` oder `swift`, nennt die Meldung das Werkzeug und einen Installationshinweis. |
| Arbeitszeugnis lokal | Eine Zertifikats-/Zeugnis-Datei wird im lokalen Modus über Ollama ausgewertet; `claude_datei` wird dabei nicht aufgerufen. |
| Unsichere Felder | Nicht im Text belegbare Angaben erscheinen mit Feldpfad und Wert vor der Übernahme. Leere Felder werden nicht gemeldet. |
| Ungültige Modellantwort | Der Import bzw. die Auswertung meldet einen Fehler. `profil.json`, `lebenslauf.json` und `nachweise.json` bleiben unverändert. |
| Modus **Aus** | KI-Aktionen werden ohne Modellaufruf mit einem Hinweis abgelehnt; manuelle Bearbeitung ist weiter möglich. |
| Claude-Modus | Nach dem Wechsel zurück funktionieren Lebenslauf-Import und Nachweis-Auswertung wie bisher über Claude. |

Der PR für diesen Teilauftrag endet bei Dokumentimport und Nachweisen. Stellenanalyse, Bewerbungsentwürfe, Interview-Coaching und der vollständige Bewerbungsablauf folgen in den weiteren Teilaufträgen. Der [Gesamtplan](Plan-Cockpit-ohne-Bezahlabo.md#abschluss-mit-readme-und-release-v30) enthält die verpflichtende README-Aktualisierung und den Release-Ablauf für `v3.0`.
