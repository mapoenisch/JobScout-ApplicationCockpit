"""Tests für den Interview-Workspace (gemeinsamer Zustand + Profil-Rückfluss)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import interview_coach as ic  # noqa: E402

ZUSTAND = """# Coaching State — Test

## Storybank
| ID | Title | Primary Skill | Secondary Skill | Earned Secret | Strength | Use Count | Last Used |
|----|-------|---------------|-----------------|---------------|----------|-----------|-----------|
| S001 | Einwand am Telefon gelöst | Einwandbehandlung | Beratung | Erst zuhören, dann Zahl | 4 | 2 | 2026-12-01 |

## Interview Loops (active)
### SoftwareOne
- Status: Interviewing
- Concerns surfaced: Fehlende IT-Branche → Brücke über CRM-Praxis; kurze OBI-Station → Fokus auf Ergebnis
- Prepared questions: Wie misst das Team Erfolg?

### Andere GmbH
- Status: Decoded

## Positioning Statement
- Date: 2026-12-02
- Core statement: Ich verkaufe B2B-Software mit Handels-Handwerk und CRM-Disziplin.
- Hook (10s): Vom Baustoffhandel in den Softwarevertrieb – mit Zahlen.

## Session Log
### Recent Sessions
| Date | Commands Run | Key Outcomes |
|------|--------------|--------------|
| 2026-12-02 | decode, concerns | 4 Einwände gebaut |
"""


class InterviewCoachTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.zustand = self.d / "coaching_state.md"
        self.zustand.write_text(ZUSTAND, encoding="utf-8")
        self.laeufe = self.d / "coach_laeufe.json"
        self.profil = self.d / "profil.json"
        self.profil.write_text(json.dumps({"persoenlich": {"vorname": "Test"}}), encoding="utf-8")
        self.tracker = self.d / "tracker.csv"
        self.tracker.write_text("Firma;Position;Link;Status;Erstellt am;Beworben am;Follow-up am;Ergebnis;Notizen\n"
                                "SoftwareOne;Presales;https://x;interview;;;;\n", encoding="utf-8-sig")
        self.faelle = self.d / "faelle.json"
        self.faelle.write_text("[]", encoding="utf-8")
        self.patches = [
            patch.object(ic, "ORDNER", self.d),
            patch.object(ic, "ZUSTAND", self.zustand),
            patch.object(ic, "LAEUFE", self.laeufe),
            patch.object(ic, "TRACKER_PFAD", self.tracker),
            patch.object(ic, "FAELLE_DATEI", self.faelle),
        ]
        import cv_editor
        self.patches.append(patch.object(cv_editor, "PROFIL_PFAD", self.profil))
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def test_uebersicht_liest_firma_stories_und_positionierung(self):
        u = ic.uebersicht("SoftwareOne")
        z = u["zustand"]
        self.assertIn("Fehlende IT-Branche", z["einwaende"])
        self.assertEqual(len(z["stories"]), 1)
        self.assertIn("Handels-Handwerk", z["positionierung"]["kern"])
        self.assertEqual(z["sessions"][0]["Commands Run"], "decode, concerns")
        self.assertEqual([f["firma"] for f in u["firmen"]], ["SoftwareOne"])

    def test_sync_schreibt_positionierung_einwaende_stories(self):
        r = ic.sync_ins_profil({"firma": "SoftwareOne"})
        self.assertEqual(set(r["geschrieben"]), {"Positionierung", "Einwände", "Stories"})
        profil = json.loads(self.profil.read_text(encoding="utf-8"))
        self.assertIn("Handels-Handwerk", profil["beruf"]["positionierung"])
        self.assertIn("Fehlende IT-Branche", profil["beruf"]["einwaende"])
        self.assertIn("S001", profil["beruf"]["stories"])

    def test_sync_ohne_erkenntnisse_meldet_fehler(self):
        self.zustand.write_text("# Coaching State\n\n## Interview Loops (active)\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            ic.sync_ins_profil({"firma": "SoftwareOne"})

    def test_prompt_enthaelt_befehl_kontext_und_zustand(self):
        p = ic.baue_prompt("SoftwareOne", "Presales", "decode")
        self.assertIn("references/commands/decode.md", p)
        self.assertIn("interview/coaching_state.md", p)
        self.assertIn("<<<DATEN PROJEKT-KONTEXT", p)

    def test_erledigt_markiert_schritt(self):
        gestartet = []

        def starte_fn(prompt, kennung):
            gestartet.append(kennung)
            return {"prompt_datei": "x"}

        ic.starte({"firma": "SoftwareOne", "position": "Presales",
                   "schritt": "decode"}, starte_fn)
        self.assertEqual(gestartet, ["coach_decode"])
        laeufe = ic.lade_laeufe()
        key = ic._norm_firma("SoftwareOne")
        self.assertIn("gestartet", laeufe[key]["schritte"]["decode"])
        ic.erledigt({"firma": "SoftwareOne", "schritt": "decode", "erledigt": True})
        self.assertTrue(ic.lade_laeufe()[key]["schritte"]["decode"]["erledigt"])

    def test_unbekannter_schritt(self):
        with self.assertRaises(ValueError):
            ic.baue_prompt("SoftwareOne", "", "gibtsnicht")

    def test_explizite_position_ohne_fall_haengt_keine_fremde_analyse_an(self):
        self.tracker.write_text(
            "Firma;Position;Link;Status;Erstellt am;Beworben am;Follow-up am;Ergebnis;Notizen\n"
            "Acme GmbH;Sales Manager;https://x/1;beworben;;;;\n"
            "Acme GmbH;Engineer;https://x/2;interview;;;;\n", encoding="utf-8-sig")
        self.faelle.write_text(json.dumps([
            {"id": "f1", "firma": "Acme GmbH", "titel": "Sales Manager",
             "text": "SALES-JD mit vielen Vertriebsaufgaben"},
            {"id": "f2", "firma": "Acme GmbH", "titel": "Engineer",
             "text": "ENGINEER-JD mit technischen Aufgaben"},
        ]), encoding="utf-8")
        d = ic.kontext_daten("Acme GmbH", "Consultant")
        self.assertIsNone(d["fall"])
        p = ic.baue_prompt("Acme GmbH", "Consultant", "decode")
        self.assertNotIn("SALES-JD", p)
        self.assertNotIn("ENGINEER-JD", p)

    def test_explizite_position_ohne_tracker_leiht_sich_keine_andere_bewerbung(self):
        self.tracker.write_text(
            "Firma;Position;Link;Status;Erstellt am;Beworben am;Follow-up am;Ergebnis;Notizen\n"
            "Acme GmbH;Sales Manager;https://x/sales;beworben;2026-01-01;2026-01-02;;;Sales-Notiz\n",
            encoding="utf-8-sig")
        self.faelle.write_text(json.dumps([
            {"id": "f2", "firma": "Acme GmbH", "titel": "Engineer",
             "text": "ENGINEER-JD"}]), encoding="utf-8")
        d = ic.kontext_daten("Acme GmbH", "Engineer")
        self.assertEqual(d["tracker"], {})
        self.assertEqual(d["fall"]["id"], "f2")
        block = ic._kontext_block(d)
        self.assertNotIn("https://x/sales", block)
        self.assertNotIn("Sales-Notiz", block)
        self.assertIn("ENGINEER-JD", block)

    def test_rolle_bleibt_bei_mehreren_bewerbungen_pro_firma_eindeutig(self):
        self.tracker.write_text(
            "Firma;Position;Link;Status;Erstellt am;Beworben am;Follow-up am;Ergebnis;Notizen\n"
            "Acme GmbH;Sales Manager;https://x/1;beworben;;;;\n"
            "Acme GmbH;Engineer;https://x/2;interview;;;;\n", encoding="utf-8-sig")
        self.faelle.write_text(json.dumps([
            {"id": "f1", "firma": "Acme GmbH", "titel": "Sales Manager",
             "text": "SALES-JD mit vielen Vertriebsaufgaben"},
            {"id": "f2", "firma": "Acme GmbH", "titel": "Engineer",
             "text": "ENGINEER-JD mit technischen Aufgaben"},
        ]), encoding="utf-8")
        d = ic.kontext_daten("Acme GmbH", "Engineer")
        self.assertEqual(d["position"], "Engineer")
        self.assertEqual(d["fall"]["id"], "f2")
        self.assertEqual(d["tracker"]["Link"], "https://x/2")
        paare = [(x["firma"], x["position"]) for x in ic._firmen()]
        self.assertIn(("Acme GmbH", "Engineer"), paare)
        self.assertIn(("Acme GmbH", "Sales Manager"), paare)
        u = ic.uebersicht("Acme GmbH", "Engineer")
        self.assertEqual(u["aktiv_position"], "Engineer")
        p = ic.baue_prompt("Acme GmbH", "Engineer", "decode")
        self.assertIn("ENGINEER-JD", p)
        self.assertNotIn("SALES-JD", p)


if __name__ == "__main__":
    unittest.main()
