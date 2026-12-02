#!/usr/bin/env python3
"""The three long-form looks: title card, act card, lower third and end card, drawn for 16:9.

  broadcast  (the default)  A live-sports package: a name bug, a full-width plate that slides in, a big act number.
  film                      A film title: letterbox bars, a serif title, a quiet accent hairline, grain on the footage.
  crest                     A prestige seal: a round crest with the channel's initials, then the name in a serif.

Every look draws over REAL footage (the card is a transparent PNG on a graded clip), in the creator's
own colours from brand/kit.json, using only fonts in this pack. Nothing here invents words: the name
comes from the kit, the title and act words come from the cut list, and the end-card words are the
creator's own (kit endcard_headline / endcard_subline), or blank.

Pick one:   brand/kit.json  "longform_look": "broadcast" | "film" | "crest"
            or the cut list "longform_look" (wins over the kit).  No pick means broadcast.

See your work before anyone else does (this is the self-check, see AGENTS.md):
  python3 tools/longform_looks.py --brand brand --still frame.jpg --out brand/longform_looks_preview.jpg
  python3 tools/longform_looks.py --list

Small text is never smaller than MIN_PX (34 px on the 1920x1080 frame) so it still reads on a phone.
"""
import argparse, json, re, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

PACK = Path(__file__).resolve().parent.parent
FONTS = PACK / "fonts"
W, H = 1920, 1080
MIN_PX = 34
DEFAULT_LOOK = "broadcast"

LOOKS = {
    "broadcast": {"label": "Broadcast", "alias": ["b", "sports", "sport", "broadcaster", "stinger"],
                  "line": "A live-sports package: a name bug, a plate that slides in, a big act number, and a lower third that sits on the action."},
    "film": {"label": "Film title", "alias": ["a", "letterbox", "cinematic", "cinema", "movie"],
             "line": "Letterbox bars, a serif title and a thin accent line over softly graded, grainy footage."},
    "crest": {"label": "Compass crest", "alias": ["c", "compass", "emblem", "seal"],
              "line": "A round crest with the channel's initials, then the name in a serif, over softly graded footage."},
}
NUM_WORDS = ["ZERO", "ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT", "NINE", "TEN"]


def list_looks():
    return "\n".join(f"  {k:<10} {v['label']}: {v['line']}" + ("   (default)" if k == DEFAULT_LOOK else "")
                     for k, v in LOOKS.items())


def resolve_look(name):
    """Name, letter or nickname -> 'broadcast' | 'film' | 'crest'. Empty means the default."""
    n = (name or "").strip().lower()
    if not n:
        return DEFAULT_LOOK
    for k, v in LOOKS.items():
        if n == k or n in v["alias"]:
            return k
    raise ValueError(f"unknown long-form look {name!r}. Pick one of:\n{list_looks()}")


def pick_look(kit, cutlist=None):
    """Cut list wins, then the kit, then the default."""
    return resolve_look((cutlist or {}).get("longform_look") or (kit or {}).get("longform_look") or "")


# ---------- small helpers ----------
def hx(s, fallback):
    s = (s or "").lstrip("#")
    try:
        return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
    except Exception:
        return fallback


def colors_from_kit(kit):
    c = (kit or {}).get("colors") or {}
    return {"primary": hx(c.get("primary"), (0x1A, 0x1A, 0x1C)), "accent": hx(c.get("accent"), (0xE3, 0xC7, 0x7E)),
            "light": hx(c.get("light"), (0xF8, 0xF4, 0xEA)), "dark": hx(c.get("dark"), (0x11, 0x11, 0x14))}


def _lum(c):
    def ch(v):
        v /= 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def readable(fg, bg, light):
    """The creator's accent if it reads on this background (3:1 for big text), else their light colour."""
    return fg if contrast(fg, bg) >= 3.0 else light


def _font(name, size, axis=None):
    f = ImageFont.truetype(str(FONTS / name), int(size))
    if axis is not None:
        try:
            f.set_variation_by_axes([axis])
        except Exception:
            pass
    return f


def oswald(size, w=700):
    return _font("Oswald-VariableFont_wght.ttf", max(size, MIN_PX if size < MIN_PX else size), w)


def serif(size):
    return _font("DMSerifDisplay-Regular.ttf", max(size, MIN_PX))


def mont(size, w=600):
    return _font("Montserrat-VariableFont_wght.ttf", max(size, MIN_PX), w)


def anton(size):
    return _font("Anton-Regular.ttf", size)


def fit(d, text, maker, size, max_w, floor=56):
    """Largest font <= size where text fits max_w. Never below floor (then it is wrapped by the caller)."""
    while size > floor:
        f = maker(size)
        if d.textlength(text, font=f) <= max_w:
            return f, size
        size -= 4
    return maker(floor), floor


def wrap2(d, text, maker, size, max_w, floor=56):
    """Wrap to at most two balanced lines, shrinking from size until it fits."""
    raw = " ".join((text or "").split())
    if not raw:
        return [], maker(size), size
    words = raw.split()
    while size >= floor:
        f = maker(size)
        if d.textlength(raw, font=f) <= max_w:
            return [raw], f, size
        best = None
        for i in range(1, len(words)):
            a, b = " ".join(words[:i]), " ".join(words[i:])
            wa, wb = d.textlength(a, font=f), d.textlength(b, font=f)
            if wa <= max_w and wb <= max_w:
                m = max(wa, wb)
                if best is None or m < best[0]:
                    best = (m, [a, b])
        if best:
            return best[1], f, size
        size -= 4
    f = maker(floor)
    return [raw], f, floor


def scrim(im, box, alpha=120, blur=40):
    """A soft dark patch behind small type on bright footage (no hard edge)."""
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).rectangle(box, fill=(0, 0, 0, alpha))
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(blur)))


def shadow(d, xy, text, font, fill, off=3, anchor="lm", alpha=170):
    d.text((xy[0] + off, xy[1] + off), text, font=font, fill=(0, 0, 0, alpha), anchor=anchor)
    d.text(xy, text, font=font, fill=fill, anchor=anchor)


def initials(kit):
    ini = ((kit or {}).get("initials") or "").strip()
    if ini:
        return ini.upper()[:3]
    name = ((kit or {}).get("short_name") or (kit or {}).get("name") or "").strip()
    words = [w for w in re.split(r"[^A-Za-z0-9]+", name) if w]
    if len(words) >= 2:
        return (words[0][0] + words[1][0]).upper()
    return (words[0][:2] if words else "?").upper()


def brand_name(kit):
    return ((kit or {}).get("short_name") or (kit or {}).get("name") or "").strip()


def act_number(kicker, label):
    for s in (kicker or "", label or ""):
        m = re.search(r"\b(?:act|part|chapter)\s*(\d{1,2})\b", s, re.I)
        if m:
            return int(m.group(1))
    return None


def make_crest(kit, colors, size):
    """A round seal in the creator's accent: ring, ticks, compass star, initials. Drawn 4x then shrunk."""
    import math
    s = 4
    S = size * s
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cx = cy = S / 2
    r = S * 0.48
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([cx - r, cy - r + 10 * s, cx + r, cy + r + 10 * s], fill=(0, 0, 0, 110))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(14 * s / 4)))
    d = ImageDraw.Draw(im)
    acc, light, dark = colors["accent"], colors["light"], colors["dark"]
    disc = tuple(int(v * 0.55) for v in dark)
    gold = acc + (255,)
    dim = tuple(int(v * 0.72) for v in acc) + (255,)
    hi = tuple(min(255, int(v + (255 - v) * 0.45)) for v in acc) + (255,)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=disc + (240,))

    def ring(rad, wd, fill):
        d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=fill, width=int(wd))
    ring(r - 2 * s, 5.5 * s, gold)
    ring(r - 14 * s, 2.2 * s, dim)
    ring(r - 22 * s, 1.4 * s, hi)
    for i in range(72):
        a = math.radians(i * 5)
        major = i % 6 == 0
        r1, r0 = r - (10 * s if major else 14 * s), r - 6 * s
        d.line([(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a))],
               fill=hi if major else gold, width=int((2.4 if major else 1.4) * s))

    def arm(ang, long, short, fa, fb):
        a, p = math.radians(ang), math.radians(ang + 90)
        tip = (cx + long * math.cos(a), cy + long * math.sin(a))
        l = (cx + short * math.cos(p), cy + short * math.sin(p))
        rr = (cx - short * math.cos(p), cy - short * math.sin(p))
        d.polygon([(cx, cy), tip, l], fill=fa)
        d.polygon([(cx, cy), tip, rr], fill=fb)
    long, short = r - 48 * s, 18 * s
    arm(-90, long, short, hi, gold)
    arm(0, long * .92, short, gold, dim)
    arm(90, long * .92, short, gold, dim)
    arm(180, long * .92, short, hi, dim)
    for a in (45, 135, 225, 315):
        arm(a, long * .62, short * .62, dim, gold)
    ir = 58 * s
    d.ellipse([cx - ir, cy - ir, cx + ir, cy + ir], fill=disc + (250,))
    ring(ir, 2 * s, gold)
    txt = initials(kit)
    fs = int({1: 62, 2: 52, 3: 40}.get(len(txt), 40) * s)
    f = ImageFont.truetype(str(FONTS / "DMSerifDisplay-Regular.ttf"), fs)
    d.text((cx, cy - 2 * s), txt, font=f, fill=light + (255,), anchor="mm")
    return im.resize((size, size), Image.Resampling.LANCZOS)


def _paste_crest(im, kit, colors, size, cx, cy):
    c = make_crest(kit, colors, size)
    im.alpha_composite(c, (int(cx - size / 2), int(cy - size / 2)))


# ---------- the background grade (an ffmpeg filter chain fragment, applied to the footage) ----------
BG_FILTER = {
    "broadcast": "eq=brightness=-0.04:saturation=1.05:contrast=1.04,vignette=PI/6",
    "film": "eq=brightness=-0.10:contrast=1.14:saturation=0.86,gblur=sigma=1.0,vignette=PI/4,noise=alls=6:allf=t",
    "crest": "crop=1728:972:96:50,scale=1920:1080:flags=lanczos,eq=brightness=-0.10:contrast=1.08:saturation=0.92,gblur=sigma=0.9,vignette=PI/4",
}


def bg_filter(look):
    return BG_FILTER[resolve_look(look)]


def overlay_expr(look):
    """x position of the card PNG over time (broadcast slides in from the left; the others only fade)."""
    if resolve_look(look) == "broadcast":
        return "-1920*pow(1-min(t/0.45,1),3)"
    return "0"


# ---------- the cards ----------
def draw_card(look, kind, text, kicker, sub, kit, dest=None):
    """kind: title | act | end.  Returns a 1920x1080 RGBA image (and saves it if dest)."""
    look = resolve_look(look)
    kit = kit or {}
    col = colors_from_kit(kit)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    name = brand_name(kit)
    text = " ".join((text or "").split())
    kicker = " ".join((kicker or "").split())
    sub = " ".join((sub or "").split())
    if kind == "end":
        head, subl = (kit.get("endcard_headline") or "").strip(), (kit.get("endcard_subline") or "").strip()
        {"broadcast": _b_end, "film": _a_end, "crest": _c_end}[look](im, d, kit, col, name, head, subl)
    else:
        {"broadcast": _b_card, "film": _a_card, "crest": _c_card}[look](im, d, kit, col, kind, name, text, kicker, sub)
    if dest:
        im.save(dest)
    return im


def draw_lower_third(look, text, sub, kit, dest=None):
    """A compact name plate that sits ABOVE the caption zone (its bottom edge is above y=840)."""
    look = resolve_look(look)
    kit = kit or {}
    col = colors_from_kit(kit)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    text = " ".join((text or brand_name(kit)).split())
    sub = " ".join((sub or "").split())
    {"broadcast": _b_l3, "film": _a_l3, "crest": _c_l3}[look](im, d, kit, col, text, sub)
    if dest:
        im.save(dest)
    return im


def plate_bbox(img):
    """Where a lower third's ink is (for tests and for placing captions). The faint edge of a soft scrim
    (alpha under 24 of 255, about 9%) is not counted: it is not visible on footage."""
    return img.getchannel("A").point(lambda v: 255 if v >= 24 else 0).getbbox()


# -- broadcast --
def _b_bug(d, col, name, tag="LIVE"):
    if not name:
        return
    f = oswald(38, 700)
    nw = d.textlength(name.upper(), font=f)
    pill = tag
    pf = oswald(32, 700)
    pw = d.textlength(pill, font=pf) + 36 if pill else 0
    w = int(30 + nw + (24 + pw if pill else 0) + 30)
    top = 88            # clears the game's own health bar in the top-left corner
    d.rectangle([72, top, 72 + w, top + 76], fill=col["dark"] + (255,))
    d.rectangle([72, top, 82, top + 76], fill=col["accent"] + (255,))
    d.text((106, top + 38), name.upper(), font=f, fill=col["light"] + (255,), anchor="lm")
    if pill:
        x0 = 106 + nw + 24
        d.rounded_rectangle([x0, top + 14, x0 + pw, top + 62], radius=6, fill=(205, 34, 50, 255))
        d.text((x0 + pw / 2, top + 38), pill, font=pf, fill=(255, 255, 255, 255), anchor="mm")


def _b_card(im, d, kit, col, kind, name, text, kicker, sub):
    acc = readable(col["accent"], col["dark"], col["light"])
    tag = kit.get("bug_tag", "LIVE")
    _b_bug(d, col, name, tag)
    if kind == "title":
        y0 = 640
        d.rectangle([0, y0, W, H], fill=col["dark"] + (255,))
        d.rectangle([0, y0, W, y0 + 8], fill=col["accent"] + (255,))
        d.rectangle([0, y0, 14, H], fill=col["accent"] + (255,))
        if kicker:
            d.text((72, y0 + 64), kicker.upper(), font=oswald(40, 600), fill=acc + (255,), anchor="lm")
        lines, f, size = wrap2(d, text.upper(), lambda s: oswald(s, 700), 108, 1740, floor=60)
        gap = size + 12
        top = y0 + 190 - (len(lines) - 1) * gap / 2 + (0 if sub else 30)
        for i, ln in enumerate(lines):
            d.text((72, top + i * gap), ln, font=f, fill=col["light"] + (255,), anchor="lm")
        if sub:
            d.text((72, H - 70), sub, font=oswald(40, 500), fill=col["light"] + (215,), anchor="lm")
        return
    y0 = 780
    d.rectangle([0, y0, W, H], fill=col["dark"] + (255,))
    d.rectangle([0, y0, W, y0 + 8], fill=col["accent"] + (255,))
    d.rectangle([0, y0, 14, H], fill=col["accent"] + (255,))
    n = act_number(kicker, text)
    x = 72
    if n is not None:
        d.text((x, y0 + 165), f"{n:02d}", font=anton(190), fill=acc + (255,), anchor="lm")
        x = 72 + int(d.textlength(f"{n:02d}", font=anton(190))) + 56
    # the big number already says "act 1", so a kicker that only repeats it is dropped; a different kicker
    # (or the "sub" line) shows under the title
    k = kicker.upper() if kicker and kicker.lower() != text.lower() and act_number(kicker, "") is None else ""
    k = k or (sub or "")
    f, _ = fit(d, text.upper(), lambda s: oswald(s, 700), 112 if not k else 100, W - x - 72, floor=56)
    if k:
        d.text((x, y0 + 130), text.upper(), font=f, fill=col["light"] + (255,), anchor="lm")
        d.text((x, y0 + 228), k, font=oswald(40, 600), fill=acc + (255,), anchor="lm")
    else:
        d.text((x, y0 + 165), text.upper(), font=f, fill=col["light"] + (255,), anchor="lm")


def _b_l3(im, d, kit, col, text, sub):
    acc = readable(col["accent"], col["dark"], col["light"])
    f, _ = fit(d, text.upper(), lambda s: oswald(s, 700), 76, 1100, floor=48)
    w = d.textlength(text.upper(), font=f)
    sf = oswald(38, 500)
    if sub:
        w = max(w, d.textlength(sub, font=sf))
    x, y, hh = 72, 690, (148 if sub else 112)
    d.rectangle([x, y, x + 12, y + hh], fill=col["accent"] + (255,))
    d.rectangle([x + 12, y, x + 12 + int(w) + 80, y + hh], fill=col["dark"] + (255,))
    d.text((x + 52, y + (46 if sub else hh / 2)), text.upper(), font=f, fill=col["light"] + (255,), anchor="lm")
    if sub:
        d.text((x + 52, y + 110), sub, font=sf, fill=acc + (255,), anchor="lm")


def _b_end(im, d, kit, col, name, head, subl):
    acc = readable(col["accent"], col["dark"], col["light"])
    y0 = 740
    d.rectangle([0, y0, W, H], fill=col["dark"] + (255,))
    d.rectangle([0, y0, W, y0 + 8], fill=col["accent"] + (255,))
    d.rectangle([0, y0, 12, H], fill=col["accent"] + (255,))
    lines = [(name.upper(), oswald(100, 700), col["light"], 0)]
    if head:
        lines.append((head, oswald(56, 600), acc, 1))
    if subl:
        lines.append((subl, oswald(42, 500), col["light"], 1))
    total = sum(f.size + 22 for _, f, _, _ in lines)
    y = y0 + 8 + (H - y0 - 8 - total) / 2 + lines[0][1].size / 2
    for i, (t, f, c, _) in enumerate(lines):
        if i == 1:
            d.rectangle([72, y - f.size / 2 - 22, 232, y - f.size / 2 - 16], fill=col["accent"] + (255,))
        d.text((72, y), t, font=f, fill=c + (255,), anchor="lm")
        y += f.size + 22


# -- film --
def _letterbox(d, col, bar=138):
    d.rectangle([0, 0, W, bar], fill=(6, 6, 6, 255))
    d.rectangle([0, H - bar, W, H], fill=(6, 6, 6, 255))
    d.rectangle([0, bar, W, bar + 2], fill=col["accent"] + (170,))
    d.rectangle([0, H - bar - 2, W, H - bar], fill=col["accent"] + (170,))


def _a_card(im, d, kit, col, kind, name, text, kicker, sub):
    acc = readable(col["accent"], (10, 20, 24), col["light"])
    _letterbox(d, col)
    if kind == "title":
        if kicker:
            kf = mont(38, 600)
            kw = d.textlength(kicker.upper(), font=kf)
            ky = 430
            d.text((W / 2, ky), kicker.upper(), font=kf, fill=acc + (255,), anchor="mm")
            d.rectangle([W / 2 - kw / 2 - 120, ky, W / 2 - kw / 2 - 28, ky + 2], fill=acc + (255,))
            d.rectangle([W / 2 + kw / 2 + 28, ky, W / 2 + kw / 2 + 120, ky + 2], fill=acc + (255,))
        lines, f, size = wrap2(d, text.upper(), serif, 130, 1560, floor=64)
        gap = size + 14
        top = 590 - (len(lines) - 1) * gap / 2
        for i, ln in enumerate(lines):
            shadow(d, (W / 2, top + i * gap), ln, f, col["light"] + (255,), anchor="mm")
        if sub:
            d.text((W / 2, 780), sub, font=mont(40, 500), fill=col["light"] + (225,), anchor="mm")
        return
    k = kicker.upper() if kicker and kicker.lower() != text.lower() else ""
    if k:
        kf = mont(36, 600)
        kw = d.textlength(k, font=kf)
        d.text((W / 2, 712), k, font=kf, fill=acc + (255,), anchor="mm")
        d.rectangle([W / 2 - kw / 2 - 112, 712, W / 2 - kw / 2 - 24, 714], fill=acc + (255,))
        d.rectangle([W / 2 + kw / 2 + 24, 712, W / 2 + kw / 2 + 112, 714], fill=acc + (255,))
    f, _ = fit(d, text.upper(), serif, 132, 1560, floor=64)
    shadow(d, (W / 2, 810), text.upper(), f, col["light"] + (255,), anchor="mm")
    tw = d.textlength(text.upper(), font=f)
    d.rectangle([W / 2 - tw * 0.21, 898, W / 2 + tw * 0.21, 901], fill=acc + (255,))


def _a_l3(im, d, kit, col, text, sub):
    acc = readable(col["accent"], (10, 20, 24), col["light"])
    f, _ = fit(d, text, serif, 70, 1100, floor=48)
    x, y = 96, 636
    hh = 124 if sub else 80
    scrim(im, (x - 40, y - 24, x + 860, y + hh + 24), blur=28)
    d = ImageDraw.Draw(im)
    d.rectangle([x, y, x + 5, y + hh], fill=col["accent"] + (255,))
    shadow(d, (x + 30, y + 38), text, f, col["light"] + (255,))
    if sub:
        shadow(d, (x + 30, y + 98), sub.upper(), mont(34, 600), acc + (255,), off=2)


def _a_end(im, d, kit, col, name, head, subl):
    acc = readable(col["accent"], (10, 20, 24), col["light"])
    _letterbox(d, col)
    f, _ = fit(d, name, serif, 124, 1500, floor=64)
    y = 255
    shadow(d, (W / 2, y), name, f, col["light"] + (255,), anchor="mm")
    y += f.size // 2 + 34
    d.rectangle([W / 2 - 70, y, W / 2 + 70, y + 3], fill=acc + (255,))
    y += 44
    if head:
        shadow(d, (W / 2, y + 22), head, mont(44, 500), col["light"] + (255,), anchor="mm", off=2)
        y += 66
    if subl:
        shadow(d, (W / 2, y + 22), subl, mont(36, 500), col["light"] + (225,), anchor="mm", off=2)


# -- crest --
def _c_card(im, d, kit, col, kind, name, text, kicker, sub):
    acc = readable(col["accent"], (20, 20, 20), col["light"])
    if kind == "title":
        _paste_crest(im, kit, col, 250, W / 2, 250)
        if kicker:
            d.text((W / 2, 470), kicker.upper(), font=mont(36, 600), fill=acc + (255,), anchor="mm")
        lines, f, size = wrap2(d, text.upper(), serif, 112, 1560, floor=60)
        gap = size + 12
        top = 610 - (len(lines) - 1) * gap / 2
        for i, ln in enumerate(lines):
            shadow(d, (W / 2, top + i * gap), ln, f, col["light"] + (255,), anchor="mm")
        if sub:
            d.text((W / 2, 800), sub, font=mont(40, 500), fill=col["light"] + (225,), anchor="mm")
        return
    _paste_crest(im, kit, col, 280, W / 2, 230)
    k = kicker.upper() if kicker and kicker.lower() != text.lower() else ""
    if k:
        d.text((W / 2, 702), k, font=mont(36, 600), fill=acc + (255,), anchor="mm")
        d.rectangle([W / 2 - 50, 740, W / 2 + 50, 742], fill=acc + (255,))
    f, _ = fit(d, text.upper(), serif, 104, 1560, floor=60)
    shadow(d, (W / 2, 810), text.upper(), f, col["light"] + (255,), anchor="mm")


def _c_l3(im, d, kit, col, text, sub):
    acc = readable(col["accent"], (20, 20, 20), col["light"])
    top = 624
    scrim(im, (40, top - 24, 1000, top + 156), blur=28)
    d = ImageDraw.Draw(im)
    _paste_crest(im, kit, col, 132, 80 + 66, top + 66)
    f, _ = fit(d, text, serif, 62, 1100, floor=44)
    shadow(d, (232, top + (46 if sub else 66)), text, f, col["light"] + (255,))
    if sub:
        shadow(d, (232, top + 102), sub.upper(), mont(34, 600), acc + (255,), off=2)


def _c_end(im, d, kit, col, name, head, subl):
    acc = readable(col["accent"], (20, 20, 20), col["light"])
    _paste_crest(im, kit, col, 230, W / 2, 170)
    f, _ = fit(d, name, serif, 100, 1500, floor=60)
    y = 372
    shadow(d, (W / 2, y), name, f, col["light"] + (255,), anchor="mm")
    y += f.size // 2 + 30
    d.rectangle([W / 2 - 56, y, W / 2 + 56, y + 3], fill=acc + (255,))
    y += 40
    if head:
        shadow(d, (W / 2, y + 20), head, mont(42, 500), col["light"] + (255,), anchor="mm", off=2)
        y += 62
    if subl:
        shadow(d, (W / 2, y + 20), subl, mont(36, 500), col["light"] + (225,), anchor="mm", off=2)


# ---------- preview (the self-check picture) ----------
def _graded(still, look):
    """The still after the same ffmpeg grade the renderer gives card backgrounds."""
    import subprocess, tempfile
    tmp = tempfile.mktemp(suffix=".png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(still), "-vf",
                    f"scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,{bg_filter(look)}",
                    "-frames:v", "1", tmp], check=True)
    im = Image.open(tmp).convert("RGB").copy()
    Path(tmp).unlink(missing_ok=True)
    return im



def preview(brand_dir, still, out, looks=None, label_text=None):
    """Every look x (act, end, lower third) over the SAME real frame, in the creator's own colours."""
    kit = json.loads((Path(brand_dir) / "kit.json").read_text()) if (Path(brand_dir) / "kit.json").exists() else {}
    base = Image.open(still).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    looks = looks or list(LOOKS)
    chosen = pick_look(kit)
    cw, chh = 960, 540
    sheet = Image.new("RGB", (len(looks) * (cw + 24) + 24, 3 * (chh + 24) + 24 + 70), (14, 14, 16))
    sd = ImageDraw.Draw(sheet)
    kinds = [("act", "Act card"), ("end", "End card"), ("l3", "Lower third")]
    for i, lk in enumerate(looks):
        x = 24 + i * (cw + 24)
        tag = f"{LOOKS[lk]['label']}" + ("  (chosen)" if lk == chosen else "")
        sd.text((x, 18), tag, font=mont(36, 700), fill=(236, 228, 210))
        graded = _graded(still, lk)
        for j, (k, lab) in enumerate(kinds):
            # act and end cards sit on the look's graded footage; a lower third sits on the plain, live footage
            frame = (graded if k != "l3" else base).copy()
            if k == "l3":
                layer = draw_lower_third(lk, brand_name(kit) or "CHANNEL", "", kit)
            else:
                layer = draw_card(lk, k, "THE HANDOFF" if k == "act" else "", "Act 1" if k == "act" else "", "", kit)
            frame = Image.alpha_composite(frame.convert("RGBA"), layer).convert("RGB")
            sheet.paste(frame.resize((cw, chh), Image.Resampling.LANCZOS), (x, 70 + j * (chh + 24)))
    sheet.save(out, quality=92)
    return out


def main():
    ap = argparse.ArgumentParser(description="The three long-form looks (broadcast is the default).")
    ap.add_argument("--list", action="store_true", help="print the three looks and exit")
    ap.add_argument("--brand", help="brand folder (reads kit.json for name, colours and the chosen look)")
    ap.add_argument("--still", help="a real 1920x1080 frame from the creator's footage")
    ap.add_argument("--out", help="write the preview sheet here (jpg)")
    ap.add_argument("--looks", help="comma list, default all three")
    a = ap.parse_args()
    if a.list or not (a.brand and a.still and a.out):
        print("Long-form looks (default: broadcast):\n" + list_looks())
        if not a.list:
            print("\nTo see them over real footage: --brand brand --still frame.jpg --out preview.jpg")
        return
    sel = [resolve_look(x) for x in a.looks.split(",")] if a.looks else None
    print("wrote", preview(a.brand, a.still, a.out, sel))


if __name__ == "__main__":
    try:
        main()
    except ValueError as e:
        sys.exit(f"ERROR: {e}")
