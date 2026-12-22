"""pipeline_log.py – Append-only Statusverlauf für Bewerbungen + Kalibrierung.

Der Tracker (bewerbungen_tracker.csv) kennt nur den AKTUELLEN Zustand. Damit
JobScout aus Ergebnissen lernen kann, schreibt dieses Modul jeden
Statuswechsel mit Zeitstempel, Firma/Position und – wenn bekannt – dem
Job-Score fort:

    pipeline_status_log.csv   (append-only, geht nie verloren)

Aus dem Log und dem Tracker entsteht eine Kalibrierung: Wie oft kam bei
welchem Score-Bereich tatsächlich eine Rückmeldung oder ein Interview? So
lassen sich die Gewichte im Scoring an echten Rücklaufquoten ausrichten statt
an Bauchgefühl.

Idee aus career-ops (MIT) – status-log.tsv / calibrate.mjs / analyze-patterns.mjs.
"""
from __future__ import annotations

import csv
import io
import re
import threading
from datetime import datetime
from pathlib import Path

import plattform
from pipeline_status import STATUSWERTE, GESPRAECHSSTUFEN

BASIS = plattform.arbeits_ordner()
LOG_PFAD = BASIS / "pipeline_status_log.csv"
JOBS_PFAD = BASIS / "jobs_ranked.csv"
TRACKER_PFAD = BASIS / "bewerbungen_tracker.csv"

FELDER = ["Zeit", "Firma", "Position", "Alt", "Neu", "Score", "Quelle"]

RUECKMELDUNG = (*GESPRAECHSSTUFEN, "absage")

_lock = threading.Lock()


def _norm_firma(name: str) -> str:
    return re.sub(r"[^a-z0-9äöüß]", "", (name or "").lower())


# Query-Parameter, die eine Stelle NICHT identifizieren (Kampagnen/Tracking).
_TRACKING_PARAM = re.compile(
    r"^(?:utm_.+|ref|referrer|referer|source|src|gh_src|lever-source|"
    r"lever-origin|origin|campaign|trk|tracking|fbclid|gclid|mc_cid|mc_eid)$",
    re.I)


def _norm_link(link: str) -> str:
    """Link vereinheitlichen, ohne Stellen zu verwechseln.

    Nur Schema/Host sind case-insensitiv. Pfad, Query-Werte und Fragment
    bleiben in ihrer Schreibweise: ``?jobId=AbC`` und ``?jobId=aBc`` sind
    verschiedene Stellen. Identitätsstiftende Parameter bleiben erhalten,
    bekannte Tracking-Parameter fallen weg.
    """
    link = (link or "").strip()
    m = re.match(r"^https?://([^/?#]*)((?:[/?#].*)?)$", link, re.I)
    host, rest = (m.group(1).lower(), m.group(2)) if m else ("", link)
    pfad, _, fragment = rest.partition("#")
    pfad, _, query = pfad.partition("?")
    teile = [t for t in query.split("&")
             if t and not _TRACKING_PARAM.match(t.split("=", 1)[0])]
    ziel = (host + pfad).rstrip("/")
    if teile:
        ziel += "?" + "&".join(sorted(teile))
    if fragment:
        ziel += "#" + fragment
    return ziel


def _lies(pfad: Path, felder: list[str]) -> list[dict]:
    if not pfad.exists():
        return []
    with open(pfad, encoding="utf-8-sig", newline="") as f:
        return [{k: (r.get(k) or "").strip() for k in felder}
                for r in csv.DictReader(f, delimiter=";")]


def lade_tracker() -> list[dict]:
    return [r for r in _lies(TRACKER_PFAD, ["Firma", "Position", "Link", "Status",
                                           "Beworben am", "Ergebnis"])
            if "(zeile löschen)" not in (r.get("Firma") or "").lower()]


def score_fuer(firma: str, link: str = "") -> str:
    """Score aus jobs_ranked.csv – erst per Link, dann per Firmenname."""
    jobs = _lies(JOBS_PFAD, ["Score", "Firma", "Link"])
    if not jobs:
        return ""
    nl = _norm_link(link)
    if nl:
        for j in jobs:
            if _norm_link(j["Link"]) == nl:
                try:
                    return str(int(float(j["Score"] or 0)))
                except ValueError:
                    return ""
    nf = _norm_firma(firma)
    treffer = []
    for j in jobs:
        if nf and _norm_firma(j["Firma"]) == nf:
            try:
                treffer.append(int(float(j["Score"] or 0)))
            except ValueError:
                pass
    return str(max(treffer)) if treffer else ""


def lade_log() -> list[dict]:
    return _lies(LOG_PFAD, FELDER)


def log_uebergang(firma: str, position: str, alt: str, neu: str,
                  score: str | None = None, quelle: str = "cockpit",
                  link: str = "") -> None:
    """Einen Statuswechsel fortschreiben. Gleicher Status wird nicht geloggt.

    ``link`` ist der Link der konkreten Bewerbung: Hat ein Arbeitgeber mehrere
    Stellen im Ranking, liefert erst er den richtigen Score statt des
    höchsten Firmen-Scores.
    """
    alt, neu = (alt or "").strip(), (neu or "").strip()
    if not firma or alt == neu:
        return
    if score is None:
        score = score_fuer(firma, link)
    zeile = {"Zeit": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
             "Firma": firma, "Position": position or "", "Alt": alt or "neu",
             "Neu": neu, "Score": score or "", "Quelle": quelle}
    with _lock:
        neu_anlegen = not LOG_PFAD.exists()
        with open(LOG_PFAD, "a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FELDER, delimiter=";",
                               lineterminator="\r\n")
            if neu_anlegen:
                w.writeheader()
            w.writerow(zeile)


def initialisiere_aus_tracker() -> None:
    """Beim ersten Start den aktuellen Tracker-Stand als Basislinie übernehmen."""
    if LOG_PFAD.exists():
        return
    for r in lade_tracker():
        log_uebergang(r["Firma"], r["Position"], "neu", r["Status"] or "vorbereitet",
                      score=score_fuer(r["Firma"], r.get("Link", "")), quelle="bestand")


def _eimer(score: str) -> str:
    try:
        s = int(float(score))
    except (TypeError, ValueError):
        return "ohne Score"
    if s >= 70:
        return "70–100"
    if s >= 50:
        return "50–69"
    if s >= 30:
        return "30–49"
    return "0–29"


EIMER = ("70–100", "50–69", "30–49", "0–29", "ohne Score")


def _verlaufs_score(log: list[dict], firma: str, position: str = "",
                    link: str = "") -> str:
    """Score aus dem append-only Verlauf, erst danach aus dem aktuellen Ranking.

    jobs_ranked.csv wird bei jedem Suchlauf neu geschrieben: Eine Stelle kann
    verschwinden oder neu bewertet werden. Der im Log festgehaltene Score zur
    Bewerbung bleibt dagegen stabil – sonst rutscht eine im Interview
    erfasste Bewerbung nachträglich in einen anderen Kalibrierungs-Eimer.
    """
    nf = _norm_firma(firma)
    np_ = (position or "").strip().lower()
    passend = [e for e in log if _norm_firma(e.get("Firma")) == nf]
    if np_:
        # Nur exakt dieselbe Stelle: sonst würde der Score einer anderen
        # Bewerbung beim selben Arbeitgeber „geborgt“.
        passend = [e for e in passend
                   if (e.get("Position") or "").strip().lower() == np_]
    for e in passend:
        if (e.get("Score") or "").strip():
            return e["Score"].strip()
    return score_fuer(firma, link)


def _app_schluessel(firma: str, position: str) -> tuple[str, str]:
    return (_norm_firma(firma), (position or "").strip().lower())


def _wirksame_eintraege(log: list[dict]) -> dict[tuple[str, str], list[dict]]:
    """Verlauf je Bewerbung, ohne direkte Rückgängig-Paare.

    Die Datei bleibt append-only (Audit). Für Auswertungen wird ein Paar
    X→Y direkt gefolgt von Y→X als Rücknahme gewertet: beide Einträge fallen
    aus der Wirkungskette, damit ein versehentlich gesetzter Interview-Status
    die Quote nicht dauerhaft aufbläht.
    """
    pro_app: dict[tuple[str, str], list[dict]] = {}
    for e in log:
        kette = pro_app.setdefault(
            _app_schluessel(e.get("Firma"), e.get("Position")), [])
        if kette:
            letzter = kette[-1]
            # Nur ein EXPLIZITES Rückgängig (Marker aus dem Undo-Toast) nimmt
            # den vorigen Eintrag zurück. Ein normales „nachgefasst“ erzeugt
            # dieselbe Umkehr (interview → follow-up) und darf ein echtes
            # Interview nicht aus der Wirkungskette löschen.
            if ((e.get("Neu") or "").strip() == (letzter.get("Alt") or "").strip()
                    and (e.get("Alt") or "").strip() == (letzter.get("Neu") or "").strip()
                    and (e.get("Quelle") or "").strip() == "rueckgaengig"):
                kette.pop()
                continue
        kette.append(e)
    return pro_app


def kalibrierung() -> dict:
    """Score-Bereich → Bewerbungen, Rückmeldungen, Interviews, Quote."""
    initialisiere_aus_tracker()
    eintraege = lade_tracker()
    log = lade_log()
    wirksam = _wirksame_eintraege(log)
    rueck_log = {k for k, kette in wirksam.items()
                 if any((e.get("Neu") or "") in RUECKMELDUNG for e in kette)}
    interview_log = {k for k, kette in wirksam.items()
                     if any((e.get("Neu") or "") in GESPRAECHSSTUFEN
                            for e in kette)}
    gruppen = {k: {"bereich": k, "bewerbungen": 0, "rueckmeldungen": 0,
                   "interviews": 0} for k in EIMER}
    # Status, die belegen, dass die Bewerbung den Vorbereitungsstand verlassen hat –
    # auch ohne „Beworben am“ (der Tracker erlaubt solche Einträge direkt).
    fortschritt = set(STATUSWERTE) - {"vorbereitet"}
    for r in eintraege:
        schluessel = _app_schluessel(r["Firma"], r["Position"])
        verlauf = any((e.get("Neu") or "") in fortschritt
                      for e in wirksam.get(schluessel, []))
        if not (r.get("Beworben am") or r.get("Status") in fortschritt or verlauf):
            continue
        g = gruppen[_eimer(_verlaufs_score(log, r["Firma"], r.get("Position", ""),
                                          r.get("Link", "")))]
        g["bewerbungen"] += 1
        rueck = (r["Status"] in RUECKMELDUNG or bool(r.get("Ergebnis"))
                 or schluessel in rueck_log)
        interview = r["Status"] in GESPRAECHSSTUFEN or schluessel in interview_log
        g["rueckmeldungen"] += bool(rueck)
        g["interviews"] += bool(interview)
    for g in gruppen.values():
        g["quote"] = round(100 * g["rueckmeldungen"] / g["bewerbungen"]) \
            if g["bewerbungen"] else None
        g["interview_quote"] = round(100 * g["interviews"] / g["bewerbungen"]) \
            if g["bewerbungen"] else None
    phasen = {}
    for e in log:
        phasen[e["Neu"]] = phasen.get(e["Neu"], 0) + 1
    return {"bereiche": list(gruppen.values()),
            "gesamt": len(log),
            "phasen": phasen,
            "letzte": list(reversed(log))[:8]}
