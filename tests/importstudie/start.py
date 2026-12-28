"""Lokaler A/B-Vergleich mit Wegwerfdaten. Pro Durchlauf genau ein Browserfenster."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

PAARE = [
    ("Jobbörse", ("Einkäufer", "Beispiel Kontor", "Erfurt"),
     ("Disponent", "Beispiel Lager", "Bonn"),
     "Du vergleichst Angebote und prüfst Lieferzeiten. Du stimmst die Planung mit den "
     "Fachabteilungen ab und dokumentierst die Ergebnisse. Wir bieten flexible Arbeitszeiten."),
    ("Karriereseite", ("Pflegefachkraft", "Beispiel Klinik", "Dresden"),
     ("Praxisassistenz", "Beispiel Praxis", "Lübeck"),
     "Du planst Abläufe im Team und begleitest Menschen im Alltag. Du bereitest Gespräche "
     "vor und führst die Dokumentation. Deine Einarbeitung erfolgt mit einer festen Ansprechperson."),
    ("Lückenhafte Anzeige", ("Vertriebsberatung", "Beispiel Handel", ""),
     ("Kundenberatung", "Beispiel Service", ""),
     "Du beantwortest Fragen zu unseren Produkten, erstellst Angebote und betreust Kunden "
     "nach dem Kauf. Erfahrung mit einem CRM ist willkommen. Der Arbeitsort wird im Gespräch geklärt."),
]


def aufgaben(kennung):
    tausch = kennung % 2 == 0
    liste = []
    for i, (art, links, rechts, text) in enumerate(PAARE):
        for j, (titel, firma, ort) in enumerate((links, rechts)):
            fall = str(i + 1) + "ab"[j]
            link = "https://example.invalid/stellen/" + fall
            zeilen = [titel, "Firma: " + firma]
            if ort:
                zeilen.append("Ort: " + ort)
            zeilen += [text, link]
            liste.append({"fall": fall, "art": art, "weg": "BA"[j] if tausch else "AB"[j],
                          "titel": titel, "firma": firma, "ort": ort, "link": link,
                          "text": "\n".join(zeilen), "kern": text})
    return liste


def start(kennung):
    with tempfile.TemporaryDirectory(prefix="jobscout-studie-") as tmp:
        os.environ["JOBSCOUT_DATA_DIR"] = tmp
        import jobscout_app as app
        import einrichtung
        basis = Path(tmp).resolve()
        if app.BASIS.resolve() != basis:
            raise RuntimeError("Die Studie braucht einen eigenen Prozess mit leerem Datenordner.")
        einrichtung.speichere(app.LAUFZEIT_DIR / "einrichtung.json", einrichtung.standard(True))
        (basis / "einstellungen.json").write_text(json.dumps({
            "ki": {"modus": "aus"}, "profil": {"suchbegriffe": [], "ort": ""},
            "score_regeln": {"titel_keywords": {}, "text_keywords": {}, "lokale_orte": []}
        }), encoding="utf-8")
        # Nur die Testinstanz erhält das zusätzliche Skript. Die reguläre App bleibt unberührt.
        js = basis / "studie.js"
        vorlage = Path(__file__).with_name("vergleich.js").read_text(encoding="utf-8")
        original, typ = app.STATISCH["/app.js"]
        js.write_text(original.read_text(encoding="utf-8") + "\n;" + vorlage +
                      "(" + json.dumps(aufgaben(kennung)) + ");", encoding="utf-8")
        app.STATISCH["/app.js"] = (js, typ)
        with app.server_erstellen(port=0) as server:
            print(f"Testperson P{kennung} · http://127.0.0.1:{server.server_port}/#stellen", flush=True)
            print("Nur die Testanzeigen verwenden. Strg+C beendet die Studie und entfernt die Testdaten.")
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kennung", type=int, choices=range(1, 6))
    start(parser.parse_args().kennung)
