#!/usr/bin/env python3
"""Abschließende Prüfung der lokalen KI-Einstiege, Werkzeuge und Modi.

Die Prüfung sammelt nur Fakten (Modus, aktiver Agent, Ollama, Werkzeuge, Daten)
und leitet daraus eine Freigabe-Checkliste ab. Sie startet nichts und lädt nichts
herunter. Die Oberfläche zeigt die Liste unter Einstellungen → KI.
"""

from __future__ import annotations

import os
from pathlib import Path

import cv_editor
import ki_provider
import lokale_ki
import plattform
import skill_gap

BASIS = plattform.arbeits_ordner()

MODUS_NAMEN = {
    "claude": "Claude Code",
    "codex": "Codex CLI",
    "opencode": "OpenCode",
    "gemini": "Gemini CLI",
    "custom": "Eigener CLI-Agent",
    "handoff": "Übergabe (Handoff)",
    "lokal": "Lokal (Qwen3.5 4B)",
    "aus": "Aus",
}

STATUS_RANG = {"fehlt": 0, "hinweis": 1, "ok": 2}


def _punkt(gruppe: str, name: str, status: str, detail: str,
           naechster: str = "", install_link: str = "") -> dict:
    return {"gruppe": gruppe, "name": name, "status": status,
            "detail": detail, "naechster": naechster, "install_link": install_link}


def _install_hinweis(werkzeug: str, os_typ: str | None = None) -> str:
    if os_typ and os_typ in ("macos", "windows", "linux"):
        return plattform._INSTALL_HINWEISE.get(werkzeug, {}).get(
            os_typ, plattform.hinweis_install(werkzeug)
        )
    return plattform.hinweis_install(werkzeug)


def pruefe_fakten(fakten: dict) -> dict:
    """Reine Auswertung – ohne Umgebungszugriffe, damit sie testbar bleibt."""
    ki = fakten.get("ki") or {}
    wt = fakten.get("werkzeuge") or {}
    web = fakten.get("web") or {}
    daten = fakten.get("daten") or {}
    os_typ = fakten.get("os") or plattform.os_name()

    modus = ki.get("modus") if ki.get("modus") in MODUS_NAMEN else "claude"
    agent = ki.get("agent") or {}
    agent_name = agent.get("name") or MODUS_NAMEN[modus]
    ist_cli = modus in ki_provider.CLI_MODI
    lokal_bereit = bool(ki.get("lokal_bereit"))

    if "installiert" in agent:
        cli_da = bool(agent.get("installiert"))
    elif modus == "claude":
        cli_da = bool(wt.get("claude"))
    else:
        cli_da = False

    punkte: list[dict] = []

    def _fehlt_cli_naechster() -> str:
        if modus == "custom":
            return ("Unter Einstellungen → KI einen gültigen Befehl (custom_cmd) "
                    "eintragen oder einen anderen Modus wählen.")
        return (f"{agent_name} installieren oder unter Einstellungen → KI einen "
                "anderen Modus (z. B. Übergabe oder Lokal) wählen.")

    def ki_einstieg(name: str, *, braucht_katalog: bool = False) -> None:
        if modus == "lokal" and not lokal_bereit:
            punkte.append(_punkt(
                "Lokale Einstiege", name, "fehlt",
                "Lokaler Modus gewählt, aber Ollama oder das Modell fehlt.",
                f"Einstellungen → KI: Ollama starten bzw. Modell herunterladen ({_install_hinweis('ollama', os_typ)})."))
        elif modus == "lokal":
            punkte.append(_punkt(
                "Lokale Einstiege", name, "ok",
                "Läuft über Ollama/Qwen auf diesem Rechner."))
        elif ist_cli:
            if not cli_da:
                grund = (
                    "Eigener CLI-Agent gewählt, aber `custom_cmd` fehlt oder ist nicht ausführbar."
                    if modus == "custom"
                    else f"{agent_name}-Modus gewählt, aber die CLI fehlt."
                )
                punkte.append(_punkt(
                    "Lokale Einstiege", name, "fehlt",
                    grund, _fehlt_cli_naechster()))
            else:
                punkte.append(_punkt(
                    "Lokale Einstiege", name, "ok",
                    f"Läuft im Cockpit über {agent_name}."))
        elif modus == "handoff":
            punkte.append(_punkt(
                "Lokale Einstiege", name, "hinweis",
                "Prompt-Übergabe bereit (Antigravity / IDE-Agenten) – kein direkter Modellaufruf im Cockpit.",
                "Übergabe-Prompt kopieren und im IDE-Agenten ausführen."))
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
        "KI-Modi", "Wechsel zwischen Agenten, Übergabe oder Aus", "ok",
        "Der Moduswechsel prüft kein lokales Modell und lädt nichts "
        "herunter; eine Einrichtung wird nur im lokalen Modus verlangt."))
    if modus == "handoff":
        punkte.append(_punkt(
            "KI-Modi", "Übergabe-Modus", "ok",
            "Prompt-Übergabe bereit (Antigravity / IDE-Agenten)."))
    if modus == "lokal":
        if lokal_bereit:
            punkte.append(_punkt("KI-Modi", "Lokales Modell", "ok",
                                 "Ollama erreichbar, Qwen3.5 4B vorhanden."))
        else:
            punkte.append(_punkt(
                "KI-Modi", "Lokales Modell", "fehlt",
                "Ollama nicht erreichbar oder Modell nicht eingerichtet.",
                f"Einstellungen → KI: Ollama starten bzw. Modell laden ({_install_hinweis('ollama', os_typ)})."))
    else:
        punkte.append(_punkt(
            "KI-Modi", "Lokales Modell", "hinweis",
            "Wird erst im lokalen Modus geprüft – CLI-Agenten, Übergabe und Aus "
            "funktionieren ohne Ollama."))

    # ---------- Lokale Einstiege ----------
    ki_einstieg("Lebenslauf & Zeugnisse importieren")
    ki_einstieg("Zertifikate & Nachweise auswerten")
    ki_einstieg("Stellenanalyse & Bewerbungsentwürfe")
    ki_einstieg("CV formulieren")
    ki_einstieg("Interview-Chat im Cockpit")
    ki_einstieg("Skill-Gap & Kursempfehlungen", braucht_katalog=True)
    punkte.append(_punkt("Lokale Einstiege", "Bewerbungsablauf vorbereiten",
                         "ok", "Legt Analysefälle an und pflegt Wiedervorlagen "
                         "im Tracker – ohne Modellaufruf."))
    if wt.get("chrome"):
        punkte.append(_punkt("Lokale Einstiege", "Bewerbungsmappe & PDF",
                             "ok", "Browser für PDF-Export gefunden (Chrome/Chromium/Edge)."))
    else:
        punkte.append(_punkt(
            "Lokale Einstiege", "Bewerbungsmappe & PDF", "fehlt",
            "Kein Chrome/Chromium/Edge gefunden – ohne ihn werden keine PDFs/Sammelmappen "
            "erzeugt.", _install_hinweis("chrome", os_typ)))

    # ---------- Werkzeuge ----------
    word_zweck = (
        "optional – sonst LibreOffice oder textutil + Chrome"
        if os_typ == "macos"
        else "optional – LibreOffice für .doc/.docx-Export empfohlen"
    )
    ocr_zweck = "nur für Scans und Bilder nötig"
    if os_typ == "macos":
        ocr_naechster = f"Tesseract ({_install_hinweis('tesseract', os_typ)}) oder Xcode Command Line Tools."
    else:
        ocr_naechster = _install_hinweis("tesseract", os_typ)

    werkzeuge = [
        ("Chrome / Chromium (PDF-Export)", wt.get("chrome"),
         "optional für Text-PDFs, nötig für Mappe", _install_hinweis("chrome", os_typ),
         "https://www.google.com/chrome/"),
        ("Poppler / pdftotext", wt.get("pdftotext"),
         "nötig für mehrseitige PDF-Texte", _install_hinweis("poppler", os_typ),
         "https://poppler.freedesktop.org/"),
        ("Texterkennung (OCR)", wt.get("ocr"),
         ocr_zweck, ocr_naechster, "https://tesseract-ocr.github.io/tessdoc/Installation.html"),
        ("Word / LibreOffice", wt.get("word") or wt.get("libreoffice"),
         word_zweck, _install_hinweis("libreoffice", os_typ), "https://www.libreoffice.org/download/download-libreoffice/"),
    ]
    for name, da, zweck, naechster, install_link in werkzeuge:
        if da:
            punkte.append(_punkt("Werkzeuge", name, "ok", f"Vorhanden ({zweck})."))
        else:
            punkte.append(_punkt("Werkzeuge", name, "hinweis",
                                 f"Fehlt ({zweck}).", naechster, install_link))

    if ist_cli:
        cli_label = agent_name if agent_name.endswith("CLI") else f"{agent_name} CLI"
        if cli_da:
            cli_detail = f"{agent_name} ist verfügbar."
            punkte.append(_punkt("Werkzeuge", cli_label, "ok", cli_detail))
        else:
            cli_detail = (
                "`custom_cmd` ist leer oder nicht ausführbar."
                if modus == "custom"
                else f"{agent_name} ist nicht installiert."
            )
            agent_links = {
                "claude": "https://code.claude.com/docs/en/setup",
                "codex": "https://developers.openai.com/codex/cli/",
                "opencode": "https://opencode.ai/docs/",
                "gemini": "https://geminicli.com/docs/get-started/installation/",
            }
            punkte.append(_punkt("Werkzeuge", cli_label, "fehlt",
                                 cli_detail, _fehlt_cli_naechster(), agent_links.get(modus, "")))
    elif modus == "handoff":
        punkte.append(_punkt("Werkzeuge", "Agenten-CLI", "hinweis",
                             "Im Übergabe-Modus nicht nötig (Antigravity / IDE-Agenten)."))
    else:
        punkte.append(_punkt("Werkzeuge", "Agenten-CLI", "hinweis",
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
    os_typ = plattform.os_name()
    agent = ki_provider.agent_info()
    modus = agent["id"]
    st = lokale_ki.status()
    keys = _env_keys()
    lo_da = bool(cv_editor._libreoffice())
    word_da = os_typ == "macos" and Path("/Applications/Microsoft Word.app").exists()
    return {
        "os": os_typ,
        "ki": {
            "modus": modus,
            "agent": agent,
            "lokal_bereit": bool(st.get("dienst_erreichbar")
                                 and st.get("modell_vorhanden")),
            "ollama_installiert": bool(st.get("ollama_installiert")),
            "dienst_erreichbar": bool(st.get("dienst_erreichbar")),
            "modell_vorhanden": bool(st.get("modell_vorhanden")),
        },
        "werkzeuge": {
            "chrome": bool(cv_editor._chrome()),
            "pdftotext": bool(cv_editor._pdftotext()),
            "ocr": bool(cv_editor._ocr_engine()),
            "word": word_da,
            "libreoffice": lo_da,
            "claude": bool(ki_provider.finde_cli("claude")),
        },
        "web": {"adzuna": {"ADZUNA_APP_ID", "ADZUNA_APP_KEY"} <= keys},
        "daten": {
            "profil": cv_editor.PROFIL_PFAD.exists(),
            "lebenslauf": cv_editor.LEBENSLAUF_PFAD.exists(),
            "tracker": (BASIS / "bewerbungen_tracker.csv").exists(),
            "kurskatalog": skill_gap.katalog_pfad().is_file(),
        },
    }


def pruefe() -> dict:
    return pruefe_fakten(umgebung())
