"""Tests für den Freigabe-Check (Modi, lokale Einstiege, Werkzeuge, Webquellen)."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import freigabe  # noqa: E402

BASIS = {
    "ki": {"modus": "lokal", "lokal_bereit": True,
           "ollama_installiert": True, "dienst_erreichbar": True,
           "modell_vorhanden": True},
    "werkzeuge": {"chrome": True, "pdftotext": True, "ocr": True,
                  "word": True, "claude": True},
    "web": {"adzuna": True},
    "daten": {"profil": True, "lebenslauf": True, "tracker": True,
              "kurskatalog": True},
}


def _fakten(**aenderungen) -> dict:
    f = copy.deepcopy(BASIS)
    for pfad, wert in aenderungen.items():
        ziel = f
        teile = pfad.split(".")
        for t in teile[:-1]:
            ziel = ziel[t]
        ziel[teile[-1]] = wert
    return f


def _punkt(r: dict, name: str) -> dict:
    return next(p for p in r["punkte"] if p["name"] == name)


class FreigabeTest(unittest.TestCase):
    def test_lokal_bereit_ohne_blocker(self):
        r = freigabe.pruefe_fakten(_fakten())
        self.assertTrue(r["bereit"])
        self.assertEqual(r["zaehler"]["fehlt"], 0)
        self.assertEqual(_punkt(r, "Aktiver Modus")["status"], "ok")
        self.assertEqual(_punkt(r, "Lokales Modell")["status"], "ok")

    def test_lokal_nicht_eingerichtet_blockiert_ki_einstiege(self):
        r = freigabe.pruefe_fakten(_fakten(**{"ki.lokal_bereit": False,
                                            "ki.dienst_erreichbar": False,
                                            "ki.modell_vorhanden": False}))
        self.assertFalse(r["bereit"])
        p = _punkt(r, "Stellenanalyse & Bewerbungsentwürfe")
        self.assertEqual(p["status"], "fehlt")
        self.assertIn("Ollama", p["naechster"])
        self.assertEqual(_punkt(r, "Lokales Modell")["status"], "fehlt")

    def test_claude_ohne_lokales_modell_ist_kein_blocker(self):
        r = freigabe.pruefe_fakten(_fakten(**{
            "ki.modus": "claude", "ki.lokal_bereit": False,
            "ki.dienst_erreichbar": False, "ki.modell_vorhanden": False}))
        self.assertEqual(r["zaehler"]["fehlt"], 0)
        self.assertEqual(_punkt(r, "Lokales Modell")["status"], "hinweis")
        self.assertEqual(_punkt(r, "Interview-Chat im Cockpit")["status"],
                         "hinweis")
        self.assertEqual(
            _punkt(r, "Wechsel zu Claude Code oder Aus")["status"], "ok")

    def test_claude_ohne_cli_blockiert(self):
        r = freigabe.pruefe_fakten(_fakten(**{
            "ki.modus": "claude", "werkzeuge.claude": False}))
        p = _punkt(r, "Stellenanalyse & Bewerbungsentwürfe")
        self.assertEqual(p["status"], "fehlt")
        self.assertIn("Claude", p["naechster"])

    def test_aus_blockiert_keine_ki_einstiege(self):
        r = freigabe.pruefe_fakten(_fakten(**{"ki.modus": "aus"}))
        self.assertEqual(r["zaehler"]["fehlt"], 0)
        self.assertEqual(_punkt(r, "CV formulieren")["status"], "hinweis")
        self.assertIn("aus", _punkt(r, "CV formulieren")["detail"])

    def test_chrome_fehlt_blockiert_mappe(self):
        r = freigabe.pruefe_fakten(_fakten(**{"werkzeuge.chrome": False}))
        self.assertEqual(_punkt(r, "Bewerbungsmappe & PDF")["status"],
                         "fehlt")
        self.assertFalse(r["bereit"])

    def test_werkzeuge_als_hinweis(self):
        r = freigabe.pruefe_fakten(_fakten(**{
            "werkzeuge.pdftotext": False, "werkzeuge.ocr": False}))
        self.assertEqual(_punkt(r, "Poppler / pdftotext")["status"], "hinweis")
        self.assertEqual(_punkt(r, "Texterkennung (OCR)")["status"], "hinweis")

    def test_adzuna_ohne_keys_hinweis(self):
        r = freigabe.pruefe_fakten(_fakten(**{"web.adzuna": False}))
        self.assertEqual(_punkt(r, "Adzuna")["status"], "hinweis")
        self.assertIn(".env", _punkt(r, "Adzuna")["naechster"])
        self.assertEqual(_punkt(r, "Bundesagentur für Arbeit")["status"], "ok")

    def test_fehlerzaehler_und_fazit(self):
        r = freigabe.pruefe_fakten(_fakten(**{
            "ki.lokal_bereit": False, "werkzeuge.chrome": False}))
        self.assertGreaterEqual(r["zaehler"]["fehlt"], 2)
        self.assertIn("fehlen", r["fazit"])


if __name__ == "__main__":
    unittest.main()
