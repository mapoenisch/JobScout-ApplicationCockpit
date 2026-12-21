#!/usr/bin/env python3
"""Zentrale Multi-Agent-Provider-Schicht (reine Standardbibliothek).

Kapselt alle Headless- und Übergabe-Aufrufe für:
  - claude   (Claude Code CLI)
  - codex    (OpenAI Codex CLI)
  - opencode (OpenCode CLI)
  - gemini   (Google Gemini CLI)
  - custom   (konfigurierbare Argumentliste ohne shell=True)
  - handoff  (Prompt-Datei unter .cockpit/ + HandoffErforderlich)
  - lokal    (Ollama über lokale_ki.py)
  - aus      (keine KI-Aufrufe)

Startet nie Downloads oder Installationen.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import tempfile
import time
from pathlib import Path

import plattform

BASIS = Path(__file__).resolve().parent
EINSTELLUNGEN_PFAD = BASIS / "einstellungen.json"
HANDOFF_ORDNER = BASIS / ".cockpit"

MODI = ("claude", "codex", "opencode", "gemini", "custom", "handoff", "lokal", "aus")
CLI_MODI = ("claude", "codex", "opencode", "gemini", "custom")

KI_STANDARD = {
    "modus": "claude",
    "modell": "",
    "custom_cmd": "",
    "custom_interactive_cmd": "",
}

_BILD_ENDUNGEN = (".png", ".jpg", ".jpeg", ".webp")

_AGENT_META: dict[str, dict] = {
    "claude": {
        "name": "Claude Code",
        "typ": "cli",
        "supports_read": True,
        "supports_web": True,
        "supports_image": True,
    },
    "codex": {
        "name": "Codex CLI",
        "typ": "cli",
        "supports_read": False,
        "supports_web": False,
        "supports_image": True,
    },
    "opencode": {
        "name": "OpenCode",
        "typ": "cli",
        "supports_read": False,
        "supports_web": False,
        "supports_image": False,
    },
    "gemini": {
        "name": "Gemini CLI",
        "typ": "cli",
        "supports_read": False,
        "supports_web": False,
        "supports_image": False,
    },
    "custom": {
        "name": "Eigener CLI-Agent",
        "typ": "cli",
        "supports_read": False,
        "supports_web": False,
        "supports_image": False,
    },
    "handoff": {
        "name": "Übergabe (Handoff)",
        "typ": "handoff",
        "supports_read": False,
        "supports_web": False,
        "supports_image": False,
    },
    "lokal": {
        "name": "Lokale KI (Ollama)",
        "typ": "lokal",
        "supports_read": False,
        "supports_web": False,
        "supports_image": False,
    },
    "aus": {
        "name": "Aus (nur manuell)",
        "typ": "aus",
        "supports_read": False,
        "supports_web": False,
        "supports_image": False,
    },
}


class HandoffErforderlich(RuntimeError):
    """Wird im Modus 'handoff' ausgelöst; trägt prompt_datei und prompt."""

    def __init__(self, prompt: str, prompt_datei: Path | None = None):
        self.prompt = prompt
        self.prompt_datei = prompt_datei
        if prompt_datei is not None:
            hinweis = (
                f"Übergabe-Modus aktiv – Prompt wurde unter {prompt_datei} gespeichert."
            )
        else:
            hinweis = "Übergabe-Modus aktiv – Prompt bereit zur Übergabe."
        super().__init__(hinweis)


# ============================================================
# 1. KONFIGURATION & AGENTEN-STATUS
# ============================================================

def ki_konfig() -> dict:
    """Liest einstellungen.json['ki'] mit sicheren Defaults."""
    out = dict(KI_STANDARD)
    try:
        daten = json.loads(EINSTELLUNGEN_PFAD.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return out
    ki = daten.get("ki") if isinstance(daten, dict) else None
    if not isinstance(ki, dict):
        return out
    modus = ki.get("modus")
    out["modus"] = modus if modus in MODI else "claude"
    for feld in ("modell", "custom_cmd", "custom_interactive_cmd"):
        wert = ki.get(feld)
        if isinstance(wert, str):
            out[feld] = wert.strip()
    return out


def aktiver_modus() -> str:
    """Gibt den aktiven KI-Modus zurück (Standard: 'claude')."""
    return ki_konfig()["modus"]


def _extra_pfade(modus: str) -> list[str]:
    home = Path.home()
    if modus == "claude":
        return [
            "/opt/homebrew/bin/claude",
            "/usr/local/bin/claude",
            str(home / ".claude" / "local" / "claude"),
            str(home / ".local" / "bin" / "claude"),
        ]
    if modus == "codex":
        return [
            "/opt/homebrew/bin/codex",
            "/usr/local/bin/codex",
            str(home / ".local" / "bin" / "codex"),
        ]
    if modus == "opencode":
        return [
            str(home / ".opencode" / "bin" / "opencode"),
            "/opt/homebrew/bin/opencode",
            "/usr/local/bin/opencode",
            str(home / ".local" / "bin" / "opencode"),
        ]
    if modus == "gemini":
        return [
            "/opt/homebrew/bin/gemini",
            "/usr/local/bin/gemini",
            str(home / ".local" / "bin" / "gemini"),
        ]
    return []


def _parse_custom_cmd(raw: str) -> list[str]:
    """Parst einen eigenen CLI-Befehl als JSON-Array oder per shlex.split."""
    text = (raw or "").strip()
    if not text:
        return []
    if text.startswith("["):
        try:
            teile = json.loads(text)
        except ValueError as e:
            raise RuntimeError(f"Eigener CLI-Befehl ist kein gültiges JSON-Array: {e}") from e
        if not isinstance(teile, list) or not teile or not all(isinstance(x, str) for x in teile):
            raise RuntimeError("Eigener CLI-Befehl muss eine nicht-leere Liste von Texten sein.")
        return teile
    try:
        teile = shlex.split(text, posix=(os.name != "nt"))
    except ValueError as e:
        raise RuntimeError(f"Eigener CLI-Befehl konnte nicht gelesen werden: {e}") from e
    ergebnis: list[str] = []
    for t in teile:
        if os.name == "nt" and len(t) >= 2 and t[0] == t[-1] and t[0] in ('"', "'"):
            t = t[1:-1]
        if t:
            ergebnis.append(t)
    return ergebnis


def finde_cli(modus: str) -> str | None:
    """Sucht das CLI-Werkzeug des angegebenen Modus ohne es zu starten."""
    if modus in ("claude", "codex", "opencode", "gemini"):
        return plattform.finde_werkzeug(modus, _extra_pfade(modus))
    if modus == "custom":
        try:
            teile = _parse_custom_cmd(ki_konfig().get("custom_cmd", ""))
        except RuntimeError:
            return None
        if not teile:
            return None
        return plattform.finde_werkzeug(teile[0])
    return None


def agent_info(modus: str | None = None) -> dict:
    """Metadaten und Installationsstatus eines Modus (startet nichts)."""
    m = modus if modus in MODI else aktiver_modus()
    meta = _AGENT_META[m]
    cli_pfad = finde_cli(m) if meta["typ"] == "cli" else None
    if m == "custom":
        installiert = bool(cli_pfad)
    elif m == "lokal":
        import lokale_ki
        installiert = lokale_ki.ist_installiert()
    elif m in ("handoff", "aus"):
        installiert = True
    else:
        installiert = bool(cli_pfad)
    return {
        "id": m,
        "name": meta["name"],
        "typ": meta["typ"],
        "installiert": installiert,
        "cli_pfad": cli_pfad,
        "supports_read": meta["supports_read"],
        "supports_web": meta["supports_web"],
        "supports_image": meta["supports_image"],
    }


def alle_agenten_status() -> list[dict]:
    """Statusliste aller unterstützten Modi – startet nichts, lädt nichts."""
    return [agent_info(m) for m in MODI]


# ============================================================
# 2. HILFSFUNKTIONEN (JSON-EXTRAKTION, SUBPROCESS, HANDOFF)
# ============================================================

def json_aus_antwort(text: str, name: str = "KI") -> dict:
    """Extrahiert das erste JSON-Objekt aus einer Modellantwort."""
    bereinigt = (text or "").strip()
    bereinigt = re.sub(r"^```(?:json)?\s*|\s*```$", "", bereinigt)
    start, ende = bereinigt.find("{"), bereinigt.rfind("}")
    if start < 0 or ende <= start:
        raise RuntimeError(f"{name} hat keine gültige JSON-Antwort geliefert.")
    try:
        daten = json.loads(bereinigt[start:ende + 1])
    except ValueError as e:
        raise RuntimeError(f"{name} hat keine gültige JSON-Antwort geliefert.") from e
    if not isinstance(daten, dict):
        raise RuntimeError(f"{name} hat keine gültige JSON-Antwort geliefert.")
    return daten


def _opencode_text(roh: str) -> str:
    """Fügt Text-Chunks aus OpenCode JSONL-Events (type == 'text') zusammen."""
    teile: list[str] = []
    for zeile in (roh or "").splitlines():
        z = zeile.strip()
        if not z:
            continue
        try:
            event = json.loads(z)
        except ValueError:
            continue
        if not isinstance(event, dict) or event.get("type") != "text":
            continue
        part = event.get("part")
        if isinstance(part, dict) and isinstance(part.get("text"), str):
            teile.append(part["text"])
        elif isinstance(event.get("text"), str):
            teile.append(event["text"])
        elif isinstance(event.get("content"), str):
            teile.append(event["content"])
    return "".join(teile) if teile else roh


def _run_cli(
    name: str,
    cmd: list[str],
    prompt: str,
    *,
    timeout: int,
    cwd: Path,
) -> subprocess.CompletedProcess:
    env = plattform.erweitere_env()
    try:
        r = subprocess.run(
            cmd,
            input=prompt.encode("utf-8"),
            capture_output=True,
            timeout=timeout,
            cwd=str(cwd),
            env=env,
        )
    except subprocess.TimeoutExpired as e:
        raise RuntimeError(
            f"{name} hat zu lange gebraucht (Zeitüberschreitung nach {timeout} s) – "
            "bitte erneut versuchen."
        ) from e
    except OSError as e:
        raise RuntimeError(f"{name} konnte nicht gestartet werden: {e}") from e
    if r.returncode != 0:
        fehler = (
            r.stderr.decode("utf-8", "replace")
            or r.stdout.decode("utf-8", "replace")
        ).strip()[:400]
        raise RuntimeError(f"{name}-Aufruf fehlgeschlagen: {fehler}")
    return r


def _schreibe_handoff(prompt: str) -> Path:
    HANDOFF_ORDNER.mkdir(parents=True, exist_ok=True)
    zeit = time.strftime("%Y%m%d-%H%M%S")
    pfad = HANDOFF_ORDNER / f"handoff-{zeit}.md"
    if pfad.exists():
        pfad = HANDOFF_ORDNER / f"handoff-{zeit}-{time.time_ns() % 100000}.md"
    pfad.write_text(prompt, encoding="utf-8")
    return pfad


def _codex_schema(schema: dict) -> dict:
    """Kopie des Schemas mit additionalProperties: false an jedem Objekt.

    Codex' --output-schema nutzt strikte Structured Outputs: Dort muss jedes
    Objekt additionalProperties: false setzen – auch verschachtelte Objekte
    und Objekte innerhalb von Listen.
    """
    def strikt(wert):
        if isinstance(wert, list):
            return [strikt(x) for x in wert]
        if not isinstance(wert, dict):
            return wert
        out = {k: strikt(v) for k, v in wert.items()}
        if out.get("type") == "object" or "properties" in out:
            out["additionalProperties"] = False
        return out

    return strikt(schema)


# ============================================================
# 3. HEADLESS-AUFRUFE (frage_json, datei_json, chat_json)
# ============================================================

def _schema_hinweis(schema: dict) -> str:
    """JSON-Vorgabe für Provider ohne native Schema-Erzwingung."""
    return (
        "Antworte ausschließlich mit einem gültigen JSON-Objekt passend zu diesem Schema:\n"
        + json.dumps(schema, ensure_ascii=False)
    )


# Provider, deren CLI kein Schema entgegennimmt – dort muss die Vorgabe in
# den Prompt (Codex: --output-schema, Custom: {schema_file}, Lokal: chat_json).
_SCHEMA_IM_PROMPT = ("claude", "gemini", "opencode")


def frage_json(
    prompt: str,
    schema: dict | None = None,
    *,
    timeout: int = 300,
    tools: str = "",
    bilder: list[Path] | None = None,
    modus: str | None = None,
    cwd: Path | None = None,
) -> dict:
    """Führt eine strukturierte JSON-Anfrage über den aktiven KI-Modus aus."""
    cfg = ki_konfig()
    aktiv = modus if modus in MODI else cfg["modus"]
    modell = cfg.get("modell", "")

    if aktiv == "aus":
        raise RuntimeError(
            "Der KI-Modus ist aus – bitte unter Einstellungen → KI einen Modus "
            "wählen oder die Angaben manuell bearbeiten."
        )

    if aktiv == "handoff":
        pfad = _schreibe_handoff(prompt)
        raise HandoffErforderlich(prompt, prompt_datei=pfad)

    if aktiv == "lokal":
        if tools:
            raise RuntimeError(
                "Im lokalen Modus kann die KI keine Webseite abrufen – bitte "
                "den Anzeigentext einfügen oder die Anzeige als PDF hochladen."
            )
        import lokale_ki
        lokale_ki.pruefe_bereit()
        return lokale_ki.chat_json(prompt, schema or {})

    # Claude, Gemini und OpenCode erzwingen kein Schema über die CLI –
    # die JSON-Vorgabe muss in den Prompt.
    if schema and aktiv in _SCHEMA_IM_PROMPT:
        prompt = f"{prompt}\n\n{_schema_hinweis(schema)}"

    meta = _AGENT_META[aktiv]
    if tools and "WebFetch" in tools and not meta["supports_web"]:
        raise RuntimeError(
            f"{meta['name']} kann keine Webseite abrufen – bitte den Anzeigentext "
            "einfügen oder die Anzeige als PDF hochladen."
        )

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        arbeits_dir = Path(cwd) if cwd is not None else tmp_dir

        if aktiv == "claude":
            cli = finde_cli("claude")
            if not cli:
                raise RuntimeError("Claude Code (claude) wurde nicht gefunden")
            cmd = [cli, "-p", "--output-format", "json", "--model", modell or "sonnet"]
            if tools:
                cmd += ["--allowedTools", tools]
            r = _run_cli("Claude", cmd, prompt, timeout=timeout, cwd=arbeits_dir)
            roh = r.stdout.decode("utf-8", "replace")
            try:
                envelope = json.loads(roh)
                antwort = envelope.get("result", "") if isinstance(envelope, dict) else roh
            except ValueError:
                antwort = roh
            return json_aus_antwort(str(antwort), name="Claude")

        if aktiv == "codex":
            cli = finde_cli("codex")
            if not cli:
                raise RuntimeError("Codex CLI (codex) wurde nicht gefunden")
            out_txt = tmp_dir / "codex_out.txt"
            cmd = [
                cli, "exec",
                "--skip-git-repo-check",
                "--sandbox", "read-only",
                "--ephemeral",
                "-o", str(out_txt),
            ]
            if schema:
                schema_file = tmp_dir / "schema.json"
                schema_file.write_text(
                    json.dumps(_codex_schema(schema), ensure_ascii=False),
                    encoding="utf-8")
                cmd += ["--output-schema", str(schema_file)]
            if modell:
                cmd += ["-m", modell]
            for bild in bilder or ():
                cmd += ["-i", str(bild)]
            cmd.append("-")
            r = _run_cli("Codex", cmd, prompt, timeout=timeout, cwd=arbeits_dir)
            antwort = (
                out_txt.read_text(encoding="utf-8", errors="replace")
                if out_txt.exists() and out_txt.stat().st_size > 0
                else r.stdout.decode("utf-8", "replace")
            )
            return json_aus_antwort(antwort, name="Codex")

        if aktiv == "opencode":
            cli = finde_cli("opencode")
            if not cli:
                raise RuntimeError("OpenCode (opencode) wurde nicht gefunden")
            cmd = [cli, "run", "--format", "json", "--standalone", "--archived"]
            if modell:
                cmd += ["-m", modell]
            r = _run_cli("OpenCode", cmd, prompt, timeout=timeout, cwd=arbeits_dir)
            roh = r.stdout.decode("utf-8", "replace")
            return json_aus_antwort(_opencode_text(roh), name="OpenCode")

        if aktiv == "gemini":
            cli = finde_cli("gemini")
            if not cli:
                raise RuntimeError("Gemini CLI (gemini) wurde nicht gefunden")
            cmd = [
                cli,
                "-p", "Antworte ausschließlich auf die Eingabe von stdin.",
                "-o", "json",
                "--approval-mode", "plan",
            ]
            if modell:
                cmd += ["-m", modell]
            r = _run_cli("Gemini", cmd, prompt, timeout=timeout, cwd=arbeits_dir)
            roh = r.stdout.decode("utf-8", "replace")
            try:
                envelope = json.loads(roh)
                if isinstance(envelope, dict):
                    if envelope.get("response") is not None:
                        antwort = envelope["response"]
                    elif envelope.get("result") is not None:
                        antwort = envelope["result"]
                    else:
                        antwort = ""
                else:
                    antwort = roh
            except ValueError:
                antwort = roh
            return json_aus_antwort(str(antwort), name="Gemini")

        if aktiv == "custom":
            teile = _parse_custom_cmd(cfg.get("custom_cmd", ""))
            if not teile:
                raise RuntimeError(
                    "Kein eigener CLI-Befehl (custom_cmd) konfiguriert – bitte "
                    "unter Einstellungen → KI eintragen."
                )
            prompt_file = tmp_dir / "prompt.txt"
            output_file = tmp_dir / "output.txt"
            schema_file = tmp_dir / "schema.json"
            prompt_file.write_text(prompt, encoding="utf-8")
            schema_file.write_text(
                json.dumps(schema or {}, ensure_ascii=False), encoding="utf-8"
            )
            ersetzungen = {
                "{prompt_file}": str(prompt_file),
                "{output_file}": str(output_file),
                "{schema_file}": str(schema_file),
                "{cwd}": str(arbeits_dir),
            }
            cmd = []
            for teil in teile:
                for platzhalter, wert in ersetzungen.items():
                    teil = teil.replace(platzhalter, wert)
                cmd.append(teil)
            if cmd:
                cmd[0] = plattform.finde_werkzeug(cmd[0]) or cmd[0]
            r = _run_cli("Eigener CLI-Agent", cmd, prompt, timeout=timeout, cwd=arbeits_dir)
            antwort = (
                output_file.read_text(encoding="utf-8", errors="replace")
                if output_file.exists() and output_file.stat().st_size > 0
                else r.stdout.decode("utf-8", "replace")
            )
            return json_aus_antwort(antwort, name="Eigener CLI-Agent")

    raise RuntimeError(f"Unbekannter KI-Modus: {aktiv}")


def datei_json(
    datei: Path,
    prompt: str,
    schema: dict,
    *,
    timeout: int = 240,
    modus: str | None = None,
) -> dict:
    """Wertet eine Datei (PDF oder Bild) über den aktiven KI-Modus aus."""
    datei = Path(datei)
    aktiv = modus if modus in MODI else aktiver_modus()
    if aktiv == "aus":
        raise RuntimeError(
            "Der KI-Modus ist aus – bitte die Felder manuell ausfüllen oder "
            "unter Einstellungen → KI einen Modus wählen."
        )
    if aktiv == "handoff":
        try:
            rel_datei = datei.resolve().relative_to(BASIS.resolve()).as_posix()
        except ValueError:
            rel_datei = datei.name
        final_prompt = prompt.replace("{DATEI}", rel_datei)
        if "{TEXT}" in final_prompt:
            final_prompt = final_prompt.replace(
                "{TEXT}",
                f"(Datei im Übergabe-Modus nicht vorab ausgelesen: {rel_datei})",
            )
        else:
            final_prompt = f"{final_prompt}\n\nDatei: {rel_datei}"
        pfad = _schreibe_handoff(final_prompt)
        raise HandoffErforderlich(final_prompt, prompt_datei=pfad)

    suffix = datei.suffix.lower()
    bilder: list[Path] | None = None
    tools = ""
    cwd: Path | None = None
    text = ""

    if aktiv == "claude":
        tools = "Read"
        cwd = datei.parent
        if suffix == ".pdf":
            import cv_editor
            try:
                text = "Extrahierter Text (falls hilfreich):\n" + cv_editor.dokument_text(datei)[:12000]
            except RuntimeError:
                text = ""
    elif aktiv == "codex" and suffix in _BILD_ENDUNGEN:
        bilder = [datei]
    else:
        import cv_editor
        text = cv_editor.dokument_text(datei)

    final_prompt = prompt.replace("{DATEI}", str(datei))
    if "{TEXT}" in final_prompt:
        final_prompt = final_prompt.replace("{TEXT}", text)
    elif text:
        final_prompt = f"{final_prompt}\n\nExtrahierter Dokumenttext:\n{text}"

    return frage_json(
        final_prompt,
        schema=schema,
        timeout=timeout,
        tools=tools,
        bilder=bilder,
        modus=aktiv,
        cwd=cwd,
    )


def chat_json(
    nachrichten: list[dict],
    schema: dict,
    *,
    timeout: int = 300,
    modus: str | None = None,
) -> dict:
    """Mehrrunden-Chat mit erzwungenem JSON-Ergebnis."""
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
        geprueft.append({"role": rolle, "content": inhalt.strip()})

    aktiv = modus if modus in MODI else aktiver_modus()
    if aktiv == "aus":
        raise RuntimeError(
            "Der KI-Modus ist aus – bitte unter Einstellungen → KI einen Modus wählen."
        )
    if aktiv == "lokal":
        import lokale_ki
        lokale_ki.pruefe_bereit()
        return lokale_ki.chat(geprueft, schema=schema)

    rollen_name = {"system": "SYSTEM", "user": "NUTZER", "assistant": "ASSISTENT"}
    zeilen = [f"{rollen_name[n['role']]}:\n{n['content']}" for n in geprueft]
    prompt = "\n\n---\n\n".join(zeilen)
    if aktiv not in _SCHEMA_IM_PROMPT:
        prompt += "\n\n---\n\n" + _schema_hinweis(schema)
    return frage_json(prompt, schema=schema, timeout=timeout, modus=aktiv)


def baue_interaktiv_cmd(
    modus: str,
    prompt_datei: Path,
    prompt_text: str,
    cwd: Path | None = None,
) -> list[str] | None:
    """Baut den Startbefehl für eine interaktive Terminal-Sitzung.

    ``cwd`` ist das Arbeitsverzeichnis des Workflows; ohne Angabe wird der
    Ordner der Prompt-Datei verwendet.
    """
    if modus in ("handoff", "lokal", "aus") or modus not in MODI:
        return None
    if modus == "custom":
        raw = ki_konfig().get("custom_interactive_cmd", "")
        teile = _parse_custom_cmd(raw)
        if not teile:
            return None
        arbeits_dir = Path(cwd) if cwd is not None else Path(prompt_datei).parent
        ersetzungen = {
            "{prompt_file}": str(prompt_datei),
            "{cwd}": str(arbeits_dir),
        }
        cmd = []
        for teil in teile:
            for platzhalter, wert in ersetzungen.items():
                teil = teil.replace(platzhalter, wert)
            cmd.append(teil)
        return cmd

    cli = finde_cli(modus)
    if not cli:
        return None
    if modus in ("claude", "codex"):
        return [cli, prompt_text]
    if modus == "opencode":
        return [cli, "--prompt", prompt_text]
    if modus == "gemini":
        return [cli, "-i", prompt_text]
    return None
