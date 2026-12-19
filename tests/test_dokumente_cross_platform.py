"""Teilauftrag A2: Word, OCR, PDF-Werkzeuge und Miniaturen ohne macOS-Zwang."""
import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cv_editor  # noqa: E402
import plattform  # noqa: E402
import unterlagen  # noqa: E402


def _min_docx_bytes(text: str = "Hallo <Welt>") -> bytes:
    """Erzeugt eine minimale gültige .docx-ZIP mit word/document.xml."""
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        "<w:body>"
        "<w:p>"
        f"<w:r><w:t>{text.replace('<', '&lt;').replace('>', '&gt;')}</w:t></w:r>"
        "<w:r><w:br/></w:r>"
        "<w:r><w:t>Zweite Zeile</w:t></w:r>"
        "</w:p>"
        "<w:tbl><w:tr>"
        "<w:tc><w:p><w:r><w:t>Spalte A</w:t></w:r></w:p></w:tc>"
        "<w:tc><w:p><w:r><w:t>Spalte B</w:t></w:r></w:p></w:tc>"
        "</w:tr></w:tbl>"
        "</w:body>"
        "</w:document>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", doc_xml.encode("utf-8"))
    return buf.getvalue()


class WordZuPdfCrossPlatformTest(unittest.TestCase):
    def test_word_zu_pdf_linux_nutzt_libreoffice(self):
        with tempfile.TemporaryDirectory() as tmp:
            quelle = Path(tmp) / "cv.docx"
            ziel = Path(tmp) / "out.pdf"
            quelle.write_bytes(_min_docx_bytes())
            aufrufe = []

            def fake_run(cmd, **kw):
                aufrufe.append(cmd)
                if "--outdir" in cmd:
                    outdir = Path(cmd[cmd.index("--outdir") + 1])
                    (outdir / f"{quelle.stem}.pdf").write_bytes(b"%PDF-1.4\n" + b"0" * 600)
                return mock.Mock(returncode=0, stdout=b"", stderr=b"")

            def fake_which(name):
                return "/usr/bin/soffice" if name == "soffice" else None

            with mock.patch.object(plattform, "os_name", return_value="linux"), \
                 mock.patch.object(cv_editor.shutil, "which", side_effect=fake_which), \
                 mock.patch.object(plattform.shutil, "which", side_effect=fake_which), \
                 mock.patch.object(cv_editor.subprocess, "run", side_effect=fake_run):
                cv_editor.word_zu_pdf(quelle, ziel)

            self.assertTrue(ziel.exists())
            self.assertGreater(ziel.stat().st_size, 500)
            self.assertEqual(len(aufrufe), 1)
            self.assertEqual(aufrufe[0][0], "/usr/bin/soffice")
            self.assertIn("--headless", aufrufe[0])
            self.assertIn("--convert-to", aufrufe[0])
            self.assertNotIn("osascript", str(aufrufe))
            self.assertNotIn("textutil", str(aufrufe))

    def test_word_zu_pdf_windows_docx_stdlib_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            quelle = Path(tmp) / "cv.docx"
            ziel = Path(tmp) / "out.pdf"
            quelle.write_bytes(_min_docx_bytes("Max <Muster>"))

            with mock.patch.object(plattform, "os_name", return_value="windows"), \
                 mock.patch.object(cv_editor.shutil, "which", return_value=None), \
                 mock.patch.object(plattform.shutil, "which", return_value=None), \
                 mock.patch.object(cv_editor, "_chrome", return_value=r"C:\Chrome\chrome.exe"), \
                 mock.patch.object(cv_editor, "_drucke") as drucke, \
                 mock.patch.object(cv_editor.subprocess, "run") as run_mock:
                cv_editor.word_zu_pdf(quelle, ziel)

            run_mock.assert_not_called()
            drucke.assert_called_once()
            html_arg = drucke.call_args[0][1]
            self.assertIn("Max &lt;Muster&gt;", html_arg)
            self.assertIn("<br>", html_arg)
            self.assertIn("Zweite Zeile", html_arg)
            self.assertIn("Spalte A", html_arg)
            self.assertIn("Spalte B", html_arg)
            self.assertIn("Liberation Sans", html_arg)

    def test_word_zu_pdf_doc_ohne_libreoffice_meldet_hinweis(self):
        with tempfile.TemporaryDirectory() as tmp:
            quelle = Path(tmp) / "alt.doc"
            ziel = Path(tmp) / "out.pdf"
            quelle.write_bytes(b"\xd0\xcf\x11\xe0\x00\x00")

            with mock.patch.object(plattform, "os_name", return_value="linux"), \
                 mock.patch.object(cv_editor.shutil, "which", return_value=None), \
                 mock.patch.object(plattform.shutil, "which", return_value=None), \
                 mock.patch.object(cv_editor, "_chrome", return_value="/usr/bin/chromium"), \
                 self.assertRaises(RuntimeError) as ctx:
                cv_editor.word_zu_pdf(quelle, ziel)

        msg = str(ctx.exception)
        self.assertIn("sudo apt install libreoffice", msg)
        self.assertIn(".docx", msg)


class OcrCrossPlatformTest(unittest.TestCase):
    def test_ocr_engine_macos_vision_und_fallback_tesseract(self):
        with mock.patch.object(plattform, "os_name", return_value="macos"), \
             mock.patch.object(Path, "exists", return_value=True), \
             mock.patch.object(cv_editor.shutil, "which",
                               side_effect=lambda n: "/usr/bin/swift" if n == "swift" else None):
            self.assertEqual(cv_editor._ocr_engine(), ("vision", "/usr/bin/swift"))

        with mock.patch.object(plattform, "os_name", return_value="macos"), \
             mock.patch.object(cv_editor.shutil, "which",
                               side_effect=lambda n: "/opt/homebrew/bin/tesseract" if n == "tesseract" else None), \
             mock.patch.object(plattform.shutil, "which",
                               side_effect=lambda n: "/opt/homebrew/bin/tesseract" if n == "tesseract" else None):
            self.assertEqual(cv_editor._ocr_engine(), ("tesseract", "/opt/homebrew/bin/tesseract"))

    def test_ocr_engine_linux_und_windows_nutzen_tesseract(self):
        for system, pfad in (("linux", "/usr/bin/tesseract"),
                             ("windows", r"C:\Tesseract\tesseract.exe")):
            with self.subTest(system=system), \
                 mock.patch.object(plattform, "os_name", return_value=system), \
                 mock.patch.object(cv_editor.shutil, "which",
                                   side_effect=lambda n, p=pfad: p if n == "tesseract" else None), \
                 mock.patch.object(plattform.shutil, "which",
                                   side_effect=lambda n, p=pfad: p if n == "tesseract" else None):
                self.assertEqual(cv_editor._ocr_engine(), ("tesseract", pfad))

        with mock.patch.object(plattform, "os_name", return_value="linux"), \
             mock.patch.object(cv_editor, "_pdftoppm", return_value=None), \
             mock.patch.object(cv_editor.shutil, "which", return_value=None), \
             mock.patch.object(plattform.shutil, "which", return_value=None):
            self.assertIsNone(cv_editor._ocr_engine())
            fehlt = " ".join(cv_editor._ocr_werkzeuge())
            self.assertIn("sudo apt install tesseract-ocr tesseract-ocr-deu", fehlt)
            self.assertIn("sudo apt install poppler-utils", fehlt)

    def test_ocr_bild_tesseract_fallback_auf_eng_wenn_deu_fehlt(self):
        aufrufe = []

        def fake_run(cmd, **kw):
            aufrufe.append(cmd)
            if "deu+eng" in cmd:
                return mock.Mock(returncode=1, stdout=b"", stderr=b"Error opening data file deu.traineddata")
            return mock.Mock(returncode=0, stdout=b"Recognized English text", stderr=b"")

        with mock.patch.object(cv_editor, "_ocr_engine",
                               return_value=("tesseract", "/usr/bin/tesseract")), \
             mock.patch.object(cv_editor.subprocess, "run", side_effect=fake_run):
            text = cv_editor._ocr_bild(Path("/tmp/test.png"))

        self.assertEqual(text, "Recognized English text")
        self.assertEqual(len(aufrufe), 2)
        self.assertEqual(aufrufe[0], ["/usr/bin/tesseract", str(Path("/tmp/test.png")), "stdout", "-l", "deu+eng"])
        self.assertEqual(aufrufe[1], ["/usr/bin/tesseract", str(Path("/tmp/test.png")), "stdout", "-l", "eng"])


class VorschauUndPopplerCrossPlatformTest(unittest.TestCase):
    def test_vorschau_bild_ohne_sips_kopiert_sauber(self):
        with tempfile.TemporaryDirectory() as tmp:
            basis = Path(tmp)
            bild = basis / "foto.png"
            bild.write_bytes(b"\x89PNG\r\n\x1a\nFAKE")
            vorschau_dir = basis / "unterlagen" / ".vorschau"

            with mock.patch.object(plattform, "os_name", return_value="linux"), \
                 mock.patch.object(cv_editor, "BASIS", basis), \
                 mock.patch.object(cv_editor, "VORSCHAU_DIR", vorschau_dir), \
                 mock.patch.object(cv_editor.shutil, "which", return_value=None), \
                 mock.patch.object(cv_editor.subprocess, "run",
                                   side_effect=FileNotFoundError("sips")) as run_mock:
                rel = cv_editor._vorschau(bild)

            run_mock.assert_not_called()
            self.assertTrue(rel.endswith("foto.png"))
            self.assertEqual((basis / rel).read_bytes(), bild.read_bytes())

    def test_pdftotext_und_pdfunite_fehlermeldung_plattformbezogen(self):
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "x.pdf"
            pdf.write_bytes(b"%PDF-1.4")

            for system, erwartet in (("linux", "sudo apt install poppler-utils"),
                                     ("windows", "winget install oschwartz10612.Poppler")):
                with self.subTest(system=system, tool="pdftotext"), \
                     mock.patch.object(plattform, "os_name", return_value=system), \
                     mock.patch.object(cv_editor, "_pdftotext", return_value=None), \
                     self.assertRaises(RuntimeError) as ctx:
                    cv_editor.pdf_text(pdf)
                self.assertIn(erwartet, str(ctx.exception))

                with self.subTest(system=system, tool="pdfunite"), \
                     mock.patch.object(plattform, "os_name", return_value=system), \
                     mock.patch.object(cv_editor, "_werkzeug", return_value=None), \
                     self.assertRaises(RuntimeError) as ctx:
                    unterlagen.baue_mappe({"teile": [{"art": "cv", "titel": "CV"}]})
                self.assertIn(erwartet, str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
