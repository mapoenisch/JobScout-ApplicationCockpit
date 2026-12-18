#!/usr/bin/env python3
"""
JobScout Cockpit – Profil, Lebenslauf-Editor, PDF-Import und PDF-Export.

    profil.json      persönliche Daten (eine Quelle für CV-Editor und Workflows)
    lebenslauf.json  Inhalte des Lebenslaufs (Stationen, Bildung, Skills …)

PDF-Import:  pdftotext (Poppler) extrahiert den Text, Claude Code (claude -p)
             strukturiert ihn als JSON. Ergebnis wird NICHT automatisch
             gespeichert – die UI zeigt es zur Übernahme an.
PDF-Export:  Google Chrome headless druckt die Vorschau als echtes Text-PDF
             (ATS-lesbar) nach bewerbungen/.

Nur Standardbibliothek.
"""

from __future__ import annotations

import base64
import html as htmlmod
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from datetime import date
from pathlib import Path

import plattform

import lokale_ki

BASIS = Path(__file__).resolve().parent
PROFIL_PFAD = BASIS / "profil.json"
LEBENSLAUF_PFAD = BASIS / "lebenslauf.json"
BEWERBUNGEN_DIR = BASIS / "bewerbungen"
UNTERLAGEN_DIR = BASIS / "unterlagen"
ZERT_DIR = UNTERLAGEN_DIR / "zertifikate"
VORSCHAU_DIR = UNTERLAGEN_DIR / ".vorschau"
NACHWEIS_DIR = UNTERLAGEN_DIR / "nachweise"
UPLOAD_ORDNER = {"zertifikate": ZERT_DIR, "nachweise": NACHWEIS_DIR}
UPLOAD_TYPEN = {b"%PDF": ".pdf", b"\x89PNG": ".png", b"\xff\xd8\xff": ".jpg"}
MAX_PDF_BYTES = 15 * 1024 * 1024
WORD_ENDUNGEN = (".docx", ".doc")

# ============================================================
# 1. DATENMODELL (Vorlage = Standardwerte + erlaubte Struktur)
#    Listen enthalten genau ein Muster-Element für ihre Einträge.
# ============================================================

PROFIL_STANDARD = {
    "persoenlich": {
        "vorname": "", "nachname": "", "titel": "", "geburtsdatum": "",
        "geburtsort": "", "nationalitaet": "", "familienstand": "",
    },
    "kontakt": {
        "email": "", "telefon": "", "strasse": "", "plz": "", "ort": "",
        "land": "Deutschland", "linkedin": "", "xing": "", "website": "",
    },
    "beruf": {
        "wunschrollen": [""], "verfuegbar_ab": "", "kuendigungsfrist": "",
        "gehaltswunsch": "", "arbeitsmodell": "", "reisebereitschaft": "",
        "fuehrerschein": "", "umzugsbereit": "",
        "positionierung": "", "einwaende": "", "stories": "",
    },
    "sprachen": [{"sprache": "", "niveau": ""}],
    "staerken": [""],
    "interessen": [""],
    "kurzprofil": "",
    "motivation": "",
}

LEBENSLAUF_STANDARD = {
    "headline": "",
    "zusammenfassung": "",
    "erfahrung": [{"rolle": "", "firma": "", "ort": "", "start": "",
                   "ende": "", "punkte": [""]}],
    "bildung": [{"abschluss": "", "institution": "", "ort": "", "start": "",
                 "ende": "", "punkte": [""]}],
    "skills": [{"gruppe": "", "eintraege": [""]}],
    "zertifikate": [{"name": "", "aussteller": "", "datum": "", "url": "",
                     "nummer": "", "skills": [""], "datei": "",
                     "vorschau": ""}],
    "projekte": [{"name": "", "beschreibung": ""}],
    "eigene": [{"titel": "", "punkte": [""]}],
    "zielstelle": {"rolle": "", "firma": "", "beschreibung": ""},
    "design": {
        "reihenfolge": ["zusammenfassung", "erfahrung", "bildung", "skills",
                        "sprachen", "zertifikate", "projekte", "eigene"],
        "akzent": "#1f2a44", "schrift": "sans", "eine_seite": True,
        "titel_de": True,
    },
}

ABSCHNITTE = set(LEBENSLAUF_STANDARD["design"]["reihenfolge"])


def _leer_wie(vorlage):
    """Standardwert einer Vorlage (Listen starten leer)."""
    if isinstance(vorlage, dict):
        return {k: _leer_wie(v) for k, v in vorlage.items()}
    if isinstance(vorlage, list):
        return []
    return vorlage


def normalisiere(wert, vorlage, tiefe: int = 0):
    """Bringt beliebige Eingaben in die Form der Vorlage. Unbekannte
    Schlüssel fallen weg, falsche Typen werden zum Standardwert."""
    if tiefe > 6:
        return _leer_wie(vorlage)
    if isinstance(vorlage, dict):
        wert = wert if isinstance(wert, dict) else {}
        return {k: normalisiere(wert.get(k, _leer_wie(v)), v, tiefe + 1)
                for k, v in vorlage.items()}
    if isinstance(vorlage, list):
        if not isinstance(wert, list):
            return []
        muster = vorlage[0]
        out = [normalisiere(x, muster, tiefe + 1) for x in wert[:60]]
        if isinstance(muster, str):
            return [x for x in out if x]
        return [x for x in out if any(_nicht_leer(v) for v in x.values())]
    if isinstance(vorlage, bool):
        return wert if isinstance(wert, bool) else vorlage
    if wert is None:
        return ""
    return str(wert).strip()[:4000]


# ============================================================
# VERBINDLICHES SCHEMA (Vorgabe der Job-Coach, gilt für jeden Lebenslauf)
# ============================================================
# Eine laufende Weiterbildung und die berufliche Neuorientierung stehen in der
# Berufserfahrung OBEN, zusätzlich bleibt die Weiterbildung in „Ausbildung &
# Weiterbildung“ (einzeilig). Es gelten immer die echten Zeiträume des Bewerbers.
#
#   Berufserfahrung
#   MM/JJJJ – heute   Weiterbildung zum <Titel>, remote
#                     Schwerpunkte: <Themen>
#   MM/JJJJ – heute   Berufliche Neuorientierung, Ziel: Positionierung als <Zielrolle>
#   MM/JJJJ – MM/JJJJ Positionsbezeichnung, Unternehmen, Ort
#
#   Ausbildung und Weiterbildung
#   MM/JJJJ – heute   <Titel>, <Institution>, <Ort>
#
# Lücken über 2 Monate werden mit ihrem Grund als eigener Eintrag benannt
# (z. B. „Gesundheitliche Auszeit“); den Grund liefert der Bewerber, nie wir.

SCHEMA_REGELN = """VERBINDLICHES SCHEMA FÜR BERUFSERFAHRUNG UND WEITERBILDUNG (Vorgabe der Job-Coach):
- Eine laufende Weiterbildung steht OBEN in der Berufserfahrung als eigener Eintrag
  „Weiterbildung zum <Titel>, remote“ mit der Zeile „Schwerpunkte: …“ (aus Lebenslauf
  und Profil, nichts erfinden). Darunter folgt „Berufliche Neuorientierung, Ziel:
  Positionierung als <Zielrolle>“ ab dem Ende der letzten Anstellung bis „heute“.
- Zusätzlich bleibt die Weiterbildung in „Ausbildung & Weiterbildung“, dort nur Titel,
  Institution, Ort und Zeitraum.
- Es gelten immer die ECHTEN Zeiträume des Bewerbers, keine Beispieldaten.
- Lücken über 2 Monate erhalten einen eigenen Eintrag mit dem vom Bewerber genannten
  Grund (z. B. „Gesundheitliche Auszeit“). Ohne bekannten Grund: Lücke melden, nicht erfinden."""

_HEUTE = re.compile(r"^(heute|aktuell|present)$", re.I)
_MONAT = re.compile(r"^(\d{1,2})[./](\d{4})$")


def _monat_danach(text: str) -> str:
    m = _MONAT.match(str(text or "").strip())
    if not m:
        return ""
    mo, jahr = int(m.group(1)), int(m.group(2))
    mo += 1
    if mo > 12:
        mo, jahr = 1, jahr + 1
    return f"{mo:02d}/{jahr}"


def _monate_wert(text: str) -> int:
    m = _MONAT.match(str(text or "").strip())
    return int(m.group(2)) * 12 + int(m.group(1)) if m else -1


def _zielrolle(rolle: str) -> str:
    r = re.sub(r"\((?:gn|m/w/d|w/m/d|m/f/d|gn\*?)\)", "", rolle or "", flags=re.I)
    return re.sub(r"\s+", " ", r).strip(" ,-–")


def wende_schema_an(c: dict) -> dict:
    """Setzt das verbindliche Schema (siehe oben) auf einen Lebenslauf der
    Cockpit-Form um. Idempotent: vorhandene Einträge bleiben unangetastet.
    Ohne laufende Weiterbildung in „bildung“ passiert nichts."""
    erf, bil = c.setdefault("erfahrung", []), c.get("bildung", [])
    hat_wb = any(str(e.get("rolle", "")).startswith("Weiterbildung zu") for e in erf)
    hat_neu = any(str(e.get("rolle", "")).startswith("Berufliche Neuorientierung") for e in erf)
    wb = next((b for b in bil if _HEUTE.match(str(b.get("ende", "")).strip())
               and re.match(r"^Weiterbildung\b", str(b.get("abschluss", "")), re.I)), None)
    if wb and not hat_wb:
        titel = re.sub(r"^Weiterbildung\s+(zum|zur|zu)?\s*", "", wb["abschluss"], flags=re.I).strip() or wb["abschluss"]
        remote = ", remote" if "remote" in str(wb.get("ort", "")).lower() else ""
        themen = [re.sub(r"[.\s]+$", "", p) for p in wb.get("punkte", [])
                  if not re.match(r"^(Beginn|Vorbereitung|Zertifizierung)", p)][:2]
        erf.append({"rolle": f"Weiterbildung zum {titel}{remote}", "firma": "", "ort": "",
                    "start": wb.get("start", ""), "ende": "heute",
                    "punkte": ([f"Schwerpunkte: {'; '.join(themen)}."] if themen else [])})
        wb["abschluss"] = titel
        wb["punkte"] = [p for p in wb.get("punkte", [])
                        if re.match(r"^(Vorbereitung|Zertifizierung)", p)]
        hat_wb = True
    if hat_wb and not hat_neu:
        regulaer = [e for e in erf if not str(e.get("rolle", "")).startswith(("Weiterbildung zu", "Gesundheitliche"))
                  and not _HEUTE.match(str(e.get("ende", "")).strip())]
        letztes = max((e.get("ende", "") for e in regulaer), key=_monate_wert, default="")
        start = _monat_danach(letztes)
        if start:
            ziel = _zielrolle((c.get("zielstelle") or {}).get("rolle", ""))
            erf.append({"rolle": "Berufliche Neuorientierung, Ziel: Positionierung als "
                                 + (ziel or "Berater im digitalen Vertrieb"),
                        "firma": "", "ort": "", "start": start, "ende": "heute", "punkte": []})
    return c


def _nicht_leer(v) -> bool:
    return bool(v) if not isinstance(v, (dict, list)) else bool(v)


def _lade(pfad: Path, vorlage: dict) -> dict:
    roh = {}
    if pfad.exists():
        try:
            roh = json.loads(pfad.read_text(encoding="utf-8"))
        except ValueError:
            roh = {}
    return normalisiere(roh, vorlage)


def _speichere(pfad: Path, daten: dict):
    tmp = pfad.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(daten, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    os.replace(tmp, pfad)


def lade_profil() -> dict:
    return _lade(PROFIL_PFAD, PROFIL_STANDARD)


def lade_lebenslauf() -> dict:
    cv = _lade(LEBENSLAUF_PFAD, LEBENSLAUF_STANDARD)
    rf = [a for a in cv["design"]["reihenfolge"] if a in ABSCHNITTE]
    rf += [a for a in LEBENSLAUF_STANDARD["design"]["reihenfolge"] if a not in rf]
    cv["design"]["reihenfolge"] = rf
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", cv["design"]["akzent"]):
        cv["design"]["akzent"] = LEBENSLAUF_STANDARD["design"]["akzent"]
    return cv


def speichere_profil(daten: dict) -> dict:
    _speichere(PROFIL_PFAD, normalisiere(daten, PROFIL_STANDARD))
    return {"ok": True, "profil": lade_profil()}


def speichere_lebenslauf(daten: dict) -> dict:
    _speichere(LEBENSLAUF_PFAD, normalisiere(daten, LEBENSLAUF_STANDARD))
    return {"ok": True, "lebenslauf": lade_lebenslauf()}


def cv_api() -> dict:
    return {
        "profil": lade_profil(),
        "lebenslauf": lade_lebenslauf(),
        "pdfs": [{k: v for k, v in q.items() if k != "_echt"}
                 for q in pdf_quellen()],
        "chrome": bool(_chrome()),
        "claude": bool(_claude()),
        "ki": lokale_ki.info(),
    }


# ============================================================
# 2. PDF-IMPORT
# ============================================================

def pdf_quellen() -> list[dict]:
    """PDFs im Projektordner und in bewerbungen/ – zur Auswahl im Import."""
    out = []
    for ordner in (BASIS, BEWERBUNGEN_DIR):
        if not ordner.exists():
            continue
        dateien = [p for p in ordner.iterdir() if p.is_file()
                   and p.suffix.lower() in (".pdf",) + WORD_ENDUNGEN
                   and not p.name.startswith("~$")]
        for p in sorted(dateien, key=lambda x: -x.stat().st_mtime):
            rel = unicodedata.normalize("NFC", str(p.relative_to(BASIS)))
            out.append({"pfad": rel, "name": unicodedata.normalize("NFC", p.name),
                        "_echt": p})
    return out


def _werkzeug(name: str, extra: list[str]) -> str | None:
    return plattform.finde_werkzeug(name, extra)


def _pdftotext() -> str | None:
    return _werkzeug("pdftotext", ["/opt/homebrew/bin/pdftotext",
                                   "/usr/local/bin/pdftotext"])


def _pdftoppm() -> str | None:
    return _werkzeug("pdftoppm", ["/opt/homebrew/bin/pdftoppm",
                                  "/usr/local/bin/pdftoppm"])


def _libreoffice() -> str | None:
    """Sucht LibreOffice (soffice / libreoffice) plattformübergreifend."""
    system = plattform.os_name()
    if system == "macos":
        extra = ["/Applications/LibreOffice.app/Contents/MacOS/soffice"]
    elif system == "windows":
        extra = []
        for env_key in ("ProgramFiles", "ProgramFiles(x86)"):
            wurzel = os.environ.get(env_key, "")
            if wurzel:
                extra.append(str(Path(wurzel) / "LibreOffice" / "program" / "soffice.exe"))
    else:
        extra = ["/usr/bin/soffice", "/usr/bin/libreoffice", "/usr/local/bin/soffice"]
    return (plattform.finde_werkzeug("soffice", extra)
            or plattform.finde_werkzeug("libreoffice", extra))


def _claude() -> str | None:
    return _werkzeug("claude", ["/opt/homebrew/bin/claude",
                                "/usr/local/bin/claude",
                                str(Path.home() / ".claude/local/claude"),
                                str(Path.home() / ".local/bin/claude")])


def _chrome() -> str | None:
    return plattform.finde_chrome()


# Typische Ligatur-/Kodierungsfehler aus PDF-Exporten (Word, Canva …)
_REPARATUR = [
    ("ﬁ", "fi"), ("ﬂ", "fl"), ("ﬀ", "ff"), ("ﬃ", "ffi"), ("ﬄ", "ffl"),
    ("­", ""), ("", "•"), ("•", "•"),
]


# ---- Word -> PDF (überall, wo Uploads PDFs erwarten) ----

WORD_SKRIPT = """on run argv
  tell application "Microsoft Word"
    set dok to open file name (POSIX file (item 1 of argv) as text) with read only
    save as dok file name (POSIX file (item 2 of argv) as text) file format format PDF
    close dok saving no
  end tell
end run"""


def word_endung(roh: bytes) -> str | None:
    """".docx" / ".doc", wenn die Bytes ein Word-Dokument sind, sonst None."""
    if roh.startswith(b"\xd0\xcf\x11\xe0"):
        return ".doc"
    if roh.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(io.BytesIO(roh)) as z:
                if "word/document.xml" in z.namelist():
                    return ".docx"
        except zipfile.BadZipFile:
            pass
    return None


_W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _docx_absatz_html(p_elem) -> str:
    """Extrahiert einen w:p-Absatz als sicher escapetes HTML (erhält w:br)."""
    teile: list[str] = []
    for elem in p_elem.iter():
        if elem.tag == f"{_W_NS}t" and elem.text:
            teile.append(htmlmod.escape(elem.text))
        elif elem.tag == f"{_W_NS}br":
            teile.append("<br>")
        elif elem.tag == f"{_W_NS}tab":
            teile.append(" ")
    return "".join(teile).strip()


def _docx_zu_html(quelle: Path) -> str:
    """Minimaler stdlib-Konverter von .docx (word/document.xml) nach HTML.

    Erhält Absätze (w:p), Zeilenumbrüche (w:br) und einfache Tabellen (w:tbl).
    """
    try:
        with zipfile.ZipFile(quelle) as z:
            xml_bytes = z.read("word/document.xml")
    except (zipfile.BadZipFile, KeyError, OSError) as exc:
        raise RuntimeError(f"{quelle.name} ist keine gültige .docx-Datei") from exc
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise RuntimeError(f"{quelle.name} konnte nicht gelesen werden") from exc
    body = root.find(f"{_W_NS}body")
    if body is None:
        raise RuntimeError(f"{quelle.name} enthält keinen Dokumentkörper")
    bloecke: list[str] = []
    for child in body:
        if child.tag == f"{_W_NS}p":
            inhalt = _docx_absatz_html(child)
            if inhalt:
                bloecke.append(f"<p>{inhalt}</p>")
        elif child.tag == f"{_W_NS}tbl":
            zeilen: list[str] = []
            for tr in child.findall(f"{_W_NS}tr"):
                zellen: list[str] = []
                for tc in tr.findall(f"{_W_NS}tc"):
                    absaetze = [a for p in tc.findall(f"{_W_NS}p")
                                if (a := _docx_absatz_html(p))]
                    zellen.append(f"<td>{'<br>'.join(absaetze)}</td>")
                if zellen:
                    zeilen.append(f"<tr>{''.join(zellen)}</tr>")
            if zeilen:
                bloecke.append(f"<table>{''.join(zeilen)}</table>")
    koerper = "\n".join(bloecke)
    tbl_css = (" table { border-collapse: collapse; width: 100%; margin: 0.6em 0; }"
               " td { border: 1px solid #d0d5dd; padding: 4px 6px; vertical-align: top; }")
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>'
            f"{_DOK_CSS}{tbl_css}</style></head><body>{koerper}</body></html>")


def _libreoffice_zu_pdf(lo: str, quelle: Path, ziel: Path) -> bool:
    """Konvertiert eine Word-Datei per LibreOffice headless nach ziel."""
    with tempfile.TemporaryDirectory() as tmp:
        try:
            r = subprocess.run(
                [lo, "--headless", "--convert-to", "pdf", "--outdir", tmp, str(quelle)],
                capture_output=True, timeout=90,
            )
        except (OSError, subprocess.TimeoutExpired):
            return False
        ausgabe = Path(tmp) / f"{quelle.stem}.pdf"
        if r.returncode == 0 and ausgabe.exists() and ausgabe.stat().st_size > 0:
            shutil.move(str(ausgabe), str(ziel))
            return True
    return False


def word_zu_pdf(quelle: Path, ziel: Path):
    """Konvertiert Word (.docx/.doc) nach PDF.

    macOS: Word (osascript) -> LibreOffice -> textutil+Chrome -> stdlib-.docx+Chrome.
    Windows/Linux: LibreOffice -> stdlib-.docx+Chrome -> klarer Installationshinweis.
    """
    system = plattform.os_name()
    if system == "macos" and Path("/Applications/Microsoft Word.app").exists():
        try:
            subprocess.run(["osascript", "-e", WORD_SKRIPT, str(quelle), str(ziel)],
                           capture_output=True, timeout=90)
        except (OSError, subprocess.TimeoutExpired):
            pass
        if ziel.exists() and ziel.stat().st_size > 500:
            return

    lo = _libreoffice()
    if lo and _libreoffice_zu_pdf(lo, quelle, ziel):
        return

    chrome = _chrome()
    if system == "macos" and chrome and shutil.which("textutil"):
        r = subprocess.run(["textutil", "-convert", "html", "-stdout", str(quelle)],
                           capture_output=True, timeout=60)
        if r.returncode == 0:
            html = r.stdout.decode("utf-8", "replace").replace(
                "</head>",
                '<style>@page { size: A4; margin: 20mm 22mm; } body { '
                'font-family: "Liberation Sans", Arial, Helvetica, sans-serif; '
                'font-size: 10.5pt; }</style></head>',
                1,
            )
            _drucke(chrome, html, ziel)
            return

    ist_docx = quelle.suffix.lower() == ".docx"
    if ist_docx and chrome:
        html = _docx_zu_html(quelle)
        _drucke(chrome, html, ziel)
        return

    lo_hinweis = plattform.hinweis_install("libreoffice")
    if quelle.suffix.lower() == ".doc":
        raise RuntimeError(
            f"Alte .doc-Dateien können ohne LibreOffice nicht umgewandelt werden "
            f"– installieren mit: {lo_hinweis} oder die Datei als .docx/.pdf speichern."
        )
    raise RuntimeError(
        f"Für Word-Dateien wird LibreOffice ({lo_hinweis}) oder "
        f"Google Chrome ({plattform.hinweis_install('chrome')}) gebraucht."
    )


def sicher_in(pfad, *basen) -> Path:
    """Kanonischer Pfad, der innerhalb einer der Basen liegen muss. Bewusst mit
    realpath + normcase + startswith: CodeQL-tauglich und Windows-sicher."""
    return plattform.pfad_in(pfad, *basen)


TEXT_ENDUNGEN = (".md", ".markdown", ".txt")
BILD_SIGNATUREN = {b"\x89PNG": "png", b"\xff\xd8\xff": "jpeg"}


def _md_zu_html(text: str) -> str:
    """Kleiner Markdown-Umwandler (Überschriften, Listen, fett/kursiv, Code)."""
    import html as _html

    def inline(z: str) -> str:
        z = _html.escape(z)
        z = re.sub(r"`([^`]+)`", r"<code>\1</code>", z)
        z = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", z)
        z = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<i>\1</i>", z)
        # Zeichenklassen ohne Überschneidung mit den Trennern halten das
        # Matching linear (sonst ReDoS bei vielen „[“ ohne „]“).
        return re.sub(r"\[([^\[\]]+)\]\(([^()]+)\)", r"\1", z)

    aus, liste, absatz, code = [], None, [], False

    def schliesse():
        nonlocal liste, absatz
        if absatz:
            aus.append("<p>" + " ".join(absatz) + "</p>")
            absatz = []
        if liste:
            aus.append(f"</{liste}>")
            liste = None

    for zeile in text.replace("\r\n", "\n").split("\n"):
        if zeile.strip().startswith("```"):
            schliesse()
            aus.append("</pre>" if code else "<pre>")
            code = not code
            continue
        if code:
            aus.append(_html.escape(zeile))
            continue
        h = re.match(r"(#{1,6})[ \t]", zeile)
        rest = zeile.lstrip()
        li = re.match(r"([-*+]|\d{1,9}[.)])[ \t]", rest)
        if h:
            schliesse()
            aus.append(f"<h{len(h[1])}>{inline(zeile[h.end():].lstrip())}</h{len(h[1])}>")
        elif li:
            art = "ol" if li[1][0].isdigit() else "ul"
            if liste != art:
                schliesse()
                aus.append(f"<{art}>")
                liste = art
            aus.append(f"<li>{inline(rest[li.end():].lstrip())}</li>")
        elif not zeile.strip():
            schliesse()
        elif re.match(r"^\s*([-*_]\s*){3,}$", zeile):
            schliesse()
            aus.append("<hr>")
        else:
            if liste:
                schliesse()
            absatz.append(inline(zeile.strip()))
    schliesse()
    if code:
        aus.append("</pre>")
    return "\n".join(aus)


_DOK_CSS = ('@page { size: A4; margin: 20mm 22mm; } body { font-family: "Liberation Sans", '
            "Arial, Helvetica, sans-serif; font-size: 10.5pt; line-height: 1.45; } "
            'h1,h2,h3 { margin: 1.1em 0 .4em; } pre, code { font-family: Menlo, Consolas, '
            '"DejaVu Sans Mono", monospace; font-size: 9pt; } pre { white-space: pre-wrap; }')


def _text_zu_pdf(text: str, ziel: Path, markdown: bool):
    chrome = _chrome()
    if not chrome:
        raise RuntimeError("Für Text-/Markdown-Dateien wird Google Chrome gebraucht")
    import html as _html
    koerper = _md_zu_html(text) if markdown else "<pre>" + _html.escape(text) + "</pre>"
    _drucke(chrome, f'<!doctype html><html><head><meta charset="utf-8"><style>'
                    f"{_DOK_CSS}</style></head><body>{koerper}</body></html>", ziel)


def _bild_zu_pdf_bytes(roh: bytes, mime: str, ziel: Path):
    chrome = _chrome()
    if not chrome:
        raise RuntimeError("Für Bilder wird Google Chrome gebraucht")
    b64 = base64.b64encode(roh).decode()
    _drucke(chrome, '<!doctype html><html><head><meta charset="utf-8"><style>'
                    "@page { size: A4; margin: 0; } html, body { margin: 0; }"
                    ".s { width: 210mm; height: 296mm; display: flex; align-items: center;"
                    " justify-content: center; padding: 8mm; box-sizing: border-box; }"
                    "img { max-width: 100%; max-height: 100%; object-fit: contain; }"
                    f'</style></head><body><div class="s"><img src="data:image/{mime};'
                    f'base64,{b64}"></div></body></html>', ziel)


def als_pdf_bytes(roh: bytes, name: str = "Dokument") -> bytes:
    """PDF bleibt PDF; Word (docx/doc), Markdown/Text (md/txt) und Bilder
    (png/jpg) werden zu PDF umgewandelt."""
    if roh.startswith(b"%PDF"):
        return roh
    endung = word_endung(roh)
    mime = next((m for sig, m in BILD_SIGNATUREN.items() if roh.startswith(sig)), None)
    text_endung = name.lower().endswith(TEXT_ENDUNGEN)
    if not (endung or mime or text_endung):
        raise ValueError(f"{name}: bitte PDF, Word (docx/doc), Markdown (md), PNG oder JPG wählen")
    with tempfile.TemporaryDirectory() as tmp:
        ziel = Path(tmp) / "ziel.pdf"
        if endung:
            quelle = Path(tmp) / f"quelle{endung}"
            quelle.write_bytes(roh)
            word_zu_pdf(quelle, ziel)
        elif mime:
            _bild_zu_pdf_bytes(roh, mime, ziel)
        else:
            try:
                text = roh.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = roh.decode("latin-1")
            if "\x00" in text:
                raise ValueError(f"{name}: keine gültige Textdatei")
            _text_zu_pdf(text, ziel, not name.lower().endswith(".txt"))
        if not ziel.exists():
            raise RuntimeError(f"{name} konnte nicht in PDF umgewandelt werden")
        return ziel.read_bytes()


# Obergrenze gegen endlose Scans – ein Lebenslauf oder Zeugnis bleibt weit darunter.
MAX_OCR_SEITEN = 30


def _ocr_engine() -> tuple[str, str] | None:
    """Liefert ('vision', swift_pfad), ('tesseract', tesseract_pfad) oder None."""
    if plattform.os_name() == "macos":
        swift = shutil.which("swift")
        if Path(__file__).with_name("ocr.swift").exists() and swift:
            return ("vision", swift)
    system = plattform.os_name()
    if system == "macos":
        extra = ["/opt/homebrew/bin/tesseract", "/usr/local/bin/tesseract"]
    elif system == "windows":
        extra = [r"C:\Program Files\Tesseract-OCR\tesseract.exe"]
    else:
        extra = ["/usr/bin/tesseract", "/usr/local/bin/tesseract"]
    tess = plattform.finde_werkzeug("tesseract", extra)
    if tess:
        return ("tesseract", tess)
    return None


def _ocr_werkzeuge() -> list[str]:
    """Fehlende Werkzeuge für die lokale Texterkennung, plattformbezogen benannt."""
    fehlt = []
    if not _ocr_engine():
        hinweis = plattform.hinweis_install("tesseract")
        if plattform.os_name() == "macos":
            fehlt.append(f"tesseract ({hinweis}) oder Xcode Command Line Tools (swift)")
        else:
            fehlt.append(f"tesseract ({hinweis})")
    if not _pdftoppm():
        fehlt.append(f"pdftoppm ({plattform.hinweis_install('poppler')})")
    return fehlt


def _ocr_pdf(pdf: Path) -> str:
    """Texterkennung für Scans/Bilder-PDFs (Vision auf macOS, sonst Tesseract,
    alle Seiten bis zur Obergrenze MAX_OCR_SEITEN)."""
    if _ocr_werkzeuge():
        return ""
    tool = _pdftoppm()
    if not tool:
        return ""
    teile = []
    with tempfile.TemporaryDirectory() as tmp:
        # -l ist nur die Obergrenze: pdftoppm endet ohnehin am Dokumentende.
        # So hängt die Seitengrenze nicht an _seiten(), das Seiten in
        # komprimierten Objekt-Streams nicht zählt und Scans sonst auf
        # die erste Seite kürzt.
        subprocess.run([tool, "-png", "-r", "200", "-l", str(MAX_OCR_SEITEN),
                        str(pdf), f"{tmp}/s"],
                       capture_output=True, timeout=300)
        for bild in sorted(Path(tmp).glob("s*.png")):
            try:
                teile.append(_ocr_bild(bild))
            except RuntimeError:
                pass
    return "\n\n".join(teile)


def pdf_text(pdf: Path) -> str:
    tool = _pdftotext()
    if not tool:
        raise RuntimeError(
            f"pdftotext fehlt – installieren mit: {plattform.hinweis_install('poppler')}"
        )
    r = subprocess.run([tool, "-layout", "-enc", "UTF-8", str(pdf), "-"],
                       capture_output=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError("PDF konnte nicht gelesen werden: "
                           + r.stderr.decode("utf-8", "replace").strip()[:300])
    text = r.stdout.decode("utf-8", "replace")
    for alt, neu in _REPARATUR:
        text = text.replace(alt, neu)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text) < 40:
        text = re.sub(r"\n{3,}", "\n\n", _ocr_pdf(pdf)).strip()   # Scan/Bild -> OCR
    if len(text) < 40:
        fehlt = _ocr_werkzeuge()
        if fehlt:
            raise RuntimeError("Im PDF ist kaum Text und die Texterkennung "
                               "fehlt – bitte installieren: " + ", ".join(fehlt))
        raise RuntimeError("Im PDF/Bild konnte kaum Text erkannt werden. "
                           "Bitte ein PDF mit echtem Text oder ein schärferes Bild nehmen.")
    return text[:60000]


IMPORT_PROMPT = """Du bekommst den Rohtext eines oder mehrerer Lebenslauf-PDFs
(per pdftotext extrahiert, Layout teils zerschossen). Strukturiere ihn als JSON.

Regeln:
- Erfinde NICHTS. Nur übernehmen, was im Text steht. Fehlendes = "" bzw. [].
- Repariere offensichtliche Extraktionsfehler: kaputte Ligaturen/Umlaute
  (z. B. "KommunikaQonsstärke" -> "Kommunikationsstärke", "Mu^ersprache" ->
  "Muttersprache", "Microso`" -> "Microsoft"), getrennte Wörter, Silbentrennung.
- Die Zeile direkt unter dem Namen ist die berufliche Überschrift: in
  profil.persoenlich.titel UND lebenslauf.headline eintragen. Der
  Profil-/Summary-Text gehört in lebenslauf.zusammenfassung UND profil.kurzprofil.
- Datumsformat MM/JJJJ oder JJJJ; laufende Stationen: ende = "heute".
- Aufzählungspunkte als einzelne Strings in "punkte", ohne Bullet-Zeichen.
- Ausbildung/Studium/Schule/Weiterbildung -> "bildung" (eine IHK-Ausbildung
  darf zusätzlich als Berufserfahrung stehen, wenn sie dort aufgeführt ist).
- "Weitere Stationen" mit mehreren Jobs: wenn möglich in Einzel-Einträge
  aufteilen, sonst als ein Eintrag mit Punkten.
- Skills in sinnvolle Gruppen (z. B. "Vertrieb & Digital", "Tools",
  "Stärken"). Sprachen NICHT in skills, sondern in profil.sprachen.
- Kommen mehrere Dokumente vor (z. B. CV + LinkedIn-Export), führe sie
  zusammen und entferne Dubletten; bei Widersprüchen gilt der Lebenslauf.
- Antworte AUSSCHLIESSLICH mit einem JSON-Objekt, ohne Markdown, ohne Text davor/danach.

Schema:
{SCHEMA}

----- PDF-TEXT -----
{TEXT}
"""


IMPORT_PROMPT_LOKAL = """Du bekommst den Rohtext eines oder mehrerer Lebenslauf-Dokumente
(per pdftotext oder macOS-Texterkennung extrahiert, Layout teils zerschossen).
Strukturiere ihn als JSON-Objekt mit den Schlüsseln "profil" und "lebenslauf".

Regeln:
- Erfinde NICHTS. Nur übernehmen, was im Text steht. Fehlendes = "" bzw. [].
- Repariere offensichtliche Extraktionsfehler bei Umlauten, Ligaturen und
  getrennten Wörtern, aber ändere keine Inhalte.
- Datumsformat MM/JJJJ oder JJJJ; laufende Stationen: ende = "heute".
- Berufliche Stationen -> "erfahrung" (rolle, firma, ort, start, ende, punkte).
- Ausbildung/Studium/Weiterbildung -> "bildung" (abschluss, institution, ort,
  start, ende, punkte).
- Skills in sinnvolle Gruppen mit "eintraege"; Sprachen in "profil.sprachen".
- Kontaktdaten -> "profil.kontakt", persönliche Daten -> "profil.persoenlich".
- Antworte AUSSCHLIESSLICH mit dem JSON-Objekt, ohne Markdown, ohne Text davor
  oder danach.

----- DOKUMENT-TEXT -----
{TEXT}
"""


def _schema_beispiel() -> str:
    profil = _kopie(PROFIL_STANDARD)
    cv = {k: v for k, v in _kopie(LEBENSLAUF_STANDARD).items()
          if k not in ("design", "zielstelle")}
    return json.dumps({"profil": profil, "lebenslauf": cv},
                      ensure_ascii=False, indent=1)


def schema_aus_vorlage(vorlage):
    """JSON-Schema aus einer Standardvorlage ableiten (für Ollama `format`)."""
    if isinstance(vorlage, dict):
        return {"type": "object",
                "properties": {k: schema_aus_vorlage(v)
                               for k, v in vorlage.items()},
                "required": list(vorlage)}
    if isinstance(vorlage, list):
        return {"type": "array",
                "items": schema_aus_vorlage(vorlage[0]) if vorlage
                else {"type": "string"}}
    if isinstance(vorlage, bool):
        return {"type": "boolean"}
    if isinstance(vorlage, (int, float)):
        return {"type": "number"}
    return {"type": "string"}


def _import_schema() -> dict:
    cv = {k: v for k, v in LEBENSLAUF_STANDARD.items()
          if k not in ("design", "zielstelle")}
    return {"type": "object",
            "properties": {"profil": schema_aus_vorlage(PROFIL_STANDARD),
                           "lebenslauf": schema_aus_vorlage(cv)},
            "required": ["profil", "lebenslauf"]}


def _kopie(x):
    return json.loads(json.dumps(x))


def _json_aus_antwort(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    start, ende = text.find("{"), text.rfind("}")
    if start < 0 or ende <= start:
        raise RuntimeError("Claude hat kein JSON geliefert")
    return json.loads(text[start:ende + 1])


def strukturiere_mit_claude(text: str) -> dict:
    claude = _claude()
    if not claude:
        raise RuntimeError("Claude Code (claude) wurde nicht gefunden")
    prompt = (IMPORT_PROMPT.replace("{SCHEMA}", _schema_beispiel())
              .replace("{TEXT}", text))
    env = plattform.erweitere_env()
    with tempfile.TemporaryDirectory() as tmp:   # kein Projekt-Kontext laden
        r = subprocess.run(
            [claude, "-p", "--output-format", "json", "--model", "sonnet"],
            input=prompt.encode("utf-8"), capture_output=True, timeout=300,
            cwd=tmp, env=env)
    roh = r.stdout.decode("utf-8", "replace")
    if r.returncode != 0:
        fehler = (r.stderr.decode("utf-8", "replace") or roh).strip()[:400]
        raise RuntimeError(f"Claude-Aufruf fehlgeschlagen: {fehler}")
    try:
        antwort = json.loads(roh).get("result", "")
    except ValueError:
        antwort = roh
    daten = _json_aus_antwort(antwort)
    return {
        "profil": normalisiere(daten.get("profil"), PROFIL_STANDARD),
        "lebenslauf": normalisiere(daten.get("lebenslauf"), LEBENSLAUF_STANDARD),
    }


def _hat_inhalt(wert) -> bool:
    if isinstance(wert, dict):
        return any(_hat_inhalt(v) for v in wert.values())
    if isinstance(wert, list):
        return any(_hat_inhalt(v) for v in wert)
    return bool(str(wert or "").strip())


def _pruefe_import(daten: dict) -> tuple[dict, dict]:
    """Prüft die Modellantwort und bringt sie in die Cockpit-Form."""
    if (not isinstance(daten, dict) or not isinstance(daten.get("profil"), dict)
            or not isinstance(daten.get("lebenslauf"), dict)):
        raise RuntimeError("Das Modell hat keine gültige JSON-Antwort geliefert "
                           "– bitte erneut versuchen.")
    profil = normalisiere(daten["profil"], PROFIL_STANDARD)
    lebenslauf = normalisiere(daten["lebenslauf"], LEBENSLAUF_STANDARD)
    if not (_hat_inhalt(daten["profil"]) or _hat_inhalt(daten["lebenslauf"])):
        raise RuntimeError("Das Modell hat keine verwertbaren Angaben erkannt – "
                           "bitte manuell prüfen oder erneut versuchen.")
    return profil, lebenslauf


MAX_LOKAL_ZEICHEN = 20000


def strukturiere_mit_lokal(text: str) -> dict:
    """Strukturiert den Dokumenttext mit dem lokalen Modell.

    Das lokale Modell hat ein festes Textbudget. Zu lange Unterlagen werden
    bewusst abgelehnt statt still gekürzt – sonst fehlen ganze Dokumente oder
    spätere Abschnitte, obwohl sie als Quelle aufgeführt werden.
    """
    if len(text) > MAX_LOKAL_ZEICHEN:
        raise RuntimeError(
            f"Die Unterlagen sind zusammen zu lang für das lokale Modell "
            f"({len(text)} Zeichen, höchstens {MAX_LOKAL_ZEICHEN}). Bitte die "
            f"Dateien einzeln importieren oder unter Einstellungen → KI den "
            f"Claude-Modus wählen.")
    antwort = lokale_ki.chat_json(
        IMPORT_PROMPT_LOKAL.replace("{TEXT}", text), _import_schema())
    profil, lebenslauf = _pruefe_import(antwort)
    return {"profil": profil, "lebenslauf": lebenslauf}


# ---- Unsichere Angaben: im Quelltext nicht belegbare Werte markieren ----

_IMPORT_FELDER = ("rolle", "firma", "ort", "start", "ende", "abschluss",
                  "institution", "name", "aussteller", "datum")


def _vergleichstext(text: str) -> str:
    """Kleinschreibung ohne Satzzeichen/Leerraum – für den Belegvergleich."""
    return re.sub(r"[^0-9a-zäöüß]+", "", str(text or "").lower())


def _schreibweisen(text: str) -> set[str]:
    """Umlaut-Varianten: „Müller“, „Mueller“ und „Muller“ sollen sich finden."""
    basis = _vergleichstext(text)
    ausgeschrieben = basis
    for alt, neu in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        ausgeschrieben = ausgeschrieben.replace(alt, neu)
    zusammengezogen = basis
    for alt, neu in (("ae", "a"), ("oe", "o"), ("ue", "u"), ("ss", "s")):
        zusammengezogen = zusammengezogen.replace(alt, neu)
    return {v for v in (basis, ausgeschrieben, zusammengezogen) if v}


def _belegt(wert: str, texte: set[str], jahr_genuegt: bool) -> bool:
    if jahr_genuegt:
        jahr = re.search(r"(?:19|20)\d{2}", wert)
        if jahr and any(jahr.group(0) in t for t in texte):
            return True
    return any(v in t for v in _schreibweisen(wert) if len(v) >= 3
               for t in texte)


def _pfade(daten, prefix=""):
    if isinstance(daten, dict):
        for k, v in daten.items():
            yield from _pfade(v, f"{prefix}.{k}" if prefix else k)
    elif isinstance(daten, list):
        for i, v in enumerate(daten):
            yield from _pfade(v, f"{prefix}.{i}")
    elif isinstance(daten, str) and daten.strip():
        yield prefix, daten.strip()


def unsichere_angaben(daten, text: str, pfade=None,
                      felder: tuple = ()) -> list[dict]:
    """Werte, die sich im Quelltext nicht belegen lassen – als Hinweise vor
    der Übernahme. `pfade` filtert Feldpfade, `felder` die letzte Stufe."""
    texte = _schreibweisen(text)
    out = []
    for pfad, wert in _pfade(daten):
        if len(wert) < 3:
            continue
        if pfade is not None and not pfade(pfad):
            continue
        feld = pfad.split(".")[-1]
        if felder and feld not in felder:
            continue
        if not _belegt(wert, texte, feld in ("start", "ende", "datum")):
            out.append({"pfad": pfad, "wert": wert[:160]})
    return out


def _belegpflichtig_import(pfad: str) -> bool:
    """Nur Angaben, die wörtlich aus dem Dokument stammen sollten – keine
    freien Zusammenfassungen oder Skill-Gruppen."""
    teile = pfad.split(".")
    if teile[0] == "profil" and len(teile) > 2:
        return teile[1] in ("persoenlich", "kontakt")
    if teile[0] == "lebenslauf" and len(teile) > 3:
        return (teile[1] in ("erfahrung", "bildung", "zertifikate")
                and teile[3] in _IMPORT_FELDER)
    return False


def importiere_pdfs(daten: dict) -> dict:
    """daten = {"dateien": [{"name", "b64"}], "pfade": ["CV.pdf", …]}"""
    texte = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, d in enumerate((daten.get("dateien") or [])[:5]):
            try:
                roh = base64.b64decode(d.get("b64") or "", validate=True)
            except ValueError:
                raise ValueError(f"{d.get('name')}: Datei beschädigt")
            if len(roh) > MAX_PDF_BYTES:
                raise ValueError(f"{d.get('name')}: größer als 15 MB")
            p = Path(tmp) / f"upload_{i}.pdf"
            p.write_bytes(als_pdf_bytes(roh, d.get("name") or "Datei"))
            texte.append((d.get("name") or p.name, pdf_text(p)))
        erlaubt = {q["pfad"]: q["_echt"] for q in pdf_quellen()}
        for rel in (daten.get("pfade") or [])[:5]:
            rel = unicodedata.normalize("NFC", str(rel))
            if rel not in erlaubt:
                raise ValueError(f"{rel}: nicht erlaubt")
            quelle = erlaubt[rel]
            if quelle.suffix.lower() in WORD_ENDUNGEN:
                p = Path(tmp) / f"projekt_{len(texte)}.pdf"
                word_zu_pdf(quelle, p)
                quelle = p
            texte.append((Path(rel).name, pdf_text(quelle)))
    if not texte:
        raise ValueError("Keine PDF ausgewählt")
    gesamt = "\n\n".join(f"===== DOKUMENT: {n} =====\n{t}" for n, t in texte)
    modus = lokale_ki.ki_modus()
    if modus == "aus":
        raise RuntimeError("Der KI-Modus ist aus – bitte unter Einstellungen → KI "
                           "einen Modus wählen oder die Daten manuell pflegen.")
    if modus == "lokal":
        ergebnis = strukturiere_mit_lokal(gesamt)
    else:
        ergebnis = strukturiere_mit_claude(gesamt)
    ergebnis["quellen"] = [n for n, _ in texte]
    ergebnis["pruefung"] = unsichere_angaben(
        {"profil": ergebnis["profil"], "lebenslauf": ergebnis["lebenslauf"]},
        gesamt, pfade=_belegpflichtig_import)
    return ergebnis


# ============================================================
# 3. PDF-EXPORT
# ============================================================

def _dateiname(text: str) -> str:
    t = re.sub(r"[^\w\- ]+", "", text, flags=re.UNICODE).strip()
    return re.sub(r"\s+", "_", t)[:60] or "Lebenslauf"


def exportiere_pdf(daten: dict) -> dict:
    """Druckt das von der UI erzeugte CV-HTML mit Chrome headless als PDF."""
    html = daten.get("html") or ""
    if "<html" not in html[:300].lower() or len(html) > 2_000_000:
        raise ValueError("Ungültiges Lebenslauf-HTML")
    chrome = _chrome()
    if not chrome:
        raise RuntimeError("Kein Chrome gefunden – nutze „Drucken → Als PDF sichern“")
    BEWERBUNGEN_DIR.mkdir(exist_ok=True)
    zusatz = _dateiname(daten.get("zusatz") or "")
    name = f"{_dateiname(daten.get('name') or '')}_Lebenslauf"   # Vorname_Nachname_Lebenslauf
    if zusatz:
        name += f"_{zusatz}"
    ziel = sicher_in(os.path.join(BEWERBUNGEN_DIR, f"{name}.pdf"), BEWERBUNGEN_DIR)
    seiten, zoom = _drucke_cv(chrome, html, ziel, bool(daten.get("eine_seite")))
    return {"ok": True, "pfad": str(ziel.relative_to(BASIS)), "seiten": seiten,
            "zoom": zoom, "datum": date.today().isoformat()}


ZOOM_STUFEN = (1.0, 0.92, 0.85, 0.78, 0.72)


_RAND_OBEN = re.compile(r"(@page \{ size: A4; margin: )\d+(?:\.\d+)?mm")


def _drucke_cv(chrome: str, html: str, ziel: Path, eine_seite: bool,
               zoom_erlaubt: bool = True) -> tuple[int, float]:
    """Druckt Lebenslauf/Brief. Der obere Rand liegt zwischen 25 und 20 mm: erst
    mit 25 mm, nur wenn dadurch eine Seite mehr nötig wird, mit 20 mm. Bei
    „Auf eine Seite“ wird danach stufenweise verkleinert. Gibt (Seiten, Zoom)."""
    def druck(oben: int, zoom: float) -> int:
        h = _RAND_OBEN.sub(rf"\g<1>{oben}mm", html, count=1)
        h = re.sub(r"zoom: [0-9.]+;", f"zoom: {zoom};", h, count=1)
        _drucke(chrome, h, ziel)
        return _seiten(ziel)

    oben, zoom = 25, 1.0
    seiten = druck(25, 1.0)
    if seiten > 1:
        knapp = druck(20, 1.0)
        if knapp < seiten or (eine_seite and zoom_erlaubt):
            oben, seiten = 20, knapp
        else:
            druck(25, 1.0)   # 20 mm bringt nichts: Datei wieder mit 25 mm
    if eine_seite and zoom_erlaubt:
        for stufe in ZOOM_STUFEN[1:]:
            if seiten <= 1:
                break
            zoom, seiten = stufe, druck(oben, stufe)
    return seiten, zoom


def vorschau_pdf(daten: dict) -> dict:
    """Echte PDF-Vorschau (Seitenumbrüche, Ränder) – nichts wird gespeichert."""
    html = daten.get("html") or ""
    if "<html" not in html[:300].lower() or len(html) > 2_000_000:
        raise ValueError("Ungültiges Lebenslauf-HTML")
    chrome = _chrome()
    if not chrome:
        raise RuntimeError("Kein Chrome gefunden")
    with tempfile.TemporaryDirectory() as tmp:
        ziel = Path(tmp) / "vorschau.pdf"
        seiten, zoom = _drucke_cv(chrome, html, ziel, bool(daten.get("eine_seite")),
                                  daten.get("zoom", True))
        return {"ok": True, "pdf": base64.b64encode(ziel.read_bytes()).decode(),
                "seiten": seiten, "zoom": zoom}


def _zoom_aus(html: str) -> float:
    m = re.search(r"zoom: ([0-9.]+);", html)
    return float(m.group(1)) if m else 1.0


def _seiten(pdf: Path) -> int:
    # Interne Renderings landen teils in temporären Ordnern (Vorschau, Mappe).
    pdf = sicher_in(pdf, BASIS, tempfile.gettempdir())
    if not pdf.is_file():
        raise ValueError("PDF nicht gefunden")
    return max(1, len(re.findall(rb"/Type\s*/Page[^s]", pdf.read_bytes())))


def _ist_chrome_sandbox_fehler(stderr: bytes) -> bool:
    return any(m in stderr for m in (b"Crashpad", b"Operation not permitted", b"usable sandbox"))


def _drucke(chrome: str, html: str, ziel: Path):
    ziel = Path(ziel)
    # Nur PDF-Namen ohne Steuer-/Sonderzeichen an Chrome weiterreichen.
    if ziel.suffix.lower() != ".pdf" or not re.fullmatch(r"[\w.\- ()]+", ziel.name):
        raise ValueError("Ungültiger Zielpfad")
    ziel = sicher_in(ziel, BASIS, tempfile.gettempdir())
    with tempfile.TemporaryDirectory() as tmp:
        quelle = Path(tmp) / "cv.html"
        quelle.write_text(html, encoding="utf-8")
        # Chrome bekommt nur den festen Temp-Pfad, nie den Namen aus der Anfrage.
        ausgabe = Path(tmp) / "ausgabe.pdf"
        ziel.unlink(missing_ok=True)
        cmd = [chrome, "--headless=new", "--disable-gpu", "--no-first-run",
               "--no-default-browser-check", f"--user-data-dir={tmp}/profil",
               "--no-pdf-header-footer", f"--print-to-pdf={ausgabe}",
               quelle.as_uri()]
        r = subprocess.run(cmd, capture_output=True, timeout=90)
        # In verschachtelten Sandbox-Umgebungen scheitert Chromes eigene Prozess-Sandbox/Crashpad;
        # nur in diesem Fall einmalig ohne interne Chrome-Sandbox wiederholen.
        if r.returncode != 0 and _ist_chrome_sandbox_fehler(r.stderr):
            r = subprocess.run([cmd[0], "--no-sandbox", *cmd[1:]],
                               capture_output=True, timeout=90)
        if r.returncode == 0 and ausgabe.exists():
            shutil.move(ausgabe, ziel)
    if r.returncode != 0 or not ziel.exists():
        raise RuntimeError("PDF-Export fehlgeschlagen: "
                           + r.stderr.decode("utf-8", "replace").strip()[-300:])


# ============================================================
# 4. UNTERLAGEN: ZERTIFIKAT-DATEIEN
# ============================================================

def _sicherer_name(name: str, endung: str, ordner: Path = ZERT_DIR) -> str:
    stamm = _dateiname(Path(name).stem) or "Dokument"
    ziel = sicher_in(os.path.join(ordner, f"{stamm}{endung}"), ordner)
    n = 2
    while ziel.exists():
        ziel = sicher_in(os.path.join(ordner, f"{stamm}_{n}{endung}"), ordner)
        n += 1
    return ziel.name


def _vorschau(datei: Path) -> str:
    """Miniatur (PNG, max. 480 px) – PDF: erste Seite via pdftoppm."""
    VORSCHAU_DIR.mkdir(parents=True, exist_ok=True)
    ziel = VORSCHAU_DIR / f"{datei.stem}.png"
    if datei.suffix == ".pdf":
        tool = _werkzeug("pdftoppm", ["/opt/homebrew/bin/pdftoppm",
                                      "/usr/local/bin/pdftoppm"])
        if not tool:
            return ""
        subprocess.run([tool, "-png", "-f", "1", "-l", "1", "-scale-to", "480",
                        "-singlefile", str(datei), str(ziel.with_suffix(""))],
                       capture_output=True, timeout=60)
    else:
        if plattform.os_name() == "macos" and shutil.which("sips"):
            r = subprocess.run(["sips", "-Z", "480", "-s", "format", "png",
                                str(datei), "--out", str(ziel)],
                               capture_output=True, timeout=60)
            if r.returncode != 0:
                shutil.copyfile(datei, ziel)
        else:
            shutil.copyfile(datei, ziel)
    return str(ziel.relative_to(BASIS)) if ziel.exists() else ""


def lade_hoch(daten: dict) -> dict:
    """daten = {"name": "...", "b64": "..."} -> speichert unter
    unterlagen/zertifikate/ und erzeugt eine Miniatur."""
    try:
        roh = base64.b64decode(daten.get("b64") or "", validate=True)
    except ValueError:
        raise ValueError("Datei beschädigt")
    if len(roh) > MAX_PDF_BYTES:
        raise ValueError("Datei größer als 15 MB")
    if word_endung(roh) or (daten.get("name") or "").lower().endswith(TEXT_ENDUNGEN):
        roh = als_pdf_bytes(roh, daten.get("name") or "Datei")   # Word/Markdown -> PDF
    endung = next((e for sig, e in UPLOAD_TYPEN.items() if roh.startswith(sig)), None)
    if not endung:
        raise ValueError("Nur PDF, Word (docx/doc), Markdown (md), PNG oder JPG erlaubt")
    ordner = UPLOAD_ORDNER.get(daten.get("ordner") or "zertifikate", ZERT_DIR)
    ordner.mkdir(parents=True, exist_ok=True)
    ziel = ordner / _sicherer_name(daten.get("name") or "", endung, ordner)
    ziel.write_bytes(roh)
    return {"ok": True, "datei": str(ziel.relative_to(BASIS)),
            "vorschau": _vorschau(ziel)}


def _in_unterlagen(rel: str) -> Path:
    p = (BASIS / unicodedata.normalize("NFC", rel or "")).resolve()
    if UNTERLAGEN_DIR.resolve() not in p.parents or not p.is_file():
        raise ValueError("Datei nicht gefunden")
    return p


def loesche_datei(daten: dict) -> dict:
    for rel in (daten.get("datei"), daten.get("vorschau")):
        if rel:
            try:
                _in_unterlagen(rel).unlink()
            except ValueError:
                pass
    return {"ok": True}


def datei_lesen(rel: str) -> tuple[bytes, str]:
    p = _in_unterlagen(rel)
    typ = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
           ".pdf": "application/pdf"}.get(p.suffix.lower())
    if not typ:
        raise ValueError("Dateityp nicht erlaubt")
    return p.read_bytes(), typ


ZERT_PROMPT = """Lies die Zertifikatsdatei {DATEI} (Bild oder PDF) mit dem Read-Tool.
Extrahiere NUR, was dort steht – nichts erfinden, Unbekanntes = "" bzw. [].
"skills": 3–8 konkrete Fähigkeiten, die das Zertifikat belegt (aus Titel/Inhalt
ableitbar, kurz, deutsch). Datum als MM/JJJJ.
Antworte AUSSCHLIESSLICH mit JSON:
{"name": "", "aussteller": "", "datum": "", "nummer": "", "url": "", "skills": []}
{TEXT}"""

ZERT_PROMPT_LOKAL = """Du bekommst den Text einer Zertifikatsdatei. Extrahiere NUR,
was dort steht – nichts erfinden, Unbekanntes = "" bzw. [].
"skills": 3–8 konkrete Fähigkeiten, die das Zertifikat belegt (aus Titel/Inhalt
ableitbar, kurz, deutsch). Datum als MM/JJJJ.

----- ZERTIFIKAT-TEXT ({DATEI}) -----
{TEXT}
"""

ZERT_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "aussteller": {"type": "string"},
        "datum": {"type": "string"},
        "nummer": {"type": "string"},
        "url": {"type": "string"},
        "skills": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["name", "aussteller", "datum", "nummer", "url", "skills"],
}


def claude_datei(datei: Path, prompt: str) -> dict:
    """Lässt Claude eine Datei (Bild/PDF) per Read-Tool lesen; JSON-Antwort."""
    claude = _claude()
    if not claude:
        raise RuntimeError("Claude Code (claude) wurde nicht gefunden")
    text = ""
    if datei.suffix == ".pdf":
        try:
            text = "Extrahierter Text (falls hilfreich):\n" + pdf_text(datei)[:12000]
        except RuntimeError:
            text = ""
    prompt = prompt.replace("{DATEI}", str(datei)).replace("{TEXT}", text)
    env = plattform.erweitere_env()
    r = subprocess.run(
        [claude, "-p", "--output-format", "json", "--model", "sonnet",
         "--allowedTools", "Read"],
        input=prompt.encode("utf-8"), capture_output=True, timeout=240,
        cwd=str(datei.parent), env=env)
    roh = r.stdout.decode("utf-8", "replace")
    if r.returncode != 0:
        raise RuntimeError("Claude-Aufruf fehlgeschlagen: "
                           + (r.stderr.decode("utf-8", "replace") or roh)[:300])
    try:
        antwort = json.loads(roh).get("result", "")
    except ValueError:
        antwort = roh
    return _json_aus_antwort(antwort)


def zertifikat_auslesen(daten: dict) -> dict:
    datei = _in_unterlagen(daten.get("datei") or "")
    muster = {k: v for k, v in LEBENSLAUF_STANDARD["zertifikate"][0].items()
              if k not in ("datei", "vorschau")}
    modus = lokale_ki.ki_modus()
    if modus == "aus":
        raise RuntimeError("Der KI-Modus ist aus – bitte die Felder manuell "
                           "ausfüllen oder unter Einstellungen → KI einen "
                           "Modus wählen.")
    if modus == "lokal":
        roh = lokal_datei(datei, ZERT_PROMPT_LOKAL, ZERT_SCHEMA)
    else:
        roh = claude_datei(datei, ZERT_PROMPT)
    return {"ok": True, "zertifikat": normalisiere(roh, muster)}


def _ocr_bild(bild: Path) -> str:
    """Texterkennung für einzelne Bilder (macOS Vision oder Tesseract)."""
    engine = _ocr_engine()
    if not engine:
        hinweis = plattform.hinweis_install("tesseract")
        if plattform.os_name() == "macos":
            raise RuntimeError(
                f"Texterkennung für Bilder fehlt – installieren mit: {hinweis} "
                f"(oder Xcode Command Line Tools für macOS Vision)."
            )
        raise RuntimeError(
            f"Texterkennung für Bilder fehlt – installieren mit: {hinweis}"
        )
    art, pfad = engine
    if art == "vision":
        skript = Path(__file__).with_name("ocr.swift")
        r = subprocess.run([pfad, str(skript), str(bild)],
                           capture_output=True, timeout=180)
    else:
        r = subprocess.run([pfad, str(bild), "stdout", "-l", "deu+eng"],
                           capture_output=True, timeout=180)
        if r.returncode != 0:
            r = subprocess.run([pfad, str(bild), "stdout", "-l", "eng"],
                               capture_output=True, timeout=180)
    if r.returncode != 0:
        raise RuntimeError("Das Bild konnte nicht gelesen werden: "
                           + r.stderr.decode("utf-8", "replace").strip()[:200])
    return r.stdout.decode("utf-8", "replace")


def dokument_text(datei: Path) -> str:
    """Text aus PDF (mit OCR für Scans) oder Bild – lokal auf dem Mac."""
    if datei.suffix.lower() == ".pdf":
        return pdf_text(datei)
    text = _ocr_bild(datei)
    if len(text.strip()) < 10:
        raise RuntimeError("Im Bild wurde kaum Text erkannt – bitte ein "
                           "schärferes Bild oder ein PDF mit Text nehmen.")
    return text


def zertifikat_text(datei: Path) -> str:
    return dokument_text(datei)


def _pruefe_zertifikat(daten: dict):
    if not isinstance(daten, dict):
        raise RuntimeError("Das Modell hat keine gültige JSON-Antwort "
                           "geliefert – bitte erneut versuchen.")
    for k in ("name", "aussteller", "datum", "nummer", "url"):
        if not isinstance(daten.get(k, ""), str):
            raise RuntimeError("Das Modell hat eine ungültige Antwort "
                               "geliefert – bitte erneut versuchen.")
    if not isinstance(daten.get("skills", []), list):
        raise RuntimeError("Das Modell hat eine ungültige Antwort geliefert "
                           "– bitte erneut versuchen.")
    if not (str(daten.get("name", "")).strip()
            or str(daten.get("aussteller", "")).strip()):
        raise RuntimeError("Das Modell hat keine verwertbaren Angaben erkannt "
                           "– bitte manuell prüfen oder erneut versuchen.")


def lokal_datei(datei: Path, prompt: str, schema: dict) -> dict:
    """Liest die Datei lokal aus und lässt das lokale Modell sie strukturieren."""
    text = zertifikat_text(datei)
    antwort = lokale_ki.chat_json(
        prompt.replace("{DATEI}", datei.name).replace("{TEXT}", text[:12000]),
        schema)
    _pruefe_zertifikat(antwort)
    return antwort


# ============================================================
# 5. KONTEXT FÜR CLAUDE-WORKFLOWS
# ============================================================

def workflow_hinweis() -> str:
    """Hängt an Bewerbungs-/Interview-Prompts einen Verweis auf die
    gepflegten Stammdaten an – nur wenn sie existieren."""
    teile = []
    if PROFIL_PFAD.exists():
        teile.append(f"- Persönliche Daten und Rahmenbedingungen: {PROFIL_PFAD}")
    if LEBENSLAUF_PFAD.exists():
        teile.append(f"- Strukturierter Lebenslauf (Stationen, Bildung, Skills, "
                     f"Zertifikate): {LEBENSLAUF_PFAD}")
    if not teile:
        return ""
    return ("\n\n----- MEINE STAMMDATEN (aus dem Cockpit gepflegt) -----\n"
            "Diese Dateien sind die aktuelle, primäre Quelle für Kontaktdaten, "
            "Stationen und Skills. Lies sie vor dem Schreiben. Bei Widerspruch "
            "zu älteren Dokumenten gelten diese Dateien.\n" + "\n".join(teile))
