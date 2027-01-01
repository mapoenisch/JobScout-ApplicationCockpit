"""Stellenanalyse und Bewerbungsentwürfe: KI-Weiche, lokale Antworten, Prüfungen."""
import sys
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import analyse  # noqa: E402
import cv_editor  # noqa: E402
import cv_formulieren  # noqa: E402
import lokale_ki  # noqa: E402


def _antwort_analyse() -> dict:
    return {"rolle": "Sales Manager", "firma": "Beispiel GmbH",
            "zusammenfassung": "Vertrieb mit Fokus auf Neukunden."}


def _cv() -> dict:
    c = {k: (v if not isinstance(v, list) else [])
         for k, v in cv_editor.LEBENSLAUF_STANDARD.items()}
    c["headline"] = "Vertriebler"
    c["erfahrung"] = [{"rolle": "Vertrieb", "firma": "X", "ort": "Y",
                       "start": "01/2020", "ende": "heute",
                       "punkte": ["Umsatz um 30 % gesteigert"]}]
    c["skills"] = [{"gruppe": "Vertrieb", "eintraege": ["CRM"]}]
    return c


def _fall(**felder) -> dict:
    f = {"id": "f1", "titel": "Sales Manager", "firma": "",
         "text": "Wir suchen einen Sales Manager mit CRM-Erfahrung.",
         "kopf": "", "link": "", "schritt": 0, "analyse": {"rolle": "Sales"},
         "cv": _cv(), "anschreiben": None, "vorschlaege": [], "luecken": []}
    f.update(felder)
    return f


@contextmanager
def _modus(modus: str, chat=None, claude=None):
    """Patcht Modus, lokale Bereitschaft und die beiden Modellaufrufe."""
    chat, claude = chat or mock.Mock(), claude or mock.Mock()
    with mock.patch.object(lokale_ki, "ki_modus", return_value=modus), \
         mock.patch.object(lokale_ki, "pruefe_bereit"), \
         mock.patch.object(lokale_ki, "chat_json", chat), \
         mock.patch.object(analyse, "_frage_claude", claude):
        yield chat, claude


class KiWeicheTest(unittest.TestCase):
    def test_lokal_nutzt_ollama_mit_schema(self):
        chat = mock.Mock(return_value=_antwort_analyse())
        with _modus("lokal", chat=chat), \
             mock.patch.object(analyse, "_hole_fall", return_value=_fall()), \
             mock.patch.object(analyse, "_speichere_fall"):
            erg = analyse.fall_analysieren({"id": "f1"})
        chat.assert_called_once()
        schema = chat.call_args[0][1]
        self.assertEqual(schema["type"], "object")
        self.assertIn("zusammenfassung", schema["properties"])
        self.assertEqual(erg["fall"]["analyse"]["rolle"], "Sales Manager")

    def test_claude_bleibt_im_claude_modus(self):
        claude = mock.Mock(return_value=_antwort_analyse())
        with _modus("claude", claude=claude) as (chat, claude), \
             mock.patch.object(analyse, "_hole_fall", return_value=_fall()), \
             mock.patch.object(analyse, "_speichere_fall"):
            analyse.fall_analysieren({"id": "f1"})
        claude.assert_called_once()
        chat.assert_not_called()

    def test_aus_verweigert_ohne_aufruf(self):
        with _modus("aus") as (chat, claude), \
             mock.patch.object(analyse, "_hole_fall", return_value=_fall()), \
             mock.patch.object(analyse, "_speichere_fall") as speichern:
            with self.assertRaises(RuntimeError):
                analyse.fall_analysieren({"id": "f1"})
        chat.assert_not_called()
        claude.assert_not_called()
        speichern.assert_not_called()

    def test_link_ohne_text_lokal_verlangt_einfuegen(self):
        fall = _fall(text="", link="https://example.com/anzeige")
        with _modus("lokal") as (chat, claude), \
             mock.patch.object(analyse, "_hole_fall", return_value=fall):
            with self.assertRaises(ValueError) as ctx:
                analyse.fall_analysieren({"id": "f1"})
        self.assertIn("einfügen", str(ctx.exception))
        chat.assert_not_called()
        claude.assert_not_called()

    def test_link_ohne_text_claude_nutzt_webfetch(self):
        fall = _fall(text="", link="https://example.com/anzeige")
        claude = mock.Mock(return_value=_antwort_analyse())
        with _modus("claude", claude=claude), \
             mock.patch.object(analyse, "_hole_fall", return_value=fall), \
             mock.patch.object(analyse, "_speichere_fall"):
            analyse.fall_analysieren({"id": "f1"})
        self.assertEqual(claude.call_args[1].get("tools"), "WebFetch")

    def test_leere_analyse_wird_abgelehnt(self):
        with _modus("lokal", chat=mock.Mock(return_value={})), \
             mock.patch.object(analyse, "_hole_fall", return_value=_fall()), \
             mock.patch.object(analyse, "_speichere_fall") as speichern:
            with self.assertRaises(RuntimeError):
                analyse.fall_analysieren({"id": "f1"})
        speichern.assert_not_called()


class VergleichUndVorschlaegeTest(unittest.TestCase):
    def test_vergleich_lokal(self):
        antwort = {"bewertungen": [{"id": "c1", "score": "80", "passt": ["CRM"],
                                   "luecken": [], "fazit": "gut"}],
                   "bester": "c1", "begruendung": "beste Passung"}
        with _modus("lokal", chat=mock.Mock(return_value=antwort)), \
             mock.patch.object(analyse, "_hole_fall", return_value=_fall()), \
             mock.patch.object(analyse, "_speichere_fall"), \
             mock.patch.object(analyse, "_lade_cvs",
                               return_value=[{"id": "c1", "name": "Vertrieb",
                                              "lebenslauf": _cv()}]):
            erg = analyse.fall_vergleichen({"id": "f1", "cv_ids": ["c1"]})
        self.assertEqual(erg["fall"]["vergleich"]["bester"], "c1")
        self.assertEqual(erg["fall"]["vergleich"]["bester_score"], 80)

    def test_vergleich_ohne_gueltige_bewertung_wird_abgelehnt(self):
        with _modus("lokal", chat=mock.Mock(return_value={"bewertungen": []})), \
             mock.patch.object(analyse, "_hole_fall", return_value=_fall()), \
             mock.patch.object(analyse, "_speichere_fall") as speichern, \
             mock.patch.object(analyse, "_lade_cvs",
                               return_value=[{"id": "c1", "name": "Vertrieb",
                                              "lebenslauf": _cv()}]):
            with self.assertRaises(RuntimeError):
                analyse.fall_vergleichen({"id": "f1", "cv_ids": ["c1"]})
        speichern.assert_not_called()

    def test_vorschlaege_lokal(self):
        antwort = {"vorschlaege": [{"art": "ersetzen", "pfad": "headline",
                                    "alt": "Vertriebler", "neu": "Sales Manager",
                                    "grund": "Stellenbegriff"}],
                   "luecken": []}
        with _modus("lokal", chat=mock.Mock(return_value=antwort)), \
             mock.patch.object(analyse, "_hole_fall", return_value=_fall()), \
             mock.patch.object(analyse, "_speichere_fall"):
            erg = analyse.fall_vorschlaege({"id": "f1"})
        self.assertEqual(erg["fall"]["vorschlaege"][0]["pfad"], "headline")

    def test_ungueltige_vorschlaege_werden_abgelehnt(self):
        antwort = {"vorschlaege": [{"art": "ersetzen", "pfad": "gibt.es.nicht",
                                    "alt": "", "neu": "X", "grund": "y"}],
                   "luecken": []}
        with _modus("lokal", chat=mock.Mock(return_value=antwort)), \
             mock.patch.object(analyse, "_hole_fall", return_value=_fall()), \
             mock.patch.object(analyse, "_speichere_fall") as speichern:
            with self.assertRaises(RuntimeError):
                analyse.fall_vorschlaege({"id": "f1"})
        speichern.assert_not_called()


class AnschreibenTest(unittest.TestCase):
    @staticmethod
    def _anschreiben(woerter: int, extra: str = "") -> dict:
        return {"betreff": "Bewerbung als Sales Manager",
                "anrede": "Sehr geehrte Damen und Herren,",
                "absaetze": ["wort " * (woerter // 2) + extra,
                             "wort " * (woerter - woerter // 2)],
                "gruss": "Mit freundlichen Grüßen"}

    def _erzeugen(self, antworten: list[dict]):
        chat = mock.Mock(side_effect=antworten)
        with _modus("lokal", chat=chat), \
             mock.patch.object(analyse, "_hole_fall",
                               return_value=_fall(analyse={"rolle": "Sales"})), \
             mock.patch.object(analyse, "_speichere_fall"):
            erg = analyse.anschreiben_erzeugen({"id": "f1"})
        return erg, chat

    def test_anschreiben_in_zielspanne_ohne_nachbesserung(self):
        erg, chat = self._erzeugen([self._anschreiben(250)])
        chat.assert_called_once()
        pruefung = erg["fall"]["anschreiben"]["pruefung"]
        self.assertEqual(pruefung["woerter"], 250)
        self.assertTrue(pruefung["anrede_ok"])
        self.assertEqual(pruefung["hinweise"], [])

    def test_zu_kurzes_anschreiben_wird_einmal_nachgebessert(self):
        erg, chat = self._erzeugen([self._anschreiben(80), self._anschreiben(250)])
        self.assertEqual(chat.call_count, 2)
        self.assertEqual(erg["fall"]["anschreiben"]["pruefung"]["woerter"], 250)

    def test_anschreiben_ohne_absaetze_wird_abgelehnt(self):
        leer = {"betreff": "", "anrede": "", "absaetze": [], "gruss": ""}
        with _modus("lokal", chat=mock.Mock(return_value=leer)), \
             mock.patch.object(analyse, "_hole_fall", return_value=_fall()), \
             mock.patch.object(analyse, "_speichere_fall") as speichern:
            with self.assertRaises(RuntimeError):
                analyse.anschreiben_erzeugen({"id": "f1"})
        speichern.assert_not_called()

    def test_unbelegte_zahl_erscheint_in_der_pruefliste(self):
        erg, _ = self._erzeugen([self._anschreiben(250, "Steigerung um 42 %.")])
        self.assertIn("42 %", erg["fall"]["anschreiben"]["pruefung"]["unbelegt"])

    def test_belegte_zahl_aus_dem_lebenslauf_bleibt_ohne_hinweis(self):
        erg, _ = self._erzeugen([self._anschreiben(250, "Steigerung um 30 %.")])
        self.assertNotIn("30 %", erg["fall"]["anschreiben"]["pruefung"]["unbelegt"])


class FormulierenWeicheTest(unittest.TestCase):
    def test_frage_nutzt_lokales_modell_mit_schema(self):
        chat = mock.Mock(return_value={"frage": "Was fehlt?"})
        with _modus("lokal", chat=chat):
            r = cv_formulieren._frage("Prompt", {"frage": "", "fertig": False})
        chat.assert_called_once()
        schema = chat.call_args[0][1]
        self.assertEqual(schema["properties"]["fertig"]["type"], "boolean")
        self.assertEqual(r["frage"], "Was fehlt?")

    def test_aus_verweigert_im_formulieren(self):
        with _modus("aus") as (chat, claude):
            with self.assertRaises(RuntimeError):
                cv_formulieren._frage("Prompt", {"frage": ""})
        chat.assert_not_called()
        claude.assert_not_called()

    def test_info_startet_nichts(self):
        with mock.patch.object(lokale_ki, "ki_modus", return_value="lokal"), \
             mock.patch.object(lokale_ki, "ist_bereit", return_value=False) as bereit:
            self.assertEqual(lokale_ki.info(),
                             {"modus": "lokal", "lokal_bereit": False})
        bereit.assert_called_once()


class CvBibliothekWeicheTest(unittest.TestCase):
    """CV-Upload in der Analyse nutzt denselben KI-Modus wie der Import."""

    def test_cv_hinzufuegen_nutzt_aktiven_modus(self):
        text = "Max Mustermann, Vertrieb, Musterfirma GmbH."
        with mock.patch.object(analyse, "_pdf_aus_b64",
                               return_value=(analyse.CV_PDF_DIR / "c1.pdf", "cv.pdf")), \
             mock.patch.object(analyse.cv, "pdf_text", return_value=text), \
             mock.patch.object(analyse.cv, "strukturiere_text",
                               return_value={"profil": {}, "lebenslauf": _cv()}) as weiche, \
             mock.patch.object(analyse, "_lade_cvs", return_value=[]), \
             mock.patch.object(analyse, "_schreibe") as schreibe, \
             mock.patch.object(analyse, "_neue_id", return_value="c1"):
            ergebnis = analyse.cv_hinzufuegen({"name": "cv.pdf", "b64": "UEQ="})
        weiche.assert_called_once_with(text)
        schreibe.assert_called_once()
        self.assertTrue(ergebnis["ok"])


if __name__ == "__main__":
    unittest.main()


class ManuelleBewerbungTest(unittest.TestCase):
    def test_von_der_stelle_zum_abschluss_ohne_ki(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(
                analyse, "FAELLE_DATEI", Path(tmp) / "faelle.json"), \
                mock.patch.object(analyse.cv, "lade_lebenslauf", return_value=_cv()), \
                mock.patch.object(analyse, "frage_ki", side_effect=AssertionError):
            f = analyse._neuer_fall("Einkauf", "", "text", "Test " * 40)
            analyse._speichere_fall(f)
            d = {"id": f["id"]}
            analyse.fall_manuell({**d, "manuell": True})
            cv = analyse.fall_cv_waehlen({**d, "leer": True})["fall"]["cv"]
            self.assertEqual(cv["erfahrung"], [])
            analyse.fall_cv_speichern({**d, "lebenslauf": _cv()})
            analyse.anschreiben_speichern({**d, "text": "Mein eigener Entwurf"})
            analyse.abschluss_speichern({**d, "mappe": "bewerbungen/Test.pdf"})
            alt = analyse._hole_fall(f["id"])
            self.assertEqual(analyse._fortschritt(alt), 100)
            self.assertIsNone(alt["analyse"])
            self.assertIsNone(alt["vergleich"])
            analyse.fall_manuell({**d, "manuell": False})
            self.assertEqual(analyse._hole_fall(f["id"])["anschreiben"]["text"], "Mein eigener Entwurf")
