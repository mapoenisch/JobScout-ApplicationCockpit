"""Tests für Tracker-Aktionen mit Versand- und Wiedervorlagedatum."""
import sys
import tempfile
import unittest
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


if __name__ == "__main__":
    unittest.main()
