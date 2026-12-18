# Teilauftrag B1 – Agenten-Adapter und Konfiguration (`ki_provider.py`)

> **Gesamtplan:** [Plan-Multi-Agent-und-Cross-Platform.md](Plan-Multi-Agent-und-Cross-Platform.md) · **Aufwand:** Mittel–Hoch · **Abhängigkeiten:** A1 (für optimale PDF/Scan-Extraktion zusätzlich A2)

**Ziel:** Eine zentrale, erweiterbare Provider-Schicht `ki_provider.py` einführen, damit alle Headless-KI-Aufrufe in `analyse.py`, `cv_editor.py`, `unterlagen.py` und `cv_formulieren.py` nicht mehr fest auf `claude` beschränkt sind, sondern mit `claude`, `codex`, `opencode`, `gemini`, einem eigenen CLI-Befehl (`custom`), dem Übergabe-Modus (`handoff`), `lokal` (Ollama) und `aus` funktionieren.

## Betroffene Dateien

- **Erstellen:** `ki_provider.py`, `tests/test_ki_provider.py`
- **Ändern:** `lokale_ki.py` (`MODI` erweitern bzw. an `ki_provider.MODI` koppeln; bestehende Ollama-Funktionen bleiben unverändert)
- **Ändern:** `analyse.py` (`frage_ki` delegiert an `ki_provider.frage_json`; `_frage_claude` bleibt vorerst als dünner Wrapper für Tests)
- **Ändern:** `cv_editor.py` (`importiere_pdfs`, `zertifikat_auslesen`, `strukturiere_mit_claude` / `claude_datei` über `ki_provider` erreichbar; `_claude` → `ki_provider.finde_cli`)
- **Ändern:** `unterlagen.py` (`nachweis_auswerten` nutzt `ki_provider.datei_json`)
- **Ändern:** `cv_formulieren.py` (Statusfeld `claude` um `agent`/`ki` ergänzen, nutzt weiterhin `analyse.frage_ki`)
- **Ändern:** `jobscout_app.py` (`KI_STANDARD`, `_pruefe_einstellungen` akzeptiert `agent`, `modell`, `custom_cmd`, `custom_interactive_cmd` — alte `einstellungen.json` mit nur `{"ki": {"modus": "claude"}}` bleibt gültig!)

## Unterstützte Modi & geprüfte CLI-Adapter

| Modus-ID | Typ | Headless-Befehl (Argumentliste, **nie** `shell=True`) | Interaktiver Startbefehl | Besonderheit |
|---|---|---|---|---|
| `claude` | CLI | `[cli, "-p", "--output-format", "json", "--model", modell\|"sonnet"]` (+ optional `--allowedTools Read\|WebFetch`), Prompt per `stdin` | `[cli, prompt_inhalt]` | Standard für Abwärtskompatibilität |
| `codex` | CLI | `[cli, "exec", "--skip-git-repo-check", "--sandbox", "read-only", "--ephemeral", "-o", out_txt, ("--output-schema", schema_json), ("-m", modell), ("-i", bild), "-"]`, Prompt per `stdin` | `[cli, prompt_inhalt]` | Nutzt `--output-last-message` und natives `--output-schema`! |
| `opencode` | CLI | `[cli, "run", "--format", "json", "--standalone", "--archived", ("-m", modell)]`, Prompt per `stdin` → JSONL-Events `type=="text"` zusammenfügen | `[cli]` + Hinweis auf Prompt-Datei | Kein `--auto` in Headless-Extraktion nötig |
| `gemini` | CLI | `[cli, "-p", "Antworte ausschließlich auf die Eingabe von stdin.", "-o", "json", "--approval-mode", "plan", ("-m", modell)]`, Prompt per `stdin` | `[cli, "-i", prompt_inhalt]` | Read-only über `--approval-mode plan` |
| `custom` | CLI | Konfigurierbare Argumentliste (JSON-Array oder `shlex.split`, `shell=False`) mit Platzhaltern `{prompt_file}`, `{output_file}`, `{schema_file}`, `{cwd}` | Konfigurierbare `custom_interactive_cmd` | Erlaubt beliebige neue Agenten ohne Code-Änderung |
| `handoff` | Übergabe | Kein Subprocess; wirft `HandoffErforderlich(prompt_datei, text)` bzw. liefert strukturiertes Objekt für UI-Kopierdialog | Prompt-Datei unter `.cockpit/` + Zwischenablage | Für Antigravity, Cursor, VS Code Copilot usw. |
| `lokal` | Ollama | Bestehender Weg über `lokale_ki.chat_json` / `lokale_ki.chat` | Cockpit-Ablauf | Keine Änderung am Ollama-Ablauf |
| `aus` | Aus | Kein Aufruf | Nur manuelle Arbeit | Keine Änderung |

## Konfigurationsschema in `einstellungen.json`

```json
{
  "ki": {
    "modus": "claude",
    "modell": "",
    "custom_cmd": "",
    "custom_interactive_cmd": ""
  }
}
```

- Fehlt `ki` oder `modus`, bleibt der Standard `"claude"`.
- Unbekannte Werte fallen sicher auf `"claude"` zurück (wie bisher in `tests/test_lokale_ki.py`).
- `modell` ist optional (leer = Agenten-Standard bzw. `"sonnet"` bei Claude).
- `custom_cmd` darf nur Befehle ohne Shell-Metazeichen-Ausführung über `shlex.split(..., posix=os.name != "nt")` parsen; ein leerer Befehl liefert beim Testen/Aufruf eine klare Fehlermeldung.

## Schnittstellen (`ki_provider.py`)

```python
MODI = ("claude", "codex", "opencode", "gemini", "custom", "handoff", "lokal", "aus")
CLI_MODI = ("claude", "codex", "opencode", "gemini", "custom")

class HandoffErforderlich(RuntimeError):
    """Wird im Modus 'handoff' ausgelöst; trägt prompt_datei und prompt."""
    def __init__(self, prompt: str, prompt_datei: Path | None = None): ...

def ki_konfig() -> dict: ...                   # liest einstellungen.json["ki"] mit Defaults
def aktiver_modus() -> str: ...
def agent_info(modus: str | None = None) -> dict: ...
    # {"id", "name", "typ": "cli|handoff|lokal|aus", "installiert": bool,
    #  "cli_pfad": str|None, "supports_read": bool, "supports_web": bool, "supports_image": bool}
def alle_agenten_status() -> list[dict]: ...   # startet nichts, lädt nichts herunter
def finde_cli(modus: str) -> str | None: ...   # nutzt plattform.finde_werkzeug + bekannte Pfade
def frage_json(prompt: str, schema: dict | None = None, *,
               timeout: int = 300, tools: str = "",
               bilder: list[Path] | None = None) -> dict: ...
def datei_json(datei: Path, prompt: str, schema: dict, *,
               timeout: int = 240) -> dict: ...
    # Extrahiert Text vorab via cv_editor.dokument_text() für alle Agenten ohne natives PDF-Read.
    # claude: Read-Tool wie bisher | codex: bei PNG/JPG zusätzlich -i <datei>, bei PDF Text | sonstige: Text.
def chat_json(nachrichten: list[dict], schema: dict, *,
              timeout: int = 300) -> dict: ...
    # Grundlage für Teilauftrag B3 (Interview-Chat):
    # lokal -> lokale_ki.chat(nachrichten, schema=schema)
    # CLI-Modi -> baut strukturierten Mehrrunden-Prompt + JSON-Schema-Hinweis -> frage_json()
def baue_interaktiv_cmd(modus: str, prompt_datei: Path, prompt_text: str) -> list[str] | None: ...
    # None bei handoff/lokal/aus oder wenn CLI fehlt.
```

## Schritte

- [ ] **Step 1: `tests/test_ki_provider.py` mit Fehlschlag-Tests anlegen**
  - `test_unbekannter_modus_und_fehlende_datei_fallen_auf_claude`
  - `test_claude_adapter_baut_cmd_und_parst_json_result`
  - `test_codex_adapter_nutzt_output_last_message_und_output_schema`
  - `test_opencode_adapter_baut_jsonl_text_events_zusammen`
  - `test_gemini_adapter_nutzt_plan_modus_und_json`
  - `test_custom_adapter_ersetzt_platzhalter_ohne_shell_true` (und lehnt fehlendes `custom_cmd` ab)
  - `test_handoff_schreibt_prompt_datei_und_wirft_handoff_erforderlich`
  - `test_timeout_und_kaputtes_json_geben_klare_fehlermeldung`
  - `test_datei_json_extrahiert_pdf_text_fuer_codex_und_opencode`
  - `test_chat_json_routed_lokal_und_cli_modi`
- [ ] **Step 2: Tests ausführen und Fehlschlagen bestätigen**
  Run: `python3 -m unittest tests/test_ki_provider.py -v`
  Expected: FAIL (`ModuleNotFoundError: No module named 'ki_provider'`)
- [ ] **Step 3: `ki_provider.py` implementieren**
  - Alle `subprocess.run`-Aufrufe laufen mit `env=plattform.erweitere_env()`, `timeout=timeout` und in einem temporären Arbeitsverzeichnis (`cwd=tmp`, außer `claude` Read im Datei-Ordner) – kein ungewollter Projektkontext bei reiner Textextraktion.
  - Temporäre Schema-/Output-Dateien werden im `TemporaryDirectory` angelegt und danach automatisch gelöscht.
  - JSONL-Parser für `opencode`: sammelt `text`-Chunks, extrahiert über gemeinsames JSON-Extracting-Helferchen das Ergebnisobjekt.
- [ ] **Step 4: Bestehende Aufrufer umstellen**
  - `lokale_ki.MODI = ki_provider.MODI` (oder Import aus `ki_provider` ohne Zirkelimport: `ki_provider` importiert `lokale_ki` erst bei Bedarf/direkt, `lokale_ki` definiert eigene `OLLAMA_*`-Konstanten).
  - `analyse.frage_ki()` ruft `ki_provider.frage_json()` auf (und meldet bei `tools="WebFetch"` für Agenten ohne Web-Support klar, dass der Anzeigentext eingefügt oder als PDF hochgeladen werden soll).
  - `cv_editor.importiere_pdfs()` und `cv_editor.zertifikat_auslesen()` sowie `unterlagen.nachweis_auswerten()` delegieren an `ki_provider.frage_json()` / `datei_json()` (bestehender `claude`-Pfad bleibt 1:1 kompatibel, sodass `tests/test_analyse_lokal.py`, `tests/test_dokumente_lokal.py` und `tests/test_lokale_ki.py` weiter bestehen!).
  - `jobscout_app._pruefe_einstellungen()` akzeptiert `KI_STANDARD = {"modus": "claude", "modell": "", "custom_cmd": "", "custom_interactive_cmd": ""}`.
- [ ] **Step 5: Tests ausführen**
  Run: `python3 -m unittest tests/test_ki_provider.py tests/test_analyse_lokal.py tests/test_dokumente_lokal.py tests/test_lokale_ki.py tests/test_cv_formulieren.py -v`
  Expected: PASS (alle grün).
- [ ] **Step 6: Commit** (`feat: add multi-agent provider layer ki_provider.py`).

## Abnahme

- Alle 8 Modi (`claude`, `codex`, `opencode`, `gemini`, `custom`, `handoff`, `lokal`, `aus`) sind in `ki_provider.py` definiert und per Unit-Test geprüft.
- Alte `einstellungen.json`-Dateien funktionieren ohne Migration weiterhin mit `claude`.
- Kein `shell=True`, keine automatischen Downloads, klares Verhalten bei Timeout oder ungültigem JSON.
- Alle bestehenden `claude`- und `lokal`-Tests bleiben grün.
