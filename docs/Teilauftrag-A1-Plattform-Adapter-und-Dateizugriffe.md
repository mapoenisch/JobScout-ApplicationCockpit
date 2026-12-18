# Teilauftrag A1 – Plattform-Adapter und Dateizugriffe

> **Gesamtplan:** [Plan-Multi-Agent-und-Cross-Platform.md](Plan-Multi-Agent-und-Cross-Platform.md) · **Aufwand:** Mittel · **Abhängigkeiten:** keine

**Ziel:** Alle Betriebssystem-spezifischen Zugriffe für Pfade, Werkzeugsuche, Browser, Ollama, Datei/Ordner-Öffnen, Terminal-Start, Python-`.venv` und Desktop-Benachrichtigungen in `plattform.py` bündeln, damit JobScout ohne `osascript`/`open`/macOS-`PATH` auf macOS, Windows und Linux startet und Basisaktionen ausführt.

## Betroffene Dateien

- **Erstellen:** `plattform.py`, `tests/test_plattform.py`
- **Erstellen:** `start_cockpit.bat`, `start_cockpit.ps1` (Windows-Doppelklick/PowerShell ohne feste Pfade)
- **Ändern:** `cv_editor.py` (`_werkzeug`, `_pdftotext`, `_chrome`, `sicher_in`, `PATH`-Aufbau)
- **Ändern:** `skills/lebenslauf-stellenanpassung-cockpitversion/scripts/render_cv.py` (`chrome()`, `CHROME_PFADE`)
- **Ändern:** `jobscout_app.py` (`_find_python_scout`, `oeffne_datei`)
- **Ändern:** `lokale_ki.py` (`_ollama_befehl`, `ist_installiert`, `starte_ollama`)
- **Ändern:** `job_scout.py` (`macos_benachrichtigung` → `desktop_benachrichtigung` mit Alias `macos_benachrichtigung`)
- **Ändern:** `run_cockpit.command`, `start_cockpit.sh`, `run_interview_prep.command` (relative Pfade `dirname "$0"` statt `/Users/marcpoenisch/Projekte/JobScout`, Linux `xdg-open`-Fallback)

## Schnittstellen (`plattform.py`)

```python
def os_name() -> str: ...                      # "macos" | "windows" | "linux"
def erweitere_env(env: dict | None = None) -> dict: ...
    # Ergänzt plattformübliche Bin-Ordner mit os.pathsep (nie fest ":").
    # macOS: /opt/homebrew/bin, /usr/local/bin, ~/.local/bin, ~/.opencode/bin
    # Linux: /usr/local/bin, ~/.local/bin, ~/.opencode/bin
    # Windows: %LOCALAPPDATA%\Programs\Ollama, %APPDATA%\npm, ~/.local/bin
def finde_werkzeug(name: str, extra: list[str] | None = None) -> str | None: ...
def finde_chrome() -> str | None: ...          # Chrome/Chromium/Edge/Brave auf macOS, Windows (%ProgramFiles%, %ProgramFiles(x86)%, %LOCALAPPDATA%), Linux (shutil.which)
def finde_python_venv(basis: Path) -> str: ... # Windows: .venv\Scripts\python.exe | POSIX: .venv/bin/python3, .venv/bin/python | Fallback: sys.executable
def pfad_in(pfad: str | Path, *basen: str | Path) -> Path: ...
    # Wie cv_editor.sicher_in(), zusätzlich os.path.normcase() für Windows (Case-Insensitivity & Laufwerke).
def oeffne_pfad(ziel: Path, im_ordner: bool = False) -> dict: ...
    # macOS: open / open -R
    # Windows: os.startfile(str(ziel)) / explorer /select,<ziel> (bei Verzeichnis: explorer <ziel>)
    # Linux: xdg-open <ziel> / xdg-open <ziel.parent> (wenn Datei)
    # Rückgabe: {"ok": True, "hinweis": "..."} (optionaler Hinweis falls -R nicht exakt unterstützt)
def verfuegbares_terminal() -> str | None: ...
    # macOS: "Terminal" (osascript) | Windows: "wt" oder "cmd"
    # Linux: erstes aus x-terminal-emulator, gnome-terminal, konsole, xfce4-terminal, mate-terminal, kitty, alacritty
def oeffne_im_terminal(cmd: list[str], cwd: Path, prompt_datei: Path | None = None) -> dict: ...
    # Startet cmd in neuem Terminalfenster (ohne shell=True für dynamische Daten).
    # Gibt {"ok": True, "gestartet": True, "terminal": "..."} zurück.
    # Ist kein GUI-Terminal verfügbar -> {"ok": True, "gestartet": False, "befehl": "...", "prompt_datei": "..."} statt Absturz.
def benachrichtige(titel: str, text: str) -> None: ...
    # macOS: osascript (mit sicherem Escaping gegen Anführungszeichen!)
    # Linux: notify-send (wenn vorhanden)
    # Windows: stilles Überspringen (oder optional PowerShell-Toast ohne Fehler bei Sperre)
def hinweis_install(werkzeug: str) -> str: ...
    # Verständlicher Kurzbefehl pro OS für poppler, tesseract, libreoffice, chrome, ollama
    # z. B. poppler -> macOS: "brew install poppler" | Linux: "sudo apt install poppler-utils" | Windows: "winget install oschwartz10612.Poppler"
def ollama_pfade() -> list[str]: ...
def starte_ollama_prozess(befehl: str | None) -> bool: ...
    # macOS: /Applications/Ollama.app via `open -a Ollama` oder `ollama serve`
    # Windows: CREATE_NEW_PROCESS_GROUP | DETACHED_PROCESS statt start_new_session
    # Linux: `ollama serve` mit start_new_session=True
```

## Schritte

- [ ] **Step 1: `tests/test_plattform.py` mit Fehlschlag-Tests anlegen**
  - `test_erweitere_env_nutzt_os_pathsep_und_windows_pfade` (patch `sys.platform="win32"`, `os.pathsep=";"` → kein `:` als Trenner vor `C:\...`)
  - `test_finde_chrome_alle_plattformen` (macOS `/Applications`, Windows `ProgramFiles`/`LOCALAPPDATA`, Linux `shutil.which("chromium")`)
  - `test_finde_python_venv_windows_und_posix` (`Scripts\python.exe` vs `bin/python3`)
  - `test_pfad_in_windows_gross_klein_und_traversal` (erlaubt `C:\Basis\a.pdf` gegen `c:\basis`, blockt `..\..\Windows\win.ini`)
  - `test_oeffne_pfad_pro_os` (mockt `subprocess.run` / `os.startfile` für `darwin`, `win32`, `linux`)
  - `test_oeffne_im_terminal_ohne_gui_liefert_befehl` (Linux ohne Terminal-Binary → `gestartet=False`, kein Raise)
  - `test_benachrichtige_escaped_anfuehrungszeichen_und_linux_notify_send`
- [ ] **Step 2: Tests ausführen und Fehlschlagen bestätigen**
  Run: `python3 -m unittest tests/test_plattform.py -v`
  Expected: FAIL (`ModuleNotFoundError: No module named 'plattform'`)
- [ ] **Step 3: `plattform.py` implementieren** (reine Standardbibliothek; `os.name`, `shutil.which`, `subprocess`, `sys.platform`, `pathlib.Path`).
- [ ] **Step 4: Bestehende Direktzugriffe umstellen**
  - `cv_editor._werkzeug` / `_pdftotext` / `_chrome` / `sicher_in` delegieren an `plattform`.
  - `render_cv.chrome()` prüft dieselbe Chrome-/Edge-/Brave-Liste über `plattform.finde_chrome()` (mit Fallback, falls `render_cv.py` eigenständig außerhalb des Repos aufgerufen wird).
  - `jobscout_app._find_python_scout()` → `plattform.finde_python_venv(BASIS)`.
  - `jobscout_app.oeffne_datei()` behält die **komplette** Freigabeliste unverändert bei, ersetzt nur `subprocess.run(["open", ...])` durch `plattform.oeffne_pfad(ziel, im_finder)`.
  - `lokale_ki.py` nutzt `plattform.ollama_pfade()` und `plattform.starte_ollama_prozess()`.
  - `job_scout.macos_benachrichtigung()` ruft `plattform.benachrichtige()` auf.
  - `PATH`-Ergänzungen mit `":"` in `analyse.py` und `cv_editor.py` auf `plattform.erweitere_env()` umstellen.
- [ ] **Step 5: Portable Startskripte aktualisieren bzw. ergänzen**
  - `run_cockpit.command`, `start_cockpit.sh`, `run_interview_prep.command`: `cd "$(dirname "$0")" || exit 1`, Browser-Öffnen via `open` (macOS) oder `xdg-open` (Linux), Python über `command -v python3`.
  - `start_cockpit.bat` und `start_cockpit.ps1`: wechseln per `%~dp0` bzw. `$PSScriptRoot` ins Repo, prüfen `py -3` / `python`, starten `jobscout_app.py`.
- [ ] **Step 6: Alle relevanten Tests ausführen**
  Run: `python3 -m unittest tests/test_plattform.py tests/test_oeffne_datei.py tests/test_cv_editor_sicherheit.py tests/test_lokale_ki.py tests/test_scout_task.py -v`
  Expected: PASS (alle grün).
- [ ] **Step 7: Commit** (`feat: add cross-platform adapter plattform.py and portable launchers`).

## Abnahme

- Kein verbliebenes `"/opt/homebrew/bin:/usr/local/bin:"` in Python-Dateien.
- `oeffne_datei()` blockiert weiterhin Pfade außerhalb der Freigabeliste (`tests/test_oeffne_datei.py` grün).
- `run_cockpit.command`, `start_cockpit.sh`, `run_interview_prep.command` enthalten keinen `/Users/marcpoenisch/...`-Pfad mehr.
- Windows- und Linux-Zweige sind über `tests/test_plattform.py` abgesichert.
