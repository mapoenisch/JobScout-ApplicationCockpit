# R4 – Berufsneutral starten und Aktualität korrekt bewerten

[Gesamtplan](../Plan-Produktroadmap-1-5.md) · Als Nächstes · essenziell · Nutzen 4/5 · Aufwand M

**Nutzerziel:** Ich entscheide, welche Rollen und Orte für mich zählen. Wenn ich später weitermache, kann ich erkennen, wie meine erste Bewertung zustande gekommen ist.

## Zwei getrennt prüfbare Befunde

- **R4a · Startprofil.** Im frischen Datenordner wurden nach übersprungenen Präferenzen und übersprungenem Suchprofil Vertriebsrollen und Leipzig in den Einstellungen angezeigt. Die Profilangabe allein legt die aktive Suche in diesem Pfad noch nicht fest. [Einrichtungsassistent](../../app/einrichtung.js), [Einstellungen](../../jobscout_app.py) und [Standardregeln](../../job_scout.py) getrennt prüfen.
- **R4b · Datumsgrenze.** Beim Import kurz nach lokaler Mitternacht ergab sich „Neu (−1 Tage, +11)“ bei einem vorgesehenen Maximum von 10. Der [Import](../../stellen_import.py) verwendet bei fehlendem Datum den lokalen Tag. Die klassische Bewertung in `score_job` vergleicht ein Datum ohne Uhrzeit mit dem aktuellen UTC-Zeitpunkt. Bei aktivierten persönlichen Regeln übernimmt [praeferenzen.py](../../praeferenzen.py) die Bewertung frühzeitig.

R4b lässt sich als kleiner Fehlerbehebungs-PR vor R4a ausliefern. Die beiden Abnahmen bleiben getrennt.

## R4a – Von der Wunschrolle zur ersten passenden Anzeige

1. **Den Ausgangsstand unterscheiden.** Leere Installation, pausierte Einrichtung, aktiv gespeichertes Suchprofil und ältere Konfiguration ohne Einrichtungsstatus als eigene Testfälle anlegen. Bestehende Suchbegriffe, gespeicherte Ausschlüsse und persönliche Gewichte haben Vorrang. Ein identischer Wert zum früheren Standard beweist keine Zustimmung zu einer Änderung.
2. **Neue Einrichtung neutral beginnen.** In „Mein Profil“ Wunschrollen erfassen und in den nächsten Schritten als Vorschlag anzeigen. Eine abweichende Suchregion muss unabhängig vom Wohnort wählbar sein. Die bisherigen Vertriebsregeln bei Bedarf als ausdrücklich wählbare Vorlage anbieten. Die Vorlage vor Übernahme mit Rollen, Orten, Ausschlüssen und Gewichtungen zeigen.
3. **Überspringen eindeutig machen.** Wenn Suchbegriffe oder Region fehlen, die eigene Anzeige und die Pipeline sofort zugänglich lassen. Vor dem ersten externen Suchlauf fehlende Kriterien anfordern oder eine ausdrücklich gewählte ortsunabhängige Suche ermöglichen. Dashboard und globale Suchschaltfläche müssen dieselbe Prüfung verwenden.
4. **Bewertung und Suche zusammenführen.** Nach bestätigter Rolle die Suchbegriffe mit dem vorhandenen [T5-Abgleich](T5-Suchprofil-Abstimmen.md) prüfen. Bei fehlenden persönlichen Regeln den Punktestand als vorläufig kennzeichnen oder die Bewertung bis zur Einrichtung aussetzen. Keine automatischen Branchenboni aus dem Vertriebsbeispiel. Aktive Filter dürfen unbewertete eigene Anzeigen nicht unbemerkt verstecken.
5. **Konfiguration über alle Starts hinweg erhalten.** Speichern, Zurück, Überspringen, „Standard wiederherstellen“, erneuter Assistent, Suchlauf im Hintergrund und Neubewertung prüfen. Gemeinsame Ausgangswerte für Oberfläche, Kommandozeile und gepackte Worker verwenden. Bestehende Installationen mit implizitem Altprofil vor einer Änderung eine Vorschau erhalten lassen.
6. **Ergebnis prüfen.** Je zwei positive und negative synthetische Anzeigen für Einkauf, Pflege und Vertrieb bewerten. Im Prüflauf zuerst Punkte und Ausschlüsse erklären, dann eine Änderung bestätigen lassen. Die Rangfolge der Beispielanzeigen vor und nach der Anpassung dokumentieren.

## R4b – Veröffentlichungsdatum und Bonus begrenzen

1. Einen reproduzierbaren Test mit festem Zeitpunkt anlegen. Beispiel: 24.12.2026 um 00:20 Uhr in Deutschland, entsprechend 23.12. um 23:20 UTC. Eine Anzeige mit Datum 24.12. muss null Tage alt sein.
2. Reine Kalendertage als lokale Tage behandeln, Zeitstempel mit Offset vor dem Vergleich auf den lokalen Tag umrechnen. Die Behandlung von Zeitstempeln ohne Offset zentral festlegen und dokumentieren. Für den gesamten Prüflauf denselben Referenztag verwenden.
3. Das Erfassungsdatum als Ersatzwert kenntlich machen, wenn das Veröffentlichungsdatum unbekannt ist. Für diesen Fall keine unbelegte Frische versprechen. Bei einem tatsächlich zukünftigen Datum eine Prüfung anbieten und den Bonus bis zur Klärung aussetzen.
4. Bonus im Bereich von null bis zum eingestellten Maximum halten. Ungültige Datumsangaben und ein deaktiviertes Zeitfenster robust behandeln. Die Erklärungen müssen mit dem gespeicherten Beitrag übereinstimmen.
5. Vorschau, Speicherung, Suche und Neubewertung mit demselben Referenztag vergleichen. Die persönliche Bewertungslogik nur dort anpassen, wo sie tatsächlich eine zeitabhängige Regel anwendet.

## Abnahme und Rückweg

| Prüffall | Erwartung |
|---|---|
| Einkauf als Wunschrolle, Präferenzen und Suche übersprungen | Vor der Suche ist der Einrichtungsstand sichtbar. Keine unbestätigten Vertriebsrollen oder fremde Suchregion aktiv |
| Einrichtung mit eigenem Standort und abweichendem Suchort | Gewählte Suche bleibt nach Pause, Neustart und erneutem Öffnen erhalten |
| Bestehendes Vertriebsprofil und eigene Ausschlüsse | Vor und nach dem Update dieselben Einstellungen und bei fixem Datum dieselben fachlichen Beiträge |
| Kurz vor und nach Mitternacht, Sommer- und Winterzeit, UTC und Offset | Für denselben lokalen Tag übereinstimmende Altersangabe, kein negatives Alter, Bonus höchstens am Maximum |
| Gestern, heute, morgen, unbekannt, ungültig und exakt am Ende der Frist | Für jeden Fall verständliche Punktbegründung, gleiche Anzeige in Vorschau und Ergebnis bei identischem Profil |

[Einrichtung](../../tests/test_einrichtung.py), [Scoring](../../tests/test_scoring.py), [Präferenzen](../../tests/test_praeferenzen.py) und [Import](../../tests/test_stellen_import.py) mit festen Zeitpunkten und temporären Profilen prüfen. Vor dem Umstellen eines Altprofils die Einstellungen sichern. Eine abgebrochene Vorschau behält den vorherigen Stand. Bei einer Rückkehr zu alten Regeln gespeicherte Anzeigen aus den Rohdaten neu bewerten.
