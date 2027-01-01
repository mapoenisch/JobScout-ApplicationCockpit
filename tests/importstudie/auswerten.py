"""Auswertung der vorab festgelegten fünf Durchläufe. Keine personenbezogenen Angaben."""
import json
import math
import statistics
import sys
from pathlib import Path


def auswerten(protokolle):
    if len(protokolle) != 5:
        raise ValueError("Für die Entscheidung werden fünf vollständige Durchläufe benötigt.")
    zeiten = []
    schnell = 0
    ergebnisse = {}
    for weg in "AB":
        ergebnisse[weg] = {"korrekt": 0, "fehler": 0, "abbruch": 0, "hilfe": 0, "korrekturen": 0}
    for nummer, lauf in enumerate(protokolle, 1):
        muster = "AB" if nummer % 2 else "BA"
        soll = [(str(i) + fall, weg) for i in range(1, 4) for fall, weg in zip("ab", muster)]
        if len(lauf) != 6 or [(e["fall"], e["weg"]) for e in lauf] != soll:
            raise ValueError(f"P{nummer}: Reihenfolge und Vollständigkeit prüfen.")
        dauer = {"A": [], "B": []}
        for e in lauf:
            status = e["status"]
            if status not in ("korrekt", "fehler", "abbruch"):
                raise ValueError("Unbekanntes Ergebnis")
            zeit = e["sekunden"]
            if type(zeit) not in (int, float) or not math.isfinite(zeit) or zeit <= 0:
                raise ValueError("Ungültige Zeit")
            gruppe = ergebnisse[e["weg"]]
            gruppe[status] += 1
            if type(e["hilfe"]) is not bool or type(e["korrekturen"]) is not int or e["korrekturen"] < 0:
                raise ValueError("Ungültige Angaben zu Hilfe oder Korrekturen")
            gruppe["hilfe"] += int(e["hilfe"])
            gruppe["korrekturen"] += e["korrekturen"]
            if status == "korrekt":
                dauer[e["weg"]].append(zeit)
        # Erfolgsquote schließt Abbrüche ein. Nur vollständige Paare liefern einen Zeitgewinn.
        gewinn = None
        if len(dauer["A"]) == len(dauer["B"]) == 3:
            a, b = (statistics.median(dauer[weg]) for weg in "AB")
            gewinn = 100 * (a - b) / a
            schnell += int(gewinn >= 30)
        zeiten.append(None if gewinn is None else round(gewinn, 2))
    weiter = (schnell >= 4 and ergebnisse["B"]["korrekt"] >= 14 and
              ergebnisse["B"]["fehler"] <= ergebnisse["A"]["fehler"])
    return {"zeitgewinn_prozent": zeiten, "mindestens_30_prozent": schnell,
            "ergebnisse": ergebnisse, "prototyp_pruefen": weiter}


if __name__ == "__main__":
    try:
        if len(sys.argv) != 6 or len({Path(p).resolve() for p in sys.argv[1:]}) != 5:
            raise ValueError("Fünf unterschiedliche Protokolle in Reihenfolge P1 bis P5 angeben.")
        daten = [json.loads(Path(p).read_text(encoding="utf-8")) for p in sys.argv[1:]]
        print(json.dumps(auswerten(daten), indent=2, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        sys.exit(f"Auswertung angehalten: {exc}")
