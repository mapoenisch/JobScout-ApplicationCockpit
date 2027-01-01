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
