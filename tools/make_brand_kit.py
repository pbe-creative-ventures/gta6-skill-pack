#!/usr/bin/env python3
"""Build (or complete) a creator's brand kit for the skill pack. One-time step.

Use what the creator already has; build only what is missing. Every built piece is a
STARTER the creator can keep or walk down later. Output goes to a brand/ folder:

  logo_circle.png          logo on a transparent background (auto-cut if it has a flat bg)
  avatar.png               square profile picture for the phone cover (optional, --avatar)
  mascot.png               character or mascot, transparent PNG (optional, --mascot)
  band_frame_1080x1920.png Shorts frame: clear gameplay window on top, branded band below
                           (logo badge, channel name, tagline) — the branded bottom band
  tag_<platform>.png       handle tag (platform pill + @handle) for the top of a Short
  endscreen_9x16.png       vertical end card (Reels/TikTok; Shorts have no end screens)
  endscreen_16x9.png       long-form end card, middle left clear for YouTube's elements
  intro_16x9.mp4           2 s ident for the long-form (logo pop + name), silent
  intro_9x16.mp4           2 s vertical ident, silent
  kit.json                 colours, caption accent gradient, fonts, handles, file list
  preview_kit.jpg          one contact sheet of everything, to show the creator

Example (PBE as the creator):
  python3 tools/make_brand_kit.py --name "PBE Creative Ventures" --short-name PBE \\
     --tagline "GTA 6 SIDE-QUEST CHAOS" --logo "/path/PBE Official Logo.png" \\
     --primary "#1F4E5F" --accent "#D4A44A" --light "#F8F4EA" \\
     --handle instagram=@pbecreativeventures --handle tiktok=@pbecreativeventures --out brand/

No logo, mascot or avatar yet? The kit will not silently fill in initials. Pass --allow-initials
to build a starter badge, which is noted loudly. If a mascot is given, it is used; initials are
never substituted for it. Taglines are drawn exactly as written (no forced uppercase).
Extra colours: --secondary, --highlight, --ink, --surface, and --color name=#hex (repeat).
Long-form look: --longform-look broadcast (default) | film | crest saves the pick in kit.json (tools/longform_looks.py --list;
  --brand brand --still frame.jpg --out preview.jpg shows all three over a real frame).
Looks: --look house|neon|pixel|luxe|hazard|pastel (PBE) or a team look id (newsprint|clunker|odometer|dashcam|rovers|news|vhs|redline|comic|graffiti|noir|diner|deepsea|terminal|spraypray; see looks/menu.md) saves the pick in kit.json (render_short.py
uses it); --preview-still FRAME also writes looks_preview.jpg with every look in this brand, to pick from.

Existing pieces: pass --existing-intro16 FILE, --existing-endscreen16 FILE etc. and they are
copied in instead of built. End screens and the band are STILL images (PNG/JPG); if you pass a
video there, its last frame is saved as the still (with a note), and anything unreadable is refused. 3D models / renders / custom graphics: pass --art FILE (repeat);
the first one is used as the end-card hero image instead of the logo.
"""
import argparse, json, math, os, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"
OSWALD = str(FONTS / "Oswald-VariableFont_wght.ttf")
MONT_VAR = str(FONTS / "Montserrat-VariableFont_wght.ttf")
MONT_BLACK = str(FONTS / "Montserrat-Black.ttf")


def font(path, size, weight=None):
    f = ImageFont.truetype(path, size)
    if weight is not None:
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
    return f


def hx(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def to_hex(c):
    return "#%02X%02X%02X" % c


def tracked(draw, xy, text, f, fill, tracking=0.0, anchor_center=False):
    """Draw letter-spaced text; returns width."""
    widths = [draw.textlength(ch, font=f) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x, y = xy
    if anchor_center:
        x -= total / 2
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=f, fill=fill)
        x += w + tracking
    return total


# ---------------------------------------------------------------- logo
def cut_logo(path, out):
    """Return an RGBA logo with transparent background. If the logo already has alpha, keep it.
    If it sits on a flat (near-uniform) background, flood-remove that colour from the edges;
    if the content is round, also apply a clean circular mask."""
    im = Image.open(path).convert("RGBA")
    a = np.array(im)
    if (a[..., 3] < 250).mean() > 0.02:
        im.save(out); return im, "had transparency"
    rgb = a[..., :3].astype(np.int16)
    corners = np.array([rgb[0, 0], rgb[0, -1], rgb[-1, 0], rgb[-1, -1]])
    bg = np.median(corners, axis=0)
    if np.abs(corners - bg).max() > 30:
        print("WARNING: no flat background found on the logo; it was kept as a badge as-is. "
              "Ask for a transparent PNG before render if the cut-out looks wrong.", file=sys.stderr)
        im.save(out); return im, "no flat background found; kept as is (ask for a transparent PNG)"
    diff = np.abs(rgb - bg).max(axis=2)
    fg = diff > 28
    # flood from edges: background = connected to border and close to bg colour
    from scipy import ndimage  # noqa
    lab, _ = ndimage.label(~fg)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])))
    bgmask = np.isin(lab, list(border - {0}))
    alpha = np.where(bgmask, 0, 255).astype(np.uint8)
    ys, xs = np.where(alpha > 0)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    w, h = x1 - x0 + 1, y1 - y0 + 1
    note = "flat background removed"
    if abs(w - h) / max(w, h) < 0.06:        # round badge: use a clean anti-aliased circle
        S = 4
        m = Image.new("L", (a.shape[1] * S, a.shape[0] * S), 0)
        r = min(w, h) / 2 - 1
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        ImageDraw.Draw(m).ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=255)
        alpha = np.array(m.resize((a.shape[1], a.shape[0]), Image.Resampling.LANCZOS))
        note += " + circular mask (round badge)"
    a[..., 3] = alpha
    out_im = Image.fromarray(a, "RGBA").crop((x0, y0, x1 + 1, y1 + 1))
    out_im.save(out)
    return out_im, note


BANNED_ENDCARD = {
    "same chaos, next stream",
    "new side quests every week",
}


def inspect_art(path):
    """Return (image or None, error_or_note). Reject missing files, videos, blank panels, and reference sheets."""
    if not path:
        return None, None
    if not os.path.isfile(path):
        return None, f"ERROR: --art {path}: file not found."
    try:
        im = Image.open(path)
        im.verify()
    except Exception:
        return None, (f"ERROR: --art {path} is not a still image (videos and documents cannot be the end-card hero). "
                      "Pass a single PNG or JPG of the graphic, not a reference sheet.")
    im = Image.open(path).convert("RGBA")
    arr = np.array(im.convert("RGB"))
    if arr.size and float(arr.std()) < 8:
        return None, (f"ERROR: --art {path} looks almost blank (a flat gray or empty panel). "
                      "Don't use a mood board or an unused slot as the end-card hero.")
    name = Path(path).name.lower()
    if any(tok in name for tok in ("sheet", "moodboard", "mood-board", "reference", "ref_sheet", "refs.", "contact-sheet")):
        return None, (f"ERROR: --art {path} looks like a reference sheet (from the file name). "
                      "Pass one graphic, not a multi-image board.")
    # gutter test: a 2x2 or 3x3 contact sheet has pale grid lines
    h, w = arr.shape[:2]
    def gutter_score(rows, cols):
        xs = [int(round(i * w / cols)) for i in range(1, cols)]
        ys = [int(round(i * h / rows)) for i in range(1, rows)]
        vals = []
        for x in xs:
            sl = arr[:, max(0, x - 2):min(w, x + 3)]
            if sl.size:
                vals.append(float(sl.mean()))
        for y in ys:
            sl = arr[max(0, y - 2):min(h, y + 3), :]
            if sl.size:
                vals.append(float(sl.mean()))
        if not vals:
            return 0
        # pale, even gutters vs darker cells
        return float(np.mean(vals) - arr.mean())
    if w > 900 and h > 600 and max(gutter_score(2, 2), gutter_score(3, 3), gutter_score(2, 3)) > 25:
        return None, (f"ERROR: --art {path} looks like a multi-image reference sheet (regular gutters). "
                      "Pass a single graphic for the end-card hero.")
    return im, None


def initials_badge(initials, P, A, L, out, size=600):
    """Round starter badge: initials on the primary colour with an accent ring."""
    S = 2; n = size * S
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, n - 1, n - 1], fill=A + (255,))
    d.ellipse([22 * S, 22 * S, n - 22 * S, n - 22 * S], fill=P + (255,))
    f = font(OSWALD, int(size * (0.46 if len(initials) <= 2 else 0.34)) * S, 700)
    d.text((n / 2, n / 2), initials, font=f, fill=L + (255,), anchor="mm")
    im = im.resize((size, size), Image.Resampling.LANCZOS)
    im.save(out)
    return im


# ---------------------------------------------------------------- band frame
def band_frame(logo, name, tagline, P, A, D, L, out, window_h=1450):
    W, H = 1080, 1920
    S = 2  # supersample
    fr = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(fr)
    # band gradient
    band = Image.new("RGBA", (W * S, (H - window_h) * S))
    bd = np.zeros(((H - window_h) * S, W * S, 4), np.uint8)
    for y in range(bd.shape[0]):
        t = y / bd.shape[0]
        c = mix(mix(P, D, 0.35), D, t ** 0.8)
        bd[y, :, :3] = c; bd[y, :, 3] = 255
    fr.paste(Image.fromarray(bd, "RGBA"), (0, window_h * S))
    # seam line in accent
    d.rectangle([0, window_h * S - 2 * S, W * S, window_h * S + 2 * S], fill=A + (255,))
    # thin rounded border inside the gameplay window
    inset = 14 * S
    d.rounded_rectangle([inset, inset, W * S - inset, window_h * S - inset], radius=28 * S,
                        outline=A + (150,), width=3 * S)
    # logo badge overlapping the seam
    R = 118 * S
    cx, cy = 150 * S, window_h * S + 6 * S
    ring = Image.new("RGBA", fr.size, (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    rd.ellipse([cx - R - 10 * S, cy - R - 10 * S, cx + R + 10 * S, cy + R + 10 * S], fill=(0, 0, 0, 110))
    ring = ring.filter(ImageFilter.GaussianBlur(10 * S))
    fr = Image.alpha_composite(fr, ring)
    d = ImageDraw.Draw(fr)
    d.ellipse([cx - R - 7 * S, cy - R - 7 * S, cx + R + 7 * S, cy + R + 7 * S], fill=L + (255,))
    d.ellipse([cx - R - 7 * S, cy - R - 7 * S, cx + R + 7 * S, cy + R + 7 * S], outline=A + (255,), width=4 * S)
    lg = logo.copy()
    lg.thumbnail((2 * R, 2 * R), Image.Resampling.LANCZOS)
    m = Image.new("L", lg.size, 0)
    ImageDraw.Draw(m).ellipse([0, 0, lg.size[0] - 1, lg.size[1] - 1], fill=255)
    la = np.minimum(np.array(lg.split()[-1]), np.array(m))
    lg.putalpha(Image.fromarray(la))
    fr.alpha_composite(lg, (int(cx - lg.size[0] / 2), int(cy - lg.size[1] / 2)))
    # name + tagline
    tx = 300 * S
    nm = name.upper()
    size = 92
    f_name = font(OSWALD, size * S, 700)
    while d.textlength(nm, font=f_name) + 6 * S * (len(nm) - 1) > (W - 340) * S and size > 44:
        size -= 4; f_name = font(OSWALD, size * S, 700)
    ny = (window_h + 52) * S
    tracked(d, (tx, ny), nm, f_name, L + (255,), tracking=6 * S)
    bb = d.textbbox((tx, ny), nm, font=f_name)
    uy = bb[3] + 16 * S
    d.rounded_rectangle([tx, uy, tx + 120 * S, uy + 6 * S], radius=3 * S, fill=A + (255,))
    f_tag = font(OSWALD, 34 * S, 500)
    # Taglines are kept exactly as written. Wide tracking only when the creator already wrote caps.
    tag = tagline or ""
    letters = [c for c in tag if c.isalpha()]
    caps = bool(letters) and all(c.isupper() for c in letters)
    tracked(d, (tx, uy + 26 * S), tag, f_tag, mix(A, L, 0.25) + (255,), tracking=(7 * S if caps else 1 * S))
    fr = fr.resize((W, H), Image.Resampling.LANCZOS)
    fr.save(out)
    return fr


# ---------------------------------------------------------------- end cards
def end_card(logo, short_name, headline, subline, P, A, D, L, W, H, out, art=None, keep_middle_clear=False):
    S = 2
    bg = np.zeros((H * S, W * S, 3), np.float32)
    yy, xx = np.mgrid[0:H * S, 0:W * S].astype(np.float32)
    t = np.clip(yy / (H * S), 0, 1)[..., None]
    top, bot = np.array(mix(L, P, 0.10), np.float32), np.array(mix(L, P, 0.28), np.float32)
    bg = top * (1 - t) + bot * t
    im = Image.fromarray(bg.astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(im)
    hero = art or logo
    if keep_middle_clear:   # 16:9 long-form: text top, hero small left, middle clear
        cx, cy, R = int(W * S * 0.5), int(H * S * 0.56), int(H * S * 0.40)
    else:
        cx, cy, R = int(W * S * 0.5), int(H * S * 0.66), int(W * S * 0.36)
    for k in range(1, 6):   # concentric rings
        rr = R + k * 70 * S
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=mix(L, P, 0.22 + 0.03 * k) + (255,), width=2 * S)
    if not keep_middle_clear:
        d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=mix(A, L, 0.15) + (255,))
        h = hero.copy(); h.thumbnail((int(R * 1.8), int(R * 1.8)), Image.Resampling.LANCZOS)
        im.alpha_composite(h, (cx - h.size[0] // 2, cy - h.size[1] // 2))
    else:
        h = hero.copy(); h.thumbnail((int(H * S * 0.20), int(H * S * 0.20)), Image.Resampling.LANCZOS)
        im.alpha_composite(h, (int(W * S * 0.05), int(H * S * 0.06)))
    d = ImageDraw.Draw(im)
    top_y = int(H * S * (0.10 if not keep_middle_clear else 0.08))
    f_small = font(OSWALD, 30 * S, 500)
    tracked(d, (W * S / 2, top_y), short_name.upper(), f_small, P + (255,), tracking=10 * S, anchor_center=True)
    d.rounded_rectangle([W * S / 2 - 50 * S, top_y + 48 * S, W * S / 2 + 50 * S, top_y + 52 * S], radius=2 * S, fill=A + (255,))
    hs = 76 if W < H else 70
    f_head = font(OSWALD, hs * S, 700)
    while d.textlength(headline, font=f_head) > W * S * 0.86 and hs > 36:
        hs -= 4; f_head = font(OSWALD, hs * S, 700)
    d.text((W * S / 2, top_y + 70 * S), headline, font=f_head, fill=D + (255,), anchor="ma")
    hb = d.textbbox((W * S / 2, top_y + 70 * S), headline, font=f_head, anchor="ma")
    f_sub = font(OSWALD, int(hs * 0.62) * S, 600)
    d.text((W * S / 2, hb[3] + 14 * S), subline, font=f_sub, fill=mix(A, D, 0.25) + (255,), anchor="ma")
    sb = d.textbbox((W * S / 2, hb[3] + 14 * S), subline, font=f_sub, anchor="ma")
    f_btn = font(MONT_VAR, 34 * S, 700)
    bw = d.textlength("Subscribe", font=f_btn) + 90 * S
    by = sb[3] + 36 * S if not keep_middle_clear else int(H * S * 0.86)
    d.rounded_rectangle([W * S / 2 - bw / 2, by, W * S / 2 + bw / 2, by + 74 * S], radius=37 * S, fill=A + (255,))
    d.text((W * S / 2, by + 37 * S), "Subscribe", font=f_btn, fill=D + (255,), anchor="mm")
    im = im.resize((W, H), Image.Resampling.LANCZOS).convert("RGB")
    im.save(out)
    return im


# ---------------------------------------------------------------- intro
def intro(logo, name, P, A, D, L, W, H, out, secs=2.0, fps=30):
    n = int(secs * fps)
    base = np.zeros((H, W, 3), np.float32)
    yy = np.linspace(0, 1, H)[:, None, None]
    base[:] = np.array(mix(D, P, 0.0), np.float32) * (1 - yy) + np.array(mix(P, D, 0.3), np.float32) * yy
    base_im = Image.fromarray(base.astype(np.uint8), "RGB").convert("RGBA")
    R = int(min(W, H) * 0.22)
    lg = logo.copy(); lg.thumbnail((2 * R, 2 * R), Image.Resampling.LANCZOS)
    f_name = font(OSWALD, int(min(W, H) * 0.075), 700)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(fps), "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                          "-shortest", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    cx, cy = W // 2, int(H * 0.45)
    for i in range(n):
        t = i / fps
        fr = base_im.copy(); d = ImageDraw.Draw(fr)
        # rings expanding
        for k in range(3):
            rr = int(R * (1.05 + 0.35 * k + 0.25 * min(1, t / secs)))
            a = int(90 * (1 - k / 3) * min(1, t / 0.5))
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=A + (a,), width=3)
        # logo pop 0..0.45 s, ease-out back
        u = min(1, t / 0.45)
        sc = 0.82 + 0.18 * (1 - (1 - u) ** 3) + 0.05 * math.sin(math.pi * u) * (1 - u)
        alpha = min(1, t / 0.25)
        l2 = lg.resize((max(1, int(lg.size[0] * sc)), max(1, int(lg.size[1] * sc))), Image.Resampling.LANCZOS)
        if alpha < 1:
            ch = l2.split(); l2.putalpha(ch[3].point(lambda v: int(v * alpha)))
        fr.alpha_composite(l2, (cx - l2.size[0] // 2, cy - l2.size[1] // 2))
        # name slides up 0.5..0.9 s
        v = max(0, min(1, (t - 0.5) / 0.4))
        if v > 0:
            ty = cy + R + int(H * 0.05) + int(20 * (1 - v))
            txt = Image.new("RGBA", fr.size, (0, 0, 0, 0)); td = ImageDraw.Draw(txt)
            tracked(td, (cx, ty), name.upper(), f_name, L + (int(255 * v),), tracking=6, anchor_center=True)
            td.rounded_rectangle([cx - 60, ty + f_name.size + 22, cx - 60 + int(120 * v), ty + f_name.size + 28],
                                 radius=3, fill=A + (int(255 * v),))
            fr = Image.alpha_composite(fr, txt)
        # fade out last 0.25 s
        if t > secs - 0.25:
            k = (secs - t) / 0.25
            fr = Image.blend(Image.new("RGBA", fr.size, (0, 0, 0, 255)), fr, k)
        p.stdin.write(fr.convert("RGB").tobytes())
    p.stdin.close(); p.wait()


def show_handle(h, platform=None):
    """Handle as shown on screen: Twitch names without "@" (as Twitch shows them), others with one "@"."""
    h = str(h or "").strip()
    if not h:
        return h
    if (platform or "").lower() == "twitch":
        return h.lstrip("@")
    return h if h.startswith("@") else "@" + h


def tag(platform, handle, out, accent_hex):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import captions
    h = show_handle(handle, platform)
    t = captions.make_option3_tag(platform=platform.upper(), handle=h, accent_hex=accent_hex)
    t.save(out)
    return t


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", required=True); ap.add_argument("--short-name")
    ap.add_argument("--tagline", default="", help="kept exactly as written; never forced to uppercase")
    ap.add_argument("--logo", help="logo file, preferably a transparent PNG")
    ap.add_argument("--avatar", help="square profile picture for the phone cover")
    ap.add_argument("--mascot", help="character or mascot, transparent PNG; never replaced by initials")
    ap.add_argument("--allow-initials", action="store_true",
                    help="build a starter initials badge when no logo, mascot or avatar is given (noted loudly)")
    ap.add_argument("--primary", required=True); ap.add_argument("--accent", required=True)
    ap.add_argument("--light", default="#F8F4EA"); ap.add_argument("--dark")
    ap.add_argument("--secondary", help="optional extra colour")
    ap.add_argument("--highlight", help="optional extra colour (a pop colour, e.g. neon pink)")
    ap.add_argument("--ink", help="optional text colour; default is light or dark, whichever reads")
    ap.add_argument("--surface", help="optional background / surface colour")
    ap.add_argument("--color", action="append", default=[], help="extra named colour, name=#hex (repeat)")
    ap.add_argument("--handle", action="append", default=[], help="platform=@handle (repeat)")
    ap.add_argument("--art", action="append", default=[], help="3D render / custom graphic (repeat)")
    ap.add_argument("--endcard-headline", default="", help="the creator's own words; left blank on purpose if they have none")
    ap.add_argument("--endcard-subline", default="", help="the creator's own words; never pack filler")
    for k in ("intro16", "intro9", "endscreen16", "endscreen9", "band"):
        ap.add_argument(f"--existing-{k}")
    ap.add_argument("--look", default="house", help="look for Shorts: house, neon, pixel, luxe, hazard, pastel, or a team look id: newsprint, clunker, odometer, dashcam, rovers, news, vhs, redline, comic, graffiti, noir, diner, deepsea, terminal, spraypray (see looks/menu.md)")
    ap.add_argument("--longform-look", default="broadcast", help="long-form look: broadcast (the default), film or crest (tools/longform_looks.py --list)")
    ap.add_argument("--preview-still", help="1080x1920 frame (game in the top 1450 px): writes looks_preview.jpg")
    ap.add_argument("--out", default="brand")
    a = ap.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import looks as LK
    look = LK.resolve_look(a.look)
    import longform_looks as LL
    try:
        lf_look = LL.resolve_look(a.longform_look)
    except ValueError as e:
        sys.exit(f"ERROR: {e}")
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    P, A, L = hx(a.primary), hx(a.accent), hx(a.light)
    D = hx(a.dark) if a.dark else mix(P, (0, 0, 0), 0.55)
    built, found = [], []

    mascot_im = None
    if a.mascot:
        if not os.path.isfile(a.mascot):
            sys.exit(f"ERROR: --mascot {a.mascot}: file not found.")
        shutil.copy(a.mascot, out / "mascot.png")
        mascot_im = Image.open(out / "mascot.png").convert("RGBA")
        found.append("mascot (transparent PNG kept)" if mascot_im.mode == "RGBA" else "mascot")
    avatar_im = None
    if a.avatar:
        if not os.path.isfile(a.avatar):
            sys.exit(f"ERROR: --avatar {a.avatar}: file not found.")
        shutil.copy(a.avatar, out / "avatar.png")
        avatar_im = Image.open(out / "avatar.png").convert("RGBA")
        found.append("avatar")
    logo = None
    if a.logo:
        logo, note = cut_logo(a.logo, str(out / "logo_circle.png"))
        found.append(f"logo ({note})")
    elif a.mascot:
        # A mascot is a real mark. Never substitute initials for it.
        logo, note = cut_logo(a.mascot, str(out / "logo_circle.png"))
        found.append(f"logo_circle.png from mascot ({note})")
    elif a.avatar:
        logo, note = cut_logo(a.avatar, str(out / "logo_circle.png"))
        found.append(f"logo_circle.png from avatar ({note})")
    elif a.allow_initials:
        logo = initials_badge(LK.Brand(a.name, short_name=a.short_name).initials, P, A, L, str(out / "logo_circle.png"))
        built.append("logo_circle.png (initials badge; --allow-initials)")
        print("WARNING: no logo, mascot or avatar was given, so this kit uses an initials badge. "
              "That is a starter, not their look. Pass --logo, --mascot or --avatar when you have one.",
              file=sys.stderr)
    else:
        sys.exit("ERROR: no logo, mascot or avatar was given, so the kit was not built. "
                 "FIX: pass --logo, --mascot or --avatar (a transparent PNG is best). "
                 "If you really want a starter initials badge, pass --allow-initials; it will be noted loudly. "
                 "Initials are never used when a mascot exists.")
    art = None
    if a.art:
        art, art_err = inspect_art(a.art[0])
        if art_err:
            sys.exit(art_err)
        if len(a.art) > 1:
            print("WARNING: multiple --art files were given; only the first is used as the end-card hero. "
                  "If this is a reference sheet, don't pass it as --art.", file=sys.stderr)
        found.append(f"art: {a.art[0]}")
    for phrase, flag in ((a.endcard_headline, "--endcard-headline"), (a.endcard_subline, "--endcard-subline")):
        if (phrase or "").strip().lower() in BANNED_ENDCARD:
            sys.exit(f"ERROR: {flag} {phrase!r} is pack filler and cannot ship as the creator's words. "
                     "Pass their own CTA, or leave it blank.")
    if not (a.endcard_headline or "").strip() and not (a.endcard_subline or "").strip():
        print("WARNING: end-card headline and subline were left blank on purpose. "
              "Pass --endcard-headline and --endcard-subline with the creator's own words when they have them. "
              "Do not invent a tagline or reuse another channel's copy.", file=sys.stderr)
    short = a.short_name or a.name

    still_size = {"band": (1080, 1920), "endscreen9": (1080, 1920), "endscreen16": (1920, 1080)}

    def take(key, fname, fn):
        ex = getattr(a, f"existing_{key}")
        if ex:
            if not os.path.isfile(ex):
                sys.exit(f"ERROR: --existing-{key} {ex}: file not found.")
            if key in still_size:
                # end screens and the band are STILL images. A video passed here used to be copied onto a .png
                # path and break the kit later; now a still is taken from near its end (or it is refused).
                try:
                    with Image.open(ex) as im:
                        im.verify()
                    shutil.copy(ex, out / fname); found.append(f"{fname} (creator's own)")
                except Exception:
                    w, h = still_size[key]
                    vf = f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black"
                    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-sseof", "-0.5", "-i", ex, "-frames:v", "1",
                                        "-vf", vf, str(out / fname)], capture_output=True, text=True)
                    ok = r.returncode == 0 and (out / fname).exists()
                    if ok:
                        try:
                            with Image.open(out / fname) as im:
                                im.verify()
                        except Exception:
                            ok = False
                    if not ok:
                        (out / fname).unlink(missing_ok=True)
                        sys.exit(f"ERROR: --existing-{key} {ex} is not an image, and no still could be taken from it. "
                                 f"End screens and the band must be still images (PNG or JPG).")
                    print(f"note: --existing-{key} {ex} is a video; end screens are still images, so its last frame "
                          f"was saved as {fname} ({w}x{h}). Check it, or pass a PNG instead.", file=sys.stderr)
                    found.append(f"{fname} (still taken from the creator's video {Path(ex).name}; check it)")
            else:
                shutil.copy(ex, out / fname); found.append(f"{fname} (creator's own)")
        else:
            fn(); built.append(fname)

    take("band", "band_frame_1080x1920.png", lambda: band_frame(logo, a.name, a.tagline, P, A, D, L, str(out / "band_frame_1080x1920.png")))
    take("endscreen9", "endscreen_9x16.png", lambda: end_card(logo, short, a.endcard_headline, a.endcard_subline, P, A, D, L, 1080, 1920, str(out / "endscreen_9x16.png"), art))
    take("endscreen16", "endscreen_16x9.png", lambda: end_card(logo, short, a.endcard_headline, a.endcard_subline, P, A, D, L, 1920, 1080, str(out / "endscreen_16x9.png"), art, keep_middle_clear=True))
    take("intro16", "intro_16x9.mp4", lambda: intro(logo, a.name, P, A, D, L, 1920, 1080, str(out / "intro_16x9.mp4")))
    take("intro9", "intro_9x16.mp4", lambda: intro(logo, a.name, P, A, D, L, 1080, 1920, str(out / "intro_9x16.mp4")))
    handles = {}
    for h in a.handle:
        plat, hd = h.split("=", 1)
        hd = show_handle(hd, plat)   # v2.9.2: Twitch names are kept without "@"
        handles[plat.lower()] = hd
        tag(plat, hd, str(out / f"tag_{plat.lower()}.png"), a.accent); built.append(f"tag_{plat.lower()}.png")
    # caption accent gradient from the accent colour (top lighter, bottom deeper)
    grad = [to_hex(mix(A, (255, 255, 255), 0.55)), to_hex(mix(A, (255, 255, 255), 0.12)), to_hex(mix(A, (0, 0, 0), 0.18))]
    colors = {"primary": a.primary, "accent": a.accent, "light": a.light, "dark": to_hex(D)}
    for key in ("secondary", "highlight", "ink", "surface"):
        val = getattr(a, key)
        if val:
            colors[key] = val
    for item in (a.color or []):
        if "=" not in item:
            sys.exit(f"ERROR: --color {item} should look like name=#hex (for example --color glow=#FF4DB8).")
        k, v = item.split("=", 1)
        colors[k.strip()] = v.strip()
    kit = {"name": a.name, "short_name": short, "tagline": a.tagline, "tagline_exact": True, "look": look,
           "logo_provided": bool(a.logo), "avatar_provided": bool(a.avatar), "mascot_provided": bool(a.mascot),
           "avatar": "avatar.png" if a.avatar else "",
           "mascot": "mascot.png" if a.mascot else "",
           "longform_look": lf_look,
           "endcard_headline": (a.endcard_headline or "").strip(), "endcard_subline": (a.endcard_subline or "").strip(),
           "colors": colors,
           "caption_accent_gradient": grad, "caption_connector": "white",
           "fonts": {"captions": "Montserrat (OFL)", "band_and_cards": "Oswald (OFL)"},
           "handles": handles, "found": found, "built_starters": built,
           "files": sorted(p.name for p in out.iterdir())}
    (out / "kit.json").write_text(json.dumps(kit, indent=2))
    # preview sheet: two 9:16 tiles on the left, stacked 16:9 endscreen + intro on the right.
    # Canvas must be tall enough for both 16:9 frames (1080 + gap + 1080); a 1920-tall sheet
    # used to crop the intro after thumbnailing.
    tiles = [Image.open(out / "band_frame_1080x1920.png").convert("RGBA"), Image.open(out / "endscreen_9x16.png").convert("RGBA")]
    sheet = Image.new("RGB", (1080 * 2 + 1920 + 80, 1080 * 2 + 60), (30, 30, 34))
    chk = Image.new("RGBA", (1080, 1920), (90, 90, 96, 255))
    sheet.paste(Image.alpha_composite(chk, tiles[0]).convert("RGB"), (20, 20))
    sheet.paste(tiles[1].convert("RGB"), (1120, 20))
    sheet.paste(Image.open(out / "endscreen_16x9.png").convert("RGB"), (2220, 20))
    fr = subprocess.run(["ffmpeg", "-v", "error", "-ss", "1.2", "-i", str(out / "intro_16x9.mp4"), "-frames:v", "1",
                         "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    if fr:
        import io
        sheet.paste(Image.open(io.BytesIO(fr)).convert("RGB"), (2220, 20 + 1080 + 20))
    # Stamp the chosen Shorts look on the kit preview so it is never mistaken for House
    # just because the band and end cards share the same layout.
    from PIL import ImageFont as _IF
    stamp = ImageDraw.Draw(sheet)
    try:
        sf = font(OSWALD, 48, 600)
    except Exception:
        sf = _IF.load_default()
    msg = f"Band and end cards (not the Shorts look). Chosen Shorts look: {look.upper()}."
    if a.preview_still:
        msg += " See looks_preview.jpg — the chosen look is first, labelled CHOSEN."
    else:
        msg += " Pass --preview-still FRAME to build looks_preview.jpg with the chosen look shown first."
        print("WARNING: preview_kit.jpg shows the band and end cards, not the Shorts look "
              f"({look}). Pass --preview-still FRAME so looks_preview.jpg is built and the chosen look is obvious. "
              "Do not show this sheet as if it were the chosen look.", file=sys.stderr)
    stamp.rectangle((20, sheet.height - 80, sheet.width - 20, sheet.height - 20), fill=(20, 20, 24))
    stamp.text((40, sheet.height - 68), msg, font=sf, fill=(255, 230, 140))
    sheet.thumbnail((2000, 2000)); sheet.save(out / "preview_kit.jpg", quality=88)
    if a.preview_still:
        looks_order = [look] + [x for x in "house,neon,pixel,luxe,hazard,pastel".split(",") if x != look]
        subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "looks.py"), "--brand", str(out),
                        "--still", a.preview_still, "--looks", ",".join(looks_order),
                        "--chosen", look, "--out", str(out / "looks_preview.jpg")], check=True)
    print(json.dumps({"out": str(out), "built": built, "found": found, "look": look}))


if __name__ == "__main__":
    main()
