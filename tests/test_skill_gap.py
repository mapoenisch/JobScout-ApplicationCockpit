"""Tests für die lokale Skill-Gap-Analyse und Kursempfehlungen."""
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import skill_gap  # noqa: E402

KATALOG = """Lücke;Quelle_Anzeigen_oder_Strategisch;Häufigkeit_in_Anzeigen;Empfohlener_Kurs;Kosten;Dauer;Anbieter;Anerkennung;Prüfung_ja_nein;Link
SAP;Anzeigen;13;SAP Grundlagen;Kostenlos;20 Std.;SAP Learning;Mittel;ja;https://learning.sap.com/
Verhandlung;Strategisch;n/a;Verhandeln lernen;Kostenlos;12 Std.;Coursera;Hoch;ja;https://coursera.org/kurs
"""

LUECKEN = [
    {"skill": "SAP", "kategorie": "CRM & Tools", "anteil": 13.0, "anzahl": 13},
    {"skill": "Verhandlung", "kategorie": "Vertriebsmethoden",
     "anteil": 5.0, "anzahl": 5},
]


def _antwort(kurs: str = "SAP Grundlagen", luecke: str = "SAP") -> dict:
    return {"zusammenfassung": "SAP hat die höchste Marktnachfrage.",
            "empfehlungen": [{"luecke": luecke, "kurs": kurs,
                              "begruendung": "Deckt ERP-Grundlagen ab.",
                              "prioritaet": "hoch"}],
            "start": f"Zuerst {kurs}."}


class SkillGapTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.katalog = self.d / "kurse.csv"
        self.katalog.write_text(KATALOG, encoding="utf-8")
        self.patches = [
            mock.patch.object(skill_gap, "BASIS", self.d),
            mock.patch.object(skill_gap, "KURSE_PFAD", self.katalog),
            mock.patch.object(skill_gap, "STANDARD_KURSE_PFAD", self.d / "standard.csv"),
        ]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    # ---------- Quellen ----------

    def test_katalog_liest_fakten_und_verwirft_bad_links(self):
        kurse = skill_gap.lade_katalog()
        self.assertEqual(len(kurse), 2)
        sap = next(k for k in kurse if k["kurs"] == "SAP Grundlagen")
        self.assertEqual(sap["kosten"], "Kostenlos")
        self.assertEqual(sap["anbieter"], "SAP Learning")
        self.assertEqual(sap["link"], "https://learning.sap.com/")
        self.assertEqual(sap["herkunft"], "Katalog")

    def test_fehlender_katalog_ist_leer(self):
        with mock.patch.object(skill_gap, "KURSE_PFAD",
                               self.d / "gibt-es-nicht.csv"):
            self.assertEqual(skill_gap.lade_katalog(), [])

    def test_standardkatalog_wenn_nutzerkatalog_fehlt(self):
        skill_gap.STANDARD_KURSE_PFAD.write_text(KATALOG, encoding="utf-8")
        self.katalog.unlink()
        self.assertEqual(len(skill_gap.lade_katalog()), 2)
        self.assertFalse(self.katalog.exists())
        self.assertEqual(skill_gap.lade_katalog(self.katalog), [])

    def test_eigener_katalog_hat_vorrang_auch_wenn_leer(self):
        skill_gap.STANDARD_KURSE_PFAD.write_text(KATALOG, encoding="utf-8")
        self.katalog.write_text(KATALOG.replace("SAP Grundlagen", "Eigener Kurs"), encoding="utf-8")
        self.assertEqual(skill_gap.lade_katalog()[0]["kurs"], "Eigener Kurs")
        self.katalog.write_text("", encoding="utf-8")
        self.assertEqual(skill_gap.lade_katalog(), [])

    def test_hits_parsen_und_ungueltigen_link_verwerfen(self):
        hits = skill_gap.parse_hits(
            "CRM | HubSpot Kurs | HubSpot Academy | 0 € | 3 Std. | https://academy.hubspot.com/\n"
            "CRM | Zweiter Kurs | X | 0 € | 1 Std. | javascript:alert(1)\n"
            "# Kommentar\n"
            "Ohne Kurs\n")
        self.assertEqual(len(hits), 2)
        self.assertEqual(hits[0]["link"], "https://academy.hubspot.com/")
        self.assertEqual(hits[1]["link"], "")

    # ---------- Lücken ----------

    def test_luecken_sortiert_nach_marktnachfrage(self):
        jobs = [("Sales Manager", "SAP und Verhandlung gesucht")] * 3
        ergebnisse = [
            {"kategorie": "A", "skill": "SAP", "anzahl": 3, "anteil": 100.0,
             "status": "luecke"},
            {"kategorie": "B", "skill": "Verhandlung", "anzahl": 1,
             "anteil": 33.3, "status": "luecke"},
            {"kategorie": "C", "skill": "Englisch", "anzahl": 2,
             "anteil": 66.7, "status": "vorhanden"},
        ]
        radar = types.SimpleNamespace(lade_jobs=lambda: jobs,
                                      analysiere=lambda _jobs: ergebnisse)
        with mock.patch.object(skill_gap, "_radar", return_value=radar):
            r = skill_gap.luecken()
        self.assertEqual([e["skill"] for e in r["luecken"]],
                         ["SAP", "Verhandlung"])
        self.assertEqual(r["stellen"], 3)

    def test_luecken_ohne_stellen_melden_hinweis(self):
        radar = types.SimpleNamespace(lade_jobs=lambda: [])
        with mock.patch.object(skill_gap, "_radar", return_value=radar):
            with self.assertRaises(ValueError) as ctx:
                skill_gap.luecken()
        self.assertIn("Suchlauf", str(ctx.exception))

    # ---------- Empfehlungen ----------

    def _erzeuge(self, antwort, hits="", chat=None, luecken=None):
        chat = chat or mock.Mock(return_value=antwort)
        with mock.patch.object(skill_gap.ki_provider, "aktiver_modus",
                               return_value="lokal"), \
             mock.patch.object(skill_gap.lokale_ki, "ki_modus",
                               return_value="lokal"), \
             mock.patch.object(skill_gap.lokale_ki, "pruefe_bereit"), \
             mock.patch.object(skill_gap.lokale_ki, "chat_json", chat):
            r = skill_gap.erzeuge_empfehlungen(
                {"luecken": LUECKEN if luecken is None else luecken,
                 "stellen": 40, "hits": hits})
        return r, chat

    def test_empfehlungen_holen_luecken_aus_dem_radar(self):
        """Ohne vorgegebene Lücken kommt der Radar-Pfad zum Zug (kein Shadowing)."""
        chat = mock.Mock(return_value=_antwort())
        with mock.patch.object(skill_gap.ki_provider, "aktiver_modus",
                               return_value="lokal"), \
             mock.patch.object(skill_gap.lokale_ki, "ki_modus",
                               return_value="lokal"), \
             mock.patch.object(skill_gap.lokale_ki, "pruefe_bereit"), \
             mock.patch.object(skill_gap, "luecken",
                               return_value={"stellen": 40, "luecken": LUECKEN,
                                             "anzahl": len(LUECKEN)}), \
             mock.patch.object(skill_gap.lokale_ki, "chat_json", chat):
            r = skill_gap.erzeuge_empfehlungen({"hits": ""})
        self.assertTrue(r["ok"])
        self.assertEqual(r["luecken"], LUECKEN)
        self.assertIn("SAP", chat.call_args[0][0])

    def test_katalog_luecke_wird_auf_radar_skill_abgebildet(self):
        self.katalog.write_text(
            "Lücke;Quelle_Anzeigen_oder_Strategisch;Häufigkeit_in_Anzeigen;"
            "Empfohlener_Kurs;Kosten;Dauer;Anbieter;Anerkennung;"
            "Prüfung_ja_nein;Link\n"
            "Salesforce Sales Cloud;Anzeigen;1;Trailhead;Kostenlos;10 Std.;"
            "Salesforce Academy;Hoch;ja;https://trailhead.salesforce.com/\n",
            encoding="utf-8")
        kurse = skill_gap.lade_katalog()
        self.assertEqual(kurse[0]["luecke"], "Salesforce")
        salesforce = [{"skill": "Salesforce", "kategorie": "CRM & Tools",
                       "anteil": 1.0, "anzahl": 1}]
        r, _ = self._erzeuge(
            _antwort(kurs="Trailhead", luecke="Salesforce"),
            luecken=salesforce)
        self.assertEqual(r["empfehlungen"][0]["luecke"], "Salesforce")

    def test_lokal_waehlt_kurs_und_schreibt_fakten_aus_katalog(self):
        r, chat = self._erzeuge(_antwort())
        self.assertTrue(r["ok"])
        self.assertEqual(r["pfad"], f"kurs_empfehlungen_{skill_gap.date.today():%Y-%m}.md")
        md = (self.d / r["pfad"]).read_text(encoding="utf-8")
        self.assertIn("**Kurs:** SAP Grundlagen", md)
        self.assertIn("**Anbieter:** SAP Learning", md)
        self.assertIn("**Link:** https://learning.sap.com/", md)
        self.assertIn("Einschätzung", md)
        prompt = chat.call_args[0][0]
        self.assertIn("<<<DATEN LUECKEN", prompt)
        self.assertIn("<<<DATEN KATALOG", prompt)
        self.assertIn("SAP", prompt)

    def test_erfundener_kurs_wird_verworfen(self):
        with self.assertRaises(RuntimeError):
            self._erzeuge(_antwort(kurs="SAP Superkurs"))

    def test_kurs_mit_falscher_luecke_wird_verworfen(self):
        with self.assertRaises(RuntimeError):
            self._erzeuge(_antwort(kurs="Verhandeln lernen", luecke="SAP"))

    def test_eingefuegter_treffer_wird_verwendet(self):
        r, _ = self._erzeuge(
            _antwort(kurs="Eigener Kurs", luecke="SAP"),
            hits="SAP | Eigener Kurs | Anbieter X | 10 € | 2 Std. | https://example.com/k")
        emp = r["empfehlungen"][0]
        self.assertEqual(emp["herkunft"], "Eingefügt")
        self.assertEqual(emp["kosten"], "10 €")
        self.assertEqual(emp["link"], "https://example.com/k")

    def test_modus_aus_und_handoff_verweigern(self):
        for modus, wort in (("aus", "aus"), ("handoff", "Übergabe")):
            with mock.patch.object(skill_gap.ki_provider, "aktiver_modus",
                                   return_value=modus), \
                 mock.patch.object(skill_gap.lokale_ki, "chat_json") as local_chat, \
                 mock.patch.object(skill_gap.ki_provider, "chat_json") as cli_chat:
                with self.assertRaises(RuntimeError) as ctx:
                    skill_gap.erzeuge_empfehlungen({"luecken": LUECKEN})
            self.assertIn(wort, str(ctx.exception))
            local_chat.assert_not_called()
            cli_chat.assert_not_called()

    def test_cli_agent_nutzt_ki_provider_und_prueft_katalog_fakten(self):
        # Gültiger Kurs mit absichtlich falschen Zusatzfeldern vom CLI-Agenten:
        # Fakten müssen ausschließlich aus dem Katalog stammen.
        antwort = {
            "zusammenfassung": "SAP hat die höchste Marktnachfrage.",
            "empfehlungen": [{
                "luecke": "SAP",
                "kurs": "SAP Grundlagen",
                "begruendung": "Deckt ERP-Grundlagen ab.",
                "prioritaet": "hoch",
                "anbieter": "Fake Academy",
                "link": "https://evil.example/",
                "kosten": "999 €",
            }],
            "start": "Zuerst SAP Grundlagen.",
        }
        for modus in ("claude", "codex", "opencode", "gemini", "custom"):
            with self.subTest(modus=modus):
                with mock.patch.object(skill_gap.ki_provider, "aktiver_modus",
                                       return_value=modus), \
                     mock.patch.object(skill_gap.ki_provider, "chat_json",
                                       return_value=antwort) as cli_chat, \
                     mock.patch.object(skill_gap.lokale_ki, "chat_json") as local_chat, \
                     mock.patch.object(skill_gap.lokale_ki, "pruefe_bereit") as pruefe:
                    r = skill_gap.erzeuge_empfehlungen({"luecken": LUECKEN, "stellen": 40})
                self.assertTrue(r["ok"])
                self.assertEqual(r["agent"], modus)
                emp = r["empfehlungen"][0]
                self.assertEqual(emp["anbieter"], "SAP Learning")
                self.assertEqual(emp["kosten"], "Kostenlos")
                self.assertEqual(emp["link"], "https://learning.sap.com/")
                cli_chat.assert_called_once()
                local_chat.assert_not_called()
                pruefe.assert_not_called()

        # Erfundener Kurs vom CLI-Agenten wird genauso verworfen wie bei lokal.
        with mock.patch.object(skill_gap.ki_provider, "aktiver_modus",
                               return_value="claude"), \
             mock.patch.object(skill_gap.ki_provider, "chat_json",
                               return_value=_antwort(kurs="Erfundener SAP Kurs")):
            with self.assertRaises(RuntimeError):
                skill_gap.erzeuge_empfehlungen({"luecken": LUECKEN, "stellen": 40})

    def test_uebersicht_enthaelt_ki_typ_und_bereit(self):
        fake_info = {"id": "codex", "typ": "cli", "installiert": True}
        with mock.patch.object(skill_gap.ki_provider, "agent_info",
                               return_value=fake_info), \
             mock.patch.object(skill_gap, "luecken",
                               return_value={"stellen": 0, "luecken": [], "anzahl": 0}):
            u = skill_gap.uebersicht()
        self.assertEqual(u["ki"], {"modus": "codex", "typ": "cli", "bereit": True})

    def test_ohne_luecken_kein_modellaufruf(self):
        with mock.patch.object(skill_gap.ki_provider, "aktiver_modus",
                               return_value="lokal"), \
             mock.patch.object(skill_gap.lokale_ki, "ki_modus",
                               return_value="lokal"), \
             mock.patch.object(skill_gap.lokale_ki, "pruefe_bereit"), \
             mock.patch.object(skill_gap, "luecken",
                               return_value={"stellen": 40, "luecken": [],
                                             "anzahl": 0}), \
             mock.patch.object(skill_gap.lokale_ki, "chat_json") as chat:
            with self.assertRaises(ValueError):
                skill_gap.erzeuge_empfehlungen({})
        chat.assert_not_called()


if __name__ == "__main__":
    unittest.main()
