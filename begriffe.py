#!/usr/bin/env python3
"""Begriffsdatenbank – erkennt Schreibweisen und Synonyme von Berufen und
Fachbegriffen.

Zwei Stufen:
1. Regeln für Schreibweisen: Groß/klein, Bindestrich, Umlaute (ä/ae),
   :in, *in, /in, (m/w/d), weibliche Formen und zusammengesetzte Wörter
   wie "Vertriebsinnendienstmitarbeiter".
2. Wortgruppen für Synonyme aus daten/begriffe.json – dort gehören
   "Kundenberater", "Kundenbetreuer" und "Customer Advisor" zusammen.

Eigene Synonyme ergänzen oder abwählen: begriffe_eigen.json (nicht im Repo,
siehe .gitignore)
    {"ergaenzen": [{"begriff": "Kundenberater", "synonym": "Kundenflüsterer"}],
     "abwaehlen": ["Customer Advisor"]}

Wortgruppen-Quelle: eigene Liste. ESCO wurde am 21.12.2026 geprüft: Die API
liefert deutsche Bezeichnungen, aber im Format
"Online-Kundenberater/Online-Kundenberaterin" – also Berufstitel, keine
echten Synonyme – und die vollständige Klassifikation ist viele hundert MB
groß. Deshalb startet T2 mit einer eigenen, kleineren Liste; das JSON-Format
hält einen späteren ESCO-Import offen.
"""
from __future__ import annotations

import json
import re
from bisect import bisect_left
from functools import lru_cache
from pathlib import Path
import plattform

DATEN_PFAD = Path(__file__).resolve().parent / "daten" / "begriffe.json"
EIGEN_PFAD = plattform.arbeits_ordner() / "begriffe_eigen.json"

# Ab dieser Länge gilt ein Begriff als Wortanfang eines zusammengesetzten
# Wortes ("vertriebsinnendienst" in "Vertriebsinnendienstmitarbeiter").
# Kürzere Begriffe wie "ki" oder "ai" bleiben dadurch strikt.
MIN_ZUSAMMEN = 8
# Höchstens so viele Wörter werden als zusammengeschrieben verglichen
# ("E-Commerce" ↔ "Ecommerce").
MAX_VERBUND = 3

_TOKEN = re.compile(r"[^\W_]+", re.UNICODE)
_UMLAUTE = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})

# (m/w/d), (w/m/d), (m/f/x), (all genders), (gn), (div) …
_MARKER_KLAMMER = re.compile(
    r"\(\s*(?:m|w|f|d|x|a|i|gn|div)"
    r"(?:\s*[/|,·-]\s*(?:m|w|f|d|x|a|i|gn|div))*\s*\)"
    r"|\(\s*(?:all\s+)?genders?\s*\)",
    re.IGNORECASE)
# "m/w/d" ohne Klammern
_MARKER_BAR = re.compile(r"(?<!\w)[mwfd](?:\s*/\s*[mwfd]){2}(?!\w)",
                         re.IGNORECASE)
# Kundenberater:in, Kundenberater*innen, Kundenberater/in, Kundenberater (in)
_MARKER_SUFFIX = re.compile(
    r"(?<=\w) ?(?:[:*_/] ?in(?:nen)?\b|\( ?in(?:nen)? ?\))",
    re.IGNORECASE)

# Endungen, nach denen ein angehängtes "in" eine weibliche Form ist
# ("Kundenberaterin", "Praktikantin"). "Berlin" bleibt so unangetastet.
_WEIBLICHE_BASIS = ("er", "or", "eur", "ist", "ant", "ent", "t", "f")


def _ohne_marker(text: str) -> str:
    """Entfernt Geschlechts-Marker wie "(m/w/d)", ":in" oder "*innen"."""
    text = _MARKER_KLAMMER.sub(" ", text)
    text = _MARKER_BAR.sub(" ", text)
    # Leerzeichenfolgen vor der Suffixsuche auf ein Zeichen begrenzen.
    text = " ".join(text.split())
    return _MARKER_SUFFIX.sub("", text)


def _ohne_weibliche_endung(wort: str) -> str:
    """Kundenberaterin -> Kundenberater, Praktikantin -> Praktikant."""
    for endung, laenge in (("innen", 5), ("in", 2)):
        if wort.endswith(endung) and len(wort) - laenge > 3:
            basis = wort[:-laenge]
            if basis.endswith(_WEIBLICHE_BASIS):
                return basis
    return wort


def normalisiere(text: str) -> str:
    """Vergleichsform eines Textes: klein, Umlaute als ae/oe/ue/ss, ohne
    Geschlechts-Marker, weibliche Formen auf die Grundform, Satzzeichen
    als Leerzeichen."""
    if not text:
        return ""
    text = _ohne_marker(str(text).lower().translate(_UMLAUTE))
    woerter = []
    for teil in re.split(r"[^\w]+|_", text):
        if teil:
            woerter.append(_ohne_weibliche_endung(teil))
    return " ".join(woerter)


@lru_cache(maxsize=32)
def _index(text: str):
    """Wörter, sortierter Wortindex und zusammengeschriebene Verbindungen.

    Wortanfänge werden bei Bedarf per binärer Suche gefunden, damit lange
    Tokens nicht quadratisch viele Präfixzeichen im Index belegen.
    """
    woerter = tuple((normalisiere(m.group()), m.start(), m.end())
                    for m in _TOKEN.finditer(text))
    positionen: dict[str, list[int]] = {}
    verbund: dict[int, dict[str, list[int]]] = {2: {}, 3: {}}
    for i, (wort, _, _) in enumerate(woerter):
        positionen.setdefault(wort, []).append(i)
        for anzahl in verbund:
            if i + anzahl <= len(woerter):
                zusammen = "".join(w[0] for w in woerter[i:i + anzahl])
                verbund[anzahl].setdefault(zusammen, []).append(i)
    verbund_sortiert = tuple(sorted({x for a in verbund.values() for x in a}))
    return woerter, positionen, tuple(sorted(positionen)), verbund, verbund_sortiert


def _passt(begriff: str, wort: str) -> bool:
    """Gleich, oder – bei langen Begriffen – Wortanfang eines Kompositums."""
    if begriff == wort:
        return True
    return len(begriff) >= MIN_ZUSAMMEN and wort.startswith(begriff)


def _finde(vt: list[str], woerter, start: int) -> int | None:
    """Passt die Varianten-Wörter ab start auf den Text? Liefert das Ende."""
    i = start
    for wort in vt:
        if i >= len(woerter):
            return None
        if _passt(wort, woerter[i][0]):
            i += 1
            continue
        for anzahl in range(2, MAX_VERBUND + 1):
            if i + anzahl > len(woerter):
                return None
            zusammen = "".join(w[0] for w in woerter[i:i + anzahl])
            if _passt(wort, zusammen):
                i += anzahl
                break
        else:
            return None
    return i


def _weibliche_formen(wort: str) -> list[str]:
    """Kundenberater -> Kundenberaterin/Kundenberaterinnen, oder umgekehrt."""
    klein = wort.lower()
    basis = _ohne_weibliche_endung(klein)
    formen = []
    if basis != klein:
        formen.append(wort[:len(wort) - (len(klein) - len(basis))])
    if basis.endswith(_WEIBLICHE_BASIS):
        formen.extend([wort + "in", wort + "innen"])
    return formen


def _schreibweisen(begriff: str) -> list[str]:
    """Schreibweisen eines Begriffs: Bindestrich, zusammen, getrennt,
    weibliche Form und Plural des letzten Wortes."""
    begriff = " ".join(_ohne_marker(str(begriff)).split())
    if not begriff:
        return []
    woerter = _TOKEN.findall(begriff)
    formen = [begriff]
    if woerter:
        formen.extend([" ".join(woerter), "".join(woerter), "-".join(woerter)])
        letzte = woerter[-1]
        weitere = _weibliche_formen(letzte)
        if not letzte.lower().endswith("s"):
            weitere.append(letzte + "s")
        for wort in weitere:
            formen.append(" ".join([*woerter[:-1], wort]))
    return formen


# ------------------------------------------------------------
# Wortgruppen (Standard + eigene Änderungen)
# ------------------------------------------------------------

_GRUPPEN: list[dict] | None = None
_VARIANTEN_CACHE: dict[str, tuple[str, ...]] = {}


def _lies(pfad: Path, standard):
    try:
        return json.loads(pfad.read_text(encoding="utf-8"))
    except OSError:
        return standard
    except ValueError as e:
        print(f"[Begriffe] {pfad.name} nicht lesbar, nutze Standard: {e}")
        return standard


def _baue_gruppen() -> list[dict]:
    daten = _lies(DATEN_PFAD, {})
    eigen = _lies(EIGEN_PFAD, {})
    gruppen = []
    for eintrag in daten.get("gruppen") or []:
        if not isinstance(eintrag, dict) or not str(eintrag.get("begriff") or "").strip():
            continue
        begriff = str(eintrag["begriff"]).strip()
        gruppen.append({
            "id": str(eintrag.get("id") or normalisiere(begriff).replace(" ", "-")),
            "begriff": begriff,
            "synonyme": [str(s).strip() for s in eintrag.get("synonyme") or []
                         if str(s).strip()],
            "quelle": str(eintrag.get("quelle") or "standard"),
        })
    # Abgewählte Synonyme entfernen
    abwaehlen = {normalisiere(x) for x in eigen.get("abwaehlen") or []}
    if abwaehlen:
        for gruppe in gruppen:
            gruppe["synonyme"] = [s for s in gruppe["synonyme"]
                                  if normalisiere(s) not in abwaehlen]
    # Eigene Synonyme ergänzen (an bestehender Gruppe oder als neue Gruppe)
    for eintrag in eigen.get("ergaenzen") or []:
        if not isinstance(eintrag, dict):
            continue
        begriff = str(eintrag.get("begriff") or "").strip()
        synonym = str(eintrag.get("synonym") or "").strip()
        if not begriff or not synonym:
            continue
        schluessel = normalisiere(begriff)
        ziel = next((g for g in gruppen if schluessel in
                     {normalisiere(x) for x in [g["begriff"], *g["synonyme"]]}),
                    None)
        if ziel is None:
            ziel = {"id": schluessel.replace(" ", "-") or "eigen",
                    "begriff": begriff, "synonyme": [], "quelle": "eigen"}
            gruppen.append(ziel)
        if normalisiere(synonym) not in {normalisiere(x) for x in
                                        [ziel["begriff"], *ziel["synonyme"]]}:
            ziel["synonyme"].append(synonym)
    return gruppen


def _gruppen() -> list[dict]:
    global _GRUPPEN
    if _GRUPPEN is None:
        _GRUPPEN = _baue_gruppen()
    return _GRUPPEN


def aktualisiere():
    """Lädt Wortgruppen und Varianten nach Änderungen an den Dateien neu."""
    global _GRUPPEN
    _GRUPPEN = None
    _VARIANTEN_CACHE.clear()


def varianten(begriff: str) -> list[str]:
    """Alle Schreibweisen, unter denen der Begriff vorkommen kann: eigene
    Varianten (weibliche Form, Bindestrich, zusammen) plus die Synonyme
    seiner Wortgruppe(n)."""
    schluessel = str(begriff or "").strip()
    if not schluessel:
        return []
    gecacht = _VARIANTEN_CACHE.get(schluessel)
    if gecacht is not None:
        return list(gecacht)
    labels = [schluessel]
    gesucht = normalisiere(schluessel)
    for gruppe in _gruppen():
        alle = [gruppe["begriff"], *gruppe["synonyme"]]
        if any(normalisiere(x) == gesucht for x in alle):
            labels.extend(x for x in alle if x not in labels)
    out, gesehen = [], set()
    for label in labels:
        for form in _schreibweisen(label):
            if form.lower() not in gesehen:
                gesehen.add(form.lower())
                out.append(form)
    _VARIANTEN_CACHE[schluessel] = tuple(out)
    return out


def _wort_starts(begriff: str, positionen: dict, sortiert: tuple[str, ...]) -> list[int]:
    if len(begriff) < MIN_ZUSAMMEN:
        return positionen.get(begriff, [])
    starts = []
    i = bisect_left(sortiert, begriff)
    while i < len(sortiert) and sortiert[i].startswith(begriff):
        starts.extend(positionen[sortiert[i]])
        i += 1
    return starts


def _verbund_starts(begriff: str, verbund: dict,
                    sortiert: tuple[str, ...]) -> list[int]:
    """Start-Positionen zusammengeschriebener Wörter, die mit dem Begriff
    beginnen ("Personal" + "Dienstleister" für "personaldienstleist")."""
    starts = []
    i = bisect_left(sortiert, begriff)
    while i < len(sortiert) and sortiert[i].startswith(begriff):
        for anzahl in verbund:
            starts.extend(verbund[anzahl].get(sortiert[i], ()))
        i += 1
    return sorted(set(starts))


def fundstellen(begriff: str, text: str) -> list[tuple[int, int, str]]:
    """Alle Fundstellen des Begriffs (inkl. Synonyme und Schreibweisen) als
    (Start, Ende, gefundene Schreibweise), nach Position sortiert."""
    if not begriff or not text:
        return []
    woerter, positionen, wort_sortiert, verbund, verbund_sortiert = _index(text)
    if not woerter:
        return []
    treffer = []
    for variante in varianten(begriff):
        vt = [w for w, _, _ in _index(variante)[0]]
        if not vt:
            continue
        starts = sorted({
            *_wort_starts(vt[0], positionen, wort_sortiert),
            *_verbund_starts(vt[0], verbund, verbund_sortiert),
        })
        for start in starts:
            ende = _finde(vt, woerter, start)
            if ende:
                treffer.append(
                    (woerter[start][1], woerter[ende - 1][2],
                     text[woerter[start][1]:woerter[ende - 1][2]]))
    treffer.sort(key=lambda t: (t[0], -(t[1] - t[0])))
    out, gesehen = [], set()
    for start, ende, fund in treffer:
        if (start, ende) not in gesehen:
            gesehen.add((start, ende))
            out.append((start, ende, fund))
    return out


def trifft(begriff: str, text: str) -> str | None:
    """Gefundene Schreibweise des Begriffs im Text, sonst None.

    Kundenbetreuerin, Kunden-Berater und Vertriebsinnendienstmitarbeiter
    treffen damit ihre Grundbegriffe.
    """
    treffer = fundstellen(begriff, text)
    return treffer[0][2] if treffer else None


# Eine Verneinung zählt nur, wenn sie sich auf den Ausschluss-Begriff bezieht:
# direkt davor oder nur durch diese Wörter getrennt ("keine Anfragen von …",
# "keine Zeitarbeit oder …"). Bei allem anderen ("Ohne Vorkenntnisse arbeiten
# Sie in Zeitarbeit") bleibt der Ausschluss; im Cockpit ist er rückholbar.
_VERNEINUNG = re.compile(
    r"(?<!\w)(?:kein(?:e[nmrs]?|erlei)?|ohne|nicht|no|not|without|zero)"
    r"(?:[\s/&-]+(?:"
    r"ein(?:e[nmrs]?)?|art|form|klassische\w*|reine\w*|"
    r"von|durch|über|mit|in|als|per|via|seitens|"
    r"anfragen?|anrufe?|angebote?|kontaktaufnahmen?|vermittlung|einsatz|"
    r"zusammenarbeit|anstellung|beschäftigung|"
    r"zeitarbeit|leiharbeit|arbeitnehmerüberlassung|personaldienstleist\w*|"
    r"personalvermittl\w*|oder|und|noch|bzw\.?|or|any|kind|of|from|through"
    r"))*[\s/&-]+$")


def trifft_ausschluss(begriff: str, text: str) -> bool:
    """True, wenn ein Vorkommen des Ausschluss-Begriffs nicht verneint ist.
    Schreibweisen und Synonyme kommen aus der Begriffsdatenbank."""
    begriff = begriff.strip()
    if not begriff:
        return False
    text = text.lower()
    for start, _ende, _fund in fundstellen(begriff, text):
        if not _VERNEINUNG.search(text[max(0, start - 80):start]):
            return True
    return False


# Nur das Wort Lead vor einem Vertriebsfachbegriff ausblenden. Der Lookahead
# prüft feste Präfixe und Grenzen; auch lange Wortfolgen werden linear erkannt.
LEAD_FACHBEGRIFF = re.compile(
    r"(?<!\w)leads?[\s-]?(?=qualifi|(?:gen(?:eration|erierung)?|"
    r"manage(?:ment|r)|nurturing|scoring)(?!\w))")


def vorschlaege(eingabe: str, limit: int = 8) -> list[dict]:
    """Autovervollständigung: passende Berufe und Synonyme zur Eingabe."""
    suche = normalisiere(eingabe)
    kandidaten = []
    for gruppe in _gruppen():
        for label in [gruppe["begriff"], *gruppe["synonyme"]]:
            form = normalisiere(label)
            if not form or (suche and suche not in form):
                continue
            rang = (0 if form.startswith(suche) else 1,
                    0 if label == gruppe["begriff"] else 1,
                    len(form), form)
            kandidaten.append((rang, {
                "begriff": gruppe["begriff"],
                "variante": label,
                "gruppe": gruppe["id"],
                "quelle": gruppe.get("quelle", "standard"),
            }))
    kandidaten.sort(key=lambda p: p[0])
    out, gesehen = [], set()
    for _, eintrag in kandidaten:
        schluessel = (eintrag["begriff"], eintrag["variante"])
        if schluessel in gesehen:
            continue
        gesehen.add(schluessel)
        out.append(eintrag)
        if len(out) >= limit:
            break
    return out
