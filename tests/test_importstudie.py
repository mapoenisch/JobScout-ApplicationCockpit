"""Nur synthetische Ergebnisse für die Entscheidungsschwellen."""
import unittest
from tests.importstudie.auswerten import auswerten
from tests.importstudie.start import aufgaben


class ImportstudieTest(unittest.TestCase):
    def setUp(self):
        self.lauefe = [[{"weg": a["weg"], "fall": a["fall"], "status": "korrekt",
                         "hilfe": False, "korrekturen": 0, "sekunden": 10 if a["weg"] == "A" else 7}
                        for a in aufgaben(n)] for n in range(1, 6)]

    def test_median_und_entscheidungsgrenze(self):
        self.lauefe[0][1]["sekunden"] = 120
        self.lauefe[1][0]["status"] = "abbruch"
        r = auswerten(self.lauefe)
        self.assertEqual(r["zeitgewinn_prozent"], [30, None, 30, 30, 30])
        self.assertTrue(r["prototyp_pruefen"])
        self.assertEqual(r["ergebnisse"]["B"]["korrekt"], 14)
        self.lauefe[2][1]["sekunden"] = 8
        self.lauefe[2][3]["sekunden"] = 8
        self.assertFalse(auswerten(self.lauefe)["prototyp_pruefen"])

    def test_falsche_uebernahme_und_fehlende_aufgabe(self):
        self.lauefe[0][1]["status"] = "fehler"
        self.assertFalse(auswerten(self.lauefe)["prototyp_pruefen"])
        self.lauefe[-1].pop()
        with self.assertRaises(ValueError):
            auswerten(self.lauefe)

    def test_reihenfolge_und_unvollstaendige_anzeigen(self):
        for i in (1, 2):
            faelle = aufgaben(i)
            self.assertEqual(len({f["link"] for f in faelle}), 6)
            self.assertEqual(sum(f["ort"] == "" for f in faelle), 2)
            self.assertEqual([f["weg"] for f in faelle[::2]], ["A" if i == 1 else "B"] * 3)
            for f in faelle:
                self.assertIn(f["kern"], f["text"])
