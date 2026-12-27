import json
"""Abnahme des Einrichtungsassistenten, der Bereichstouren und des Suchlaufs."""
import base64
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv_editor
import einrichtung as einr
import jobscout_app as app
import job_scout as js
import lokale_ki


class EinrichtungTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.pfad = self.root / ".cockpit" / "einrichtung.json"
        for obj, name, wert in (
                (app, "BASIS", self.root), (app, "LAUFZEIT_DIR", self.root / ".cockpit"),
                (app, "EINSTELLUNGEN_PFAD", self.root / "einstellungen.json"),
                (app, "JOBS_PFAD", self.root / "jobs_ranked.csv"),
                (app, "AUSSORTIERT_PFAD", self.root / "jobs_aussortiert.csv"),
                (app, "TRACKER_PFAD", self.root / "bewerbungen_tracker.csv"),
                (cv_editor, "PROFIL_PFAD", self.root / "profil.json"),
                (cv_editor, "LEBENSLAUF_PFAD", self.root / "lebenslauf.json"),
                (lokale_ki, "EINSTELLUNGEN_PFAD", self.root / "einstellungen.json")):
            p = patch.object(obj, name, wert)
            p.start()
            self.addCleanup(p.stop)

    def aktion(self, aktion, schritt=None, werte=None, **extra):
        daten = {"aktion": aktion, **extra}
        if schritt is not None:
            daten.update(schritt=schritt, werte=werte or {})
        return app.einrichtung_aktion(daten)

    def test_ohne_angaben_bleibt_suche_neutral(self):
        self.aktion("weiter", 1)
        self.aktion("weiter", 2, {"wunschrollen": ["Einkauf"]})
        for schritt in (3, 4, 5):
            self.aktion("ueberspringen", schritt)
        e = app.einstellungen_api()
        self.assertEqual(e["profil"]["suchbegriffe"], [])
        self.assertEqual(e["profil"]["ort"], "")
        self.assertFalse(e["score_regeln"]["titel_keywords"])
        with self.assertRaisesRegex(ValueError, "Suchprofil"):
            app.starte_task("scout")
        self.assertTrue(js.suchhinweis({**e["profil"], "suchbegriffe": ["Einkauf"]}))
        self.assertFalse(js.suchhinweis({**e["profil"], "suchbegriffe": ["Einkauf"], "remote_suche": True}))

    def test_altbestand_und_reset(self):
        gespeicherte_werte = {"profil": {"suchbegriffe": ["Bestand"], "ort": "Bremen"}}
        app.EINSTELLUNGEN_PFAD.write_text(json.dumps(gespeicherte_werte))
        e = app.einstellungen_api()
        self.assertEqual(e["profil"]["suchbegriffe"], ["Bestand"])
        self.assertEqual(e["profil"]["ort"], "Bremen")
        self.assertEqual(e["score_regeln"], js.STANDARD_SCORE_REGELN)
        self.assertEqual(json.loads(app.EINSTELLUNGEN_PFAD.read_text()), gespeicherte_werte)
        app.setze_einstellungen_zurueck()
        self.assertEqual(app.einstellungen_api()["profil"]["suchbegriffe"], [])
        self.assertEqual(app.einstellungen_api()["score_regeln"]["titel_keywords"], {})

    def test_drei_berufsfelder_ohne_fremde_boni(self):
        for rolle in ("Einkauf", "Pflege", "Vertrieb"):
            e = app.einstellungen_api()
            e["profil"].update(suchbegriffe=[rolle], ort="Berlin")
            app.speichere_einstellungen(e)
            regeln = app.aktuelle_score_regeln()
            for titel in (rolle, rolle + " (m/w/d)", "Anderes Fach", "Inside Sales"):
                job = js.Job(titel, "Beispiel", "Leipzig", "", "", "Eigene")
                js.score_job(job, regeln)
                self.assertEqual(job.score, 25 if titel.startswith(rolle) else 0)

    def test_bestandsnutzer_und_leerer_start(self):
        self.assertTrue(app.einrichtung_api()["anzeigen"])
        self.assertEqual(app.einrichtung_api()["ki_modus"], "aus")
        self.assertFalse(self.pfad.exists())
        profil = cv_editor.lade_profil()
        profil["persoenlich"]["vorname"] = "Test"
        cv_editor.speichere_profil(profil)
        js.schreibe_csv([js.Job("Pflege", "Test", "Berlin", "", "", "Eigene")], str(app.JOBS_PFAD))
        self.assertTrue(app.einrichtung_api()["bestandsnutzer"])
        self.assertFalse(app.einrichtung_api()["anzeigen"])
        self.assertTrue(self.aktion("neustart")["anzeigen"])
        self.assertEqual(cv_editor.lade_profil()["persoenlich"]["vorname"], "Test")

    def test_entwurf_pausieren_und_fortsetzen(self):
        self.aktion("weiter", 1)
        self.assertEqual(lokale_ki.ki_modus(), "aus")
        self.aktion("entwurf", 2, {"vorname": "Test"})
        self.assertFalse(cv_editor.PROFIL_PFAD.exists())
        self.aktion("pausieren", 2, {"vorname": "Test", "wunschrollen": ["Pflege"]})
        s = app.einrichtung_api()
        self.assertEqual(s["schritt"], 2)
        self.assertFalse(s["anzeigen"])
        self.assertEqual(s["entwuerfe"]["2"]["wunschrollen"], ["Pflege"])
        self.assertTrue(self.aktion("fortsetzen")["anzeigen"])
        self.aktion("weiter", 2, s["entwuerfe"]["2"])
        self.assertEqual(cv_editor.lade_profil()["persoenlich"]["vorname"], "Test")
        self.assertEqual(cv_editor.lade_profil()["beruf"]["wunschrollen"], ["Pflege"])
        self.assertNotIn("2", app.einrichtung_api()["entwuerfe"])
        with self.assertRaises(ValueError):
            self.aktion("entwurf", 2, {"vorname": "veralteter Entwurf"})

    def test_praeferenzen_suchprofil_und_ki_spaeter(self):
        self.aktion("weiter", 1)
        self.aktion("ueberspringen", 2)
        self.aktion("weiter", 3, {"titel": ["Softwareentwickler"], "orte": ["Berlin"],
                                 "arbeitsmodell": {"100 % Remote": "ausschluss"},
                                 "umkreis_km": 50, "gehalt_wunsch": 60000, "no_gos": ["Zeitarbeit"]})
        self.aktion("weiter", 4, {"suchbegriffe": ["Softwareentwickler"], "ort": "Berlin", "umkreis_km": 50,
                                 "remote_suche": True, "quellen": {"arbeitsagentur": True, "adzuna": False,
                                                                    "arbeitnow": False, "himalayas": True}})
        s = self.aktion("ueberspringen", 5)
        self.assertEqual(s["schritt"], 6)
        self.assertEqual(s["vorbereitung"], 3)
        e = app.einstellungen_api()
        self.assertEqual(e["ki"]["modus"], "aus")
        self.assertEqual(e["praeferenzen"]["gruppen"]["titel"]["Softwareentwickler"], 20)
        self.assertEqual(e["profil"]["suchbegriffe"], ["Softwareentwickler"])
        self.assertFalse(e["profil"]["remote_suche"])
        self.assertTrue(self.aktion("ueberspringen", 6)["abgeschlossen"])

    def test_gespeicherte_schritte_bleiben_beim_erneuten_ueberspringen_erledigt(self):
        self.aktion("weiter", 1)
        self.aktion("ueberspringen", 2)
        self.aktion("weiter", 3, {"titel": ["Pflege"], "orte": ["Berlin"], "umkreis_km": 50})
        self.aktion("weiter", 4, {"suchbegriffe": ["Pflegefachkraft"], "ort": "Hamburg", "umkreis_km": 90})
        self.aktion("zurueck", 5)
        self.aktion("zurueck", 4)
        s = self.aktion("ueberspringen", 3)
        self.assertEqual(s["schritte"]["3"], "erledigt")
        s = self.aktion("ueberspringen", 4)
        self.assertEqual(s["schritte"]["4"], "erledigt")
        self.assertEqual(s["vorbereitung"], 3)
        profil = app.einstellungen_api()["profil"]
        self.assertEqual((profil["suchbegriffe"], profil["ort"], profil["umkreis_km"]),
                         (["Pflegefachkraft"], "Hamburg", 90))

    def test_upload_bleibt_lokal_bis_ki_auswahl(self):
        self.aktion("weiter", 1)
        with patch.object(cv_editor, "importiere_pdfs", return_value={"profil": {}, "lebenslauf": {}}) as auslesen:
            self.aktion("cv_upload", 2, name="Lebenslauf.pdf", b64=base64.b64encode(b"%PDF-demo").decode())
            self.assertEqual(app.einrichtung_api()["upload"], "Lebenslauf.pdf")
            with self.assertRaises(ValueError):
                self.aktion("cv_auslesen", 2, modus="codex")
            auslesen.assert_not_called()
            self.aktion("ueberspringen", 2)
            self.aktion("ueberspringen", 3)
            self.aktion("ueberspringen", 4)
            with self.assertRaises(ValueError):
                self.aktion("cv_auslesen", 5, modus="aus")
            self.aktion("cv_auslesen", 5, modus="codex")
            self.assertEqual(auslesen.call_count, 1)
            self.assertEqual(auslesen.call_args.args[0]["dateien"][0]["name"], "Lebenslauf.pdf")
            self.assertIsNone(self.aktion("cv_entfernen", 5)["upload"])

    def test_upload_ungueltig_und_schritte_validiert(self):
        self.aktion("weiter", 1)
        with self.assertRaises(ValueError):
            self.aktion("cv_upload", 2, name="datei.exe", b64="YQ==")
        with self.assertRaises(ValueError):
            self.aktion("cv_upload", 2, name="datei.pdf", b64="??")
        self.assertEqual(app.einrichtung_api()["schritt"], 2)

    def test_touren_einmal_ausschaltbar_und_bei_neustart_erhalten(self):
        self.aktion("tour_gesehen", tour="stellen")
        self.aktion("tour_gesehen", tour="stellen")
        self.aktion("touren_aktiv", aktiv=False)
        s = self.aktion("neustart")
        self.assertEqual(s["touren_gesehen"], ["stellen"])
        self.assertFalse(s["touren_aktiv"])
        self.assertEqual(s["schritt"], 1)
        with self.assertRaises(ValueError):
            self.aktion("tour_gesehen", tour="unbekannt")

    def test_suchfortschritt_und_fehler(self):
        lines = ["[SUCHFORTSCHRITT] arbeitsagentur 0/2", "[SUCHFEHLER] arbeitsagentur",
                 "[SUCHFORTSCHRITT] arbeitsagentur 1/2", "[SUCHFORTSCHRITT] adzuna 2/2", "Sonstige Meldung"]
        self.assertEqual(einr.suchfortschritt(lines), {"arbeitsagentur": {"fertig": 1, "gesamt": 2, "fehler": True},
                                                      "adzuna": {"fertig": 2, "gesamt": 2}})


if __name__ == "__main__":
    unittest.main()
