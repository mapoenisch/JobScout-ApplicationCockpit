#!/usr/bin/env python3
"""Tests für die Multi-Agent-Provider-Schicht ki_provider.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

BASIS = Path(__file__).resolve().parent.parent
if str(BASIS) not in sys.path:
    sys.path.insert(0, str(BASIS))

import ki_provider  # noqa: E402
import lokale_ki  # noqa: E402


class KonfigTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.einst = Path(self.tmp.name) / "einstellungen.json"
        self.patcher = mock.patch.object(ki_provider, "EINSTELLUNGEN_PFAD", self.einst)
        self.patcher.start()

    def tearDown(self):
        self.patcher.stop()
        self.tmp.cleanup()

    def test_unbekannter_modus_und_fehlende_datei_fallen_auf_claude(self):
        # Fehlende Datei
        cfg = ki_provider.ki_konfig()
        self.assertEqual(cfg["modus"], "claude")
        self.assertEqual(cfg["modell"], "")
        self.assertEqual(cfg["custom_cmd"], "")
        self.assertEqual(cfg["custom_interactive_cmd"], "")
        self.assertEqual(ki_provider.aktiver_modus(), "claude")

        # Unbekannter Modus
        self.einst.write_text(json.dumps({"ki": {"modus": "unbekannt"}}), encoding="utf-8")
        self.assertEqual(ki_provider.aktiver_modus(), "claude")

        # Kaputtes JSON
        self.einst.write_text("{kaputt", encoding="utf-8")
        self.assertEqual(ki_provider.aktiver_modus(), "claude")

    def test_alle_acht_modi_werden_akzeptiert(self):
        self.assertEqual(
            ki_provider.MODI,
            ("claude", "codex", "opencode", "gemini", "custom", "handoff", "lokal", "aus"),
        )
        self.assertEqual(lokale_ki.MODI, ki_provider.MODI)
        for m in ki_provider.MODI:
            self.einst.write_text(json.dumps({"ki": {"modus": m}}), encoding="utf-8")
            self.assertEqual(ki_provider.aktiver_modus(), m)


class AdapterTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.einst = Path(self.tmp.name) / "einstellungen.json"
        self.handoff_dir = Path(self.tmp.name) / ".cockpit"
        self.p1 = mock.patch.object(ki_provider, "EINSTELLUNGEN_PFAD", self.einst)
        self.p2 = mock.patch.object(ki_provider, "HANDOFF_ORDNER", self.handoff_dir)
        self.p1.start()
        self.p2.start()

    def tearDown(self):
        self.p1.stop()
        self.p2.stop()
        self.tmp.cleanup()

    def _set_ki(self, **kw):
        self.einst.write_text(json.dumps({"ki": kw}), encoding="utf-8")

    def test_claude_adapter_baut_cmd_und_parst_json_result(self):
        self._set_ki(modus="claude", modell="opus")
        envelope = json.dumps({"result": '```json\n{"ok": true, "name": "Ada"}\n```'})
        fake = mock.Mock(returncode=0, stdout=envelope.encode("utf-8"), stderr=b"")
        with mock.patch.object(ki_provider, "finde_cli", return_value="/usr/bin/claude"), \
             mock.patch.object(ki_provider.subprocess, "run", return_value=fake) as run:
            out = ki_provider.frage_json("Teste mich", tools="WebFetch", timeout=120)
        self.assertEqual(out, {"ok": True, "name": "Ada"})
        cmd = run.call_args.args[0]
        self.assertEqual(
            cmd,
            ["/usr/bin/claude", "-p", "--output-format", "json",
             "--model", "opus", "--allowedTools", "WebFetch"],
        )
        self.assertEqual(run.call_args.kwargs["input"], "Teste mich".encode("utf-8"))
        self.assertEqual(run.call_args.kwargs["timeout"], 120)
        self.assertNotIn("shell", run.call_args.kwargs)

    def test_codex_adapter_nutzt_output_last_message_und_output_schema(self):
        self._set_ki(modus="codex", modell="o3")
        schema = {"type": "object", "properties": {
            "titel": {"type": "string"},
            "stationen": {"type": "array", "items": {
                "type": "object", "properties": {"firma": {"type": "string"}}}}},
            "required": ["titel", "stationen"]}
        erwartet = {"type": "object", "additionalProperties": False,
                    "properties": {
                        "titel": {"type": "string"},
                        "stationen": {"type": "array", "items": {
                            "type": "object", "additionalProperties": False,
                            "properties": {"firma": {"type": "string"}}}}},
                    "required": ["titel", "stationen"]}
        bild = Path(self.tmp.name) / "scan.png"
        bild.write_bytes(b"png")

        def fake_run(cmd, **kw):
            out_idx = cmd.index("-o") + 1
            schema_idx = cmd.index("--output-schema") + 1
            Path(cmd[out_idx]).write_text('{"titel": "Senior Dev"}', encoding="utf-8")
            self.assertEqual(json.loads(Path(cmd[schema_idx]).read_text(encoding="utf-8")), erwartet)
            return mock.Mock(returncode=0, stdout=b"logs", stderr=b"")

        with mock.patch.object(ki_provider, "finde_cli", return_value="/usr/bin/codex"), \
             mock.patch.object(ki_provider.subprocess, "run", side_effect=fake_run) as run:
            out = ki_provider.frage_json("Extrahiere", schema=schema, bilder=[bild])
        self.assertEqual(out, {"titel": "Senior Dev"})
        cmd = run.call_args.args[0]
        self.assertEqual(cmd[:6], ["/usr/bin/codex", "exec", "--skip-git-repo-check",
                                   "--sandbox", "read-only", "--ephemeral"])
        self.assertIn("-o", cmd)
        self.assertIn("--output-schema", cmd)
        self.assertIn("-m", cmd)
        self.assertIn("o3", cmd)
        self.assertIn("-i", cmd)
        self.assertIn(str(bild), cmd)
        self.assertEqual(cmd[-1], "-")

    def test_opencode_adapter_baut_jsonl_text_events_zusammen(self):
        self._set_ki(modus="opencode", modell="provider/model")
        jsonl = "\n".join([
            json.dumps({"type": "step_start", "part": {"id": "1"}}),
            json.dumps({"type": "text", "part": {"text": '{"score": '}}),
            json.dumps({"type": "text", "text": '85, "fit": true}'}),
            json.dumps({"type": "step_finish"}),
        ])
        fake = mock.Mock(returncode=0, stdout=jsonl.encode("utf-8"), stderr=b"")
        with mock.patch.object(ki_provider, "finde_cli", return_value="/usr/bin/opencode"), \
             mock.patch.object(ki_provider.subprocess, "run", return_value=fake) as run:
            out = ki_provider.frage_json("Bewerte")
        self.assertEqual(out, {"score": 85, "fit": True})
        cmd = run.call_args.args[0]
        self.assertEqual(
            cmd,
            ["/usr/bin/opencode", "run", "--format", "json", "--standalone",
             "--archived", "-m", "provider/model"],
        )

    def test_gemini_adapter_nutzt_plan_modus_und_json(self):
        self._set_ki(modus="gemini", modell="gemini-2.5-pro")
        envelope = json.dumps({"response": '{"ergebnis": "gut"}'})
        fake = mock.Mock(returncode=0, stdout=envelope.encode("utf-8"), stderr=b"")
        with mock.patch.object(ki_provider, "finde_cli", return_value="/usr/bin/gemini"), \
             mock.patch.object(ki_provider.subprocess, "run", return_value=fake) as run:
            out = ki_provider.frage_json("Prüfe")
        self.assertEqual(out, {"ergebnis": "gut"})
        cmd = run.call_args.args[0]
        self.assertEqual(cmd[0], "/usr/bin/gemini")
        self.assertIn("-p", cmd)
        self.assertIn("-o", cmd)
        self.assertIn("json", cmd)
        self.assertIn("--approval-mode", cmd)
        self.assertIn("plan", cmd)
        self.assertIn("-m", cmd)
        self.assertIn("gemini-2.5-pro", cmd)

    def test_provider_ohne_schema_zwang_bekommen_json_vorgabe_in_den_prompt(self):
        schema = {"type": "object", "properties": {"name": {"type": "string"}}}
        faelle = {
            "claude": json.dumps({"result": '{"name": "Ada"}'}),
            "gemini": json.dumps({"response": '{"name": "Ada"}'}),
            "opencode": json.dumps({"type": "text", "part": {"text": '{"name": "Ada"}'}}),
        }
        for m, stdout in faelle.items():
            with self.subTest(modus=m):
                self._set_ki(modus=m)
                fake = mock.Mock(returncode=0, stdout=stdout.encode("utf-8"), stderr=b"")
                with mock.patch.object(ki_provider, "finde_cli", return_value=f"/usr/bin/{m}"), \
                     mock.patch.object(ki_provider.subprocess, "run", return_value=fake) as run:
                    out = ki_provider.frage_json("Extrahiere", schema=schema)
                self.assertEqual(out, {"name": "Ada"})
                gesendet = run.call_args.kwargs["input"].decode("utf-8")
                self.assertIn("JSON-Objekt", gesendet)
                self.assertIn(json.dumps(schema, ensure_ascii=False), gesendet)

    def test_custom_adapter_ersetzt_platzhalter_ohne_shell_true(self):
        # Leeres custom_cmd wird abgelehnt
        self._set_ki(modus="custom", custom_cmd="")
        with self.assertRaises(RuntimeError):
            ki_provider.frage_json("Hallo")

        # String-Befehl mit Platzhaltern
        self._set_ki(
            modus="custom",
            custom_cmd="mein-agent --in {prompt_file} --out {output_file} --schema {schema_file} --cwd {cwd}",
        )
        schema = {"type": "object"}

        def fake_run(cmd, **kw):
            self.assertIsInstance(cmd, list)
            self.assertFalse(kw.get("shell", False))
            out_idx = cmd.index("--out") + 1
            in_idx = cmd.index("--in") + 1
            self.assertEqual(Path(cmd[in_idx]).read_text(encoding="utf-8"), "Mein Prompt")
            Path(cmd[out_idx]).write_text('{"custom": true}', encoding="utf-8")
            return mock.Mock(returncode=0, stdout=b"", stderr=b"")

        with mock.patch.object(ki_provider.subprocess, "run", side_effect=fake_run):
            out = ki_provider.frage_json("Mein Prompt", schema=schema)
        self.assertEqual(out, {"custom": True})

        # JSON-Array-Befehl
        self._set_ki(modus="custom", custom_cmd=json.dumps(["my-bin", "--prompt", "{prompt_file}"]))
        fake = mock.Mock(returncode=0, stdout=b'{"array": 1}', stderr=b"")
        with mock.patch.object(ki_provider.subprocess, "run", return_value=fake) as run:
            out = ki_provider.frage_json("Array Test")
        self.assertEqual(out, {"array": 1})
        self.assertEqual(run.call_args.args[0][0], "my-bin")

    def test_handoff_schreibt_prompt_datei_und_wirft_handoff_erforderlich(self):
        self._set_ki(modus="handoff")
        with self.assertRaises(ki_provider.HandoffErforderlich) as ctx:
            ki_provider.frage_json("Bitte erledige X")
        err = ctx.exception
        self.assertEqual(err.prompt, "Bitte erledige X")
        self.assertIsNotNone(err.prompt_datei)
        self.assertTrue(err.prompt_datei.exists())
        self.assertEqual(err.prompt_datei.read_text(encoding="utf-8"), "Bitte erledige X")
        self.assertEqual(err.prompt_datei.parent, self.handoff_dir)

    def test_timeout_und_kaputtes_json_geben_klare_fehlermeldung(self):
        self._set_ki(modus="claude")
        with mock.patch.object(ki_provider, "finde_cli", return_value="/usr/bin/claude"), \
             mock.patch.object(ki_provider.subprocess, "run",
                               side_effect=subprocess.TimeoutExpired(cmd="claude", timeout=5)):
            with self.assertRaises(RuntimeError) as ctx:
                ki_provider.frage_json("Langsam", timeout=5)
        self.assertIn("lange", str(ctx.exception).lower())

        fake = mock.Mock(returncode=0, stdout=b'{"result": "Kein JSON hier"}', stderr=b"")
        with mock.patch.object(ki_provider, "finde_cli", return_value="/usr/bin/claude"), \
             mock.patch.object(ki_provider.subprocess, "run", return_value=fake):
            with self.assertRaises(RuntimeError) as ctx2:
                ki_provider.frage_json("Kaputt")
        self.assertIn("json", str(ctx2.exception).lower())

    def test_datei_json_extrahiert_pdf_text_fuer_codex_und_opencode(self):
        pdf = Path(self.tmp.name) / "zeugnis.pdf"
        pdf.write_bytes(b"%PDF-1.4")
        schema = {"type": "object", "properties": {"name": {"type": "string"}}}

        for m in ("codex", "opencode"):
            self._set_ki(modus=m)
            with mock.patch("cv_editor.dokument_text", return_value="Zertifikat Python") as doc_text, \
                 mock.patch.object(ki_provider, "frage_json", return_value={"name": "Python"}) as frage:
                out = ki_provider.datei_json(pdf, "Datei: {DATEI}\n{TEXT}", schema)
            self.assertEqual(out, {"name": "Python"})
            doc_text.assert_called_once_with(pdf)
            gesendet = frage.call_args.args[0]
            self.assertIn("Zertifikat Python", gesendet)
            self.assertIsNone(frage.call_args.kwargs.get("bilder"))

    def test_chat_json_routed_lokal_und_cli_modi(self):
        nachrichten = [
            {"role": "system", "content": "Du bist Coach."},
            {"role": "user", "content": "Was soll ich antworten?"},
        ]
        schema = {"type": "object", "properties": {"antwort": {"type": "string"}}}

        # Lokal
        self._set_ki(modus="lokal")
        with mock.patch.object(lokale_ki, "pruefe_bereit") as pruefe, \
             mock.patch.object(lokale_ki, "chat", return_value={"antwort": "Lokal ok"}) as chat:
            out = ki_provider.chat_json(nachrichten, schema)
        pruefe.assert_called_once()
        chat.assert_called_once_with(nachrichten, schema=schema)
        self.assertEqual(out, {"antwort": "Lokal ok"})

        # CLI-Modus
        self._set_ki(modus="codex")
        with mock.patch.object(ki_provider, "frage_json", return_value={"antwort": "CLI ok"}) as frage:
            out = ki_provider.chat_json(nachrichten, schema)
        self.assertEqual(out, {"antwort": "CLI ok"})
        self.assertIn("Du bist Coach.", frage.call_args.args[0])
        self.assertIn("Was soll ich antworten?", frage.call_args.args[0])

    def test_interaktiv_cmd_und_status(self):
        p = Path(self.tmp.name) / "prompt.md"
        self.assertIsNone(ki_provider.baue_interaktiv_cmd("handoff", p, "Text"))
        self.assertIsNone(ki_provider.baue_interaktiv_cmd("lokal", p, "Text"))
        self.assertIsNone(ki_provider.baue_interaktiv_cmd("aus", p, "Text"))

        with mock.patch.object(ki_provider, "finde_cli", return_value="/usr/bin/gemini"):
            self.assertEqual(
                ki_provider.baue_interaktiv_cmd("gemini", p, "Hallo"),
                ["/usr/bin/gemini", "-i", "Hallo"],
            )
        with mock.patch.object(ki_provider, "finde_cli", return_value="/usr/bin/opencode"):
            self.assertEqual(
                ki_provider.baue_interaktiv_cmd("opencode", p, "Hallo"),
                ["/usr/bin/opencode", "--prompt", "Hallo"],
            )
        with mock.patch.object(ki_provider, "finde_cli", return_value="/usr/bin/codex"):
            self.assertEqual(
                ki_provider.baue_interaktiv_cmd("codex", p, "Hallo"),
                ["/usr/bin/codex", "Hallo"],
            )

        with mock.patch.object(
            ki_provider,
            "ki_konfig",
            return_value={"custom_interactive_cmd": "agent --dir {cwd} --prompt {prompt_file}"},
        ):
            self.assertEqual(
                ki_provider.baue_interaktiv_cmd("custom", p, "Hallo", cwd=Path(self.tmp.name)),
                ["agent", "--dir", self.tmp.name, "--prompt", str(p)],
            )
            # Ohne explizites cwd bleibt der Ordner der Prompt-Datei.
            self.assertEqual(
                ki_provider.baue_interaktiv_cmd("custom", p, "Hallo"),
                ["agent", "--dir", str(p.parent), "--prompt", str(p)],
            )

        status = ki_provider.alle_agenten_status()
        self.assertEqual([s["id"] for s in status], list(ki_provider.MODI))

    def test_gemini_leeres_oder_fehler_envelope_wirft_fehler(self):
        self._set_ki(modus="gemini")
        for envelope in ({"response": ""}, {"response": None}, {"error": {"msg": "boom"}}):
            fake = mock.Mock(returncode=0, stdout=json.dumps(envelope).encode("utf-8"), stderr=b"")
            with mock.patch.object(ki_provider, "finde_cli", return_value="/usr/bin/gemini"), \
                 mock.patch.object(ki_provider.subprocess, "run", return_value=fake):
                with self.assertRaises(RuntimeError):
                    ki_provider.frage_json("Prüfe")

    def test_codex_uebergibt_kein_leeres_output_schema(self):
        self._set_ki(modus="codex")

        def fake_run(cmd, **kw):
            out_idx = cmd.index("-o") + 1
            Path(cmd[out_idx]).write_text('{"ok": true}', encoding="utf-8")
            self.assertNotIn("--output-schema", cmd)
            return mock.Mock(returncode=0, stdout=b"", stderr=b"")

        with mock.patch.object(ki_provider, "finde_cli", return_value="/usr/bin/codex"), \
             mock.patch.object(ki_provider.subprocess, "run", side_effect=fake_run):
            out = ki_provider.frage_json("Ohne Schema", schema={})
        self.assertEqual(out, {"ok": True})

    def test_custom_agent_info_prueft_cli_pfad(self):
        for cmd in ("", "[broken", "sicher-nicht-vorhandenes-binary-xyz"):
            self._set_ki(modus="custom", custom_cmd=cmd)
            info = ki_provider.agent_info("custom")
            self.assertFalse(info["installiert"])
            self.assertIsNone(info["cli_pfad"])

        self._set_ki(modus="custom", custom_cmd=f"{sys.executable} --version")
        info = ki_provider.agent_info("custom")
        self.assertTrue(info["installiert"])
        self.assertIsNotNone(info["cli_pfad"])

    def test_parse_custom_cmd_windows_quote_stripping_und_finde_werkzeug(self):
        raw = '"C:\\Program Files\\My Agent\\agent.exe" --flag \'wert mit leerzeichen\''
        with mock.patch.object(ki_provider.os, "name", "nt"):
            teile = ki_provider._parse_custom_cmd(raw)
        self.assertEqual(
            teile,
            [r"C:\Program Files\My Agent\agent.exe", "--flag", "wert mit leerzeichen"],
        )

        self._set_ki(modus="custom", custom_cmd="mein-agent --prompt {prompt_file}")
        fake = mock.Mock(returncode=0, stdout=b'{"resolved": true}', stderr=b"")
        with mock.patch.object(ki_provider.plattform, "finde_werkzeug", return_value="/opt/bin/mein-agent") as fw, \
             mock.patch.object(ki_provider.subprocess, "run", return_value=fake) as run:
            out = ki_provider.frage_json("Test")
        self.assertEqual(out, {"resolved": True})
        fw.assert_called_once_with("mein-agent")
        self.assertEqual(run.call_args.args[0][0], "/opt/bin/mein-agent")

    def test_datei_json_handoff_vermeidet_ocr_und_nutzt_relativen_pfad(self):
        self._set_ki(modus="handoff")
        pdf = Path(self.tmp.name) / "zeugnis.pdf"
        pdf.write_bytes(b"%PDF-1.4")
        with mock.patch("cv_editor.dokument_text") as doc_text, \
             self.assertRaises(ki_provider.HandoffErforderlich) as ctx:
            ki_provider.datei_json(pdf, "Analysiere {DATEI}\n{TEXT}", {"type": "object"})
        doc_text.assert_not_called()
        err = ctx.exception
        self.assertIn("zeugnis.pdf", err.prompt)
        self.assertIsNotNone(err.prompt_datei)
        self.assertTrue(err.prompt_datei.exists())


if __name__ == "__main__":
    unittest.main()
