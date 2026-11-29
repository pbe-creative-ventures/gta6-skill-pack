#!/usr/bin/env python3
"""Sync check (recipe R11 as a tool). Two modes:

  streams FILE
      Structural check: audio and video start together and have the same length
      (within one frame). Run it on every pull and every final.

  ref FINAL REF --final-start S --ref-start S --len L [--final-crop w:h:x:y] [--ref-crop w:h:x:y]
      Content check: finds the audio offset (cross-correlation) and the picture
      offset (lowest mean squared difference of small grey frames) between a
      stretch of FINAL and the same stretch of REF (an accurately re-encoded pull).
      A/V error = audio offset - picture offset. PASS if under one frame.
      Use a normal-speed stretch (not a slow replay) with something visible AND audible.

Exit code 0 = PASS, 1 = FAIL. Prints one JSON line with the numbers.
"""
import argparse, json, subprocess, sys
import numpy as np
from media import probe, audio_mono, gray_frames


def check_streams(path, tol_frames=1.0):
    p = probe(path)
    if not p["v"] or not p["a"]:
        return {"file": path, "pass": False, "reason": "missing audio or video stream"}
    frame = 1.0 / (p["v"]["fps"] or 30)
    start_diff = abs(p["v"]["start"] - p["a"]["start"])
    dur_diff = abs(p["v"]["duration"] - p["a"]["duration"])
    ok = start_diff <= tol_frames * frame and dur_diff <= tol_frames * frame + 0.025
    return {"file": path, "pass": bool(ok), "start_diff_s": round(start_diff, 4),
            "duration_diff_s": round(dur_diff, 4), "one_frame_s": round(frame, 4)}


def _audio_offset(a, b, rate, max_lag_s):
    """Seconds by which a lags b (positive = a is later)."""
    a = a - a.mean(); b = b - b.mean()
    n = 1 << int(np.ceil(np.log2(len(a) + len(b))))
    cc = np.fft.irfft(np.fft.rfft(a, n) * np.conj(np.fft.rfft(b, n)), n)
    lags = np.concatenate([np.arange(0, n // 2), np.arange(-n // 2, 0)])
    m = np.abs(lags) <= int(max_lag_s * rate)
    i = np.argmax(cc[m])
    return lags[m][i] / rate


def _picture_offset(fa, fb, fps, max_lag_s):
    """Seconds by which fa lags fb. Whole-frame search, then a sub-frame refinement
    (parabola through the best lag and its neighbours), so the result isn't stuck
    on the one-frame grid."""
    L = int(max_lag_s * fps)
    ds = {}
    for lag in range(-L, L + 1):
        if lag >= 0:
            x, y = fa[lag:], fb[: len(fa) - lag]
        else:
            x, y = fa[: len(fa) + lag], fb[-lag:]
        k = min(len(x), len(y))
        if k < fps:  # need at least 1 s of overlap
            continue
        ds[lag] = float(np.mean((x[:k] - y[:k]) ** 2))
    best = min(ds, key=ds.get)
    frac = 0.0
    if best - 1 in ds and best + 1 in ds:
        d0, d1, d2 = ds[best - 1], ds[best], ds[best + 1]
        den = d0 - 2 * d1 + d2
        if den > 0:
            frac = max(-0.5, min(0.5, 0.5 * (d0 - d2) / den))
    return (best + frac) / fps


def first_frame_at(path, t):
    """Time (from file start) of the first video frame at or after t: where an accurate -ss t decode begins."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-read_intervals", f"{max(0, t - 2):.3f}%{t + 2:.3f}",
                        "-show_entries", "frame=pts_time:format=start_time", "-of", "json", path],
                       capture_output=True, text=True)
    js = json.loads(r.stdout or "{}")
    st = float(js.get("format", {}).get("start_time", 0) or 0)
    pts = sorted(float(f["pts_time"]) - st for f in js.get("frames", []) if f.get("pts_time") not in (None, "N/A"))
    after = [x for x in pts if x >= t - 0.0005]
    return after[0] if after else t


def check_ref(final, ref, fs, rs, length, fcrop=None, rcrop=None, max_lag=3.0):
    fps = probe(final)["v"]["fps"] or 30
    rate = 8000
    # take a slightly longer reference window so offsets in both directions are visible
    a = audio_mono(final, rate, fs, length)
    b = audio_mono(ref, rate, max(0, rs), length)
    ao = _audio_offset(a, b, rate, max_lag)
    # v2.7: compare the real frames (no fps resampling) and account for where each decode actually
    # starts. Before, an fps filter started at a time between two frames could shift one side by a
    # whole frame and fail a cut whose picture was in fact frame-exact (seen on a low-motion shot).
    sf, sr = first_frame_at(final, fs), first_frame_at(ref, max(0, rs))
    fa = gray_frames(final, 48, None, sf, length, fcrop)
    fb = gray_frames(ref, 48, None, sr, length, rcrop)
    po = _picture_offset(fa, fb, fps, max_lag) + (sf - fs) - (sr - max(0, rs))
    err = ao - po
    ok = abs(err) < 1.0 / fps
    return {"final": final, "ref": ref, "pass": bool(ok), "audio_offset_s": round(float(ao), 4),
            "picture_offset_s": round(float(po), 4), "av_error_s": round(float(err), 4),
            "one_frame_s": round(1.0 / fps, 4)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    s = sub.add_parser("streams"); s.add_argument("file")
    r = sub.add_parser("ref")
    r.add_argument("final"); r.add_argument("ref")
    r.add_argument("--final-start", type=float, required=True)
    r.add_argument("--ref-start", type=float, required=True)
    r.add_argument("--len", type=float, default=6.0)
    r.add_argument("--final-crop"); r.add_argument("--ref-crop")
    args = ap.parse_args()
    if args.mode == "streams":
        res = check_streams(args.file)
    else:
        res = check_ref(args.final, args.ref, args.final_start, args.ref_start, args.len,
                        args.final_crop, args.ref_crop)
    print(json.dumps(res))
    sys.exit(0 if res["pass"] else 1)


if __name__ == "__main__":
    main()
