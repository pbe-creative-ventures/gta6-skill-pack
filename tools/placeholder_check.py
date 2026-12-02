#!/usr/bin/env python3
"""Flag leftover placeholder names in a creator's output (v2.10.1).

Inside this pack, "Slim" / "Slimspen" appear only as a filled-in example stand-in
for the agent's own human. They must never be the final name on another creator's
covers, captions, titles, descriptions, end cards, or job sheet.

  python3 tools/placeholder_check.py [--job job/job.json] [--root .]

Exit 0 if clean, 1 if the placeholder name shows up in a job that is not a
Slimspen example (or a job whose creator really is Slim / Slimspen).
Prints each hit and how to fix it. Pack examples themselves are skipped when
job._example is set, or when you pass --allow-slim (only for a real Slimspen job).

This is also called from job.py check --stage render|done and from done_card.py.
"""
import json, re, sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import job as joblib  # noqa: E402

PLACEHOLDER_RE = re.compile(r"\bslim(?:spen)?\b", re.I)
SLIM_CREATOR_RE = re.compile(r"^\s*(slim|slimspen)\s*$", re.I)


def is_slim_job(job):
    if job.get("_example"):
        return True
    creator = ((job.get("creator") or {}).get("name") or "")
    return bool(SLIM_CREATOR_RE.match(creator))


def scan_text(label, text, hits):
    if not text:
        return
    for i, line in enumerate(str(text).splitlines(), 1):
        if PLACEHOLDER_RE.search(line):
            hits.append(f"{label}:{i}: {line.strip()[:160]}")


def scan_json(label, obj, hits, skip_keys=()):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in skip_keys:
                continue
            scan_json(f"{label}.{k}", v, hits, skip_keys)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            scan_json(f"{label}[{i}]", v, hits, skip_keys)
    elif isinstance(obj, str) and PLACEHOLDER_RE.search(obj):
        hits.append(f"{label}: {obj.strip()[:160]}")


def check_job(job, base, allow_slim=False):
    """Return a list of hit strings. Empty means clean (or this is a Slim job)."""
    if allow_slim or is_slim_job(job):
        return []
    hits = []
    # Don't flag the pack's own explanation if someone pasted it; do flag names in fields.
    scan_json("job", job, hits, skip_keys=("_example",))
    base = Path(base)
    for rel in ("job/JOB.md", "JOB.md", "job/DONE.md", "job/PACKAGING.md", "PACKAGING.md",
                "VOICE.md", "TASTE.md", "job/TASTE.md"):
        fp = base / rel
        if fp.exists():
            scan_text(rel, fp.read_text(errors="ignore"), hits)
    # cut lists and render reports (hooks, captions, titles)
    for fp in list(base.glob("cutlists/*.json")) + list(base.glob("final/*.report.json")) + list(base.glob("**/*cover*.json")):
        try:
            scan_json(str(fp.relative_to(base)), json.loads(fp.read_text()), hits)
        except Exception:
            scan_text(str(fp.relative_to(base)), fp.read_text(errors="ignore"), hits)
    return hits


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--job")
    ap.add_argument("--root")
    ap.add_argument("--allow-slim", action="store_true",
                    help="this really is a Slimspen job; don't flag the name")
    args = ap.parse_args(argv)
    path = joblib.find_job(args.job)
    if not path:
        sys.exit("No job sheet found. FIX: python3 tools/job.py init --mode quick (or walkdown).")
    job = joblib.load(path)
    base = Path(args.root) if args.root else (path.parent.parent if path.parent.name == "job" else path.parent)
    hits = check_job(job, base, allow_slim=args.allow_slim)
    if not hits:
        print("PASS: no leftover 'Slim' / 'Slimspen' placeholder in this job's copy.")
        sys.exit(0)
    print("ERROR: 'Slim' is only a placeholder for your human and must not appear in another creator's "
          "covers, captions, titles, descriptions, end cards, or job sheet.")
    for h in hits:
        print("  " + h)
    print("FIX: replace it with the actual name they use, or how they want the people on screen credited. "
          "If this really is a Slimspen job, pass --allow-slim.")
    sys.exit(1)


if __name__ == "__main__":
    main()
