#!/usr/bin/env python3
"""Per-channel caption word fixes (v2.10). Fix a word once; every Short and long-form uses it.

Why: auto transcripts get the same names, slang and game terms wrong on every stream
("radio dmn", "hammer head", a crew name). Fixing them by hand on each cut list is busywork
and easy to forget. The channel's fixes live in the brand kit, so they travel with the creator.

  python3 tools/wordfix.py add --brand brand WRONG RIGHT [--note "why"]   add or change a fix
  python3 tools/wordfix.py list --brand brand                              show the fixes
  python3 tools/wordfix.py apply --brand brand words.json --out words_fixed.json
                                                                           fix a transcript file (optional:
                                                                           the renderers apply fixes on their own)

File: brand/word_fixes.json  {"fixes": {"wrong": "right", ...}, "history": [...]}
  1. Matching ignores case and the punctuation around a word ("Hammerhead," matches "hammerhead").
     The punctuation of the original word is kept ("dmn," -> "DMN,").
  2. A plain {"wrong": "right"} dict also works.
  3. render_short.py and render_longform.py load brand/word_fixes.json automatically.
     A cut list's own "word_fixes" win over the channel file for that one video.
  4. The renders list every fix they applied in the report ("word_fixes_applied").
  5. Nothing is deleted: "add" over an existing key records the old value in "history".
Single words only. A fix that splits or joins words ("hammer head" -> "hammerhead") is not supported
yet; fix those in the cut list's words file by hand.
"""
import json, re, sys, time
from pathlib import Path

_EDGE = re.compile(r"^([^\w']*)(.*?)([^\w']*)$", re.UNICODE)


def key(token):
    """Lowercase, without the punctuation around the word."""
    m = _EDGE.match(token or "")
    return (m.group(2) if m else token or "").lower()


def load(brand_dir=None, extra=None):
    """Return {normalised wrong: right}. Channel file first, then the cut list's own fixes (they win)."""
    fixes = {}
    if brand_dir:
        p = Path(brand_dir) / "word_fixes.json"
        if p.exists():
            try:
                js = json.loads(p.read_text())
            except json.JSONDecodeError as e:
                raise SystemExit(f"ERROR: {p} is not valid JSON ({e}). FIX: repair it, or check it with "
                                 f"python3 tools/wordfix.py list --brand {brand_dir}")
            src = js.get("fixes", js) if isinstance(js, dict) else {}
            for k, v in src.items():
                if isinstance(v, str):
                    fixes[key(k)] = v
    for k, v in (extra or {}).items():
        fixes[key(k)] = v
    return fixes


def apply(token, fixes):
    """Return (new_token, applied?). Keeps the punctuation around the original word."""
    if not fixes:
        return token, False
    m = _EDGE.match(token or "")
    if not m:
        return token, False
    k = m.group(2).lower()
    if k in fixes:
        return m.group(1) + fixes[k] + m.group(3), True
    return token, False


def _read(path):
    if path.exists():
        js = json.loads(path.read_text())
        if "fixes" not in js:
            js = {"fixes": js, "history": []}
        js.setdefault("history", [])
        return js
    return {"fixes": {}, "history": []}


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Per-channel caption word fixes (brand/word_fixes.json).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add"); a.add_argument("--brand", default="brand"); a.add_argument("wrong"); a.add_argument("right")
    a.add_argument("--note", default="")
    l = sub.add_parser("list"); l.add_argument("--brand", default="brand")
    p = sub.add_parser("apply"); p.add_argument("--brand", default="brand"); p.add_argument("words"); p.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    path = Path(args.brand) / "word_fixes.json"
    if args.cmd == "add":
        js = _read(path)
        old = js["fixes"].get(args.wrong)
        js["fixes"][args.wrong] = args.right
        js["history"].append({"at": time.strftime("%Y-%m-%d %H:%M"), "wrong": args.wrong, "right": args.right,
                              "was": old, "note": args.note})
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(js, indent=1, ensure_ascii=False))
        print(f"saved: {args.wrong!r} -> {args.right!r} in {path}" + (f" (was {old!r})" if old else ""))
    elif args.cmd == "list":
        js = _read(path)
        if not js["fixes"]:
            print(f"no fixes yet in {path}")
        for k, v in js["fixes"].items():
            print(f"{k!r} -> {v!r}")
    elif args.cmd == "apply":
        fixes = load(args.brand)
        words = json.loads(Path(args.words).read_text())
        n = 0
        for w in words:
            t = w.get("w") or w.get("word") or ""
            new, hit = apply(t, fixes)
            if hit:
                w["w"] = new; n += 1
        Path(args.out).write_text(json.dumps(words, ensure_ascii=False))
        print(f"applied {n} fix(es) -> {args.out}")


if __name__ == "__main__":
    main()
