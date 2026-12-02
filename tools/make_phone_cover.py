#!/usr/bin/env python3
"""Build a 9:16 in-game phone-style cover (thumbnail) for a Short or Reel.

The cover is a still of a hand holding a phone, with a social-feed post on the
screen: a mid-action frame, the channel handle, a 3-5 word hook, and an optional
peek of another frame at the bottom. Brand colours, handle, avatar and name come
from the creator's brand kit (or flags). Nothing in the defaults is tied to a
specific creator; pass --brand or the flags below.

Outputs (prefix from --out, which may be a folder or a file stem):
  OUT_1080x1920.jpg   OUT_1080x1920.png   OUT_540x960.jpg

Quick example, using a brand kit from make_brand_kit.py:
  python3 tools/make_phone_cover.py --still frame.jpg --hook "one life left" \\
      --highlight left --brand brand/ --out work/cover

From a video, with a peek frame and a corner badge:
  python3 tools/make_phone_cover.py --video cut.mp4 --time 12.4 \\
      --peek-video other.mp4 --peek-time 4.0 \\
      --hook "he flipped the car" --highlight flipped \\
      --handle @channel --name CHANNEL --avatar brand/logo_circle.png \\
      --badge brand/logo_circle.png --out work/cover

A --preset NAME looks for tools/presets/NAME.json (or --preset-file). The pack
does not ship a creator-specific preset. Hook text must not contain swearing.
"""
from __future__ import annotations

import argparse, json, math, os, re, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
import cv2

ROOT = Path(__file__).resolve().parent.parent
TOOLS = Path(__file__).resolve().parent
ASSETS = TOOLS / "assets"
PRESETS = TOOLS / "presets"

# Handset template is a 2880x5120 (or half-res) photo of a hand holding a
# white phone. QUAD4 is the screen corners in that native 2880x5120 space.
PHONE_NATIVE = (2880, 5120)
QUAD4_NATIVE = np.float32([
    [575.0, 900.8],
    [2291.9, 890.8],
    [2090.2, 4092.6],
    [320.8, 3978.9],
])
SG = 0.87
OX, OY = -100, -178
SCALE = 2  # work at 2x, then downsample to 1080x1920
W, H = 1080 * SCALE, 1920 * SCALE

# Neutral fallback palette (not a real channel). Brand kit / flags override.
DEFAULT_COLORS = {
    "primary": (31, 78, 95),      # #1F4E5F
    "accent": (212, 164, 74),     # #D4A44A
    "light": (248, 244, 234),     # #F8F4EA
    "dark": (14, 35, 43),         # #0E232B
    "glow_a": (38, 120, 130),
    "glow_b": (212, 164, 74),
    "highlight": (246, 196, 83),  # hook underline
    "screen": (243, 243, 245),
    "ink": (20, 21, 24),
    "grey": (118, 120, 126),
}

# Mild swearing only, same roots as captions.py. Hooks must not use these.
_MASK_ROOTS = {
    "shit", "shits", "shitty", "bullshit",
    "fuck", "fucks", "fucking", "fucked", "fucker", "fuckers",
    "damn", "damned", "dammit", "goddamn", "goddamnit",
    "hell", "hells",
    "crap", "crappy",
    "ass", "asses", "asshole", "assholes",
    "bitch", "bitches",
    "bastard", "bastards",
    "dick", "dicks",
    "piss", "pissed",
}


def hx(value):
    if isinstance(value, (tuple, list)) and len(value) >= 3:
        return tuple(int(v) for v in value[:3])
    s = str(value).lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def to_hex(c):
    return "#%02X%02X%02X" % tuple(c[:3])


def _alpha_paste(base, layer, xy):
    x, y = int(xy[0]), int(xy[1])
    bw, bh = base.size
    lx0, ly0 = max(0, -x), max(0, -y)
    lx1, ly1 = min(layer.width, bw - x), min(layer.height, bh - y)
    if lx1 <= lx0 or ly1 <= ly0:
        return
    crop = layer.crop((lx0, ly0, lx1, ly1))
    base.alpha_composite(crop, (x + lx0, y + ly0))


def glow_disc(size, center, radius, c_in, c_out, alpha_in=255, alpha_out=0):
    w, h = size
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.clip(np.hypot(xs - center[0], ys - center[1]) / radius, 0, 1)
    a = alpha_in * (1 - d) + alpha_out * d
    col = np.array(c_in, np.float32) * (1 - d[..., None]) + np.array(c_out, np.float32) * d[..., None]
    return Image.fromarray(np.dstack([col, a]).clip(0, 255).astype(np.uint8), "RGBA")


def circle_crop(im, d):
    im = im.convert("RGB").resize((d, d), Image.Resampling.LANCZOS)
    m = Image.new("L", (d * 4, d * 4), 0)
    ImageDraw.Draw(m).ellipse((0, 0, d * 4 - 1, d * 4 - 1), fill=255)
    m = m.resize((d, d), Image.Resampling.LANCZOS)
    o = Image.new("RGBA", (d, d), (0, 0, 0, 0))
    o.paste(im, (0, 0))
    o.putalpha(m)
    return o


def tracked(d, text, x, y, fnt, fill, tracking):
    for ch in text:
        d.text((x, y), ch, font=fnt, fill=fill)
        x += d.textlength(ch, font=fnt) + tracking
    return x


def tracked_width(d, text, fnt, tracking):
    ws = [d.textlength(ch, font=fnt) for ch in text]
    return sum(ws) + tracking * max(0, len(text) - 1)


def lift_shadows(im, shadow=0.35, mid=0.18, contrast=1.08):
    a = np.asarray(im).astype(np.float32) / 255
    lum = a.mean(axis=2, keepdims=True)
    a = np.clip(a * (1 + shadow * (1 - lum) ** 2 + mid * (1 - lum)), 0, 1)
    a = np.clip((a - 0.5) * contrast + 0.5, 0, 1)
    return Image.fromarray((a * 255).astype(np.uint8))


# --------------------------------------------------------------------------- fonts
def _font_dirs(extra):
    dirs = []
    for d in extra:
        if d:
            dirs.append(Path(d))
    dirs.extend([
        TOOLS / "fonts",
        TOOLS,  # fonts next to the script, if the pack is laid out that way
        ROOT / "fonts",
    ])
    return [d for d in dirs if d.is_dir()]


def _pick(dirs, names):
    for d in dirs:
        for n in names:
            p = d / n
            if p.is_file():
                return p
            # also search one level down
            for p in d.glob("**/" + n):
                if p.is_file():
                    return p
    return None


def load_fonts(font_dir=None):
    dirs = _font_dirs([font_dir] if font_dir else [])
    pop_ex = _pick(dirs, ["Poppins-ExtraBold.ttf", "Poppins-Black.ttf"])
    pop_bd = _pick(dirs, ["Poppins-Bold.ttf", "Poppins-SemiBold.ttf"])
    mont_var = _pick(dirs, ["Montserrat-VariableFont_wght.ttf"])
    mont_black = _pick(dirs, ["Montserrat-Black.ttf"])
    oswald = _pick(dirs, ["Oswald-VariableFont_wght.ttf", "Oswald-700.ttf", "Oswald-Bold.ttf"])
    if not (pop_ex or mont_black or mont_var):
        sys.exit("make_phone_cover: need Poppins ExtraBold or Montserrat in the pack fonts/ folder (fonts/Poppins-ExtraBold.ttf or fonts/Montserrat-Black.ttf / Montserrat-VariableFont_wght.ttf). Pass --font-dir if you moved them.")
    if not oswald:
        # fall back to Montserrat / Poppins for the name chip
        oswald = pop_bd or mont_var or mont_black or pop_ex

    def truetype(path, size, weight=None):
        f = ImageFont.truetype(str(path), int(size))
        if weight is not None:
            try:
                f.set_variation_by_axes([int(weight)])
            except Exception:
                pass
        return f

    def hook_font(size):
        if pop_ex:
            return truetype(pop_ex, size)
        if mont_black:
            return truetype(mont_black, size)
        return truetype(mont_var, size, 800)

    def handle_font(size):
        if pop_bd:
            return truetype(pop_bd, size)
        if mont_var:
            return truetype(mont_var, size, 700)
        return hook_font(size)

    def chip_font(size):
        name = oswald.name if False else str(oswald)
        if "Oswald" in Path(oswald).name or "oswald" in Path(oswald).name.lower():
            return truetype(oswald, size, 700 if "Variable" in Path(oswald).name else None)
        return truetype(oswald, size, 700)

    used = {
        "hook": str(pop_ex or mont_black or mont_var),
        "handle": str(pop_bd or mont_var or pop_ex or mont_black),
        "chip": str(oswald),
    }
    return hook_font, handle_font, chip_font, used


# --------------------------------------------------------------------------- media
def extract_frame(video, time_s, dest):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-ss", str(time_s), "-i", str(video),
        "-frames:v", "1", "-q:v", "2", str(dest),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not dest.is_file():
        sys.exit(f"make_phone_cover: failed to pull a frame at {time_s}s from {video}:\n{r.stderr[-800:]}")
    return dest


def parse_crop(spec, im, aspect):
    """Return (x0, y0, x1, y1) on this image. aspect is width/height of the screen photo."""
    w, h = im.size
    target_h_from_w = lambda cw: max(1, int(round(cw / aspect)))
    if not spec or spec == "auto":
        # A mid-frame window of the right aspect, started a little down to skip a HUD bar.
        cw = w
        ch = target_h_from_w(cw)
        if ch > h:
            ch = h
            cw = max(1, int(round(ch * aspect)))
        x0 = max(0, (w - cw) // 2)
        # sit slightly below the top (about 20% of leftover) so a typical 16:9 HUD is dropped
        leftover = h - ch
        y0 = int(leftover * 0.22) if leftover > 0 else 0
        return (x0, y0, x0 + cw, y0 + ch)
    parts = [p.strip() for p in str(spec).replace("x", ",").split(",") if p.strip() != ""]
    nums = [int(float(p)) if p.lower() != "none" else None for p in parts]
    if len(nums) < 3:
        sys.exit("make_phone_cover: --crop / --peek-crop needs x0,y0,x1 or x0,y0,x1,y1")
    x0, y0, x1 = nums[0], nums[1], nums[2]
    y1 = nums[3] if len(nums) > 3 and nums[3] is not None else y0 + target_h_from_w(x1 - x0)
    # clip
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(w, x1), min(h, y1)
    if x1 <= x0 or y1 <= y0:
        sys.exit("make_phone_cover: crop is empty or outside the still")
    return (x0, y0, x1, y1)


# --------------------------------------------------------------------------- hook
def hook_lines(hook, hook_line, highlight):
    if hook_line:
        lines = [ln.strip() for ln in hook_line if ln.strip()]
    elif hook:
        raw = hook.replace(" / ", "\n").replace("|", "\n")
        if "\n" in raw:
            lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
        else:
            lines = _auto_wrap(hook.strip(), highlight)
    else:
        sys.exit("make_phone_cover: pass --hook or one or more --hook-line")
    return lines


def _auto_wrap(text, highlight):
    """Split a short hook into 2-3 short lines. Keep a highlight phrase in place; never move it to the end."""
    words = text.split()
    if highlight and highlight.lower() in text.lower() and words:
        hl = highlight.lower()
        # find the token span that contains the highlight, keeping punctuation attached
        start = end = None
        acc = 0
        low = text.lower()
        idx = low.rfind(hl)
        # map character index back to word indices without reordering
        pos = 0
        for i, w in enumerate(words):
            # locate this word in text starting at pos
            j = text.lower().find(w.lower(), pos)
            if j < 0:
                j = pos
            k = j + len(w)
            if start is None and j <= idx < k:
                start = i
            if start is not None and j < idx + len(hl) and k > idx:
                end = i
            pos = k
        if start is not None and end is not None:
            before, hi, after = words[:start], words[start:end + 1], words[end + 1:]
            hi_s = " ".join(hi)
            if not before and not after:
                return [hi_s]
            if not before:
                # highlight leads; wrap the rest after it
                if len(after) <= 2:
                    return [hi_s, " ".join(after)]
                mid = (len(after) + 1) // 2
                return [hi_s, " ".join(after[:mid]), " ".join(after[mid:])]
            if not after:
                # highlight ends the hook (the usual case); wrap the words before it
                if len(before) <= 2:
                    return ([" ".join(before), hi_s] if before else [hi_s])
                mid = (len(before) + 1) // 2
                return [" ".join(before[:mid]), " ".join(before[mid:]), hi_s]
            # highlight in the middle: keep order, put a break before the highlight
            if len(before) <= 2:
                first = " ".join(before)
                rest = hi_s + ((" " + " ".join(after)) if after else "")
                return [first, rest]
            mid = (len(before) + 1) // 2
            return [" ".join(before[:mid]), " ".join(before[mid:]), hi_s + ((" " + " ".join(after)) if after else "")]
    # fall through: no usable highlight span
    if len(words) <= 2:
        return [text]
    if len(words) <= 4:
        mid = (len(words) + 1) // 2
        return [" ".join(words[:mid]), " ".join(words[mid:])]
    n = 3
    size = int(math.ceil(len(words) / n))
    return [" ".join(words[i:i + size]) for i in range(0, len(words), size)]


def check_hook(lines):
    text = " ".join(lines)
    tokens = re.findall(r"[A-Za-z']+", text)
    bad = [t for t in tokens if t.lower() in _MASK_ROOTS]
    if bad:
        sys.exit(
            "make_phone_cover: hook text cannot contain swearing "
            f"({', '.join(bad)}). Pick a clean 3-5 word hook."
        )
    n = len(text.split())
    warn = None
    if n < 3 or n > 6:
        warn = f"hook is {n} words; the skill asks for 3 to 5. Continuing anyway."
    return warn


# --------------------------------------------------------------------------- brand
def load_json(path):
    return json.loads(Path(path).read_text())


def resolve_preset(name, preset_file):
    if preset_file:
        p = Path(preset_file)
        if not p.is_file():
            sys.exit(f"make_phone_cover: --preset-file not found: {p}")
        return load_json(p), p
    if not name:
        return None, None
    p = PRESETS / f"{name}.json"
    if not p.is_file():
        sys.exit(
            f"make_phone_cover: no preset '{name}' at {p}. "
            "The pack does not ship a creator-specific preset; pass --brand or the flags."
        )
    return load_json(p), p


def load_brand(brand_arg, preset, preset_path):
    data = {}
    brand_dir = None
    if brand_arg:
        b = Path(brand_arg)
        if b.is_dir():
            brand_dir = b
            kit = b / "kit.json"
            if kit.is_file():
                data.update(load_json(kit))
        elif b.is_file():
            data.update(load_json(b))
            brand_dir = b.parent
        else:
            sys.exit(f"make_phone_cover: --brand not found: {b}")
    if preset:
        # flags and --brand override the preset, so preset goes in first
        merged = dict(preset)
        merged.update({k: v for k, v in data.items() if v not in (None, "", [], {})})
        # colours: shallow-merge
        colors = dict(preset.get("colors") or {})
        colors.update(data.get("colors") or {})
        merged["colors"] = colors
        handles = dict(preset.get("handles") or {})
        handles.update(data.get("handles") or {})
        merged["handles"] = handles
        data = merged
        if not brand_dir and preset_path:
            brand_dir = preset_path.parent
    return data, brand_dir


def resolve_color_set(data, args):
    c = dict(DEFAULT_COLORS)
    src = data.get("colors") or {}
    # kit.json uses primary/accent/light/dark
    for key in ("primary", "accent", "light", "dark", "glow_a", "glow_b", "highlight", "screen", "ink"):
        if src.get(key):
            c[key] = hx(src[key])
    # optional phone_cover colour block
    pc = data.get("phone_cover") or {}
    for key, val in pc.items():
        if key in c or key in ("glow_a", "glow_b", "highlight", "screen", "ink", "chip_bg"):
            try:
                c[key if key != "chip_bg" else "light"] = hx(val)
            except Exception:
                pass
    if args.primary:
        c["primary"] = hx(args.primary)
    if args.accent:
        c["accent"] = hx(args.accent)
        if not (data.get("colors") or {}).get("highlight") and not args.highlight_color:
            c["highlight"] = hx(args.accent)
    if args.light:
        c["light"] = hx(args.light)
    if args.dark:
        c["dark"] = hx(args.dark)
    if args.highlight_color:
        c["highlight"] = hx(args.highlight_color)
    if getattr(args, "glow_a", None):
        c["glow_a"] = hx(args.glow_a)
    if getattr(args, "glow_b", None):
        c["glow_b"] = hx(args.glow_b)
    # derive glows if the user only gave primary/accent
    if "glow_a" not in src and not pc.get("glow_a") and not getattr(args, "glow_a", None):
        c["glow_a"] = c.get("glow_a") or c["primary"]
    if "glow_b" not in src and not pc.get("glow_b") and not getattr(args, "glow_b", None):
        c["glow_b"] = c.get("glow_b") or c["accent"]
    return c


def show_handle(h, platform=None):
    """How a handle is written on screen. Twitch names are shown without "@" (that is how
    Twitch shows them); every other platform gets one "@"."""
    h = str(h or "").strip()
    if not h:
        return h
    if (platform or "").lower() == "twitch":
        return h.lstrip("@")
    return h if h.startswith("@") else "@" + h


def first_handle(handles, explicit, platform=None):
    if explicit:
        return show_handle(explicit, platform)
    if not handles:
        return None
    for key in ("instagram", "tiktok", "youtube", "twitch"):
        if handles.get(key):
            return show_handle(handles[key], key)
    for k, v in handles.items():
        if v:
            return show_handle(v, k)
    return None


def find_avatar(args, data, brand_dir, preset_path):
    if args.avatar:
        p = Path(args.avatar)
        if not p.is_file():
            sys.exit(f"make_phone_cover: --avatar not found: {p}")
        return p
    candidates = []
    for key in ("avatar", "pfp", "mascot", "logo"):
        if data.get(key):
            candidates.append(data[key])
    if brand_dir:
        for name in (
            "avatar.png", "avatar.jpg", "pfp.png", "pfp.jpg",
            "mascot.png", "logo_circle.png", "logo.png",
        ):
            candidates.append(brand_dir / name)
    if preset_path:
        for key in ("avatar", "badge"):
            pass
        av = data.get("avatar")
        if av:
            candidates.insert(0, (preset_path.parent / av) if not Path(av).is_absolute() else Path(av))
    for c in candidates:
        if not c:
            continue
        p = _find_file(c, brand_dir)
        if p:
            return p
    return None


def _find_file(c, brand_dir):
    """A brand file as given, or inside brand_dir. (v2.9.1 joined brand_dir twice for a
    relative --brand like "brand", so brand/logo_circle.png was never found and the
    cover fell back to initials with no corner badge.)"""
    p = Path(c)
    if p.is_file():
        return p
    if not p.is_absolute() and brand_dir:
        q = Path(brand_dir) / p
        if q.is_file():
            return q
    return None


def find_badge(args, data, brand_dir, preset_path):
    if args.no_badge:
        return None
    if args.badge:
        p = Path(args.badge)
        if not p.is_file():
            sys.exit(f"make_phone_cover: --badge not found: {p}")
        return p
    paths = []
    if data.get("badge"):
        paths.append(data["badge"])
    if brand_dir:
        for name in ("badge.png", "corner_badge.png", "logo_circle.png"):
            paths.append(brand_dir / name)
    if preset_path and data.get("badge"):
        b = data["badge"]
        paths.insert(0, (preset_path.parent / b) if not Path(b).is_absolute() else Path(b))
    for c in paths:
        p = _find_file(c, brand_dir)
        if p:
            return p
    return None


def initials_avatar(name, colors, size=800):
    """Simple initials badge, same idea as make_brand_kit.py, used only when no avatar is given."""
    words = re.findall(r"[A-Za-z0-9]+", name or "")
    if not words:
        ini = "?"
    elif len(words) == 1:
        ini = words[0][:2].upper()
    else:
        ini = (words[0][0] + words[1][0]).upper()
    im = Image.new("RGB", (size, size), colors["primary"])
    d = ImageDraw.Draw(im)
    # accent ring
    d.ellipse((8, 8, size - 9, size - 9), outline=colors["accent"], width=max(8, size // 40))
    # font
    _, _, chip_font, _ = load_fonts()
    f = chip_font(size * 0.42)
    d.text((size / 2, size / 2), ini, font=f, fill=colors["light"], anchor="mm")
    return im


# --------------------------------------------------------------------------- handset
def key_phone_rgb(src_rgb):
    a = np.asarray(src_rgb.convert("RGB")).astype(np.float32)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    teal = np.minimum(G, B) - R
    fg = np.clip((62 - teal) / 34, 0, 1)
    green = np.clip(((G - np.maximum(R, B)) - 40) / 50, 0, 1)
    alpha = fg * (1 - green)
    a[..., 1] = np.where(green > 0, np.minimum(G, np.maximum(R, B) + 6), G)
    edge = (fg > 0) & (fg < 1)
    a[..., 2] = np.where(edge, np.minimum(B, (R + G) / 2 + 10), a[..., 2])
    rgba = np.dstack([a, alpha * 255]).clip(0, 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def phone_layer(phone_path):
    src = Image.open(phone_path)
    if src.mode != "RGBA" or np.asarray(src.split()[-1]).mean() > 250:
        # RGB, or an opaque RGBA: key the teal studio background out
        src = key_phone_rgb(src.convert("RGB"))
    else:
        src = src.convert("RGBA")
    # Resize so the handset matches the native * SG placement used by the template.
    sw, sh = round(PHONE_NATIVE[0] * SG), round(PHONE_NATIVE[1] * SG)
    src = src.resize((sw, sh), Image.Resampling.LANCZOS)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    _alpha_paste(lay, src, (OX, OY))
    quad = QUAD4_NATIVE * SG + np.float32([OX, OY])
    # Drop the dim fingertips that peek out on the phone's left side.
    TL, BL = quad[0], quad[3]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    xe = TL[0] + (BL[0] - TL[0]) * (yy - TL[1]) / (BL[1] - TL[1]) - 122
    keep = np.clip((xx - xe) / 6, 0, 1)
    al = np.asarray(lay.split()[3]).astype(np.float32) * keep
    lay.putalpha(Image.fromarray(al.astype(np.uint8)))
    return lay, quad


# --------------------------------------------------------------------------- screen chrome (in-game feed icons)
def heart(d, cx, cy, w, col, lw):
    pts = []
    for i in range(0, 361, 2):
        t = math.radians(i)
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * w / 34, cy - y * w / 34 - w * 0.05))
    d.line(pts + [pts[0]], fill=col, width=int(lw), joint="curve")


def bubble(d, cx, cy, w, col, lw, bgc):
    r = w / 2
    x0, y0, x1, y1 = cx - r, cy - r * 0.9, cx + r, cy + r * 0.9
    d.rounded_rectangle((x0, y0, x1, y1), radius=int(r * 0.42), outline=col, width=int(lw))
    d.polygon(
        [(x0 - lw, y1 - r * 0.55), (x0 - lw, y1 + lw), (x0 + r * 0.6, y1 + lw), (x0 + r * 0.6, y1 - r * 0.55)],
        fill=bgc,
    )
    d.line([(x0 + lw / 2, y1 - r * 0.55), (x0 - r * 0.08, y1 + r * 0.02)], fill=col, width=int(lw))
    d.line([(x0 - r * 0.08, y1 + r * 0.02), (x0 + r * 0.62, y1 - lw / 2)], fill=col, width=int(lw))


def home(d, cx, cy, w, col, lw):
    x0, x1 = cx - w / 2, cx + w / 2
    yr = cy - w * 0.06
    yt = cy - w * 0.5
    yb = cy + w * 0.45
    d.line([(x0, yr), (cx, yt), (x1, yr)], fill=col, width=int(lw), joint="curve")
    d.rounded_rectangle((x0 + w * 0.13, yr - 2, x1 - w * 0.13, yb), radius=int(w * 0.1), outline=col, width=int(lw))


def eye(d, cx, cy, w, col, bgc):
    top = [(cx + w / 2 * math.cos(t), cy - w * 0.36 * math.sin(t)) for t in np.linspace(0, math.pi, 50)]
    bot = [(cx + w / 2 * math.cos(t), cy - w * 0.36 * math.sin(t)) for t in np.linspace(math.pi, 2 * math.pi, 50)]
    d.polygon(top + bot, fill=col)
    r = w * 0.2
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=bgc)
    r = w * 0.11
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)


def prepare_photo(im):
    arr = np.asarray(im.convert("RGB")).astype(np.float32) / 255
    out = Image.fromarray((arr ** (1 / 1.25) * 255).astype(np.uint8))
    out = ImageEnhance.Contrast(out).enhance(1.08)
    out = ImageEnhance.Color(out).enhance(1.08)
    return out


def crop_to(im, box, size):
    x0, y0, x1, y1 = box
    return im.crop((x0, y0, x1, y1)).resize(size, Image.Resampling.LANCZOS)


def screen_content(SWp, SHp, photo, photo_crop, peek, peek_crop, peek_lift,
                   handle, hook, highlight, avatar, colors, fonts):
    hook_font, handle_font, _, _ = fonts
    ink, screen, sun = colors["ink"], colors["screen"], colors["highlight"]
    u = SWp / 758
    scr = Image.new("RGBA", (SWp, SHp), screen + (255,))
    d = ImageDraw.Draw(scr)
    photo_h = int(390 * u)
    ph = prepare_photo(photo)
    ph = crop_to(ph, photo_crop, (SWp, photo_h))
    scr.paste(ph, (0, 0))
    y = photo_h
    av = circle_crop(avatar, int(66 * u))
    scr.alpha_composite(av, (int(34 * u), int(y + 26 * u)))
    d.text((int(114 * u), int(y + 59 * u)), handle, font=handle_font(44 * u), fill=ink, anchor="lm")
    lines = list(hook)
    size = 150 * u
    while max(d.textlength(l, font=hook_font(size)) for l in lines) > SWp - 80 * u:
        size -= 2
        if size < 48 * u:
            break
    ft = hook_font(size)
    step = size * 0.9
    yy = y + 100 * u
    hi = (highlight or "").strip()
    for i, ln in enumerate(lines):
        hit = False
        if hi:
            if ln == hi or (hi in ln and i == len(lines) - 1) or ln.lower() == hi.lower():
                hit = True
        if hit:
            wl = d.textlength(ln, font=ft)
            d.rounded_rectangle(
                (int(24 * u), int(yy + size * 0.42), int(40 * u + wl + 18 * u), int(yy + size * 1.02)),
                radius=int(18 * u),
                fill=sun,
            )
        d.text((int(34 * u), int(yy)), ln, font=ft, fill=ink, anchor="la")
        yy += step
    ry = yy + size * 0.32 + 30 * u
    heart(d, 62 * u, ry, 50 * u, ink, 4.4 * u)
    bubble(d, 148 * u, ry, 44 * u, ink, 4.4 * u, screen)
    nav_h = int(104 * u)
    ny = int(ry + 46 * u)
    peek_h = SHp - nav_h - ny
    if peek is not None and peek_h > 0:
        cp = peek.convert("RGB")
        if peek_lift:
            cp = lift_shadows(cp)
        # v2.9.2: the peek always FILLS the space down to the nav bar (no empty band under a
        # 2-line hook). Crop the source to exactly that shape (never stretched), keeping the
        # centre and top of the chosen peek crop.
        x0, y0, x1, y1 = peek_crop
        want = SWp / peek_h                      # width / height of the space to fill
        cw2 = x1 - x0
        ch2 = cw2 / want
        if ch2 > cp.height:                      # too tall for the image: narrow it instead
            ch2 = cp.height
            cw2 = ch2 * want
        cx = (x0 + x1) / 2
        bx0 = int(round(min(max(0, cx - cw2 / 2), cp.width - cw2)))
        by0 = int(round(min(max(0, y0), cp.height - ch2)))
        box = (bx0, by0, bx0 + int(round(cw2)), by0 + int(round(ch2)))
        scr.paste(crop_to(cp, box, (SWp, peek_h)), (0, ny))
    d.rectangle((0, SHp - nav_h, SWp, SHp), fill=screen)
    d.line([(0, SHp - nav_h), (SWp, SHp - nav_h)], fill=(220, 220, 224), width=max(1, int(1.5 * u)))
    ncy = SHp - nav_h / 2 - 8 * u
    mid = SWp / 2
    home(d, 120 * u, ncy, 42 * u, (66, 68, 74), 3.8 * u)
    eye(d, mid, ncy, 52 * u, ink, screen)
    heart(d, SWp - 120 * u, ncy, 44 * u, (66, 68, 74), 3.8 * u)
    d.rounded_rectangle((mid - 80 * u, SHp - 22 * u, mid + 80 * u, SHp - 15 * u), radius=int(4 * u), fill=sun)
    return scr


def glass(SWp, SHp):
    ys, xs = np.mgrid[0:SHp, 0:SWp].astype(np.float32)
    p = (xs / SWp) * 0.55 + (ys / SHp) * 0.45
    sheen = np.clip(1 - np.abs(p - 0.16) / 0.11, 0, 1) ** 2 * 26 + np.clip((0.40 - p) / 0.40, 0, 1) * 8
    top = np.clip(1 - ys / (SHp * 0.012), 0, 1) * 30
    lay = np.zeros((SHp, SWp, 4), np.float32)
    lay[..., :3] = 255
    lay[..., 3] = sheen
    sh = np.zeros((SHp, SWp, 4), np.float32)
    sh[..., 3] = top
    return Image.fromarray(lay.astype(np.uint8), "RGBA"), Image.fromarray(sh.astype(np.uint8), "RGBA")


def draw_chip(base, avatar, short_name, colors, chip_font):
    x, y = 48 * SCALE, 64 * SCALE
    name = (short_name or "").strip().upper() or "CHANNEL"
    f = chip_font(42 * SCALE)
    # measure on a dummy
    dummy = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    tw = tracked_width(dummy, name, f, 5 * SCALE)
    chip_w = max(330 * SCALE, int(80 * SCALE + tw + 24 * SCALE))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((x, y + 8 * SCALE, x + chip_w, y + 80 * SCALE), radius=36 * SCALE, fill=(4, 20, 24, 110))
    base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10 * SCALE)))
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((x, y, x + chip_w, y + 72 * SCALE), radius=36 * SCALE, fill=colors["light"] + (245,))
    c.alpha_composite(circle_crop(avatar, 60 * SCALE), (x + 7 * SCALE, y + 6 * SCALE))
    tracked(d, name, x + 80 * SCALE, y + 9 * SCALE, f, colors["primary"], 5 * SCALE)
    base.alpha_composite(c)


def draw_badge(base, badge_path, quad):
    b = Image.open(badge_path).convert("RGBA").resize((214 * SCALE, 214 * SCALE), Image.Resampling.LANCZOS)
    if b.getchannel("A").getextrema()[0] == 255:
        # v2.9.2: a square logo with no transparency is cut to a circle, like the avatar
        b = circle_crop(b, 214 * SCALE)
    tr = quad[1]
    xy = (min(int(tr[0] - 90 * SCALE), W - 254 * SCALE), int(tr[1] - 236 * SCALE))
    base.alpha_composite(b, xy)


def background(photo, colors, bg_crop):
    im = photo.convert("RGB")
    w, h = im.size
    if bg_crop:
        box = tuple(int(v) for v in bg_crop)
    else:
        # Portrait slice of the still, similar to the house covers (centre-right band of a 16:9 frame).
        bw = int(round(w * (760 / 1920))) if w >= h else w
        x0 = int(round(w * (420 / 1920))) if w >= h else 0
        x1 = min(w, x0 + bw)
        if x1 - x0 < 8:
            x0, x1 = 0, w
        box = (x0, 0, x1, h)
    bg = im.crop(box).resize((W, H), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(70)).convert("RGBA")
    ys = np.linspace(0, 1, H)[:, None]
    a = 0.55 + 0.35 * ys
    g = Image.new("RGBA", (W, H), colors["primary"] + (0,))
    g.putalpha(Image.fromarray((np.broadcast_to(a, (H, W)) * 255).astype(np.uint8)))
    bg.alpha_composite(g)
    bg.alpha_composite(glow_disc((W, H), (int(W * 0.92), int(H * 0.16)), int(W * 0.62), colors["glow_a"], colors["glow_a"], 160, 0))
    bg.alpha_composite(glow_disc((W, H), (int(W * 0.05), int(H * 0.86)), int(W * 0.62), colors["glow_b"], colors["glow_b"], 150, 0))
    return bg


def compose(photo, photo_crop, peek, peek_crop, peek_lift, handle, hook, highlight,
            avatar, badge, short_name, colors, fonts, phone_path, bg_crop):
    im = background(photo, colors, bg_crop)
    lay, quad = phone_layer(phone_path)
    a = lay.split()[3]
    deep = colors["dark"]
    for blur, off, op in [(70, (30, 70), 0.55), (18, (8, 18), 0.35)]:
        sh = Image.new("RGBA", (W, H), deep + (0,))
        sh.putalpha(a.point(lambda v, op=op: int(v * op)))
        sh = sh.filter(ImageFilter.GaussianBlur(blur))
        tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        tmp.alpha_composite(sh, off)
        im.alpha_composite(tmp)
    tw = np.linalg.norm(quad[1] - quad[0])
    bw = np.linalg.norm(quad[2] - quad[3])
    lh = np.linalg.norm(quad[3] - quad[0])
    rh = np.linalg.norm(quad[2] - quad[1])
    SWp = int(round(max(tw, bw) * 1.5))
    SHp = int(round(max(lh, rh) * 1.5))
    scr = screen_content(SWp, SHp, photo, photo_crop, peek, peek_crop, peek_lift,
                         handle, hook, highlight, avatar, colors, fonts)
    sheen, ishadow = glass(SWp, SHp)
    scr.alpha_composite(sheen)
    scr.alpha_composite(ishadow)
    src_q = np.float32([[0, 0], [SWp, 0], [SWp, SHp], [0, SHp]])
    c = quad.mean(axis=0)
    q = c + (quad - c) * 1.006
    M = cv2.getPerspectiveTransform(src_q, q.astype(np.float32))
    warped = cv2.warpPerspective(
        np.asarray(scr), M, (W, H),
        flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0),
    )
    im.alpha_composite(Image.fromarray(warped, "RGBA"))
    im.alpha_composite(lay)
    _, _, chip_font, _ = fonts
    draw_chip(im, avatar, short_name, colors, chip_font)
    if badge:
        draw_badge(im, badge, quad)
    out = im.convert("RGB").resize((1080, 1920), Image.Resampling.LANCZOS)
    return out


def out_prefix(out_arg):
    p = Path(out_arg)
    # A trailing slash, or an existing directory, means "write cover_* into this folder".
    # A suffix-less path like work/cover is a file stem (work/cover_1080x1920.jpg).
    if str(out_arg).endswith(os.sep) or str(out_arg).endswith("/") or (p.exists() and p.is_dir()):
        p.mkdir(parents=True, exist_ok=True)
        return p / "cover"
    p.parent.mkdir(parents=True, exist_ok=True)
    # if user passed .../cover_1080x1920.jpg, strip the size suffix
    name = p.name
    for sfx in ("_1080x1920.jpg", "_1080x1920.png", "_540x960.jpg", ".jpg", ".png"):
        if name.endswith(sfx):
            name = name[: -len(sfx)]
            break
    return p.parent / name


def write_outputs(im, prefix):
    p1080_jpg = Path(str(prefix) + "_1080x1920.jpg")
    p1080_png = Path(str(prefix) + "_1080x1920.png")
    p540 = Path(str(prefix) + "_540x960.jpg")
    im.save(p1080_jpg, quality=95, subsampling=0)
    im.save(p1080_png)
    im.resize((540, 960), Image.Resampling.LANCZOS).save(p540, quality=95, subsampling=0)
    return p1080_jpg, p1080_png, p540


# --------------------------------------------------------------------------- cli
def build_arg_parser():
    ap = argparse.ArgumentParser(
        description="Build a 9:16 in-game phone-style cover for a Short or Reel."
    )
    src = ap.add_argument_group("main frame")
    src.add_argument("--video", help="Video to pull the main frame from")
    src.add_argument("--time", type=float, help="Timestamp in seconds (with --video)")
    src.add_argument("--still", help="Main frame already saved as an image")
    src.add_argument("--crop", default="auto", help="x0,y0,x1 or x0,y0,x1,y1 on the still (default: auto)")
    peek = ap.add_argument_group("peek frame (optional, a different beat or Short)")
    peek.add_argument("--peek-video")
    peek.add_argument("--peek-time", type=float)
    peek.add_argument("--peek", "--peek-still", dest="peek_still", help="Peek frame already saved as an image")
    peek.add_argument("--peek-crop", default="auto")
    peek.add_argument("--peek-lift", action="store_true", help="Lift shadows on a dark peek frame")
    peek.add_argument("--no-peek", action="store_true",
                      help="Leave the area under the hook blank (default: fill it with the lower part of the main frame)")
    hook = ap.add_argument_group("hook")
    hook.add_argument("--hook", help="3-5 word hook. Use ' / ' between lines, or pass --hook-line.")
    hook.add_argument("--hook-line", action="append", default=[], help="One hook line (repeat)")
    hook.add_argument("--highlight", default="", help="Punch word or line that gets the highlight bar")
    brand = ap.add_argument_group("brand")
    brand.add_argument("--brand", help="brand/ folder (kit.json + logo_circle.png) or a kit.json / preset.json")
    brand.add_argument("--preset", help="Name of a json file in tools/presets/")
    brand.add_argument("--preset-file", help="Path to a preset json")
    brand.add_argument("--handle", help="@handle as it should appear on the post")
    brand.add_argument("--handle-platform", help="platform of --handle (twitch = shown without @)")
    brand.add_argument("--name", help="Channel name (used for the top chip if --short-name is omitted)")
    brand.add_argument("--short-name", help="Short name on the top chip, usually 8-12 letters")
    brand.add_argument("--avatar", help="Square profile picture or logo")
    brand.add_argument("--badge", help="Optional corner badge (transparent PNG)")
    brand.add_argument("--no-badge", action="store_true")
    brand.add_argument("--primary", help="Brand primary / chip text and background wash (#hex)")
    brand.add_argument("--accent")
    brand.add_argument("--light", help="Chip background")
    brand.add_argument("--dark", help="Shadow colour")
    brand.add_argument("--highlight-color", help="Hook highlight bar colour (#hex)")
    brand.add_argument("--glow-a", help="Upper background glow (#hex)")
    brand.add_argument("--glow-b", help="Lower background glow (#hex)")
    ap.add_argument("--phone", help="Handset PNG (RGBA or RGB on a teal studio background)")
    ap.add_argument("--font-dir")
    ap.add_argument("--bg-crop", help="x0,y0,x1,y1 of the blurred background slice on the still")
    ap.add_argument("--out", required=True, help="Output folder or file stem")
    ap.add_argument("--compare", help="Optional reference 1080x1920 image to write a side-by-side next to the output")
    return ap


def main(argv=None):
    args = build_arg_parser().parse_args(argv)
    lines = hook_lines(args.hook, args.hook_line, args.highlight)
    warn = check_hook(lines)
    if warn:
        print("NOTE:", warn, file=sys.stderr)

    preset, preset_path = resolve_preset(args.preset, args.preset_file)
    if not args.brand and not preset and Path("brand/kit.json").is_file():
        # v2.9.2: a brand kit in ./brand is used even when --brand is left out, so the
        # avatar and corner badge are never silently replaced by initials.
        args.brand = "brand"
        print("NOTE: using the brand kit in ./brand (pass --brand to pick another).", file=sys.stderr)
    data, brand_dir = load_brand(args.brand, preset, preset_path)
    colors = resolve_color_set(data, args)

    handle = first_handle(data.get("handles") or {}, args.handle, args.handle_platform)
    if not handle:
        sys.exit("make_phone_cover: pass --handle or a brand kit / preset with a handle")
    short_name = args.short_name or args.name or data.get("short_name") or data.get("name")
    if not short_name:
        sys.exit("make_phone_cover: pass --name / --short-name or a brand kit with a name")

    fonts = load_fonts(args.font_dir)
    claimed = [k for k in ("avatar", "mascot") if data.get(k) or data.get(f"{k}_provided")]
    avatar_path = find_avatar(args, data, brand_dir, preset_path)
    if avatar_path:
        avatar = Image.open(avatar_path).convert("RGB")
    elif claimed:
        sys.exit("ERROR: the brand kit says a " + " or ".join(claimed) +
                 " is part of this look, but the file was not found, so an initials badge was not used. "
                 "FIX: put avatar.png or mascot.png in the brand folder, or pass --avatar / --mascot.")
    else:
        avatar = initials_avatar(short_name, colors)
        print("WARNING: no avatar, mascot or logo was found, so this cover uses an initials badge. "
              "That is a starter, not their look. Pass --avatar or --mascot, or a --brand folder with "
              "avatar.png, mascot.png or logo_circle.png.", file=sys.stderr)
    badge = find_badge(args, data, brand_dir, preset_path)
    if not badge and not args.no_badge:
        print("NOTE: no corner badge found (brand/logo_circle.png or --badge); the corner is left empty.", file=sys.stderr)

    tmp = tempfile.TemporaryDirectory(prefix="phone_cover_")
    tmp_dir = Path(tmp.name)
    if args.still:
        photo_path = Path(args.still)
        if not photo_path.is_file():
            sys.exit(f"make_phone_cover: --still not found: {photo_path}")
    elif args.video:
        if args.time is None:
            sys.exit("make_phone_cover: --video needs --time (seconds)")
        photo_path = extract_frame(args.video, args.time, tmp_dir / "main.jpg")
    else:
        sys.exit("make_phone_cover: pass --still or --video plus --time")
    photo = Image.open(photo_path).convert("RGB")

    # Photo aspect on the phone screen is 758:390 (width:height).
    photo_aspect = 758 / 390
    photo_crop = parse_crop(args.crop, photo, photo_aspect)

    peek = peek_crop = None
    peek_lift = bool(args.peek_lift)
    peek_src = None
    if args.peek_still:
        peek_src = Path(args.peek_still)
        if not peek_src.is_file():
            sys.exit(f"make_phone_cover: --peek not found: {peek_src}")
    elif args.peek_video:
        if args.peek_time is None:
            sys.exit("make_phone_cover: --peek-video needs --peek-time")
        peek_src = extract_frame(args.peek_video, args.peek_time, tmp_dir / "peek.jpg")
    if peek_src:
        peek = Image.open(peek_src).convert("RGB")
        peek_crop = parse_crop(args.peek_crop, peek, photo_aspect)
    elif not args.no_peek:
        # v2.9.2: no peek given. Fill the rest of the screen with the lower part of the main
        # frame (like the next post in a feed) instead of leaving a blank band.
        peek = photo
        pw, ph_ = photo.size
        peek_crop = (0, int(ph_ * 0.35), pw, ph_)
        print("NOTE: no --peek given; the bottom of the screen shows the lower part of the main frame. "
              "A different beat (--peek-video/--peek-time) usually looks better.", file=sys.stderr)

    phone_path = Path(args.phone) if args.phone else (ASSETS / "phone_handset.png")
    if not phone_path.is_file():
        sys.exit(f"make_phone_cover: handset asset not found: {phone_path}")

    bg_crop = None
    if args.bg_crop:
        parts = [int(float(p)) for p in args.bg_crop.replace("x", ",").split(",") if p.strip()]
        if len(parts) != 4:
            sys.exit("make_phone_cover: --bg-crop needs x0,y0,x1,y1")
        bg_crop = parts

    im = compose(
        photo, photo_crop, peek, peek_crop, peek_lift,
        handle, lines, args.highlight, avatar, badge, short_name,
        colors, fonts, phone_path, bg_crop,
    )
    prefix = out_prefix(args.out)
    paths = write_outputs(im, prefix)
    print("wrote", paths[0])
    print("wrote", paths[1])
    print("wrote", paths[2])
    print("hook lines:", " / ".join(lines))
    print("handle:", handle, "chip:", (short_name or "").upper())
    print("avatar:", avatar_path or "initials badge (no avatar found)", "| badge:", badge or "none")
    print("crop:", photo_crop, "peek crop:", peek_crop)
    print("fonts:", fonts[3])

    if args.compare:
        ref = Image.open(args.compare).convert("RGB").resize((1080, 1920), Image.Resampling.LANCZOS)
        # side by side + abs diff
        pair = Image.new("RGB", (1080 * 3, 1920))
        pair.paste(ref, (0, 0))
        pair.paste(im, (1080, 0))
        a = np.asarray(ref).astype(np.int16)
        b = np.asarray(im).astype(np.int16)
        diff = np.abs(a - b)
        mae = float(diff.mean())
        # amplify residual for a visible pane
        vis = np.clip(diff * 4, 0, 255).astype(np.uint8)
        pair.paste(Image.fromarray(vis), (2160, 0))
        cmp_path = Path(str(prefix) + "_compare.jpg")
        pair.resize((1080 * 3 // 2, 1920 // 2), Image.Resampling.LANCZOS).save(cmp_path, quality=92, subsampling=0)
        # also a half-size 540 compare? keep this one
        print(f"compare: MAE {mae:.2f}  (0 is identical). wrote {cmp_path}  (left=reference, mid=new, right=diff x4)")
        if mae < 4:
            print("compare: very close to the reference.")
        elif mae < 12:
            print("compare: close to the reference (small type or crop differences are normal).")
        else:
            print("compare: noticeable differences; check the compare image.")

    tmp.cleanup()
    return 0


if __name__ == "__main__":
    sys.exit(main())
