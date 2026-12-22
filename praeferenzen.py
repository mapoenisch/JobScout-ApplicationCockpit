"""Persönliches Scoring ohne KI. Unbekannte Merkmale bleiben neutral."""
from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

import begriffe
import plattform

PFAD = plattform.arbeits_ordner() / "praeferenzen.json"
GRUPPEN = {
    "titel": 35, "taetigkeiten": 25, "branche": 10,
    "arbeitsmodell": 12, "ort": 8, "arbeitszeit": 10,
    "vertrag": 10, "erfahrung": 10, "gehalt": 10,
}
MERKMALE = ("gehalt_min", "gehalt_max", "gehalt_geschaetzt", "arbeitsmodell",
            "arbeitszeit", "vertrag", "branche", "erfahrung", "buerotage", "stunden",
            "suchort", "entfernung_km")


def standard() -> dict:
    return {
        "aktiv": False, "gruppen": {g: {} for g in GRUPPEN if g != "gehalt"},
        "deckel": dict(GRUPPEN), "handwerte": {}, "no_gos": [], "firmen": [],
        "remote_ort_egal": True, "umkreis_km": 25, "max_buerotage": None,
        "stunden_min": None, "stunden_max": None,
        "gehalt": {"wunsch": 0, "untergrenze": 0, "spielraum": 0,
                   "untergrenze_wert": -10},
    }


def _zahl(wert, minimum, maximum, optional=False):
    if optional and wert is None:
        return None
    if type(wert) is not int or not minimum <= wert <= maximum:
        raise ValueError(f"Erwartet wird eine ganze Zahl zwischen {minimum} und {maximum}")
    return wert


def _text(wert):
    if not isinstance(wert, str) or not wert.strip() or len(wert.strip()) > 120:
        raise ValueError("Ein Präferenzbegriff muss 1 bis 120 Zeichen enthalten")
    return wert.strip()


def _gewicht(wert):
    return wert if wert == "ausschluss" else _zahl(wert, -20, 20)


def pruefe_praeferenzen(daten: dict) -> dict:
    if not isinstance(daten, dict):
        raise ValueError("Ungültige Präferenzen")
    out = standard()
    for key in ("aktiv", "remote_ort_egal"):
        wert = daten.get(key, out[key])
        if type(wert) is not bool:
            raise ValueError("Ungültiger Schalter")
        out[key] = wert
    gruppen = daten.get("gruppen", {})
    if not isinstance(gruppen, dict):
        raise ValueError("Ungültige Präferenzgruppen")
    for g, eintraege in gruppen.items():
        if g not in out["gruppen"] or not isinstance(eintraege, dict) or len(eintraege) > 100:
            raise ValueError("Ungültige Präferenzgruppe")
        out["gruppen"][g] = {_text(k): _gewicht(v) for k, v in eintraege.items()}
    handwerte = daten.get("handwerte", {})
    deckel = daten.get("deckel", {})
    if not isinstance(handwerte, dict) or not isinstance(deckel, dict):
        raise ValueError("Ungültige Feinwerte")
    for g, werte in handwerte.items():
        if g not in out["gruppen"] or not isinstance(werte, dict):
            raise ValueError("Ungültige manuelle Präferenzgruppe")
        out["handwerte"][g] = {_text(k): _zahl(v, -20, 20) for k, v in werte.items()
                                 if k in out["gruppen"][g]}
    for g in GRUPPEN:
        out["deckel"][g] = _zahl(deckel.get(g, GRUPPEN[g]), 0, 100)
    for key in ("no_gos", "firmen"):
        liste = daten.get(key, [])
        if not isinstance(liste, list) or len(liste) > 100:
            raise ValueError("Ungültige Ausschlussliste")
        out[key] = list(dict.fromkeys(_text(k) for k in liste))
    out["umkreis_km"] = _zahl(daten.get("umkreis_km", 25), 0, 500)
    out["max_buerotage"] = _zahl(daten.get("max_buerotage"), 0, 5, True)
    for key in ("stunden_min", "stunden_max"):
        out[key] = _zahl(daten.get(key), 1, 60, True)
    if out["stunden_min"] and out["stunden_max"] and out["stunden_min"] > out["stunden_max"]:
        raise ValueError("Die Mindestarbeitszeit darf nicht über der Höchstarbeitszeit liegen")
    gehalt = daten.get("gehalt", {})
    if not isinstance(gehalt, dict):
        raise ValueError("Ungültige Gehaltspräferenz")
    for key in ("wunsch", "untergrenze"):
        out["gehalt"][key] = _zahl(gehalt.get(key, 0), 0, 1_000_000)
    out["gehalt"]["spielraum"] = _zahl(gehalt.get("spielraum", 0), 0, 100)
    wert = gehalt.get("untergrenze_wert", -10)
    out["gehalt"]["untergrenze_wert"] = wert if wert == "ausschluss" else _zahl(wert, -20, 0)
    if out["gehalt"]["wunsch"] and out["gehalt"]["untergrenze"] > out["gehalt"]["wunsch"]:
        raise ValueError("Die Gehaltsuntergrenze darf nicht über dem Wunschgehalt liegen")
    return out


def lade_praeferenzen(pfad: Path | None = None) -> dict:
    try:
        return pruefe_praeferenzen(json.loads((pfad or PFAD).read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError, AttributeError):
        return standard()


def speichere_praeferenzen(daten: dict, pfad: Path | None = None) -> dict:
    sauber = pruefe_praeferenzen(daten)
    pfad = pfad or PFAD
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=pfad.parent,
                                     suffix=".json.tmp", delete=False) as datei:
        tmp = Path(datei.name)
        json.dump(sauber, datei, ensure_ascii=False, indent=2)
    try:
        os.replace(tmp, pfad)
    finally:
        tmp.unlink(missing_ok=True)
    return sauber


def erzeuge_regeln(praeferenzen: dict, handwerte: dict) -> dict:
    """Legacy-Regeln bleiben erhalten und greifen wieder bei Deaktivierung."""
    return {**handwerte, "praeferenzen": pruefe_praeferenzen(praeferenzen)}


def job_merkmale(job) -> dict:
    return {feld: getattr(job, feld) for feld in MERKMALE}


def lese_merkmale(daten) -> dict:
    """Optionale CSV-/Importfelder mit neutralen Werten für ältere Daten."""
    if not isinstance(daten, dict):
        return {}
    out = {}
    for feld in ("arbeitsmodell", "arbeitszeit", "vertrag", "branche", "erfahrung", "suchort"):
        if isinstance(daten.get(feld), str):
            out[feld] = daten[feld][:500]
    for feld, maximum in (("gehalt_min", 10_000_000), ("gehalt_max", 10_000_000),
                          ("buerotage", 5), ("stunden", 60), ("entfernung_km", 50_000)):
        wert = daten.get(feld)
        if type(wert) in (int, float) and 0 <= wert <= maximum:
            out[feld] = wert
    if type(daten.get("gehalt_geschaetzt")) is bool:
        out["gehalt_geschaetzt"] = daten["gehalt_geschaetzt"]
    return out


def jahresgehalt(text: str) -> tuple[int | None, int | None]:
    """Nur ausdrücklich als Euro-Jahresgehalt bezeichnete Beträge übernehmen."""
    match = re.search(
        r"(?<!\d)(\d{2,3}(?:[. ]\d{3})|\d{5,6})"
        r"(?:\s*(?:€|EUR)?\s*(?:bis|–|-)\s*(\d{2,3}(?:[. ]\d{3})|\d{5,6}))?"
        r"\s*(?:€|EUR|Euro)\s*(?:brutto\s*)?(?:pro Jahr|jährlich|/\s*Jahr|p\.a\.|per year)(?!\w)",
        text, re.I)
    if not match:
        return None, None
    werte = [int(re.sub(r"\D", "", w)) for w in match.groups() if w]
    davor = text[max(0, match.start() - 25):match.start()]
    if len(werte) == 1:
        if re.search(r"\b(?:ab|mindestens|starting at|from)\s*$", davor, re.I):
            return werte[0], None
        if re.search(r"\b(?:bis(?: zu)?|maximal|up to)\s*$", davor, re.I):
            return None, werte[0]
    return min(werte), max(werte)


def _finde(text, muster, trifft_ausschluss):
    return [label for label, regex in muster.items()
            if any(trifft_ausschluss(m.group(), text)
                   for m in re.finditer(regex, text, re.I))]


def merkmale(job, trifft_ausschluss):
    """Konservativ aus expliziten Angaben ableiten, keine Schätzwerte erfinden."""
    text = f"{job.titel} {job.beschreibung}"
    if not job.arbeitsmodell:
        modelle = _finde(text, {
            "Hybrid": r"\bhybrid\b|\b[1-4]\s*(?:büro|office)tagen?\b",
            "100 % Remote": r"\b(?:100\s*%\s*(?:remote|home\s*office)|fully remote|full remote)\b",
            "Vor Ort": r"\b(?:ausschließlich vor ort|reine präsenz|on-site only)\b",
        }, trifft_ausschluss)
        if job.quelle == "Himalayas":
            job.arbeitsmodell = "100 % Remote"
        elif len(modelle) == 1:
            job.arbeitsmodell = modelle[0]
    for feld, muster in {
        "arbeitszeit": {"Vollzeit": r"\b(vollzeit|full.time)\b", "Teilzeit": r"\b(teilzeit|part.time)\b",
                        "Schicht": r"\b(schichtdienst|schichtarbeit|wechselschicht)\b", "Wochenende": r"\bwochenend(?:dienst|arbeit)\b"},
        "vertrag": {"Unbefristet": r"\b(unbefristet\w*|permanent)\b", "Befristet": r"\b(befristet\w*|fixed.term)\b",
                    "Zeitarbeit": r"\b(zeitarbeit|arbeitnehmerüberlassung|leiharbeit)\b", "Freelance": r"\b(freelance\w*|freiberuflich\w*)\b"},
        "erfahrung": {"Einstieg": r"\b(junior|berufseinstieg|entry.level)\b", "Quereinstieg": r"\bquerein(?:stieg|steig)\w*\b",
                      "Erfahren": r"\b(senior|mehrjährige berufserfahrung)\b", "Führung": r"\b(teamleiter\w*|head of|director)\b"},
    }.items():
        werte = [wert for wert in getattr(job, feld).split(", ") if wert]
        erkannt = _finde(text, muster, trifft_ausschluss)
        if feld == "vertrag":
            # Die strukturierte Vertragsdauer hat Vorrang. Beschäftigungsarten
            # wie Zeitarbeit können die Vertragsdauer unabhängig ergänzen.
            dauer = {"Unbefristet", "Befristet"}
            if dauer.intersection(werte):
                erkannt = [wert for wert in erkannt if wert not in dauer]
        setattr(job, feld, ", ".join(dict.fromkeys(werte + erkannt)))
    if job.buerotage is None:
        match = re.search(r"\b([0-5])\s*(?:büro|office)tagen?\b", text, re.I)
        if match:
            job.buerotage = int(match[1])
    if job.stunden is None:
        match = re.search(r"\b([1-5]?\d)\s*(?:stunden\s*(?:pro|je|/|in der)\s*woche|wochenstunden)\b", text, re.I)
        if match:
            job.stunden = int(match[1])
    if job.gehalt_min is None and job.gehalt_max is None:
        job.gehalt_min, job.gehalt_max = jahresgehalt(text)
        if job.gehalt_min is not None or job.gehalt_max is not None:
            job.gehalt_geschaetzt = bool(re.search(r"\b(?:geschätzt\w*|schätzung|estimated|salary estimate)\b", text, re.I))
    return job


def bewerte(job, regeln, trifft_ausschluss):
    p = regeln["praeferenzen"]
    merkmale(job, trifft_ausschluss)
    text = f"{job.titel} {job.beschreibung}"
    gruende = []
    ausschluesse = []
    punkte = 0
    for wort in p["no_gos"]:
        if trifft_ausschluss(wort, text):
            ausschluesse.append(wort)
            job.score_treffer["no_gos", wort] = "ausschluss"
    for firma in p["firmen"]:
        if firma.casefold() in job.firma.casefold():
            ausschluesse.append(f"Firma: {firma}")
            job.score_treffer["firmen", firma] = "ausschluss"
    felder = {
        "titel": job.titel, "taetigkeiten": text, "branche": f"{job.branche} {text}",
        "arbeitsmodell": job.arbeitsmodell, "ort": job.ort,
        "arbeitszeit": job.arbeitszeit, "vertrag": job.vertrag, "erfahrung": job.erfahrung,
    }
    if p["remote_ort_egal"] and job.arbeitsmodell == "100 % Remote":
        felder["ort"] = ""
    for gruppenname, feld in felder.items():
        treffer = {}
        for begriff, wert in p["gruppen"][gruppenname].items():
            gefunden = begriffe.trifft(begriff, feld or "")
            if (gruppenname == "ort" and feld and not gefunden and job.suchort
                    and job.entfernung_km is not None and job.entfernung_km <= p["umkreis_km"]
                    and begriffe.normalisiere(begriff) == begriffe.normalisiere(job.suchort)):
                gefunden = f"{job.suchort} ({job.entfernung_km:g} km)"
            elif gefunden and not trifft_ausschluss(begriff, feld):
                gefunden = None
            if not gefunden:
                continue
            if wert == "ausschluss":
                ausschluesse.append(f"{gruppenname}: {begriff}")
                job.score_treffer[gruppenname, begriff] = "ausschluss"
                continue
            wert = p["handwerte"].get(gruppenname, {}).get(begriff, wert)
            job.score_treffer[gruppenname, begriff] = wert
            norm = begriffe.normalisiere(gefunden)
            if wert and (norm not in treffer or (abs(wert), -wert) >
                         (abs(treffer[norm][1]), -treffer[norm][1])):
                treffer[norm] = (begriff, wert, gefunden)
        werte = [wert for _, wert, _ in treffer.values()]
        for begriff, wert, _ in treffer.values():
            job.score_beitraege[gruppenname, begriff] = wert
        if (gruppenname == "arbeitsmodell" and job.arbeitsmodell == "Hybrid"
                and job.buerotage is not None and p["max_buerotage"] is not None
                and job.buerotage > p["max_buerotage"]):
            werte.append(-10)
            gruende.append("Mehr Bürotage als gewünscht")
        if gruppenname == "arbeitszeit" and job.stunden is not None:
            if ((p["stunden_min"] is not None and job.stunden < p["stunden_min"])
                    or (p["stunden_max"] is not None and job.stunden > p["stunden_max"])):
                werte.append(-10)
                gruende.append("Wochenstunden außerhalb des Wunschbereichs")
        deckel = p["deckel"][gruppenname]
        wert = max(-deckel, min(deckel, sum(werte)))
        punkte += wert
        if werte:
            details = ", ".join(f"{wort} (als {form}, {v:+d})" for wort, v, form in treffer.values())
            gruende.append(f"{gruppenname.capitalize()}: {wert:+d}" + (f" – {details}" if details else ""))
    gehalt = p["gehalt"]
    obergrenze = job.gehalt_max or job.gehalt_min
    if obergrenze is not None and obergrenze > 0:
        grenze = gehalt["untergrenze"] * (1 - gehalt["spielraum"] / 100)
        if grenze and job.gehalt_max and job.gehalt_max < grenze:
            wert = gehalt["untergrenze_wert"]
            if wert == "ausschluss":
                if job.gehalt_geschaetzt:
                    wert = -10
                else:
                    ausschluesse.append("Gehalt unter Untergrenze")
                    job.score_treffer["gehalt", "untergrenze"] = "ausschluss"
                    wert = 0
        elif gehalt["wunsch"] and obergrenze >= gehalt["wunsch"]:
            wert = 10
        else:
            wert = 0
        deckel = p["deckel"]["gehalt"]
        wert = max(-deckel, min(deckel, wert))
        punkte += wert
        if wert:
            job.score_treffer["gehalt", "untergrenze" if wert < 0 else "wunsch"] = wert
            job.score_beitraege["gehalt", "untergrenze" if wert < 0 else "wunsch"] = wert
        def betrag(zahl):
            return f"{zahl:,.0f}".replace(",", ".")
        if job.gehalt_min and job.gehalt_max and job.gehalt_min != job.gehalt_max:
            spanne = f"{betrag(job.gehalt_min)}–{betrag(job.gehalt_max)}"
        elif not job.gehalt_max:
            spanne = f"ab {betrag(job.gehalt_min)}"
        elif not job.gehalt_min:
            spanne = f"bis {betrag(job.gehalt_max)}"
        else:
            spanne = betrag(obergrenze)
        gruende.append(f"Gehalt{' (geschätzt)' if job.gehalt_geschaetzt else ''}: "
                       f"{spanne} EUR/Jahr ({wert:+d})")
    if ausschluesse and not job.behalten and job.quelle != "Eigene":
        job.score = -1
        job.score_gruende = [f"Ausschluss: {grund}" for grund in ausschluesse]
        return job
    warnungen = [f"Warnung: Ausschluss {grund} (eigene Stelle)"
                 if job.quelle == "Eigene" and not job.behalten
                 else f"Ausschluss aufgehoben: {grund}" for grund in ausschluesse]
    gruende = warnungen + gruende
    job.score = max(0, min(100, punkte))
    unbekannt = [label for label, feld in (("Arbeitsmodell", job.arbeitsmodell),
                 ("Arbeitszeit", job.arbeitszeit), ("Vertrag", job.vertrag),
                 ("Branche", job.branche), ("Gehalt", obergrenze)) if not feld]
    if unbekannt:
        gruende.append("Nicht angegeben: " + ", ".join(unbekannt))
    job.score_gruende = gruende
    return job


def _betrag(wert):
    if type(wert) in (float, int) and 0 < wert <= 10_000_000:
        return round(wert)
    return None


def jobtypen(typen, tags=None):
    """Arbeitnow liefert Jobtypen und Tätigkeitsfelder als Bezeichner."""
    typen = [t for t in (typen or []) if isinstance(t, str)]
    text = " ".join(typen).lower()
    return {
        "arbeitszeit": ", ".join(label for label, muster in (
            ("Vollzeit", r"\b(vollzeit|full.time)\b"), ("Teilzeit", r"\b(teilzeit|part.time)\b"),
        ) if re.search(muster, text)),
        "vertrag": ", ".join(label for label, muster in (
            ("Unbefristet", r"\b(unbefristet\w*|permanent)\b"),
            ("Befristet", r"\bbefristet\w*\b"), ("Freelance", r"\bfreelance\w*\b"),
        ) if re.search(muster, text)),
        "branche": ", ".join(t for t in (tags or []) if isinstance(t, str))[:500],
    }


def adzuna_merkmale(daten):
    return {
        "gehalt_min": _betrag(daten.get("salary_min")),
        "gehalt_max": _betrag(daten.get("salary_max")),
        # Fehlende Kennzeichnung ist keine sichere Gehaltszusage.
        "gehalt_geschaetzt": str(daten.get("salary_is_predicted")) != "0",
        "arbeitszeit": {"full_time": "Vollzeit", "part_time": "Teilzeit"}.get(daten.get("contract_time"), ""),
        "vertrag": {"permanent": "Unbefristet", "contract": "Befristet"}.get(daten.get("contract_type"), ""),
        "branche": (daten.get("category") or {}).get("label") or "",
    }


def himalayas_merkmale(daten):
    jahresgehalt_eur = (str(daten.get("currency", "")).upper() == "EUR"
                        and str(daten.get("salaryPeriod", "")).lower() in ("annual", "yearly", "year"))
    typ = str(daten.get("employmentType", "")).lower().replace("-", " ")
    return {
        "arbeitsmodell": "100 % Remote",
        "arbeitszeit": {"full time": "Vollzeit", "part time": "Teilzeit"}.get(typ, ""),
        "vertrag": {"contractor": "Freelance", "temporary": "Befristet"}.get(typ, ""),
        "branche": ", ".join(t for t in (daten.get("parentCategories") or []) if isinstance(t, str)),
        "gehalt_min": _betrag(daten.get("minSalary")) if jahresgehalt_eur else None,
        "gehalt_max": _betrag(daten.get("maxSalary")) if jahresgehalt_eur else None,
    }


# Suchprofil-Abgleich (T5). Die Regeln bleiben bis zur ausdrücklichen
# Übernahme durch den Nutzer unverändert.

def _gewichtete_suchregeln(regeln: dict):
    p = regeln.get("praeferenzen", {})
    if p.get("aktiv"):
        for gruppe, werte in p["gruppen"].items():
            for begriff, wert in werte.items():
                if wert != "ausschluss":
                    wert = p["handwerte"].get(gruppe, {}).get(begriff, wert)
                yield ["praeferenzen", "gruppen", gruppe], begriff, wert
        for begriff in p["no_gos"]:
            yield ["praeferenzen", "no_gos"], begriff, "ausschluss"
    else:
        for gruppe in ("titel_keywords", "text_keywords", "malus_keywords", "titel_malus_keywords"):
            for begriff, wert in regeln.get(gruppe, {}).items():
                yield ["score_regeln", gruppe], begriff, wert
        for begriff in regeln.get("blacklist", []):
            yield ["score_regeln", "blacklist"], begriff, "ausschluss"


def _suchkonflikt(suchbegriff, pfad, begriff, wert):
    if wert != "ausschluss" and wert >= 0:
        return False
    if pfad[-1] == "titel_malus_keywords" and begriff.casefold() == "lead":
        suchbegriff = begriffe.LEAD_FACHBEGRIFF.sub(" ", suchbegriff.casefold())
    return begriffe.trifft_ausschluss(begriff, suchbegriff)


def remote_ausschluesse(regeln: dict) -> list[dict]:
    """Harte Regeln, die explizit vollständig ortsunabhängige Stellen ausschließen."""
    remote_begriffe = ("100 % Remote", "Fully Remote", "100 % Homeoffice", "100 % Home Office")
    return [{"typ": "remote", "suchbegriff": "100 % Remote", "pfad": pfad,
             "begriff": begriff, "wert": wert}
            for pfad, begriff, wert in _gewichtete_suchregeln(regeln)
            if wert == "ausschluss" and pfad[-1] in ("arbeitsmodell", "no_gos", "blacklist")
            and any(begriffe.trifft(begriff, text) for text in remote_begriffe)]


def finde_konflikte(suchprofil: dict, regeln: dict) -> list[dict]:
    """Meldet negative/ausgeschlossene Suchbegriffe mit ihrem veränderbaren Regelpfad."""
    negativ = [(pfad, begriff, wert) for pfad, begriff, wert in _gewichtete_suchregeln(regeln)
               if wert == "ausschluss" or wert < 0]
    konflikte = [{"typ": "suchbegriff", "suchbegriff": suchbegriff, "pfad": pfad,
                  "begriff": begriff, "wert": wert}
                 for suchbegriff in suchprofil.get("suchbegriffe", [])
                 for pfad, begriff, wert in negativ
                 if _suchkonflikt(suchbegriff, pfad, begriff, wert)]
    if suchprofil.get("remote_suche") or suchprofil.get("quellen", {}).get("himalayas"):
        konflikte.extend(remote_ausschluesse(regeln))
    return konflikte


def suchbegriffe_zusammenfassen(suchbegriffe: list[str]) -> list[str]:
    """Je eindeutig gleicher Rolle oder Schreibweise nur einen Suchbegriff senden."""
    ergebnis = []
    bekannte_varianten = set()
    for wort in suchbegriffe:
        varianten = {begriffe.normalisiere(v) for v in begriffe.varianten(wort)}
        if varianten & bekannte_varianten:
            continue
        bekannte_varianten.update(varianten)
        ergebnis.append(wort)
    return ergebnis


def suchprofil_vorschlaege(suchprofil: dict, regeln: dict) -> dict:
    p = regeln.get("praeferenzen", {})
    rollen = [(begriff, wert) for pfad, begriff, wert in _gewichtete_suchregeln(regeln)
              if pfad[-1] in ("titel", "titel_keywords") and type(wert) is int and wert > 0]
    rollen.sort(key=lambda eintrag: -eintrag[1])
    vorschlaege = suchbegriffe_zusammenfassen([wort for wort, _ in rollen])
    vorhanden = suchprofil.get("suchbegriffe", [])
    basis = suchbegriffe_zusammenfassen(vorhanden)
    neu = [wort for wort in vorschlaege
           if len(suchbegriffe_zusammenfassen(basis + [wort])) > len(basis)
           and not finde_konflikte({"suchbegriffe": [wort]}, regeln)]
    if p.get("aktiv"):
        orte = [(begriff, wert) for pfad, begriff, wert in _gewichtete_suchregeln(regeln)
                if pfad[-1] == "ort" and type(wert) is int and wert > 0]
        ortsvorschlaege = [ort for ort, _ in sorted(orte, key=lambda eintrag: -eintrag[1])]
        umkreis = p["umkreis_km"]
    else:
        ortsvorschlaege = regeln.get("lokale_orte", []) if regeln.get("lokal_bonus", 0) > 0 else []
        umkreis = suchprofil.get("umkreis_km", 0)
    return {"suchbegriffe": neu, "orte": ortsvorschlaege, "umkreis_km": umkreis,
            "zusammengefasst": basis, "remote_ausgeschlossen": bool(remote_ausschluesse(regeln))}
