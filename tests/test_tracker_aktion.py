"""Tests für Tracker-Aktionen mit Versand- und Wiedervorlagedatum."""
import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import jobscout_app as app  # noqa: E402
import pipeline_log  # noqa: E402


class TrackerAktionTest(unittest.TestCase):
    def setUp(self):
        # Status-Log isolieren: die Aktionen schreiben sonst in den echten Verlauf.
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        p = patch.object(pipeline_log, "LOG_PFAD", Path(self._tmp.name) / "status_log.csv")
        p.start()
        self.addCleanup(p.stop)

    def test_doppelklick_und_neusortierung_behalten_status(self):
        with patch.object(app, "TRACKER_PFAD", Path(self._tmp.name) / "test.csv"):
            daten = {"aktion": "neu", "Firma": "Test", "Position": "Einkauf",
                     "fall_id": "test1", "Status": "beworben", "Notizen": "A;B"}
            app.tracker_aktion(daten)
            app.tracker_aktion({**daten, "fall_id": "test2", "Link": "https://example.org/b"})
            app.speichere_tracker(list(reversed(app.lade_tracker())))
            r = app.tracker_aktion({**daten, "Status": "vorbereitet"})
            self.assertEqual(r["id"], 1)
            self.assertEqual(len(app.lade_tracker()), 2)
            self.assertEqual(r["eintrag"]["Status"], "beworben")
            self.assertEqual(r["eintrag"]["Notizen"], "A;B")

    def test_separate_bewerbung_mit_gleichem_link_bleibt_eindeutig(self):
        with patch.object(app, "TRACKER_PFAD", Path(self._tmp.name) / "test.csv"):
            basis = {"aktion": "neu", "Firma": "Test", "Link": "https://example.org/stelle"}
            for position in ("Einkauf", "Verkauf"):
                app.tracker_aktion({**basis, "Position": position})
            vorher = app.lade_tracker()
            neu = {**basis, "fall_id": "fall3", "Position": "Logistik", "Notizen": "Eigene Notiz"}
            erstellt = app.tracker_aktion({**neu, "separat": True})
            self.assertEqual(erstellt["id"], 2)
            for separat in (True, False):
                erneut = app.tracker_aktion({**neu, "separat": separat, "Notizen": "Anderer Text"})
                self.assertTrue(erneut["vorhanden"])
                self.assertEqual(erneut["id"], 2)
            rows = app.lade_tracker()
            # Die erste Verknüpfung ergänzt die optionale Spalte auch für alte Zeilen.
            self.assertEqual(rows[:2], [{**r, "Analyse-ID": ""} for r in vorher])
            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[2]["Analyse-ID"], "fall3")
            self.assertEqual(rows[2]["Position"], "Logistik")
            self.assertEqual(rows[2]["Notizen"], "Eigene Notiz")

    def test_ohne_explizite_auswahl_bleibt_linkschutz_aktiv(self):
        with patch.object(app, "TRACKER_PFAD", Path(self._tmp.name) / "test.csv"):
            basis = {"aktion": "neu", "Firma": "Test", "Link": "https://example.org/stelle"}
            app.tracker_aktion(basis)
            for optionen in ({}, {"separat": False}, {"separat": "false"}):
                res = app.tracker_aktion({**basis, "fall_id": "fall2", **optionen})
                self.assertTrue(res["vorhanden"])
                self.assertEqual(res["id"], 0)
            self.assertEqual(len(app.lade_tracker()), 1)

    def test_neu_beworben_respektiert_versanddatum(self):
        with tempfile.TemporaryDirectory() as tmp:
            tracker = Path(tmp) / "bewerbungen_tracker.csv"
            with patch.object(app, "TRACKER_PFAD", tracker), \
                 patch.object(app, "followup_tage", return_value=12):
                res = app.tracker_aktion({
                    "aktion": "neu",
                    "Firma": "Nordlicht Systeme",
                    "Position": "Account Manager",
                    "Status": "beworben",
                    "Beworben am": "2026-12-01",
                })
                eintrag = res["eintrag"]
                self.assertEqual(eintrag["Beworben am"], "2026-12-01")
                self.assertEqual(eintrag["Follow-up am"], "2026-12-13")

    def test_neu_beworben_respektiert_eigene_wiedervorlage(self):
        with tempfile.TemporaryDirectory() as tmp:
            tracker = Path(tmp) / "bewerbungen_tracker.csv"
            with patch.object(app, "TRACKER_PFAD", tracker), \
                 patch.object(app, "followup_tage", return_value=12):
                res = app.tracker_aktion({
                    "aktion": "neu",
                    "Firma": "Alpen Software",
                    "Status": "beworben",
                    "Beworben am": "2026-12-05",
                    "Follow-up am": "2026-12-10",
                })
                eintrag = res["eintrag"]
                self.assertEqual(eintrag["Beworben am"], "2026-12-05")
                self.assertEqual(eintrag["Follow-up am"], "2026-12-10")

    def test_neu_mit_ungueltigem_datum_oder_status_schlaegt_fehl(self):
        with tempfile.TemporaryDirectory() as tmp:
            tracker = Path(tmp) / "bewerbungen_tracker.csv"
            with patch.object(app, "TRACKER_PFAD", tracker):
                with self.assertRaises(ValueError):
                    app.tracker_aktion({
                        "aktion": "neu",
                        "Firma": "Test GmbH",
                        "Status": "ungueltig",
                    })
                with self.assertRaises(ValueError):
                    app.tracker_aktion({
                        "aktion": "neu",
                        "Firma": "Test GmbH",
                        "Status": "beworben",
                        "Beworben am": "nicht-iso",
                    })

    def test_followup_faellig_priorisiert_wiedervorlage(self):
        heute = date(2026, 12, 11)
        eintrag = {
            "Status": "beworben",
            "Ergebnis": "",
            "Beworben am": (heute - timedelta(days=2)).isoformat(),
            "Follow-up am": (heute - timedelta(days=1)).isoformat(),
        }
        self.assertTrue(app.followup_faellig(eintrag, heute=heute))

    def test_statuswechsel_loggt_link_score(self):
        jobs = Path(self._tmp.name) / "jobs.csv"
        jobs.write_text(
            "Neu;Score;Titel;Firma;Ort;Remote;Veröffentlicht;Gründe;Link;Quelle\n"
            "NEU;82;Sales Manager;Acme;Leipzig;nein;;;https://x/sales;BA\n"
            "NEU;41;Engineer;Acme;Leipzig;nein;;;https://x/engineer;BA\n",
            encoding="utf-8-sig")
        tracker = Path(self._tmp.name) / "tracker.csv"
        tracker.write_text(
            "Firma;Position;Link;Status;Erstellt am;Beworben am;Follow-up am;Ergebnis;Notizen\n"
            "Acme;Engineer;https://x/engineer;beworben;;;;\n", encoding="utf-8-sig")
        with patch.object(pipeline_log, "JOBS_PFAD", jobs), \
                patch.object(app, "TRACKER_PFAD", tracker), \
                patch.object(app, "followup_tage", return_value=12):
            app.tracker_aktion({"aktion": "update", "id": 0, "Status": "interview"})
        eintrag = pipeline_log.lade_log()[-1]
        self.assertEqual((eintrag["Position"], eintrag["Score"]), ("Engineer", "41"))

    def test_rueckgaengig_wird_als_solches_geloggt(self):
        tracker = Path(self._tmp.name) / "tracker.csv"
        tracker.write_text(
            "Firma;Position;Link;Status;Erstellt am;Beworben am;Follow-up am;Ergebnis;Notizen\n"
            "Acme;Engineer;https://x/engineer;interview;;;;\n", encoding="utf-8-sig")
        with patch.object(app, "TRACKER_PFAD", tracker):
            app.tracker_aktion({"aktion": "update", "id": 0, "Status": "beworben",
                                "rueckgaengig": True})
        eintrag = pipeline_log.lade_log()[-1]
        self.assertEqual((eintrag["Alt"], eintrag["Neu"], eintrag["Quelle"]),
                         ("interview", "beworben", "rueckgaengig"))


class TrackerKonfliktTest(unittest.TestCase):
    """U1: Zwei Fenster dürfen sich keine Änderungen überschreiben."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ordner = Path(tmp.name)
        self.tracker = self.ordner / "bewerbungen_tracker.csv"
        for p in (patch.object(pipeline_log, "LOG_PFAD", self.ordner / "log.csv"),
                  patch.object(app, "TRACKER_PFAD", self.tracker),
                  patch.object(app, "followup_tage", return_value=12)):
            p.start()
            self.addCleanup(p.stop)

    def anlegen(self, **felder):
        zeile = {"Firma": "Acme", "Position": "Einkauf", "Link": "https://example.org/a",
                 "Status": "beworben", "Erstellt am": "2026-12-01", "Beworben am": "2026-12-02",
                 "Follow-up am": "2026-12-14", "Notizen": "alt", **felder}
        app.speichere_tracker(app.lade_tracker() + [zeile])

    def fenster(self, idx=0):
        """Der Stand, den ein Browserfenster beim Laden erhält."""
        antwort = app.tracker_api()
        return {"id": idx, "basis": antwort["eintraege"][idx], "stand": antwort["stand"]}

    def konflikt(self, daten):
        """Die Aktion muss ohne jeden Schreibvorgang scheitern."""
        def dateien():
            return {p.name: p.read_bytes() for p in self.ordner.iterdir()}
        vorher = dateien()
        with self.assertRaises(app.TrackerKonflikt) as cm:
            app.tracker_aktion(daten)
        self.assertEqual(dateien(), vorher)
        return cm.exception.details

    def test_notiz_und_wiedervorlage_bleiben_in_beiden_reihenfolgen(self):
        for reihenfolge in (0, 1):
            with self.subTest(reihenfolge=reihenfolge):
                self.tracker.unlink(missing_ok=True)
                self.anlegen()
                a, b = self.fenster(), self.fenster()
                schritte = [{**a, "aktion": "update", "Notizen": "Gespräch; gut\nZeile ü"},
                            {**b, "aktion": "update", "Follow-up am": "2027-01-20"}]
                for s in schritte[::-1] if reihenfolge else schritte:
                    app.tracker_aktion(s)
                r = app.lade_tracker()[0]
                self.assertEqual(r["Notizen"], "Gespräch; gut\nZeile ü")
                self.assertEqual(r["Follow-up am"], "2027-01-20")

    def test_gleiche_notiz_meldet_konflikt_und_bewusstes_speichern_gelingt(self):
        self.anlegen()
        a, b = self.fenster(), self.fenster()
        app.tracker_aktion({**a, "aktion": "update", "Notizen": "von A"})
        k = self.konflikt({**b, "aktion": "update", "Notizen": "von B"})
        self.assertEqual((k["grund"], k["felder"]), ("geaendert", ["Notizen"]))
        self.assertEqual(k["eintrag"]["Notizen"], "von A")
        app.tracker_aktion({"aktion": "update", "id": k["eintrag"]["id"], "basis": k["eintrag"],
                            "stand": k["stand"], "Notizen": "von B"})
        self.assertEqual(app.lade_tracker()[0]["Notizen"], "von B")

    def test_gleiche_aenderung_ist_kein_konflikt(self):
        self.anlegen()
        a, b = self.fenster(), self.fenster()
        for f in (a, b):
            app.tracker_aktion({**f, "aktion": "update", "Notizen": "gleich"})
        self.assertEqual(app.lade_tracker()[0]["Notizen"], "gleich")

    def test_status_und_termine_werden_gemeinsam_geprueft(self):
        self.anlegen()
        a, b = self.fenster(), self.fenster()
        app.tracker_aktion({**a, "aktion": "update", "Status": "interview"})
        k = self.konflikt({**b, "aktion": "update", "Follow-up am": "2027-01-20"})
        self.assertEqual(k["felder"], ["Status"])
        self.konflikt({**b, "aktion": "nachgefasst"})
        self.konflikt({**b, "aktion": "beworben"})

    def test_verschobene_zeile_wird_wiedergefunden(self):
        self.anlegen(Firma="Davor")
        self.anlegen()
        self.anlegen(Firma="Acme Nord")
        b = self.fenster(1)
        app.tracker_aktion({**self.fenster(0), "aktion": "loeschen"})
        app.tracker_aktion({**b, "aktion": "update", "Notizen": "neu"})
        self.assertEqual([(r["Firma"], r["Notizen"]) for r in app.lade_tracker()],
                         [("Acme", "neu"), ("Acme Nord", "alt")])

    def test_geloeschter_eintrag_trifft_keine_andere_zeile(self):
        self.anlegen()
        self.anlegen(Firma="Acme Nord")
        b = self.fenster(0)
        app.tracker_aktion({**self.fenster(0), "aktion": "loeschen"})
        for aktion in ({"aktion": "update", "Notizen": "neu"}, {"aktion": "loeschen"}):
            self.assertEqual(self.konflikt({**b, **aktion})["grund"], "weg")

    def test_identische_schluessel_nur_bei_unveraendertem_tracker(self):
        self.anlegen()
        self.anlegen()
        b = self.fenster(0)
        app.tracker_aktion({**self.fenster(1), "aktion": "update", "Notizen": "zweite"})
        self.assertEqual([r["Notizen"] for r in app.lade_tracker()], ["alt", "zweite"])
        self.assertEqual(self.konflikt({**b, "aktion": "update", "Ergebnis": "x"})["grund"],
                         "mehrdeutig")
        # Bleibt nur der Zwilling übrig, darf ihn das alte Fenster nicht treffen.
        app.tracker_aktion({**self.fenster(0), "aktion": "loeschen"})
        self.assertEqual(self.konflikt({**b, "aktion": "loeschen"})["grund"], "mehrdeutig")

    def test_analyse_id_findet_umbenannten_eintrag(self):
        self.anlegen(**{"Analyse-ID": "fall1"})
        a, b = self.fenster(), self.fenster()
        app.tracker_aktion({**a, "aktion": "update", "Firma": "Acme GmbH"})
        app.tracker_aktion({**b, "aktion": "update", "Notizen": "neu"})
        r = app.lade_tracker()[0]
        self.assertEqual((r["Firma"], r["Notizen"]), ("Acme GmbH", "neu"))

    def test_loeschen_prueft_den_vollstaendigen_stand(self):
        self.anlegen()
        a, b = self.fenster(), self.fenster()
        app.tracker_aktion({**a, "aktion": "update", "Notizen": "wichtig"})
        self.assertEqual(self.konflikt({**b, "aktion": "loeschen"})["felder"], ["Notizen"])

    def test_rueckgaengig_nur_ohne_neuere_statusaenderung(self):
        self.anlegen()
        vorher = {"Status": "beworben", "Beworben am": "2026-12-02", "Follow-up am": "2026-12-14"}
        res = app.tracker_aktion({**self.fenster(), "aktion": "update", "Status": "interview"})
        undo = {"aktion": "update", "id": 0, "basis": res["eintrag"], "stand": res["stand"],
                "rueckgaengig": True, **vorher}
        app.tracker_aktion({**self.fenster(), "aktion": "update", "Notizen": "später"})
        app.tracker_aktion(undo)
        r = app.lade_tracker()[0]
        self.assertEqual((r["Status"], r["Notizen"]), ("beworben", "später"))
        res = app.tracker_aktion({**self.fenster(), "aktion": "update", "Status": "interview"})
        app.tracker_aktion({**self.fenster(), "aktion": "update", "Follow-up am": "2027-02-01"})
        self.konflikt({**undo, "basis": res["eintrag"], "stand": res["stand"]})

    def test_bewusst_geleerte_notiz_bleibt_leer(self):
        self.anlegen()
        app.tracker_aktion({**self.fenster(), "aktion": "update", "Notizen": ""})
        r = app.lade_tracker()[0]
        self.assertEqual((r["Notizen"], r["Follow-up am"]), ("", "2026-12-14"))

    def test_kalender_rueckgaengig_behaelt_neuere_wiedervorlage(self):
        self.anlegen()
        daten = app.termine.lade(app._kalender_pfad())
        daten["regeln"]["wiedervorlage"] = "automatisch"
        app.termine.speichere(app._kalender_pfad(), daten)
        app.kalender_pruefen()
        meldung = app.termine.lade(app._kalender_pfad())["meldungen"][0]
        app.tracker_aktion({**self.fenster(), "aktion": "update", "Follow-up am": "2027-03-01"})
        with self.assertRaises(ValueError):
            app.kalender_aktion({"aktion": "rueckgaengig", "id": meldung["id"]})
        r = app.lade_tracker()[0]
        self.assertEqual((r["Status"], r["Follow-up am"]), ("follow-up", "2027-03-01"))

    def test_http_antwort_409_mit_aktuellem_stand(self):
        self.anlegen()
        b = self.fenster()
        app.tracker_aktion({**self.fenster(), "aktion": "update", "Notizen": "von A"})
        server = app.CockpitServer(("127.0.0.1", 0), app.Handler)
        t = threading.Thread(target=server.serve_forever)
        t.start()
        try:
            port = server.server_address[1]
            anfrage = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/tracker",
                json.dumps({**b, "aktion": "update", "Notizen": "von B"}).encode(),
                {"Content-Type": "application/json", "X-JobScout": "1"})
            with self.assertRaises(urllib.error.HTTPError) as cm:
                urllib.request.urlopen(anfrage)
            with cm.exception as antwort:
                self.assertEqual(antwort.code, 409)
                inhalt = json.load(antwort)
            self.assertEqual(inhalt["konflikt"]["eintrag"]["Notizen"], "von A")
            self.assertTrue(inhalt["fehler"])
        finally:
            server.shutdown()
            t.join()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
