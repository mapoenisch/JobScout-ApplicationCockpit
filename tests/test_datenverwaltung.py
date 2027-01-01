"""Prüfungen der getrennten Datenbasis und lokalen Sicherungen."""
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import datenverwaltung as dv
import plattform


class DatenpfadeTest(unittest.TestCase):
    def test_plattformpfade(self):
        with tempfile.TemporaryDirectory() as tmp:
            basis = Path(tmp).resolve()
            self.pruefe_plattformpfade(basis)

    def pruefe_plattformpfade(self, basis):
        home, roaming, share = basis / "home", basis / "roaming", basis / "share"
        with patch.object(Path, "home", return_value=home), \
                patch.dict(os.environ, {"APPDATA": str(roaming), "XDG_DATA_HOME": str(share)}):
            for system, erwartet in (
                    ("macos", home / "Library" / "Application Support" / "JobScout"),
                    ("windows", roaming / "JobScout"),
                    ("linux", share / "jobscout")):
                with self.subTest(system=system), patch.object(plattform, "os_name", return_value=system):
                    self.assertEqual(plattform.daten_ordner(), erwartet)

    def test_projektstandard_und_expliziter_ordner(self):
        with patch.dict(os.environ, {"JOBSCOUT_DATA_DIR": ""}):
            self.assertEqual(plattform.arbeits_ordner(), plattform.programm_ordner())
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"JOBSCOUT_DATA_DIR": tmp}):
            self.assertEqual(plattform.arbeits_ordner(), Path(tmp).resolve())

    def test_module_nutzen_getrennte_datenbasis(self):
        with tempfile.TemporaryDirectory() as tmp:
            code = """
import plattform, jobscout_app as app, job_scout as js, skill_radar, begriffe
import cv_editor, cv_formulieren, interview_coach, pipeline_log, praeferenzen, stellen_import
from pathlib import Path
data = plattform.arbeits_ordner()
programm = plattform.programm_ordner()
assert data != programm
for datei in (app.TRACKER_PFAD, js.DB_PFAD, skill_radar.REPORT_PFAD,
              begriffe.EIGEN_PFAD, cv_editor.LEBENSLAUF_PFAD, cv_formulieren.ORDNER,
              interview_coach.TRACKER_PFAD, pipeline_log.LOG_PFAD,
              praeferenzen.PFAD, stellen_import.EIGENE_PFAD):
    assert Path(datei).parent == data, datei
assert app.APP_DIR == programm / 'app'
assert app.TASKS['scout']['cmd'][1] == str(programm / 'job_scout.py')
assert begriffe.DATEN_PFAD.parent == programm / 'daten'
assert cv_formulieren.SKILL_DIR.is_dir()
assert interview_coach.SKILL_DIR.is_dir()
"""
            subprocess.run([sys.executable, "-c", code], check=True,
                           cwd=plattform.programm_ordner(),
                           env={**os.environ, "JOBSCOUT_DATA_DIR": tmp})


class DatensicherungTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.wurzel = Path(tmp.name).resolve()
        self.basis = self.wurzel / "quelle"
        self.basis.mkdir()
        (self.basis / "profil.json").write_text('{"name":"Test"}', encoding="utf-8")
        (self.basis / "bewerbungen").mkdir()
        (self.basis / "bewerbungen" / "Bewerbung.pdf").write_bytes(b"PDF-Testdaten")
        (self.basis / "unterlagen").mkdir()
        (self.basis / "jobscout_app.py").write_text("# Programm", encoding="utf-8")
        with sqlite3.connect(self.basis / "jobs_gesehen.db") as con:
            con.execute("CREATE TABLE test (wert TEXT)")
            con.execute("INSERT INTO test VALUES ('Stelle')")
        con.close()

    def test_migration_prueft_alle_dateien_und_erhaelt_quelle(self):
        ziel = self.wurzel / "ziel"
        info = dv.migriere(self.basis, ziel)
        self.assertEqual(info["dateien"], 3)
        self.assertEqual(dv._inhalt(self.basis), dv._inhalt(ziel))
        self.assertFalse((ziel / "jobscout_app.py").exists())
        self.assertTrue((ziel / "unterlagen").is_dir())
        with sqlite3.connect(ziel / "jobs_gesehen.db") as con:
            self.assertEqual(con.execute("SELECT wert FROM test").fetchall(), [("Stelle",)])
        con.close()
        with self.assertRaises(ValueError):
            dv.migriere(self.basis, ziel)
        self.assertTrue((self.basis / "profil.json").exists())

    def test_wiederherstellung_und_sicherheitskopie(self):
        laufzeit = self.basis / ".cockpit"
        laufzeit.mkdir()
        (laufzeit / "einrichtung.json").write_text("{}", encoding="utf-8")
        logfile = laufzeit / "server.log"
        logfile.write_text("alter Logstand", encoding="utf-8")
        alt = dv._inhalt(self.basis)
        info = dv.sichern(self.basis)
        (self.basis / "profil.json").write_text('{"name":"Neu"}', encoding="utf-8")
        (self.basis / "termine.json").write_text("{}", encoding="utf-8")
        (self.basis / "bewerbungen" / "Neu.pdf").write_bytes(b"neu")
        (laufzeit / "einrichtung.json").write_text('{"fertig":true}', encoding="utf-8")
        logfile.write_text("neuer Logstand", encoding="utf-8")
        neu = dv._inhalt(self.basis)
        ergebnis = dv.wiederherstellen(self.basis, info["id"])
        self.assertEqual(dv._inhalt(self.basis), alt)
        self.assertEqual(logfile.read_text(encoding="utf-8"), "neuer Logstand")
        self.assertEqual((self.basis / "jobscout_app.py").read_text(encoding="utf-8"), "# Programm")
        sicherung = self.basis / dv.SICHERUNGEN / ergebnis["sicherheitskopie"]["id"] / "daten"
        self.assertEqual(dv._inhalt(sicherung), neu)
        self.assertEqual(len(dv.liste(self.basis)), 2)

    def test_beschaedigte_sicherung_und_fremde_pfade(self):
        info = dv.sichern(self.basis)
        profil = self.basis / dv.SICHERUNGEN / info["id"] / "daten" / "profil.json"
        profil.write_text("kaputt", encoding="utf-8")
        vorher = dv._inhalt(self.basis)
        for kennung in (info["id"], "../quelle", str(self.basis), "20000101-000000-00000000"):
            with self.assertRaises(ValueError):
                dv.wiederherstellen(self.basis, kennung)
        self.assertEqual(dv._inhalt(self.basis), vorher)

    def test_versionswechsel_sichert_einmal(self):
        self.assertIsNotNone(dv.vor_versionswechsel(self.basis, "1"))
        self.assertIsNone(dv.vor_versionswechsel(self.basis, "1"))
        self.assertIsNotNone(dv.vor_versionswechsel(self.basis, "2"))
        self.assertEqual(len(dv.liste(self.basis)), 2)

    def test_kopierfehler_veroeffentlicht_kein_ziel(self):
        ziel = self.wurzel / "ziel"
        with patch.object(dv.shutil, "copy2", side_effect=OSError("Fehler")):
            with self.assertRaises(OSError):
                dv.migriere(self.basis, ziel)
        self.assertFalse(ziel.exists())
        self.assertTrue((self.basis / "profil.json").exists())

    def test_wiederherstellung_rollt_dateisystemfehler_zurueck(self):
        info = dv.sichern(self.basis)
        (self.basis / "profil.json").write_text('{"name":"Aktuell"}', encoding="utf-8")
        vorher = dv._inhalt(self.basis)
        original = Path.rename

        def rename(pfad, ziel):
            if pfad.parent.name == "neu" and pfad.name == "jobs_gesehen.db":
                raise OSError("Datei gesperrt")
            return original(pfad, ziel)

        with patch.object(Path, "rename", rename), self.assertRaises(OSError):
            dv.wiederherstellen(self.basis, info["id"])
        self.assertEqual(dv._inhalt(self.basis), vorher)
        self.assertEqual(len(dv.liste(self.basis)), 2)


class TrackerUmstiegTest(unittest.TestCase):
    def test_externe_update_kopie_schuetzt_vor_leerstart(self):
        with tempfile.TemporaryDirectory() as tmp:
            basis = Path(tmp) / "Projekt"
            basis.mkdir()
            ziel = Path(tmp) / "Eigene Kopie ä"
            tracker = basis / "bewerbungen_tracker.csv"
            vor = 'Firma;Notizen\nTest;"Grüße; Test\nZeile 2"\n'.encode("utf-8-sig")
            tracker.write_bytes(vor)
            with patch.object(sys, "argv", ["datenverwaltung.py", "update-kopie",
                                           "--quelle", str(basis), "--ziel", str(ziel)]), \
                    patch("builtins.print"):
                dv.main()
            self.assertFalse(dv.tracker_unsicher(basis))
            tracker.unlink()
            self.assertTrue(dv.tracker_unsicher(basis))
            self.assertIn(str(ziel.resolve()), dv.tracker_hinweis(basis))
            code = """
import jobscout_app as app
try:
    app.tracker_aktion({"aktion": "neu", "Firma": "Neu"})
except ValueError as exc:
    assert "Update-Kopie" in str(exc), exc
else:
    raise AssertionError("Leerer Tracker angelegt")
"""
            subprocess.run([sys.executable, "-c", code], cwd=Path(__file__).parents[1],
                           env={**os.environ, "JOBSCOUT_DATA_DIR": str(basis)}, check=True)
            self.assertFalse(tracker.exists())
            self.assertEqual((ziel / tracker.name).read_bytes(), vor)
            tracker.write_bytes(vor)
            self.assertFalse(dv.tracker_hinweis(basis))

    def test_tracker_uebergang(self):
        with tempfile.TemporaryDirectory() as tmp:
            quelle = Path(tmp) / "Projekt"
            quelle.mkdir()
            tracker = quelle / "bewerbungen_tracker.csv"
            self.assertFalse(dv.tracker_unsicher(quelle))
            tracker.write_text('Firma;Notizen\nTest;"Grüße; Test\nZeile 2"\n', encoding="utf-8-sig")
            kopie = dv.update_ziel(quelle)
            dv.migriere(quelle, kopie)
            self.assertEqual((kopie / tracker.name).read_bytes(), tracker.read_bytes())
            with self.assertRaises(ValueError):
                dv.migriere(quelle, kopie)
            dv.sichern(quelle)
            tracker.unlink()
            self.assertTrue(dv.tracker_unsicher(quelle))

    def test_unvollstaendiges_manifest_wird_verstaendlich_gemeldet(self):
        with tempfile.TemporaryDirectory() as tmp:
            basis = Path(tmp)
            tracker = basis / "bewerbungen_tracker.csv"
            tracker.write_text("Firma;Position\nTest;Einkauf\n", encoding="utf-8")
            kennung = dv.sichern(basis)["id"]
            manifest = basis / dv.SICHERUNGEN / kennung / "manifest.json"
            daten = json.loads(manifest.read_text(encoding="utf-8"))
            del daten["inhalt"]
            manifest.write_text(json.dumps(daten), encoding="utf-8")
            tracker.unlink()
            self.assertTrue(dv.tracker_unsicher(basis))
            with self.assertRaisesRegex(ValueError, "unvollständig.*" + kennung):
                dv.wiederherstellen(basis, kennung)
            self.assertEqual([s["id"] for s in dv.liste(basis)], [kennung])

    def test_beschaedigter_tracker_laesst_sich_ueber_die_api_wiederherstellen(self):
        code = """
import json, threading, urllib.request
import jobscout_app as app, datenverwaltung as dv
from http.server import ThreadingHTTPServer
app.speichere_tracker([{"Firma": "Test", "Position": "Einkauf"}])
gut = app.TRACKER_PFAD.read_bytes()
kennung = dv.sichern(app.BASIS)["id"]
app.TRACKER_PFAD.write_bytes(b"Firma;Position\\nM\\xfcller;Einkauf\\n")
server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
def abruf(daten=None):
    anfrage = urllib.request.Request(
        f"http://127.0.0.1:{server.server_port}/api/datensicherung",
        data=None if daten is None else json.dumps(daten).encode(),
        headers={"Content-Type": "application/json", "X-JobScout": "1"})
    with urllib.request.urlopen(anfrage) as antwort:
        return json.load(antwort)
stand = abruf()
assert stand["eintraege"] is None, stand
assert [s["id"] for s in stand["sicherungen"]] == [kennung], stand
abruf({"aktion": "wiederherstellen", "id": kennung, "bestaetigt": True})
assert app.TRACKER_PFAD.read_bytes() == gut
assert abruf()["eintraege"] == 1
server.shutdown()
"""
        with tempfile.TemporaryDirectory() as tmp:
            lauf = subprocess.run([sys.executable, "-c", code], cwd=Path(__file__).parents[1],
                                  env={**os.environ, "JOBSCOUT_DATA_DIR": tmp},
                                  capture_output=True, text=True)
            self.assertEqual(lauf.returncode, 0, lauf.stderr)

    def test_git_update_mit_und_ohne_lokale_aenderung(self):
        def git(pfad, *args, check=True):
            return subprocess.run(["git", "-C", str(pfad), *args], check=check,
                                  capture_output=True, text=True).returncode

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "alt"
            repo.mkdir()
            git(repo, "init", "-b", "master")
            name = "bewerbungen_tracker.csv"
            (repo / name).write_text("Firma;Position\nTest;Einkauf\n")
            git(repo, "add", name)
            git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "commit", "-m", "Altstand")
            for art in ("sauber", "bearbeitet"):
                git(repo, "clone", "--local", str(repo), str(repo.parent / art))
            (repo / ".gitignore").write_bytes((Path(__file__).parents[1] / ".gitignore").read_bytes())
            git(repo, "rm", "--cached", name)
            git(repo, "add", ".gitignore")
            git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "commit", "-m", "Umstellung")
            for art in ("sauber", "bearbeitet"):
                alt = repo.parent / art
                if art == "bearbeitet":
                    (alt / name).write_text("Firma;Position\nTest;Logistik\n")
                vor = (alt / name).read_bytes()
                ziel = dv.update_ziel(alt)
                dv.migriere(alt, ziel)
                code = git(alt, "pull", "--ff-only", check=False)
                self.assertEqual((ziel / name).read_bytes(), vor)
                if art == "bearbeitet":
                    self.assertNotEqual(code, 0)
                    self.assertEqual((alt / name).read_bytes(), vor)
                else:
                    self.assertEqual(code, 0)
                    self.assertFalse((alt / name).exists())
                    (alt / name).write_bytes(vor)
                    git(alt, "check-ignore", name, name + ".tmp")
                    self.assertEqual(subprocess.check_output(
                        ["git", "-C", str(alt), "status", "--short"]), b"")
