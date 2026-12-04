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


def tiny_video(path, w, h, secs=12):
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc=size={w}x{h}:rate=10:duration={secs}",
                        "-pix_fmt", "yuv420p", str(path)], capture_output=True, text=True)
    return r.returncode == 0


def plan_project(root, w, h, window=None):
    """A throwaway job sheet with one Short, one pull of w x h, ready for make_cutlist."""
    root = Path(root)
    (root / "work").mkdir(); (root / "scan").mkdir()
    if not tiny_video(root / "work" / "pull_C1.mp4", w, h):
        return False
    (root / "scan" / "words.json").write_text("[]")
    j = fresh_job()
    j["make"] = "shorts"
    j["longform"].update(status="skipped", reason=JOB.SETUP_REASON)
    j["highlights"].update(status="skipped", reason=JOB.SETUP_REASON)
    j["shorts"][0].update(hook="TEST HOOK", serves_spine="x", standalone=True,
                          beats=[{"vod_in": 102, "vod_out": 108}])
    j["pulls"] = [{"file": "work/pull_C1.mp4", "vod_start": 100}]
    j["vod"]["words"] = "scan/words.json"
    if window:
        j["window"] = window
    (root / "job").mkdir()
    (root / "job" / "job.json").write_text(json.dumps(j))
    return True


def cutlist_window(root):
    r = subprocess.run([sys.executable, str(PACK / "tools" / "make_cutlist.py"), "--only", "S1"], cwd=root,
                       capture_output=True, text=True)
    cl = root / "cutlists" / "S1.json"
    return r, (json.loads(cl.read_text()) if cl.exists() else None)


class CropFit(unittest.TestCase):
    def test_fit_values(self):
        from media import fit_window
        self.assertEqual(fit_window(1920, 1080), {"w": 760, "h": 1020, "y": 60})
        w = fit_window(1280, 720)
        self.assertEqual(w, {"w": 506, "h": 680, "y": 40})
        for sw, sh in [(1280, 720), (1600, 900), (2560, 1440), (854, 480), (640, 1080)]:
            f = fit_window(sw, sh)
            self.assertLessEqual(f["w"], sw); self.assertLessEqual(f["h"] + f["y"], sh)
            self.assertAlmostEqual(f["w"] / f["h"], 760 / 1020, delta=0.01)

    def test_720p_pull_gets_a_fitted_window(self):
        with tempfile.TemporaryDirectory() as d:
            if not plan_project(d, 1280, 720):
                self.skipTest("ffmpeg cannot make the test clip")
            r, cl = cutlist_window(Path(d))
            self.assertIsNotNone(cl, r.stdout + r.stderr)
            self.assertEqual(cl["window"], {"w": 506, "h": 680, "y": 40})
            self.assertLessEqual(cl["window"]["h"] + cl["window"]["y"], 720)

    def test_manual_window_still_wins(self):
        with tempfile.TemporaryDirectory() as d:
            mine = {"w": 400, "h": 540, "y": 20}
            if not plan_project(d, 1280, 720, window=mine):
                self.skipTest("ffmpeg cannot make the test clip")
            r, cl = cutlist_window(Path(d))
            self.assertIsNotNone(cl, r.stdout + r.stderr)
            self.assertEqual(cl["window"], mine)

    def test_preflight_accepts_missing_window_on_720p(self):
        import preflight as PF
        with tempfile.TemporaryDirectory() as d:
            if not plan_project(d, 1280, 720):
                self.skipTest("ffmpeg cannot make the test clip")
            r, cl = cutlist_window(Path(d))
            self.assertIsNotNone(cl, r.stdout + r.stderr)
            cl.pop("window")
            (Path(d) / "cutlists" / "S1_nowin.json").write_text(json.dumps(cl))
            E, W, _ = PF.check(Path(d) / "cutlists" / "S1_nowin.json", no_captions=True)
            self.assertFalse([e for e in E if "window" in e], E)
            # and the old fixed 1080p window on a 720p source is still caught, with the fix named
            cl["window"] = {"w": 760, "h": 1020, "y": 60}
            (Path(d) / "cutlists" / "S1_old.json").write_text(json.dumps(cl))
            E, W, _ = PF.check(Path(d) / "cutlists" / "S1_old.json", no_captions=True)
            self.assertTrue([e for e in E if "doesn't fit" in e and "remove" in e], E)


if __name__ == "__main__":
    unittest.main(verbosity=2)
