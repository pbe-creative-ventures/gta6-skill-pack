#!/usr/bin/env python3
"""Three hand edits as a tool: freeze, push-in and pre-payoff silence.

Each command makes a short clip from a pull (or any source clip) and prints the cut-list segment that uses it.
You paste that segment into the cut list in place of (or next to) the plain one, then run preflight and the
renderer as usual. That way the clip still goes through the same checks as everything else: preflight, the
crop and safe zones, captions, loudness, the render report and the fresh-eyes review. Nothing here posts or
renders a finished Short on its own.

  freeze   Hold one frame for a beat, so the viewer sees the thing before the reaction.
           python3 tools/edit_fx.py freeze work/pull_C2.mp4 --at 17.0 --hold 0.8 --out work/fx_freeze.mp4
           The clip is the still frame, silent. Put a pack sound on it in the cut list if it needs one.

  pushin   A slow zoom toward the payoff, ending tighter than it started, to lean the viewer in.
           python3 tools/edit_fx.py pushin work/pull_C2.mp4 --in 14.5 --out-time 17.0 --zoom 1.15 --out work/fx_push.mp4
           --cx / --cy (0 to 1) aim the zoom; default is the centre. Keep zoom at about 1.25 or less so the picture stays sharp.

  silence  Mute the game and voice for a moment right before the payoff, so the payoff hits harder.
           python3 tools/edit_fx.py silence work/pull_C2.mp4 --in 14.5 --out-time 17.4 --at 17.0 --dur 0.5 --out work/fx_quiet.mp4
           Silence runs from (at - dur) to at. Half a second is usually enough; more than a second reads as a glitch.

Times are seconds in the source clip, the same numbers you use for "in" and "out" in the cut list.
Run it from the job folder. The printed "source" is relative to cutlists/ (change with --cutlist-dir), as the renderer expects.
Add --pull-start VOD_SECONDS (the pull's vod_start) to get "pull_start" in the printed segment, so captions still line up.
Exit 0 on success, 1 on a bad request, with a FIX line.
"""
import argparse, json, os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from media import probe, run  # noqa: E402

ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k"]


def fail(msg):
    print("FAIL: " + msg)
    sys.exit(1)


def check_times(info, *pairs):
    dur = info["duration"]
    for name, t in pairs:
        if t < 0 or t > dur:
            fail(f"{name}={t} is outside the clip (0 to {dur:.2f}s). FIX: use times in the source clip's own seconds.")


def do_freeze(a, info):
    check_times(info, ("--at", a.at))
    if not 0.1 <= a.hold <= 3:
        fail("--hold should be 0.1 to 3 seconds. FIX: a freeze longer than about a second loses the viewer; try 0.5 to 1.0.")
    fps = info["v"]["fps"] or 30
    rate = (info["a"] or {}).get("rate") or 48000
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a.at:.3f}", "-i", a.src,
         "-f", "lavfi", "-i", f"anullsrc=channel_layout=stereo:sample_rate={rate}",
         "-filter_complex", f"[0:v]trim=end_frame=1,setpts=PTS-STARTPTS,fps={fps:.6f},"
                            f"tpad=stop_mode=clone:stop_duration={a.hold:.3f}[v]",
         "-map", "[v]", "-map", "1:a", "-t", f"{a.hold:.3f}", *ENC, a.out])
    return a.at, a.hold


def do_pushin(a, info):
    check_times(info, ("--in", a.tin), ("--out-time", a.tout))
    if a.tout <= a.tin:
        fail("--out-time must be after --in. FIX: give the push-in's start and end in the source clip.")
    if not 1.02 <= a.zoom <= 1.3:
        fail("--zoom should be 1.02 to 1.3. FIX: past about 1.25 the picture goes soft; 1.1 to 1.25 reads as a push-in.")
    if not (0 <= a.cx <= 1 and 0 <= a.cy <= 1):
        fail("--cx and --cy are 0 to 1 (0.5 is the centre).")
    w, h = info["v"]["width"], info["v"]["height"]
    d = a.tout - a.tin
    z = f"(1+{a.zoom - 1:.4f}*min(t/{d:.4f},1))"
    vf = (f"scale=w='2*trunc({w}*{z}/2)':h='2*trunc({h}*{z}/2)':eval=frame,"
          f"crop={w}:{h}:x='(iw-{w})*{a.cx}':y='(ih-{h})*{a.cy}',setsar=1")
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a.tin:.3f}", "-i", a.src, "-t", f"{d:.3f}",
         "-vf", vf, *ENC, a.out])
    return a.tin, d


def do_silence(a, info):
    check_times(info, ("--in", a.tin), ("--out-time", a.tout), ("--at", a.at))
    if not a.tin < a.at <= a.tout:
        fail("--at must be inside --in .. --out-time. FIX: --at is the payoff moment; the silence ends there.")
    if not 0.1 <= a.dur <= 1.5:
        fail("--dur should be 0.1 to 1.5 seconds. FIX: about 0.5 s is a held breath; longer reads as a broken file.")
    if not info["a"]:
        fail("the source has no audio, so there is nothing to silence.")
    d = a.tout - a.tin
    s0, s1 = max(0.0, a.at - a.dur - a.tin), a.at - a.tin
    af = f"volume=enable='between(t,{s0:.3f},{s1:.3f})':volume=0"
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a.tin:.3f}", "-i", a.src, "-t", f"{d:.3f}",
         "-af", af, *ENC, a.out])
    return a.tin, d


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("freeze"); f.add_argument("src"); f.add_argument("--at", type=float, required=True)
    f.add_argument("--hold", type=float, default=0.8)
    p = sub.add_parser("pushin"); p.add_argument("src")
    p.add_argument("--in", dest="tin", type=float, required=True)
    p.add_argument("--out-time", dest="tout", type=float, required=True)
    p.add_argument("--zoom", type=float, default=1.15)
    p.add_argument("--cx", type=float, default=0.5); p.add_argument("--cy", type=float, default=0.5)
    s = sub.add_parser("silence"); s.add_argument("src")
    s.add_argument("--in", dest="tin", type=float, required=True)
    s.add_argument("--out-time", dest="tout", type=float, required=True)
    s.add_argument("--at", type=float, required=True); s.add_argument("--dur", type=float, default=0.5)
    for q in (f, p, s):
        q.add_argument("--out", required=True, help="new clip to write (never the source)")
        q.add_argument("--pull-start", type=float, default=None, help="the pull's vod_start, for captions")
        q.add_argument("--cutlist-dir", default="cutlists", help="folder the cut list lives in (paths are relative to it)")
    a = ap.parse_args(argv)

    if not Path(a.src).exists():
        fail(f"{a.src} doesn't exist. FIX: point at a pull in work/.")
    if Path(a.out).resolve() == Path(a.src).resolve():
        fail("--out is the source file. FIX: write to a new file, for example work/fx_freeze.mp4.")
    info = probe(a.src)
    if not info["v"]:
        fail(f"{a.src} has no video stream.")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    start, dur = {"freeze": do_freeze, "pushin": do_pushin, "silence": do_silence}[a.cmd](a, info)

    seg = {"source": os.path.relpath(os.path.abspath(a.out), os.path.abspath(a.cutlist_dir)), "in": 0, "out": round(dur, 3)}
    if a.pull_start is not None and a.cmd != "freeze":
        seg["pull_start"] = round(a.pull_start + start, 3)
    note = {"freeze": "silent still frame; captions skip it",
            "pushin": "covers the source from --in to --out-time; drop that stretch from the plain segment it came from",
            "silence": "covers the source from --in to --out-time; drop that stretch from the plain segment it came from"}[a.cmd]
    Path(a.out + ".fx.json").write_text(json.dumps({"cmd": a.cmd, "src": a.src, "args": {k: v for k, v in vars(a).items()
                                                    if k not in ("cmd", "src", "out", "cutlist_dir")}, "segment": seg}, indent=1))
    print(f"wrote {a.out} ({dur:.2f}s): {note}.")
    print("Cut-list segment (add the usual x / window fields, then run preflight and render as normal):")
    print("  " + json.dumps(seg))
    return 0


if __name__ == "__main__":
    sys.exit(main())
