# Teilauftrag 3 – Stellenanalyse und Bewerbungsentwürfe lokal erstellen

## Ziel

Den in Teilauftrag 1 und 2 begonnenen lokalen Modus auf die Stellenanalyse und die daraus entstehenden Entwürfe ausweiten: Anzeigenanalyse, Lebenslaufvergleich, Optimierungsvorschläge für den Lebenslauf, Anschreiben sowie das Formulieren im Lebenslauf-Editor sollen mit Ollama und Qwen3.5 4B im Cockpit funktionieren – ohne Claude Code. **Claude Code** bleibt für dieselben Abläufe wählbar, **Aus** verweigert KI-Aktionen mit einem verständlichen Hinweis und lässt die manuelle Bearbeitung offen.

## Umsetzung

1. **Eine KI-Weiche für alle Entwürfe.** In `analyse.py` entscheidet eine gemeinsame Funktion anhand des gespeicherten Modus, wohin eine Anfrage geht: **Claude** nutzt den bisherigen `claude -p`-Aufruf, **Lokal** ruft `lokale_ki.chat_json` mit einem JSON-Schema auf, das aus der jeweiligen Formvorlage (`ANALYSE_FORM`, `VERGLEICH_FORM`, `VORSCHLAG_FORM`, `ANSCHREIBEN_FORM`) abgeleitet wird, und **Aus** bricht ohne Modellaufruf ab. Die Antwort wird wie bisher normalisiert und vor der Übernahme geprüft.
2. **Stellenanalyse.** `fall_analysieren` nutzt die Weiche. Der Text der Anzeige durchläuft weiterhin `posting_guard`. Kann der Anzeigentext bei einer Link-Stelle nicht vorab geladen werden, kann das lokale Modell die Seite nicht selbst abrufen: Die Oberfläche verlangt dann den eingefügten Anzeigentext oder eine PDF-Anzeige; der vorhandene Text-Weg (`fall_text_setzen`) bleibt. Im Claude-Modus bleibt der bisherige WebFetch-Weg.
3. **Lebenslaufvergleich und Vorschläge.** `fall_vergleichen` und `fall_vorschlaege` laufen über die Weiche. Die vorhandene Prüfung der Vorschläge (erlaubte Pfade, nichts Erfundenes) bleibt bestehen; eine Antwort ohne gültige Vorschläge wird als Fehler gemeldet statt als leeres Ergebnis übernommen.
4. **Anschreiben mit Prüfung im Code.** `anschreiben_erzeugen` nutzt die Weiche. Vor der Übernahme prüft das Cockpit Länge (Ziel 220–280 Wörter im Fließtext), Absatzanzahl (höchstens 4) und Anrede. Liegt der Entwurf außerhalb, wird genau einmal mit den gefundenen Problemen nachgebessert; offene Punkte erscheinen am Editor. Zahl-Angaben (Prozent, Jahre, Beträge …), die weder im Lebenslauf noch in der Analyse oder im Profil belegt sind, werden als Prüfliste gespeichert und angezeigt.
5. **Formulieren im Lebenslauf-Editor.** `_frage` in `cv_formulieren.py` nutzt dieselbe Weiche: Rückfragen, Kurzprofil-Vorschläge, das Formulieren des Lebenslaufs und der Faktencheck laufen im lokalen Modus über Ollama und im Claude-Modus wie bisher.
6. **Oberfläche und Fehler.** Analyse- und Formulieren-Seite kennen den aktiven Modus. Im Modus **Aus** und bei gewähltem, aber nicht eingerichtetem lokalem Modus erscheint ein Hinweis mit Verweis auf **Einstellungen → KI**. Fehlermeldungen nennen den nächsten Schritt (Ollama starten, Modell einrichten, Anzeigentext einfügen, Modus wechseln).

## Abnahmekriterien

| Prüfung | Erwartetes Ergebnis |
|---|---|
| Stellenanalyse lokal | Mit einem Stellen- und Profilbeispiel lassen sich Analyse, Vergleich und Vorschläge ohne Claude-Anmeldung und ohne `claude`-Befehl erstellen. |
| Anschreiben lokal | Ein Anschreiben wird erzeugt. Länge, Absätze und Anrede werden geprüft; Abweichungen erscheinen am Editor. Unbelegte Zahl-Angaben werden als Prüfliste angezeigt. |
| Nicht abrufbare Anzeige | Link-Stelle ohne Text: Im lokalen Modus erscheint ein Hinweis, der Anzeigentext lässt sich einfügen oder als PDF hochladen, danach läuft die Analyse. Im Claude-Modus bleibt der WebFetch-Weg wie bisher. |
| Modus **Aus** | Analyse, Vergleich, Vorschläge, Anschreiben und Formulieren werden ohne Modellaufruf mit einem Hinweis abgelehnt; manuelle Bearbeitung ist weiter möglich. |
| Ungültige Modellantwort | Die Aktion meldet einen Fehler. Der Fall, sein Lebenslauf, vorhandene Vorschläge und ein vorhandenes Anschreiben bleiben unverändert. |
| Lokales Modell nicht bereit | Der Aufruf nennt fehlendes Ollama oder Modell und einen nächsten Schritt. Es startet kein Download. |
| Claude-Modus | Nach dem Wechsel zurück funktionieren Analyse, Vergleich, Vorschläge, Anschreiben und Formulieren wie bisher über Claude. |

Der PR für diesen Teilauftrag endet bei Analyse und den Entwürfen. Interview-Coaching und der vollständige Bewerbungsablauf mit Skill-Gap folgen in den weiteren Teilaufträgen. Der [Gesamtplan](Plan-Cockpit-ohne-Bezahlabo.md#abschluss-mit-readme-und-release-v30) enthält die verpflichtende README-Aktualisierung und den Release-Ablauf für `v3.0`.
