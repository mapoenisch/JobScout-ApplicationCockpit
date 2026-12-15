"""Tests für die Gates in cv_formulieren: Verb-Drift, Unicode, gesperrte Claims."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cv_formulieren as f  # noqa: E402


def _cv(punkte):
    return {"berufserfahrung": [{"unter": [{"punkte": punkte}]}],
            "weitere_stationen": [], "ausbildung": [], "interessen": [],
            "kurzprofil": [], "kernkompetenzen": [], "zusatzqualifikationen": {}}


def _e(notizen="", antworten=None):
    return {"eingabe": {"stationen": [{"notizen": notizen}], "ausbildung": [], "extras": []},
            "antworten": antworten or [], "kurzprofil": {"quellen": []}}


class CvGatesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.gesperrt = Path(self.tmp.name) / "gesperrte_claims.json"
        self.patch = patch.object(f, "GESPERRTE_DATEI", self.gesperrt)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def test_verb_drift_wird_gemeldet(self):
        w = f._verb_drift_warnungen(
            _cv(["leitete die Migration des CRM-Systems"]),
            _e("unterstützte die Migration des CRM-Systems"))
        self.assertEqual(len(w), 1)
        self.assertIn("Verb-Drift", w[0])
        self.assertIn("Stufe 3", w[0])

    def test_gleiche_verb_stufe_ist_ok(self):
        w = f._verb_drift_warnungen(
            _cv(["unterstützte die Migration des CRM-Systems"]),
            _e("unterstützte die Migration des CRM-Systems"))
        self.assertEqual(w, [])

    def test_verb_drift_ohne_gemeinsamen_inhalt_ist_ok(self):
        w = f._verb_drift_warnungen(
            _cv(["leitete das Messeteam"]),
            _e("unterstützte die Migration des CRM-Systems"))
        self.assertEqual(w, [])

    def test_unsichtbare_zeichen_werden_gemeldet(self):
        w = f._unicode_warnungen(_cv(["Baute\u200b das CRM um"]))
        self.assertTrue(any("Unsichtbare Zeichen" in x for x in w))

    def test_gemischte_schrift_wird_gemeldet(self):
        w = f._unicode_warnungen(_cv(["Beratung bei Sаlesforce"]))  # kyrillisches а
        self.assertTrue(any("Gemischtsprachige" in x for x in w))

    def test_gesperrte_aussage_wird_wiedergefunden(self):
        self.gesperrt.write_text(json.dumps([
            {"aussage": "Team von 10 geleitet", "grund": "nicht belegbar"}]),
            encoding="utf-8")
        w = f._gesperrt_warnungen(_cv(["Team von 10 geleitet und skaliert"]))
        self.assertEqual(len(w), 1)
        self.assertIn("Gesperrte Aussage", w[0])

    def test_claim_sperren_und_freigeben(self):
        r = f.claim_sperren({"aussage": "Umsatz verdoppelt"})
        self.assertEqual(len(r["gesperrte_claims"]), 1)
        # Duplikat wird nicht doppelt gespeichert
        f.claim_sperren({"aussage": "umsatz verdoppelt!"})
        self.assertEqual(len(f._lade_gesperrte()), 1)
        f.claim_freigeben({"index": 0})
        self.assertEqual(f._lade_gesperrte(), [])


if __name__ == "__main__":
    unittest.main()
