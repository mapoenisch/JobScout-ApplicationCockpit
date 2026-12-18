"""Tests für den Bewerbungsablauf im Cockpit (Follow-ups, Auswahl, Fälle)."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import jobscout_app as app  # noqa: E402


def _tracker(**felder) -> dict:
    r = {"id": 0, "Firma": "", "Position": "", "Link": "", "Status": "",
         "Erstellt am": "", "Beworben am": "", "Follow-up am": "",
         "Ergebnis": "", "Notizen": ""}
    r.update(felder)
    return r


def _stelle(titel="Sales Manager", firma="Neu GmbH", link="https://neu/1",
            **felder) -> dict:
    s = {"id": 3, "titel": titel, "firma": firma, "ort": "Leipzig",
         "link": link, "score": 80}
    s.update(felder)
    return s


class BewerbungsablaufTest(unittest.TestCase):
    def _lauf(self, rows, stellen, faelle=None):
        kwargs = ({"side_effect": faelle} if isinstance(faelle, list)
                  else {"return_value": faelle or {"ok": True, "id": "f1"}})
        with mock.patch.object(app, "lade_tracker", return_value=rows), \
             mock.patch.object(app, "speichere_tracker") as speichern, \
             mock.patch.object(app.analyse, "fall_anlegen",
                               **kwargs) as anlegen:
            r = app.bewerbungsablauf({"stellen": stellen})
        return r, speichern, anlegen

    def test_faellige_wiedervorlage_wird_follow_up(self):
        rows = [_tracker(Firma="Alt GmbH", Position="Sales",
                         Status="beworben", **{"Beworben am": "2026-01-01"})]
        r, speichern, _ = self._lauf(rows, [_stelle()])
        self.assertEqual([f["Firma"] for f in r["followups"]], ["Alt GmbH"])
        self.assertEqual(rows[0]["Status"], "follow-up")
        speichern.assert_called_once()

    def test_keine_wiedervorlage_ohne_aenderung(self):
        rows = [_tracker(Firma="Neu GmbH", Status="beworben",
                         **{"Beworben am": "2026-12-17"})]
        _, speichern, _ = self._lauf(rows, [_stelle()])
        speichern.assert_not_called()

    def test_firma_im_tracker_wird_uebersprungen(self):
        rows = [_tracker(Firma="Schon GmbH", Status="vorbereitet")]
        r, _, anlegen = self._lauf(rows, [_stelle(firma="schon gmbh")])
        self.assertEqual(len(r["uebersprungen"]), 1)
        self.assertIn("Tracker", r["uebersprungen"][0]["grund"])
        anlegen.assert_not_called()

    def test_link_im_tracker_wird_uebersprungen(self):
        rows = [_tracker(Firma="Andere GmbH", Link="https://neu/1")]
        r, _, anlegen = self._lauf(rows, [_stelle()])
        self.assertEqual(len(r["uebersprungen"]), 1)
        anlegen.assert_not_called()

    def test_auswahl_legt_fall_an_und_liefert_naechsten(self):
        r, _, anlegen = self._lauf([], [_stelle()])
        self.assertEqual(r["naechster"], "f1")
        self.assertEqual(r["faelle"][0]["titel"], "Sales Manager")
        anlegen.assert_called_once()
        self.assertEqual(anlegen.call_args[0][0]["art"], "job")

    def test_doppelte_auswahl_wird_einmal_angelegt(self):
        r, _, anlegen = self._lauf([], [_stelle(), _stelle()])
        self.assertEqual(len(r["faelle"]), 1)
        anlegen.assert_called_once()

    def test_fehler_einer_stelle_blockiert_die_anderen_nicht(self):
        fehler = ValueError("Titel fehlt")
        r, _, _ = self._lauf(
            [], [_stelle(), _stelle(titel="Andere Stelle", link="https://neu/2")],
            faelle=[fehler, {"ok": True, "id": "f2"}])
        self.assertEqual(len(r["uebersprungen"]), 1)
        self.assertIn("Titel fehlt", r["uebersprungen"][0]["grund"])
        self.assertEqual([f["id"] for f in r["faelle"]], ["f2"])

    def test_vorhandener_fall_wird_wiederverwendet(self):
        r, _, _ = self._lauf([], [_stelle()],
                             faelle={"ok": True, "id": "f1", "vorhanden": True})
        self.assertTrue(r["faelle"][0]["vorhanden"])
        self.assertEqual(r["naechster"], "f1")

    def test_grosse_auswahl_wird_vollstaendig_verarbeitet(self):
        stellen = [_stelle(titel=f"Stelle {i}", link=f"https://neu/{i}")
                   for i in range(25)]
        faelle = [{"ok": True, "id": f"f{i}"} for i in range(25)]
        r, _, anlegen = self._lauf([], stellen, faelle=faelle)
        self.assertEqual(len(r["faelle"]), 25)
        self.assertEqual(anlegen.call_count, 25)

    def test_leere_auswahl_wirft_fehler(self):
        with self.assertRaises(ValueError):
            app.bewerbungsablauf({"stellen": []})


if __name__ == "__main__":
    unittest.main()
