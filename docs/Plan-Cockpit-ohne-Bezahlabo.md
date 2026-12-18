# JobScout ohne Bezahlabo

## Ziel

Das Cockpit auf macOS mit Qwen3.5 4B betreiben, ohne Claude Code, Anthropic-Konto oder kostenpflichtigen KI-Zugang. Nach einem einmaligen Modelldownload läuft die KI auf dem Mac. Für die Stellensuche und andere Webabfragen braucht das Cockpit weiterhin Internet. Adzuna setzt eigene Zugangsdaten voraus, wenn diese Quelle aktiviert ist.

Zuerst soll der lokale Modus auf Apple Silicon nutzbar und auf dem getesteten M4 mit 16 GB geprüft sein. Windows und Linux sind ein eigenes Vorhaben. Dort brauchen unter anderem Texterkennung und Word-Konvertierung Alternativen zu den macOS-Werkzeugen.

## Gewählte Variante

Ein Cockpit mit den KI-Modi **Claude Code**, **Lokal (Qwen3.5 4B)** und **Aus**. JobScout bringt die Anbindung und den Einrichtungsdialog mit. Ollama und das Modell sind optionale Komponenten. **Claude Code und Aus funktionieren ohne Ollama, Modelldateien oder Modellprüfung.** Installation, erster Start und Updates von JobScout lösen keinen Download für lokale KI aus.

1. Unter **Einstellungen → KI → Lokal einrichten** prüft JobScout, ob Ollama installiert und erreichbar ist. Fehlt es, zeigt JobScout den offiziellen Installationslink. Ist es beendet, erklärt der Dialog, wie es gestartet wird.
2. Ist das vorgesehene Modell `qwen3.5:4b-q4_K_M` noch nicht vorhanden, zeigt der Dialog die Downloadgröße von rund **3,3 GB**. Erst der Klick auf **Modell herunterladen** startet den Download über Ollama. Ein bereits vorhandenes Modell wird wiederverwendet.
3. JobScout zeigt den Fortschritt und prüft nach dem Download die Verbindung. Erst wenn die Einrichtung erfolgreich ist, lässt sich der lokale Modus aktivieren. Bis dahin bleibt der bisherige Modus aktiv. Beim Wechsel zu Claude Code oder Aus bleiben vorhandene Modelldateien auf dem Rechner und JobScout verwendet sie erst wieder nach Auswahl des lokalen Modus.

## Verglichene Varianten

| Variante | Einrichtung für Nutzer | Aufwand und Abwägung |
|---|---|---|
| **Ein Cockpit mit optionaler lokaler KI** | Ollama installieren, in JobScout unter Einstellungen → KI „Lokal“ wählen, das Modell laden und die Verbindung prüfen. Auch „Aus“ und „Claude Code“ sind wählbar. | Ein Programm, ein Datenbestand und ein Updatepfad. Die Modellaufrufe und die interaktiven Workflows werden in JobScout angepasst. Der Modelldownload beträgt rund 3,3 GB. |
| **Separate lokale Ausgabe aus demselben Quellcode** | Eine als „JobScout Lokal“ bereitgestellte Ausgabe installieren. Sie startet mit lokaler Voreinstellung. | Kann denselben lokalen Modus verwenden. Zusätzlich sind Paketierung, Updates und Tests für zwei Ausgaben nötig. Bei paralleler Installation brauchen Port und Datenordner eine klare Vorgabe, damit keine zwei Server dieselben Dateien gleichzeitig ändern. |
| **Separates Installationspaket für Ollama und das Modell** | Zum bestehenden Cockpit ein Hilfspaket installieren, das Ollama und das Modell einrichtet. | Kann die Einrichtung vereinfachen. JobScout braucht weiterhin den lokalen Modus in seinem Code. Ein Browser-Add-on oder ein umbenannter `claude`-Befehl ersetzt die derzeitigen Claude-Werkzeuge, Sitzungen und Schreibvorgänge nicht zuverlässig. |

Die erste Variante ist gewählt. Die Modellversion steht im Ollama-Katalog. [Getestete Qwen-Variante](https://ollama.com/library/qwen3.5:4b-q4_K_M)

## Teilaufträge

Jeder Teilauftrag kann als eigener PR umgesetzt und über die normale Cockpit-Oberfläche abgenommen werden. Die Aufwandsstufen sind eine Einschätzung im Verhältnis zueinander.

| Teilauftrag | Aufwand | Abnahme |
|---|---|---|
| **[1. Lokale Einrichtung und erster Zertifikatsimport](Teilauftrag-1-Lokale-KI-und-Zertifikatsimport.md)** | Mittel | Claude Code und Aus funktionieren auf einer Installation ohne Ollama. In der lokalen Einrichtung startet der Download erst nach Klick. Ein vorhandenes Modell wird erkannt. Nach der Einrichtung lässt sich ein Zertifikat im Cockpit auslesen, prüfen und übernehmen. |
| **[2. Lebensläufe, Scans und Arbeitszeugnisse](Teilauftrag-2-Lebenslaeufe-Scans-und-Arbeitszeugnisse.md)** | Mittel | Die vorhandenen PDF- und OCR-Wege funktionieren lokal auch bei mehrseitigen Unterlagen. Unsichere Felder lassen sich vor der Übernahme prüfen, fehlgeschlagene Importe überschreiben keine Daten. |
| **[3. Stellenanalyse und Bewerbungsentwürfe](Teilauftrag-3-Stellenanalyse-und-Bewerbungsentwuerfe.md)** | Mittel bis hoch | Mit einem Stellen- und Profilbeispiel lassen sich Analyse, CV-Vorschläge und Anschreiben im Cockpit erstellen und bearbeiten. Bei nicht abrufbaren Anzeigen lässt sich der Text einfügen. Länge, Anrede und unbelegte Angaben werden anhand der Testfälle geprüft. |
| **[4. Interview-Coaching im Cockpit](Teilauftrag-4-Interview-Coaching-im-Cockpit.md)** | Hoch | Das Gespräch hält den Kontext über mehrere Runden. Nach einem Neustart lässt es sich bei derselben Bewerbung fortsetzen. Das Cockpit speichert bestätigte Änderungen und zeigt den tatsächlichen Speicherstatus. |
| **[5. Vollständiger Bewerbungsablauf, Skill-Gap und Freigabe](Teilauftrag-5-Bewerbungsablauf-Skill-Gap-und-Freigabe.md)** | Hoch | Der komplette Ablauf von der ausgewählten Stelle bis zur exportierten Bewerbungsmappe und die Skill-Gap-Analyse funktionieren ohne Claude. Die abschließende Prüfung deckt alle lokalen Einstiege, verfügbare Webquellen und den Wechsel zwischen den Modi ab. |

Nach Teilauftrag 1 gibt es bereits einen im Cockpit nutzbaren lokalen Import. Funktionen, die im lokalen Modus noch fehlen, werden mit einem Hinweis angezeigt. Ein Wechsel zu Claude Code erfolgt auf ausdrückliche Auswahl. Die vollständige lokale Nutzung ist das Abnahmeziel von Teilauftrag 5.

## Technischer Bauplan

1. **KI-Anbindung und Einrichtung.** Die Einstellungen speichern den aktiven Modus. Bestehende Installationen mit Claude erhalten ihren bisherigen Pfad. Im lokalen Einrichtungsdialog den Modellbestand prüfen, den Download erst nach Bestätigung auslösen und den Fortschritt anzeigen. Bei Fehler oder Abbruch kann der Nutzer die Einrichtung im Dialog erneut starten. Bei gestopptem Ollama bleibt manuelle Arbeit möglich und die Oberfläche zeigt die passende Hilfe. Moduswechsel erfolgen auf ausdrückliche Auswahl. Für Formularfelder nutzt der Python-Server Ollamas JSON-Schema und validiert die Antwort vor der Übernahme. [Ollama-Dokumentation zu strukturierten Antworten](https://docs.ollama.com/capabilities/structured-outputs)
2. **PDFs, Lebensläufe und Nachweise.** Den vorhandenen Pfad für PDF-Text und macOS-Texterkennung aus `cv_editor.py` wiederverwenden. Den Text seitenweise für Lebenslauf, Zertifikate und Arbeitszeugnisse aufbereiten. Das Modell liefert Feldvorschläge samt Textbeleg, soweit vorhanden. Leere und widersprüchliche Felder kenntlich machen. Dauerhaft speichern erst nach Vorschau und Bestätigung. Bei unlesbaren Vorlagen bleibt manuelle Übernahme möglich.
3. **Stellenanalyse und Bewerbungsentwürfe.** Analyse, Lebenslaufvergleich, Formulierungsvorschläge, Anschreiben und das Neuerstellen von CV-Texten über die gewählte KI-Anbindung ausführen. Das Cockpit liest die Stellenanzeige vorab. Scheitert der Abruf, kann der Nutzer den Text einfügen. Für Anschreiben belegte Profildaten und die Stellenanzeige als Kontext verwenden. Anrede, Länge und Format im Code prüfen, den Entwurf bei Bedarf einmal nachbessern lassen und offene Fehler im Editor anzeigen. Faktenprüfung und Freigabe bleiben beim Nutzer.
4. **Bewerbungs- und Interview-Workflows.** Den Bewerbungsablauf, der heute eine Claude-Terminalsitzung startet, über Cockpit-Schritte für Auswahl, Analyse, Entwurf und Export abbilden. Die Skill-Gap-/Kurssuche kann Anforderungen und Profil lokal vergleichen. Für aktuelle Kurse braucht sie eine Webquelle oder vom Nutzer eingebrachte Treffer. Für Interviews einen Chat im Cockpit mit gespeichertem Verlauf je Bewerbung bauen. JobScout wählt den Kontext, speichert auf bestätigte Aktionen und stellt ihn beim Fortsetzen wieder her. Qwen formuliert Fragen, Nachfragen und Feedback. Optionale LinkedIn-Treffer brauchen einen separaten Import ohne Claude, etwa über die Zwischenablage. Eine automatisierte LinkedIn-Integration ist ein eigener Arbeitsschritt.
5. **Mac-Tests und Freigabe.** Claude Code und Aus ohne Ollama und Modell testen. Beim ersten Start, beim Update und beim Öffnen der lokalen Einrichtung darf kein Download anlaufen. Download nach Klick, bereits vorhandenes Modell, Abbruch, erneuten Versuch und Wechsel zwischen den Modi prüfen. Alle lokalen Abläufe über die Cockpit-Oberfläche ohne Claude-Anmeldung und ohne Claude-Programm testen. Nach dem Modelldownload Dokumente und Interview zusätzlich bei abgeschaltetem Internet ausführen. Stellenabruf separat online prüfen. Referenzfälle mit PDFs und Scans wiederholen und um mehrseitige Lebensläufe, Arbeitszeugnisse, lange Sitzungen und fehlgeschlagene Abrufe ergänzen. Prüfen, dass ein Fehlschlag keine vorhandenen Daten überschreibt und Interviews nach einem Neustart weitergehen.

## Qualitätsgrenze

Im [Modellvergleich](Pruefergebnis-Modellvergleich.md) traf Qwen3.5 4B 55 von 60 Zertifikatsfeldern. Acht von zwölf Dokumenten waren vollständig korrekt. Die drei Anschreiben lagen bei 153 bis 171 Wörtern bei einer Vorgabe von 220 bis 280. Bei einzelnen Anschreiben wurde frühere Beschäftigung fälschlich als aktuell beschrieben. Im kurzen Interviewtest waren gezielte Nachfragen möglich, bei unbelegten Behauptungen und ähnlichen Begriffen gab es Aussetzer.

Für eine erste nutzbare Fassung bieten sich Dokumentimport mit Korrekturansicht und Entwürfe mit Pflichtprüfung an. Der lokale Modus deckt das ganze Cockpit ab, sobald auch Bewerbungsablauf, Skill-Gap und die wiederaufnehmbaren Interview-Sitzungen im normalen Einstieg ohne Claude durchlaufen. Qualitätsgleichstand mit Claude ist mit dem bisherigen Teststand offen. Ladezeit, RAM-Bedarf und Antwortzeit im integrierten Modus werden erst beim Bau gemessen.

## Abschluss mit README und Release v3.0

1. **README aktualisieren.** Im Schnellstart die drei KI-Modi und die Einrichtung des lokalen Modus schildern. Ollama und Qwen sind optional. Der Modelldownload beginnt erst auf Wunsch. Die README nennt die für die veröffentlichte Version geprüften macOS-Voraussetzungen sowie die Funktionen, die weiterhin Internet oder eigene Zugangsdaten brauchen.
2. **Lokalen Betrieb und Claude Code einordnen.** Die README bekommt einen Abschnitt **„Lokales Modell und Claude Code im Vergleich“**. Beschreibe, dass Qwen nach dem Download auf dem Mac ohne KI-Abo läuft und Ergebnisse vor der Übernahme geprüft werden sollten. Nenne für Claude Code die Zugangsvoraussetzungen. Ordne die Tabelle als Stichprobe aus dem Modellvergleich ein. Prüfe vor dem Release, ob ein erneuter Vergleich mit den integrierten Abläufen die Angaben verändert. Kennzeichne den Teststand und übertrage belegte Änderungen in die Tabelle.

   | Aufgabe | Ergebnis mit Claude Code | Ergebnis mit Qwen3.5 4B lokal |
   |---|---|---|
   | Zertifikatsimport | 60 von 60 Feldern korrekt, einschließlich der Felder aus beiden Scans. | 55 von 60 Feldern korrekt. Acht von zwölf Dokumenten vollständig korrekt. |
   | Anschreiben | Alle drei Entwürfe lagen bei 220–280 Wörtern und nutzten die passende Anrede. Ein Entwurf hatte fünf statt höchstens vier Absätze. | 153–171 Wörter bei gleicher Zielvorgabe. Einzelne Entwürfe enthielten unbelegte oder falsch dargestellte Angaben zur Berufserfahrung. |
   | Interview-Coaching | Riet ausdrücklich, die unbelegte 30-Prozent-Angabe wegzulassen, und formulierte eine belegtreue Alternative. | Fragte gezielt nach und benannte die fehlende Grundlage für die Zahl. Bezeichnete sie zunächst dennoch als quantitativen Effekt. |

   Direkt unter der Tabelle verlinkt die README den [vollständigen Prüfbericht](Pruefergebnis-Modellvergleich.md) über den relativen Pfad `docs/Pruefergebnis-Modellvergleich.md`. Der Bericht muss im Release-Stand enthalten sein und der Link auf GitHub funktionieren.
3. **Release veröffentlichen.** Nach Abnahme aller Teilaufträge und der Dokumentation den Tag `v3.0` auf dem freigegebenen Hauptbranch-Commit setzen und das GitHub-Release veröffentlichen. Der Release-Text beschreibt die drei KI-Modi, die freiwillige Einrichtung von Qwen, die freigegebenen lokalen Funktionen und die im Vergleich beobachteten Grenzen. Er verlinkt Schnellstart und Prüfbericht. Abschließend prüfen, ob Tag und Release auf denselben Commit zeigen und die verlinkten Dateien in dieser Version verfügbar sind.
