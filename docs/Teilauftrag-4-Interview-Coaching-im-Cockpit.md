# Teilauftrag 4 – Interview-Coaching im Cockpit

## Ziel

Das Interview-Coaching in das Cockpit holen: ein Chat je Bewerbung, der den Gesprächskontext über mehrere Runden hält, nach einem Neustart bei derselben Bewerbung fortsetzbar ist und bestätigte Erkenntnisse in den gemeinsamen Coach-Zustand schreibt. Qwen3.5 4B über Ollama formuliert Fragen, Nachfragen und Feedback. JobScout wählt den Kontext (Stelle, Profil, Lebenslauf, Coaching-Zustand), speichert den Verlauf je Bewerbung und zeigt, was tatsächlich gespeichert wurde. Die bestehenden Coach-Schritte im Terminal bleiben für **Claude Code** erhalten.

## Umsetzung

1. **Verlauf je Bewerbung.** Der Chat-Verlauf liegt in `interview/chat_verlaeufe.json`, getrennt nach Firma und Position. Schreiben erfolgen unter Lock und atomar (temporäre Datei, dann Umbenennen). Ein vorhandener, aber unlesbarer Verlauf wird gemeldet und nicht überschrieben.
2. **Mehrrunden-Chat.** `lokale_ki.chat` schickt die Nachrichtenliste (System, Verlauf, neue Nachricht) an Ollama. Die Antwort kommt als strukturiertes JSON mit `antwort` und `vorschlaege`. Passt der Verlauf nicht in das Kontextbudget, werden die ältesten Runden für das Modell ausgeblendet – sichtbar als Hinweis, nicht still: Der vollständige Verlauf bleibt gespeichert und die Oberfläche zeigt die Kürzung an.
3. **Kontextauswahl.** Der System-Prompt enthält die kompakte Coach-Anleitung, den `_kontext_block` (Profil, Lebenslauf, Tracker, bereits analysierte Anzeige) und einen Auszug aus `interview/coaching_state.md` (Firma-Eintrag, Positionierung, Story-Titel). Alles zwischen `<<<DATEN … >>>` bleibt reine Daten.
4. **Bestätigte Änderungen.** Das Modell kann speicherbare Erkenntnisse vorschlagen (`einwand`, `frage`, `positionierung`, `notiz`). Erst ein Klick auf **Übernehmen** schreibt sie: Einwände und Fragen in den Firma-Eintrag unter „Interview Loops (active)“, Positionierungen in das „Positioning Statement“, Notizen als `Notes:`. Bereits vorhandene Inhalte werden nicht doppelt angehängt.
5. **Tatsächlicher Speicherstatus.** Antworten tragen den Status je Vorschlag (`offen`, `gespeichert`, `fehler` mit Meldung) und der Verlauf meldet, ob er selbst gespeichert werden konnte. Bei einem Schreibfehler bleibt der Coaching-Zustand unverändert; die Oberfläche zeigt die Fehlermeldung statt eines optimistischen „gespeichert“.
6. **Oberfläche.** Die Interview-Ansicht erhält eine Chat-Karte mit Nachrichtenverlauf, Eingabefeld, Sende-Zustand und Vorschlags-Karten. Beim Wechsel der Firma oder Position wird der passende Verlauf geladen; nach einem Neustart erscheint derselbe Verlauf. Enter sendet, Shift+Enter erzeugt eine neue Zeile.
7. **Modi und Fehler.** Der Chat nutzt den lokalen KI-Modus. Im Modus **Claude** erscheint ein Hinweis auf die Coach-Schritte im Terminal oder den Wechsel zu Lokal, im Modus **Aus** ein Hinweis ohne Modellaufruf. Bei nicht eingerichtetem Ollama oder Modell nennt der Fehler den nächsten Schritt; ein Download startet nie automatisch.

## Abnahmekriterien

| Prüfung | Erwartetes Ergebnis |
|---|---|
| Mehrere Runden | Zwei aufeinanderfolgende Nachrichten schicken den bisherigen Verlauf erneut mit; das Modell sieht den früheren Gesprächsstand. |
| Fortsetzen nach Neustart | Der Verlauf wird aus `interview/chat_verlaeufe.json` geladen und erscheint bei derselben Firma und Position wieder. |
| Getrennte Bewerbungen | Zwei Positionen derselben Firma haben getrennte Verläufe; ein Wechsel zeigt den passenden Chat. |
| Bestätigte Änderung | Ein Vorschlag wird erst nach Klick übernommen und erscheint danach in `coaching_state.md`; der Status steht auf `gespeichert`. |
| Fehlgeschlagenes Speichern | Scheitert der Schreibvorgang, meldet der Vorschlag `fehler` mit Meldung, der Zustand bleibt unverändert und nichts wird als gespeichert angezeigt. |
| Verlauf nicht gespeichert | Kann der Chat-Verlauf nicht geschrieben werden, zeigt die Oberfläche eine Warnung; die Antwort bleibt sichtbar. |
| Kaputter Verlauf | Eine unlesbare Verlaufsdatei führt zu einer Meldung; die Datei wird nicht überschrieben. |
| Lange Sitzung | Bei ausgeblendeten älteren Runden erscheint ein Hinweis; der gespeicherte Verlauf bleibt vollständig. |
| Modus **Aus** | Senden wird ohne Modellaufruf mit einem Hinweis abgelehnt. |
| Modus **Claude** | Der Chat verweist auf die Coach-Schritte im Terminal oder den Wechsel zu Lokal; die Terminal-Schritte funktionieren wie bisher. |
| Lokales Modell nicht bereit | Der Aufruf nennt fehlendes Ollama oder Modell und einen nächsten Schritt. Es startet kein Download. |
| Ungültige Modellantwort | Die Aktion meldet einen Fehler; Verlauf und Coaching-Zustand bleiben unverändert. |

Der PR für diesen Teilauftrag endet beim Interview-Chat. Der vollständige Bewerbungsablauf mit Skill-Gap und Freigabe folgt in Teilauftrag 5. Der [Gesamtplan](Plan-Cockpit-ohne-Bezahlabo.md#abschluss-mit-readme-und-release-v30) enthält die verpflichtende README-Aktualisierung und den Release-Ablauf für `v3.0`.
