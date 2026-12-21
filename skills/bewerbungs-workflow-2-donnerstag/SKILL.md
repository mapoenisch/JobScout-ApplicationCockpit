---
name: bewerbungs-workflow-2-donnerstag
description: Status Bewerbungen + Filtern offener Stellen + Erstellen von Anschreiben/CV
---

Führe im Ordner /Users/marcpoenisch/Projekte/JobScout folgende Schritte aus:

* Öffne bewerbungen_tracker.csv. 

* Prüfe: Gibt es Zeilen mit Status "beworben", deren "Beworben am" länger als 12 Tage zurückliegt und bei denen "Ergebnis" leer ist?

* Falls ja, liste mir diese Firmen zu Beginn als FOLLOW-UP-ERINNERUNG auf und frage, ob ich tatsächlich nachgefasst habe. Setze den Status erst nach meiner Bestätigung auf "follow-up".

* Lies jobs_ranked.csv und zeige mir die NEUEN Stellen mit Score >= 50 als nummerierte Kurzliste (Titel, Firma, Ort, Score, Link), maximal die besten 15. 

* Gibt es keine neuen Stellen >= 50, zeige die Top 5 des Tages.

* Überspringe Firmen, die bereits im Tracker stehen, und weise mich darauf hin.

* Frage mich, auf welche Stellen ich mich bewerben möchte, und WARTE auf meine Antwort. Ohne meine Auswahl passiert nichts Weiteres.



* Rufe für jede gewählte Stelle die Stellenausschreibung über den Link ab und lies Anforderungen und Qualifikationen. Achte dabei auch auf Tonfall und Sprachstil der Anzeige (z.B. förmlich vs. locker, nüchtern vs. emotional, kurze vs. ausschweifende Sätze, Buzzwords der Firma).

*Falls eine Seite nicht abrufbar ist, sag mir das und bitte mich, den Text einzufügen.

*Rufe zusätzlich die Firmen-Homepage auf (About-/Karriere-/Über-uns-Seite) und erfasse: Produkte/Dienstleistungen, Zielgruppe, erkennbare Werte oder Unternehmenskultur, Besonderheiten, mit denen sich das Anschreiben von einer 08/15-Bewerbung abheben kann. *Falls die Homepage nicht eindeutig auffindbar oder nicht abrufbar ist, überspringe diesen Punkt und sag mir kurz Bescheid statt zu raten.

* Erstelle pro Stelle auf Basis von Lebenslauf_Master.docx:

a) einen angepassten Lebenslauf: nur vorhandene Fakten umformulieren, priorisieren und auf die Anforderungen ausrichten. STRIKT: nichts erfinden, keine Fähigkeiten, Erfahrungen oder Zeiträume hinzudichten.

b) ein individuelles Anschreiben (max. 1 Seite, Deutsch, Sie-Form): Bezug auf konkrete Anforderungen der Stelle, mein Profil als Quereinsteiger mit Groß- und Außenhandels-Background und Weiterbildung Digital Sales Manager. Tonfall und Wortwahl an die Stellenausschreibung anlehnen (siehe Schritt 4) – nicht die Anzeige nachahmen oder Formulierungen übernehmen, sondern denselben Registerwechsel treffen (z. B. bei einer lockeren Startup-Anzeige entsprechend direkter und persönlicher schreiben als bei einer klassisch-förmlichen Konzern-Anzeige). Mindestens einen konkreten Bezug zum Unternehmen aus der Homepage-Recherche einbauen (z. B. Produkt, Zielgruppe oder erkennbarer Wert) – nur wenn die Recherche in Schritt 4 etwas Belastbares ergeben hat, sonst diesen Punkt auslassen statt etwas zu erfinden.

* Speichere pro Stelle zwei Word-Dateien im Unterordner "bewerbungen": Lebenslauf_[Firma].docx und Anschreiben_[Firma].docx

* Trage jede erstellte Bewerbung als neue Zeile in bewerbungen_tracker.csv ein: Firma, Position, Link, Status "vorbereitet", Erstellt am = heutiges Datum.

* Übrige Felder leer lassen.

* Gib mir am Ende eine Liste der erstellten Dateien und weise mich auf Stellen hin, bei denen mein Profil Lücken zu den Anforderungen hat.