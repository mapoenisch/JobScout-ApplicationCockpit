# Teilauftrag A2 – Word, OCR und Miniaturen ohne macOS-Zwang

> **Gesamtplan:** [Plan-Multi-Agent-und-Cross-Platform.md](Plan-Multi-Agent-und-Cross-Platform.md) · **Aufwand:** Mittel · **Abhängigkeiten:** A1

**Ziel:** Alle Dokument-Umwandlungen in `cv_editor.py` und `unterlagen.py` (Word → PDF, Bild-/Scan-OCR, PDF-Zusammenführen, Bild-Miniaturen) auf Windows und Linux lauffähig machen, ohne die bestehende macOS-Qualität (Word/textutil, Vision OCR, Poppler) zu verschlechtern.

## Betroffene Dateien

- **Erstellen:** `tests/test_dokumente_cross_platform.py`
- **Ändern:** `cv_editor.py` (`word_zu_pdf`, `_ocr_werkzeuge`, `_ocr_pdf`, `_ocr_bild`, `_vorschau`, `pdf_text`, `_DOK_CSS`)
- **Ändern:** `unterlagen.py` (`baue_mappe` → `pdfunite`-Suche & plattformbezogener Fehlertext)
- **Unverändert behalten:** `ocr.swift` (weiterhin Primär-OCR unter macOS)

## Technische Entscheidungen (Prioritätsketten)

1. **Word → PDF (`cv_editor.word_zu_pdf`):**
   - **macOS:** (1) Microsoft Word via `osascript` → (2) LibreOffice (`soffice`/`libreoffice --headless --convert-to pdf`) → (3) `textutil` + Chrome → (4) stdlib-`.docx`-Text-Fallback + Chrome.
   - **Windows / Linux:** (1) LibreOffice (`soffice`/`libreoffice --headless --convert-to pdf`) → (2) für `.docx`: stdlib-Extraktion (`zipfile` + `xml.etree.ElementTree` über `word/document.xml`, Absätze & einfache Tabellen) zu HTML + Chrome drucken → (3) sonst klare Fehlermeldung mit `plattform.hinweis_install("libreoffice")`. (Für altes binäres `.doc` ohne LibreOffice: ehrlicher Hinweis, LibreOffice zu installieren oder als `.docx`/`.pdf` zu speichern.)
2. **OCR (`cv_editor._ocr_werkzeuge`, `_ocr_pdf`, `_ocr_bild`):**
   - Rückgabe von `_ocr_engine() -> tuple[str, str] | None`:
     - **macOS:** zuerst `("vision", swift)` (wenn `ocr.swift` und `swift` vorhanden), sonst `("tesseract", tesseract)`.
     - **Windows / Linux:** `("tesseract", tesseract)` (Sprache `deu+eng`, Fallback `eng`, falls `deu` nicht installiert ist).
   - Für mehrseitige Scan-PDFs bleibt `pdftoppm` (`MAX_OCR_SEITEN = 30`) die gemeinsame Brücke zu Bildern; fehlt `pdftoppm`, nennt `_ocr_werkzeuge()` `plattform.hinweis_install("poppler")`.
   - Fehlt jede OCR-Engine, nennt `_ocr_werkzeuge()` `plattform.hinweis_install("tesseract")` (auf macOS zusätzlich Hinweis auf Xcode Command Line Tools).
3. **PDF-Text & PDF-Merge (`pdf_text`, `baue_mappe`):**
   - `pdftotext` und `pdfunite` werden über `plattform.finde_werkzeug(...)` gesucht (statt fest `/opt/homebrew/bin`).
   - Fehlermeldungen nutzen `plattform.hinweis_install("poppler")` statt fest `brew install poppler`.
4. **Miniaturbilder (`cv_editor._vorschau`):**
   - PDF: `pdftoppm` über `plattform.finde_werkzeug("pdftoppm")`.
   - Bilder (PNG/JPG): `sips` **nur**, wenn `plattform.os_name() == "macos"` und `shutil.which("sips")` vorhanden; auf Windows/Linux direkt Fallback `shutil.copyfile(datei, ziel)` (kein `FileNotFoundError` durch `sips`!).
5. **Schriftarten-Fallback (`_DOK_CSS`):**
   - `font-family: "Liberation Sans", Arial, Helvetica, sans-serif;` und Monospace `Menlo, Consolas, "DejaVu Sans Mono", monospace;` für lesbare Umwandlungen auf Windows/Linux.

## Schnittstellen

- `cv_editor._ocr_engine() -> tuple[str, str] | None` (liefert `("vision", pfad)` oder `("tesseract", pfad)` oder `None`)
- `cv_editor._docx_zu_html(quelle: Path) -> str` (reine Standardbibliothek, escaped mit `html.escape`, erhält Absätze `w:p` und Zeilenumbrüche `w:br`)
- `cv_editor._ocr_bild(bild: Path) -> str` (nutzt `_ocr_engine()`, ruft bei `"tesseract"` `tesseract <bild> stdout -l deu+eng` mit Fallback `-l eng`)

## Schritte

- [ ] **Step 1: `tests/test_dokumente_cross_platform.py` mit Fehlschlag-Tests anlegen**
  - `test_word_zu_pdf_linux_nutzt_libreoffice` (ohne `osascript`/`textutil`, `soffice` gefunden)
  - `test_word_zu_pdf_windows_docx_stdlib_fallback` (kein LibreOffice, echte minimale `.docx`-ZIP mit `word/document.xml` → erzeugt HTML mit Text und ruft `_drucke`)
  - `test_word_zu_pdf_doc_ohne_libreoffice_meldet_hinweis` (klare Meldung mit LibreOffice-Installationshinweis)
  - `test_ocr_engine_macos_vision_und_fallback_tesseract`
  - `test_ocr_engine_linux_und_windows_nutzen_tesseract`
  - `test_ocr_bild_tesseract_fallback_auf_eng_wenn_deu_fehlt`
  - `test_vorschau_bild_ohne_sips_kopiert_sauber` (kein `FileNotFoundError` auf Windows/Linux)
  - `test_pdftotext_und_pdfunite_fehlermeldung_plattformbezogen`
- [ ] **Step 2: Tests ausführen und Fehlschlagen bestätigen**
  Run: `python3 -m unittest tests/test_dokumente_cross_platform.py -v`
  Expected: FAIL (`_ocr_engine` / `_docx_zu_html` noch nicht vorhanden, `sips` wirft auf Non-macOS)
- [ ] **Step 3: `cv_editor.py` und `unterlagen.py` umstellen**
  - Implementiere `_docx_zu_html()`, LibreOffice-Aufruf (`--headless --convert-to pdf --outdir <tmp>`), `_ocr_engine()` und Tesseract-Aufruf.
  - Guard `sips` auf macOS + `shutil.which("sips")`.
  - Fehlermeldungen für `pdftotext`, `pdftoppm`, `pdfunite`, OCR und Word über `plattform.hinweis_install(...)`.
- [ ] **Step 4: Neue und bestehende Dokument-Tests ausführen**
  Run: `python3 -m unittest tests/test_dokumente_cross_platform.py tests/test_dokumente_lokal.py tests/test_cv_editor_sicherheit.py -v`
  Expected: PASS (alle grün).
- [ ] **Step 5: Commit** (`feat: add cross-platform Word, OCR, and thumbnail fallbacks`).

## Abnahme

- Unter Windows/Linux gibt es keinen Aufruf von `osascript`, `textutil`, `swift` oder `sips`.
- Bestehende macOS-Wege (Word, textutil, Vision OCR, sips) funktionieren unverändert weiter.
- Ein fehlendes externes Werkzeug führt zu einer klaren, betriebssystemspezifischen Installationsmeldung statt eines Tracebacks.
