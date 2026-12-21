"""Kalenderlogik, Tracker-Integration und sicherer ICS-Export."""
import os
import tempfile
import unittest
from datetime import datetime, date, timedelta
from pathlib import Path
from unittest.mock import patch

import jobscout_app as app
import termine


def row(status="beworben", firma="Müller GmbH", position="Vertrieb", id=0):
    return {**dict.fromkeys(app.TRACKER_FELDER, ""), "id": id, "Firma": firma,
            "Position": position, "Status": status, "Beworben am": "2026-01-01",
            "Follow-up am": "2026-01-12"}


def termin(r, datum="2026-12-21", uhrzeit="10:00", **kwargs):
    return termine.pruefe({"art": "Interview", "datum": datum, "uhrzeit": uhrzeit,
                           "dauer": 60, **kwargs}, r)


class WechselTest(unittest.TestCase):
    def test_einladung_beginn_ende(self):
        r = row()
        t = termin(r)
        self.assertEqual(termine.faellige_wechsel([t], [r], datetime(2026, 12, 20))[0]["phase"], "einladung")
        r["Status"] = "eingeladen"
        self.assertEqual(termine.faellige_wechsel([t], [r], datetime(2026, 12, 20)), [])
        self.assertEqual(termine.faellige_wechsel([t], [r], datetime(2026, 12, 21))[0]["phase"], "beginn")
        r["Status"] = "interview"
        self.assertEqual(termine.faellige_wechsel([t], [r], datetime(2026, 12, 21, 10, 59)), [])
        self.assertEqual(termine.faellige_wechsel([t], [r], datetime(2026, 12, 22))[0]["phase"], "ende")

    def test_abgesagt_und_manuell(self):
        r = row("eingeladen")
        t = termin(r)
        t["zustand"] = "abgesagt"
        self.assertFalse(termine.faellige_wechsel([t], [r], datetime(2026, 12, 22)))
        t["zustand"] = "geplant"
        t["erledigt"] = ["beginn"]
        self.assertFalse(termine.faellige_wechsel([t], [r], datetime(2026, 12, 22)))
        r["Status"] = "angebot"
        self.assertFalse(termine.faellige_wechsel([t], [r], datetime(2026, 12, 22)))

    def test_mehrere_gespraeche_und_positionen(self):
        r, andere = row("interview"), row("beworben", position="Support", id=1)
        alt = termin(r, "2026-12-20")
        neu = termin(r, "2026-12-28")
        zweites = termin(andere, "2026-12-30")
        vv = termine.faellige_wechsel([neu, alt, zweites], [r, andere], datetime(2026, 12, 21))
        self.assertEqual([v["termin_id"] for v in vv], [alt["id"], zweites["id"]])
        alt["zustand"] = "stattgefunden"
        r["Status"] = "entscheidung offen"
        self.assertEqual(termine.faellige_wechsel([neu, alt], [r], datetime(2026, 12, 21))[0]["phase"], "einladung")

    def test_ics_sonderzeichen_und_zeitumstellung(self):
        r = row()
        t = termin(r, "2026-10-25", "14:00", notiz="Müller, Gespräch; Notiz\n" + "ä" * 80)
        text = termine.ics([t]).decode("utf-8")
        self.assertIn("Müller\\, Gespräch\\; Notiz\\n", text)
        self.assertTrue(all(len(line.encode("utf-8")) <= 75 for line in text.split("\r\n")))
        if hasattr(__import__("time"), "tzset"):
            import time
            alt = os.environ.get("TZ")
            try:
                os.environ["TZ"] = "Europe/Berlin"
                time.tzset()
                t = termin(r, "2026-10-25", "14:00")
                self.assertIn("DTSTART:20261025T130000Z", termine.ics([t]).decode())
                self.assertIn("DTEND:20261025T140000Z", termine.ics([t]).decode())
            finally:
                if alt is None:
                    os.environ.pop("TZ", None)
                else:
                    os.environ["TZ"] = alt
                time.tzset()


class KalenderIntegrationTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name)
        for p in (patch.object(app, "TRACKER_PFAD", self.path / "tracker.csv"),
                  patch.object(app.pipeline_log, "log_uebergang"),
                  patch.object(app, "followup_tage", return_value=12)):
            p.start()
            self.addCleanup(p.stop)
        app.speichere_tracker([row()])

    def test_termin_automatisch_und_rueckgaengig(self):
        r = app.lade_tracker()[0]
        d = termin(r, "2099-12-21")
        d.pop("id")
        app.kalender_aktion({**d, "aktion": "speichern"})
        self.assertEqual(app.lade_tracker()[0]["Status"], "eingeladen")
        k = app.kalender_api()
        self.assertEqual(len(k["meldungen"]), 1)
        app.kalender_pruefen()
        self.assertEqual(len(app.kalender_api()["meldungen"]), 1)
        app.kalender_aktion({"aktion": "rueckgaengig", "id": k["meldungen"][0]["id"]})
        app.kalender_pruefen()
        self.assertEqual(app.lade_tracker()[0]["Status"], "beworben")
        self.assertEqual(app.kalender_api()["meldungen"], [])

    def test_termin_gestern_wird_einmal_nachgeholt(self):
        r = row("eingeladen")
        app.speichere_tracker([r])
        t = termin(r, (date.today() - timedelta(days=1)).isoformat())
        termine.speichere(app._kalender_pfad(), {"termine": [t], "regeln": termine.REGELN, "meldungen": []})
        app.kalender_pruefen()
        app.kalender_pruefen()
        self.assertEqual(app.lade_tracker()[0]["Status"], "interview")
        v = app.kalender_api()["vorschlaege"][0]
        self.assertEqual(v["phase"], "ende")
        app.kalender_aktion({"aktion": "bestaetigen", "id": v["termin_id"], "phase": v["phase"]})
        self.assertEqual(app.lade_tracker()[0]["Status"], "entscheidung offen")
        self.assertFalse(app.kalender_api()["vorschlaege"])

    def test_zwei_verstrichene_interviews_werden_nacheinander_nachgeholt(self):
        r = row("interview")
        app.speichere_tracker([r])
        erstes = termin(r, (date.today() - timedelta(days=2)).isoformat())
        zweites = termin(r, (date.today() - timedelta(days=1)).isoformat())
        termine.speichere(app._kalender_pfad(), {"termine": [erstes, zweites],
                           "regeln": termine.REGELN, "meldungen": []})

        for t in (erstes, zweites):
            v = app.kalender_api()["vorschlaege"][0]
            self.assertEqual((v["termin_id"], v["phase"]), (t["id"], "ende"))
            app.kalender_aktion({"aktion": "bestaetigen", "id": t["id"], "phase": "ende"})
            app.kalender_pruefen()
            app.kalender_pruefen()
        self.assertEqual(app.lade_tracker()[0]["Status"], "entscheidung offen")
        self.assertEqual([t["zustand"] for t in app.kalender_api()["termine"]],
                         ["stattgefunden", "stattgefunden"])
        self.assertFalse(app.kalender_api()["vorschlaege"])

    def test_verschieben_beachtet_einladungsregel(self):
        for regel in ("aus", "bestätigen", "automatisch"):
            with self.subTest(regel=regel):
                r = row("interview")
                app.speichere_tracker([r])
                t = termin(r, (date.today() - timedelta(days=1)).isoformat())
                regeln = {**termine.REGELN, "einladung": regel}
                termine.speichere(app._kalender_pfad(), {"termine": [t],
                                   "regeln": regeln, "meldungen": []})
                morgen = (date.today() + timedelta(days=1)).isoformat()
                app.kalender_aktion({**t, "aktion": "speichern", "datum": morgen})
                k = app.kalender_api()
                if regel == "automatisch":
                    self.assertEqual(app.lade_tracker()[0]["Status"], "eingeladen")
                    self.assertEqual(len(k["meldungen"]), 1)
                    self.assertEqual(k["meldungen"][0]["phase"], "einladung")
                else:
                    self.assertEqual(app.lade_tracker()[0]["Status"], "interview")
                    self.assertFalse(k["meldungen"])
                    if regel == "bestätigen":
                        v = k["vorschlaege"][0]
                        self.assertEqual((v["termin_id"], v["phase"]), (t["id"], "einladung"))
                        # Eine reine Notizänderung erhält den ausstehenden Vorschlag.
                        app.kalender_aktion({**k["termine"][0], "aktion": "speichern", "notiz": "Neu"})
                        app.kalender_aktion({"aktion": "bestaetigen", "id": t["id"], "phase": "einladung"})
                        self.assertEqual(app.lade_tracker()[0]["Status"], "eingeladen")
                    else:
                        self.assertFalse(k["vorschlaege"])

    def test_verschieben_und_absagen(self):
        r = row("interview")
        app.speichere_tracker([r])
        t = termin(r, (date.today() - timedelta(days=1)).isoformat())
        termine.speichere(app._kalender_pfad(), {"termine": [t], "regeln": termine.REGELN, "meldungen": []})
        self.assertEqual(app.kalender_api()["vorschlaege"][0]["phase"], "ende")
        morgen = (date.today() + timedelta(days=1)).isoformat()
        app.kalender_aktion({**t, "aktion": "speichern", "datum": morgen})
        self.assertEqual(app.lade_tracker()[0]["Status"], "eingeladen")
        self.assertEqual(app.kalender_api()["termine"][0]["datum"], morgen)
        app.kalender_aktion({"aktion": "absagen", "id": t["id"]})
        self.assertEqual(app.kalender_api()["termine"][0]["zustand"], "abgesagt")
        self.assertFalse(app.kalender_api()["vorschlaege"])

    def test_automatisches_nachfassen_rueckgaengig(self):
        app.kalender_aktion({"aktion": "regeln", "regeln": {"wiedervorlage": "automatisch"}})
        self.assertEqual(app.lade_tracker()[0]["Status"], "follow-up")
        m = app.kalender_api()["meldungen"][0]
        app.kalender_aktion({"aktion": "rueckgaengig", "id": m["id"]})
        app.kalender_pruefen()
        self.assertEqual(app.lade_tracker()[0]["Status"], "beworben")

    def test_umbenennen_loeschen_und_wiedervorlage(self):
        r = app.lade_tracker()[0]
        t = termin(r, "2099-12-21")
        t.pop("id")
        app.kalender_aktion({**t, "aktion": "speichern"})
        app.tracker_aktion({"id": 0, "aktion": "update", "Firma": "Neue Firma"})
        self.assertEqual(app.kalender_api()["termine"][0]["Firma"], "Neue Firma")
        app.tracker_aktion({"id": 0, "aktion": "loeschen"})
        self.assertEqual(app.kalender_api()["termine"], [])

    def test_wiedervorlage_nur_nach_bestaetigung(self):
        app.kalender_pruefen()
        self.assertEqual(app.lade_tracker()[0]["Status"], "beworben")
        v = app.kalender_api()["vorschlaege"][0]
        self.assertEqual(v["phase"], "wiedervorlage")
        app.kalender_aktion({"aktion": "bestaetigen", "id": v["termin_id"], "phase": v["phase"]})
        self.assertEqual(app.lade_tracker()[0]["Status"], "follow-up")


if __name__ == "__main__":
    unittest.main()
