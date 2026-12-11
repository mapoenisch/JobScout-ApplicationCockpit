---
version: 1
slug: "app-index-html"
primary_target: "app/index.html"
related_targets: []
---

# Surface: JobScout Cockpit (app/index.html, alle Views)

Modus: Operate. Nutzer: Marc im aktiven Bewerbungsprozess, Desktop, Tagesarbeit am Schreibtisch, normales Raumlicht → helles Theme.
Aufgabe: Stellen sichten, auswählen, Bewerbungen vorbereiten und verfolgen. Fakten nur aus profil.json; Vanilla HTML/CSS/JS, kein Framework.

## Direction contract

THESIS: Jede Bewerbung ist eine Zeile auf einer Stempelkarte – gefunden, beworben, Antwort, Interview werden als Zeitstempel eingetragen. Verweigert das violette SaaS-Dashboard mit Begrüßung, Verlaufsbanner und vier gleichen Icon-Kacheln.

OWN-WORLD: Graphitgrün-neutraler Grund #f3f4f1, weiße Flächen, Haarlinien. Navigationsleiste in Stempeluhr-Tannengrün #22302b. Druckrot #b8352a nur für Kartenraster (Spaltenköpfe, Rasterlinien) und Absage-Stempel. Stempelviolett #3b3366 nur für gestempelte Zeitpunkte und Kennzahlen. Archivo für die Oberfläche, Spline Sans Mono ausschließlich für Daten (Zeitstempel, Scores, Zahlen). Gewichte 400/500.

STORY: Marc sieht auf einen Blick, welche Bewerbung seit wie vielen Tagen offen ist, welche neuen Stellen am besten passen und warum (Trefferwörter), und wählt Stellen aus.

FIRST VIEWPORT: Links grüne Leiste (248px) mit Gruppen Übersicht/Bewerben/Weiterentwickeln und letztem Lauf unten. Oben Titel „Dashboard · Datum“ mit Stand-Zeile und zwei Aktionen (Neu suchen, Stellen durchsehen = primär). Darunter eine Kennzahlenleiste (4 Felder in einem Rahmen, Vergleichszeile je Feld). Hauptfläche zweispaltig: links Stempelkarte der Bewerbungen (rot gerasterte Tabelle, Spalten Gefunden/Beworben/Antwort/Interview/Tage offen, Dauerbalken = exakte Tage), rechts beste neue Stellen mit Score und drei Trefferwörtern.
Signatur: die gestempelte Zeitstempel-Zeile; Absagen bleiben als roter Stempel sichtbar.
Raises: Score nie allein (Trefferwörter, von Monochrom); Länge = Dauer (Labanotation); tabellarische Ziffern (Datenfeld); feste Möblierung je Zeile (Figuren-Katalog).

Produktgrenzen (begründete Abweichungen von der Skizze): Die Spalten folgen dem echten Tracker (bewerbungen_tracker.csv): Erstellt / Beworben / Follow-up / Ergebnis statt Gefunden / Beworben / Antwort / Interview. Der Tracker speichert nur Kalenderdaten, keine Uhrzeit und kein Datum des Statuswechsels; deshalb tragen Stempel nur das Datum und Absage/Interview/Angebot keinen eigenen Zeitstempel. Der Dauerbalken skaliert auf die längste Zeile der Karte; nicht abgeschickte Bewerbungen zeigen die Tage seit dem Erstellen in gedämpftem Grau.

FORM: Stempelkarte, Position 3 von 7 der eigenen Liste; seed:cb75f2ed8219d0b1

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
