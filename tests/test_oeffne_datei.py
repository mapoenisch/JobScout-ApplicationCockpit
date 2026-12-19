"""Test: Der Interview-Workspace darf seine Zustandsdatei öffnen – und nur die."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import jobscout_app as app  # noqa: E402


class OeffneDateiTest(unittest.TestCase):
    def test_coaching_state_ist_freigegeben(self):
        with tempfile.TemporaryDirectory() as tmp:
            basis = Path(tmp)
            (basis / "interview").mkdir()
            (basis / "interview" / "coaching_state.md").write_text("x", encoding="utf-8")
            with patch.object(app, "BASIS", basis), \
                    patch.object(app.plattform, "oeffne_pfad",
                                 return_value={"ok": True}) as oeffnen:
                r = app.oeffne_datei("interview/coaching_state.md")
            self.assertTrue(r["ok"])
            oeffnen.assert_called_once()

    def test_pfad_ausserhalb_des_projekts_wird_abgelehnt(self):
        with tempfile.TemporaryDirectory() as tmp:
            basis = Path(tmp)
            (basis / "interview").mkdir()
            with patch.object(app, "BASIS", basis), \
                    patch.object(app.plattform, "oeffne_pfad") as oeffnen:
                with self.assertRaises(ValueError):
                    app.oeffne_datei("../../etc/hosts")
            oeffnen.assert_not_called()

    def test_andere_interview_dateien_bleiben_gesperrt(self):
        with tempfile.TemporaryDirectory() as tmp:
            basis = Path(tmp)
            (basis / "interview").mkdir()
            (basis / "interview" / "coach_laeufe.json").write_text("{}", encoding="utf-8")
            with patch.object(app, "BASIS", basis), \
                    patch.object(app.plattform, "oeffne_pfad") as oeffnen:
                with self.assertRaises(ValueError):
                    app.oeffne_datei("interview/coach_laeufe.json")
            oeffnen.assert_not_called()


if __name__ == "__main__":
    unittest.main()
