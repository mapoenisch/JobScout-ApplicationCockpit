"""Lokale Kopien, Sicherungen und Wiederherstellung der JobScout-Daten."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import tempfile
import uuid
from datetime import datetime
from pathlib import Path

import plattform

SICHERUNGEN = ".jobscout-sicherungen"
DATEN_ORDNER = frozenset({
    ".cockpit", "analyse", "bewerbungen", "formulieren", "interview", "unterlagen",
})
DATEN_DATEIEN = frozenset({
    ".env", "profil.json", "lebenslauf.json", "einstellungen.json",
    "praeferenzen.json", "nachweise.json", "begriffe_eigen.json", "termine.json",
    "eigene_stellen.json", "jobs_behalten.json", "linkedin_treffer.json",
    "jobs_gesehen.db", "jobs_gesehen.db-wal", "jobs_gesehen.db-shm",
    "jobs_gesehen.db-journal", "lauf.log", "jobs_report.html", "skill_report.html",
})


def _ist_datendatei(name: str) -> bool:
    return (name in DATEN_DATEIEN or Path(name).suffix.casefold() in
            {".csv", ".pdf", ".docx", ".doc"} or
            name.startswith("kurs_empfehlungen_") and name.endswith(".md"))


def _eintraege(basis: Path) -> list[Path]:
    """Nur bekannte Nutzerdaten an der Wurzel, keine Programmdateien."""
    eintraege = []
    for p in sorted(basis.iterdir()):
        if p.name not in DATEN_ORDNER and not _ist_datendatei(p.name):
            continue
        if p.is_symlink() or (p.name in DATEN_ORDNER and not p.is_dir()) or (
                p.name not in DATEN_ORDNER and not p.is_file()):
            raise ValueError(f"Unzulässiger Dateneintrag: {p.name}")
        if p.name == ".cockpit":
            # Das Serverlog kann vom laufenden Starter geöffnet sein. Die
            # übrigen Laufzeitdaten (Einrichtung, Prompts usw.) sind Nutzerdaten.
            for kind in sorted(p.iterdir()):
                if kind.name == "server.log":
                    continue
                if kind.is_symlink():
                    raise ValueError(f"Symbolischer Link in Daten: {kind.name}")
                eintraege.append(plattform.pfad_in(kind, basis))
        else:
            eintraege.append(plattform.pfad_in(p, basis))
    return eintraege


def _inhalt(basis: Path) -> dict[str, dict]:
    """Erfasst alle Dateien einschließlich leerer Verzeichnisse."""
    basis = basis.resolve()
    ergebnis = {}
    for p in _eintraege(basis):
        kandidaten = [p, *sorted(p.rglob("*"))] if p.is_dir() else [p]
        for datei in kandidaten:
            if datei.is_symlink():
                raise ValueError(f"Symbolischer Link in Daten: {datei.name}")
            plattform.pfad_in(datei, basis)
            rel = datei.relative_to(basis).as_posix()
            if datei.is_dir():
                ergebnis[rel] = {"typ": "ordner"}
            elif datei.is_file():
                stat = datei.stat()
                digest = hashlib.sha256()
                with datei.open("rb") as f:
                    for block in iter(lambda: f.read(1024 * 1024), b""):
                        digest.update(block)
                ergebnis[rel] = {"typ": "datei", "bytes": stat.st_size,
                                 "sha256": digest.hexdigest()}
            else:
                raise ValueError(f"Unzulässiger Dateneintrag: {datei.name}")
    return ergebnis


def _kopiere(quelle: Path, ziel: Path) -> dict:
    quelle = quelle.resolve()
    vorher = _inhalt(quelle)
    for p in _eintraege(quelle):
        datei = ziel / p.relative_to(quelle)
        datei.parent.mkdir(parents=True, exist_ok=True)
        if p.is_dir():
            shutil.copytree(p, datei, symlinks=True)
        else:
            shutil.copy2(p, datei, follow_symlinks=False)
    if _inhalt(ziel) != vorher or _inhalt(quelle) != vorher:
        raise ValueError("Daten wurden während der Kopie geändert oder unvollständig kopiert.")
    return vorher


def _statistik(inhalt: dict) -> dict:
    dateien = [v for v in inhalt.values() if v["typ"] == "datei"]
    return {"dateien": len(dateien), "bytes": sum(v["bytes"] for v in dateien)}


def vorschau(quelle: Path, ziel: Path) -> dict:
    """Nur bekannte Daten zählen. Die Prüfsummen werden erst beim Kopieren berechnet."""
    if not quelle.is_dir():
        raise ValueError("Bitte den bisherigen JobScout-Datenordner auswählen.")
    quelle, ziel = quelle.resolve(), ziel.resolve()
    if quelle == ziel or quelle in ziel.parents or ziel in quelle.parents:
        raise ValueError("Quell- und Zielordner müssen getrennt sein.")
    if ziel.exists():
        raise ValueError("Das Ziel ist belegt. Bitte einen anderen Ordner wählen.")
    anzahl = umfang = 0
    for pfad in _eintraege(quelle):
        for datei in (pfad.rglob("*") if pfad.is_dir() else [pfad]):
            if datei.is_symlink():
                raise ValueError("Die Auswahl enthält Verknüpfungen.")
            if datei.is_file():
                anzahl += 1
                umfang += datei.stat().st_size
    if not anzahl:
        raise ValueError("Keine JobScout-Daten gefunden. Bitte die Auswahl prüfen.")
    if shutil.disk_usage(ziel.parent).free < umfang:
        raise ValueError("Zu wenig Speicherplatz für die Übernahme.")
    return {"dateien": anzahl, "bytes": umfang}


def migriere(quelle: Path, ziel: Path) -> dict:
    """Kopiert in einen neuen Datenordner. Die Quelle bleibt erhalten."""
    if not quelle.is_dir():
        raise ValueError("Der Quellordner fehlt.")
    quelle, ziel = quelle.resolve(), ziel.resolve()
    if quelle == ziel or quelle in ziel.parents or ziel in quelle.parents:
        raise ValueError("Quell- und Zielordner müssen getrennt sein.")
    if ziel.exists():
        raise ValueError("Der Zielordner existiert bereits. Bitte einen neuen Ordner wählen.")
    ziel.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".jobscout-umzug-", dir=ziel.parent) as tmp:
        kopie = Path(tmp) / "daten"
        kopie.mkdir(mode=0o700)
        inhalt = _kopiere(quelle, kopie)
        if ziel.exists():
            raise ValueError("Der Zielordner wurde inzwischen angelegt.")
        kopie.rename(ziel)
    return _statistik(inhalt)


def _sicherungsordner(basis: Path) -> Path:
    if (basis / SICHERUNGEN).is_symlink():
        raise ValueError("Ungültiger Sicherungsordner.")
    return plattform.pfad_in(basis / SICHERUNGEN, basis)


def sichern(basis: Path, grund: str = "manuell") -> dict:
    basis = basis.resolve()
    ordner = _sicherungsordner(basis)
    ordner.mkdir(mode=0o700, exist_ok=True)
    kennung = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:8]
    with tempfile.TemporaryDirectory(prefix=".kopie-", dir=ordner) as tmp:
        paket = Path(tmp) / "paket"
        daten = paket / "daten"
        daten.mkdir(parents=True)
        inhalt = _kopiere(basis, daten)
        info = {"id": kennung, "zeit": datetime.now().isoformat(timespec="seconds"),
                "grund": grund, **_statistik(inhalt)}
        (paket / "manifest.json").write_text(
            json.dumps({"info": info, "inhalt": inhalt}, ensure_ascii=False),
            encoding="utf-8")
        paket.rename(ordner / kennung)
    return info


def _paket(basis: Path, kennung: str) -> Path:
    if not isinstance(kennung, str) or not re.fullmatch(r"\d{8}-\d{6}-[0-9a-f]{8}", kennung):
        raise ValueError("Ungültige Sicherung.")
    ordner = _sicherungsordner(basis)
    # Die Kennung dient ausschließlich zum Abgleich mit lokalen Einträgen.
    # Der tatsächlich verwendete Pfad stammt aus dem Sicherungsordner.
    if ordner.is_dir():
        for paket in ordner.iterdir():
            if paket.name == kennung and not paket.is_symlink() and paket.is_dir():
                return plattform.pfad_in(paket, ordner)
    raise ValueError("Sicherung nicht gefunden.")


def _manifest(paket: Path) -> dict:
    manifest = paket / "manifest.json"
    daten = paket / "daten"
    if manifest.is_symlink() or daten.is_symlink() or not daten.is_dir():
        raise ValueError("Ungültige Sicherung.")
    return json.loads(manifest.read_text(encoding="utf-8"))


def liste(basis: Path) -> list[dict]:
    ordner = _sicherungsordner(basis)
    ergebnis = []
    if not ordner.is_dir():
        return ergebnis
    for p in sorted(ordner.iterdir(), reverse=True):
        if p.name.startswith(".") or p.is_symlink() or not p.is_dir():
            continue
        try:
            ergebnis.append(_manifest(p)["info"] | {"id": p.name})
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return ergebnis


def wiederherstellen(basis: Path, kennung: str) -> dict:
    """Prüft die Sicherung und tauscht nur bekannte Dateneinträge aus."""
    basis = basis.resolve()
    paket = _paket(basis, kennung)
    manifest = _manifest(paket)
    quelle = paket / "daten"
    if "inhalt" not in manifest:
        raise ValueError("Die Sicherung ist unvollständig und nicht prüfbar. Andere Sicherung "
                         "wählen oder benötigte Dateien von Hand kopieren aus: "
                         f"{SICHERUNGEN}/{kennung}/daten")
    if _inhalt(quelle) != manifest["inhalt"]:
        raise ValueError("Die Sicherung ist beschädigt.")
    # Vor jeder Wiederherstellung den aktuellen Stand unabhängig sichern.
    sicherung = sichern(basis, "vor Wiederherstellung")
    arbeit = Path(tempfile.mkdtemp(prefix=".wiederherstellen-", dir=basis))
    aufraeumen = True
    try:
        neu = arbeit / "neu"
        alt = arbeit / "alt"
        neu.mkdir()
        alt.mkdir()
        if _kopiere(quelle, neu) != manifest["inhalt"]:
            raise ValueError("Die Sicherung wurde zwischenzeitlich geändert.")
        verschoben = []
        eingesetzt = []
        try:
            for p in _eintraege(basis):
                rel = p.relative_to(basis)
                (alt / rel).parent.mkdir(parents=True, exist_ok=True)
                p.rename(alt / rel)
                verschoben.append(rel)
            for p in _eintraege(neu):
                rel = p.relative_to(neu)
                (basis / rel).parent.mkdir(parents=True, exist_ok=True)
                p.rename(basis / rel)
                eingesetzt.append(rel)
        except OSError:
            try:
                for name in reversed(eingesetzt):
                    (basis / name).rename(neu / name)
                for name in reversed(verschoben):
                    (alt / name).rename(basis / name)
            except OSError as fehler:
                # Auch bei einem zweiten Dateisystemfehler die Originale in
                # der Arbeitskopie und die unabhängige Sicherung behalten.
                aufraeumen = False
                raise OSError(f"Wiederherstellung unterbrochen. Sicherheitskopie: "
                              f"{sicherung['id']}. Arbeitsordner: {arbeit.name}") from fehler
            raise
    finally:
        if aufraeumen:
            shutil.rmtree(arbeit)
    return {"ok": True, "sicherheitskopie": sicherung, **_statistik(manifest["inhalt"])}


def vor_versionswechsel(basis: Path, version: str) -> dict | None:
    """Vom Desktop-Starter vor dem ersten Start einer neuen Version aufrufen."""
    if not version.strip():
        raise ValueError("Version fehlt.")
    basis.mkdir(parents=True, exist_ok=True)
    ordner = _sicherungsordner(basis)
    ordner.mkdir(mode=0o700, exist_ok=True)
    marker = ordner / "version"
    if marker.is_symlink():
        raise ValueError("Ungültiger Versionsmarker.")
    bisher = marker.read_text(encoding="utf-8") if marker.exists() else ""
    if bisher == version:
        return None
    info = sichern(basis, "vor Versionswechsel") if _eintraege(basis) else None
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=ordner,
                                     delete=False) as f:
        f.write(version)
        tmp = Path(f.name)
    tmp.replace(marker)
    return info


def update_ziel(quelle: Path) -> Path:
    return quelle.resolve().parent / (quelle.resolve().name + "-Sicherung-" +
                                      datetime.now().strftime("%Y%m%d-%H%M%S"))


def _merke_update_kopie(basis: Path, ziel: Path):
    ordner = _sicherungsordner(basis)
    ordner.mkdir(mode=0o700, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=ordner,
                                     delete=False) as datei:
        tmp = Path(datei.name)
        datei.write(str(ziel.resolve()))
    try:
        tmp.replace(ordner / ".update-kopie")
    finally:
        tmp.unlink(missing_ok=True)


def tracker_hinweis(basis: Path) -> str:
    if (basis / "bewerbungen_tracker.csv").exists():
        return ""
    # Der Verweis dient nur der Anzeige. Niemals das Ziel automatisch öffnen.
    ordner = _sicherungsordner(basis)
    marker = ordner / ".update-kopie"
    if marker.is_symlink():
        return "Tracker fehlt. Prüfe den Verweis auf die Update-Kopie im Sicherungsordner."
    if marker.exists():
        try:
            ziel = plattform.pfad_in(marker, ordner).read_text(encoding="utf-8")
        except (OSError, ValueError):
            ziel = "(Verweis nicht lesbar)"
        return (f"Tracker fehlt. Prüfe die letzte Update-Kopie unter {ziel}. "
                "Starte JobScout mit dem geprüften Ordner über JOBSCOUT_DATA_DIR "
                "oder nutze die Datenübernahme der Desktop-App.")
    # Die Datei selbst prüfen, damit auch ein unvollständiges Manifest warnt.
    if any((_paket(basis, s["id"]) / "daten" / "bewerbungen_tracker.csv").is_file()
           for s in liste(basis)):
        return "Tracker fehlt. Unter Einstellungen → Datensicherung zuerst die Sicherung prüfen und wiederherstellen."
    return ""


def tracker_unsicher(basis: Path) -> bool:
    return bool(tracker_hinweis(basis))


def main():
    parser = argparse.ArgumentParser(description="JobScout-Daten bei beendetem Cockpit kopieren.")
    parser.add_argument("aktion", choices=["umziehen", "update-kopie"])
    parser.add_argument("--quelle", type=Path, default=plattform.programm_ordner())
    parser.add_argument("--ziel", type=Path, default=None)
    args = parser.parse_args()
    ziel = args.ziel or (update_ziel(args.quelle) if args.aktion == "update-kopie"
                         else plattform.daten_ordner())
    try:
        ergebnis = migriere(args.quelle, ziel)
    except (OSError, ValueError) as exc:
        parser.error(f"Kopie fehlgeschlagen: {exc}. Vor dem Update ein neues, beschreibbares Ziel wählen.")
    if args.aktion == "update-kopie" and (ziel / "bewerbungen_tracker.csv").is_file():
        try:
            _merke_update_kopie(args.quelle, ziel)
        except (OSError, ValueError) as exc:
            parser.error(f"Kopie erstellt unter {ziel.resolve()}. Verweis konnte nicht gespeichert "
                         f"werden ({exc}). Vor dem Update den Zielpfad separat sichern.")
    print(json.dumps({**ergebnis, "ziel": str(ziel.resolve())}, ensure_ascii=False))


if __name__ == "__main__":
    main()
