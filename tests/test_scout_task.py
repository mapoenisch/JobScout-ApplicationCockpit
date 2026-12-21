import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import jobscout_app  # noqa: E402
import plattform  # noqa: E402


class TestScoutTask(unittest.TestCase):
    def test_scout_task_runs_job_scout_directly_without_hardcoded_paths(self):
        cmd = jobscout_app.TASKS["scout"]["cmd"]
        self.assertEqual(cmd[0], jobscout_app.PYTHON_SCOUT)
        self.assertEqual(Path(cmd[1]), jobscout_app.BASIS / "job_scout.py")
        for part in cmd:
            self.assertNotIn("run_job_scout.sh", part)

    def test_quellcode_enthaelt_keine_festen_benutzerpfade(self):
        # Den Quelltext prüfen, nicht den fertigen Befehl: Der enthält immer
        # den Ordner, in dem das Projekt gerade liegt.
        for datei in sorted(ROOT.glob("*.py")):
            with self.subTest(datei.name):
                self.assertNotRegex(datei.read_text(encoding="utf-8"), r"/Users/\w")

    def test_find_python_scout_prefers_local_venv(self):
        if plattform.os_name() == "windows":
            fake_venv = jobscout_app.BASIS / ".venv" / "Scripts" / "python.exe"
        else:
            fake_venv = jobscout_app.BASIS / ".venv" / "bin" / "python3"
        orig_exists = Path.exists

        def fake_exists(p: Path):
            if p == fake_venv:
                return True
            return orig_exists(p)

        with mock.patch.object(Path, "exists", fake_exists):
            self.assertEqual(jobscout_app._find_python_scout(), str(fake_venv))

    def test_job_scout_urllib_fallback_works_without_requests(self):
        # Force ModuleNotFoundError for 'requests' during fresh import
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "job_scout_no_req", str(ROOT / "job_scout.py")
        )
        mod = importlib.util.module_from_spec(spec)
        with mock.patch.dict(sys.modules, {"requests": None, "job_scout_no_req": mod}):
            spec.loader.exec_module(mod)

        self.assertTrue(hasattr(mod.requests, "get"))
        self.assertTrue(hasattr(mod.requests, "RequestException"))


if __name__ == "__main__":
    unittest.main()
