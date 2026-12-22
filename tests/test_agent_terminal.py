"""Tests für Terminal-Workflows, Übergabe-Modus und Agenten-Routen (Task B2)."""

import http.client
import json
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import jobscout_app  # noqa: E402
import ki_provider  # noqa: E402
import plattform  # noqa: E402


class AgentTerminalTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.basis = Path(self.tmp.name)
        self.laufzeit = self.basis / ".cockpit"
        self.patches = [
            patch.object(jobscout_app, "BASIS", self.basis),
            patch.object(jobscout_app, "PROGRAMM_DIR", self.basis),
            patch.object(jobscout_app, "LAUFZEIT_DIR", self.laufzeit),
        ]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def test_oeffne_agent_startet_codex_und_claude_ueber_plattform_adapter(self):
        for modus, cli in (("codex", "/usr/local/bin/codex"), ("claude", "/usr/local/bin/claude")):
            with self.subTest(modus=modus):
                with (
                    patch.object(ki_provider, "baue_interaktiv_cmd", return_value=[cli, "Hallo"]) as mock_cmd,
                    patch.object(
                        plattform,
                        "oeffne_im_terminal",
                        return_value={"ok": True, "gestartet": True, "terminal": "Terminal"},
                    ) as mock_term,
                ):
                    res = jobscout_app.oeffne_agent_im_terminal("Hallo Welt", "bewerbung", modus=modus)

                self.assertTrue(res["ok"])
                self.assertTrue(res["gestartet"])
                self.assertEqual(res["agent"], modus)
                self.assertEqual(res["terminal"], "Terminal")
                self.assertTrue(res["prompt_datei"].startswith(".cockpit/prompt_bewerbung_"))
                self.assertTrue((self.basis / res["prompt_datei"]).exists())
                mock_cmd.assert_called_once()
                self.assertEqual(mock_cmd.call_args[0][0], modus)
                self.assertEqual(mock_cmd.call_args.kwargs["cwd"], self.basis)
                mock_term.assert_called_once()
                self.assertEqual(mock_term.call_args[0][0], [cli, "Hallo"])
                self.assertEqual(mock_term.call_args[0][1], self.basis)

    def test_handoff_startet_kein_terminal_und_liefert_prompt_datei(self):
        prompt = "Erstelle bitte einen Lebenslauf-Entwurf."
        with (
            patch.object(ki_provider, "baue_interaktiv_cmd", return_value=None) as mock_cmd,
            patch.object(plattform, "oeffne_im_terminal") as mock_term,
        ):
            res = jobscout_app.oeffne_agent_im_terminal(prompt, "bewerbung", modus="handoff")

        self.assertTrue(res["ok"])
        self.assertFalse(res["gestartet"])
        self.assertEqual(res["modus"], "handoff")
        self.assertEqual(res["prompt"], prompt)
        self.assertTrue(res["prompt_datei"].startswith(".cockpit/prompt_bewerbung_"))
        self.assertIn("hinweis", res)
        self.assertIn("Prompt bereit", res["hinweis"])
        saved = (self.basis / res["prompt_datei"]).read_text(encoding="utf-8")
        self.assertEqual(saved, prompt)
        mock_cmd.assert_called_once()
        mock_term.assert_not_called()

    def test_linux_ohne_terminal_liefert_kopierbaren_befehl(self):
        prompt = "Starte Analyse"
        with (
            patch.object(ki_provider, "baue_interaktiv_cmd", return_value=["/usr/bin/codex", prompt]),
            patch.object(
                plattform,
                "oeffne_im_terminal",
                return_value={
                    "ok": True,
                    "gestartet": False,
                    "befehl": "/usr/bin/codex 'Starte Analyse'",
                    "prompt_datei": str(self.laufzeit / "dummy.txt"),
                },
            ),
        ):
            res = jobscout_app.oeffne_agent_im_terminal(prompt, "skill_gap", modus="codex")

        self.assertTrue(res["ok"])
        self.assertFalse(res["gestartet"])
        self.assertEqual(res["befehl"], "/usr/bin/codex 'Starte Analyse'")
        self.assertEqual(res["prompt"], prompt)
        self.assertTrue(res["prompt_datei"].startswith(".cockpit/prompt_skill_gap_"))

    def test_langer_prompt_verweist_auf_prompt_datei(self):
        langer_prompt = "X" * 8000
        erfasst: list[str] = []

        def fake_cmd(modus, prompt_datei, prompt_text, cwd=None):
            erfasst.append(prompt_text)
            return ["/usr/local/bin/codex", prompt_text]

        with (
            patch.object(ki_provider, "baue_interaktiv_cmd", side_effect=fake_cmd),
            patch.object(
                plattform,
                "oeffne_im_terminal",
                return_value={"ok": True, "gestartet": True, "terminal": "wt"},
            ) as mock_term,
        ):
            res = jobscout_app.oeffne_agent_im_terminal(langer_prompt, "bewerbung", modus="codex")

        self.assertTrue(res["gestartet"])
        self.assertEqual(len(erfasst), 1)
        self.assertLess(len(erfasst[0]), 500)
        self.assertIn(res["prompt_datei"], erfasst[0])
        self.assertIn("vollständig", erfasst[0])
        # Die vollständige Prompt-Datei enthält den gesamten Text.
        self.assertEqual((self.basis / res["prompt_datei"]).read_text(encoding="utf-8"), langer_prompt)
        mock_term.assert_called_once()

    def test_kennung_wird_auf_sichere_zeichen_reduziert(self):
        with (
            patch.object(ki_provider, "baue_interaktiv_cmd", return_value=None),
            patch.object(plattform, "oeffne_im_terminal") as mock_term,
        ):
            res = jobscout_app.oeffne_agent_im_terminal("Test", "../../etc/passwd;rm -rf", modus="handoff")

        datei = (self.basis / res["prompt_datei"]).resolve()
        self.assertEqual(datei.parent, self.laufzeit.resolve())
        self.assertNotIn("..", res["prompt_datei"])
        self.assertNotIn(";", res["prompt_datei"])
        mock_term.assert_not_called()

    def test_windows_uebergibt_kurze_datei_anweisung_statt_rohem_prompt(self):
        prompt = "Zeile 1; calc.exe & whoami | more ^ test %PATH%\nZeile 2"
        erfasst: list[str] = []

        def fake_cmd(modus, prompt_datei, prompt_text, cwd=None):
            erfasst.append(prompt_text)
            return [r"C:\bin\codex.exe", prompt_text]

        with (
            patch.object(plattform, "os_name", return_value="windows"),
            patch.object(ki_provider, "baue_interaktiv_cmd", side_effect=fake_cmd),
            patch.object(
                plattform,
                "oeffne_im_terminal",
                return_value={"ok": True, "gestartet": True, "terminal": "wt"},
            ) as mock_term,
        ):
            res = jobscout_app.oeffne_agent_im_terminal(prompt, "bewerbung", modus="codex")

        self.assertTrue(res["gestartet"])
        self.assertEqual(len(erfasst), 1)
        self.assertIn(res["prompt_datei"], erfasst[0])
        self.assertNotIn(";", erfasst[0])
        self.assertNotIn("&", erfasst[0])
        self.assertNotIn("|", erfasst[0])
        self.assertNotIn("\n", erfasst[0])
        self.assertEqual((self.basis / res["prompt_datei"]).read_text(encoding="utf-8"), prompt)
        mock_term.assert_called_once()

    def test_api_claude_routen_bleiben_alias_auf_agent(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), jobscout_app.Handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            def post(pfad: str, payload: dict) -> tuple[int, dict]:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                conn.request(
                    "POST",
                    pfad,
                    body=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json", "X-JobScout": "1"},
                )
                resp = conn.getresponse()
                daten = json.loads(resp.read().decode("utf-8"))
                conn.close()
                return resp.status, daten

            def get(pfad: str) -> tuple[int, dict]:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                conn.request("GET", pfad, headers={"Host": f"127.0.0.1:{port}"})
                resp = conn.getresponse()
                daten = json.loads(resp.read().decode("utf-8"))
                conn.close()
                return resp.status, daten

            # Alias-Prüfung auf Funktionsebene
            self.assertIs(jobscout_app.oeffne_claude_im_terminal, jobscout_app.oeffne_agent_im_terminal)

            # GET /api/agent/status
            with patch.object(ki_provider, "alle_agenten_status", return_value=[{"id": "claude", "installiert": True}]):
                status, body = get("/api/agent/status")
            self.assertEqual(status, 200)
            self.assertIn("aktiv", body)
            self.assertIn("agenten", body)

            # POST /api/claude/bewerbung und /api/agent/bewerbung
            (self.basis / "prompt_bewerbungs_workflow.txt").write_text("Workflow-Basis", encoding="utf-8")
            (self.basis / "prompt_skill_gap_analyse.txt").write_text("Skill-Gap-Basis", encoding="utf-8")
            stellen = [{"titel": "Sales Manager", "firma": "Acme", "ort": "Berlin", "score": 88, "link": "https://x"}]
            with (
                patch.object(jobscout_app, "bewerbungs_zusatz", return_value=""),
                patch.object(
                    jobscout_app,
                    "oeffne_agent_im_terminal",
                    return_value={"ok": True, "gestartet": False, "modus": "handoff", "prompt_datei": ".cockpit/p.txt"},
                ) as mock_open,
            ):
                s1, b1 = post("/api/claude/bewerbung", {"stellen": stellen})
                s2, b2 = post("/api/agent/bewerbung", {"stellen": stellen})
                s3, b3 = post("/api/claude/workflow", {"name": "skill_gap"})
                s4, b4 = post("/api/agent/workflow", {"name": "skill_gap"})

            for st, body in ((s1, b1), (s2, b2), (s3, b3), (s4, b4)):
                self.assertEqual(st, 200)
                self.assertTrue(body["ok"])
            self.assertEqual(mock_open.call_count, 4)

            # HandoffErforderlich auf Headless-Route -> HTTP 409 ohne absoluten Serverpfad
            handoff_datei = self.laufzeit / "handoff-test.md"
            self.laufzeit.mkdir(parents=True, exist_ok=True)
            handoff_datei.write_text("Prompt-Inhalt", encoding="utf-8")
            with patch.object(
                jobscout_app.interview_coach,
                "chat_senden",
                side_effect=ki_provider.HandoffErforderlich("Prompt-Inhalt", prompt_datei=handoff_datei),
            ):
                s_h, b_h = post("/api/interview/chat", {"nachricht": "Hi"})
            self.assertEqual(s_h, 409)
            self.assertTrue(b_h["handoff"])
            self.assertEqual(b_h["prompt_datei"], ".cockpit/handoff-test.md")
            self.assertEqual(b_h["prompt"], "Prompt-Inhalt")
            self.assertIn("Handoff", b_h["fehler"])
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
