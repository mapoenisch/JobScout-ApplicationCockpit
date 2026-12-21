"""Schutz vor präparierten Word-Dateien (XML-Aufblähung, Zip-Bomben)."""

import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cv_editor
import stellen_import as si

NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def _xml(text="Vertrieb in Leipzig", doctype="", encoding="UTF-8"):
    return (f'<?xml version="1.0" encoding="{encoding}"?>{doctype}'
            f"<w:document {NS}><w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p>"
            "</w:body></w:document>").encode(encoding)


def _docx(document, **weitere):
    puffer = io.BytesIO()
    with zipfile.ZipFile(puffer, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", document)
        for name, inhalt in weitere.items():
            zf.writestr(f"word/{name}.xml", inhalt)
    return puffer.getvalue()


class DocxSchutzTest(unittest.TestCase):
    def html(self, roh):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = Path(tmp) / "cv.docx"
            pfad.write_bytes(roh)
            return cv_editor._docx_zu_html(pfad)

    def abgelehnt(self, roh, meldung):
        with self.assertRaisesRegex(ValueError, meldung):
            si._docx_zu_text(roh, "stelle.docx")
        with self.assertRaisesRegex(RuntimeError, meldung):
            self.html(roh)

    def test_normale_datei_wird_gelesen(self):
        roh = _docx(_xml())
        self.assertEqual(si._docx_zu_text(roh, "stelle.docx"), "Vertrieb in Leipzig")
        self.assertIn("Vertrieb in Leipzig", self.html(roh))

    def test_entities_werden_abgelehnt(self):
        doctype = '<!DOCTYPE x [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;">]>'
        for encoding in ("UTF-8", "UTF-16"):
            with self.subTest(encoding=encoding):
                self.abgelehnt(_docx(_xml("&b;", doctype, encoding)), "DOCTYPE")

    def test_doctype_in_kopfzeile_wird_abgelehnt(self):
        roh = _docx(_xml(), header1=_xml(doctype="<!DOCTYPE x>"))
        with self.assertRaisesRegex(ValueError, "DOCTYPE"):
            si._docx_zu_text(roh, "stelle.docx")

    def test_zu_grosser_inhalt_wird_abgelehnt(self):
        with mock.patch.object(cv_editor, "MAX_DOCX_XML_BYTES", 1000):
            self.abgelehnt(_docx(_xml("a" * 2000)), "zu groß")

    def test_kopfzeilen_zaehlen_zur_gesamtgroesse(self):
        teil = _xml("a" * 300)
        with mock.patch.object(cv_editor, "MAX_DOCX_XML_BYTES", 1000):
            with self.assertRaisesRegex(ValueError, "zu groß"):
                si._docx_zu_text(_docx(teil, header1=teil, header2=teil),
                                 "stelle.docx")


if __name__ == "__main__":
    unittest.main()
