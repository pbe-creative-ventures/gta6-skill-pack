#!/usr/bin/env python3
"""The done card (v2.10; v2.12: a made Short or long-form needs a PASS render report, or a logged override): read the job sheet and check every deliverable against files on disk.

Each item must end as made (the file exists, and a Short or long-form has a PASS report),
skipped with a written reason, or waiting on a named person. If anything is still
'planned' or a claimed file is missing, the card fails. That is the point: a finished
render is not the same as a finished job.

  python3 tools/done_card.py [--job job/job.json] [--out job/DONE.md]

Prints the card and writes it (default job/DONE.md, next to the job sheet).
Exit 0 on PASS, 1 on FAIL.

After a PASS, you tick the self-check boxes on the card, and then a second agent that did not make the clips should review them
(skills/fresh-eyes/SKILL.md) before your human sees them.
"""
import json, sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import job as joblib


def card_text(job, errors, warnings, base):
    creator = (job.get("creator") or {}).get("name") or "creator"
    title = (job.get("vod") or {}).get("title") or (job.get("vod") or {}).get("url") or "stream"
    L = [f"# Done card: {creator} / {title}", "",
         "Written by tools/done_card.py from the job sheet. Every deliverable is made, skipped with a reason, or waiting on someone. A missing file or a blank reason fails this card. Two long-form slots are listed side by side: LF (the story video) and HL (the highlights video). Both are optional, but each one must be made, skipped with a written reason, or waiting.",
         "", f"**Mode:** {job.get('mode') or 'NOT SET'}  |  **Checked:** {joblib.now()}", ""]
    if job.get("_example"):
        L += [f"**{job['_example']}**", ""]
    L += ["## Deliverables", "",
          "| ID | What | Status | File / reason / waiting on | Check |",
          "|---|---|---|---|---|"]
    for did, kind, d in joblib.deliverables(job):
        st = d.get("status", "planned")
        if st == "made":
            detail = d.get("file") or "(no file)"
        elif st == "skipped":
            detail = d.get("reason") or "(no reason)"
        elif st == "waiting":
            detail = "waiting on: " + (d.get("on") or "(nobody named)")
        else:
            detail = st
        related = [e for e in errors if e.lower().startswith(did.lower()) or f"{did} " in e or e.startswith(f"{did}:") or e.startswith(f"{did} (")]
        no_reason = st == "skipped" and joblib.blank(d.get("reason"))
        check = "FAIL" if (related or no_reason) else ("ok" if st in joblib.STATES else "FAIL")
        ov = d.get("override") or {}
        if st == "made" and ov.get("file") == d.get("file"):      # v2.12: an override is never shown as a plain ok
            note = f"OVERRIDE (report {ov.get('report')}): {ov.get('why')}"
            check = note if check == "ok" else f"{check}; {note}"
        L.append(f"| {did} | {kind} | {st} | {detail} | {check} |")
    L += ["", "## Rulings (your human can undo any of these)", ""]
    rul = job.get("rulings") or []
    if not rul:
        L.append("(none)")
    else:
        for i, r in enumerate(rul, 1):
            L.append(f"{i}. {r.get('what','')} | why: {r.get('why','')} | cost if wrong: {r.get('cost_if_wrong','')}")
    L += ["", "## Still needs a human touch", ""]
    touch = job.get("touch_up_list") or {}
    if touch.get("file"):
        L.append(f"Touch-up list: {touch.get('file')} ({touch.get('status')})")
    else:
        L.append("Write a short list of anything you could not check yourself (listening on a phone, words fixed by hand, a crop that needs their eye) and mark it on the job sheet.")
    L += ["", "## Self-check (you do this before your human sees anything)", "",
          "Your human gives direction and points to moments. They should not have to ask you to check. Tick each box for the long-form(s) and every Short listed on this card.",
          "",
          "- [ ] I watched the finished export at phone size, start to finish.",
          "- [ ] I found where the punchline lands, and it lands clearly, not cut off or buried.",
          "- [ ] I checked what actually happens in the game against the footage. My title, captions and notes claim only what the footage shows.",
          "- [ ] I played the payoff caption with the sound on. The words match what is said and appear on time.",
          "- [ ] On each Short, the hook lands within about 3 seconds, and the setup reaches the payoff in about 2 to 5 seconds (I trimmed the setup if it ran longer).",
          ""]
    _, _, nm = joblib.named_moments_check(job, base)
    L += ["", "## Named moments", "",
          "**Named moments:** " + (nm or "write every moment your human named into job/checklist.md before you cut, and mark each used (which cut), saved, or dropped with a reason."),
          ""]
    L += ["", "## Posting card (nothing posts without your human's yes)", "",
          "1. Needs a yes before anything goes up: each final file, title, description, cover, pinned comment, Instagram caption and Related video target.",
          "2. Waits until after publish: a Short's Related video can only be set on its edit page once it is published, and only to a video already live. Post the long-form first, or come back and set it when the long-form goes up.",
          "3. Instagram captions can't hold clickable links. Say \"link in bio\" and keep the bio pointing at the YouTube channel; the bio is edited only in the Instagram mobile app.",
          "4. When a long-form from this VOD goes live later, go back and add Related video and the \"Full video:\" line to the Shorts already posted from it (Shorts skill, section 16).",
          ""]
    L += ["", "## Fresh eyes", "",
          "Before your human sees the files, a second agent that did **not** make the clips should review them. Follow `skills/fresh-eyes/SKILL.md`. This card is not that review; it only checks that every output is accounted for.",
          ""]
    if warnings:
        L += ["## Warnings", ""] + [f"1. {w}" for w in warnings] + [""]
    if errors:
        L += ["## Failed checks", ""] + [f"{i}. {e}" for i, e in enumerate(errors, 1)] + ["",
              f"**FAIL:** {len(errors)} item(s) are unaccounted for. Fix them, then run this again."]
    else:
        waiting = [d for did, kind, d in joblib.deliverables(job) if d.get("status") == "waiting"]
        made = [(did, d) for did, kind, d in joblib.deliverables(job) if d.get("status") == "made" and d.get("file")]
        if made:
            L += ["## Approved / made files", ""]
            for did, d in made:
                L.append(f"1. {did}: {d.get('file')}")
            L.append("")
        if waiting:
            L.append("**ACCOUNTED FOR:** every deliverable is made, skipped with a reason, or waiting on someone. "
                     "This is not a pass to post. Finish the waiting items first.")
            L.append("Waiting: " + "; ".join(
                f"{did} on {d.get('on')}" for did, kind, d in joblib.deliverables(job) if d.get("status") == "waiting"
            ))
            L.append("Next: close the waiting items (or keep waiting), tick the self-check boxes, then the fresh-eyes review, then hand your human the files.")
        else:
            L.append("**PASS:** every deliverable is made or skipped with a reason, and nothing is still waiting.")
            L.append("Next: tick the self-check boxes, then the fresh-eyes review, then hand your human the files, the rulings, this card and the touch-up list.")
    return "\n".join(L) + "\n"


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Done card: check every deliverable against files on disk.")
    ap.add_argument("--job", help="path to job.json (default: find job/job.json from here)")
    ap.add_argument("--out", help="where to write the card (default: job/DONE.md next to the sheet)")
    args = ap.parse_args(argv)
    path = joblib.find_job(args.job)
    if not path:
        sys.exit("No job sheet found (looked for job/job.json here and in parent folders). "
                 "FIX: python3 tools/job.py init --mode quick (or walkdown; custom still works).")
    job = joblib.load(path)
    base = path.parent.parent if path.parent.name == "job" else path.parent
    errors, warnings = joblib.check(job, "done", base)
    text = card_text(job, errors, warnings, base)
    out = Path(args.out) if args.out else path.parent / "DONE.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)
    sys.stdout.write(text)
    print(f"(wrote {out})", file=sys.stderr)
    sys.exit(0 if not errors else 1)


if __name__ == "__main__":
    main()
