"""Teilauftrag 2: Lebensläufe, Scans und Arbeitszeugnisse im lokalen Modus."""
import base64
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cv_editor  # noqa: E402
import lokale_ki  # noqa: E402
import unterlagen  # noqa: E402


class MehrseitigeOcrTest(unittest.TestCase):
    def _ocr(self, seiten: int):
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "scan.pdf"
            pdf.write_bytes(b"%PDF-1.4\n" + b"/Type /Page\n" * seiten)
            aufrufe = []

            def fake_run(cmd, **kw):
                aufrufe.append(cmd)
                if "pdftoppm" in str(cmd[0]):
                    for n in (1, 2):
                        Path(f"{cmd[-1]}-{n}.png").write_bytes(b"png")
                    return mock.Mock(returncode=0, stdout=b"", stderr=b"")
                return mock.Mock(returncode=0, stdout=b"Seitentext", stderr=b"")

            with mock.patch.object(cv_editor, "_ocr_werkzeuge", return_value=[]), \
                 mock.patch.object(cv_editor, "_ocr_bild", return_value="Seitentext"), \
                 mock.patch.object(cv_editor, "_werkzeug",
                                   return_value="/usr/bin/pdftoppm"), \
                 mock.patch.object(cv_editor.subprocess, "run", side_effect=fake_run):
                text = cv_editor._ocr_pdf(pdf)
        return text, aufrufe

    def _pdftoppm(self, aufrufe):
        return next(c for c in aufrufe if "pdftoppm" in str(c[0]))

    def test_liest_mehr_als_drei_seiten(self):
        text, aufrufe = self._ocr(5)
        cmd = self._pdftoppm(aufrufe)
        self.assertEqual(cmd[cmd.index("-l") + 1], str(cv_editor.MAX_OCR_SEITEN))
        self.assertEqual(text.count("Seitentext"), 2)

    def test_seiten_in_objekt_streams_kuerzen_scan_nicht(self):
        # Seiten nur in komprimierten Objekt-Streams: roh nicht zählbar (_seiten -> 1).
        text, aufrufe = self._ocr(0)
        cmd = self._pdftoppm(aufrufe)
        self.assertEqual(cmd[cmd.index("-l") + 1], str(cv_editor.MAX_OCR_SEITEN))
        self.assertEqual(text.count("Seitentext"), 2)

    def test_obergrenze_gegen_endlose_scans(self):
        _, aufrufe = self._ocr(100)
        cmd = self._pdftoppm(aufrufe)
        self.assertEqual(cmd[cmd.index("-l") + 1], str(cv_editor.MAX_OCR_SEITEN))

    def test_pdf_text_nennt_fehlende_werkzeuge(self):
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "scan.pdf"
            pdf.write_bytes(b"%PDF-1.4\n/Type /Page\n")
            with mock.patch.object(cv_editor, "_pdftotext", return_value="/usr/bin/pdftotext"), \
                 mock.patch.object(cv_editor.subprocess, "run",
                                   return_value=mock.Mock(returncode=0, stdout=b"",
                                                          stderr=b"")), \
                 mock.patch.object(cv_editor, "_ocr_werkzeuge",
                                   return_value=["pdftoppm (brew install poppler)"]):
                with self.assertRaises(RuntimeError) as fehler:
                    cv_editor.pdf_text(pdf)
        self.assertIn("pdftoppm", str(fehler.exception))


IMPORT_ANTWORT = {
    "profil": {
        "persoenlich": {"vorname": "Max", "nachname": "Mustermann",
                        "titel": "Vertriebsprofi"},
        "kontakt": {"email": "max@example.com", "ort": "Berlin"},
    },
    "lebenslauf": {
        "headline": "Vertriebsprofi",
        "erfahrung": [{"rolle": "Vertriebsleiter", "firma": "Musterfirma GmbH",
                       "ort": "Berlin", "start": "01/2020", "ende": "heute",
                       "punkte": ["Umsatz gesteigert"]}],
    },
}

IMPORT_TEXT = ("Max Mustermann, Vertrieb, Musterfirma GmbH, Berlin. "
               "Seit 01/2020 Vertriebsleiter.")


class LebenslaufImportLokalTest(unittest.TestCase):
    def _import(self, modus, antwort, text=IMPORT_TEXT):
        datei = {"name": "cv.pdf",
                 "b64": base64.b64encode(b"%PDF-1.4").decode()}
        with mock.patch.object(cv_editor, "als_pdf_bytes",
                               return_value=b"%PDF-1.4"), \
             mock.patch.object(cv_editor, "pdf_text", return_value=text), \
             mock.patch.object(lokale_ki, "ki_modus", return_value=modus), \
             mock.patch.object(lokale_ki, "chat_json",
                               return_value=antwort) as chat, \
             mock.patch.object(cv_editor, "strukturiere_mit_claude") as claude:
            erg = cv_editor.importiere_pdfs({"dateien": [datei]})
        return erg, chat, claude

    def test_lokal_nutzt_ollama_statt_claude(self):
        erg, chat, claude = self._import("lokal", IMPORT_ANTWORT)
        chat.assert_called_once()
        claude.assert_not_called()
        self.assertEqual(erg["profil"]["persoenlich"]["nachname"], "Mustermann")
        self.assertEqual(erg["lebenslauf"]["erfahrung"][0]["firma"],
                         "Musterfirma GmbH")
        self.assertEqual(erg["quellen"], ["cv.pdf"])

    def test_claude_modus_bleibt_erhalten(self):
        _, chat, claude = self._import("claude", IMPORT_ANTWORT)
        claude.assert_called_once()
        chat.assert_not_called()

    def test_aus_verweigert_ohne_aufruf(self):
        with self.assertRaises(RuntimeError):
            self._import("aus", IMPORT_ANTWORT)

    def test_zu_lange_unterlagen_werden_abgelehnt(self):
        # Kein stilles Kürzen: lieber klar ablehnen, als Dokumente und
        # spätere Abschnitte ungesehen wegzulassen (Review-Befund PR #18).
        with mock.patch.object(lokale_ki, "chat_json") as chat, \
             self.assertRaises(RuntimeError) as fehler:
            cv_editor.strukturiere_mit_lokal(
                "x" * (cv_editor.MAX_LOKAL_ZEICHEN + 1))
        chat.assert_not_called()
        self.assertIn("einzeln", str(fehler.exception))

    def test_ungueltige_antwort_wird_abgelehnt(self):
        with self.assertRaises(RuntimeError):
            self._import("lokal", {"profil": {}, "lebenslauf": {}})

    def test_falsche_form_wird_abgelehnt(self):
        with self.assertRaises(RuntimeError):
            self._import("lokal", {"profil": "kein Objekt", "lebenslauf": {}})

    def test_unsichere_angaben_werden_markiert(self):
        erg, _, _ = self._import("lokal", IMPORT_ANTWORT)
        pfade = {x["pfad"] for x in erg["pruefung"]}
        # belegt im Text -> kein Hinweis
        self.assertNotIn("profil.persoenlich.nachname", pfade)
        self.assertNotIn("lebenslauf.erfahrung.0.firma", pfade)
        # nicht im Text -> Hinweis vor der Übernahme
        self.assertIn("profil.kontakt.email", pfade)
        self.assertIn("profil.persoenlich.titel", pfade)
        # freie Texte und Zusammenfassungen gelten nicht als belegpflichtig
        self.assertNotIn("lebenslauf.headline", pfade)
        self.assertNotIn("lebenslauf.erfahrung.0.punkte.0", pfade)


class StrukturiereTextWeicheTest(unittest.TestCase):
    """Gemeinsame KI-Weiche für Import und CV-Bibliothek."""

    def test_lokal_nutzt_ollama(self):
        with mock.patch.object(lokale_ki, "ki_modus", return_value="lokal"), \
             mock.patch.object(cv_editor, "strukturiere_mit_lokal",
                               return_value={"lokal": True}) as lokal, \
             mock.patch.object(cv_editor, "strukturiere_mit_claude") as claude:
            self.assertEqual(cv_editor.strukturiere_text("Text"), {"lokal": True})
        lokal.assert_called_once_with("Text")
        claude.assert_not_called()

    def test_neuer_cli_modus_wird_an_ki_provider_gegeben(self):
        with mock.patch.object(lokale_ki, "ki_modus", return_value="codex"), \
             mock.patch.object(cv_editor, "strukturiere_mit_lokal") as lokal, \
             mock.patch.object(cv_editor, "strukturiere_mit_claude",
                               return_value={"codex": True}) as claude:
            self.assertEqual(cv_editor.strukturiere_text("Text"), {"codex": True})
        claude.assert_called_once_with("Text", modus="codex")
        lokal.assert_not_called()

    def test_aus_verweigert_ohne_aufruf(self):
        with mock.patch.object(lokale_ki, "ki_modus", return_value="aus"), \
             mock.patch.object(cv_editor, "strukturiere_mit_lokal") as lokal, \
             mock.patch.object(cv_editor, "strukturiere_mit_claude") as claude:
            with self.assertRaises(RuntimeError):
                cv_editor.strukturiere_text("Text")
        lokal.assert_not_called()
        claude.assert_not_called()


class UnsichereAngabenTest(unittest.TestCase):
    def test_leere_werte_werden_nicht_gemeldet(self):
        self.assertEqual(cv_editor.unsichere_angaben({"a": "", "b": []}, "irgendwas"), [])

    def test_umlautschreibweise_wird_erkannt(self):
        out = cv_editor.unsichere_angaben({"name": "Müller"}, "Herr Mueller war da")
        self.assertEqual(out, [])

    def test_jahr_genuegt_bei_datumsfeldern(self):
        out = cv_editor.unsichere_angaben(
            {"eintrag": {"start": "05/2020"}}, "Beginn im Jahr 2020")
        self.assertEqual(out, [])

    def test_alle_unsicheren_angaben_werden_zurueckgegeben(self):
        # Kein stilles Limit: auch jenseits von 40 Einträgen muss die
        # Prüfliste vollständig sein (Review-Befund PR #18).
        daten = {f"feld{i}": f"beleg{i}" for i in range(50)}
        out = cv_editor.unsichere_angaben(daten, "Das Dokument nennt nichts dergleichen.")
        self.assertEqual(len(out), 50)
        self.assertEqual({x["pfad"] for x in out}, set(daten))

    def test_schema_aus_vorlage(self):
        s = cv_editor.schema_aus_vorlage({"a": "", "b": [""], "c": True})
        self.assertEqual(s["type"], "object")
        self.assertEqual(s["properties"]["a"], {"type": "string"})
        self.assertEqual(s["properties"]["b"],
                         {"type": "array", "items": {"type": "string"}})
        self.assertEqual(s["properties"]["c"], {"type": "boolean"})
        self.assertEqual(sorted(s["required"]), ["a", "b", "c"])


NACHWEIS_ANTWORT = {
    "titel": "Arbeitszeugnis Musterfirma", "aussteller": "Musterfirma GmbH",
    "datum": "05/2024", "note": "gut (2)",
    "auswertung": "- gute Leistung",
}

NACHWEIS_TEXT = ("Arbeitszeugnis der Musterfirma GmbH vom 05/2024. "
                 "Die Leistung war gut, das Verhalten einwandfrei.")


class NachweisLokalTest(unittest.TestCase):
    def _auswerten(self, modus, antwort, text=NACHWEIS_TEXT):
        datei = Path("/tmp/zeugnis.pdf")
        with mock.patch.object(cv_editor, "_in_unterlagen", return_value=datei), \
             mock.patch.object(lokale_ki, "ki_modus", return_value=modus), \
             mock.patch.object(cv_editor, "dokument_text",
                               return_value=text), \
             mock.patch.object(lokale_ki, "chat_json",
                               return_value=antwort) as chat, \
             mock.patch.object(cv_editor, "claude_datei") as claude:
            erg = unterlagen.nachweis_auswerten(
                {"datei": "nachweise/zeugnis.pdf", "typ": "Arbeitszeugnis"})
        return erg, chat, claude

    def test_lokal_nutzt_ollama_statt_claude(self):
        erg, chat, claude = self._auswerten("lokal", NACHWEIS_ANTWORT)
        chat.assert_called_once()
        claude.assert_not_called()
        self.assertEqual(erg["nachweis"]["aussteller"], "Musterfirma GmbH")
        self.assertEqual(erg["nachweis"]["note"], "gut (2)")

    def test_claude_modus_bleibt_erhalten(self):
        _, chat, claude = self._auswerten("claude", NACHWEIS_ANTWORT)
        claude.assert_called_once()
        chat.assert_not_called()

    def test_aus_verweigert_ohne_aufruf(self):
        with self.assertRaises(RuntimeError):
            self._auswerten("aus", NACHWEIS_ANTWORT)

    def test_zu_langer_nachweis_wird_abgelehnt(self):
        # Kein stilles Kürzen: sonst fehlen Schlussformel und spätere Seiten
        # (Review-Befund PR #18).
        with mock.patch.object(cv_editor, "_in_unterlagen",
                               return_value=Path("/tmp/zeugnis.pdf")), \
             mock.patch.object(lokale_ki, "ki_modus", return_value="lokal"), \
             mock.patch.object(cv_editor, "dokument_text",
                               return_value="x" * (unterlagen.MAX_NACHWEIS_ZEICHEN + 1)), \
             mock.patch.object(lokale_ki, "chat_json") as chat, \
             self.assertRaises(RuntimeError) as fehler:
            unterlagen.nachweis_auswerten({"datei": "nachweise/zeugnis.pdf"})
        chat.assert_not_called()
        self.assertIn("Claude", str(fehler.exception))

    def test_ungueltige_antwort_wird_abgelehnt(self):
        leer = {"titel": "", "aussteller": "", "datum": "", "note": "",
                "auswertung": ""}
        with self.assertRaises(RuntimeError):
            self._auswerten("lokal", leer)

    def test_falsche_typen_werden_abgelehnt(self):
        with self.assertRaises(RuntimeError):
            self._auswerten("lokal", {"titel": "X", "auswertung": 5})

    def test_auswertung_als_liste_wird_verbunden(self):
        erg, _, _ = self._auswerten("lokal", {**NACHWEIS_ANTWORT,
                                              "auswertung": ["gute Leistung",
                                                             "fehlende Formel"]})
        self.assertEqual(erg["nachweis"]["auswertung"],
                         "- gute Leistung\n- fehlende Formel")

    def test_nicht_belegte_angaben_werden_gemeldet(self):
        erg, _, _ = self._auswerten("lokal", NACHWEIS_ANTWORT)
        pfade = {x["pfad"] for x in erg["pruefung"]}
        self.assertNotIn("aussteller", pfade)   # steht im Text
        self.assertIn("note", pfade)            # "gut (2)" steht so nicht im Text

    def test_pruefung_bleibt_beim_speichern_erhalten(self):
        # Die Prüfliste darf beim Normalisieren/Neuladen nicht verloren gehen.
        with tempfile.TemporaryDirectory() as tmp, \
             mock.patch.object(unterlagen, "NACHWEISE_PFAD",
                               Path(tmp) / "nachweise.json"):
            unterlagen.speichere_nachweise({"nachweise": [{
                "titel": "Arbeitszeugnis", "note": "gut (2)",
                "pruefung": [{"pfad": "note", "wert": "gut (2)"}]}]})
            gespeichert = unterlagen.lade_nachweise()
        self.assertEqual(gespeichert[0]["pruefung"],
                         [{"pfad": "note", "wert": "gut (2)"}])


if __name__ == "__main__":
    unittest.main()
