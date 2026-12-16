"""Sicherheits-Härtung im CV-Editor: ReDoS, Pfade, Dateinamen."""
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cv_editor as cv  # noqa: E402


class CvEditorSicherheitTest(unittest.TestCase):
    def test_md_zu_html_bleibt_bei_pathologischem_input_schnell(self):
        start = time.time()
        html = cv._md_zu_html("[[" * 20000 + "\n" + " " * 20000 + "\n- x\n" + "#" * 20000)
        self.assertLess(time.time() - start, 2.0)
        self.assertIn("<li>x</li>", html)

    def test_sicherer_name_bleibt_im_ordner(self):
        with tempfile.TemporaryDirectory() as tmp:
            basis = Path(tmp).resolve()
            name = cv._sicherer_name("../../etc/passwd", ".pdf", Path(tmp))
            ziel = (basis / name).resolve()
            self.assertTrue(ziel.is_relative_to(basis))
            self.assertEqual(ziel.parent, basis)

    def test_seiten_lehnt_pfade_ausserhalb_von_projekt_und_temp_ab(self):
        with self.assertRaises(ValueError):
            cv._seiten(Path("/etc/hosts"))

    def test_seiten_erlaubt_temporaere_pdfs(self):
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "x.pdf"
            pdf.write_bytes(b"%PDF-1.4 /Type /Page /Type /Page /Type /Pages")
            self.assertEqual(cv._seiten(pdf), 2)

    def test_drucke_lehnt_unsicheren_namen_ab(self):
        with self.assertRaises(ValueError):
            cv._drucke("/bin/echo", "<html></html>", Path("/tmp/x;rm -rf.pdf"))

    def test_sicher_in_lehnt_ausbruch_und_nachbarordner_ab(self):
        with tempfile.TemporaryDirectory() as tmp:
            basis = Path(tmp) / "a"
            basis.mkdir()
            for boese in (f"{basis}/../x", f"{tmp}/ab/x", str(basis), "/etc/hosts"):
                with self.assertRaises(ValueError):
                    cv.sicher_in(boese, basis)
            self.assertEqual(cv.sicher_in(basis / "x", basis), basis.resolve() / "x")


if __name__ == "__main__":
    unittest.main()
