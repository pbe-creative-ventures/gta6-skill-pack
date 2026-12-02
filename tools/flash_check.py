#!/usr/bin/env python3
"""Flag camera-flash and strobe jumps in a rendered file.

  python3 tools/flash_check.py FILE

Measures mean luma per frame on a small grayscale decode. A transient flash
(a large jump that recovers within about a second) is a WARNING: cut around it
for brain-injury-safe channels. Hard cuts to a brighter card or end screen are
ignored. Three or more rising flashes in any one-second window is a FAIL (strobe).

Exit 0 if clean, 2 if warning only, 1 if fail.
"""
import argparse, json, sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from media import gray_frames, probe  # noqa: E402

JUMP = 50          # mean luma 0-255; a selfie flash (~93 to ~163) is well above this
STROBE_N = 3
STROBE_S = 1.0


def measure(path, jump=JUMP, fps=None):
    pr = probe(path)
    rate = pr["v"]["fps"] if pr.get("v") and pr["v"].get("fps") else 30.0
    rate = min(float(fps or rate), 30.0)
    frames = gray_frames(path, size=64, fps=rate)
    if len(frames) < 2:
        return {"pass": True, "warn": False, "fail": False, "jumps": [], "n_frames": int(len(frames)), "fps": rate}
    means = frames.reshape(len(frames), -1).mean(axis=1)
    # Only count TRANSIENT jumps (a camera flash pops up and then recovers). A hard
    # cut to a brighter end screen or title card is not a flash.
    recover_s = 1.0
    recover_n = max(2, int(round(recover_s * rate)))
    jumps = []
    for i in range(1, len(means)):
        d = float(means[i] - means[i - 1])
        if abs(d) < jump:
            continue
        pre, now = float(means[i - 1]), float(means[i])
        window = means[i:i + recover_n]
        if d > 0:
            # recovered if luma falls back at least halfway toward the pre-flash level
            halfway = pre + 0.5 * (now - pre)
            transient = bool(len(window) and float(window.min()) <= halfway)
        else:
            halfway = pre + 0.5 * (now - pre)  # now < pre, halfway is higher than now
            transient = bool(len(window) and float(window.max()) >= halfway)
        if not transient:
            continue
        jumps.append({
            "t": round(i / rate, 3),
            "delta": round(d, 1),
            "from": round(pre, 1),
            "to": round(now, 1),
        })
    flashes = [j for j in jumps if j["delta"] > 0]
    fail = False
    for i, a in enumerate(flashes):
        n = sum(1 for b in flashes[i:] if b["t"] - a["t"] <= STROBE_S)
        if n >= STROBE_N:
            fail = True
            break
    warn = bool(jumps) and not fail
    early = []
    early_cut = 40.0
    for i in range(1, len(means)):
        t = i / rate
        if t > 3.0:
            break
        d = float(means[i] - means[i - 1])
        if abs(d) >= early_cut:
            early.append({"t": round(t, 3), "delta": round(d, 1),
                          "from": round(float(means[i - 1]), 1), "to": round(float(means[i]), 1)})
    return {
        "pass": not fail and not jumps,
        "warn": warn,
        "fail": fail,
        "jump_threshold": jump,
        "jumps": jumps,
        "early_jumps": early,
        "n_flashes": len(flashes),
        "n_frames": int(len(frames)),
        "fps": rate,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--jump", type=float, default=JUMP)
    a = ap.parse_args()
    rep = measure(a.file, jump=a.jump)
    print(json.dumps(rep, indent=2))
    if rep["fail"]:
        print(f"FAIL: {len(rep['jumps'])} luma jumps, strobe (3+ flashes in 1 s). Cut around them.", file=sys.stderr)
        sys.exit(1)
    if rep["warn"]:
        print(f"WARN: {len(rep['jumps'])} luma jump(s), e.g. a camera flash. Cut around them for brain-injury-safe channels.", file=sys.stderr)
        sys.exit(2)
    print("PASS: no flash or strobe jumps.", file=sys.stderr)
    sys.exit(0)


if __name__ == "__main__":
    main()


def report_allows_pass(rep):
    """True only when there is no fail and no warn. A WARN is not done."""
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
