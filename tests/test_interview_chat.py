"""Tests für den Interview-Chat im Cockpit (Verlauf, Kontext, bestätigte Änderungen)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import interview_coach as ic  # noqa: E402

ZUSTAND = """# Coaching State — Test

## Storybank
| ID | Title | Primary Skill | Secondary Skill | Earned Secret | Strength | Use Count | Last Used |
|----|-------|---------------|-----------------|---------------|----------|-----------|-----------|
| S001 | Einwand am Telefon gelöst | Einwandbehandlung | Beratung | Erst zuhören, dann Zahl | 4 | 2 | 2026-12-01 |

## Interview Loops (active)
### SoftwareOne
- Status: Interviewing
- Concerns surfaced: Fehlende IT-Branche → Brücke über CRM-Praxis

## Positioning Statement
- Date: 2026-12-02
- Core statement: Ich verkaufe B2B-Software mit Handels-Handwerk und CRM-Disziplin.
- Hook (10s): Vom Baustoffhandel in den Softwarevertrieb – mit Zahlen.
"""

PROFIL = {"persoenlich": {"vorname": "Test"}}


class InterviewChatTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.zustand = self.d / "coaching_state.md"
        self.zustand.write_text(ZUSTAND, encoding="utf-8")
        self.chats = self.d / "chat_verlaeufe.json"
        self.tracker = self.d / "tracker.csv"
        self.tracker.write_text(
            "Firma;Position;Link;Status;Erstellt am;Beworben am;Follow-up am;Ergebnis;Notizen\n"
            "SoftwareOne;Presales;https://x/1;interview;;;;\n"
            "SoftwareOne;Account Manager;https://x/2;beworben;;;;\n", encoding="utf-8-sig")
        self.faelle = self.d / "faelle.json"
        self.faelle.write_text(json.dumps([{
            "id": "f1", "firma": "SoftwareOne", "titel": "Presales",
            "text": "STELLEN-JD: B2B-Vertrieb und CRM-Erfahrung gesucht",
        }]), encoding="utf-8")
        self.profil = self.d / "profil.json"
        self.profil.write_text(json.dumps(PROFIL), encoding="utf-8")
        self.patches = [
            patch.object(ic, "ORDNER", self.d),
            patch.object(ic, "ZUSTAND", self.zustand),
            patch.object(ic, "CHATS", self.chats),
            patch.object(ic, "TRACKER_PFAD", self.tracker),
            patch.object(ic, "FAELLE_DATEI", self.faelle),
            patch.object(ic.ki_provider, "aktiver_modus", return_value="lokal"),
            patch.object(ic.lokale_ki, "ki_modus", return_value="lokal"),
            patch.object(ic.lokale_ki, "pruefe_bereit"),
            patch.object(ic.lokale_ki, "info",
                         return_value={"modus": "lokal", "lokal_bereit": True}),
        ]
        import cv_editor
        self.patches.append(patch.object(cv_editor, "PROFIL_PFAD", self.profil))
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def _sende(self, text, antwort=None, position="Presales"):
        antwort = antwort if antwort is not None else {
            "antwort": "Erzähl mir kurz, warum du in den Softwarevertrieb willst.",
            "vorschlaege": []}
        with patch.object(ic.lokale_ki, "chat", return_value=antwort) as chat:
            r = ic.chat_senden({"firma": "SoftwareOne", "position": position,
                                "text": text})
        return r, chat

    # ---------- Mehrrunden-Chat ----------

    def test_zweite_runde_schickt_bisherigen_verlauf_mit(self):
        self._sende("Erste Frage")
        _, chat = self._sende("Zweite Frage", {"antwort": "Weiter.", "vorschlaege": []})
        nachrichten = chat.call_args[0][0]
        inhalte = [n["content"] for n in nachrichten]
        self.assertIn("Erste Frage", inhalte)
        self.assertIn("Erzähl mir kurz, warum du in den Softwarevertrieb willst.", inhalte)
        self.assertEqual(nachrichten[-1], {"role": "user", "content": "Zweite Frage"})
        self.assertEqual(nachrichten[0]["role"], "system")

    def test_systemprompt_enthaelt_stelle_profil_und_zustand(self):
        _, chat = self._sende("Hallo")
        system = chat.call_args[0][0][0]["content"]
        self.assertIn("STELLEN-JD", system)
        self.assertIn("Concerns surfaced", system)
        self.assertIn("Kernaussage", system)
        self.assertIn("<<<DATEN PROJEKT-KONTEXT", system)

    # ---------- Speicherung / Neustart ----------

    def test_verlauf_bleibt_pro_bewerbung_getrennt(self):
        self._sende("Presales-Frage", position="Presales")
        a = ic.chat_uebersicht("SoftwareOne", "Presales")
        b = ic.chat_uebersicht("SoftwareOne", "Account Manager")
        self.assertEqual(len(a["nachrichten"]), 2)
        self.assertEqual(b["nachrichten"], [])

    def test_verlauf_ist_nach_neustart_wieder_da(self):
        self._sende("Bleibst du?")
        neu = ic.chat_uebersicht("SoftwareOne", "Presales")
        self.assertEqual(neu["nachrichten"][0]["text"], "Bleibst du?")
        self.assertEqual(neu["nachrichten"][1]["rolle"], "coach")
        self.assertTrue(neu["gespeichert"])

    def test_modus_aus_und_handoff_lehnen_ab(self):
        for modus, wort in (("aus", "aus"), ("handoff", "Übergabe")):
            with patch.object(ic.ki_provider, "aktiver_modus", return_value=modus), \
                 patch.object(ic.lokale_ki, "chat") as chat, \
                 patch.object(ic.ki_provider, "chat_json") as cli_chat:
                with self.assertRaises(ValueError) as fehler:
                    ic.chat_senden({"firma": "SoftwareOne", "text": "Hallo"})
            self.assertIn(wort, str(fehler.exception))
            chat.assert_not_called()
            cli_chat.assert_not_called()
        self.assertFalse(self.chats.exists())

    def test_cli_agent_nutzt_ki_provider_chat_json_und_speichert_verlauf(self):
        antwort = {
            "antwort": "Gute Rückfrage – wie hast du die Zahl erreicht?",
            "vorschlaege": [{"bereich": "einwand", "inhalt": "Branchenwechsel → CRM-Brücke"}],
        }
        for modus in ("claude", "codex", "opencode", "gemini", "custom"):
            with self.subTest(modus=modus):
                if self.chats.exists():
                    self.chats.unlink()
                with patch.object(ic.ki_provider, "aktiver_modus", return_value=modus), \
                     patch.object(ic.ki_provider, "chat_json", return_value=antwort) as cli_chat, \
                     patch.object(ic.lokale_ki, "chat") as local_chat, \
                     patch.object(ic.lokale_ki, "pruefe_bereit") as pruefe:
                    r = ic.chat_senden({"firma": "SoftwareOne", "position": "Presales",
                                        "text": "Wie erkläre ich meinen Wechsel?"})
                self.assertTrue(r["ok"])
                self.assertEqual(r["agent"], modus)
                self.assertTrue(r["gespeichert"])
                self.assertEqual(len(r["nachrichten"]), 2)
                self.assertEqual(r["nachrichten"][1]["text"], antwort["antwort"])
                self.assertEqual(len(r["nachrichten"][1]["vorschlaege"]), 1)
                cli_chat.assert_called_once()
                self.assertEqual(cli_chat.call_args[0][1], ic.CHAT_SCHEMA)
                local_chat.assert_not_called()
                pruefe.assert_not_called()
                self.assertTrue(self.chats.exists())
                # Zustand bleibt bis zur manuellen Übernahme unverändert
                self.assertNotIn("Branchenwechsel", self.zustand.read_text(encoding="utf-8"))

    def test_cli_fehler_veraendert_verlauf_und_state_nicht(self):
        vorher_state = self.zustand.read_text(encoding="utf-8")
        for exc in (
            RuntimeError("Claude hat zu lange gebraucht (Zeitüberschreitung nach 300 s)"),
            RuntimeError("Codex-Aufruf fehlgeschlagen: exit 1"),
            RuntimeError("OpenCode hat keine gültige JSON-Antwort geliefert."),
        ):
            with self.subTest(fehler=str(exc)):
                with patch.object(ic.ki_provider, "aktiver_modus", return_value="claude"), \
                     patch.object(ic.ki_provider, "chat_json", side_effect=exc):
                    with self.assertRaises(RuntimeError) as ctx:
                        ic.chat_senden({"firma": "SoftwareOne", "position": "Presales",
                                        "text": "Hallo"})
                self.assertIn(str(exc), str(ctx.exception))
                self.assertFalse(self.chats.exists())
                self.assertEqual(self.zustand.read_text(encoding="utf-8"), vorher_state)

    def test_kaputter_verlauf_wird_gemeldet_und_nicht_ueberschrieben(self):
        self.chats.write_text("{kaputt", encoding="utf-8")
        u = ic.chat_uebersicht("SoftwareOne", "Presales")
        self.assertFalse(u["gespeichert"])
        self.assertIn("nicht lesbar", u["speicher_fehler"])
        with self.assertRaises(ValueError):
            self._sende("Hallo")
        self.assertEqual(self.chats.read_text(encoding="utf-8"), "{kaputt")

    def test_verlauf_speicherfehler_wird_gemeldet(self):
        with patch.object(ic, "_schreibe_json", side_effect=OSError("Kein Platz")):
            r, _ = self._sende("Hallo")
        self.assertFalse(r["gespeichert"])
        self.assertIn("Kein Platz", r["speicher_fehler"])
        self.assertEqual(len(r["nachrichten"]), 2)
        self.assertFalse(self.chats.exists())

    def test_ungueltige_modellantwort_veraendert_nichts(self):
        with self.assertRaises(RuntimeError):
            self._sende("Hallo", {"antwort": "", "vorschlaege": []})
        self.assertFalse(self.chats.exists())

    def test_lange_sitzung_kennzeichnet_kuerzung(self):
        lang = [{"rolle": "nutzer" if i % 2 == 0 else "coach",
                 "text": f"Runde {i}: " + "x" * 1000} for i in range(30)]
        self.chats.write_text(json.dumps({
            "softwareone|presales": {"firma": "SoftwareOne", "position": "Presales",
                                      "nachrichten": lang}}), encoding="utf-8")
        _, chat = self._sende("Neue Frage")
        nachrichten = chat.call_args[0][0]
        self.assertTrue(any("ausgeblendet" in (n.get("content") or "")
                            for n in nachrichten if n["role"] == "system"))
        r, _ = self._sende("Noch eine Frage")
        self.assertTrue(r["kontext_gekuerzt"])
        gespeichert = json.loads(self.chats.read_text(encoding="utf-8"))
        self.assertEqual(len(gespeichert["softwareone|presales"]["nachrichten"]), 34)

    # ---------- Bestätigte Änderungen ----------

    def test_uebernehmen_schreibt_erst_nach_bestaetigung(self):
        r, _ = self._sende("Was ist mein größter Einwand?", {
            "antwort": "Der Branchenwechsel.",
            "vorschlaege": [{"bereich": "einwand", "inhalt": "Branchenwechsel → CRM-Brücke"}]})
        self.assertNotIn("Branchenwechsel", self.zustand.read_text(encoding="utf-8"))
        self.assertNotIn("CRM-Brücke", self.zustand.read_text(encoding="utf-8"))
        u = ic.chat_uebernehmen({"firma": "SoftwareOne", "position": "Presales",
                                 "nachricht_index": 1, "vorschlag_index": 0})
        self.assertEqual(u["ergebnis"]["status"], "gespeichert")
        text = self.zustand.read_text(encoding="utf-8")
        self.assertIn("Concerns surfaced: Fehlende IT-Branche → Brücke über CRM-Praxis; "
                      "Branchenwechsel → CRM-Brücke", text)
        self.assertTrue(u["verlauf_gespeichert"])
        with self.assertRaises(ValueError):
            ic.chat_uebernehmen({"firma": "SoftwareOne", "position": "Presales",
                                 "nachricht_index": 1, "vorschlag_index": 0})

    def test_positionierung_wird_gesetzt(self):
        self._sende("Wie positioniere ich mich?", {
            "antwort": "So.", "vorschlaege": [
                {"bereich": "positionierung", "inhalt": "Ich verbinde Handel und Software."}]})
        r = ic.chat_uebernehmen({"firma": "SoftwareOne", "position": "Presales",
                                 "nachricht_index": 1, "vorschlag_index": 0})
        self.assertEqual(r["ergebnis"]["status"], "gespeichert")
        text = self.zustand.read_text(encoding="utf-8")
        self.assertIn("- Core statement: Ich verbinde Handel und Software.", text)
        self.assertNotIn("Handels-Handwerk", text)

    def test_schreibfehler_zeigt_status_und_laesst_zustand_unveraendert(self):
        self._sende("Frage", {"antwort": "Antwort.", "vorschlaege": [
            {"bereich": "notiz", "inhalt": "Merksatz"}]})
        vorher = self.zustand.read_text(encoding="utf-8")
        with patch.object(ic, "_schreibe_zustand", side_effect=OSError("Kein Platz")):
            r = ic.chat_uebernehmen({"firma": "SoftwareOne", "position": "Presales",
                                     "nachricht_index": 1, "vorschlag_index": 0})
        self.assertEqual(r["ergebnis"]["status"], "fehler")
        self.assertIn("Kein Platz", r["ergebnis"]["meldung"])
        self.assertEqual(self.zustand.read_text(encoding="utf-8"), vorher)
        verlauf = ic.chat_uebersicht("SoftwareOne", "Presales")["nachrichten"]
        self.assertEqual(verlauf[1]["vorschlaege"][0]["status"], "fehler")

    def test_ungueltiger_vorschlag_wird_gemeldet_statt_still_verworfen(self):
        r, _ = self._sende("Frage", {"antwort": "Antwort.", "vorschlaege": [
            {"bereich": "einwand", "inhalt": "Gültig"},
            {"bereich": "quatsch", "inhalt": "Ungültig"}]})
        self.assertIn("1 Vorschlag", r["hinweis"])
        self.assertEqual(len(r["nachrichten"][1]["vorschlaege"]), 1)

    def test_doppelte_uebernahme_haengt_nichts_doppelt_an(self):
        text, _, aktion = ic._wende_an(ZUSTAND, "SoftwareOne", "einwand", "Gleicher Punkt")
        text, _, aktion2 = ic._wende_an(text, "SoftwareOne", "einwand", "Gleicher Punkt")
        self.assertEqual(aktion, "ergänzt")
        self.assertEqual(aktion2, "war bereits vorhanden")
        self.assertEqual(text.count("Gleicher Punkt"), 1)

    def test_firma_eintrag_wird_bei_bedarf_angelegt(self):
        text, ziel, _ = ic._wende_an(ZUSTAND, "Neue Firma", "frage", "Welche Ziele hat die Rolle?")
        self.assertIn("### Neue Firma", text)
        self.assertIn("- Prepared questions: Welche Ziele hat die Rolle?", text)
        self.assertIn("Neue Firma", ziel)


if __name__ == "__main__":
    unittest.main()
