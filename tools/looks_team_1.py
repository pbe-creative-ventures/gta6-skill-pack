#!/usr/bin/env python3
"""Five new looks for the PBE GTA 6 Skill Pack, (team looks, set 1).

Same shape as tools/looks.py (v2.5): every look is a frame_<look>(brand) overlay function
returning (RGBA 1080x1920 overlay with a transparent game window, {"game_y": n}) plus a
CaptionStyle subclass, registered in looks.FRAMES / looks.STYLES / looks.LOOKS so that
looks.build(), looks.compose_still() and tools/render_short.py --look <name> all work.

  newsprint  The Wreckage Times   @wreckagetimes   broadsheet front page, Abril Fatface headline strips
  clunker    Captain Clunker      @captainclunker  comic book: slanted panel, speech-bubble captions
  odometer   Dusty Odometer       @dustyodometer   1970s arch-window poster, Shrikhand captions
  dashcam    Backseat Footage     @backseatfootage dashcam HUD, Space Mono subtitle boxes
  rovers     Rear-End Rovers FC   @rearendroversfc  football matchday: scoreboard bug + lower third

Install (one of):
  * put looks_team_1.py (and its fonts/ folder) in the pack's tools/ folder and add these two lines at the
    very end of tools/looks.py:
        try:
            import looks_team_1          # registers newsprint / clunker / odometer / dashcam / rovers
        except ImportError:
            pass
  * or leave it anywhere and run it directly (it finds the pack's tools/ via $PBE_PACK_TOOLS, ./tools,
    ../tools or a sibling PBE_GTA6_Skill_Pack_* folder):
        python3 looks_team_1.py --still frame.png --out stills/

Fonts: all SIL Open Font License (texts in fonts/OFL-*.txt). Loaded from ./fonts next to this file,
falling back to the pack's own fonts/ folder.

Brand: each look reads brand.name / tagline / handle / logo / initials (Brand.short_name). A logo, if
given, replaces the generated badge art (cut to the look's badge shape). Optional flavour text can be set
with brand.extra = {...} (see EXTRA_KEYS below); every key has a sensible default built from the tagline.

Game window: like every built-in look the game stays 1080x1450, unscaled, at game_y; the overlay covers
parts of it (frames, headers, bands) and leaves a transparent window.
"""
from __future__ import annotations
import argparse, json, math, os, random, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

HERE = Path(__file__).resolve().parent


def _import_pack_looks():
    if "looks" in sys.modules and hasattr(sys.modules["looks"], "CaptionStyle"):
        return sys.modules["looks"]
    cands = []
    if os.environ.get("PBE_PACK_TOOLS"):
        cands.append(Path(os.environ["PBE_PACK_TOOLS"]))
    cands += [HERE, HERE / "tools", HERE.parent / "tools", Path.cwd() / "tools", Path.cwd()]
    for base in (HERE, HERE.parent, Path.cwd()):
        cands += sorted(base.glob("PBE_GTA6_Skill_Pack*/tools")) + sorted(base.glob("*/PBE_GTA6_Skill_Pack*/tools"))
    for c in cands:
        if (c / "looks.py").exists():
            sys.path.insert(0, str(c))
            import looks
            return looks
    raise SystemExit("looks_team_1: cannot find the pack's tools/looks.py (set PBE_PACK_TOOLS)")


L = _import_pack_looks()
W, H, WIN_H, S = L.W, L.H, L.WIN_H, L.S
SAFE_CX = L.SAFE_CX
hx, Brand, CaptionStyle, visible = L.hx, L.Brand, L.CaptionStyle, L.visible

# ---------------------------------------------------------------- fonts (./fonts first, then the pack's fonts/)
MY_FONTS = dict(
    abril="AbrilFatface-Regular.ttf", courier="CourierPrime-Regular.ttf", courierb="CourierPrime-Bold.ttf",
    courieri="CourierPrime-BoldItalic.ttf", bangers="Bangers-Regular.ttf", lilita="LilitaOne-Regular.ttf",
    shrikhand="Shrikhand-Regular.ttf", josefin="JosefinSans-VariableFont_wght.ttf",
    spacemonob="SpaceMono-Bold.ttf", spacemono="SpaceMono-Regular.ttf",
    chakrab="ChakraPetch-Bold.ttf", chakram="ChakraPetch-Medium.ttf",
    barlowxb="BarlowCondensed-ExtraBoldItalic.ttf", barlowbi="BarlowCondensed-BlackItalic.ttf",
    barlowb="BarlowCondensed-Bold.ttf",
)
_FC = {}


def _font_path(fn):
    for d in (HERE / "fonts", Path(getattr(L, "FONTS", HERE / "fonts"))):
        if (d / fn).exists():
            return d / fn
    raise FileNotFoundError(f"looks_team_1: font {fn} not found in {HERE / 'fonts'} or the pack's fonts/")


def F2(name, size, wght=None):
    """Supersampled (x S) font, same convention as looks.F."""
    key = (name, int(round(size * S)), wght)
    if key in _FC:
        return _FC[key]
    f = ImageFont.truetype(str(_font_path(MY_FONTS[name])), int(round(size * S)))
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


def fit2(name, text, max_w, size0=200, wght=None, tr=0, min_size=18):
    sz = size0
    while sz > min_size:
        if (F2(name, sz, wght).getlength(text) / S) + tr * max(0, len(text) - 1) <= max_w:
            return sz
        sz -= 1
    return min_size


# ---------------------------------------------------------------- small 2x drawing wrapper (1x coords, optional y offset)
class _C:
    def __init__(self, w=W, h=H, bg=(0, 0, 0, 0), oy=0):
        self.w, self.h, self.oy = w, h, oy
        self.im = Image.new("RGBA", (w * S, h * S), bg)
        self.d = ImageDraw.Draw(self.im)

    def out(self):
        return self.im.resize((self.w, self.h), Image.Resampling.LANCZOS)

    def _y(self, y):
        return (y - self.oy) * S

    def _pts(self, pts):
        return [(x * S, (y - self.oy) * S) for x, y in pts]

    def rect(self, b, fill=None, outline=None, width=0, r=0):
        bb = [b[0] * S, self._y(b[1]), b[2] * S, self._y(b[3])]
        if r:
            self.d.rounded_rectangle(bb, radius=r * S, fill=fill, outline=outline, width=int(width * S))
        else:
            self.d.rectangle(bb, fill=fill, outline=outline, width=int(width * S))

    def poly(self, pts, fill=None, outline=None, width=0):
        p = self._pts(pts)
        if fill:
            self.d.polygon(p, fill=fill)
        if outline and width:
            self.d.line(p + [p[0]], fill=outline, width=int(width * S), joint="curve")
            for q in p:
                self.d.ellipse([q[0] - width * S / 2, q[1] - width * S / 2, q[0] + width * S / 2, q[1] + width * S / 2], fill=outline)

    def ell(self, b, fill=None, outline=None, width=0):
        self.d.ellipse([b[0] * S, self._y(b[1]), b[2] * S, self._y(b[3])], fill=fill, outline=outline, width=int(width * S))

    def line(self, pts, fill, width=1):
        self.d.line(self._pts(pts), fill=fill, width=int(width * S), joint="curve")

    def pie(self, b, a0, a1, fill):
        self.d.pieslice([b[0] * S, self._y(b[1]), b[2] * S, self._y(b[3])], a0, a1, fill=fill)

    def tw(self, s, f, tr=0):
        return (self.d.textlength(s, font=f) + tr * S * max(0, len(s) - 1)) / S

    def text(self, x, y, s, f, fill, anchor="ls", tr=0, stroke=0, sfill=None):
        if tr == 0:
            self.d.text((x * S, self._y(y)), s, font=f, fill=fill, anchor=anchor, stroke_width=int(stroke * S), stroke_fill=sfill)
            return
        total = self.tw(s, f, tr)
        if anchor[0] == "m":
            x -= total / 2
        elif anchor[0] == "r":
            x -= total
        cx = x * S
        for ch in s:
            self.d.text((cx, self._y(y)), ch, font=f, fill=fill, anchor="l" + anchor[1], stroke_width=int(stroke * S), stroke_fill=sfill)
            cx += self.d.textlength(ch, font=f) + tr * S

    def paste(self, img, x, y):
        im2 = img.resize((img.width * S, img.height * S), Image.Resampling.LANCZOS)
        self.im.alpha_composite(im2, (int(x * S), int(self._y(y))))

    def comp(self, other):
        self.im = Image.alpha_composite(self.im, other.im if isinstance(other, _C) else other)
        self.d = ImageDraw.Draw(self.im)

    def hole(self, pts):
        """Punch a transparent window (the game shows through) in the opaque overlay."""
        m = Image.new("L", self.im.size, 0)
        ImageDraw.Draw(m).polygon(self._pts(pts), fill=255)
        self.im.putalpha(ImageChops.multiply(self.im.split()[3], ImageChops.invert(m)))
        self.d = ImageDraw.Draw(self.im)


def _shadow(draw_fn, color=(0, 0, 0, 150), blur=10, off=(0, 8)):
    m = _C(); draw_fn(m)
    a = m.im.split()[3].filter(ImageFilter.GaussianBlur(blur * S))
    sh = Image.new("RGBA", m.im.size, color[:3] + (0,)); sh.putalpha(a.point(lambda v: int(v * color[3] / 255)))
    out = Image.new("RGBA", m.im.size, (0, 0, 0, 0)); out.alpha_composite(sh, (int(off[0] * S), int(off[1] * S)))
    c = _C(); c.im = out; c.d = ImageDraw.Draw(c.im)
    return c


def _mix(c0, c1, a):
    """c1 at alpha a over c0 -> opaque colour (used where a translucent line would sit on an opaque band)."""
    return tuple(int(round(c0[i] * (1 - a) + c1[i] * a)) for i in range(3)) + (255,)


def _poly_pts_arch(x0, y0, x1, y1, n=60):
    r = (x1 - x0) / 2; cx = (x0 + x1) / 2; cy = y0 + r
    pts = [(x0, y1), (x0, cy)]
    for i in range(1, n):
        a = math.pi + math.pi * i / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts + [(x1, cy), (x1, y1)]


def _bez(p0, p1, p2, p3, n=24):
    out = []
    for i in range(n + 1):
        t = i / n
        out.append((((1 - t) ** 3) * p0[0] + 3 * ((1 - t) ** 2) * t * p1[0] + 3 * (1 - t) * t * t * p2[0] + t ** 3 * p3[0],
                    ((1 - t) ** 3) * p0[1] + 3 * ((1 - t) ** 2) * t * p1[1] + 3 * (1 - t) * t * t * p2[1] + t ** 3 * p3[1]))
    return out


def _shield_pts(cx, top, w, h):
    l, r = cx - w / 2, cx + w / 2
    pts = [(l, top + h * 0.06), (cx - w * 0.18, top), (cx, top + h * 0.045), (cx + w * 0.18, top), (r, top + h * 0.06), (r, top + h * 0.5)]
    pts += _bez((r, top + h * 0.5), (r, top + h * 0.8), (cx + w * 0.2, top + h * 0.93), (cx, top + h))[1:]
    pts += _bez((cx, top + h), (cx - w * 0.2, top + h * 0.93), (l, top + h * 0.8), (l, top + h * 0.5))[1:]
    return pts


def _star(c, cx, cy, r, fill, outline=None, ow=0, inner=0.45):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5; rr = r if i % 2 == 0 else r * inner
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    c.poly(pts, fill=fill, outline=outline, width=ow)


def _soccer_ball(c, cx, cy, r, fill, outline, ow=3):
    # A mini soccer ball: white with a central pentagon and three seams.
    # (The old single-dot ball read as an eyeball — Sierra, Dec 1.)
    c.ell((cx - r, cy - r, cx + r, cy + r), fill=fill, outline=outline, width=ow)
    _pr = r * 0.38
    _pts = []
    for i in range(5):
        a = -math.pi / 2 + i * 2 * math.pi / 5
        _pts.append((cx + _pr * math.cos(a), cy + _pr * math.sin(a)))
    c.poly(_pts, fill=outline)
    for _ang in (-90, 30, 150):
        a = math.radians(_ang)
        _x0 = cx + _pr * math.cos(a); _y0 = cy + _pr * math.sin(a)
        _x1 = cx + (r - 2) * math.cos(a); _y1 = cy + (r - 2) * math.sin(a)
        c.line([(_x0, _y0), (_x1, _y1)], fill=outline, width=2)


def _circle_text(c, cx, cy, r, text, f, fill, mid_angle=-90, tr=0, flip=False):
    widths = [c.d.textlength(ch, font=f) / S for ch in text]
    total = sum(widths) + tr * (len(text) - 1)
    sgn = -1 if flip else 1
    ang = math.radians(mid_angle) - sgn * (total / 2) / r
    for ch, w in zip(text, widths):
        a_mid = ang + sgn * (w / 2) / r
        x = cx + r * math.cos(a_mid); y = cy + r * math.sin(a_mid)
        tile = Image.new("RGBA", (int(w * S + 80), int(f.size + 80)), (0, 0, 0, 0))
        ImageDraw.Draw(tile).text((tile.width / 2, tile.height / 2), ch, font=f, fill=fill, anchor="mm")
        rot = -math.degrees(a_mid) - (90 if not flip else -90)
        tile = tile.rotate(rot, resample=Image.Resampling.BICUBIC, expand=True)
        c.im.alpha_composite(tile, (int(x * S - tile.width / 2), int(c._y(y) - tile.height / 2)))
        ang += sgn * (w + tr) / r


def _words2(text):
    """Split a name into two display lines: first word / the rest (one line if a single word)."""
    parts = text.split()
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], " ".join(parts[1:])


def _balanced2(text):
    parts = text.split()
    if len(parts) < 2:
        return text, ""
    best = min(range(1, len(parts)), key=lambda k: abs(len(" ".join(parts[:k])) - len(" ".join(parts[k:]))))
    return " ".join(parts[:best]), " ".join(parts[best:])


def _extra(br, key, default):
    return (getattr(br, "extra", None) or {}).get(key, default)


def _logo_badge(logo, size, kind, ring, ring_w=0.05, ring2=None):
    """Brand logo cut to a badge shape (circle / rrect / shield) with a coloured ring."""
    s = size * 2
    base = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    m = Image.new("L", (s, s), 0); md = ImageDraw.Draw(m)
    def shape(d, inset, fill):
        i = inset * s
        if kind == "circle":
            d.ellipse([i, i, s - i, s - i], fill=fill)
        elif kind == "rrect":
            d.rounded_rectangle([i, i, s - i, s - i], radius=0.17 * s, fill=fill)
        else:
            d.polygon(_shield_pts(s / 2, i, s - 2 * i, s - 2 * i), fill=fill)
    d = ImageDraw.Draw(base)
    shape(d, 0.01, ring)
    if ring2:
        shape(d, 0.01 + ring_w * 0.6, ring2)
    shape(md, 0.01 + ring_w * (1.4 if ring2 else 1.0), 255)
    lg = logo.copy().convert("RGBA"); lg.thumbnail((s, s), Image.Resampling.LANCZOS)
    tile = Image.new("RGBA", (s, s), (0, 0, 0, 0)); tile.paste(lg, ((s - lg.width) // 2, (s - lg.height) // 2), lg)
    tile.putalpha(ImageChops.multiply(tile.split()[3], m))
    base.alpha_composite(tile)
    return base.resize((size, size), Image.Resampling.LANCZOS)


# ---------------------------------------------------------------- caption base: greedy wrap, up to max_lines
class _Caps(CaptionStyle):
    max_lines = 2
    pad_word = 0          # extra width added to a punch word (px at base_size)

    def word_w(self, t, hi, size):
        f = F2(self.font_h if hi else self.font_n, size, self.wght_h if hi else self.wght_n)
        return f.getlength(t) / S + self.tracking * len(t) + (self.pad_word * size / self.base_size if hi else 0)

    def _break(self, items, size):
        ws = [self.word_w(t, hi, size) for t, hi in items]
        if not ws or max(ws) > self.max_w:
            return None, None
        lines, widths = [[]], [0.0]
        for i, w in enumerate(ws):
            add = w if not lines[-1] else w + self.gap
            if lines[-1] and widths[-1] + add > self.max_w:
                lines.append([i]); widths.append(w)
            else:
                lines[-1].append(i); widths[-1] += add
        if len(lines) > self.max_lines:
            return None, None
        return lines, widths

    @classmethod
    def cy_for(cls, base0, n, size=None):
        """caption block centre that puts the first baseline at base0 for an n-line page (used for cy_default)."""
        s = size or cls.base_size
        return base0 + ((n - 1) * s * cls.line_h + s * (cls.pad_top + cls.pad_bot)) / 2 - s * cls.pad_top

    def _canvas(self, cv):
        return _C(W, cv.h, oy=cv.oy)


# ================================================================ 1. NEWSPRINT  (The Wreckage Times)
NP = dict(PAPER="#EDE0C0", INK="#161513", RED="#C8261F")  # v1: PAPER warmed #F1E8D2 -> #EDE0C0 (1930s aged newsprint; Sierra: clip stays normal colour, paper ages)


class NewsprintCaptions(_Caps):
    look = "newsprint"
    font_n = font_h = "abril"
    base_size, gap, max_w, line_h, upper_all, max_lines = 78, 18, 740, 124 / 78, True, 3
    pad_top, pad_bot, pad_word = 1.05, 0.4, 34
    cy_default = 471

    def draw(self, cv, lay, nvis):
        s = lay["size"]; k = s / 78; c = self._canvas(cv); f = F2("abril", s)
        PAPER, INK, RED = hx(NP["PAPER"]), hx(NP["INK"]), hx(NP["RED"])
        for ln, vis in visible(lay, nvis):
            if not vis:
                continue
            y = ln["base"]; x0 = ln["x0"] - 20; x1 = vis[-1]["x"] + vis[-1]["w"] + 20
            c.rect((x0 + 5, y - 81 * k + 6, x1 + 5, y + 27 * k + 6), fill=(0, 0, 0, 110))
            c.rect((x0, y - 81 * k, x1, y + 27 * k), fill=PAPER, outline=INK, width=5)
            c.rect((x0 + 9, y - 72 * k, x1 - 9, y + 18 * k), outline=INK, width=2)
            for w in vis:
                if w["hi"]:
                    c.rect((w["x"], y - 66 * k, w["x"] + w["w"], y + 10 * k), fill=RED)
                    c.text(w["x"] + w["w"] / 2, y, w["t"], f, PAPER, anchor="ms")
                else:
                    c.text(w["x"], y, w["t"], f, INK, anchor="ls")
        cv.comp(c.im)


def badge_newsprint(size=1024, br=None):
    br = br or BRANDS["newsprint"]
    if br.logo is not None:
        return _logo_badge(br.logo, size, "circle", hx(NP["RED"]), 0.045, hx(NP["INK"]))
    c = _C(1024, 1024); cx = cy = 512
    PAPER, INK, RED = hx(NP["PAPER"]), hx(NP["INK"]), hx(NP["RED"])
    n = 30; pts = []
    for i in range(n * 2):
        a = math.pi * 2 * i / (n * 2); r = 500 if i % 2 == 0 else 470
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    c.poly(pts, fill=RED)
    c.ell((50, 50, 974, 974), fill=PAPER)
    c.ell((64, 64, 960, 960), outline=INK, width=8)
    c.ell((76, 76, 948, 948), outline=RED, width=4)  # v2: red ring, the seal's accent
    c.ell((318, 318, 706, 706), outline=INK, width=8)
    top = br.name.upper(); bot = _extra(br, "ring2", "FRESH · FAST · FREE").upper()
    fsz = 62
    while c.tw(top, F2("courierb", fsz), 10) > 1.1 * 392 * 2 * math.pi * 0.42 and fsz > 30:
        fsz -= 2
    _circle_text(c, cx, cy, 392, top, F2("courierb", fsz), INK, -90, 10)
    _circle_text(c, cx, cy, 392, bot, F2("courierb", 62), INK, 90, 10, flip=True)
    for sx in (112, 912):
        _star(c, sx, 512, 34, RED, inner=0.42)
    c.ell((358, 358, 666, 666), fill=INK)
    _star(c, 512, 512, 140, RED, inner=0.35)  # v2: red burst behind the W
    letter = (br.short or br.name[:1]).upper()[:3]
    c.text(cx, 590, letter, F2("abril", fit2("abril", letter, 250, 215)), PAPER, anchor="ms")
    c.rect((428, 612, 596, 622), fill=RED)
    c.poly([(512, 609), (520, 617), (512, 625), (504, 617)], fill=PAPER)  # v2: diamond on the rule
    im = c.out()
    return im if size == 1024 else im.resize((size, size), Image.Resampling.LANCZOS)


def _grain_rgba(img, amount=8, blend=0.35):
    a = img.split()[3]
    rgb = img.convert("RGB")
    n = Image.effect_noise(img.size, amount).convert("L")
    over = Image.merge("RGB", (n, n, n))
    out = Image.blend(rgb, ImageChops.overlay(rgb, over), blend).convert("RGBA")
    out.putalpha(a)
    return out


def frame_newsprint(br: Brand):
    PAPER, INK, RED = hx(NP["PAPER"]), hx(NP["INK"]), hx(NP["RED"])
    c = _C(W, H, PAPER)
    # v1 (Sierra, 2026-12-01): lean the paper to the 1930s — aged, handled, not pristine.
    # The clip stays normal colour (her call); the paper is what ages. All fills below are
    # opaque pre-blended colours via _mix — a translucent fill on this _C canvas would punch
    # a hole and show the black frame background through the paper (PIL alpha trap #2).
    _vig_o = _mix(PAPER, INK, 0.10); _vig_i = _mix(PAPER, INK, 0.05)
    c.rect((0, 0, W, 10), fill=_vig_o); c.rect((0, H - 10, W, H), fill=_vig_o)
    c.rect((0, 0, 10, H), fill=_vig_o); c.rect((W - 10, 0, W, H), fill=_vig_o)
    c.rect((0, 10, W, 22), fill=_vig_i); c.rect((0, H - 22, W, H - 10), fill=_vig_i)
    c.rect((10, 0, 22, H), fill=_vig_i); c.rect((W - 22, 0, W - 10, H), fill=_vig_i)
    # coffee-ring stain, bottom-right (clear of the foot line, which ends x ~700)
    c.ell((918, 1868, 1022, 1916), fill=_mix(PAPER, (120, 80, 40), 0.22))
    c.ell((958, 1886, 986, 1908), fill=_mix(PAPER, (100, 60, 30), 0.35))
    # one handling crease, bottom-right (below the black bar, right of the foot line, left of the stain)
    c.line([(850, 1872), (905, 1888)], fill=_mix(PAPER, INK, 0.18), width=2)
    c.line([(850, 1875), (905, 1891)], fill=_mix(PAPER, (255, 255, 255), 0.30), width=1)
    f_small = F2("courierb", 22)
    c.text(54, 52, "VOL. VI  ·  NO. 1", f_small, INK, anchor="ls", tr=3)
    c.text(540, 52, "ALWAYS FREE", f_small, INK, anchor="ms", tr=3)
    c.text(1026, 52, _extra(br, "weather", "PARTLY CLOUDY").upper(), f_small, INK, anchor="rs", tr=2)
    c.rect((48, 66, 1032, 72), fill=INK); c.rect((48, 78, 1032, 81), fill=INK)
    name = br.name.upper()
    c.text(540, 188, name, F2("abril", fit2("abril", name, 960, 150)), INK, anchor="ms")
    c.rect((48, 206, 1032, 209), fill=INK); c.rect((48, 215, 1032, 217), fill=INK)
    c.rect((48, 226, 1032, 258), fill=INK)
    ft = F2("courierb", 21)
    c.text(66, 249, "EDITION NO. 1", ft, PAPER, anchor="ls", tr=3)
    c.text(540, 249, _extra(br, "beat", "THE LATEST").upper(), ft, PAPER, anchor="ms", tr=2)
    c.text(1014, 249, "FREE", ft, PAPER, anchor="rs", tr=3)
    px0, py0, pw, ph = 36, 280, 1008, 1290
    c.hole([(px0, py0), (px0 + pw, py0), (px0 + pw, py0 + ph), (px0, py0 + ph)])
    c.rect((px0, py0, px0 + pw, py0 + ph), fill=(110, 80, 45, 44))          # warm print tone over the photo
    c.rect((px0 - 2, py0 - 2, px0 + pw + 2, py0 + ph + 2), outline=INK, width=6)
    # v1: deco corners on the clip's frame (Sierra: "decor corners") — a black diamond with
    # a paper centre at each corner of the photo frame, the 1930s stamp on the frame itself.
    def _deco(cx, cy, r=12):
        c.poly([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=INK)
        c.poly([(cx, cy - 6), (cx + 6, cy), (cx, cy + 6), (cx - 6, cy)], fill=PAPER)
    for _cx, _cy in ((36, 280), (1044, 280), (36, 1570), (1044, 1570)):
        _deco(_cx, _cy)
    # v1: torn tape across the photo's top-left corner (inside the photo, so a translucent
    # fill blends over the game — the hole is transparent here, no paper to punch through)
    _tape = [(80, 292), (105, 286), (130, 293), (155, 287), (180, 292), (190, 298),
             (188, 320), (185, 326), (160, 330), (135, 324), (110, 331), (85, 326), (78, 318)]
    c.poly([(x + 3, y + 4) for x, y in _tape], fill=(0, 0, 0, 40))
    c.poly(_tape, fill=(250, 245, 230, 140))
    # v1: a handling fold across the photo (below the car, over the road) — translucent, so
    # it tints the game instead of covering it (v1b: alpha raised 45/30 -> 70/55 — at the
    # first pass it was too faint to read over the dark road)
    c.rect((36, 1419, 1044, 1422), fill=(0, 0, 0, 70))
    c.rect((36, 1422, 1044, 1425), fill=(255, 255, 255, 55))
    c.text(54, py0 + ph + 34, _extra(br, "fig", "FIG. 1"), F2("courieri", 24), INK, anchor="ls")
    # v1: a manicule (the pointing hand old print used) beside FIG. 1, pointing at the caption
    _man = [(6, 1592), (14, 1592), (14, 1588), (30, 1588), (30, 1594),
            (50, 1600), (30, 1606), (30, 1612), (14, 1612), (14, 1608), (6, 1608)]
    c.poly(_man, fill=INK)
    c.rect((48, 1620, 1032, 1623), fill=INK)
    seal = badge_newsprint(262, br)
    c.comp(_shadow(lambda m: m.ell((70, 1650, 330, 1910), fill=(0, 0, 0, 255)), (0, 0, 0, 110), 8, (4, 6)))
    c.paste(seal, 68, 1638)
    x0 = 372
    l1, l2 = _extra(br, "line1", None), _extra(br, "line2", None)
    if l1 is None:
        l1, l2 = _balanced2(L.tagline_text(br) if br.tagline else br.name.upper())
    c.text(x0, 1716, l1, F2("abril", fit2("abril", l1, 660, 56)), INK, anchor="ls")
    c.text(x0, 1778, l2, F2("abril", fit2("abril", l2 or " ", 660, 56)), RED, anchor="ls")
    c.rect((x0, 1806, 1032, 1808), fill=INK)
    # v2: a red diamond (paper centre) on the rule, tying the bottom to the seal and the frame corners
    c.poly([(702, 1798), (711, 1807), (702, 1816), (693, 1807)], fill=RED)
    c.poly([(702, 1803), (706, 1807), (702, 1811), (698, 1807)], fill=PAPER)
    c.rect((x0, 1822, 1032, 1862), fill=INK)
    handle = (br.handle or "").upper()
    _hsz = fit2("courierb", handle or " ", 420, 32, tr=3)
    _hf = F2("courierb", _hsz)
    c.text(x0 + 16, 1852, handle, _hf, PAPER, anchor="ls", tr=3)
    _ew = c.tw("EST. 2026", F2("courierb", 24), 3)
    c.text(1016, 1852, "EST. 2026", F2("courierb", 24), PAPER, anchor="rs", tr=3)
    # v2: a paper diamond (red centre) in the middle of the black bar, in the gap between the handle and EST. 2026
    _dx = int((x0 + 16 + c.tw(handle, _hf, 3) + (1016 - _ew)) / 2)
    c.poly([(_dx, 1833), (_dx + 9, 1842), (_dx, 1851), (_dx - 9, 1842)], fill=PAPER)
    c.poly([(_dx, 1838), (_dx + 4, 1842), (_dx, 1846), (_dx - 4, 1842)], fill=RED)
    _foot = _extra(br, "foot", "ALL RIGHTS RESERVED").upper()
    c.text(x0, 1898, _foot, F2("courier", 20), INK, anchor="ls", tr=2)
    # v2: ink diamonds flanking the foot line
    c.poly([(351, 1883), (358, 1890), (351, 1897), (344, 1890)], fill=INK)
    _fx = int(x0 + c.tw(_foot, F2("courier", 20), 2) + 24)
    c.poly([(_fx, 1883), (_fx + 7, 1890), (_fx, 1897), (_fx - 7, 1890)], fill=INK)
    return _grain_rgba(c.out()), {"game_y": 128}


# ================================================================ 2. CLUNKER  (Captain Clunker)
CK = dict(BLUE="#1F4FD8", BLUE2="#3D6CF2", RED="#E8302B", YEL="#FFD21F", INK="#10131A", WHITE="#FFFFFF")


class ClunkerCaptions(_Caps):
    look = "clunker"
    font_n = font_h = "bangers"
    base_size, gap, max_w, line_h, upper_all, max_lines, tracking = 104, 22, 680, 112 / 104, True, 2, 2
    pad_top, pad_bot = 1.23, 0.52
    cy_default = 465

    def layout(self, words, cx=SAFE_CX, cy=None):
        lay = super().layout(words, cx, cy)
        # the speech-bubble tail hangs ~120 px below the bubble: report it in "bottom" so the pack's
        # hook / extra-line placement and safe-box clamp treat the tail as part of the caption block.
        lay["box_bottom"] = lay["bottom"]
        lay["bottom"] = lay["bottom"] + 122 * lay["size"] / 104
        return lay

    def draw(self, cv, lay, nvis):
        if nvis < 1:
            return
        s = lay["size"]; k = s / 104; c = self._canvas(cv); f = F2("bangers", s)
        INK, WHITE, RED = hx(CK["INK"]), hx(CK["WHITE"]), hx(CK["RED"])
        lns = lay["lines"]
        tw_ = max(l["w"] for l in lns)
        bx0, bx1 = lay["cx"] - tw_ / 2 - 62 * k, lay["cx"] + tw_ / 2 + 62 * k
        by0, by1 = lay["top"], lay.get("box_bottom", lay["bottom"])
        tail = [(bx0 + 190 * k, by1 - 24 * k), (bx0 + 250 * k, by1 + 120 * k), (bx0 + 330 * k, by1 - 24 * k)]

        def bubble(off, fill, outline=None, ow=0):
            ox, oy = off
            c.rect((bx0 + ox, by0 + oy, bx1 + ox, by1 + oy), fill=fill, outline=outline, width=ow, r=80 * k)
            c.poly([(x + ox, y + oy) for x, y in tail], fill=fill, outline=outline, width=ow)
        bubble((10, 12), INK)
        bubble((0, 0), INK, INK, 14)
        bubble((0, 0), WHITE)
        c.poly([(bx0 + 198 * k, by1 - 34 * k), (bx0 + 250 * k, by1 + 104 * k), (bx0 + 322 * k, by1 - 34 * k)], fill=WHITE)
        for ln, vis in visible(lay, nvis):
            for w in vis:
                if w["hi"]:
                    c.text(w["x"], ln["base"], w["t"], f, RED, anchor="ls", tr=2, stroke=5, sfill=INK)
                    c.text(w["x"], ln["base"], w["t"], f, RED, anchor="ls", tr=2)
                else:
                    c.text(w["x"], ln["base"], w["t"], f, INK, anchor="ls", tr=2)
        cv.comp(c.im)


def badge_clunker(size=1024, br=None):
    br = br or BRANDS["clunker"]
    if br.logo is not None:
        return _logo_badge(br.logo, size, "shield", hx(CK["INK"]), 0.07, hx(CK["WHITE"]))
    c = _C(1024, 1024); cx = 512
    INK, WHITE, RED, BLUE, YEL = (hx(CK[k]) for k in ("INK", "WHITE", "RED", "BLUE", "YEL"))
    c.poly(_shield_pts(cx, 60, 800, 900), fill=INK, outline=INK, width=34)
    c.poly(_shield_pts(cx, 80, 740, 840), fill=WHITE)
    c.poly(_shield_pts(cx, 104, 690, 790), fill=RED)
    lay = _C(1024, 1024); lay.poly([(0, 430), (1024, 330), (1024, 560), (0, 660)], fill=BLUE)
    mk = _C(1024, 1024); mk.poly(_shield_pts(cx, 104, 690, 790), fill=(255, 255, 255, 255))
    lay.im.putalpha(ImageChops.multiply(lay.im.split()[3], mk.im.split()[3])); c.im.alpha_composite(lay.im)
    _star(c, cx, 290, 118, YEL, INK, 14)
    ini = br.initials[:3]
    f = F2("bangers", fit2("bangers", ini, 380, 340))
    c.text(cx + 10, 640, ini, f, INK, anchor="ms", stroke=10, sfill=INK)
    c.text(cx, 630, ini, f, WHITE, anchor="ms", stroke=10, sfill=INK)
    for x0, x1 in [(200, 300), (724, 824)]:
        c.line([(x0, 700), (x1, 700)], fill=YEL, width=14)
    sub = _extra(br, "badge_sub", br.name.split()[-1]).upper()
    c.text(cx, 790, sub, F2("bangers", fit2("bangers", sub, 420, 84, tr=8)), YEL, anchor="ms", tr=8, stroke=6, sfill=INK)
    im = c.out()
    return im if size == 1024 else im.resize((size, size), Image.Resampling.LANCZOS)


def _burst(c, cx, cy, r1, r2, n, fill, rot=0):
    pts = []
    for i in range(n * 2):
        a = math.pi * 2 * i / (n * 2) + math.radians(rot); r = r1 if i % 2 == 0 else r2
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    c.poly(pts, fill=fill)


def _dots(c, box, step, rmax, color, fn):
    x0, y0, x1, y1 = box
    row, y = 0, y0
    while y < y1:
        x = x0 + (step / 2 if row % 2 else 0)
        while x < x1:
            r = rmax * fn(x, y)
            if r > 0.8:
                c.ell((x - r, y - r, x + r, y + r), fill=color)
            x += step
        y += step * 0.866; row += 1


def frame_clunker(br: Brand):
    BLUE, BLUE2, RED, YEL, INK, WHITE = (hx(CK[k]) for k in ("BLUE", "BLUE2", "RED", "YEL", "INK", "WHITE"))
    c = _C(W, H, BLUE)
    _dots(c, (0, 0, W, H), 26, 11, BLUE2, lambda x, y: (max(0, 1 - (y / H)) * 0.9 + 0.1) if y < 700 else ((max(0, (y - 1300) / 700) * 0.9 + 0.1) if y > 1300 else 0.15))
    panel = [(30, 54), (1050, 24), (1050, 1370), (30, 1404)]
    c.hole(panel)
    c.poly(panel, outline=INK, width=14)
    _burst(c, 905, 190, 120, 78, 11, INK, 10)
    _burst(c, 898, 182, 118, 76, 11, YEL, 10)
    c.text(898, 182, _extra(br, "sfx", "VROOM!").upper(), F2("bangers", 70), RED, anchor="mm", stroke=5, sfill=INK)
    c.poly([(0, 1450), (1080, 1420), (1080, 1920), (0, 1920)], fill=BLUE)
    _dots(c, (0, 1440, W, H), 22, 9, BLUE2, lambda x, y: 0.15 + 0.85 * ((y - 1440) / 480))
    # POLISH v2 (full thing): a second halftone layer — small INK dots
    # on a wider, offset grid, so the band reads as two-tone comic
    # print (BLUE2 + INK) instead of a single flat tone. Drawn before
    # the plate/badge/handle/barcode, so those cover the dots.
    # POLISH v2c (Sierra: "a few black dots going past the bar"): the
    # box started at y 1440 but the slanted top line is at y 1450 on
    # the left, so the first row of dots poked above the line into the
    # strip between the game and the band. Now starts at y 1460,
    # below the line everywhere.
    _dots(c, (0, 1460, W, H), 30, 7, INK, lambda x, y: 0.5)
    c.poly([(0, 1450), (1080, 1420)], outline=INK, width=12)
    plate = [(300, 1520), (1034, 1490), (1042, 1700), (308, 1730)]
    c.poly([(x + 10, y + 12) for x, y in plate], fill=INK)
    c.poly(plate, fill=RED, outline=INK, width=10)
    c.poly([(318, 1538), (1020, 1510), (1026, 1530), (324, 1558)], fill=WHITE)
    # POLISH v2 (full thing): dents on the name plate — the tagline is
    # "one dent at a time", so the plate itself looks like dented metal.
    # Two dimples in the plate's side margins (clear of the name and the
    # white strip): a dark dimple (pre-blended darker red) + a small
    # light crescent at its top-left (pre-blended lighter red).
    # Pre-blended to avoid the _C alpha trap.
    for (_dx, _dy) in [(340, 1600), (1010, 1590)]:
        c.ell((_dx - 12, _dy - 12, _dx + 12, _dy + 12), fill=_mix(RED, INK, 0.35))
        c.ell((_dx - 9, _dy - 10, _dx - 1, _dy - 2), fill=_mix(RED, WHITE, 0.5))
    nm = br.name.upper()
    sz = fit2("bangers", nm, 640, 190, tr=2)
    c.text(676, 1668, nm, F2("bangers", sz), INK, anchor="mm", tr=2)
    c.text(670, 1660, nm, F2("bangers", sz), YEL, anchor="mm", tr=2, stroke=7, sfill=INK)
    c.poly([(318, 1744), (1030, 1722), (1034, 1790), (322, 1812)], fill=INK)
    tag = (L.tagline_text(br) or br.name.upper()).rstrip(".")
    c.text(676, 1780, tag, F2("lilita", fit2("lilita", tag, 690, 36, tr=1)), WHITE, anchor="mm", tr=1)
    handle = br.handle or ""
    hw = max(322, c.tw(handle, F2("lilita", 36)) + 60)
    c.rect((318, 1840, 318 + hw, 1894), fill=WHITE, outline=INK, width=6, r=27)
    c.text(318 + hw / 2, 1869, handle, F2("lilita", 36), hx(CK["BLUE"]), anchor="mm")
    c.text(1036, 1876, _extra(br, "issue", "ISSUE #1").upper(), F2("bangers", 46), YEL, anchor="rm", tr=2, stroke=4, sfill=INK)
    # POLISH v1 (batch 6): a sparse star sprinkle in the bare top strip
    # of the band (y 1460-1478, clear of the slanted top line, the plate
    # and the badge) — comic-book sparkle over the halftone dots.
    # POLISH v2b (Sierra: "lets better the stars its hard to see them
    # atm"): the r 7-10 stars with no outline vanished into the blue
    # at chat size. Now bigger (r 12-15), sharper (inner 0.35), and
    # with a black outline (width 2) so they pop against the blue.
    # POLISH v2d (Sierra: "still hard to see against the black"): the
    # black outline blended with the black halftone dots and the black
    # lines around them. Now ALL yellow (the highest contrast against
    # blue — white was too low-contrast) with a WHITE outline (width
    # 3) instead of black, so they pop against the blue AND the black
    # dots. Same 7 positions, y centred at 1468.
    for (sx, sy, sr) in [(90, 1468, 14), (210, 1468, 12), (390, 1468, 15),
                         (530, 1468, 13), (700, 1468, 14), (860, 1468, 12),
                         (1000, 1468, 13)]:
        _star(c, sx, sy, sr, YEL, outline=WHITE, ow=3, inner=0.35)
    # POLISH v1 (batch 6): a comic-book barcode in the bare bottom gap
    # (handle chip ends x 640, ISSUE #1 starts x 900) — a real cover
    # element, not filler. Seeded so it is identical every render.
    brnd = random.Random(9)
    c.rect((680, 1846, 830, 1888), fill=WHITE, outline=INK, width=3, r=6)
    bx = 688
    while bx < 822:
        bw = brnd.randint(3, 7)
        c.rect((bx, 1852, bx + bw, 1882), fill=INK)
        bx += bw + brnd.randint(2, 4)
    # POLISH v2 (full thing): a "25¢" cover price in the bottom-left
    # (below the badge, left of the handle chip) — old comics put the
    # price right on the cover, and it pairs with the barcode.
    c.ell((50, 1830, 110, 1890), fill=WHITE, outline=INK, width=3)
    c.text(80, 1860, "25¢", F2("bangers", 28), INK, anchor="mm")
    bd = badge_clunker(330, br)
    c.comp(_shadow(lambda m: m.ell((40, 1500, 330, 1790), fill=(0, 0, 0, 255)), (0, 0, 0, 120), 6, (8, 10)))
    c.paste(bd, 0, 1480)
    return c.out(), {"game_y": 0}


# ================================================================ 3. ODOMETER  (Dusty Odometer)
OD = dict(COCOA="#3B2218", CREAM="#F6E7C8", MUST="#E7A33B", ORANGE="#D2552B", TEAL="#1E6F72", TEAL2="#2A8E8C")


class OdometerCaptions(_Caps):
    look = "odometer"
    font_n = font_h = "shrikhand"
    base_size, gap, max_w, line_h, upper_all, max_lines = 92, 24, 800, 120 / 92, False, 3
    pad_top, pad_bot = 1.0, 0.45
    cy_default = 505

    def word_w(self, t, hi, size):
        return F2("shrikhand", size).getlength(t) / S + 6 * size / 92

    def draw(self, cv, lay, nvis):
        s = lay["size"]; k = s / 92; c = self._canvas(cv); f = F2("shrikhand", s)
        COCOA, CREAM, MUST, ORANGE, TEAL = (hx(OD[x]) for x in ("COCOA", "CREAM", "MUST", "ORANGE", "TEAL"))
        for ln, vis in visible(lay, nvis):
            for w in vis:
                x, y = w["x"], ln["base"]
                fill, shad = (MUST, ORANGE) if w["hi"] else (CREAM, TEAL)
                # POLISH v2 (batch 5): no plate around the words (Sierra:
                # "i dont like the square around the words") — the
                # contrast comes from a much heavier outline and a deeper
                # shadow instead, so the words read over bright sky with
                # nothing boxed around them. Size stays 92.
                c.text(x + 12 * k, y + 12 * k, w["t"], f, COCOA, anchor="ls", stroke=14 * k, sfill=COCOA)
                c.text(x + 8 * k, y + 8 * k, w["t"], f, shad, anchor="ls", stroke=14 * k, sfill=COCOA)
                c.text(x, y, w["t"], f, fill, anchor="ls", stroke=14 * k, sfill=COCOA)
                c.text(x, y, w["t"], f, fill, anchor="ls")
        cv.comp(c.im)


def _sun_rays(c, cx, cy, r0, r1, n, fill, rot=0):
    for i in range(n):
        a0 = math.radians(rot + 360 * i / n); a1 = math.radians(rot + 360 * (i + 0.5) / n)
        c.poly([(cx + r0 * math.cos(a0), cy + r0 * math.sin(a0)), (cx + r1 * math.cos(a0), cy + r1 * math.sin(a0)),
                (cx + r1 * math.cos(a1), cy + r1 * math.sin(a1)), (cx + r0 * math.cos(a1), cy + r0 * math.sin(a1))], fill=fill)


def badge_odometer(size=1024, br=None):
    br = br or BRANDS["odometer"]
    COCOA, CREAM, MUST, ORANGE, TEAL, TEAL2 = (hx(OD[x]) for x in ("COCOA", "CREAM", "MUST", "ORANGE", "TEAL", "TEAL2"))
    if br.logo is not None:
        return _logo_badge(br.logo, size, "circle", hx(OD["COCOA"]), 0.05, hx(OD["ORANGE"]))
    c = _C(1024, 1024); cx = cy = 512
    c.ell((20, 20, 1004, 1004), fill=COCOA); c.ell((52, 52, 972, 972), fill=CREAM)
    c.ell((86, 86, 938, 938), fill=ORANGE); c.ell((122, 122, 902, 902), fill=MUST)
    ray = _C(1024, 1024); _sun_rays(ray, cx, 640, 0, 700, 20, hx("#F2B957"))
    mk = _C(1024, 1024); mk.ell((122, 122, 902, 902), fill=(255, 255, 255, 255))
    ray.im.putalpha(ImageChops.multiply(ray.im.split()[3], mk.im.split()[3])); c.im.alpha_composite(ray.im)
    c.pie((262, 330, 762, 830), 180, 360, ORANGE)
    c.pie((322, 390, 702, 770), 180, 360, CREAM)
    for i, col in enumerate([TEAL, TEAL2, COCOA]):
        c.rect((122, 620 + i * 52, 902, 664 + i * 52), fill=col)
    c.ell((86, 86, 938, 938), outline=ORANGE, width=36)
    c.ell((52, 52, 972, 972), outline=CREAM, width=36)
    c.ell((20, 20, 1004, 1004), outline=COCOA, width=14)
    digits = _extra(br, "odo", "00420")[:5].rjust(5, "0")
    c.rect((332, 468, 692, 572), fill=COCOA, r=16)
    for i, ch in enumerate(digits):
        x = 512 + (i - 2) * 68
        c.rect((x - 29, 478, x + 29, 562), fill=CREAM, r=8)
        c.text(x, 545, ch, F2("courierb", 80), COCOA, anchor="ms")
    top, bot = _words2(br.name)
    top = top.upper(); bot = (bot or (L.tagline_text(br).split(".")[0] if br.tagline else "") or "")
    c.text(512, 300, top, F2("shrikhand", fit2("shrikhand", top, 560, 120)), COCOA, anchor="ms")
    c.text(512, 856, bot, F2("josefin", fit2("josefin", bot, 520, 58, 700, tr=12), 700), COCOA, anchor="ms", tr=12)
    im = c.out()
    return im if size == 1024 else im.resize((size, size), Image.Resampling.LANCZOS)


def frame_odometer(br: Brand):
    COCOA, CREAM, MUST, ORANGE, TEAL = (hx(OD[x]) for x in ("COCOA", "CREAM", "MUST", "ORANGE", "TEAL"))
    c = _C(W, H, COCOA)
    _sun_rays(c, 540, 1500, 0, 2400, 36, hx("#46291D"), rot=3)
    wx0, wy0, wx1, wy1 = 62, 62, 1018, 1420
    for col, off in [(TEAL, 66), (ORANGE, 44), (MUST, 22)]:
        c.poly(_poly_pts_arch(wx0 - off, wy0 - off, wx1 + off, wy1), fill=col)
    c.poly(_poly_pts_arch(wx0 - 6, wy0 - 6, wx1 + 6, wy1), fill=COCOA)
    c.hole(_poly_pts_arch(wx0, wy0, wx1, wy1))
    for i, col in enumerate([MUST, ORANGE, TEAL]):
        c.rect((0, 1446 + i * 26, 1080, 1446 + i * 26 + 18), fill=col)
    line1, line2 = _words2(br.name)
    nm_x = 700
    nsz = fit2("shrikhand", max([line1, line2], key=len), 620, 140)
    if line2:
        for txt, y in ((line1, 1600), (line2, 1712)):
            c.text(nm_x + 5, y + 6, txt, F2("shrikhand", nsz), ORANGE, anchor="ms")
            c.text(nm_x, y, txt, F2("shrikhand", nsz), CREAM, anchor="ms")
    else:
        nsz = fit2("shrikhand", line1, 620, 170)
        c.text(nm_x + 5, 1670 + 6, line1, F2("shrikhand", nsz), ORANGE, anchor="ms")
        c.text(nm_x, 1670, line1, F2("shrikhand", nsz), CREAM, anchor="ms")
    tag = L.tagline_text(br)
    c.text(nm_x, 1766, tag, F2("josefin", fit2("josefin", tag or " ", 640, 31, 700, tr=5), 700), MUST, anchor="ms", tr=5)
    handle = br.handle or ""
    c.rect((nm_x - 245, 1796, nm_x + 245, 1844), fill=TEAL, r=24)
    c.text(nm_x, 1830, handle, F2("josefin", 32, 700), CREAM, anchor="ms", tr=3)
    # POLISH v2 (batch 5): a retro "MILE 420" road sign fills the bare
    # top-right of the band (probed: "Dusty" ends x 886, "Odometer" top
    # is y 1592, stripes end y 1516 — the sign sits clear at
    # (905,1522)-(1070,1590)). Ties to the badge's "00420". And a
    # dashed cream road centre line across the strip between the chip
    # (ends 1844) and the bottom stripes (start 1880).
    c.rect((905, 1522, 1070, 1590), fill=MUST, outline=COCOA, width=4, r=12)
    c.text(987, 1558, "MILE 420", F2("josefin", 26, 700), COCOA, anchor="ms", tr=3)
    for dx in range(360, 1010, 65):
        c.line([(dx, 1862), (dx + 40, 1862)], fill=CREAM, width=5)
    for i, col in enumerate([TEAL, ORANGE, MUST]):
        c.rect((0, 1880 + i * 14, 1080, 1880 + i * 14 + 14), fill=col)
    bd = badge_odometer(290, br)
    c.comp(_shadow(lambda m: m.ell((52, 1540, 342, 1830), fill=(0, 0, 0, 255)), (0, 0, 0, 130), 8, (6, 10)))
    c.paste(bd, 52, 1534)
    return c.out(), {"game_y": 0}


# ================================================================ 4. DASHCAM  (Backseat Footage)
DC = dict(G0="#0E1114", G1="#1B2127", MINT="#5CF2B0", AMB="#FFB020", RED="#FF4B3E", WHITE="#F4F7F5", DIM="#8A969E")


class DashcamCaptions(_Caps):
    look = "dashcam"
    font_n = font_h = "spacemonob"
    base_size, gap, max_w, line_h, upper_all, max_lines = 64, 18, 780, 108 / 64, False, 2
    pad_top, pad_bot, pad_word = 1.1, 0.4, 40
    cy_default = 440
    LEFT = 64
    PAD = 20

    def layout(self, words, cx=SAFE_CX, cy=None):
        lay = super().layout(words, cx, cy)
        # subtitle boxes are left aligned: text starts at LEFT + PAD
        for ln in lay["lines"]:
            dx = (self.LEFT + self.PAD * lay["size"] / 64) - ln["x0"]
            ln["x0"] += dx
            for w in ln["words"]:
                w["x"] += dx
        return lay

    def draw(self, cv, lay, nvis):
        s = lay["size"]; k = s / 64; c = self._canvas(cv); f = F2("spacemonob", s)
        G0, WHITE, AMB = hx(DC["G0"]), hx(DC["WHITE"]), hx(DC["AMB"])
        pad = self.PAD * k
        for ln, vis in visible(lay, nvis):
            if not vis:
                continue
            y = ln["base"]; xb0 = ln["x0"] - pad; xb1 = vis[-1]["x"] + vis[-1]["w"] + pad
            c.rect((xb0, y - 70 * k, xb1, y + 22 * k), fill=hx(DC["G0"], 218), r=12 * k)
            for w in vis:
                if w["hi"]:
                    c.rect((w["x"], y - 62 * k, w["x"] + w["w"], y + 14 * k), fill=AMB, r=8 * k)
                    c.text(w["x"] + w["w"] / 2, y, w["t"], f, G0, anchor="ms")
                else:
                    c.text(w["x"], y, w["t"], f, WHITE, anchor="ls")
        cv.comp(c.im)

    def word_w(self, t, hi, size):
        f = F2("spacemonob", size)
        return f.getlength(t) / S + (40 * size / 64 if hi else 0)


def _lens(c, cx, cy, r):
    MINT = hx(DC["MINT"])
    c.ell((cx - r, cy - r, cx + r, cy + r), fill=hx("#232B32"))
    c.ell((cx - r * 0.86, cy - r * 0.86, cx + r * 0.86, cy + r * 0.86), outline=MINT, width=max(3, r * 0.06))
    c.ell((cx - r * 0.74, cy - r * 0.74, cx + r * 0.74, cy + r * 0.74), fill=hx("#06080A"))
    c.ell((cx - r * 0.52, cy - r * 0.52, cx + r * 0.52, cy + r * 0.52), fill=hx("#0F2A33"))
    c.ell((cx - r * 0.30, cy - r * 0.30, cx + r * 0.30, cy + r * 0.30), fill=hx("#123F4A"))
    c.ell((cx - r * 0.13, cy - r * 0.13, cx + r * 0.13, cy + r * 0.13), fill=hx("#06080A"))
    c.ell((cx - r * 0.50, cy - r * 0.52, cx - r * 0.22, cy - r * 0.24), fill=(255, 255, 255, 190))
    c.ell((cx + r * 0.18, cy + r * 0.22, cx + r * 0.3, cy + r * 0.34), fill=(255, 255, 255, 120))


def badge_dashcam(size=1024, br=None):
    br = br or BRANDS["dashcam"]
    G0, G1, MINT, AMB, RED, WHITE = (hx(DC[x]) for x in ("G0", "G1", "MINT", "AMB", "RED", "WHITE"))
    if br.logo is not None:
        return _logo_badge(br.logo, size, "rrect", MINT, 0.04, G0)
    c = _C(1024, 1024)
    c.rect((30, 30, 994, 994), fill=G0, outline=MINT, width=22, r=170)
    c.rect((74, 74, 950, 950), outline=G1, width=6, r=130)
    for (x, y, dx, dy) in [(120, 120, 1, 1), (904, 120, -1, 1), (120, 904, 1, -1), (904, 904, -1, -1)]:
        c.line([(x, y + dy * 70), (x, y), (x + dx * 70, y)], fill=AMB, width=14)
    _lens(c, 512, 420, 270)
    c.ell((770, 150, 830, 210), fill=RED)
    c.text(744, 196, "REC", F2("chakrab", 58), WHITE, anchor="rs", tr=4)
    a, b = _words2(br.name)
    a = a.upper(); b = (b or (L.tagline_text(br).split(",")[0] if br.tagline else "") or "")
    c.text(512, 800, a, F2("chakrab", fit2("chakrab", a, 780, 112, tr=6)), WHITE, anchor="ms", tr=6)
    c.text(512, 900, b, F2("spacemonob", fit2("spacemonob", b or " ", 700, 62, tr=14)), AMB, anchor="ms", tr=14)
    im = c.out()
    return im if size == 1024 else im.resize((size, size), Image.Resampling.LANCZOS)


def frame_dashcam(br: Brand):
    G0, G1, MINT, AMB, RED, WHITE, DIM = (hx(DC[x]) for x in ("G0", "G1", "MINT", "AMB", "RED", "WHITE", "DIM"))
    c = _C(W, H, G0)
    c.hole([(0, 0), (W, 0), (W, WIN_H), (0, WIN_H)])
    for y in range(0, WIN_H, 4):                                   # very light static scanlines (no motion)
        c.rect((0, y, W, y + 1), fill=(0, 0, 0, 22))
    c.rect((0, 1392, W, 1450), fill=hx(DC["G0"], 205))
    f = F2("spacemonob", 27)
    c.text(40, 1431, "SPD 47 MPH", f, WHITE, anchor="ls", tr=2)
    c.text(300, 1431, "G-SENSOR OK", f, MINT, anchor="ls", tr=2)
    c.text(1040, 1431, "LOOP 3/5", f, AMB, anchor="rs", tr=2)
    # POLISH v2c (Sierra: "put the gps back"): the GPS is back in the
    # bottom info bar, between G-SENSOR and LOOP — where it was in
    # v2. (The move under the CAM chip was the wrong thing; Sierra
    # corrected it.) Mint, with a lock dot. Miami / Vice City coords.
    c.ell((540, 1412, 552, 1424), fill=MINT)
    c.text(560, 1431, "GPS 25.7617N 80.1918W", F2("spacemonob", 22), MINT, anchor="ls", tr=1)
    for (x, y, dx, dy) in [(34, 34, 1, 1), (1046, 34, -1, 1), (34, 1356, 1, -1), (1046, 1356, -1, -1)]:
        c.line([(x, y + dy * 76), (x, y), (x + dx * 76, y)], fill=MINT, width=7)
    c.rect((60, 58, 262, 118), fill=hx(DC["G0"], 205), r=14)
    c.ell((78, 76, 104, 102), fill=RED)
    c.text(120, 104, "REC", F2("chakrab", 40), WHITE, anchor="ls", tr=3)
    c.rect((60, 126, 330, 176), fill=hx(DC["G0"], 205), r=12)
    c.text(78, 164, "CAM 04  00:22:14", F2("spacemonob", 25), WHITE, anchor="ls")
    c.rect((818, 58, 1020, 108), fill=hx(DC["G0"], 205), r=12)
    c.text(919, 92, "1080P  30FPS", F2("spacemonob", 22), MINT, anchor="ms")
    # band
    c.rect((0, 1450, W, H), fill=G0)
    gl = _mix((14, 17, 20), (27, 33, 39), 150 / 255); gl2 = _mix((14, 17, 20), (27, 33, 39), 110 / 255)
    for i in range(0, 12):
        c.line([(0, 1450 + i * 40), (W, 1450 + i * 40)], fill=gl, width=2)
    for i in range(0, 28):
        c.line([(i * 40, 1450), (i * 40, H)], fill=gl2, width=2)
    c.rect((0, 1450, W, 1458), fill=MINT)
    # POLISH v1 (batch 6): dashcam static — a sparse speckle of
    # pre-blended opaque dots across the band, drawn right after the
    # grid so the text and badge sit on top. (Translucent fills on this
    # canvas punch transparent holes that read as black — see Rovers
    # v2 — so every dot is pre-blended with _mix, never low-alpha.)
    srnd = random.Random(13)
    for _ in range(180):
        sx, sy = srnd.randint(20, 1060), srnd.randint(1462, 1908)
        sr = srnd.randint(1, 2)
        scol = srnd.choice([_mix(G0, MINT, 0.18), _mix(G0, WHITE, 0.12), _mix(G0, DIM, 0.15)])
        c.ell((sx - sr, sy - sr, sx + sr, sy + sr), fill=scol)
    c.text(50, 1500, "SYSTEM LOG  //  CH-04", F2("spacemono", 24), DIM, anchor="ls", tr=2)
    c.text(1030, 1500, "STORAGE 71%", F2("spacemono", 24), DIM, anchor="rs", tr=2)
    # POLISH v2 (full thing): a storage bar under the "STORAGE 71%"
    # text — makes the number visual. Outline + 71% filled in mint.
    # POLISH v2b (Sierra: "fix storage to where it doesnt overlay
    # words"): the bar sat at y 1512-1526, overlapping the tail of
    # the event-log line ("ZONE B" ends at x ~833, the bar started
    # at x 830). Now dropped to y 1540-1554, below the log line and
    # above the radar.
    # POLISH v2d (Sierra: "make the storage bar smaller ... right
    # under the words storage instead of spaced out"): the bar was
    # 200px wide and 40px below the text — wider than the words and
    # floating. Now it measures the "STORAGE 71%" text and sits
    # directly under it (8px gap), exactly the text's width, 10px
    # tall.
    _stw = c.tw("STORAGE 71%", F2("spacemono", 24), 2)
    _sx0 = 1030 - _stw
    c.rect((_sx0, 1508, 1030, 1518), outline=DIM, width=2)
    c.rect((_sx0, 1508, _sx0 + _stw * 0.71, 1518), fill=MINT)
    # POLISH v1 (batch 6): one event-log line in the bare strip between
    # the SYSTEM LOG header and the name — the moment the clip caught.
    c.text(392, 1532, "22:14:07  MOTION DETECTED - ZONE B", F2("spacemono", 20), AMB, anchor="ls", tr=1)
    bd = badge_dashcam(300, br)
    c.comp(_shadow(lambda m: m.rect((50, 1560, 350, 1860), fill=(0, 0, 0, 255), r=50), (0, 0, 0, 140), 10, (0, 8)))
    c.paste(bd, 50, 1548)
    x0 = 392
    a, b = _words2(br.name)
    a, b = a.upper(), b.upper()
    fs = fit2("chakrab", max([a, b], key=len), 600, 98, tr=3)
    c.text(x0, 1650, a, F2("chakrab", fs), WHITE, anchor="ls", tr=3)
    if b:
        c.text(x0, 1738, b, F2("chakrab", fs), AMB, anchor="ls", tr=3)
        bw = c.tw(b, F2("chakrab", fs), 3)
        c.rect((x0 + bw + 14, 1672, x0 + bw + 44, 1738), fill=MINT)
    handle = br.handle or ""
    c.text(x0, 1786, handle, F2("spacemonob", fit2("spacemonob", handle or " ", 640, 38, tr=1)), MINT, anchor="ls", tr=1)
    tag = L.tagline_text(br)
    c.text(x0, 1832, tag, F2("spacemono", fit2("spacemono", tag or " ", 640, 28)), WHITE, anchor="ls")
    x = x0
    for t, col in [("REC", RED), ("MIC OFF", DIM), ("LOOP ON", MINT)]:
        w = c.tw(t, F2("chakram", 24), 2) + 40
        c.rect((x, 1860, x + w, 1896), outline=col, width=3, r=18)
        c.text(x + w / 2, 1886, t, F2("chakram", 24), col, anchor="ms", tr=2)
        x += w + 14
    # POLISH v2 (full thing): three pure-shape instruments in the
    # band's empty right strip and bottom-right — no words, just
    # graphics, filling the dead space with working dashcam gear.
    # (1) Radar sweep (top of the right strip): a CCTV radar — dark
    # disc, mint ring, range rings, a sweep beam, and a blip where
    # it caught something.
    # POLISH v2b (Sierra: "move the gauges down a tad"): both dials
    # dropped 12px.
    # POLISH v2d (Sierra: "make the gauges smaller"): both dials
    # shrunk from r 55 to r 45, with the rings, blip, ticks, and
    # needle scaled to match.
    _rx, _ry, _rr = 965, 1627, 45
    c.ell((_rx - _rr, _ry - _rr, _rx + _rr, _ry + _rr), fill=G1, outline=MINT, width=2)
    c.ell((_rx - 30, _ry - 30, _rx + 30, _ry + 30), outline=DIM, width=1)
    c.ell((_rx - 15, _ry - 15, _rx + 15, _ry + 15), outline=DIM, width=1)
    c.line([(_rx - _rr, _ry), (_rx + _rr, _ry)], fill=DIM, width=1)
    c.line([(_rx, _ry - _rr), (_rx, _ry + _rr)], fill=DIM, width=1)
    _sa = math.radians(-45)
    c.line([(_rx, _ry), (_rx + _rr * math.cos(_sa), _ry + _rr * math.sin(_sa))], fill=MINT, width=2)
    _ba = math.radians(120)
    _bx, _by = _rx + 25 * math.cos(_ba), _ry + 25 * math.sin(_ba)
    c.ell((_bx - 4, _by - 4, _bx + 4, _by + 4), fill=MINT)
    # (2) Speedometer gauge (bottom of the right strip): a real
    # instrument, not a readout. Dark disc, mint ring, tick marks
    # across the top, and an amber needle at 47 MPH (matching the
    # SPD readout in the bottom bar).
    _gx, _gy, _gr = 965, 1767, 45
    c.ell((_gx - _gr, _gy - _gr, _gx + _gr, _gy + _gr), fill=G1, outline=MINT, width=2)
    for _ta in [180, 210, 240, 270, 300, 330, 360]:
        _a = math.radians(_ta)
        c.line([(_gx + 38 * math.cos(_a), _gy + 38 * math.sin(_a)),
                (_gx + 43 * math.cos(_a), _gy + 43 * math.sin(_a))], fill=MINT, width=2)
    _na = math.radians(180 + (47 / 100) * 180)
    c.line([(_gx, _gy), (_gx + 41 * math.cos(_na), _gy + 41 * math.sin(_na))], fill=AMB, width=3)
    c.ell((_gx - 5, _gy - 5, _gx + 5, _gy + 5), fill=AMB)
    # (3) Mini route map — a horizontal strip map (roads, a highlighted
    # mint route, and the car as a dot on it). Pure shapes, no words.
    # POLISH v2c (Sierra: "the thing on the very bottom right under
    # the gauges right next to the word loop on ... move it under the
    # profile pic"): the map moved from the bottom-right (next to
    # LOOP ON) to under the badge (the profile pic), at (60,1856)-
    # (290,1916) — below the badge, left of the chips.
    c.rect((60, 1856, 290, 1916), fill=G1, outline=DIM, width=2)
    c.line([(70, 1896), (280, 1896)], fill=DIM, width=2)
    c.line([(160, 1866), (160, 1906)], fill=DIM, width=2)
    c.line([(70, 1866), (280, 1906)], fill=DIM, width=2)
    c.line([(70, 1896), (220, 1896)], fill=MINT, width=3)
    c.ell((210, 1891, 220, 1901), fill=MINT, outline=WHITE, width=2)
    return c.out(), {"game_y": 0}


# ================================================================ 5. ROVERS  (Rear-End Rovers FC)
RV = dict(GREEN="#14883F", GREEN2="#107A37", NAVY="#0A1E3C", CHALK="#F4F4EE", CORAL="#FF5A4E")


def _para(c, x0, y0, x1, y1, slant, fill, outline=None, ow=0):
    c.poly([(x0 + slant, y0), (x1 + slant, y0), (x1, y1), (x0, y1)], fill=fill, outline=outline, width=ow)


class RoversCaptions(_Caps):
    look = "rovers"
    font_n = font_h = "barlowxb"
    base_size, gap, max_w, line_h, upper_all, max_lines = 112, 16, 700, 128 / 112, True, 3
    pad_top, pad_bot, pad_word = 0.9, 0.3, 40
    cy_default = 514

    def draw(self, cv, lay, nvis):
        s = lay["size"]; k = s / 112; c = self._canvas(cv); f = F2("barlowxb", s)
        NAVY, CHALK, CORAL = hx(RV["NAVY"]), hx(RV["CHALK"]), hx(RV["CORAL"])
        pad, slant = 26 * k, 28 * k
        for ln, vis in visible(lay, nvis):
            if not vis:
                continue
            y = ln["base"]; xs = -14 * k                      # boxes lean right, so the text block sits a little left
            x0c = ln["x0"] - pad + xs; x1c = vis[-1]["x"] + vis[-1]["w"] + pad + xs
            _para(c, x0c + 8, y - 98 * k + 10, x1c + 8, y + 22 * k + 10, slant, (0, 0, 0, 100))
            _para(c, x0c, y - 98 * k, x1c, y + 22 * k, slant, NAVY, CHALK, 4)
            for w in vis:
                x = w["x"] + xs
                if w["hi"]:
                    _para(c, x - 2, y - 90 * k, x + w["w"] + 2, y + 14 * k, 18 * k, CORAL)
                    c.text(x + w["w"] / 2 + 9 * k, y - 8 * k, w["t"], f, CHALK, anchor="ms")
                else:
                    c.text(x + 10 * k, y - 8 * k, w["t"], f, CHALK, anchor="ls")
        cv.comp(c.im)


def badge_rovers(size=1024, br=None):
    br = br or BRANDS["rovers"]
    GREEN, NAVY, CHALK, CORAL = (hx(RV[x]) for x in ("GREEN", "NAVY", "CHALK", "CORAL"))
    if br.logo is not None:
        return _logo_badge(br.logo, size, "shield", hx(RV["CHALK"]), 0.05, hx(RV["NAVY"]))
    c = _C(1024, 1024); cx = 512
    c.poly(_shield_pts(cx, 50, 840, 930), fill=CHALK, outline=CHALK, width=34)
    c.poly(_shield_pts(cx, 70, 800, 890), fill=NAVY)
    lay = _C(1024, 1024)
    for i in range(7):
        lay.rect((cx - 374 + i * 107, 96, cx - 374 + (i + 1) * 107 + 1, 960), fill=GREEN if i % 2 == 0 else CHALK)
    lay.rect((0, 96, 1024, 346), fill=NAVY)
    mk = _C(1024, 1024); mk.poly(_shield_pts(cx, 96, 748, 838), fill=(255, 255, 255, 255))
    lay.im.putalpha(ImageChops.multiply(lay.im.split()[3], mk.im.split()[3])); c.im.alpha_composite(lay.im)
    for i, x in enumerate([392, 512, 632]):
        _star(c, x, 215, 44 if i == 1 else 36, CORAL if i == 1 else CHALK)
    c.rect((130, 340, 894, 470), fill=NAVY)
    c.rect((130, 346, 894, 352), fill=CORAL); c.rect((130, 458, 894, 464), fill=CORAL)
    ini = br.initials[:4]
    c.text(cx, 448, ini, F2("barlowbi", fit2("barlowbi", ini, 560, 150, tr=14)), CHALK, anchor="ms", tr=14)
    c.rect((402, 520, 622, 640), fill=hx("#1E4A80"), r=46)
    c.rect((424, 540, 600, 610), fill=hx("#0F2C52"), r=26)
    c.rect((322, 610, 702, 770), fill=NAVY, r=52, outline=CHALK, width=8)
    c.rect((346, 650, 438, 706), fill=CORAL, r=14); c.rect((586, 650, 678, 706), fill=CORAL, r=14)
    c.rect((462, 662, 562, 702), fill=CHALK, r=6)
    c.rect((306, 748, 718, 786), fill=CHALK, r=16)
    c.ell((352, 764, 428, 840), fill=hx("#06101F"), outline=CHALK, width=8)
    c.ell((596, 764, 672, 840), fill=hx("#06101F"), outline=CHALK, width=8)
    im = c.out()
    return im if size == 1024 else im.resize((size, size), Image.Resampling.LANCZOS)


def frame_rovers(br: Brand):
    GREEN, GREEN2, NAVY, CHALK, CORAL = (hx(RV[x]) for x in ("GREEN", "GREEN2", "NAVY", "CHALK", "CORAL"))
    nv = (10, 30, 60); ch = (244, 244, 238)
    c = _C(W, H, NAVY)
    c.hole([(0, 0), (W, 0), (W, WIN_H), (0, WIN_H)])
    for i in range(8):
        c.rect((0, 1450 + i * 60, W, 1450 + (i + 1) * 60), fill=GREEN if i % 2 == 0 else GREEN2)
    # POLISH v2 (batch 5): faint grass speckle across the pitch — the
    # stripes alone read flat at chat size. Fixed seed so it renders
    # identically every time. Pre-blended with _mix (opaque) — a
    # translucent fill here would punch a hole to the black frame
    # background. Drawn before the lines/panel so they sit on top.
    _rnd = random.Random(11)
    for _ in range(220):
        _sx = _rnd.randint(8, 1072); _sy = _rnd.randint(1466, 1912)
        _stripe = hx(RV["GREEN"]) if ((_sy - 1450) // 60) % 2 == 0 else hx(RV["GREEN2"])
        c.ell((_sx - 2, _sy - 2, _sx + 2, _sy + 2), fill=_mix(_stripe, hx(RV["CHALK"]), 0.12))
    # POLISH v3 (Sierra's soccer refs, Dec 1): halftone dots (image 1,
    # the ball-in-net banner) — a halftone field across the pitch, the
    # dots growing along a diagonal sweep like the banner's dot bands.
    # Same pre-blended rule as the speckle (opaque, no alpha trap).
    for _hy in range(1470, 1912, 24):
        for _hx in range(8, 1072, 24):
            if 120 <= _hx <= 1056 and 1510 <= _hy <= 1752:
                continue   # hidden behind the navy panel, skip
            _d = abs(_hx * -470 - (_hy - 1920) * 1080) / 1177.8
            _r = 1.5 + 2.5 * max(0.0, 1.0 - _d / 180.0)
            _stripe = hx(RV["GREEN"]) if ((_hy - 1450) // 60) % 2 == 0 else hx(RV["GREEN2"])
            c.ell((_hx - _r, _hy - _r, _hx + _r, _hy + _r), fill=_mix(_stripe, hx(RV["CHALK"]), 0.18))
    c.rect((0, 1450, W, 1462), fill=CHALK)
    chalk190 = _mix(nv, ch, 190 / 255)                               # chalk at 75% on the navy base, as in the original still
    c.ell((540 - 330, 1920 - 330, 540 + 330, 1920 + 330), outline=chalk190, width=6)
    c.line([(0, 1892), (W, 1892)], fill=chalk190, width=6)
    # POLISH v4 (Sierra: "best combo, high skilled quality"): the navy
    # panel becomes a premium pennant banner — pointed right end, chalk
    # outline, scarf-style coral stripe top AND bottom, drop shadow kept
    # for depth. (An inner border was tried and dropped: it crosses the
    # coral tagline bar. A diagonal weave was tried and dropped: the
    # lines can't be clipped to the pennant cleanly.)
    pan = [(150, 1510), (1056, 1510), (1075, 1631), (1026, 1752), (120, 1752)]
    c.poly([(x + 10, y + 12) for x, y in pan], fill=_mix(nv, (0, 0, 0), 110 / 255))
    c.poly(pan, fill=NAVY, outline=CHALK, width=3)
    c.poly([(150, 1510), (1056, 1510), (1052, 1522), (146, 1522)], fill=CORAL)
    c.poly([(120, 1752), (1026, 1752), (1028, 1744), (122, 1744)], fill=CORAL)
    # POLISH v4b (Sierra: "something above the words on the navy as
    # well"): a chalk rule with a coral star, centred over the name
    # (name top probed at y 1589, coral strip ends 1522 — 67px of room).
    # Rule split so the star sits in the gap, not on the line.
    c.line([(400, 1555), (685, 1555)], fill=CHALK, width=3)
    c.line([(715, 1555), (1000, 1555)], fill=CHALK, width=3)
    _star(c, 700, 1555, 12, CORAL)
    nm = br.name.upper()
    sz = fit2("barlowxb", nm, 640, 150)
    c.text(1006, 1648, nm, F2("barlowxb", sz), CHALK, anchor="rs")
    _para(c, 360, 1676, 1032, 1740, 14, CORAL)
    tag = L.tagline_text(br).rstrip(".")
    c.text(696 + 7, 1722, tag, F2("barlowbi", fit2("barlowbi", tag or " ", 620, 44, tr=5)), CHALK, anchor="mm", tr=5)
    handle = br.handle or ""
    # POLISH v5b (Sierra: "try 1 + 3"): the handle chip becomes a tag —
    # pointed left end, navy outline, drop shadow. Tag shape is a
    # pentagon: the old _para parallelogram with a point on the left,
    # pointing back toward the badge. Shadow offset (5,6) so it clears
    # the goal net below (net top y 1858).
    _tag = [(394, 1792), (714, 1792), (700, 1850), (380, 1850), (360, 1821)]
    c.poly([(x + 5, y + 6) for x, y in _tag], fill=_mix(nv, (0, 0, 0), 110 / 255))
    c.poly(_tag, fill=CHALK, outline=NAVY, width=3)
    c.text(540 + 7, 1822, handle, F2("barlowbi", fit2("barlowbi", handle or " ", 290, 38, tr=2)), NAVY, anchor="mm", tr=2)
    c.text(1030, 1822, "FULL TIME: 88'", F2("barlowb", 34), CHALK, anchor="rm", tr=2)
    bd = badge_rovers(320, br)
    c.comp(_shadow(lambda m: m.ell((40, 1500, 340, 1800), fill=(0, 0, 0, 255)), (0, 0, 0, 130), 8, (6, 10)))
    c.paste(bd, 28, 1486)
    # scoreboard bug (top-left) — POLISH v2b (Sierra: "make the score a
    # little smaller"): the 1.25x enlargement overshot. Now 1.125x around
    # its top-left corner (54,58): 68 -> 76 tall, right end 590 -> 657.
    # Segments, shield and text all scaled. Stays above the caption safe
    # box.
    y0, y1 = 58, 134
    c.poly([(x + 7, y + 9) for x, y in [(54, y0), (657, y0), (657, y1), (54, y1)]], fill=(0, 0, 0, 90))
    c.rect((54, y0, 162, y1), fill=CHALK)
    c.paste(badge_rovers(72, br), 70, y0 + 2)
    ini = br.initials[:4]; opp = _extra(br, "opp", "TRF")
    c.rect((162, y0, 288, y1), fill=NAVY); c.text(225, y1 - 16, ini, F2("barlowbi", fit2("barlowbi", ini, 112, 58, tr=3)), CHALK, anchor="ms", tr=3)
    c.rect((288, y0, 434, y1), fill=CHALK); c.text(361, y1 - 12, "3 – 0", F2("barlowbi", 65), NAVY, anchor="ms")
    c.rect((434, y0, 560, y1), fill=NAVY); c.text(497, y1 - 16, opp, F2("barlowbi", 58), CHALK, anchor="ms", tr=3)
    c.rect((560, y0, 657, y1), fill=CORAL); c.text(608, y1 - 16, "88'", F2("barlowbi", 58), CHALK, anchor="ms")
    # POLISH v2 (batch 5): the bottom-right of the pitch was bare green
    # below "FULL TIME: 88'". A corner treatment — the pitch's own
    # corner arc, a corner flag on a pole at the corner, and a ball
    # resting just inside the arc.
    c.ell((1010, 1850, 1150, 1990), outline=chalk190, width=6)
    c.line([(1074, 1852), (1074, 1920)], fill=CHALK, width=5)
    c.poly([(1074, 1852), (1074, 1882), (1038, 1867)], fill=CORAL)
    _soccer_ball(c, 1000, 1870, 16, CHALK, NAVY, 3)
    # POLISH v2b (Sierra: "i feel like it needs more"): mirror the
    # corner treatment on the bottom-left — the pitch's other corner was
    # still bare below the badge. Corner arc, flag, ball, same as the
    # right. Plus three small stars in the band's bare top strip,
    # echoing the badge's stars.
    c.ell((-70, 1850, 70, 1990), outline=chalk190, width=6)
    c.line([(6, 1852), (6, 1920)], fill=CHALK, width=5)
    c.poly([(6, 1852), (6, 1882), (42, 1867)], fill=CORAL)
    _soccer_ball(c, 80, 1870, 16, CHALK, NAVY, 3)
    _star(c, 480, 1486, 10, CHALK)
    _star(c, 540, 1486, 12, CORAL)
    _star(c, 600, 1486, 10, CHALK)
    # POLISH v3 (Sierra's soccer refs, Dec 1): a goal net with a ball
    # (image 1, the ball-in-net banner) in the open bottom-middle,
    # below the handle chip and inside the big arc. Square mesh so the
    # lines stay inside the frame — no clipping needed.
    _gx0, _gy0, _gx1, _gy1 = 495, 1858, 585, 1913
    c.rect((_gx0, _gy0, _gx1, _gy1), outline=CHALK, width=3)
    for _mx in range(_gx0 + 15, _gx1, 15):
        c.line([(_mx, _gy0), (_mx, _gy1)], fill=chalk190, width=1)
    for _my in range(_gy0 + 13, _gy1, 13):
        c.line([(_gx0, _my), (_gx1, _my)], fill=chalk190, width=1)
    _soccer_ball(c, 540, 1885, 14, CHALK, NAVY, 2)
    return c.out(), {"game_y": 0}


# ================================================================ registry
FRAMES = {"newsprint": frame_newsprint, "clunker": frame_clunker, "odometer": frame_odometer,
          "dashcam": frame_dashcam, "rovers": frame_rovers}
STYLES = {"newsprint": NewsprintCaptions, "clunker": ClunkerCaptions, "odometer": OdometerCaptions,
          "dashcam": DashcamCaptions, "rovers": RoversCaptions}
BADGES = {"newsprint": badge_newsprint, "clunker": badge_clunker, "odometer": badge_odometer,
          "dashcam": badge_dashcam, "rovers": badge_rovers}
LOOKS_TEAM_1 = list(FRAMES)
ALIASES_ARI = {"wreckage": "newsprint", "wreckage-times": "newsprint", "news-print": "newsprint", "broadsheet": "newsprint",
               "captain-clunker": "clunker", "comicbook": "clunker", "dusty-odometer": "odometer", "retro70s": "odometer",
               "backseat": "dashcam", "backseat-footage": "dashcam", "hud": "dashcam",
               "rear-end-rovers": "rovers", "matchday": "rovers", "football": "rovers"}

EXTRA_KEYS = {
    "newsprint": "weather, beat, fig, line1, line2, foot, ring2 (all optional text)",
    "clunker": "sfx (burst word), issue (corner tag), badge_sub (word under the monogram)",
    "odometer": "odo (5 digits shown on the badge odometer)",
    "dashcam": "(none)",
    "rovers": "opp (3-letter opponent on the scoreboard bug)",
}


def _mk(name, tag, handle, short, **extra):
    b = Brand(name, tag, handle, None, short)
    b.extra = extra
    return b


BRANDS = {
    "newsprint": _mk("The Wreckage Times", "Wrecks, rumors & road rage.", "@wreckagetimes", "W",
                     weather="SHOWERS OF GLASS LIKELY", beat="THE BAD-DRIVING BEAT",
                     fig="FIG. 1 — The car, unsupervised. Passengers advised to hope.",
                     line1="WRECKS · RUMORS", line2="& ROAD RAGE", foot="NO REFUNDS ON DENTS", ring2="FREE · FAST · DENTED"),
    "clunker": _mk("Captain Clunker", "Saving the day, one dent at a time.", "@captainclunker", "CC"),
    "odometer": _mk("Dusty Odometer", "Long roads. Short tempers.", "@dustyodometer", "DO", odo="00420"),
    "dashcam": _mk("Backseat Footage", "Dashcam energy, zero supervision.", "@backseatfootage", "BF"),
    "rovers": _mk("Rear-End Rovers FC", "Matchday for bad drivers.", "@rearendroversfc", "RER"),
}


def register():
    """Idempotent: add the five looks to the pack's looks module."""
    L.FRAMES.update(FRAMES)
    L.STYLES.update(STYLES)
    for k in LOOKS_TEAM_1:
        if k not in L.LOOKS:
            L.LOOKS.append(k)
    if hasattr(L, "ALIASES"):
        L.ALIASES.update(ALIASES_ARI)
    return LOOKS_TEAM_1


register()

CAPTION = "and then the *CAR* will *DRIVE* *ITSELF?*"


def _words(caption):
    return [{"w": t.strip("*"), "punch": t.startswith("*") and t.endswith("*")} for t in caption.split()]


def main():
    ap = argparse.ArgumentParser(description="Render the 5 team looks (set 1) through the pack's compose_still.")
    ap.add_argument("--still", required=True, help="1080x1920 frame or 1080x1450 game frame")
    ap.add_argument("--out", default="stills", help="output folder")
    ap.add_argument("--looks", default=",".join(LOOKS_TEAM_1))
    ap.add_argument("--caption", default=CAPTION, help="*word* = punch word")
    ap.add_argument("--cy", type=float, default=None, help="caption block centre (px from top of the game window)")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    words = _words(a.caption)
    tiles = []
    for lk in a.looks.split(","):
        lk = L.resolve_look(lk)
        im = L.compose_still(lk, BRANDS[lk], a.still, words, cy=a.cy)
        im.save(out / f"{lk}.png")
        BADGES[lk](1024, BRANDS[lk]).save(out / f"{lk}_badge.png")
        print(json.dumps({"look": lk, "out": str(out / f"{lk}.png"), "size": im.size}))
        tiles.append((lk, im))
    tw, th = 360, 640
    sheet = Image.new("RGB", (len(tiles) * (tw + 20) + 20, th + 70), (14, 14, 18))
    d = ImageDraw.Draw(sheet); fl = L.F("oswald", 28, 600, 1)
    for i, (lk, im) in enumerate(tiles):
        sheet.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (20 + i * (tw + 20), 20))
        d.text((20 + i * (tw + 20), th + 32), lk.upper(), font=fl, fill=(235, 220, 170))
    sheet.save(out / "looks_sheet_ari.jpg", quality=90)
    print(json.dumps({"sheet": str(out / "looks_sheet_ari.jpg")}))


if __name__ == "__main__":
    main()
