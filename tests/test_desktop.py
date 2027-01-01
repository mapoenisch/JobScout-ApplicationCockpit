"""Desktop-Start, Portwechsel und gebündelte Worker-Kommandos."""
import socket
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import jobscout_app
import plattform
from desktop.start import Einzelinstanz


class DesktopTest(unittest.TestCase):
    def test_gui_startfehler_ohne_callback_meldet_fehler_und_gibt_sperre_frei(self):
        import os
        import subprocess
        import sys

        # Eigener Prozess mit Zeitlimit, damit ein blockierter Start die Tests nicht anhält.
        code = """
import sys
from unittest.mock import MagicMock, patch
from desktop import start

webview = MagicMock()
webview.start.side_effect = RuntimeError("GUI-Start fehlgeschlagen")
with patch.dict(sys.modules, {"webview": webview}), patch.object(start.plattform, "desktop_fehler") as meldung:
    ergebnis = start.main()
    webview.start.assert_called_once()
    meldung.assert_called_once()
    if ergebnis != 1:
        raise AssertionError(ergebnis)
with start.Einzelinstanz(start.plattform.arbeits_ordner()) as erste:
    if not erste:
        raise AssertionError("Sperre nach GUI-Fehler noch belegt")
"""
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable, "-B", "-c", code], cwd=Path(__file__).parents[1],
                           env={**os.environ, "JOBSCOUT_DATA_DIR": tmp}, timeout=10, check=True)
            log = Path(tmp) / ".cockpit" / "server.log"
            self.assertIn("GUI-Start fehlgeschlagen", log.read_text(encoding="utf-8"))

    def test_zweitstart_signalisiert_und_sperre_wird_frei(self):
        with tempfile.TemporaryDirectory() as tmp:
            basis = Path(tmp)
            erste = Einzelinstanz(basis)
            with erste as startet:
                self.assertTrue(startet)
                with Einzelinstanz(basis) as zweitstart:
                    self.assertFalse(zweitstart)
                # Simuliert eine grobe Systemuhr wie auf den Windows-Runnern.
                import os
                os.utime(erste.aktivierung, ns=(1000000000, 1000000000))
                self.assertTrue(erste.fokus_angefordert())
                with Einzelinstanz(basis) as dritter_start:
                    self.assertFalse(dritter_start)
                os.utime(erste.aktivierung, ns=(1000000000, 1000000000))
                self.assertTrue(erste.fokus_angefordert())
                self.assertFalse(erste.fokus_angefordert())
            with Einzelinstanz(basis) as startet:
                self.assertTrue(startet)

    def test_belegter_port_wird_nur_im_desktop_modus_ersetzt(self):
        with tempfile.TemporaryDirectory() as tmp, socket.socket() as belegt:
            basis = Path(tmp)
            belegt.bind(("127.0.0.1", 0))
            belegt.listen()
            port = belegt.getsockname()[1]
            with patch.object(jobscout_app, "BASIS", basis), \
                    patch.object(jobscout_app, "LAUFZEIT_DIR", basis / ".cockpit"):
                with self.assertRaises(OSError):
                    jobscout_app.server_erstellen(port)
                with jobscout_app.server_erstellen(port, freier_port=True) as server:
                    self.assertNotEqual(server.server_port, port)
                    self.assertEqual(server.server_address[0], "127.0.0.1")
                    with jobscout_app.server_erstellen(server.server_port, freier_port=True) as zweiter:
                        self.assertNotEqual(zweiter.server_port, server.server_port)

    def test_gebuendelte_aufgaben_starten_mit_internem_worker(self):
        exe = Path(tempfile.gettempdir()) / "JobScout"
        skript = Path("job_scout.py")
        with patch.object(plattform.sys, "frozen", True, create=True), \
                patch.object(plattform.sys, "executable", str(exe)):
            with patch.object(plattform, "os_name", return_value="macos"):
                self.assertEqual(plattform.python_kommando("scout", skript),
                                 [str(exe), "--worker", "scout"])
            with patch.object(plattform, "os_name", return_value="windows"):
                self.assertEqual(plattform.python_kommando("render-cv", skript),
                                 [str(exe.with_name("JobScoutWorker.exe")), "--worker", "render-cv"])
            with self.assertRaises(ValueError):
                plattform.python_kommando("beliebig", skript)


if __name__ == "__main__":
    unittest.main()


class DatenwahlTest(unittest.TestCase):
    def test_import_neustart_und_rueckweg(self):
        from desktop import start
        with tempfile.TemporaryDirectory() as tmp:
            basis, quelle = Path(tmp) / "Desktop", Path(tmp) / "Alt"
            basis.mkdir()
            quelle.mkdir()
            (basis / "profil.json").write_text('{"name": "Bisher"}')
            (quelle / "bewerbungen_tracker.csv").write_text("Firma;Position\nTest;Einkauf\n")
            (quelle / "termine.json").write_text("[]")
            self.assertIsNone(start.uebernahme(basis, basis, quelle, lambda _: False))
            self.assertEqual(start.datenwahl(basis), basis)
            with patch.object(start.datenverwaltung, "migriere", side_effect=OSError("Voll")):
                with self.assertRaises(OSError):
                    start.uebernahme(basis, basis, quelle, lambda _: True)
            self.assertEqual(start.datenwahl(basis), basis)
            ziel = start.uebernahme(basis, basis, quelle, lambda text: "2 Dateien" in text)
            self.assertEqual((ziel / "termine.json").read_text(), "[]")
            start.merke_ordner(basis, ziel)
            self.assertEqual(start.datenwahl(basis), ziel)
            self.assertTrue(start.datenverwaltung.liste(basis))
            start.merke_ordner(basis, basis)
            self.assertEqual(start.datenwahl(basis), basis)
            self.assertTrue((quelle / "bewerbungen_tracker.csv").exists())
            self.assertTrue((basis / "profil.json").exists())
            with self.assertRaises(ValueError):
                start.bestand(basis, "../test")

    def test_leere_fremdordner_und_zu_wenig_platz(self):
        from desktop import start
        with tempfile.TemporaryDirectory() as tmp:
            basis, quelle = Path(tmp) / "App", Path(tmp) / "Fremd"
            basis.mkdir()
            quelle.mkdir()
            (quelle / "fremd.pdf").write_bytes(b"Test")
            with self.assertRaises(ValueError):
                start.uebernahme(basis, basis, quelle, lambda _: True)
            (quelle / "profil.json").write_text("{}")
            with patch("shutil.disk_usage") as platz:
                platz.return_value.free = 0
                with self.assertRaisesRegex(ValueError, "Speicherplatz"):
                    start.uebernahme(basis, basis, quelle, lambda _: True)
            self.assertEqual(list(basis.iterdir()), [])

    def test_startdialog_aktiviert_erst_nach_zweiter_bestaetigung(self):
        import threading
        from unittest.mock import Mock
        from desktop import start
        with tempfile.TemporaryDirectory() as tmp:
            basis, quelle = Path(tmp) / "Neu", Path(tmp) / "Alt"
            basis.mkdir()
            quelle.mkdir()
            (quelle / "bewerbungen_tracker.csv").write_text("Firma;Position\nTest;Verkauf\n")
            fenster = Mock()
            fenster.create_file_dialog.return_value = [str(quelle)]
            fenster.evaluate_js.side_effect = lambda js: "import" if js.startswith("document.body.dataset") else None
            def bestaetigen(titel, inhalt):
                self.assertEqual(start.datenwahl(basis), basis)
                return True
            fenster.create_confirmation_dialog.side_effect = bestaetigen
            ziel = start.auswahlfenster(fenster, Mock(), basis, basis, threading.Event())
            self.assertEqual(fenster.create_confirmation_dialog.call_count, 2)
            self.assertEqual(start.datenwahl(basis), ziel)
            self.assertEqual((ziel / "bewerbungen_tracker.csv").read_bytes(),
                             (quelle / "bewerbungen_tracker.csv").read_bytes())

    def test_paketbau_wiederholt_nur_belegtes_laufwerk(self):
        import subprocess
        from desktop import build
        belegt = subprocess.CompletedProcess(["hdiutil"], 1, stderr="Resource busy")
        fertig = subprocess.CompletedProcess(["hdiutil"], 0)
        fehler = subprocess.CompletedProcess(["hdiutil"], 1, stderr="No space left")
        with patch.object(build.subprocess, "run", side_effect=[belegt, fertig, fehler]) as run, \
                patch.object(build.time, "sleep") as pause, patch("sys.stderr"):
            build.erstelle_dmg(Path("Test"), Path("Test.dmg"))
            pause.assert_called_once_with(1)
            with self.assertRaises(subprocess.CalledProcessError):
                build.erstelle_dmg(Path("Test"), Path("Test.dmg"))
            self.assertEqual(run.call_count, 3)
