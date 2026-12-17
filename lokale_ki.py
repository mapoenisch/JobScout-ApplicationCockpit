#!/usr/bin/env python3
"""
JobScout Cockpit – optionale lokale KI über Ollama (Qwen3.5 4B).

Nur Standardbibliothek. Ollama und das Modell sind freiwillig: Dieses Modul
startet nie von selbst einen Download oder eine Installation. Erst der
ausdrückliche Aufruf von starte_download() lädt das Modell.

    Einstellungen → KI   wählt zwischen Claude Code, Lokal und Aus
    /api/ki/status       meldet Installation, Dienst, Modell und Download
"""

from __future__ import annotations

import json
import shutil
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

BASIS = Path(__file__).resolve().parent
EINSTELLUNGEN_PFAD = BASIS / "einstellungen.json"

OLLAMA_URL = "http://127.0.0.1:11434"
MODELL = "qwen3.5:4b-q4_K_M"
MODELL_FAMILIE = "qwen3.5:4b"
MODELL_GROESSE = "3,3 GB"
INSTALL_LINK = "https://ollama.com/download"
MAC_APP = Path("/Applications/Ollama.app")

MODI = ("claude", "lokal", "aus")

# Zustand des laufenden Downloads – die Oberfläche fragt ihn regelmäßig ab.
_download_lock = threading.Lock()
_download = {"laeuft": False, "status": "", "prozent": 0.0,
             "fehler": "", "fertig": False}


# ============================================================
# 1. KI-MODUS AUS DEN EINSTELLUNGEN
# ============================================================

def ki_modus() -> str:
    """Gespeicherter Modus; ohne Einstellungen bleibt es beim bisherigen
    Claude-Pfad, damit bestehende Installationen unverändert laufen."""
    try:
        daten = json.loads(EINSTELLUNGEN_PFAD.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "claude"
    modus = (daten.get("ki") or {}).get("modus")
    return modus if modus in MODI else "claude"


# ============================================================
# 2. OLLAMA ERKENNEN (ohne etwas zu starten oder zu laden)
# ============================================================

def _ollama_befehl() -> str | None:
    gefunden = shutil.which("ollama")
    if gefunden:
        return gefunden
    for p in ("/opt/homebrew/bin/ollama", "/usr/local/bin/ollama",
              str(MAC_APP / "Contents/Resources/ollama")):
        if Path(p).exists():
            return p
    return None


def ist_installiert() -> bool:
    return _ollama_befehl() is not None or MAC_APP.exists()


def _get_json(pfad: str, timeout: float = 2.0) -> dict:
    with urllib.request.urlopen(OLLAMA_URL + pfad, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _post_json(pfad: str, daten: dict, timeout: float = 15):
    req = urllib.request.Request(
        OLLAMA_URL + pfad, data=json.dumps(daten).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=timeout)


def dienst_erreichbar() -> bool:
    try:
        _get_json("/api/tags", timeout=1.5)
        return True
    except (OSError, ValueError):
        return False


def modelle() -> list[str]:
    try:
        return [m.get("name", "") for m in
                _get_json("/api/tags").get("models", []) if m.get("name")]
    except (OSError, ValueError):
        return []


def passendes_modell(liste: list[str] | None = None) -> str | None:
    """Bevorzugt genau das vorgesehene Modell, sonst eine andere
    Qwen3.5-4B-Variante, damit ein vorhandener Download wiederverwendet wird."""
    namen = modelle() if liste is None else liste
    if MODELL in namen:
        return MODELL
    for name in namen:
        if name.startswith(MODELL_FAMILIE):
            return name
    return None


def ist_bereit() -> bool:
    """Ollama läuft und ein passendes Modell ist vorhanden (ohne Ausnahme)."""
    return bool(passendes_modell()) if dienst_erreichbar() else False


def info() -> dict:
    """Kompakter KI-Zustand für die Oberfläche – startet und lädt nichts."""
    modus = ki_modus()
    return {"modus": modus,
            "lokal_bereit": ist_bereit() if modus == "lokal" else False}


def pruefe_bereit():
    """Wirft einen verständlichen Fehler, wenn Lokal nicht nutzbar ist."""
    if not ist_installiert():
        raise ValueError("Ollama ist nicht installiert – bitte von "
                         f"{INSTALL_LINK} installieren.")
    if not dienst_erreichbar():
        raise ValueError("Ollama läuft nicht – bitte die Ollama-App starten.")
    if not passendes_modell():
        raise ValueError(f"Das lokale Modell {MODELL} ({MODELL_GROESSE}) ist "
                         "noch nicht eingerichtet – bitte unter Einstellungen "
                         "→ KI herunterladen.")


# ============================================================
# 3. OLLAMA STARTEN UND MODELL HERUNTERLADEN
# ============================================================

def starte_ollama() -> dict:
    """Startet Ollama auf ausdrücklichen Wunsch (macOS-App oder CLI)."""
    if dienst_erreichbar():
        return {"ok": True, "gestartet": True}
    if MAC_APP.exists():
        subprocess.run(["open", "-a", "Ollama"], check=False)
    else:
        befehl = _ollama_befehl()
        if not befehl:
            raise ValueError("Ollama ist nicht installiert – bitte von "
                             f"{INSTALL_LINK} installieren.")
        subprocess.Popen([befehl, "serve"], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(20):
        time.sleep(0.5)
        if dienst_erreichbar():
            return {"ok": True, "gestartet": True}
    raise RuntimeError("Ollama wurde gestartet, antwortet aber noch nicht – "
                       "bitte kurz warten und den Status neu laden.")


def _download_lauf():
    try:
        with _download_lock:
            _download.update(laeuft=True, status="Verbindung zu Ollama …",
                             prozent=0.0, fehler="", fertig=False)
        with _post_json("/api/pull", {"model": MODELL, "stream": True},
                        timeout=60) as r:
            for zeile in r:
                if not zeile.strip():
                    continue
                d = json.loads(zeile.decode("utf-8"))
                if d.get("error"):
                    raise RuntimeError(d["error"])
                gesamt, fertig = d.get("total") or 0, d.get("completed") or 0
                with _download_lock:
                    _download["status"] = d.get("status") or ""
                    if gesamt:
                        _download["prozent"] = round(fertig / gesamt * 100, 1)
        with _download_lock:
            _download.update(laeuft=False, fertig=True, prozent=100.0,
                             status="Modell eingerichtet")
    except Exception as e:  # noqa: BLE001 – Fehler landet im Status der UI
        with _download_lock:
            _download.update(laeuft=False, fehler=str(e), status="")


def starte_download() -> dict:
    """Lädt das Modell – nur nach ausdrücklichem Klick der Oberfläche."""
    if not dienst_erreichbar():
        raise ValueError("Ollama läuft nicht – bitte die Ollama-App starten.")
    if passendes_modell():
        return status()
    with _download_lock:
        laeuft = _download["laeuft"]
        if not laeuft:
            _download.update(laeuft=True, status="Wird vorbereitet …",
                             prozent=0.0, fehler="", fertig=False)
    # status() nimmt denselben Lock – deshalb erst nach dem Freigeben fragen.
    if laeuft:
        return status()
    threading.Thread(target=_download_lauf, daemon=True).start()
    return status()


# ============================================================
# 4. STATUS FÜR DIE OBERFLÄCHE
# ============================================================

def status() -> dict:
    installiert = ist_installiert()
    erreichbar = dienst_erreichbar() if installiert else False
    namen = modelle() if erreichbar else []
    with _download_lock:
        dl = dict(_download)
    return {
        "modell": MODELL,
        "modell_groesse": MODELL_GROESSE,
        "install_link": INSTALL_LINK,
        "ollama_installiert": installiert,
        "dienst_erreichbar": erreichbar,
        "modelle": namen,
        "modell_vorhanden": passendes_modell(namen) is not None,
        "modell_aktiv": passendes_modell(namen),
        "download": dl,
    }


# ============================================================
# 5. STRUKTURIERTE ANTWORTEN (JSON-Schema)
# ============================================================

def chat_json(prompt: str, schema: dict, modell: str | None = None) -> dict:
    """Fragt das lokale Modell und liefert geprüftes JSON zurück."""
    if not dienst_erreichbar():
        raise RuntimeError("Ollama ist nicht erreichbar – bitte die "
                           "Ollama-App starten.")
    name = modell or passendes_modell()
    if not name:
        raise RuntimeError("Das lokale Modell ist noch nicht eingerichtet – "
                           "bitte unter Einstellungen → KI herunterladen.")
    try:
        with _post_json("/api/chat", {
            "model": name,
            "stream": False,
            "format": schema,
            # Qwen3.5 denkt sonst, bis das Token-Limit greift, und liefert
            # gar kein Ergebnis. Für die Feld-Extraktion ist Denken unnötig.
            "think": False,
            "options": {"temperature": 0},
            "messages": [{"role": "user", "content": prompt}],
        }, timeout=300) as r:
            antwort = json.loads(r.read().decode("utf-8"))
    except OSError as e:
        raise RuntimeError(f"Ollama antwortet nicht: {getattr(e, 'reason', e)}") from e
    inhalt = (antwort.get("message") or {}).get("content") or ""
    try:
        daten = json.loads(inhalt)
    except ValueError as e:
        raise RuntimeError("Das Modell hat keine gültige JSON-Antwort "
                           "geliefert – bitte erneut versuchen.") from e
    if not isinstance(daten, dict):
        raise RuntimeError("Das Modell hat keine gültige JSON-Antwort "
                           "geliefert – bitte erneut versuchen.")
    return daten


def chat(nachrichten: list[dict], schema: dict | None = None,
         modell: str | None = None):
    """Mehrrunden-Chat: schickt den ganzen Verlauf an das lokale Modell.

    ``nachrichten`` ist eine Liste aus ``{"role": "system|user|assistant",
    "content": "..."}``. Ohne ``schema`` kommt der Antworttext zurück, mit
    ``schema`` ein geprüftes JSON-Dictionary. Der Verlauf wird nicht
    gespeichert – das übernimmt der Aufrufer.
    """
    if not isinstance(nachrichten, list) or not nachrichten:
        raise ValueError("Der Chat braucht mindestens eine Nachricht")
    geprueft = []
    for n in nachrichten:
        rolle = (n or {}).get("role", "")
        inhalt = (n or {}).get("content", "")
        if rolle not in ("system", "user", "assistant") or not isinstance(inhalt, str) \
                or not inhalt.strip():
            raise ValueError("Ungültige Chat-Nachricht – erwartet werden "
                             "role (system, user, assistant) und content")
        geprueft.append({"role": rolle, "content": inhalt})
    if not dienst_erreichbar():
        raise RuntimeError("Ollama ist nicht erreichbar – bitte die "
                           "Ollama-App starten.")
    name = modell or passendes_modell()
    if not name:
        raise RuntimeError("Das lokale Modell ist noch nicht eingerichtet – "
                           "bitte unter Einstellungen → KI herunterladen.")
    daten: dict = {
        "model": name,
        "stream": False,
        "think": False,
        "options": {"temperature": 0},
        "messages": geprueft,
    }
    if schema is not None:
        daten["format"] = schema
    try:
        with _post_json("/api/chat", daten, timeout=300) as r:
            antwort = json.loads(r.read().decode("utf-8"))
    except OSError as e:
        raise RuntimeError(f"Ollama antwortet nicht: {getattr(e, 'reason', e)}") from e
    inhalt = ((antwort.get("message") or {}).get("content") or "").strip()
    if schema is None:
        if not inhalt:
            raise RuntimeError("Das Modell hat keine Antwort geliefert – "
                               "bitte erneut versuchen.")
        return inhalt
    try:
        ergebnis = json.loads(inhalt)
    except ValueError as e:
        raise RuntimeError("Das Modell hat keine gültige JSON-Antwort "
                           "geliefert – bitte erneut versuchen.") from e
    if not isinstance(ergebnis, dict):
        raise RuntimeError("Das Modell hat keine gültige JSON-Antwort "
                           "geliefert – bitte erneut versuchen.")
    return ergebnis
