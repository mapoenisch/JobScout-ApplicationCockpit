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

<!-- impeccable:design-map -->
Name: JobScout Cockpit
Colors: primary: stempeluhr-tanne #22302b; secondary: moosgruen #2f5d50; neutral: leiste-flaeche #2f4039; status: ok #2f7d4f; primary: stempeluhr-tanne-hover #33463f; primary: druckrot #b8352a (+28 more in the sidecar)
Fonts: Archivo (display, title, body, label, untergrenze); Spline Sans Mono (daten-kennzahl, daten-score, daten-stempel, daten-raster)
Type sizes: display 24px, title 15px, body 14px, label 12.5px, daten-kennzahl 28px, daten-score 20px, daten-stempel 12.5px, daten-raster 12px, untergrenze 11.5px
Spacing: xs 4px, sm 8px, md 12px, lg 16px, xl 20px, 2xl 28px, 3xl 32px
Radius: marke 3px, stempel 4px, kompakt 8px, zeile 10px, karte 12px, pille 99px
North Star: "Die Stempelkarte"
Elevation:
- Ruhe: 0 1px 2px rgba(29,36,32,.05)
- Schwebend: 0 8px 24px rgba(20,26,23,.22)
- Dialog: 0 24px 64px rgba(20,26,23,.3)
- Schalterknopf: 0 1px 3px rgba(0,0,0,.2)
Don't:
- Don't das violette SaaS-Dashboard zurückholen: keine Begrüßung, kein Verlaufsbanner, keine Reihe gleicher Icon-Kacheln mit Zahl.
- Don't funktionalen Text unter 11,5px setzen.
- Don't Spline Sans Mono für Überschriften, Labels oder Fließtext verwenden.
- Don't Versalien mit Sperrung als Etikett oder Dachzeile über Überschriften setzen.
- Don't Druckrot oder Stempelviolett als Knopf- oder Flächenfarbe einsetzen.
- Don't Schatten auf Elemente geben, die in der Karte liegen; Schatten gehören nur zu Auswahlleiste, Toast und Dialog.
- Don't mehr als einen Primärknopf in eine Kopfzeile stellen.
- Don't React, Vue, Tailwind oder einen Bundler einführen.
Do:
- Do Druckrot nur für Kartenraster, Spaltenköpfe, den aktiven Navigationspunkt und Absage-/Fehlerzustände verwenden.
- Do jeden gespeicherten Zeitpunkt als Mono-Stempel in Stempelviolett zeigen und jede Kennzahl ebenfalls in Mono.
- Do einen Score nie allein zeigen: immer mit Trefferwörtern oder Begründungschips daneben.
- Do Dauer als Balkenlänge mit exakter Tageszahl darstellen, skaliert auf die längste Zeile.
- Do Absagen auf der Karte stehen lassen; sie werden rot gestempelt, nicht ausgeblendet.
- Do einen sichtbaren Fokusring für jede Bedienung behalten (2px Moosgrün, 2px Abstand; in der Leiste weiß).
- Do neue Ansichten in reinem HTML, CSS und JavaScript ohne Framework und ohne Build-Schritt bauen und Tokens über die CSS-Variablen in `:root` beziehen.
- (+2 more)
Components (14): Buttons, Chips, Navigation, Stempelkarte (Signatur), Zählerleiste, Stellenzeile mit Trefferwörtern, Standardknopf, Primärknopf, Weicher Knopf, Eingabefeld, Navigationsleiste, Status-Chips, Karte, Stempelkarte
Map: profil.json
Full: .impeccable/design-full.md (read a section when you need its detail)
