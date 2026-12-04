#!/usr/bin/env python3
"""Fast checks for the job sheet, the long-form-first order and the crop fit. No video is rendered.

Run from the pack root:  python3 tests/test_pack_fixes.py
(or: python3 -m unittest discover -s tests)
"""
import copy, json, subprocess, sys, tempfile, unittest
from pathlib import Path

PACK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PACK / "tools"))
import job as JOB  # noqa: E402


def fresh_job(mode="quick"):
    j = json.loads((PACK / "templates" / "job.json").read_text())
    j.pop("_help", None)
    j["mode"] = mode
    return j


def run_job(cwd, *args):
    return subprocess.run([sys.executable, str(PACK / "tools" / "job.py"), *args], cwd=cwd,
                          capture_output=True, text=True)


class SkippedShort(unittest.TestCase):
    def test_longforms_only_skipped_short_passes_cut(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run_job(d, "init", "--mode", "quick").returncode, 0)
            self.assertEqual(run_job(d, "make", "longforms", "--why", "test").returncode, 0)
            job = json.loads((Path(d) / "job" / "job.json").read_text())
            self.assertEqual(job["shorts"][0]["status"], "skipped")
            E, _ = JOB.check(job, "cut", d)
            self.assertFalse([e for e in E if e.startswith("S1")], E)

    def test_planned_blank_short_still_fails(self):
        E, _ = JOB.check(fresh_job(), "cut", None)
        self.assertTrue([e for e in E if e.startswith("S1")], E)


if __name__ == "__main__":
    unittest.main(verbosity=2)
