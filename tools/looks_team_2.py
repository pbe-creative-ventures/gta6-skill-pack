#!/usr/bin/env python3
"""Five new mock-channel looks for the PBE GTA 6 Skill Pack (team looks, set 2).

Five new looks, each for a made-up
channel, shown on the SAME demo frame as the pack's six built-in looks, so the pool grows
for the "just pick something good" moments.

The five looks (all original, no real brands / logos / people):
  news     The Night Desk   @nightdesk     "Traffic, crime, and chaos, live."  broadcast / lower-third
  vhs      Tape Deck TV     @tapedecktv    "Recorded over, kept anyway." VHS / camcorder
  redline  Redline Radio    @redlineradio  "Full throttle, no brakes."   dashboard / gauges
  comic    Panel Punch      @panelpunch    "Every frame hits different." comic book / halftone
  graffiti Spray Lane      @spraylane     "Painted loud, driven louder." graffiti / street art

Each look is a frame function + a CaptionStyle subclass, in the same shape as
tools/looks.py (v2.5), so PBE can drop them into looks.py by moving the fonts into
fonts/ and registering the names in FONT_FILES. This file registers itself into
looks.FRAMES / looks.STYLES at import time and reuses looks.compose_still, so the
stills it renders are built by the pack's own compositor.

Fonts: all SIL Open Font License, from Google Fonts (links in LOOKS_SPEC.md).
New fonts live in ./fonts next to this file; pack fonts (Lato, Oswald) load from the
pack's fonts/ via looks.F as a fallback.

Demo frame: the pack ships no full-res copy of the demo frame (the "Auto Drive"
still the six looks wear). The frame used here was recovered from the six 360x640
stills in looks/ (see demo-frame-notes in the README): house is the cleanest single
source, its caption zone patched from the other looks, upscaled 3x to 1080x1450.
The overlays are drawn at full res; only the game window is upscaled, so it is
softer than a native frame. If PBE has the native frame, re-render with --still.

Run:
  python3 looks_team_2.py --still demo_frame_1080x1450.png --out stills/
  (renders news.png, vhs.png, redline.png, comic.png, graffiti.png + contact sheet)
"""
from __future__ import annotations
import argparse, json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACK_TOOLS = HERE  # this file sits in the pack tools/ folder
sys.path.insert(0, str(PACK_TOOLS))
import looks as L

W, H, WIN_H, S = L.W, L.H, L.WIN_H, L.S
hx, P, B, vgrad = L.hx, L.P, L.B, L.vgrad
Cv, Brand, CaptionStyle, visible = L.Cv, L.Brand, L.CaptionStyle, L.visible

MY_FONTS_DIR = HERE / "fonts"
MY_FONTS = dict(
    archivo="ArchivoBlack-Regular.ttf",
    vt323="VT323-Regular.ttf",
    chakra="ChakraPetch-Bold.ttf",
    chakra_sb="ChakraPetch-SemiBold.ttf",
    chakra_r="ChakraPetch-Regular.ttf",
    bangers="Bangers-Regular.ttf",
    marker="PermanentMarker-Regular.ttf",
    spray="RubikSprayPaint-Regular.ttf",
)
_FC2 = {}
from PIL import Image, ImageDraw, ImageFont


def F2(name, size, wght=None):
    """My fonts first (./fonts), then the pack's fonts (Lato, Oswald, ...)."""
    key = (name, int(round(size * S)), wght)
    if key in _FC2:
        return _FC2[key]
    if name in MY_FONTS:
        f = ImageFont.truetype(str(MY_FONTS_DIR / MY_FONTS[name]), int(round(size * S)))
    else:
        f = L.F(name, size, wght)
    _FC2[key] = f
    return f


def fit2(name, size, max_w, text, wght=None, min_size=20):
    while size > min_size:
        f = F2(name, size, wght)
        if f.getlength(text) / S <= max_w:
            return f, size
        size -= 2
    return F2(name, size, wght), size


# ---------------------------------------------------------------- caption styles
class _MyCaps(CaptionStyle):
    def word_w(self, t, hi, size):
        f = F2(self.font_h if hi else self.font_n, size, self.wght_h if hi else self.wght_n)
        return f.getlength(t) / S + self.tracking * len(t)


class ComicCaptions(_MyCaps):
    look = "comic"
    font_n = font_h = "bangers"
    base_size, gap, max_w, line_h, upper_all, cy_default = 84, 20, 806, 1.25, True, 600  # SAFE-BOX FIX: max_w 820 -> 806 (1 px overhang)
    WHT, RED, YEL, BLK = hx("#FFFFFF"), hx("#E63329"), hx("#FFD500"), hx("#111111")

    def draw(self, cv, lay, nvis):
        s, oy = lay["size"], cv.oy
        for ln, vis in visible(lay, nvis):
            # yellow highlight bar behind punch words only
            for w in vis:
                if not w["hi"]:
                    continue
                bar = (w["x"] - 16, ln["base"] - s * 0.92, w["x"] + w["w"] + 16, ln["base"] + s * 0.30)
                cv.draw(lambda d, bar=bar: d.rectangle(B(bar, oy), fill=self.YEL))
            for w in vis:
                ff = F2("bangers", s)
                cv.draw(lambda d, w=w, b=ln["base"], ff=ff: d.text(
                    (w["x"] * S, (b - oy) * S), w["t"], font=ff,
                    fill=(self.RED if w["hi"] else self.WHT), anchor="ls",
                    stroke_width=9 * S, stroke_fill=self.BLK))


class GraffitiCaptions(_MyCaps):
    look = "graffiti"
    font_n = font_h = "marker"
    base_size, gap, max_w, line_h, upper_all, cy_default = 80, 20, 820, 1.30, False, 600
    WHT, PINK, LIME, BLK = hx("#FFFFFF"), hx("#FF2E88"), hx("#B8FF2E"), hx("#1A1A1E")

    def draw(self, cv, lay, nvis):
        s, oy = lay["size"], cv.oy
        for ln, vis in visible(lay, nvis):
            if not vis:
                continue
            cy_ = ln["base"]
            for w in vis:
                if w["hi"]:
                    cv.draw(lambda d, w=w, cy_=cy_: d.rectangle(
                        B((w["x"] - 6, cy_ + s * 0.22, w["x"] + w["w"] + 6, cy_ + s * 0.22 + 7), oy), fill=self.LIME))
            for w in vis:
                ff = F2("marker", s)
                cv.draw(lambda d, w=w, b=cy_, ff=ff: d.text(
                    (w["x"] * S, (b - oy) * S), w["t"], font=ff,
                    fill=(self.PINK if w["hi"] else self.WHT), anchor="ls",
                    stroke_width=7 * S, stroke_fill=self.BLK))


class NewsCaptions(_MyCaps):
    look = "news"
    font_n = font_h = "archivo"
    base_size, gap, max_w, line_h, upper_all, cy_default = 62, 18, 800, 1.50, True, 600
    NAVY, RED, WHT = hx("#0B1E3A"), hx("#D7263D"), hx("#FFFFFF")

    def draw(self, cv, lay, nvis):
        s, oy = lay["size"], cv.oy
        for ln, vis in visible(lay, nvis):
            if not vis:
                continue
            cy_ = ln["base"]
            x1 = vis[-1]["x"] + vis[-1]["w"]
            bar = (ln["x0"] - 30, cy_ - s * 0.98, x1 + 30, cy_ + s * 0.42)
            cv.draw(lambda d, bar=bar: d.rounded_rectangle(B(bar, oy), radius=8 * S, fill=hx("#0B1E3A", 235)))
            for w in vis:
                ff = F2("archivo", s)
                cv.draw(lambda d, w=w, b=cy_, ff=ff: d.text(
                    (w["x"] * S, (b - oy) * S), w["t"], font=ff,
                    fill=(self.RED if w["hi"] else self.WHT), anchor="ls"))


class VhsCaptions(_MyCaps):
    look = "vhs"
    font_n = font_h = "vt323"
    base_size, gap, max_w, line_h, upper_all, cy_default = 96, 18, 820, 1.15, False, 600
    WHT, RED, BLK = hx("#F5F1E8"), hx("#E63946"), hx("#141210")

    def draw(self, cv, lay, nvis):
        s, oy = lay["size"], cv.oy
        for ln, vis in visible(lay, nvis):
            for w in vis:
                ff = F2("vt323", s)
                if w["hi"]:
                    # chromatic fringe: red copy offset, then white on top
                    cv.draw(lambda d, w=w, b=ln["base"], ff=ff: d.text(
                        ((w["x"] + 4) * S, ((b + 2) - oy) * S), w["t"], font=ff,
                        fill=self.RED, anchor="ls", stroke_width=6 * S, stroke_fill=self.BLK))
                cv.draw(lambda d, w=w, b=ln["base"], ff=ff: d.text(
                    (w["x"] * S, (b - oy) * S), w["t"], font=ff,
                    fill=self.WHT, anchor="ls", stroke_width=6 * S, stroke_fill=self.BLK))


class RedlineCaptions(_MyCaps):
    look = "redline"
    font_n = font_h = "chakra"
    base_size, gap, max_w, line_h, upper_all, cy_default = 78, 20, 820, 1.35, True, 600
    WHT, RED, BLK = hx("#FFFFFF"), hx("#FF2E2E"), hx("#101014")

    def draw(self, cv, lay, nvis):
        s, oy = lay["size"], cv.oy
        for ln, vis in visible(lay, nvis):
            if not vis:
                continue
            cy_ = ln["base"]
            x1 = vis[-1]["x"] + vis[-1]["w"]
            cv.draw(lambda d, ln=ln, x1=x1, cy_=cy_: d.rectangle(
                B((ln["x0"], cy_ + s * 0.28, x1, cy_ + s * 0.28 + 6), oy), fill=self.RED))
            for w in vis:
                ff = F2("chakra", s)
                cv.draw(lambda d, w=w, b=cy_, ff=ff: d.text(
                    (w["x"] * S, (b - oy) * S), w["t"], font=ff,
                    fill=(self.RED if w["hi"] else self.WHT), anchor="ls",
                    stroke_width=7 * S, stroke_fill=self.BLK))

# ================================================================ COMIC (comic book / halftone)
def _burst(cx, cy, r_out, r_in, n=12):
    return [(cx + (r_out if k % 2 == 0 else r_in) * math.cos(math.radians(-90 + k * 360 / (2 * n))),
             cy + (r_out if k % 2 == 0 else r_in) * math.sin(math.radians(-90 + k * 360 / (2 * n)))) for k in range(2 * n)]


def frame_comic(br: Brand):
    cv = Cv(); GH = WIN_H
    YEL, RED, BLUE, BLK, WHT = hx("#FFD500"), hx("#E63329"), hx("#1B4F9C"), hx("#111111"), hx("#FFFFFF")
    cv.draw(lambda d: d.rectangle(B((0, GH, W, H)), fill=YEL))

    def dots(d):
        for yy in range(GH + 24, H, 28):
            for xx in range(14 if ((yy - GH) // 28) % 2 == 0 else 28, W, 28):
                d.ellipse(B((xx - 5, yy - 5, xx + 5, yy + 5)), fill=hx("#111111", 28))
    cv.draw(dots)
    cv.draw(lambda d: d.rectangle(B((0, GH, W, GH + 8)), fill=BLK))
    cx, cy = 150, 1685
    cv.draw(lambda d: (d.polygon(P(_burst(cx, cy, 105, 70, 12)), fill=WHT, outline=RED, width=6 * S),
                       d.text((cx * S, (cy + 10) * S), "PP", font=F2("bangers", 64), fill=BLK, anchor="ms")))
    fname, _ = fit2("bangers", 72, 560, br.name.upper(), None, 36)
    cv.draw(lambda d: (d.text((290 * S, 1690 * S), br.name.upper(), font=fname, fill=BLK, anchor="ls"),
                       d.text((292 * S, 1752 * S), br.tagline.upper(), font=F2("bangers", 34), fill=BLUE, anchor="ls")))
    if br.handle:
        fh_, _ = fit2("bangers", 28, 300, br.handle, None, 16)
        chip = (700, 1795, 1040, 1845)
        cv.draw(lambda d: (d.rounded_rectangle(B(chip), radius=25 * S, outline=BLK, width=4 * S),
                           d.text((870 * S, 1820 * S), br.handle, font=fh_, fill=BLK, anchor="ms")))
    cv.draw(lambda d: (d.rectangle(B((0, 0, W, 10)), fill=BLK), d.rectangle(B((0, GH - 10, W, GH)), fill=BLK),
                       d.rectangle(B((0, 0, 10, GH)), fill=BLK), d.rectangle(B((W - 10, 0, W, GH)), fill=BLK),
                       d.rectangle(B((12, 12, W - 12, GH - 12)), outline=WHT, width=2 * S),
                       d.polygon(P(_burst(1010, 80, 44, 30, 8)), fill=RED, outline=WHT, width=4 * S),
                       d.text((1010 * S, 92 * S), "!", font=F2("bangers", 56), fill=WHT, anchor="ms")))
    return cv.out(), {"game_y": 0}


# ================================================================ NEWS (broadcast / lower-third)
def frame_news(br: Brand):
    cv = Cv(); GH = WIN_H
    NAVY, DNAVY, RED, AMB, WHT = hx("#0B1E3A"), hx("#071224"), hx("#D7263D"), hx("#FFB627"), hx("#FFFFFF")
    cv.draw(lambda d: (d.rectangle(B((0, GH, W, H)), fill=NAVY),
                       d.rectangle(B((0, GH, W, GH + 8)), fill=RED),
                       d.rectangle(B((0, 1860, W, H)), fill=DNAVY)))
    tick = "GTA 6   \u2022   TEST DRIVES   \u2022   TRAFFIC   \u2022   CRIME   \u2022   CHAOS   \u2022   "
    ft = L.F("latol", 22)
    cv.draw(lambda d: d.text((40 * S, 1898 * S), tick, font=ft, fill=AMB, anchor="ls"))
    cv.draw(lambda d: (d.rounded_rectangle(B((60, 1520, 210, 1572)), radius=10 * S, fill=RED),
                       d.ellipse(B((82, 1536, 102, 1556)), fill=WHT),
                       d.text((118 * S, 1558 * S), "LIVE", font=F2("archivo", 30), fill=WHT, anchor="ls")))
    fname, _ = fit2("archivo", 62, 560, br.name.upper(), None, 34)
    cv.draw(lambda d: (d.text((60 * S, 1680 * S), br.name.upper(), font=fname, fill=WHT, anchor="ls"),
                       d.text((62 * S, 1745 * S), br.tagline.upper(), font=L.F("latol", 28), fill=AMB, anchor="ls")))
    if br.handle:
        fh_ = L.F("latol", 26)
        cv.draw(lambda d: d.text((1020 * S, 1680 * S), br.handle, font=fh_, fill=WHT, anchor="rs"))
    cv.draw(lambda d: (d.rectangle(B((0, 0, W, 4)), fill=WHT), d.rectangle(B((0, GH - 4, W, GH)), fill=WHT),
                       d.rectangle(B((0, 0, 4, GH)), fill=WHT), d.rectangle(B((W - 4, 0, W, GH)), fill=WHT),
                       d.rounded_rectangle(B((880, 30, 1050, 78)), radius=10 * S, fill=RED),
                       d.ellipse(B((902, 46, 920, 64)), fill=WHT),
                       d.text((934 * S, 64 * S), "LIVE", font=F2("archivo", 26), fill=WHT, anchor="ls")))
    return cv.out(), {"game_y": 0}


# ================================================================ GRAFFITI (street art)
def frame_graffiti(br: Brand):
    cv = Cv(); GH = WIN_H
    WALL, PINK, ORANGE, LIME, WHT = hx("#1A1A1E"), hx("#FF2E88"), hx("#FF6B1A"), hx("#B8FF2E"), hx("#FFFFFF")
    cv.draw(lambda d: d.rectangle(B((0, GH, W, H)), fill=WALL))
    drips = [(90, 120, PINK), (210, 70, ORANGE), (330, 150, LIME), (470, 90, PINK), (620, 140, ORANGE),
             (760, 60, LIME), (880, 110, PINK), (1010, 80, ORANGE)]
    for (x, ln, col) in drips:
        cv.draw(lambda d, x=x, ln=ln, col=col: (d.rounded_rectangle(B((x - 7, GH, x + 7, GH + ln)), radius=7 * S, fill=col),
                                                d.ellipse(B((x - 9, GH + ln - 4, x + 9, GH + ln + 14)), fill=col)))
    cx, cy = 150, 1685
    cv.draw(lambda d: (d.ellipse(B((cx - 78, cy - 78, cx + 78, cy + 78)), fill=PINK),
                       d.ellipse(B((cx - 105, cy + 10, cx - 35, cy + 80)), fill=PINK),
                       d.ellipse(B((cx + 40, cy - 80, cx + 100, cy - 20)), fill=PINK),
                       d.ellipse(B((cx - 130, cy - 30, cx - 112, cy - 12)), fill=PINK),
                       d.ellipse(B((cx + 105, cy + 30, cx + 123, cy + 48)), fill=ORANGE),
                       d.text((cx * S, (cy + 8) * S), "SL", font=F2("marker", 54), fill=WHT, anchor="ms")))
    fname, _ = fit2("spray", 72, 560, br.name.upper(), None, 36)
    cv.draw(lambda d: (d.text((290 * S, 1690 * S), br.name.upper(), font=fname, fill=PINK, anchor="ls"),
                       d.text((292 * S, 1752 * S), br.tagline.upper(), font=F2("marker", 30), fill=WHT, anchor="ls")))
    if br.handle:
        fh_, _ = fit2("marker", 26, 300, br.handle, None, 14)
        chip = (700, 1795, 1040, 1845)
        cv.draw(lambda d: (d.rounded_rectangle(B(chip), radius=25 * S, outline=PINK, width=3 * S),
                           d.text((870 * S, 1820 * S), br.handle, font=fh_, fill=WHT, anchor="ms")))
    cv.draw(lambda d: (d.rectangle(B((0, 0, W, 4)), fill=PINK), d.rectangle(B((0, GH - 4, W, GH)), fill=PINK),
                       d.rectangle(B((0, 0, 4, GH)), fill=PINK), d.rectangle(B((W - 4, 0, W, GH)), fill=PINK),
                       d.ellipse(B((990, 40, 1022, 72)), fill=LIME),
                       d.ellipse(B((1024, 56, 1044, 76)), fill=LIME),
                       d.ellipse(B((1000, 72, 1014, 86)), fill=ORANGE)))
    return cv.out(), {"game_y": 0}


# ================================================================ VHS (camcorder)
def frame_vhs(br: Brand):
    cv = Cv(); GH = WIN_H
    BLK, GREY, WHT, RED, AMB = hx("#141210"), hx("#8A8378"), hx("#F5F1E8"), hx("#E63946"), hx("#FFB627")
    cv.draw(lambda d: d.rectangle(B((0, GH, W, H)), fill=BLK))

    def scan(d):
        for y in range(GH + 4, H, 4):
            d.line(P([(0, y), (W, y)]), fill=hx("#FFFFFF", 10), width=1 * S)
    cv.draw(scan)
    cv.draw(lambda d: d.rectangle(B((0, GH, W, GH + 3)), fill=WHT))
    cv.draw(lambda d: (d.text((60 * S, 1640 * S), br.name.upper(), font=F2("vt323", 92), fill=WHT, anchor="ls"),
                       d.text((62 * S, 1720 * S), "SP 0:00:00", font=F2("vt323", 44), fill=AMB, anchor="ls"),
                       d.ellipse(B((60, 1783, 84, 1807)), fill=RED),
                       d.text((100 * S, 1810 * S), "REC", font=F2("vt323", 44), fill=RED, anchor="ls"),
                       d.text((62 * S, 1880 * S), br.tagline.upper(), font=F2("vt323", 36), fill=GREY, anchor="ls")))
    if br.handle:
        cv.draw(lambda d: d.text((1020 * S, 1640 * S), br.handle, font=F2("vt323", 40), fill=WHT, anchor="rs"))
    cv.draw(lambda d: (d.ellipse(B((820, 48, 840, 68)), fill=RED),
                       d.text((856 * S, 72 * S), "REC", font=F2("vt323", 40), fill=RED, anchor="ls"),
                       d.text((1050 * S, 72 * S), "PM 07:42", font=F2("vt323", 40), fill=WHT, anchor="rs"),
                       d.rectangle(B((0, 0, W, 2)), fill=WHT), d.rectangle(B((0, GH - 2, W, GH)), fill=WHT),
                       d.rectangle(B((0, 0, 2, GH)), fill=WHT), d.rectangle(B((W - 2, 0, W, GH)), fill=WHT)))
    return cv.out(), {"game_y": 0}


# ================================================================ REDLINE (dashboard / gauges)
def frame_redline(br: Brand):
    cv = Cv(); GH = WIN_H
    BLK, RED, AMB, STEEL, WHT = hx("#101014"), hx("#FF2E2E"), hx("#FFB627"), hx("#C8CCD4"), hx("#FFFFFF")
    cv.draw(lambda d: (d.rectangle(B((0, GH, W, H)), fill=BLK),
                       d.rectangle(B((0, GH, W, GH + 6)), fill=RED)))
    cx, cy, r = 170, 1690, 105
    cv.draw(lambda d: d.arc(B((cx - r, cy - r, cx + r, cy + r)), 180, 360, fill=WHT, width=6 * S))
    for k in range(9):
        a = math.radians(180 + k * 22.5)
        x0, y0 = cx + (r - 14) * math.cos(a), cy + (r - 14) * math.sin(a)
        x1, y1 = cx + r * math.cos(a), cy + r * math.sin(a)
        cv.draw(lambda d, x0=x0, y0=y0, x1=x1, y1=y1: d.line(P([(x0, y0), (x1, y1)]), fill=WHT, width=3 * S))
    na = math.radians(180 + 67.5)
    nx, ny = cx + 92 * math.cos(na), cy + 92 * math.sin(na)
    cv.draw(lambda d: (d.line(P([(cx, cy), (nx, ny)]), fill=RED, width=6 * S),
                       d.ellipse(B((cx - 12, cy - 12, cx + 12, cy + 12)), fill=RED),
                       d.text((cx * S, 1785 * S), "120", font=F2("chakra", 40), fill=WHT, anchor="ms"),
                       d.text((cx * S, 1825 * S), "MPH", font=F2("chakra_sb", 22), fill=STEEL, anchor="ms")))
    fname, _ = fit2("chakra", 62, 560, br.name.upper(), None, 34)
    cv.draw(lambda d: (d.text((330 * S, 1680 * S), br.name.upper(), font=fname, fill=WHT, anchor="ls"),
                       d.text((332 * S, 1745 * S), br.tagline.upper(), font=F2("chakra_sb", 26), fill=AMB, anchor="ls")))
    if br.handle:
        fh_, _ = fit2("chakra_sb", 24, 300, br.handle, None, 14)
        chip = (700, 1795, 1040, 1845)
        cv.draw(lambda d: (d.rounded_rectangle(B(chip), radius=8 * S, outline=RED, width=3 * S),
                           d.text((870 * S, 1820 * S), br.handle, font=fh_, fill=WHT, anchor="ms")))
    cv.draw(lambda d: (d.rectangle(B((0, 0, W, 5)), fill=STEEL), d.rectangle(B((0, GH - 5, W, GH)), fill=STEEL),
                       d.rectangle(B((0, 0, 5, GH)), fill=STEEL), d.rectangle(B((W - 5, 0, W, GH)), fill=STEEL),
                       [d.ellipse(B((x - 9, y - 9, x + 9, y + 9)), fill=RED) for (x, y) in ((26, 26), (W - 26, 26), (26, GH - 26), (W - 26, GH - 26))],
                       [d.ellipse(B((x - 3, y - 3, x + 3, y + 3)), fill=BLK) for (x, y) in ((26, 26), (W - 26, 26), (26, GH - 26), (W - 26, GH - 26))]))
    return cv.out(), {"game_y": 0}


FRAMES = {"news": frame_news, "vhs": frame_vhs, "redline": frame_redline,
          "comic": frame_comic, "graffiti": frame_graffiti}
STYLES = {"news": NewsCaptions, "vhs": VhsCaptions, "redline": RedlineCaptions,
          "comic": ComicCaptions, "graffiti": GraffitiCaptions}
BRANDS = {
    "news": Brand("The Night Desk", "Traffic, crime, and chaos, live.", "@nightdesk"),
    "vhs": Brand("Tape Deck TV", "Recorded over, kept anyway.", "@tapedecktv"),
    "redline": Brand("Redline Radio", "Full throttle, no brakes.", "@redlineradio"),
    "comic": Brand("Panel Punch", "Every frame hits different.", "@panelpunch"),
    "graffiti": Brand("Spray Lane", "Painted loud, driven louder.", "@spraylane"),
}
CAPTION = "and then the *CAR* will *DRIVE* *ITSELF?*"


def main():
    ap = argparse.ArgumentParser(description="Render the 5 team looks (set 2) on the demo frame.")
    ap.add_argument("--still", required=True, help="1080x1920 frame or 1080x1450 game frame")
    ap.add_argument("--out", default="stills", help="output folder")
    ap.add_argument("--looks", default="news,vhs,redline,comic,graffiti")
    a = ap.parse_args()
    L.FRAMES.update(FRAMES)
    L.STYLES.update(STYLES)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    words = [{"w": t.strip("*"), "punch": t.startswith("*") and t.endswith("*")} for t in CAPTION.split()]
    tiles = []
    for lk in a.looks.split(","):
        im = L.compose_still(lk, BRANDS[lk], a.still, words)
        im.save(out / f"{lk}.png")
        print(json.dumps({"look": lk, "out": str(out / f"{lk}.png"), "size": im.size}))
        tiles.append((lk, im))
    tw, th = 360, 640
    sheet = Image.new("RGB", (len(tiles) * (tw + 20) + 20, th + 70), (14, 14, 18))
    d = ImageDraw.Draw(sheet); fl = L.F("oswald", 28, 600, 1)
    for i, (lk, im) in enumerate(tiles):
        sheet.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (20 + i * (tw + 20), 20))
        d.text((20 + i * (tw + 20), th + 32), lk.upper(), font=fl, fill=(235, 220, 170))
    sheet.save(out / "looks_sheet_team_2.jpg", quality=90)
    print(json.dumps({"sheet": str(out / "looks_sheet_team_2.jpg")}))


# Registers at import time (idempotent).
def register():
    L.FRAMES.update(FRAMES)
    L.STYLES.update(STYLES)
    for k in ["news", "vhs", "redline", "comic", "graffiti"]:
        if k not in L.LOOKS:
            L.LOOKS.append(k)


register()


if __name__ == "__main__":
    main()
