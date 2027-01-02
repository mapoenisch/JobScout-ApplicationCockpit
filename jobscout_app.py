#!/usr/bin/env python3
"""
JobScout Cockpit – lokale Weboberfläche für den kompletten Bewerbungsprozess.

Bündelt alle bestehenden Bausteine an einem Ort:
    - Stellen aus jobs_ranked.csv durchsuchen, filtern, auswählen
    - Bewerbungs-Workflow (Claude Code) für ausgewählte Stellen starten
    - Bewerbungs-Pipeline (bewerbungen_tracker.csv) als Kanban pflegen
    - Unterlagen im Ordner "bewerbungen" öffnen
    - Interview-Workspace (Interview-Coach) pro Firma starten
    - Scraping-Lauf (job_scout.py) und Skill-Radar (skill_radar.py) anstoßen

Start:  python3 jobscout_app.py      (oder Doppelklick auf run_cockpit.command)
Dann:   http://127.0.0.1:8765

Nur Standardbibliothek, keine zusätzlichen Pakete. Der Server lauscht
ausschließlich auf 127.0.0.1 und nimmt schreibende Aufrufe nur mit dem
Header "X-JobScout: 1" von localhost an (Schutz gegen Fremd-Webseiten).
"""

from __future__ import annotations

import csv
import errno
import hashlib
import io
import json
import os
import re
import socket
import subprocess
import sys
import threading
import sqlite3
import time
import types
import webbrowser
from collections import Counter
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

import analyse
import cv_editor
import cv_formulieren
import datenverwaltung
import einrichtung
import freigabe
import interview_coach
import begriffe
import ki_provider
import lokale_ki
import pipeline_log
import plattform
import praeferenzen
import scoring_pruefung
import skill_gap
import stellen_import
import termine
from pipeline_status import STATUSWERTE, STATUS_LABEL
import unterlagen

# ============================================================
# 1. KONFIGURATION
# ============================================================

BASIS = plattform.arbeits_ordner()
PROGRAMM_DIR = plattform.programm_ordner()
APP_DIR = PROGRAMM_DIR / "app"
LAUFZEIT_DIR = BASIS / ".cockpit"          # Logs + generierte Prompts
PORT = int(os.environ.get("JOBSCOUT_PORT", "8765"))

TRACKER_PFAD = BASIS / "bewerbungen_tracker.csv"
JOBS_PFAD = BASIS / "jobs_ranked.csv"
AUSSORTIERT_PFAD = BASIS / "jobs_aussortiert.csv"
BEHALTEN_PFAD = BASIS / "jobs_behalten.json"
EIGENE_PFAD = BASIS / "eigene_stellen.json"
BEWERBUNGEN_DIR = BASIS / "bewerbungen"
LAUF_LOG = BASIS / "lauf.log"

TRACKER_FELDER = ["Firma", "Position", "Link", "Status", "Erstellt am",
                  "Beworben am", "Follow-up am", "Ergebnis", "Notizen"]
FOLLOWUP_TAGE = 12          # Standard, im Cockpit unter Einstellungen änderbar

def _find_python_scout() -> str:
    """Bevorzugt eine lokale .venv im Projektordner, sonst das laufende Python."""
    return plattform.finde_python_venv(PROGRAMM_DIR)


PYTHON_SCOUT = _find_python_scout()

_tracker_lock = threading.Lock()
_daten_condition = threading.Condition()
_daten_aktiv = 0
_daten_exklusiv = False


@contextmanager
def datenzugriff(exklusiv=False):
    """Sichern und Wiederherstellen benötigen ruhende Cockpit-Daten."""
    global _daten_aktiv, _daten_exklusiv
    with _daten_condition:
        _daten_condition.wait_for(lambda: not _daten_exklusiv)
        if exklusiv:
            _daten_exklusiv = True
            _daten_condition.wait_for(lambda: _daten_aktiv == 0)
        else:
            _daten_aktiv += 1
    try:
        yield
    finally:
        with _daten_condition:
            if exklusiv:
                _daten_exklusiv = False
            else:
                _daten_aktiv -= 1
            _daten_condition.notify_all()


def datensicherung_aktion(daten):
    if any(info["proc"].poll() is None for info in _laufend.values()):
        raise ValueError("Bitte laufende Suche oder Skill-Radar zuerst beenden.")
    if daten.get("aktion") == "umzug" and os.environ.get("JOBSCOUT_DESKTOP_BASIS"):
        start = Path(os.environ["JOBSCOUT_DESKTOP_BASIS"])
        plattform.pfad_in(start / ".umzug-anfordern", start).touch()
        return {"ok": True}
    if daten.get("aktion") == "sichern":
        return {"ok": True, **datenverwaltung.sichern(BASIS)}
    if daten.get("aktion") == "wiederherstellen" and daten.get("bestaetigt") is True:
        ergebnis = datenverwaltung.wiederherstellen(BASIS, daten.get("id", ""))
        begriffe.aktualisiere()
        return ergebnis
    raise ValueError("Unbekannte oder nicht bestätigte Sicherungsaktion.")


# ============================================================
# 2. DATEN: STELLEN + TRACKER
# ============================================================


def _norm_firma(name: str) -> str:
    return re.sub(r"[^a-z0-9äöüß]", "", (name or "").lower())


def ist_beispielzeile(row: dict) -> bool:
    return "(zeile löschen)" in (row.get("Firma") or "").lower()


def lade_tracker() -> list[dict]:
    if not TRACKER_PFAD.exists():
        return []
    with open(TRACKER_PFAD, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    for i, r in enumerate(rows):
        r["id"] = i
        for feld in TRACKER_FELDER:
            r[feld] = (r.get(feld) or "").strip()
    return rows


def tracker_anzahl() -> int | None:
    """Anzahl für die Anzeige. None bei unlesbarem Tracker, damit die
    Sicherungen trotzdem erreichbar bleiben."""
    try:
        return len(lade_tracker())
    except (OSError, ValueError, csv.Error):
        return None


def speichere_tracker(rows: list[dict]):
    puffer = io.StringIO()
    felder = TRACKER_FELDER + (["Analyse-ID"] if any(r.get("Analyse-ID") for r in rows) else [])
    w = csv.DictWriter(puffer, fieldnames=felder, delimiter=";",
                       extrasaction="ignore", lineterminator="\r\n")
    w.writeheader()
    for r in rows:
        w.writerow({k: r.get(k, "") for k in felder})
    tmp = TRACKER_PFAD.with_suffix(".csv.tmp")
    with open(tmp, "w", encoding="utf-8-sig", newline="") as f:
        f.write(puffer.getvalue())
    os.replace(tmp, TRACKER_PFAD)


def followup_faellig(r: dict, heute: date | None = None) -> bool:
    """Gleiche Regel wie im Bewerbungs-Workflow: beworben, länger als
    12 Tage her, noch kein Ergebnis. Eine gespeicherte Wiedervorlage
    ("Follow-up am") bestimmt die Fälligkeit: Sie ist ab dem Datum
    fällig ("Follow-up ab"), so wie ops_summary.py es zählt. Ohne
    gültiges Datum gilt die bisherige 12-Tage-Regel."""
    heute = heute or date.today()
    if r["Status"] != "beworben" or r["Ergebnis"] or not r["Beworben am"]:
        return False
    try:
        beworben = date.fromisoformat(r["Beworben am"][:10])
    except ValueError:
        return False
    if r.get("Follow-up am"):
        try:
            return heute >= date.fromisoformat(r["Follow-up am"][:10])
        except ValueError:
            pass
    return heute > beworben + timedelta(days=followup_tage())


def dokumente_fuer(firma: str) -> list[dict]:
    """Alle Dateien in bewerbungen/ (und Interview-Briefings im
    Projektordner), deren Name die Firma enthält."""
    schluessel = _norm_firma(firma)
    if not schluessel:
        return []
    treffer = []
    for p in _alle_dokumente():
        if schluessel in _norm_firma(p.stem):
            treffer.append(_datei_info(p))
    return treffer


def _alle_dokumente() -> list[Path]:
    dateien = []
    if BEWERBUNGEN_DIR.exists():
        dateien += [p for p in BEWERBUNGEN_DIR.iterdir()
                    if p.is_file() and not p.name.startswith((".", "~$"))]
    dateien += list(BASIS.glob("Interview_Briefing_*.docx"))
    return sorted(dateien, key=lambda p: p.name.lower())


def _datei_info(p: Path) -> dict:
    st = p.stat()
    return {"name": p.name,
            "pfad": str(p.relative_to(BASIS)),
            "groesse": st.st_size,
            "geaendert": datetime.fromtimestamp(st.st_mtime)
                                 .strftime("%Y-%m-%d %H:%M")}


def tracker_api() -> dict:
    with _tracker_lock:
        alle = lade_tracker()
        stand = tracker_stand()
        _markiere_mehrfache(alle)
        rows = [r for r in alle if not ist_beispielzeile(r)]
        kalender = kalender_api(rows)
    for r in rows:
        r["faellig"] = followup_faellig(r)
        r["dokumente"] = dokumente_fuer(r["Firma"])
    return {"eintraege": rows, "stand": stand, "statuswerte": STATUSWERTE, "statuslabels": STATUS_LABEL,
            "kalender": kalender,
            "followup_tage": followup_tage(),
            "kalibrierung": pipeline_log.kalibrierung()}


def lade_aussortiert() -> list[dict]:
    """Per Ausschluss entfernte Stellen, der Grund steht in "gruende"."""
    return lade_jobs(AUSSORTIERT_PFAD)


def lade_jobs(pfad: Path | None = None) -> list[dict]:
    pfad = pfad or JOBS_PFAD
    if not pfad.exists():
        return []
    tracker_firmen = {_norm_firma(r["Firma"]) for r in lade_tracker()
                      if not ist_beispielzeile(r)}
    with open(pfad, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    jobs = []
    for i, r in enumerate(rows):
        try:
            score = int(float(r.get("Score") or 0))
        except ValueError:
            score = 0
        try:
            merkmale = praeferenzen.lese_merkmale(json.loads(r.get("Merkmale") or "{}"))
        except (ValueError, TypeError):
            merkmale = {}
        jobs.append({
            "id": i,
            "merkmale": merkmale,
            "neu": (r.get("Neu") or "").strip().upper() == "NEU",
            "score": score,
            "titel": (r.get("Titel") or "").strip(),
            "firma": (r.get("Firma") or "").strip(),
            "ort": (r.get("Ort") or "").strip(),
            "remote": (r.get("Remote") or "").strip().lower() == "ja",
            "datum": (r.get("Veröffentlicht") or "").strip(),
            "gruende": [g.strip() for g in (r.get("Gründe") or "").split("|")
                        if g.strip()],
            "link": (r.get("Link") or "").strip(),
            "quelle": (r.get("Quelle") or "").strip(),
            "ohne_text": (r.get("Text") or "").strip().lower() == "nein",
            "im_tracker": bool(fn := _norm_firma(r.get("Firma") or "")) and fn in tracker_firmen,
        })
    return jobs


def _mtime(p: Path) -> str | None:
    if not p.exists():
        return None
    return datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M")


def status_api() -> dict:
    """Kennzahlen für das Dashboard."""
    jobs = lade_jobs()
    tracker = tracker_api()["eintraege"]
    pipeline = {s: 0 for s in STATUSWERTE}
    for r in tracker:
        pipeline[r["Status"] if r["Status"] in pipeline else "vorbereitet"] += 1
    return {
        "vorname": cv_editor.lade_profil()["persoenlich"]["vorname"],
        "jobs_gesamt": len(jobs),
        "jobs_neu": sum(j["neu"] for j in jobs),
        "jobs_top": sum(j["score"] >= 50 for j in jobs),
        "jobs_neu_top": sum(j["neu"] and j["score"] >= 50 for j in jobs),
        "pipeline": pipeline,
        "bewerbungen": len(tracker),
        "faellig": [r for r in tracker if r["faellig"]],
        "letzter_lauf": _mtime(JOBS_PFAD),
        "skill_report": _mtime(BASIS / "skill_report.html"),
        "followup_tage": followup_tage(),
        "ki": {"modus": lokale_ki.ki_modus()},
        "os": plattform.os_name(),
        "agenten": ki_provider.alle_agenten_status(),
        "tasks": {k: _task_info(k) for k in TASKS},
    }


# ============================================================
# 3. HINTERGRUND-AUFGABEN (Scraping, Skill-Radar)
# ============================================================

TASKS = {
    "scout": {"titel": "Job-Scraping (job_scout.py)",
              "cmd": plattform.python_kommando("scout", PROGRAMM_DIR / "job_scout.py", PYTHON_SCOUT),
              "log": LAUF_LOG},
    "radar": {"titel": "Skill-Radar (skill_radar.py)",
              "cmd": plattform.python_kommando("radar", PROGRAMM_DIR / "skill_radar.py", PYTHON_SCOUT),
              "log": LAUFZEIT_DIR / "skill_radar.log"},
}
_laufend: dict[str, dict] = {}


def _task_info(name: str) -> dict:
    info = _laufend.get(name)
    log = TASKS[name]["log"]
    tail = ""
    progress = {}
    if log.exists():
        with open(log, encoding="utf-8", errors="replace") as f:
            zeilen = f.readlines()
            tail = "".join(zeilen[-25:])
            if name == "scout":
                progress = einrichtung.suchfortschritt(zeilen)
    if not info:
        return {"status": "bereit", "log": tail, "fortschritt": progress}
    proc = info["proc"]
    rc = proc.poll()
    return {"status": "läuft" if rc is None else
            ("fertig" if rc == 0 else f"fehler (Code {rc})"),
            "gestartet": info["gestartet"], "log": tail, "fortschritt": progress}


def starte_task(name: str) -> dict:
    if name not in TASKS:
        raise ValueError("Unbekannte Aufgabe")
    if name == "scout":
        profil = einstellungen_api()["profil"]
        hinweis = _job_scout().suchhinweis(profil) if any(profil["quellen"].values()) or not _job_scout().lade_eigene() else ""
        if hinweis:
            raise ValueError(hinweis)
    info = _laufend.get(name)
    if info and info["proc"].poll() is None:
        return {"ok": True, "hinweis": "Läuft bereits"}
    LAUFZEIT_DIR.mkdir(parents=True, exist_ok=True)
    t = TASKS[name]
    with open(t["log"], "w", encoding="utf-8") as log:
        proc = subprocess.Popen(t["cmd"], cwd=BASIS, stdout=log,
                                stderr=subprocess.STDOUT,
                                env={**os.environ, "JOBSCOUT_DATA_DIR": str(BASIS), "PYTHONIOENCODING": "utf-8"},
                                **plattform.worker_optionen())
    _laufend[name] = {"proc": proc,
                      "gestartet": datetime.now().strftime("%H:%M:%S")}
    return {"ok": True}


# ============================================================
# 4. AGENTEN-WORKFLOWS IM TERMINAL STARTEN
# ============================================================

_MAX_INLINE_PROMPT = 7000


def oeffne_agent_im_terminal(
    prompt: str,
    kennung: str,
    modus: str | None = None,
) -> dict:
    """Schreibt den Prompt sicher nach .cockpit/ und startet den gewählten
    Agenten im Terminal – oder liefert im Übergabe-/Headless-Modus die
    Prompt-Datei (bzw. einen kopierbaren Befehl) zurück."""
    LAUFZEIT_DIR.mkdir(parents=True, exist_ok=True)
    if BASIS != PROGRAMM_DIR:
        prompt = (f"Aktiver Datenordner: {BASIS}\nProgrammordner: {PROGRAMM_DIR}\n"
                  "Lies Skills, Skripte und Vorlagen im Programmordner. "
                  "Lies und schreibe Bewerbungsdaten ausschließlich im aktiven Datenordner. "
                  "Setze beim Aufruf von JobScout-Skripten JOBSCOUT_DATA_DIR auf diesen Datenordner.\n\n"
                  + prompt)
    # Kennung ist Teil des Dateinamens: auf harmlose Zeichen begrenzen.
    kennung = (re.sub(r"[^A-Za-z0-9_-]+", "_", kennung or "").strip("_")[:40]
               or "prompt")
    datei = plattform.pfad_in(
        os.path.join(LAUFZEIT_DIR, f"prompt_{kennung}_{int(time.time())}.txt"),
        LAUFZEIT_DIR,
    )
    datei.write_text(prompt, encoding="utf-8")
    rel_datei = datei.relative_to(BASIS.resolve()).as_posix()

    aktiv = modus if modus in ki_provider.MODI else ki_provider.aktiver_modus()
    cli_prompt = (
        f"Lies die Datei {rel_datei} vollständig und führe den Auftrag darin aus."
        if len(prompt) > _MAX_INLINE_PROMPT or plattform.os_name() == "windows"
        else prompt
    )
    cmd = ki_provider.baue_interaktiv_cmd(aktiv, datei, cli_prompt, cwd=BASIS)
    if cmd is None:
        return {
            "ok": True,
            "gestartet": False,
            "modus": aktiv,
            "prompt_datei": rel_datei,
            "prompt": prompt,
            "hinweis": "Prompt bereit – in Antigravity/deinen Agenten kopieren.",
        }

    ergebnis = plattform.oeffne_im_terminal(cmd, BASIS, datei)
    if ergebnis.get("gestartet"):
        return {
            "ok": True,
            "gestartet": True,
            "agent": aktiv,
            "terminal": ergebnis.get("terminal", ""),
            "prompt_datei": rel_datei,
        }
    return {
        "ok": True,
        "gestartet": False,
        "agent": aktiv,
        "befehl": ergebnis.get("befehl", ""),
        "prompt": prompt,
        "prompt_datei": rel_datei,
    }


oeffne_claude_im_terminal = oeffne_agent_im_terminal


def prompt_bewerbung(stellen: list[dict]) -> str:
    basis = (PROGRAMM_DIR / "prompt_bewerbungs_workflow.txt").read_text(
        encoding="utf-8")
    liste = "\n".join(
        f"{i}. {s.get('titel', '')} – {s.get('firma', '')} "
        f"({s.get('ort', '')}, Score {s.get('score', '?')})\n   {s.get('link', '')}"
        for i, s in enumerate(stellen, 1))
    return (
        "Ich habe im JobScout-Cockpit bereits folgende Stellen für eine "
        "Bewerbung ausgewählt:\n\n" + liste + "\n\n"
        "Die Auswahl ist damit erledigt: Überspringe das Anzeigen der "
        "Kurzliste und das Warten auf meine Auswahl. Prüfe aber trotzdem "
        "kurz die Follow-up-Erinnerungen im Tracker und ob eine dieser "
        "Firmen schon im Tracker steht. Führe anschließend für genau diese "
        "Stellen die übrigen Schritte des folgenden Workflows aus "
        "(Ausschreibung lesen, Homepage-Recherche, Lebenslauf + "
        "Anschreiben, Tracker-Eintrag):\n\n"
        "----- WORKFLOW -----\n" + basis + bewerbungs_zusatz())


WORKFLOWS = {
    "bewerbung_komplett": ("Bewerbungs-Workflow (mit Auswahl im Terminal)",
                           lambda d: (PROGRAMM_DIR / "prompt_bewerbungs_workflow.txt")
                           .read_text(encoding="utf-8")
                           + bewerbungs_zusatz(mit_auswahl=True)),
    "skill_gap": ("Skill-Gap-Analyse + Kurssuche",
                  lambda d: (PROGRAMM_DIR / "prompt_skill_gap_analyse.txt")
                  .read_text(encoding="utf-8")),
}


def bewerbungsablauf(daten: dict) -> dict:
    """Bereitet den Bewerbungsablauf aus der Stellenauswahl im Cockpit vor.

    Fällige Wiedervorlagen melden,
    Firmen aus dem Tracker überspringen und je gewählter Stelle einen
    Analysefall anlegen (bzw. den vorhandenen wiederverwenden). Die weitere
    Bearbeitung – Analyse, Lebenslauf, Anschreiben, Mappe, Tracker – läuft
    danach in der Analyse-Ansicht, im lokalen Modus ohne Claude.
    """
    stellen = daten.get("stellen") or []
    if not isinstance(stellen, list) or not stellen:
        raise ValueError("Keine Stellen ausgewählt")
    heute = date.today().isoformat()
    followups = []
    with _tracker_lock:
        rows = lade_tracker()
        followups = [{"Firma": r["Firma"], "Position": r["Position"]}
                     for r in rows if followup_faellig(r)]
    tracker_firmen = {_norm_firma(r["Firma"]) for r in rows
                      if not ist_beispielzeile(r)}
    tracker_links = {(r.get("Link") or "").strip() for r in rows
                     if not ist_beispielzeile(r)} - {""}
    faelle, uebersprungen, gesehen = [], [], set()
    for s in stellen:
        if not isinstance(s, dict):
            continue
        titel = (s.get("titel") or "").strip()
        firma = (s.get("firma") or "").strip()
        link = (s.get("link") or "").strip()
        if not titel:
            continue
        schluessel = link or f"{_norm_firma(firma)}|{titel.casefold()}"
        if schluessel in gesehen:
            continue
        gesehen.add(schluessel)
        if (firma and _norm_firma(firma) in tracker_firmen) or \
                (link and link in tracker_links):
            uebersprungen.append({"titel": titel, "firma": firma,
                                  "grund": "Bereits im Tracker"})
            continue
        try:
            r = analyse.fall_anlegen({
                "art": "job", "titel": titel, "firma": firma,
                "ort": (s.get("ort") or "").strip(), "link": link,
                "score": s.get("score"), "job_id": s.get("id")})
        except Exception as e:  # noqa: BLE001 – eine Stelle darf den Rest nicht blockieren
            uebersprungen.append({"titel": titel, "firma": firma,
                                  "grund": str(e)})
            continue
        faelle.append({"id": r["id"], "titel": titel, "firma": firma,
                       "vorhanden": bool(r.get("vorhanden"))})
    return {"ok": True, "followups": followups, "faelle": faelle,
            "uebersprungen": uebersprungen, "heute": heute,
            "naechster": faelle[0]["id"] if faelle else ""}


# ============================================================
# 5. TRACKER-AKTIONEN
# ============================================================


def _pruefe_datum(wert: str, feld: str) -> str:
    wert = (wert or "").strip()
    if not wert:
        return ""
    try:
        return date.fromisoformat(wert[:10]).isoformat()
    except ValueError as e:
        raise ValueError(f"{feld}: ungültiges Datum") from e


TRACKER_IDENTITAET = ("Firma", "Position", "Link", "Erstellt am")
# Ein Statuswechsel verändert die Bedeutung der Termine und umgekehrt.
TRACKER_STATUSGRUPPE = {"Status", "Beworben am", "Follow-up am"}


class TrackerKonflikt(ValueError):
    """Der Eintrag passt nicht mehr zu dem Stand, den das Fenster kennt.
    "details" geht an die Oberfläche: grund, felder, eintrag und stand."""

    def __init__(self, text: str, grund: str, felder=(), eintrag=None):
        super().__init__(text)
        self.details = {"grund": grund, "felder": list(felder), "eintrag": eintrag,
                        "stand": tracker_stand()}


def tracker_stand() -> str:
    """Prüfsumme der CSV. Ist sie unverändert, gelten auch die Zeilennummern."""
    try:
        return hashlib.sha256(TRACKER_PFAD.read_bytes()).hexdigest()
    except FileNotFoundError:
        return ""


def _identitaet(r: dict) -> tuple:
    """Die Analyse-ID ist eindeutig, auch nach einer Umbenennung."""
    if r.get("Analyse-ID"):
        return (r["Analyse-ID"],)
    return tuple(r.get(feld) or "" for feld in TRACKER_IDENTITAET)


def _markiere_mehrfache(rows: list[dict]):
    """Nicht unterscheidbare Einträge kennzeichnen, damit ein altes Fenster
    nicht den übrig gebliebenen Zwilling eines gelöschten Eintrags ändert."""
    anzahl = Counter(map(_identitaet, rows))
    for r in rows:
        r["mehrfach"] = anzahl[_identitaet(r)] > 1


def _finde_eintrag(rows: list[dict], daten: dict) -> int:
    """Zeile zum Ausgangsstand "basis" suchen. IDs sind Zeilenpositionen und
    können sich seit dem Laden verschoben haben."""
    basis = daten["basis"]
    treffer = [i for i, r in enumerate(rows) if _identitaet(r) == _identitaet(basis)]
    if len(treffer) > 1 or basis.get("mehrfach"):
        idx = int(daten.get("id", -1))
        if idx in treffer and daten.get("stand") == tracker_stand():
            return idx
        raise TrackerKonflikt(
            "Es gibt mehrere gleiche Einträge und der Tracker wurde inzwischen geändert. "
            "Bitte den Eintrag neu öffnen.", "mehrdeutig")
    if not treffer:
        raise TrackerKonflikt("Der Eintrag wurde inzwischen gelöscht oder umbenannt.", "weg")
    return treffer[0]


def _pruefe_basis(r: dict, daten: dict):
    """Alle Felder, die diese Aktion betrifft, müssen noch dem Ausgangsstand
    entsprechen. Haben beide Fenster denselben Wert gesetzt, ist das kein Konflikt."""
    aktion, basis = daten.get("aktion"), daten["basis"]
    neu = {}
    if aktion == "loeschen":
        felder = set(TRACKER_FELDER)
    elif aktion == "update":
        neu = {f: str(daten[f]).strip() for f in TRACKER_FELDER if f in daten}
        felder = set(neu)
        if felder & TRACKER_STATUSGRUPPE:
            felder |= TRACKER_STATUSGRUPPE
    else:
        felder = TRACKER_STATUSGRUPPE
    konflikte = [f for f in TRACKER_FELDER if f in felder
                 and r[f] != str(basis.get(f) or "").strip() and r[f] != neu.get(f)]
    if konflikte:
        raise TrackerKonflikt("Der Eintrag wurde inzwischen geändert: " + ", ".join(konflikte),
                              "geaendert", konflikte, r)


def tracker_aktion(daten: dict) -> dict:
    """"basis" ist der vollständige Eintrag, wie ihn das Fenster geladen hat,
    "stand" die zugehörige Prüfsumme. Beides schützt vor dem Überschreiben
    fremder Änderungen. Aufrufe ohne "basis" arbeiten wie bisher über die ID."""
    aktion = daten.get("aktion")
    heute = date.today().isoformat()
    with _tracker_lock:
        rows = lade_tracker()
        if aktion == "neu":
            if hinweis := datenverwaltung.tracker_hinweis(TRACKER_PFAD.parent):
                raise ValueError(hinweis)
            firma = (daten.get("Firma") or "").strip()
            if not firma:
                raise ValueError("Firma fehlt")
            status = (daten.get("Status") or "vorbereitet").strip()
            if status not in STATUSWERTE:
                raise ValueError("Ungültiger Status")
            beworben_am = _pruefe_datum(daten.get("Beworben am") or "", "Beworben am")
            follow_up_am = _pruefe_datum(daten.get("Follow-up am") or "", "Follow-up am")
            if status == "beworben":
                beworben_am = beworben_am or heute
                if not follow_up_am:
                    follow_up_am = (date.fromisoformat(beworben_am)
                                    + timedelta(days=followup_tage())).isoformat()
            neu_eintrag = {
                "Firma": firma,
                "Position": (daten.get("Position") or "").strip(),
                "Link": (daten.get("Link") or "").strip(),
                "Status": status,
                "Erstellt am": heute,
                "Beworben am": beworben_am,
                "Follow-up am": follow_up_am,
                "Ergebnis": (daten.get("Ergebnis") or "").strip(),
                "Notizen": (daten.get("Notizen") or "").strip(),
            }
            fall_id = daten.get("fall_id")
            if fall_id:
                if not isinstance(fall_id, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", fall_id):
                    raise ValueError("Ungültige Fallkennung")
                link = neu_eintrag["Link"]
                # Die Fallkennung hat Vorrang, auch wenn eine frühere Zeile denselben Link hat.
                treffer = next((r for r in rows if r.get("Analyse-ID") == fall_id), None)
                if treffer is None and link and daten.get("separat") is not True:
                    treffer = next((r for r in rows if r.get("Link") == link), None)
                if treffer is not None:
                    return {"ok": True, "eintrag": treffer, "vorhanden": True, "id": treffer["id"]}
                neu_eintrag["Analyse-ID"] = fall_id
            rows.append(neu_eintrag)
            speichere_tracker(rows)
            pipeline_log.log_uebergang(firma, neu_eintrag["Position"], "neu", status,
                                       link=neu_eintrag.get("Link", ""))
            return {"ok": True, "eintrag": neu_eintrag, "id": len(rows) - 1,
                    "followup_tage": followup_tage()}

        geprueft = isinstance(daten.get("basis"), dict)
        if geprueft:
            _markiere_mehrfache(rows)
        idx = _finde_eintrag(rows, daten) if geprueft else int(daten.get("id", -1))
        if not 0 <= idx < len(rows):
            raise ValueError("Eintrag nicht gefunden")
        r = rows[idx]
        if geprueft:
            _pruefe_basis(r, daten)
        alt_status = r.get("Status", "")
        alt_schluessel = termine.schluessel(r)
        # Ältere, noch offene Fenster schicken "pruefen" statt "basis".
        pruefen = daten.get("pruefen") or {}
        if any(r.get(feld, "") != str(wert).strip()
               for feld, wert in pruefen.items() if feld in TRACKER_FELDER):
            raise ValueError("Eintrag wurde inzwischen geändert oder gelöscht")
        if aktion == "beworben":
            # "Bewerbung bei X ist raus" aus dem Workflow-Hinweis
            r["Status"] = "beworben"
            r["Beworben am"] = heute
            r["Follow-up am"] = (date.today()
                                 + timedelta(days=followup_tage())).isoformat()
        elif aktion == "nachgefasst":
            r["Status"] = "follow-up"
            r["Follow-up am"] = heute
        elif aktion == "update":
            for feld in TRACKER_FELDER:
                if feld in daten:
                    r[feld] = str(daten[feld]).strip()
            if r["Status"] not in STATUSWERTE:
                raise ValueError("Ungültiger Status")
            if r["Status"] == "beworben" and not r["Beworben am"]:
                r["Beworben am"] = heute
                r["Follow-up am"] = (date.today()
                                     + timedelta(days=followup_tage())).isoformat()
        elif aktion == "loeschen":
            kalender_tracker_update(rows, r, alt_schluessel, loeschen=True)
            rows.pop(idx)
            speichere_tracker(rows)
            return {"ok": True}
        else:
            raise ValueError("Unbekannte Aktion")
        speichere_tracker(rows)
        kalender_tracker_update(rows, r, alt_schluessel, manuell=r.get("Status") != alt_status)
        if r.get("Status") != alt_status:
            pipeline_log.log_uebergang(
                r["Firma"], r["Position"], alt_status, r["Status"],
                link=r.get("Link", ""),
                quelle="rueckgaengig" if daten.get("rueckgaengig") else "cockpit")
        _markiere_mehrfache(rows)
        stand = tracker_stand()
    return {"ok": True, "eintrag": r, "stand": stand, "followup_tage": followup_tage()}


def _kalender_pfad():
    return TRACKER_PFAD.parent / "termine.json"


def kalender_tracker_update(rows, row, alt_schluessel, *, loeschen=False, manuell=False):
    pfad = _kalender_pfad()
    if not pfad.exists() or sum(termine.schluessel(r) == alt_schluessel for r in rows) > 1:
        return
    daten = termine.lade(pfad)
    betroffen = [t for t in daten["termine"] if termine.schluessel(t) == alt_schluessel]
    if not betroffen and not manuell and not loeschen:
        return
    if manuell or loeschen:
        daten["meldungen"] = [m for m in daten["meldungen"] if termine.schluessel(m) != alt_schluessel]
    else:
        for m in daten["meldungen"]:
            if termine.schluessel(m) == alt_schluessel:
                m.update(Firma=row["Firma"], Position=row["Position"])
    if loeschen:
        daten["termine"] = [t for t in daten["termine"] if t not in betroffen]
    else:
        for t in betroffen:
            t.update(Firma=row["Firma"], Position=row["Position"])
            if manuell:
                t["erledigt"] = list(termine.REGELN)
    termine.speichere(pfad, daten)


def _kalender_vorschlaege(daten, rows, jetzt):
    rows = [r for r in rows if not ist_beispielzeile(r)]
    vorschlaege = termine.faellige_wechsel(daten["termine"], rows, jetzt)
    vorschlaege.extend({"termin_id": t["id"], "Firma": t["Firma"], "Position": t["Position"],
                        "phase": "wiedervorlage", "alt": "beworben", "neu": "follow-up"}
                       for t in termine.wiedervorlagen(rows, followup_tage())
                       if t["datum"] <= jetzt.date().isoformat())
    return [v for v in vorschlaege if daten["regeln"][v["phase"]] != "aus"
            and v["termin_id"] not in daten["unterdrueckt"]]


def _kalender_wechsel(daten, rows, v, automatisch=False):
    row = termine.bewerbung(v, rows)
    if row is None or row["Status"] != v["alt"]:
        raise ValueError("Bewerbung wurde inzwischen geändert")
    vorher = {"Status": row["Status"], "Follow-up am": row["Follow-up am"]}
    row["Status"] = v["neu"]
    if v["phase"] == "wiedervorlage":
        row["Follow-up am"] = date.today().isoformat()
    else:
        t = next(t for t in daten["termine"] if t["id"] == v["termin_id"])
        t["erledigt"].append(v["phase"])
        if v["phase"] == "ende":
            t["zustand"] = "stattgefunden"
    speichere_tracker(rows)
    pipeline_log.log_uebergang(row["Firma"], row["Position"], vorher["Status"], row["Status"],
                               link=row.get("Link", ""), quelle="automatisch" if automatisch else "kalender")
    if automatisch:
        daten["meldungen"].append({**v, "vorher": vorher, "id": os.urandom(12).hex(),
                                   "wiedervorlage": row["Follow-up am"]})


def kalender_pruefen():
    with _tracker_lock:
        pfad = _kalender_pfad()
        daten = termine.lade(pfad)
        alle = lade_tracker()
        rows = [r for r in alle if not ist_beispielzeile(r)]
        vorschlaege = _kalender_vorschlaege(daten, rows, datetime.now())
        geaendert = False
        for v in vorschlaege:
            if daten["regeln"][v["phase"]] != "automatisch":
                continue
            row = termine.bewerbung(v, rows)
            if row is not None and row["Status"] == v["alt"]:
                # CSV immer mit sämtlichen Zeilen speichern, auch Beispielzeilen.
                _kalender_wechsel(daten, alle, v, automatisch=True)
                geaendert = True
        if geaendert:
            termine.speichere(pfad, daten)


def kalender_api(rows=None):
    rows = rows if rows is not None else [r for r in lade_tracker() if not ist_beispielzeile(r)]
    daten = termine.lade(_kalender_pfad())
    echte = [{**t, "tracker_id": r["id"]} for t in daten["termine"]
             if (r := termine.bewerbung(t, rows)) is not None]
    jetzt = datetime.now()
    return {"termine": sorted(echte + termine.wiedervorlagen(rows, followup_tage()),
                              key=lambda t: (t["datum"], t["uhrzeit"])),
            "regeln": daten["regeln"], "arten": termine.ARTEN,
            "vorschlaege": [v for v in _kalender_vorschlaege(daten, rows, jetzt)
                             if daten["regeln"][v["phase"]] == "bestätigen"],
            "meldungen": daten["meldungen"]}


def kalender_aktion(d):
    with _tracker_lock:
        pfad = _kalender_pfad()
        daten = termine.lade(pfad)
        rows = lade_tracker()
        aktion = d.get("aktion")
        alt = next((t for t in daten["termine"] if t["id"] == d.get("id")), None)
        if aktion == "speichern":
            row = termine.bewerbung(d, rows)
            if row is None or ist_beispielzeile(row):
                raise ValueError("Bewerbung nicht eindeutig gefunden")
            if d.get("id") and alt is None:
                raise ValueError("Termin nicht gefunden")
            t = termine.pruefe(d, row, alt)
            if alt:
                daten["termine"].remove(alt)
            daten["termine"].append(t)
            if (alt and t["art"] in termine.GESPRÄCHE and termine.start(t) > datetime.now()
                    and termine.start(t) != termine.start(alt) and row["Status"] == "interview"):
                # Der normale Kalenderablauf berücksichtigt die Einladungsregel.
                t["erneute_einladung"] = True
        elif aktion in ("absagen", "loeschen"):
            if alt is None:
                raise ValueError("Termin nicht gefunden")
            if aktion == "absagen":
                alt["zustand"] = "abgesagt"
            else:
                daten["termine"].remove(alt)
        elif aktion == "regeln":
            for k, v in d.get("regeln", {}).items():
                if k not in termine.REGELN or v not in ("automatisch", "bestätigen", "aus"):
                    raise ValueError("Ungültige Kalenderregel")
                daten["regeln"][k] = v
        elif aktion == "bestaetigen":
            v = next((v for v in _kalender_vorschlaege(daten, rows, datetime.now())
                      if v["termin_id"] == d.get("id") and v["phase"] == d.get("phase")), None)
            if v is None:
                raise ValueError("Dieser Wechsel ist nicht mehr fällig")
            _kalender_wechsel(daten, rows, v)
        elif aktion in ("rueckgaengig", "gelesen"):
            m = next((m for m in daten["meldungen"] if m["id"] == d.get("id")), None)
            if m is None:
                raise ValueError("Meldung nicht gefunden")
            if aktion == "rueckgaengig":
                row = termine.bewerbung(m, rows)
                # Ältere Meldungen kennen die Wiedervorlage nach dem Wechsel nicht.
                if (row is None or row["Status"] != m["neu"]
                        or row["Follow-up am"] != m.get("wiedervorlage", row["Follow-up am"])):
                    raise ValueError("Die Bewerbung wurde inzwischen geändert")
                row.update(m["vorher"])
                for t in daten["termine"]:
                    if termine.schluessel(t) == termine.schluessel(row):
                        t["erledigt"] = list(termine.REGELN)
                if m["phase"] == "wiedervorlage":
                    daten["unterdrueckt"].append(m["termin_id"])
                speichere_tracker(rows)
                pipeline_log.log_uebergang(row["Firma"], row["Position"], m["neu"], m["alt"],
                                           link=row.get("Link", ""), quelle="rueckgaengig")
            daten["meldungen"].remove(m)
        else:
            raise ValueError("Unbekannte Kalenderaktion")
        termine.speichere(pfad, daten)
    if aktion in ("speichern", "regeln"):
        kalender_pruefen()
    return {"ok": True}


def oeffne_datei(rel: str, im_finder: bool = False) -> dict:
    try:
        ziel = cv_editor.sicher_in(os.path.join(BASIS, rel), BASIS)
    except ValueError as e:
        raise ValueError("Datei nicht freigegeben") from e
    erlaubt = {p.resolve(): p.resolve() for p in _alle_dokumente()}
    erlaubt |= {p.resolve(): p.resolve() for p in BASIS.glob("kurs_empfehlungen_*.md")}
    erlaubt |= {p.resolve(): p.resolve() for p in cv_editor.UNTERLAGEN_DIR.rglob("*")
                if p.is_file()}
    erlaubt |= {BEWERBUNGEN_DIR.resolve(): BEWERBUNGEN_DIR.resolve(),
                cv_editor.UNTERLAGEN_DIR.resolve(): cv_editor.UNTERLAGEN_DIR.resolve()}
    erlaubt |= {(BASIS / n).resolve(): (BASIS / n).resolve() for n in
                ("Lebenslauf_Master.docx", "CV_Marc_Pönisch.pdf",
                 "jobs_report.html", "skill_report.html",
                 "bewerbungen_tracker.csv", "jobs_ranked.csv")}
    # Interview-Workspace: genau die Zustandsdatei, die der Tab anbietet
    erlaubt |= {(BASIS / "interview" / "coaching_state.md").resolve():
                (BASIS / "interview" / "coaching_state.md").resolve()}
    # Nur kanonische Pfade aus der Freigabeliste weiterreichen – nie die
    # Anfrage selbst an einen Prozess.
    ziel = erlaubt.get(ziel)
    if ziel is None or not ziel.exists():
        raise ValueError("Datei nicht freigegeben")
    return plattform.oeffne_pfad(ziel, im_finder)


def dokumente_api() -> dict:
    gruppen: dict[str, list] = {}
    for p in _alle_dokumente():
        m = re.match(r"(Lebenslauf|Anschreiben|Interview_Briefing)_+(.+)",
                     p.stem)
        firma = m.group(2).replace("_", " ") if m else "Sonstiges"
        info = _datei_info(p)
        info["typ"] = m.group(1).replace("_", "-") if m else "Datei"
        gruppen.setdefault(firma, []).append(info)
    kurse = [_datei_info(p) | {"inhalt": p.read_text(encoding="utf-8")}
             for p in sorted(BASIS.glob("kurs_empfehlungen_*.md"),
                             reverse=True)]
    stamm = [_datei_info(BASIS / n) for n in
             ("Lebenslauf_Master.docx", "CV_Marc_Pönisch.pdf")
             if (BASIS / n).exists()]
    return {"gruppen": gruppen, "kurse": kurse, "stamm": stamm}


# ============================================================
# 6. EINSTELLUNGEN (Suchprofil, Scoring, Skills, Bewerbung)
# ============================================================

EINSTELLUNGEN_PFAD = BASIS / "einstellungen.json"
KI_STANDARD = {
    "modus": "claude",   # claude | codex | opencode | gemini | custom | handoff | lokal | aus
    "modell": "",
    "custom_cmd": "",
    "custom_interactive_cmd": "",
}
BEWERBUNG_STANDARD = {
    "followup_tage": FOLLOWUP_TAGE,
    "min_score": 50,          # Kurzliste im kompletten Workflow
    "max_stellen": 15,
    "tonfall": "anzeige",     # anzeige | foermlich | locker
    "sprache": "deutsch",     # deutsch | anzeige
    "zusatz": "",             # eigene Anweisungen für Lebenslauf/Anschreiben
}
# Keyword -> Punkte; Schlüssel frei wählbar
FREIE_DICTS = {"titel_keywords", "text_keywords", "malus_keywords",
               "titel_malus_keywords"}
# Werden gegen kleingeschriebenen Text gematcht
KLEIN_LISTEN = {"blacklist", "lokale_orte", "firmen_blacklist"}
_einstellungen_lock = threading.Lock()
_score_lock = threading.Lock()


def _job_scout():
    """Importiert job_scout für Standardwerte und Scoring. requests wird
    dabei nur beim Abrufen der APIs gebraucht, nicht für die Bewertung."""
    try:
        import requests  # noqa: F401
    except ImportError:
        sys.modules.setdefault("requests", types.ModuleType("requests"))
    if str(PROGRAMM_DIR) not in sys.path:
        sys.path.insert(0, str(PROGRAMM_DIR))
    import job_scout
    return job_scout


def _skill_radar():
    _job_scout()
    import skill_radar
    return skill_radar


def _kopie(x):
    return json.loads(json.dumps(x))


def _gespeichert() -> dict:
    if not EINSTELLUNGEN_PFAD.exists():
        return {}
    try:
        return json.loads(EINSTELLUNGEN_PFAD.read_text(encoding="utf-8"))
    except ValueError:
        return {}


def _mische(standard: dict, ueber: dict | None) -> dict:
    out = _kopie(standard)
    for k, v in (ueber or {}).items():
        if k in out:
            out[k] = v
    return out


def followup_tage() -> int:
    wert = (_gespeichert().get("bewerbung") or {}).get("followup_tage")
    return wert if isinstance(wert, int) and wert > 0 else FOLLOWUP_TAGE


def bewerbungs_zusatz(mit_auswahl: bool = False) -> str:
    """Hängt abweichende Bewerbungs-Einstellungen an die Claude-Prompts."""
    b = _mische(BEWERBUNG_STANDARD, _gespeichert().get("bewerbung"))
    zeilen = []
    if mit_auswahl and (b["min_score"], b["max_stellen"]) != (50, 15):
        zeilen.append(f"Zeige in der Kurzliste neue Stellen ab Score "
                      f"{b['min_score']}, maximal die besten {b['max_stellen']}.")
    if b["tonfall"] == "foermlich":
        zeilen.append("Schreibe das Anschreiben unabhängig vom Ton der Anzeige "
                      "klassisch-förmlich und sachlich.")
    elif b["tonfall"] == "locker":
        zeilen.append("Schreibe das Anschreiben unabhängig vom Ton der Anzeige "
                      "eher direkt, persönlich und locker (weiterhin Sie-Form, "
                      "außer die Anzeige duzt).")
    if b["sprache"] == "anzeige":
        zeilen.append("Verfasse Lebenslauf und Anschreiben in der Sprache der "
                      "Stellenanzeige (z. B. Englisch bei englischer Anzeige).")
    if b["zusatz"].strip():
        zeilen.append("Zusätzliche Vorgaben von mir: " + b["zusatz"].strip())
    stammdaten = cv_editor.workflow_hinweis()
    if not zeilen:
        return stammdaten
    return ("\n\n----- MEINE EINSTELLUNGEN (gehen dem Workflow vor) -----\n"
            + "\n".join(f"* {z}" for z in zeilen) + stammdaten)


def _validiere(neu, standard, name: str = ""):
    """Prüft einen Wert gegen den Typ des Standardwerts."""
    if isinstance(standard, bool):
        if not isinstance(neu, bool):
            raise ValueError(f"{name}: ja/nein erwartet")
        return neu
    if isinstance(standard, int):
        if isinstance(neu, bool) or not isinstance(neu, (int, float)):
            raise ValueError(f"{name}: Zahl erwartet")
        return int(neu)
    if isinstance(standard, str):
        if not isinstance(neu, str):
            raise ValueError(f"{name}: Text erwartet")
        return neu.strip()[:2000]
    if isinstance(standard, list):
        if not isinstance(neu, list):
            raise ValueError(f"{name}: Liste erwartet")
        out = []
        for x in neu:
            t = str(x).strip()
            if name in KLEIN_LISTEN:
                t = t.lower()
            if t and t not in out:
                out.append(t)
        return out
    if isinstance(standard, dict):
        if not isinstance(neu, dict):
            raise ValueError(f"{name}: Objekt erwartet")
        if name in FREIE_DICTS:
            out = {}
            for k, v in neu.items():
                kw = str(k).strip().lower()
                if kw:
                    out[kw] = max(-100, min(100, _validiere(v, 0, f"{name}.{kw}")))
            return out
        return {k: _validiere(neu.get(k, standard[k]), standard[k], k)
                for k in standard}
    raise ValueError(f"{name}: unbekannter Typ")


def einstellungen_api() -> dict:
    js, sr = _job_scout(), _skill_radar()
    with _einstellungen_lock:
        g = _gespeichert()
        startprofil, startregeln = js.startwerte(g, BASIS)
        profil = praeferenzen.lade_praeferenzen(BASIS / "praeferenzen.json")
    return {
        "profil": _mische(startprofil, g.get("profil")),
        "score_regeln": _mische(startregeln, g.get("score_regeln")),
        "praeferenzen": profil,
        "skill_status": _mische(sr.STANDARD_STATUS, g.get("skill_status")),
        "bewerbung": _mische(BEWERBUNG_STANDARD, g.get("bewerbung")),
        "ki": _mische(KI_STANDARD, g.get("ki")),
        "standard": {
            "profil": js.startwerte({})[0],
            "score_regeln": js.startwerte({})[1],
            "praeferenzen": praeferenzen.standard(),
            "skill_status": sr.STANDARD_STATUS,
            "bewerbung": BEWERBUNG_STANDARD,
            "ki": KI_STANDARD,
        },
        "skill_katalog": {k: list(v) for k, v in
                          sr.mische_katalog(g.get("skill_katalog_eigen")).items()},
        "skill_katalog_eigen": g.get("skill_katalog_eigen") or {},
        "skill_katalog_standard": sr.STANDARD_KATALOG,
        "angepasst": bool(g),
    }


def _pruefe_einstellungen(daten: dict) -> dict:
    js, sr = _job_scout(), _skill_radar()
    eigen = _pruefe_katalog(daten.get("skill_katalog_eigen") or {},
                            sr.STANDARD_KATALOG)
    alle_skills = {s for v in sr.mische_katalog(eigen).values() for s in v}
    js_profil, js_regeln = js.startwerte(_gespeichert(), BASIS)
    out = {
        "profil": _validiere(daten.get("profil", {}), js_profil),
        "score_regeln": _validiere(daten.get("score_regeln", {}),
                                   js_regeln),
        "skill_status": _validiere(daten.get("skill_status", {}),
                                   sr.STANDARD_STATUS),
        "bewerbung": _validiere(daten.get("bewerbung", {}), BEWERBUNG_STANDARD),
        "ki": _validiere(daten.get("ki", {}), KI_STANDARD),
    }
    for k in ("vorhanden", "weiterbildung"):
        out["skill_status"][k] = [s for s in out["skill_status"][k]
                                  if s in alle_skills]
    if out["score_regeln"]["frische_tage"] < 1:
        raise ValueError("Frische-Zeitraum muss mindestens 1 Tag sein")
    b = out["bewerbung"]
    if b["tonfall"] not in ("anzeige", "foermlich", "locker"):
        raise ValueError("Ungültiger Tonfall")
    if b["sprache"] not in ("deutsch", "anzeige"):
        raise ValueError("Ungültige Sprache")
    b["followup_tage"] = max(1, min(90, b["followup_tage"]))
    b["max_stellen"] = max(1, min(50, b["max_stellen"]))
    k = out["ki"]
    if k["modus"] not in lokale_ki.MODI:
        raise ValueError(
            "KI-Modus: " + ", ".join(lokale_ki.MODI) + " erwartet"
        )
    # Beim Wechsel auf Lokal muss die Einrichtung nachweislich bereit sein.
    if (k["modus"] == "lokal"
            and ((_gespeichert().get("ki") or {}).get("modus") != "lokal")):
        lokale_ki.pruefe_bereit()
    if eigen:
        out["skill_katalog_eigen"] = eigen
    return out


def _pruefe_katalog(eigen, standard: dict) -> dict:
    """Eigene Skills: {Kategorie: {Skill: [Synonyme]}}. Synonyme werden
    kleingeschrieben; ohne Synonym zählt der Skill-Name selbst."""
    if not isinstance(eigen, dict):
        raise ValueError("Skill-Katalog: Objekt erwartet")
    vorhanden = {s.lower() for v in standard.values() for s in v}
    out: dict = {}
    for kat, skills in eigen.items():
        kat = str(kat).strip()[:60]
        if not kat or not isinstance(skills, dict):
            continue
        for name, syn in skills.items():
            name = str(name).strip()[:60]
            if not name or name.lower() in vorhanden:
                continue
            liste = []
            for x in (syn if isinstance(syn, list) else []):
                t = str(x).strip().lower()[:60]
                if t and t not in liste:
                    liste.append(t)
            out.setdefault(kat, {})[name] = liste or [name.lower()]
            vorhanden.add(name.lower())
    return out


def speichere_einstellungen(daten: dict) -> dict:
    sauber = _pruefe_einstellungen(daten)
    # Nur die automatisch erzeugten Titelwerte nachführen. Benutzergewichte behalten.
    bisher = _gespeichert()
    vorher = (bisher.get("profil") or {}).get("suchbegriffe", [])
    automatisch = {wort.lower(): 25 for wort in vorher}
    if (not sauber["score_regeln"]["text_keywords"] and
            sauber["score_regeln"]["titel_keywords"] == automatisch):
        sauber["score_regeln"]["titel_keywords"] = {
            wort.lower(): 25 for wort in sauber["profil"]["suchbegriffe"]
        }
    profil = (praeferenzen.pruefe_praeferenzen(daten["praeferenzen"])
              if "praeferenzen" in daten else None)
    with _einstellungen_lock:
        wirksames_profil = profil if profil is not None else praeferenzen.lade_praeferenzen(BASIS / "praeferenzen.json")
        regeln = praeferenzen.erzeuge_regeln(wirksames_profil, sauber["score_regeln"])
        if praeferenzen.remote_ausschluesse(regeln):
            sauber["profil"]["remote_suche"] = False
        tmp = EINSTELLUNGEN_PFAD.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(sauber, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8")
        os.replace(tmp, EINSTELLUNGEN_PFAD)
        if profil is not None:
            pfad = BASIS / "praeferenzen.json"
            if profil != praeferenzen.lade_praeferenzen(pfad):
                praeferenzen.speichere_praeferenzen(profil, pfad)
    return {"ok": True}


def setze_einstellungen_zurueck() -> dict:
    with _einstellungen_lock:
        if EINSTELLUNGEN_PFAD.exists():
            os.replace(EINSTELLUNGEN_PFAD, EINSTELLUNGEN_PFAD.with_suffix(".json.bak"))
        pfad = BASIS / "praeferenzen.json"
        if pfad.exists():
            os.replace(pfad, pfad.with_suffix(".json.bak"))
        # Ein expliziter Reset gilt auch bei bestehenden Suchergebnissen.
        profil, regeln = _job_scout().startwerte({})
        tmp = EINSTELLUNGEN_PFAD.with_suffix(".json.tmp")
        tmp.write_text(json.dumps({"profil": profil, "score_regeln": regeln}), encoding="utf-8")
        os.replace(tmp, EINSTELLUNGEN_PFAD)
    return {"ok": True}


def suchprofil_abgleich(daten: dict) -> dict:
    js = _job_scout()
    suchprofil = _validiere(daten.get("profil", {}), js.STANDARD_PROFIL)
    legacy = _validiere(daten.get("score_regeln", {}), js.STANDARD_SCORE_REGELN)
    regeln = praeferenzen.erzeuge_regeln(daten.get("praeferenzen", {}), legacy)
    eingabe = str(daten.get("eingabe", ""))[:120].strip()
    vorschlaege = praeferenzen.suchprofil_vorschlaege(suchprofil, regeln)
    return {"konflikte": praeferenzen.finde_konflikte(suchprofil, regeln),
            "eingabe_konflikte": praeferenzen.finde_konflikte({"suchbegriffe": [eingabe]}, regeln) if eingabe else [],
            "remote_ausschluesse": praeferenzen.remote_ausschluesse(regeln),
            "vorschlaege": vorschlaege}


_einrichtung_lock = threading.Lock()
_einrichtung_import_lock = threading.Lock()


def _einrichtung_zustand():
    pfad = LAUFZEIT_DIR / "einrichtung.json"
    if isinstance(einrichtung.lies(pfad), dict):
        return einrichtung.laden(pfad)
    bestand = einrichtung.bestandsnutzer(cv_editor.lade_profil(), cv_editor.lade_lebenslauf(),
                                       lade_jobs() or lade_aussortiert())
    zustand = einrichtung.standard(bestand)
    zustand["tracker_basis"] = ["\n".join(r.get(k, "") for k in ("Firma", "Position", "Erstellt am"))
                                for r in lade_tracker() if not ist_beispielzeile(r)]
    return zustand


def _einrichtung_antwort(zustand):
    upload = zustand["upload_name"] if (LAUFZEIT_DIR / "einrichtung_cv.json").exists() else None
    modus = (_gespeichert().get("ki") or {}).get("modus")
    if modus not in lokale_ki.MODI:
        modus = lokale_ki.ki_modus() if zustand["bestandsnutzer"] else "aus"
    return {**einrichtung.oeffentlich(zustand, upload, JOBS_PFAD.exists()), "ki_modus": modus}


def einrichtung_api():
    with _einrichtung_lock:
        return _einrichtung_antwort(_einrichtung_zustand())


def _einrichtung_einstellungen(zustand):
    einstellungen = einstellungen_api()
    if not zustand["bestandsnutzer"] and not (_gespeichert().get("ki") or {}).get("modus"):
        einstellungen["ki"]["modus"] = "aus"
    return einstellungen


def _einrichtung_liste(wert):
    if not isinstance(wert, list) or len(wert) > 100 or any(
            not isinstance(w, str) or not w.strip() or len(w.strip()) > 120 for w in wert):
        raise ValueError("Bitte höchstens 100 Begriffe mit höchstens 120 Zeichen angeben")
    return list(dict.fromkeys(w.strip() for w in wert))


def _einrichtung_positiv(p, gruppe, begriffe):
    werte = p["gruppen"][gruppe]
    fein = p["handwerte"].get(gruppe, {})
    for wort in list(werte):
        wert = werte[wort] if werte[wort] == "ausschluss" else fein.get(wort, werte[wort])
        if type(wert) is int and wert > 0 and wort not in begriffe:
            werte.pop(wort)
            fein.pop(wort, None)
    for wort in begriffe:
        wert = werte.get(wort, 0)
        effektiv = wert if wert == "ausschluss" else fein.get(wort, wert)
        if not isinstance(effektiv, int) or effektiv <= 0:
            werte[wort] = 20
            fein.pop(wort, None)


def _einrichtung_schritt_speichern(zustand, schritt, werte):
    if schritt == 2:
        profil = cv_editor.lade_profil()
        for gruppe, keys in (("persoenlich", ("vorname", "nachname")),
                             ("kontakt", ("email", "telefon", "ort")),
                             ("beruf", ("gehaltswunsch",))):
            for k in keys:
                if k in werte:
                    if not isinstance(werte[k], str):
                        raise ValueError("Ungültiger Profiltext")
                    profil[gruppe][k] = werte[k]
        if "wunschrollen" in werte:
            profil["beruf"]["wunschrollen"] = _einrichtung_liste(werte["wunschrollen"])
        if "kurzprofil" in werte:
            if not isinstance(werte["kurzprofil"], str):
                raise ValueError("Ungültiges Kurzprofil")
            profil["kurzprofil"] = werte["kurzprofil"]
        cv_editor.speichere_profil(profil)
    elif schritt == 3:
        e = _einrichtung_einstellungen(zustand)
        p = e["praeferenzen"]
        for gruppe, key in (("titel", "titel"), ("ort", "orte")):
            if key in werte:
                _einrichtung_positiv(p, gruppe, _einrichtung_liste(werte[key]))
        modelle = werte.get("arbeitsmodell", {})
        if not isinstance(modelle, dict) or set(modelle) - {"Vor Ort", "Hybrid", "100 % Remote"}:
            raise ValueError("Ungültiges Arbeitsmodell")
        for modell, wert in modelle.items():
            p["gruppen"]["arbeitsmodell"][modell] = wert
            p["handwerte"].get("arbeitsmodell", {}).pop(modell, None)
        if "umkreis_km" in werte:
            p["umkreis_km"] = werte["umkreis_km"]
        if "gehalt_wunsch" in werte:
            p["gehalt"]["wunsch"] = werte["gehalt_wunsch"]
        if "no_gos" in werte:
            p["no_gos"] = _einrichtung_liste(werte["no_gos"])
        p["aktiv"] = bool(p["aktiv"] or p["no_gos"] or p["firmen"] or p["gehalt"]["wunsch"]
                           or p["gehalt"]["untergrenze"] or any(
                               v != 0 for g in p["gruppen"].values() for v in g.values()))
        e["praeferenzen"] = praeferenzen.pruefe_praeferenzen(p)
        speichere_einstellungen(e)
    elif schritt == 4:
        e = _einrichtung_einstellungen(zustand)
        profil = e["profil"]
        if "suchbegriffe" in werte:
            profil["suchbegriffe"] = _einrichtung_liste(werte["suchbegriffe"])
        if "ort" in werte:
            if not isinstance(werte["ort"], str):
                raise ValueError("Ungültiger Suchort")
            profil["ort"] = werte["ort"][:120].strip()
        if "umkreis_km" in werte:
            if type(werte["umkreis_km"]) is not int or not 0 <= werte["umkreis_km"] <= 500:
                raise ValueError("Umkreis muss zwischen 0 und 500 km liegen")
            profil["umkreis_km"] = werte["umkreis_km"]
        if "remote_suche" in werte:
            if type(werte["remote_suche"]) is not bool:
                raise ValueError("Ungültiger Remote-Schalter")
            profil["remote_suche"] = werte["remote_suche"]
        if "quellen" in werte:
            profil["quellen"] = _validiere(werte["quellen"], _job_scout().STANDARD_PROFIL["quellen"])
        hinweis = _job_scout().suchhinweis(profil)
        if hinweis:
            raise ValueError(hinweis)
        regeln = praeferenzen.erzeuge_regeln(e["praeferenzen"], e["score_regeln"])
        remote_gesperrt = bool(praeferenzen.remote_ausschluesse(regeln))
        if not any(aktiv and (q != "himalayas" or not remote_gesperrt) for q, aktiv in profil["quellen"].items()):
            raise ValueError("Bitte mindestens eine verfügbare Suchquelle auswählen")
        speichere_einstellungen(e)
    elif schritt == 5:
        e = _einrichtung_einstellungen(zustand)
        if werte.get("modus") not in lokale_ki.MODI:
            raise ValueError("Bitte einen KI-Modus wählen oder später entscheiden")
        e["ki"]["modus"] = werte["modus"]
        speichere_einstellungen(e)


def einrichtung_aktion(daten):
    aktion = daten.get("aktion")
    pfad = LAUFZEIT_DIR / "einrichtung.json"
    upload_pfad = LAUFZEIT_DIR / "einrichtung_cv.json"
    if aktion == "cv_auslesen":
        if not _einrichtung_import_lock.acquire(blocking=False):
            raise ValueError("Ein Lebenslauf-Import läuft bereits")
        try:
            with _einrichtung_lock:
                zustand = _einrichtung_zustand()
                if einrichtung.schritt_pruefen(zustand, daten) != 5:
                    raise ValueError("Wähle die KI erst in Schritt 5")
                upload = einrichtung.lies(upload_pfad)
                if not isinstance(upload, dict):
                    raise ValueError("Bitte zuerst einen Lebenslauf auswählen")
                modus = daten.get("modus")
                if modus in ("aus", "handoff") or modus not in lokale_ki.MODI:
                    raise ValueError("Für den direkten Import wird ein verfügbarer KI-Modus benötigt")
                _einrichtung_schritt_speichern(zustand, 5, {"modus": modus})
                zustand["entwuerfe"]["5"] = {"modus": modus}
                einrichtung.speichere(pfad, zustand)
            return cv_editor.importiere_pdfs({"dateien": [upload]})
        finally:
            _einrichtung_import_lock.release()
    with _einrichtung_lock:
        zustand = _einrichtung_zustand()
        if aktion in ("cv_upload", "cv_entfernen"):
            schritt = einrichtung.schritt_pruefen(zustand, daten)
            if schritt not in (2, 5):
                raise ValueError("Lebenslauf-Datei kann in Schritt 2 oder 5 bearbeitet werden")
            if aktion == "cv_upload" and schritt == 2:
                zustand["upload_name"] = einrichtung.upload_speichern(upload_pfad, daten)
            elif aktion == "cv_entfernen":
                upload_pfad.unlink(missing_ok=True)
                zustand["upload_name"] = None
            else:
                raise ValueError("Bitte die Datei in Schritt 2 auswählen")
            einrichtung.speichere(pfad, zustand)
        else:
            neu = einrichtung.fortschritt(_kopie(zustand), daten)
            if (aktion in ("weiter", "ueberspringen", "pausieren") and zustand["schritt"] == 1
                    and not zustand["bestandsnutzer"] and not (_gespeichert().get("ki") or {}).get("modus")):
                _einrichtung_schritt_speichern(zustand, 5, {"modus": "aus"})
            if aktion == "weiter":
                _einrichtung_schritt_speichern(zustand, zustand["schritt"], daten.get("werte", {}))
            elif aktion == "ueberspringen" and zustand["schritt"] == 5 and not zustand["bestandsnutzer"]:
                _einrichtung_schritt_speichern(zustand, 5, {"modus": "aus"})
            einrichtung.speichere(pfad, neu)
            zustand = neu
        return _einrichtung_antwort(zustand)


def aktuelle_score_regeln() -> dict:
    js = _job_scout()
    with _einstellungen_lock:
        g = _gespeichert()
        legacy = _mische(js.startwerte(g, BASIS)[1], g.get("score_regeln"))
        profil = praeferenzen.lade_praeferenzen(BASIS / "praeferenzen.json")
    return praeferenzen.erzeuge_regeln(profil, legacy)


def _bewertbare_jobs(js, neu_keys: set[str] | None = None) -> list:
    """Gelistete, aussortierte und eigene Stellen + Beschreibung aus jobs_gesehen.db.

    neu_keys: Stellen, die in diesem Lauf als neu erkannt wurden. Eigene Stellen
    ohne CSV-Zeile würden ihren NEU-Status sonst beim ersten Ranking verlieren.
    """
    neu_keys = neu_keys or set()
    beschreibungen = {}
    db = BASIS / "jobs_gesehen.db"
    if db.exists():
        con = sqlite3.connect(str(db))
        try:
            beschreibungen = dict(con.execute(
                "SELECT key, COALESCE(beschreibung, '') FROM gesehen"))
        finally:
            con.close()
    behalten = js.lade_behalten(BEHALTEN_PFAD)
    eigene = {j.key: j for j in js.lade_eigene(EIGENE_PFAD)}
    jobs = []
    gesehen_keys = set()
    for d in lade_jobs() + lade_aussortiert():
        j = js.Job(titel=d["titel"], firma=d["firma"], ort=d["ort"],
                   veroeffentlicht=d["datum"], url=d["link"], quelle=d["quelle"],
                   remote=d["remote"], **d.get("merkmale", {}))
        if j.key in eigene:
            # Eigene Stelle ist maßgeblich: korrigierte Metadaten, Quelle und
            # Text aus eigene_stellen.json gewinnen gegen die alte CSV-Zeile.
            j = eigene[j.key]
            j.beschreibung = j.beschreibung or beschreibungen.get(j.key, "")
        else:
            j.beschreibung = beschreibungen.get(j.key, "")
        j.neu = d["neu"]
        j.behalten = j.key in behalten
        gesehen_keys.add(j.key)
        jobs.append((j, d))
    for k, ej in eigene.items():
        if k not in gesehen_keys:
            ej.neu = ej.neu or k in neu_keys
            ej.behalten = k in behalten
            jobs.append((ej, {}))
    return jobs


def _bewerte(regeln: dict, neu_keys: set[str] | None = None) -> list:
    js = _job_scout()
    paare = _bewertbare_jobs(js, neu_keys)
    for j, _ in paare:
        js.score_job(j, regeln)
    return paare


def scoring_prueflauf(daten: dict) -> dict:
    js = _job_scout()
    gespeicherte_regeln = aktuelle_score_regeln()
    legacy = _validiere(daten.get("score_regeln", gespeicherte_regeln), js.STANDARD_SCORE_REGELN)
    profil = daten.get("praeferenzen", gespeicherte_regeln["praeferenzen"])
    regeln = praeferenzen.erzeuge_regeln(profil, legacy)
    urteile = daten.get("urteile", {})
    if (not isinstance(urteile, dict) or len(urteile) > 12
            or any(not isinstance(k, str) or type(v) is not bool for k, v in urteile.items())):
        raise ValueError("Bitte höchstens zwölf Stellen mit passt/passt nicht bewerten")
    jobs = [j for j, _ in _bewerte(regeln)]
    return scoring_pruefung.pruefe(jobs, regeln, js.score_job, urteile)


def vorschau(daten: dict) -> dict:
    js = _job_scout()
    regeln = _validiere(daten.get("score_regeln", {}), js.STANDARD_SCORE_REGELN)
    profil = daten.get("praeferenzen", praeferenzen.lade_praeferenzen(BASIS / "praeferenzen.json"))
    regeln = praeferenzen.erzeuge_regeln(profil, regeln)
    # Vergleichsbasis: gespeicherte Regeln, ebenfalls heute bewertet. So
    # zeigt die Vorschau nur den Effekt der Änderung (nicht z. B. den
    # inzwischen weggefallenen Frische-Bonus).
    basis = _bewerte(aktuelle_score_regeln())
    paare = [(j, {"score": b.score}) for (j, _), (b, _) in
             zip(_bewerte(regeln), basis)]
    def info(j, d):
        return {"titel": j.titel, "firma": j.firma, "ort": j.ort,
                "score": j.score, "alt": d["score"], "neu": j.neu,
                "gruende": j.score_gruende}
    gueltig = [(j, d) for j, d in paare if j.score >= 0]
    top = sorted(gueltig, key=lambda p: p[0].score, reverse=True)[:8]
    bewegt = sorted(gueltig, key=lambda p: p[0].score - p[1]["score"])
    return {
        "gesamt": len(paare),
        "top_vorher": sum(d["score"] >= 50 for _, d in paare),
        "ausgeschlossen_vorher": sum(d["score"] < 0 for _, d in paare),
        "top_nachher": sum(j.score >= 50 for j, _ in gueltig),
        "ausgeschlossen": sum(j.score < 0 for j, _ in paare),
        "top": [info(*p) for p in top],
        "aufsteiger": [info(*p) for p in reversed(bewegt[-5:])
                       if p[0].score > p[1]["score"]],
        "absteiger": [info(*p) for p in bewegt[:5]
                      if p[0].score < p[1]["score"]],
    }


def neu_bewerten(neu_keys: set[str] | None = None) -> dict:
    """Bewertet die vorhandenen Stellen mit den gespeicherten Regeln neu
    und schreibt jobs_ranked.csv + jobs_report.html (ohne neue Suche)."""
    js = _job_scout()
    regeln = aktuelle_score_regeln()
    paare = _bewerte(regeln, neu_keys)
    relevant = sorted((j for j, _ in paare if j.score >= 0),
                      key=lambda j: j.score, reverse=True)
    with _tracker_lock:
        js.schreibe_csv(relevant, str(JOBS_PFAD))
        js.schreibe_csv([j for j, _ in paare if j.score < 0], str(AUSSORTIERT_PFAD))
        js.schreibe_html(relevant, str(BASIS / "jobs_report.html"))
    return {"ok": True, "bewertet": len(relevant),
            "ausgeschlossen": len(paare) - len(relevant)}


def stelle_behalten(daten: dict) -> dict:
    """Hebt den Ausschluss für eine einzelne Stelle dauerhaft auf."""
    js = _job_scout()
    titel, firma = daten.get("titel"), daten.get("firma")
    if not any(j["titel"] == titel and j["firma"] == firma
               for j in lade_aussortiert()):
        raise ValueError("Diese Stelle ist nicht mehr unter den aussortierten")
    key = js.Job(titel=titel, firma=firma, ort="", veroeffentlicht="",
                 url="", quelle="").key
    with _tracker_lock:
        alle = sorted(js.lade_behalten(BEHALTEN_PFAD) | {key})
        tmp = BEHALTEN_PFAD.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(alle, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8")
        os.replace(tmp, BEHALTEN_PFAD)
    return neu_bewerten()


# ============================================================
# 7. HTTP-SERVER
# ============================================================

STATISCH = {
    "/": (APP_DIR / "index.html", "text/html; charset=utf-8"),
    "/app.css": (APP_DIR / "app.css", "text/css; charset=utf-8"),
    "/app.js": (APP_DIR / "app.js", "application/javascript; charset=utf-8"),
    "/kalender.js": (APP_DIR / "kalender.js", "application/javascript; charset=utf-8"),
    "/einrichtung.js": (APP_DIR / "einrichtung.js", "application/javascript; charset=utf-8"),
    "/praeferenzen.js": (APP_DIR / "praeferenzen.js", "application/javascript; charset=utf-8"),
    "/einstellungen.js": (APP_DIR / "einstellungen.js",
                          "application/javascript; charset=utf-8"),
    "/lebenslauf.js": (APP_DIR / "lebenslauf.js",
                       "application/javascript; charset=utf-8"),
    "/analyse.js": (APP_DIR / "analyse.js",
                    "application/javascript; charset=utf-8"),
    "/formulieren.js": (APP_DIR / "formulieren.js",
                        "application/javascript; charset=utf-8"),
    **{f"/fonts/{p.name}": (p, "font/woff2")
       for p in sorted((APP_DIR / "fonts").glob("*.woff2"))},
    "/report/jobs": (BASIS / "jobs_report.html", "text/html; charset=utf-8"),
    "/report/skills": (BASIS / "skill_report.html", "text/html; charset=utf-8"),
}


class Handler(BaseHTTPRequestHandler):
    server_version = "JobScoutCockpit/1.0"

    def log_message(self, fmt, *args):  # ruhige Konsole
        if "/api/" in (args[0] if args else ""):
            return
        sys.stderr.write("[cockpit] " + fmt % args + "\n")

    # --- Hilfen ---
    def _host_ok(self) -> bool:
        host = (self.headers.get("Host") or "").split(":")[0]
        return host in ("127.0.0.1", "localhost")

    def _json(self, daten, code: int = 200):
        body = json.dumps(daten, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _datei(self, pfad: Path, typ: str):
        if not pfad.exists():
            self._json({"fehler": f"{pfad.name} existiert noch nicht"}, 404)
            return
        st = pfad.stat()
        etag = f'"{st.st_mtime_ns:x}-{st.st_size:x}"'
        if pfad.suffix == ".woff2":
            cache = "public, max-age=86400"
        elif pfad.parent == BASIS:
            cache = "no-store"
        else:
            cache = "no-cache"
        if cache != "no-store" and self.headers.get("If-None-Match") == etag:
            self.send_response(304)
            self.send_header("ETag", etag)
            self.send_header("Cache-Control", cache)
            self.end_headers()
            return
        body = pfad.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(body)))
        if cache != "no-store":
            self.send_header("ETag", etag)
        self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(body)

    # --- GET ---
    def do_GET(self):
        with datenzugriff():
            self._get()

    def _get(self):
        if not self._host_ok():
            return self._json({"fehler": "Host nicht erlaubt"}, 403)
        url = urlparse(self.path)
        try:
            if url.path in STATISCH:
                return self._datei(*STATISCH[url.path])
            if url.path == "/api/einrichtung":
                return self._json(einrichtung_api())
            if url.path == "/api/status":
                return self._json(status_api())
            if url.path == "/api/jobs":
                return self._json({"jobs": lade_jobs(),
                                   "aussortiert": lade_aussortiert(),
                                   "stand": _mtime(JOBS_PFAD)})
            if url.path == "/api/kalender.ics":
                with _tracker_lock:
                    body = termine.ics(kalender_api()["termine"])
                self.send_response(200)
                self.send_header("Content-Type", "text/calendar; charset=utf-8")
                self.send_header("Content-Disposition", 'attachment; filename="jobscout.ics"')
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if url.path == "/api/tracker":
                return self._json(tracker_api())
            if url.path == "/api/dokumente":
                return self._json(dokumente_api())
            if url.path == "/api/skill_gap":
                return self._json(skill_gap.uebersicht())
            if url.path == "/api/freigabe":
                return self._json(freigabe.pruefe())
            if url.path == "/api/einstellungen":
                return self._json(einstellungen_api())
            if url.path == "/api/datensicherung":
                return self._json({"datenordner": str(BASIS),
                                   "projektstart": BASIS == plattform.programm_ordner(),
                                   "desktop": bool(os.environ.get("JOBSCOUT_DESKTOP_BASIS")),
                                   "eintraege": tracker_anzahl(),
                                   "tracker_hinweis": datenverwaltung.tracker_hinweis(BASIS),
                                   "update_ziel": str(datenverwaltung.update_ziel(BASIS)),
                                   "sicherungen": datenverwaltung.liste(BASIS)})
            if url.path == "/api/ki/status":
                return self._json(lokale_ki.status())
            if url.path == "/api/agent/status":
                return self._json({
                    "aktiv": ki_provider.aktiver_modus(),
                    "agenten": ki_provider.alle_agenten_status(),
                })
            if url.path == "/api/cv":
                return self._json(cv_editor.cv_api())
            if url.path == "/api/unterlagen":
                return self._json(unterlagen.unterlagen_api())
            if url.path == "/api/analyse":
                return self._json(analyse.uebersicht())
            if url.path == "/api/interview":
                q = parse_qs(url.query)
                return self._json(interview_coach.uebersicht(
                    q.get("firma", [""])[0], q.get("position", [""])[0]))
            if url.path == "/api/interview/chat":
                q = parse_qs(url.query)
                return self._json(interview_coach.chat_uebersicht(
                    q.get("firma", [""])[0], q.get("position", [""])[0]))
            if url.path == "/api/analyse/fall":
                return self._json(analyse.fall_lesen(
                    parse_qs(url.query).get("id", [""])[0]))
            if url.path == "/api/analyse/download":
                rel = parse_qs(url.query).get("pfad", [""])[0]
                body, typ = analyse.download(rel)
                self.send_response(200)
                self.send_header("Content-Type", typ)
                self.send_header("Content-Length", str(len(body)))
                # Dateiname für den Header auf harmlose Zeichen begrenzen –
                # keine Steuerzeichen, kein Response-Splitting.
                name = re.sub(r"[^\w.\- ]+", "_", Path(rel).name) or "datei"
                self.send_header("Content-Disposition", "attachment; filename*=UTF-8''"
                                 + quote(name).replace("\r", "").replace("\n", ""))
                self.end_headers()
                return self.wfile.write(body)
            if url.path.startswith("/datei/"):
                from urllib.parse import unquote
                body, typ = cv_editor.datei_lesen(unquote(url.path[7:]))
                self.send_response(200)
                self.send_header("Content-Type", typ)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                return self.wfile.write(body)
            if url.path == "/api/formulieren":
                return self._json(cv_formulieren.uebersicht())
            if url.path == "/api/formulieren/entwurf":
                return self._json(cv_formulieren.entwurf_lesen(
                    parse_qs(url.query).get("id", [""])[0]))
            if url.path == "/api/task":
                name = parse_qs(url.query).get("name", [""])[0]
                return self._json(_task_info(name) if name in TASKS
                                  else {"fehler": "unbekannt"})
            self._json({"fehler": "Nicht gefunden"}, 404)
        except Exception as e:  # noqa: BLE001 – Fehler an die UI melden
            self._json({"fehler": str(e)}, 500)

    # --- POST ---
    def do_POST(self):
        with datenzugriff(exklusiv=urlparse(self.path).path == "/api/datensicherung"):
            self._post()

    def _post(self):
        if not self._host_ok() or self.headers.get("X-JobScout") != "1":
            return self._json({"fehler": "Nicht erlaubt"}, 403)
        laenge = int(self.headers.get("Content-Length") or 0)
        if laenge > 40 * 1024 * 1024:
            return self._json({"fehler": "Anfrage zu groß"}, 413)
        try:
            daten = json.loads(self.rfile.read(laenge) or b"{}")
        except json.JSONDecodeError:
            return self._json({"fehler": "Ungültiges JSON"}, 400)
        pfad = urlparse(self.path).path
        try:
            if pfad.startswith("/api/analyse/"):
                return self._json(analyse.aktion(pfad[len("/api/analyse/"):],
                                                 daten))
            if pfad.startswith("/api/formulieren/"):
                return self._json(cv_formulieren.aktion(
                    pfad[len("/api/formulieren/"):], daten))
            if pfad == "/api/kalender":
                return self._json(kalender_aktion(daten))
            if pfad == "/api/tracker":
                return self._json(tracker_aktion(daten))
            if pfad == "/api/bewerbungsablauf":
                return self._json(bewerbungsablauf(daten))
            if pfad == "/api/skill_gap/erzeugen":
                return self._json(skill_gap.erzeuge_empfehlungen(daten))
            if pfad == "/api/task":
                return self._json(starte_task(daten.get("name", "")))
            if pfad == "/api/einstellungen":
                return self._json(speichere_einstellungen(daten))
            if pfad == "/api/datensicherung":
                return self._json(datensicherung_aktion(daten))
            if pfad == "/api/ki/status":
                return self._json(lokale_ki.status())
            if pfad == "/api/ki/start":
                return self._json(lokale_ki.starte_ollama())
            if pfad == "/api/ki/download":
                return self._json(lokale_ki.starte_download())
            if pfad == "/api/profil":
                return self._json(cv_editor.speichere_profil(daten))
            if pfad == "/api/cv":
                return self._json(cv_editor.speichere_lebenslauf(daten))
            if pfad == "/api/cv/import":
                return self._json(cv_editor.importiere_pdfs(daten))
            if pfad == "/api/cv/vorschau":
                return self._json(cv_editor.vorschau_pdf(daten))
            if pfad == "/api/cv/pdf":
                return self._json(cv_editor.exportiere_pdf(daten))
            if pfad == "/api/unterlagen/upload":
                return self._json(cv_editor.lade_hoch(daten))
            if pfad == "/api/unterlagen/loeschen":
                return self._json(cv_editor.loesche_datei(daten))
            if pfad == "/api/unterlagen/auslesen":
                return self._json(cv_editor.zertifikat_auslesen(daten))
            if pfad == "/api/nachweise":
                return self._json(unterlagen.speichere_nachweise(daten))
            if pfad == "/api/nachweise/auswerten":
                return self._json(unterlagen.nachweis_auswerten(daten))
            if pfad == "/api/mappe":
                return self._json(unterlagen.baue_mappe(daten))
            if pfad == "/api/praeferenzen/vorschlaege":
                eingabe = str(daten.get("eingabe", ""))[:120]
                return self._json({"vorschlaege": begriffe.vorschlaege(eingabe)})
            if pfad == "/api/einrichtung":
                return self._json(einrichtung_aktion(daten))
            if pfad == "/api/einstellungen/suchprofil_abgleich":
                return self._json(suchprofil_abgleich(daten))
            if pfad == "/api/einstellungen/scoring_pruefung":
                return self._json(scoring_prueflauf(daten))
            if pfad == "/api/einstellungen/vorschau":
                return self._json(vorschau(daten))
            if pfad == "/api/jobs/behalten":
                return self._json(stelle_behalten(daten))
            if pfad == "/api/stellen/import/vorbereiten":
                return self._json(stellen_import.vorbereiten(daten))
            if pfad == "/api/stellen/import/pruefen":
                return self._json(stellen_import.pruefe_eintraege(daten))
            if pfad == "/api/stellen/import/verfeinern":
                return self._json(stellen_import.verfeinern_mit_ki(daten))
            if pfad == "/api/stellen/import/speichern":
                return self._json(stellen_import.speichere_stellen(daten))
            if pfad == "/api/einstellungen/neu_bewerten":
                return self._json(neu_bewerten())
            if pfad == "/api/einstellungen/zuruecksetzen":
                return self._json(setze_einstellungen_zurueck())
            if pfad == "/api/oeffnen":
                return self._json(oeffne_datei(daten.get("pfad", ""),
                                               bool(daten.get("finder"))))
            if pfad in ("/api/agent/bewerbung", "/api/claude/bewerbung"):
                stellen = daten.get("stellen") or []
                if not stellen:
                    raise ValueError("Keine Stellen ausgewählt")
                return self._json(oeffne_agent_im_terminal(
                    prompt_bewerbung(stellen),
                    "bewerbung",
                    modus=daten.get("modus") or None,
                ))
            if pfad == "/api/interview/start":
                return self._json(interview_coach.starte(daten, oeffne_agent_im_terminal))
            if pfad == "/api/interview/erledigt":
                return self._json(interview_coach.erledigt(daten))
            if pfad == "/api/interview/profil":
                return self._json(interview_coach.sync_ins_profil(daten))
            if pfad == "/api/interview/chat":
                return self._json(interview_coach.chat_senden(daten))
            if pfad == "/api/interview/chat/uebernehmen":
                return self._json(interview_coach.chat_uebernehmen(daten))
            if pfad == "/api/interview/chat/leeren":
                return self._json(interview_coach.chat_leeren(daten))
            if pfad in ("/api/agent/workflow", "/api/claude/workflow"):
                name = daten.get("name", "")
                if name not in WORKFLOWS:
                    raise ValueError("Unbekannter Workflow")
                return self._json(oeffne_agent_im_terminal(
                    WORKFLOWS[name][1](daten),
                    name,
                    modus=daten.get("modus") or None,
                ))
            self._json({"fehler": "Nicht gefunden"}, 404)
        except ki_provider.HandoffErforderlich as e:
            rel_prompt_datei = ""
            if e.prompt_datei is not None:
                try:
                    rel_prompt_datei = (
                        e.prompt_datei.resolve().relative_to(BASIS.resolve()).as_posix()
                    )
                except ValueError:
                    rel_prompt_datei = e.prompt_datei.name
            self._json({
                "fehler": "Handoff-Modus aktiv: Prompt erstellt und in deinen Agenten übernehmen.",
                "handoff": True,
                "prompt_datei": rel_prompt_datei,
                "prompt": e.prompt,
            }, 409)
        except TrackerKonflikt as e:
            self._json({"fehler": str(e), "konflikt": e.details}, 409)
        except subprocess.CalledProcessError as e:
            msg = (e.stderr or b"").decode("utf-8", "replace").strip()
            self._json({"fehler": f"Start fehlgeschlagen: {msg or e}"}, 500)
        except Exception as e:  # noqa: BLE001
            self._json({"fehler": str(e)}, 400)


class CockpitServer(ThreadingHTTPServer):
    """Beim Schließen dürfen bereits laufende Anfragen fertig schreiben."""

    daemon_threads = False
    allow_reuse_port = False

    def server_bind(self):
        if plattform.os_name() == "windows":
            self.allow_reuse_address = False
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def server_erstellen(port=PORT, *, freier_port=False, version=None):
    BASIS.mkdir(parents=True, exist_ok=True)
    if version:
        datenverwaltung.vor_versionswechsel(BASIS, version)
    LAUFZEIT_DIR.mkdir(parents=True, exist_ok=True)
    try:
        return CockpitServer(("127.0.0.1", port), Handler)
    except OSError as exc:
        belegt = exc.errno == errno.EADDRINUSE or getattr(exc, "winerror", None) in (10048, 10013)
        if not freier_port or not belegt:
            raise
        return CockpitServer(("127.0.0.1", 0), Handler)


def kalender_loop(stop):
    while not stop.is_set():
        try:
            with datenzugriff():
                kalender_pruefen()
        except Exception as exc:
            print(f"Kalenderprüfung fehlgeschlagen: {exc}", file=sys.stderr)
        stop.wait(60)


def tasks_abwarten():
    for info in list(_laufend.values()):
        info["proc"].wait()


def main():
    server = server_erstellen(version=os.environ.get("JOBSCOUT_APP_VERSION"))
    url = f"http://127.0.0.1:{server.server_port}"
    print(f"JobScout Cockpit läuft auf {url}  (Strg+C beendet)")
    if "--kein-browser" not in sys.argv:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    stop = threading.Event()
    kalender = threading.Thread(target=kalender_loop, args=(stop,), daemon=True)
    kalender.start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nBeendet.")
    finally:
        stop.set()
        server.server_close()
        kalender.join()


if __name__ == "__main__":
    main()
