#!/usr/bin/env python3
"""Render a finished vertical Short from a JSON cut list. Low memory, self-checking.

  python3 tools/render_short.py cutlist.json [--look NAME] [--no-captions] [--no-job]   NAME = house|neon|pixel|luxe|hazard|pastel (PBE) or a team look: newsprint|clunker|odometer|dashcam|rovers|news|vhs|redline|noir|diner|deepsea|terminal (ids in looks/menu.md)

What it does (so the agent doesn't write glue code):
  0. (v2.10) Runs tools/preflight.py first and refuses to render if anything is wrong: no job sheet
     (or no story spine), a missing or empty words file, a time outside its pull, a missing brand,
     tag, sound or outro file. Each error names its fix. --no-captions = no captions ON PURPOSE;
     --no-job = a one-off test without a job sheet. Both are noted in the report.
     Channel word fixes in brand/word_fixes.json (tools/wordfix.py) are applied to every caption.
  1. Renders each segment as its own small chunk (accurate seek, re-encoded): gameplay
     window -> 1080x1450 on top, the creator's brand band underneath (brand/band_frame...),
     optional 0.5x replay with a 1.15x punch-in. One chunk at a time = low memory.
  2. Joins the chunks, then runs the sync check against the source on a normal-speed stretch.
  3. Draws captions frame by frame, streaming (one frame in memory at a time): the hook is
     fully visible on frame 1; spoken words appear word by word, auto-fitted and line-broken
     inside the 840 px safe box; punch words get the brand accent; REPLAY label on replays.
     v2.12: words are placed by overlap with kept footage, so a trim never drops a word that is still
     heard; a caption check then stops the render if any heard word is missing (report: caption_check).
  4. Mixes the sound effects, ducks game audio in the opening until the first spoken word,
     then runs loudness_check fix (transient guard + -16 LUFS default).
  5. Final checks: first frame not black, streams in sync, loudness flags, content sync,
     and a flash/strobe check. A skipped content-sync is a WARN, not a PASS.
     Writes <out>.report.json. Exit 0 only if every check passes.

Cut list (times in SOURCE seconds unless noted; see templates/cutlist_example.json):
{
  "source": "work/raw.mp4",          # a pull that passed pull_window.py
  "brand": "brand",                  # folder from make_brand_kit.py (band_frame + kit.json)
  "words": "work/words.json",        # transcript words [{"start","end","w"}] in pull time, or VOD time + pull_start
  "pull_start": 1290,                # optional: VOD seconds of this pull's t=0 (auto-shifts word times)
  "mask_captions": true,             # default: mask mild swearing in captions (audio is unchanged)
  "word_fixes": {"wrong": "right"},  # fix names/slang by hand (these win over automatic masking)
  "punch_words": ["every", "car"],   # words that get the accent colour (case-insensitive)
  "hook": {"text": "EVERY CAR FLIPS.", "until": 3.4},     # output seconds
  "window": {"w": 760, "h": 1020, "y": 60},                # gameplay window in the source. Leave it out to fit the default to the source size (1080p: 760x1020 at y=60; 720p: 506x680 at y=40)
  "segments": [
    {"in": 14.5, "out": 21.5, "x": [[14.5, 520], [21.5, 400]]},   # x = keyframes [[t, x], ...] or a number
    {"in": 16.6, "out": 18.6, "speed": 0.5, "punch": true, "label": "REPLAY", "x": 470, "game_db": -6}
  ],
  "sounds": [{"file": "sounds/wav/PBE_08_car-crash.wav", "at": 3.4, "db": -12}],   # at = output seconds
  "tag": {"file": "brand/tag_tiktok.png", "from": 3.6},    # optional handle tag
  "top_strip": true,                 # default: the tag and the thread label sit in a solid strip ABOVE the gameplay
                                     #   (the game window moves down, nothing covers the picture); false = old in-picture tag
  "loudness_target": -16,
  "look": "house",                   # optional built-in look (see tools/looks.py); --look on the command line wins
  "outro": {"file": "brand/endscreen_9x16.png", "dur": 1.5},   # optional (v2.9.2), OFF by default: a card
                                     #   (png/jpg, 0.25 s fade in) or a clip (mp4; "db" sets its level). See the Shorts skill, 9.2.3
  "blur": "work/blur.json",          # optional (v2.9.2): opaque tracked blur over private parts, from tools/blur_privates.py
  "caption_y": "low",                # optional: caption block centre, px from the top of the game window, or "low" / "high"; segments may set their own (move captions off faces)
  "out": "final/my_short.mp4"
}
Paths are relative to the cut list's folder. The pack root is found automatically for sounds/.

Mini-arc Shorts (v2.7; see the Shorts skill, section 3, and templates/cutlist_miniarc_example.json):
  "type": "mini_arc",                # "single" (default) or "mini_arc": 2 to 4 beats on ONE thread
  "thread": {"text": "EVERY BANK JOB PAID NOTHING", "from": 2.6},   # 1-line thread label, shown from
                                     #   "from" (default: when the hook ends) to the end; hidden under a REPLAY label
  Each segment is one beat. A beat may come from a different pull: give it its own
  "source" (and "words" / "pull_start" for that pull). Beats without "source" use the top-level one.
  The tool warns (it does not fail) if a mini-arc has fewer than 2 or more than 4 beats,
  a beat far outside 3 to 10 s, no thread label, or a total over 60 s.
"""
import json, math, os, re, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent
PACK = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import captions as C                     # noqa: E402
import looks as LK                        # noqa: E402
from media import probe, media_duration, prepare_transcript_words, fit_window  # noqa: E402
from media import place_words, missing_caption_words, lost_words_error  # noqa: E402
import sync_check, loudness_check, flash_check  # noqa: E402
import blur_privates as BL                # noqa: E402
import preflight as PF                    # noqa: E402
import wordfix as WF                      # noqa: E402

W, H, WIN_H = 1080, 1920, 1450


def resolve(base, p):
    if p is None:
        return None
    q = Path(p)
    if q.is_absolute():
        return str(q)
    for root in (base, PACK):
        if (root / q).exists():
            return str(root / q)
    return str(base / q)


def x_expr(x, t0, maxx):
    """crop x as an ffmpeg expression in t (chunk time starts at 0 = source t0)."""
    if isinstance(x, (int, float)):
        return str(int(min(max(0, x), maxx)))
    keys = [(float(t) - t0, min(max(0, float(v)), maxx)) for t, v in x]
    keys.sort()
    expr = f"{keys[-1][1]:.1f}"
    for (ta, xa), (tb, xb) in reversed(list(zip(keys, keys[1:]))):
        expr = f"if(lt(t,{tb:.3f}),{xa:.1f}+({xb - xa:.1f})*(t-{ta:.3f})/{max(tb - ta, 1e-3):.3f},{expr})"
    return f"if(lt(t,{keys[0][0]:.3f}),{keys[0][1]:.1f},{expr})"


def snap_to_frame(src, t):
    """Time (from file start) of the first source frame at or after t. Starting a chunk exactly
    on a real frame keeps picture and sound together to the sample (no up-to-one-frame slip)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-read_intervals", f"{max(0, t - 2):.3f}%{t + 2:.3f}",
                        "-show_entries", "frame=pts_time:format=start_time", "-of", "json", src],
                       capture_output=True, text=True)
    js = json.loads(r.stdout or "{}")
    st = float(js.get("format", {}).get("start_time", 0) or 0)
    pts = sorted(float(f["pts_time"]) - st for f in js.get("frames", []) if f.get("pts_time") not in (None, "N/A"))
    after = [p for p in pts if p >= t - 0.0005]
    return after[0] if after else t


def render_chunk(src, seg, win, band, fps, out, sw, game_y=0, win_h=WIN_H, blur=None):
    t0, t1 = float(seg["in"]), float(seg["out"])
    shift = snap_to_frame(src, t0) - 0.0005 - t0   # a hair before the frame so -ss can't skip it
    t0, t1 = t0 + shift, t1 + shift
    speed = float(seg.get("speed", 1.0))
    w, h, y = win["w"], win["h"], win.get("y", 60)
    maxx = sw - w
    xe = x_expr(seg.get("x", (sw - w) / 2), t0, maxx)
    if seg.get("punch"):
        pw, ph = int(round(w / 1.15)), int(round(h / 1.15))
        crop = f"crop={pw}:{ph}:'({xe})+{(w - pw) // 2}':{y + (h - ph) // 2}"
    else:
        crop = f"crop={w}:{h}:'{xe}':{y}"
    # v2.9.2: opaque tracked blur over private parts (blur_privates.py), burned in on the
    # full source frame BEFORE the crop, so it follows pans, punch-ins, replays and slow-mo.
    pre, n_blur = BL.filter_chain(blur or [], t0, t1, "0:v", "srcb")
    head = f"{pre};[srcb]" if n_blur else "[0:v]"
    vf = (f"{head}{crop},scale={W}:{win_h}:flags=lanczos,unsharp=5:5:0.5:5:5:0,setsar=1,"
          f"setpts=(PTS-STARTPTS)/{speed},pad={W}:{H}:0:{game_y}:black[g];[1:v]format=rgba[b];"
          f"[g][b]overlay=0:0:format=auto,fps={fps},format=yuv420p[v]")
    gdb = float(seg.get("game_db", 0.0))
    af = f"[0:a]asetpts=PTS-STARTPTS,aresample=48000"
    if abs(speed - 1.0) > 1e-6:
        af += f",atempo={speed}"
    # Snap the chunk to whole frames and make the audio EXACTLY that long (pad/trim),
    # so joined chunks never leave tiny audio gaps that add up to drift.
    nfr = max(1, int(round((t1 - t0) / speed * fps)))
    dur_out = nfr / fps
    af += f",volume={gdb}dB,apad,atrim=end={dur_out:.6f}[a]"
    # -t dur_out on the OUTPUT so ffmpeg does not stop at the last video frame and
    # cut the padded audio short (that slip added up across chunks). Use .mov, not
    # .mkv: Matroska only stores audio times to the millisecond, which hid the slip.
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{t0:.4f}", "-t", f"{t1 - t0:.4f}", "-i", src,
           "-loop", "1", "-i", band, "-filter_complex", vf + ";" + af, "-map", "[v]", "-map", "[a]",
           "-frames:v", str(nfr), "-t", f"{dur_out:.6f}",
           "-c:v", "libx264", "-crf", "14", "-preset", "veryfast",
           "-c:a", "pcm_s16le", "-ac", "2", out]
    subprocess.run(cmd, check=True)
    # ffmpeg often stops when the last video frame is written and cuts the padded
    # audio short by a few milliseconds. Remux and pad to the exact picture length
    # so the slip cannot add up across chunks.
    pad = out + ".pad.mov"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-c:v", "copy",
                    "-af", f"apad,atrim=end={dur_out:.6f}", "-c:a", "pcm_s16le",
                    "-t", f"{dur_out:.6f}", pad], check=True)
    os.replace(pad, out)
    return dur_out


def norm(wd):
    return re.sub(r"[^\w']", "", wd).lower()


def paginate_look(out, style):
    """Built-in looks: split each run (between pauses > 0.7 s, segment ends and sentence ends) into the
    fewest pages that fit 2 lines in the look's font, breaking where the speaker pauses (or at a comma)
    and keeping pages balanced, so no word is left alone on a page."""
    runs, cur = [], []
    for it in out:
        if cur and (it["t"] - cur[-1]["end"] > 0.7 or it["seg_end"] != cur[-1]["seg_end"]
                    or re.search(r"[.?!]$", cur[-1]["w"])):
            runs.append(cur); cur = []
        cur.append(it)
    if cur:
        runs.append(cur)
    pages = []
    for run in runs:
        n = len(run)
        fits = {}

        def ok(i, j):
            if (i, j) not in fits:
                fits[(i, j)] = j - i == 1 or style.fits([{"w": x["w"], "punch": x["punch"]} for x in run[i:j]])
            return fits[(i, j)]

        def gap(i):   # how good a page break before word i is
            g = max(0.0, run[i]["t"] - run[i - 1]["end"])
            return g + (0.3 if re.search(r"[,;:]$", run[i - 1]["w"]) else 0.0)
        best = {0: (0, 0.0, 0.0, None)}
        for j in range(1, n + 1):
            for i in range(j):
                if i in best and ok(i, j):
                    k, gs, sq, _ = best[i]
                    cand = (k + 1, gs - (gap(i) if i > 0 else 0.0), sq + (j - i) ** 2, i)
                    if j not in best or cand[:3] < best[j][:3]:
                        best[j] = cand
        cuts, j = [], n
        while j > 0:
            i = best[j][3]; cuts.append((i, j)); j = i
        for i, j in reversed(cuts):
            pages.append(run[i:j])
    return pages


APPLIED = {}   # word fixes used in this render (for the report)


CAPTION_CHECK = {}   # v2.12: what the caption self-check found (for the report)


def caption_spans(words, segs):
    """The captioned segments as spans for media.place_words (normal speed, captions not turned off)."""
    per_seg = bool(words) and isinstance(words[0], list)
    spans = []
    for i, seg in enumerate(segs):
        if abs(float(seg.get("speed", 1.0)) - 1) > 1e-6 or seg.get("no_captions"):
            continue
        wl = words[i] if per_seg else words
        if not wl:
            continue
        spans.append({"i": i, "a": float(seg["in"]), "b": float(seg["out"]), "words": wl, "shift": 0.0,
                      "group": id(wl)})
    return spans


def build_captions(words, segs, seg_starts, fixes, punch, accent, mask=True, style=None):
    """Map source words into output time (normal-speed segments only) and group into pages.
    words is one list for every segment, or (mini-arcs from several pulls) one list per segment.
    v2.12: words are placed by overlap with kept footage (media.place_words), so trimming frames never
    drops a word that is still heard; then a self-check stops the render if any heard word is missing."""
    out = []
    spans = caption_spans(words, segs)
    placed, cut = place_words(spans)
    by_i = {sp["i"]: sp for sp in spans}
    shown, retimed = set(), []
    for pw in placed:
        i = pw["i"]
        s0, sp = seg_starts[i], by_i[i]
        a, b = sp["a"], sp["b"]
        txt, hit = WF.apply(pw["w"], fixes)
        if hit:
            APPLIED[norm(pw["w"])] = APPLIED.get(norm(pw["w"]), 0) + 1
        if mask:
            txt = C.mask_swear_token(txt)
        shown.add((sp["group"], pw["k"]))     # on screen, or removed on purpose by a word fix / punctuation
        if not norm(txt):
            continue
        it = {"w": txt, "t": s0 + (pw["start"] - a), "end": s0 + (pw["end"] - a),
              "seg_end": s0 + (b - a), "punch": norm(txt) in punch, "_k": pw["k"], "_seg": i}
        out.append(it)
        if pw["retimed"]:
            retimed.append({"w": txt, "said_at_src": round(pw["src_start"], 3), "shown_at": round(it["t"], 2),
                            "why": pw["retimed"]})
    miss = missing_caption_words(spans, shown)
    CAPTION_CHECK.clear()
    CAPTION_CHECK.update({"pass": not miss, "words_heard": len(placed),
                          "words_shown": len(out), "retimed": retimed, "missing": miss,
                          "cut_on_purpose": [c["w"] for c in cut][:40]})
    if miss:
        raise SystemExit(lost_words_error(miss, "Short"))
    out.sort(key=lambda x: (x["_seg"], x["t"], x["_k"]))
    # same words, same order: inside each segment the captions read in transcript order
    for x, y in zip(out, out[1:]):
        if x["_seg"] == y["_seg"] and y["_k"] < x["_k"]:
            CAPTION_CHECK["pass"] = False
            raise SystemExit(f"ERROR: caption check failed: \"{y['w']}\" would show before \"{x['w']}\" although it "
                             f"was said after it. Nothing was finished. Report this as a pack bug with the cut list.")
    # pages: break on pauses > 0.7 s, segment ends, sentence ends, or > 2 lines
    pages, cur = [], []
    if style is not None:
        pages = paginate_look(out, style)
        out_iter = []
    else:
        out_iter = out
    for it in out_iter:
        if cur and (it["t"] - cur[-1]["end"] > 0.7 or it["seg_end"] != cur[-1]["seg_end"]
                    or re.search(r"[.?!]$", cur[-1]["w"])):
            pages.append(cur); cur = []
        trial = cur + [it]
        try:
            C.break_lines([{"w": x["w"], "punch": x["punch"]} for x in trial], max_lines=2)
            cur = trial
        except ValueError:
            pages.append(cur); cur = [it]
    if cur:
        pages.append(cur)
    for i, pg in enumerate(pages):
        nxt = pages[i + 1][0]["t"] if i + 1 < len(pages) else 1e9
        pg_end = min(pg[-1]["end"] + 0.6, nxt - 0.02, pg[-1]["seg_end"])
        if style is not None:
            pages[i] = {"words": pg, "end": pg_end}
            continue
        lines = C.break_lines([{"w": x["w"], "punch": x["punch"], "_i": k} for k, x in enumerate(pg)])
        masters = []
        for ln in lines:
            row = []
            for it in ln:
                p = pg[it["_i"]]
                if p["punch"]:
                    txt, sz, wt, style_n, stroke = p["w"].upper(), 100, 900, accent, 4.5
                else:
                    txt, sz, wt, style_n, stroke = p["w"], 62, 800, "white", 3.8
                while C.text_width(txt, sz, wt) > C.SAFE_W and sz > 40:
                    sz -= 2
                m = C.make_text_master_4x(txt, sz, wt, style_n, stroke_1x=stroke)
                row.append((p, m))
            masters.append(row)
        pg_info = {"rows": masters, "end": pg_end}
        pages[i] = pg_info
    return out, pages


def first_frame_ok(path, game_y=0, win_h=WIN_H):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-frames:v", "1", "-vf", f"crop={W}:{win_h}:0:{game_y},scale=108:145,format=gray",
                          "-f", "rawvideo", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8)
    return float(a.mean()) if len(a) else 0.0


def seg_caption_y(segs, seg_starts, t, default):
    """caption_y for output time t: the segment's own value, else the cut list's, else the look default."""
    for s, s0 in zip(segs, seg_starts):
        d = (float(s["out"]) - float(s["in"])) / float(s.get("speed", 1))
        if s0 <= t < s0 + d and s.get("caption_y") is not None:
            return s["caption_y"]
    return default


def caption_cy(val, style, game_y, house_default=1060):
    """Turn a caption_y value into a frame y. Numbers are px from the top of the game window;
    "low" = lower middle of the game (the house height), "high" = the look's signature height."""
    if val is None:
        return None if style is not None else house_default
    if isinstance(val, str):
        v = val.strip().lower()
        if v == "low":
            return (style.cy_low if style is not None else house_default)
        if v == "high":
            return (style.cy_default if style is not None else 520)
        val = float(v)
    return float(val) + game_y


def clamp_to_safe(style, lay, words, game_y):
    """Shift a laid-out page so the whole block stays inside the safe box (and below a top header)."""
    top_min = max(C.SAFE_Y0, game_y + 30)
    if lay["top"] < top_min:
        return style.layout(words, cy=(lay["top"] + lay["bottom"]) / 2 + (top_min - lay["top"]))
    if lay["bottom"] > C.SAFE_Y1:
        return style.layout(words, cy=(lay["top"] + lay["bottom"]) / 2 - (lay["bottom"] - C.SAFE_Y1))
    return lay


# Top strip (v2.7): the handle tag and the mini-arc thread label sit in a solid strip ABOVE the
# gameplay instead of on top of it. The game window moves down by the strip height and the source
# crop gets shorter by the same factor (same zoom, same width), so nothing is covered.
STRIP_COLORS = {"neon": ("#0E0530", "#FF2BD6"), "pixel": ("#16303D", "#FF7A1A"), "luxe": ("#4A0F23", "#E8C566"),
                "hazard": ("#0F0F0F", "#FFD400"), "pastel": ("#5B2A86", "#FF9EC7")}
STRIP_TEXT_W = 700          # centred on the safe-box centre: clear of the phone's back arrow and top-right icons
TAG_H = 108


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def strip_plan(look, game_y, has_tag, has_thread):
    """Strip height and rows. Non-pixel looks: strip at the very top (y 0). Pixel: the header band
    already shows the @handle, so the strip holds only the thread label, just under the header."""
    if look == "pixel":
        return dict(h=110 if has_thread else 0, tag_y=None, thread_cy=game_y + 52, draw_tag=False)
    if has_tag and has_thread:
        return dict(h=270, tag_y=50, thread_cy=208, draw_tag=True)
    if has_tag:
        return dict(h=190, tag_y=50, thread_cy=None, draw_tag=True)
    if has_thread:
        return dict(h=150, tag_y=None, thread_cy=78, draw_tag=False)
    return dict(h=0, tag_y=None, thread_cy=None, draw_tag=has_tag)


def make_strip(h, dark, accent):
    im = Image.new("RGBA", (W, h), hexrgb(dark) + (255,))
    px = np.array(im)
    g = np.linspace(1.10, 0.85, h)[:, None, None]          # soft vertical shade
    px[:, :, :3] = np.clip(px[:, :, :3] * g, 0, 255).astype(np.uint8)
    px[h - 8:h, :, :3] = hexrgb(accent)                     # accent rule along the bottom edge
    return Image.fromarray(px, "RGBA")


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Render a finished vertical Short from a cut list.")
    ap.add_argument("cutlist")
    ap.add_argument("--look", help="look: " + ", ".join(LK.LOOKS) + " (default: cut list 'look', kit.json 'look', else house)")
    ap.add_argument("--no-captions", action="store_true",
                    help="render with no captions ON PURPOSE (v2.10: a missing words file is otherwise an error)")
    ap.add_argument("--no-job", action="store_true", help="render without a job sheet on purpose (one-off test)")
    args = ap.parse_args()
    cl_path = Path(args.cutlist).resolve()
    base = cl_path.parent
    # v2.10: preflight first. Any missing words file, bad time or missing brand file stops here, loudly.
    pf_warn, pf_info = PF.run_or_exit(cl_path, no_captions=args.no_captions, no_job=args.no_job)
    cl = json.loads(cl_path.read_text())
    captions_off = bool(args.no_captions or cl.get("captions") is False)
    src = resolve(base, cl["source"])
    seg_src = [resolve(base, s["source"]) if s.get("source") else src for s in cl["segments"]]
    brand = Path(resolve(base, cl.get("brand", "brand")))
    band = str(brand / "band_frame_1080x1920.png")
    kit = json.loads((brand / "kit.json").read_text()) if (brand / "kit.json").exists() else {}
    look = LK.resolve_look(args.look or cl.get("look") or kit.get("look") or "house")
    game_y, style = 0, None
    accent = tuple(kit.get("caption_accent_gradient", [])) or "gold"
    out = Path(resolve(base, cl["out"])); out.parent.mkdir(parents=True, exist_ok=True)
    pr = probe(src)
    fps = cl.get("fps") or round(pr["v"]["fps"], 3)
    sw = pr["v"]["width"]
    if not cl.get("window") or cl.get("window") == "auto":
        cl["window"] = fit_window(sw, pr["v"]["height"])      # default crop fitted to the source size
        print(f"crop fitted to the {sw}x{pr['v']['height']} source: {cl['window']}")
    probes = {src: pr}
    for sp in seg_src:
        if sp not in probes:
            probes[sp] = probe(sp)
            if probes[sp]["v"]["height"] != pr["v"]["height"]:
                raise SystemExit(f"ERROR: {sp} is {probes[sp]['v']['width']}x{probes[sp]['v']['height']}, but the main source is "
                                 f"{sw}x{pr['v']['height']}. Pull every beat at the same resolution.")
    work = Path(tempfile.mkdtemp(prefix="render_", dir=str(out.parent)))
    report = {"source": src, "out": str(out), "look": look, "checks": {}, "preflight": {"pass": True, "warnings": pf_warn},
              "captions_off_on_purpose": captions_off}
    if look != "house":
        ov, geom, style = LK.build(look, LK.brand_from_kit(brand))
        game_y = geom["game_y"]
        band = str(work / f"look_{look}_frame.png")
        ov.save(band)
    tag = cl.get("tag")
    thread = cl.get("thread")
    if isinstance(thread, str):
        thread = {"text": thread}
    use_strip = bool(cl.get("top_strip", True)) and bool(tag or thread)
    plan = strip_plan(look, game_y, bool(tag), bool(thread)) if use_strip else dict(h=0, draw_tag=bool(tag))
    strip_h = plan["h"]
    head_y = game_y                 # top of the strip (0, or under the pixel header)
    eff_y = game_y + strip_h        # top of the gameplay picture
    win_h = WIN_H - strip_h
    win = dict(cl["window"])
    if strip_h:
        h0 = int(win["h"]); h2 = int(round(h0 * win_h / WIN_H / 2) * 2)
        win["h"] = h2
        win["y"] = int(win.get("y", 60)) + (h0 - h2) // 2
        report["layout"] = {"top_strip_px": [head_y, eff_y], "game_window_px": [eff_y, eff_y + win_h],
                            "source_crop_h": h2, "source_crop_y": win["y"]}

    # 0) blur (v2.9.2): "blur": "work/blur.json" (from blur_privates.py), or a list of them
    blur_by_src = {}
    bl_specs = cl.get("blur") or []
    if not isinstance(bl_specs, list) or (bl_specs and isinstance(bl_specs[0], dict) and "samples" in bl_specs[0]):
        bl_specs = [bl_specs]
    for spec in bl_specs:
        bsrc = src
        if isinstance(spec, str):
            bj = json.loads(Path(resolve(base, spec)).read_text())
            if bj.get("source"):
                cand = resolve(base, bj["source"])
                bsrc = cand if os.path.exists(cand) else bsrc
            tracks = bj.get("tracks", [])
        else:
            tracks = BL.load_blur(spec)
        blur_by_src.setdefault(os.path.realpath(bsrc), []).extend(tracks)
    n_tracks = sum(len(v) for v in blur_by_src.values())
    if n_tracks:
        report["blur_tracks"] = n_tracks
        print(f"blur: {n_tracks} track(s) burned in (opaque)")

    # 1) chunks
    seg_starts, t = [], 0.0
    chunk_files = []
    for i, seg in enumerate(cl["segments"]):
        seg_starts.append(t)
        f = str(work / f"chunk_{i:02d}.mov")
        t += render_chunk(seg_src[i], seg, win, band, fps, f, probes[seg_src[i]]["v"]["width"], eff_y, win_h,
                          blur=blur_by_src.get(os.path.realpath(seg_src[i])))
        chunk_files.append(f)
    total = t
    intro_spec = cl.get("intro")
    intro_path, intro_dur = None, 0.0
    if intro_spec:
        if isinstance(intro_spec, str):
            intro_spec = {"file": intro_spec}
        intro_path = resolve(base, intro_spec["file"])
        if not Path(intro_path).exists():
            raise SystemExit(f"ERROR: intro file not found: {intro_path}")
        from media import media_duration as _md
        intro_dur = float(intro_spec.get("dur") or _md(intro_path))
        seg_starts = [s + intro_dur for s in seg_starts]
        if cl.get("hook") and "until" in cl["hook"]:
            cl["hook"]["until"] = float(cl["hook"]["until"]) + intro_dur
        if cl.get("tag") and "from" in cl["tag"]:
            cl["tag"]["from"] = float(cl["tag"].get("from") or 0) + intro_dur
        for s in cl.get("sounds") or []:
            s["at"] = float(s.get("at") or 0) + intro_dur
        report["intro"] = {"file": intro_path, "dur_s": round(intro_dur, 3)}
    lst = work / "chunks.txt"
    lst.write_text("".join(f"file '{f}'\n" for f in chunk_files))
    basef = str(work / "base.mov")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", basef], check=True)

    # 2) sync check on the base (before captions) against the source
    # the last normal-speed, fixed-x segment of at least 4 s (a mini-arc can pan in one beat and hold in another)
    normal = [(s, s0, sp) for s, s0, sp in zip(cl["segments"], seg_starts, seg_src) if abs(float(s.get("speed", 1)) - 1) < 1e-6
              and not s.get("punch") and float(s["out"]) - float(s["in"]) >= 4.0
              and isinstance(s.get("x", 0), (int, float))]
    sync_res = None
    sync_args = None
    sync_ref = src
    if normal:
        seg, s0, sync_ref = normal[-1]
        x0 = seg.get("x", (probes[sync_ref]["v"]["width"] - cl["window"]["w"]) / 2)
        ln = min(6.0, float(seg["out"]) - float(seg["in"]) - 0.5)
        sync_args = (s0 + 0.2, float(seg["in"]) + 0.2, ln, dict(
            fcrop=f"{W}:{win_h}:0:{eff_y}",
            rcrop=f"{win['w']}:{win['h']}:{int(x0)}:{win.get('y', 60)}"))
        sync_res = sync_check.check_ref(basef, sync_ref, *sync_args[:3], **sync_args[3])
    report["checks"]["sync_content_base"] = sync_res or "skipped (needs a fixed-x normal-speed segment >= 4 s)"

    # 3) captions, streamed frame by frame
    words = json.loads(Path(resolve(base, cl["words"])).read_text()) if (cl.get("words") and not captions_off) else []
    pull_start = cl.get("pull_start", cl.get("source_start", cl.get("vod_start")))
    pull_dur = (pr.get("duration") or 0) or media_duration(src)
    if captions_off:
        words = []
    elif any(s.get("source") or s.get("words") for s in cl["segments"]):
        # beats from several pulls: each segment gets the words of its own pull
        per, cache = [], {}
        for s, sp in zip(cl["segments"], seg_src):
            # a beat from another pull uses the top-level words only when it gives its own pull_start
            # (words in VOD seconds); pull-time words from the main pull would land on the wrong beat
            wf = s.get("words") or (cl.get("words") if (sp == src or s.get("pull_start") is not None) else None)
            ps = s.get("pull_start", pull_start if sp == src else None)
            if not wf:
                if not s.get("no_captions"):     # preflight stops this case; never a quiet note again
                    raise SystemExit(f"ERROR: no captions for the beat from {sp}: give it \"words\" or a \"pull_start\" "
                                     f"(VOD seconds of that pull's t=0), or \"no_captions\": true on purpose.")
                per.append([]); continue
            key = (wf, sp, ps)
            if key not in cache:
                raw = json.loads(Path(resolve(base, wf)).read_text())
                dur = (probes[sp].get("duration") or 0) or media_duration(sp)
                cache[key] = prepare_transcript_words(raw, dur, ps, None)
            per.append(cache[key])
        words = per if any(per) else []
    elif words:
        ranges = [(float(s["in"]), float(s["out"])) for s in cl["segments"]]
        words = prepare_transcript_words(words, pull_dur, pull_start, ranges)
    punch = {norm(p) for p in cl.get("punch_words", [])}
    mask = bool(cl.get("mask_captions", True))
    fixes = WF.load(brand, cl.get("word_fixes") or {})     # v2.10: channel fixes (brand/word_fixes.json) + this cut list's
    out_words, pages = build_captions(words, cl["segments"], seg_starts, fixes, punch, accent, mask=mask, style=style)
    report["word_fixes_applied"] = dict(APPLIED)
    report["caption_check"] = dict(CAPTION_CHECK) if not captions_off else "captions off on purpose"
    if not captions_off and not out_words:
        raise SystemExit("ERROR: no caption words made it into the Short (all beats are replays, or no words fit). "
                         "Nothing was finished. Check the segments, or use --no-captions on purpose.")
    hook = cl.get("hook")
    hook_m = C.make_hook(hook["text"], accent) if (hook and style is None) else None
    cap_default = cl.get("caption_y")
    cap_boxes = []
    if style is not None:
        # built-in look: lay out every page once; states (n words visible) are drawn on demand and cached
        for pg in pages:
            cy = caption_cy(seg_caption_y(cl["segments"], seg_starts, pg["words"][0]["t"], cap_default), style, eff_y)
            pg["lay"] = clamp_to_safe(style, style.layout(pg["words"], cy=cy), pg["words"], eff_y)
            pg["cache"] = {}
            lay = pg["lay"]
            cap_boxes.append({"t0": round(pg["words"][0]["t"], 2), "t1": round(pg["end"], 2),
                              "box": [int(min(l["x0"] for l in lay["lines"])), int(lay["top"]),
                                      int(max(l["x0"] + l["w"] for l in lay["lines"])), int(lay["bottom"])]})
        hook_lay = None
        if hook:
            hw = [{"w": x, "punch": norm(x) in punch} for x in hook["text"].split()]
            if not any(h["punch"] for h in hw):
                hw[-1]["punch"] = True
            first_cap = pages[0]["lay"] if pages else None
            hook_lay = LK.place_extra(style, first_cap, hw, eff_y)
            hook_img = style.render(hook_lay, len(hw))
        label_imgs = []
        for seg, s0 in zip(cl["segments"], seg_starts):
            if seg.get("label"):
                d = (float(seg["out"]) - float(seg["in"])) / float(seg.get("speed", 1))
                ll = LK.place_extra(style, None, [{"w": seg["label"], "punch": True}], eff_y)
                label_imgs.append((s0, s0 + d, style.render(ll, 1)))

    def page_state(pg, nvis):
        if nvis not in pg["cache"]:
            pg["cache"] = {k: v for k, v in pg["cache"].items() if k >= nvis - 1}
            pg["cache"][nvis] = style.render(pg["lay"], nvis)
        return pg["cache"][nvis]
    tag_im = Image.open(resolve(base, tag["file"])).convert("RGBA") if tag else None
    labels = []
    for seg, s0 in zip(cl["segments"], seg_starts):
        if seg.get("label") and style is None:
            d = (float(seg["out"]) - float(seg["in"])) / float(seg.get("speed", 1))
            labels.append((s0, s0 + d, C.make_text_master_4x(seg["label"].upper(), 64, 900, accent, stroke_1x=4.0)))
    # mini-arc thread label: one line, from the end of the hook to the end of the Short
    thread_from = float(thread.get("from", hook["until"] if hook else 0.0)) if thread else None
    label_spans = [(s0, s0 + (float(s["out"]) - float(s["in"])) / float(s.get("speed", 1)))
                   for s, s0 in zip(cl["segments"], seg_starts) if s.get("label")]
    thread_m = None
    strip_im = None
    if strip_h:
        dark, acc = STRIP_COLORS.get(look) or (kit.get("colors", {}).get("dark", "#111111"), kit.get("colors", {}).get("accent", "#D4A44A"))
        strip_im = make_strip(strip_h, dark, acc)
        if tag_im is not None and tag_im.height != TAG_H:
            tag_im = tag_im.resize((max(1, round(tag_im.width * TAG_H / tag_im.height)), TAG_H), Image.LANCZOS)
        if tag_im is not None and tag_im.width > STRIP_TEXT_W:
            tag_im = tag_im.resize((STRIP_TEXT_W, max(1, round(tag_im.height * STRIP_TEXT_W / tag_im.width))), Image.LANCZOS)
    if tag_im is not None and not plan["draw_tag"]:
        report.setdefault("notes", []).append(f"look '{look}': the header already shows the handle, so the tag file is not drawn")
    thread_cy = 430
    if strip_h and thread:
        thread_cy = plan["thread_cy"]
    elif tag_im is not None:   # sit just under the handle tag so the two never touch
        thread_cy = max(430, max(300, game_y + 40) + tag_im.height + 44)
    if thread:
        ttxt = thread["text"].upper()
        size = C.fit_size(ttxt, max_w=(STRIP_TEXT_W if strip_h else C.SAFE_W), max_size=(56 if strip_h else 60), min_size=30)
        # one small line in every look (white, dark outline) so it never competes with the captions
        thread_m = C.make_text_master_4x(ttxt, size, 900, "white", stroke_1x=3.6)
        half = size * 0.75
        def clear(cy):
            return all(bx["box"][3] < cy - half - 12 or bx["box"][1] > cy + half + 12 for bx in cap_boxes)
        if not strip_h and not clear(thread_cy):
            # looks with high captions (neon, luxe, hazard): use the bottom of the safe box instead
            low = C.SAFE_Y1 - half - 8
            thread_cy = low if clear(low) else thread_cy
            if not clear(thread_cy):
                report.setdefault("notes", []).append("thread label overlaps a caption page; move captions with caption_y")
        report["thread"] = {"text": ttxt, "from": round(thread_from, 2), "y": int(thread_cy)}
    capv = str(work / "captioned.mp4")
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", basef, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "medium",
                            "-pix_fmt", "yuv420p", "-profile:v", "high", capv], stdin=subprocess.PIPE)
    fsz = W * H * 3
    n = 0
    last_rgb = None
    cap_y = 1060
    if intro_path and intro_dur > 0:
        nfi = max(1, int(round(intro_dur * fps)))
        raw = subprocess.Popen(["ffmpeg", "-v", "error", "-i", intro_path, "-t", f"{intro_dur:.3f}", "-vf",
                                f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={fps}",
                                "-frames:v", str(nfi), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                               stdout=subprocess.PIPE)
        got, lastb = 0, bytes(fsz)
        while got < nfi:
            b = raw.stdout.read(fsz)
            if len(b) < fsz:
                break
            enc.stdin.write(b); got += 1; lastb = b
            last_rgb = Image.frombuffer("RGB", (W, H), lastb).copy()
        raw.wait()
        for _ in range(nfi - got):
            enc.stdin.write(lastb)
        n = nfi
    while True:
        buf = dec.stdout.read(fsz)
        if len(buf) < fsz:
            break
        tt = n / fps
        fr = Image.frombuffer("RGB", (W, H), buf).convert("RGBA")
        if strip_im is not None:
            fr.alpha_composite(strip_im, (0, head_y))
        if hook_m and tt < hook["until"]:
            C.draw_hook(fr, hook_m, tt, hook["until"], cy=430)
        for a, b, m in labels:
            if a <= tt < b:
                C.place_word(fr, m, C.SAFE_CX, 330, tt, a, b, pop=True)
        if tag_im is not None and plan["draw_tag"] and tt >= tag.get("from", 0):
            if strip_h:
                fr.alpha_composite(tag_im, (int(C.SAFE_CX - tag_im.width / 2), head_y + plan["tag_y"]))
            else:
                fr.alpha_composite(tag_im, (56, max(300, game_y + 40)))
        if thread and tt >= thread_from and (strip_h or not any(a <= tt < b for a, b in label_spans)):
            C.place_word(fr, thread_m, C.SAFE_CX, thread_cy, tt, thread_from, total + 1.0)
        if style is not None:
            if hook and hook_lay is not None and tt < hook["until"]:
                im, x, y = hook_img; fr.alpha_composite(im, (x, y))
            for a, b, (im, x, y) in label_imgs:
                if a <= tt < b:
                    fr.alpha_composite(im, (x, y))
            for pg in pages:
                ws = pg["words"]
                if ws[0]["t"] - 0.001 <= tt < pg["end"]:
                    nvis = sum(1 for w in ws if w["t"] - 0.001 <= tt)
                    im, x, y = page_state(pg, nvis)
                    age = tt - ws[nvis - 1]["t"]
                    if age < 0.08 and nvis > 1:    # newest word fades in over 80 ms
                        prev, _, _ = page_state(pg, nvis - 1)
                        im = Image.blend(prev, im, max(0.0, age / 0.08) * 0.7 + 0.3)
                    fr.alpha_composite(im, (x, y))
            last_rgb = fr.convert("RGB"); enc.stdin.write(last_rgb.tobytes())
            n += 1
            continue
        for pg in pages:
            first_t = pg["rows"][0][0][0]["t"]
            if first_t - 0.001 <= tt < pg["end"]:
                rows = pg["rows"]
                cy_h = caption_cy(seg_caption_y(cl["segments"], seg_starts, first_t, cap_default), None, 0, cap_y)
                y = cy_h - (len(rows) - 1) * 52
                for row in rows:
                    _, xs = C.layout_line([m for _, m in row])
                    for (p, m), xc in zip(row, xs):
                        C.place_word(fr, m, xc, y, tt, p["t"], pg["end"], pop=p["punch"])
                    y += 104
        last_rgb = fr.convert("RGB"); enc.stdin.write(last_rgb.tobytes())
        n += 1
    # 3b) optional outro (v2.9.2). OFF unless the cut list has "outro". Quick path: only when the
    # creator already ends Shorts on one. Walk-down path: from the outro questions (AGENTS.md).
    outro = cl.get("outro")
    outro_dur, outro_audio = 0.0, None
    if outro:
        if isinstance(outro, str):
            outro = {"file": outro}
        of = resolve(base, outro["file"])
        if not os.path.exists(of):
            raise SystemExit(f"ERROR: outro file not found: {of}")
        is_img = Path(of).suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
        if is_img:
            od = float(outro.get("dur", 1.5))
            card = Image.open(of).convert("RGB")
            sc = max(W / card.width, H / card.height)
            card = card.resize((max(W, round(card.width * sc)), max(H, round(card.height * sc))), Image.Resampling.LANCZOS)
            card = card.crop(((card.width - W) // 2, (card.height - H) // 2, (card.width - W) // 2 + W, (card.height - H) // 2 + H))
            nfo = max(1, int(round(od * fps)))
            fade = max(1, min(nfo, int(round(0.25 * fps))))
            for k in range(nfo):
                im = Image.blend(last_rgb, card, (k + 1) / fade) if (k < fade and last_rgb is not None) else card
                enc.stdin.write(im.tobytes())
        else:
            opr = probe(of)
            od = min(float(outro.get("dur", opr["duration"])), opr["duration"])
            nfo = max(1, int(round(od * fps)))
            raw = subprocess.Popen(["ffmpeg", "-v", "error", "-i", of, "-t", f"{od:.3f}", "-vf",
                                    f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={fps}",
                                    "-frames:v", str(nfo), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
            got, b, lastb = 0, b"", last_rgb.tobytes() if last_rgb is not None else bytes(fsz)
            while got < nfo:
                b = raw.stdout.read(fsz)
                if len(b) < fsz:
                    break
                enc.stdin.write(b); got += 1; lastb = b
            raw.wait()
            for _ in range(nfo - got):      # pad a short clip with its last frame
                enc.stdin.write(lastb)
            if opr["a"]:
                outro_audio = (of, float(outro.get("db", 0.0)))
        outro_dur = nfo / fps
        report["outro"] = {"file": of, "dur_s": round(outro_dur, 3), "kind": "card" if is_img else "clip"}
    # If a sound effect would run past the last picture frame, hold the last frame so its tail isn't cut off.
    from media import media_duration as _md2
    sfx_end = 0.0
    for s in cl.get("sounds") or []:
        sf = resolve(base, s["file"])
        if Path(sf).exists():
            sfx_end = max(sfx_end, float(s.get("at") or 0) + _md2(sf))
    tail_pad = 0.0
    pictured = intro_dur + total + outro_dur
    if sfx_end > pictured + 0.02:
        tail_pad = sfx_end - pictured
        n_pad = max(1, int(round(tail_pad * fps)))
        lastb = last_rgb.tobytes() if last_rgb is not None else bytes(fsz)
        for _ in range(n_pad):
            enc.stdin.write(lastb)
        tail_pad = n_pad / fps
        report["sfx_tail_pad_s"] = round(tail_pad, 3)
        warnings = report.setdefault("warnings", [])
        # warnings list is built later; keep a note here too
        report.setdefault("notes", []).append(
            f"held the last frame {tail_pad:.2f}s so a sound effect could finish instead of being cut off"
        )
    total_av = intro_dur + total + outro_dur + tail_pad
    enc.stdin.close(); enc.wait(); dec.wait()

    # 4) audio: sound effects + opening duck, then loudness fix with the transient guard
    first_word = min([w["t"] for w in out_words], default=99)
    duck_end = min(first_word, 2.0)
    inputs = ["-i", capv, "-i", basef]
    flt = []
    # Rebuild audio times from the samples themselves, then pad/trim to the exact
    # picture length (including a still outro). Do not use async or a 3-decimal -t
    # as the only length control: that let sound and picture drift apart.
    game = "[1:a]asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:st=0:d=0.03"
    if intro_dur > 0:
        ms_i = int(round(intro_dur * 1000))
        game += f",adelay={ms_i}|{ms_i}"
    if duck_end > 0.3:
        game += (f",volume='if(lt(t,{duck_end - 0.2:.3f}),0.55,if(lt(t,{duck_end:.3f}),"
                 f"0.55+0.45*(t-{duck_end - 0.2:.3f})/0.2,1))':eval=frame")
    game += f",apad,atrim=end={total_av:.6f}"
    flt.append(game + "[g]")
    mix = ["[g]"]
    for k, s in enumerate(cl.get("sounds", [])):
        inputs += ["-i", resolve(base, s["file"])]
        ms = int(float(s["at"]) * 1000)
        flt.append(f"[{k + 2}:a]aresample=48000,aformat=channel_layouts=stereo,volume={float(s.get('db', -10))}dB,adelay={ms}|{ms}[s{k}]")
        mix.append(f"[s{k}]")
    if outro_audio:
        k = len(cl.get("sounds", []))
        inputs += ["-i", outro_audio[0]]
        ms = int(total * 1000)
        flt.append(f"[{k + 2}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{outro_dur:.3f},"
                   f"volume={outro_audio[1]}dB,adelay={ms}|{ms}[so]")
        mix.append("[so]")
    flt.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=first[a]")
    premix = str(work / "premix.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(flt), "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "pcm_s16le", "-t", f"{total_av:.6f}", str(work / "premix.mov")], check=True)
    words_out = [{"start": w["t"], "end": w["end"]} for w in out_words]
    (work / "words_out.json").write_text(json.dumps(words_out))
    lrep = loudness_check.fix(str(work / "premix.mov"), str(out), float(cl.get("loudness_target", -16)), words=words_out)
    report["checks"]["loudness"] = lrep

    # 5) final checks
    luma = first_frame_ok(str(out), eff_y, win_h)
    report["checks"]["first_frame_mean_luma"] = round(luma, 1)
    report["checks"]["first_frame_ok"] = luma > 16
    report["checks"]["sync_streams_final"] = sync_check.check_streams(str(out))
    # content sync again on the FINAL file (after captions, mix and loudness), same stretch
    sync_final = sync_check.check_ref(str(out), sync_ref, *sync_args[:3], **sync_args[3]) if sync_args else None
    sync_skipped = sync_args is None
    report["checks"]["sync_content_final"] = sync_final or "skipped (needs a fixed-x normal-speed segment >= 4 s)"
    flash_rep = flash_check.measure(str(out))
    report["checks"]["flash"] = flash_rep
    report["duration_s"] = round(total_av, 3)
    report["captions"] = [{"t": round(w["t"], 2), "w": w["w"]} for w in out_words]
    if cap_boxes:
        report["caption_boxes"] = cap_boxes   # check these against faces / the payoff on the frames listed
        report["notes"] = report.get("notes", []) + [f"look '{look}': default caption centre y {int(style.cy_default)}. Check caption_boxes against faces and the payoff; "
                           "use \"caption_y\": \"low\" (or a number) on the cut list or a segment to move a page."]
    warnings = list(pf_warn)
    if captions_off:
        warnings.append("captions are off on purpose (--no-captions / \"captions\": false). Say so in the packaging notes.")
    if sync_skipped:
        warnings.append("content-sync was skipped (needs a fixed-x normal-speed segment of at least 4 s). This is not a pass. Pick such a segment, or run sync_check.py by hand.")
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
    if flash_rep.get("early_jumps"):
        warnings.append("large picture jump in the first 3 seconds (can look choppy on a phone). Soften the open, or start a few frames later.")
    if cl.get("type") == "mini_arc":
        beats = [(float(s["out"]) - float(s["in"])) for s in cl["segments"]
                 if abs(float(s.get("speed", 1)) - 1) < 1e-6 and not s.get("label") and s.get("beat", True)]
        report["short_type"] = "mini_arc"
        report["beats_s"] = [round(b, 2) for b in beats]
        if not 2 <= len(beats) <= 4:
            warnings.append(f"mini-arc has {len(beats)} beats; use 2 to 4 (one beat is a single-moment Short).")
        for k, b in enumerate(beats, 1):
            if b < 2.5 or b > 12:
                warnings.append(f"mini-arc beat {k} is {b:.1f} s; beats work best at about 3 to 10 s, each ending on its own mini-payoff.")
        if not thread:
            warnings.append("mini-arc has no \"thread\" label; add a 1-line label so a stranger sees what ties the beats together.")
        if total > 60.5:
            warnings.append(f"mini-arc is {total:.1f} s; keep mini-arcs to about 45 to 60 s.")
    else:
        report["short_type"] = "single"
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
        shutil.rmtree(work, ignore_errors=True)   # set KEEP_WORK=1 to keep the intermediates
    print(status + f": {out} ({total_av:.1f} s{', outro included' if outro_dur else ''}). Report: {out}.report.json")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
