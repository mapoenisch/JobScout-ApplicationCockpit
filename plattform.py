#!/usr/bin/env python3
"""Plattform-Adapter für macOS, Windows und Linux (reine Standardbibliothek).

Bündelt alle betriebssystemspezifischen Zugriffe für Pfade, Werkzeugsuche,
Browser, Ollama, Datei-/Ordner-Öffnen, Terminal-Start, Python-.venv und
Desktop-Benachrichtigungen.
"""
from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

_CREATE_NEW_PROCESS_GROUP = 0x00000200
_DETACHED_PROCESS = 0x00000008

_LINUX_TERMINALS = (
    "x-terminal-emulator",
    "gnome-terminal",
    "konsole",
    "xfce4-terminal",
    "mate-terminal",
    "kitty",
    "alacritty",
)

_INSTALL_HINWEISE: dict[str, dict[str, str]] = {
    "poppler": {
        "macos": "brew install poppler",
        "linux": "sudo apt install poppler-utils",
        "windows": "winget install oschwartz10612.Poppler",
    },
    "tesseract": {
        "macos": "brew install tesseract tesseract-lang",
        "linux": "sudo apt install tesseract-ocr tesseract-ocr-deu",
        "windows": "winget install UB-Mannheim.TesseractOCR",
    },
    "libreoffice": {
        "macos": "brew install --cask libreoffice",
        "linux": "sudo apt install libreoffice",
        "windows": "winget install TheDocumentFoundation.LibreOffice",
    },
    "chrome": {
        "macos": "brew install --cask google-chrome",
        "linux": "sudo apt install chromium",
        "windows": "winget install Google.Chrome",
    },
    "ollama": {
        "macos": "brew install --cask ollama (oder https://ollama.com/download)",
        "linux": "curl -fsSL https://ollama.com/install.sh | sh",
        "windows": "winget install Ollama.Ollama",
    },
}


def os_name() -> str:
    """Gibt 'macos', 'windows' oder 'linux' zurück."""
    plat = sys.platform
    if plat == "darwin":
        return "macos"
    if plat in ("win32", "cygwin"):
        return "windows"
    return "linux"


def programm_ordner() -> Path:
    """Ordner der Programmmodule und mitgelieferten Ressourcen."""
    return Path(__file__).resolve().parent


def daten_ordner() -> Path:
    """Plattformüblicher, beschreibbarer Datenordner für die Desktop-App."""
    home = Path.home()
    system = os_name()
    if system == "macos":
        return home / "Library" / "Application Support" / "JobScout"
    if system == "windows":
        return Path(os.environ.get("APPDATA") or home / "AppData" / "Roaming") / "JobScout"
    xdg = Path(os.environ.get("XDG_DATA_HOME") or home / ".local" / "share")
    return (xdg if xdg.is_absolute() else home / ".local" / "share") / "jobscout"


def arbeits_ordner() -> Path:
    """Aktive Datenbasis. Ein normaler Quellcode-Start bleibt im Projekt."""
    explizit = os.environ.get("JOBSCOUT_DATA_DIR")
    if explizit:
        return Path(explizit).expanduser().resolve()
    if getattr(sys, "frozen", False):
        return daten_ordner().resolve()
    return programm_ordner()


def _join_win(basis: str, *teile: str) -> str:
    return basis.rstrip("\\/") + "\\" + "\\".join(t.strip("\\/") for t in teile)


def erweitere_env(env: dict | None = None) -> dict:
    """Ergänzt plattformübliche Bin-Ordner mit os.pathsep (nie fest ':')."""
    out = dict(os.environ if env is None else env)
    system = os_name()
    home = str(Path.home())
    if system == "macos":
        extra = [
            "/opt/homebrew/bin",
            "/usr/local/bin",
            str(Path(home) / ".local" / "bin"),
            str(Path(home) / ".opencode" / "bin"),
        ]
    elif system == "windows":
        extra = []
        local = out.get("LOCALAPPDATA") or os.environ.get("LOCALAPPDATA")
        appdata = out.get("APPDATA") or os.environ.get("APPDATA")
        if local:
            extra.append(_join_win(local, "Programs", "Ollama"))
        if appdata:
            extra.append(_join_win(appdata, "npm"))
        extra.append(str(Path(home) / ".local" / "bin"))
    else:
        extra = [
            "/usr/local/bin",
            str(Path(home) / ".local" / "bin"),
            str(Path(home) / ".opencode" / "bin"),
        ]

    sep = os.pathsep
    bestehend = [p for p in out.get("PATH", "").split(sep) if p]
    kombiniert: list[str] = []
    for eintrag in [*extra, *bestehend]:
        if eintrag and eintrag not in kombiniert:
            kombiniert.append(eintrag)
    out["PATH"] = sep.join(kombiniert)
    return out


def finde_werkzeug(name: str, extra: list[str] | None = None) -> str | None:
    """Sucht ein Kommandozeilen-Werkzeug im PATH und anschließend in extra."""
    gefunden = shutil.which(name)
    if gefunden:
        return gefunden
    for p in extra or ():
        if Path(p).exists():
            return p
    return None


def finde_chrome() -> str | None:
    """Sucht Chrome, Chromium, Edge oder Brave auf macOS, Windows und Linux."""
    system = os_name()
    if system == "macos":
        kandidaten = (
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        )
        for p in kandidaten:
            if Path(p).exists():
                return p
        return (
            shutil.which("google-chrome")
            or shutil.which("chromium")
            or shutil.which("brave-browser")
        )

    if system == "windows":
        wurzeln = [
            os.environ.get("ProgramFiles", ""),
            os.environ.get("ProgramFiles(x86)", ""),
            os.environ.get("LOCALAPPDATA", ""),
        ]
        relative = (
            ("Google", "Chrome", "Application", "chrome.exe"),
            ("Chromium", "Application", "chrome.exe"),
            ("Microsoft", "Edge", "Application", "msedge.exe"),
            ("BraveSoftware", "Brave-Browser", "Application", "brave.exe"),
        )
        for wurzel in wurzeln:
            if not wurzel:
                continue
            for rel in relative:
                kandidat = Path(wurzel).joinpath(*rel)
                if kandidat.exists():
                    return str(kandidat)
        for cmd in ("chrome", "msedge", "chromium", "brave"):
            gefunden = shutil.which(cmd)
            if gefunden:
                return gefunden
        return None

    for cmd in ("google-chrome", "chromium", "chromium-browser", "brave-browser", "microsoft-edge"):
        gefunden = shutil.which(cmd)
        if gefunden:
            return gefunden
    return None


def finde_python_venv(basis: Path) -> str:
    """Bevorzugt eine lokale .venv im Projektordner, sonst sys.executable."""
    basis = Path(basis)
    if os_name() == "windows":
        kandidaten = (basis / ".venv" / "Scripts" / "python.exe",)
    else:
        kandidaten = (
            basis / ".venv" / "bin" / "python3",
            basis / ".venv" / "bin" / "python",
        )
    for kandidat in kandidaten:
        if kandidat.exists():
            return str(kandidat)
    return sys.executable


def python_kommando(modus: str, skript: Path, python: str = sys.executable) -> list[str]:
    """Interne CLI-Aufrufe auch ohne separat installiertes Python ermöglichen."""
    if not getattr(sys, "frozen", False):
        return [python, str(skript)]
    if modus not in ("scout", "radar", "render-cv"):
        raise ValueError("Unbekannte interne Aufgabe")
    exe = Path(sys.executable)
    if os_name() == "windows":
        exe = exe.with_name("JobScoutWorker.exe")
    return [str(exe), "--worker", modus]


def worker_optionen() -> dict:
    if getattr(sys, "frozen", False) and os_name() == "windows":
        return {"creationflags": subprocess.CREATE_NO_WINDOW}
    return {}


def desktop_fehler(nachricht: str):
    """Fehlermeldung auch beim Start per Doppelklick sichtbar machen."""
    if os_name() == "windows":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, nachricht, "JobScout", 0x10)
    elif os_name() == "macos":
        subprocess.run(["osascript", "-e", 'on run argv', "-e",
                        'display alert "JobScout" message (item 1 of argv)',
                        "-e", "end run", nachricht], check=False)
    else:
        print(nachricht, file=sys.stderr)


def pfad_in(pfad: str | Path, *basen: str | Path) -> Path:
    """Kanonischer Pfad, der innerhalb einer der Basen liegen muss.

    Bewusst mit realpath + normcase + startswith (CodeQL-tauglich und
    Windows-sicher bei Groß-/Kleinschreibung und Laufwerksbuchstaben).
    """
    ziel = os.path.realpath(pfad)
    ziel_norm = os.path.normcase(ziel)
    praefixe = tuple(
        os.path.normcase(os.path.join(os.path.realpath(b), "")) for b in basen
    )
    if not ziel_norm.startswith(praefixe):
        raise ValueError("Pfad nicht erlaubt")
    return Path(ziel)


def oeffne_pfad(ziel: Path, im_ordner: bool = False) -> dict:
    """Öffnet eine Datei oder einen Ordner im Standardprogramm des OS."""
    ziel = Path(ziel)
    system = os_name()
    if system == "macos":
        cmd = ["open", "-R", str(ziel)] if im_ordner else ["open", str(ziel)]
        subprocess.run(cmd, check=True)
        return {"ok": True}

    if system == "windows":
        if im_ordner:
            if ziel.is_dir():
                subprocess.run(["explorer", str(ziel)], check=False)
            else:
                subprocess.run(["explorer", f"/select,{ziel}"], check=False)
        else:
            # Über getattr aufrufen, damit POSIX-Tests os.startfile(create=True) patchen können.
            getattr(os, "startfile")(str(ziel))
        return {"ok": True}

    # Linux / POSIX-Fallback
    if im_ordner and not ziel.is_dir():
        subprocess.run(["xdg-open", str(ziel.parent)], check=True)
        return {
            "ok": True,
            "hinweis": "Ordner geöffnet (Dateiauswahl wird unter Linux nicht direkt unterstützt).",
        }
    subprocess.run(["xdg-open", str(ziel)], check=True)
    return {"ok": True}


def verfuegbares_terminal() -> str | None:
    """Gibt das verfügbare GUI-Terminal des Systems zurück (oder None)."""
    system = os_name()
    if system == "macos":
        return "Terminal"
    if system == "windows":
        return "wt" if shutil.which("wt") else "cmd"
    for term in _LINUX_TERMINALS:
        if shutil.which(term):
            return term
    return None


def _escape_applescript(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def _befehl_text(cmd: list[str]) -> str:
    if os_name() == "windows":
        return subprocess.list2cmdline(cmd)
    return shlex.join(cmd)


def _ist_unsicher_windows_arg(term: str, cmd: list[str]) -> bool:
    """Prüft auf Argument-Zeichen, die wt oder cmd /c start als Befehlstrenner deuten."""
    verboten = (";", "\r", "\n") if term == "wt" else ("&", "|", "^", "%", "<", ">", ";", "\r", "\n")
    return any(z in arg for arg in cmd for z in verboten)


def oeffne_im_terminal(
    cmd: list[str], cwd: Path, prompt_datei: Path | None = None
) -> dict:
    """Startet cmd in einem neuen Terminalfenster (ohne shell=True für dynamische Daten)."""
    cwd = Path(cwd)
    term = verfuegbares_terminal()
    befehl_str = _befehl_text(cmd)
    if not term:
        ergebnis: dict = {
            "ok": True,
            "gestartet": False,
            "befehl": befehl_str,
        }
        if prompt_datei is not None:
            ergebnis["prompt_datei"] = str(prompt_datei)
        return ergebnis

    system = os_name()
    if system == "macos":
        shell_zeile = f"cd {shlex.quote(str(cwd))} && {shlex.join(cmd)}"
        script = f'tell application "Terminal" to do script "{_escape_applescript(shell_zeile)}"'
        subprocess.run(["osascript", "-e", script], check=True)
        subprocess.run(["osascript", "-e", 'tell application "Terminal" to activate'], check=False)
        return {"ok": True, "gestartet": True, "terminal": term}

    if system == "windows":
        if _ist_unsicher_windows_arg(term, cmd):
            ergebnis = {
                "ok": True,
                "gestartet": False,
                "befehl": befehl_str,
            }
            if prompt_datei is not None:
                ergebnis["prompt_datei"] = str(prompt_datei)
            return ergebnis
        if term == "wt":
            subprocess.Popen(["wt", "-d", str(cwd), *cmd])
        else:
            subprocess.Popen(
                ["cmd", "/c", "start", "", "/D", str(cwd), *cmd],
                creationflags=_CREATE_NEW_PROCESS_GROUP | _DETACHED_PROCESS,
            )
        return {"ok": True, "gestartet": True, "terminal": term}

    # Linux
    if term == "gnome-terminal":
        start = [term, f"--working-directory={cwd}", "--", *cmd]
    elif term == "konsole":
        start = [term, "--workdir", str(cwd), "-e", *cmd]
    elif term == "xfce4-terminal":
        start = [term, f"--working-directory={cwd}", "-x", *cmd]
    elif term == "mate-terminal":
        start = [term, f"--working-directory={cwd}", "-x", *cmd]
    elif term == "kitty":
        start = [term, "--directory", str(cwd), *cmd]
    elif term == "alacritty":
        start = [term, "--working-directory", str(cwd), "-e", *cmd]
    else:
        start = [term, "-e", *cmd]
    subprocess.Popen(start, cwd=str(cwd), start_new_session=True)
    return {"ok": True, "gestartet": True, "terminal": term}


def benachrichtige(titel: str, text: str) -> None:
    """Zeigt eine Desktop-Benachrichtigung (best-effort, nie Exceptions nach außen)."""
    system = os_name()
    try:
        if system == "macos":
            t = _escape_applescript(titel)
            m = _escape_applescript(text)
            subprocess.run(
                ["osascript", "-e", f'display notification "{m}" with title "{t}"'],
                check=False,
                capture_output=True,
                timeout=10,
            )
        elif system == "linux":
            notify = shutil.which("notify-send")
            if notify:
                subprocess.run(
                    [notify, titel, text],
                    check=False,
                    capture_output=True,
                    timeout=10,
                )
        # Windows: stilles Überspringen
    except (OSError, subprocess.SubprocessError):
        pass


def hinweis_install(werkzeug: str) -> str:
    """Verständlicher Installations-Kurzbefehl pro Betriebssystem."""
    eintrag = _INSTALL_HINWEISE.get(werkzeug.lower())
    if not eintrag:
        return f"Bitte {werkzeug} für {os_name()} installieren."
    return eintrag.get(os_name(), eintrag["linux"])


def ollama_pfade() -> list[str]:
    """Plattformübliche Suchpfade für die Ollama-CLI."""
    system = os_name()
    if system == "macos":
        return [
            "/opt/homebrew/bin/ollama",
            "/usr/local/bin/ollama",
            "/Applications/Ollama.app/Contents/Resources/ollama",
        ]
    if system == "windows":
        pfade: list[str] = []
        local = os.environ.get("LOCALAPPDATA")
        if local:
            pfade.append(_join_win(local, "Programs", "Ollama", "ollama.exe"))
        return pfade
    return [
        "/usr/local/bin/ollama",
        "/usr/bin/ollama",
        str(Path.home() / ".local" / "bin" / "ollama"),
    ]


def starte_ollama_prozess(befehl: str | None) -> bool:
    """Startet Ollama im Hintergrund (macOS-App oder CLI)."""
    system = os_name()
    mac_app = Path("/Applications/Ollama.app")
    if system == "macos" and mac_app.exists():
        subprocess.run(["open", "-a", "Ollama"], check=False)
        return True
    if not befehl:
        return False
    if system == "windows":
        subprocess.Popen(
            [befehl, "serve"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=_CREATE_NEW_PROCESS_GROUP | _DETACHED_PROCESS,
        )
        return True
    subprocess.Popen(
        [befehl, "serve"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    return True
