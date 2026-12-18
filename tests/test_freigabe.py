"""Tests für den Freigabe-Check (Modi, lokale Einstiege, Werkzeuge, Webquellen)."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import freigabe  # noqa: E402

BASIS = {
    "os": "macos",
    "ki": {"modus": "lokal", "lokal_bereit": True,
           "ollama_installiert": True, "dienst_erreichbar": True,
           "modell_vorhanden": True},
    "werkzeuge": {"chrome": True, "pdftotext": True, "ocr": True,
                  "word": True, "libreoffice": False, "claude": True},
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
            "ki.modus": "claude",
            "ki.agent": {"id": "claude", "name": "Claude Code", "typ": "cli", "installiert": True},
            "ki.lokal_bereit": False,
            "ki.dienst_erreichbar": False, "ki.modell_vorhanden": False}))
        self.assertEqual(r["zaehler"]["fehlt"], 0)
        self.assertEqual(_punkt(r, "Lokales Modell")["status"], "hinweis")
        self.assertEqual(_punkt(r, "Interview-Chat im Cockpit")["status"], "ok")
        self.assertEqual(
            _punkt(r, "Wechsel zwischen Agenten, Übergabe oder Aus")["status"], "ok")

    def test_claude_ohne_cli_blockiert(self):
        r = freigabe.pruefe_fakten(_fakten(**{
            "ki.modus": "claude",
            "ki.agent": {"id": "claude", "name": "Claude Code", "typ": "cli", "installiert": False},
            "werkzeuge.claude": False}))
        p = _punkt(r, "Stellenanalyse & Bewerbungsentwürfe")
        self.assertEqual(p["status"], "fehlt")
        self.assertIn("Claude", p["naechster"])

    def test_codex_vorhanden_und_fehlend(self):
        ok = freigabe.pruefe_fakten(_fakten(**{
            "ki.modus": "codex",
            "ki.agent": {"id": "codex", "name": "Codex CLI", "typ": "cli", "installiert": True},
        }))
        self.assertTrue(ok["bereit"])
        self.assertEqual(_punkt(ok, "Interview-Chat im Cockpit")["status"], "ok")
        self.assertEqual(_punkt(ok, "Skill-Gap & Kursempfehlungen")["status"], "ok")
        self.assertEqual(_punkt(ok, "Codex CLI")["status"], "ok")

        fehlt = freigabe.pruefe_fakten(_fakten(**{
            "ki.modus": "codex",
            "ki.agent": {"id": "codex", "name": "Codex CLI", "typ": "cli", "installiert": False},
        }))
        self.assertFalse(fehlt["bereit"])
        p = _punkt(fehlt, "Stellenanalyse & Bewerbungsentwürfe")
        self.assertEqual(p["status"], "fehlt")
        self.assertIn("Codex CLI", p["naechster"])

    def test_custom_ohne_befehl_blockiert(self):
        r = freigabe.pruefe_fakten(_fakten(**{
            "ki.modus": "custom",
            "ki.agent": {"id": "custom", "name": "Eigener CLI-Agent", "typ": "cli", "installiert": False},
        }))
        self.assertFalse(r["bereit"])
        p = _punkt(r, "CV formulieren")
        self.assertEqual(p["status"], "fehlt")
        self.assertIn("custom_cmd", p["naechster"])

    def test_handoff_ist_bereit_und_nennt_antigravity(self):
        r = freigabe.pruefe_fakten(_fakten(**{
            "ki.modus": "handoff",
            "ki.agent": {"id": "handoff", "name": "Übergabe (Handoff)", "typ": "handoff", "installiert": True},
        }))
        self.assertTrue(r["bereit"])
        self.assertEqual(r["zaehler"]["fehlt"], 0)
        p_modus = _punkt(r, "Übergabe-Modus")
        self.assertEqual(p_modus["status"], "ok")
        self.assertIn("Prompt-Übergabe bereit (Antigravity / IDE-Agenten)", p_modus["detail"])
        self.assertEqual(_punkt(r, "Interview-Chat im Cockpit")["status"], "hinweis")

    def test_windows_und_linux_install_hinweise(self):
        win = freigabe.pruefe_fakten(_fakten(**{
            "os": "windows",
            "werkzeuge.pdftotext": False,
            "werkzeuge.ocr": False,
            "werkzeuge.word": False,
            "werkzeuge.libreoffice": False,
            "werkzeuge.chrome": False,
        }))
        self.assertIn("winget", _punkt(win, "Poppler / pdftotext")["naechster"])
        self.assertIn("winget", _punkt(win, "Texterkennung (OCR)")["naechster"])
        self.assertIn("winget", _punkt(win, "Word / LibreOffice")["naechster"])
        self.assertNotIn("brew", _punkt(win, "Poppler / pdftotext")["naechster"])
        self.assertNotIn("Xcode", _punkt(win, "Texterkennung (OCR)")["naechster"])

        lin = freigabe.pruefe_fakten(_fakten(**{
            "os": "linux",
            "werkzeuge.pdftotext": False,
            "werkzeuge.ocr": False,
            "werkzeuge.word": False,
            "werkzeuge.libreoffice": False,
        }))
        self.assertIn("apt", _punkt(lin, "Poppler / pdftotext")["naechster"])
        self.assertIn("apt", _punkt(lin, "Texterkennung (OCR)")["naechster"])
        self.assertIn("apt", _punkt(lin, "Word / LibreOffice")["naechster"])
        self.assertNotIn("brew", _punkt(lin, "Poppler / pdftotext")["naechster"])
        self.assertNotIn("Xcode", _punkt(lin, "Texterkennung (OCR)")["naechster"])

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
