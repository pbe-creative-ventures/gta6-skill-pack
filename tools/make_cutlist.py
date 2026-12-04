#!/usr/bin/env python3
"""Write the cut lists from the job sheet, so you don't hand-type 20 fields per Short (v2.10).

Why: a hand-written cut list is where small mistakes hide: a VOD time where a pull time belongs,
a missing words path, a beat that ends mid-word. You already wrote the plan in job/job.json
(chapters, Shorts, beats in VOD time). This tool turns it into cut lists the renderers read,
fills the defaults from the brand kit and the job (tag, outro, words, window), converts VOD
times into pull times, snaps beat edges off half-words, and tells you exactly which window
to pull when a beat isn't covered yet.

  python3 tools/make_cutlist.py --job job/job.json --dry-run            show the plan, write nothing
  python3 tools/make_cutlist.py --job job/job.json                      write cutlists/*.json
  python3 tools/make_cutlist.py --job job/job.json --only LF [--only HL] [--only S1 ...]

One order: render and export the long-form(s) first (render_longform.py, then job.py mark LF made --file PATH),
then the Shorts (render_short.py), which refuses to start before that export exists. Shorts-only jobs and
"standalone": true Shorts are not held up. Check a cut list with: python3 tools/preflight.py cutlists/LF.json
The cut lists are ordinary JSON: edit x positions, sounds or the hook by hand after this if you like.
An existing cut list is never overwritten: a second run writes S1_v2.json, S1_v3.json, ...
and prints a loud NOTE so you render the new file, not the one you just edited.
Chapter clips must be [in, out] time pairs (for example ["1:15:27", "1:15:40"]), not Short IDs like "S1".
vod.parts lets a split local VOD (two files, no public URL) sit on one timeline.

What it reads from job.json (see templates/job.json):
  shorts[].beats       [{"vod_in": "1:15:27", "vod_out": "1:15:33", "x": 580, "replay": {"vod_in": .., "vod_out": ..}}]
  shorts[].hook, .thread (mini-arcs), .punch_words, .sounds, .type ("single" | "mini_arc")
  longform.chapters[]  {"id", "name", "vod_in", "vod_out", "clips": [["1:15:27", "1:15:40"], ...]}
  highlights.moments[] {"id", "vod_in", "vod_out", "why", "label" (optional)}  -> cutlists/HL.json (render it with render_longform.py, same as LF)
  pulls[]              {"file": "work/pull_C3.mp4", "vod_start": 4470}  (the --start you gave pull_window.py)
  vod.words            the transcript in VOD seconds (scan/words.json)
  outro, creator.brand_dir, window (optional {"w","h","y"})
"""
import json, os, re, sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PACK = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import job as JOB  # noqa: E402
from media import media_duration, fit_window  # noqa: E402
from preflight import _width  # noqa: E402

STOP = set("a an the to of and or in on at is it i me my we you your this that are was be for with just so what where why how".split())
DEFAULT_WINDOW = {"w": 760, "h": 1020, "y": 60}   # the 1080p window; other sizes use media.fit_window()



SNAP_OUT_PAD = 0.08
SNAP_IN_PAD = 0.04
SNAP_OUT_MAX = 0.40
SNAP_IN_MAX = 0.15
MAX_WORD_S = 1.5


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", (s or "").lower()).strip("_")[:28] or "cut"


def snap_edges(a, b, words):
    """Move in/out off a half-word, once, with caps. words: list of {start,end,w}."""
    notes = []
    orig_a, orig_b = a, b
    for w in words:
        ws, we = float(w["start"]), float(w["end"])
        if we - ws > MAX_WORD_S:
            continue
        if ws < orig_b < we - 0.02:
            nb = we + SNAP_OUT_PAD
            if nb - orig_b > SNAP_OUT_MAX:
                notes.append(
                    f"out left at {orig_b:.2f}s (finishing '{w.get('w', '')}' would move it "
                    f"{nb - orig_b:+.2f}s, over the {SNAP_OUT_MAX:.2f}s cap)"
                )
            else:
                notes.append(f"out moved {nb - orig_b:+.2f}s to finish the word '{w.get('w', '')}'")
                b = nb
            break
    for w in words:
        ws, we = float(w["start"]), float(w["end"])
        if we - ws > MAX_WORD_S:
            continue
        if ws + 0.02 < orig_a < we:
            na = ws - SNAP_IN_PAD
            if orig_a - na > SNAP_IN_MAX:
                notes.append(
                    f"in left at {orig_a:.2f}s (start of '{w.get('w', '')}' is {orig_a - ws:.2f}s earlier, "
                    f"over the {SNAP_IN_MAX:.2f}s cap; a long pull-back can land on a brightness jump)"
                )
            else:
                notes.append(f"in moved {na - orig_a:+.2f}s to the start of '{w.get('w', '')}'")
                a = na
            break
    if a >= b:
        return orig_a, orig_b, notes + ["snap would have reversed the beat; original times kept"]
    return a, b, notes


def said_range(words, a, b):
    return " ".join(w["w"] for w in words if a <= w["start"] < b)


def looks_like_time(s):
    s = str(s).strip()
    return bool(re.fullmatch(r"-?\d+(\.\d+)?", s) or (
        ":" in s and all(re.fullmatch(r"\d+(\.\d+)?", p) for p in s.split(":"))
    ))


def parse_clip_pair(raw, shorts, chapter_id, ci):
    """Return (vod_in, vod_out) or raise ValueError with a clear fix."""
    example = '["1:15:27", "1:15:40"]'
    if isinstance(raw, str) or (
        isinstance(raw, list) and len(raw) == 1 and isinstance(raw[0], str) and not looks_like_time(raw[0])
    ):
        token = raw if isinstance(raw, str) else raw[0]
        hint = ""
        sid = str(token).strip()
        match = next((s for s in shorts if str(s.get("id", "")).upper() == sid.upper()), None)
        if match:
            beats = match.get("beats") or []
            if beats:
                hint = (
                    f" If you meant Short {sid}'s footage, copy its beat times by hand as "
                    f"[in, out] pairs (first beat is {beats[0].get('vod_in')} to {beats[0].get('vod_out')})."
                )
        raise ValueError(
            f"{chapter_id} clip {ci}: {token!r} is a label, not a time pair. "
            f"clips must be [in, out] pairs like {example}, not Short IDs.{hint}"
        )
    if not isinstance(raw, (list, tuple)) or len(raw) != 2:
        raise ValueError(
            f"{chapter_id} clip {ci}: {raw!r} is not an [in, out] pair. "
            f"Use two VOD times, e.g. {example}."
        )
    return raw[0], raw[1]


def pack_sounds(pack=PACK):
    wav = pack / "sounds" / "wav"
    if not wav.exists():
        return []
    return sorted(p.name for p in wav.glob("*.wav"))


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Job sheet -> cut lists (dry run first).")
    ap.add_argument("--job", default=None)
    ap.add_argument("--only", action="append", help="ID to write (S1, S2, LF, HL); repeatable")
    ap.add_argument("--dry-run", action="store_true", help="print the plan; write nothing")
    ap.add_argument("--out-dir", default="cutlists")
    args = ap.parse_args()
    jp = JOB.find_job(args.job)
    if not jp:
        sys.exit("ERROR: no job sheet. FIX: python3 tools/job.py init --mode quick, then plan the spine, chapters and Shorts.")
    job = JOB.load(jp)
    root = jp.parent.parent if jp.parent.name == "job" else jp.parent
    E, W = JOB.check(job, "cut", root)
    if E:
        for e in E:
            print("ERROR (job sheet):", e)
        sys.exit("The plan isn't ready for cutting yet; nothing was written. Story first: fix the lines above.")
    outdir = (root / args.out_dir)
    # relative to the cut list's folder; abspath, not resolve, so a symlinked pull keeps its own name
    rel = lambda p: os.path.relpath(p if Path(p).is_absolute() else os.path.abspath(root / p), os.path.abspath(outdir))
    brand_dir = (job.get("creator") or {}).get("brand_dir") or "brand"
    brand = root / brand_dir
    kit = json.loads((brand / "kit.json").read_text()) if (brand / "kit.json").exists() else {}
    words_p = (job.get("vod") or {}).get("words") or "scan/words.json"
    words = json.loads((root / words_p).read_text()) if (root / words_p).exists() else []
    if not words:
        W.append(f"no transcript at {words_p}: beats can't be snapped and the cut lists will fail preflight "
                 f"until it exists (scan_stream.py --transcribe ...).")
    manual_win = job.get("window")        # a window written in job.json always wins; otherwise it fits each source
    vod = job.get("vod") or {}
    vod_url = vod.get("url") or ""
    vod_parts = list(vod.get("parts") or [])

    def _pull_entry(f, vs):
        fp = None
        if f:
            fp = Path(f) if Path(str(f)).is_absolute() else (root / f)
        dur = media_duration(str(fp)) if (fp and fp.exists()) else 0.0
        pw, ph = _width(str(fp)) if (fp and fp.exists()) else (None, None)
        return {"file": f, "vod_start": vs, "dur": dur, "exists": bool(fp and fp.exists()), "w": pw or 1920, "h": ph or 1080}

    # pulls and their lengths (job.pulls first, then vod.parts so a split local VOD is usable)
    pulls = []
    for p in job.get("pulls") or []:
        f = p.get("file")
        try:
            vs = JOB.tsec(p.get("vod_start"))
        except ValueError:
            vs = None
        pulls.append(_pull_entry(f, vs))
    known = {(pl["file"], pl["vod_start"]) for pl in pulls}
    for pt in vod_parts:
        f = pt.get("file")
        try:
            vs = JOB.tsec(pt.get("vod_start"))
        except ValueError:
            vs = None
        if (f, vs) not in known:
            pulls.append(_pull_entry(f, vs))

    def find_pull(a, b):
        for p in pulls:
            if p["exists"] and p["vod_start"] is not None and p["vod_start"] - 0.01 <= a and b <= p["vod_start"] + p["dur"] + 0.01:
                return p
        return None

    def snap(a, b):
        return snap_edges(a, b, words)

    def said(a, b):
        return said_range(words, a, b)

    missing_pulls = []

    def need_pull(cid, a, b):
        st = max(0, int(a) - 60)
        dur = int(b - a) + 120
        if vod_parts:
            for pt in vod_parts:
                try:
                    vs = JOB.tsec(pt.get("vod_start"))
                except ValueError:
                    vs = None
                raw = pt.get("file") or ""
                fp = Path(raw) if Path(raw).is_absolute() else (root / raw)
                pd = media_duration(str(fp)) if fp.exists() else 0
                if vs is not None and vs - 0.01 <= a and (not pd or b <= vs + pd + 0.01):
                    local_start = max(0, a - vs - 60)
                    local_dur = int(b - a) + 120
                    cmd = (f"python3 tools/pull_window.py {raw} --start {int(local_start)} --dur {local_dur} "
                           f"--out work/pull_{cid}.mp4")
                    missing_pulls.append((cid, cmd, int(vs + local_start)))
                    return cmd
            cmd = (f"(no vod.parts file covers this time) add a part with file + vod_start, then: "
                   f"python3 tools/pull_window.py PARTFILE --start {st} --dur {dur} --out work/pull_{cid}.mp4")
            missing_pulls.append((cid, cmd, st))
            return cmd
        if not vod_url:
            cmd = (f"(no public URL: use the local file that holds this time, see vod.parts) "
                   f"python3 tools/pull_window.py LOCAL_FILE --start {st} --dur {dur} --out work/pull_{cid}.mp4")
        else:
            cmd = f"python3 tools/pull_window.py {vod_url} --start {st} --dur {dur} --out work/pull_{cid}.mp4"
        missing_pulls.append((cid, cmd, st))
        return cmd

    tag = None
    for plat in ((job.get("creator") or {}).get("tag_platform"), "youtube", "tiktok", "twitch", "instagram"):
        if plat and (brand / f"tag_{plat}.png").exists():
            tag = f"{brand_dir}/tag_{plat}.png"
            break
    outro = job.get("outro") or {}
    plans = []

    # ---- Shorts
    for s in job.get("shorts") or []:
        sid = s["id"]
        if args.only and sid not in args.only:
            continue
        if s.get("status") != "skipped":
            for g in JOB.longform_gate(job, root, sid):
                W.append(f"{sid}: {g} (the render of this Short will be refused until then)")
        if s.get("status") == "skipped":
            print(f"skip {sid}: marked skipped ({s.get('reason') or 'no reason given'}), no cut list written.")
            continue
        segs, lines, src0, ps0, problems = [], [], None, None, []
        win = manual_win
        for k, bt in enumerate(s.get("beats") or [], 1):
            a, b = JOB.tsec(bt["vod_in"]), JOB.tsec(bt["vod_out"])
            a, b, notes = snap(a, b) if words else (a, b, [])
            p = find_pull(a, b)
            line = f"  beat {k}: {JOB.hms(a)} - {JOB.hms(b)} ({b - a:.1f}s)"
            if not p:
                problems.append(f"beat {k} isn't inside any pull. Pull it: {need_pull(sid + f'_b{k}', a, b)} "
                                f"and add it to \"pulls\" in job.json.")
                line += "  [NEEDS A PULL]"
                lines.append(line); continue
            if src0 is None:
                src0, ps0 = p["file"], p["vod_start"]
            if win is None:
                win = fit_window(p["w"], p["h"])      # first beat's source sets the default crop
                if (p["w"], p["h"]) != (1920, 1080):
                    lines.append(f"  crop fitted to the {p['w']}x{p['h']} source: {win['w']}x{win['h']} at y={win['y']} "
                                 f"(a \"window\" in job.json overrides this)")
            seg = {"in": round(a - p["vod_start"], 3), "out": round(b - p["vod_start"], 3),
                   "x": bt.get("x", int((p["w"] - win["w"]) / 2))}
            if p["file"] != src0:
                seg["source"] = rel(p["file"]); seg["pull_start"] = p["vod_start"]
            segs.append(seg)
            line += f"  from {p['file']} @ {seg['in']:.1f}-{seg['out']:.1f}"
            if notes:
                line += "  (" + "; ".join(notes) + ")"
            lines.append(line)
            if words:
                before = said(a - 3.0, a).strip()
                after = said(b, b + 3.0).strip()
                lines.append(f"      said: \"{said(a, b)[:150]}\"")
                lines.append(f"      just before (3s): \"{before[:120] or '(silence / no words)'}\"")
                lines.append(f"      just after (3s): \"{after[:120] or '(silence / no words)'}\"")
                if before or after:
                    lines.append("      (read the edges: anything important just outside the beat should be pulled in, or cut more tightly)")
            else:
                lines.append("      said: (no transcript)")
            rp = bt.get("replay")
            if rp:
                ra, rb = JOB.tsec(rp["vod_in"]), JOB.tsec(rp["vod_out"])
                if not (a <= ra < rb <= b):
                    problems.append(f"beat {k}: the replay {JOB.hms(ra)}-{JOB.hms(rb)} must sit inside the beat.")
                else:
                    r = {"in": round(ra - p["vod_start"], 3), "out": round(rb - p["vod_start"], 3), "speed": 0.5,
                         "punch": True, "label": "REPLAY", "game_db": -6, "x": seg["x"]}
                    if "source" in seg:
                        r["source"], r["pull_start"] = seg["source"], seg["pull_start"]
                    segs.append(r)
                    lines.append(f"  replay of beat {k}: {JOB.hms(ra)}-{JOB.hms(rb)} at 0.5x ({(rb - ra) * 2:.1f}s)")
        total = sum((x["out"] - x["in"]) / x.get("speed", 1) for x in segs)
        hook = (s.get("hook") or s.get("title_working") or "").strip()
        punch = s.get("punch_words") or [w for w in re.findall(r"[A-Za-z']+", hook.lower()) if w not in STOP]
        cl = {"job": rel(str(jp)), "type": s.get("type", "single"), "source": rel(src0) if src0 else None,
              "pull_start": ps0, "brand": rel(brand_dir), "words": rel(words_p),
              "punch_words": punch, "hook": {"text": hook.upper(), "until": 3.0}, "window": win or dict(DEFAULT_WINDOW),
              "segments": segs, "sounds": s.get("sounds") or [], "loudness_target": -16,
              "short_id": sid, "out": rel(f"final/{sid}_{slug(s.get('title_working') or hook)}_v1.mp4")}
        if s.get("thread"):
            cl["thread"] = {"text": s["thread"].upper()}
        if tag:
            cl["tag"] = {"file": rel(tag), "from": 3.1}
        if s.get("look"):
            cl["look"] = s["look"]
        if outro.get("decision") == "on":
            cl["outro"] = {"file": rel(outro["file"]), "dur": outro.get("dur") or 1.5}
        if s.get("type") == "mini_arc" and not s.get("thread"):
            problems.append("mini-arc with no \"thread\" line: add one so a stranger sees what ties the beats together.")
        if not hook:
            problems.append("no hook: add \"hook\" (3 to 5 words a stranger gets on frame one).")
        if total > 60.5 and s.get("type") == "mini_arc":
            problems.append(f"mini-arc runs {total:.1f}s; keep it to about 45 to 60 s.")
        if not (s.get("sounds") or []):
            names = pack_sounds()
            listed = ", ".join(names[:8]) + ("..." if len(names) > 8 else "")
            lines.append("      NOTE: no pack sounds on this Short. Offer 2-3 at the clip check-in"
                         + (f" (sounds/wav/: {listed})" if names else "")
                         + ", or add shorts[].sounds. Don't ship a first pass silent unless they asked for that.")
        if not any(bt.get("replay") or abs(float(bt.get("speed", 1)) - 1) > 1e-6 for bt in (s.get("beats") or [])):
            lines.append("      NOTE: no slow-mo or replay. If a stare or punch-in should be held, offer speed 0.5 "
                         "(or a replay beat) at the clip check-in.")
        if s.get("type") == "mini_arc" and total > 55:
            lines.append("      NOTE: mini-arc beat guidance (about 3-10 s each) and the ~60 s Short limit can fight "
                         "a moment that needs its full scene. At the clip check-in, say so and let them pick: trim a beat, "
                         "drop one, or keep the scene and accept a longer Short.")
        plans.append((sid, "short", cl, lines, problems, total,
                      f"{sid} [{s.get('type', 'single')}] \"{hook}\" from chapter {s.get('from_chapter', '-')}: {s.get('serves_spine', '')}"))

    # ---- long-form
    lf = job.get("longform") or {}
    if lf.get("status") != "skipped" and lf.get("chapters") and (not args.only or "LF" in args.only):
        segs, lines, problems = [{"kind": "ident"}], [], []
        first = None
        for n, c in enumerate(lf["chapters"], 1):
            clips = c.get("clips") or [[c["vod_in"], c["vod_out"]]]
            if not c.get("clips") and JOB.tsec(c["vod_out"]) - JOB.tsec(c["vod_in"]) > 180:
                problems.append(f"chapter {c['id']} is {JOB.tsec(c['vod_out']) - JOB.tsec(c['vod_in']):.0f}s with no \"clips\": "
                                f"the whole stretch goes in. List the clips you keep (long-form skill, section 4).")
            lines.append(f"  {c['id']} {c.get('name', '')}: {c.get('serves_spine', '')}")
            act_added = False
            for ci, raw in enumerate(clips, 1):
                try:
                    ca, cb = parse_clip_pair(raw, job.get("shorts") or [], c.get("id") or f"ch{n}", ci)
                except ValueError as e:
                    problems.append(str(e))
                    lines.append(f"    clip {ci}: {raw!r}  [NOT A TIME PAIR]")
                    continue
                a, b = JOB.tsec(ca), JOB.tsec(cb)
                a, b, notes = snap(a, b) if words else (a, b, [])
                p = find_pull(a, b)
                if not p:
                    problems.append(f"{c['id']} clip {ci} ({JOB.hms(a)}-{JOB.hms(b)}) isn't inside any pull. Pull it: "
                                    f"{need_pull(c['id'] + f'_c{ci}', a, b)} and add it to \"pulls\".")
                    lines.append(f"    clip {ci}: {JOB.hms(a)}-{JOB.hms(b)}  [NEEDS A PULL]")
                    continue
                v = {"kind": "video", "source": rel(p["file"]), "pull_start": p["vod_start"],
                     "in": round(a - p["vod_start"], 3), "out": round(b - p["vod_start"], 3)}
                if first is None:
                    first = v
                if not act_added:
                    segs.append({"kind": "act", "source": v["source"], "in": v["in"], "dur": 2.5,
                                 "kicker": f"Act {n}",
                                 "label": c.get("name") or f"Act {n}",
                                 "text": c.get("name") or f"Act {n}"})
                    act_added = True
                segs.append(v)
                lines.append(f"    clip {ci}: {JOB.hms(a)}-{JOB.hms(b)} ({b - a:.1f}s)" + (" (" + "; ".join(notes) + ")" if notes else ""))
        if first:
            segs.insert(1, {"kind": "title", "source": first["source"], "in": first["in"], "dur": 2.5,
                            "kicker": ((job.get("creator") or {}).get("name") or "").upper(),
                            "text": (lf.get("title_working") or job["spine"]["sentence"]).upper()[:60], "sub": "GTA 6"})
        co = lf.get("cold_open")
        if co:
            raw = [co.get("vod_in"), co.get("vod_out")] if isinstance(co, dict) else co
            try:
                ca, cb = parse_clip_pair(raw, job.get("shorts") or [], "cold_open", 1)
                a, b = JOB.tsec(ca), JOB.tsec(cb)
                a, b, notes = snap(a, b) if words else (a, b, [])
                pco = find_pull(a, b)
                if not pco:
                    problems.append(f"cold_open ({JOB.hms(a)}-{JOB.hms(b)}) isn't inside any pull. Pull it: "
                                    f"{need_pull('LF_cold', a, b)} and add it to \"pulls\".")
                else:
                    vco = {"kind": "video", "source": rel(pco["file"]), "pull_start": pco["vod_start"],
                           "in": round(a - pco["vod_start"], 3), "out": round(b - pco["vod_start"], 3),
                           "label": "COLD OPEN"}
                    # after ident + title when present, otherwise after ident
                    at = 2 if first else 1
                    segs.insert(at, vco)
                    lines.insert(0, f"  cold open: {JOB.hms(a)}-{JOB.hms(b)}" + (" (" + "; ".join(notes) + ")" if notes else ""))
            except ValueError as e:
                problems.append(str(e))
        else:
            lines.append("  NOTE: no longform.cold_open in the job. Add a [vod_in, vod_out] pair, or add the open by hand after the ident. The kit will not invent a cold open.")
        segs.append({"kind": "endscreen", "dur": 12})
        total = sum(x.get("out", 0) - x.get("in", 0) for x in segs if x.get("kind") == "video")
        cl = {"job": rel(str(jp)), "brand": rel(brand_dir), "words": rel(words_p), "punch_words": [],
              "mask_captions": True, "loudness_target": -16, "segments": segs, "sounds": [],
              "out": rel(f"final/LF_{slug(lf.get('title_working') or job['spine']['sentence'])}_v1.mp4")}
        plans.append(("LF", "long-form", cl, lines, problems, total,
                      f"LF \"{lf.get('title_working', '')}\", spine: {job['spine']['sentence']}"))

    # ---- highlights video (HL): a second long-form slot, built from moments instead of chapters
    hl = job.get("highlights") or {}
    if hl.get("status") != "skipped" and hl.get("moments") and (not args.only or "HL" in args.only):
        segs, lines, problems = [{"kind": "ident"}], [], []
        first = None
        for n, m in enumerate(hl["moments"], 1):
            try:
                ca, cb = parse_clip_pair([m.get("vod_in"), m.get("vod_out")], job.get("shorts") or [], m.get("id") or f"H{n}", 1)
                a, b = JOB.tsec(ca), JOB.tsec(cb)
            except ValueError as e:
                problems.append(str(e))
                lines.append(f"  {m.get('id', n)}: [NOT A TIME PAIR]")
                continue
            a, b, notes = snap(a, b) if words else (a, b, [])
            p = find_pull(a, b)
            mid = m.get("id") or f"H{n}"
            if not p:
                problems.append(f"{mid} ({JOB.hms(a)}-{JOB.hms(b)}) isn't inside any pull. Pull it: "
                                f"{need_pull('HL_' + mid, a, b)} and add it to \"pulls\".")
                lines.append(f"  {mid}: {JOB.hms(a)}-{JOB.hms(b)}  [NEEDS A PULL]")
                continue
            v = {"kind": "video", "source": rel(p["file"]), "pull_start": p["vod_start"],
                 "in": round(a - p["vod_start"], 3), "out": round(b - p["vod_start"], 3)}
            if m.get("label"):
                v["label"] = m["label"]
            if first is None:
                first = v
            segs.append(v)
            lines.append(f"  {mid}: {JOB.hms(a)}-{JOB.hms(b)} ({b - a:.1f}s): {m.get('why', '')}" + (" (" + "; ".join(notes) + ")" if notes else ""))
            if words:
                lines.append(f"      said: \"{said(a, b)[:150]}\"")
                lines.append(f"      just before (3s): \"{said(a - 3.0, a).strip()[:120] or '(silence / no words)'}\"")
                lines.append(f"      just after (3s): \"{said(b, b + 3.0).strip()[:120] or '(silence / no words)'}\"")
        if first:
            segs.insert(1, {"kind": "title", "source": first["source"], "in": first["in"], "dur": 2.5,
                            "kicker": ((job.get("creator") or {}).get("name") or "").upper(),
                            "text": (hl.get("title_working") or "HIGHLIGHTS").upper()[:60], "sub": "GTA 6"})
        segs.append({"kind": "endscreen", "dur": 12})
        total = sum(x.get("out", 0) - x.get("in", 0) for x in segs if x.get("kind") == "video")
        if total and total < 300:
            lines.append(f"  NOTE: {total:.0f}s of footage is under 5 minutes. Check the length with your human before it is posted (long-form skill, 2A).")
        cl = {"job": rel(str(jp)), "brand": rel(brand_dir), "words": rel(words_p), "punch_words": [],
              "mask_captions": True, "loudness_target": -16, "segments": segs, "sounds": [],
              "out": rel(f"final/HL_{slug(hl.get('title_working') or 'highlights')}_v1.mp4")}
        plans.append(("HL", "long-form", cl, lines, problems, total,
                      f"HL \"{hl.get('title_working', '')}\" (highlights video, {len(hl['moments'])} moments)"))

    plans.sort(key=lambda p: p[1] == "short")     # long-forms first in the printout: they are made first

    # ---- report
    for w in W:
        print("WARN:", w)
    any_problem = False
    for pid, kind, cl, lines, problems, total, head in plans:
        print(f"\n== {head}")
        print("\n".join(lines))
        print(f"  total video: {total:.1f}s")
        for pr in problems:
            print("  PROBLEM:", pr)
        any_problem |= bool([p for p in problems if "pull" in p or "inside" in p or "time pair" in p or "Short ID" in p])
    if missing_pulls:
        print("\nPulls still needed (each one PASSes or it doesn't count; then add it to job.json \"pulls\"):")
        for cid, cmd, st in missing_pulls:
            print(f"  {cmd}      # then: {{\"file\": \"work/pull_{cid}.mp4\", \"vod_start\": {st}}}")
    if args.dry_run:
        print("\nDRY RUN: nothing written. Read the 'said' lines and the 3s just before/after: does each beat start clean and end on the payoff? Anything important just outside should be pulled in.")
        return
    if any_problem:
        sys.exit("\nNothing written: some beats aren't pulled yet or sit outside their pull. Fix the PROBLEM lines first.")
    outdir.mkdir(parents=True, exist_ok=True)
    for pid, kind, cl, lines, problems, total, head in plans:
        f = outdir / f"{pid}.json"
        v = 2
        while f.exists():
            f = outdir / f"{pid}_v{v}.json"; v += 1
        if f.name != f"{pid}.json":
            cl["out"] = re.sub(r"_v1\.mp4$", f"_v{v - 1}.mp4", cl["out"])
        f.write_text(json.dumps(cl, indent=1, ensure_ascii=False))
        print(f"wrote {f}  ({kind}; preflight: python3 tools/preflight.py {f.relative_to(root)})")
        if f.name != f"{pid}.json":
            print(f"NOTE: {pid}.json already existed, so this run wrote {f.name}. "
                  f"Render THIS file ({f.name}), not {pid}.json. An existing cut list is never overwritten.")
    JOB.save(jp, {**job, "log": (job.get("log") or []) + [{"at": JOB.now(), "event": "cut lists written: " + ", ".join(p[0] for p in plans)}]})


if __name__ == "__main__":
    main()
