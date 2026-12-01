#!/usr/bin/env python3
"""Self-checking clip pull (replaces the old recipe R1).

Pulls START..START+DUR seconds from a VOD URL (anything yt-dlp supports) or a local
file, re-encoded with an accurate seek so sound and picture stay together. Then it
CHECKS the result and never reports success unless every check passes:

  1. video frame count  ~= duration x fps   (catches silently dropped footage)
  2. audio length       ~= requested length
  3. no timestamp jumps inside the file     (catches holes where footage went missing)
  4. sync_check streams: audio and video start together, same length

v2.9.2: how a URL is pulled (--method auto, the default), in this order, stopping at the
first pull that passes every check:
  1. PIECES: read the stream's playlist (HLS, which Twitch uses) and download ONLY the
     ~10 s pieces that cover the window (plus a little padding), several at once, each
     with its own timeout and retries; a stalled piece resumes where it stopped (HTTP Range). Join them, turn them into an .mp4 (a raw .ts gave a
     0.9 s sync error in testing), then cut the window locally. A 140 s window is about
     15 small files, not the whole stream.
  2. STREAM: the older direct pull (ffmpeg reads the stream URL). If a try fails it retries
     with a fresh URL, but only while the failures differ; the same failure twice (or no
     progress for --stall-timeout s) moves on.
  3. SECTION: yt-dlp --download-sections for just the window (for sites without HLS).
  4. FULL DOWNLOAD of the whole VOD: OFF by default (a 2-hour stream is about 2.4 GB). Turn
     it on with --allow-full-download only if every way above failed and you have the time.
A half-written or unreadable file (for example "moov atom not found" after a stall) counts
as a failed try; the tool moves on and never crashes on it. The checks are never loosened.
Exit 0 = good file, 1 = failed (with a plain reason and a .pull-report.json).

v2.7: progress lines while it works ("pull: 42% of 140 s, 1.8x, 0:36 elapsed"), a faster
x264 preset for the work window (veryfast; the final render re-encodes anyway), and
yt-dlp is found next to the running Python first, so a venv does not need activating.
Time guide on a modest machine: a 140 s window from a local file takes about 1 to 3
minutes; the pieces method takes about 1 to 5 minutes on a slow link; a full-VOD
download (opt-in) can take 10 to 60 minutes for a 2-hour stream.

Example:
  python3 tools/pull_window.py "https://www.twitch.tv/videos/123" --start 1290 --dur 140 --out work/raw.mp4
  python3 tools/pull_window.py vod/full.mp4 --start 1290 --dur 140 --out work/raw.mp4

  python3 tools/pull_window.py URL --start 1290 --dur 140 --out work/raw.mp4 --method stream   # old way only

Tip: to SCAN a stream first, pull the full audio only (yt-dlp -N 8 -f Audio_Only or bestaudio)
and run the loudness + transcript recipes on that. Pull video windows after you know where to cut.
"""
import argparse, json, os, re, shutil, subprocess, sys, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin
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
    if rep.get("reason") in ("no output file", "missing audio or video", "unreadable file (half-written or broken)"):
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
    try:
        p = probe(path)
    except Exception as e:   # v2.9.2: a half-written file ("moov atom not found") is a failed try, not a crash
        return False, {"reason": "unreadable file (half-written or broken)", "detail": str(e)[-200:]}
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


# ------------------------------------------------------------------ v2.9.2: pieces (HLS)
UA = {"User-Agent": "Mozilla/5.0 (pack pull_window)"}


def fetch(url, timeout):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        want = r.headers.get("Content-Length")
        data = r.read()
    if want is not None and len(data) != int(want):
        raise IOError(f"short read ({len(data)} of {want} bytes)")
    return data


def fetch_resume(url, part, timeout):
    """Download url into part, continuing from the bytes already in part (HTTP Range).
    Raises on a stall (no bytes for `timeout` s) or a short body; what arrived is kept."""
    have = os.path.getsize(part) if os.path.exists(part) else 0
    hdr = dict(UA)
    if have:
        hdr["Range"] = f"bytes={have}-"
    req = urllib.request.Request(url, headers=hdr)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        if have and r.status != 206:      # server ignored the range: start over
            have = 0
        total = None
        cr = r.headers.get("Content-Range")
        if cr and "/" in cr and cr.split("/")[-1].isdigit():
            total = int(cr.split("/")[-1])
        elif r.headers.get("Content-Length"):
            total = have + int(r.headers["Content-Length"])
        with open(part, "ab" if have else "wb") as f:
            while True:
                chunk = r.read(256 * 1024)
                if not chunk:
                    break
                f.write(chunk)
    size = os.path.getsize(part)
    if total is not None and size < total:
        raise IOError(f"short read ({size} of {total} bytes)")


def media_playlist(source, timeout):
    """(playlist URL, text) of the media playlist for this source, or raise."""
    if re.search(r"\.m3u8(\?|$)", source):
        url = source
    else:
        url = stream_urls(source)
    txt = fetch(url, timeout).decode("utf-8", "replace")
    if "#EXTM3U" not in txt:
        raise ValueError("the stream is not an HLS playlist (no pieces to fetch)")
    if "#EXT-X-STREAM-INF" in txt:   # a master playlist: take the highest-bandwidth variant
        best, bw, lines = None, -1, txt.splitlines()
        for k, ln in enumerate(lines):
            if ln.startswith("#EXT-X-STREAM-INF"):
                m = re.search(r"BANDWIDTH=(\d+)", ln)
                b = int(m.group(1)) if m else 0
                nxt = next((x for x in lines[k + 1:] if x and not x.startswith("#")), None)
                if nxt and b > bw:
                    best, bw = urljoin(url, nxt.strip()), b
        if not best:
            raise ValueError("master playlist has no variants")
        url = best
        txt = fetch(url, timeout).decode("utf-8", "replace")
    return url, txt


def parse_pieces(url, txt):
    """[(start_s, dur_s, piece_url)], init_url or None. Raises on encrypted playlists."""
    pieces, t, dur, init = [], 0.0, None, None
    for ln in txt.splitlines():
        ln = ln.strip()
        if ln.startswith("#EXT-X-KEY") and "METHOD=NONE" not in ln:
            raise ValueError("the playlist is encrypted; the pieces method can't read it")
        if ln.startswith("#EXT-X-MAP"):
            m = re.search(r'URI="([^"]+)"', ln)
            if m:
                init = urljoin(url, m.group(1))
        elif ln.startswith("#EXTINF:"):
            dur = float(ln[8:].split(",")[0])
        elif ln and not ln.startswith("#") and dur is not None:
            pieces.append((t, dur, urljoin(url, ln)))
            t += dur
            dur = None
    if not pieces:
        raise ValueError("no pieces listed in the playlist")
    return pieces, init


def pull_pieces(source, start, dur, out_mp4, work, pad=2.0, timeout=30, tries=6, workers=4):
    """Download only the HLS pieces covering start..start+dur, join, remux to mp4.
    Returns (offset_in_file, info dict). Raises with a plain reason on failure."""
    url, txt = media_playlist(source, timeout)
    pieces, init = parse_pieces(url, txt)
    want = [p for p in pieces if p[0] + p[1] > start - pad and p[0] < start + dur + pad]
    if not want:
        raise ValueError(f"the window {start:.0f}-{start + dur:.0f} s is not in the playlist "
                         f"({pieces[-1][0] + pieces[-1][1]:.0f} s long)")
    os.makedirs(work, exist_ok=True)
    say(f"pieces: fetching {len(want)} pieces ({want[0][0]:.1f} to {want[-1][0] + want[-1][1]:.1f} s), "
        f"{workers} at a time, up to {tries} tries each")
    done = {"n": 0}
    t0 = time.time()

    def get(k_p):
        k, (ps, pd, pu) = k_p
        dest = os.path.join(work, f"piece_{k:04d}.bin")
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            done["n"] += 1
            return dest
        last = None
        part = dest + ".tmp"
        for n in range(1, tries + 1):
            try:
                fetch_resume(pu, part, timeout)    # keeps what already arrived (HTTP Range) on a retry
                if os.path.getsize(part) < 188:
                    raise IOError("empty piece")
                os.replace(part, dest)
                done["n"] += 1
                say(f"pieces: {done['n']}/{len(want)} done, {int(time.time() - t0)} s elapsed")
                return dest
            except Exception as e:
                last = e
                got = os.path.getsize(part) if os.path.exists(part) else 0
                say(f"pieces: piece {k + 1} try {n} stopped ({str(e)[:70]}); {got // 1024} KB kept, resuming")
                time.sleep(min(8, 1.5 * n))
        raise IOError(f"piece {k + 1} failed {tries} times: {last}")

    with ThreadPoolExecutor(max_workers=workers) as ex:
        files = list(ex.map(get, enumerate(want)))
    joined = os.path.join(work, "pieces.ts" if not init else "pieces.mp4in")
    with open(joined, "wb") as f:
        if init:
            f.write(fetch(init, timeout))
        for fp in files:
            with open(fp, "rb") as g:
                shutil.copyfileobj(g, f)
    # turn the joined pieces into a real .mp4 first (cutting straight from .ts gave a 0.9 s sync error)
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-fflags", "+genpts", "-i", joined, "-map", "0:v:0", "-map", "0:a:0",
                        "-c", "copy", "-movflags", "+faststart", out_mp4], capture_output=True, text=True)
    if r.returncode != 0:
        raise IOError("could not turn the pieces into an mp4: " + r.stderr[-300:])
    return start - want[0][0], {"pieces": len(want), "first_piece_start": round(want[0][0], 3),
                                "playlist": url.split("?")[0][-120:], "seconds": int(time.time() - t0)}


def pull_section(source, start, dur, out_mp4, pad=3.0):
    """yt-dlp --download-sections for just the window (re-cut at exact times). Returns offset."""
    a = max(0.0, start - pad)
    b = start + dur + pad
    if os.path.exists(out_mp4):
        os.remove(out_mp4)
    r = subprocess.run([YTDLP, "-f", "best", "--download-sections", f"*{a:.2f}-{b:.2f}", "--force-keyframes-at-cuts",
                        "--retries", "10", "--fragment-retries", "10", "--socket-timeout", "30", "--newline",
                        "--remux-video", "mp4", "-o", out_mp4, source])
    if r.returncode != 0 or not os.path.exists(out_mp4):
        raise IOError(f"yt-dlp section download failed (exit {r.returncode})")
    return start - a


def main():
    try:
        real_main()
    except SystemExit:
        raise
    except KeyboardInterrupt:
        print("FAIL: stopped by hand. Do NOT cut from a partial file.")
        sys.exit(1)
    except Exception as e:   # v2.9.2: never end on a Python traceback
        print(f"FAIL: pull_window.py hit an unexpected error: {str(e)[-300:]}. Do NOT cut from a partial file. "
              f"Try again, or try --method stream / --method section.")
        sys.exit(1)


def real_main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", help="VOD URL or local video file")
    ap.add_argument("--start", type=float, required=True, help="seconds")
    ap.add_argument("--dur", type=float, required=True, help="seconds")
    ap.add_argument("--out", required=True)
    ap.add_argument("--method", default="auto", choices=["auto", "pieces", "stream", "section"],
                    help="auto (default) = pieces, then stream, then section; or use just one")
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--tolerance-frames", type=int, default=3)
    ap.add_argument("--crf", type=int, default=16)
    ap.add_argument("--preset", default="veryfast",
                    help="x264 preset for the work window (default veryfast; this file is re-encoded by the render)")
    ap.add_argument("--stall-timeout", type=int, default=90,
                    help="stop a pull that makes no progress for this many seconds (then retry or fall back)")
    ap.add_argument("--piece-timeout", type=int, default=30, help="seconds before one stalled piece is retried")
    ap.add_argument("--piece-tries", type=int, default=12, help="tries per piece; each try keeps what already arrived")
    ap.add_argument("--allow-full-download", action="store_true",
                    help="last resort: download the WHOLE VOD (about 2.4 GB for 2 hours). Off by default.")
    ap.add_argument("--full-vod-cache", default="vod/full_vod.mp4",
                    help="where to keep the whole VOD if --allow-full-download is used")
    ap.add_argument("--no-fallback", action="store_true", help="only the first method; no other ways")
    a = ap.parse_args()
    global YTDLP
    need("ffmpeg"); need("ffprobe")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    local = os.path.exists(a.source)
    is_m3u8 = bool(re.search(r"\.m3u8(\?|$)", a.source))
    if not local and not is_m3u8:
        YTDLP = need("yt-dlp")
        say(f"using yt-dlp at {YTDLP}")
    elif not local:
        YTDLP = find_ytdlp()
    total = None
    try:
        total = probe(a.source)["duration"] if local else (None if is_m3u8 else vod_duration(a.source))
    except Exception:
        total = None
    dur = a.dur
    if total and a.start + dur > total:
        dur = max(0.0, total - a.start)
        print(f"note: window runs past the end of the VOD; pulling {dur:.2f}s instead", file=sys.stderr)
    tmp = a.out + ".part.mp4"
    work = a.out + ".pieces"
    log = []
    ok = False

    def finish(ok):
        with open(a.out + ".pull-report.json", "w") as f:
            json.dump({"source": a.source, "start": a.start, "requested_dur": a.dur, "pulled_dur": dur,
                       "pass": ok, "method": (log[-1].get("method") if log else None), "attempts": log}, f, indent=2)
        if ok:
            print(f"PASS: {a.out} ({log[-1]['frames']} frames, {log[-1]['audio_s']} s audio, sync ok, "
                  f"method {log[-1]['method']})")
            sys.exit(0)
        print(f"FAIL: could not get a complete, in-sync pull. See {a.out}.pull-report.json. Do NOT cut from a partial file."
              + ("" if local or a.allow_full_download else
                 " If you have time for a big download, run again with --allow-full-download."))
        sys.exit(1)

    def cut_local(path, offset, method, extra=None):
        rc, err = encode(path, offset, dur, tmp, a.crf, net=False, preset=a.preset,
                         stall_timeout=a.stall_timeout, label=f"cut ({method})")
        good, rep = verify(tmp, dur, a.tolerance_frames)
        rep.update({"attempt": len(log) + 1, "method": method, "ffmpeg_exit": rc, **(extra or {})})
        if err.strip():
            rep["ffmpeg_errors_tail"] = err.strip()[-300:]
        log.append(rep)
        say(json.dumps(rep))
        if good:
            os.replace(tmp, a.out)
        return good

    if local:
        say(f"pulling {dur:.0f} s from the local file at {a.start:.1f} s (preset {a.preset})")
        ok = cut_local(a.source, a.start, "local")
        if not ok:
            say("local file failed the checks; retrying a local pull would give the same result")
        finish(ok)

    order = ["pieces", "stream", "section"] if a.method == "auto" else [a.method]
    if a.no_fallback:
        order = order[:1]
    for method in order:
        if ok:
            break
        if method == "pieces":
            say(f"method 1, pieces: only the small pieces around {a.start:.0f}-{a.start + dur:.0f} s")
            try:
                pm = os.path.join(work, "pieces.mp4")
                off, info = pull_pieces(a.source, a.start, dur, pm, work, timeout=a.piece_timeout, tries=a.piece_tries)
                ok = cut_local(pm, off, "pieces", info)
            except Exception as e:
                log.append({"attempt": len(log) + 1, "method": "pieces", "reason": str(e)[-300:]})
                say(f"pieces method did not work ({str(e)[-160:]}); trying the next way")
        elif method == "stream":
            say(f"method: stream, pulling {dur:.0f} s at {a.start:.1f} s (up to {a.retries} tries, identical failures are not repeated)")
            prev_sig = None
            for attempt in range(1, a.retries + 1):
                try:
                    spec = a.source if is_m3u8 else stream_urls(a.source)
                except Exception as e:
                    log.append({"attempt": len(log) + 1, "method": "stream", "reason": f"could not get a stream URL: {str(e)[-200:]}"})
                    say("could not get a stream URL; trying the next way")
                    break
                rc, err = encode(spec, a.start, dur, tmp, a.crf, net=True, preset=a.preset,
                                 stall_timeout=a.stall_timeout, label=f"stream try {attempt}")
                ok, rep = verify(tmp, dur, a.tolerance_frames)
                rep.update({"attempt": len(log) + 1, "method": "stream", "ffmpeg_exit": rc})
                if err.strip():
                    rep["ffmpeg_errors_tail"] = err.strip()[-300:]
                log.append(rep)
                say(json.dumps(rep))
                if ok:
                    os.replace(tmp, a.out)
                    break
                sig = failure_signature(rep)
                if sig == prev_sig:
                    say(f"stream try {attempt} failed the same way as the last one; not repeating it")
                    break
                prev_sig = sig
                if attempt < a.retries:
                    say(f"stream try {attempt} failed ({rep.get('reason')}); trying once more with a fresh stream URL")
                    time.sleep(min(10, 2 * attempt))
        elif method == "section":
            if not YTDLP or is_m3u8:
                continue
            say("method: section, yt-dlp downloads just this window")
            try:
                sm = os.path.join(work, "section.mp4")
                os.makedirs(work, exist_ok=True)
                off = pull_section(a.source, a.start, dur, sm)
                ok = cut_local(sm, off, "section")
            except Exception as e:
                log.append({"attempt": len(log) + 1, "method": "section", "reason": str(e)[-300:]})
                say(f"section method did not work ({str(e)[-160:]})")
    if not ok and a.allow_full_download and not is_m3u8:
        say("Every small pull failed. --allow-full-download is on: downloading the WHOLE VOD "
            "(10 to 60 minutes for a long stream; yt-dlp shows its own progress below)...")
        os.makedirs(os.path.dirname(os.path.abspath(a.full_vod_cache)), exist_ok=True)
        if not os.path.exists(a.full_vod_cache):
            dl = subprocess.run([YTDLP, "-f", "best", "-N", "8", "--fragment-retries", "20", "--retries", "20",
                                 "--newline", "-o", a.full_vod_cache, a.source])
            if dl.returncode != 0:
                say(f"full VOD download failed (yt-dlp exit {dl.returncode})")
        else:
            say(f"using the cached full VOD at {a.full_vod_cache}")
        if os.path.exists(a.full_vod_cache):
            ok = cut_local(a.full_vod_cache, a.start, "full download")
    finish(ok)


def find_ytdlp():
    from media import find_tool
    return find_tool("yt-dlp")


if __name__ == "__main__":
    main()
