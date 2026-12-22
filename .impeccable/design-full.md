---
name: JobScout Cockpit
description: "Lokales Bewerbungs-Cockpit im Bild einer Stempelkarte: jede Bewerbung eine Zeile, jeder Schritt ein Zeitstempel"
colors:
  stempeluhr-tanne: "#22302b"
  stempeluhr-tanne-hover: "#33463f"
  leiste-flaeche: "#2f4039"
  leiste-linie: "#34453e"
  leiste-text: "#cdd6d1"
  leiste-gedaempft: "#93a49c"
  leiste-ok: "#6fbf8e"
  leiste-warn: "#f0c46a"
  schleier: "rgba(18,23,21,.45)"
  druckrot: "#b8352a"
  druckrot-raster: "#efd8d4"
  stempelviolett: "#3b3366"
  moosgruen: "#2f5d50"
  moosgruen-hauch: "#e3ebe7"
  moosgruen-text: "#24483e"
  graphit-grund: "#f3f4f1"
  karton-weiss: "#ffffff"
  karton-zweit: "#f6f7f4"
  haarlinie: "#dde1dc"
  graphit-text: "#1d2420"
  graphit-gedaempft: "#5b6660"
  ok: "#2f7d4f"
  ok-hauch: "#e4f0e8"
  ok-text: "#1f5e39"
  warn: "#b0730a"
  warn-hauch: "#f8eedb"
  warn-text: "#7d4f00"
  bad-hauch: "#f8e6e3"
  bad-text: "#9a2b22"
  info: "#2f5f9e"
  info-hauch: "#e5edf6"
  info-text: "#234b7f"
  papier-text: "#1d2130"
  papier-gedaempft: "#4a4f63"
typography:
  display:
    fontFamily: "Archivo, -apple-system, BlinkMacSystemFont, Segoe UI, system-ui, sans-serif"
    fontSize: "24px"
    fontWeight: 500
    lineHeight: 1.25
  title:
    fontFamily: "Archivo, -apple-system, BlinkMacSystemFont, Segoe UI, system-ui, sans-serif"
    fontSize: "15px"
    fontWeight: 500
    lineHeight: 1.5
  body:
    fontFamily: "Archivo, -apple-system, BlinkMacSystemFont, Segoe UI, system-ui, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.5
    fontFeature: "tnum"
  label:
    fontFamily: "Archivo, -apple-system, BlinkMacSystemFont, Segoe UI, system-ui, sans-serif"
    fontSize: "12.5px"
    fontWeight: 400
    lineHeight: 1.5
  daten-kennzahl:
    fontFamily: "Spline Sans Mono, ui-monospace, SF Mono, Menlo, monospace"
    fontSize: "28px"
    fontWeight: 500
    lineHeight: 1.15
    fontFeature: "tnum"
  daten-score:
    fontFamily: "Spline Sans Mono, ui-monospace, SF Mono, Menlo, monospace"
    fontSize: "20px"
    fontWeight: 500
    fontFeature: "tnum"
  daten-stempel:
    fontFamily: "Spline Sans Mono, ui-monospace, SF Mono, Menlo, monospace"
    fontSize: "12.5px"
    fontWeight: 500
    fontFeature: "tnum"
  daten-raster:
    fontFamily: "Spline Sans Mono, ui-monospace, SF Mono, Menlo, monospace"
    fontSize: "12px"
    fontWeight: 500
    fontFeature: "tnum"
  untergrenze:
    fontFamily: "Archivo, -apple-system, BlinkMacSystemFont, Segoe UI, system-ui, sans-serif"
    fontSize: "11.5px"
    fontWeight: 400
rounded:
  marke: "3px"
  stempel: "4px"
  kompakt: "8px"
  zeile: "10px"
  karte: "12px"
  pille: "99px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  xl: "20px"
  2xl: "28px"
  3xl: "32px"
components:
  button:
    backgroundColor: "{colors.karton-weiss}"
    textColor: "{colors.graphit-text}"
    typography: "{typography.body}"
    rounded: "{rounded.kompakt}"
    padding: "0 14px"
    height: "36px"
  button-hover:
    backgroundColor: "{colors.karton-zweit}"
  button-primary:
    backgroundColor: "{colors.stempeluhr-tanne}"
    textColor: "{colors.karton-weiss}"
    rounded: "{rounded.kompakt}"
    padding: "0 14px"
    height: "36px"
  button-primary-hover:
    backgroundColor: "{colors.stempeluhr-tanne-hover}"
  button-soft:
    backgroundColor: "{colors.moosgruen-hauch}"
    textColor: "{colors.moosgruen-text}"
    rounded: "{rounded.kompakt}"
    padding: "0 14px"
    height: "36px"
  button-sm:
    rounded: "{rounded.kompakt}"
    padding: "0 10px"
    height: "32px"
  input:
    backgroundColor: "{colors.karton-weiss}"
    textColor: "{colors.graphit-text}"
    rounded: "{rounded.kompakt}"
    padding: "8px 12px"
  card:
    backgroundColor: "{colors.karton-weiss}"
    rounded: "{rounded.karte}"
    padding: "20px"
  zeile:
    backgroundColor: "{colors.karton-weiss}"
    rounded: "{rounded.zeile}"
    padding: "12px"
  chip:
    backgroundColor: "{colors.karton-zweit}"
    textColor: "{colors.graphit-gedaempft}"
    rounded: "{rounded.stempel}"
    padding: "1px 8px"
  chip-ok:
    backgroundColor: "{colors.ok-hauch}"
    textColor: "{colors.ok-text}"
  chip-warn:
    backgroundColor: "{colors.warn-hauch}"
    textColor: "{colors.warn-text}"
  chip-bad:
    backgroundColor: "{colors.bad-hauch}"
    textColor: "{colors.bad-text}"
  nav-item:
    textColor: "{colors.leiste-text}"
    rounded: "{rounded.kompakt}"
    padding: "0 10px"
    height: "36px"
  nav-item-active:
    backgroundColor: "{colors.leiste-flaeche}"
    textColor: "{colors.karton-weiss}"
  stempel:
    textColor: "{colors.stempelviolett}"
    typography: "{typography.daten-stempel}"
  stempel-rot:
    textColor: "{colors.druckrot}"
    typography: "{typography.daten-raster}"
    rounded: "{rounded.stempel}"
    padding: "0 6px"
  stempelkarte-kopf:
    textColor: "{colors.druckrot}"
    typography: "{typography.daten-raster}"
    padding: "6px 8px"
  zaehler-feld:
    backgroundColor: "{colors.karton-weiss}"
    textColor: "{colors.stempelviolett}"
    typography: "{typography.daten-kennzahl}"
    padding: "16px 20px"
---

# Design System: JobScout Cockpit

## Overview

**Creative North Star: "Die Stempelkarte"**

Das Cockpit sieht aus wie die Zeiterfassungskarte aus dem Fach neben der Stechuhr. Jede Bewerbung ist eine Zeile, jeder Schritt (Erstellt, Beworben, Follow-up, Ergebnis) wird als Datum eingestempelt. Eine tannengrüne Leiste hält die Navigation, der Arbeitsbereich ist heller, leicht grünlich-grauer Karton mit weißen Flächen und Haarlinien. Zwei Druckfarben tragen die Bedeutung: Druckrot zeichnet das Raster der Karte und den Absage-Stempel, Stempelviolett steht für alles, was eingestempelt oder gezählt wurde.

Die Dichte ist die eines Werkzeugs für die tägliche Arbeit am Schreibtisch: viele Zeilen, kurze Wege, tabellarische Ziffern, keine Dekoration ohne Aufgabe. Daten stehen in Spline Sans Mono, die Oberfläche spricht in Archivo. Die Fläche bleibt flach. Tiefe gibt es nur dort, wo etwas wirklich über der Karte schwebt (Auswahlleiste, Toast, Dialog).

Bewusst abgelehnt ist das violette SaaS-Dashboard: keine Begrüßung, kein Verlaufsbanner, keine Reihe gleicher Icon-Kacheln mit Zahl.

**Key Characteristics:**
- Tannengrüne Stempeluhr-Leiste, heller Karton als Arbeitsfläche
- Druckrot nur für Kartenraster und Absage, Stempelviolett nur für Stempel und Kennzahlen
- Archivo für Oberfläche, Spline Sans Mono ausschließlich für Daten
- Länge eines Balkens = Dauer in Tagen
- Flach; Schatten nur für schwebende Ebenen
- Hell und dunkel über `prefers-color-scheme`, gleiche Rollen in beiden Themes

## Colors

Gedämpftes Graphitgrün als Grund, zwei kräftige Druckfarben mit streng begrenzten Rollen und ein ruhiges Moosgrün für Interaktion.

### Primary
- **Stempeluhr-Tanne** (`stempeluhr-tanne`): Navigationsleiste und primäre Aktion. Dieselbe Farbe für beides, damit der Hauptknopf zur Leiste gehört und nicht als eigener Akzent auftritt. Hover hellt auf (`stempeluhr-tanne-hover`).
- **Druckrot** (`druckrot`): das Raster der Karte. Spaltenköpfe der Stempelkarte, ihre 1,5px-Kopflinie, die Kopflinie der Pipeline-Spalten, der Punkt am aktiven Navigationseintrag und der Absage-Stempel. Die Zellrasterlinien laufen in `druckrot-raster`. Derselbe Ton ist zugleich die Fehlerfarbe (Fehler-Toast, Minus-Gewichte), denn Absage und Fehler sind dieselbe Nachricht.
- **Stempelviolett** (`stempelviolett`): eingestempelte Zeitpunkte, Kennzahlen der Zählerleiste, Zahlen in Pipeline-Köpfen, Trefferwörter, der Dauerbalken, Textcursor und Markierung.

### Secondary
- **Moosgrün** (`moosgruen`): Links, Fokusring, aktive Tabs, Schalter, Häkchen und ausgewählte Stellen. Der Hauch (`moosgruen-hauch`) füllt weiche Knöpfe, Tags, Segment-An-Zustände und Ablageflächen, `moosgruen-text` beschriftet sie.

### Neutral
- **Graphit-Grund** (`graphit-grund`): Seitenhintergrund des Arbeitsbereichs.
- **Karton-Weiß** (`karton-weiss`): Karten, Zeilen, Eingaben, Standardknöpfe.
- **Karton-Zweit** (`karton-zweit`): ruhige Zweitfläche: Kanban-Spalten, Logs, Chips, Hover von Knöpfen.
- **Haarlinie** (`haarlinie`): jede Trennlinie und jeder Kartenrand, 1px.
- **Graphit-Text** / **Graphit-Gedämpft**: Fließtext und Metazeilen (Ort, Firma, Legenden, Labels).
- **Leistentöne** (`leiste-flaeche`, `leiste-linie`, `leiste-text`, `leiste-gedaempft`): nur innerhalb der Navigationsleiste.
- **Papier** (`papier-text`, `papier-gedaempft`): ausschließlich in Dokumentvorschauen (Anschreiben, Lebenslauf), die unabhängig vom Theme weiß bleiben.

### Status
Ok, Warn, Bad und Info treten immer als Dreiklang auf: kräftiger Ton für Symbole und Balken, Hauch als Fläche, Text-Ton für Beschriftung auf dem Hauch. Warn markiert fällige Follow-ups (Kartenrand, Dauerbalken, Hinweisleiste).

### Dunkles Theme
Unter `prefers-color-scheme: dark` bleiben alle Rollen gleich, nur die Werte kippen: Grund `#121715`, Fläche `#19201d`, Druckrot hellt auf `#e0806f`, Stempelviolett auf `#a6abd6`, die primäre Aktion wird hell (`#d7e4dd` mit dunkler Schrift). Werte stehen im Sidecar.

### Named Rules
**Die Zwei-Tinten-Regel.** Druckrot ist Raster und Absage, Stempelviolett ist Stempel und Zahl. Keine der beiden Tinten wird für Knöpfe, Flächen oder Dekoration verwendet.

**Die Eine-Aktion-Regel.** Pro Kopfzeile gibt es höchstens einen tannengrünen Primärknopf. Alles andere ist ein weißer Standardknopf mit Haarlinie.

## Typography

**Oberfläche:** Archivo (selbst gehostet, variabel 400–600, Fallback `-apple-system, system-ui`)
**Daten:** Spline Sans Mono (selbst gehostet, 400–500, Fallback `ui-monospace, SF Mono, Menlo`)

**Character:** Archivo ist eine sachliche Grotesk mit leicht technischem Schnitt, Spline Sans Mono sieht aus wie ein Stempeldruck. Das Paar trennt Sprache und Werte auf einen Blick.

### Hierarchy
- **Display** (500, 24px, 1.25): Seitentitel in der Kopfzeile, z. B. „Dashboard · 10. Dezember 2026“.
- **Title** (500, 15px): Kartenüberschriften. Abschnittsköpfe in Einstellungen 13px.
- **Body** (400, 14px, 1.5): Standardtext, Knöpfe 13,5px/500. Tabellarische Ziffern sind global eingeschaltet.
- **Label** (400–500, 12,5px): Metazeilen, Feldlabels, kleine Links, Zählerbeschriftung.
- **Daten-Kennzahl** (Mono 500, 28px, 1.15): die vier Werte der Zählerleiste.
- **Daten-Score** (Mono 500, 20px): Score neben einer Stelle.
- **Daten-Stempel** (Mono 500, 12,5px): eingestempelte Daten in der Stempelkarte.
- **Daten-Raster** (Mono 500, 12px): Spaltenköpfe der Stempelkarte, Trefferwörter, Begründungschips, Kartendaten.
- **Untergrenze** (11,5px): Logs, Effekt- und Delta-Marken. Kleiner wird funktionaler Text nie.

### Named Rules
**Die Daten-in-Mono-Regel.** Spline Sans Mono steht nur für Werte: Datum, Score, Anzahl, Dauer, Trefferwort. Überschriften, Labels und Fließtext stehen immer in Archivo.

**Die 11,5-Regel.** Funktionaler UI-Text liegt nie unter 11,5px.

**Die Zwei-Gewichte-Regel.** Die Oberfläche arbeitet mit 400 und 500. 600 ist dem Wortzeichen „JobScout“ in der Leiste vorbehalten. Keine Versalien mit Sperrung als Etikett.

## Layout

Zweispaltige Hülle: feste Leiste (252px, sticky, volle Höhe) und flexibler Hauptbereich (Innenabstand 28px oben, 32px seitlich, 64px unten, maximal 1600px breit). Die Kopfzeile trägt Titel und Stand-Zeile links, Aktionen rechtsbündig.

Das Dashboard folgt einer festen Abfolge: optionale Follow-up-Hinweisleiste, Zählerleiste (vier Felder in einem gemeinsamen Rahmen, getrennt durch Haarlinien), dann ein Raster 1,5 : 1 mit der Stempelkarte links und den besten neuen Stellen rechts. Abstände zwischen Kartenblöcken 18–20px, innerhalb von Karten 12–16px, zwischen Knöpfen 8px.

Responsiv: Unter 1150px stapelt sich das Kartenraster (Stempelkarte zuerst) und die Zählerleiste wird 2 × 2. Unter 820px wird die Leiste zum ausfahrbaren Menü, der Hauptbereich bekommt 16px Rand. Unter 640px löst sich die Stempelkarte in Zeilenblöcke auf, jedes Feld trägt dann sein druckrotes Mono-Label selbst.

**Die Länge-ist-Dauer-Regel.** Ein Dauerbalken ist proportional zu den offenen Tagen und skaliert auf die längste Zeile derselben Karte. Neben dem Balken steht immer die exakte Zahl.

## Elevation & Depth

Flach. Tiefe entsteht durch Flächenwechsel (Grund, Karton, Zweitfläche) und 1px-Haarlinien. Karten tragen höchstens einen kaum sichtbaren Ruheschatten. Echte Schatten gibt es nur für Ebenen, die über der Karte schweben.

### Shadow Vocabulary
- **Ruhe** (`0 1px 2px rgba(29,36,32,.05)`): einzige Schattenstufe für Elemente in der Fläche.
- **Schwebend** (`0 8px 24px rgba(20,26,23,.22)`): Auswahlleiste und Toasts.
- **Dialog** (`0 24px 64px rgba(20,26,23,.3)`): modale Dialoge, darunter ein Graphitschleier.
- **Schalterknopf** (`0 1px 3px rgba(0,0,0,.2)`): nur der Knopf des Ein/Aus-Schalters.

**Die Flach-in-der-Karte-Regel.** Was zur Karte gehört, liegt flach. Ein Schatten bedeutet: Das hier schwebt über der Arbeit und geht wieder weg.

## Shapes

Gemäßigte, technische Rundungen, die von klein nach groß mit der Größe des Elements wachsen: Farbmarken 3px, Stempel und Chips 4px, Knöpfe, Eingaben und Navigationseinträge 8px, Listenzeilen, Kanban-Karten, Toasts und Hinweise 10px, Karten und Dialoge 12px. Voll gerundet (Pille) nur für Tags, Fortschrittsbalken und Schalter, kreisrund nur für Statuspunkte und Avatar.

Stempel sind umrandet, nicht gefüllt: 1,5px Rahmen in der Stempelfarbe, 4px Ecken, Mono-Schrift. Das Kartenraster nutzt 1,5px Kopflinien in Druckrot und 1px Zelllinien in `druckrot-raster`.

## Components

### Buttons
Ruhig und eindeutig, mit leichtem Drücken (scale .98).
- **Shape:** 8px Ecken, Mindesthöhe 36px (klein: 32px).
- **Standard:** Karton-Weiß, Graphit-Text, Rahmen aus 16 % Textfarbe; Hover dunkelt den Rahmen auf 35 % und füllt Karton-Zweit.
- **Primär:** Stempeluhr-Tanne mit weißer Schrift, Hover heller. Einmal pro Kopfzeile.
- **Weich:** Moosgrün-Hauch ohne Rahmen; in der Leiste transparent mit Leistenlinie.
- **Fokus:** 2px Moosgrün-Umriss mit 2px Abstand; in der Leiste weiß.

### Chips
- **Style:** 4px Ecken, 12px/500, Zweitfläche mit Haarlinie im Neutralzustand.
- **State:** Ok, Warn, Bad, Info und Neu tauschen Fläche und Text gegen den jeweiligen Hauch und Text-Ton und verlieren den Rahmen.

### Cards / Containers
- **Corner Style:** 12px.
- **Background:** Karton-Weiß auf Graphit-Grund.
- **Shadow Strategy:** keiner (siehe Elevation & Depth).
- **Border:** 1px Haarlinie.
- **Internal Padding:** 20px; Kopf mit Titel links, Link oder Aktion rechts.

### Inputs / Fields
- **Style:** Karton-Weiß, Rahmen aus 18 % Textfarbe, 8px Ecken, 8px × 12px Innenabstand, Cursor in Stempelviolett.
- **Focus:** Rahmen Moosgrün plus 3px Hauch-Ring; bei Tastaturfokus zusätzlich der 2px-Umriss.
- **Labels:** 12,5px/500 gedämpft, über dem Feld.

### Navigation
- **Style:** Tannengrüne Leiste, Gruppen „Übersicht“, „Bewerben“, „Weiterentwickeln“ mit 12px-Gruppentiteln in Normalschreibung.
- **Einträge:** 36px hoch, 8px Ecken, 16px-Linien-Icons. Hover und aktiv füllen `leiste-flaeche`, aktiv trägt zusätzlich links einen 3px-Streifen und rechts einen 6px-Punkt in Druckrot (oder die Mono-Zahl, wenn ein Zähler gesetzt ist).
- **Fuß:** Status des letzten Laufs mit Statuspunkt, darunter der Suchknopf.
- **Mobil:** unter 820px ausfahrend über den Inhalt, ausgelöst durch einen 44px-Menüknopf.

### Stempelkarte (Signatur)
Die Tabelle der Bewerbungen. Spaltenköpfe in Mono 12px Druckrot über einer 1,5px Druckrot-Linie, Zellen durch `druckrot-raster` getrennt. Spalten folgen dem Tracker: Stelle, Erstellt, Beworben, Follow-up, Ergebnis, Tage offen. Gesetzte Daten erscheinen als Mono-Stempel in Stempelviolett, leere Felder als blasser Strich. Das Ergebnis ist ein umrandeter Stempel: Absage in Druckrot, Angebot in Ok-Grün, Interview als violetter Stempel. Absagen bleiben sichtbar. Die letzte Spalte trägt den Dauerbalken (6px hoch, Violett mit 80 % Deckkraft; geschlossen in Haarlinie, fällig in Warn, nicht abgeschickt in gedämpftem Grau) mit der exakten Tageszahl. Eine Legende unter der Karte erklärt Stempel, roten Stempel und Balkenlänge.

### Zählerleiste
Vier Felder in einem gemeinsamen 12px-Rahmen, durch senkrechte Haarlinien geteilt wie der Kopf einer Zeitkarte. Je Feld: Label 12,5px gedämpft, Wert in Mono 28px Stempelviolett, darunter eine Vergleichszeile. Keine Icons.

### Stellenzeile mit Trefferwörtern
Score rechtsbündig in Mono 20px (mittlere Scores gedämpft), daneben Titel, Firma · Ort · Remote und bis zu drei Trefferwörter in Mono, die das Profil getroffen haben. Rechts ein kleiner Auswahlknopf.

## Do's and Don'ts

### Do:
- **Do** Druckrot nur für Kartenraster, Spaltenköpfe, den aktiven Navigationspunkt und Absage-/Fehlerzustände verwenden.
- **Do** jeden gespeicherten Zeitpunkt als Mono-Stempel in Stempelviolett zeigen und jede Kennzahl ebenfalls in Mono.
- **Do** einen Score nie allein zeigen: immer mit Trefferwörtern oder Begründungschips daneben.
- **Do** Dauer als Balkenlänge mit exakter Tageszahl darstellen, skaliert auf die längste Zeile.
- **Do** Absagen auf der Karte stehen lassen; sie werden rot gestempelt, nicht ausgeblendet.
- **Do** einen sichtbaren Fokusring für jede Bedienung behalten (2px Moosgrün, 2px Abstand; in der Leiste weiß).
- **Do** neue Ansichten in reinem HTML, CSS und JavaScript ohne Framework und ohne Build-Schritt bauen und Tokens über die CSS-Variablen in `:root` beziehen.
- **Do** in Vorschauen nur Angaben aus `profil.json` oder bestätigten Eingaben zeigen und Anschreiben/Lebenslauf nach DIN 5008 bzw. ATS-lesbar setzen; Dokumentvorschauen bleiben weißes Papier.
- **Do** jede Farbe im hellen und im dunklen Theme über dieselbe Variable führen.

### Don't:
- **Don't** das violette SaaS-Dashboard zurückholen: keine Begrüßung, kein Verlaufsbanner, keine Reihe gleicher Icon-Kacheln mit Zahl.
- **Don't** funktionalen Text unter 11,5px setzen.
- **Don't** Spline Sans Mono für Überschriften, Labels oder Fließtext verwenden.
- **Don't** Versalien mit Sperrung als Etikett oder Dachzeile über Überschriften setzen.
- **Don't** Druckrot oder Stempelviolett als Knopf- oder Flächenfarbe einsetzen.
- **Don't** Schatten auf Elemente geben, die in der Karte liegen; Schatten gehören nur zu Auswahlleiste, Toast und Dialog.
- **Don't** mehr als einen Primärknopf in eine Kopfzeile stellen.
- **Don't** React, Vue, Tailwind oder einen Bundler einführen.
