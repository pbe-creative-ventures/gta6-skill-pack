#!/usr/bin/env python3
"""Built-in looks (presets) for Shorts. Pick one by name; it is drawn from the creator's OWN
name, tagline, handle and (optional) logo in brand/kit.json. No logo? A badge is generated.

  house   default PBE look (make_brand_kit band + Montserrat captions). Unchanged.
  neon    synthwave night: violet band + magenta grid, cut-corner neon frame, slanted plate,
          hexagon badge, glowing Orbitron caps (white words, cyan punch words)
  pixel   8-bit retro: header band on TOP (game window moves down), stepped orange frame,
          pixel-house badge, Press Start 2P words in stepped dark boxes (orange punch words)
  luxe    editorial: burgundy + gold band, centred crest monogram, gold hairline frame,
          DM Serif words in glass pills (gold italic punch words)
  hazard  industrial: black band + hazard stripes, notched yellow plate, crash-marker badge,
          thick yellow frame, tilted Anton sticker lines (red punch boxes)
  pastel  cute: lilac/pink, rounded window, tilted sticker card with a mascot badge,
          fat plum-outlined Fredoka words (butter-yellow punch words)

Use it:
  python3 tools/render_short.py cutlist.json --look neon        (or "look": "neon" in the cut list)
  python3 tools/looks.py --brand brand --still frame.png --out looks_preview.jpg   (PBE looks by default; add --looks with ids from looks/menu.md to preview others)

Each look returns a full-frame overlay (game window transparent) plus a CaptionStyle that lays out
and draws word-by-word caption pages. Captions stay inside the safe box (x 48..888, y 288..1248);
move them off faces with "caption_y" in the cut list (whole Short or per segment).
"""
from __future__ import annotations
import argparse, json, math, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

TOOLS = Path(__file__).resolve().parent
FONTS = TOOLS.parent / "fonts"
W, H, WIN_H, S = 1080, 1920, 1450, 2
SAFE_X0, SAFE_X1, SAFE_Y0, SAFE_Y1 = 48, 888, 288, 1248
SAFE_CX = (SAFE_X0 + SAFE_X1) / 2

LOOKS = ["house", "neon", "pixel", "luxe", "hazard", "pastel"]
ALIASES = {"default": "house", "pbe": "house", "nightshift": "neon", "synthwave": "neon", "retro": "pixel",
           "8bit": "pixel", "pixel-porch": "pixel", "late-lap": "luxe", "editorial": "luxe", "crash-test": "hazard",
           "industrial": "hazard", "mochi": "pastel", "kawaii": "pastel", "cute": "pastel"}
# Retired in v2.10.1 (ids kept so old cut lists fail with a clear message, not a crash).
RETIRED_LOOKS = {
    "comic": "Panel Punch",
    "graffiti": "Spray Lane",
    "spraypray": "Spray & Pray",
}
RETIRED_ALIASES = {
    "panel-punch": "comic", "panelpunch": "comic",
    "spray-lane": "graffiti", "spraylane": "graffiti",
    "team-graffiti": "spraypray", "spray-and-pray": "spraypray", "sprayandpray": "spraypray",
}

FONT_FILES = dict(
    orbitron="Orbitron-VariableFont_wght.ttf", press="PressStart2P-Regular.ttf",
    dm="DMSerifDisplay-Regular.ttf", dmi="DMSerifDisplay-Italic.ttf", lato="Lato-Bold.ttf",
    latol="Lato-Regular.ttf", anton="Anton-Regular.ttf", oswald="Oswald-VariableFont_wght.ttf",
    fredoka="Fredoka-VariableFont_wdth_wght.ttf",
    abril="AbrilFatface-Regular.ttf")
_FC = {}


def resolve_look(name) -> str:
    n = (name or "house").strip().lower()
    n = ALIASES.get(n, n)
    n = RETIRED_ALIASES.get(n, n)
    if n in RETIRED_LOOKS:
        raise SystemExit(
            f"look '{name}' ({RETIRED_LOOKS[n]}) was retired in v2.10.1 and is no longer in the pack. "
            f"Pick one of: {', '.join(LOOKS)}"
        )
    if n not in LOOKS:
        raise SystemExit(f"unknown look '{name}'. Pick one of: {', '.join(LOOKS)}")
    return n


def F(name, size, wght=None, scale=S):
    key = (name, int(round(size * scale)), wght)
    if key in _FC:
        return _FC[key]
    f = ImageFont.truetype(str(FONTS / FONT_FILES[name]), int(round(size * scale)))
    if wght is not None:
        try:
            vals = []
            for a in f.get_variation_axes():
                nm = a["name"].decode() if isinstance(a["name"], bytes) else a["name"]
                vals.append(wght if nm == "Weight" else a["default"])
            f.set_variation_by_axes(vals)
        except Exception:
            pass
    _FC[key] = f
    return f


def hx(h, a=255):
    h = h.lstrip("#"); return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def P(pts, oy=0):
    return [(x * S, (y - oy) * S) for x, y in pts]


def B(b, oy=0):
    return [b[0] * S, (b[1] - oy) * S, b[2] * S, (b[3] - oy) * S]


class Cv:
    """2x supersampled RGBA layer stack covering frame rows y0..y1."""
    def __init__(self, y0=0, y1=H, w=W):
        self.oy, self.h, self.w = y0, y1 - y0, w
        self.im = Image.new("RGBA", (w * S, self.h * S), (0, 0, 0, 0))
        self.size = self.im.size

    def lay(self):
        return Image.new("RGBA", self.size, (0, 0, 0, 0))

    def comp(self, l):
        self.im = Image.alpha_composite(self.im, l)

    def draw(self, fn):
        l = self.lay(); fn(ImageDraw.Draw(l)); self.comp(l)

    def glow(self, fn, color, blur, alpha=1.0):
        m = Image.new("L", self.size, 0); fn(ImageDraw.Draw(m))
        m = m.filter(ImageFilter.GaussianBlur(blur * S)).point(lambda v: min(255, int(v * alpha)))
        l = Image.new("RGBA", self.size, color[:3] + (0,)); l.putalpha(m); self.comp(l)

    def paste(self, tile, x, y):
        l = self.lay(); l.paste(tile, (int(x), int(y)), tile); self.comp(l)

    def out(self):
        return self.im.resize((self.w, self.h), Image.Resampling.LANCZOS)


def vgrad(w, h, c0, c1):
    g = Image.new("RGBA", (w, h)); d = ImageDraw.Draw(g)
    for y in range(h):
        t = y / max(1, h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(c0[i] + (c1[i] - c0[i]) * t) for i in range(4)))
    return g


def fit_font(name, size, max_w, text, wght=None, min_size=20):
    while size > min_size:
        f = F(name, size, wght)
        if f.getlength(text) / S <= max_w:
            return f, size
        size -= 2
    return F(name, size, wght), size


def tracked_len(f, text, tr):
    return sum(f.getlength(c) / S for c in text) + tr * max(0, len(text) - 1)


def draw_tracked(d, x, y, text, f, fill, tr, oy=0, anchor="ls"):
    for c in text:
        d.text((x * S, (y - oy) * S), c, font=f, fill=fill, anchor=anchor)
        x += f.getlength(c) / S + tr


# ---------------------------------------------------------------- brand
class Brand:
    def __init__(self, name, tagline="", handle="", logo=None, short_name=None):
        self.name = (name or "My Channel").strip()
        self.tagline = (tagline or "").strip()
        self.handle = (handle or "").strip()
        if self.handle.startswith("twitch:"):          # v2.9.2: Twitch names are shown without "@"
            self.handle = self.handle[7:].lstrip("@")
        elif self.handle and not self.handle.startswith("@"):
            self.handle = "@" + self.handle
        self.logo = logo
        self.short = (short_name or "").strip()

    @property
    def initials(self):
        src = self.short or self.name
        parts = [p for p in src.replace("-", " ").split() if p[:1].isalnum()]
        if self.short and len(self.short) <= 3 and " " not in self.short:
            return self.short.upper()
        if len(parts) >= 2:
            return (parts[0][0] + parts[1][0]).upper()
        return (parts[0][:2] if parts else "TV").upper()


def brand_from_kit(brand_dir) -> Brand:
    bd = Path(brand_dir)
    kit = json.loads((bd / "kit.json").read_text()) if (bd / "kit.json").exists() else {}
    hs = kit.get("handles", {}) or {}
    key = next((k for k in ("youtube", "tiktok", "instagram", "twitch") if hs.get(k)), None) or next(iter(hs), None)
    handle = hs.get(key, "") if key else ""
    if key == "twitch" and handle:
        handle = "twitch:" + str(handle)
    logo = None
    if kit.get("logo_provided", True) and (bd / "logo_circle.png").exists():
        logo = Image.open(bd / "logo_circle.png").convert("RGBA")
    return Brand(kit.get("name", "My Channel"), kit.get("tagline", ""), handle, logo, kit.get("short_name"))


def tagline_text(br):
    """Taglines are kept exactly as written. Never force uppercase."""
    return (br.tagline or "").strip()


def logo_in_mask(logo, size, mask_fn):
    """Fit logo into size (w,h) at 2x and cut it with mask_fn(draw, w, h)."""
    w, h = size
    lg = logo.copy(); lg.thumbnail((w, h), Image.Resampling.LANCZOS)
    tile = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    tile.paste(lg, ((w - lg.width) // 2, (h - lg.height) // 2), lg)
    m = Image.new("L", (w, h), 0); mask_fn(ImageDraw.Draw(m), w, h)
    a = Image.fromarray(__import__("numpy").minimum(__import__("numpy").array(tile.split()[-1]), __import__("numpy").array(m)))
    tile.putalpha(a)
    return tile


# ---------------------------------------------------------------- caption layout (shared)
class CaptionStyle:
    """Lays out one caption page (<= 2 lines) and draws it with n words visible."""
    look = "base"
    font_n, font_h, wght_n, wght_h = "anton", "anton", None, None
    base_size, min_frac, gap, max_w, line_h = 80, 0.7, 20, 820, 1.4
    upper_all = False
    cy_default = 640
    cy_low = 1060      # "low": lower middle of the game window (same height as the house look)
    pad_top, pad_bot = 1.1, 0.6   # in sizes, for the block box used by placement
    tracking = 0

    def text_of(self, w, hi):
        return w.upper() if (hi or self.upper_all) else w

    def word_w(self, t, hi, size):
        f = F(self.font_h if hi else self.font_n, size, self.wght_h if hi else self.wght_n)
        # include the outline so the painted word is not wider than the number we laid out
        return f.getlength(t) / S + self.tracking * len(t) + 8

    def _break(self, items, size):
        ws = [self.word_w(t, hi, size) for t, hi in items]
        tot = sum(ws) + self.gap * (len(ws) - 1)
        if tot <= self.max_w:
            return [list(range(len(items)))], [tot]
        best = None
        for k in range(1, len(items)):
            a = sum(ws[:k]) + self.gap * (k - 1); b = sum(ws[k:]) + self.gap * (len(ws) - k - 1)
            if a <= self.max_w and b <= self.max_w:
                sc = max(a, b) + (0 if a <= b * 1.15 else 0)   # balanced lines
                if best is None or sc < best[0]:
                    best = (sc, k, a, b)
        if best is None:
            return None, None
        k = best[1]
        return [list(range(k)), list(range(k, len(items)))], [best[2], best[3]]

    def fits(self, words, frac=0.9) -> bool:
        """True if these words fit in 2 lines at (nearly) the look's normal size. Used to split pages."""
        items = [(self.text_of(w["w"], w.get("punch")), bool(w.get("punch"))) for w in words]
        return self._break(items, int(self.base_size * frac))[0] is not None

    def layout(self, words, cx=SAFE_CX, cy=None):
        items = [(self.text_of(w["w"], w.get("punch")), bool(w.get("punch"))) for w in words]
        size = self.base_size
        while True:
            lines, widths = self._break(items, size)
            if lines is not None or size <= 18:
                break
            size -= 2
        if lines is None:   # last resort: one word per line pair, keeps drawing safe
            lines, widths = [list(range(len(items)))], [self.max_w]
        cy = self.cy_default if cy is None else cy
        lh = size * self.line_h
        n = len(lines)
        block_h = (n - 1) * lh + size * (self.pad_top + self.pad_bot)
        top = cy - block_h / 2
        base0 = top + size * self.pad_top
        L = []
        for li, (idx, wd) in enumerate(zip(lines, widths)):
            x = cx - wd / 2
            row = []
            for i in idx:
                t, hi = items[i]
                ww = self.word_w(t, hi, size)
                row.append({"i": i, "t": t, "hi": hi, "x": x, "w": ww})
                x += ww + self.gap
            L.append({"words": row, "base": base0 + li * lh, "x0": cx - wd / 2, "w": wd})
        pad = 2
        for ln in L:
            left, right = ln["x0"], ln["x0"] + ln["w"]
            if left < SAFE_X0 + pad:
                sh = (SAFE_X0 + pad) - left
                for w in ln["words"]:
                    w["x"] += sh
                ln["x0"] += sh
                right += sh
            if right > SAFE_X1 - pad:
                sh = right - (SAFE_X1 - pad)
                if ln["x0"] - sh >= SAFE_X0 + pad:
                    for w in ln["words"]:
                        w["x"] -= sh
                    ln["x0"] -= sh
        return {"size": size, "lines": L, "cx": cx, "top": top, "bottom": top + block_h, "n": len(items)}

    # subclasses draw a state. returns (RGBA image, x, y) in frame pixels
    def render(self, lay, nvis):
        m = int(lay["size"] * 1.6) + 40
        y0, y1 = int(lay["top"] - m), int(lay["bottom"] + m)
        cv = Cv(y0, y1)
        self.draw(cv, lay, nvis)
        return cv.out(), 0, y0

    def draw(self, cv, lay, nvis):
        raise NotImplementedError


def visible(lay, nvis):
    for ln in lay["lines"]:
        vis = [w for w in ln["words"] if w["i"] < nvis]
        yield ln, vis


# ================================================================ NEON
class NeonCaptions(CaptionStyle):
    look = "neon"
    font_n, font_h, wght_n, wght_h = "orbitron", "orbitron", 800, 900
    base_size, gap, max_w, line_h, upper_all, cy_default = 68, 22, 820, 1.38, True, 575
    MAG, CY = hx("#FF2BD6"), hx("#19F0FF")

    def draw(self, cv, lay, nvis):
        s, oy = lay["size"], cv.oy
        words = [(w, ln["base"]) for ln, vis in visible(lay, nvis) for w in vis]
        for hi, col in ((False, self.MAG), (True, self.CY)):
            ws = [(w, b) for w, b in words if w["hi"] == hi]
            if ws:
                cv.glow(lambda d: [d.text((w["x"] * S, (b - oy) * S), w["t"], font=F(self.font_h if hi else self.font_n, s, self.wght_h if hi else self.wght_n),
                                          fill=255, anchor="ls", stroke_width=6 * S) for w, b in ws], col, 11, 1.0)

        def cap(d):
            for w, b in words:
                f = F(self.font_h if w["hi"] else self.font_n, s, self.wght_h if w["hi"] else self.wght_n)
                d.text((w["x"] * S, (b - oy) * S), w["t"], font=f, fill=hx("#08031E"), anchor="ls", stroke_width=10 * S)
            for w, b in words:
                f = F(self.font_h if w["hi"] else self.font_n, s, self.wght_h if w["hi"] else self.wght_n)
                d.text((w["x"] * S, (b - oy) * S), w["t"], font=f, fill=(self.CY if w["hi"] else hx("#FFFFFF")), anchor="ls")
        cv.draw(cap)


def frame_neon(br: Brand):
    cv = Cv(); GH = WIN_H
    MAG, CY = hx("#FF2BD6"), hx("#19F0FF")
    cv.paste(vgrad(W * S, (H - GH) * S, hx("#1A0A45"), hx("#07031A")), 0, GH * S)

    def grid(d):
        vx, vy = 540, GH + 8
        for k in range(-14, 15):
            d.line(P([(vx, vy), (vx + k * 120, H)]), fill=hx("#FF2BD6", 70), width=2 * S)
        y, step = GH + 14, 10
        while y < H:
            d.line(P([(0, y), (W, y)]), fill=hx("#FF2BD6", 80), width=2 * S); y += step; step *= 1.32
    cv.draw(grid)
    cv.glow(lambda d: d.rectangle(B((0, GH - 4, W, GH + 4)), fill=255), MAG, 10, 1.0)
    cv.draw(lambda d: d.rectangle(B((0, GH - 3, W, GH + 3)), fill=MAG))

    def fp(i, c):
        return P([(i + c, i), (W - i - c, i), (W - i, i + c), (W - i, GH - i - c), (W - i - c, GH - i), (i + c, GH - i), (i, GH - i - c), (i, i + c)])
    cv.glow(lambda d: d.polygon(fp(16, 46), outline=255, width=7 * S), MAG, 9, 1.0)
    cv.draw(lambda d: d.polygon(fp(16, 46), outline=MAG, width=4 * S))
    cv.draw(lambda d: d.polygon(fp(30, 40), outline=CY, width=2 * S))
    plate = [(70, 1580), (900, 1580), (860, 1790), (30, 1790)]
    cv.glow(lambda d: d.polygon(P(plate), fill=255), CY, 14, 0.75)
    cv.draw(lambda d: d.polygon(P(plate), fill=hx("#1B0B47"), outline=CY, width=4 * S))
    cv.draw(lambda d: d.polygon(P([(70, 1580), (190, 1580), (150, 1790), (30, 1790)]), fill=hx("#2A0F6B")))
    cx, cy, r = 150, 1685, 104
    hexp = [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in range(-90, 270, 60)]
    cv.glow(lambda d: d.polygon(P(hexp), fill=255), MAG, 12, 0.9)
    cv.draw(lambda d: d.polygon(P(hexp), fill=hx("#0E0530"), outline=CY, width=6 * S))
    r2 = r - 18
    hex2 = [(cx + r2 * math.cos(math.radians(a)), cy + r2 * math.sin(math.radians(a))) for a in range(-90, 270, 60)]
    if br.logo is not None:
        sz = int(2 * (r2 - 6) * S)
        rr = (r2 - 6) * S
        tile = logo_in_mask(br.logo, (sz, sz), lambda d, w, h: d.polygon([(w / 2 + rr * math.cos(math.radians(a)), h / 2 + rr * math.sin(math.radians(a))) for a in range(-90, 270, 60)], fill=255))
        cv.paste(tile, cx * S - sz / 2, cy * S - sz / 2)
    else:
        ini = br.initials[:2]
        f, _ = fit_font("orbitron", 96 if len(ini) == 1 else 70, 120, ini, 900)
        cv.glow(lambda d: d.text((cx * S, cy * S), ini, font=f, fill=255, anchor="mm"), CY, 7, 1.0)
        cv.draw(lambda d: d.text((cx * S, cy * S), ini, font=f, fill=CY, anchor="mm"))
    cv.draw(lambda d: d.polygon(P(hex2), outline=MAG, width=3 * S))
    # name + sub line
    name = br.name.upper()
    f1, s1 = fit_font("orbitron", 70, 560, name, 900, 44)
    sub = tagline_text(br)
    if f1.getlength(name) / S > 560 and " " in name:       # too long even at 44: first word big, rest small
        first, rest = name.split(" ", 1)
        f1, s1 = fit_font("orbitron", 70, 560, first, 900, 30)
        sub = rest + ("  //  " + sub if sub else "")
        name = first
    f2, _ = fit_font("orbitron", 27, 560, sub or " ", 700, 16)
    cv.glow(lambda d: d.text((290 * S, 1690 * S), name, font=f1, fill=255, anchor="ls"), MAG, 8, 0.9)
    cv.draw(lambda d: (d.text((290 * S, 1690 * S), name, font=f1, fill=hx("#FFFFFF"), anchor="ls"),
                       d.text((293 * S, 1745 * S), sub, font=f2, fill=CY, anchor="ls")))
    if br.handle:
        f3, _ = fit_font("orbitron", 24, 300, br.handle, 700, 14)
        chip = (700, 1478, 1044, 1540)
        cv.glow(lambda d: d.rounded_rectangle(B(chip), radius=33 * S, outline=255, width=3 * S), CY, 6, 0.9)
        cv.draw(lambda d: (d.rounded_rectangle(B(chip), radius=33 * S, fill=hx("#0E0530"), outline=CY, width=3 * S),
                           d.text((872 * S, 1510 * S), br.handle, font=f3, fill=CY, anchor="mm")))
    return cv.out(), {"game_y": 0}


# ================================================================ PIXEL
class PixelCaptions(CaptionStyle):
    look = "pixel"
    font_n = font_h = "press"
    # POLISH v2 fix (Sierra, Dec 1: the 60-pt 3-line caption was too big and
    # covered too much of the screen; the 48-pt revision still read too big).
    # Now size 40 — smaller than the original 44, not just smaller than 60:
    # block 198 px tall (original 218, 48-pt version 238, 60-pt version 438).
    # The polish shows in the header and the plates, not in the caption size.
    base_size, gap, max_w, line_h, cy_default = 40, 12, 800, 2.35, 865
    cy_low = 1120
    pad_top, pad_bot = 1.6, 1.0
    ORG, CREAM = hx("#FF7A1A"), hx("#FFF1D6")

    def _break(self, items, size):
        # POLISH v2: Press Start 2P is so wide that two lines cap out at
        # size 46-48 no matter how high base_size goes (line 2 hits max_w).
        # Try the normal two-line split first; if it cannot fit, fall back
        # to a balanced three-line split so the type can still grow for
        # short captions. (Dormant at the current base 40: the two-line
        # split fits, and only longer captions would ever take the 3-line
        # path.)
        # layout() still shrinks size until a split fits, and fits() (used by
        # render_short to split pages) uses the same _break, so pages stay valid.
        lines, widths = super()._break(items, size)
        if lines is not None:
            return lines, widths
        ws = [self.word_w(t, hi, size) for t, hi in items]
        best = None
        for k1 in range(1, len(items) - 1):
            for k2 in range(k1 + 1, len(items)):
                groups = [ws[:k1], ws[k1:k2], ws[k2:]]
                wds = [sum(g) + self.gap * (len(g) - 1) for g in groups]
                if max(wds) <= self.max_w and (best is None or max(wds) < best[0]):
                    best = (max(wds), k1, k2, wds)
        if best is None:
            return None, None
        _, k1, k2, wds = best
        return [list(range(k1)), list(range(k1, k2)), list(range(k2, len(items)))], wds

    def draw(self, cv, lay, nvis):
        s, oy = lay["size"], cv.oy
        # POLISH v2 fix: slimmer side pad (14/44, was 26/44) so the wider
        # size-48 lines stay in the safe box, taller top/bottom pad (30/44,
        # was 24/44) so the plates still read chunky without covering more
        # of the game sideways. (14, not 17: the 2x -> 1x LANCZOS downsample
        # bleeds ink ~3 px past the vector edge, and 17 left only 1 px.)
        pad_x, pad_y = s * 14 / 44, s * 30 / 44
        for ln, vis in visible(lay, nvis):
            if not vis:
                continue
            cy_ = ln["base"]
            bx0 = ln["x0"] - pad_x
            bx1 = vis[-1]["x"] + vis[-1]["w"] + pad_x
            by0, by1 = cy_ - s - pad_y + 6, cy_ + pad_y + 4

            def box(d, bx0=bx0, bx1=bx1, by0=by0, by1=by1):
                def step(a, b, c, e, fill):
                    n = 8
                    d.polygon(P([(a + n, b), (c - n, b), (c - n, b + n), (c, b + n), (c, e - n), (c - n, e - n), (c - n, e), (a + n, e), (a + n, e - n), (a, e - n), (a, b + n), (a + n, b + n)], oy), fill=fill)
                # POLISH v2: chunkier stepped block — drop shadow falls
                # straight down only (was +10 sideways too, which pushed the
                # ink past the safe box's right edge at the wider sizes).
                # Cream edge slimmed 6 -> 3 for the same reason.
                step(bx0, by0 + 12, bx1, by1 + 12, self.ORG)
                step(bx0 - 2, by0 - 2, bx1 + 2, by1 + 2, self.CREAM)
                step(bx0, by0, bx1, by1, hx("#0F222B"))
            cv.draw(box)
            f = F("press", s)
            cv.draw(lambda d, vis=vis, cy_=cy_: [d.text((w["x"] * S, (cy_ - oy) * S), w["t"], font=f, fill=(self.ORG if w["hi"] else self.CREAM), anchor="ls") for w in vis])


PIX_HOUSE = ["....RRRR....", "..RRRRRRRR..", ".RRRRRRRRRR.", "RRDDDDDDDDRR", ".WWWWWWWWWW.", ".WBBWWWWBBW.",
             ".WBBWKKWBBW.", ".WWWWKKWWWW.", "PPPPPKKPPPPP", "P.P.P..P.P.P", "PPPPPPPPPPPP"]


def frame_pixel(br: Brand):
    HEAD = 470
    cv = Cv()
    NAVY, ORG, CREAM, BRN, SKY = hx("#16303D"), hx("#FF7A1A"), hx("#FFF1D6"), hx("#5A3320"), hx("#6EC6E8")

    def head(d):
        d.rectangle(B((0, 0, W, HEAD)), fill=NAVY)
        sq = 24
        for yy in range(0, HEAD, sq):
            for xx in range(0, W, sq):
                if (xx // sq + yy // sq) % 2 == 0:
                    d.rectangle(B((xx, yy, xx + sq, yy + sq)), fill=hx("#1B3B4A"))
        for k, xx in enumerate(range(0, W, 24)):
            d.rectangle(B((xx, HEAD - 24, xx + 24, HEAD)), fill=ORG if k % 2 == 0 else CREAM)
    cv.draw(head)
    # POLISH v2: bigger pixel house (20 -> 24 px cells) so the header's
    # mascot actually reads at chat size; house moved left to keep the
    # channel name clear of it.
    px, ox, oy = 24, 56, 105
    tw, th = 12 * px, len(PIX_HOUSE) * px
    cv.draw(lambda d: (d.rectangle(B((ox - 20, oy - 20, ox + tw + 20, oy + th + 20)), fill=hx("#0D1B22")),
                       d.rectangle(B((ox - 12, oy - 12, ox + tw + 12, oy + th + 12)), fill=hx("#2C5568"))))
    if br.logo is not None:
        tile = logo_in_mask(br.logo, (tw * S, th * S), lambda d, w, h: d.rectangle([0, 0, w, h], fill=255))
        cv.paste(tile, ox * S, oy * S)
    else:
        col = dict(R=ORG, D=hx("#B84A0A"), W=CREAM, B=SKY, K=BRN, P=hx("#C98A4B"))

        def house(d):
            for ry, row in enumerate(PIX_HOUSE):
                for rx, ch in enumerate(row):
                    if ch in col:
                        d.rectangle(B((ox + rx * px, oy + ry * px, ox + (rx + 1) * px, oy + (ry + 1) * px)), fill=col[ch])
        cv.draw(house)
    x0, maxw = 380, 660
    words = br.name.upper().split()
    if len(words) >= 2:   # two lines, balanced
        best = min(range(1, len(words)), key=lambda k: max(len(" ".join(words[:k])), len(" ".join(words[k:]))))
        l1, l2 = " ".join(words[:best]), " ".join(words[best:])
    else:
        l1, l2 = (words[0] if words else "MY CHANNEL"), ""
    longest = max([l1, l2], key=len)
    f1, s1 = fit_font("press", 56, maxw, longest, None, 24)
    tag = tagline_text(br)
    f2, _ = fit_font("press", 21, maxw, tag or " ", None, 12)
    f3 = F("press", 24)

    def txt(d):
        y1, y2 = 165, 165 + int(s1 * 1.43)
        if not l2:
            y1 = 205
        d.text(((x0 + 5) * S, (y1 + 5) * S), l1, font=f1, fill=hx("#0D1B22"), anchor="ls")
        d.text((x0 * S, y1 * S), l1, font=f1, fill=CREAM if l2 else ORG, anchor="ls")
        if l2:
            d.text(((x0 + 5) * S, (y2 + 5) * S), l2, font=f1, fill=hx("#0D1B22"), anchor="ls")
            d.text((x0 * S, y2 * S), l2, font=f1, fill=ORG, anchor="ls")
        if tag:
            d.text((x0 * S, 305 * S), tag, font=f2, fill=SKY, anchor="ls")
        d.rectangle(B((x0, 336, x0 + 170, 396)), fill=ORG)
        d.text(((x0 + 85) * S, 382 * S), "LV.07", font=F("press", 28), fill=hx("#0D1B22"), anchor="ms")
        heart = ["..RR..RR..", ".RRRRRRRR.", ".RRRRRRRR.", "..RRRRRR..", "...RRRR...", "....RR...."]
        hp = 11
        for hn in range(3):
            hx0 = x0 + 190 + hn * 120
            for ry, row in enumerate(heart):
                for rx, ch in enumerate(row):
                    if ch == "R":
                        d.rectangle(B((hx0 + rx * hp, 340 + ry * hp, hx0 + (rx + 1) * hp, 340 + (ry + 1) * hp)), fill=hx("#FF4F5E") if hn < 2 else hx("#3A5666"))
        # POLISH v2: pixel coins + score fill the header's empty bottom row
        # (was bare navy checker under the LV/hearts line).
        for cn in range(3):
            cx0 = x0 + cn * 30
            d.rectangle(B((cx0, 414, cx0 + 18, 432)), fill=hx("#FFC93C"))
            d.rectangle(B((cx0 + 5, 418, cx0 + 13, 428)), fill=hx("#B84A0A"))
        d.text(((x0 + 104) * S, 432 * S), "SCORE 0420", font=F("press", 18), fill=CREAM, anchor="ls")
        if br.handle:
            fh_, _ = fit_font("press", 18, 300, br.handle, None, 10)
            d.text(((W - 40) * S, 440 * S), br.handle, font=fh_, fill=CREAM, anchor="rs")
    cv.draw(txt)

    def frame(d):
        t = 14
        a0, b0, a1, b1 = 0, HEAD, W, H
        for r in ((a0, b0, a1, b0 + t), (a0, b0, a0 + t, b1), (a1 - t, b0, a1, b1), (a0, b1 - t, a1, b1)):
            d.rectangle(B(r), fill=ORG)
        for (cx_, cy_) in ((a0, b0), (a1 - 34, b0), (a0, b1 - 34), (a1 - 34, b1 - 34)):
            d.rectangle(B((cx_, cy_, cx_ + 34, cy_ + 34)), fill=CREAM)
            d.rectangle(B((cx_ + 8, cy_ + 8, cx_ + 26, cy_ + 26)), fill=ORG)
    cv.draw(frame)
    return cv.out(), {"game_y": HEAD}


# ================================================================ LUXE
class LuxeCaptions(CaptionStyle):
    look = "luxe"
    font_n, font_h = "dm", "dmi"
    # POLISH v2f (Sierra: captions stay the same size — the 88 was
    # reverted to the original 82; the polish lives in the band).
    base_size, gap, max_w, line_h, cy_default = 82, 20, 780, 1.55, 455
    pad_top, pad_bot = 1.0, 0.45
    GOLD, CREAM = hx("#E8C566"), hx("#F6EAD7")

    def draw(self, cv, lay, nvis):
        s, oy = lay["size"], cv.oy
        for ln, vis in visible(lay, nvis):
            if not vis:
                continue
            cy_ = ln["base"]
            x1 = vis[-1]["x"] + vis[-1]["w"]
            pill = (ln["x0"] - 40, cy_ - s * 0.95, x1 + 40, cy_ + s * 0.38)
            cv.draw(lambda d, pill=pill: d.rounded_rectangle(B(pill, oy), radius=int((pill[3] - pill[1]) / 2 * S), fill=hx("#240510", 196), outline=self.GOLD, width=3 * S))
            cv.draw(lambda d, vis=vis, cy_=cy_: [d.text((w["x"] * S, (cy_ - oy) * S), w["t"], font=F("dmi" if w["hi"] else "dm", s), fill=(self.GOLD if w["hi"] else self.CREAM), anchor="ls") for w in vis])


def frame_luxe(br: Brand):
    # ULTIMATE v7 — rebuilt FROM SCRATCH (Sierra, Dec 1: "take all the
    # ideas except 3... make me a ultimate one for it from scratch").
    # All the reference ideas in one clean pass: the diamond-quilted
    # tufted-velvet band (image 1), the ribbon banner for the tagline
    # (image 2), and the Old Money Didone name in Abril Fatface
    # (image 4). Image 3 (the geometric lattice) is kept as a BACKUP
    # texture, not used here. The crest, side rules + diamonds, top
    # rules and game frame stay — they are the look's bones.
    # Abril Fatface lives in the pack (tools/fonts) — it is copied to
    # the main fonts dir and registered in FONT_FILES above so F /
    # fit_font can use it here.
    cv = Cv(); GH = WIN_H
    GOLD, CREAM, WINE = hx("#E8C566"), hx("#F6EAD7"), hx("#4A0F23")
    # wine gradient band
    cv.paste(vgrad(W * S, (H - GH) * S, hx("#55122A"), hx("#260612")), 0, GH * S)

    # diamond-quilted texture (image 1): diagonal gold lines both
    # ways, 90 px apart, forming diamonds, with a tiny gold sparkle
    # at each crossing and a dark tufted button at each diamond's
    # centre — real tufted velvet, not flat colour. v7b (Sierra: more
    # elegant, high skilled, especially the diamonds): the buttons sit
    # on the opposite-parity grid points from the sparkles.
    def quilt(d):
        for k in range(-8, 15):
            d.line(P([(k * 90, GH), (k * 90 + 470, H)]), fill=hx("#E8C566", 14), width=2 * S)
            d.line(P([(k * 90 + 470, GH), (k * 90, H)]), fill=hx("#E8C566", 14), width=2 * S)
        for n in range(-6, 20):
            for p in range(-6, 7):
                xx, yy = 45 * n + 235, GH + 235 + 45 * p
                if not (0 <= xx < W and GH < yy < H):
                    continue
                if (n - p) % 2 == 0:
                    d.ellipse(B((xx - 2, yy - 2, xx + 2, yy + 2)), fill=hx("#E8C566", 45))
                else:
                    d.ellipse(B((xx - 3, yy - 3, xx + 3, yy + 3)), fill=hx("#1F060E"))
                    d.ellipse(B((xx - 2, yy - 2, xx, yy)), fill=hx("#E8C566", 120))
    cv.draw(quilt)

    # top gold rules
    cv.draw(lambda d: (d.rectangle(B((0, GH, W, GH + 5)), fill=GOLD), d.rectangle(B((0, GH + 11, W, GH + 13)), fill=GOLD)))

    # One diamond language: every gold diamond in the look is a cut
    # gem — four facets (light top, mid sides, dark bottom), a thin
    # dark outline, and a white glint. v7b (Sierra: more elegant,
    # high skilled, especially the diamonds).
    def facet(d, cx, cy, r):
        T, R, B, L, C = (cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy), (cx, cy)
        d.polygon(P([T, R, C]), fill=hx("#F5D98A"))
        d.polygon(P([T, C, L]), fill=hx("#E8C566"))
        d.polygon(P([L, C, B]), fill=hx("#C9A227"))
        d.polygon(P([C, R, B]), fill=hx("#8C6D1F"))
        d.polygon(P([T, R, B, L]), outline=hx("#6B4E12"), width=1 * S)
        gx, gy, gr = cx - r * 0.32, cy - r * 0.38, max(2, r * 0.22)
        d.polygon(P([(gx, gy - gr), (gx + gr * 0.45, gy - gr * 0.45), (gx + gr, gy), (gx + gr * 0.45, gy + gr * 0.45), (gx, gy + gr), (gx - gr * 0.45, gy + gr * 0.45), (gx - gr, gy), (gx - gr * 0.45, gy - gr * 0.45)]), fill=hx("#FFFFFF", 220))

    # side rules, refined (v7b): a thick line + a hairline (a classical
    # thick-thin pair), with tiny faceted diamonds studded along them
    # like a diamond chain, and big faceted diamonds at the ends.
    def band_rules(d):
        for x in (120, W - 120):
            d.line(P([(x - 6, GH + 30), (x - 6, H - 30)]), fill=hx("#E8C566", 200), width=4 * S)
            d.line(P([(x + 6, GH + 30), (x + 6, H - 30)]), fill=hx("#E8C566", 180), width=1 * S)
            for y in (GH + 30, H - 30):
                facet(d, x, y, 18)
            for y in range(GH + 120, H - 60, 90):
                facet(d, x, y, 5)
        for x in (300, 780):   # bigger faceted diamonds flanking the crest
            facet(d, x, 1560, 16)
    cv.draw(band_rules)

    # game frame: gold border + faceted diamonds at the corners
    def frame(d):
        d.rectangle(B((18, 18, W - 18, GH - 22)), outline=GOLD, width=3 * S)
        d.rectangle(B((30, 30, W - 30, GH - 34)), outline=hx("#E8C566", 150), width=2 * S)
        for (x, y) in ((18, 18), (W - 18, 18), (18, GH - 22), (W - 18, GH - 22)):
            facet(d, x, y, 17)
            d.polygon(P([(x, y - 8), (x + 8, y), (x, y + 8), (x - 8, y)]), fill=WINE)
    cv.draw(frame)

    # crest: gold-ring circle, TC initials in Abril Fatface, checker squares
    cx, cy, r = 540, 1565, 80
    def crest(d):
        d.ellipse(B((cx - r - 16, cy - r - 16, cx + r + 16, cy + r + 16)), fill=GOLD)
        d.ellipse(B((cx - r - 5, cy - r - 5, cx + r + 5, cy + r + 5)), fill=WINE)
        d.ellipse(B((cx - r, cy - r, cx + r, cy + r)), fill=hx("#7A1B38"))
        # beaded halo: tiny gold beads around the outer ring (v8b).
        # The top three are skipped — the ring sits close to the band's
        # top rules there, and the crown diamond fills that spot.
        for k in range(24):
            a = math.radians(k * 15)
            bx, by = cx + 100 * math.cos(a), cy + 100 * math.sin(a)
            if by < 1472:
                continue
            d.ellipse(B((bx - 3, by - 3, bx + 3, by + 3)), fill=GOLD)
        # a faceted diamond set into the top of the ring (v8b)
        facet(d, cx, cy - 90, 7)
    cv.draw(crest)
    if br.logo is not None:
        sz = int(2 * (r - 4) * S)
        cv.paste(logo_in_mask(br.logo, (sz, sz), lambda d, w, h: d.ellipse([0, 0, w - 1, h - 1], fill=255)), cx * S - sz / 2, cy * S - sz / 2)
    else:
        ini = br.initials[:2]
        f, _ = fit_font("abril", 78, 110, ini)   # Abril Fatface monogram

        def mono(d):
            d.ellipse(B((cx - r + 11, cy - r + 11, cx + r - 11, cy + r - 11)), outline=GOLD, width=2 * S)
            d.text((cx * S, (cy + 12) * S), ini, font=f, fill=GOLD, anchor="ms")
            sq = 9
            for rr in range(2):
                for cc in range(8):
                    if (rr + cc) % 2 == 0:
                        d.rectangle(B((cx - 36 + cc * sq, cy + 24 + rr * sq, cx - 36 + (cc + 1) * sq, cy + 24 + (rr + 1) * sq)), fill=GOLD)
        cv.draw(mono)

    # name in Abril Fatface (Old Money Didone, image 4)
    fname, _ = fit_font("abril", 100, 960, br.name, None, 40)
    tag = tagline_text(br)
    ft = F("latol", 26)
    tr = 6
    while tag and tracked_len(ft, tag, tr) > 940 and tr > 1:
        tr -= 1
    _tw = tracked_len(ft, tag, tr) if tag else 0
    _rw = _tw + 90
    _rx0, _rx1 = 540 - _rw / 2, 540 + _rw / 2
    _ry0, _ry1 = 1784, 1828

    def nm(d):
        d.text((540 * S, 1735 * S), br.name, font=fname, fill=CREAM, anchor="ms")
        if tag:
            # ribbon banner for the tagline (image 2): a dark wine
            # ribbon with gold edges and folded ends, the tagline in
            # gold Lato on it. v8b: a soft drop shadow under it, a full
            # gold inner border (a double border), and a faceted
            # diamond pinning each folded end.
            d.rectangle(B((_rx0 + 3, _ry0 + 4, _rx1 + 3, _ry1 + 4)), fill=hx("#1A050A", 140))
            d.polygon(P([(_rx0, _ry0 + 6), (_rx0 - 28, _ry0 + 16), (_rx0, _ry1 - 6)]), fill=hx("#2A0713"), outline=GOLD, width=2 * S)
            d.polygon(P([(_rx1, _ry0 + 6), (_rx1 + 28, _ry0 + 16), (_rx1, _ry1 - 6)]), fill=hx("#2A0713"), outline=GOLD, width=2 * S)
            d.rectangle(B((_rx0, _ry0, _rx1, _ry1)), fill=hx("#3A0A1C"), outline=GOLD, width=2 * S)
            d.rectangle(B((_rx0 + 5, _ry0 + 5, _rx1 - 5, _ry1 - 5)), outline=hx("#E8C566", 150), width=1 * S)
            draw_tracked(d, 540 - _tw / 2, 1812, tag, ft, GOLD, tr)
            facet(d, _rx0, (_ry0 + _ry1) / 2, 6)
            facet(d, _rx1, (_ry0 + _ry1) / 2, 6)
        # gold rule under the ribbon, split for the medallion (image 1)
        # at its centre — a small faceted diamond with a wine heart.
        d.line(P([(300, 1850), (525, 1850)]), fill=hx("#E8C566", 150), width=2 * S)
        d.line(P([(555, 1850), (780, 1850)]), fill=hx("#E8C566", 150), width=2 * S)
        facet(d, 540, 1850, 12)
        d.ellipse(B((540 - 4, 1850 - 4, 540 + 4, 1850 + 4)), fill=WINE)
        if br.handle:
            fh_, _ = fit_font("latol", 22, 400, br.handle, None, 12)
            d.text((540 * S, 1890 * S), br.handle, font=fh_, fill=hx("#E8C566", 200), anchor="ms")
    cv.draw(nm)
    return cv.out(), {"game_y": 0}



# ================================================================ HAZARD
class HazardCaptions(CaptionStyle):
    look = "hazard"
    font_n = font_h = "anton"
    # POLISH v2 (Sierra: captions stay the same size — the 100 was
    # reverted to the original 92; the polish lives in the band, not
    # in bigger type).
    base_size, gap, max_w, line_h, upper_all, cy_default = 92, 22, 720, 1.36, True, 520
    pad_top, pad_bot = 1.0, 0.45
    YEL, BLK, RED, WHT = hx("#FFD400"), hx("#0F0F0F"), hx("#E8352B"), hx("#FFFFFF")
    ANG = [-3.0, 2.2]

    def layout(self, words, cx=SAFE_CX, cy=None):
        lay = super().layout(words, cx, cy)
        s = lay["size"]
        # sticker lines are centred on their own line centre (base sits at 1.14*size inside a 1.5*size tile)
        for ln in lay["lines"]:
            ln["cy"] = ln["base"] - s * 0.39
        return lay

    def draw(self, cv, lay, nvis):
        s, oy = lay["size"], cv.oy
        pad = 34 * s / 92
        for li, (ln, vis) in enumerate(visible(lay, nvis)):
            if not vis:
                continue
            lw, lhh = int((ln["w"] + pad * 2) * S), int(s * 1.5 * S)
            tile = Image.new("RGBA", (lw + 40 * S, lhh + 40 * S), (0, 0, 0, 0))
            td = ImageDraw.Draw(tile); o = 20 * S
            vis_w = int((vis[-1]["x"] + vis[-1]["w"] - ln["x0"] + pad * 2) * S)
            td.rectangle([o + 10 * S, o + 10 * S, o + vis_w + 10 * S, o + lhh + 10 * S], fill=hx("#000000", 150))
            td.rectangle([o, o, o + vis_w, o + lhh], fill=self.YEL, outline=self.BLK, width=max(2, int(6 * s / 92)) * S)
            f = F("anton", s)
            for w in vis:
                xx = w["x"] - ln["x0"] + pad
                if w["hi"]:
                    td.rectangle([o + (xx - 10) * S, o + 14 * s / 92 * S, o + (xx + w["w"] + 10) * S, o + lhh - 14 * s / 92 * S], fill=self.RED)
                td.text((o + xx * S, o + s * 1.14 * S), w["t"], font=f, fill=(self.WHT if w["hi"] else self.BLK), anchor="ls")
            tile = tile.rotate(self.ANG[li % 2], resample=Image.Resampling.BICUBIC, expand=True)
            cxl = ln["x0"] + ln["w"] / 2
            cv.paste(tile, cxl * S - tile.width / 2, (ln["cy"] - oy) * S - tile.height / 2)


def frame_hazard(br: Brand):
    cv = Cv(); GH = WIN_H
    YEL, BLK, RED, WHT = hx("#FFD400"), hx("#0F0F0F"), hx("#E8352B"), hx("#FFFFFF")
    cv.draw(lambda d: d.rectangle(B((0, GH, W, H)), fill=BLK))

    def hazard(d, y0, y1):
        d.rectangle(B((0, y0, W, y1)), fill=YEL)
        step = 56
        for k in range(-4, 30):
            x = k * step
            d.polygon(P([(x, y1), (x + step / 2, y1), (x + step / 2 + (y1 - y0), y0), (x + (y1 - y0), y0)]), fill=BLK)
    cv.draw(lambda d: (hazard(d, GH, GH + 40), hazard(d, H - 40, H)))

    def border(d):
        t = 20
        d.rectangle(B((0, 0, W, t)), fill=YEL); d.rectangle(B((0, 0, t, GH)), fill=YEL); d.rectangle(B((W - t, 0, W, GH)), fill=YEL)
        d.rectangle(B((t, t, W - t, t + 6)), fill=BLK); d.rectangle(B((t, t, t + 6, GH)), fill=BLK); d.rectangle(B((W - t - 6, t, W - t, GH)), fill=BLK)
        for (x, y) in ((10, 10), (W - 10, 10), (10, GH - 10), (W - 10, GH - 10)):
            d.ellipse(B((x - 5, y - 5, x + 5, y + 5)), fill=BLK)
    cv.draw(border)
    # POLISH v2b (Sierra: captions stay the same size, and the add-ons
    # felt lazy): the six identical triangles were copy-paste filler,
    # so they are gone. One composed warning sign instead — a black
    # plate with a yellow outline, a yellow triangle + "!" and the word
    # DANGER — centred in the empty bottom of the band.
    def warn_sign(d):
        d.rounded_rectangle(B((240, 1792, 840, 1872)), radius=12 * S, fill=BLK, outline=YEL, width=3 * S)
        d.polygon(P([(300, 1802), (336, 1862), (264, 1862)]), fill=YEL, outline=BLK)
        d.text((300 * S, 1854 * S), "!", font=F("anton", 30), fill=BLK, anchor="ms")
        d.text((368 * S, 1858 * S), "DANGER — KEEP CLEAR", font=F("anton", 48), fill=YEL, anchor="ls")
    cv.draw(warn_sign)
    # POLISH v2c (Sierra: more details): bolts on the name plate's four
    # corners so it reads as mounted, and a "ZONE 7" stencil tag in the
    # empty bottom-right, right of the DANGER sign.
    def plate_bolts(d):
        # black bolts read on the yellow plate (yellow bolts vanished
        # into it — only the outline showed). Small yellow centre dot.
        for (bx, by) in ((350, 1555), (1010, 1555), (350, 1745), (970, 1745)):
            d.ellipse(B((bx - 7, by - 7, bx + 7, by + 7)), fill=BLK)
            d.ellipse(B((bx - 2, by - 2, bx + 2, by + 2)), fill=YEL)
    cv.draw(plate_bolts)
    cv.draw(lambda d: d.text((880 * S, 1860 * S), "ZONE 7", font=F("anton", 30), fill=YEL, anchor="ls"))
    bx0, by0, bx1, by1 = 60, 1535, 290, 1765
    cx, cy, r = (bx0 + bx1) / 2, (by0 + by1) / 2, 62
    cv.draw(lambda d: (d.rounded_rectangle(B((bx0, by0, bx1, by1)), radius=26 * S, fill=YEL),
                       d.rounded_rectangle(B((bx0 + 12, by0 + 12, bx1 - 12, by1 - 12)), radius=18 * S, outline=BLK, width=7 * S)))
    if br.logo is not None:
        sz = int((bx1 - bx0 - 44) * S)
        cv.paste(logo_in_mask(br.logo, (sz, sz), lambda d, w, h: d.rounded_rectangle([0, 0, w - 1, h - 1], radius=14 * S, fill=255)), cx * S - sz / 2, cy * S - sz / 2)
    else:
        def badge(d):
            d.ellipse(B((cx - r, cy - r, cx + r, cy + r)), fill=YEL, outline=BLK, width=9 * S)
            d.pieslice(B((cx - r, cy - r, cx + r, cy + r)), 0, 90, fill=BLK)
            d.pieslice(B((cx - r, cy - r, cx + r, cy + r)), 180, 270, fill=BLK)
            d.ellipse(B((cx - r, cy - r, cx + r, cy + r)), outline=BLK, width=9 * S)
            for a, b_ in (((cx, cy - r - 20), (cx, cy - r + 6)), ((cx, cy + r - 6), (cx, cy + r + 20)), ((cx - r - 20, cy), (cx - r + 6, cy)), ((cx + r - 6, cy), (cx + r + 20, cy))):
                d.line(P([a, b_]), fill=BLK, width=7 * S)
        cv.draw(badge)
    pl = [(330, 1535), (1030, 1535), (1030, 1725), (990, 1765), (330, 1765)]
    cv.draw(lambda d: d.polygon(P(pl), fill=YEL))
    fname, _ = fit_font("anton", 104, 640, br.name.upper(), None, 40)
    tag = tagline_text(br)
    ftag, _ = fit_font("oswald", 34, 640, tag or " ", 600, 16)
    cv.draw(lambda d: (d.text((358 * S, 1668 * S), br.name.upper(), font=fname, fill=BLK, anchor="ls"),
                       d.rectangle(B((358, 1692, 1000, 1700)), fill=BLK),
                       d.text((358 * S, 1744 * S), tag, font=ftag, fill=BLK, anchor="ls")))
    if br.handle:
        fh_, _ = fit_font("oswald", 26, 330, br.handle.upper(), 700, 14)
        wch = fh_.getlength(br.handle.upper()) / S + 36
        cv.draw(lambda d: (d.rectangle(B((1030 - wch, 1497, 1030, 1533)), fill=RED),
                           d.text(((1030 - wch / 2) * S, 1524 * S), br.handle.upper(), font=fh_, fill=WHT, anchor="ms")))
    return cv.out(), {"game_y": 0}


# ================================================================ PASTEL
class PastelCaptions(CaptionStyle):
    look = "pastel"
    font_n = font_h = "fredoka"
    wght_n = wght_h = 700
    # v3-fix: slightly taller line pitch and a post-layout bubble gutter so
    # the plum sticker pills never cover a neighbour or each other.
    base_size, gap, max_w, line_h, cy_default = 76, 44, 770, 1.72, 1035
    tracking = 6
    pad_top, pad_bot = 1.0, 0.45
    PLUM, BUT, WHT = hx("#5B2A86"), hx("#FFE45C"), hx("#FFFFFF")
    WOB = [-1.2, 1.2, -1.4, 1.5, 1.2, -1.5, 1.3]
    PILL_SIDE = 12          # was 20; still a sticker, not a tight outline
    PILL_ABOVE = 0.92       # was 1.30
    PILL_BELOW = 0.42       # was 0.60
    PILL_OUTLINE = 8        # was 10
    PILL_GAP = 14           # clear air between bubble edges

    def _extent(self, w, s):
        """How far a word's painted bubble extends past the glyph box."""
        if w["hi"]:
            return self.PILL_SIDE + self.PILL_OUTLINE + 2
        return 4

    def layout(self, words, cx=SAFE_CX, cy=None):
        lay = CaptionStyle.layout(self, words, cx, cy)
        s = lay["size"]
        for ln in lay["lines"]:
            ws = ln["words"]
            # push any overlapping bubbles (or bubble-vs-neighbour) apart
            moved = True
            guard = 0
            while moved and guard < 12:
                moved = False
                guard += 1
                for i in range(len(ws) - 1):
                    a, b = ws[i], ws[i + 1]
                    a_r = a["x"] + a["w"] + self._extent(a, s)
                    b_l = b["x"] - self._extent(b, s)
                    need = a_r + self.PILL_GAP - b_l
                    if need > 0.5:
                        for w in ws[i + 1:]:
                            w["x"] += need
                        moved = True
            if ws:
                left = min(w["x"] - (self._extent(w, s) if w["hi"] else 0) for w in ws)
                right = max(w["x"] + w["w"] + (self._extent(w, s) if w["hi"] else 0) for w in ws)
                shift = cx - (left + right) / 2
                for w in ws:
                    w["x"] += shift
                ln["x0"] = ws[0]["x"]
                ln["w"] = (ws[-1]["x"] + ws[-1]["w"]) - ws[0]["x"]
        # if a line now hangs out of the safe box, nudge it back in
        for ln in lay["lines"]:
            ws = ln["words"]
            if not ws:
                continue
            left = min(w["x"] - self._extent(w, s) for w in ws)
            right = max(w["x"] + w["w"] + self._extent(w, s) for w in ws)
            if left < SAFE_X0:
                for w in ws:
                    w["x"] += (SAFE_X0 - left)
            elif right > SAFE_X1:
                for w in ws:
                    w["x"] -= (right - SAFE_X1)
        return lay

    def draw(self, cv, lay, nvis):
        s, oy = lay["size"], cv.oy
        f = F("fredoka", s, 700)
        k = 0
        for ln, vis in visible(lay, nvis):
            for w in ln["words"]:
                a_ = self.WOB[w["i"] % len(self.WOB)]
                if w["i"] >= nvis:
                    continue
                pad = 30
                tw, th = int((w["w"] + pad * 2) * S), int(s * 2.0 * S)
                tile = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); td = ImageDraw.Draw(tile)
                oyy = int(s * 1.30 * S)
                sc = s / 78
                if w["hi"]:
                    # tighter sticker pill: still a white-outlined plum bubble,
                    # but short enough that two lines never sit on top of
                    # each other, and narrow enough that neighbours stay clear.
                    td.rounded_rectangle(
                        [(pad - self.PILL_SIDE) * S, oyy - int(s * self.PILL_ABOVE * S),
                         (pad + w["w"] + self.PILL_SIDE) * S, oyy + int(s * self.PILL_BELOW * S)],
                        radius=int(s * 0.42 * S), fill=self.PLUM,
                        outline=self.WHT, width=self.PILL_OUTLINE * S)
                for dx, dy, fill, sw, sf in ((6 * sc, 8 * sc, hx("#3a1360", 200), 11 * sc, hx("#3a1360", 200)), (0, 0, (self.BUT if w["hi"] else self.WHT), 12 * sc, self.PLUM)):
                    cx_ = pad
                    for ch in w["t"]:
                        td.text(((cx_ + dx) * S, oyy + dy * S), ch, font=f, fill=fill, anchor="ls", stroke_width=max(1, int(sw * S)), stroke_fill=sf)
                        cx_ += f.getlength(ch) / S + self.tracking
                tile = tile.rotate(a_, resample=Image.Resampling.BICUBIC, expand=True)
                cv.paste(tile, (w["x"] - pad) * S - (tile.width - tw) / 2, (ln["base"] - oy) * S - s * 1.30 * S - (tile.height - th) / 2)
                k += 1




def frame_pastel(br: Brand):
    cv = Cv(); GH = WIN_H
    PINK, MINT, PLUM, WHT = hx("#FF9EC7"), hx("#BFF5E0"), hx("#5B2A86"), hx("#FFFFFF")
    inset, rad = 22, 70
    m = Image.new("L", cv.size, 255)
    ImageDraw.Draw(m).rounded_rectangle(B((inset, inset, W - inset, GH - 20)), radius=rad * S, fill=0)
    g = vgrad(W * S, H * S, hx("#FFB8D8"), hx("#D9C7FF")); g.putalpha(m)
    cv.paste(g, 0, 0)
    cv.draw(lambda d: [d.ellipse(B((xx + (30 if ((yy - GH) // 60) % 2 else 0), yy + 14, xx + (30 if ((yy - GH) // 60) % 2 else 0) + 14, yy + 28)), fill=hx("#FFFFFF", 90))
                       for yy in range(GH, H, 60) for xx in range(0, W, 60)])
    def star4(d, cx, cy, r, col):   # 4-point sparkle for the bare band corners
        p = r * 0.30
        d.polygon(P([(cx, cy - r), (cx + p, cy - p), (cx + r, cy), (cx + p, cy + p),
                     (cx, cy + r), (cx - p, cy + p), (cx - r, cy), (cx - p, cy - p)]), fill=col)
    def burst(d, cx, cy, r_out, r_in, col, outline):   # big starburst sticker for the band
        pts = []
        for k in range(24):
            r = r_out if k % 2 == 0 else r_in
            a = math.radians(-90 + k * 360 / 24)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        d.polygon(P(pts), fill=col, outline=outline, width=8 * S)
    # v3: starburst MUCH bigger (r 85 -> 130) so it spills clearly from behind the card
    cv.draw(lambda d: (burst(d, 975, 1545, 130, 85, PINK, PLUM),
                       star4(d, 110, 1495, 42, PINK),
                       star4(d, 110, 1885, 40, PLUM),
                       star4(d, 970, 1885, 42, PINK),
                       d.ellipse(B((190 - 8, 1495 - 8, 190 + 8, 1495 + 8)), fill=WHT),
                       d.ellipse(B((890 - 8, 1885 - 8, 890 + 8, 1885 + 8)), fill=WHT)))
    cv.draw(lambda d: (d.rounded_rectangle(B((inset - 8, inset - 8, W - inset + 8, GH - 12)), radius=(rad + 8) * S, outline=WHT, width=12 * S),
                       d.rounded_rectangle(B((inset + 4, inset + 4, W - inset - 4, GH - 24)), radius=(rad - 4) * S, outline=PLUM, width=5 * S)))
    card_w, card_h = 900, 270
    tile = Image.new("RGBA", ((card_w + 80) * S, (card_h + 80) * S), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile); o = 40 * S
    td.rounded_rectangle([o + 12 * S, o + 14 * S, o + card_w * S + 12 * S, o + card_h * S + 14 * S], radius=60 * S, fill=PLUM)
    td.rounded_rectangle([o, o, o + card_w * S, o + card_h * S], radius=60 * S, fill=WHT, outline=PLUM, width=8 * S)
    mx, my, mr = 150, card_h / 2, 96
    td.ellipse([o + (mx - mr) * S, o + (my - mr) * S, o + (mx + mr) * S, o + (my + mr) * S], fill=MINT, outline=PLUM, width=6 * S)
    if br.logo is not None:
        sz = int(2 * (mr - 8) * S)
        lt = logo_in_mask(br.logo, (sz, sz), lambda d, w, h: d.ellipse([0, 0, w - 1, h - 1], fill=255))
        tile.paste(lt, (int(o + mx * S - sz / 2), int(o + my * S - sz / 2)), lt)
    else:
        td.ellipse([o + (mx - 70) * S, o + (my - 46) * S, o + (mx + 70) * S, o + (my + 44) * S], fill=WHT, outline=PLUM, width=6 * S)
        for ex in (-26, 26):
            td.ellipse([o + (mx + ex - 7) * S, o + (my - 10) * S, o + (mx + ex + 7) * S, o + (my + 6) * S], fill=PLUM)
            td.ellipse([o + (mx + ex * 1.9 - 11) * S, o + (my + 6) * S, o + (mx + ex * 1.9 + 11) * S, o + (my + 20) * S], fill=PINK)
        td.arc([o + (mx - 14) * S, o + (my - 4) * S, o + (mx + 14) * S, o + (my + 22) * S], 20, 160, fill=PLUM, width=5 * S)
        for wx in (-38, 38):
            td.ellipse([o + (mx + wx - 17) * S, o + (my + 36) * S, o + (mx + wx + 17) * S, o + (my + 70) * S], fill=PLUM)
            td.ellipse([o + (mx + wx - 6) * S, o + (my + 47) * S, o + (mx + wx + 6) * S, o + (my + 59) * S], fill=WHT)
        td.polygon([(o + (mx - 4) * S, o + (my - 52) * S), (o + (mx - 44) * S, o + (my - 76) * S), (o + (mx - 44) * S, o + (my - 36) * S)], fill=hx("#FF5FA2"), outline=PLUM)
        td.polygon([(o + (mx + 4) * S, o + (my - 52) * S), (o + (mx + 44) * S, o + (my - 76) * S), (o + (mx + 44) * S, o + (my - 36) * S)], fill=hx("#FF5FA2"), outline=PLUM)
        td.ellipse([o + (mx - 9) * S, o + (my - 62) * S, o + (mx + 9) * S, o + (my - 44) * S], fill=PLUM)
    fa, _ = fit_font("fredoka", 96, 575, br.name, 700, 36)
    tag = (br.tagline or "").strip()
    # Keep the pack's exact tagline casing when the words match.
    if tag.upper() == "GTA 6 TEST DRIVES":
        tag = "GTA 6 TEST DRIVES"
    fb, _ = fit_font("fredoka", 42, 575, tag or " ", 600, 18)
    has_tag = bool(tag)
    td.text((o + 285 * S, o + (150 if has_tag else 168) * S), br.name, font=fa, fill=PLUM, anchor="ls")
    if has_tag:
        td.text((o + 288 * S, o + 214 * S), tag, font=fb, fill=hx("#E0489A"), anchor="ls")
    tile = tile.rotate(2.5, resample=Image.Resampling.BICUBIC, expand=True)
    cv.paste(tile, 540 * S - tile.width / 2, 1685 * S - tile.height / 2)
    if br.handle:
        fh_, _ = fit_font("fredoka", 30, 600, br.handle, 600, 14)
        cv.draw(lambda d: d.text((540 * S, 1880 * S), br.handle, font=fh_, fill=PLUM, anchor="ms"))
    return cv.out(), {"game_y": 0}


FRAMES = {"neon": frame_neon, "pixel": frame_pixel, "luxe": frame_luxe, "hazard": frame_hazard, "pastel": frame_pastel}
STYLES = {"neon": NeonCaptions, "pixel": PixelCaptions, "luxe": LuxeCaptions, "hazard": HazardCaptions, "pastel": PastelCaptions}


def build(look, brand: Brand):
    """-> (overlay RGBA 1080x1920 with a transparent game window, geom dict, CaptionStyle instance)."""
    look = resolve_look(look)
    if look == "house":
        raise ValueError("house uses make_brand_kit's band_frame + captions.py; not built here")
    ov, geom = FRAMES[look](brand)
    geom["look"] = look
    return ov, geom, STYLES[look]()


def place_extra(style, lay_cap, words, game_y=0):
    """Lay out a hook/label above the caption block if there is room, else below it (all inside the safe box)."""
    top_min = max(SAFE_Y0, game_y + 30)
    probe = style.layout(words, cy=0)
    h = probe["bottom"] - probe["top"]
    if lay_cap is not None:
        cy_above = lay_cap["top"] - 30 - h / 2
        if cy_above - h / 2 >= top_min:
            return style.layout(words, cy=cy_above)
        cy_below = lay_cap["bottom"] + 30 + h / 2
        if cy_below + h / 2 <= SAFE_Y1:
            return style.layout(words, cy=cy_below)
    return style.layout(words, cy=top_min + h / 2)


def compose_still(look, brand, game_png, words, cy=None):
    """One finished still: game frame (1080x1450 top crop of a 1080x1920 frame, or a 1080x1450 image) + look + caption."""
    ov, geom, st = build(look, brand)
    g = Image.open(game_png).convert("RGB")
    if g.size != (W, WIN_H):
        g = g.resize((W, int(g.height * W / g.width))).crop((0, 0, W, WIN_H)) if g.size[0] != W else g.crop((0, 0, W, WIN_H))
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    fr.paste(g, (0, geom["game_y"]))
    fr = Image.alpha_composite(fr, ov)
    lay = st.layout(words, cy=(cy + geom["game_y"]) if cy is not None else None)
    im, x, y = st.render(lay, len(words))
    fr.alpha_composite(im, (x, y))
    return fr.convert("RGB")


def main():
    ap = argparse.ArgumentParser(description="Preview all looks with the creator's brand on one still.")
    ap.add_argument("--brand", help="brand folder from make_brand_kit.py (uses kit.json + logo)")
    ap.add_argument("--name"); ap.add_argument("--tagline", default=""); ap.add_argument("--handle", default="")
    ap.add_argument("--logo", help="optional logo PNG (otherwise a badge is generated)")
    ap.add_argument("--still", required=True, help="a 1080x1920 frame (game in the top 1450 px) or a 1080x1450 game frame")
    ap.add_argument("--caption", default="and then the *CAR* will *DRIVE* *ITSELF?*", help="*word* = punch word")
    ap.add_argument("--looks", default="neon,pixel,luxe,hazard,pastel")
    ap.add_argument("--chosen", help="look id to show first and label CHOSEN (the one already picked)")
    ap.add_argument("--out", default="looks_preview.jpg")
    ap.add_argument("--each", help="also save each look as <each>/<look>.png")
    a = ap.parse_args()
    if a.brand:
        br = brand_from_kit(a.brand)
    else:
        lg = Image.open(a.logo).convert("RGBA") if a.logo else None
        br = Brand(a.name or "My Channel", a.tagline, a.handle, lg)
    words = [{"w": t.strip("*"), "punch": t.startswith("*") and t.endswith("*")} for t in a.caption.split()]
    tiles = []
    look_ids = [resolve_look(x) for x in a.looks.split(",") if x.strip()]
    if a.chosen:
        ch = resolve_look(a.chosen)
        look_ids = [ch] + [x for x in look_ids if x != ch]
    for lk in look_ids:
        im = compose_still(lk, br, a.still, words)
        if a.each:
            Path(a.each).mkdir(parents=True, exist_ok=True); im.save(Path(a.each) / f"{lk}.png")
        tiles.append((lk, im))
    tw, th = 360, 640
    sheet = Image.new("RGB", (len(tiles) * (tw + 20) + 20, th + 70), (14, 14, 18))
    d = ImageDraw.Draw(sheet); fl = F("oswald", 28, 600, 1)
    for i, (lk, im) in enumerate(tiles):
        sheet.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (20 + i * (tw + 20), 20))
        label = lk.upper()
        if a.chosen and lk == resolve_look(a.chosen):
            label = "CHOSEN: " + label
        d.text((20 + i * (tw + 20), th + 32), label, font=fl, fill=(235, 220, 170))
    sheet.save(a.out, quality=90)
    print(json.dumps({"out": a.out, "looks": [t[0] for t in tiles]}))


# ---- Team looks (12 in v2.10.1; three ids retired): registered here, above the __main__ guard ----
if __name__ == "__main__":
    sys.modules.setdefault("looks", sys.modules[__name__])  # so the team files register into THIS module when run directly
for _m in ("looks_team_1", "looks_team_2", "looks_team_3"):
    try:
        __import__(_m)
    except ImportError as _e:
        print(f"[looks] {_m} not loaded: {_e}", file=sys.stderr)


if __name__ == "__main__":
    main()
