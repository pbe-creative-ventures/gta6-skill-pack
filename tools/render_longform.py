#!/usr/bin/env python3
"""Render a finished 16:9 long-form cut from a JSON cut list. Low memory, self-checking.

  python3 tools/render_longform.py cutlist.json

Implements recipes L1-L6 so the agent doesn't write glue code:
  L1  story segments from checked pulls, snapped to whole frames
  L2  ident (brand/intro_16x9.mp4), no black lead-in guesswork
  L3  title and act cards (PNG in brand colours) over a slowed, graded clip, in the chosen long-form look
      (broadcast is the default; film and crest are alternates; see tools/longform_looks.py)
  L4  word-by-word captions (punch 72 px, connectors 44 px, y ~880, max width 1500)
  L5  end screen (brand/endscreen_16x9.png, middle kept clear)
  L6  join, pack sounds, loudness_check.fix, sync and flash checks

Same checks as render_short.py: frame-snap, stream sync, content sync, loudness
(true peak fail above -1.5 dBTP), first frame not black, flash/strobe. A skipped
content-sync is a WARN, not a PASS. Exit 0 only if every check passes.

Cut list (see templates/cutlist_longform_example.json). Times are in that source
file's seconds, or VOD seconds if you set pull_start (auto-shifted):
{
  "brand": "brand",
  "words": "work/words.json",
  "longform_look": "broadcast",     (optional: broadcast | film | crest; falls back to kit.json, then broadcast)
  "pull_start": 1290,
  "word_fixes": {},
  "punch_words": ["mission"],
  "mask_captions": true,
  "loudness_target": -16,
  "segments": [
    {"kind": "ident"},
    {"kind": "title", "source": "work/raw.mp4", "in": 14.5, "dur": 2.5,
     "kicker": "CHANNEL NAME", "text": "I JUST WANTED TO DO ONE MISSION", "sub": "GTA 6"},
    {"kind": "act", "source": "work/raw.mp4", "in": 14.5, "dur": 2.5, "label": "Act 1"},
    {"kind": "video", "source": "work/raw.mp4", "in": 14.5, "out": 21.5,
     "lower_third": {"text": "CHANNEL NAME", "sub": "optional second line", "at": 0.5, "dur": 4}},
    {"kind": "endscreen", "dur": 12}
  ],
  "sounds": [{"file": "sounds/wav/PBE_08_car-crash.wav", "at": 3.3, "db": -14}],
  "out": "final/LF.mp4"
}
An endscreen segment normally shows brand/endscreen_16x9.png. Give it a "source" and "in" and it shows
the look's own end card over that footage instead (name, and the creator's own end-card words from kit.json).
A video segment may also set its own "pull_start" when words are in VOD time and
the pulls start at different VOD seconds. Paths are relative to the cut list folder.
"""
import json, math, os, re, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TOOLS = Path(__file__).resolve().parent
PACK = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import captions as C  # noqa: E402
from media import probe, media_duration  # noqa: E402
from media import place_words, missing_caption_words, lost_words_error  # noqa: E402
import sync_check, loudness_check, flash_check  # noqa: E402
import preflight as PF  # noqa: E402
import wordfix as WF  # noqa: E402
import longform_looks as LL  # noqa: E402
APPLIED = {}

W, H = 1920, 1080
CAP_CX, CAP_Y, CAP_MAX_W = 960, 880, 1500
PUNCH_PX, CONN_PX = 72, 44
OSWALD = str(PACK / "fonts" / "Oswald-VariableFont_wght.ttf")


def resolve(base, p):
    if p is None:
        return None
    path = Path(p)
    if path.is_absolute():
        return str(path)
    here = (base / path).resolve()
    if here.exists():
        return str(here)
    pack_try = (PACK / path).resolve()
    if pack_try.exists():
        return str(pack_try)
    return str(here)


def snap_to_frame(src, t):
    """Time (from file start) of the first source frame at or after t."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-read_intervals", f"{max(0, t - 2):.3f}%{t + 2:.3f}",
                        "-show_entries", "frame=pts_time:format=start_time", "-of", "json", src],
                       capture_output=True, text=True)
    js = json.loads(r.stdout or "{}")
    st = float(js.get("format", {}).get("start_time", 0) or 0)
    pts = sorted(float(f["pts_time"]) - st for f in js.get("frames", []) if f.get("pts_time") not in (None, "N/A"))
    after = [p for p in pts if p >= t - 0.0005]
    return after[0] if after else t


def hx(s):
    s = (s or "").lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def load_oswald(size, weight=700):
    f = ImageFont.truetype(OSWALD, size)
    try:
        if hasattr(f, "set_variation_by_axes"):
            f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def first_frame_ok(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-frames:v", "1",
                          "-vf", "scale=192:108,format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8)
    return float(a.mean()) if len(a) else 0.0


def kit_colors(kit):
    c = kit.get("colors") or {}
    return {
        "primary": hx(c.get("primary", "#1A1A1C")),
        "accent": hx(c.get("accent", "#E3C77E")),
        "light": hx(c.get("light", "#F8F4EA")),
        "dark": hx(c.get("dark", "#111114")),
    }


def encode_chunk(vf, af_src, fps, nfr, out, extra_inputs=None):
    """Re-encode one chunk to 1920x1080, whole-frame length, pcm audio padded/trimmed to match."""
    td = nfr / fps
    extra = extra_inputs or []
    cmd = ["ffmpeg", "-v", "error", "-y", *extra, "-filter_complex", vf,
           "-map", "[v]", "-map", "[a]",
           "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p",
           "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2",
           "-frames:v", str(nfr), "-t", f"{td:.6f}", out]
    # audio length is enforced in the filter ([a] already atrim/apad). -frames:v is the picture lock.
    subprocess.run(cmd, check=True)
    return td


def vf_fill_16x9(label="0:v"):
    return (f"[{label}]scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop=1920:1080,fps={{fps}},format=yuv420p[v]")


def audio_pad(label, nfr, fps, has_audio=True):
    td = nfr / fps
    if has_audio:
        return f"[{label}]aresample=48000:async=1:first_pts=0,aformat=channel_layouts=stereo,apad,atrim=end={td:.6f}[a]"
    return f"anullsrc=r=48000:cl=stereo,atrim=end={td:.6f}[a]"


def has_audio(path):
    pr = probe(path)
    return bool(pr.get("a"))


def render_video(src, t_in, t_out, fps, out):
    t0 = snap_to_frame(src, float(t_in))
    t1 = snap_to_frame(src, float(t_out))
    if t1 <= t0:
        t1 = t0 + 1.0 / max(fps, 1)
    nfr = max(1, int(round((t1 - t0) * fps)))
    vf = (f"[0:v]scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,"
          f"crop=1920:1080,fps={fps},format=yuv420p[v];" + audio_pad("0:a" if has_audio(src) else "silence", nfr, fps, has_audio(src)))
    extra = ["-ss", f"{t0:.6f}", "-t", f"{(nfr / fps) + 0.15:.6f}", "-i", src]
    if not has_audio(src):
        extra += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        vf = (f"[0:v]scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,"
              f"crop=1920:1080,fps={fps},format=yuv420p[v];" + audio_pad("1:a", nfr, fps, True))
    encode_chunk(vf, src, fps, nfr, out, extra)
    return nfr / fps


def render_ident(path, fps, out):
    dur = media_duration(path)
    nfr = max(1, int(round(dur * fps)))
    # drop a short black lead-in if the ident starts near-black
    start = 0.0
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", path, "-vf", "blackdetect=d=0.05:pix_th=0.10",
                        "-an", "-f", "null", "-"], capture_output=True, text=True)
    log = (r.stderr or "") + (r.stdout or "")
    m = re.search(r"black_end:([0-9.]+)", log)
    # only skip a lead-in at the very start (black_start ~0)
    m0 = re.search(r"black_start:([0-9.]+)\s+black_end:([0-9.]+)", log)
    if m0 and float(m0.group(1)) < 0.08:
        start = float(m0.group(2))
        dur = max(0.2, dur - start)
        nfr = max(1, int(round(dur * fps)))
    extra = ["-ss", f"{start:.6f}", "-i", path]
    if has_audio(path):
        vf = (f"[0:v]scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,"
              f"crop=1920:1080,fps={fps},format=yuv420p[v];" + audio_pad("0:a", nfr, fps, True))
    else:
        extra += ["-f", "lavfi", "-t", f"{nfr / fps + 0.2:.6f}", "-i", "anullsrc=r=48000:cl=stereo"]
        vf = (f"[0:v]scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,"
              f"crop=1920:1080,fps={fps},format=yuv420p[v];" + audio_pad("1:a", nfr, fps, True))
    encode_chunk(vf, path, fps, nfr, out, extra)
    return nfr / fps


def draw_card_png(kind, text, kicker, sub, colors, dest, look=None, kit=None):
    """Title, act or end card as a transparent PNG, in the chosen long-form look (default broadcast)."""
    kit = dict(kit or {})
    if not kit.get("colors"):      # callers that only have colour tuples
        kit["colors"] = {k: "#%02X%02X%02X" % tuple(v) for k, v in colors.items()}
    text = (text or "").strip()
    LL.draw_card(look or LL.DEFAULT_LOOK, "end" if kind == "end" else kind, text, kicker, sub, kit, dest)
    return dest


def render_card(kind, src, t_in, dur, fps, png, out, speed=0.5, look=None):
    """L3: PNG over a slowed, graded clip (or a dark frame if there is no source). The card fades in
    (broadcast also slides in from the left over 0.45 s)."""
    look = LL.resolve_look(look)
    nfr = max(1, int(round(float(dur) * fps)))
    td = nfr / fps
    ov = (f"[1:v]format=rgba,fade=t=in:st=0:d=0.5:alpha=1[ov];"
          f"[bg][ov]overlay=x='{LL.overlay_expr(look)}':y=0:eval=frame,fps={fps},format=yuv420p[v];")
    if src:
        t0 = snap_to_frame(src, float(t_in))
        src_len = td * float(speed)
        extra = ["-ss", f"{t0:.6f}", "-t", f"{src_len + 0.2:.6f}", "-i", src, "-loop", "1", "-i", png]
        setpts = f"setpts=PTS/{max(speed, 0.01)}" if abs(float(speed) - 1) > 1e-6 else "null"
        vf = (f"[0:v]{setpts},scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,"
              f"crop=1920:1080,{LL.bg_filter(look)}[bg];" + ov +
              f"anullsrc=r=48000:cl=stereo,atrim=end={td:.6f}[a]")
    else:
        extra = ["-f", "lavfi", "-i", f"color=c=0x111114:s=1920x1080:r={fps}:d={td + 0.2:.3f}",
                 "-loop", "1", "-i", png]
        vf = ("[0:v]null[bg];" + ov + f"anullsrc=r=48000:cl=stereo,atrim=end={td:.6f}[a]")
    encode_chunk(vf, src or png, fps, nfr, out, extra)
    return td


def add_lower_third(chunk, spec, kit, look, fps, work, idx):
    """Burn a lower third onto a finished video chunk (fade in and out; broadcast slides in)."""
    at = float(spec.get("at", 0.5))
    ldur = float(spec.get("dur", 4.0))
    text = spec.get("text") or LL.brand_name(kit)
    png = str(Path(work) / f"l3_{idx:02d}.png")
    LL.draw_lower_third(look, text, spec.get("sub", ""), kit, png)
    out = str(Path(work) / f"chunk_{idx:02d}_l3.mkv")
    ex = LL.overlay_expr(look).replace("t/0.45", f"max(t-{at:.3f},0)/0.45")
    vf = (f"[1:v]format=rgba,fade=t=in:st=0:d=0.4:alpha=1,fade=t=out:st={max(ldur - 0.4, 0.4):.3f}:d=0.4:alpha=1,"
          f"setpts=PTS+{at:.3f}/TB[ov];[0:v][ov]overlay=x='{ex}':y=0:eval=frame:eof_action=pass,format=yuv420p[v]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", chunk, "-loop", "1", "-framerate", str(fps),
                    "-t", f"{at + ldur:.3f}", "-i", png, "-filter_complex", vf, "-map", "[v]", "-map", "0:a",
                    "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                    "-c:a", "copy", out], check=True)
    return out


def render_endscreen(png, dur, fps, out):
    nfr = max(1, int(round(float(dur) * fps)))
    td = nfr / fps
    extra = ["-loop", "1", "-t", f"{td + 0.2:.3f}", "-i", png,
             "-f", "lavfi", "-t", f"{td + 0.2:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
    vf = (f"[0:v]scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,"
          f"crop=1920:1080,fps={fps},format=yuv420p[v];" + audio_pad("1:a", nfr, fps, True))
    encode_chunk(vf, png, fps, nfr, out, extra)
    return td


def norm(wd):
    return re.sub(r"[^\w']", "", wd).lower()


def shift_words(words, sources, cl):
    """Return words in each source file's own seconds. Errors clearly on VOD times without pull_start."""
    if not words:
        return words
    pull_starts = [s.get("pull_start", cl.get("pull_start", cl.get("source_start", cl.get("vod_start"))))
                   for s in sources if s.get("kind", "video") == "video" or s.get("source")]
    global_ps = cl.get("pull_start", cl.get("source_start", cl.get("vod_start")))
    max_t = max(float(w.get("start", w.get("t", 0))) for w in words)
    # longest source used for "do these look like VOD seconds?"
    durs = []
    for s in sources:
        src = s.get("_resolved")
        if src:
            durs.append(media_duration(src))
    max_src = max(durs) if durs else 0.0
    if max_t > max_src + 1.0 and global_ps is None and not any(
            s.get("pull_start") is not None for s in sources):
        raise SystemExit(
            f"ERROR: transcript word times look like VOD seconds (latest word starts at {max_t:.1f}s) "
            f"but the source file(s) are only up to {max_src:.1f}s long. Add \"pull_start\": <VOD start of "
            f"this pull> on the cut list or on each video segment, or shift the word times yourself."
        )
    out = []
    for w in words:
        item = dict(w)
        item["start"] = float(w.get("start", w.get("t", 0)))
        item["end"] = float(w.get("end", item["start"] + 0.3))
        item["w"] = w.get("w") or w.get("word") or ""
        out.append(item)
    return out


CAPTION_CHECK = {}   # v2.12: what the caption self-check found (for the report)


def build_captions(words, timeline, fixes, punch, accent, mask=True):
    """timeline: list of (t_out0, t_out1, src_in, src_out, pull_start[, source]) for captioned video segments.
    v2.12: words are placed by overlap with kept footage (media.place_words), so trimming frames never drops
    a word that is still heard; a self-check stops the render if any heard word is missing."""
    out = []
    spans = []
    for n, row in enumerate(timeline):
        s0, s1, a, b, ps = row[:5]
        src = row[5] if len(row) > 5 else None
        spans.append({"i": n, "a": float(a), "b": float(b), "words": words, "shift": float(ps or 0),
                      "group": (src, float(ps or 0)), "s0": s0, "s1": s1})
    placed, cut = place_words(spans) if words else ([], [])
    shown, retimed = set(), []
    for pw in placed:
        sp = spans[pw["i"]]
        s0, s1, a = sp["s0"], sp["s1"], sp["a"]
        txt, hit = WF.apply(pw["w"], fixes)
        if hit:
            APPLIED[norm(pw["w"])] = APPLIED.get(norm(pw["w"]), 0) + 1
        if mask:
            txt = C.mask_swear_token(txt)
        shown.add((sp["group"], pw["k"]))
        if not norm(txt):
            continue
        it = {"w": txt, "t": s0 + (pw["start"] - a), "end": s0 + (pw["end"] - a),
              "seg_end": s1, "punch": norm(txt) in punch, "_k": pw["k"], "_seg": pw["i"]}
        out.append(it)
        if pw["retimed"]:
            retimed.append({"w": txt, "said_at_src": round(pw["src_start"], 3), "shown_at": round(it["t"], 2),
                            "why": pw["retimed"]})
    miss = missing_caption_words(spans, shown) if words else []
    CAPTION_CHECK.clear()
    CAPTION_CHECK.update({"pass": not miss, "words_heard": len(placed), "words_shown": len(out),
                          "retimed": retimed, "missing": miss})
    if miss:
        raise SystemExit(lost_words_error(miss, "long-form"))
    out.sort(key=lambda x: (x["_seg"], x["t"], x["_k"]))
    for x, y in zip(out, out[1:]):
        if x["_seg"] == y["_seg"] and y["_k"] < x["_k"]:
            raise SystemExit(f"ERROR: caption check failed: \"{y['w']}\" would show before \"{x['w']}\" although it "
                             f"was said after it. Nothing was finished. Report this as a pack bug with the cut list.")
    if out and all((it["t"] < -0.5 or it["t"] > (timeline[-1][1] if timeline else 0) + 1)
                   for it in out if False):
        pass
    if timeline and words and not out:
        segs = ", ".join(f"{a:.1f}-{b:.1f}" for _, _, a, b, _ in timeline)
        wr = f"{min(w['start'] for w in words):.1f} to {max(w['start'] for w in words):.1f}"
        raise SystemExit(
            f"ERROR: no transcript words fall inside the video segments ({segs} s, in source time, "
            f"after any pull_start shift). Word starts run {wr} s. If the words are in VOD time, set "
            "\"pull_start\" to the VOD start of each pull. Wrong times used to produce a cut with no captions and no error."
        )
    pages, cur = [], []
    for it in out:
        if cur and (it["t"] - cur[-1]["end"] > 0.7 or it["seg_end"] != cur[-1]["seg_end"]
                    or re.search(r"[.?!]$", cur[-1]["w"])):
            pages.append(cur); cur = []
        trial = cur + [it]
        try:
            C.break_lines([{"w": x["w"], "punch": x["punch"]} for x in trial], max_w=CAP_MAX_W, max_lines=2)
            cur = trial
        except ValueError:
            pages.append(cur); cur = [it]
    if cur:
        pages.append(cur)
    for i, pg in enumerate(pages):
        nxt = pages[i + 1][0]["t"] if i + 1 < len(pages) else 1e9
        pg_end = min(pg[-1]["end"] + 0.6, nxt - 0.02, pg[-1]["seg_end"])
        lines = C.break_lines([{"w": x["w"], "punch": x["punch"], "_i": k} for k, x in enumerate(pg)],
                              max_w=CAP_MAX_W)
        masters = []
        for ln in lines:
            row = []
            for it in ln:
                p = pg[it["_i"]]
                if p["punch"]:
                    m = C.make_text_master_4x(p["w"].upper(), PUNCH_PX, 900, accent, stroke_1x=4.0)
                else:
                    m = C.make_text_master_4x(p["w"], CONN_PX, 800, "white", stroke_1x=3.2)
                row.append((p, m))
            masters.append(row)
        pages[i] = {"rows": masters, "end": pg_end}
    return out, pages


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Render a finished, checked 16:9 long-form from a cut list "
                                 "(template: templates/cutlist_longform_example.json).",
                                 epilog="Exit 0 only if every check passes. Report: <out>.report.json")
    ap.add_argument("cutlist", help="the long-form cut list (JSON)")
    ap.add_argument("--no-captions", action="store_true", help="no captions ON PURPOSE (otherwise missing words is an error)")
    ap.add_argument("--no-job", action="store_true", help="render without a job sheet on purpose (one-off test)")
    args = ap.parse_args()
    cl_path = Path(args.cutlist).resolve()
    base = cl_path.parent
    pf_warn, _ = PF.run_or_exit(cl_path, no_captions=args.no_captions, no_job=args.no_job)   # v2.10: fail loud first
    cl = json.loads(cl_path.read_text())
    captions_off = bool(args.no_captions or cl.get("captions") is False)
    brand = Path(resolve(base, cl.get("brand", "brand")))
    kit = json.loads((brand / "kit.json").read_text()) if (brand / "kit.json").exists() else {}
    colors = kit_colors(kit)
    try:
        look = LL.pick_look(kit, cl)
    except ValueError as e:
        sys.exit(f"ERROR: {e}")
    accent = tuple(kit.get("caption_accent_gradient", [])) or "gold"
    out = Path(resolve(base, cl["out"])); out.parent.mkdir(parents=True, exist_ok=True)
    segs = cl["segments"]
    # resolve sources and pick fps from the first video source, else 30
    fps = cl.get("fps")
    for s in segs:
        if s.get("source"):
            s["_resolved"] = resolve(base, s["source"])
            if not fps:
                fps = round(probe(s["_resolved"])["v"]["fps"], 3)
    if not fps:
        fps = 30.0
    work = Path(tempfile.mkdtemp(prefix="render_lf_", dir=str(out.parent)))
    report = {"out": str(out), "longform_look": look, "checks": {}, "warnings": list(pf_warn),
              "captions_off_on_purpose": captions_off}

    seg_starts, t = [], 0.0
    chunk_files = []
    caption_timeline = []  # for kind=video only
    sync_pick = None  # (out_start, src, src_in, len)
    for i, seg in enumerate(segs):
        kind = seg.get("kind", "video")
        print(f"long-form: segment {i + 1}/{len(segs)} ({kind})...", flush=True)
        seg_starts.append(t)
        f = str(work / f"chunk_{i:02d}.mkv")
        if kind == "ident":
            ident = resolve(base, seg.get("file") or str(brand / "intro_16x9.mp4"))
            dur = render_ident(ident, fps, f)
        elif kind in ("title", "act"):
            png = str(work / f"card_{i:02d}.png")
            text = seg.get("text") or seg.get("label") or ""
            draw_card_png(kind, text, seg.get("kicker", ""), seg.get("sub", ""), colors, png, look=look, kit=kit)
            src = seg.get("_resolved")
            dur = render_card(kind, src, seg.get("in", 0), seg.get("dur", 2.5), fps, png, f,
                              speed=float(seg.get("speed", 0.5)), look=look)
        elif kind == "endscreen" and seg.get("_resolved"):
            png = str(work / f"card_{i:02d}.png")
            draw_card_png("end", "", "", "", colors, png, look=look, kit=kit)
            dur = render_card("end", seg["_resolved"], seg.get("in", 0), seg.get("dur", 12), fps, png, f,
                              speed=float(seg.get("speed", 0.5)), look=look)
        elif kind == "endscreen":
            png = resolve(base, seg.get("file") or str(brand / "endscreen_16x9.png"))
            dur = render_endscreen(png, seg.get("dur", 12), fps, f)
        elif kind == "video":
            src = seg["_resolved"]
            t0, t1 = float(seg["in"]), float(seg["out"])
            dur = render_video(src, t0, t1, fps, f)
            if seg.get("lower_third"):
                f = add_lower_third(f, seg["lower_third"], kit, look, fps, work, i)
            caption_timeline.append((t, t + dur, t0, t1, seg.get("pull_start", cl.get("pull_start", 0)) or 0, src))
            if dur >= 4.0 and sync_pick is None:
                sync_pick = (t + 0.2, src, t0 + 0.2, min(6.0, dur - 0.5))
        else:
            raise SystemExit(f"ERROR: unknown segment kind {kind!r}")
        chunk_files.append(f)
        t += dur
    total = t
    lst = work / "chunks.txt"
    lst.write_text("".join(f"file '{cf}'\n" for cf in chunk_files))
    basef = str(work / "base.mkv")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", basef], check=True)

    sync_res = None
    if sync_pick:
        sync_res = sync_check.check_ref(basef, sync_pick[1], sync_pick[0], sync_pick[2], sync_pick[3])
    report["checks"]["sync_content_base"] = sync_res or "skipped (needs a normal-speed video segment >= 4 s)"

    words = json.loads(Path(resolve(base, cl["words"])).read_text()) if (cl.get("words") and not captions_off) else []
    words = shift_words(words, segs, cl)
    punch = {norm(p) for p in cl.get("punch_words", [])}
    mask = bool(cl.get("mask_captions", True))
    fixes = WF.load(brand, cl.get("word_fixes") or {})   # v2.10: channel fixes + this cut list's
    out_words, pages = build_captions(words, caption_timeline, fixes, punch, accent, mask=mask)
    report["word_fixes_applied"] = dict(APPLIED)
    report["caption_check"] = dict(CAPTION_CHECK) if not captions_off else "captions off on purpose"

    capv = str(work / "captioned.mp4")
    if pages:
        dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", basef, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                               stdout=subprocess.PIPE)
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                                "-c:v", "libx264", "-crf", "16", "-preset", "medium",
                                "-pix_fmt", "yuv420p", "-profile:v", "high", capv], stdin=subprocess.PIPE)
        fsz = W * H * 3
        n = 0
        while True:
            buf = dec.stdout.read(fsz)
            if len(buf) < fsz:
                break
            tt = n / fps
            fr = Image.frombuffer("RGB", (W, H), buf).convert("RGBA")
            for pg in pages:
                first_t = pg["rows"][0][0][0]["t"]
                if first_t - 0.001 <= tt < pg["end"]:
                    rows = pg["rows"]
                    y = CAP_Y - (len(rows) - 1) * 40
                    for row in rows:
                        _, xs = C.layout_line([m for _, m in row], cx=CAP_CX, gap=16)
                        for (p, m), xc in zip(row, xs):
                            C.place_word(fr, m, xc, y, tt, p["t"], pg["end"], pop=p["punch"])
                        y += 80
            enc.stdin.write(fr.convert("RGB").tobytes())
            n += 1
        enc.stdin.close(); enc.wait(); dec.wait()
        cap_src = capv
    else:
        cap_src = basef

    first_word = min([w["t"] for w in out_words], default=99)
    duck_end = min(first_word, 2.0)
    inputs = ["-i", cap_src, "-i", basef]
    flt = []
    game = "[1:a]aresample=48000:async=1:first_pts=0"
    if duck_end > 0.3 and out_words:
        game += (f",volume='if(lt(t,{duck_end - 0.2:.3f}),0.55,if(lt(t,{duck_end:.3f}),"
                 f"0.55+0.45*(t-{duck_end - 0.2:.3f})/0.2,1))':eval=frame")
    flt.append(game + "[g]")
    mix = ["[g]"]
    for k, s in enumerate(cl.get("sounds") or []):
        inputs += ["-i", resolve(base, s["file"])]
        ms = int(float(s["at"]) * 1000)
        flt.append(f"[{k + 2}:a]aresample=48000,aformat=channel_layouts=stereo,"
                   f"volume={float(s.get('db', -10))}dB,adelay={ms}|{ms}[s{k}]")
        mix.append(f"[s{k}]")
    flt.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=first[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(flt),
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "pcm_s16le",
                    "-t", f"{total:.3f}", str(work / "premix.mov")], check=True)
    words_out = [{"start": w["t"], "end": w["end"]} for w in out_words]
    lrep = loudness_check.fix(str(work / "premix.mov"), str(out), float(cl.get("loudness_target", -16)),
                              words=words_out)
    report["checks"]["loudness"] = lrep

    luma = first_frame_ok(str(out))
    report["checks"]["first_frame_mean_luma"] = round(luma, 1)
    report["checks"]["first_frame_ok"] = luma > 16
    report["checks"]["sync_streams_final"] = sync_check.check_streams(str(out))
    sync_final = (sync_check.check_ref(str(out), sync_pick[1], sync_pick[0], sync_pick[2], sync_pick[3])
                  if sync_pick else None)
    sync_skipped = sync_pick is None
    report["checks"]["sync_content_final"] = sync_final or "skipped (needs a normal-speed video segment >= 4 s)"
    flash_rep = flash_check.measure(str(out))
    report["checks"]["flash"] = flash_rep
    report["duration_s"] = round(total, 3)
    report["captions"] = [{"t": round(w["t"], 2), "w": w["w"]} for w in out_words]
    warnings = list(pf_warn)
    if sync_skipped:
        warnings.append("content-sync was skipped (needs a normal-speed video segment of at least 4 s). This is not a pass.")
    if flash_rep.get("warn"):
        warnings.append("flash_check found a bright flash (the picture jumps brighter and falls back, e.g. a camera flash) at "
                        + ", ".join(f"{j['t']} s" for j in flash_rep.get("jumps", [])[:6])
                        + ". Cut around it for brain-injury-safe channels.")
    if flash_rep.get("fail"):
        warnings.append("flash_check found a strobe: 3 or more flashes or dips in one second. Cut it out; this is never a pass.")
    if flash_rep.get("dips"):
        # v2.12: brief dips to dark (respawn, WASTED, a camera cut) are normal in games. Info only, never a WARN.
        report.setdefault("notes", []).append(
            f"info: {len(flash_rep['dips'])} brief dark dip(s) at "
            + ", ".join(f"{d['t']} s" for d in flash_rep["dips"][:8])
            + " (respawn, WASTED, camera cut or similar). Not a flash and not a warning. Look at them once: "
            "if one is a glitch rather than the game, trim it.")
    report["warnings"] = warnings
    core = (report["checks"]["first_frame_ok"] and report["checks"]["sync_streams_final"]["pass"]
            and lrep["pass"])
    if not sync_skipped:
        core = core and bool(sync_res and sync_res["pass"] and sync_final and sync_final["pass"])
    ok, status = flash_check.overall_status(bool(core), flash_rep, sync_skipped)
    report["pass"] = ok
    Path(str(out) + ".report.json").write_text(json.dumps(report, indent=2, default=str))
    import shutil
    if ok and not os.environ.get("KEEP_WORK"):
        shutil.rmtree(work, ignore_errors=True)
    print(status + f": {out} ({total:.1f} s). Report: {out}.report.json")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
