#!/usr/bin/env python3
"""
JobScout Cockpit – Zeugnisse & Nachweise sowie Bewerbungsmappe.

    nachweise.json   Arbeitszeugnisse, Abschlusszeugnisse, Referenzen …
                     (Dateien in unterlagen/nachweise/)
Bewerbungsmappe:     Deckblatt + ausgewählte Dokumente als EIN PDF nach
                     bewerbungen/Bewerbungsmappe_<Firma>.pdf
                     PDF bleibt PDF, Bilder und DOCX werden umgewandelt
                     (DOCX: Microsoft Word, sonst textutil + Chrome),
                     zusammengeführt mit pdfunite (Poppler).
"""

from __future__ import annotations

import html as htmlmod
import json
import os
import shutil
import subprocess
import tempfile
import unicodedata
from datetime import date
from pathlib import Path

import cv_editor as cv
import ki_provider
import lokale_ki
import plattform

NACHWEISE_PFAD = cv.BASIS / "nachweise.json"

# ============================================================
# 1. ZEUGNISSE & NACHWEISE
# ============================================================

NACHWEIS_TYPEN = ["Arbeitszeugnis", "Abschlusszeugnis", "Schulzeugnis",
                  "Weiterbildungsnachweis", "Referenz", "Bewerbungsfoto",
                  "Arbeitsprobe", "Sonstiges"]

NACHWEIS_STANDARD = [{
    "typ": "", "titel": "", "aussteller": "", "datum": "", "note": "",
    "notiz": "", "auswertung": "", "kontakt_name": "", "kontakt_position": "",
    "kontakt_email": "", "kontakt_telefon": "", "datei": "", "vorschau": "",
    # Prüfliste aus der KI-Auswertung bleibt bei den Werten, damit die
    # Hinweise nach dem Neuladen nicht verschwinden (Review-Befund PR #18).
    "pruefung": [{"pfad": "", "wert": ""}],
}]


def lade_nachweise() -> list:
    roh = []
    if NACHWEISE_PFAD.exists():
        try:
            roh = json.loads(NACHWEISE_PFAD.read_text(encoding="utf-8"))
        except ValueError:
            roh = []
    return cv.normalisiere(roh, NACHWEIS_STANDARD)


def speichere_nachweise(daten: dict) -> dict:
    cv._speichere(NACHWEISE_PFAD,
                  cv.normalisiere(daten.get("nachweise"), NACHWEIS_STANDARD))
    return {"ok": True}


NACHWEIS_PROMPT = """Lies die Datei {DATEI} (Bild oder PDF) mit dem Read-Tool.
Dokumenttyp laut Nutzer: {TYP}. Erfinde nichts; Unbekanntes = "".

Liefere:
- "titel": kurzer Titel, z. B. "Arbeitszeugnis OBI Jena" oder "IHK-Abschlusszeugnis"
- "aussteller": Firma, Schule oder Institution
- "datum": Ausstellungsdatum als MM/JJJJ
- "note": bei Arbeitszeugnissen die entschlüsselte Gesamtnote ("sehr gut (1)",
  "gut (2)" …), bei Schul-/Abschlusszeugnissen die Gesamtnote, sonst ""
- "auswertung": 3–8 kurze Zeilen, jede beginnt mit "- ". Bei Arbeitszeugnissen:
  Zeugnissprache entschlüsseln (Leistung, Verhalten, Schlussformel mit Dank,
  Bedauern, Zukunftswünschen), versteckte negative Codes oder fehlende
  Standardbausteine klar benennen, Stärken für Bewerbungen nennen.
  Sonst: Kerninhalt und was davon für Vertriebsbewerbungen nützlich ist.
Antworte AUSSCHLIESSLICH mit JSON:
{"titel": "", "aussteller": "", "datum": "", "note": "", "auswertung": ""}
{TEXT}"""


NACHWEIS_PROMPT_LOKAL = """Du bekommst den Text eines Nachweises (Arbeitszeugnis,
Abschlusszeugnis o. Ä.). Dokumenttyp laut Nutzer: {TYP}. Erfinde nichts;
Unbekanntes = "".

Liefere:
- "titel": kurzer Titel, z. B. "Arbeitszeugnis OBI Jena"
- "aussteller": Firma, Schule oder Institution
- "datum": Ausstellungsdatum als MM/JJJJ
- "note": Gesamtnote, bei Arbeitszeugnissen entschlüsselt ("gut (2)")
- "auswertung": 3–8 Zeilen, jede beginnt mit "- ". Bei Arbeitszeugnissen die
  Zeugnissprache entschlüsseln (Leistung, Verhalten, Schlussformel), fehlende
  Standardbausteine oder negative Codes benennen und Stärken nennen. Sonst:
  Kerninhalt und was davon für Vertriebsbewerbungen nützlich ist.

----- NACHWEIS-TEXT ({DATEI}) -----
{TEXT}
"""

NACHWEIS_SCHEMA = {
    "type": "object",
    "properties": {
        "titel": {"type": "string"}, "aussteller": {"type": "string"},
        "datum": {"type": "string"}, "note": {"type": "string"},
        "auswertung": {"type": "string"},
    },
    "required": ["titel", "aussteller", "datum", "note", "auswertung"],
}


def _pruefe_nachweis(daten: dict):
    if not isinstance(daten, dict):
        raise RuntimeError("Das Modell hat keine gültige JSON-Antwort geliefert "
                           "– bitte erneut versuchen.")
    for k in ("titel", "aussteller", "datum", "note"):
        if not isinstance(daten.get(k, ""), str):
            raise RuntimeError("Das Modell hat eine ungültige Antwort geliefert "
                               "– bitte erneut versuchen.")
    if not isinstance(daten.get("auswertung", ""), (str, list)):
        raise RuntimeError("Das Modell hat eine ungültige Antwort geliefert "
                           "– bitte erneut versuchen.")
    if not any(str(daten.get(k) or "").strip()
               for k in ("titel", "aussteller", "auswertung")):
        raise RuntimeError("Das Modell hat keine verwertbaren Angaben erkannt "
                           "– bitte manuell prüfen oder erneut versuchen.")


MAX_NACHWEIS_ZEICHEN = 12000


def nachweis_auswerten(daten: dict) -> dict:
    datei = cv._in_unterlagen(daten.get("datei") or "")
    typ = str(daten.get("typ") or "unbekannt")[:40]
    modus = lokale_ki.ki_modus()
    if modus == "aus":
        raise RuntimeError("Der KI-Modus ist aus – bitte die Felder manuell "
                           "ausfüllen oder unter Einstellungen → KI einen "
                           "Modus wählen.")
    pruefung = []
    if modus == "lokal":
        text = cv.dokument_text(datei)
        if len(text) > MAX_NACHWEIS_ZEICHEN:
            raise RuntimeError(
                f"Der Nachweis ist zu lang für das lokale Modell "
                f"({len(text)} Zeichen, höchstens {MAX_NACHWEIS_ZEICHEN}). "
                f"Bitte eine kürzere Datei verwenden oder unter Einstellungen "
                f"→ KI den Claude-Modus wählen.")
        roh = lokale_ki.chat_json(
            NACHWEIS_PROMPT_LOKAL.replace("{TYP}", typ)
            .replace("{DATEI}", datei.name).replace("{TEXT}", text),
            NACHWEIS_SCHEMA)
        _pruefe_nachweis(roh)
        pruefung = cv.unsichere_angaben(roh, text,
                                       felder=("aussteller", "datum", "note"))
    elif modus == "claude":
        roh = cv.claude_datei(datei, NACHWEIS_PROMPT.replace("{TYP}", typ))
    else:
        roh = ki_provider.datei_json(
            datei,
            NACHWEIS_PROMPT_LOKAL.replace("{TYP}", typ),
            NACHWEIS_SCHEMA,
            modus=modus,
        )
    if isinstance(roh.get("auswertung"), list):
        roh["auswertung"] = "\n".join(f"- {x}" for x in roh["auswertung"])
    muster = {"titel": "", "aussteller": "", "datum": "", "note": "",
              "auswertung": ""}
    return {"ok": True, "nachweis": cv.normalisiere(roh, muster),
            "pruefung": pruefung}


# ============================================================
# 2. BEWERBUNGSMAPPE
# ============================================================

ENDUNGEN = (".pdf", ".png", ".jpg", ".jpeg", ".docx")


def _erlaubt() -> dict:
    """NFC-Pfad -> echte Datei für alles, was in eine Mappe darf."""
    dateien = []
    for ordner in (cv.BEWERBUNGEN_DIR, cv.UNTERLAGEN_DIR):
        if ordner.exists():
            dateien += [p for p in ordner.rglob("*")
                        if p.is_file() and ".vorschau" not in p.parts
                        and not p.name.startswith((".", "~$", "Bewerbungsmappe_"))
                        and p.suffix.lower() in ENDUNGEN]
    dateien += list(cv.BASIS.glob("*.pdf")) + list(cv.BASIS.glob("*.docx"))
    return {unicodedata.normalize("NFC", str(p.relative_to(cv.BASIS))): p
            for p in dateien}


def mappe_quellen() -> list[dict]:
    out = []
    for rel, p in sorted(_erlaubt().items(), key=lambda x: x[0].lower()):
        st = p.stat()
        out.append({"pfad": rel, "name": unicodedata.normalize("NFC", p.name),
                    "groesse": st.st_size,
                    "geaendert": date.fromtimestamp(st.st_mtime).isoformat()})
    return out


def _html_zu_pdf(html: str, ziel: Path):
    chrome = cv._chrome()
    if not chrome:
        raise RuntimeError("Für die Mappe wird Google Chrome gebraucht")
    cv._drucke(chrome, html, ziel)


def _bild_zu_pdf(bild: Path, ziel: Path):
    _html_zu_pdf(
        '<!doctype html><html><head><meta charset="utf-8"><style>'
        "@page { size: A4; margin: 0; } html, body { margin: 0; }"
        ".s { width: 210mm; height: 296mm; display: flex; align-items: center;"
        " justify-content: center; padding: 12mm; box-sizing: border-box; }"
        "img { max-width: 100%; max-height: 100%; object-fit: contain; }"
        f'</style></head><body><div class="s"><img src="{bild.resolve().as_uri()}">'
        "</div></body></html>", ziel)


def _docx_zu_pdf(docx: Path, ziel: Path):
    cv.word_zu_pdf(docx, ziel)


def _deckblatt(daten: dict, inhalt: list[str]) -> str:
    e = htmlmod.escape
    p = cv.lade_profil()
    k = p["kontakt"]
    name = " ".join(x for x in (p["persoenlich"]["vorname"],
                                p["persoenlich"]["nachname"]) if x)
    ort = " ".join(x for x in (k["plz"], k["ort"]) if x)
    zeilen = [x for x in (", ".join(y for y in (k["strasse"], ort) if y),
                          k["telefon"], k["email"], k["linkedin"]) if x]
    akzent = cv.lade_lebenslauf()["design"]["akzent"]
    rolle = e(daten.get("rolle") or "") or "Bewerbungsunterlagen"
    firma = e(daten.get("firma") or "")
    return f"""<!doctype html><html lang="de"><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 0; }} html, body {{ margin: 0; }}
body {{ font-family: Helvetica, Arial, sans-serif; color: #1d2130; }}
.s {{ width: 210mm; height: 296mm; padding: 40mm 25mm 25mm; box-sizing: border-box; display: flex; flex-direction: column; }}
.bar {{ width: 22mm; height: 3px; background: {akzent}; margin-bottom: 14mm; }}
.k {{ font-size: 11pt; letter-spacing: .18em; text-transform: uppercase; color: {akzent}; font-weight: 700; }}
h1 {{ font-size: 28pt; margin: 6mm 0 3mm; line-height: 1.15; }}
.f {{ font-size: 14pt; color: #4a4f63; }}
h2 {{ font-size: 10pt; letter-spacing: .12em; text-transform: uppercase; color: {akzent}; margin: 22mm 0 4mm; }}
ol {{ margin: 0; padding-left: 5mm; font-size: 11pt; line-height: 1.8; }}
.n {{ margin-top: auto; font-size: 11pt; line-height: 1.6; }}
.n b {{ font-size: 15pt; display: block; margin-bottom: 2mm; }}
</style></head><body><div class="s">
<div class="bar"></div><div class="k">Bewerbung</div>
<h1>{rolle}</h1>{f'<div class="f">bei {firma}</div>' if firma else ''}
<h2>Inhalt</h2><ol>{"".join(f"<li>{e(x)}</li>" for x in inhalt)}</ol>
<div class="n"><b>{e(name)}</b>{"<br>".join(e(z) for z in zeilen)}</div>
</div></body></html>"""


def baue_mappe(daten: dict) -> dict:
    """daten = {firma, rolle, deckblatt, cv_html,
    teile: [{art: "datei", pfad, titel} | {art: "cv", titel}]}"""
    unite = cv._werkzeug("pdfunite", ["/opt/homebrew/bin/pdfunite",
                                      "/usr/local/bin/pdfunite"])
    if not unite:
        raise RuntimeError(
            f"pdfunite fehlt – installieren mit: {plattform.hinweis_install('poppler')}"
        )
    teile = (daten.get("teile") or [])[:40]
    if not teile:
        raise ValueError("Bitte mindestens ein Dokument auswählen")
    erlaubt = _erlaubt()
    cv.BEWERBUNGEN_DIR.mkdir(exist_ok=True)
    zusatz = cv._dateiname(daten.get("firma") or "") or date.today().isoformat()
    ausgabe = cv.sicher_in(os.path.join(cv.BEWERBUNGEN_DIR, f"Bewerbungsmappe_{zusatz}.pdf"),
                           cv.BEWERBUNGEN_DIR)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        pdfs, inhalt = [], []
        for i, t in enumerate(teile):
            ziel = tmp / f"{i:02d}.pdf"
            titel = str(t.get("titel") or "").strip()[:120]
            if t.get("art") == "cv":
                html = daten.get("cv_html") or ""
                if "<html" not in html[:300].lower():
                    raise ValueError("Lebenslauf aus dem Editor fehlt")
                chrome = cv._chrome()
                if not chrome:
                    raise RuntimeError("Für die Mappe wird Google Chrome gebraucht")
                cv._drucke_cv(chrome, html, ziel, cv._zoom_aus(html) < 1)
                titel = titel or "Lebenslauf"
            else:
                rel = unicodedata.normalize("NFC", str(t.get("pfad") or ""))
                quelle = erlaubt.get(rel)
                if not quelle:
                    raise ValueError(f"{rel}: nicht gefunden oder nicht erlaubt")
                endung = quelle.suffix.lower()
                if endung == ".pdf":
                    shutil.copyfile(quelle, ziel)
                elif endung == ".docx":
                    _docx_zu_pdf(quelle, ziel)
                else:
                    _bild_zu_pdf(quelle, ziel)
                titel = titel or quelle.stem.replace("_", " ")
            pdfs.append(ziel)
            inhalt.append(titel)
        if daten.get("deckblatt", True):
            deck = tmp / "deckblatt.pdf"
            _html_zu_pdf(_deckblatt(daten, inhalt), deck)
            pdfs.insert(0, deck)
        if len(pdfs) == 1:
            shutil.copyfile(pdfs[0], ausgabe)
        else:
            r = subprocess.run([unite, *map(str, pdfs), str(ausgabe)],
                               capture_output=True, timeout=120)
            if r.returncode != 0:
                raise RuntimeError("Zusammenführen fehlgeschlagen: "
                                   + r.stderr.decode("utf-8", "replace")[:300])
    groesse = ausgabe.stat().st_size
    return {"ok": True, "pfad": str(ausgabe.relative_to(cv.BASIS)),
            "seiten": cv._seiten(ausgabe), "groesse": groesse,
            "warnung": "Größer als 5 MB – viele Bewerbungsportale lehnen das ab."
                       if groesse > 5 * 1024 * 1024 else ""}


def unterlagen_api() -> dict:
    return {"nachweise": lade_nachweise(), "typen": NACHWEIS_TYPEN,
            "quellen": mappe_quellen()}
