# Teilauftrag 1 – Lokale KI einrichten und Zertifikate importieren

## Ziel

Erweitere das bestehende JobScout-Cockpit auf macOS um den optionalen KI-Modus **Lokal (Qwen3.5 4B)**. Als ersten vollständigen Anwendungsfall soll der Zertifikatsimport über die vorhandene Cockpit-Oberfläche mit Ollama und ohne Claude funktionieren. **Claude Code** und **Aus** müssen ohne Ollama und ohne Modelldownload nutzbar sein.

## Umsetzung

1. **KI-Modus in den Einstellungen.** Ergänze unter **Einstellungen → KI** die Modi **Claude Code**, **Lokal (Qwen3.5 4B)** und **Aus**. Speichere die Auswahl in den vorhandenen Einstellungen und erhalte den bisherigen Claude-Pfad für bestehende Installationen. Im Modus **Aus** bleibt die manuelle Bearbeitung verfügbar. Im Modus **Lokal** erhalten KI-Funktionen, die erst später umgesetzt werden, einen Hinweis. Ein Wechsel zu Claude Code erfolgt auf ausdrückliche Auswahl.
2. **Lokale Einrichtung auf Wunsch.** Prüfe Ollama und den Modellbestand erst, wenn der Nutzer die lokale Einrichtung öffnet oder den bereits eingerichteten lokalen Modus verwendet. Falls Ollama fehlt, zeige den offiziellen Installationslink. Falls Ollama beendet ist, zeige einen Hinweis zum Start. Falls `qwen3.5:4b-q4_K_M` fehlt, zeige die Downloadgröße von rund **3,3 GB**. Der Download beginnt erst über **Modell herunterladen**. Zeige den Fortschritt und ermögliche nach Abbruch oder Fehler einen erneuten Versuch. Verwende ein vorhandenes Modell wieder. Der bisherige Modus bleibt aktiv, bis der Nutzer die geprüfte lokale Einrichtung aktiviert.
3. **Zertifikate über den vorhandenen Import auslesen.** Nutze in `cv_editor.py` die vorhandene PDF-Textextraktion samt macOS-OCR für Scans. Übergib den extrahierten Text im lokalen Modus an Ollama auf demselben Rechner. Fordere eine strukturierte Antwort mit den vorhandenen Zertifikatsfeldern an und prüfe sie vor der Anzeige. Fehlende oder widersprüchliche Angaben bleiben zur Prüfung offen. Zeige die Vorschläge in den vorhandenen bearbeitbaren Feldern und übernimm sie erst beim Speichern durch den Nutzer.
4. **Fehler verständlich anzeigen.** Melde fehlende Werkzeuge für Textextraktion oder OCR, unlesbare Dokumente, einen ausgefallenen Ollama-Dienst und ungültige Modellantworten im Cockpit. Die manuelle Erfassung bleibt verfügbar. Bei einem fehlgeschlagenen Import bleiben gespeicherte Zertifikatsdaten erhalten.

## Abnahmekriterien

| Prüfung | Erwartetes Ergebnis |
|---|---|
| Frische Installation und Update ohne Ollama | Cockpit startet. **Claude Code** und **Aus** sind nutzbar. Es startet keine Ollama-Installation und kein Modelldownload. |
| Lokale Einrichtung ohne Qwen-Modell | Das Öffnen des Dialogs zeigt den nächsten Einrichtungsschritt. Der Download beginnt erst nach Klick und zeigt Fortschritt oder einen Fehler mit erneutem Versuch. |
| Modell bereits vorhanden | Die Einrichtung bietet nach erfolgreicher Prüfung die Aktivierung an. Das Modell wird wiederverwendet. |
| Lokaler Import ohne Claude | Ein synthetisches Zertifikat mit Textschicht und ein synthetischer Scan lassen sich bei deaktiviertem Internet nach dem Modelldownload aus der Cockpit-Oberfläche importieren. Der Test läuft ohne Claude-Anmeldung und ohne verfügbaren `claude`-Befehl. Die geprüften Daten bleiben nach dem Speichern und Neuladen erhalten. |
| Fehler im lokalen Import | Bei gestopptem Ollama, unlesbarem Dokument oder ungültiger Modellantwort bleibt der vorhandene Datensatz unverändert. Die Oberfläche zeigt den Fehler und lässt manuelle Bearbeitung zu. |
| Moduswechsel und bestehender Claude-Import | Die Auswahl bleibt nach dem Neustart erhalten. Der vorhandene Zertifikatsimport mit Claude funktioniert nach dem Wechsel weiterhin. |

Der PR für diesen Teilauftrag endet mit dem geprüften Zertifikatsimport. Lebensläufe, Arbeitszeugnisse, Anschreiben und Interview-Coaching folgen in den weiteren Teilaufträgen. Der [Gesamtplan](Plan-Cockpit-ohne-Bezahlabo.md#abschluss-mit-readme-und-release-v30) enthält die verpflichtende README-Aktualisierung und den Release-Ablauf für `v3.0`.
