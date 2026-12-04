#!/usr/bin/env python3
"""Whole-stream scan in chunks, with a progress file, so a 6-hour stream can stop and resume (v2.10).

Why: finding moments needs the WHOLE stream's audio, and a long stream takes a long time to scan
(a full small.en transcript ran at about 1.4x real time on a CPU in testing). One long run that dies
at hour 4, or an agent that loses its place, used to mean starting over. This tool works in chunks,
saves each chunk the moment it's done, and keeps scan/progress.json up to date. Run the same command
again and it skips every finished chunk.

  python3 tools/scan_stream.py AUDIO_OR_VIDEO --out scan [--chunk 600] [--transcribe candidates|all|none]
                               [--model base.en] [--top 25] [--stop-after N]

Get the audio first (small, fast):  yt-dlp -N 8 -f Audio_Only -o vod/audio.m4a VOD_URL   (Twitch)
                                    yt-dlp -f bestaudio -o vod/audio.m4a VOD_URL         (YouTube)
What it writes (all in --out):
  progress.json    what's done, what's left, the settings. READ THIS FIRST if you lose your place.
  loudness.json    per-second loudness (dB) for the whole stream, in VOD seconds
  candidates.json  loud spikes over the local baseline, clustered and ranked, each with a pull window.
                   Candidates FIND moments; story decides (Shorts skill, section 3).
  words.json       the word-level transcript in VOD seconds ([{"start","end","w"}]), ready for the
                   cut lists (set "pull_start" on each). Transcribed stretches only, unless --transcribe all.
  SCAN.md          a readable summary: the top candidates with what was said there.
  chunks/          one finished file per chunk (this is the checkpoint; never edit it by hand)

--transcribe candidates (default): transcribe about 45 s either side of each top candidate. Fast,
  and enough to pick Shorts. For the long-form spine you'll want more of the talk: use --transcribe all.
  Speed depends on the machine: on an 8-core test box, base.en ran about 45 to 95x real time (the whole
  1 h 38 min test stream in about 2 minutes); small.en is far slower (about 1.4x real time in an earlier
  test). Each chunk is saved as it finishes, so a slow machine can spread it across sessions.
--stop-after N: finish N more chunks, then stop cleanly (exit 3). Useful to keep a session short.
Exit 0 = scan complete. Exit 3 = stopped early, run the same command to continue. Exit 2 = a real error.
"""
import json, os, sys, time
from pathlib import Path
import numpy as np

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from media import media_duration  # noqa: E402

SR = 16000
OVERLAP = 15.0      # each transcript chunk is decoded with 15 s of context on both sides; a word belongs to the
                    # chunk its start falls in, so seam words are neither lost nor doubled


def hms(t):
    t = float(t); h, r = divmod(int(t), 3600); m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}"


def write_json(path, obj):
    path = Path(path); tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False))
    os.replace(tmp, path)          # atomic: a killed run never leaves half a file


def read_ok(path):
    try:
        return json.loads(Path(path).read_text())
    except Exception:              # noqa: BLE001  (missing or half-written = not done)
        return None


def decode(src, start, dur):
    import subprocess
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{max(0.0, start):.3f}", "-i", src, "-t", f"{dur:.3f}",
           "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    p = subprocess.run(cmd, capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg could not decode {src} at {start:.0f}s: {p.stderr.decode()[-300:]}")
    return np.frombuffer(p.stdout, dtype=np.float32).copy()


def rms_db_per_second(a):
    n = len(a) // SR
    if n == 0:
        return []
    x = a[: n * SR].reshape(n, SR)
    rms = np.sqrt(np.mean(x.astype(np.float64) ** 2, axis=1))
    return [round(float(v), 2) for v in 20 * np.log10(np.maximum(rms, 1e-7))]


def find_candidates(db, top=25, thresh=9.0, floor=-35.0, gap=15, base_win=121):
    """Seconds louder than the local baseline (rolling median), clustered and ranked by how far above."""
    if not db:
        return []
    from scipy.ndimage import median_filter
    arr = np.array(db, dtype=float)
    base = median_filter(arr, size=min(base_win, len(arr) | 1), mode="nearest")
    ex = arr - base
    hot = [i for i in range(len(arr)) if ex[i] >= thresh and arr[i] > floor]
    clusters, cur = [], []
    for i in hot:
        if cur and i - cur[-1] > gap:
            clusters.append(cur); cur = []
        cur.append(i)
    if cur:
        clusters.append(cur)
    out = []
    for c in clusters:
        pk = max(c, key=lambda i: ex[i])
        out.append({"vod_s": pk, "hms": hms(pk), "from": c[0], "to": c[-1] + 1, "spike_s": len(c),
                    "above_baseline_db": round(float(ex[pk]), 1), "level_db": round(float(arr[pk]), 1),
                    "pull_window": {"start": max(0, pk - 60), "dur": 120}})
    out.sort(key=lambda d: (-d["above_baseline_db"], -d["spike_s"]))
    for r, d in enumerate(out[:top], 1):
        d["rank"] = r
    return out[:top]


def merge_windows(cands, pad=45.0, total=None):
    ws = sorted((max(0.0, c["from"] - pad), min(total or 1e12, c["to"] + pad)) for c in cands)
    out = []
    for a, b in ws:
        if out and a <= out[-1][1] + 5:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Chunked, resumable whole-stream scan (loudness + transcript).")
    ap.add_argument("input", help="the stream's audio (or video) file, local")
    ap.add_argument("--out", default="scan")
    ap.add_argument("--chunk", type=float, default=600.0, help="chunk length in seconds (default 600)")
    ap.add_argument("--transcribe", choices=["candidates", "all", "none"], default="candidates")
    ap.add_argument("--model", default="base.en", help="faster-whisper model (base.en fast; small.en better)")
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--stop-after", type=int, default=0, help="stop cleanly after N more chunks (0 = run to the end)")
    args = ap.parse_args()

    src = os.path.abspath(args.input)
    if not os.path.exists(src):
        sys.exit(f"ERROR: {src} doesn't exist. FIX: download the audio first (see --help).")
    total = media_duration(src)
    if total <= 0:
        sys.exit(f"ERROR: can't read the length of {src}. FIX: re-download it; a half-written file won't open.")
    out = Path(args.out); (out / "chunks").mkdir(parents=True, exist_ok=True)
    prog_p = out / "progress.json"
    settings = {"input": src, "input_duration_s": round(total, 3), "chunk_s": args.chunk}
    prog = read_ok(prog_p) or {}
    if prog and prog.get("settings") != settings:
        sys.exit(f"ERROR: {prog_p} belongs to a different scan ({prog.get('settings')}). Nothing was changed. "
                 f"FIX: use a new --out folder for this file or chunk size (old scans are kept, never wiped).")
    prog.setdefault("settings", settings)
    prog.setdefault("started", time.strftime("%Y-%m-%d %H:%M:%S"))
    prog.setdefault("runs", []).append({"at": time.strftime("%Y-%m-%d %H:%M:%S"), "transcribe": args.transcribe,
                                         "model": args.model})
    n_chunks = int(np.ceil(total / args.chunk))
    budget = [args.stop_after or 10 ** 9]

    def save_prog(status):
        prog["status"] = status
        prog["updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
        write_json(prog_p, prog)

    def spend():
        budget[0] -= 1
        if budget[0] < 0:
            save_prog("stopped early (--stop-after); run the same command to continue")
            print(f"STOPPED EARLY: progress saved in {prog_p}. Run the same command to continue.")
            sys.exit(3)

    # 1) loudness, chunk by chunk
    done = 0
    t_run = time.time()
    for k in range(n_chunks):
        cp = out / "chunks" / f"loud_{k:04d}.json"
        if read_ok(cp) is not None:
            done += 1
            continue
        spend()
        s = k * args.chunk
        d = min(args.chunk, total - s)
        t0 = time.time()
        a = decode(src, s, d)
        write_json(cp, {"start": s, "dur": d, "rms_db": rms_db_per_second(a)})
        done += 1
        prog["loudness"] = {"done": done, "total": n_chunks}
        save_prog("running: loudness")
        el = time.time() - t0
        print(f"loudness {done}/{n_chunks} ({hms(s)}-{hms(s + d)}) in {el:.1f}s", flush=True)
    prog["loudness"] = {"done": n_chunks, "total": n_chunks}
    db = []
    for k in range(n_chunks):
        db += read_ok(out / "chunks" / f"loud_{k:04d}.json")["rms_db"]
    write_json(out / "loudness.json", {"vod_start_s": 0, "step_s": 1, "rms_db": db})
    cands = find_candidates(db, top=args.top)
    write_json(out / "candidates.json", cands)
    save_prog("running: loudness done")
    print(f"loudness done: {len(db)} s scanned, {len(cands)} candidates -> {out / 'candidates.json'}")

    # 2) transcript jobs
    jobs = []
    if args.transcribe == "all":
        jobs = [(f"words_all_{k:04d}", k * args.chunk, min((k + 1) * args.chunk, total)) for k in range(n_chunks)]
    elif args.transcribe == "candidates":
        jobs = [(f"words_win_{int(a):06d}_{int(b):06d}", a, b) for a, b in merge_windows(cands, total=total)]
    model = None
    tdone = sum(1 for j in jobs if read_ok(out / "chunks" / f"{j[0]}.json") is not None)
    for name, a, b in jobs:
        cp = out / "chunks" / f"{name}.json"
        if read_ok(cp) is not None:
            continue
        spend()
        if model is None:
            try:
                from faster_whisper import WhisperModel
            except ImportError:
                sys.exit("ERROR: faster-whisper isn't installed. FIX: pip install -r requirements.txt (AGENTS.md, Step 3), "
                         "or run with --transcribe none and transcribe the candidate windows later.")
            model = WhisperModel(args.model, compute_type="int8")
        t0 = time.time()
        lead = min(OVERLAP, a)
        tail = min(OVERLAP, max(0.0, total - b))
        audio = decode(src, a - lead, (b - a) + lead + tail)
        segs, _ = model.transcribe(audio, word_timestamps=True, vad_filter=True, language="en")
        ws = []
        for sg in segs:
            for w in sg.words or []:
                st = float(w.start) + a - lead
                if st < a - 1e-6 or st >= b - 1e-6:
                    continue                  # belongs to the previous or the next chunk
                ws.append({"start": round(st, 3), "end": round(float(w.end) + a - lead, 3), "w": w.word.strip()})
        write_json(cp, {"from": a, "to": b, "model": args.model, "words": ws})
        tdone += 1
        prog["transcript"] = {"mode": args.transcribe, "model": args.model, "done": tdone, "total": len(jobs)}
        save_prog("running: transcript")
        el = time.time() - t0
        print(f"transcript {tdone}/{len(jobs)} ({hms(a)}-{hms(b)}, {len(ws)} words) in {el:.0f}s "
              f"({(b - a) / max(el, 0.01):.1f}x real time)", flush=True)
    words = []
    for name, a, b in jobs:
        words += read_ok(out / "chunks" / f"{name}.json")["words"]
    words.sort(key=lambda w: w["start"])
    dedup = []
    for w in words:
        if dedup and abs(w["start"] - dedup[-1]["start"]) < 0.05 and w["w"] == dedup[-1]["w"]:
            continue
        dedup.append(w)
    if jobs:
        write_json(out / "words.json", dedup)
        prog["transcript"] = {"mode": args.transcribe, "model": args.model, "done": len(jobs), "total": len(jobs),
                              "words": len(dedup)}

    # 3) readable summary
    L = [f"# Stream scan: {Path(src).name} ({hms(total)})", "",
         f"Loudness: every second. Transcript: {args.transcribe}" + (f" ({args.model}, {len(dedup)} words)" if jobs else "") + ".",
         "Candidates FIND moments; story decides. Watch each one before you pick it.", "",
         "| # | VOD time | above baseline | spike | what was said (+/- 10 s) |", "|---|---|---|---|---|"]
    for c in cands:
        said = " ".join(w["w"] for w in dedup if c["vod_s"] - 10 <= w["start"] <= c["vod_s"] + 10) if jobs else ""
        L.append(f"| {c['rank']} | {c['hms']} | {c['above_baseline_db']} dB | {c['spike_s']} s | {said[:160]} |")
    (out / "SCAN.md").write_text("\n".join(L) + "\n")
    save_prog("done")
    print(f"SCAN DONE in {time.time() - t_run:.0f}s this run: {out / 'SCAN.md'}, {out / 'candidates.json'}"
          + (f", {out / 'words.json'}" if jobs else ""))


if __name__ == "__main__":
    main()
