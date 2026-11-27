#!/usr/bin/env python3
"""Kurzfassung des JobScout-Betriebsstands.

Liest nur lokale Dateien und schreibt nichts:

    bewerbungen_tracker.csv   Pipeline
    jobs_ranked.csv           aktueller Suchlauf
    jobs_gesehen.db           Archiv und Skill-Radar
    skill_gap_kurse.csv       Kursliste zu den Lücken

Aufruf aus dem Projektordner:

    python3 ops_summary.py
    python3 ops_summary.py --min-score 70 --limit 8
"""

from __future__ import annotations

import argparse
import csv
import sqlite3
from collections import Counter
from datetime import date, datetime
from pathlib import Path

BASIS = Path(__file__).resolve().parent
TRACKER = BASIS / "bewerbungen_tracker.csv"
JOBS = BASIS / "jobs_ranked.csv"
KURSE = BASIS / "skill_gap_kurse.csv"
DB = BASIS / "jobs_gesehen.db"

STATUS_REIHENFOLGE = (
    "vorbereitet",
    "beworben",
    "follow-up",
    "interview",
    "angebot",
    "absage",
)
BEISPIEL_MARKER = ("zeile löschen", "beispielzeile")
FOLLOWUP_NACH_TAGEN = 7
VORBEREITET_ALT_NACH_TAGEN = 14


def lies_csv(pfad: Path) -> list[dict[str, str]]:
    if not pfad.exists():
        return []
    with pfad.open(newline="", encoding="utf-8-sig") as datei:
        return list(csv.DictReader(datei, delimiter=";"))


def parse_datum(wert: str) -> date | None:
    wert = (wert or "").strip()
    if not wert:
        return None
    for fmt in ("%Y-%m-%d", "%d.%m.%Y"):
        try:
            return datetime.strptime(wert[:10], fmt).date()
        except ValueError:
            continue
    return None


def score_von(job: dict[str, str]) -> int:
    try:
        return int((job.get("Score") or "").strip())
    except ValueError:
        return -1


def erste_zahl(wert: str) -> int | None:
    zahl = ""
    for zeichen in wert or "":
        if zeichen.isdigit():
            zahl += zeichen
        elif zahl:
            break
    return int(zahl) if zahl else None


def ist_beispiel(zeile: dict[str, str]) -> bool:
    text = " ".join(
        zeile.get(feld, "") for feld in ("Firma", "Position", "Notizen")
    ).lower()
    return any(marker in text for marker in BEISPIEL_MARKER)


def alter_tage(seit: date | None, heute: date) -> int | None:
    if seit is None:
        return None
    return (heute - seit).days


def datei_stand(pfad: Path) -> str:
    if not pfad.exists():
        return "fehlt"
    geaendert = datetime.fromtimestamp(pfad.stat().st_mtime)
    return geaendert.strftime("%Y-%m-%d %H:%M")


def kuerzen(text: str, laenge: int) -> str:
    text = " ".join((text or "").split())
    if len(text) <= laenge:
        return text
    return text[: laenge - 1].rstrip() + "…"


def pipeline(heute: date) -> tuple[list[str], list[dict[str, str]]]:
    zeilen = [z for z in lies_csv(TRACKER) if not ist_beispiel(z)]
    zeilen_ausgabe: list[str] = []
    if not TRACKER.exists():
        return ["  Datei fehlt."], []
    if not zeilen:
        return ["  Keine echten Bewerbungen (Beispielzeilen ausgenommen)."], []

    status = Counter((z.get("Status") or "").strip().lower() or "(leer)" for z in zeilen)
    teile = []
    gesehen = set()
    for name in STATUS_REIHENFOLGE:
        if status[name]:
            teile.append(f"{name} {status[name]}")
            gesehen.add(name)
    for name, anzahl in status.most_common():
        if name not in gesehen:
            teile.append(f"{name} {anzahl}")
    zeilen_ausgabe.append("  " + " · ".join(teile))

    for zeile in zeilen:
        stand = (zeile.get("Status") or "").strip().lower()
        erstellt = parse_datum(zeile.get("Erstellt am", ""))
        beworben = parse_datum(zeile.get("Beworben am", ""))
        followup = parse_datum(zeile.get("Follow-up am", ""))
        tage_erstellt = alter_tage(erstellt, heute)
        if stand == "vorbereitet" and tage_erstellt is not None and tage_erstellt >= VORBEREITET_ALT_NACH_TAGEN:
            zeilen_ausgabe.append(
                f"  offen seit {tage_erstellt} Tagen: {zeile.get('Firma', '').strip()}"
                f" — {kuerzen(zeile.get('Position', ''), 60)}"
            )
        faellig = False
        grund = ""
        if stand in {"beworben", "follow-up"}:
            if followup is not None and followup <= heute:
                faellig = True
                grund = f"Follow-up war am {followup.isoformat()}"
            elif followup is None and beworben is not None:
                tage = alter_tage(beworben, heute)
                if tage is not None and tage >= FOLLOWUP_NACH_TAGEN:
                    faellig = True
                    grund = f"beworben vor {tage} Tagen, kein Follow-up-Datum"
        if faellig:
            zeilen_ausgabe.append(
                f"  Follow-up fällig: {zeile.get('Firma', '').strip()} ({grund})"
            )
    return zeilen_ausgabe, zeilen


def naechste_stellen(min_score: int, limit: int) -> list[str]:
    jobs = [
        job for job in lies_csv(JOBS)
        if (job.get("Neu") or "").strip().upper() == "NEU" and score_von(job) >= min_score
    ]
    if not JOBS.exists():
        return ["  Datei fehlt. Zuerst python3 job_scout.py ausführen."]
    if not jobs:
        return [f"  Keine neuen Stellen mit Score ≥ {min_score}."]

    def sortierkey(job: dict[str, str]) -> tuple[int, int, str]:
        remote = 1 if (job.get("Remote") or "").strip().lower() == "ja" else 0
        return (score_von(job), remote, job.get("Veröffentlicht") or "")

    jobs.sort(key=sortierkey, reverse=True)
    remote = sum(1 for job in jobs if (job.get("Remote") or "").strip().lower() == "ja")
    ausgabe = [
        f"  {len(jobs)} neue Stellen mit Score ≥ {min_score}, davon {remote} remote."
    ]
    for job in jobs[:limit]:
        remote_mark = "remote" if (job.get("Remote") or "").strip().lower() == "ja" else "ortgebunden/unklar"
        ausgabe.append(
            f"  {score_von(job):>3}  {kuerzen(job.get('Titel', ''), 42):<42}  "
            f"{kuerzen(job.get('Firma', ''), 28):<28}  {remote_mark}"
        )
        ausgabe.append(f"       {job.get('Link', '').strip()}")
    rest = len(jobs) - limit
    if rest > 0:
        ausgabe.append(f"  … und {rest} weitere. Schwelle mit --min-score anheben oder --limit erhöhen.")
    return ausgabe


def markt() -> list[str]:
    jobs = lies_csv(JOBS)
    if not jobs:
        return ["  Keine Stellen im aktuellen Lauf."]
    scores = [score_von(job) for job in jobs if score_von(job) >= 0]
    neu = sum(1 for job in jobs if (job.get("Neu") or "").strip().upper() == "NEU")
    remote = sum(1 for job in jobs if (job.get("Remote") or "").strip().lower() == "ja")
    baender = Counter()
    for wert in scores:
        if wert >= 80:
            baender["80–100"] += 1
        elif wert >= 50:
            baender["50–79"] += 1
        else:
            baender["unter 50"] += 1
    quellen = Counter((job.get("Quelle") or "(leer)").strip() for job in jobs)
    monate = Counter((job.get("Veröffentlicht") or "")[:7] for job in jobs if job.get("Veröffentlicht"))
    durchschnitt = round(sum(scores) / len(scores), 1) if scores else 0
    quellen_text = ", ".join(f"{name} {anzahl}" for name, anzahl in quellen.most_common())
    monat_text = ", ".join(f"{name} {anzahl}" for name, anzahl in monate.most_common(3))
    return [
        f"  {len(jobs)} Stellen im Lauf, {neu} davon neu, {remote} als remote markiert.",
        f"  Score-Schnitt {durchschnitt}. Bänder: "
        + ", ".join(f"{name} {baender[name]}" for name in ("80–100", "50–79", "unter 50")),
        f"  Quellen: {quellen_text}",
        f"  Veröffentlichungsmonate: {monat_text}",
    ]


def archiv_und_radar() -> list[str]:
    if not DB.exists():
        return ["  jobs_gesehen.db fehlt."]
    with sqlite3.connect(DB) as con:
        gesehen = con.execute("SELECT COUNT(*) FROM gesehen").fetchone()[0]
        hoch = con.execute(
            "SELECT COUNT(*) FROM gesehen WHERE score >= 80"
        ).fetchone()[0]
        daten = [
            row[0]
            for row in con.execute(
                "SELECT DISTINCT datum FROM radar_snapshot ORDER BY datum"
            )
        ]
        ausgabe = [f"  {gesehen} bereits gesehene Stellen, {hoch} davon mit Score ≥ 80."]
        if not daten:
            ausgabe.append("  Kein Skill-Radar-Schnappschuss.")
            return ausgabe
        aktuell = daten[-1]
        vorher = daten[-2] if len(daten) > 1 else None
        aktuell_map = dict(con.execute(
            "SELECT skill, anteil FROM radar_snapshot WHERE datum = ? ORDER BY anteil DESC",
            (aktuell,),
        ))
        vorher_map = {}
        if vorher:
            vorher_map = dict(con.execute(
                "SELECT skill, anteil FROM radar_snapshot WHERE datum = ?",
                (vorher,),
            ))
    ausgabe.append(f"  Skill-Radar vom {aktuell}: Anteil der Anzeigen, die den Skill nennen.")
    for skill, anteil in list(aktuell_map.items())[:8]:
        if skill in vorher_map:
            delta = round(anteil - vorher_map[skill], 1)
            trend = f"{delta:+.1f} Pp. seit {vorher}"
        else:
            trend = "neu"
        ausgabe.append(f"  {anteil:5.1f}%  {skill:<32}  {trend}")
    return ausgabe


def lernen() -> list[str]:
    kurse = lies_csv(KURSE)
    if not KURSE.exists():
        return ["  Datei fehlt."]
    if not kurse:
        return ["  Keine Kurszeilen."]

    def schluessel(zeile: dict[str, str]) -> tuple[int, int, str]:
        haeufigkeit = erste_zahl(zeile.get("Häufigkeit_in_Anzeigen", "")) or 0
        kosten = (zeile.get("Kosten") or "").lower()
        kostenlos = 1 if kosten.startswith("kostenlos") else 0
        return (haeufigkeit, kostenlos, zeile.get("Lücke", ""))

    kurse.sort(key=schluessel, reverse=True)
    ausgabe = []
    for zeile in kurse[:5]:
        haeufigkeit = zeile.get("Häufigkeit_in_Anzeigen", "").strip() or "ohne Zahl"
        ausgabe.append(
            f"  {kuerzen(zeile.get('Lücke', ''), 42):<42}  "
            f"in Anzeigen: {kuerzen(haeufigkeit, 28)}"
        )
        ausgabe.append(
            f"       {kuerzen(zeile.get('Empfohlener_Kurs', ''), 70)}"
            f" · {kuerzen(zeile.get('Dauer', ''), 28)}"
        )
    return ausgabe


def bericht(min_score: int, limit: int) -> str:
    heute = date.today()
    pipeline_zeilen, _ = pipeline(heute)
    bloecke = [
        ("Stand", [
            f"  Heute {heute.isoformat()}",
            f"  Pipeline   {datei_stand(TRACKER)}   {TRACKER.name}",
            f"  Suchlauf   {datei_stand(JOBS)}   {JOBS.name}",
            f"  Archiv     {datei_stand(DB)}   {DB.name}",
            f"  Kurse      {datei_stand(KURSE)}   {KURSE.name}",
        ]),
        ("Pipeline", pipeline_zeilen),
        (f"Neue Stellen ab Score {min_score}", naechste_stellen(min_score, limit)),
        ("Markt im letzten Lauf", markt()),
        ("Archiv und Skill-Radar", archiv_und_radar()),
        ("Lernliste, häufigste Lücken zuerst", lernen()),
    ]
    teile = [f"JobScout  Betriebsstand  {heute.isoformat()}", ""]
    for titel, zeilen in bloecke:
        teile.append(titel)
        teile.extend(zeilen)
        teile.append("")
    return "\n".join(teile).rstrip() + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="JobScout-Betriebsstand aus den lokalen Dateien.")
    parser.add_argument("--min-score", type=int, default=70, help="Untergrenze für die Aktionsliste (Standard 70)")
    parser.add_argument("--limit", type=int, default=8, help="Wie viele Stellen die Aktionsliste zeigt (Standard 8)")
    args = parser.parse_args()
    print(bericht(args.min_score, args.limit), end="")


if __name__ == "__main__":
    main()
