"""Abnahme des regelbasierten Scoring-Prüflaufs (T4)."""
import copy
import unittest
from unittest.mock import patch

import job_scout as js
import jobscout_app as app
import praeferenzen as p
import scoring_pruefung as sp


def stelle(titel, text="", firma="Test", **kwargs):
    return js.Job(titel, firma, "Berlin", "", "https://example.test/", "Arbeitsagentur",
                  beschreibung=text, **kwargs)


def legacy(**aenderungen):
    regeln = copy.deepcopy(js.STANDARD_SCORE_REGELN)
    for key in sp.LEGACY_GRUPPEN:
        regeln[key] = {}
    regeln.update(blacklist=[], firmen_blacklist=[], remote_bonus=0, lokal_bonus=0,
                  frische_bonus_max=0)
    regeln.update(aenderungen)
    return regeln


def persoenlich(**gruppen):
    profil = p.standard()
    profil.update(aktiv=True)
    profil["gruppen"].update(gruppen)
    return p.erzeuge_regeln(profil, legacy())


def pruefe(jobs, regeln, urteile=None):
    for job in jobs:
        js.score_job(job, regeln)
    return sp.pruefe(jobs, regeln, js.score_job, urteile)


class ScoringPruefungTest(unittest.TestCase):
    def test_legacy_hinweise_und_synonyme(self):
        regeln = legacy(titel_keywords={"Kundenberater": 30},
                         text_keywords={"ki": 30, "künstliche intelligenz": 30,
                                        "Pipedrive": 10, "Zeitarbeit": 10},
                         blacklist=["Zeitarbeit"])
        jobs = [stelle("Kundenbetreuerin"), stelle("Softwareentwicklung", "KI, künstliche Intelligenz"),
                stelle("Kundenberater", "Zeitarbeit"), stelle("Verwaltung", "keine Zeitarbeit")]
        result = pruefe(jobs, regeln)
        typen = {h["typ"] for h in result["hinweise"]}
        self.assertTrue({"verborgen", "spitzenreiter", "wirkungslos", "doppelt",
                         "widerspruch", "ausschluss", "dominant"}.issubset(typen))
        self.assertEqual(next(h["anzahl"] for h in result["hinweise"] if h["typ"] == "ausschluss"), 1)
        self.assertEqual(jobs[2].score, -1)

    def test_personal_deckel_und_dedup(self):
        regeln = persoenlich(titel={"Kundenberater": 20, "Kundenbetreuer": 20},
                              taetigkeiten={"CRM": 20}, arbeitsmodell={"100 % Remote": 20})
        jobs = [stelle("Kundenbetreuerin", "CRM 100 % Remote")]
        result = pruefe(jobs, regeln)
        self.assertEqual(jobs[0].score, 52)
        self.assertFalse(any(h["typ"] == "doppelt" for h in result["hinweise"]))
        self.assertTrue(any(h["typ"] == "dominant" and "Remote" in h["text"] for h in result["hinweise"]))

    def test_alle_ausgeschlossen_auch_mehrere_regeln(self):
        regeln = legacy(blacklist=["Zeitarbeit", "Outbound"])
        jobs = [stelle("Stelle A", "Zeitarbeit Outbound"), stelle("Stelle B", "Outbound")]
        result = pruefe(jobs, regeln)
        self.assertTrue(any(h["typ"] == "keine_treffer" for h in result["hinweise"]))
        self.assertTrue(any(h["typ"] == "ausschluss" and h["anzahl"] == 2 for h in result["hinweise"]))
        self.assertFalse(any(j.behalten for j in jobs))

    def test_stichprobe_vorschlag_mit_echter_vorschau(self):
        regeln = legacy(titel_keywords={"Kundenberater": 50}, text_keywords={"Outbound": 40}, blacklist=["Zeitarbeit"])
        jobs = [stelle("Kundenberater", "Zeitarbeit"), stelle("Kundenberater", firma="Andere Firma"),
                stelle("Verwaltung", "Outbound")]
        vorher = copy.deepcopy(regeln)
        result = pruefe(jobs, regeln, {j.key: j.titel == "Kundenberater" for j in jobs})
        v = result["vorschlag"]
        self.assertEqual((v["alt"], v["neu"]), ("ausschluss", 0))
        self.assertEqual((v["fehler_vorher"], v["fehler_nachher"]), (1, 0))
        self.assertEqual(v["vergleich"][0]["score"], 50)
        self.assertEqual(jobs[0].score, -1)
        self.assertEqual(regeln, vorher)

    def test_stichprobe_verteilt_und_leerer_bestand(self):
        regeln = legacy(titel_keywords={"Kundenberater": 50}, blacklist=["Zeitarbeit"])
        jobs = [stelle("Kundenberater", firma=str(i)) for i in range(7)]
        jobs += [stelle("Verwaltung", firma=str(i)) for i in range(7)]
        jobs += [stelle("Kundenberater", "Zeitarbeit", firma=str(i + 10)) for i in range(7)]
        result = pruefe(jobs, regeln)
        self.assertEqual(len(result["stichprobe"]), 12)
        self.assertEqual([j["score"] for j in result["stichprobe"]], [50]*4 + [0]*4 + [-1]*4)
        self.assertEqual(pruefe([], regeln)["hinweise"], [])

    def test_api_verwendet_arbeitskopie_und_validiert_urteile(self):
        regeln = persoenlich(titel={"Kundenberater": 20})
        job = stelle("Kundenberater")
        with patch.object(app, "aktuelle_score_regeln", return_value=regeln), patch.object(app, "_bewertbare_jobs", return_value=[(job, {})]):
            self.assertEqual(app.scoring_prueflauf({})["gesamt"], 1)
            with self.assertRaises(ValueError):
                app.scoring_prueflauf({"urteile": {job.key: "ja"}})


if __name__ == "__main__":
    unittest.main()
