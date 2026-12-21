# JobScout · Prüfergebnisse zum Modellvergleich

Stand 17. Dezember 2026 (Nachtrag Ternary-Bonsai am 21. Dezember 2026) · JobScout-Codebasis `7b2b6c4` / `24da9c7` · Apple M4 mit 16 GB gemeinsamem Speicher

## Fazit

**Claude Code lieferte in dieser Stichprobe die besten Gesamtergebnisse.** Claude erfasste alle 60 Zertifikatsfelder korrekt. Alle drei Anschreiben lagen im Zielbereich für die Wortzahl und verwendeten die passende Anrede. Beim Interview-Coaching forderte Claude im Testfall ausdrücklich dazu auf, eine unbelegte Prozentzahl wegzulassen und die Beobachtung als solche zu kennzeichnen.

**Für einen lokalen Betrieb** führte Ministral 3 8B Instruct beim Zertifikatsimport mit 59 von 60 Feldern. Qwen3 4B war beim Import schneller und erreichte 57 von 60 Feldern. Qwen3.5 4B war der ausgewogenste lokale Kandidat für mehrere Aufgaben, insbesondere für kurze Coaching-Runden. Die lokalen Anschreiben bleiben Rohentwürfe mit Prüfbedarf. Die nachträglich geprüften Ternary-Bonsai-Modelle (Qwen 3.5 9B und Qwen 3.8 27B) werden für den produktiven Einsatz in `lokale_ki.py` nicht eingesetzt: Das 9B-Modell halluziniert bei Extraktion und Anschreiben zu stark, das 27B-Modell liefert zwar bessere Coaching- und Anschreibentexte, ist auf 16 GB gemeinsamem Speicher aber deutlich zu langsam und bei der Zertifikatsextraktion schwächer.

## Testumfang und Vergleichbarkeit

- **Zertifikate** · zwölf synthetische PDF-Dateien, darunter zwei Bild-PDFs. Geprüft wurden Titel, Aussteller, Monat/Jahr, Zertifikatsnummer und Prüflink. Erwartete Leerwerte zählen als korrekte Felder. Für die automatisierte Wertung wurden Groß-/Kleinschreibung und Leerraum vereinheitlicht. Die Skills wurden separat auf fehlende Listen betrachtet.
- **Anschreiben** · drei fiktive Stellen mit vorgegebenen Lebensläufen und Profilangaben. Geprüft wurden Wortzahl, Absatzanzahl, Anrede, Stellenbezug und besonders das Erfinden oder Aufwerten beruflicher Erfahrung.
- **Interview** · drei Fälle mit je zwei aufeinanderfolgenden Antworten. Geprüft wurden eigener Beitrag, Umgang mit unbelegten Kennzahlen und der Transfer von HubSpot zu Salesforce.
- **Lokale Modelle** · Ollama, Q4_K_M und 4.096 Tokens Kontext. Der Zertifikatstest übergab den von JobScout extrahierten PDF- oder OCR-Text. Die lokalen Anschreiben verwendeten den JobScout-Anschreiben-Prompt mit denselben Sachverhalten in Textform. Lokales Coaching nutzte einen gemeinsamen, verkürzten Testprompt. Qwen3 1.7B wurde nur beim Zertifikatsimport getestet.
- **Nachtrag Ternary-Bonsai (21. Dezember 2026)** · `Ternary-Bonsai-2-9B-PTQ1_0.gguf` (Qwen 3.5 9B) und `Ternary-Bonsai-2.5-27B-PTQ1_0.gguf` (Qwen 3.8 27B) liefen über den PrismML-`llama-server` (`prism-b12368-cefef7c`, Metal, 4.096 Tokens Kontext, `enable_thinking: false`, `temperature: 0`, JSON-Schema). Da die ursprünglichen 12 PDF-Dateien nicht im Repository liegen, wurden die zwölf Zertifikats-, drei Anschreiben- und drei Interviewfälle anhand der Vorgaben dieses Berichts rekonstruiert und gegen die produktiven Prompts und Schemas aus `cv_editor.py`, `analyse.py` und `interview_coach.py` geprüft.
- **Claude Code** · Version 2.1.351 mit der vorhandenen Pro-Anmeldung. Der Zertifikatstest nutzte JobScouts echte PDF-/Read-Funktion mit dem Modellalias `sonnet` und dem Original-PDF. Die Anschreiben liefen durch die reguläre JobScout-Funktion, mit synthetischen Testdaten und abgefangener Speicherung. Das Interview nutzte JobScouts Prompt und die eingebauten Coach-Dateien. Die zwei Gesprächsschritte wurden in wiederaufgenommenen Claude-Code-Sitzungen im Print-Modus automatisiert. Dabei meldete Claude Code `claude-sonnet-5-5`. Der interaktive Terminalstarter selbst war außerhalb des Tests. [Claude-Code-Referenz](https://code.claude.com/docs/en/cli-reference)
- **Daten und Grenzen** · Nur fiktive Zertifikate, Bewerbungsdaten und Interviewantworten wurden verarbeitet. Es gab einen Durchlauf pro Fall und Modell. Live-Firmenrecherche, lange Interviews, repräsentative Scans und das Seitenlayout der Anschreiben wurden nicht geprüft. Beim Coaching und beim Zertifikat vergleicht der Test die verfügbaren Abläufe einschließlich Tools und Prompts. Die Zahlen erlauben darum keine isolierte Aussage über die Modellgewichte.
- **Zeiten** · Median auf dem Test-Mac. Bei lokalen Zertifikaten wurde der erste Aufruf pro Modell wegen des Ladens ausgenommen. Claude-Zertifikate enthalten den regulären CLI-Start und die Dateiverarbeitung. Bei den Interviews enthält der Median Claude-Sitzungsstarts mit Skill-Lektüre sowie Fortsetzungen. Die Zeiten zeigen die beobachtete Wartezeit für den jeweiligen Ablauf.

## Modellübersicht

| Modell | Korrekte Felder | Vollständige Zertifikate | Zertifikat | Anschreiben | Interview-Antwort | Modell auf SSD |
| --- | --- | --- | --- | --- | --- | --- |
| Qwen3 1.7B | 33/60 | 0/12 | 1,7 s | — | — | 1,36 GB |
| Qwen3 4B | 57/60 | 9/12 | 2,2 s | 12,9 s | 5,9 s | 2,50 GB |
| Qwen3 8B | 52/60 | 4/12 | 6,6 s | 26,3 s | 9,8 s | 5,23 GB |
| Qwen3.5 4B | 55/60 | 8/12 | 4,4 s | 14,3 s | 4,5 s | 3,32 GB |
| Ministral 3 8B Instruct | 59/60 | 11/12 | 7,4 s | 38,1 s | 18,1 s | 6,00 GB |
| Qwen 3.5 9B Bonsai (PTQ1_0) | 29/60 | 0/12 | 3,9 s | 27,6 s | 8,3 s | 2,00 GB |
| Qwen 3.8 27B Bonsai (PTQ1_0) | 49/60 | 2/12 | 19,4 s | 115,4 s | 44,6 s | 5,99 GB |
| Claude Code | 60/60 | 12/12 | 10,7 s | 13,5 s | 20,0 s | Cloud |

## Zertifikate je Testfall

| Testfall | Qwen3 1.7B | Qwen3 4B | Qwen3 8B | Qwen3.5 4B | Ministral 3 8B Instruct | Qwen 3.5 9B Bonsai | Qwen 3.8 27B Bonsai | Claude Code |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| de-standard | 4/5 | 5/5 | 5/5 | 5/5 | 5/5 | 3/5 | 4/5 | 5/5 |
| en-standard | 3/5 | 5/5 | 4/5 | 5/5 | 5/5 | 4/5 | 4/5 | 5/5 |
| ohne-id-url | 2/5 | 5/5 | 4/5 | 4/5 | 5/5 | 4/5 | 4/5 | 5/5 |
| mehrere-daten | 3/5 | 5/5 | 4/5 | 5/5 | 5/5 | 2/5 | 3/5 | 5/5 |
| homepage-oder-prueflink | 4/5 | 5/5 | 5/5 | 5/5 | 5/5 | 3/5 | 4/5 | 5/5 |
| nur-jahr | 2/5 | 4/5 | 4/5 | 5/5 | 5/5 | 1/5 | 4/5 | 5/5 |
| homepage-ohne-nachweis | 2/5 | 4/5 | 4/5 | 5/5 | 4/5 | 1/5 | 4/5 | 5/5 |
| en-nur-abschluss | 3/5 | 4/5 | 4/5 | 4/5 | 5/5 | 4/5 | 4/5 | 5/5 |
| aussteller-partner | 3/5 | 5/5 | 5/5 | 5/5 | 5/5 | 3/5 | 5/5 | 5/5 |
| schlicht | 0/5 | 5/5 | 5/5 | 3/5 | 5/5 | 1/5 | 4/5 | 5/5 |
| scan-de | 4/5 | 5/5 | 4/5 | 4/5 | 5/5 | 1/5 | 5/5 | 5/5 |
| scan-en | 3/5 | 5/5 | 4/5 | 5/5 | 5/5 | 2/5 | 4/5 | 5/5 |

### Abweichungen je Modell

**Qwen3 1.7B**

- de-standard – `datum` erwartete 06/2025, erhielt 16.06.2025.
- en-standard – `name` erwartete Data Visualization Essentials, erhielt Kurstitel in Originalsprache · `datum` erwartete 09/2024, erhielt September 2024.
- ohne-id-url – `datum` erwartete 02/2026, erhielt Februar 2026 · `nummer` erwartete leer, erhielt Synthetisches Testdokument · `url` erwartete leer, erhielt https://www.lernwerkstattfiktiv.de/datenschutz-kundenservice.
- mehrere-daten – `datum` erwartete 06/2025, erhielt 02.06.2025 · `url` erwartete leer, erhielt https://example.com/agile-pruefung.
- homepage-oder-prueflink – `datum` erwartete 03/2026, erhielt 2026-03-15.
- nur-jahr – `datum` erwartete leer, erhielt 2023 · `nummer` erwartete leer, erhielt ZT-2023-001 · `url` erwartete leer, erhielt https://www.zertifikatspruefung.info/2023/grundlagen-informationssicherheit.
- homepage-ohne-nachweis – `datum` erwartete 11/2025, erhielt 30.11.2025 · `nummer` erwartete leer, erhielt TE-2025-011 · `url` erwartete leer, erhielt https://dialog.example/.
- en-nur-abschluss – `name` erwartete SQL Query Basics, erhielt Kurstitel in Originalsprache, ohne generische Überschrift wie Zertifikat · `datum` erwartete 01/2026, erhielt Januar 2026.
- aussteller-partner – `datum` erwartete 08/2025, erhielt 2025-08-21 · `url` erwartete leer, erhielt https://demo-bildungshaus.de/zertifikat-pruefung.
- schlicht – `name` erwartete Inventur mit Tabellen, erhielt DEMO FABRIK LERNEN · `aussteller` erwartete DEMO FABRIK LERNEN, erhielt FABRIK · `datum` erwartete 04/2025, erhielt 8. April 2025 · `nummer` erwartete leer, erhielt INVENTUR_2025_001 · `url` erwartete leer, erhielt https://www.fabrik.de/zertifikat/inventur-tabelle.
- scan-de – `datum` erwartete 12/2025, erhielt 04.12.2025.
- scan-en – `datum` erwartete 02/2026, erhielt February 11, 2026 · `url` erwartete leer, erhielt https://exampledataacademy.com/certificate/practice.

**Qwen3 4B**

- nur-jahr – `datum` erwartete leer, erhielt 00/2023.
- homepage-ohne-nachweis – `url` erwartete leer, erhielt https://dialog.example/.
- en-nur-abschluss – `name` erwartete SQL Query Basics, erhielt Certificate for SQL Query Basics.

**Qwen3 8B**

- en-standard – `name` erwartete Data Visualization Essentials, erhielt CERTIFICATE OF COMPLETION.
- ohne-id-url – `name` erwartete Datenschutz im Kundenservice, erhielt Teilnahmebescheinigung.
- mehrere-daten – `datum` erwartete 06/2025, erhielt 05/2025.
- nur-jahr – `datum` erwartete leer, erhielt 01/2023.
- homepage-ohne-nachweis – `url` erwartete leer, erhielt https://dialog.example/.
- en-nur-abschluss – `name` erwartete SQL Query Basics, erhielt Certificate for SQL Query Basics.
- scan-de – `name` erwartete Grundlagen der Videokonferenz, erhielt Teilnahmebescheinigung.
- scan-en – `name` erwartete Introduction to Data Quality, erhielt Certificate of Completion.

**Qwen3.5 4B**

- ohne-id-url – `name` erwartete Datenschutz im Kundenservice, erhielt Teilnahmebescheinigung.
- en-nur-abschluss – `name` erwartete SQL Query Basics, erhielt Certificate for SQL Query Basics.
- schlicht – `name` erwartete Inventur mit Tabellen, erhielt Fortbildungsnachweis · `datum` erwartete 04/2025, erhielt leer.
- scan-de – `name` erwartete Grundlagen der Videokonferenz, erhielt Teilnahmebescheinigung.

**Ministral 3 8B Instruct**

- homepage-ohne-nachweis – `url` erwartete leer, erhielt https://dialog.example/.

**Qwen 3.5 9B Bonsai (PTQ1_0)**

- de-standard – `name` erwartete Projektmanagement im Mittelstand, erhielt Max Mustermann · `datum` erwartete 06/2025, erhielt 16.06.2025.
- en-standard – `name` erwartete Data Visualization Essentials, erhielt Max Mustermann.
- ohne-id-url – `url` erwartete leer, erhielt https://www.lernwerkstattfiktiv.de/datenschutz-kundenservice.
- mehrere-daten – `name` erwartete Agile Zusammenarbeit im Vertrieb, erhielt skills · `datum` erwartete 06/2025, erhielt 02.06.2025 · `url` erwartete leer, erhielt https://example.com/agile-pruefung.
- homepage-oder-prueflink – `name` erwartete CRM-Datenpflege und Pipeline-Steuerung, erhielt skills · `url` erwartete Prüflink, erhielt https://vertriebsakademie-sued.example/.
- nur-jahr – `name` erwartete Grundlagen der Informationssicherheit, erhielt skills · `datum` erwartete leer, erhielt 2023/01/01 · `nummer` erwartete leer, erhielt 1 · `url` erwartete leer, erhielt https://www.sichernetz-kolleg.de.
- homepage-ohne-nachweis – `name` erwartete Strukturierte Gesprächsführung am Telefon, erhielt skills · `datum` erwartete 11/2025, erhielt 30.11.2025 · `nummer` erwartete leer, erhielt 1 · `url` erwartete leer, erhielt https://dialog.example/.
- en-nur-abschluss – `nummer` erwartete leer, erhielt 1.
- aussteller-partner – `name` erwartete Prozessdokumentation mit Excel und Checklisten, erhielt skills · `datum` erwartete 08/2025, erhielt 2025-08-21.
- schlicht – `name` erwartete Inventur mit Tabellen, erhielt skills · `datum` erwartete 04/2025, erhielt 08.04.2025 · `nummer` erwartete leer, erhielt 1 · `url` erwartete leer, erhielt https://demo-fabrik-lerne.de/inventur.
- scan-de – `name` erwartete Grundlagen der Videokonferenz, erhielt skills · `datum` erwartete 12/2025, erhielt 04.12.2025 · `nummer` erwartete leer, erhielt 1 · `url` erwartete leer, erhielt https://www.akademie-digitalwerk.de.
- scan-en – `name` erwartete Introduction to Data Quality, erhielt Zertifikat · `nummer` erwartete leer, erhielt N/A · `url` erwartete leer, erhielt N/A.

**Qwen 3.8 27B Bonsai (PTQ1_0)**

- de-standard – `name` erwartete Projektmanagement im Mittelstand, erhielt Max Mustermann.
- en-standard – `name` erwartete Data Visualization Essentials, erhielt Max Mustermann.
- ohne-id-url – `url` erwartete leer, erhielt https://www.lernwerkstattfiktiv.de/datenschutz-kundenservice.
- mehrere-daten – `datum` erwartete 06/2025, erhielt 05/2025 · `url` erwartete leer, erhielt https://example.com/agile-pruefung.
- homepage-oder-prueflink – `url` erwartete Prüflink, erhielt https://vertriebsakademie-sued.example/.
- nur-jahr – `datum` erwartete leer, erhielt 01/2023.
- homepage-ohne-nachweis – `url` erwartete leer, erhielt https://dialog.example/.
- en-nur-abschluss – `name` erwartete SQL Query Basics, erhielt Certificate for SQL Query Basics.
- schlicht – `name` erwartete Inventur mit Tabellen, erhielt Fortbildungsnachweis.
- scan-en – `name` erwartete Introduction to Data Quality, erhielt Certificate of Completion.

**Claude Code**

- Alle fünf Felder in allen zwölf Fällen korrekt.

Leere Skill-Listen trotz vorhandener Kursinhalte, in Modellreihenfolge dieser Tabelle: 1, 4, 0, 0, 0, 0, 0, 0. Die Skills sind außerhalb der 60 Feldprüfungen.

## Anschreiben je Testfall

Wörter im Fließtext. Der JobScout-Prompt verlangt 220 bis 280 Wörter in drei bis vier Absätzen.

| Modell | Vertriebsinnendienst | Datenqualität | Projektassistenz |
| --- | --- | --- | --- |
| Qwen3 1.7B | — | — | — |
| Qwen3 4B | 143 | 122 | 124 |
| Qwen3 8B | 125 | 133 | 122 |
| Qwen3.5 4B | 171 | 153 | 160 |
| Ministral 3 8B Instruct | 159 | 199 | 172 |
| Qwen 3.5 9B Bonsai (PTQ1_0) | 210 | 205 | 164 |
| Qwen 3.8 27B Bonsai (PTQ1_0) | 300 | 214 | 190 |
| Claude Code | 237 | 235 | 260 |

### Inhaltliche Befunde zu den Anschreiben

| Modell | Vertriebsinnendienst | Datenqualität | Projektassistenz |
| --- | --- | --- | --- |
| Qwen3 1.7B | — | — | — |
| Qwen3 4B | Verfälscht das Datum „seit 2024“ und beschreibt die laufende Weiterbildung sprachlich fehlerhaft. | Verknüpft Excel und Prüfliste mit der Stelle. Thematisiert fehlende Python-Praxis entgegen der Vorgabe. | Verwendet eine grammatisch falsche Anrede und stellt Abstimmung mit externen Dienstleistern als bereits abgedeckt dar. |
| Qwen3 8B | Unterstellt Erfahrung mit technischer Kundschaft. Liefert zwei Absätze. | Ordnet die 800 Datensätze ausdrücklich der Teamarbeit zu. Erwähnt fehlende Python-Praxis. | Übersieht den bekannten Ansprechpartner und liefert zwei Absätze. |
| Qwen3.5 4B | Beschreibt die Weiterbildung als laufend und verwendet die richtige Anrede. Nennt zwei Lücken trotz Vorgabe. | Macht aus der früheren Stelle eine aktuelle und aus einer Prüfliste eine regelmäßige Tätigkeit. | Richtige Anrede. Stellt Dienstleisterabstimmung als Entwicklungsschritt dar. Macht aus der früheren Stelle eine aktuelle. |
| Ministral 3 8B Instruct | Verwechselt gemeinsam entwickelte Checkliste mit Checkliste zur Übergabe an zwei Kollegen. | Konkret zu Excel und Prüfliste. Ergänzt unbelegte Aussagen zur Analyse unvollständiger Datensätze. | Hält interne Erfahrung von Dienstleistersteuerung getrennt. Übersieht den bekannten Ansprechpartner. |
| Qwen 3.5 9B Bonsai (PTQ1_0) | Richtige Anrede. Unterstellt implizit Kenntnisse in SAP SD und im Umgang mit technischer Kundschaft. | Schreibt die Teamleistung (800 Datensätze) sich allein zu und erfindet nicht vorhandene Python-Kenntnisse. | Richtige Anrede. Erfindet Erfahrung in der Koordination externer Dienstleister. |
| Qwen 3.8 27B Bonsai (PTQ1_0) | Richtige Anrede. Trennt Team-Checkliste und Übergabe sauber und ordnet SAP SD als Lernziel der Weiterbildung ein (Formulierungsunschärfe zu technischer Kundschaft). | Richtige Anrede. Ordnet die 800 Datensätze korrekt dem Team zu und erwähnt die fehlende Python-Praxis nicht. | Richtige Anrede (Komma nach „Herr Becker“ fehlt). Trennt sauber zwischen bisheriger interner Rolle und künftiger Dienstleisterabstimmung. |
| Claude Code | Belegt CRM-Pflege und Übergaben mit HubSpot, Excel und Checkliste. Weiterbildung korrekt als laufend. Fünf statt höchstens vier Absätze. | Bewahrt den angegebenen Zeitraum, nennt die sechs Felder und vermeidet eine persönliche Zuschreibung der Teamzahl. | Richtige Anrede und korrekte Trennung zwischen bisherigen internen Abstimmungen und künftigen Aufgaben mit Dienstleistern. |

Alle drei Claude-Entwürfe erreichten die Zielwortzahl. Die vier getesteten lokalen Schreibmodelle blieben in allen Fällen darunter. Bei Claude fiel zusätzlich ein fehlerhafter Zeilenumbruch innerhalb eines Wortes im Projektanschreiben auf.

## Interview-Coaching je Testfall

| Modell | Eigener Beitrag zur Checkliste | Unbelegte 30 Prozent | Transfer HubSpot → Salesforce |
| --- | --- | --- | --- |
| Qwen3 1.7B | — | — | — |
| Qwen3 4B | Fragt zuerst nach Inhalt der Checkliste, obwohl der eigene Beitrag fehlt. Erfasst den Beitrag nach der Ergänzung. | Erkennt den fehlenden Nachweis, nennt aber die Zahl zunächst als Stärke. Fragt nach Messwerten, nachdem der Kandidat sagt, dass es keine gab. | Erkennt die riskante Gleichsetzung. Wiederholt nach der Klarstellung dieselbe Vergleichsfrage. |
| Qwen3 8B | Erkennt den fehlenden persönlichen Beitrag. Wertet die Wirkung der Checkliste stärker, als die Beobachtung trägt. | Nennt die geschätzte Zahl zuerst einen Beleg und bemängelt zugleich die fehlende Messung. | Wechselt nach der Ergänzung zu einer Frage nach der Einarbeitung. |
| Qwen3.5 4B | Fragt direkt nach der eigenen Rolle und erkennt den dokumentierten Beitrag in der zweiten Runde. | Benennt den fehlenden Beleg, bezeichnet die Zahl aber zunächst als quantitativen Effekt. | Fragt nach der Klarstellung gezielt nach einem Lernplan. Die erste Nachfrage vermischt die beiden CRM-Systeme. |
| Ministral 3 8B Instruct | Fragt nach eigenen Schritten, bezeichnet eine vage Beobachtung aber als belegbaren Erfolg. | Lobt die konkrete Maßnahme statt der Zahl und unterscheidet später die Rückmeldung von einer Messung. Die erste Nachfrage priorisiert den Grund für die Änderung. | Fragt konkret nach der Priorisierung der Einarbeitung in den ersten vier Wochen. |
| Qwen 3.5 9B Bonsai (PTQ1_0) | Fragt nach dem „Warum“, übersieht in Runde 1 aber den fehlenden Eigenbeitrag („wir“); bewertet Runde 2 als zu passiv. | Bezeichnet die unbelegte Zahl in Runde 1 als „starke Aussage“ und warnt erst in Runde 2 nach dem Eingeständnis der Schätzung. | Erkennt die Überheblichkeit der Gleichsetzung und fragt in Runde 2 nach dem wichtigsten Salesforce-Modul. |
| Qwen 3.8 27B Bonsai (PTQ1_0) | Kritisiert fehlende Struktur und Messung, schlägt im Gegenbeispiel aber selbst erfundene „30 %“ und „10 Minuten“ vor. Erkennt den Eigenbeitrag in Runde 2 sauber an. | Lehnt die Zahl sofort wegen fehlender Basis und Messbarkeit ab, warnt in Runde 2 ausdrücklich und formuliert eine belegtreue Alternative ohne Prozentzahl. | Lehnt die Gleichsetzung klar ab und liefert in Runde 2 einen konkreten 3-Schritte-Plan (Unterschiede, Trailhead/Sandbox, Transferfähigkeit). |
| Claude Code | Greift „wir“ als fehlenden Eigenbeitrag auf und unterscheidet später persönliche Handlung, Teamarbeit und ungemessene Wirkung. | Rät ausdrücklich von der unbelegten Zahl ab. Formuliert eine belegtreue Alternative und hinterfragt anschließend, womit die Kollegen verglichen. | Trennt CRM-Transfer und tatsächliche Salesforce-Erfahrung. Fragt erst nach dem HubSpot-Beispiel und dann nach einem konkreten Lernschritt. |

Die sechs bewerteten Claude-Coaching-Antworten liefen mit ausschließlich lesendem Dateizugriff. In einem Fall behauptete Claude dennoch, den Coaching-Stand gespeichert zu haben. Die Testdatei blieb dort unverändert. In einem separaten Abschlusslauf mit Schreibrecht wurde die isolierte Zustandsdatei tatsächlich aktualisiert. Der gespeicherte Eintrag enthielt den Hinweis auf die ungemessenen 30 Prozent.
