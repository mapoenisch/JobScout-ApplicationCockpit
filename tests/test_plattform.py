"""Tests für den Cross-Platform-Adapter plattform.py."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import plattform  # noqa: E402


class PlattformTest(unittest.TestCase):
    def test_os_name_abbildung(self):
        for plat, erwartet in (
            ("darwin", "macos"),
            ("win32", "windows"),
            ("cygwin", "windows"),
            ("linux", "linux"),
            ("freebsd14", "linux"),
        ):
            with mock.patch.object(sys, "platform", plat):
                self.assertEqual(plattform.os_name(), erwartet)

    def test_erweitere_env_nutzt_os_pathsep_und_windows_pfade(self):
        basis_env = {
            "PATH": r"C:\Windows\System32",
            "LOCALAPPDATA": r"C:\Users\Test\AppData\Local",
            "APPDATA": r"C:\Users\Test\AppData\Roaming",
        }
        with mock.patch.object(sys, "platform", "win32"), \
                mock.patch.object(os, "pathsep", ";"):
            env = plattform.erweitere_env(basis_env)
        teile = env["PATH"].split(";")
        self.assertIn(r"C:\Users\Test\AppData\Local\Programs\Ollama", teile)
        self.assertIn(r"C:\Users\Test\AppData\Roaming\npm", teile)
        self.assertIn(r"C:\Windows\System32", teile)
        # Kein ":" als Trenner vor einem Windows-Pfad
        self.assertNotIn(":C:\\", env["PATH"])
        # Original-Dict wird nicht mutiert
        self.assertEqual(basis_env["PATH"], r"C:\Windows\System32")

    @unittest.skipIf(sys.platform == "win32",
                     "simuliert POSIX-Pfadsemantik, die es unter Windows nicht gibt")
    def test_erweitere_env_macos_und_linux(self):
        with mock.patch.object(sys, "platform", "darwin"), \
                mock.patch.object(os, "pathsep", ":"):
            env = plattform.erweitere_env({"PATH": "/usr/bin"})
        teile = env["PATH"].split(":")
        self.assertIn("/opt/homebrew/bin", teile)
        self.assertIn("/usr/local/bin", teile)
        self.assertIn(str(Path.home() / ".local" / "bin"), teile)
        self.assertIn("/usr/bin", teile)

        with mock.patch.object(sys, "platform", "linux"), \
                mock.patch.object(os, "pathsep", ":"):
            env = plattform.erweitere_env({"PATH": "/usr/bin"})
        teile = env["PATH"].split(":")
        self.assertNotIn("/opt/homebrew/bin", teile)
        self.assertIn("/usr/local/bin", teile)
        self.assertIn(str(Path.home() / ".local" / "bin"), teile)

    def test_finde_werkzeug_nutzt_which_und_extra(self):
        with mock.patch.object(plattform.shutil, "which", return_value="/usr/bin/foo"):
            self.assertEqual(plattform.finde_werkzeug("foo", ["/extra/foo"]), "/usr/bin/foo")

        with tempfile.TemporaryDirectory() as tmp:
            extra = Path(tmp) / "foo"
            extra.write_text("x", encoding="utf-8")
            with mock.patch.object(plattform.shutil, "which", return_value=None):
                self.assertEqual(plattform.finde_werkzeug("foo", [str(extra)]), str(extra))
                self.assertIsNone(plattform.finde_werkzeug("foo", [str(Path(tmp) / "nein")]))

    def test_finde_chrome_alle_plattformen(self):
        mac_chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
        with mock.patch.object(sys, "platform", "darwin"), \
                mock.patch.object(plattform.shutil, "which", return_value=None), \
                mock.patch.object(Path, "exists", lambda self: self == Path(mac_chrome)):
            self.assertEqual(plattform.finde_chrome(), mac_chrome)

        win_env = {
            "ProgramFiles": r"C:\Program Files",
            "ProgramFiles(x86)": r"C:\Program Files (x86)",
            "LOCALAPPDATA": r"C:\Users\Test\AppData\Local",
        }
        win_edge = str(Path(r"C:\Program Files (x86)") / "Microsoft" / "Edge" / "Application" / "msedge.exe")
        with mock.patch.object(sys, "platform", "win32"), \
                mock.patch.dict(os.environ, win_env, clear=False), \
                mock.patch.object(plattform.shutil, "which", return_value=None), \
                mock.patch.object(Path, "exists", lambda self: str(self) == win_edge):
            self.assertEqual(plattform.finde_chrome(), win_edge)

        win_local = str(Path(r"C:\Users\Test\AppData\Local") / "Google" / "Chrome" / "Application" / "chrome.exe")
        with mock.patch.object(sys, "platform", "win32"), \
                mock.patch.dict(os.environ, win_env, clear=False), \
                mock.patch.object(plattform.shutil, "which", return_value=None), \
                mock.patch.object(Path, "exists", lambda self: str(self) == win_local):
            self.assertEqual(plattform.finde_chrome(), win_local)

        with mock.patch.object(sys, "platform", "linux"), \
                mock.patch.object(plattform.shutil, "which",
                                  side_effect=lambda name: "/usr/bin/chromium" if name == "chromium" else None):
            self.assertEqual(plattform.finde_chrome(), "/usr/bin/chromium")

    def test_finde_python_venv_windows_und_posix(self):
        with tempfile.TemporaryDirectory() as tmp:
            basis = Path(tmp)
            win_py = basis / ".venv" / "Scripts" / "python.exe"
            posix_py = basis / ".venv" / "bin" / "python3"
            with mock.patch.object(sys, "platform", "win32"), \
                    mock.patch.object(Path, "exists", lambda self: self == win_py):
                self.assertEqual(plattform.finde_python_venv(basis), str(win_py))

            with mock.patch.object(sys, "platform", "linux"), \
                    mock.patch.object(Path, "exists", lambda self: self == posix_py):
                self.assertEqual(plattform.finde_python_venv(basis), str(posix_py))

            with mock.patch.object(sys, "platform", "darwin"), \
                    mock.patch.object(Path, "exists", return_value=False):
                self.assertEqual(plattform.finde_python_venv(basis), sys.executable)

    def test_pfad_in_windows_gross_klein_und_traversal(self):
        def fake_realpath(p):
            s = str(p).replace("/", "\\")
            if "..\\" in s:
                return r"C:\Windows\win.ini"
            return s

        with mock.patch.object(os.path, "realpath", side_effect=fake_realpath), \
                mock.patch.object(os.path, "normcase", side_effect=lambda s: str(s).lower()), \
                mock.patch.object(os.path, "join",
                                  side_effect=lambda a, b="": a if b == "" and a.endswith("\\") else f"{a}\\{b}"):
            ergebnis = plattform.pfad_in(r"C:\Basis\a.pdf", r"c:\basis")
            self.assertEqual(str(ergebnis), r"C:\Basis\a.pdf")

            with self.assertRaises(ValueError):
                plattform.pfad_in(r"C:\Basis\..\..\Windows\win.ini", r"c:\basis")

    def test_pfad_in_posix_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            basis = Path(tmp) / "a"
            basis.mkdir()
            for boese in (f"{basis}/../x", f"{tmp}/ab/x", str(basis), "/etc/hosts"):
                with self.assertRaises(ValueError):
                    plattform.pfad_in(boese, basis)
            self.assertEqual(plattform.pfad_in(basis / "x", basis), basis.resolve() / "x")

    def test_oeffne_pfad_pro_os(self):
        ziel = Path("/tmp/test_datei.pdf")

        with mock.patch.object(sys, "platform", "darwin"), \
                mock.patch.object(plattform.subprocess, "run") as run:
            r = plattform.oeffne_pfad(ziel, im_ordner=False)
            self.assertTrue(r["ok"])
            run.assert_called_once_with(["open", str(ziel)], check=True)

        with mock.patch.object(sys, "platform", "darwin"), \
                mock.patch.object(plattform.subprocess, "run") as run:
            r = plattform.oeffne_pfad(ziel, im_ordner=True)
            self.assertTrue(r["ok"])
            run.assert_called_once_with(["open", "-R", str(ziel)], check=True)

        with mock.patch.object(sys, "platform", "win32"), \
                mock.patch.object(os, "startfile", create=True) as startfile:
            r = plattform.oeffne_pfad(ziel, im_ordner=False)
            self.assertTrue(r["ok"])
            startfile.assert_called_once_with(str(ziel))

        with mock.patch.object(sys, "platform", "win32"), \
                mock.patch.object(plattform.subprocess, "run") as run:
            r = plattform.oeffne_pfad(ziel, im_ordner=True)
            self.assertTrue(r["ok"])
            run.assert_called_once_with(["explorer", f"/select,{ziel}"], check=False)

        with mock.patch.object(sys, "platform", "win32"), \
                tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(plattform.subprocess, "run") as run:
            ordner = Path(tmp)
            r = plattform.oeffne_pfad(ordner, im_ordner=True)
            self.assertTrue(r["ok"])
            run.assert_called_once_with(["explorer", str(ordner)], check=False)

        with mock.patch.object(sys, "platform", "linux"), \
                mock.patch.object(plattform.subprocess, "run") as run:
            r = plattform.oeffne_pfad(ziel, im_ordner=False)
            self.assertTrue(r["ok"])
            run.assert_called_once_with(["xdg-open", str(ziel)], check=True)

        with mock.patch.object(sys, "platform", "linux"), \
                mock.patch.object(plattform.subprocess, "run") as run:
            r = plattform.oeffne_pfad(ziel, im_ordner=True)
            self.assertTrue(r["ok"])
            run.assert_called_once_with(["xdg-open", str(ziel.parent)], check=True)

    def test_oeffne_im_terminal_ohne_gui_liefert_befehl(self):
        with mock.patch.object(sys, "platform", "linux"), \
                mock.patch.object(plattform.shutil, "which", return_value=None):
            self.assertIsNone(plattform.verfuegbares_terminal())
            r = plattform.oeffne_im_terminal(
                ["bash", "script.sh"], Path("/tmp"), prompt_datei=Path("/tmp/p.txt")
            )
        self.assertTrue(r["ok"])
        self.assertFalse(r["gestartet"])
        self.assertIn("script.sh", r["befehl"])
        self.assertEqual(r["prompt_datei"], str(Path("/tmp/p.txt")))

    def test_oeffne_im_terminal_macos_osascript(self):
        with mock.patch.object(sys, "platform", "darwin"), \
                mock.patch.object(plattform.subprocess, "run") as run:
            r = plattform.oeffne_im_terminal(["claude", "Hallo Welt"], Path("/tmp/projekt"))
        self.assertEqual(r, {"ok": True, "gestartet": True, "terminal": "Terminal"})
        self.assertEqual(run.call_count, 2)
        erster = run.call_args_list[0].args[0]
        self.assertEqual(erster[0], "osascript")
        self.assertIn("do script", erster[2])
        self.assertIn("claude", erster[2])
        self.assertEqual(run.call_args_list[1].args[0], ["osascript", "-e", 'tell application "Terminal" to activate'])

    def test_oeffne_im_terminal_windows_wt_und_cmd_sicher(self):
        cwd = Path("/tmp/projekt")
        with mock.patch.object(sys, "platform", "win32"), \
                mock.patch.object(plattform.shutil, "which", side_effect=lambda n: r"C:\wt.exe" if n == "wt" else None), \
                mock.patch.object(plattform.subprocess, "Popen") as popen:
            r = plattform.oeffne_im_terminal(["codex", "Lies Datei"], cwd)
        self.assertEqual(r, {"ok": True, "gestartet": True, "terminal": "wt"})
        popen.assert_called_once_with(["wt", "-d", str(cwd), "codex", "Lies Datei"])

        # wt mit ";" darf nicht direkt ausgeführt werden
        prompt_datei = Path("/tmp/p.txt")
        with mock.patch.object(sys, "platform", "win32"), \
                mock.patch.object(plattform.shutil, "which", side_effect=lambda n: r"C:\wt.exe" if n == "wt" else None), \
                mock.patch.object(plattform.subprocess, "Popen") as popen:
            r = plattform.oeffne_im_terminal(["codex", "Hallo ; calc.exe"], cwd, prompt_datei=prompt_datei)
        popen.assert_not_called()
        self.assertTrue(r["ok"])
        self.assertFalse(r["gestartet"])
        self.assertEqual(r["prompt_datei"], str(prompt_datei))

        # cmd ohne Metazeichen startet sicher
        with mock.patch.object(sys, "platform", "win32"), \
                mock.patch.object(plattform.shutil, "which", return_value=None), \
                mock.patch.object(plattform.subprocess, "Popen") as popen:
            r = plattform.oeffne_im_terminal(["codex", "Lies Datei"], cwd)
        self.assertEqual(r, {"ok": True, "gestartet": True, "terminal": "cmd"})
        popen.assert_called_once()
        self.assertEqual(popen.call_args.args[0], ["cmd", "/c", "start", "", "/D", str(cwd), "codex", "Lies Datei"])
        self.assertIn("creationflags", popen.call_args.kwargs)

        # cmd mit Metazeichen oder Zeilenumbruch fällt sicher auf gestartet=False zurück
        for boese in ("a & b", "a | b", "a^b", "%COMSPEC%", "zeile1\nzeile2", "a;b"):
            with self.subTest(arg=boese), \
                    mock.patch.object(sys, "platform", "win32"), \
                    mock.patch.object(plattform.shutil, "which", return_value=None), \
                    mock.patch.object(plattform.subprocess, "Popen") as popen:
                r = plattform.oeffne_im_terminal(["codex", boese], cwd, prompt_datei=prompt_datei)
            popen.assert_not_called()
            self.assertTrue(r["ok"])
            self.assertFalse(r["gestartet"])
            self.assertEqual(r["prompt_datei"], str(prompt_datei))

    def test_oeffne_im_terminal_linux_gui(self):
        cwd = Path("/tmp/projekt")
        with mock.patch.object(sys, "platform", "linux"), \
                mock.patch.object(plattform.shutil, "which",
                                  side_effect=lambda n: "/usr/bin/gnome-terminal" if n == "gnome-terminal" else None), \
                mock.patch.object(plattform.subprocess, "Popen") as popen:
            r = plattform.oeffne_im_terminal(["codex", "Start"], cwd)
        self.assertEqual(r, {"ok": True, "gestartet": True, "terminal": "gnome-terminal"})
        popen.assert_called_once_with(
            ["gnome-terminal", f"--working-directory={cwd}", "--", "codex", "Start"],
            cwd=str(cwd),
            start_new_session=True,
        )

        with mock.patch.object(sys, "platform", "linux"), \
                mock.patch.object(plattform.shutil, "which",
                                  side_effect=lambda n: "/usr/bin/x-terminal-emulator" if n == "x-terminal-emulator" else None), \
                mock.patch.object(plattform.subprocess, "Popen") as popen:
            r = plattform.oeffne_im_terminal(["codex", "Start"], cwd)
        self.assertEqual(r, {"ok": True, "gestartet": True, "terminal": "x-terminal-emulator"})
        popen.assert_called_once_with(
            ["x-terminal-emulator", "-e", "codex", "Start"],
            cwd=str(cwd),
            start_new_session=True,
        )

    def test_benachrichtige_escaped_anfuehrungszeichen_und_linux_notify_send(self):
        with mock.patch.object(sys, "platform", "darwin"), \
                mock.patch.object(plattform.subprocess, "run") as run:
            plattform.benachrichtige('Job "A" \\ B', 'Text "mit" Anführungszeichen')
        run.assert_called_once()
        cmd = run.call_args.args[0]
        self.assertEqual(cmd[0], "osascript")
        self.assertIn(r'\"A\" \\ B', cmd[2])
        self.assertIn(r'\"mit\"', cmd[2])

        with mock.patch.object(sys, "platform", "linux"), \
                mock.patch.object(plattform.shutil, "which", return_value="/usr/bin/notify-send"), \
                mock.patch.object(plattform.subprocess, "run") as run:
            plattform.benachrichtige("Titel", "Nachricht")
        run.assert_called_once_with(
            ["/usr/bin/notify-send", "Titel", "Nachricht"],
            check=False, capture_output=True, timeout=10,
        )

        with mock.patch.object(sys, "platform", "win32"), \
                mock.patch.object(plattform.subprocess, "run") as run:
            plattform.benachrichtige("Titel", "Nachricht")
        run.assert_not_called()

    def test_hinweis_install(self):
        with mock.patch.object(sys, "platform", "darwin"):
            self.assertIn("brew", plattform.hinweis_install("poppler"))
        with mock.patch.object(sys, "platform", "linux"):
            self.assertIn("apt", plattform.hinweis_install("poppler"))
        with mock.patch.object(sys, "platform", "win32"):
            self.assertIn("winget", plattform.hinweis_install("poppler"))

    def test_starte_ollama_prozess_pro_os(self):
        with mock.patch.object(sys, "platform", "darwin"), \
                mock.patch.object(Path, "exists", return_value=True), \
                mock.patch.object(plattform.subprocess, "run") as run:
            self.assertTrue(plattform.starte_ollama_prozess(None))
            run.assert_called_once_with(["open", "-a", "Ollama"], check=False)

        with mock.patch.object(sys, "platform", "win32"), \
                mock.patch.object(plattform.subprocess, "Popen") as popen:
            self.assertTrue(plattform.starte_ollama_prozess(r"C:\Ollama\ollama.exe"))
            popen.assert_called_once()
            self.assertIn("creationflags", popen.call_args.kwargs)

        with mock.patch.object(sys, "platform", "linux"), \
                mock.patch.object(plattform.subprocess, "Popen") as popen:
            self.assertTrue(plattform.starte_ollama_prozess("/usr/local/bin/ollama"))
            popen.assert_called_once()
            self.assertTrue(popen.call_args.kwargs.get("start_new_session"))

        with mock.patch.object(sys, "platform", "linux"), \
                mock.patch.object(Path, "exists", return_value=False):
            self.assertFalse(plattform.starte_ollama_prozess(None))


if __name__ == "__main__":
    unittest.main()
