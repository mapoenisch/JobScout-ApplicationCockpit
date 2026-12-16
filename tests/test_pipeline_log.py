"""Tests für den append-only Statusverlauf und die Score-Kalibrierung."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pipeline_log  # noqa: E402

TRACKER = ("Firma;Position;Link;Status;Erstellt am;Beworben am;Follow-up am;Ergebnis;Notizen\n"
           "Alpha GmbH;SDR;https://jobs.example/alpha;interview;2026-01-01;2026-01-02;;;\n"
           "Beta AG;AE;https://jobs.example/beta;beworben;2026-01-03;2026-01-04;;;\n")
JOBS = ("Neu;Score;Titel;Firma;Ort;Remote;Veröffentlicht;Gründe;Link;Quelle\n"
        "NEU;82;SDR;Alpha GmbH;Leipzig;nein;;;https://jobs.example/alpha;Arbeitsagentur\n"
        "NEU;41;AE;Beta AG;Dresden;nein;;;https://jobs.example/beta;Adzuna\n")


class PipelineLogTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.tracker = d / "bewerbungen_tracker.csv"
        self.jobs = d / "jobs_ranked.csv"
        self.log = d / "pipeline_status_log.csv"
        self.tracker.write_text(TRACKER, encoding="utf-8-sig")
        self.jobs.write_text(JOBS, encoding="utf-8-sig")
        self.patches = [patch.object(pipeline_log, "TRACKER_PFAD", self.tracker),
                        patch.object(pipeline_log, "JOBS_PFAD", self.jobs),
                        patch.object(pipeline_log, "LOG_PFAD", self.log)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def test_score_fuer_link_und_firma(self):
        self.assertEqual(pipeline_log.score_fuer("Alpha GmbH", "https://jobs.example/alpha"), "82")
        self.assertEqual(pipeline_log.score_fuer("Beta AG"), "41")
        self.assertEqual(pipeline_log.score_fuer("Unbekannt"), "")

    def test_log_uebergang_schreibt_nur_echte_wechsel(self):
        pipeline_log.log_uebergang("Alpha GmbH", "SDR", "beworben", "interview")
        pipeline_log.log_uebergang("Alpha GmbH", "SDR", "interview", "interview")
        zeilen = pipeline_log.lade_log()
        self.assertEqual(len(zeilen), 1)
        self.assertEqual(zeilen[0]["Neu"], "interview")
        self.assertEqual(zeilen[0]["Score"], "82")

    def test_kalibrierung_nach_score_bereich(self):
        k = pipeline_log.kalibrierung()
        bereiche = {b["bereich"]: b for b in k["bereiche"]}
        hoch = bereiche["70–100"]
        self.assertEqual(hoch["bewerbungen"], 1)
        self.assertEqual(hoch["interviews"], 1)
        self.assertEqual(hoch["quote"], 100)
        mittel = bereiche["30–49"]
        self.assertEqual(mittel["bewerbungen"], 1)
        self.assertEqual(mittel["rueckmeldungen"], 0)
        self.assertEqual(mittel["quote"], 0)
        self.assertTrue(self.log.exists())

    def test_kalibrierung_zaehlt_rueckmeldung_aus_dem_log(self):
        pipeline_log.log_uebergang("Beta AG", "AE", "beworben", "absage")
        k = pipeline_log.kalibrierung()
        mittel = next(b for b in k["bereiche"] if b["bereich"] == "30–49")
        self.assertEqual(mittel["rueckmeldungen"], 1)
        self.assertEqual(mittel["quote"], 100)

    def test_verlaufs_score_geht_vor_aktueller_ranking(self):
        pipeline_log.log_uebergang("Alpha GmbH", "SDR", "neu", "beworben", score="77")
        self.assertEqual(pipeline_log._verlaufs_score(
            pipeline_log.lade_log(), "Alpha GmbH", "SDR"), "77")
        # Stelle verschwindet aus dem Ranking – der geloggte Score bleibt
        self.jobs.write_text(
            "Neu;Score;Titel;Firma;Ort;Remote;Veröffentlicht;Gründe;Link;Quelle\n",
            encoding="utf-8-sig")
        self.assertEqual(pipeline_log._verlaufs_score(
            pipeline_log.lade_log(), "Alpha GmbH", "SDR"), "77")
        hoch = next(b for b in pipeline_log.kalibrierung()["bereiche"]
                    if b["bereich"] == "70–100")
        self.assertEqual(hoch["bewerbungen"], 1)

    def test_log_uebergang_nutzt_den_link_score(self):
        self.jobs.write_text(
            "Neu;Score;Titel;Firma;Ort;Remote;Veröffentlicht;Gründe;Link;Quelle\n"
            "NEU;82;Sales Manager;Acme GmbH;Leipzig;nein;;;https://jobs.example/sales;Arbeitsagentur\n"
            "NEU;41;Engineer;Acme GmbH;Leipzig;nein;;;https://jobs.example/engineer;Arbeitsagentur\n",
            encoding="utf-8-sig")
        pipeline_log.log_uebergang("Acme GmbH", "Engineer", "beworben", "interview",
                                   link="https://jobs.example/engineer")
        self.assertEqual(pipeline_log.lade_log()[0]["Score"], "41")

    def test_log_uebergang_ohne_link_nimmt_firmenmaximum(self):
        self.jobs.write_text(
            "Neu;Score;Titel;Firma;Ort;Remote;Veröffentlicht;Gründe;Link;Quelle\n"
            "NEU;82;Sales Manager;Acme GmbH;Leipzig;nein;;;https://jobs.example/sales;Arbeitsagentur\n"
            "NEU;41;Engineer;Acme GmbH;Leipzig;nein;;;https://jobs.example/engineer;Arbeitsagentur\n",
            encoding="utf-8-sig")
        pipeline_log.log_uebergang("Acme GmbH", "Engineer", "beworben", "interview")
        self.assertEqual(pipeline_log.lade_log()[0]["Score"], "82")

    def test_norm_link_behaelt_identitaets_query(self):
        a = pipeline_log._norm_link("https://x/job?id=1&utm_source=newsletter")
        c = pipeline_log._norm_link("https://x/job?utm_campaign=foo&id=1")
        b = pipeline_log._norm_link("https://x/job?id=2")
        self.assertEqual(a, c)
        self.assertNotEqual(a, b)

    def test_score_fuer_unterscheidet_query_parameter(self):
        self.jobs.write_text(
            "Neu;Score;Titel;Firma;Ort;Remote;Veröffentlicht;Gründe;Link;Quelle\n"
            "NEU;82;Sales Manager;Acme;Leipzig;nein;;;https://x/job?id=1;BA\n"
            "NEU;41;Engineer;Acme;Leipzig;nein;;;https://x/job?id=2;BA\n",
            encoding="utf-8-sig")
        self.assertEqual(pipeline_log.score_fuer("Acme", "https://x/job?id=2"), "41")
        self.assertEqual(pipeline_log.score_fuer("Acme", "https://x/job?id=1"), "82")

    def test_verlaufs_score_leiht_nicht_von_anderer_position(self):
        pipeline_log.log_uebergang("Acme GmbH", "Sales Manager", "beworben",
                                   "interview", score="82")
        self.jobs.write_text(
            "Neu;Score;Titel;Firma;Ort;Remote;Veröffentlicht;Gründe;Link;Quelle\n"
            "NEU;41;Engineer;Acme GmbH;Leipzig;nein;;;https://x/engineer;BA\n",
            encoding="utf-8-sig")
        log = pipeline_log.lade_log()
        self.assertEqual(pipeline_log._verlaufs_score(
            log, "Acme GmbH", "Engineer", "https://x/engineer"), "41")
        # exakte Position liest weiterhin den Verlaufs-Score
        self.assertEqual(pipeline_log._verlaufs_score(
            log, "Acme GmbH", "Sales Manager", "https://x/engineer"), "82")

    def test_rueckgaengig_zaehlt_nicht_als_ergebnis(self):
        self.tracker.write_text(
            "Firma;Position;Link;Status;Erstellt am;Beworben am;Follow-up am;Ergebnis;Notizen\n"
            "Alpha GmbH;SDR;https://jobs.example/alpha;beworben;2026-01-01;2026-01-02;;;\n",
            encoding="utf-8-sig")
        pipeline_log.initialisiere_aus_tracker()
        pipeline_log.log_uebergang("Alpha GmbH", "SDR", "beworben", "interview")
        pipeline_log.log_uebergang("Alpha GmbH", "SDR", "interview", "beworben",
                                   quelle="rueckgaengig")
        hoch = next(b for b in pipeline_log.kalibrierung()["bereiche"]
                    if b["bereich"] == "70–100")
        self.assertEqual((hoch["rueckmeldungen"], hoch["interviews"]), (0, 0))

    def test_nachgefasst_nach_interview_loescht_das_interview_nicht(self):
        self.tracker.write_text(
            "Firma;Position;Link;Status;Erstellt am;Beworben am;Follow-up am;Ergebnis;Notizen\n"
            "Alpha GmbH;SDR;https://jobs.example/alpha;follow-up;2026-01-01;2026-01-02;;;\n",
            encoding="utf-8-sig")
        pipeline_log.initialisiere_aus_tracker()
        pipeline_log.log_uebergang("Alpha GmbH", "SDR", "beworben", "interview")
        pipeline_log.log_uebergang("Alpha GmbH", "SDR", "interview", "follow-up")
        hoch = next(b for b in pipeline_log.kalibrierung()["bereiche"]
                    if b["bereich"] == "70–100")
        self.assertEqual((hoch["rueckmeldungen"], hoch["interviews"]), (1, 1))

    def test_echtes_interview_bleibt_auch_nach_absage_gezaehlt(self):
        self.tracker.write_text(
            "Firma;Position;Link;Status;Erstellt am;Beworben am;Follow-up am;Ergebnis;Notizen\n"
            "Alpha GmbH;SDR;https://jobs.example/alpha;beworben;2026-01-01;2026-01-02;;;\n",
            encoding="utf-8-sig")
        pipeline_log.initialisiere_aus_tracker()
        pipeline_log.log_uebergang("Alpha GmbH", "SDR", "beworben", "interview")
        pipeline_log.log_uebergang("Alpha GmbH", "SDR", "interview", "absage")
        hoch = next(b for b in pipeline_log.kalibrierung()["bereiche"]
                    if b["bereich"] == "70–100")
        self.assertEqual((hoch["rueckmeldungen"], hoch["interviews"]), (1, 1))

    def test_bewerbung_ohne_datum_aber_mit_status_zaehlt(self):
        self.tracker.write_text(
            "Firma;Position;Link;Status;Erstellt am;Beworben am;Follow-up am;Ergebnis;Notizen\n"
            "Alpha GmbH;SDR;https://jobs.example/alpha;interview;;;;\n",
            encoding="utf-8-sig")
        hoch = next(b for b in pipeline_log.kalibrierung()["bereiche"]
                    if b["bereich"] == "70–100")
        self.assertEqual((hoch["bewerbungen"], hoch["rueckmeldungen"],
                          hoch["interviews"]), (1, 1, 1))

    def test_vorbereitet_ohne_datum_zaehlt_nicht(self):
        self.tracker.write_text(
            "Firma;Position;Link;Status;Erstellt am;Beworben am;Follow-up am;Ergebnis;Notizen\n"
            "Alpha GmbH;SDR;https://jobs.example/alpha;vorbereitet;;;;\n",
            encoding="utf-8-sig")
        k = pipeline_log.kalibrierung()
        self.assertEqual(sum(b["bewerbungen"] for b in k["bereiche"]), 0)

    def test_norm_link_behaelt_grossschreibung_in_pfad_und_query(self):
        a = pipeline_log._norm_link("https://x/job?jobId=AbC")
        b = pipeline_log._norm_link("https://x/job?jobId=aBc")
        self.assertNotEqual(a, b)
        # Host bleibt case-insensitiv
        self.assertEqual(pipeline_log._norm_link("https://X/job?jobId=AbC"),
                         pipeline_log._norm_link("https://x/job?jobId=AbC"))

    def test_score_fuer_respektiert_case_im_query(self):
        self.jobs.write_text(
            "Neu;Score;Titel;Firma;Ort;Remote;Veröffentlicht;Gründe;Link;Quelle\n"
            "NEU;82;Sales;Acme;Leipzig;nein;;;https://x/job?jobId=AbC;BA\n"
            "NEU;41;Engineer;Acme;Leipzig;nein;;;https://x/job?jobId=aBc;BA\n",
            encoding="utf-8-sig")
        self.assertEqual(pipeline_log.score_fuer("Acme", "https://x/job?jobId=aBc"), "41")
        self.assertEqual(pipeline_log.score_fuer("Acme", "https://x/job?jobId=AbC"), "82")

    def test_verlaufs_score_fallback_ranking(self):
        self.assertEqual(pipeline_log._verlaufs_score([], "Beta AG", "AE"), "41")


if __name__ == "__main__":
    unittest.main()
