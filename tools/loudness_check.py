#!/usr/bin/env python3
"""Loudness check and fix (replaces recipe R9 as a tool).

  measure FILE            print integrated loudness, true peak, range, and JUMP flags
  fix IN OUT [--target]   tame loud game sounds, normalize, limit, then re-measure

Targets (decided by ear, Nov 27 2026):
  * Default target is -16 LUFS integrated, true peak <= -1.5 dBTP. On a phone, a
    -22 LUFS Short and a -14 LUFS Short sounded about the same to the creator; what
    stood out was a loud SIREN at the very start of the -14 one. So we do NOT push to
    -14 by default. You may use --target -14 if it still sounds clean, never louder.
  * Transient guard: loud game sounds (sirens, crashes, explosions, music stings) must
    never jump out above the voice. The fix step runs a gentle compressor and a
    limiter BEFORE normalizing, so the voice sets the level, not the loudest bang.
  * First 2 seconds: extra strict. Viewers decide in the first 2 s, and a blast there
    feels like an attack. The check flags game sound in 0-2 s that is louder than
    the voice, and the fix step pulls it down. (render_short.py also ducks game audio
    in the opening until the first spoken word.)

Jump flags in `measure`:
  Pass --words words.json (the transcript words for THIS file, [{"start","end"},...]) so the
  check knows when someone is talking. "voice" = the loud end (80th percentile) of the
  momentary loudness while someone talks.
  JUMP_OPENING  (fail) in 0-2 s, game sound with nobody talking is louder than the voice
                (a siren, crash or alarm at full level before the hook lands)
  PEAK          (fail) true peak above -1.5 dBTP, the same limit the fix step and both skills use
                (v2.10: this line used to say -1.0; the code has checked -1.5 since v2.4)
  JUMP_ANYWHERE (warning) after 2 s, game sound > voice + 4 LU; listen there
  Without --words the check falls back to overall loudness and cannot tell a siren from a
  voice, so listen to the opening yourself.
Exit code 0 = clean, 1 = flagged. Your ear still decides: listen on a phone.
"""
import argparse, json, re, subprocess, sys, os
from media import media_duration

OPEN_S = 2.0
OPEN_LU = 0.0   # 0-2 s: game sound (no one talking) may not be louder than the voice
ANY_LU = 4.0    # after 2 s: game sound more than 4 LU over the voice is a warning


def _ebur128(path):
    p = subprocess.run(["ffmpeg", "-nostats", "-v", "verbose", "-i", path, "-vn", "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True)
    err = p.stderr
    moments = []
    for m in re.finditer(r"t:\s*([\d.]+)\s+TARGET:\S+ LUFS\s+M:\s*(-?[\d.]+|-inf)", err):
        t, mv = float(m.group(1)), m.group(2)
        moments.append((t, -120.0 if mv == "-inf" else float(mv)))
    summ = err[err.rfind("Summary:"):]
    I = float(re.search(r"I:\s*(-?[\d.]+) LUFS", summ).group(1))
    LRA = float(re.search(r"LRA:\s*(-?[\d.]+) LU", summ).group(1))
    tp = re.search(r"Peak:\s*(-?[\d.]+|-inf) dBFS", summ)
    TP = float(tp.group(1)) if tp and tp.group(1) != "-inf" else -120.0
    return I, LRA, TP, moments


def _pct(vals, p):
    v = sorted(vals)
    return v[min(len(v) - 1, int(len(v) * p / 100))] if v else None


def measure(path, words=None):
    """words: optional list of {"start","end"} (seconds, in THIS file's timeline) from the
    transcript. With words, the check compares game sound against the actual voice level."""
    I, LRA, TP, mom = _ebur128(path)
    mom = [(t, m) for t, m in mom if t >= 0.4]          # 400 ms window warm-up
    voiced = [m for t, m in mom if m > -70]
    if words:
        def speaking(t):   # momentary window covers t-0.4..t
            return any(w["start"] - 0.1 <= t and w["end"] + 0.4 >= t for w in words)
        voice = [m for t, m in mom if speaking(t) and m > -70]
        other = [(t, m) for t, m in mom if not speaking(t)]
        ref_name = "voice_lufs"
    else:
        voice = voiced
        other = mom
        ref_name = "loud_body_lufs"
    ref = _pct(voice, 80) if voice else I                # loud end of normal talking
    open_other = [m for t, m in other if t <= OPEN_S]
    open_max = max(open_other) if open_other else -120.0
    rest = [(t, m) for t, m in other if t > OPEN_S]
    rest_max, rest_t = max(rest, key=lambda x: x[1])[::-1] if rest else (-120.0, None)
    flags, warnings = [], []
    if open_max > ref + OPEN_LU:
        flags.append("JUMP_OPENING")
    if rest_t is not None and rest_max > ref + ANY_LU:
        warnings.append(f"JUMP_ANYWHERE: {rest_max:.1f} LUFS at {rest_t:.1f}s is {rest_max - ref:.1f} LU over the voice; listen there")
    if TP > -1.5:
        flags.append("PEAK")
    if not words:
        warnings.append("No transcript given (--words): game-vs-voice can't be separated. A siren or alarm can "
                        "sound harsh without measuring loud. Listen to the first 2 s on a phone.")
    return {"file": path, "integrated_lufs": I, ref_name: round(ref, 1), "lra_lu": LRA,
            "true_peak_dbtp": TP, "opening_non_voice_max": round(open_max, 1),
            "opening_over_voice_lu": round(open_max - ref, 1), "flags": flags,
            "warnings": warnings, "pass": not flags}


def fix(src, out, target=-16.0, tp=-1.5, words=None):
    # 1) transient guard: gentle compressor + limiter so bangs can't dominate the level
    guard = ("acompressor=threshold=-22dB:ratio=4:attack=4:release=180:knee=6:makeup=1,"
             "alimiter=limit=0.6:attack=3:release=60:level=false")
    # 2) two-pass loudnorm on the guarded audio
    p = subprocess.run(["ffmpeg", "-nostats", "-i", src, "-vn", "-af",
                        f"{guard},loudnorm=I={target}:TP={tp}:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    js = json.loads(p.stderr[p.stderr.rfind("{"):p.stderr.rfind("}") + 1])
    ln = (f"loudnorm=I={target}:TP={tp}:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
          f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
    # v2.7: the limiter sits 0.5 dB under the true-peak limit, because the AAC encode can overshoot it a little
    # (a mini-arc test landed at -1.4 dBTP with the limiter at exactly -1.5). If the encoded file is still over,
    # it is redone once with a full 1 dB of headroom. The check itself is unchanged.
    def limiter(margin):
        return f"aresample=192000,alimiter=limit={10 ** ((tp - margin) / 20):.3f}:attack=1:release=50:level=false,aresample=48000"
    lim = limiter(0.5)
    af = f"{guard},{ln},{lim}"
    tmp = out + ".tmp.mp4"
    _apply(src, tmp, af)
    rep = measure(tmp, words)
    if rep.get("true_peak_dbtp", -99) > tp:
        lim = limiter(1.0)
        af = f"{guard},{ln},{lim}"
        _apply(src, tmp, af)
        rep = measure(tmp, words)
    # 3) opening guard: if the first 2 s still jump, duck them toward the body level
    if "JUMP_OPENING" in rep["flags"]:
        ref = rep.get("voice_lufs", rep.get("loud_body_lufs"))
        over = rep["opening_non_voice_max"] - (ref + OPEN_LU - 1.0)
        g = 10 ** (-(over + 0.5) / 20)
        af2 = (f"{guard},volume='if(lt(t,{OPEN_S}),{g:.4f},if(lt(t,{OPEN_S + 0.3}),{g:.4f}+(1-{g:.4f})*(t-{OPEN_S})/0.3,1))':eval=frame,"
               f"{ln},{lim}")
        _apply(src, tmp, af2)
        rep = measure(tmp, words)
    os.replace(tmp, out)
    rep["file"] = out
    rep["target_lufs"] = target
    return rep


def _apply(src, out, af):
    has_v = "video" in subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type",
                                       "-of", "csv=p=0", src], capture_output=True, text=True).stdout
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", src]
    cmd += (["-c:v", "copy"] if has_v else ["-vn"])
    if has_v:  # keep the audio exactly as long as the picture (the limiter/encoder can add a tail)
        vd = media_duration(src)
        if vd > 0:
            af = f"{af},apad,atrim=end={vd:.6f}"
    cmd += ["-af", af, "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    m = sub.add_parser("measure"); m.add_argument("file"); m.add_argument("--words")
    f = sub.add_parser("fix"); f.add_argument("src"); f.add_argument("out"); f.add_argument("--words")
    f.add_argument("--target", type=float, default=-16.0)
    a = ap.parse_args()
    if a.mode == "fix" and a.target > -14:
        sys.exit("Refusing a target louder than -14 LUFS.")
    words = json.load(open(a.words)) if a.words else None
    rep = measure(a.file, words) if a.mode == "measure" else fix(a.src, a.out, a.target, words=words)
    print(json.dumps(rep))
    sys.exit(0 if rep["pass"] else 1)


if __name__ == "__main__":
    main()
