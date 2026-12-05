#!/usr/bin/env python3
"""Preflight (v2.10): check a cut list BEFORE anything renders. Fail loud, name the fix.

Why: the worst failure for an agent is a quiet one. Before v2.10 a Short with a missing words
file rendered with no captions and no warning, and a beat whose times fell outside its pull
just came out wrong. You'd report success on a broken file. Preflight turns each of those into
an ERROR line that says what is wrong and how to fix it, and refuses to render.

  python3 tools/preflight.py CUTLIST.json [CUTLIST2.json ...] [--no-captions] [--no-job]

render_short.py and render_longform.py run this on their own before they render, so you can't
skip it by accident. Run it yourself first to see every problem at once.

Exit 0 = no errors (warnings are printed and also land in the render report). Exit 2 = errors.

What it checks (Short and long-form cut lists; the long-form is detected by segment "kind"):
  1. The job sheet: job/job.json exists and passes `job.py check --stage render` (spine named when a story
     video is planned, story video (LF) and highlights video (HL) each planned or skipped with a reason, spine/clips/look decided, outro copied from setup). Found from the
     cut list's "job" field or by looking up from the cut list's folder.
     --no-job: render without a job sheet on purpose (a one-off test). It's noted in the report.
  2. Source files exist and open; every segment's in/out are numbers, out > in, and both sit inside
     that source's length. Times that look like VOD seconds get a fix with the right numbers.
  3. Captions: a words file exists, has words, and words land inside the segments. Every
     normal-speed beat with no words is listed. Deliberately no captions? Say so with
     --no-captions (or "captions": false in the cut list, or "no_captions": true on one segment).
  4. Brand: the brand folder, band frame, kit.json, tag file, outro file, blur file, look name.
  5. Sounds files exist. The hook ends inside the video. brand/word_fixes.json is valid JSON.
  6. (v2.12) Every key is one the renderer reads. A near-miss of a real key ("punchwords") is an ERROR
     that names the right key; any other unknown key is a WARN. Notes: start the key with "_" or use "note".
"""
import json, os, sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PACK = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import job as JOB  # noqa: E402
from media import fit_window  # noqa: E402


_CACHE = {}


def _dur(path):
    cache = _CACHE
    if path not in cache:
        from media import media_duration
        try:
            cache[path] = media_duration(path)
        except Exception as e:          # noqa: BLE001
            cache[path] = -1.0
            cache[path + "#err"] = str(e).splitlines()[0][:160]
    return cache[path]


def _width(path):
    import subprocess
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "json", path], capture_output=True, text=True)
    try:
        s = json.loads(r.stdout)["streams"][0]
        return int(s["width"]), int(s["height"])
    except Exception:                  # noqa: BLE001
        return None, None


def resolve(base, p):
    if p is None:
        return None
    q = Path(p)
    if q.is_absolute():
        return str(q)
    here = (base / q).resolve()
    if here.exists():
        return str(here)
    pk = (PACK / q).resolve()
    return str(pk) if pk.exists() else str(here)


def sound_license_problem(sound_path, base):
    """None if the sound is safe to render, else an error line with the fix.

    Pack sounds (under sounds/) are CC0 and credited in sounds/LICENSE.md. Any other sound must be
    logged in a SOURCES.md for this job (file, source link, licence, credit), because a sound with an
    unknown licence can get a video muted, claimed or taken down after it is posted.
    """
    sp = Path(sound_path).resolve()
    try:
        sp.relative_to((PACK / "sounds").resolve())
        return None
    except ValueError:
        pass
    base = Path(base).resolve()
    roots = [base, base.parent, base.parent.parent]
    cands = [r / name for r in roots for name in ("SOURCES.md", "job/SOURCES.md", "work/SOURCES.md")]
    log = next((c for c in cands if c.exists()), None)
    if log is None:
        return (f"sound {sp.name} is not a pack sound and there is no SOURCES.md for this job. A sound with an unknown "
                f"licence can get the video muted or claimed after posting. FIX: copy templates/SOURCES.md to job/SOURCES.md "
                f"and log this file (source link, licence: CC0, CC BY with credit, or public domain), or use a sound from sounds/wav/.")
    if sp.name not in log.read_text():
        return (f"sound {sp.name} is not a pack sound and is not listed in {log.name} ({log.parent.name}/). "
                f"FIX: add a block for it (file, source link, licence, credit line), or use a sound from sounds/wav/.")
    return None


def is_longform(cl):
    return any("kind" in s for s in cl.get("segments") or []) or ("source" not in cl and "window" not in cl)


def _words(path):
    raw = json.loads(Path(path).read_text())
    out = []
    for w in raw:
        st = float(w.get("start", w.get("t", 0)))
        out.append({"start": st, "end": float(w.get("end", st + 0.3)), "w": w.get("w") or w.get("word") or ""})
    return out


# v2.12: every key the renderers read. Before v2.12 a misspelt key ("punchwords", "caption-y") was
# silently ignored, so the setting did nothing and nobody was told.
NOTE_KEYS = {"note", "notes", "why", "comment", "comments"}     # free notes; or start any key with "_"
SHORT_TOP = {"job", "type", "source", "pull_start", "source_start", "vod_start", "brand", "words", "punch_words",
             "hook", "window", "segments", "sounds", "loudness_target", "short_id", "out", "tag", "thread", "outro",
             "intro", "look", "blur", "caption_y", "captions", "mask_captions", "word_fixes", "top_strip", "fps"}
SHORT_SEG = {"in", "out", "x", "speed", "punch", "label", "game_db", "source", "words", "pull_start",
             "no_captions", "caption_y", "beat"}
LF_TOP = {"job", "brand", "words", "longform_look", "pull_start", "source_start", "vod_start", "word_fixes",
          "punch_words", "mask_captions", "loudness_target", "segments", "sounds", "out", "captions", "fps"}
LF_SEG = {"kind", "source", "in", "out", "dur", "kicker", "text", "sub", "label", "lower_third", "pull_start",
          "file", "speed"}
SUB_KEYS = {"hook": {"text", "until"}, "tag": {"file", "from"}, "thread": {"text", "from"}, "window": {"w", "h", "y"},
            "outro": {"file", "dur", "db"}, "intro": {"file", "dur"}, "lower_third": {"text", "sub", "at", "dur"}}
SOUND_KEYS = {"file", "at", "db"}


def unknown_keys(cl, lf):
    """(errors, warnings) for keys no renderer reads. A near-miss of a real key is an ERROR (the setting
    you meant would be lost); any other unknown key is a WARN. Notes: start the key with "_" or use "note"."""
    import difflib
    E_, W_ = [], []
    top, seg = (LF_TOP, LF_SEG) if lf else (SHORT_TOP, SHORT_SEG)

    def look(d, known, where):
        if not isinstance(d, dict):
            return
        for k in d:
            if k.startswith("_") or k in NOTE_KEYS or k in known:
                continue
            near = difflib.get_close_matches(k.lower().replace("-", "_").replace(" ", "_"), sorted(known), n=1, cutoff=0.75)
            if near:
                E_.append(f"{where}: unknown key \"{k}\". Did you mean \"{near[0]}\"? The renderer ignores keys it "
                          f"doesn't know, so this setting would do nothing. FIX: rename it to \"{near[0]}\".")
            else:
                W_.append(f"{where}: unknown key \"{k}\" is ignored by the renderer. FIX: remove it, or start it with "
                          f"\"_\" (or use \"note\") if it's a note to yourself.")
    look(cl, top, "cut list")
    for name, keys in SUB_KEYS.items():
        if name in cl and isinstance(cl[name], dict):
            look(cl[name], keys, f"cut list \"{name}\"")
    for i, sg in enumerate(cl.get("segments") or []):
        look(sg, seg, f"segment {i}")
        if isinstance(sg, dict) and isinstance(sg.get("lower_third"), dict):
            look(sg["lower_third"], SUB_KEYS["lower_third"], f"segment {i} \"lower_third\"")
    for i, sn in enumerate(cl.get("sounds") or []):
        look(sn, SOUND_KEYS, f"sound {i}")
    return E_, W_


def check(cl_path, no_captions=False, no_job=False, job_path=None):
    """Return (errors, warnings, info). Never raises for a bad cut list; every problem is a line."""
    E, W, info = [], [], {}
    cl_path = Path(cl_path).resolve()
    base = cl_path.parent
    try:
        cl = json.loads(cl_path.read_text())
    except FileNotFoundError:
        return [f"cut list not found: {cl_path}"], W, info
    except json.JSONDecodeError as e:
        return [f"{cl_path.name} is not valid JSON ({e}). FIX: python3 tools/make_cutlist.py writes it for you."], W, info
    lf = is_longform(cl)
    info["kind"] = "long-form" if lf else "short"
    ke, kw = unknown_keys(cl, lf)
    E += ke
    W += kw
    no_caps = no_captions or cl.get("captions") is False

    # 1) job sheet
    if no_job:
        W.append("rendering without a job sheet (--no-job). Fine for a one-off test; a real job starts with "
                 "python3 tools/job.py init.")
    else:
        jp = Path(resolve(base, cl["job"])) if cl.get("job") else (Path(job_path) if job_path else JOB.find_job(None, base))
        if not jp or not jp.exists():
            E.append("no job sheet found (job/job.json, looked up from the cut list's folder). It holds the finish "
                     "line and the story spine, which come before any cut. FIX: python3 tools/job.py init --mode quick, "
                     "name the spine, plan the long-form; or pass --no-job for a one-off test render.")
        else:
            job = JOB.load(jp)
            jb = jp.parent.parent if jp.parent.name == "job" else jp.parent
            je, jw = JOB.check(job, "render", jb)
            E += [f"job sheet: {e}" for e in je]
            W += [f"job sheet: {w}" for w in jw]
            info["job"] = str(jp)
            if not lf:
                import re as _re
                m_ = _re.match(r"(S\d+)_", Path(str(cl.get("out") or "")).name)
                sid = cl.get("short_id") or (m_.group(1) if m_ else None)
                E += [f"job sheet: {g}" for g in JOB.longform_gate(job, jb, sid)]
            ou = job.get("outro") or {}
            if not lf:
                if ou.get("decision") == "off" and cl.get("outro"):
                    E.append("the cut list has an outro, but the job sheet says outro off. FIX: remove \"outro\" from "
                             "the cut list, or change the decision with job.py outro on --why ... (Custom: ask first).")
                if ou.get("decision") == "on" and not cl.get("outro"):
                    W.append("the job sheet says outro on, but this cut list has no \"outro\". Add it, or note why "
                             "this Short is different.")

    segs = cl.get("segments") or []
    if not segs:
        E.append("the cut list has no segments. FIX: python3 tools/make_cutlist.py --job job/job.json --only ID")
        return E, W, info
    if not cl.get("out"):
        E.append("no \"out\" path. FIX: add \"out\": \"final/NAME_v1.mp4\".")
    elif Path(resolve(base, cl["out"])).exists():
        W.append(f"{cl['out']} already exists and will be replaced. Approved or delivered files are never "
                 f"overwritten: use a new name (_v2) if this one was shown to your human.")

    # 2) sources and times
    pull_start = cl.get("pull_start", cl.get("source_start", cl.get("vod_start")))
    main_src = resolve(base, cl.get("source")) if cl.get("source") else None
    if not lf:
        if not main_src:
            E.append("no \"source\" (the pulled clip). FIX: \"source\": \"work/pull_S1.mp4\" from pull_window.py.")
        # No "window" (or "auto") means: fit the default vertical crop to this source's size.
        win = cl.get("window")
        if not win or win == "auto":
            sw0, sh0 = _width(main_src) if (main_src and os.path.exists(main_src)) else (None, None)
            cl["window"] = fit_window(sw0, sh0)
            W.append(f"no \"window\" in the cut list, so the crop is fitted to the source: {cl['window']}.")
    seg_src = []
    for i, s in enumerate(segs, 1):
        kind = s.get("kind", "video")
        if lf and kind not in ("ident", "title", "act", "video", "endscreen"):
            E.append(f"segment {i}: unknown kind {kind!r}. Use ident, title, act, video or endscreen.")
            seg_src.append(None); continue
        if lf and kind in ("ident", "endscreen"):
            seg_src.append(None); continue
        sp = resolve(base, s.get("source")) if s.get("source") else main_src
        seg_src.append(sp)
        if not sp:
            E.append(f"segment {i}: no source file. FIX: give it \"source\".")
            continue
        if not os.path.exists(sp):
            E.append(f"segment {i}: source {sp} doesn't exist. FIX: pull it first (tools/pull_window.py) and use a PASS pull.")
            continue
        d = _dur(sp)
        if d <= 0:
            E.append(f"segment {i}: {sp} won't open ({_CACHE.get(sp + '#err', 'no duration')}). "
                     f"FIX: re-pull it; never cut from a broken file.")
            continue
        try:
            a = float(s["in"])
            b = float(s["out"]) if kind == "video" else a + float(s.get("dur", 2.5))
        except (KeyError, TypeError, ValueError):
            E.append(f"segment {i}: \"in\"/\"out\" missing or not numbers ({s.get('in')!r}, {s.get('out')!r}). "
                     f"FIX: seconds in that source file, like 57.0.")
            continue
        ps = s.get("pull_start", pull_start)
        label = f"segment {i} ({a:.2f}-{b:.2f} s)"
        if b - a < 0.2:
            E.append(f"{label}: out is not after in. A zero or negative beat used to vanish without a word. "
                     f"FIX: check the times.")
        elif a < 0 or b > d + 0.05:
            msg = f"{label}: outside {Path(s.get('source') or cl.get('source') or sp).name}, which is {d:.2f} s long."
            if ps is not None and 0 <= a - float(ps) and b - float(ps) <= d + 0.05:
                msg += (f" These look like VOD seconds. FIX: subtract pull_start ({float(ps):g}): in {a - float(ps):.2f}, "
                        f"out {b - float(ps):.2f}.")
            else:
                msg += " FIX: use times inside the pull, or pull a window that covers this beat."
            E.append(msg)
        if s.get("speed") is not None and float(s["speed"]) <= 0:
            E.append(f"{label}: speed must be above 0.")
        if not lf and cl.get("window") and kind == "video":
            sw, sh = _width(sp)
            w = cl["window"]
            if sw and (int(w.get("w", 0)) > sw or int(w.get("h", 0)) + int(w.get("y", 0)) > sh):
                E.append(f"{label}: the window {w} doesn't fit inside {Path(sp).name} ({sw}x{sh}). "
                         f"FIX: remove \"window\" from the cut list (and job.json) to use the crop fitted to this size, {fit_window(sw, sh)}.")
            xs = s.get("x")
            pts = [xs] if isinstance(xs, (int, float)) else [p[1] for p in xs] if isinstance(xs, list) else []
            if sw and any(x < 0 or x > sw - int(w.get("w", 0)) for x in pts):
                W.append(f"{label}: an x position is outside 0..{sw - int(w.get('w', 0))}; it will be clamped.")

    # 3) captions
    if no_caps:
        W.append("captions are OFF on purpose (--no-captions or \"captions\": false). Say so in the packaging notes; "
                 "many viewers watch muted.")
    elif not cl.get("words") and not any(s.get("words") for s in segs):
        E.append("no \"words\" file, so this would render with NO captions. FIX: point \"words\" at the transcript "
                 "(scan/words.json from scan_stream.py, or recipe R3). No speech on purpose? Use --no-captions.")
    else:
        total_hits, empty = 0, []
        cache = {}
        for i, (s, sp) in enumerate(zip(segs, seg_src), 1):
            if (lf and s.get("kind", "video") != "video") or not sp or s.get("no_captions"):
                continue
            if abs(float(s.get("speed", 1)) - 1) > 1e-6:
                continue
            wf = s.get("words") or cl.get("words")
            ps = s.get("pull_start", pull_start)
            if not lf and sp != main_src and not s.get("words") and s.get("pull_start") is None:
                E.append(f"segment {i} comes from another pull ({Path(s.get('source') or sp).name}) and has no \"words\" or \"pull_start\", "
                         f"so it would get no captions (this used to be a quiet note). FIX: give it \"pull_start\" "
                         f"(VOD seconds of that pull's start) or its own \"words\"; or \"no_captions\": true on purpose.")
                continue
            wp = resolve(base, wf)
            if wp not in cache:
                if not os.path.exists(wp):
                    E.append(f"words file {wf} doesn't exist. FIX: run the transcript (scan_stream.py) or fix the path. "
                             f"No speech on purpose? --no-captions.")
                    cache[wp] = None
                else:
                    try:
                        cache[wp] = _words(wp)
                    except Exception as e:        # noqa: BLE001
                        E.append(f"words file {wf} can't be read ({e}). It must be a list of {{\"start\", \"end\", \"w\"}}.")
                        cache[wp] = None
                    if cache[wp] == []:
                        E.append(f"words file {wf} is empty: the Short would have no captions. FIX: re-run the "
                                 f"transcript for this stretch, or --no-captions if there's truly no speech.")
            ws = cache[wp]
            if not ws:
                continue
            a, b = float(s["in"]), float(s["out"])
            d = _dur(sp)
            shift = 0.0
            if max(w["start"] for w in ws) > d + 1.0:     # VOD-time words
                if ps is None:
                    E.append(f"segment {i}: the words are in VOD seconds but there's no \"pull_start\". FIX: add "
                             f"\"pull_start\": <the --start you gave pull_window.py>.")
                    continue
                shift = float(ps)
            n = sum(1 for w in ws if w["start"] - shift < b and max(w["end"], w["start"] + 0.01) - shift > a)   # v2.12: overlap, as the renderers place words
            total_hits += n
            if n == 0:
                empty.append(i)
        if not E and total_hits == 0:
            E.append("no transcript words fall inside any segment, so captions would be empty. FIX: check pull_start "
                     "and the segment times; or --no-captions if there's no speech on purpose.")
        elif empty:
            W.append(f"no spoken words in segment(s) {', '.join(map(str, empty))}: those beats will have no captions. "
                     f"If that's on purpose (pure action), add \"no_captions\": true to them so the report says so.")
        info["caption_words_in_segments"] = total_hits

    # 4) brand
    brand = Path(resolve(base, cl.get("brand", "brand")))
    if not brand.is_dir():
        E.append(f"brand folder {brand} doesn't exist. FIX: python3 tools/make_brand_kit.py ... --out brand (AGENTS.md, Step 1).")
    else:
        if not (brand / "kit.json").exists():
            W.append(f"{brand}/kit.json is missing; the look and caption colours fall back to defaults. Rebuild the kit.")
        if not lf and not (brand / "band_frame_1080x1920.png").exists() and (cl.get("look") or "house") == "house":
            E.append(f"{brand}/band_frame_1080x1920.png is missing (the house look needs it). FIX: rebuild the brand kit.")
        if lf:
            for s in segs:
                if s.get("kind") == "ident" and not os.path.exists(resolve(base, s.get("file") or str(brand / "intro_16x9.mp4"))):
                    E.append("ident: brand/intro_16x9.mp4 (or the segment's \"file\") is missing. FIX: rebuild the kit or give \"file\".")
                if s.get("kind") == "endscreen" and not os.path.exists(resolve(base, s.get("file") or str(brand / "endscreen_16x9.png"))):
                    E.append("endscreen: brand/endscreen_16x9.png (or \"file\") is missing.")
        wfp = brand / "word_fixes.json"
        if wfp.exists():
            try:
                json.loads(wfp.read_text())
            except json.JSONDecodeError as e:
                E.append(f"{wfp} is not valid JSON ({e}). FIX: repair it (python3 tools/wordfix.py list --brand {brand}).")
    if lf:
        try:
            import longform_looks as LL
            kitp = brand / "kit.json"
            kit_lk = ""
            if kitp.exists():
                try:
                    kit_lk = json.loads(kitp.read_text()).get("longform_look", "")
                except json.JSONDecodeError:
                    pass
            for where, val in (("the cut list", cl.get("longform_look")), ("brand/kit.json", kit_lk)):
                if val:
                    LL.resolve_look(val)
        except ValueError as e:
            E.append(str(e) + " FIX: set longform_look to one of those names (or remove it for the default, broadcast).")
        for i, s_ in enumerate(segs):
            lt = s_.get("lower_third")
            if lt is None:
                continue
            if not isinstance(lt, dict):
                E.append(f"segment {i + 1}: lower_third must be an object like {{\"text\": \"NAME\", \"sub\": \"...\", \"at\": 0.5, \"dur\": 4}}.")
                continue
            try:
                at, ld = float(lt.get("at", 0.5)), float(lt.get("dur", 4.0))
            except (TypeError, ValueError):
                E.append(f"segment {i + 1}: lower_third at/dur must be numbers (seconds into the segment).")
                continue
            seg_len = float(s_.get("out", 0)) - float(s_.get("in", 0)) if s_.get("kind", "video") == "video" else 0
            if s_.get("kind", "video") != "video":
                E.append(f"segment {i + 1}: lower_third only goes on a video segment, not {s_.get('kind')!r}.")
            elif at + ld > seg_len + 0.05:
                W.append(f"segment {i + 1}: lower_third runs to {at + ld:.1f} s but the segment is {seg_len:.1f} s long; it will be cut off.")
    look = cl.get("look")
    if look:
        try:
            import looks as LK
            LK.resolve_look(look)
        except SystemExit as e:
            E.append(f"look {look!r}: {e}")
        except Exception as e:       # noqa: BLE001
            E.append(f"look {look!r} is not a known look ({e}). Ids are in looks/menu.md.")
    tag = cl.get("tag")
    if tag and not os.path.exists(resolve(base, tag.get("file", ""))):
        E.append(f"tag file {tag.get('file')} doesn't exist. FIX: use one from the brand kit (brand/tag_youtube.png ...).")
    outro = cl.get("outro")
    if outro and not os.path.exists(resolve(base, outro.get("file", ""))):
        E.append(f"outro file {outro.get('file')} doesn't exist.")
    if outro:
        info["outro_dur"] = outro.get("dur")
    intro = cl.get("intro")
    intro_file = (intro.get("file") if isinstance(intro, dict) else intro) if intro else None
    if intro_file and not os.path.exists(resolve(base, intro_file)):
        E.append(f"intro file {intro_file} doesn't exist.")
    bl = cl.get("blur")
    for b in (bl if isinstance(bl, list) else [bl] if bl else []):
        if isinstance(b, str) and not os.path.exists(resolve(base, b)):
            E.append(f"blur file {b} doesn't exist. FIX: run tools/blur_privates.py first (Shorts skill 5.10).")
    from media import media_duration as _md
    total = 0.0
    try:
        for s in cl.get("segments") or []:
            if s.get("kind") in (None, "video") and s.get("out") is not None:
                total += (float(s["out"]) - float(s.get("in") or 0)) / float(s.get("speed") or 1)
        if outro and outro.get("dur"):
            total += float(outro.get("dur") or 0)
    except Exception:
        total = 0.0
    for snd in cl.get("sounds") or []:
        sf = resolve(base, snd.get("file", ""))
        if not os.path.exists(sf):
            E.append(f"sound {snd.get('file')} doesn't exist. FIX: use a path under sounds/wav/.")
            continue
        lic = sound_license_problem(sf, base)
        if lic:
            E.append(lic)
        try:
            sd = _md(sf)
            end = float(snd.get("at") or 0) + sd
            if total and end > total + 0.05:
                W.append(f"sound {snd.get('file')} at {snd.get('at')}s runs to {end:.2f}s, past the Short's {total:.2f}s. "
                         "The renderer will hold the last frame so the tail isn't cut off; check it.")
        except Exception:
            pass
    if not lf:
        hook = cl.get("hook")
        if not hook or not str(hook.get("text", "")).strip():
            W.append("no hook text. Frame one should say what the Short is about (Shorts skill 6).")
    return E, W, info


def run_or_exit(cl_path, no_captions=False, no_job=False):
    """Used by the renderers: print everything, exit 2 on errors, return warnings otherwise."""
    E, W, info = check(cl_path, no_captions, no_job)
    for w in W:
        print("PREFLIGHT WARN:", w, file=sys.stderr)
    if E:
        for e in E:
            print("PREFLIGHT ERROR:", e, file=sys.stderr)
        print(f"PREFLIGHT FAILED: {len(E)} problem(s) in {Path(cl_path).name}. Nothing was rendered. "
              f"Fix each line above and run again.", file=sys.stderr)
        sys.exit(2)
    print(f"preflight: PASS ({info.get('kind')}, {len(W)} warning(s))")
    return W, info


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Check cut lists before rendering. Exit 2 on any error.")
    ap.add_argument("cutlists", nargs="+")
    ap.add_argument("--no-captions", action="store_true", help="no captions on purpose")
    ap.add_argument("--no-job", action="store_true", help="no job sheet on purpose (one-off test)")
    args = ap.parse_args()
    bad = 0
    for c in args.cutlists:
        E, W, info = check(c, args.no_captions, args.no_job)
        print(f"== {c} ({info.get('kind', '?')})")
        for w in W:
            print("  WARN:", w)
        for e in E:
            print("  ERROR:", e)
        print("  " + ("PASS" if not E else f"FAIL ({len(E)} error(s))"))
        bad += bool(E)
    sys.exit(2 if bad else 0)


if __name__ == "__main__":
    main()
