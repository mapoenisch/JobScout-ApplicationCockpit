"""Erstellt ein App-Bundle und optional das Installationspaket."""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build" / "desktop"
DIST = ROOT / "dist" / "desktop"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paket", action="store_true", help="DMG bzw. Windows-Installer erstellen")
    parser.add_argument("--smoke-test", action="store_true")
    args = parser.parse_args()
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
            subprocess.run(["hdiutil", "create", "-ov", "-volname", "JobScout", "-srcfolder", str(staging),
                            "-format", "UDZO", str(dmg)], check=True)
        else:
            iscc = shutil.which("ISCC.exe") or str(Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)"))
                                                  / "Inno Setup 6" / "ISCC.exe")
            subprocess.run([iscc, "/Qp", f"/DQuellordner={DIST / 'JobScout'}", f"/DAusgabeordner={DIST}",
                            str(ROOT / "desktop" / "installer.iss")], check=True)


if __name__ == "__main__":
    main()
