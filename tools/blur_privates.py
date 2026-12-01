#!/usr/bin/env python3
"""Opaque, tracked blur over in-game nudity: private parts ONLY (breasts, genitals, buttocks).
The rest of the body stays visible. render_short.py applies the result (cut list "blur").

Platforms (YouTube, TikTok, Instagram) treat visible in-game nudity as adult content. The
pack rule: blur exposed breasts, genitals and buttocks with an OPAQUE blur (nothing readable
through it), follow them while they move, and leave the rest of the picture alone.

Step 1. Mark the parts. Look at frames of the PULL (work/raw.mp4; times are pull seconds,
pixels are the pull's full frame, e.g. 1920x1080). Write work/blur_keys.json:
  [
    {"part": "breasts", "keys": [[12.0, 880, 300, 160, 110], [14.5, 1010, 320, 160, 110]], "until": 16.0},
    {"part": "buttocks", "keys": [[20.2, 600, 520, 200, 140]], "until": 21.5, "track": true}
  ]
  keys = [time_s, x, y, w, h] boxes (top-left corner + size) at a few moments. One key is
  enough when "track" is true (the default): the tool follows the part with OpenCV from each
  key until the next key or "until". With two or more keys, the drift is pulled back onto
  every key you gave. Give a key at least every 2 to 3 s when the camera or body moves fast.

  Optional: --auto T0 T1 scans that stretch with NudeNet (pip install nudenet) and adds
  tracks for exposed breasts, genitals, buttocks. Auto detection on game footage MISSES
  things and sometimes boxes the wrong spot: always check the sheet (step 2), and add keys.

Step 2. Run it and CHECK the sheet:
  python3 tools/blur_privates.py work/raw.mp4 --keys work/blur_keys.json --out work/blur.json
  It writes work/blur.json (what render_short.py reads) and work/blur_check.jpg: frames
  across every track, rendered with the SAME blur the Short will get, a thin red line
  around each box. Look at every tile. If anything private shows, add a key there (or make
  the box bigger) and run again. Boxes get --pad (default 18%) extra on every side.

Step 3. Add "blur": "work/blur.json" to the cut list and render as usual. The blur is
burned in before the crop and zoom, so it follows replays, slow-mo and punch-ins.

Test without nudity: python3 tools/blur_privates.py --selftest work/blurtest
"""
from __future__ import annotations
import argparse, json, math, os, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

PRIVATE_CLASSES = {   # NudeNet 3.x labels -> part
    "FEMALE_BREAST_EXPOSED": "breasts", "FEMALE_GENITALIA_EXPOSED": "genitals",
    "MALE_GENITALIA_EXPOSED": "genitals", "BUTTOCKS_EXPOSED": "buttocks", "ANUS_EXPOSED": "buttocks",
}
SAMPLE_HZ = 10       # box positions are stored 10 times a second (smooth, short filter)


def say(m):
    print(m, file=sys.stderr, flush=True)


def probe_v(src):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate:format=duration", "-of", "json", src],
                         capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    s = j["streams"][0]
    n, d = s["r_frame_rate"].split("/")
    return int(s["width"]), int(s["height"]), float(n) / float(d), float(j["format"].get("duration", 0) or 0)


def decode(src, t0, t1, scale_w):
    """Frames between t0 and t1 at the file's frame rate, scaled to width scale_w. (times, frames)."""
    sw, sh, fps, _ = probe_v(src)
    h = int(round(sh * scale_w / sw / 2) * 2)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-i", src, "-t", f"{max(0.05, t1 - t0):.3f}",
                          "-an", "-vf", f"scale={scale_w}:{h}", "-pix_fmt", "bgr24", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    n = len(raw) // (scale_w * h * 3)
    fr = np.frombuffer(raw[: n * scale_w * h * 3], np.uint8).reshape(n, h, scale_w, 3)
    return [t0 + k / fps for k in range(n)], fr


def track_span(src, key, t_end, scale_w=960):
    """Follow box key=[t,x,y,w,h] from t to t_end. Returns [[t,cx,cy], ...] in source px.
    Uses optical flow on detail points inside the box (moves with the body, copes with
    low-texture skin and water better than a box tracker); re-seeds points when they thin out;
    falls back to OpenCV's MIL tracker for a frame when too few points survive."""
    import cv2
    sw, sh, fps, _ = probe_v(src)
    k = scale_w / sw
    ts, frames = decode(src, key[0], t_end, scale_w)
    t, x, y, w, h = key
    out = [[t, x + w / 2, y + h / 2]]
    if len(frames) < 2:
        return out
    bx, by, bw, bh = x * k, y * k, max(4.0, w * k), max(4.0, h * k)

    def seed(g):
        m = np.zeros_like(g)
        m[int(max(0, by)):int(by + bh), int(max(0, bx)):int(bx + bw)] = 255
        return cv2.goodFeaturesToTrack(g, 80, 0.01, 3, mask=m)

    prev = cv2.cvtColor(frames[0], cv2.COLOR_BGR2GRAY)
    pts = seed(prev)
    mil = cv2.TrackerMIL_create()
    mil.init(np.ascontiguousarray(frames[0]), (int(bx), int(by), int(bw), int(bh)))
    weak = 0
    for tt, f in zip(ts[1:], frames[1:]):
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        moved = False
        if pts is not None and len(pts):
            nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, pts, None, winSize=(21, 21), maxLevel=3)
            good = st.ravel() == 1
            if good.sum() >= 4:
                d = np.median((nxt[good] - pts[good]).reshape(-1, 2), 0)
                bx, by = bx + float(d[0]), by + float(d[1])
                pts = nxt[good].reshape(-1, 1, 2)
                moved = True
        if not moved:
            ok, b = mil.update(np.ascontiguousarray(f))
            weak += 1
            if ok:
                bx, by = float(b[0]), float(b[1])
        bx = min(max(-bw / 2, bx), scale_w - bw / 2)
        by = min(max(-bh / 2, by), g.shape[0] - bh / 2)
        if pts is None or len(pts) < 20:
            pts = seed(g)
        prev = g
        out.append([tt, (bx + bw / 2) / k, (by + bh / 2) / k])
    if weak:
        say(f"  note: few detail points on {weak} frames near {key[0]:.1f}-{t_end:.1f} s; add a key there and check the sheet")
    return out


def build_track(src, spec, sw, sh, pad, use_cv=True):
    keys = sorted([list(map(float, k)) for k in spec["keys"]])
    until = float(spec.get("until", keys[-1][0] + (0.5 if len(keys) == 1 else 0.0)))
    t0 = float(spec.get("from", keys[0][0]))
    W = max(k[3] for k in keys) * (1 + 2 * pad)
    H = max(k[4] for k in keys) * (1 + 2 * pad)
    W, H = int(min(sw, math.ceil(W / 2) * 2)), int(min(sh, math.ceil(H / 2) * 2))
    pts = []
    track = spec.get("track", True) and use_cv
    for i, kk in enumerate(keys):
        nxt = keys[i + 1] if i + 1 < len(keys) else None
        t_end = nxt[0] if nxt else until
        if track and t_end - kk[0] > 0.05:
            seg = track_span(src, kk, t_end)
            if nxt:   # pull drift back onto the next key, spread evenly over the span
                ex = (nxt[1] + nxt[3] / 2) - seg[-1][1]
                ey = (nxt[2] + nxt[4] / 2) - seg[-1][2]
                span = max(1e-3, seg[-1][0] - seg[0][0])
                seg = [[t, cx + ex * (t - seg[0][0]) / span, cy + ey * (t - seg[0][0]) / span] for t, cx, cy in seg]
        else:
            seg = [[kk[0], kk[1] + kk[3] / 2, kk[2] + kk[4] / 2]]
            if nxt:
                seg.append([nxt[0], nxt[1] + nxt[3] / 2, nxt[2] + nxt[4] / 2])
            else:
                seg.append([t_end, seg[0][1], seg[0][2]])
        pts += seg
    pts.sort()
    if pts[0][0] > t0:
        pts.insert(0, [t0, pts[0][1], pts[0][2]])
    # resample to SAMPLE_HZ, clamp the box inside the frame
    tt = np.array([p[0] for p in pts]); xx = np.array([p[1] for p in pts]); yy = np.array([p[2] for p in pts])
    n = max(2, int(math.ceil((until - t0) * SAMPLE_HZ)) + 1)
    grid = np.linspace(t0, until, n)
    cx = np.interp(grid, tt, xx); cy = np.interp(grid, tt, yy)
    samples = []
    for g, a, b in zip(grid, cx, cy):
        x = int(round(min(max(0, a - W / 2), sw - W))); y = int(round(min(max(0, b - H / 2), sh - H)))
        samples.append([round(float(g), 3), x, y])
    return {"part": spec.get("part", "private"), "t0": round(t0, 3), "t1": round(until, 3), "w": W, "h": H,
            "style": spec.get("style", "blur"), "samples": samples}


def auto_tracks(src, t0, t1, hz=5, thr=0.3):
    try:
        from nudenet import NudeDetector
    except Exception:
        sys.exit("ERROR: --auto needs NudeNet (pip install nudenet). Or mark the parts by hand with --keys.")
    det = NudeDetector()
    sw, sh, fps, _ = probe_v(src)
    tmp = Path(tempfile.mkdtemp(prefix="nn_"))
    subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-i", src, "-t", f"{t1 - t0:.3f}", "-vf", f"fps={hz}",
                    "-q:v", "2", str(tmp / "f_%05d.jpg")], check=True)
    hits = []
    for k, f in enumerate(sorted(tmp.glob("f_*.jpg"))):
        t = t0 + k / hz
        for d in det.detect(str(f)):
            part = PRIVATE_CLASSES.get(d.get("class"))
            if part and d.get("score", 0) >= thr:
                x, y, w, h = d["box"]
                hits.append((t, part, x, y, w, h))
    # link detections of the same part across time (nearest centre, gap up to 0.6 s)
    tracks = []
    for t, part, x, y, w, h in sorted(hits):
        cx, cy = x + w / 2, y + h / 2
        best = None
        for tr in tracks:
            lt, _, lx, ly, lw, lh = tr["keys"][-1]
            if tr["part"] == part and 0 < t - lt <= 0.6 and math.hypot(cx - (lx + lw / 2), cy - (ly + lh / 2)) < max(w, h, lw, lh) * 1.5:
                best = tr
        if best:
            best["keys"].append([t, x, y, w, h])
        else:
            tracks.append({"part": part, "keys": [[t, x, y, w, h]]})
    out = []
    for tr in tracks:
        a, b = tr["keys"][0][0], tr["keys"][-1][0]
        out.append({"part": tr["part"], "keys": tr["keys"], "from": max(t0, a - 0.3), "until": min(t1, b + 0.3), "track": False})
    say(f"auto: {len(hits)} detections -> {len(out)} tracks (NudeNet, threshold {thr}). CHECK the sheet; add keys for misses.")
    return out


# ------------------------------------------------------------------ ffmpeg filter (used by render_short.py)
def _pw(samples, idx, t_off):
    """Piecewise-linear ffmpeg expression in t (chunk time = source time - t_off)."""
    keys = [(s[0] - t_off, s[idx]) for s in samples]
    expr = f"{keys[-1][1]}"
    for (ta, va), (tb, vb) in reversed(list(zip(keys, keys[1:]))):
        if va == vb:
            seg = f"{va}"
        else:
            seg = f"{va}+({vb - va})*(t-{ta:.3f})/{max(tb - ta, 1e-3):.3f}"
        expr = f"if(lt(t,{tb:.3f}),{seg},{expr})"
    return f"if(lt(t,{keys[0][0]:.3f}),{keys[0][1]},{expr})"


def load_blur(spec, base=None):
    """Cut-list "blur" value -> list of tracks. Accepts a path to blur.json, a dict or a list."""
    if not spec:
        return []
    if isinstance(spec, str):
        p = Path(spec)
        if base and not p.is_absolute():
            p = Path(base) / p
        spec = json.loads(p.read_text())
    if isinstance(spec, dict):
        spec = spec.get("tracks", [])
    return list(spec)


def filter_chain(tracks, t0, t1, inp, outp):
    """ffmpeg filter text that blurs every track overlapping source time t0..t1.
    inp/outp are pad labels without brackets. Returns (text, n_tracks_used)."""
    use = [tr for tr in tracks if tr["t1"] > t0 and tr["t0"] < t1]
    if not use:
        return f"[{inp}]null[{outp}]", 0
    parts, cur = [], inp
    for i, tr in enumerate(use):
        # keep only samples near this chunk (shorter expressions), plus one either side
        s = tr["samples"]
        lo = max(0, next((k for k, x in enumerate(s) if x[0] >= t0), len(s) - 1) - 1)
        hi = min(len(s), next((k for k, x in enumerate(s) if x[0] > t1), len(s)) + 1)
        s = s[lo:hi]
        X, Y = _pw(s, 1, t0), _pw(s, 2, t0)
        W, H = tr["w"], tr["h"]
        a, b = tr["t0"] - t0, tr["t1"] - t0
        if tr.get("style") == "solid":
            fx = f"drawbox=x=0:y=0:w=iw:h=ih:color=0x1A1A1A:t=fill"
        else:   # opaque: average down to a 6x6 grid, smooth back up, blur again (no detail survives)
            fx = (f"scale=6:6:flags=area,scale={W}:{H}:flags=bilinear,"
                  f"boxblur=luma_radius={max(2, min(W, H) // 6)}:luma_power=2:chroma_radius={max(2, min(W, H) // 8)}:chroma_power=2")
        nxt = outp if i == len(use) - 1 else f"bl{i}o"
        parts.append(f"[{cur}]split=2[bl{i}m][bl{i}c];[bl{i}c]crop={W}:{H}:'{X}':'{Y}',{fx}[bl{i}b];"
                     f"[bl{i}m][bl{i}b]overlay=x='{X}':y='{Y}':enable='between(t,{a:.3f},{b:.3f})'[{nxt}]")
        cur = nxt
    return ";".join(parts), len(use)


def box_at(tr, t):
    s = tr["samples"]
    ts = [x[0] for x in s]
    return (float(np.interp(t, ts, [x[1] for x in s])), float(np.interp(t, ts, [x[2] for x in s])), tr["w"], tr["h"])


def frame_with_blur(src, tracks, t):
    """One frame at source time t, rendered with the same filter render_short uses. PIL image."""
    from PIL import Image
    sw, sh, _, _ = probe_v(src)
    flt, _ = filter_chain(tracks, t, t + 0.2, "0:v", "v")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", src, "-t", "0.2", "-filter_complex", flt,
                          "-map", "[v]", "-frames:v", "1", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    return Image.frombytes("RGB", (sw, sh), raw[: sw * sh * 3])


def check_sheet(src, tracks, out, per_track=6):
    from PIL import Image, ImageDraw
    tiles = []
    for tr in tracks:
        for k in range(per_track):
            t = tr["t0"] + (tr["t1"] - tr["t0"]) * (k + 0.5) / per_track
            im = frame_with_blur(src, tracks, t)
            d = ImageDraw.Draw(im)
            for o in tracks:
                if o["t0"] <= t <= o["t1"]:
                    x, y, w, h = box_at(o, t)
                    d.rectangle((x - 3, y - 3, x + w + 3, y + h + 3), outline=(255, 40, 40), width=3)
            from PIL import ImageFont
            fs = max(28, im.width // 30)
            try:
                fnt = ImageFont.load_default(size=fs)
            except TypeError:
                fnt = ImageFont.load_default()
            lab = f"{tr['part']}  t={t:.2f}s"
            d.rectangle((0, 0, int(d.textlength(lab, font=fnt)) + 24, fs + 20), fill=(0, 0, 0))
            d.text((12, 10), lab, fill=(255, 255, 255), font=fnt)
            tiles.append(im.resize((640, int(640 * im.height / im.width))))
    if not tiles:
        return None
    cols = 3
    th = tiles[0].height
    sheet = Image.new("RGB", (cols * 640, math.ceil(len(tiles) / cols) * th), (20, 20, 20))
    for i, tl in enumerate(tiles):
        sheet.paste(tl, ((i % cols) * 640, (i // cols) * th))
    sheet.save(out, quality=88)
    return out


# ------------------------------------------------------------------ self-test (no nudity needed)
def selftest(folder):
    """Builds a 6 s clip with a moving checkerboard 'part' on a figure, marks it with 2 keys only,
    tracks it, renders the blur, and measures: the part is fully hidden on every frame, and the
    picture outside the box is unchanged."""
    from PIL import Image
    f = Path(folder); f.mkdir(parents=True, exist_ok=True)
    W, H, fps, n = 1280, 720, 30, 180
    src = f / "selftest_src.mp4"
    truth = []
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
                          "-i", "-", "-f", "lavfi", "-i", "sine=f=440:d=6", "-shortest", "-c:v", "libx264", "-crf", "12",
                          "-pix_fmt", "yuv420p", "-c:a", "aac", str(src)], stdin=subprocess.PIPE)
    yy, xx = np.mgrid[0:H, 0:W]
    bg = np.stack([(xx * 255 // W), (yy * 255 // H), np.full_like(xx, 90)], -1).astype(np.uint8)
    chk = ((np.indices((90, 90)).sum(0) // 15) % 2 * 255).astype(np.uint8)
    for k in range(n):
        t = k / fps
        cx = int(300 + 600 * t / 6 + 40 * math.sin(t * 3)); cy = int(330 + 60 * math.sin(t * 2))
        fr = bg.copy()
        fr[cy - 200:cy + 220, cx - 90:cx + 90] = (205, 160, 130)      # the 'body' (stays visible)
        fr[cy - 45:cy + 45, cx - 45:cx + 45, 0] = chk                 # the 'part' (must be hidden)
        fr[cy - 45:cy + 45, cx - 45:cx + 45, 1] = 255 - chk
        fr[cy - 45:cy + 45, cx - 45:cx + 45, 2] = chk
        truth.append((t, cx - 45, cy - 45, 90, 90))
        p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait()
    keys = [{"part": "test-part", "keys": [list(truth[0]), list(truth[-1])], "until": truth[-1][0]}]
    (f / "selftest_keys.json").write_text(json.dumps(keys))
    tracks = [build_track(str(src), keys[0], W, H, 0.18)]
    (f / "selftest_blur.json").write_text(json.dumps({"source": str(src), "tracks": tracks}, indent=1))
    flt, _ = filter_chain(tracks, 0.0, 6.0, "0:v", "v")
    outv = f / "selftest_blurred.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-filter_complex", flt, "-map", "[v]", "-map", "0:a",
                    "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", "-c:a", "copy", str(outv)], check=True)
    def frames(path):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True).stdout
        return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).astype(np.int16)
    A, B = frames(src), frames(outv)
    worst_std, worst_out, covered = 0.0, 0.0, 0
    for k, (t, x, y, w, h) in enumerate(truth[: len(B)]):
        part = B[k, y:y + h, x:x + w]
        worst_std = max(worst_std, float(part.std(axis=(0, 1)).max()))
        bx, by, bw, bh = box_at(tracks[0], t)
        if bx <= x and by <= y and bx + bw >= x + w and by + bh >= y + h:
            covered += 1
        m = np.ones((H, W), bool); m[int(by) - 4:int(by + bh) + 4, int(bx) - 4:int(bx + bw) + 4] = False
        worst_out = max(worst_out, float(np.abs(A[k][m] - B[k][m]).mean()))
    orig_std = float(A[0, truth[0][2]:truth[0][2] + 90, truth[0][1]:truth[0][1] + 90].std(axis=(0, 1)).max())
    sheet = check_sheet(str(src), tracks, str(f / "selftest_check.jpg"))
    res = {"frames": len(B), "part_fully_inside_box_frames": covered, "part_detail_std_before": round(orig_std, 1),
           "part_detail_std_after_worst": round(worst_std, 1), "outside_box_change_worst_mae": round(worst_out, 2),
           "sheet": sheet, "blurred_clip": str(outv)}
    res["pass"] = covered == len(B) and worst_std < 12 and worst_out < 2.0
    (f / "selftest_result.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))
    print("PASS" if res["pass"] else "FAIL")
    return 0 if res["pass"] else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", nargs="?", help="the pull (work/raw.mp4)")
    ap.add_argument("--keys", help="blur_keys.json (boxes you marked)")
    ap.add_argument("--auto", nargs=2, type=float, metavar=("T0", "T1"), help="also scan T0..T1 s with NudeNet")
    ap.add_argument("--pad", type=float, default=0.18, help="extra box size on every side (default 0.18 = 18%%)")
    ap.add_argument("--no-track", action="store_true", help="straight lines between keys instead of OpenCV tracking")
    ap.add_argument("--out", default="work/blur.json")
    ap.add_argument("--sheet", help="check sheet path (default: next to --out, blur_check.jpg)")
    ap.add_argument("--selftest", metavar="FOLDER", help="run the built-in test (no nudity involved) and exit")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest(a.selftest))
    if not a.source or not (a.keys or a.auto):
        ap.error("give the pull and --keys and/or --auto")
    sw, sh, _, _ = probe_v(a.source)
    specs = json.loads(Path(a.keys).read_text()) if a.keys else []
    if a.auto:
        specs += auto_tracks(a.source, *a.auto)
    tracks = [build_track(a.source, s, sw, sh, a.pad, use_cv=not a.no_track) for s in specs]
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"source": a.source, "tracks": tracks}, indent=1))
    sheet = a.sheet or str(out.parent / "blur_check.jpg")
    check_sheet(a.source, tracks, sheet)
    print(f"wrote {out} ({len(tracks)} tracks) and {sheet}. LOOK at every tile of the sheet before rendering.")


if __name__ == "__main__":
    main()
