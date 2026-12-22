#!/usr/bin/env python3
"""Plattformübergreifender Starter für JobScout-Agenten-Workflows (macOS/Windows/Linux).

Aufruf:
    python3 run_agent_workflow.py [bewerbung|skill_gap] [claude|codex|opencode|gemini|custom|handoff]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import ki_provider
import plattform

BASIS = Path(__file__).resolve().parent

WORKFLOW_DATEIEN = {
    "bewerbung": BASIS / "prompt_bewerbungs_workflow.txt",
    "skill_gap": BASIS / "prompt_skill_gap_analyse.txt",
}

_MAX_INLINE_PROMPT = 7000


def starte(workflow: str = "bewerbung", modus: str | None = None) -> dict:
    if workflow not in WORKFLOW_DATEIEN:
        raise ValueError(
            f"Unbekannter Workflow: {workflow!r} (erlaubt: {', '.join(WORKFLOW_DATEIEN)})"
        )
    prompt_datei = WORKFLOW_DATEIEN[workflow]
    if not prompt_datei.exists():
        raise FileNotFoundError(f"Prompt-Datei nicht gefunden: {prompt_datei.name}")

    prompt = prompt_datei.read_text(encoding="utf-8")
    if plattform.arbeits_ordner() != BASIS:
        from jobscout_app import oeffne_agent_im_terminal
        return oeffne_agent_im_terminal(prompt, workflow, modus)
    rel_datei = prompt_datei.relative_to(BASIS).as_posix()
    aktiv = modus if modus in ki_provider.MODI else ki_provider.aktiver_modus()

    cli_prompt = (
        f"Lies die Datei {rel_datei} vollständig und führe den Auftrag darin aus."
        if len(prompt) > _MAX_INLINE_PROMPT or plattform.os_name() == "windows"
        else prompt
    )
    cmd = ki_provider.baue_interaktiv_cmd(aktiv, prompt_datei, cli_prompt)
    if cmd is None:
        return {
            "ok": True,
            "gestartet": False,
            "modus": aktiv,
            "prompt_datei": rel_datei,
            "hinweis": "Prompt bereit – in Antigravity/deinen Agenten kopieren.",
        }

    ergebnis = plattform.oeffne_im_terminal(cmd, BASIS, prompt_datei)
    if ergebnis.get("gestartet"):
        return {
            "ok": True,
            "gestartet": True,
            "agent": aktiv,
            "terminal": ergebnis.get("terminal", ""),
            "prompt_datei": rel_datei,
        }
    return {
        "ok": True,
        "gestartet": False,
        "agent": aktiv,
        "befehl": ergebnis.get("befehl", ""),
        "prompt_datei": rel_datei,
    }


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    workflow = args[0] if len(args) >= 1 else "bewerbung"
    modus = args[1] if len(args) >= 2 else None
    try:
        ergebnis = starte(workflow, modus)
    except Exception as e:  # noqa: BLE001
        print(f"Fehler: {e}", file=sys.stderr)
        return 1
    print(json.dumps(ergebnis, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
