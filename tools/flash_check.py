#!/usr/bin/env python3
"""Flag camera-flash and strobe jumps in a rendered file.

  python3 tools/flash_check.py FILE

Measures mean luma per frame on a small grayscale decode and sorts every large jump into one of two kinds:

  bright flash  the picture jumps BRIGHTER and falls back within about a second (a camera flash,
                an explosion flash). This is a WARNING: cut around it for brain-injury-safe channels.
                Three or more flashes or dips in any one second is a FAIL (strobe). Same rules as v2.11.
  dark dip      the picture drops DARKER for a moment and comes back: a respawn, a WASTED screen, a
                camera cut or fade through black. Games do this all the time. It is reported as INFO
                ("dips") and never makes a render WARN or FAIL on its own. The jump back up after a
                dip is part of the dip, not a flash. (v2.12; v2.11 counted dips as flashes.)

Hard cuts to a brighter card or end screen (no fall back) are ignored, as before.

Exit 0 if clean (dips alone are clean), 2 if warning only, 1 if fail.
"""
import argparse, json, sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from media import gray_frames, probe  # noqa: E402

JUMP = 50          # mean luma 0-255; a selfie flash (~93 to ~163) is well above this
STROBE_N = 3
STROBE_S = 1.0
EARLY_S = 3.0      # the opening: a big BRIGHT jump here can look choppy on a phone
EARLY_JUMP = 40


def classify(means, rate, jump=JUMP):
    """Split large frame-to-frame luma jumps into bright flashes and dark dips (lists of dicts)."""
    recover_n = max(2, int(round(1.0 * rate)))
    flashes, dips = [], []
    for i in range(1, len(means)):
        d = float(means[i] - means[i - 1])
        if abs(d) < jump:
            continue
        pre, now = float(means[i - 1]), float(means[i])
        window = means[i:i + recover_n]
        halfway = pre + 0.5 * (now - pre)
        ev = {"t": round(i / rate, 3), "delta": round(d, 1), "from": round(pre, 1), "to": round(now, 1)}
        if d < 0:
            # a dip: darker, then back up at least halfway within about a second
            if len(window) and float(window.max()) >= halfway:
                dips.append(ev)
            continue
        # a rise. If it only climbs back to where the picture was before a dip that started within the
        # last second, it is the end of that dip (a respawn coming back), not a flash.
        back = [dp for dp in dips if 0 < ev["t"] - dp["t"] <= 1.0 + 1e-9]
        if back and now <= back[-1]["from"] + 0.5 * jump:
            back[-1].setdefault("back_at", ev["t"])
            continue
        if len(window) and float(window.min()) <= halfway:
            flashes.append(ev)
    return flashes, dips


def measure(path, jump=JUMP, fps=None):
    pr = probe(path)
    rate = pr["v"]["fps"] if pr.get("v") and pr["v"].get("fps") else 30.0
    rate = min(float(fps or rate), 30.0)
    frames = gray_frames(path, size=64, fps=rate)
    if len(frames) < 2:
        return {"pass": True, "warn": False, "fail": False, "jumps": [], "dips": [], "n_frames": int(len(frames)), "fps": rate}
    means = frames.reshape(len(frames), -1).mean(axis=1)
    return judge(means, rate, jump)


def judge(means, rate, jump=JUMP):
    """The verdict for a list of per-frame mean luma values (split out so it can be tested without video)."""
    flashes, dips = classify(means, rate, jump)
    # strobe: 3+ big transient changes in one second, flashes and dips together. Still strict.
    events = sorted([e["t"] for e in flashes] + [e["t"] for e in dips])
    fail = any(sum(1 for b in events[k:] if b - a <= STROBE_S) >= STROBE_N for k, a in enumerate(events))
    warn = bool(flashes) and not fail
    early = [e for e in flashes if e["t"] <= EARLY_S]
    flash_ts = {e["t"] for e in flashes}
    dip_ts = {e["t"] for e in dips}
    for i in range(1, len(means)):     # any other big step in the opening (as v2.11), except a dark dip
        t = round(i / rate, 3)
        if t > EARLY_S:
            break
        d = float(means[i] - means[i - 1])
        part_of_dip = t in dip_ts or any(dp.get("back_at") == t for dp in dips)
        if abs(d) >= EARLY_JUMP and t not in flash_ts and not part_of_dip:
            early.append({"t": t, "delta": round(d, 1), "from": round(float(means[i - 1]), 1), "to": round(float(means[i]), 1)})
    early_dips = [e for e in dips if e["t"] <= EARLY_S]
    return {
        "pass": not fail and not flashes,
        "warn": warn,
        "fail": fail,
        "jump_threshold": jump,
        "jumps": flashes,              # bright flashes only (these WARN)
        "early_jumps": sorted(early, key=lambda e: e["t"]),
        "dips": dips,                  # brief dark dips: info only
        "early_dips": early_dips,
        "n_flashes": len(flashes),
        "n_dips": len(dips),
        "n_frames": int(len(means)),
        "fps": rate,
    }


def report_allows_pass(rep):
    """True only when there is no fail and no warn. A WARN is not done. Dark dips don't count."""
    if not rep:
        return False
    return (not rep.get("fail")) and (not rep.get("warn")) and bool(rep.get("pass", True))


def overall_status(core_without_flash, flash_rep, sync_skipped=False):
    """Decide the render's console status and report['pass'].

    core_without_flash: first-frame, sync streams, loudness, and (if run) content-sync all ok,
    not including flash. A flash WARN or FAIL, or a skipped content-sync, is never a PASS.
    Returns (ok, status_string) where ok is report['pass'].
    """
    flash_ok = report_allows_pass(flash_rep)
    if core_without_flash and flash_ok and not sync_skipped:
        return True, "PASS"
    if core_without_flash and not flash_rep.get("fail") and (sync_skipped or flash_rep.get("warn")):
        return False, "CHECK WARNED"
    return False, "CHECK FAILED"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--jump", type=float, default=JUMP)
    a = ap.parse_args()
    rep = measure(a.file, jump=a.jump)
    print(json.dumps(rep, indent=2))
    for dp in rep.get("dips", []):
        print(f"INFO: dark dip at {dp['t']} s (luma {dp['from']} -> {dp['to']}), e.g. a respawn, WASTED or a camera cut. Not a flash.", file=sys.stderr)
    if rep["fail"]:
        print(f"FAIL: strobe (3+ flashes or dips in 1 s). Cut around them.", file=sys.stderr)
        sys.exit(1)
    if rep["warn"]:
        print(f"WARN: {len(rep['jumps'])} bright flash(es), e.g. a camera flash. Cut around them for brain-injury-safe channels.", file=sys.stderr)
        sys.exit(2)
    print("PASS: no bright flash or strobe" + (f" ({len(rep['dips'])} dark dip(s), info only)." if rep.get("dips") else "."), file=sys.stderr)
    sys.exit(0)


if __name__ == "__main__":
    main()
