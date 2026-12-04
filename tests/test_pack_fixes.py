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


class LongFormFirst(unittest.TestCase):
    def job(self, make="both", lf="planned", hl="skipped", standalone=False):
        j = fresh_job()
        j["make"] = make
        j["longform"].update(status=lf, file="final/LF_v1.mp4" if lf == "made" else "")
        j["highlights"].update(status=hl, reason="x" if hl == "skipped" else "", file="")
        j["shorts"][0].update(standalone=standalone)
        return j

    def test_blocked_until_long_form_exported(self):
        g = JOB.longform_gate(self.job(), None, "S1")
        self.assertTrue(g and "LF" in g[0], g)

    def test_made_but_file_missing_is_still_blocked(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(JOB.longform_gate(self.job(lf="made"), d, "S1"))
            (Path(d) / "final").mkdir(); (Path(d) / "final" / "LF_v1.mp4").write_bytes(b"x")
            self.assertEqual(JOB.longform_gate(self.job(lf="made"), d, "S1"), [])

    def test_highlights_slot_counts_too(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "final").mkdir(); (Path(d) / "final" / "LF_v1.mp4").write_bytes(b"x")
            g = JOB.longform_gate(self.job(lf="made", hl="planned"), d, "S1")
            self.assertTrue(g and "HL" in g[0], g)

    def test_shorts_only_and_skipped_long_forms_and_standalone_still_work(self):
        self.assertEqual(JOB.longform_gate(self.job(make="shorts", lf="skipped"), None, "S1"), [])
        self.assertEqual(JOB.longform_gate(self.job(lf="skipped"), None, "S1"), [])
        self.assertEqual(JOB.longform_gate(self.job(standalone=True), None, "S1"), [])

    def test_preflight_refuses_a_short_before_the_long_form(self):
        import preflight as PF
        with tempfile.TemporaryDirectory() as d:
            if not plan_project(d, 1280, 720):
                self.skipTest("ffmpeg cannot make the test clip")
            jp = Path(d) / "job" / "job.json"
            j = json.loads(jp.read_text())
            j.update(make="both"); j["longform"].update(status="planned", reason=""); j["shorts"][0]["standalone"] = False
            j["spine"] = {"sentence": "The run keeps almost working.", "story": "starts, gets in the way, ends", "decided_by": "agent"}
            j["longform"]["chapters"][0].update(vod_in=100, vod_out=110)
            j["checkpoints"]["spine"] = {"status": "approved"}
            jp.write_text(json.dumps(j))
            r, cl = cutlist_window(Path(d))
            self.assertIsNotNone(cl, r.stdout + r.stderr)
            self.assertIn("long-form first order", r.stdout)            # the plan warns
            self.assertEqual(cl["short_id"], "S1")
            E, _, _ = PF.check(Path(d) / "cutlists" / "S1.json", no_captions=True)
            self.assertTrue([e for e in E if "long-form first order" in e], E)
            j["longform"].update(status="skipped", reason="no story in this stream")
            jp.write_text(json.dumps(j))
            E, _, _ = PF.check(Path(d) / "cutlists" / "S1.json", no_captions=True)
            self.assertFalse([e for e in E if "long-form first order" in e], E)


class SelfCheckOnDoneCard(unittest.TestCase):
    def test_card_lists_the_four_self_check_boxes(self):
        import done_card as DC
        card = DC.card_text(fresh_job(), [], [], None)
        self.assertEqual(card.count("- [ ] I "), 4, card)
        for needle in ("phone size", "punchline lands", "actually happens in the game", "payoff caption"):
            self.assertIn(needle, card)
        self.assertIn("hook lands within about 3 seconds", card)
        self.assertIn("setup reaches the payoff in about 2 to 5 seconds", card)
        self.assertIn("Named moments:", card)

    def test_card_has_posting_card(self):
        import done_card as DC
        card = DC.card_text(fresh_job(), [], [], None)
        self.assertIn("## Posting card", card)
        for needle in ("Needs a yes", "after publish", "Related video", "can't hold clickable links"):
            self.assertIn(needle, card)


class NamedMoments(unittest.TestCase):
    def test_init_writes_the_two_starter_files(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run_job(d, "init", "--mode", "quick").returncode, 0)
            jobdir = Path(d) / "job"
            for name in ("checklist.md", "saved_moments.md"):
                self.assertTrue((jobdir / name).exists(), name)
            cl = (jobdir / "checklist.md").read_text()
            self.assertIn("Status", cl)
            self.assertIn("before you start cutting", cl)
            self.assertEqual(JOB.parse_checklist(cl), [])
            sm = (jobdir / "saved_moments.md").read_text()
            self.assertIn("Why saved", sm)

    def test_init_does_not_overwrite_an_edited_checklist_on_a_second_init(self):
        # init already refuses if job.json exists; the starter files stay put.
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run_job(d, "init", "--mode", "quick").returncode, 0)
            path = Path(d) / "job" / "checklist.md"
            path.write_text(path.read_text() + "\n| 1:15:27 | fight | human | used in S1 | |\n")
            r = run_job(d, "init", "--mode", "quick")
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("already exists", r.stdout + r.stderr)
            self.assertIn("used in S1", path.read_text())

    def test_marked_rows_pass_and_unmarked_rows_fail(self):
        header = (PACK / "templates" / "checklist.md").read_text()
        good = header + "\n| 1:15:27 | the alley fight | human | used in S1 | |\n| 0:44:10 | rare car | Agent | saved | later |\n| 2:03:01 | menu rant | Agent | dropped | nothing visible |\n"
        bad = header + "\n| 1:15:27 | the alley fight | human |  | |\n"
        self.assertEqual(len(JOB.parse_checklist(good)), 3)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run_job(d, "init", "--mode", "quick").returncode, 0)
            job = JOB.load(Path(d) / "job" / "job.json")
            (Path(d) / "job" / "checklist.md").write_text(good)
            E, W, summary = JOB.named_moments_check(job, d)
            self.assertFalse(E, E)
            self.assertIn("3 of 3", summary)
            (Path(d) / "job" / "checklist.md").write_text(bad)
            E, W, summary = JOB.named_moments_check(job, d)
            self.assertTrue(E and "no status" in E[0], E)
            # The done stage surfaces the same error
            E2, _ = JOB.check(job, "done", d)
            self.assertTrue(any("no status" in e for e in E2), E2)

    def test_list_format_and_used_without_a_cut_name(self):
        listed = "- 1:15:27 the alley fight — used in S1\n- 0:44:10 rare car — saved\n"
        rows = JOB.parse_checklist(listed)
        self.assertEqual(len(rows), 2)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run_job(d, "init", "--mode", "quick").returncode, 0)
            job = JOB.load(Path(d) / "job" / "job.json")
            (Path(d) / "job" / "checklist.md").write_text(listed)
            E, W, summary = JOB.named_moments_check(job, d)
            self.assertFalse(E, E)
            # used, but the cut is not named
            (Path(d) / "job" / "checklist.md").write_text(
                (PACK / "templates" / "checklist.md").read_text() + "\n| 1:15:27 | fight | human | used | |\n")
            E, W, summary = JOB.named_moments_check(job, d)
            self.assertFalse(E, E)
            self.assertTrue(any("does not name the cut" in w for w in W), W)


class JobFlagOrder(unittest.TestCase):
    def test_job_flag_works_after_the_command(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run_job(d, "init", "--mode", "quick").returncode, 0)
            r = run_job(d, "make", "shorts", "--job", "job/job.json", "--why", "test")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertEqual(json.loads((Path(d) / "job" / "job.json").read_text())["make"], "shorts")


class SoundLicence(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        if not plan_project(self.d, 1280, 720):
            self.skipTest("ffmpeg cannot make the test clip")
        r, self.cl = cutlist_window(self.d)
        self.assertIsNotNone(self.cl, r.stdout + r.stderr)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=800:duration=0.4",
                        str(self.d / "work" / "whoosh.wav")], check=True)

    def tearDown(self):
        self.tmp.cleanup()

    def errors_with(self, sound_file):
        import preflight as PF
        cl = dict(self.cl, sounds=[{"file": str(sound_file), "at": 1.0, "db": -14}])
        p = self.d / "cutlists" / "S1_snd.json"
        p.write_text(json.dumps(cl))
        E, _, _ = PF.check(p, no_captions=True)
        return [e for e in E if "sound" in e]

    def test_pack_sound_needs_no_log(self):
        pack_sound = sorted((PACK / "sounds" / "wav").glob("*.wav"))[0]
        self.assertEqual(self.errors_with(pack_sound), [])

    def test_outside_sound_without_sources_fails(self):
        E = self.errors_with(self.d / "work" / "whoosh.wav")
        self.assertTrue(E and "SOURCES.md" in E[0], E)

    def test_outside_sound_logged_in_sources_passes(self):
        (self.d / "job" / "SOURCES.md").write_text("- File: work/whoosh.wav\n  Licence: CC0\n")
        self.assertEqual(self.errors_with(self.d / "work" / "whoosh.wav"), [])

    def test_sources_file_that_does_not_list_it_fails(self):
        (self.d / "job" / "SOURCES.md").write_text("- File: work/other.wav\n  Licence: CC0\n")
        E = self.errors_with(self.d / "work" / "whoosh.wav")
        self.assertTrue(E and "not listed" in E[0], E)


class StoryHighlightsOverlap(unittest.TestCase):
    def lf_hl(self, moment_in, moment_out):
        lf = {"status": "planned", "chapters": [{"id": "C1", "vod_in": "10:00", "vod_out": "15:00"}]}
        hl = {"status": "planned", "moments": [{"id": "H1", "vod_in": moment_in, "vod_out": moment_out, "why": "x"}]}
        return lf, hl

    def test_shared_time_warns_and_points_to_3a(self):
        W = JOB.lf_hl_overlap(*self.lf_hl("14:30", "15:30"))
        self.assertEqual(len(W), 1, W)
        self.assertIn("H1", W[0]); self.assertIn("C1", W[0]); self.assertIn("3A", W[0])

    def test_separate_time_is_quiet(self):
        self.assertEqual(JOB.lf_hl_overlap(*self.lf_hl("20:00", "20:30")), [])

    def test_touching_edges_are_not_overlap(self):
        self.assertEqual(JOB.lf_hl_overlap(*self.lf_hl("15:00", "15:20")), [])

    def test_check_includes_the_warning(self):
        job = fresh_job()
        job["longform"], job["highlights"] = self.lf_hl("14:00", "14:20")
        _, W = JOB.check(job, stage="plan")
        self.assertTrue(any("shares" in w for w in W), W)


def fx(*args):
    return subprocess.run([sys.executable, str(PACK / "tools" / "edit_fx.py"), *map(str, args)],
                          capture_output=True, text=True)


def duration(path):
    import media
    return media.probe(str(path))["duration"]


class EditFx(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.src = self.d / "src.mp4"
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=320x180:rate=30:duration=4",
                            "-f", "lavfi", "-i", "sine=frequency=500:duration=4", "-pix_fmt", "yuv420p", "-shortest",
                            str(self.src)], capture_output=True)
        if r.returncode:
            self.skipTest("ffmpeg cannot make the test clip")

    def tearDown(self):
        self.tmp.cleanup()

    def max_db(self, path, start, length):
        r = subprocess.run(["ffmpeg", "-ss", str(start), "-t", str(length), "-i", str(path), "-af", "volumedetect",
                            "-f", "null", "-"], capture_output=True, text=True)
        return float(r.stderr.split("max_volume:")[1].split("dB")[0])

    def test_freeze_makes_a_still_of_the_hold_length(self):
        out = self.d / "f.mp4"
        r = fx("freeze", self.src, "--at", 1, "--hold", 0.8, "--out", out)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertAlmostEqual(duration(out), 0.8, delta=0.1)
        self.assertIn('"in": 0', r.stdout)
        self.assertTrue((self.d / "f.mp4.fx.json").exists())

    def test_pushin_keeps_size_and_length(self):
        import media
        out = self.d / "p.mp4"
        r = fx("pushin", self.src, "--in", 1, "--out-time", 3, "--zoom", 1.15, "--out", out, "--pull-start", 100)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        info = media.probe(str(out))
        self.assertEqual((info["v"]["width"], info["v"]["height"]), (320, 180))
        self.assertAlmostEqual(info["duration"], 2.0, delta=0.1)
        self.assertIn('"pull_start": 101.0', r.stdout)

    def test_silence_mutes_only_the_window(self):
        out = self.d / "s.mp4"
        r = fx("silence", self.src, "--in", 0.5, "--out-time", 3, "--at", 2, "--dur", 0.5, "--out", out)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertLess(self.max_db(out, 1.1, 0.3), -60)     # 1.5..2.0 in the source = 1.0..1.5 in the clip
        self.assertGreater(self.max_db(out, 0.1, 0.3), -40)

    def test_refuses_to_overwrite_source_and_bad_zoom(self):
        self.assertNotEqual(fx("freeze", self.src, "--at", 1, "--out", self.src).returncode, 0)
        r = fx("pushin", self.src, "--in", 1, "--out-time", 3, "--zoom", 2, "--out", self.d / "z.mp4")
        self.assertNotEqual(r.returncode, 0); self.assertIn("FIX", r.stdout)

    def test_fx_clip_goes_through_preflight(self):
        import preflight as PF
        (self.d / "proj").mkdir()
        if not plan_project(self.d / "proj", 1280, 720):
            self.skipTest("ffmpeg cannot make the test clip")
        root = self.d / "proj"
        r, cl = cutlist_window(root)
        self.assertIsNotNone(cl, r.stdout + r.stderr)
        out = root / "work" / "fx_freeze.mp4"
        self.assertEqual(fx("freeze", root / "work" / "pull_C1.mp4", "--at", 3, "--out", out).returncode, 0)
        seg = dict(cl["segments"][0], source=str(out), **{"in": 0, "out": 0.8})
        cl2 = dict(cl, segments=cl["segments"] + [seg])
        p = root / "cutlists" / "S1_fx.json"
        p.write_text(json.dumps(cl2))
        base_errors = set(PF.check(root / "cutlists" / "S1.json", no_captions=True)[0])  # the fixture's own job-sheet gaps
        E, _, _ = PF.check(p, no_captions=True)
        self.assertEqual(set(E) - base_errors, set(), E)
        seg["out"] = 5.0                                     # past the end of the 0.8 s clip
        p.write_text(json.dumps(dict(cl, segments=cl["segments"] + [seg])))
        E, _, _ = PF.check(p, no_captions=True)
        self.assertTrue(set(E) - base_errors, "preflight should catch a segment that runs past the fx clip")


if __name__ == "__main__":
    unittest.main(verbosity=2)
