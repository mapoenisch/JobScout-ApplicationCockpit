"""Begriffsdatenbank: Schreibweisen, Wortgruppen, Vorschläge und die
Einbindung in Scoring und Skill-Radar."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import begriffe  # noqa: E402
import job_scout as js  # noqa: E402


class NormalisierenTest(unittest.TestCase):
    def test_gross_klein(self):
        self.assertEqual(begriffe.normalisiere("KundenBerater"),
                         begriffe.normalisiere("kundenberater"))
    def test_bindestrich(self):
        self.assertEqual(begriffe.normalisiere("Account-Manager"),
                         begriffe.normalisiere("Account Manager"))
    def test_umlaute(self):
        self.assertEqual(begriffe.normalisiere("Geschäftsführer"),
                         begriffe.normalisiere("Geschaeftsfuehrer"))
        self.assertEqual(begriffe.normalisiere("Straße"),
                         begriffe.normalisiere("Strasse"))
    def test_geschlechts_marker(self):
        for form in ("Kundenberater (m/w/d)", "Kundenberater:in",
                     "Kundenberater*in", "Kundenberater/in",
                     "Kundenberater (w/m/d)", "Kundenberater (all genders)",
                     "Kundenberater m/w/d", "Kundenberater:innen",
                     "Kundenberater (in)"):
            with self.subTest(form):
                self.assertEqual(begriffe.normalisiere(form), "kundenberater")
    def test_weibliche_form(self):
        self.assertEqual(begriffe.normalisiere("Kundenberaterin"),
                         "kundenberater")
        self.assertEqual(begriffe.normalisiere("Praktikantin"), "praktikant")
    def test_geschlechts_marker_mit_langen_leerzeichenfolgen(self):
        abstand = " \t\n\u00a0" * 25_000
        for marker in (":", "*", "_", "/"):
            with self.subTest(marker=marker):
                text = f"Kundenberater{abstand}{marker}{abstand}innen"
                self.assertEqual(begriffe.normalisiere(text), "kundenberater")
        self.assertEqual(begriffe.normalisiere(
            f"Kundenberater{abstand}({abstand}in{abstand})"), "kundenberater")
        self.assertEqual(begriffe.normalisiere(
            f"Kundenberater{abstand}gesucht"), "kundenberater gesucht")
        self.assertEqual(begriffe.normalisiere(
            f"Kundenberater{abstand}:{abstand}intern"), "kundenberater intern")
    def test_kein_falscher_abzug(self):
        # Wörter, die nur zufällig auf "in" enden, bleiben unverändert
        for wort in ("Berlin", "Termin", "Kamin", "Latein"):
            with self.subTest(wort):
                self.assertEqual(begriffe.normalisiere(wort), wort.lower())


class TrefferTest(unittest.TestCase):
    def test_schreibweisen(self):
        for text in ("Wir suchen Kundenberater (m/w/d)",
                     "Als Kundenberaterin beraten Sie",
                     "Kundenberater:in gesucht",
                     "Du bist unser Kunden-Berater",
                     "Kunden Berater für Leipzig"):
            with self.subTest(text):
                self.assertIsNotNone(begriffe.trifft("Kundenberater", text))
    def test_synonyme(self):
        for text in ("Kundenbetreuer im Innendienst",
                     "Customer Advisor (hybrid)",
                     "Client Advisor"):
            with self.subTest(text):
                self.assertIsNotNone(begriffe.trifft("Kundenberater", text))
    def test_gefunde_schreibweise(self):
        self.assertEqual(
            begriffe.trifft("Kundenberater", "Wir suchen eine Kundenbetreuerin"),
            "Kundenbetreuerin")
        self.assertEqual(
            begriffe.trifft("Kundenberater", "Kundenberaterin (m/w/d)"),
            "Kundenberaterin")
    def test_pflege_gegenbeispiel(self):
        # "Telefonische Kundenbetreuung" ist keine Tätigkeit als Kundenberater
        text = "Pflegekraft: telefonische Kundenbetreuung der Angehörigen"
        self.assertIsNone(begriffe.trifft("Kundenberater", text))
    def test_zusammengesetztes_wort(self):
        self.assertIsNotNone(begriffe.trifft(
            "Vertriebsinnendienst", "Vertriebsinnendienstmitarbeiter gesucht"))
    def test_zusammengeschriebene_schreibweise(self):
        self.assertIsNotNone(begriffe.trifft("E-Commerce", "Ecommerce Manager"))
        self.assertIsNotNone(begriffe.trifft("Ecommerce", "E-Commerce Manager"))
    def test_unpassendes_wort_ist_kein_treffer(self):
        # Endet der Text vor dem nächsten Varianten-Wort, ist das kein Treffer
        self.assertIsNone(begriffe.trifft(
            "provision ohne fixum", "Provisionsmodell mit Provision und Fixum"))
        self.assertIsNone(begriffe.trifft("account manager",
                                         "Wir suchen Account Support"))
    def test_kurze_begriffe_bleiben_streng(self):
        # "ai" darf nicht in "Airbus" treffen, "ki" nicht in "Logistik"
        self.assertIsNone(begriffe.trifft("ai", "Airbus sucht"))
        self.assertIsNone(begriffe.trifft("ki", "Logistik Leipzig"))
        self.assertIsNotNone(begriffe.trifft("ki", "KI-Tools im Einsatz"))
    def test_mehrzahl_und_englische_mehrzahl(self):
        self.assertIsNotNone(begriffe.trifft("Customer Advisor",
                                            "mehrere Customer Advisors"))
    def test_leerer_begriff_oder_text(self):
        self.assertIsNone(begriffe.trifft("", "Text"))
        self.assertIsNone(begriffe.trifft("Kundenberater", ""))


class VorschlaegeTest(unittest.TestCase):
    def test_findet_beruf_und_synonym(self):
        vorschlaege = begriffe.vorschlaege("kundenb")
        self.assertIn("Kundenberater", {v["begriff"] for v in vorschlaege})
        self.assertIn("Kundenbetreuer", {v["variante"] for v in vorschlaege})
    def test_eintrag_hat_gruppe_und_quelle(self):
        eintrag = begriffe.vorschlaege("kundenb")[0]
        for feld in ("begriff", "variante", "gruppe", "quelle"):
            self.assertIn(feld, eintrag)
    def test_limit(self):
        self.assertEqual(len(begriffe.vorschlaege("", limit=3)), 3)
        self.assertLessEqual(len(begriffe.vorschlaege("a")), 8)
    def test_kein_treffer(self):
        self.assertEqual(begriffe.vorschlaege("xyzgibtesnicht"), [])


class EigeneSynonymeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pfad = Path(self.tmp.name) / "begriffe_eigen.json"
        p = mock.patch.object(begriffe, "EIGEN_PFAD", self.pfad)
        p.start()
        def zurueck():
            p.stop()
            begriffe.aktualisiere()
        self.addCleanup(zurueck)
        begriffe.aktualisiere()
    def speichere(self, daten):
        self.pfad.write_text(json.dumps(daten), encoding="utf-8")
        begriffe.aktualisiere()
    def test_ergaenzen(self):
        self.assertIsNone(begriffe.trifft("Kundenberater", "Kundenflüsterer"))
        self.speichere({"ergaenzen": [{"begriff": "Kundenberater",
                                       "synonym": "Kundenflüsterer"}]})
        self.assertIsNotNone(begriffe.trifft("Kundenberater",
                                            "Wir suchen einen Kundenflüsterer"))
        self.assertIn("Kundenflüsterer", begriffe.varianten("Kundenberater"))
    def test_ergaenzen_an_synonym_haengt_richtige_gruppe(self):
        self.speichere({"ergaenzen": [{"begriff": "Customer Advisor",
                                       "synonym": "Client Consultant"}]})
        self.assertIsNotNone(begriffe.trifft("Kundenberater", "Client Consultant"))
    def test_abwaehlen(self):
        self.assertIsNotNone(begriffe.trifft("Kundenberater", "Customer Advisor"))
        self.speichere({"abwaehlen": ["Customer Advisor"]})
        self.assertIsNone(begriffe.trifft("Kundenberater", "Customer Advisor"))
    def test_kaputte_datei_jammed_nicht(self):
        self.pfad.write_text("{kaputt", encoding="utf-8")
        with mock.patch("builtins.print"):
            begriffe.aktualisiere()
        self.assertIsNotNone(begriffe.trifft("Kundenberater", "Kundenbetreuer"))


class ScoringTest(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(js, "SCORE_REGELN",
                              json.loads(json.dumps(js.STANDARD_SCORE_REGELN)))
        p.start()
        self.addCleanup(p.stop)
    def score(self, titel, text=""):
        return js.score_job(js.Job(titel=titel, firma="Muster GmbH", ort="",
                                   veroeffentlicht="",
                                   url="https://example.test/x",
                                   quelle="Stepstone", beschreibung=text))
    def test_weibliche_form_gibt_die_gleichen_punkte(self):
        maennlich = self.score("Kundenberater")
        weiblich = self.score("Kundenberaterin")
        self.assertEqual(maennlich.score, weiblich.score)
        self.assertIn("Titel-Match 'kundenberater' (+24)",
                      maennlich.score_gruende)
    def test_gefunde_schreibweise_in_der_begruendung(self):
        gruende = self.score("Kundenbetreuerin").score_gruende
        self.assertIn("Titel-Match 'kundenberater' (+24), gefunden als "
                      "Kundenbetreuerin", gruende)
    def test_bindestrich_titelt(self):
        self.assertEqual(self.score("Account-Manager").score,
                         self.score("Account Manager").score)
    def test_zusammengesetztes_titelt(self):
        self.assertGreater(self.score("Vertriebsinnendienstmitarbeiter").score, 0)
    def test_text_keyword_mit_schreibweise(self):
        j = self.score("Vertrieb", "Wir nutzen Kunden-Management-System und SaaS")
        self.assertIn("Keyword 'saas' (+15)", j.score_gruende)
    def test_ausschluss_mit_bindestrich(self):
        js.SCORE_REGELN["blacklist"] = ["personaldienstleist"]
        self.assertEqual(self.score("Monteur", "Unser Personal-Dienstleister "
                                    "vermittelt").score, -1)
    def test_ausschluss_bleibt_bei_verneinung(self):
        js.SCORE_REGELN["blacklist"] = ["personaldienstleist"]
        self.assertGreaterEqual(self.score(
            "Monteur", "Keine Anfragen von Personal-Dienstleistern").score, 0)
    def test_ausschluss_findet_alle_vorkommen(self):
        # Eine verneinte Stelle darf ein späteres Zusammensetzung verbergen
        self.assertTrue(js.trifft_ausschluss(
            "zeitarbeit",
            "Keine Zeitarbeit. Beschäftigung als Zeitarbeitnehmer."))


class SkillRadarTest(unittest.TestCase):
    def test_schreibweisen_zaehlen(self):
        import skill_radar
        ergebnisse = skill_radar.analysiere([
            ("SDR", "Kalt-Akquise und Hubspot"),
            ("Kundenberaterin", "Bestandskunden Pflege und Beratung"),
        ])
        anzahl = {e["skill"]: e["anzahl"] for e in ergebnisse}
        self.assertEqual(anzahl["Kaltakquise / Outbound"], 1)
        self.assertEqual(anzahl["HubSpot"], 1)
        self.assertEqual(anzahl["Bestandskundenbetreuung"], 1)


if __name__ == "__main__":
    unittest.main()
