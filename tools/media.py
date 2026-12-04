"""Small shared helpers for the PBE skill pack tools (ffprobe / ffmpeg wrappers).
Needs ffmpeg + ffprobe on PATH and numpy."""
import json, os, subprocess, shutil, sys
import numpy as np


def find_tool(binary):
    """Path to a tool, looking next to the running Python first (a venv's bin/ folder), then on PATH.
    So `.venv/bin/python3 tools/pull_window.py ...` finds the venv's yt-dlp without activating the venv."""
    here = os.path.dirname(os.path.abspath(sys.executable))
    for name in (binary, binary + ".exe"):
        cand = os.path.join(here, name)
        if os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
    return shutil.which(binary)


def need(binary):
    path = find_tool(binary)
    if path is None:
        sys.exit(f"ERROR: '{binary}' is not installed (looked next to {sys.executable} and on PATH).")
    return path


def run(cmd, **kw):
    """Run a command; raise with the tail of stderr if it fails."""
    p = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if p.returncode != 0:
        raise RuntimeError(f"command failed ({p.returncode}): {' '.join(cmd[:6])} ...\n{p.stderr[-1500:]}")
    return p


def probe(path):
    """Return dict: duration, v (width, height, fps, start, duration, frames), a (start, duration, rate)."""
    need("ffprobe")
    out = run(["ffprobe", "-v", "error", "-count_packets", "-show_entries",
               "format=duration:stream=codec_type,width,height,avg_frame_rate,r_frame_rate,start_time,duration,nb_read_packets,sample_rate",
               "-of", "json", path]).stdout
    j = json.loads(out)
    info = {"duration": float(j["format"].get("duration", 0) or 0), "v": None, "a": None}
    for s in j["streams"]:
        if s["codec_type"] == "video" and info["v"] is None:
            # nominal rate (r_frame_rate), NOT the average: a pull with a hole in it has a
            # lower average rate, which would hide the missing frames.
            num, den = (s.get("r_frame_rate") or s.get("avg_frame_rate") or "0/1").split("/")
            fps = float(num) / float(den) if float(den) else 0.0
            an, ad = (s.get("avg_frame_rate") or "0/1").split("/")
            avg = float(an) / float(ad) if float(ad) else 0.0
            info["v"] = {"width": s.get("width"), "height": s.get("height"), "fps": fps, "avg_fps": avg,
                         "start": float(s.get("start_time", 0) or 0),
                         "duration": float(s.get("duration", 0) or info["duration"]),
                         "frames": int(s.get("nb_read_packets", 0) or 0)}
        elif s["codec_type"] == "audio" and info["a"] is None:
            info["a"] = {"start": float(s.get("start_time", 0) or 0),
                         "duration": float(s.get("duration", 0) or info["duration"]),
                         "rate": int(s.get("sample_rate", 0) or 0)}
    return info


def audio_mono(path, rate=8000, start=None, dur=None):
    """Decode audio to a mono float32 numpy array."""
    cmd = ["ffmpeg", "-v", "error"]
    if start is not None:
        cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", path]
    if dur is not None:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-vn", "-ac", "1", "-ar", str(rate), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def gray_frames(path, size=64, fps=None, start=None, dur=None, crop=None):
    """Decode small grayscale frames (N, size, size) float32. crop='w:h:x:y' applied first."""
    vf = []
    if fps:
        vf.append(f"fps={fps}")
    if crop:
        vf.append(f"crop={crop}")
    vf.append(f"scale={size}:{size},format=gray")
    cmd = ["ffmpeg", "-v", "error"]
    if start is not None:
        cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", path]
    if dur is not None:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-an", "-vf", ",".join(vf), "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    n = len(raw) // (size * size)
    return np.frombuffer(raw[: n * size * size], dtype=np.uint8).reshape(n, size, size).astype(np.float32)


def media_duration(path):
    """Duration in seconds. Prefer the video stream; if it is missing or N/A (common in MKV),
    use the container (format) duration instead."""
    need("ffprobe")
    out = run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration:format=duration",
               "-of", "json", path]).stdout
    j = json.loads(out)

    def num(x):
        try:
            if x in (None, "", "N/A", "n/a"):
                return None
            v = float(x)
            return v if v > 0 else None
        except (TypeError, ValueError):
            return None

    vdur = None
    for s in j.get("streams") or []:
        if s.get("codec_type") == "video":
            vdur = num(s.get("duration"))
            if vdur:
                break
    return vdur or num((j.get("format") or {}).get("duration")) or 0.0


def prepare_transcript_words(words, pull_duration, pull_start=None, segment_ranges=None):
    """Return words in the pull's own timeline.

    If word times look like VOD seconds (a start later than the pull's length), subtract
    pull_start. If those VOD times are given without pull_start, or no words fall inside
    the segments after the shift, exit with a clear error instead of rendering silent captions.
    """
    normed = []
    for w in words:
        st = float(w.get("start", w.get("t", 0)))
        en = float(w.get("end", st + 0.3))
        item = dict(w)
        item["start"] = st
        item["end"] = en
        item["w"] = w.get("w") or w.get("word") or ""
        normed.append(item)
    if not normed:
        return normed
    max_t = max(w["start"] for w in normed)
    pull_duration = float(pull_duration)
    if max_t > pull_duration + 1.0:
        if pull_start is None:
            raise SystemExit(
                f"ERROR: transcript word times look like VOD seconds (latest word starts at {max_t:.1f}s) "
                f"but this pull is only {pull_duration:.1f}s long. Add \"pull_start\": <VOD start of this pull> "
                f"to the cut list (the --start you passed to pull_window.py), or shift the word times into pull time yourself."
            )
        ps = float(pull_start)
        for w in normed:
            w["start"] -= ps
            w["end"] -= ps
    if segment_ranges:
        hit = 0
        for w in normed:
            for a, b in segment_ranges:
                if a <= w["start"] < b - 0.05:
                    hit += 1
                    break
        if hit == 0:
            segs = ", ".join(f"{a:.1f}-{b:.1f}" for a, b in segment_ranges)
            wr = f"{min(w['start'] for w in normed):.1f} to {max(w['start'] for w in normed):.1f}"
            raise SystemExit(
                f"ERROR: no transcript words fall inside the cut-list segments ({segs} s, in pull time). "
                f"Word starts run {wr} s. If the words are in VOD time, set \"pull_start\" to the VOD "
                f"start of this pull. If they are already in pull time, none of them land in these segments. "
                f"Wrong times used to produce a Short with no captions and no error."
            )
    return normed


# The vertical Short crops a gameplay window out of the source and scales it to the 1080x1450 picture area.
# The tuned window for a 1080p source is 760x1020 at y=60. Any other source height gets the same shape,
# scaled, so a 720p pull is cropped as 506x680 at y=40 and not a 1020-tall box that cannot fit.
BASE_WINDOW = {"w": 760, "h": 1020, "y": 60}      # for a source 1080 tall
BASE_SOURCE_H = 1080


def fit_window(src_w, src_h):
    """The default vertical crop for a source of src_w x src_h, as {"w", "h", "y"} (even numbers).
    A manual window in the job sheet or the cut list always wins; this is only the default."""
    if not src_w or not src_h:
        return dict(BASE_WINDOW)
    k = src_h / BASE_SOURCE_H
    w, h, y = BASE_WINDOW["w"] * k, BASE_WINDOW["h"] * k, BASE_WINDOW["y"] * k
    if w > src_w:                       # a narrow source: keep the picture shape, limit it by the width
        h, y, w = h * src_w / w, y * src_w / w, src_w
    ev = lambda v: max(2, int(v) // 2 * 2)
    w, h, y = ev(w), ev(h), int(y) // 2 * 2
    while h + y > src_h and h > 2:       # rounding must never push the box past the bottom edge
        h -= 2
    return {"w": w, "h": h, "y": y}
