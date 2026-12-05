#!/usr/bin/env python3
"""The job sheet (v2.10, updated v2.12): the finish line, the story spine, the rulings and your place, on disk.

Why this exists: an agent on v2.9 cut two good Shorts and stopped. It had seen the long-form
step, but nothing in front of it said the job wasn't finished. This file is that something.
It is written first, read back whenever you lose your place, and checked before any render.

  python3 tools/job.py init --mode quick|walkdown|custom [--creator NAME] [--vod URL] [--dir job]
                       (walkdown is the walk-down path; custom is the same alias).
                       Also writes job/checklist.md (named moments) and job/saved_moments.md (saved for later).
  python3 tools/job.py status                      where am I, what's left, what's next (rewrites JOB.md)
  python3 tools/job.py spine "one sentence" --story "how it starts, what keeps getting in the way, how it ends"
                       [--by agent --why "..." --cost "..."]  (agent = a ruling; human = your human said it)
  python3 tools/job.py ruling --what "..." --why "..." --cost "what it costs if wrong" [--undo "..."] [--checkpoint clips|look]
  python3 tools/job.py checkpoint spine|clips|look|outro approved|ruled [--note "..."]
  python3 tools/job.py outro off|on [--source existing|final_frame|custom] [--file F] [--dur 1.5] --why "..." [--by agent|human]
  python3 tools/job.py mark ID made --file PATH | skipped --reason "..." | waiting --on "..."
                       v2.12: a Short or long-form is marked made only when its render report is a PASS.
                       A WARN or FAIL render is refused, unless you add --override "why" (logged as a ruling,
                       shown on the done card). Fix and re-render first; override only when your human accepts it.
                       (ID is LF = story video, HL = highlights video, S1, S2 ... = Shorts, COVERS, PACKAGING, TOUCH_UP_LIST)
  python3 tools/job.py make both|shorts|longforms [--why "..."]
                       the one-time "what to make" choice from setup (VOICE.md, item 13). shorts skips LF and HL, and
                       longforms skips the Shorts, each with the reason "human setup choice". Re-run it to change the
                       choice: only slots skipped for that setup reason reopen. No make field means both.
  python3 tools/job.py log "what just happened"
  python3 tools/job.py check --stage cut|render|done   exit 1 with each problem and its fix
                       cut = spine set (only needed when you make a story video), story video (LF) and highlights
                             video (HL) each planned or skipped with a reason, Shorts listed
                       render = cut + spine, clips and look decided, and the outro copied from setup (VOICE.md); preflight runs this
                       done = render + every deliverable made (file exists, PASS report or a logged override), skipped (reason) or waiting (on what)

Every command looks for job/job.json from the current folder (or pass --job PATH).
Nothing is ever removed: rulings and the log only grow, and a status change keeps the old one in the log.
Chapters and Shorts are edited in job.json directly (the template shows the shape); `check` validates them.
"""
import json, re, sys, time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PACK = TOOLS.parent
TEMPLATE = PACK / "templates" / "job.json"
PACK_VERSION = "2.12"   # written into every new job sheet (v2.11 still wrote 2.10)
STATES = ("made", "skipped", "waiting")
CHECKPOINTS = ("spine", "clips", "look", "outro")
MAKE_CHOICES = ("both", "shorts", "longforms")
SETUP_REASON = "human setup choice"
PLACEHOLDER = re.compile(r"^\s*$|^(todo|tbd|\?+|n/?a|none|\.\.\.)\.?$|<[^>]+>", re.I)


def now():
    return time.strftime("%Y-%m-%d %H:%M")


def tsec(v):
    """Seconds from 4527, 4527.3, "1:15:27", "1:15:27.5" or "75:27". None stays None."""
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip()
    if re.fullmatch(r"-?\d+(\.\d+)?", s):
        return float(s)
    parts = s.split(":")
    if not all(re.fullmatch(r"\d+(\.\d+)?", p) for p in parts) or len(parts) > 3:
        raise ValueError(f"not a time: {v!r} (use seconds like 4527.3 or H:MM:SS like 1:15:27)")
    t = 0.0
    for p in parts:
        t = t * 60 + float(p)
    return t


def hms(t):
    if t is None:
        return "?"
    t = float(t)
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:04.1f}" if h else f"{int(m)}:{s:04.1f}"


def find_job(path=None, start=None):
    if path:
        p = Path(path)
        return p if p.exists() else None
    d = Path(start or ".").resolve()
    for cand in [d] + list(d.parents):
        for rel in ("job/job.json", "job.json"):
            if (cand / rel).exists():
                return cand / rel
    return None


HL_DEFAULT = {"id": "HL", "status": "planned", "title_working": "", "reason": "", "moments": [], "file": ""}


def load(path):
    job = json.loads(Path(path).read_text())
    # Older job sheets have no highlights slot. Give them a PLANNED one (never "made"), so `check`
    # asks you to plan it or skip it with a reason.
    if "highlights" not in job:
        job["highlights"] = json.loads(json.dumps(HL_DEFAULT))
    return job


def save(path, job):
    path = Path(path)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(job, indent=1, ensure_ascii=False))
    tmp.replace(path)                      # atomic: a crash never leaves half a job sheet
    (path.parent / "JOB.md").write_text(render_md(job))


def blank(v):
    return v is None or (isinstance(v, str) and bool(PLACEHOLDER.search(v)))


def deliverables(job):
    """Every deliverable the job promises, as (id, kind, dict)."""
    out = []
    lf = job.get("longform") or {}
    out.append(("LF", "long-form", lf))
    out.append(("HL", "long-form", job.get("highlights") or HL_DEFAULT))
    for s in job.get("shorts") or []:
        out.append((s.get("id", "?"), "short", s))
    for k in ("covers", "packaging", "touch_up_list"):
        if k in job:
            out.append((k.upper(), k, job[k]))
    return out


def render_report(fp):
    """Read the render report next to a finished file. Returns (status, report):
    status is "pass", "not pass", "missing" or "unreadable". Only "pass" counts as done (v2.12)."""
    rp = Path(str(fp) + ".report.json")
    if not rp.exists():
        return "missing", None
    try:
        rep = json.loads(rp.read_text())
    except Exception:            # noqa: BLE001
        return "unreadable", None
    return ("pass" if rep.get("pass") is True else "not pass"), rep


def report_problems(rep):
    """The check lines that kept a report from passing, short and plain."""
    if not rep:
        return []
    out = list(rep.get("warnings") or [])
    fl = (rep.get("checks") or {}).get("flash") or {}
    if fl.get("fail"):
        out.append("flash check: FAIL (strobe)")
    return out[:6]


# ------------------------------------------------------------------ checks
WALKDOWN_MODES = ("custom", "walkdown")  # both mean the walk-down path; --mode custom still works


def is_walkdown(mode):
    return mode in WALKDOWN_MODES


def mode_label(mode):
    if is_walkdown(mode):
        return "walk-down"
    return mode or "NOT SET"


def lf_hl_overlap(lf, hl):
    """Warnings for highlight moments that share VOD time with a story-video chapter.

    A moment belongs to one long-form or the other (long-form skill, 3A and 3B): the same clip in both
    makes a viewer who watches both see it twice. A warning, not an error, because the human may want it.
    """
    if lf.get("status") == "skipped" or hl.get("status") == "skipped":
        return []
    spans = []
    for c in lf.get("chapters") or []:
        try:
            a, b = tsec(c.get("vod_in")), tsec(c.get("vod_out"))
        except ValueError:
            continue
        if a is not None and b is not None and b > a:
            spans.append((c.get("id", "?"), a, b))
    W = []
    for m in hl.get("moments") or []:
        try:
            a, b = tsec(m.get("vod_in")), tsec(m.get("vod_out"))
        except ValueError:
            continue
        if a is None or b is None or b <= a:
            continue
        for cid, ca, cb in spans:
            shared = min(b, cb) - max(a, ca)
            if shared > 0:
                W.append(f"highlight moment {m.get('id', '?')} ({hms(a)}-{hms(b)}) shares {shared:.0f}s with story chapter {cid} "
                         f"({hms(ca)}-{hms(cb)}). A viewer who watches both would see it twice. FIX: decide which video it "
                         f"belongs to (long-form skill, 3A and 3B) and move it out of the other, or keep it and log why in rulings.")
    return W


def check(job, stage="cut", base=None):
    """Return (errors, warnings). Each error says what is wrong and how to fix it."""
    E, W = [], []
    mode = job.get("mode")
    if mode not in ("quick",) + WALKDOWN_MODES:
        E.append("mode is not set. FIX: quick if your human didn't answer the first message, walkdown if they chose "
                 "the questions: python3 tools/job.py init --mode walkdown (or --mode custom; both are the walk-down path).")
    sp = job.get("spine") or {}
    lf = job.get("longform") or {}
    hl = job.get("highlights") or HL_DEFAULT
    # The story spine is required only when you are making a story video (LF). A highlights-only job,
    # or Shorts only with both long-form slots skipped, does not need one.
    spine_needed = lf.get("status") != "skipped"
    if spine_needed and blank(sp.get("sentence")):
        E.append("the story spine is empty, and it is the gate before cutting a story video. FIX: name the one thing this stream "
                 "keeps coming back to, in one sentence: python3 tools/job.py spine \"...\" --story \"...\" "
                 "(skills/stream-job/SKILL.md, step 2). No story video this time? python3 tools/job.py mark LF skipped "
                 "--reason \"...\" and the spine isn't needed.")
    elif spine_needed and len(re.findall(r"[.!?](\s|$)", sp["sentence"].strip())) > 1:
        W.append("the spine is more than one sentence. If you need two, you may have two stories; pick the one "
                 "the stream returns to most.")
    if spine_needed and not blank(sp.get("sentence")) and blank(sp.get("story")):
        W.append("no story paragraph under the spine. Write how it starts, what keeps getting in the way, and how "
                 "it ends. If it reads like a list of clips, it isn't a story yet.")
    cps = job.get("checkpoints") or {}
    rul = job.get("rulings") or []
    need_cp = ["spine"] if stage == "cut" else list(CHECKPOINTS)
    if not spine_needed:
        need_cp = [c for c in need_cp if c != "spine"]
    for c in need_cp:
        st = (cps.get(c) or {}).get("status", "todo")
        if st == "todo" and c == "spine" and blank(sp.get("sentence")):
            continue                      # already reported above, with the one command that fixes both
        if st == "todo":
            if c == "outro":
                E.append("the outro isn't decided yet. FIX: the outro is set once in setup (AGENTS.md, Outro setup), "
                         "saved in VOICE.md, and copied here. Don't ask again on this stream. "
                         "python3 tools/job.py outro off --why \"...\" (or on --file ... --source existing|final_frame|custom). "
                         "Quick: keep the one you already use, otherwise off.")
            elif mode == "quick":
                fx = f"python3 tools/job.py ruling --checkpoint {c} --what \"...\" --why \"...\" --cost \"...\""
                E.append(f"checkpoint '{c}' has no ruling. FIX: on the Quick path you decide it yourself and write it down: {fx}")
            else:
                E.append(f"checkpoint '{c}' is still open. FIX: offer your human three options when you can "
                         f"(skills/stream-job/SKILL.md, Walk-down checkpoints) and record it: "
                         f"python3 tools/job.py checkpoint {c} approved --note "
                         f"\"what they said\". If they are away, rule it and mark it 'ruled'; show them later.")
        elif st == "ruled" and is_walkdown(mode):
            W.append(f"checkpoint '{c}' was ruled by you on the Walk-down path. Show it to your human when they're back.")
        if st == "ruled" and not any(r.get("what", "").lower().startswith(c) for r in rul):
            W.append(f"checkpoint '{c}' is 'ruled' but no ruling starts with '{c}:'. Log what you decided and why, "
                     f"so your human can undo it.")
    ou = job.get("outro") or {}
    if stage in ("render", "done") or (cps.get("outro") or {}).get("status", "todo") != "todo":
        if ou.get("decision") not in ("on", "off"):
            E.append("the outro decision is empty. FIX: copy it from VOICE.md (set once in setup; AGENTS.md, Outro setup): "
                     "python3 tools/job.py outro off --why \"...\" or on --file ... --dur 1.5 "
                     "--source existing|final_frame|custom.")
        elif ou.get("decision") == "on" and blank(ou.get("file")):
            E.append("outro is on but has no file. FIX: --file brand/endscreen_9x16.png or their own end card/clip.")
    shorts = job.get("shorts") or []
    make = job.get("make") or "both"
    if make == "longforms":
        for s_ in shorts:
            if s_.get("status", "planned") == "planned":
                W.append(f"{s_.get('id', '?')}: the setup choice is long-forms only, so no Shorts are made. FIX: python3 tools/job.py make longforms "
                         f"(skips it with the reason '{SETUP_REASON}'), or change the choice with python3 tools/job.py make both (or shorts).")
    if not shorts and lf.get("status") != "skipped" and make != "longforms":
        E.append("no Shorts are planned. FIX: list the Shorts in job.json (shorts: [...]); each serves the spine "
                 "or is a stand-alone moment you say is stand-alone.")
    chap_ids = set()
    for c in lf.get("chapters") or []:
        chap_ids.add(c.get("id"))
        if lf.get("status") == "skipped":
            continue  # leftover empty starter chapters don't fail a shorts-only job
        try:
            a, b = tsec(c.get("vod_in")), tsec(c.get("vod_out"))
            if a is None or b is None or b <= a:
                E.append(f"chapter {c.get('id')}: vod_in/vod_out missing or out <= in. FIX: give VOD times like 1:15:27.")
        except ValueError as e:
            E.append(f"chapter {c.get('id')}: {e}")
    if lf.get("status") == "skipped":
        if blank(lf.get("reason")):
            E.append("the story video (LF) is skipped with no written reason. FIX: python3 tools/job.py mark LF skipped "
                     "--reason \"...\" (for example: 'the stream is 25 minutes of one moment; nothing to tie together'). "
                     "'Two Shorts is enough' is not a reason by itself.")
    elif not (lf.get("chapters") or []):
        (E if stage == "cut" else W).append(
            "the story video (LF) has no chapters. FIX: plan it first: 3 to 5 chapters with VOD times that tell the spine "
            "(long-form skill, section 4), then pick Shorts from inside them. Or skip it with a written reason.")
    # ---- the highlights video (HL): a second, optional long-form slot, planned from moments
    if hl.get("status") == "skipped":
        if blank(hl.get("reason")):
            E.append("the highlights video (HL) is skipped with no written reason. FIX: python3 tools/job.py mark HL skipped "
                     "--reason \"...\" (for example: 'no moment lands without setup'). "
                     "'Two Shorts is enough' is not a reason by itself.")
    else:
        moments = hl.get("moments") or []
        if not moments:
            (E if stage == "cut" else W).append(
                "the highlights video (HL) has no moments. FIX: plan it (list moments with vod_in, vod_out and a short why; "
                "long-form skill, sections 3A and 3B), or skip it with a written reason: "
                "python3 tools/job.py mark HL skipped --reason \"...\".")
        for m in moments:
            try:
                a, b = tsec(m.get("vod_in")), tsec(m.get("vod_out"))
                if a is None or b is None or b <= a:
                    E.append(f"highlight moment {m.get('id', '?')}: vod_in/vod_out missing or out <= in. FIX: give VOD times like 1:15:27.")
            except ValueError as e:
                E.append(f"highlight moment {m.get('id', '?')}: {e}")
            if blank(m.get("why")):
                W.append(f"highlight moment {m.get('id', '?')}: no 'why'. Say in a line why it lands with no setup (long-form skill, 3B).")
    W += lf_hl_overlap(lf, hl)
    for s in shorts:
        sid = s.get("id", "?")
        if s.get("status") == "skipped":
            # A skipped Short (for example the starter S1 after `job.py make longforms`) has nothing to plan.
            # Its reason is checked at the done stage; its blank beats are not errors.
            continue
        if spine_needed and blank(s.get("serves_spine")) and not s.get("standalone"):
            W.append(f"{sid}: no 'serves_spine' line. Say how it serves the spine, or set \"standalone\": true and "
                     f"say why it's still worth posting.")
        if s.get("from_chapter") and chap_ids and s["from_chapter"] not in chap_ids:
            E.append(f"{sid}: from_chapter {s['from_chapter']!r} isn't a chapter id ({', '.join(sorted(map(str, chap_ids)))}).")
        if not s.get("beats"):
            (E if stage == "cut" else W).append(f"{sid}: no beats. FIX: add beats with VOD times: "
                                                 f"\"beats\": [{{\"vod_in\": \"1:15:27\", \"vod_out\": \"1:15:33\"}}].")
        for k, bt in enumerate(s.get("beats") or [], 1):
            try:
                a, b = tsec(bt.get("vod_in")), tsec(bt.get("vod_out"))
                if a is None or b is None:
                    E.append(f"{sid} beat {k}: vod_in or vod_out missing.")
                elif b - a < 0.5:
                    E.append(f"{sid} beat {k}: out ({hms(b)}) is not after in ({hms(a)}). Bad times are errors, not "
                             f"silent drops. FIX: check the transcript times.")
            except ValueError as e:
                E.append(f"{sid} beat {k}: {e}")
    if stage == "done":
        for did, kind, d in deliverables(job):
            st = d.get("status", "planned")
            if st not in STATES:
                E.append(f"{did} ({kind}) is '{st}'. Each deliverable ends made, skipped with a reason, or waiting on "
                         f"your human. FIX: finish it, or python3 tools/job.py mark {did} skipped --reason \"...\".")
            elif st == "made":
                f = d.get("file")
                fp = (Path(base) / f) if (f and base and not Path(f).is_absolute()) else (Path(f) if f else None)
                if blank(f):
                    E.append(f"{did} is 'made' but has no file. FIX: mark {did} made --file PATH.")
                elif fp is not None and not fp.exists():
                    E.append(f"{did} is 'made' but {f} doesn't exist. Don't claim a file you can't open.")
                elif kind in ("short", "long-form") and fp is not None:
                    rs, _ = render_report(fp)
                    ov = d.get("override") or {}
                    if rs != "pass" and ov.get("file") == f and not blank(ov.get("why")):
                        W.append(f"{did}: made with an override (render report {rs}): {ov.get('why')}. Tell your human; "
                                 f"this file did not pass its checks.")
                    elif rs == "missing":
                        E.append(f"{did}: no render report next to {f}. Only a file with a PASS report is done. FIX: render it "
                                 f"with the pack's renderer, or mark it waiting and say why.")
                    elif rs != "pass":
                        E.append(f"{did}: the render report for {f} is {rs}, not a PASS. Fix it, or mark it waiting and say why.")
            elif st == "skipped" and blank(d.get("reason")):
                E.append(f"{did} is skipped with no reason. FIX: mark {did} skipped --reason \"...\".")
            elif st == "waiting" and blank(d.get("on")):
                E.append(f"{did} is waiting with nothing named. FIX: mark {did} waiting --on \"what your human needs to do\".")
        ce, cw, _ = named_moments_check(job, base)
        E.extend(ce)
        W.extend(cw)

    # Keep TASTE.md wired when the file exists
    creator = job.get("creator") or {}
    if base:
        taste_candidates = [Path(base) / "TASTE.md", Path(base) / "job" / "TASTE.md"]
        taste_file = next((fp for fp in taste_candidates if fp.exists()), None)
        taste_field = (creator.get("taste") or "").strip()
        if taste_file and not taste_field:
            W.append(f"TASTE.md exists at {taste_file.relative_to(base) if str(taste_file).startswith(str(base)) else taste_file} "
                     "but creator.taste is blank. Set creator.taste to that path so the job sheet points at their answers.")
        if is_walkdown(mode):
            never = (job.get("never_post") or creator.get("never_post") or "")
            if blank(never):
                W.append("Walk-down: the 'never post' question has no answer yet. Ask it once, and record the answer "
                         "(or mark it waiting). Don't guess what they don't want posted.")
    vod = job.get("vod") or {}
    url = (vod.get("url") or "").strip()
    parts = vod.get("parts") or []
    if url and not parts:
        looks_local = Path(url).exists() or url.startswith("/") or url.endswith(".mp4")
        looks_url = "://" in url or url.startswith("http")
        if not looks_local and not looks_url and " " in url:
            W.append("vod.url looks like a description, not a URL or a local file. For a split local VOD, set "
                     'vod.parts to [{"file": "work/part1.mp4", "vod_start": 0}, {"file": "work/part2.mp4", "vod_start": <offset>}] '
                     "and leave url empty. Don't ask pull_window.py to open a sentence.")
    if ou.get("decision") == "on" and ou.get("file") and base:
        fp = Path(ou["file"]) if Path(str(ou["file"])).is_absolute() else Path(base) / ou["file"]
        if fp.exists() and fp.suffix.lower() in {".mp4", ".mov", ".webm", ".mkv", ".m4v"}:
            try:
                sys.path.insert(0, str(TOOLS))
                from media import media_duration
                real = media_duration(str(fp))
                stored = ou.get("dur")
                if stored is not None and real > 0 and abs(float(stored) - real) > 0.25 and float(stored) == 1.5:
                    W.append(f"outro file {ou['file']} is {real:.1f}s but the job sheet stores dur=1.5 (the still-card default). "
                             "Re-run job.py outro on --file ... so the real length is stored, or pass --dur with the real length.")
            except Exception:
                pass
    if stage in ("render", "done") and base:
        try:
            sys.path.insert(0, str(TOOLS))
            import placeholder_check as PCH
            hits = PCH.check_job(job, base)
            for h in hits:
                E.append("placeholder name 'Slim' found in this job's copy (" + h + "). "
                         "Slim is only a stand-in for your human. Replace it with their name, or how they want the people "
                         "on screen credited. If this really is a Slimspen job, set creator.name to Slim or Slimspen.")
        except Exception as e:  # noqa: BLE001
            W.append(f"placeholder_check could not run ({e}).")
    return E, W


# ------------------------------------------------------------------ the order: long-forms first, then Shorts
def longform_gate(job, base=None, short_id=None):
    """Why a Short may not be rendered yet, as a list of messages (empty = go ahead).

    One order for every job: the long-form video(s) this job makes (LF, HL) are finished and exported first,
    then the Shorts are cut from them. A long-form slot counts as exported when it is 'made' and its file exists.
    Not blocked: Shorts-only jobs (make shorts, or both long-form slots skipped) and a Short marked
    "standalone": true (a moment worth posting on its own).
    """
    if (job.get("make") or "both") == "shorts":
        return []
    if short_id:
        sh = next((s for s in job.get("shorts") or [] if str(s.get("id", "")).upper() == str(short_id).upper()), None)
        if sh and sh.get("standalone"):
            return []
    slots = [("LF", job.get("longform") or {}), ("HL", job.get("highlights") or HL_DEFAULT)]
    open_ = []
    for did, d in slots:
        if d.get("status") == "skipped":
            continue
        f = d.get("file")
        fp = (Path(base) / f) if (f and base and not Path(f).is_absolute()) else (Path(f) if f else None)
        if d.get("status") != "made" or blank(f) or (base is not None and fp is not None and not fp.exists()):
            open_.append(did)
    if not open_:
        return []
    names = " and ".join(open_)
    return [f"the long-form first order: {names} {'is' if len(open_) == 1 else 'are'} planned for this job but not exported yet. "
            f"Finish and export {names} first, record it (python3 tools/job.py mark {open_[0]} made --file PATH), then cut the Shorts from it. "
            f"Not making {names}? python3 tools/job.py mark {open_[0]} skipped --reason \"...\" (or python3 tools/job.py make shorts). "
            f"A Short that stands on its own: set \"standalone\": true on it."]


# ------------------------------------------------------------------ named moments
STATUS_WORD = re.compile(r"\b(used|saved|dropped)\b", re.I)
CUT_WORD = re.compile(r"\b(S\d+|LF|HL|C\d+|ch(?:apter)?\s*\d+)\b", re.I)


def checklist_file(job, base):
    """Path to this job's named-moments checklist, or None if we have no folder to look in."""
    if base is None:
        return None
    rel = (job.get("checklist") or "job/checklist.md").strip() or "job/checklist.md"
    p = Path(rel) if Path(rel).is_absolute() else Path(base) / rel
    # init writes it next to job.json; accept that too
    if not p.exists() and (Path(base) / "job" / "checklist.md").exists():
        return Path(base) / "job" / "checklist.md"
    if not p.exists() and (Path(base) / "checklist.md").exists():
        return Path(base) / "checklist.md"
    return p


def parse_checklist(text):
    """Moment rows from a markdown table with a Status column, or from '- time ...' list items."""
    rows = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.strip()
        cells = [c.strip() for c in line.strip("|").split("|")] if line.startswith("|") else None
        is_header = bool(cells) and any(c.lower() == "status" or c.lower().startswith("status") for c in cells)
        is_rule = bool(line.startswith("|") and re.fullmatch(r"[\|\s:\-]+", line))
        if is_header and i + 1 < len(lines):
            headers = cells
            si = next(n for n, h in enumerate(headers) if h.lower() == "status" or h.lower().startswith("status"))
            i += 1
            if i < len(lines) and re.fullmatch(r"[\|\s:\-]+", lines[i].strip()):
                i += 1
            while i < len(lines):
                st = lines[i].strip()
                if not st:
                    i += 1
                    continue
                if not st.startswith("|"):
                    break
                if re.fullmatch(r"[\|\s:\-]+", st):
                    i += 1
                    continue
                cols = [c.strip() for c in st.strip("|").split("|")]
                if any(cols):
                    status = cols[si] if si < len(cols) else ""
                    label = " | ".join(c for c in cols if c)[:100]
                    rows.append({"label": label, "status": status, "row": " | ".join(cols)})
                i += 1
            continue
        m = re.match(r"^[-*]\s+(?:\[[^\]]\]\s+)?(\S.*)$", line)
        if m and not is_rule:
            body = m.group(1).strip()
            # A moment line has a timestamp (1:15:27, 75:27, or seconds) and/or a status word.
            if re.search(r"\d+:\d+", body) or re.search(r"\b\d{3,}\b", body) or STATUS_WORD.search(body):
                rows.append({"label": body[:100], "status": body, "row": body})
        i += 1
    return rows


def named_moments_check(job, base):
    """Return (errors, warnings, summary). summary is a one-line confirmation for the done card.

    Every moment on the checklist must be marked used (which cut), saved, or dropped with a reason,
    so a moment the human named cannot slip by unmarked. A missing or empty file is a warning, not
    a hard fail: older jobs have no checklist, and a stream with nothing named is allowed.
    """
    path = checklist_file(job, base)
    if path is None:
        return [], [], ""
    if not path.exists():
        rel = "job/checklist.md"
        w = (f"no {rel}. Write every moment your human named before you cut, marked used (which cut), "
             f"saved, or dropped with a reason. FIX: copy templates/checklist.md to {rel} "
             f"(job.py init creates it on a new job).")
        return [], [w], "no job/checklist.md yet"
    try:
        rows = parse_checklist(path.read_text())
    except Exception as e:  # noqa: BLE001
        return [f"job/checklist.md could not be read ({e}). FIX: keep it as ordinary Markdown."], [], "unreadable"
    if not rows:
        w = ("job/checklist.md has no moments listed. If your human named any, write them in before you cut "
             "and mark each used (which cut), saved, or dropped with a reason. If they named none, that's fine.")
        return [], [w], "no moments listed on job/checklist.md"
    E, W = [], []
    for r in rows:
        if not STATUS_WORD.search(r["status"] or ""):
            E.append(f"named moment has no status: {r['label']}. FIX: mark it used (name the cut, for example S1), "
                     f"saved (also add it to job/saved_moments.md), or dropped with a reason.")
            continue
        st = STATUS_WORD.search(r["status"]).group(1).lower()
        if st == "used" and not CUT_WORD.search(r["row"]):
            W.append(f"named moment is used but does not name the cut: {r['label']}. "
                     f"FIX: say which cut, for example used in S1, or used in LF chapter 2.")
        if st == "dropped":
            # reason should be more than the word 'dropped'
            rest = STATUS_WORD.sub("", r["row"], count=1).strip(" |:-")
            # after removing 'dropped', something should remain that looks like a reason
            # The time and description will remain; require a reason-like extra. Keep this light:
            # if the status cell is exactly 'dropped' and the last column (reason) is empty, warn.
            parts = [c.strip() for c in r["row"].split("|")]
            if len(parts) >= 5 and not parts[-1] and parts[-2].lower().strip() == "dropped":
                W.append(f"named moment is dropped with no reason: {r['label']}. FIX: add a one-line reason.")
    ok = len(rows) - sum(1 for r in rows if not STATUS_WORD.search(r["status"] or ""))
    summary = (f"every named moment on job/checklist.md has a status ({ok} of {len(rows)} marked used, saved or dropped)."
               if not E else f"{len(E)} named moment(s) on job/checklist.md still have no status.")
    return E, W, summary


# ------------------------------------------------------------------ readable view
def next_action(job, base=None):
    E, _ = check(job, "cut", base)
    if E:
        return "Finish the plan (spine, long-form chapters, Shorts, rulings) so `job.py check --stage cut` passes."
    for did, kind, d in deliverables(job):
        if d.get("status", "planned") not in STATES:
            return f"Make {did} ({kind}): python3 tools/make_cutlist.py --job job/job.json --only {did} --dry-run, then render it."
    E, _ = check(job, "done", base)
    if E:
        return "Close the open items `job.py check --stage done` lists."
    return "Everything is made, skipped with a reason, or waiting. Hand your human the files, the rulings and the touch-up list."


def render_md(job, base=None):
    L = [f"# Job sheet: {job.get('creator', {}).get('name') or 'creator'} / {job.get('vod', {}).get('title') or job.get('vod', {}).get('url') or 'stream'}",
         "", f"Written by tools/job.py from job.json (pack v{job.get('pack_version', '?')}). Edit job.json, not this file.",
         "", *( [f"**{job['_example']}**", ""] if job.get("_example") else [] ),
         f"**Mode:** {mode_label(job.get('mode'))}  |  **Makes:** {job.get('make') or 'both'}  |  **Stage:** {job.get('stage', 'setup')}  |  **Updated:** {now()}", ""]
    sp = job.get("spine") or {}
    L += ["## Story spine (the gate before cutting)", "", f"> {sp.get('sentence') or '(empty: name it before any cut)'}", ""]
    if sp.get("story"):
        L += [sp["story"], ""]
    L += [f"Decided by: {sp.get('decided_by') or '-'}", "", "## What this job delivers", "",
          "| ID | What | Status | File / reason / waiting on |", "|---|---|---|---|"]
    for did, kind, d in deliverables(job):
        st = d.get("status", "planned")
        detail = d.get("file") or d.get("reason") or d.get("on") or d.get("title_working") or ""
        L.append(f"| {did} | {kind} | {st} | {detail} |")
    lf = job.get("longform") or {}
    if lf.get("chapters"):
        L += ["", "## Long-form chapters (Shorts come from inside these)", ""]
        for c in lf["chapters"]:
            L.append(f"1. **{c.get('id')} {c.get('name', '')}** ({c.get('vod_in')} to {c.get('vod_out')}): {c.get('serves_spine', '')}")
    hl = job.get("highlights") or {}
    if hl.get("moments"):
        L += ["", "## Highlights video moments (HL)", ""]
        for m in hl["moments"]:
            L.append(f"1. **{m.get('id', '')}** ({m.get('vod_in')} to {m.get('vod_out')}): {m.get('why', '')}")
    if job.get("shorts"):
        L += ["", "## Shorts", ""]
        for s in job["shorts"]:
            def _h(v):
                try:
                    return hms(tsec(v))
                except ValueError:
                    return str(v)
            beats = ", ".join(f"{_h(b.get('vod_in'))}-{_h(b.get('vod_out'))}" for b in s.get("beats") or [])
            L.append(f"1. **{s.get('id')}** {s.get('title_working', '')} [{s.get('type', 'single')}, from {s.get('from_chapter', '-')}] beats {beats or '-'}: {s.get('serves_spine', '')}")
    ou = job.get("outro") or {}
    L += ["", "## Outro", "", f"{ou.get('decision') or 'not decided'}" + (f": {ou.get('file')} ({ou.get('dur')} s)" if ou.get('decision') == 'on' else "") + (f". Why: {ou.get('why')}" if ou.get('why') else ""), "",
          "## Checkpoints", ""]
    for c in CHECKPOINTS:
        cp = (job.get("checkpoints") or {}).get(c) or {}
        L.append(f"1. {c}: {cp.get('status', 'todo')}" + (f" ({cp.get('note')})" if cp.get("note") else ""))
    L += ["", "## Rulings (decided without asking; each can be undone)", ""]
    for r in job.get("rulings") or []:
        L.append(f"1. Ruling: {r.get('what')} | why: {r.get('why')} | cost if wrong: {r.get('cost_if_wrong')}" + (f" | undo: {r['undo']}" if r.get("undo") else ""))
    if not job.get("rulings"):
        L.append("(none yet)")
    L += ["", "## Next", "", next_action(job, base), "", "## Log (newest last)", ""]
    for e in (job.get("log") or [])[-15:]:
        L.append(f"1. {e.get('at')}: {e.get('event')}")
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------ commands
def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="The job sheet: finish line, spine, rulings, your place.")
    ap.add_argument("--job", help="path to job.json (default: find job/job.json from here)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init"); p.add_argument("--mode", choices=["quick", "custom", "walkdown"], required=True,
                    help="quick, or walkdown (the walk-down path). --mode custom is kept as an alias of walkdown.")
    p.add_argument("--creator", default=""); p.add_argument("--vod", default=""); p.add_argument("--title", default="")
    p.add_argument("--dir", default="job")
    sub.add_parser("status")
    p = sub.add_parser("spine"); p.add_argument("sentence"); p.add_argument("--story", default="")
    p.add_argument("--by", choices=["agent", "human"], default="agent"); p.add_argument("--why", default=""); p.add_argument("--cost", default="")
    p = sub.add_parser("ruling"); p.add_argument("--what", required=True); p.add_argument("--why", required=True)
    p.add_argument("--cost", required=True); p.add_argument("--undo", default="")
    p.add_argument("--checkpoint", choices=CHECKPOINTS, help="this ruling decides that checkpoint (marks it 'ruled')")
    p = sub.add_parser("checkpoint"); p.add_argument("name", choices=CHECKPOINTS); p.add_argument("status", choices=["approved", "ruled", "todo"])
    p.add_argument("--note", default="")
    p = sub.add_parser("outro"); p.add_argument("decision", choices=["on", "off"]); p.add_argument("--source", default="", help="existing | final_frame | custom (brand_kit is kept as a name for final_frame)")
    p.add_argument("--file", default=""); p.add_argument("--dur", type=float); p.add_argument("--why", required=True)
    p.add_argument("--by", choices=["agent", "human"], help="agent = your ruling (Quick default); human = they answered (Walk-down default)")
    p = sub.add_parser("mark"); p.add_argument("id"); p.add_argument("status", choices=list(STATES) + ["planned"])
    p.add_argument("--file", default=""); p.add_argument("--reason", default=""); p.add_argument("--on", default="")
    p.add_argument("--override", default="", help="mark a Short or long-form made although its render report is not a "
                   "PASS. Give the reason in plain words; it is logged as a ruling and shown on the done card.")
    p = sub.add_parser("make"); p.add_argument("choice", choices=list(MAKE_CHOICES))
    p.add_argument("--why", default="", help="for example: \"default: no answer, both\" (Quick) or what the human said (Walk-down)")
    p = sub.add_parser("log"); p.add_argument("event")
    p = sub.add_parser("stage"); p.add_argument("name", choices=["setup", "story", "plan", "cut", "render", "package", "done"])
    p = sub.add_parser("check"); p.add_argument("--stage", choices=["cut", "render", "done"], default="cut")
    argv = list(sys.argv[1:] if argv is None else argv)
    # --job is a top-level flag, but agents often type it after the command (job.py make both --job X).
    # Move it to the front so both orders work.
    if "--job" in argv[1:] and argv[0] != "--job":
        k = argv.index("--job")
        if k + 1 < len(argv):
            argv = ["--job", argv[k + 1]] + argv[:k] + argv[k + 2:]
    args = ap.parse_args(argv)

    if args.cmd == "init":
        d = Path(args.dir); path = d / "job.json"
        if path.exists():
            sys.exit(f"{path} already exists. Nothing changed. Read it back with: python3 tools/job.py status")
        job = json.loads(TEMPLATE.read_text())
        job.pop("_help", None)
        job["mode"] = args.mode
        job["pack_version"] = PACK_VERSION
        job["created"] = now()
        job["creator"]["name"] = args.creator
        job["vod"]["url"] = args.vod; job["vod"]["title"] = args.title
        job["log"] = [{"at": now(), "event": f"job sheet created, mode {args.mode}"}]
        d.mkdir(parents=True, exist_ok=True)
        job.setdefault("checklist", "job/checklist.md")
        job.setdefault("saved_moments", "job/saved_moments.md")
        save(path, job)
        written = []
        for name, src in (("checklist.md", PACK / "templates" / "checklist.md"),
                          ("saved_moments.md", PACK / "templates" / "saved_moments.md")):
            dest = d / name
            if not dest.exists() and src.exists():
                dest.write_text(src.read_text())
                written.append(str(dest))
        print(f"created {path} and {d / 'JOB.md'} (mode {args.mode}).")
        if written:
            print("Also wrote " + " and ".join(written) + ".")
        print("Next: scan the stream (tools/scan_stream.py), then name the spine (job.py spine ...) before any cut.")
        print("When your human names moments, write every one into the checklist before you cut.")
        print("Copy the saved 'what to make' choice from VOICE.md (item 13): python3 tools/job.py make both|shorts|longforms "
              "--why \"...\". No answer on Quick means both.")
        return
    path = find_job(args.job)
    if not path:
        sys.exit("No job sheet found (looked for job/job.json here and in parent folders). "
                 "FIX: python3 tools/job.py init --mode quick (or walkdown; custom still works).")
    job = load(path)
    job.setdefault("log", []); job.setdefault("rulings", []); job.setdefault("checkpoints", {})
    base = path.parent.parent if path.parent.name == "job" else path.parent

    def log(ev):
        job["log"].append({"at": now(), "event": ev})

    if args.cmd == "status":
        save(path, job)
        print(render_md(job, base))
        return
    if args.cmd == "check":
        E, W = check(job, args.stage, base)
        for w in W:
            print("WARN:", w)
        for e in E:
            print("ERROR:", e)
        print(("PASS" if not E else "FAIL") + f": job sheet, stage '{args.stage}' ({len(E)} error(s), {len(W)} warning(s))")
        sys.exit(0 if not E else 1)
    if args.cmd == "spine":
        old = (job.get("spine") or {}).get("sentence")
        job["spine"] = {"sentence": args.sentence, "story": args.story or (job.get("spine") or {}).get("story", ""),
                        "decided_by": args.by, "at": now()}
        if args.by == "agent":
            if not args.why:
                sys.exit("A spine you chose yourself is a ruling: add --why (what in the stream points to it) "
                         "and --cost (what it costs if wrong).")
            job["rulings"].append({"at": now(), "what": f"spine: {args.sentence}", "why": args.why,
                                   "cost_if_wrong": args.cost or "the long-form tells the wrong story; re-plan chapters",
                                   "undo": "job.py spine \"...\" --by human"})
            job["checkpoints"]["spine"] = {"status": "ruled", "note": "agent ruling"}
        else:
            job["checkpoints"]["spine"] = {"status": "approved", "note": "named or approved by the human"}
        log(f"spine set by {args.by}" + (f" (was: {old})" if old else ""))
        job["stage"] = "plan"
    elif args.cmd == "ruling":
        what = args.what
        if args.checkpoint and not what.lower().startswith(args.checkpoint):
            what = f"{args.checkpoint}: {what}"
        job["rulings"].append({"at": now(), "what": what, "why": args.why, "cost_if_wrong": args.cost, "undo": args.undo})
        log(f"ruling: {what}")
        if args.checkpoint:
            job["checkpoints"][args.checkpoint] = {"status": "ruled", "note": "agent ruling", "at": now()}
    elif args.cmd == "checkpoint":
        old = (job["checkpoints"].get(args.name) or {}).get("status", "todo")
        job["checkpoints"][args.name] = {"status": args.status, "note": args.note, "at": now()}
        log(f"checkpoint {args.name}: {old} -> {args.status}" + (f" ({args.note})" if args.note else ""))
    elif args.cmd == "outro":
        if args.decision == "on" and not args.file:
            sys.exit("outro on needs --file (their own end card/clip, or brand/endscreen_9x16.png). "
                     "A still card defaults to 1.5 s; an existing video uses its real length unless you pass --dur.")
        src = args.source or ("none" if args.decision == "off" else "")
        if src == "brand_kit":
            src = "final_frame"
        dur = args.dur
        if args.decision == "on" and dur is None:
            dur = 1.5
            if args.file:
                fp = Path(args.file)
                if not fp.is_absolute():
                    # job path may not be loaded into args; try cwd
                    if not fp.exists() and (Path("brand") / Path(args.file).name).exists():
                        fp = Path("brand") / Path(args.file).name
                if fp.exists() and fp.suffix.lower() in {".mp4", ".mov", ".webm", ".mkv", ".m4v"}:
                    try:
                        sys.path.insert(0, str(TOOLS))
                        from media import media_duration
                        dur = round(media_duration(str(fp)), 3)
                        print(f"note: outro file is {dur}s; stored that length (override with --dur).", file=sys.stderr)
                    except Exception:
                        pass
        job["outro"] = {"decision": args.decision, "source": src,
                        "file": args.file, "dur": dur, "why": args.why, "at": now()}
        by = args.by or ("agent" if job.get("mode") == "quick" else "human")
        if by == "agent":
            job["rulings"].append({"at": now(), "what": f"outro: {args.decision}" + (f" ({args.file}, {dur} s)" if args.decision == "on" else ""),
                                   "why": args.why, "cost_if_wrong": "Shorts end differently from the creator's other Shorts; re-render without/with the outro (about 1 minute each)",
                                   "undo": "job.py outro on|off ... --by human, then re-render"})
            job["checkpoints"]["outro"] = {"status": "ruled", "note": "agent ruling", "at": now()}
        else:
            job["checkpoints"]["outro"] = {"status": "approved", "note": "the human set the outro in setup", "at": now()}
        log(f"outro {args.decision} ({by}): {args.why}")
    elif args.cmd == "mark":
        target = None
        for did, kind, d in deliverables(job):
            if did.lower() == args.id.lower():
                target = d
        if target is None:
            sys.exit(f"no deliverable {args.id!r}. IDs: " + ", ".join(did for did, _, _ in deliverables(job)))
        if args.status == "made" and not args.file:
            sys.exit("made needs --file PATH (the finished file).")
        if args.status == "skipped" and blank(args.reason):
            sys.exit("skipped needs --reason \"...\" in plain words. 'Two Shorts is enough' is not a reason by itself.")
        if args.status == "waiting" and blank(args.on):
            sys.exit("waiting needs --on \"what your human needs to do or decide\".")
        tkind = next(k for did, k, d in deliverables(job) if d is target)
        if args.status == "made" and tkind in ("short", "long-form"):
            # v2.12: made means made AND passed. A WARN or FAIL render is not done unless you override on purpose.
            fpm = Path(args.file) if Path(args.file).is_absolute() else base / args.file
            if not fpm.exists():
                sys.exit(f"{args.file} doesn't exist (looked in {base}). Don't mark a file made you can't open.")
            rs, rep = render_report(fpm)
            if rs != "pass":
                probs = report_problems(rep)
                if blank(args.override):
                    sys.exit(f"Not marked. The render report for {args.file} is {rs}, not a PASS"
                             + ("".join(f"\n  - {x}" for x in probs) if probs else "") +
                             f"\nFIX: fix the cut and render again; or mark {args.id} waiting --on \"...\"; or, only if you "
                             f"and your human accept it as it is, mark {args.id} made --file {args.file} --override \"why\".")
                target["override"] = {"at": now(), "file": args.file, "report": rs, "why": args.override,
                                      "problems": probs}
                job["rulings"].append({"at": now(), "what": f"{args.id}: marked made although its render report is {rs}",
                                       "why": args.override, "cost_if_wrong": "a file that failed its checks reaches your human",
                                       "undo": f"python3 tools/job.py mark {args.id} waiting --on \"a clean render\""})
                log(f"{args.id}: OVERRIDE, made with a {rs} render report ({args.override})")
                print(f"WARNING: {args.id} marked made with an override. The done card will say so.", file=sys.stderr)
            elif target.get("override"):
                target["override_cleared"] = target.pop("override")
        old = target.get("status", "planned")
        target["status"] = args.status
        for k in ("file", "reason", "on"):
            if getattr(args, k):
                target[k] = getattr(args, k)
        log(f"{args.id}: {old} -> {args.status}" + "".join(f" {k}={getattr(args, k)!r}" for k in ("file", "reason", "on") if getattr(args, k)))
    elif args.cmd == "make":
        old_make = job.get("make") or "both"
        slots = [("LF", job.get("longform") or {}), ("HL", job.setdefault("highlights", json.loads(json.dumps(HL_DEFAULT))))]
        shorts_l = [(sh.get("id", "?"), sh) for sh in job.get("shorts") or []]
        reopened, skipped = [], []
        # Changing the choice reopens only the slots that were skipped for the setup reason.
        # A skip for any other reason ("this stream has no story") is never undone.
        for did, d in slots + shorts_l:
            if d.get("status") == "skipped" and (d.get("reason") or "") == SETUP_REASON:
                d["status"] = "planned"
                d.pop("reason", None)
                reopened.append(did)
        if args.choice == "shorts":
            targets = slots
        elif args.choice == "longforms":
            targets = shorts_l
        else:
            targets = []
        for did, d in targets:
            if d.get("status", "planned") == "planned":   # made, waiting and already-skipped items are left alone
                d["status"] = "skipped"
                d["reason"] = SETUP_REASON
                skipped.append(did)
        job["make"] = args.choice
        job["make_why"] = args.why
        log(f"make {old_make} -> {args.choice}" + (f" ({args.why})" if args.why else "")
            + (f"; reopened {', '.join(reopened)}" if reopened else "")
            + (f"; skipped {', '.join(skipped)} ('{SETUP_REASON}')" if skipped else ""))
    elif args.cmd == "log":
        log(args.event)
    elif args.cmd == "stage":
        log(f"stage {job.get('stage')} -> {args.name}")
        job["stage"] = args.name
    save(path, job)
    print(f"saved {path} (JOB.md updated). Next: {next_action(job, base)}")


if __name__ == "__main__":
    main()
