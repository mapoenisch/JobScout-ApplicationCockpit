"""Erstellt ein App-Bundle und optional das Installationspaket."""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build" / "desktop"
DIST = ROOT / "dist" / "desktop"


def erstelle_dmg(staging: Path, dmg: Path):
    """Gelegentlich belegt der macOS-Runner das virtuelle Laufwerk noch kurz."""
    for versuch in range(4):
        r = subprocess.run(["hdiutil", "create", "-ov", "-volname", "JobScout",
                            "-srcfolder", str(staging), "-format", "UDZO", str(dmg)],
                           stderr=subprocess.PIPE, text=True, timeout=300, env={**os.environ, "LC_ALL": "C"})
        if not r.returncode:
            return
        print(r.stderr, file=sys.stderr)
        if "resource busy" not in r.stderr.lower() or versuch == 3:
            r.check_returncode()
        time.sleep(2 ** versuch)


def signieren(pfad: Path):
    """Verwendet nur bereits eingerichtete Identitäten auf dem Release-Rechner."""
    if sys.platform == "darwin":
        subprocess.run(["codesign", "--force", "--options", "runtime", "--timestamp",
                        "--sign", os.environ["JOBSCOUT_MAC_ID"], str(pfad)], check=True)
        subprocess.run(["codesign", "--verify", "--deep", "--strict", str(pfad)], check=True)
    else:
        subprocess.run(["signtool", "sign", "/sha1", os.environ["JOBSCOUT_WIN_ZERTIFIKAT"],
                        "/fd", "SHA256", "/tr", os.environ["JOBSCOUT_ZEITSTEMPEL"],
                        "/td", "SHA256", str(pfad)], check=True)
        subprocess.run(["signtool", "verify", "/pa", str(pfad)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paket", action="store_true", help="DMG bzw. Windows-Installer erstellen")
    parser.add_argument("--smoke-test", action="store_true")
    parser.add_argument("--freigabekandidat", action="store_true",
                        help="Signatur und Prüfung erzwingen, auf macOS auch Notarisierung")
    args = parser.parse_args()
    if args.freigabekandidat:
        args.smoke_test = args.paket = True
        schluessel = (["JOBSCOUT_MAC_ID", "JOBSCOUT_NOTAR_PROFIL"] if sys.platform == "darwin"
                       else ["JOBSCOUT_WIN_ZERTIFIKAT", "JOBSCOUT_ZEITSTEMPEL"])
        if not all(os.environ.get(k) for k in schluessel):
            parser.error("Signierung fehlt. Bitte zuerst die Release-Identität einrichten.")
    if sys.platform not in ("darwin", "win32"):
        parser.error("Desktop-Builds werden auf macOS und Windows erstellt.")
    BUILD.mkdir(parents=True, exist_ok=True)
    DIST.mkdir(parents=True, exist_ok=True)
    revision = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    # Die Versionskennung unterscheidet veröffentlichte Builds, auch bei
    # gleicher Produktversion. Der Build-Job liefert die eindeutige Run-ID.
    version = os.environ.get("JOBSCOUT_BUILD_VERSION", f"3.0+{revision}")
    marker = BUILD / "desktop-version.txt"
    marker.write_text(version, encoding="utf-8")
    env = {**os.environ, "JOBSCOUT_VERSION_FILE": str(marker), "JOBSCOUT_BUNDLE_VERSION": "3.0.0"}
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
                    "--workpath", str(BUILD / "pyinstaller"), "--distpath", str(DIST),
                    str(ROOT / "desktop" / "JobScout.spec")], check=True, cwd=ROOT, env=env)
    mac = sys.platform == "darwin"
    binary = (DIST / "JobScout.app" / "Contents" / "MacOS" / "JobScout" if mac else
              DIST / "JobScout" / "JobScoutWorker.exe")
    if args.freigabekandidat:
        if mac:
            signieren(DIST / "JobScout.app")
        else:
            signieren(DIST / "JobScout" / "JobScout.exe")
            signieren(binary)
    if args.smoke_test:
        subprocess.run([str(binary), "--smoke-test"], check=True, timeout=180)
    if args.paket:
        if mac:
            dmg = DIST / "JobScout.dmg"
            staging = BUILD / "dmg"
            if staging.exists():
                shutil.rmtree(staging)
            staging.mkdir()
            subprocess.run(["ditto", str(DIST / "JobScout.app"), str(staging / "JobScout.app")], check=True)
            (staging / "Applications").symlink_to("/Applications", target_is_directory=True)
            erstelle_dmg(staging, dmg)
            if args.freigabekandidat:
                signieren(dmg)
                subprocess.run(["xcrun", "notarytool", "submit", str(dmg), "--keychain-profile",
                                os.environ["JOBSCOUT_NOTAR_PROFIL"], "--wait"], check=True)
                subprocess.run(["xcrun", "stapler", "staple", str(dmg)], check=True)
                subprocess.run(["xcrun", "stapler", "validate", str(dmg)], check=True)
        else:
            iscc = shutil.which("ISCC.exe") or str(Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)"))
                                                  / "Inno Setup 6" / "ISCC.exe")
            subprocess.run([iscc, "/Qp", f"/DQuellordner={DIST / 'JobScout'}", f"/DAusgabeordner={DIST}",
                            str(ROOT / "desktop" / "installer.iss")], check=True)

            if args.freigabekandidat:
                signieren(DIST / "JobScout-Setup.exe")


if __name__ == "__main__":
    main()
