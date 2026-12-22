"""Lokaler Fortschritt für den Einrichtungsassistenten und die Bereichstouren."""
from __future__ import annotations

import base64
import json
import os
import re
import tempfile
from pathlib import Path

TOUREN = ("stellen", "analyse", "pipeline", "lebenslauf", "dokumente", "interview", "skills")
SCHRITTE = 6
QUELLEN = ("arbeitsagentur", "arbeitnow", "adzuna", "himalayas")
UPLOAD_ENDUNGEN = {".pdf", ".docx", ".doc", ".md", ".txt", ".png", ".jpg", ".jpeg"}
MAX_UPLOAD = 15 * 1024 * 1024


def standard(bestandsnutzer=False):
    return {"schritt": 1, "schritte": {}, "entwuerfe": {}, "pausiert": False,
            "abgeschlossen": bool(bestandsnutzer), "bestandsnutzer": bool(bestandsnutzer),
            "touren_aktiv": True, "touren_gesehen": [], "upload_name": None,
            "tracker_basis": []}


def bestandsnutzer(profil, cv, stellen):
    vorhanden = any(profil.get("persoenlich", {}).values()) or any(
        profil.get("kontakt", {}).get(k) for k in ("email", "telefon", "ort"))
    vorhanden = vorhanden or bool(profil.get("beruf", {}).get("wunschrollen")) or bool(
        cv.get("erfahrung") or cv.get("headline") or cv.get("bildung"))
    return bool(vorhanden and stellen)


def lies(pfad):
    try:
        return json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def speichere(pfad, daten):
    pfad.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=pfad.parent, delete=False) as f:
        tmp = Path(f.name)
        json.dump(daten, f, ensure_ascii=False)
    try:
        os.replace(tmp, pfad)
    finally:
        tmp.unlink(missing_ok=True)


def laden(pfad, bestand=False):
    daten = lies(pfad)
    if not isinstance(daten, dict):
        return standard(bestand)
    zustand = standard(bool(daten.get("bestandsnutzer", bestand)))
    schritt = daten.get("schritt", 1)
    if type(schritt) is int and 1 <= schritt <= SCHRITTE:
        zustand["schritt"] = schritt
    for k in ("pausiert", "abgeschlossen", "touren_aktiv"):
        if type(daten.get(k)) is bool:
            zustand[k] = daten[k]
    for k in ("schritte", "entwuerfe"):
        if isinstance(daten.get(k), dict):
            zustand[k] = {str(i): daten[k][str(i)] for i in range(1, SCHRITTE + 1)
                          if str(i) in daten[k]}
    if isinstance(daten.get("tracker_basis"), list):
        zustand["tracker_basis"] = [k for k in daten["tracker_basis"] if isinstance(k, str)]
    if isinstance(daten.get("upload_name"), str):
        zustand["upload_name"] = daten["upload_name"][:250]
    gesehen = daten.get("touren_gesehen")
    if isinstance(gesehen, list):
        zustand["touren_gesehen"] = [t for t in TOUREN if t in gesehen]
    return zustand


def oeffentlich(zustand, upload=None, suchlauf=False):
    return {**zustand, "upload": upload, "erster_suchlauf": bool(suchlauf),
            "vorbereitung": sum(zustand["schritte"].get(str(i)) == "erledigt" for i in range(1, 6)),
            "anzeigen": not zustand["abgeschlossen"] and not zustand["pausiert"]}


def schritt_pruefen(zustand, daten):
    schritt = daten.get("schritt")
    if type(schritt) is not int or schritt != zustand["schritt"] or zustand["abgeschlossen"]:
        raise ValueError("Der Einrichtungsstand hat sich geändert. Bitte neu laden.")
    return schritt


def fortschritt(zustand, daten):
    aktion = daten.get("aktion")
    if aktion == "neustart":
        neu = standard(zustand["bestandsnutzer"])
        neu.update(abgeschlossen=False, touren_aktiv=zustand["touren_aktiv"],
                   touren_gesehen=zustand["touren_gesehen"], upload_name=zustand["upload_name"],
                   tracker_basis=zustand["tracker_basis"])
        return neu
    if aktion == "fortsetzen":
        zustand["pausiert"] = False
    elif aktion == "tour_gesehen":
        tour = daten.get("tour")
        if tour not in TOUREN:
            raise ValueError("Unbekannte Tour")
        if tour not in zustand["touren_gesehen"]:
            zustand["touren_gesehen"].append(tour)
    elif aktion == "touren_aktiv":
        if type(daten.get("aktiv")) is not bool:
            raise ValueError("Ungültige Tour-Einstellung")
        zustand["touren_aktiv"] = daten["aktiv"]
    elif aktion in ("entwurf", "weiter", "ueberspringen", "zurueck", "pausieren"):
        schritt = schritt_pruefen(zustand, daten)
        werte = daten.get("werte", {})
        if not isinstance(werte, dict) or len(json.dumps(werte, ensure_ascii=False)) > 40_000:
            raise ValueError("Ungültige Einrichtungsangaben")
        if aktion != "ueberspringen" and werte:
            zustand["entwuerfe"][str(schritt)] = werte
        if aktion == "pausieren":
            zustand["pausiert"] = True
        elif aktion == "zurueck":
            zustand["schritt"] = max(1, schritt - 1)
        elif aktion in ("weiter", "ueberspringen"):
            if aktion == "weiter" or zustand["schritte"].get(str(schritt)) != "erledigt":
                zustand["schritte"][str(schritt)] = "erledigt" if aktion == "weiter" else "uebersprungen"
            zustand["entwuerfe"].pop(str(schritt), None)
            if schritt < SCHRITTE:
                zustand["schritt"] = schritt + 1
            else:
                zustand["abgeschlossen"] = True
    else:
        raise ValueError("Unbekannte Einrichtungsaktion")
    return zustand


def upload_speichern(pfad, daten):
    name = str(daten.get("name", "")).replace("\\", "/").split("/")[-1][:250]
    if Path(name).suffix.casefold() not in UPLOAD_ENDUNGEN:
        raise ValueError("Bitte PDF, Word, Text oder ein Bild wählen")
    b64 = daten.get("b64")
    if not isinstance(b64, str) or len(b64) > (MAX_UPLOAD + 2) * 4 // 3 + 4:
        raise ValueError("Datei darf höchstens 15 MB groß sein")
    try:
        roh = base64.b64decode(b64, validate=True)
    except ValueError as exc:
        raise ValueError("Datei ist beschädigt") from exc
    if not roh or len(roh) > MAX_UPLOAD:
        raise ValueError("Datei ist leer oder größer als 15 MB")
    speichere(pfad, {"name": name, "b64": b64})
    return name


def suchfortschritt(zeilen):
    """Liest ausschließlich kontrollierte Fortschrittsmarker aus dem Suchlog."""
    out = {}
    for zeile in zeilen:
        m = re.fullmatch(r"\[SUCHFORTSCHRITT\] (\w+) (\d{1,8})/(\d{1,8})", zeile.strip())
        if m and m[1] in QUELLEN:
            quelle, fertig, gesamt = m[1], int(m[2]), int(m[3])
            out[quelle] = {**out.get(quelle, {}), "fertig": min(fertig, gesamt), "gesamt": gesamt}
        m = re.fullmatch(r"\[SUCHFEHLER\] (\w+)", zeile.strip())
        if m and m[1] in QUELLEN:
            out.setdefault(m[1], {"fertig": 0, "gesamt": 0})["fehler"] = True
    return out
