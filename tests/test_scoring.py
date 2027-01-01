"""Scoring: Ausschlüsse mit Verneinung, „Lead“ als Fachbegriff, Texte der
Arbeitsagentur und aussortierte Stellen."""
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import job_scout as js  # noqa: E402
import jobscout_app as app  # noqa: E402
import plattform

REGELN = json.loads(json.dumps(js.STANDARD_SCORE_REGELN))


def _job(titel="Customer Success Manager", text="", firma="Muster GmbH",
         quelle="Arbeitsagentur", **felder):
    return js.Job(titel=titel, firma=firma, ort="Berlin", veroeffentlicht="",
                  url=f"https://example.test/{titel}-{firma}", quelle=quelle,
                  beschreibung=text, **felder)


class MitStandardregeln(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(js, "SCORE_REGELN", json.loads(json.dumps(REGELN)))
        p.start()
        self.addCleanup(p.stop)

    def score(self, *args, **kw):
        return js.score_job(_job(*args, **kw))


class AusschlussTest(MitStandardregeln):
    def test_verneinter_begriff_schliesst_nicht_aus(self):
        for text in ("Keine Zeitarbeit, direkt beim Unternehmen",
                     "Festanstellung ohne Zeitarbeit",
                     "Bitte keine Anfragen von Personaldienstleistern",
                     "Kein Einsatz in Zeitarbeit",
                     "Keine Form von Zeitarbeit",
                     "Keine Zeitarbeit oder Arbeitnehmerüberlassung",
                     "Keine Zeitarbeit/Arbeitnehmerüberlassung"):
            with self.subTest(text):
                self.assertGreaterEqual(self.score(text=text).score, 0)

    def test_echter_treffer_schliesst_aus(self):
        for text in ("Einsatz in Zeitarbeit",
                     "Wir sind ein Personaldienstleister",
                     "Keine Vorkenntnisse nötig, Zeitarbeit mit Übernahme",
                     "Kein Problem. Zeitarbeit ist unser Geschäft",
                     "Nicht nur Zeitarbeit, auch Vermittlung",
                     "Ohne Vorkenntnisse arbeiten Sie bei uns in Zeitarbeit",
                     "Keine Erfahrung nötig für Zeitarbeit",
                     "Günstig wohnen durch Zeitarbeit",
                     "Keine Zeitarbeit? Doch, Zeitarbeit!"):
            with self.subTest(text):
                j = self.score(text=text)
                self.assertEqual(j.score, -1)
                self.assertTrue(j.score_gruende[0].startswith("Ausschluss:"))

    def test_teilzeitarbeit_ist_keine_zeitarbeit(self):
        for text in ("Teilzeitarbeit möglich", "Vollzeitarbeit in Leipzig"):
            with self.subTest(text):
                self.assertGreaterEqual(self.score(text=text).score, 0)

    def test_grossgeschriebener_ausschluss_wirkt(self):
        js.SCORE_REGELN["blacklist"] = ["Callcenter"]
        self.assertEqual(self.score(text="Arbeit im Callcenter").score, -1)

    def test_behaltene_stelle_wird_bewertet(self):
        j = self.score(text="Einsatz in Zeitarbeit", behalten=True)
        self.assertGreater(j.score, 0)
        self.assertIn("Ausschluss aufgehoben: 'zeitarbeit'", j.score_gruende)


class LeadTest(MitStandardregeln):
    def abzug(self, titel):
        return any("Titel-Malus 'lead'" in g for g in self.score(titel).score_gruende)

    def test_fachbegriff_ohne_abzug(self):
        for titel in ("Lead Generation Manager", "Lead-Generierung B2B",
                      "Lead Management Specialist", "Lead Qualification Agent",
                      "Lead Qualifizierung", "Lead QualifiLead"):
            with self.subTest(titel):
                self.assertFalse(self.abzug(titel))

    def test_andere_titel_abzuege_bleiben_wirksam(self):
        js.SCORE_REGELN["titel_malus_keywords"] = {
            "lead": -15, "lead management": -25, "manager": -10}
        self.assertIn("Titel-Malus 'lead management' (-25)",
                      self.score("Customer Success Lead Management").score_gruende)
        gruende = self.score("Lead Manager").score_gruende
        self.assertIn("Titel-Malus 'manager' (-10)", gruende)
        self.assertNotIn("Titel-Malus 'lead' (-15)", gruende)

    def test_fuehrungsrolle_mit_abzug(self):
        for titel in ("Team Lead Sales", "Lead Developer", "Lead (m/w/d) Vertrieb",
                      "Team Lead Lead Generation"):
            with self.subTest(titel):
                self.assertTrue(self.abzug(titel))


class ImOrdner(MitStandardregeln):
    """Führt Code in einem leeren Ordner aus, damit keine echten Daten berührt werden."""

    def setUp(self):
        super().setUp()
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.ordner = Path(d.name)
        alt = os.getcwd()
        os.chdir(self.ordner)
        self.addCleanup(os.chdir, alt)
        for name, wert in (("BASIS", self.ordner),
                           ("JOBS_PFAD", self.ordner / "jobs_ranked.csv"),
                           ("AUSSORTIERT_PFAD", self.ordner / "jobs_aussortiert.csv"),
                           ("BEHALTEN_PFAD", self.ordner / "jobs_behalten.json"),
                           ("TRACKER_PFAD", self.ordner / "tracker.csv")):
            p = mock.patch.object(app, name, wert)
            p.start()
            self.addCleanup(p.stop)
        for ziel, name, wert in ((plattform, "arbeits_ordner", lambda: self.ordner),
                                 (js, "DB_PFAD", str(self.ordner / "jobs_gesehen.db")),
                                 (js, "AUSSORTIERT_PFAD", str(self.ordner / "jobs_aussortiert.csv")),
                                 (js, "BEHALTEN_PFAD", str(self.ordner / "jobs_behalten.json")),
                                 (js, "EIGENE_PFAD", str(self.ordner / "eigene_stellen.json")),
                                 (js, "LINKEDIN_TREFFER_PFAD", str(self.ordner / "linkedin_treffer.json")),
                                 (app, "_job_scout", lambda: js),
                                 (app, "_gespeichert", lambda: {"score_regeln": REGELN}),
                                 (js.time, "sleep", lambda s: None),
                                 (js, "macos_benachrichtigung", mock.Mock())):
            p = mock.patch.object(ziel, name, wert)
            p.start()
            self.addCleanup(p.stop)

    def suchlauf(self, jobs, texte=None, top_n=40, remote=()):
        """Ein kompletter Lauf mit vorgegebenen Treffern statt Netzabfragen."""
        texte = texte or {}
        geladen = []

        def lade(job):
            geladen.append(job.titel)
            job.beschreibung = texte.get(job.titel, "")
            job.remote = job.remote or job.titel in remote
            return bool(job.beschreibung)

        profil = {**js.PROFIL, "suchbegriffe": ["Test"], "ort": "Berlin", "ba_details_top_n": top_n,
                  "quellen": {"arbeitnow": True}}
        with mock.patch.object(js, "PROFIL", profil), \
                mock.patch.object(js, "fetch_arbeitnow", lambda: jobs), \
                mock.patch.object(js, "lade_ba_beschreibung", lade), \
                mock.patch("builtins.print"):
            js.main()
        return geladen


class TexteTest(ImOrdner):
    def test_ba_stellen_konkurrieren_nicht_mit_anderen_quellen(self):
        andere = [_job(f"Account Manager {i}", "saas crm b2b hubspot", quelle="Adzuna")
                  for i in range(5)]
        geladen = self.suchlauf([*andere, _job("Kundenberater")],
                                {"Kundenberater": "saas crm"}, top_n=2)
        self.assertEqual(geladen, ["Kundenberater"])
        treffer = next(j for j in app.lade_jobs() if j["titel"] == "Kundenberater")
        self.assertIn("Keyword 'saas' (+15)", treffer["gruende"])
        self.assertFalse(treffer["ohne_text"])

    def test_gespeicherter_text_wird_wiederverwendet(self):
        self.suchlauf([_job("Kundenberater")], {"Kundenberater": "saas"})
        self.assertEqual(self.suchlauf([_job("Kundenberater")]), [])
        self.assertIn("Keyword 'saas' (+15)", app.lade_jobs()[0]["gruende"])

    def test_remote_angabe_aus_den_details_bleibt_erhalten(self):
        self.suchlauf([_job("Kundenberater")], {"Kundenberater": "saas"},
                      remote=("Kundenberater",))
        self.assertEqual(self.suchlauf([_job("Kundenberater")]), [])
        treffer = app.lade_jobs()[0]
        self.assertTrue(treffer["remote"])
        self.assertIn("Remote (+20)", treffer["gruende"])

    def test_neue_anzeige_mit_gleichem_titel_nutzt_keinen_alten_text(self):
        def neu():
            j = _job("Kundenberater")
            j.url = "https://example.test/neue-referenz"
            return [j]
        self.suchlauf([_job("Kundenberater")], {"Kundenberater": "Zeitarbeit " * 9},
                      remote=("Kundenberater",))
        self.assertEqual(app.lade_jobs(), [])
        # Details der neuen Anzeige noch nicht geladen: nichts Altes übernehmen
        self.suchlauf(neu(), top_n=0)
        self.assertTrue(app.lade_jobs()[0]["ohne_text"])
        self.assertFalse(app.lade_jobs()[0]["remote"])
        with mock.patch("builtins.print"):
            app.neu_bewerten()
        self.assertTrue(app.lade_jobs()[0]["ohne_text"])
        self.assertEqual(self.suchlauf(neu(), {"Kundenberater": "saas"}),
                         ["Kundenberater"])
        # Der kürzere neue Text ersetzt den alten dauerhaft
        self.assertEqual(self.suchlauf(neu()), [])
        self.assertIn("Keyword 'saas' (+15)", app.lade_jobs()[0]["gruende"])

    def test_alte_datenbank_ohne_url_laedt_text_neu(self):
        con = sqlite3.connect(js.DB_PFAD)
        con.execute("CREATE TABLE gesehen (key TEXT PRIMARY KEY, erster_lauf TEXT, "
                    "titel TEXT, firma TEXT, beschreibung TEXT)")
        con.execute("INSERT INTO gesehen VALUES (?, '', '', '', 'saas')",
                    (_job("Kundenberater").key,))
        con.commit()
        con.close()
        self.assertEqual(self.suchlauf([_job("Kundenberater")],
                                       {"Kundenberater": "crm"}), ["Kundenberater"])
        self.assertIn("Keyword 'crm' (+8)", app.lade_jobs()[0]["gruende"])

    def test_naechster_lauf_laedt_die_naechsten_stellen(self):
        def jobs():
            return [_job("Account Manager"), _job("Sales Manager")]
        texte = {"Account Manager": "saas", "Sales Manager": "saas"}
        self.assertEqual(self.suchlauf(jobs(), texte, top_n=1), ["Account Manager"])
        self.assertEqual(self.suchlauf(jobs(), texte, top_n=1), ["Sales Manager"])

    def test_stelle_ohne_text_ist_gekennzeichnet(self):
        self.suchlauf([_job("Kundenberater")])
        self.assertTrue(app.lade_jobs()[0]["ohne_text"])

    def test_alte_csv_ohne_textspalte(self):
        app.JOBS_PFAD.write_text("Neu;Score;Titel;Firma\nNEU;10;A;B\n", encoding="utf-8-sig")
        self.assertFalse(app.lade_jobs()[0]["ohne_text"])


class AussortiertTest(ImOrdner):
    def titel(self, jobs):
        return [j["titel"] for j in jobs]

    def test_suchlauf_speichert_aussortierte_mit_grund(self):
        self.suchlauf([_job("Kundenberater"), _job("SDR", "Zeitarbeit")])
        self.assertEqual(self.titel(app.lade_jobs()), ["Kundenberater"])
        raus = app.lade_aussortiert()
        self.assertEqual(self.titel(raus), ["SDR"])
        self.assertEqual(raus[0]["gruende"], ["Ausschluss: 'zeitarbeit'"])

    def test_ausschluss_erst_im_nachgeladenen_text(self):
        self.suchlauf([_job("Kundenberater")], {"Kundenberater": "Zeitarbeit"})
        self.assertEqual(app.lade_jobs(), [])
        self.assertEqual(self.titel(app.lade_aussortiert()), ["Kundenberater"])

    def test_zurueckgenommener_ausschluss_bringt_stelle_zurueck(self):
        self.suchlauf([_job("SDR", "Zeitarbeit saas")])
        with mock.patch.object(app, "_gespeichert",
                               lambda: {"score_regeln": {"blacklist": []}}), \
                mock.patch("builtins.print"):
            app.neu_bewerten()
        self.assertEqual(self.titel(app.lade_jobs()), ["SDR"])
        self.assertIn("Keyword 'saas' (+15)", app.lade_jobs()[0]["gruende"])
        self.assertEqual(app.lade_aussortiert(), [])

    def test_trotzdem_behalten_gilt_auch_fuer_spaetere_laeufe(self):
        def jobs():
            return [_job("SDR", "Zeitarbeit"), _job("BDR", "Zeitarbeit")]
        self.suchlauf(jobs())
        with mock.patch("builtins.print"):
            app.stelle_behalten({"titel": "SDR", "firma": "Muster GmbH"})
        self.assertEqual(self.titel(app.lade_jobs()), ["SDR"])
        self.assertEqual(self.titel(app.lade_aussortiert()), ["BDR"])
        self.suchlauf(jobs())
        self.assertEqual(self.titel(app.lade_jobs()), ["SDR"])

    def test_behalten_nur_fuer_aussortierte(self):
        self.suchlauf([_job("Kundenberater")])
        with self.assertRaises(ValueError):
            app.stelle_behalten({"titel": "Gibt es nicht", "firma": "X"})

    def test_aussortierte_zaehlen_nicht_als_neue_treffer(self):
        self.suchlauf([_job("SDR", "Zeitarbeit")])
        js.macos_benachrichtigung.assert_not_called()
        con = sqlite3.connect(js.DB_PFAD)
        self.addCleanup(con.close)
        self.assertEqual(con.execute("SELECT score FROM gesehen").fetchall(), [(-1,)])


class FrischeTest(unittest.TestCase):
    def test_lokaler_tag_an_der_datumsgrenze(self):
        from datetime import datetime
        jetzt = datetime.fromisoformat("2026-12-24T00:20:00+01:00")
        tag = jetzt.astimezone().date().isoformat()
        self.assertEqual(js.alter_in_tagen(tag, jetzt), 0)
        self.assertEqual(js.alter_in_tagen("2026-12-23T23:20:00Z", jetzt), 0)
        self.assertEqual(js.alter_in_tagen("2026-06-11T00:20:00+02:00",
                                          datetime.fromisoformat("2026-06-10T22:20:00Z")), 0)
        for wert in ("", "unbekannt", "2026-02-31"):
            self.assertIsNone(js.alter_in_tagen(wert, jetzt))

    def test_bonus_begrenzt_und_erklaert(self):
        for alter, erwartet in [(None, 0), (-1, 0), (0, 10), (1, 9), (14, 0), (15, 0)]:
            with self.subTest(alter=alter), mock.patch.object(js, "alter_in_tagen", return_value=alter):
                job = js.score_job(_job(quelle="Eigene"), REGELN)
                self.assertEqual(job.score_beitraege.get(("bonus", "frische_bonus_max"), 0), erwartet)
                self.assertNotIn("-1 Tage", " ".join(job.score_gruende))


if __name__ == "__main__":
    unittest.main()
