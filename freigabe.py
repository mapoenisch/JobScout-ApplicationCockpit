#!/usr/bin/env python3
"""Abschließende Prüfung der lokalen KI-Einstiege, Werkzeuge und Modi.

Die Prüfung sammelt nur Fakten (Modus, Ollama, Werkzeuge, Daten) und leitet
daraus eine Freigabe-Checkliste ab. Sie startet nichts und lädt nichts
herunter. Die Oberfläche zeigt die Liste unter Einstellungen → KI.
"""

from __future__ import annotations

import os
from pathlib import Path

import cv_editor
import lokale_ki

BASIS = Path(__file__).resolve().parent

MODUS_NAMEN = {"claude": "Claude Code", "lokal": "Lokal (Qwen3.5 4B)",
               "aus": "Aus"}

STATUS_RANG = {"fehlt": 0, "hinweis": 1, "ok": 2}


def _punkt(gruppe: str, name: str, status: str, detail: str,
           naechster: str = "") -> dict:
    return {"gruppe": gruppe, "name": name, "status": status,
            "detail": detail, "naechster": naechster}


def pruefe_fakten(fakten: dict) -> dict:
    """Reine Auswertung – ohne Umgebungszugriffe, damit sie testbar bleibt."""
    ki = fakten.get("ki") or {}
    wt = fakten.get("werkzeuge") or {}
    web = fakten.get("web") or {}
    daten = fakten.get("daten") or {}
    modus = ki.get("modus") if ki.get("modus") in MODUS_NAMEN else "claude"
    lokal_bereit = bool(ki.get("lokal_bereit"))
    claude_da = bool(wt.get("claude"))
    punkte: list[dict] = []

    def ki_einstieg(name: str, *, nur_lokal: bool = False,
                    braucht_katalog: bool = False) -> None:
        if modus == "lokal" and not lokal_bereit:
            punkte.append(_punkt(
                "Lokale Einstiege", name, "fehlt",
                "Lokaler Modus gewählt, aber Ollama oder das Modell fehlt.",
                "Einstellungen → KI: Ollama starten bzw. Modell herunterladen."))
        elif modus == "lokal":
            punkte.append(_punkt("Lokale Einstiege", name, "ok",
                                 "Läuft über Ollama/Qwen auf diesem Mac."))
        elif modus == "claude":
            if nur_lokal:
                punkte.append(_punkt(
                    "Lokale Einstiege", name, "hinweis",
                    "Im Cockpit nur im lokalen Modus; mit Claude Code läuft "
                    "dieser Schritt im Terminal.",
                    "Für den Chat im Cockpit auf „Lokal“ wechseln."))
            elif not claude_da:
                punkte.append(_punkt(
                    "Lokale Einstiege", name, "fehlt",
                    "Claude-Modus gewählt, aber der Befehl `claude` fehlt.",
                    "Claude Code installieren oder auf „Lokal“ wechseln."))
            else:
                punkte.append(_punkt(
                    "Lokale Einstiege", name, "ok",
                    "Läuft über die vorhandene Claude-Code-Anmeldung."))
        else:
            punkte.append(_punkt(
                "Lokale Einstiege", name, "hinweis",
                "KI ist aus – nur manuelle Bearbeitung.",
                "Für KI-Unterstützung einen Modus wählen."))
        if braucht_katalog and not daten.get("kurskatalog"):
            punkte.append(_punkt(
                "Lokale Einstiege", "Kurskatalog", "hinweis",
                "skill_gap_kurse.csv fehlt oder ist leer.",
                "Katalogdatei ergänzen oder Kurse manuell einfügen."))

    # ---------- KI-Modi ----------
    punkte.append(_punkt("KI-Modi", "Aktiver Modus", "ok",
                         f"Gespeichert: {MODUS_NAMEN[modus]}."))
    punkte.append(_punkt(
        "KI-Modi", "Wechsel zu Claude Code oder Aus", "ok",
        "Der Moduswechsel prüft kein lokales Modell und lädt nichts "
        "herunter; eine Einrichtung wird nur im lokalen Modus verlangt."))
    if modus == "lokal":
        if lokal_bereit:
            punkte.append(_punkt("KI-Modi", "Lokales Modell", "ok",
                                 "Ollama erreichbar, Qwen3.5 4B vorhanden."))
        else:
            punkte.append(_punkt(
                "KI-Modi", "Lokales Modell", "fehlt",
                "Ollama nicht erreichbar oder Modell nicht eingerichtet.",
                "Einstellungen → KI: Ollama starten bzw. Modell laden."))
    else:
        punkte.append(_punkt(
            "KI-Modi", "Lokales Modell", "hinweis",
            "Wird erst im lokalen Modus geprüft – Claude Code und Aus "
            "funktionieren ohne Ollama."))

    # ---------- Lokale Einstiege ----------
    ki_einstieg("Lebenslauf & Zeugnisse importieren")
    ki_einstieg("Zertifikate & Nachweise auswerten")
    ki_einstieg("Stellenanalyse & Bewerbungsentwürfe")
    ki_einstieg("CV formulieren")
    ki_einstieg("Interview-Chat im Cockpit", nur_lokal=True)
    ki_einstieg("Skill-Gap & Kursempfehlungen", braucht_katalog=True)
    punkte.append(_punkt("Lokale Einstiege", "Bewerbungsablauf vorbereiten",
                         "ok", "Legt Analysefälle an und pflegt Wiedervorlagen "
                         "im Tracker – ohne Modellaufruf."))
    if wt.get("chrome"):
        punkte.append(_punkt("Lokale Einstiege", "Bewerbungsmappe & PDF",
                             "ok", "Google Chrome gefunden."))
    else:
        punkte.append(_punkt(
            "Lokale Einstiege", "Bewerbungsmappe & PDF", "fehlt",
            "Google Chrome fehlt – ohne ihn werden keine PDFs/Sammelmappen "
            "erzeugt.", "Google Chrome installieren."))

    # ---------- Werkzeuge ----------
    werkzeuge = [
        ("Google Chrome (PDF-Export)", wt.get("chrome"), "optional für Text-PDFs, nötig für Mappe",
         "Google Chrome installieren."),
        ("Poppler / pdftotext", wt.get("pdftotext"), "nötig für mehrseitige PDF-Texte",
         "brew install poppler"),
        ("Texterkennung (OCR)", wt.get("ocr"), "nur für Scans und Bilder nötig",
         "Xcode Command Line Tools installieren."),
        ("Microsoft Word", wt.get("word"), "optional – sonst textutil + Chrome",
         "Optional: Microsoft Word installieren."),
    ]
    for name, da, zweck, naechster in werkzeuge:
        if da:
            punkte.append(_punkt("Werkzeuge", name, "ok", f"Vorhanden ({zweck})."))
        else:
            punkte.append(_punkt("Werkzeuge", name, "hinweis",
                                 f"Fehlt ({zweck}).", naechster))
    if modus == "claude":
        if claude_da:
            punkte.append(_punkt("Werkzeuge", "Claude Code CLI", "ok",
                                 "`claude` ist installiert."))
        else:
            punkte.append(_punkt("Werkzeuge", "Claude Code CLI", "fehlt",
                                 "`claude` ist nicht installiert.",
                                 "Claude Code installieren oder lokal nutzen."))
    else:
        punkte.append(_punkt("Werkzeuge", "Claude Code CLI", "hinweis",
                             "Im aktuellen Modus nicht nötig."))

    # ---------- Webquellen ----------
    for name in ("Bundesagentur für Arbeit", "Arbeitnow", "Himalayas"):
        punkte.append(_punkt(
            "Webquellen", name, "ok",
            "Ohne eigene Zugangsdaten nutzbar (Internet nötig)."))
    if web.get("adzuna"):
        punkte.append(_punkt("Webquellen", "Adzuna", "ok",
                             "ADZUNA_APP_ID und ADZUNA_APP_KEY sind gesetzt."))
    else:
        punkte.append(_punkt(
            "Webquellen", "Adzuna", "hinweis",
            "Ohne Zugangsdaten übersprungen.",
            "ADZUNA_APP_ID/ADZUNA_APP_KEY in .env eintragen oder Quelle "
            "abschalten."))
    punkte.append(_punkt(
        "Webquellen", "Stellenanzeige per Link", "hinweis",
        "Braucht Internet; offline den Anzeigentext einfügen oder als PDF "
        "hochladen."))

    # ---------- Daten ----------
    for name, da, naechster in (
            ("Profil", daten.get("profil"), "Profil im Cockpit ausfüllen."),
            ("Lebenslauf", daten.get("lebenslauf"),
             "Lebenslauf im Editor anlegen oder importieren."),
            ("Bewerbungs-Tracker", daten.get("tracker"),
             "Wird beim ersten Pipeline-Eintrag angelegt."),
            ("Kurskatalog", daten.get("kurskatalog"),
             "skill_gap_kurse.csv ergänzen.")):
        punkte.append(_punkt("Daten", name, "ok" if da else "hinweis",
                             "Vorhanden." if da else "Noch nicht vorhanden.",
                             "" if da else naechster))

    zaehler = {s: sum(1 for p in punkte if p["status"] == s)
               for s in ("ok", "hinweis", "fehlt")}
    return {"bereit": zaehler["fehlt"] == 0, "punkte": punkte,
            "zaehler": zaehler,
            "fazit": ("Alles Nötige ist vorhanden – die lokalen Einstiege "
                      "können geprüft werden." if zaehler["fehlt"] == 0 else
                      f"{zaehler['fehlt']} Punkt(e) fehlen noch für den "
                      "gewählten Modus.")}


# ============================================================
# FAKTEN AUS DER UMGEBUNG
# ============================================================

def _env_keys() -> set[str]:
    """Nur die Schlüsselnamen aus .env lesen – nie die Werte zurückgeben."""
    keys = set(os.environ)
    pfad = BASIS / ".env"
    if pfad.exists():
        for zeile in pfad.read_text(encoding="utf-8", errors="replace").splitlines():
            zeile = zeile.strip()
            if zeile and not zeile.startswith("#") and "=" in zeile:
                keys.add(zeile.split("=", 1)[0].strip())
    return keys


def umgebung() -> dict:
    """Fakten aus der echten Umgebung sammeln (ohne Downloads/Starts)."""
    modus = lokale_ki.ki_modus()
    st = lokale_ki.status()
    keys = _env_keys()
    return {
        "ki": {"modus": modus,
               "lokal_bereit": bool(st.get("dienst_erreichbar")
                                    and st.get("modell_vorhanden")),
               "ollama_installiert": bool(st.get("ollama_installiert")),
               "dienst_erreichbar": bool(st.get("dienst_erreichbar")),
               "modell_vorhanden": bool(st.get("modell_vorhanden"))},
        "werkzeuge": {
            "chrome": bool(cv_editor._chrome()),
            "pdftotext": bool(cv_editor._pdftotext()),
            "ocr": bool(cv_editor._ocr_werkzeuge()),
            "word": Path("/Applications/Microsoft Word.app").exists(),
            "claude": bool(cv_editor._claude()),
        },
        "web": {"adzuna": {"ADZUNA_APP_ID", "ADZUNA_APP_KEY"} <= keys},
        "daten": {
            "profil": cv_editor.PROFIL_PFAD.exists(),
            "lebenslauf": cv_editor.LEBENSLAUF_PFAD.exists(),
            "tracker": (BASIS / "bewerbungen_tracker.csv").exists(),
            "kurskatalog": (BASIS / "skill_gap_kurse.csv").exists(),
        },
    }


def pruefe() -> dict:
    return pruefe_fakten(umgebung())
