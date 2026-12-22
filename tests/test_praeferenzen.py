"""Abnahme und Regressionen für die persönliche Scoring-Engine (T3)."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import job_scout as js
import jobscout_app as app
import praeferenzen as p
import stellen_import


def job(titel="Pflegefachkraft", text="", **felder):
    daten = dict(titel=titel, firma="Test GmbH", ort="Berlin", veroeffentlicht="",
                 url="https://example.test/" + titel, quelle="Arbeitsagentur",
                 beschreibung=text)
    daten.update(felder)
    return js.Job(**daten)


def profil(**gruppen):
    daten = p.standard()
    daten["aktiv"] = True
    daten["gruppen"].update(gruppen)
    return daten


def bewerte(stelle, daten):
    regeln = p.erzeuge_regeln(daten, js.STANDARD_SCORE_REGELN)
    with patch.object(js, "SCORE_REGELN", regeln):
        return js.score_job(stelle)


class ScoringTest(unittest.TestCase):
    def test_drei_berufsprofile_mit_gleichem_stellensatz(self):
        stellen = [
            ("Kundenbetreuerin", "Kundenbetreuung, CRM, Vollzeit, unbefristet"),
            ("Pflegefachkraft", "Patientenversorgung, Pflegedokumentation, Vollzeit, unbefristet"),
            ("Softwareentwickler", "Python, APIs, Vollzeit, unbefristet"),
        ]
        for rolle, aktivitaeten, top in (
            ("Kundenberater", ["Kundenbetreuung", "CRM"], 0),
            ("Pflegefachkraft", ["Patientenversorgung", "Pflegedokumentation"], 1),
            ("Softwareentwickler", ["Python", "APIs"], 2),
        ):
            with self.subTest(rolle=rolle):
                daten = profil(titel={rolle: 20}, taetigkeiten=dict.fromkeys(aktivitaeten, 20),
                               arbeitszeit={"Vollzeit": 10}, vertrag={"Unbefristet": 10})
                scores = [bewerte(job(t, b), daten).score for t, b in stellen]
                self.assertEqual(scores.index(max(scores)), top)
                self.assertGreaterEqual(scores[top], 50)

    def test_legacy_identisch_bis_aktivierung(self):
        stelle = job("Account Manager", "CRM, kein Cold Calling, Homeoffice")
        with patch.object(js, "SCORE_REGELN", js.STANDARD_SCORE_REGELN):
            vorher = js.score_job(stelle)
        kunden = profil(titel={"Pflegefachkraft": 20})
        kunden["aktiv"] = False
        nachher = bewerte(job("Account Manager", "CRM, kein Cold Calling, Homeoffice"), kunden)
        self.assertEqual((vorher.score, vorher.score_gruende), (nachher.score, nachher.score_gruende))

    def test_gruppendeckel_synonyme_und_handwert(self):
        daten = profil(titel={"Kundenberater": 20, "Kundenbetreuer": 20},
                       taetigkeiten={"CRM": 20, "Python": 20, "API": 20})
        stelle = bewerte(job("Kundenbetreuerin", "CRM Python API"), daten)
        self.assertEqual(stelle.score, 45)  # Synonyme 20, Tätigkeiten gedeckelt auf 25
        daten["gruppen"]["titel"]["Kundenbetreuer"] = 0
        daten["handwerte"] = {"titel": {"Kundenberater": 7}}
        self.assertEqual(bewerte(job("Kundenbetreuerin", "CRM Python API"), daten).score, 32)
        daten["gruppen"]["titel"]["Kundenberater"] = 10
        self.assertEqual(bewerte(job("Kundenbetreuerin", "CRM Python API"), daten).score, 32)

    def test_unbekannt_und_verneint_bleiben_neutral(self):
        daten = profil(arbeitsmodell={"100 % Remote": "ausschluss"},
                       vertrag={"Zeitarbeit": "ausschluss"}, arbeitszeit={"Schicht": "ausschluss"})
        daten["gehalt"].update(untergrenze=50000, untergrenze_wert="ausschluss")
        stelle = bewerte(job(text="Keine Zeitarbeit, kein Schichtdienst", remote=True), daten)
        self.assertEqual(stelle.score, 0)
        self.assertIn("Gehalt", stelle.score_gruende[-1])
        self.assertEqual(bewerte(job(text="100 % Remote"), daten).score, -1)
        self.assertEqual(bewerte(job(text="Zeitarbeit"), daten).score, -1)

    def test_gehalt_unterscheidet_geschaetzt_und_untergrenze(self):
        daten = profil(titel={"Pflegefachkraft": 20})
        daten["gehalt"].update(wunsch=70000, untergrenze=50000, spielraum=10,
                               untergrenze_wert="ausschluss")
        self.assertEqual(bewerte(job(gehalt_max=40000), daten).score, -1)
        self.assertEqual(bewerte(job(gehalt_max=40000, gehalt_geschaetzt=True), daten).score, 10)
        self.assertEqual(bewerte(job(gehalt_max=47000), daten).score, 20)
        self.assertEqual(bewerte(job(text="60.000 - 75.000 EUR brutto pro Jahr"), daten).score, 30)
        self.assertEqual(bewerte(job(text="3.000 Euro pro Monat"), daten).score, 20)
        self.assertEqual(bewerte(job(text="ab 40.000 EUR pro Jahr"), daten).score, 20)
        self.assertEqual(bewerte(job(text="geschätzt 40.000 EUR pro Jahr"), daten).score, 10)
        self.assertEqual(bewerte(job(gehalt_min=40000), daten).score, 20)

    def test_jahresgehalt_mit_punkt_abkuerzung(self):
        daten = profil()
        daten["gehalt"].update(untergrenze=50000, untergrenze_wert="ausschluss")
        for text in ("40.000 EUR p.a.", "40.000 EUR p.a. brutto", "40.000 EUR p.a., Vollzeit"):
            with self.subTest(text=text):
                stelle = bewerte(job(text=text), daten)
                self.assertEqual(stelle.gehalt_max, 40000)
                self.assertEqual(stelle.score, -1)

    def test_quereinstieg_und_quereinsteiger_erkannt(self):
        daten = profil(erfahrung={"Quereinstieg": 10})
        for text in ("Quereinstieg möglich", "Quereinsteiger willkommen", "Quereinsteigerinnen willkommen"):
            with self.subTest(text=text):
                stelle = bewerte(job(text=text), daten)
                self.assertEqual(stelle.erfahrung, "Quereinstieg")
                self.assertEqual(stelle.score, 10)
        self.assertEqual(bewerte(job(text="Kein Quereinstieg möglich"), daten).score, 0)

    def test_vertragsdauer_und_beschaeftigungsart_ergaenzen_sich(self):
        daten = profil(vertrag={"Zeitarbeit": "ausschluss", "Unbefristet": 10})
        for vertrag in ("Unbefristet", "Befristet"):
            for text in ("Wir bieten Zeitarbeit", "Einsatz in Arbeitnehmerüberlassung", "Wir bieten Leiharbeit"):
                with self.subTest(vertrag=vertrag, text=text):
                    stelle = bewerte(job(vertrag=vertrag, text=text), daten)
                    self.assertEqual(stelle.vertrag, f"{vertrag}, Zeitarbeit")
                    self.assertEqual(stelle.score, -1)
        negiert = bewerte(job(vertrag="Unbefristet", text="Keine Zeitarbeit oder Arbeitnehmerüberlassung"), daten)
        self.assertEqual(negiert.vertrag, "Unbefristet")
        self.assertEqual(negiert.score, 10)
        umgekehrt = bewerte(job(vertrag="Zeitarbeit", text="Unbefristeter Arbeitsvertrag"), daten)
        self.assertEqual(umgekehrt.vertrag, "Zeitarbeit, Unbefristet")
        self.assertEqual(umgekehrt.score, -1)

    def test_strukturierte_vertragsdauer_hat_vorrang(self):
        daten = profil(vertrag={"Befristet": "ausschluss", "Unbefristet": 10})
        stelle = bewerte(job(vertrag="Unbefristet", text="Befristeter vorheriger Vertrag"), daten)
        self.assertEqual(stelle.vertrag, "Unbefristet")
        self.assertEqual(stelle.score, 10)

    def test_ort_umkreis_und_remote(self):
        daten = profil(ort={"Berlin": 10})
        daten["umkreis_km"] = 25
        nahe = job(ort="Potsdam", suchort="Berlin", entfernung_km=20)
        fern = job(ort="Potsdam", suchort="Berlin", entfernung_km=40)
        self.assertEqual(bewerte(nahe, daten).score, 8)
        self.assertEqual(bewerte(fern, daten).score, 0)
        self.assertEqual(bewerte(job(arbeitsmodell="100 % Remote"), daten).score, 0)
        daten["remote_ort_egal"] = False
        self.assertEqual(bewerte(job(arbeitsmodell="100 % Remote"), daten).score, 8)

    def test_stunden_und_buerotage(self):
        daten = profil(arbeitsmodell={"Hybrid": 10}, arbeitszeit={"Teilzeit": 10})
        daten.update(max_buerotage=2, stunden_min=25, stunden_max=35)
        self.assertEqual(bewerte(job(text="Hybrid mit 3 Bürotagen; Teilzeit, 40 Wochenstunden"), daten).score, 0)
        self.assertEqual(bewerte(job(text="Hybrid mit 2 Bürotagen; Teilzeit, 30 Wochenstunden"), daten).score, 20)

    def test_ausschluesse_eigene_und_behalten(self):
        daten = profil(titel={"Pflegefachkraft": 20})
        daten["firmen"] = ["Test GmbH"]
        self.assertEqual(bewerte(job(), daten).score, -1)
        eigene = bewerte(job(quelle="Eigene"), daten)
        self.assertEqual(eigene.score, 20)
        self.assertTrue(eigene.score_gruende[0].startswith("Warnung:"))
        behalten = bewerte(job(behalten=True), daten)
        self.assertEqual(behalten.score, 20)
        self.assertTrue(behalten.score_gruende[0].startswith("Ausschluss aufgehoben:"))

    def test_himalayas_uebernimmt_strukturierte_merkmale(self):
        daten = {"jobs": [{"title": "Entwickler", "currency": "EUR", "salaryPeriod": "yearly",
                            "minSalary": 60000, "maxSalary": 85000, "employmentType": "Full-time"}]}
        with patch.object(js.requests, "get") as get:
            get.return_value.json.return_value = daten
            stellen = js.fetch_himalayas("Entwickler")
        self.assertEqual(stellen[0].gehalt_max, 85000)
        self.assertEqual(stellen[0].arbeitsmodell, "100 % Remote")
        self.assertEqual(stellen[0].arbeitszeit, "Vollzeit")

    def test_quellenmerkmale_und_waehrung(self):
        self.assertEqual(p.jobtypen(["Unbefristeter Arbeitsvertrag", "Vollzeit"])["vertrag"], "Unbefristet")
        self.assertTrue(p.adzuna_merkmale({"salary_max": 30000})["gehalt_geschaetzt"])
        self.assertIsNone(p.himalayas_merkmale({"currency": "USD", "salaryPeriod": "yearly", "maxSalary": 90000})["gehalt_max"])
        self.assertIsNone(p.himalayas_merkmale({"currency": "EUR", "salaryPeriod": "hourly", "maxSalary": 70})["gehalt_max"])
        self.assertEqual(p.himalayas_merkmale({"currency": "EUR", "salaryPeriod": "yearly", "maxSalary": 90000})["gehalt_max"], 90000)


class IntegrationTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.ordner = Path(temp.name)
        for name, wert in (("BASIS", self.ordner),
                          ("JOBS_PFAD", self.ordner / "jobs_ranked.csv"),
                          ("AUSSORTIERT_PFAD", self.ordner / "jobs_aussortiert.csv"),
                          ("EINSTELLUNGEN_PFAD", self.ordner / "einstellungen.json"),
                          ("EIGENE_PFAD", self.ordner / "eigene_stellen.json"),
                          ("BEHALTEN_PFAD", self.ordner / "jobs_behalten.json")):
            abb = patch.object(app, name, wert)
            abb.start()
            self.addCleanup(abb.stop)
        tracker = patch.object(app, "lade_tracker", return_value=[])
        tracker.start()
        self.addCleanup(tracker.stop)

    def test_vorschau_uebernahme_import_und_csv(self):
        stelle = job("Pflegefachkraft", gehalt_max=32000, arbeitsmodell="Hybrid")
        js.schreibe_csv([stelle], str(app.JOBS_PFAD))
        daten = profil(titel={"Pflegefachkraft": 20}, arbeitsmodell={"Hybrid": 10})
        v = app.vorschau({"score_regeln": js.STANDARD_SCORE_REGELN, "praeferenzen": daten})
        self.assertEqual(v["top"][0]["score"], 30)
        self.assertFalse((self.ordner / "praeferenzen.json").exists())
        p.speichere_praeferenzen(daten, self.ordner / "praeferenzen.json")
        self.assertTrue(app.aktuelle_score_regeln()["praeferenzen"]["aktiv"])
        app.neu_bewerten()
        gespeichert = app.lade_jobs()[0]
        self.assertEqual(gespeichert["score"], 30)
        self.assertEqual(gespeichert["merkmale"]["gehalt_max"], 32000)
        js_modul, regeln = stellen_import._aktuelle_regeln()
        score, _, _ = stellen_import._bewerte_vorschau({"titel": "Pflegefachkraft", "text": "Hybrid"}, js_modul, regeln)
        self.assertEqual(score, 30)

    def test_remote_beim_speichern_abgeschaltet_und_weitere_quellen_bleiben(self):
        daten = profil(arbeitsmodell={"100 % Remote": "ausschluss"})
        app.speichere_einstellungen({"profil": {"remote_suche": True}, "praeferenzen": daten})
        gespeichert = app.einstellungen_api()["profil"]
        self.assertFalse(gespeichert["remote_suche"])
        self.assertTrue(gespeichert["quellen"]["himalayas"])
        self.assertTrue(gespeichert["quellen"]["arbeitsagentur"])
        app.speichere_einstellungen({"profil": {"remote_suche": True}})
        self.assertFalse(app.einstellungen_api()["profil"]["remote_suche"])

    def test_speichern_validiert_ohne_datei_zu_ueberschreiben(self):
        pfad = self.ordner / "praeferenzen.json"
        daten = profil(titel={"Entwickler": 20})
        p.speichere_praeferenzen(daten, pfad)
        original = pfad.read_bytes()
        daten["gruppen"]["titel"]["Entwickler"] = 100
        with self.assertRaises(ValueError):
            p.speichere_praeferenzen(daten, pfad)
        self.assertEqual(pfad.read_bytes(), original)
        self.assertTrue(p.lade_praeferenzen(pfad)["aktiv"])


class SuchprofilAbgleichTest(unittest.TestCase):
    def test_synonyme_und_handwerte_melden_konflikte(self):
        daten = profil(titel={"Kundenberater": -10, "Account Manager": 20},
                       taetigkeiten={"Outbound": "ausschluss"})
        daten["handwerte"] = {"titel": {"Account Manager": -7}}
        regeln = p.erzeuge_regeln(daten, js.STANDARD_SCORE_REGELN)
        suchprofil = {"suchbegriffe": ["Kundenbetreuerin", "Account-Manager", "Outbound Sales", "Keine Outbound Sales"]}
        konflikt = p.finde_konflikte(suchprofil, regeln)
        self.assertEqual([(k["begriff"], k["wert"]) for k in konflikt],
                         [("Kundenberater", -10), ("Account Manager", -7), ("Outbound", "ausschluss")])
        self.assertEqual(konflikt[0]["pfad"], ["praeferenzen", "gruppen", "titel"])
        self.assertEqual(daten["gruppen"]["titel"]["Account Manager"], 20)

    def test_vorschlaege_ort_umkreis_und_deduplizierung(self):
        daten = profil(titel={"Kundenberater": 20, "Kundenbetreuer": 10,
                              "Inside Sales": 20, "Outbound": -10},
                       ort={"Leipzig": 20, "Berlin": -10, "Halle": 10})
        daten["umkreis_km"] = 75
        regeln = p.erzeuge_regeln(daten, js.STANDARD_SCORE_REGELN)
        v = p.suchprofil_vorschlaege({"suchbegriffe": ["Kundenbetreuerin", "Kundenberater"]}, regeln)
        self.assertEqual(v["suchbegriffe"], ["Inside Sales"])
        self.assertEqual(v["orte"], ["Leipzig", "Halle"])
        self.assertEqual(v["umkreis_km"], 75)
        self.assertEqual(v["zusammengefasst"], ["Kundenbetreuerin"])
        self.assertEqual(p.suchbegriffe_zusammenfassen(["SDR", "Sales Development Representative", "Account-Manager", "Account Manager"]),
                         ["SDR", "Account-Manager"])

    def test_legacy_und_inaktive_praeferenzen(self):
        daten = profil(titel={"Kundenberater": "ausschluss"})
        daten["aktiv"] = False
        regeln = p.erzeuge_regeln(daten, js.STANDARD_SCORE_REGELN)
        konflikt = p.finde_konflikte({"suchbegriffe": ["Zeitarbeit", "Lead Generation Manager", "Kundenberater"]}, regeln)
        self.assertTrue(any(k["begriff"] == "zeitarbeit" for k in konflikt))
        self.assertFalse(any(k["suchbegriff"] in ("Lead Generation Manager", "Kundenberater") for k in konflikt))

    def test_lange_lead_qualifizierungsbegriffe_und_echte_fuehrungsrolle(self):
        regeln = p.erzeuge_regeln(p.standard(), js.STANDARD_SCORE_REGELN)
        lang = "leadqualifi" * 10_000
        konflikte = p.finde_konflikte({"suchbegriffe": [lang, "Lead QualifiLead", "Team Lead Lead Qualifizierung"]}, regeln)
        self.assertEqual([k["suchbegriff"] for k in konflikte if k["begriff"] == "lead"],
                         ["Team Lead Lead Qualifizierung"])

    def test_remote_regel_hart_und_negativ(self):
        for wert, erwartet in [("ausschluss", True), (-10, False), (20, False)]:
            with self.subTest(wert=wert):
                daten = profil(arbeitsmodell={"100 % Remote": wert, "Hybrid": "ausschluss"})
                regeln = p.erzeuge_regeln(daten, js.STANDARD_SCORE_REGELN)
                self.assertEqual(bool(p.remote_ausschluesse(regeln)), erwartet)
        daten = profil(arbeitsmodell={"Hybrid": "ausschluss"})
        daten["no_gos"] = ["Homeoffice"]
        self.assertTrue(p.remote_ausschluesse(p.erzeuge_regeln(daten, js.STANDARD_SCORE_REGELN)))

    def test_api_prueft_auch_aktuelle_eingabe(self):
        daten = profil(titel={"Kundenberater": "ausschluss"})
        r = app.suchprofil_abgleich({"profil": {"suchbegriffe": ["Pflegefachkraft"]},
                                     "praeferenzen": daten, "eingabe": "Kundenbetreuerin"})
        self.assertEqual(r["konflikte"], [])
        self.assertEqual(r["eingabe_konflikte"][0]["begriff"], "Kundenberater")

    def test_suche_unterdrueckt_remote_und_doppelte_abfragen(self):
        daten = profil(arbeitsmodell={"100 % Remote": "ausschluss"})
        regeln = p.erzeuge_regeln(daten, js.STANDARD_SCORE_REGELN)
        suchprofil = {**js.STANDARD_PROFIL, "suchbegriffe": ["SDR", "Sales Development Representative"],
                      "quellen": {"arbeitsagentur": True, "adzuna": True, "himalayas": True}}
        with patch.object(js, "PROFIL", suchprofil), patch.object(js, "SCORE_REGELN", regeln), \
                patch.object(js, "fetch_arbeitsagentur", return_value=[]) as ba, \
                patch.object(js, "fetch_adzuna", return_value=[]) as ad, \
                patch.object(js, "fetch_himalayas", return_value=[]) as hi, \
                patch.object(js, "lade_eigene", return_value=[]), patch.object(js, "lade_linkedin_datei", return_value=[]), \
                patch.object(js, "ergaenze_gespeicherte_texte"), patch.object(js, "lade_behalten", return_value=set()), \
                patch.object(js, "markiere_neue_jobs"), patch.object(js, "schreibe_csv"), patch.object(js, "schreibe_html"), \
                patch("builtins.print"):
            js.main()
        ba.assert_called_once_with("SDR", suchprofil["ort"], suchprofil["umkreis_km"])
        ad.assert_called_once_with("SDR", suchprofil["ort"], suchprofil["umkreis_km"])
        hi.assert_not_called()
        self.assertTrue(suchprofil["remote_suche"])



if __name__ == "__main__":
    unittest.main()
