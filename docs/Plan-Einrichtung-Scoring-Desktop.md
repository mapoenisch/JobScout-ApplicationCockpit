# JobScout: Einrichtung, persönliche Scoring-Engine, Kalender und Desktop-App

Stand: 21.12.2026 · Status: in Umsetzung

**Ziel:** Eine Person ohne Technikkenntnisse startet JobScout per Doppelklick, beantwortet einige Fragen und bekommt eine Stellenliste, die zu ihr passt, egal in welchem Beruf.

**Aufbau:** Dies ist der Gesamtplan. Er legt Entscheidungen, Schnittstellen, Reihenfolge und Abnahme fest. Jeder Teilauftrag (T1–T10) wird ein eigener PR und bekommt vor dem Start einen Detailplan mit Einzelschritten und Tests, wie bei den bisherigen Teilaufträgen.

## 1. Ausgangslage im Code

Geprüft am Code und an den vorhandenen 1.578 bewerteten Stellen. Es wurde nichts verändert.

| Befund | Beleg | Folge |
|---|---|---|
| Stellen der Arbeitsagentur haben fast nie einen Beschreibungstext | 1 von 271 in `jobs_gesehen.db`; bei Adzuna, Arbeitnow und Himalayas haben alle einen Text | Der Text wird nur für die Top 40 nachgeladen. Ohne Text fehlen Punkte, also kommen diese Stellen kaum in die Top 40. **Gute Treffer bleiben verborgen.** |
| Ausschlüsse beachten keine Verneinung | „keine Zeitarbeit, direkt beim Unternehmen“ wird wegen „zeitarbeit“ aussortiert | Passende Stellen verschwinden ohne Hinweis |
| Schreibweisen fehlen | „Kundenberater“ gibt 24 Punkte. „Kundenberaterin“, „Account-Manager“ und „Vertriebsinnendienstmitarbeiter“ geben 0 | Gleiche Stelle, anderes Wort, schlechter Rang |
| Abzüge treffen Falsches | „**Lead** Generation Manager“ bekommt −15, weil „lead“ als Führungsrolle gilt | Falsche Abwertung |
| Hoher Score ohne passende Rolle | 26 von 272 Stellen ab 50 Punkten haben keinen Titel-Treffer | Allgemeine Begriffe wie „ai“ und „tech“ tragen zu viel bei |
| Aussortierte Stellen werden nicht gespeichert | `main()` und `neu_bewerten()` in `job_scout.py` / `jobscout_app.py` schreiben nur Score ≥ 0 | Wer einen Ausschluss zurücknimmt, sieht die Stellen erst nach einer neuen Suche wieder |
| Gehalt und Arbeitszeit werden nicht erfasst | `Job` in `job_scout.py` hat keine Felder dafür | Präferenzen dazu brauchen zuerst neue Datenfelder |

**Schon vorhanden:**
- Hochladen per Drag & Drop für PDF, DOCX, DOC, MD, TXT, PNG und JPG, aber nur einzeln und nur unter **Analyse**
- Einstellbare Gewichte mit Live-Vorschau, dazu Listen für Orte, Ausschlüsse und gesperrte Firmen
- Fortschritt der Suche, Wiedervorlage-Datum in der Pipeline

## 2. Übersicht: Aufwand und Umsetzbarkeit

**Rechenzeit** ist die geschätzte Zeit für Claude, einen Teilauftrag zu schreiben und zu testen. Dein Ausprobieren und deine Entscheidungen kommen dazu.

| Nr. | Teilauftrag | Deckt Idee ab | Umsetzbarkeit | Aufwand | Rechenzeit | Braucht |
|---|---|---|---|---|---|---|
| T1 | Scoring-Fehler beheben | logische Schwächen | sehr gut | klein | ca. 5–10 Min. | – |
| T2 | Begriffsdatenbank | Schreibweisen | gut | mittel | ca. 10–20 Min. | T1 |
| T3 | Persönliche Scoring-Engine | Fragen und Regler | gut, Gehalt eingeschränkt | groß | ca. 20–35 Min. | T1, T2 |
| T4 | Prüflauf für das Scoring | falsche Gewichtungen finden | gut | mittel | ca. 10–20 Min. | T3 |
| T5 | Suchprofil abstimmen | Suche passt zu Ausschlüssen | sehr gut | klein | ca. 5–10 Min. | T2, T3 |
| T6 | Einrichtungsassistent und Startseite | Assistent, Touren, erster Blick | sehr gut | mittel | ca. 15–25 Min. | T3, T5 |
| T7 | Stellen hochladen | Drag & Drop ohne Suche | sehr gut | klein bis mittel | ca. 10–15 Min. | T1 |
| T8 | Kalender und automatischer Stufenwechsel | feste Termine, Karte rückt nach Datum weiter | sehr gut | mittel | ca. 15–25 Min. | – |
| T9 | Daten vom Programm trennen | Grundlage Desktop-App | gut, heikel wegen Datenumzug | mittel | ca. 15–25 Min. | T3, T8 |
| T10 | Desktop-App | kein Terminal | machbar, größtes Risiko | groß | ca. 30–60 Min. plus Tests auf echten Geräten | T9 |

**Reihenfolge**

```mermaid
flowchart LR
    T1["T1 Fehler"] --> T2["T2 Begriffe"] --> T3["T3 Scoring-Engine"]
    T3 --> T4["T4 Prüflauf"]
    T3 --> T5["T5 Suchprofil"] --> T6["T6 Assistent"]
    T1 --> T7["T7 Upload"]
    T3 --> T9["T9 Datenordner"]
    T8["T8 Kalender + Stufenwechsel"] --> T9 --> T10["T10 Desktop-App"]
```

- **Etappe 1, bessere Treffer:** T1, T2, T3, T4, T5
- **Etappe 2, leichter Einstieg:** T6, T7, T8
- **Etappe 3, ohne Terminal:** T9, T10

T7 und T8 sind unabhängig und lassen sich vorziehen.

## 3. Regeln für alle Teilaufträge

- Das Backend bleibt reine Python-3.10+-Standardbibliothek. Zusatzpakete sind nur zum Bauen der Desktop-App erlaubt (T10).
- Kernfunktionen laufen ohne KI. KI ist immer ein Zusatz.
- Bestehende Einstellungen gelten weiter, bis du neue ausdrücklich übernimmst.
- Neue Dateien mit persönlichen Angaben kommen vor dem ersten Speichern in `.gitignore`.
- Hochgeladene Anzeigen laufen immer durch `posting_guard.py`.
- „Nicht angegeben“ ist nie ein Ausschlussgrund. Es wird angezeigt und mit 0 bewertet.
- `python3 -m unittest` bleibt grün.

## 4. Teilaufträge

### T1: Scoring-Fehler beheben

**Status:** umgesetzt am 21.12.2026 auf dem Branch `fix/scoring-fehler`.

**Dateien:** `job_scout.py`, `jobscout_app.py`, `app/app.js`, neu `tests/test_scoring.py`

1. Ausschlüsse prüfen Verneinungen über das vorhandene `ist_verneint()`. Begriffe wie „personaldienstleist“ treffen weiterhin Wortanfänge.
2. Beschreibungen der Arbeitsagentur werden nach eigener Rangliste nachgeladen, nicht nach dem Gesamtrang. Bereits gespeicherte Texte werden wiederverwendet.
3. Stellen ohne Text bekommen den Hinweis „Bewertung unvollständig“.
4. Ausgeschlossene Stellen werden mit Grund gespeichert und unter „Stellen → Aussortiert“ gezeigt, mit „Trotzdem behalten“.
5. „lead“ wertet nur als Führungsrolle ab (z. B. „Team Lead“, „Lead Developer“), nicht bei „Lead Generation“ oder „Lead Management“.

**Abnahme:** Jeder Fall aus Abschnitt 1 zu Verneinung, „Lead“ und fehlendem Text hat einen Test. Nach einem Suchlauf haben deutlich mehr als 1 der BA-Stellen einen Text.

### T2: Begriffsdatenbank

**Dateien:** neu `begriffe.py`, `daten/begriffe.json`, `tests/test_begriffe.py`; `job_scout.py`, `skill_radar.py`

**Zwei Stufen**
1. **Regeln** für Schreibweisen: Groß/klein, Bindestrich, Umlaute (ä/ae), `:in`, `*in`, `/in`, `(m/w/d)`, weibliche Formen, zusammengesetzte Wörter wie „…mitarbeiter“.
2. **Wortgruppen** für Synonyme: „Kundenberater“, „Kundenbetreuer“ und „Customer Advisor“ gehören zusammen.

**Quelle für Wortgruppen:** ESCO, die Berufe- und Skill-Klassifikation der EU, mit deutschen Bezeichnungen und Alternativnamen. Sie deckt alle Branchen ab und löst damit auch die Sales-Schlagseite. Lizenz, Dateigröße und Qualität der deutschen Synonyme werden zu Beginn von T2 geprüft. Reicht ESCO nicht, starten wir mit einer eigenen, kleineren Liste.

**Schnittstellen**
```python
normalisiere(text: str) -> str
varianten(begriff: str) -> list[str]
trifft(begriff: str, text: str) -> str | None   # gefundene Schreibweise
vorschlaege(eingabe: str, limit: int = 8) -> list[dict]
```

Eigene Synonyme lassen sich ergänzen und abwählen. Die Begründung nennt beides: „Kundenberater, gefunden als Kundenbetreuerin (+24)“.

**Gefahr:** Zu weite Synonyme bringen falsche Treffer. „Telefonische Kundenbetreuung“ in einer Pflege-Anzeige darf nicht als Kundenberater zählen. Solche Gegenbeispiele kommen in die Tests.

### T3: Persönliche Scoring-Engine

**Status:** umgesetzt im Branch `codex/t3-persoenliche-scoring-engine`. Prüfung und Grenzen: [Teilauftrag T3](auftraege/T3-Persoenliche-Scoring-Engine.md).

**Dateien:** neu `praeferenzen.py`, `app/praeferenzen.js`, `tests/test_praeferenzen.py`; `job_scout.py`, `jobscout_app.py`, `app/einstellungen.js`, `.gitignore`

**Schritt 1: Fragen**

| Thema | Art der Antwort |
|---|---|
| Jobtitel | Vorschläge aus T2, je Titel eine Bewertung |
| Tätigkeiten (mag ich / mag ich nicht) | Bewertung je Tätigkeit |
| Tätigkeitsfelder und Branchen | Bewertung je Eintrag |
| Arbeitsmodell | Vor Ort, Hybrid und 100 % Remote einzeln bewerten; bei Hybrid zusätzlich höchstens x Bürotage |
| Arbeitsort | Orte mit Umkreis; Regel „bei Remote egal“ |
| Gehalt | Wunsch, Untergrenze, Verhandlungsspielraum in Prozent |
| Arbeitszeit | Vollzeit, Teilzeit mit Stunden, Schicht, Wochenende |
| Vertrag | Unbefristet, befristet, Zeitarbeit, Freelance |
| Erfahrungsstufe | Einstieg, Quereinstieg, erfahren, Führung |
| No-Gos | Begriffe und Firmen |

**Schritt 2: Bewertung.** Eine Skala für alles:

| Auswahl | Wert |
|---|---|
| Ausschluss | Stelle wird aussortiert |
| Lieber nicht | −10 |
| Egal | 0 |
| Gut | +10 |
| Sehr wichtig | +20 |

Hinter „Fein einstellen“ liegt ein Regler von −20 bis +20.

**Schritt 3: Gesamte Engine justieren.** Die vorhandene Ansicht unter Einstellungen bleibt und bekommt die neuen Gruppen, weiterhin mit Live-Vorschau.

**Entscheidungen**
- **Deckel je Gruppe:** Jede Gruppe hat eine Höchstpunktzahl, z. B. Rolle 35, Tätigkeiten 25, Arbeitsmodell und Ort 20, Branche 10, Gehalt 10. Sonst gewinnt die Anzeige mit den meisten Schlagwörtern. Die Startwerte werden an den vorhandenen Stellen geprüft.
- **Handänderungen bleiben:** Wer einen Wert selbst verstellt, behält ihn, auch wenn der Fragebogen erneut läuft. Solche Werte sind als „von Hand“ markiert.
- **Gehalt:** Unter der Untergrenze minus Spielraum gibt es Abzug oder Ausschluss, je nach Wahl. Geschätzte Gehälter führen nie zum Ausschluss. Viele Anzeigen nennen kein Gehalt, deshalb hat diese Gruppe wenig Gewicht.
- **Neue Felder in `Job`:** `gehalt_min`, `gehalt_max`, `gehalt_geschaetzt`, `arbeitsmodell`, `arbeitszeit`, `vertrag`, `branche`. Welche Quelle was liefert, wird zu Beginn von T3 an echten Antworten geprüft. Der Rest wird aus dem Text erkannt oder bleibt „nicht angegeben“.

**Schnittstellen**
```python
lade_praeferenzen() -> dict
pruefe_praeferenzen(daten: dict) -> dict
erzeuge_regeln(praeferenzen: dict, handwerte: dict) -> dict   # Format von SCORE_REGELN
```

Gespeichert wird in `praeferenzen.json` (nicht im Repo). Auch `einstellungen.json` kommt in `.gitignore`: Das Repo ist öffentlich, und die Datei ist bisher nicht ausgeschlossen.

**Abnahme:** Drei Testprofile (Vertrieb, Pflege, Softwareentwicklung) bekommen aus demselben Stellensatz jeweils passende Stellen oben. Deine heutige Einstellung liefert vor dem Übernehmen dieselben Ergebnisse wie bisher.

### T4: Prüflauf für das Scoring

**Dateien:** neu `scoring_pruefung.py`, `tests/test_scoring_pruefung.py`; `jobscout_app.py`, `app/einstellungen.js`

**Automatisch nach jeder Suche und auf Klick, ohne KI**

| Prüfung | Beispielmeldung |
|---|---|
| Verborgene Treffer | „14 Stellen mit deinem Wunschtitel liegen unter 50 Punkten“ |
| Falsche Spitzenreiter | „26 Stellen ab 50 Punkten passen zu keiner Wunschrolle“ |
| Zu starke Regel | „Remote entscheidet bei 7 von 10 Top-Stellen“ |
| Wirkungslose Regel | „‚Pipedrive‘ kam in keiner Stelle vor“ |
| Doppelt gezählt | „‚KI‘ und ‚künstliche Intelligenz‘ geben beide Punkte“ |
| Widerspruch | „‚Outbound‘ ist Ausschluss und Wunschtätigkeit“ |
| Auffälliger Ausschluss | „‚Zeitarbeit‘ sortiert 38 % aller Stellen aus“ |

**Stichprobe:** Du bewertest etwa 12 Stellen mit „passt“ oder „passt nicht“: einige von oben, einige an der Grenze, einige aussortierte. Das Cockpit vergleicht das mit seiner Rangfolge und schlägt Änderungen mit Vorschau vor.

**Entscheidung:** Es ändert nie selbst Gewichte. Du bestätigst jeden Vorschlag. Die Auswertung „Score vs. Rücklauf“ fließt noch nicht ein, denn der Statusverlauf enthält erst 3 Einträge.

### T5: Suchprofil mit der Scoring-Engine abstimmen

**Dateien:** `praeferenzen.py`, `jobscout_app.py`, `app/einstellungen.js`, `tests/test_praeferenzen.py`

1. Suchbegriffe werden aus den gut bewerteten Jobtiteln vorgeschlagen, ebenso Ort und Umkreis.
2. Beim Eintippen erscheint ein Hinweis, sobald ein Begriff ausgeschlossen oder negativ bewertet ist, auch bei anderer Schreibweise. Zur Wahl stehen „Nicht suchen“ und „Ausschluss aufheben“.
3. Umgekehrt meldet ein neuer Ausschluss, welche Suchbegriffe er trifft.
4. Ist Remote ausgeschlossen, wird die bundesweite Remote-Suche abgeschaltet.
5. Sehr ähnliche Suchbegriffe werden zusammengefasst, damit die Suche schneller läuft und die Quellen seltener ablehnen.

**Schnittstelle:** `finde_konflikte(suchprofil: dict, regeln: dict) -> list[dict]`

### T6: Einrichtungsassistent, Touren und Startseite

**Dateien:** neu `app/einrichtung.js`, `einrichtung.py`, `tests/test_einrichtung.py`; `app/app.js`, `app/index.html`, `app/app.css`, `jobscout_app.py`

**Assistent beim ersten Start**
1. **Willkommen:** ein Satz zum Nutzen und der Hinweis, dass die Daten auf dem Rechner bleiben. KI-Dienste sind davon ausgenommen und werden erst in Schritt 5 gewählt.
2. **Mein Profil:** Lebenslauf hineinziehen oder Name, Kontakt, Wunschrollen, Gehaltswunsch und Kurzprofil eintippen. Die automatische Übernahme aus dem Lebenslauf braucht KI.
3. **Präferenzen:** Kurzfassung aus T3 mit Titeln, Arbeitsmodell, Ort, Gehalt und No-Gos.
4. **Suchprofil:** vorausgefüllt aus Schritt 3, mit Konfliktprüfung aus T5.
5. **KI:** Das Cockpit zeigt, was schon installiert ist. „Später entscheiden“ ist gleichwertig sichtbar, und es steht dabei, was ohne KI geht.
6. **Suche starten:** Fortschritt je Quelle, danach „Deine ersten 5 Treffer“ mit Begründung.

Jeder Schritt ist überspringbar und wird gespeichert. Der Assistent lässt sich in den Einstellungen erneut starten.

**Touren:** Beim ersten Öffnen eines Bereichs erscheinen 2–4 kurze Hinweise, genau einmal, abschaltbar und über „?“ wieder abrufbar. Es gibt Touren für Stellen, Analyse, Pipeline, Lebenslauf, Unterlagen, Interview und Skill-Radar.

**Startseite:** Statt leerer Kennzahlen zeigt sie den Einrichtungsstand („3 von 5 erledigt“) und genau einen nächsten Schritt. Nach der ersten Suche folgen Meilensteine wie „Erste Bewerbung vorbereitet“, ohne Punkte oder Abzeichen.

**Bestandsnutzer:** Wer schon ein Profil und Stellen hat, sieht den Assistenten nicht.

**Hinweis:** T6 legt die Kurzfassung der Fragen fest, der volle Fragebogen bleibt unter Einstellungen. So dauert der Einstieg nicht zu lang.

### T7: Stellen per Drag & Drop aufnehmen

**Dateien:** neu `stellen_import.py`, `tests/test_stellen_import.py`; `jobscout_app.py`, `app/app.js`, `app/analyse.js`

1. Auf der Seite **Stellen** lassen sich Dateien überall ablegen, auch mehrere zugleich.
2. Formate: PDF, DOCX, DOC, MD, TXT, dazu PNG und JPG wie bisher. Zusätzlich lässt sich Text einfügen.
3. Titel, Firma, Ort und Datum werden erkannt und vor dem Speichern zur Kontrolle gezeigt. Ohne KI geschieht das über Regeln, mit KI genauer.
4. Die Stelle erscheint mit Score und Quelle „Eigene“ in der normalen Liste und kann in Analyse und Pipeline.
5. Eigene Stellen bleiben bei neuen Suchläufen und Neubewertungen erhalten.
6. Dubletten werden gemeldet. Ausschlüsse führen nur zu einer Warnung, weil du die Stelle bewusst hinzugefügt hast.

**„docs“ in deiner Liste:** Ich lese das als `.doc`. Eine Google-Docs-Datei (`.gdoc`) enthält nur einen Link und keinen Text. Dafür zeigt das Cockpit den Hinweis „In Google Docs als PDF oder Word herunterladen“.

### T8: Kalender und automatischer Stufenwechsel

**Dateien:** neu `termine.py`, `app/kalender.js`, `tests/test_termine.py`; `jobscout_app.py`, `app/app.js`, `.gitignore`

1. Die Pipeline bekommt neben „Board“ und „Liste“ die Ansicht **Kalender** (Monat und Agenda).
2. Terminarten: Telefonat, Interview, Probearbeiten, Frist, Rückmeldung zugesagt, Sonstiges.
3. Felder: Firma, Datum, Uhrzeit, Dauer, Ort oder Videolink, Ansprechperson, Notiz. Eine Bewerbung kann mehrere Termine haben.
4. Wiedervorlagen erscheinen automatisch im Kalender.
5. Die Karte im Board zeigt den nächsten Termin, das Dashboard die nächsten 7 Tage.
6. Wer eine Karte auf „Interview“ zieht, wird nach dem Termin gefragt und kann das überspringen.
7. Export als `.ics` für Apple, Google und Outlook.
8. Ist das Datum eines Termins erreicht, rückt die Karte in die nächste Stufe, automatisch oder nach Bestätigung (siehe unten).

**Stufenwechsel nach Datum**

Neue Stufen: `vorbereitet → beworben → nachgefasst → eingeladen → interview → entscheidung offen → angebot / absage`. „Eingeladen“ heißt: Termin steht, Gespräch kommt noch. „Entscheidung offen“ heißt: Gespräch geführt, Antwort fehlt.

| Auslöser | Wechsel | Voreinstellung |
|---|---|---|
| Interview-Termin eingetragen | → eingeladen | automatisch |
| Tag des Interviews erreicht | eingeladen → interview | automatisch |
| Interview-Termin vorbei | interview → entscheidung offen | nach Bestätigung: „Hat das Gespräch stattgefunden?“ Ja / Verschoben / Abgesagt |
| Zugesagte Rückmeldung überfällig | kein Wechsel | Hinweis „Nachfassen?“ |
| Wiedervorlage erreicht | beworben → nachgefasst | nach Bestätigung, dass du nachgefasst hast |

- Je Auslöser wählbar: automatisch, nach Bestätigung oder aus.
- „Verschoben“ fragt nach dem neuen Datum, die Karte geht zurück auf „eingeladen“. Steht ein weiteres Gespräch an, gilt dasselbe.
- „Angebot“ und „Absage“ setzt nur du. Ein Datum kann das nicht wissen.
- Jeder automatische Wechsel wird mit „Rückgängig“ gemeldet und im Statusverlauf als automatisch vermerkt.
- Eine Karte rückt nie zurück oder über mehrere Stufen, nur weil ein altes Datum gefunden wird. Hast du sie von Hand verschoben, gilt deine Stufe.
- Geprüft wird beim Start und regelmäßig, solange JobScout läuft. War es am Termintag aus, wird der Wechsel beim nächsten Start nachgeholt.

- Schon heute setzt der Bewerbungsablauf fällige Wiedervorlagen ohne Rückfrage auf „nachgefasst“ (`jobscout_app.py`, ab Zeile 391), auch wenn du noch nicht nachgefasst hast. Das wird durch die Regel oben ersetzt.
- Die Stufenliste steht mehrfach im Code: in `jobscout_app.py`, viermal in `app/app.js`, dazu in `pipeline_log.py`, `ops_summary.py` und `interview_coach.py`. T8 führt sie zuerst an einer Stelle zusammen, sonst fehlen die neuen Stufen in Auswertung oder Filtern.

**Schnittstelle:** `faellige_wechsel(termine: list[dict], bewerbungen: list[dict], jetzt: datetime) -> list[dict]`

**Abnahme:** Termin heute, gestern, verschoben, abgesagt und zwei Gespräche bei einer Firma sind getestet. Bestehende Bewerbungen behalten ihre Stufe.

**Entscheidungen**
- Termine liegen in `termine.json` (nicht im Repo) mit eigener Kennung. Die Tracker-CSV kann nur ein Datum je Feld speichern und bleibt unverändert.
- Bewerbungen haben heute keine feste Kennung, nur eine Zeilennummer. T8 verknüpft über Firma und Position und behandelt Umbenennen und Löschen.
- Der Export geht nur in eine Richtung. Ein echter Abgleich mit Google oder Apple bräuchte Anmeldung und Kontozugriff und gehört nicht in diesen Plan.
- Erinnerungen erscheinen nur, solange JobScout läuft. Für verlässliche Erinnerungen dient der `.ics`-Export.

### T9: Daten vom Programm trennen

**Status:** umgesetzt im Branch `codex/t9-datenordner`. Prüfung und Bedienung: [Teilauftrag T9](auftraege/T9-Datenordner.md).

**Dateien:** `plattform.py` und alle Module mit `BASIS = Path(__file__)…` (derzeit 10), dazu `job_scout.py` und die Tests

Heute liegen deine Daten im Programmordner. Bei einer Desktop-App würde ein Update sie überschreiben oder das Schreiben wäre verboten.

1. `plattform.daten_ordner() -> Path` liefert auf dem Mac `~/Library/Application Support/JobScout`, unter Windows `%APPDATA%\JobScout`, unter Linux `~/.local/share/jobscout`.
2. Der Start aus dem Projektordner nutzt weiter den Projektordner. Entwicklung und dein heutiger Stand laufen unverändert.
3. Der Umzug **kopiert** die Daten, prüft Anzahl und Größe und löscht das Original nie.
4. Vor jedem Update entsteht eine Sicherung. Dazu kommen „Daten sichern“ und „Daten wiederherstellen“ in den Einstellungen.
5. Die Prüfungen `pfad_in()` und `sicher_in()` gelten auch für den neuen Ordner.

**Abnahme:** Test mit einer Kopie deiner Daten. Bewerbungen, Lebenslauf, Stellen und Unterlagen sind danach vollständig da.

### T10: Desktop-App ohne Terminal

**Status:** umgesetzt auf `codex/t10-desktop-app`. Build, Bedienung und ausstehende Geräteabnahme: [Teilauftrag T10](auftraege/T10-Desktop-App.md).

**Dateien:** neu `desktop/` (Starter, Build-Skripte, Symbol), `.github/workflows/release.yml`; `jobscout_app.py`, `plattform.py`, `freigabe.py`

| Weg | Ergebnis | Bewertung |
|---|---|---|
| A) Nur Starter-Symbol | Doppelklick, öffnet im Browser, Python muss installiert sein | Schnell, löst das Python-Problem nicht |
| **B) PyInstaller + pywebview (Empfehlung)** | Eigenes Fenster, Python ist enthalten, der heutige Code bleibt | Beste Balance |
| C) Tauri oder Electron | Eigenes Fenster | Zweite Programmiersprache, mehr Pflege, kaum Mehrwert |

**Umfang**
1. Doppelklick öffnet ein Fenster, Schließen beendet den Server sauber. Ein zweiter Start holt das vorhandene Fenster nach vorn.
2. Ist der Port 8765 belegt, wird ein freier gewählt.
3. Der Suchlauf startet heute als eigener Python-Prozess. In der fertigen App gibt es kein separates Python, deshalb braucht der Starter dafür einen eigenen Modus. Dasselbe gilt für den Lebenslauf-Renderer.
4. Eine App-Seite zeigt fehlende Zusatzprogramme (Chrome, Poppler, KI-Werkzeug) mit Link zur Installation. JobScout installiert nichts selbst.
5. Der Build läuft über GitHub Actions: `.dmg` für den Mac, Installer für Windows. Linux folgt später.

**Risiken**
- **Sicherheitswarnung:** Ohne Signatur warnen macOS und Windows beim ersten Start. Für den Mac braucht es ein kostenpflichtiges Apple-Entwicklerkonto (meines Wissens 99 US-Dollar im Jahr, vor dem Kauf prüfen). Für Windows ein eigenes Zertifikat.
- **KI-Werkzeuge:** Claude Code und andere laufen weiter in ihrem eigenen Programm. Einige Abläufe öffnen dafür heute ein Terminalfenster. „Ganz ohne Terminal“ gilt deshalb zunächst für Start, Suche, Editor, Pipeline und die KI-Funktionen im Cockpit.
- **Zusatzprogramme:** PDF-Export braucht weiterhin Chrome oder Edge, die Bewerbungsmappe Poppler.

**Abnahme:** Installation auf einem Mac und einem Windows-Rechner ohne Python, von der heruntergeladenen Datei bis zur ersten Trefferliste.

## 5. Prüfpunkte, die leicht übersehen werden

| Situation | Erwartetes Verhalten | Test in |
|---|---|---|
| Ausschlüsse so streng, dass 0 Stellen übrig bleiben | Hinweis, welche Regel am meisten aussortiert | T4 |
| Assistent mittendrin geschlossen | Geht beim letzten Schritt weiter | T6 |
| Kein Internet bei der ersten Suche | Verständliche Meldung, Angaben bleiben | T6 |
| Gescanntes PDF ohne Text hochgeladen | Texterkennung oder klarer Hinweis, keine leere Stelle mit 0 Punkten | T7 |
| JobScout war am Tag des Interviews ausgeschaltet | Wechsel wird beim nächsten Start genau einmal nachgeholt | T8 |
| Termin über die Zeitumstellung oder mit Umlauten im Export | Uhrzeit und Text stimmen im Kalender | T8 |

## 6. Offene Entscheidungen

| Frage | Empfehlung | Nötig vor |
|---|---|---|
| Für wen ist JobScout: nur für dich oder zum Weitergeben? | Bis Etappe 2 unabhängig davon bauen, danach entscheiden | T9 |
| App signieren (kostet jährlich)? | Nur beim Weitergeben an andere | T10 |
| Windows gleichzeitig mit dem Mac? | Mac zuerst | T10 |

## 7. Nicht in diesem Plan

- Abgleich in beide Richtungen mit Google- oder Apple-Kalender
- Automatische Suche nach Zeitplan
- Benutzerkonten, Cloud-Speicher, Handy-App
- Automatisches Absenden von Bewerbungen
