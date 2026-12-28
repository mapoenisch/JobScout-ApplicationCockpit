# PyInstaller-Build auf dem jeweiligen Zielbetriebssystem.
import os
import subprocess
import sys
from pathlib import Path

root = Path(SPECPATH).parent
windows = sys.platform == "win32"
macos = sys.platform == "darwin"

# Nur versionierte Programmressourcen. Insbesondere keine lokalen PDFs,
# Bewerbungen, Zugangsdaten, Nutzerdaten-CSV oder Laufzeitordner aus dem Checkout.
tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode("utf-8").split("\0")
datas = []
for name in filter(None, tracked):
    p = Path(name)
    if (p.parts[0] in {"app", "skills", "daten", "assets"}
            or (len(p.parts) == 1 and (p.suffix == ".py" or name in {
                "ocr.swift", "prompt_bewerbungs_workflow.txt", "prompt_skill_gap_analyse.txt",
                "THIRD_PARTY_NOTICES.md", "skill_gap_kurse.csv"}))):
        datas.append((str(root / p), str(p.parent)))
datas.append((os.environ["JOBSCOUT_VERSION_FILE"], "."))

analysis = Analysis([str(root / "desktop" / "start.py")], pathex=[str(root)],
                    datas=datas, hiddenimports=["mimetypes", "unicodedata"],
                    excludes=["pytest", "numpy", "pandas"])
pyz = PYZ(analysis.pure)
icon = str(root / "assets" / ("JobScout.icns" if macos else "JobScout-icon.png"))
app = EXE(pyz, analysis.scripts, [], exclude_binaries=True, name="JobScout",
          console=False, icon=icon, upx=False,
          codesign_identity=os.environ.get("JOBSCOUT_MAC_ID") if macos else None)
executables = [app]
if windows:
    # Das fensterlose Programm kann unter Windows keine stdout-Pipes bedienen.
    # Ein Konsolen-Worker wird unsichtbar gestartet und liefert JSON/Logs.
    worker = EXE(pyz, analysis.scripts, [], exclude_binaries=True, name="JobScoutWorker",
                 console=True, icon=icon, upx=False)
    executables.append(worker)
collection = COLLECT(*executables, analysis.binaries, analysis.datas, name="JobScout", upx=False)
if macos:
    bundle = BUNDLE(collection, name="JobScout.app", icon=icon,
                    bundle_identifier="com.jobscout.cockpit",
                    version=os.environ["JOBSCOUT_BUNDLE_VERSION"],
                    codesign_identity=os.environ.get("JOBSCOUT_MAC_ID"),
                    info_plist={"NSHighResolutionCapable": True})
