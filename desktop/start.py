"""JobScout im eigenen Fenster und interne Aufrufe der mitgelieferten CLI."""
from __future__ import annotations

import contextlib
import csv
import json
import os
import runpy
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.request
import uuid
from pathlib import Path

if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import plattform
import datenverwaltung


class Einzelinstanz:
    """Betriebssystemseitige Sperre, die auch nach einem Absturz frei wird."""

    def __init__(self, basis: Path):
        basis.mkdir(parents=True, exist_ok=True)
        self.sperre = plattform.pfad_in(basis / ".jobscout-desktop.lock", basis)
        self.aktivierung = plattform.pfad_in(basis / ".jobscout-desktop.focus", basis)
        self.aktivierung.touch(exist_ok=True)
        self.letzte_aktivierung = self._signal()
        self.datei = None

    def __enter__(self):
        self.datei = self.sperre.open("a+b")
        self.datei.seek(0)
        try:
            if plattform.os_name() == "windows":
                import msvcrt
                msvcrt.locking(self.datei.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.datei.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.datei.close()
            self.datei = None
            # Die Windows-Uhr kann in beiden Instanzen denselben Zeitstempel liefern.
            self.aktivierung.write_bytes(uuid.uuid4().bytes)
            return False
        return True

    def __exit__(self, *exc):
        if self.datei is not None:
            self.datei.close()

    def _signal(self):
        with self.aktivierung.open("rb") as f:
            return f.read(16)

    def fokus_angefordert(self):
        aktuell = self._signal()
        if len(aktuell) != 16:  # während des Schreibens beim nächsten Abruf erneut prüfen
            return False
        angefordert = aktuell != self.letzte_aktivierung
        self.letzte_aktivierung = aktuell
        return angefordert


def worker(modus: str, argumente: list[str]) -> int:
    # Die Aufrufer erhalten weiterhin UTF-8-JSON bzw. Aufgabenprotokolle.
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", line_buffering=True)
    sys.argv = [modus, *argumente]
    if modus == "scout":
        import job_scout
        job_scout.main()
    elif modus == "radar":
        import skill_radar
        skill_radar.main()
    elif modus == "render-cv":
        from cv_formulieren import RENDERER
        runpy.run_path(str(RENDERER), run_name="__main__")
    else:
        raise ValueError(f"Unbekannte Aufgabe: {modus}")
    return 0


def version() -> str:
    marker = plattform.programm_ordner() / "desktop-version.txt"
    return marker.read_text(encoding="utf-8").strip() if marker.is_file() else "entwicklung"


@contextlib.contextmanager
def cockpit():
    import jobscout_app as app

    server = app.server_erstellen(freier_port=True, version=version())
    stop = threading.Event()
    kalender = threading.Thread(target=app.kalender_loop, args=(stop,))
    server_thread = threading.Thread(target=server.serve_forever)
    kalender.start()
    server_thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        stop.set()
        server.shutdown()
        server_thread.join()
        server.server_close()
        kalender.join()
        app.tasks_abwarten()


def bestand(basis: Path, name: str) -> Path:
    if name == "standard":
        return basis
    if not name.startswith("bestand-") or len(name) != 40 or not name[8:].isalnum():
        raise ValueError("Ungültige Ordnerwahl. Bitte die letzte Sicherung prüfen.")
    if (basis / name).is_symlink():
        raise ValueError("Verknüpfungen sind als Datenbestand nicht zulässig.")
    ziel = plattform.pfad_in(basis / name, basis)
    if not ziel.is_dir():
        raise ValueError("Der gewählte Bestand fehlt. Bitte den Datenordner wiederherstellen.")
    return ziel


def datenwahl(basis: Path) -> Path:
    datei = plattform.pfad_in(basis / ".datenwahl", basis)
    if not datei.exists():
        return basis
    return bestand(basis, datei.read_text(encoding="utf-8").strip())


def merke_ordner(basis: Path, ziel: Path):
    datei = plattform.pfad_in(basis / ".datenwahl", basis)
    tmp = plattform.pfad_in(basis / ".datenwahl.tmp", basis)
    tmp.write_text("standard" if basis == ziel else ziel.name, encoding="utf-8")
    os.replace(tmp, datei)


def uebernahme(basis, bisher, quelle, bestaetigen):
    """Erst nach Prüfung und Bestätigung auf eine neue Kopie umschalten."""
    ziel = plattform.pfad_in(basis / ("bestand-" + uuid.uuid4().hex), basis)
    if quelle == bisher or not any((quelle / f).is_file() for f in
            ("profil.json", "bewerbungen_tracker.csv", "einstellungen.json",
             "lebenslauf.json", "eigene_stellen.json", "termine.json", "jobs_gesehen.db",
             "analyse/faelle.json", ".cockpit/einrichtung.json")):
        raise ValueError("Bitte einen anderen JobScout-Datenordner wählen.")
    info = datenverwaltung.vorschau(quelle, ziel)
    if not bestaetigen(f"Von: {quelle}\nNach: {ziel}\n"
                       f"{info['dateien']} Dateien · {info['bytes']:,} Bytes\n"
                       "Auch persönliche Unterlagen und ggf. Zugangsdaten werden kopiert. "
                       "Sind das alte Cockpit und externe Abläufe beendet?"):
        return None
    if any(datenverwaltung._eintraege(bisher)):
        datenverwaltung.sichern(bisher, "vor Datenübernahme")
    datenverwaltung.migriere(quelle, ziel)
    return ziel


def auswahlfenster(window, webview, basis, bisher, stop):
    """Der Startdialog läuft vor dem Server. Pfade kommen nur vom nativen Ordnerdialog."""
    vorhanden = any(datenverwaltung._eintraege(bisher))
    def auswahl_laden():
        optionen = {"standard": basis}
        for p in sorted(basis.glob("bestand-*")):
            if p.is_dir() and not p.is_symlink() and len(p.name) == 40 and p.name[8:].isalnum():
                optionen[p.name] = bestand(basis, p.name)
        return optionen

    def anzeigen(meldung=""):
        wahl = [[name, str(pfad)] for name, pfad in auswahl_laden().items() if pfad != bisher]
        werte = json.dumps([wahl, str(bisher), "Bisherige Daten öffnen" if vorhanden else
                            "Mit leerer Pipeline beginnen", meldung], ensure_ascii=True)
        window.evaluate_js(r"""
          (() => {
            const [ordner, pfad, aktion, fehler] = %s;
            document.getElementById('info').textContent = 'Datenordner: ' + pfad +
              '\n\nDu kannst einen früheren Bestand in einen eigenen Ordner kopieren. Die Originaldaten bleiben erhalten.';
            document.getElementById('meldung').textContent = fehler;
            document.getElementById('weiter').textContent = aktion;
            const wechsel = document.getElementById('bestaende');
            wechsel.replaceChildren();
            for (const [id, ziel] of ordner) {
              const b = document.createElement('button');
              b.id = id;
              b.textContent = 'Anderen Bestand öffnen: ' + ziel;
              wechsel.append(b);
            }
            for (const b of document.querySelectorAll('button')) {
              b.disabled = false;
              b.onclick = () => {
                document.body.dataset.wahl = b.id;
                for (const x of document.querySelectorAll('button')) x.disabled = true;
              };
            }
            document.getElementById('weiter').focus();
          })()
        """ % werte)
    anzeigen()
    while not stop.is_set():
        aktion = window.evaluate_js("document.body.dataset.wahl || ''")
        if not aktion:
            time.sleep(.15)
            continue
        window.evaluate_js("delete document.body.dataset.wahl")
        try:
            if aktion == "weiter":
                ziel = bisher
            elif aktion in auswahl_laden():
                ziel = bestand(basis, aktion)
                if not window.create_confirmation_dialog("Bestand wechseln",
                        f"{ziel} öffnen? Der bisherige Datenstand bleibt separat erhalten."):
                    anzeigen()
                    continue
                if vorhanden:
                    datenverwaltung.sichern(bisher, "vor Ordnerwechsel")
            else:
                auswahl = window.create_file_dialog(webview.FileDialog.FOLDER)
                if not auswahl:
                    anzeigen()
                    continue
                quelle = Path(auswahl[0]).resolve()
                window.evaluate_js("document.getElementById('info').textContent='Daten werden geprüft …'")
                def bestaetigen(text):
                    ok = window.create_confirmation_dialog("Daten übernehmen", text)
                    if ok:
                        window.evaluate_js("document.getElementById('info').textContent='Kopiere und prüfe die Dateien …'")
                    return ok
                ziel = uebernahme(basis, bisher, quelle, bestaetigen)
                if not ziel:
                    anzeigen()
                    continue
            if ziel != bisher:
                inhalt = datenverwaltung._inhalt(ziel)
                tracker = plattform.pfad_in(ziel / "bewerbungen_tracker.csv", ziel)
                with tracker.open(encoding="utf-8-sig", newline="") if tracker.is_file() else contextlib.nullcontext([]) as f:
                    anzahl = sum(1 for _ in csv.DictReader(f, delimiter=";"))
                if not window.create_confirmation_dialog("Datenordner verwenden?",
                        f"{ziel}\n{anzahl} Bewerbungen · {sum(k.startswith('lebenslauf') or k == 'analyse/lebenslaeufe.json' for k in inhalt)} Lebenslaufdateien"
                        f" · {'Termine vorhanden' if 'termine.json' in inhalt else 'Keine Termindatei'}\nJetzt öffnen?"):
                    anzeigen("Die Kopie bleibt separat erhalten. Wähle den gewünschten Ordner.")
                    continue
            if stop.is_set():
                return bisher
            merke_ordner(basis, ziel)
            (basis / ".umzug-anfordern").unlink(missing_ok=True)
            return ziel
        except (ValueError, OSError) as exc:
            anzeigen(f"Übernahme abgebrochen. {exc} Bitte Ordner und freien Platz prüfen.")


def fenster_starten(einzelinstanz):
    import webview

    stop = threading.Event()
    webview.settings["ALLOW_DOWNLOADS"] = True
    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
    basis = plattform.arbeits_ordner()
    bisher = datenwahl(basis)
    auswahl = (basis / ".umzug-anfordern").exists() or (
        not (basis / ".datenwahl").exists() and not any(datenverwaltung._eintraege(basis)))
    html = (plattform.programm_ordner() / "app" / "desktop-start.html").read_text(encoding="utf-8")
    fehler = []
    geladen = threading.Event()
    gestartet = threading.Event()
    fertig = threading.Event()
    with contextlib.ExitStack() as stack:
        def starten(aktiv):
            os.environ["JOBSCOUT_DATA_DIR"] = str(aktiv)
            os.environ["JOBSCOUT_DESKTOP_BASIS"] = str(basis)
            return stack.enter_context(cockpit())

        window = webview.create_window("JobScout", None if auswahl else starten(bisher),
                                       html=html if auswahl else None, width=1280, height=850,
                                       min_size=(820, 600), text_select=True)
        minimiert = threading.Event()
        window.events.minimized += minimiert.set
        window.events.restored += minimiert.clear
        window.events.closed += stop.set
        window.events.loaded += geladen.set

        def auf_aktivierung_warten():
            gestartet.set()
            try:
                if stop.is_set():
                    return
                if auswahl:
                    while not stop.is_set() and not geladen.wait(.3):
                        pass
                    if stop.is_set():
                        return
                    aktiv = auswahlfenster(window, webview, basis, bisher, stop)
                    if stop.is_set():
                        return
                    window.load_url(starten(aktiv))
                while not stop.wait(0.3):
                    if einzelinstanz.fokus_angefordert():
                        if minimiert.is_set():
                            window.restore()
                        window.show()
            except Exception as exc:
                if not stop.is_set():
                    fehler.append(exc)
                    window.destroy()
            finally:
                fertig.set()

        try:
            webview.start(auf_aktivierung_warten,
                          gui="edgechromium" if plattform.os_name() == "windows" else None,
                          private_mode=False, storage_path=str(basis / ".jobscout-webview"))
        finally:
            stop.set()
            # Bei einem GUI-Startfehler läuft der Callback möglicherweise nie.
            if gestartet.is_set():
                fertig.wait()
        if fehler:
            raise fehler[0]


def smoke_test() -> int:
    """Prüft die gepackten Ressourcen und Worker ohne persönliche Daten oder Netzsuche."""
    with tempfile.TemporaryDirectory(prefix="jobscout-smoke-") as tmp:
        basis = Path(tmp)
        os.environ["JOBSCOUT_DATA_DIR"] = tmp
        (basis / "einstellungen.json").write_text(json.dumps({"profil": {
            "benachrichtigung_ab_score": 1000,
            "quellen": {name: False for name in ("arbeitsagentur", "arbeitnow", "adzuna", "himalayas")}
        }}), encoding="utf-8")
        (basis / "eigene_stellen.json").write_text(json.dumps([{
            "titel": "Inside Sales", "firma": "Testfirma", "ort": "Leipzig",
            "beschreibung": "SaaS, Salesforce, Inbound, Bestandskunden und CRM.",
        }]), encoding="utf-8")
        with cockpit() as url:
            for pfad, gesucht in (("/", "JobScout"), ("/app.js", "api/"), ("/api/jobs", "jobs")):
                with urllib.request.urlopen(url + pfad, timeout=15) as antwort:
                    assert gesucht in antwort.read().decode("utf-8")
            for name in ("scout", "radar"):
                anfrage = urllib.request.Request(url + "/api/task", data=json.dumps({"name": name}).encode(),
                                                 headers={"X-JobScout": "1", "Content-Type": "application/json"})
                with urllib.request.urlopen(anfrage, timeout=15) as antwort:
                    assert json.load(antwort)["ok"]
                frist = time.monotonic() + 60
                while True:
                    with urllib.request.urlopen(url + "/api/task?name=" + name, timeout=15) as antwort:
                        task = json.load(antwort)
                    if task["status"] != "läuft" or time.monotonic() >= frist:
                        break
                    time.sleep(0.1)
                assert task["status"] == "fertig", task
            assert (basis / "jobs_ranked.csv").is_file()
            assert (basis / "skill_report.html").is_file()
            with urllib.request.urlopen(url + "/api/jobs", timeout=15) as antwort:
                jobs = json.load(antwort)["jobs"]
            assert any(job["firma"] == "Testfirma" for job in jobs), jobs
            # Eine frische Desktop-Installation hat einen mitgelieferten
            # Kurskatalog, auch ohne kopierte Daten aus einem Checkout.
            mitgeliefert = plattform.programm_ordner() / "skill_gap_kurse.csv"
            assert mitgeliefert.is_file()
            with urllib.request.urlopen(url + "/api/skill_gap", timeout=15) as antwort:
                assert json.load(antwort)["katalog_anzahl"] > 0
            assert not (basis / "skill_gap_kurse.csv").exists()
            from cv_formulieren import RENDERER, SKILL_DIR
            befehl = plattform.python_kommando("render-cv", RENDERER)
            render = subprocess.run([*befehl, str(SKILL_DIR / "assets" / "beispiel_lebenslauf.json"),
                                     "--out", str(basis), "--html-only"], capture_output=True,
                                    check=True, timeout=60, **plattform.worker_optionen())
            assert Path(json.loads(render.stdout)["html"]).is_file()
    print("Desktop-Smoke-Test erfolgreich (Server, Suche, Radar, Kurskatalog, CV-Renderer).")
    return 0


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--worker":
        return worker(sys.argv[2], sys.argv[3:])
    if sys.argv[1:] == ["--smoke-test"]:
        return smoke_test()
    os.environ.setdefault("JOBSCOUT_DATA_DIR", str(plattform.daten_ordner()))
    os.environ.update(plattform.erweitere_env())
    basis = plattform.arbeits_ordner()
    instanz = Einzelinstanz(basis)
    with instanz as erste:
        if not erste:
            return 0
        # Windowed-Builds haben unter Windows keine Konsole. Fehler werden
        # im Datenordner protokolliert, auch wenn Start oder GUI scheitern.
        log = plattform.pfad_in(basis / ".cockpit" / "server.log", basis)
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8", buffering=1) as ausgabe:
            with contextlib.redirect_stdout(ausgabe), contextlib.redirect_stderr(ausgabe):
                try:
                    fenster_starten(instanz)
                except Exception:
                    traceback.print_exc()
                    plattform.desktop_fehler(f"JobScout konnte nicht starten. Details: {log}")
                    return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
