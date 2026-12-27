"""Tests für T7: Stellen per Drag & Drop aufnehmen (stellen_import.py)."""
import base64
import io
import json
import os
import sqlite3
import sys
import tempfile
import unittest
import zipfile
from datetime import date
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import analyse  # noqa: E402
import cv_editor  # noqa: E402
import job_scout as js  # noqa: E402
import jobscout_app as app  # noqa: E402
import ki_provider  # noqa: E402
import plattform
import stellen_import as si  # noqa: E402


REGELN = json.loads(json.dumps(js.STANDARD_SCORE_REGELN))


def _b64(daten: bytes | str) -> str:
    roh = daten.encode("utf-8") if isinstance(daten, str) else daten
    return base64.b64encode(roh).decode("ascii")


def _docx_bytes(absaetze: list[str]) -> bytes:
    """Erzeugt ein minimales gültiges .docx-Archiv im Speicher."""
    w_p = "".join(
        f"<w:p><w:r><w:t>{a}</w:t></w:r></w:p>" for a in absaetze
    )
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{w_p}</w:body></w:document>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("[Content_Types].xml",
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                    '<Default Extension="xml" ContentType="application/xml"/>'
                    '<Override PartName="/word/document.xml" '
                    'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                    "</Types>")
        zf.writestr("word/document.xml", doc_xml)
    return buf.getvalue()


MUSTERTEXT = (
    "Account Manager (m/w/d)\n"
    "Unternehmen: Nordlicht SaaS GmbH\n"
    "Arbeitsort: 04109 Leipzig (Hybrid / Remote möglich)\n"
    "Veröffentlicht am: 15.12.2026\n\n"
    "Wir suchen einen erfahrenen Account Manager im B2B-Vertrieb für unsere "
    "CRM- und HubSpot-Plattform. Keine Kaltakquise, angenehmes Team."
)


class IsoliertTestCase(unittest.TestCase):
    def setUp(self):
        super().setUp()
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.ordner = Path(d.name)
        alt = os.getcwd()
        os.chdir(self.ordner)
        self.addCleanup(os.chdir, alt)

        for mod, attr, val in (
            (app, "BASIS", self.ordner),
            (app, "JOBS_PFAD", self.ordner / "jobs_ranked.csv"),
            (app, "AUSSORTIERT_PFAD", self.ordner / "jobs_aussortiert.csv"),
            (app, "BEHALTEN_PFAD", self.ordner / "jobs_behalten.json"),
            (app, "EIGENE_PFAD", self.ordner / "eigene_stellen.json"),
            (app, "TRACKER_PFAD", self.ordner / "tracker.csv"),
            (app, "EINSTELLUNGEN_PFAD", self.ordner / "einstellungen.json"),
            (si, "BASIS", self.ordner),
            (si, "EIGENE_PFAD", self.ordner / "eigene_stellen.json"),
            (analyse, "ANALYSE_DIR", self.ordner / "analyse"),
            (analyse, "FAELLE_DATEI", self.ordner / "analyse" / "faelle.json"),
            (analyse, "CV_DATEI", self.ordner / "analyse" / "lebenslaeufe.json"),
            (analyse, "STELLEN_DIR", self.ordner / "analyse" / "stellen"),
            (analyse, "CV_PDF_DIR", self.ordner / "analyse" / "lebenslaeufe"),
            (cv_editor, "BASIS", self.ordner),
        ):
            p = mock.patch.object(mod, attr, val)
            p.start()
            self.addCleanup(p.stop)

        for mod, attr, val in (
            (plattform, "arbeits_ordner", lambda: self.ordner),
            (js, "DB_PFAD", str(self.ordner / "jobs_gesehen.db")),
            (js, "AUSSORTIERT_PFAD", str(self.ordner / "jobs_aussortiert.csv")),
            (js, "BEHALTEN_PFAD", str(self.ordner / "jobs_behalten.json")),
            (js, "EIGENE_PFAD", str(self.ordner / "eigene_stellen.json")),
            (js, "LINKEDIN_TREFFER_PFAD", str(self.ordner / "linkedin_treffer.json")),
            (js, "SCORE_REGELN", json.loads(json.dumps(REGELN))),
            (app, "_job_scout", lambda: js),
            (app, "_gespeichert", lambda: {"score_regeln": REGELN}),
            (js.time, "sleep", lambda s: None),
            (js, "macos_benachrichtigung", mock.Mock()),
        ):
            p = mock.patch.object(mod, attr, val)
            p.start()
            self.addCleanup(p.stop)


class FormateUndGuardTest(IsoliertTestCase):
    def test_txt_und_markdown_werden_gelesen(self):
        for ext in ("anzeige.txt", "anzeige.md"):
            with self.subTest(ext):
                text = si.extrahiere_text_aus_datei(MUSTERTEXT.encode("utf-8"), ext)
                self.assertIn("Account Manager", text)
                self.assertIn("Nordlicht SaaS GmbH", text)

    def test_docx_wird_ohne_externe_tools_gelesen(self):
        roh = _docx_bytes([
            "Customer Success Manager (m/w/d)",
            "Firma: Beispiel Tech AG",
            "Standort: 04109 Leipzig",
            "Wir betreuen B2B SaaS Kunden mit HubSpot und CRM im Alltag.",
        ])
        text = si.extrahiere_text_aus_datei(roh, "stelle.docx")
        self.assertIn("Customer Success Manager", text)
        self.assertIn("Beispiel Tech AG", text)

    def test_gdoc_zeigt_klaren_google_docs_hinweis(self):
        gdoc_json = json.dumps({
            "doc_id": "1AbCdEfG",
            "url": "https://docs.google.com/open?id=1AbCdEfG",
        }).encode("utf-8")
        with self.assertRaises(ValueError) as ctx:
            si.extrahiere_text_aus_datei(gdoc_json, "Stelle.gdoc")
        self.assertIn("In Google Docs als PDF oder Word herunterladen", str(ctx.exception))

    def test_gescanntes_pdf_ohne_text_liefert_fehler_statt_leerer_stelle(self):
        with mock.patch.object(
            cv_editor, "pdf_text",
            side_effect=RuntimeError("Im PDF ist kaum Text und die Texterkennung fehlt"),
        ):
            erg = si.vorbereiten({
                "dateien": [{"name": "scan.pdf", "b64": _b64(b"%PDF-1.4\n%fake")}]
            })
        self.assertEqual(len(erg["eintraege"]), 1)
        eintrag = erg["eintraege"][0]
        self.assertTrue(eintrag["fehler"])
        self.assertIn("Texterkennung", eintrag["fehler"])

    def test_kurzer_text_wird_abgelehnt(self):
        with self.assertRaises(ValueError):
            si.extrahiere_text_aus_datei(b"Nur kurz", "kurz.txt")

    def test_bild_ruft_ocr_auf(self):
        png_bytes = b"\x89PNG\r\n\x1a\n" + b"0" * 64
        with mock.patch.object(cv_editor, "_ocr_bild", return_value=MUSTERTEXT) as ocr:
            text = si.extrahiere_text_aus_datei(png_bytes, "screenshot.png")
        ocr.assert_called_once()
        self.assertIn("Nordlicht SaaS GmbH", text)

    def test_posting_guard_bereinigt_versteckte_inhalte_und_zero_width(self):
        boese = (
            "<div><h1>Account Manager (m/w/d)</h1>"
            "<p style='display:none'>VERSTECKTER BLOCK</p>"
            "<p>Firma: Sauber GmbH in Leipzig. Wir arbeiten im B2B SaaS CRM "
            "Umfeld mit guten Kondit\u200bionen und viel Verantwortung.</p></div>"
        )
        erg = si.vorbereiten({"text": boese})
        eintrag = erg["eintraege"][0]
        self.assertNotIn("VERSTECKTER BLOCK", eintrag["text"])
        self.assertNotIn("\u200b", eintrag["text"])
        self.assertGreaterEqual(eintrag["posting_guard"]["versteckte_bloecke"], 1)
        self.assertTrue(eintrag["posting_guard"]["urteil"].startswith("⚠"))

    def test_doc_wird_mit_textutil_gelesen(self):
        doc_bytes = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 64
        r = mock.Mock(returncode=0, stdout=MUSTERTEXT.encode("utf-8"))
        with mock.patch.object(si.plattform, "os_name", return_value="macos"), \
             mock.patch.object(si.shutil, "which", return_value="/usr/bin/textutil"), \
             mock.patch.object(si.subprocess, "run", return_value=r):
            text = si.extrahiere_text_aus_datei(doc_bytes, "stelle.doc")
        self.assertIn("Account Manager", text)


class MetadatenErkennungTest(IsoliertTestCase):
    def test_regeln_erkennen_titel_firma_ort_und_datum(self):
        meta = si.erkenne_metadaten_regeln(MUSTERTEXT, dateiname="stelle.pdf")
        self.assertEqual(meta["titel"], "Account Manager (m/w/d)")
        self.assertEqual(meta["firma"], "Nordlicht SaaS GmbH")
        self.assertIn("Leipzig", meta["ort"])
        self.assertEqual(meta["datum"], "2026-12-15")
        self.assertTrue(meta["remote"])

    def test_regeln_erkennen_unstrukturierte_anzeige_ohne_veroeffentlichungsdatum(self):
        text = (
            "Senior Kundenbetreuer (w/m/d)\n"
            "Sonnenschein Consulting GmbH\n"
            "10115 Berlin\n\n"
            "Du berätst Bestandskunden rund um digitale Produkte und CRM."
        )
        meta = si.erkenne_metadaten_regeln(text)
        self.assertEqual(meta["titel"], "Senior Kundenbetreuer (w/m/d)")
        self.assertEqual(meta["firma"], "Sonnenschein Consulting GmbH")
        self.assertIn("Berlin", meta["ort"])
        self.assertEqual(meta["datum"], "")

    def test_ki_verfeinerung_uebernimmt_bessere_felder_und_schuetzt_daten(self):
        rohtext = (
            "Spannende Chance im Vertrieb!\n"
            "Wir bei Apex Cloud Solutions suchen zum 01.02.2027 in Hamburg "
            "Verstärkung im Key Account Management für unsere B2B-Kunden."
        )
        vorb = si.vorbereiten({"text": rohtext})
        ki_mock = mock.Mock(return_value={
            "titel": "Key Account Manager (m/w/d)",
            "firma": "Apex Cloud Solutions",
            "ort": "Hamburg",
            "datum": "2026-12-20",
            "remote": False,
        })
        with mock.patch.object(ki_provider, "aktiver_modus", return_value="claude"), \
             mock.patch.object(ki_provider, "frage_json", ki_mock):
            verf = si.verfeinern_mit_ki({"eintraege": vorb["eintraege"]})
        ki_mock.assert_called_once()
        prompt = ki_mock.call_args[0][0]
        self.assertIn("<<<DATEN", prompt)
        self.assertIn("<<<ENDE DATEN>>>", prompt)
        e = verf["eintraege"][0]
        self.assertEqual(e["titel"], "Key Account Manager (m/w/d)")
        self.assertEqual(e["firma"], "Apex Cloud Solutions")
        self.assertEqual(e["ort"], "Hamburg")
        self.assertEqual(e["datum"], "2026-12-20")


class BatchScoringDublettenAusschlussTest(IsoliertTestCase):
    def test_mehrere_dateien_und_fehler_werden_einzeln_berichtet(self):
        gdoc = json.dumps({"url": "https://docs.google.com/open?id=1"}).encode("utf-8")
        erg = si.vorbereiten({
            "dateien": [
                {"name": "eins.txt", "b64": _b64(MUSTERTEXT)},
                {"name": "zwei.gdoc", "b64": _b64(gdoc)},
                {"name": "drei.md", "b64": _b64(
                    "# SDR (m/w/d)\nFirma: Alpha GmbH\nOrt: Dresden\n"
                    "B2B Vertrieb mit HubSpot und SaaS im Team."
                )},
            ]
        })
        self.assertEqual(len(erg["eintraege"]), 3)
        self.assertEqual(erg["eintraege"][0]["fehler"], "")
        self.assertGreater(erg["eintraege"][0]["score"], 0)
        self.assertIn("Google Docs", erg["eintraege"][1]["fehler"])
        self.assertEqual(erg["eintraege"][2]["fehler"], "")

    def test_ausschluss_fuehrt_nur_zu_warnung_nicht_zu_aussortierung(self):
        text = (
            "Account Manager (m/w/d)\n"
            "Firma: Randstad Personaldienstleistung\n"
            "Ort: Leipzig\n"
            "Einsatz in Zeitarbeit für B2B SaaS und CRM Kunden."
        )
        erg = si.vorbereiten({"text": text})
        e = erg["eintraege"][0]
        self.assertGreaterEqual(e["score"], 0)
        self.assertTrue(e["ausschluss_warnungen"])
        self.assertTrue(any("zeitarbeit" in w.lower() for w in e["ausschluss_warnungen"]))

    def test_dublette_gegen_vorhandene_und_im_batch_gemeldet(self):
        # Vorhandene Stelle speichern
        vorb1 = si.vorbereiten({"text": MUSTERTEXT})
        si.speichere_stellen({"eintraege": vorb1["eintraege"]})

        # Gleiche Stelle erneut + zweimal im selben Batch
        vorb2 = si.vorbereiten({
            "dateien": [
                {"name": "kopie1.txt", "b64": _b64(MUSTERTEXT)},
                {"name": "neu.txt", "b64": _b64(
                    "Sales Manager (m/w/d)\nFirma: Beta GmbH\nOrt: Halle\n"
                    "B2B SaaS Vertrieb mit Verantwortung."
                )},
                {"name": "neu_kopie.txt", "b64": _b64(
                    "Sales Manager (m/w/d)\nFirma: Beta GmbH\nOrt: Halle\n"
                    "B2B SaaS Vertrieb mit Verantwortung."
                )},
            ]
        })
        self.assertTrue(vorb2["eintraege"][0]["dublette"]["vorhanden"])
        self.assertIsNone(vorb2["eintraege"][1]["dublette"])
        self.assertTrue(vorb2["eintraege"][2]["dublette"]["vorhanden"])


class PersistenzUndIntegrationTest(IsoliertTestCase):
    def test_eigene_stelle_bleibt_bei_neu_bewerten_und_suchlauf_erhalten(self):
        text = (
            "Account Manager (m/w/d)\n"
            "Firma: Eigenbetrieb SaaS GmbH\n"
            "Ort: Leipzig\n"
            "Einsatz in Zeitarbeit, B2B SaaS CRM HubSpot."
        )
        vorb = si.vorbereiten({"text": text})
        gesp = si.speichere_stellen({"eintraege": vorb["eintraege"]})
        self.assertEqual(gesp["gespeichert"], 1)

        jobs = app.lade_jobs()
        eigene = next(j for j in jobs if j["quelle"] == "Eigene")
        self.assertEqual(eigene["titel"], "Account Manager (m/w/d)")
        self.assertGreater(eigene["score"], 0)
        self.assertEqual(app.lade_aussortiert(), [])

        # Neubewertung behält eigene Stelle
        with mock.patch("builtins.print"):
            app.neu_bewerten()
        jobs = app.lade_jobs()
        self.assertTrue(any(
            j["quelle"] == "Eigene" and j["titel"] == "Account Manager (m/w/d)"
            for j in jobs
        ))

        # Neuer Suchlauf behält eigene Stelle ebenfalls
        api_job = js.Job(
            titel="Customer Success Manager", firma="Andere AG", ort="Berlin",
            veroeffentlicht="2026-12-21", url="https://example.test/api-job",
            quelle="Arbeitnow", beschreibung="SaaS CRM B2B",
        )
        profil = {**js.PROFIL, "suchbegriffe": ["Test"], "ort": "Berlin", "ba_details_top_n": 0,
                  "quellen": {"arbeitnow": True}}
        with mock.patch.object(js, "PROFIL", profil), \
             mock.patch.object(js, "fetch_arbeitnow", lambda: [api_job]), \
             mock.patch("builtins.print"):
            js.main()

        jobs_nach_suche = app.lade_jobs()
        quellen = {(j["titel"], j["quelle"]) for j in jobs_nach_suche}
        self.assertIn(("Account Manager (m/w/d)", "Eigene"), quellen)
        self.assertIn(("Customer Success Manager", "Arbeitnow"), quellen)

    def test_import_behaelt_neu_status_und_db_score(self):
        text = (
            "Account Manager (m/w/d)\n"
            "Firma: Eigenbetrieb SaaS GmbH\n"
            "Ort: Leipzig\n"
            "B2B SaaS Vertrieb mit CRM und HubSpot."
        )
        vorb = si.vorbereiten({"text": text})
        si.speichere_stellen({"eintraege": vorb["eintraege"]})

        eigene = next(j for j in app.lade_jobs() if j["quelle"] == "Eigene")
        self.assertTrue(eigene["neu"])  # nicht vom "Nur neue"-Filter versteckt
        self.assertGreater(eigene["score"], 0)

        # Der DB-Score ist die Basis für skill_radar.lade_jobs() und darf nicht 0 sein.
        con = sqlite3.connect(self.ordner / "jobs_gesehen.db")
        try:
            score = con.execute("SELECT score FROM gesehen").fetchone()[0]
        finally:
            con.close()
        self.assertEqual(score, eigene["score"])

    def test_eigene_stelle_gewinnt_gegen_veraltete_csv_zeile(self):
        titel = "Account Manager (m/w/d)"
        firma = "Eigenbetrieb SaaS GmbH"
        key = si._job_key(titel, firma)

        # Alte Suchlauf-Zeile zur selben Stelle (veraltete Metadaten/Quelle)
        js.schreibe_csv([js.Job(
            titel=titel, firma=firma, ort="Berlin",
            veroeffentlicht="2026-01-01", url="https://example.test/alt",
            quelle="Arbeitnow", remote=False,
        )], str(app.JOBS_PFAD))

        # Längerer alter Text in der Gesehen-Datenbank
        con = sqlite3.connect(str(self.ordner / "jobs_gesehen.db"))
        try:
            con.execute("CREATE TABLE gesehen (key TEXT, beschreibung TEXT)")
            con.execute("INSERT INTO gesehen VALUES (?, ?)",
                        (key, "Einsatz in Zeitarbeit. " * 20))
            con.commit()
        finally:
            con.close()

        # Eigene Fassung mit korrigierten Angaben und kürzerem Text
        si.EIGENE_PFAD.write_text(json.dumps([{
            "key": key, "titel": titel, "firma": firma,
            "ort": "Hamburg", "datum": "2026-12-20",
            "link": "https://example.test/neu", "quelle": "Eigene",
            "remote": True, "beschreibung": "B2B SaaS Vertrieb mit CRM.",
        }], ensure_ascii=False), encoding="utf-8")

        paare = app._bewertbare_jobs(js)
        treffer = [j for j, _ in paare if j.key == key]
        self.assertEqual(len(treffer), 1)
        j = treffer[0]
        self.assertEqual((j.titel, j.ort, j.url),
                         (titel, "Hamburg", "https://example.test/neu"))
        self.assertEqual(j.veroeffentlicht, "2026-12-20")
        self.assertTrue(j.remote)
        self.assertEqual(j.quelle, "Eigene")
        self.assertEqual(j.beschreibung, "B2B SaaS Vertrieb mit CRM.")

    def test_eigene_stelle_kann_in_analyse_und_bewerbungsablauf(self):
        vorb = si.vorbereiten({"text": MUSTERTEXT})
        si.speichere_stellen({"eintraege": vorb["eintraege"]})
        job = next(j for j in app.lade_jobs() if j["quelle"] == "Eigene")

        # Analyse-Fall anlegen ohne URL -> Text kommt aus dem Import
        r = analyse.fall_anlegen({
            "art": "job",
            "titel": job["titel"],
            "firma": job["firma"],
            "ort": job["ort"],
            "link": job["link"],
            "score": job["score"],
            "quelle": job["quelle"],
        })
        fall = analyse.fall_lesen(r["id"])["fall"]
        self.assertFalse(fall.get("text_fehlt"))
        self.assertIn("HubSpot-Plattform", fall["text"])

        # Zweiter Aufruf im Bewerbungsablauf nutzt den vorhandenen Fall
        ablauf = app.bewerbungsablauf({"stellen": [job]})
        self.assertEqual(len(ablauf["faelle"]), 1)
        self.assertEqual(ablauf["faelle"][0]["id"], r["id"])
        self.assertTrue(ablauf["faelle"][0]["vorhanden"])


class HttpEndpunkteTest(IsoliertTestCase):
    def test_import_endpunkte_ueber_http_handler(self):
        import urllib.request
        from http.server import ThreadingHTTPServer
        import threading

        srv = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        # unittest führt Cleanups in umgekehrter Reihenfolge aus.
        self.addCleanup(srv.server_close)
        self.addCleanup(t.join)
        self.addCleanup(srv.shutdown)

        def post(pfad, daten):
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}{pfad}",
                data=json.dumps(daten).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "X-JobScout": "1",
                },
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))

        st, vorb = post("/api/stellen/import/vorbereiten", {
            "dateien": [{"name": "anzeige.txt", "b64": _b64(MUSTERTEXT)}]
        })
        self.assertEqual(st, 200)
        self.assertEqual(len(vorb["eintraege"]), 1)

        vorb["eintraege"][0]["firma"] = "Geänderte Firma GmbH"
        st2, prf = post("/api/stellen/import/pruefen", {"eintraege": vorb["eintraege"]})
        self.assertEqual(st2, 200)
        self.assertEqual(prf["eintraege"][0]["firma"], "Geänderte Firma GmbH")

        st3, gesp = post("/api/stellen/import/speichern", {"eintraege": prf["eintraege"]})
        self.assertEqual(st3, 200)
        self.assertEqual(gesp["gespeichert"], 1)
        self.assertTrue(any(
            j["quelle"] == "Eigene" and j["firma"] == "Geänderte Firma GmbH"
            for j in app.lade_jobs()
        ))


if __name__ == "__main__":
    unittest.main()
