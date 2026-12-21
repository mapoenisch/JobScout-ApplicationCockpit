"""Lokale Kalenderdaten und deterministische Vorschläge für Pipeline-Wechsel."""
from datetime import datetime, date, time, timedelta, timezone
from pathlib import Path
import json
import os
import uuid

ARTEN = ("Telefonat", "Interview", "Probearbeiten", "Frist", "Rückmeldung zugesagt", "Sonstiges")
REGELN = {
    "einladung": "automatisch",
    "beginn": "automatisch",
    "ende": "bestätigen",
    "wiedervorlage": "bestätigen",
}
GESPRÄCHE = ("Interview",)


def lade(pfad: Path) -> dict:
    if pfad.exists():
        daten = json.loads(pfad.read_text(encoding="utf-8"))
    else:
        daten = {}
    return {"termine": daten.get("termine", []),
            "regeln": {**REGELN, **daten.get("regeln", {})},
            "meldungen": daten.get("meldungen", []),
            "unterdrueckt": daten.get("unterdrueckt", [])}


def speichere(pfad: Path, daten: dict):
    tmp = pfad.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(daten, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, pfad)


def schluessel(r: dict) -> tuple[str, str]:
    return (r.get("Firma", "").strip().casefold(), r.get("Position", "").strip().casefold())


def bewerbung(term: dict, rows: list[dict]) -> dict | None:
    treffer = [r for r in rows if schluessel(r) == schluessel(term)]
    return treffer[0] if len(treffer) == 1 else None


def pruefe(daten: dict, row: dict, alt: dict | None = None) -> dict:
    art = daten.get("art")
    if art not in ARTEN:
        raise ValueError("Ungültige Terminart")
    datum = date.fromisoformat(daten.get("datum", ""))
    uhrzeit = time.fromisoformat(daten.get("uhrzeit", ""))
    if uhrzeit.tzinfo or uhrzeit.second or uhrzeit.microsecond:
        raise ValueError("Bitte eine lokale Uhrzeit in Stunden und Minuten eingeben")
    dauer = int(daten.get("dauer", 60))
    if not 1 <= dauer <= 1440:
        raise ValueError("Dauer muss zwischen 1 und 1440 Minuten liegen")
    alt = alt or {}
    term = {"id": alt.get("id", uuid.uuid4().hex), "Firma": row["Firma"],
            "Position": row["Position"], "art": art, "datum": datum.isoformat(),
            "uhrzeit": uhrzeit.strftime("%H:%M"), "dauer": dauer,
            **{k: str(daten.get(k) or "").strip()[:2000] for k in ("ort", "kontakt", "notiz")},
            "zustand": "geplant", "erledigt": []}
    if all(term[k] == alt.get(k) for k in ("art", "datum", "uhrzeit", "dauer", "Firma", "Position")):
        term["erledigt"] = alt.get("erledigt", [])
        term["zustand"] = alt.get("zustand", "geplant")
        if alt.get("erneute_einladung"):
            term["erneute_einladung"] = True
    return term


def start(term: dict) -> datetime:
    return datetime.fromisoformat(f"{term['datum']}T{term['uhrzeit']}")


def faellige_wechsel(termine: list[dict], bewerbungen: list[dict], jetzt: datetime) -> list[dict]:
    """Je Bewerbung höchstens ein Wechsel, unter Berücksichtigung alter Termine."""
    result = []
    jetzt = jetzt.replace(tzinfo=None)
    for r in bewerbungen:
        status = r.get("Status")
        gespr = sorted((t for t in termine if t.get("art") in GESPRÄCHE
                       and t.get("zustand") == "geplant" and bewerbung(t, bewerbungen) is r),
                      key=start)
        for t in gespr:
            fertig = t.get("erledigt", [])
            phase = ziel = None
            if (status in ("beworben", "follow-up", "entscheidung offen") or
                    (status == "vorbereitet" and start(t) >= jetzt) or
                    (status == "interview" and t.get("erneute_einladung"))) and "einladung" not in fertig:
                phase, ziel = "einladung", "eingeladen"
            elif status == "eingeladen" and start(t).date() <= jetzt.date() and "beginn" not in fertig:
                phase, ziel = "beginn", "interview"
            elif status == "interview" and start(t) + timedelta(minutes=t["dauer"]) <= jetzt and "ende" not in fertig:
                # Ein zukünftiges/weiteres Gespräch wird erst nach Bestätigung relevant.
                phase, ziel = "ende", "entscheidung offen"
            if phase:
                result.append({"termin_id": t["id"], "Firma": r["Firma"], "Position": r["Position"],
                               "phase": phase, "alt": status, "neu": ziel})
                break
    return result


def wiedervorlagen(rows: list[dict], tage: int) -> list[dict]:
    result = []
    for r in rows:
        if r.get("Status") != "beworben" or r.get("Ergebnis") or not r.get("Beworben am"):
            continue
        try:
            datum = date.fromisoformat(r.get("Follow-up am") or "")
        except ValueError:
            try:
                datum = date.fromisoformat(r["Beworben am"]) + timedelta(days=tage + 1)
            except ValueError:
                continue
        kennung = uuid.uuid5(uuid.NAMESPACE_URL, repr((schluessel(r), datum.isoformat()))).hex
        result.append({"id": "wiedervorlage-" + kennung, "Firma": r["Firma"], "Position": r["Position"],
                       "art": "Wiedervorlage", "datum": datum.isoformat(), "uhrzeit": "", "dauer": 0,
                       "zustand": "geplant", "tracker_id": r["id"]})
    return result


def _ics_text(wert: str) -> str:
    return str(wert).replace("\\", "\\\\").replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\\n").replace(";", "\\;").replace(",", "\\,")


def _falten(zeile: str) -> str:
    teile = [""]
    for zeichen in zeile:
        if len((teile[-1] + zeichen).encode("utf-8")) > 75:
            teile.append(" ")
        teile[-1] += zeichen
    return "\r\n".join(teile)


def ics(termine: list[dict], jetzt: datetime | None = None) -> bytes:
    stamp = (jetzt or datetime.now(timezone.utc)).astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//JobScout//Kalender//DE", "CALSCALE:GREGORIAN"]
    for t in termine:
        if t.get("zustand") == "abgesagt":
            continue
        lines += ["BEGIN:VEVENT", f"UID:{t['id']}@jobscout", f"DTSTAMP:{stamp}",
                  "SUMMARY:" + _ics_text(f"{t['art']} – {t['Firma']}")]
        if t.get("uhrzeit"):
            beginn = start(t).astimezone(timezone.utc)
            ende = beginn + timedelta(minutes=t["dauer"])
            lines += ["DTSTART:" + beginn.strftime("%Y%m%dT%H%M%SZ"), "DTEND:" + ende.strftime("%Y%m%dT%H%M%SZ")]
        else:
            lines += ["DTSTART;VALUE=DATE:" + t["datum"].replace("-", "")]
        lines += ["LOCATION:" + _ics_text(t.get("ort", "")),
                  "DESCRIPTION:" + _ics_text("\n".join(filter(None, (t.get("Position"), t.get("kontakt"), t.get("notiz"))))),
                  "END:VEVENT"]
    return ("\r\n".join(map(_falten, lines)) + "\r\nEND:VCALENDAR\r\n").encode("utf-8")
