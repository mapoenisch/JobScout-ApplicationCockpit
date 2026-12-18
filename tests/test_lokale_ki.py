"""Lokale KI: Modus, Modelldownload erst auf Wunsch, Zertifikat ohne Claude."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cv_editor  # noqa: E402
import lokale_ki  # noqa: E402


class KiModusTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pfad = Path(self.tmp.name) / "einstellungen.json"
        self.patcher = mock.patch.object(lokale_ki, "EINSTELLUNGEN_PFAD", self.pfad)
        self.patcher.start()

    def tearDown(self):
        self.patcher.stop()
        self.tmp.cleanup()

    def test_ohne_einstellungen_claude(self):
        self.assertEqual(lokale_ki.ki_modus(), "claude")

    def test_liest_lokal(self):
        self.pfad.write_text(json.dumps({"ki": {"modus": "lokal"}}), encoding="utf-8")
        self.assertEqual(lokale_ki.ki_modus(), "lokal")

    def test_unbekannter_modus_faellt_auf_claude(self):
        self.pfad.write_text(json.dumps({"ki": {"modus": "irgendwas"}}), encoding="utf-8")
        self.assertEqual(lokale_ki.ki_modus(), "claude")

    def test_kaputte_datei_faellt_auf_claude(self):
        self.pfad.write_text("{kaputt", encoding="utf-8")
        self.assertEqual(lokale_ki.ki_modus(), "claude")


class ModellWahlTest(unittest.TestCase):
    def test_zieht_exaktes_modell_vor(self):
        self.assertEqual(lokale_ki.passendes_modell(
            ["qwen3.5:4b-q8_0", lokale_ki.MODELL]), lokale_ki.MODELL)

    def test_nutzt_andere_4b_variante(self):
        self.assertEqual(lokale_ki.passendes_modell(["qwen3.5:4b-q8_0", "llama3"]),
                         "qwen3.5:4b-q8_0")

    def test_ignoriert_andere_modelle(self):
        self.assertIsNone(lokale_ki.passendes_modell(["llama3", "qwen2.5:7b"]))


class KeinAutomatischerDownloadTest(unittest.TestCase):
    def setUp(self):
        lokale_ki._download.update(laeuft=False, status="", prozent=0.0,
                                   fehler="", fertig=False)

    def tearDown(self):
        self.setUp()

    def test_status_startet_nichts(self):
        with mock.patch.object(lokale_ki, "ist_installiert", return_value=False), \
             mock.patch.object(lokale_ki, "dienst_erreichbar", return_value=False), \
             mock.patch.object(lokale_ki, "modelle", return_value=[]), \
             mock.patch.object(lokale_ki.threading, "Thread") as thread:
            st = lokale_ki.status()
        thread.assert_not_called()
        self.assertFalse(st["download"]["laeuft"])
        self.assertFalse(st["modell_vorhanden"])

    def test_download_ohne_dienst_wird_abgelehnt(self):
        with mock.patch.object(lokale_ki, "dienst_erreichbar", return_value=False), \
             mock.patch.object(lokale_ki.threading, "Thread") as thread:
            with self.assertRaises(ValueError):
                lokale_ki.starte_download()
        thread.assert_not_called()

    def test_zweiter_download_holt_status_ohne_lock(self):
        lokale_ki._download.update(laeuft=True, fehler="")

        def fake_status():
            erworben = lokale_ki._download_lock.acquire(timeout=0.5)
            if erworben:
                lokale_ki._download_lock.release()
            return {"ohne_lock": erworben}

        with mock.patch.object(lokale_ki, "dienst_erreichbar", return_value=True), \
             mock.patch.object(lokale_ki, "passendes_modell", return_value=None), \
             mock.patch.object(lokale_ki, "status", side_effect=fake_status), \
             mock.patch.object(lokale_ki.threading, "Thread") as thread:
            ergebnis = lokale_ki.starte_download()
        self.assertTrue(ergebnis["ohne_lock"],
                        "status() darf nicht unter gehaltenem _download_lock laufen")
        thread.assert_not_called()

    def test_startet_download_nach_aufruf(self):
        with mock.patch.object(lokale_ki, "dienst_erreichbar", return_value=True), \
             mock.patch.object(lokale_ki, "passendes_modell", return_value=None), \
             mock.patch.object(lokale_ki, "status", return_value={"ok": True}), \
             mock.patch.object(lokale_ki.threading, "Thread") as thread:
            lokale_ki._download.update(laeuft=False, fehler="")
            lokale_ki.starte_download()
        thread.assert_called_once()
        thread.return_value.start.assert_called_once()


class ZertifikatTest(unittest.TestCase):
    def setUp(self):
        self.datei = Path("/tmp/test-zertifikat.pdf")
        self.muster = {k: v for k, v in
                       cv_editor.LEBENSLAUF_STANDARD["zertifikate"][0].items()
                       if k not in ("datei", "vorschau")}

    def _auslesen(self, modus, antwort):
        with mock.patch.object(cv_editor, "_in_unterlagen", return_value=self.datei), \
             mock.patch.object(lokale_ki, "ki_modus", return_value=modus), \
             mock.patch.object(cv_editor, "zertifikat_text", return_value="Zertifikatstext"), \
             mock.patch.object(lokale_ki, "chat_json", return_value=antwort) as chat, \
             mock.patch.object(cv_editor, "claude_datei") as claude:
            ergebnis = cv_editor.zertifikat_auslesen({"datei": "zertifikate/x.pdf"})
        return ergebnis, chat, claude

    def test_lokal_nutzt_ollama_statt_claude(self):
        antwort = {"name": "Prompting", "aussteller": "DBA", "datum": "05/2026",
                   "nummer": "ABC-1", "url": "", "skills": ["Prompting"]}
        ergebnis, chat, claude = self._auslesen("lokal", antwort)
        chat.assert_called_once()
        claude.assert_not_called()
        self.assertEqual(ergebnis["zertifikat"]["name"], "Prompting")
        self.assertEqual(ergebnis["zertifikat"]["skills"], ["Prompting"])

    def test_claude_bleibt_im_claude_modus(self):
        antwort = {k: "" for k in self.muster}
        antwort["skills"] = []
        _, chat, claude = self._auslesen("claude", antwort)
        claude.assert_called_once()
        chat.assert_not_called()

    def test_aus_verweigert_ohne_aufruf(self):
        with mock.patch.object(cv_editor, "_in_unterlagen", return_value=self.datei), \
             mock.patch.object(lokale_ki, "ki_modus", return_value="aus"), \
             mock.patch.object(lokale_ki, "chat_json") as chat, \
             mock.patch.object(cv_editor, "claude_datei") as claude:
            with self.assertRaises(RuntimeError):
                cv_editor.zertifikat_auslesen({"datei": "zertifikate/x.pdf"})
        chat.assert_not_called()
        claude.assert_not_called()

    def test_leere_antwort_wird_abgelehnt(self):
        leer = {k: "" for k in self.muster}
        leer["skills"] = []
        with self.assertRaises(RuntimeError):
            cv_editor._pruefe_zertifikat(leer)

    def test_ungueltige_typen_werden_abgelehnt(self):
        with self.assertRaises(RuntimeError):
            cv_editor._pruefe_zertifikat({"name": "X", "skills": "keine Liste"})

    def test_fehlende_angaben_bleiben_leer(self):
        antwort = {"name": "Nur ein Name"}
        ergebnis, _, _ = self._auslesen("lokal", antwort)
        self.assertEqual(ergebnis["zertifikat"]["name"], "Nur ein Name")
        self.assertEqual(ergebnis["zertifikat"]["aussteller"], "")
        self.assertEqual(ergebnis["zertifikat"]["skills"], [])


class ChatJsonTest(unittest.TestCase):
    class Antwort:
        def __init__(self, inhalt): self.inhalt = inhalt
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return json.dumps({"message": {"content": self.inhalt}}).encode()

    def _chat(self, inhalt):
        with mock.patch.object(lokale_ki, "dienst_erreichbar", return_value=True), \
             mock.patch.object(lokale_ki, "passendes_modell", return_value="m"), \
             mock.patch.object(lokale_ki, "_post_json",
                               return_value=self.Antwort(inhalt)) as post:
            ergebnis = lokale_ki.chat_json("frage", {"type": "object"})
        return ergebnis, post

    def test_parst_json_und_schaltet_denken_ab(self):
        ergebnis, post = self._chat('{"a": 1}')
        self.assertEqual(ergebnis, {"a": 1})
        self.assertFalse(post.call_args[0][1]["think"])

    def test_ungueltige_antwort_wirft_verstaendlichen_fehler(self):
        with self.assertRaises(RuntimeError):
            self._chat("kein json")

    def test_ohne_modell_kein_aufruf(self):
        with mock.patch.object(lokale_ki, "dienst_erreichbar", return_value=True), \
             mock.patch.object(lokale_ki, "passendes_modell", return_value=None), \
             mock.patch.object(lokale_ki, "_post_json") as post:
            with self.assertRaises(RuntimeError):
                lokale_ki.chat_json("frage", {"type": "object"})
        post.assert_not_called()


class ChatVerlaufTest(unittest.TestCase):
    class Antwort:
        def __init__(self, inhalt): self.inhalt = inhalt
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return json.dumps({"message": {"content": self.inhalt}}).encode()

    def _chat(self, nachrichten, schema=None):
        with mock.patch.object(lokale_ki, "dienst_erreichbar", return_value=True), \
             mock.patch.object(lokale_ki, "passendes_modell", return_value="m"), \
             mock.patch.object(lokale_ki, "_post_json",
                               return_value=self.Antwort('{"a": 1}')) as post:
            ergebnis = lokale_ki.chat(nachrichten, schema=schema)
        return ergebnis, post

    def test_schickt_den_ganzen_verlauf(self):
        nachrichten = [
            {"role": "system", "content": "Regeln"},
            {"role": "user", "content": "Erste Frage"},
            {"role": "assistant", "content": "Erste Antwort"},
            {"role": "user", "content": "Zweite Frage"},
        ]
        ergebnis, post = self._chat(nachrichten, schema={"type": "object"})
        self.assertEqual(ergebnis, {"a": 1})
        gesendet = post.call_args[0][1]
        self.assertEqual(gesendet["messages"], nachrichten)
        self.assertEqual(gesendet["format"], {"type": "object"})
        self.assertFalse(gesendet["think"])

    def test_ohne_schema_kommt_text_zurueck(self):
        with mock.patch.object(lokale_ki, "dienst_erreichbar", return_value=True), \
             mock.patch.object(lokale_ki, "passendes_modell", return_value="m"), \
             mock.patch.object(lokale_ki, "_post_json",
                               return_value=self.Antwort("Einfache Antwort")):
            ergebnis = lokale_ki.chat([{"role": "user", "content": "Hallo"}])
        self.assertEqual(ergebnis, "Einfache Antwort")

    def test_leere_oder_kaputte_nachrichten_werden_abgelehnt(self):
        for liste in ([], [{"role": "tool", "content": "x"}],
                      [{"role": "user", "content": "  "}], [{"role": "user"}]):
            with self.assertRaises(ValueError):
                lokale_ki.chat(liste)


class EinstellungenTest(unittest.TestCase):
    """KI-Modus in den Cockpit-Einstellungen."""

    def setUp(self):
        import jobscout_app
        self.app = jobscout_app
        self.tmp = tempfile.TemporaryDirectory()
        self.pfad = Path(self.tmp.name) / "einstellungen.json"
        self.patcher = mock.patch.object(jobscout_app, "EINSTELLUNGEN_PFAD", self.pfad)
        self.patcher.start()

    def tearDown(self):
        self.patcher.stop()
        self.tmp.cleanup()

    def test_standard_ist_claude(self):
        self.assertEqual(
            self.app._pruefe_einstellungen({})["ki"],
            {"modus": "claude", "modell": "", "custom_cmd": "", "custom_interactive_cmd": ""},
        )

    def test_aus_wird_gespeichert(self):
        self.assertEqual(
            self.app._pruefe_einstellungen({"ki": {"modus": "aus"}})["ki"],
            {"modus": "aus", "modell": "", "custom_cmd": "", "custom_interactive_cmd": ""},
        )

    def test_unbekannter_modus_wird_abgelehnt(self):
        with self.assertRaises(ValueError):
            self.app._pruefe_einstellungen({"ki": {"modus": "cloud"}})

    def test_wechsel_auf_lokal_braucht_einrichtung(self):
        with mock.patch.object(self.app.lokale_ki, "pruefe_bereit",
                               side_effect=ValueError("nicht eingerichtet")):
            with self.assertRaises(ValueError):
                self.app._pruefe_einstellungen({"ki": {"modus": "lokal"}})

    def test_wechsel_auf_lokal_wenn_bereit(self):
        with mock.patch.object(self.app.lokale_ki, "pruefe_bereit") as pruefe:
            out = self.app._pruefe_einstellungen({"ki": {"modus": "lokal"}})
        pruefe.assert_called_once()
        self.assertEqual(
            out["ki"],
            {"modus": "lokal", "modell": "", "custom_cmd": "", "custom_interactive_cmd": ""},
        )

    def test_bereits_lokal_braucht_keine_neue_pruefung(self):
        self.pfad.write_text(json.dumps({"ki": {"modus": "lokal"}}), encoding="utf-8")
        with mock.patch.object(self.app.lokale_ki, "pruefe_bereit") as pruefe:
            self.app._pruefe_einstellungen({"ki": {"modus": "lokal"}})
        pruefe.assert_not_called()


if __name__ == "__main__":
    unittest.main()
