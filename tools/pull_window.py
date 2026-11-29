#!/usr/bin/env python3
"""Self-checking clip pull (replaces the old recipe R1).

Pulls START..START+DUR seconds from a VOD URL (anything yt-dlp supports) or a local
file, re-encoded with an accurate seek so sound and picture stay together. Then it
CHECKS the result and never reports success unless every check passes:

  1. video frame count  ~= duration x fps   (catches silently dropped footage)
  2. audio length       ~= requested length
  3. no timestamp jumps inside the file     (catches holes where footage went missing)
  4. sync_check streams: audio and video start together, same length

If a check fails it retries with a fresh stream URL, but only while the failures differ:
the same failure twice in a row (or a pull that stalls with no progress for --stall-timeout
seconds) goes straight to the fallback instead of burning more retries. The fallback
downloads the WHOLE VOD once (yt-dlp -N 8, with fragment retries, its own progress bar)
and cuts the window locally, then checks again. The checks are never loosened.
Exit 0 = good file, 1 = failed.

v2.7: progress lines while it works ("pull: 42% of 140 s, 1.8x, 0:36 elapsed"), a faster
x264 preset for the work window (veryfast; the final render re-encodes anyway), and
yt-dlp is found next to the running Python first, so a venv does not need activating.
Time guide on a modest machine: a 140 s window from a local file takes about 1 to 3
minutes; a full-VOD fallback can take 10 to 60 minutes for a 2-hour stream.

Example:
  python3 tools/pull_window.py "https://www.twitch.tv/videos/123" --start 1290 --dur 140 --out work/raw.mp4
  python3 tools/pull_window.py vod/full.mp4 --start 1290 --dur 140 --out work/raw.mp4

Tip: to SCAN a stream first, pull the full audio only (yt-dlp -N 8 -f Audio_Only or bestaudio)
and run the loudness + transcript recipes on that. Pull video windows after you know where to cut.
"""
import argparse, json, os, subprocess, sys, threading, time
from media import need, probe, run

YTDLP = "yt-dlp"   # replaced by the full path found next to sys.executable (or on PATH) in main()


def say(msg):
    print(msg, file=sys.stderr, flush=True)
from sync_check import check_streams


def stream_urls(url):
    out = run([YTDLP, "-g", "-f", "best", url]).stdout.strip().splitlines()
    return out[0]


def vod_duration(src):
    if os.path.exists(src):
        return probe(src)["duration"]
    try:
        return float(run([YTDLP, "--print", "duration", url_or(src)]).stdout.strip().splitlines()[0])
    except Exception:
        return None


def url_or(s):
    return s


def encode(input_spec, start, dur, out, crf, net, preset="veryfast", stall_timeout=90, label="pull"):
    """Accurate-seek re-encode with progress lines. Kills the pull if no progress for stall_timeout s."""
    cmd = ["ffmpeg", "-v", "error", "-y", "-nostats", "-progress", "pipe:1"]
    if net:
        cmd += ["-reconnect", "1", "-reconnect_streamed", "1", "-reconnect_on_network_error", "1",
                "-reconnect_delay_max", "10", "-rw_timeout", "30000000"]
    cmd += ["-ss", f"{start:.3f}", "-i", input_spec, "-t", f"{dur:.3f}",
            "-map", "0:v:0", "-map", "0:a:0",
            "-c:v", "libx264", "-crf", str(crf), "-preset", preset, "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", out]
    t0 = time.time()
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    err_chunks = []
    err_thread = threading.Thread(target=lambda: err_chunks.append(p.stderr.read()), daemon=True)
    err_thread.start()
    state = {"done_s": 0.0, "last_change": time.time(), "stalled": False}

    def watch():
        while p.poll() is None:
            if time.time() - state["last_change"] > stall_timeout:
                state["stalled"] = True
                p.kill()
                return
            time.sleep(1)
    threading.Thread(target=watch, daemon=True).start()
    last_print = 0.0
    for line in p.stdout:
        k, _, v = line.strip().partition("=")
        if k in ("out_time_us", "out_time_ms") and v.strip().lstrip("-").isdigit():
            done = max(0.0, int(v) / 1e6)
            if done > state["done_s"] + 1e-3:
                state["done_s"], state["last_change"] = done, time.time()
            now = time.time()
            if now - last_print >= 3:
                el = now - t0
                say(f"{label}: {min(100, 100 * done / max(dur, 1e-3)):.0f}% of {dur:.0f} s, "
                    f"{done / max(el, 1e-3):.1f}x, {int(el // 60)}:{int(el % 60):02d} elapsed")
                last_print = now
    p.wait()
    err_thread.join(timeout=5)
    err = "".join(err_chunks)
    if state["stalled"]:
        err += f"\nstalled: no progress for {stall_timeout} s, pull stopped"
    say(f"{label}: finished in {time.time() - t0:.0f} s, checking the file...")
    return p.returncode, err[-800:]


def failure_signature(rep):
    """What kind of failure this was, so an identical repeat is not retried again."""
    if rep.get("reason") == "no output file" or rep.get("reason") == "missing audio or video":
        return ("empty", rep.get("reason"))
    short = round((rep.get("expected_frames", 0) - rep.get("frames", 0)) / max(rep.get("fps", 30), 1))
    sync_ok = (rep.get("sync_streams") or {}).get("pass")
    stalled = "stalled" in (rep.get("ffmpeg_errors_tail") or "")
    return ("checks", short, bool(sync_ok), rep.get("largest_timestamp_jump_s", 0) > 1.0, stalled)


def timestamp_gaps(path, fps):
    """Largest jump between consecutive video packet timestamps, in seconds."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "packet=pts_time", "-of", "csv=p=0", path], capture_output=True, text=True).stdout
    ts = sorted(float(x) for x in out.split() if x.strip() not in ("", "N/A"))
    if len(ts) < 2:
        return 999.0
    return max(b - a for a, b in zip(ts, ts[1:]))


def verify(path, want_dur, tol_frames):
    if not os.path.exists(path) or os.path.getsize(path) < 1000:
        return False, {"reason": "no output file"}
    p = probe(path)
    if not p["v"] or not p["a"]:
        return False, {"reason": "missing audio or video"}
    fps = p["v"]["fps"] or 30
    want_frames = want_dur * fps
    frames = p["v"]["frames"]
    gap = timestamp_gaps(path, fps)
    sync = check_streams(path)
    rep = {"frames": frames, "expected_frames": round(want_frames, 1), "fps": round(fps, 3),
           "audio_s": round(p["a"]["duration"], 3), "expected_s": round(want_dur, 3),
           "largest_timestamp_jump_s": round(gap, 3), "sync_streams": sync}
    ok = (abs(frames - want_frames) <= tol_frames
          and abs(p["a"]["duration"] - want_dur) <= max(0.1, tol_frames / fps)
          and gap <= 3.0 / fps
          and sync["pass"])
    if not ok:
        rep["reason"] = "length, frame-count, timestamp-jump or sync check failed"
    return ok, rep


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", help="VOD URL or local video file")
    ap.add_argument("--start", type=float, required=True, help="seconds")
    ap.add_argument("--dur", type=float, required=True, help="seconds")
    ap.add_argument("--out", required=True)
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--tolerance-frames", type=int, default=3)
    ap.add_argument("--crf", type=int, default=16)
    ap.add_argument("--preset", default="veryfast",
                    help="x264 preset for the work window (default veryfast; this file is re-encoded by the render)")
    ap.add_argument("--stall-timeout", type=int, default=90,
                    help="stop a pull that makes no progress for this many seconds (then retry or fall back)")
    ap.add_argument("--full-vod-cache", default="vod/full_vod.mp4",
                    help="where to keep the whole VOD if the fallback is needed")
    ap.add_argument("--no-fallback", action="store_true")
    a = ap.parse_args()
    global YTDLP
    need("ffmpeg"); need("ffprobe")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    local = os.path.exists(a.source)
    if not local:
        YTDLP = need("yt-dlp")
        say(f"using yt-dlp at {YTDLP}")
    total = vod_duration(a.source)
    dur = a.dur
    if total and a.start + dur > total:
        dur = max(0.0, total - a.start)
        print(f"note: window runs past the end of the VOD; pulling {dur:.2f}s instead", file=sys.stderr)
    tmp = a.out + ".part.mp4"
    log = []
    ok = False
    prev_sig = None
    say(f"pulling {dur:.0f} s from {'local file' if local else 'the stream'} at {a.start:.1f} s "
        f"(preset {a.preset}; up to {a.retries} tries, identical failures are not repeated)")
    for attempt in range(1, a.retries + 1):
        try:
            spec = a.source if local else stream_urls(a.source)
        except Exception as e:
            log.append({"attempt": attempt, "method": "stream", "reason": f"could not get a stream URL: {str(e)[-200:]}"})
            say(f"attempt {attempt}: could not get a stream URL; going to the fallback")
            break
        rc, err = encode(spec, a.start, dur, tmp, a.crf, net=not local, preset=a.preset,
                         stall_timeout=a.stall_timeout, label=f"pull try {attempt}")
        ok, rep = verify(tmp, dur, a.tolerance_frames)
        rep.update({"attempt": attempt, "method": "local" if local else "stream", "ffmpeg_exit": rc})
        if err.strip():
            rep["ffmpeg_errors_tail"] = err.strip()[-300:]
        log.append(rep)
        say(json.dumps(rep))
        if ok:
            os.replace(tmp, a.out)
            break
        sig = failure_signature(rep)
        if local:
            say("local file failed the checks; retrying a local pull would give the same result")
            break
        if sig == prev_sig:
            say(f"attempt {attempt} failed the same way as attempt {attempt - 1}; not retrying again, falling back now")
            break
        prev_sig = sig
        if attempt < a.retries:
            say(f"attempt {attempt} failed ({rep.get('reason')}); trying once more with a fresh stream URL")
            time.sleep(min(10, 2 * attempt))
    if not ok:
        if not local and not a.no_fallback:
            say("Stream pulls failed the checks. Falling back to a full VOD download "
                "(this can take 10 to 60 minutes for a long stream; yt-dlp shows its own progress below)...")
            os.makedirs(os.path.dirname(os.path.abspath(a.full_vod_cache)), exist_ok=True)
            if not os.path.exists(a.full_vod_cache):
                dl = subprocess.run([YTDLP, "-f", "best", "-N", "8", "--fragment-retries", "20", "--retries", "20",
                                     "--newline", "-o", a.full_vod_cache, a.source])
                if dl.returncode != 0:
                    say(f"full VOD download failed (yt-dlp exit {dl.returncode})")
            else:
                say(f"using the cached full VOD at {a.full_vod_cache}")
            rc, err = encode(a.full_vod_cache, a.start, dur, tmp, a.crf, net=False, preset=a.preset,
                             stall_timeout=a.stall_timeout, label="cut from full VOD")
            ok, rep = verify(tmp, dur, a.tolerance_frames)
            rep.update({"attempt": "fallback", "method": "full download", "ffmpeg_exit": rc})
            log.append(rep)
            if ok:
                os.replace(tmp, a.out)
    with open(a.out + ".pull-report.json", "w") as f:
        json.dump({"source": a.source, "start": a.start, "requested_dur": a.dur, "pulled_dur": dur,
                   "pass": ok, "attempts": log}, f, indent=2)
    if ok:
        print(f"PASS: {a.out} ({log[-1]['frames']} frames, {log[-1]['audio_s']} s audio, sync ok)")
        sys.exit(0)
    print(f"FAIL: could not get a complete, in-sync pull. See {a.out}.pull-report.json. Do NOT cut from a partial file.")
    sys.exit(1)


if __name__ == "__main__":
    main()
