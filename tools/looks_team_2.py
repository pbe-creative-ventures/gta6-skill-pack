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
import argparse, json, math, random, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACK_TOOLS = HERE  # this file sits in the pack tools/ folder
sys.path.insert(0, str(PACK_TOOLS))
import looks as L
import paint_craft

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
    # POLISH v2 (Sierra: captions stay the same size — the 120 was
    # reverted to the original 84; the polish lives in the band, not
    # in bigger type).
    # v5e (Sierra, Dec 1: "you hardly can see it" — the bursts were too
    # tight/small to read on her phone): line_h 1.25 -> 1.40. The TYPE
    # stays 84 — only the line pitch grows, so the bursts get vertical
    # room to be big and explosive instead of hugging the words.
    # v5g (Sierra: "try just making the highlight bigger instead" —
    # the red-burst/yellow-letter flip is reverted): line_h 1.40 -> 1.70
    # and vmax 0.68s -> 0.82s, so the yellow bursts get genuinely BIG.
    base_size, gap, max_w, line_h, upper_all, cy_default = 84, 26, 806, 1.70, True, 600  # gap 20 -> 26 so neighbouring POW bursts stay clear
    WHT, RED, YEL, BLK = hx("#FFFFFF"), hx("#E63329"), hx("#FFD500"), hx("#111111")

    def draw(self, cv, lay, nvis):
        s, oy = lay["size"], cv.oy
        for ln, vis in visible(lay, nvis):
            # POLISH v3 (Batman '66 rebuild, Sierra: jagged starbursts
            # behind the highlighted words): the yellow bar is gone — each
            # punch word now sits inside its own jagged POW! starburst
            # (red letters on yellow, black outline). Size stays 84; the
            # burst is a background shape, not bigger type.
            # v5c (Sierra: the highlight doesnt have the pow): longer,
            # sharper spikes, a thicker outline, and a black echo behind
            # each burst so it pops like the big POW! burst.
            # v5d (Sierra: it "just looks like bumps"): outline 6 -> 7
            # so the star points read at chat size.
            # v5e (Sierra: "you hardly can see it"): the bursts get BIG —
            # vmax 0.57s -> 0.68s (the wider line pitch makes room).
            # v5g (Sierra: "try just making the highlight bigger instead"):
            # the red-burst/yellow-letter flip is REVERTED — back to the
            # yellow burst + red letters she liked, just BIGGER: line pitch
            # 1.70, vmax 0.82s, longer spikes. The burst is now ~138 px
            # tall (was 96 in v13), so the yellow shows thick around the
            # words instead of a thin halo.
            for w in vis:
                if not w["hi"]:
                    continue
                cx = w["x"] + w["w"] / 2
                cy = ln["base"] - s * 0.35
                pts = _word_burst(cx, cy, w["w"] / 2 + 6, s * 0.48, s * 0.82, seed=3 + w["i"])
                echo = [(x + 5, y + 6) for x, y in pts]
                cv.draw(lambda d, pts=pts, echo=echo: (d.polygon(P(echo, oy), fill=self.BLK),
                                                        d.polygon(P(pts, oy), fill=self.YEL, outline=self.BLK, width=8 * S)))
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
            # POLISH v2: dark spray-blob plate behind each line — the bare
            # marker text washed out over the bright road/sky (white on
            # bright, pink thin). Plate is the wall colour, near-solid,
            # with a pink spray edge; the lime punch underlines stay.
            x1 = vis[-1]["x"] + vis[-1]["w"]
            plate = (ln["x0"] - 18, cy_ - s * 1.02, x1 + 18, cy_ + s * 0.38)
            cv.draw(lambda d, plate=plate: d.rounded_rectangle(
                B(plate, oy), radius=int(s * 0.45) * S, fill=hx("#1A1A1E", 215),
                outline=self.PINK, width=3 * S))
            # POLISH v2b (Sierra: the add-ons felt lazy): the plates were
            # plain pasted-on boxes. Now they read sprayed on — rounder,
            # with pink overspray dots just above/below the plate edges.
            # Top/bottom only — dots past the left/right ends would leave
            # the safe box (the plates already run to x 58-878).
            px0, py0, px1, py1 = plate
            pw = px1 - px0
            for k in range(5):
                dx = int(pw * (k + 0.5) / 5)
                cv.draw(lambda d, dx=dx: (d.ellipse(
                    B((px0 + dx - 3, py0 - 11, px0 + dx + 3, py0 - 5), oy),
                    fill=hx("#FF2E88", 140)),
                    d.ellipse(
                    B((px0 + dx - 3, py1 + 5, px0 + dx + 3, py1 + 11), oy),
                    fill=hx("#FF2E88", 140))))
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
    # POLISH v2f (Sierra: captions stay the same size — the 70 was
    # reverted to the original 62, and the bar pad/height/radius that
    # were slimmed for the bigger type go back too).
    base_size, gap, max_w, line_h, upper_all, cy_default = 62, 18, 800, 1.50, True, 600
    NAVY, RED, WHT = hx("#0B1E3A"), hx("#D7263D"), hx("#FFFFFF")

    def draw(self, cv, lay, nvis):
        s, oy = lay["size"], cv.oy
        for ln, vis in visible(lay, nvis):
            if not vis:
                continue
            cy_ = ln["base"]
            x1 = vis[-1]["x"] + vis[-1]["w"]
            # POLISH v2f: bar pad/height/radius back to the original —
            # they were slimmed for the bigger type. The red kicker tick
            # stays (an add-on, not size-coupled).
            bar = (ln["x0"] - 30, cy_ - s * 0.98, x1 + 30, cy_ + s * 0.42)
            cv.draw(lambda d, bar=bar: d.rounded_rectangle(B(bar, oy), radius=8 * S, fill=hx("#0B1E3A", 235)))
            # red kicker tick on the bar's left edge, so the caption reads
            # as a news lower-third even before the words register.
            cv.draw(lambda d, bar=bar: d.rectangle(B((bar[0], bar[1], bar[0] + 14, bar[3]), oy), fill=self.RED))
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
    # POLISH v2f (Sierra: captions stay the same size — the 86 was
    # reverted to the original 78; the gauge/tuner/EQ are band details
    # and stay).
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


def _word_burst(cx, cy, hw, hh, vmax, n=8, seed=3):
    # Clean 8-point POW burst, second pass: more yellow around the
    # letters (hw+18 / hh+26) so it still reads as a burst at phone
    # size, with long sharp spikes and deep even valleys. Side reach
    # stays capped so neighbouring punch words do not collide.
    rnd = random.Random(seed)
    rx = hw + 18
    ry = min(vmax, hh + 26)
    pts = []
    n = 8
    for k in range(2 * n):
        is_spike = (k % 2 == 0)
        a = math.radians(-90 + k * 360 / (2 * n) + (rnd.uniform(-1.6, 1.6) if is_spike else 0))
        rf = (1.00 + rnd.uniform(-0.03, 0.04)) if is_spike else (0.46 + rnd.uniform(-0.015, 0.015))
        pts.append((cx + rx * rf * math.cos(a), cy + ry * rf * math.sin(a)))
    return pts



def _tilt_burst(cx, cy, rxo, ryo, rxi, ryi, n=12, deg=0, seed=7):
    # Jagged elliptical starburst with seeded irregular spikes, rotated
    # by deg. Same seed -> same shape, so the black echo burst behind
    # the main one matches exactly.
    rnd = random.Random(seed)
    pts = []
    th = math.radians(deg)
    for k in range(2 * n):
        a = math.radians(-90 + k * 360 / (2 * n))
        j = 1 + rnd.uniform(-0.12, 0.12)
        rx, ry = (rxo, ryo) if k % 2 == 0 else (rxi, ryi)
        x, y = rx * j * math.cos(a), ry * j * math.sin(a)
        pts.append((cx + x * math.cos(th) - y * math.sin(th),
                    cy + x * math.sin(th) + y * math.cos(th)))
    return pts


def _bat(cx, cy, w, h):
    # Simple black bat silhouette (the Batman '66 bat-oval nod),
    # centred at (cx, cy), w wide, h tall. Symmetric: wings swept up,
    # scalloped lower edge, small body.
    pts = [(-0.50, -0.10), (-0.32, -0.50), (-0.18, -0.20), (-0.08, -0.45),
           (0.00, -0.25), (0.08, -0.45), (0.18, -0.20), (0.32, -0.50),
           (0.50, -0.10), (0.30, 0.30), (0.15, 0.15), (0.05, 0.50),
           (-0.05, 0.50), (-0.15, 0.15), (-0.30, 0.30)]
    return [(cx + px * w, cy + py * h) for px, py in pts]


def _bolt(cx, cy, w, h, flip=False):
    # Lightning bolt, pointing down, centred at (cx, cy), w wide,
    # h tall. flip mirrors it, so two bolts can lean opposite ways.
    pts = [(0.35, 0.00), (0.75, 0.00), (0.50, 0.42), (0.80, 0.42),
           (0.15, 1.00), (0.38, 0.55), (0.10, 0.55)]
    if flip:
        pts = [(1.0 - px, py) for px, py in pts]
    return [(cx + (px - 0.5) * w, cy + (py - 0.5) * h) for px, py in pts]


def _shout(cx, cy, rx, ry, seed=11):
    # Irregular hand-drawn shout burst (NOT the regular POW! star):
    # uneven spikes of different lengths at slightly irregular angles,
    # wider than tall, with deep valleys. Seeded -> identical every
    # render. Sierra (Dec 1): the reference burst is jagged but NOT
    # the same shape as the POW! burst, so this is its own outline.
    rnd = random.Random(seed)
    spikes = [(-90, 1.30), (-68, 0.85), (-48, 1.15), (-30, 0.80),
              (-8, 1.25), (12, 0.88), (32, 1.18), (52, 0.78),
              (72, 1.28), (92, 0.85), (112, 1.12), (132, 0.80),
              (152, 1.22), (172, 0.88), (192, 1.15), (212, 0.82),
              (232, 1.25), (252, 0.85)]
    angs = sorted(((a % 360) + rnd.uniform(-4, 4), rf * rnd.uniform(0.95, 1.05)) for a, rf in spikes)
    pts = []
    n = len(angs)
    for i in range(n):
        a1, rf1 = angs[i]
        a2, rf2 = angs[(i + 1) % n]
        t = math.radians(a1)
        pts.append((cx + rx * rf1 * math.cos(t), cy + ry * rf1 * math.sin(t)))
        am = a1 + ((a2 - a1) % 360) / 2
        vm = math.radians(am)
        vf = 0.68 * (rf1 + rf2) / 2
        pts.append((cx + rx * vf * math.cos(vm), cy + ry * vf * math.sin(vm)))
    return pts


def _in_poly(x, y, pts):
    # Ray-casting point-in-polygon test (for the halftone dots, so
    # they only land inside the burst, never on the paper).
    inside = False
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xin = (x2 - x1) * (y - y1) / (y2 - y1) + x1
            if x < xin:
                inside = not inside
    return inside


def frame_comic(br: Brand):
    # REBUILD v5 — Batman '66 (Dec 1 request: rebuild the whole thing
    # in the style, after old Batman-styled comics research). From
    # scratch as a Silver Age comic
    # page: warm paper base with a subtle Ben-Day dot field, thick black
    # outer frame, paper gutters, a yellow caption-box masthead with the
    # name, and ONE giant red POW! burst (yellow letters, tilted,
    # breaking the panel border). Flat colour only — no gradients, no
    # glow, no clouds. The look's own words stay: name, tagline,
    # handle, PP badge.
    cv = Cv(); GH = WIN_H
    PAPER = hx("#F3E9CF")
    YEL, RED, BLUE, BLK, WHT = hx("#F6D02A"), hx("#D9262C"), hx("#1B4F9C"), hx("#111111"), hx("#FFFFFF")
    # paper base + thick black outer frame (the frame is the divider
    # between the game and the band).
    cv.draw(lambda d: (d.rectangle(B((0, GH, W, H)), fill=BLK),
                       d.rectangle(B((12, GH + 12, W - 12, H - 12)), fill=PAPER)))

    def dots(d):   # Ben-Day field: even fixed-size dots, subtle.
        for yy in range(GH + 28, H - 12, 24):
            for xx in range(24 if ((yy - GH) // 24) % 2 == 0 else 36, W - 12, 24):
                d.ellipse(B((xx - 4, yy - 4, xx + 4, yy + 4)), fill=hx("#111111", 22))
    cv.draw(dots)

    # masthead: yellow caption box with the name, like a narration box.
    # v5b: the box is taller (56 px) and the type smaller (50) — at 64
    # the caps were clipped by the box's top edge.
    cv.draw(lambda d: d.rectangle(B((24, 1470, 1056, 1526)), fill=YEL, outline=BLK, width=4 * S))
    fname, _ = fit2("bangers", 50, 980, br.name.upper(), None, 36)
    cv.draw(lambda d: d.text((540 * S, 1498 * S), br.name.upper(), font=fname, fill=BLK, anchor="mm"))
    # v5c (Sierra: more detail around): black stars flanking the name.
    cv.draw(lambda d: (d.polygon(P(_burst(90, 1498, 12, 5, 5)), fill=BLK),
                       d.polygon(P(_burst(990, 1498, 12, 5, 5)), fill=BLK)))

    # three panels, 6 px black frames, paper gutters.
    cv.draw(lambda d: (d.rectangle(B((14, 1538, 276, 1906)), outline=BLK, width=6 * S),
                       d.rectangle(B((290, 1538, 790, 1906)), outline=BLK, width=6 * S),
                       d.rectangle(B((804, 1538, 1066, 1906)), outline=BLK, width=6 * S)))

    # left panel: the PP badge as a YELLOW SHOUT BURST, like Sierra's
    # reference (v6, Dec 1) — an irregular hand-drawn explosion, NOT
    # the regular POW! star: uneven sweeping spikes, wider than tall,
    # a soft offset shadow, halftone dots on the yellow, white cloud
    # puffs at the corners, a red bolt and a red star. The bat and the
    # PP stay black inside it. The oval + inner ring are gone.
    _pp = _shout(145, 1727, 90, 78, seed=11)
    _pps = [(x + 7, y + 9) for x, y in _pp]   # soft offset shadow
    def ppdots(d):   # halftone dots, only inside the burst
        for yy in range(1630, 1830, 18):
            for xx in range(30, 262, 18):
                if _in_poly(xx, yy, _pp):
                    d.ellipse(B((xx - 4, yy - 4, xx + 4, yy + 4)), fill=hx("#E8A020", 55))
    def clouds(d):   # white cloud puffs; the inset re-fill hides the
        # inner outline seams, so only the outer edge shows.
        for (ccx, ccy) in [(42, 1572), (248, 1572)]:
            circles = [(ccx - 12, ccy + 3, 12), (ccx, ccy - 4, 16), (ccx + 12, ccy + 3, 12)]
            for (x, y, r) in circles:
                d.ellipse(B((x - r, y - r, x + r, y + r)), fill=WHT, outline=BLK, width=3 * S)
            for (x, y, r) in circles:
                d.ellipse(B((x - r + 3, y - r + 3, x + r - 3, y + r - 3)), fill=WHT)
    cv.draw(lambda d: d.polygon(P(_pps), fill=hx("#D8D8D8")))
    cv.draw(lambda d: d.polygon(P(_pp), fill=YEL, outline=BLK, width=6 * S))
    cv.draw(ppdots)
    cv.draw(lambda d: (d.text((145 * S, 1746 * S), "PP", font=F2("bangers", 64), fill=BLK, anchor="ms"),
                       d.polygon(P(_burst(145, 1590, 10, 4, 5)), fill=BLK),
                       d.line(P([(85, 1865), (205, 1865)]), fill=BLK, width=3 * S),
                       d.polygon(P(_bolt(48, 1886, 22, 32)), fill=RED, outline=BLK, width=2 * S),
                       d.polygon(P(_burst(242, 1886, 8, 3, 5)), fill=RED, outline=BLK, width=2 * S)))
    cv.draw(clouds)

    # centre panel: the tagline in a BLUE speech balloon, styled like
    # Sierra's reference (v6, Dec 1) — light blue fill, halftone dots
    # fading across it (denser on the right), yellow lightning bolts
    # and little stars around it, tail at the bottom. THE BUBBLE FITS
    # THE WORDS, not the other way round: the balloon is measured from
    # the tagline (longer line + padding wide, two lines + padding
    # tall), centred in the panel, clamped to 470 so it never leaves
    # the panel. The words stay Bangers 40 blue. The white balloon,
    # its inner outline and the red star are gone. The tail is drawn
    # first so the balloon's fill covers the parts of its outline
    # that sit inside the balloon.
    _tw = L.tagline_text(br).split()
    _tl1, _tl2 = " ".join(_tw[:2]), " ".join(_tw[2:])
    _f40 = F2("bangers", 40)
    _bw = min(max(_f40.getlength(_tl1), _f40.getlength(_tl2)) / S + 110, 470)
    _base1, _base2 = 1695, 1745
    _by0, _by1 = _base1 - 63, _base2 + 45
    _bcx = 540
    _bx0, _bx1 = _bcx - _bw / 2, _bcx + _bw / 2
    SKY = hx("#AED9E8")
    def balloondots(d):   # halftone dots inside the balloon, denser right
        for yy in range(int(_by0) + 12, int(_by1) - 8, 16):
            for xx in range(int(_bx0) + 12, int(_bx1) - 8, 16):
                nx = (xx - _bcx) / (_bw / 2)
                ny = (yy - (_by0 + _by1) / 2) / ((_by1 - _by0) / 2)
                if nx * nx + ny * ny > 0.82:
                    continue
                a = int(18 + 52 * (xx - _bx0) / _bw)
                d.ellipse(B((xx - 3, yy - 3, xx + 3, yy + 3)), fill=hx("#111111", a))
    cv.draw(lambda d: (d.polygon(P([(_bcx - 108, _by1 - 19), (_bcx - 72, _by1 - 11), (_bcx - 135, _by1 + 50)]), fill=SKY),
                       d.line(P([(_bcx - 108, _by1 - 19), (_bcx - 135, _by1 + 50)]), fill=BLK, width=5 * S),
                       d.line(P([(_bcx - 72, _by1 - 11), (_bcx - 135, _by1 + 50)]), fill=BLK, width=5 * S)))
    cv.draw(lambda d: d.ellipse(B((_bx0, _by0, _bx1, _by1)), fill=SKY, outline=BLK, width=5 * S))
    cv.draw(balloondots)
    cv.draw(lambda d: (d.polygon(P(_bolt(762, 1602, 34, 48)), fill=YEL, outline=BLK, width=3 * S),
                       d.polygon(P(_bolt(328, 1832, 34, 48, flip=True)), fill=YEL, outline=BLK, width=3 * S),
                       d.polygon(P(_burst(322, 1598, 9, 4, 5)), fill=YEL, outline=BLK, width=2 * S),
                       d.polygon(P(_burst(762, 1852, 9, 4, 5)), fill=YEL, outline=BLK, width=2 * S),
                       d.text((540 * S, _base1 * S), _tl1, font=_f40, fill=BLUE, anchor="ms"),
                       d.text((540 * S, _base2 * S), _tl2, font=_f40, fill=BLUE, anchor="ms")))

    # right panel: the ONE giant burst — red, yellow POW!, tilted -12
    # deg, breaking the panel's top and left borders, black echo behind
    # it (a hard offset shadow, never a blur). Then the handle chip.
    _bx, _by = 945, 1685   # v5e (Sierra: move the big POW! an inch
    # to the right): 915 -> 945. 30 px, not a literal inch — a full inch
    # would push the burst off the panel and the canvas. At 945 it sits
    # centred in its panel, still breaks the left border, and its right
    # tip just kisses the right frame.
    _echo = _tilt_burst(_bx + 8, _by + 10, 120, 135, 65, 73, 12, -12, 7)
    _pts = _tilt_burst(_bx, _by, 120, 135, 65, 73, 12, -12, 7)
    # v5c: a black star in the panel's bare top-right corner.
    cv.draw(lambda d: d.polygon(P(_burst(1030, 1575, 10, 4, 5)), fill=BLK))
    cv.draw(lambda d: (d.polygon(P(_echo), fill=BLK),
                       d.polygon(P(_pts), fill=RED, outline=BLK, width=6 * S),
                       d.text((_bx * S, (_by + 12) * S), "POW!", font=F2("bangers", 54), fill=YEL, anchor="ms")))
    if br.handle:
        fh_, _ = fit2("bangers", 28, 300, br.handle, None, 16)
        chip = (840, 1855, 1055, 1895)
        cv.draw(lambda d: (d.rounded_rectangle(B(chip), radius=25 * S, fill=WHT, outline=BLK, width=4 * S),
                           d.text((947 * S, 1875 * S), br.handle, font=fh_, fill=BLK, anchor="ms")))

    cv.draw(lambda d: (d.rectangle(B((0, 0, W, 10)), fill=BLK), d.rectangle(B((0, GH - 10, W, GH)), fill=BLK),
                       d.rectangle(B((0, 0, 10, GH)), fill=BLK), d.rectangle(B((W - 10, 0, W, GH)), fill=BLK),
                       d.rectangle(B((12, 12, W - 12, GH - 12)), outline=WHT, width=2 * S),
                       d.polygon(P(_burst(1010, 80, 56, 38, 8)), fill=RED, outline=WHT, width=4 * S),
                       d.text((1010 * S, 92 * S), "!", font=F2("bangers", 68), fill=WHT, anchor="ms")))
    return cv.out(), {"game_y": 0}



# ================================================================ NEWS (broadcast / lower-third)
def frame_news(br: Brand):
    cv = Cv(); GH = WIN_H
    NAVY, DNAVY, RED, AMB, WHT = hx("#0B1E3A"), hx("#071224"), hx("#D7263D"), hx("#FFB627"), hx("#FFFFFF")
    cv.draw(lambda d: (d.rectangle(B((0, GH, W, H)), fill=NAVY),
                       d.rectangle(B((0, GH, W, GH + 8)), fill=RED),
                       d.rectangle(B((0, 1860, W, H)), fill=DNAVY)))

    def band_dots(d):   # POLISH v2: faint dot-grid texture so the big navy
        # band stops reading as flat empty space (drawn first, text over it).
        for yy in range(GH + 24, 1856, 26):
            for xx in range(20 if ((yy - GH) // 26) % 2 == 0 else 33, W, 26):
                d.ellipse(B((xx - 3, yy - 3, xx + 3, yy + 3)), fill=hx("#FFFFFF", 16))
    cv.draw(band_dots)
    tick = "GTA 6   \u2022   TEST DRIVES   \u2022   TRAFFIC   \u2022   CRIME   \u2022   CHAOS   \u2022   "
    ft = L.F("latol", 22)
    cv.draw(lambda d: d.text((40 * S, 1898 * S), tick, font=ft, fill=AMB, anchor="ls"))
    cv.draw(lambda d: (d.rounded_rectangle(B((60, 1520, 210, 1572)), radius=10 * S, fill=RED),
                       d.ellipse(B((82, 1536, 102, 1556)), fill=WHT),
                       d.text((118 * S, 1558 * S), "LIVE", font=F2("archivo", 30), fill=WHT, anchor="ls")))
    fname, _ = fit2("archivo", 62, 560, br.name.upper(), None, 34)
    nw = fname.getlength(br.name.upper()) / S   # POLISH v2: red rule sized to the name
    cv.draw(lambda d: (d.text((60 * S, 1680 * S), br.name.upper(), font=fname, fill=WHT, anchor="ls"),
                       d.rectangle(B((60, 1696, 60 + nw, 1706)), fill=RED),
                       d.text((62 * S, 1745 * S), L.tagline_text(br), font=L.F("latol", 28), fill=AMB, anchor="ls")))
    # POLISH v2: ON AIR studio box fills the band's dead right-hand zone
    # (was bare navy from x ~700 to the edge, y 1520-1680).
    cv.draw(lambda d: (d.rounded_rectangle(B((760, 1520, 1020, 1670)), radius=14 * S, outline=RED, width=3 * S, fill=DNAVY),
                       d.ellipse(B((788, 1544, 812, 1568)), fill=RED),
                       d.text((826 * S, 1566 * S), "ON AIR", font=F2("archivo", 28), fill=WHT, anchor="ls"),
                       d.text((788 * S, 1612 * S), "STUDIO B", font=L.F("latol", 24), fill=WHT, anchor="ls"),
                       d.text((788 * S, 1652 * S), "20:41", font=F2("archivo", 30), fill=AMB, anchor="ls")))
    # POLISH v2: BREAKING lower-third strip fills the dead band between the
    # tagline and the ticker (was ~115 px of empty navy across the width).
    cv.draw(lambda d: (d.rectangle(B((40, 1762, 300, 1832)), fill=RED),
                       d.text((170 * S, 1812 * S), "BREAKING", font=F2("archivo", 34), fill=WHT, anchor="ms"),
                       d.rectangle(B((300, 1762, 1040, 1832)), fill=DNAVY),
                       d.rectangle(B((300, 1762, 1040, 1770)), fill=RED),
                       d.text((320 * S, 1812 * S), "TRAFFIC  \u2022  CRIME  \u2022  CHAOS — LIVE", font=L.F("latol", 30), fill=AMB, anchor="ls")))
    if br.handle:
        fh_ = L.F("latol", 26)
        cv.draw(lambda d: d.text((1020 * S, 1680 * S), br.handle, font=fh_, fill=WHT, anchor="rs"))
    cv.draw(lambda d: (d.rectangle(B((0, 0, W, 4)), fill=WHT), d.rectangle(B((0, GH - 4, W, GH)), fill=WHT),
                       d.rectangle(B((0, 0, 4, GH)), fill=WHT), d.rectangle(B((W - 4, 0, W, GH)), fill=WHT),
                       d.rounded_rectangle(B((856, 22, 1056, 86)), radius=10 * S, fill=RED),
                       d.ellipse(B((880, 40, 904, 64)), fill=WHT),
                       d.text((918 * S, 68 * S), "LIVE", font=F2("archivo", 32), fill=WHT, anchor="ls")))
    return cv.out(), {"game_y": 0}


# ================================================================ GRAFFITI (street art)
def frame_graffiti(br: Brand):
    cv = Cv(); GH = WIN_H
    WALL, PINK, ORANGE, LIME, WHT = hx("#1A1A1E"), hx("#FF2E88"), hx("#FF6B1A"), hx("#B8FF2E"), hx("#FFFFFF")
    # Premium: dark painted-metal wall on the band — grain, roller streaks, scuffs.
    wall = paint_craft.dark_sprayed_wall(W * S, (H - GH) * S, seed=11)
    cv.paste(wall, 0, GH * S)
    # Spray mist: denser under the drips, mixed pink/orange/lime/white, not a uniform sprinkle.
    mist = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    paint_craft.spray_mist(mist, 200 * S, (GH + 30) * S, (255, 46, 136), 160, 320 * S, seed=7, alpha=(16, 48))
    paint_craft.spray_mist(mist, 540 * S, (GH + 20) * S, (255, 107, 26), 120, 280 * S, seed=8, alpha=(14, 40))
    paint_craft.spray_mist(mist, 880 * S, (GH + 40) * S, (184, 255, 46), 110, 260 * S, seed=9, alpha=(14, 40))
    paint_craft.spray_mist(mist, (W // 2) * S, (GH + 80) * S, (255, 255, 255), 80, 500 * S, seed=10, alpha=(10, 28))
    cv.paste(mist, 0, 0)
    # Volume drips hanging from the band edge, same placements as the upgrade.
    paint = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    drips = [(90, 120, PINK), (210, 70, ORANGE), (330, 150, LIME), (470, 90, PINK), (620, 140, ORANGE),
             (760, 60, LIME), (880, 110, PINK), (1010, 80, ORANGE)]
    for i, (x, ln, col) in enumerate(drips):
        paint_craft.volume_drip(paint, x * S, GH * S, ln * S, 14 * S, col, seed=20 + i)
    # Organic splatters (central blob + satellites), clear of type and the handle chip.
    paint_craft.organic_splat(paint, 280 * S, 1878 * S, 26 * S, PINK, seed=31)
    paint_craft.organic_splat(paint, 540 * S, 1880 * S, 30 * S, ORANGE, seed=32)
    paint_craft.organic_splat(paint, 900 * S, 1886 * S, 24 * S, LIME, seed=33)
    # Wet enamel SL monogram
    paint_craft.enamel_blob(paint, 150 * S, 1685 * S, 78 * S, PINK, ORANGE, seed=4)
    cv.paste(paint, 0, 0)
    cv.draw(lambda d: d.text((60 * S, 1865 * S), "WET PAINT", font=F2("marker", 30), fill=LIME, anchor="ls"))
    # Stencil overspray around WET PAINT, not over the letters.
    mist2 = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    paint_craft.overspray_around_text_mask(mist2, (52 * S, 1838 * S, 280 * S, 1878 * S), LIME, n=56, seed=40)
    cv.paste(mist2, 0, 0)
    cx, cy = 150, 1685
    cv.draw(lambda d: d.text((cx * S, (cy + 8) * S), "SL", font=F2("marker", 54), fill=WHT, anchor="ms"))
    # Soft pink mist behind the name so it lifts off the wall.
    cv.draw(lambda d: (d.ellipse(B((270, 1610, 800, 1780)), fill=hx("#FF2E88", 16)),
                       d.ellipse(B((300, 1630, 770, 1760)), fill=hx("#FF2E88", 14)),
                       d.ellipse(B((330, 1650, 740, 1740)), fill=hx("#FF2E88", 12))))
    fname, _ = fit2("spray", 72, 560, br.name.upper(), None, 36)
    cv.draw(lambda d: (d.text((290 * S, 1690 * S), br.name.upper(), font=fname, fill=PINK, anchor="ls"),
                       d.text((292 * S, 1752 * S), L.tagline_text(br), font=F2("marker", 30), fill=WHT, anchor="ls")))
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
            d.line(P([(0, y), (W, y)]), fill=hx("#FFFFFF", 22), width=1 * S)  # 10 -> 22: scanlines were invisible
    cv.draw(scan)
    def scan_game(d):   # faint scanlines over the game window too — the bare window needed VHS texture
        for y in range(4, GH, 4):
            d.line(P([(0, y), (W, y)]), fill=hx("#FFFFFF", 7), width=1 * S)
    cv.draw(scan_game)
    cv.draw(lambda d: d.rectangle(B((0, GH, W, GH + 3)), fill=WHT))
    # tracking glitch lines across the game window (the bare window's other missing texture)
    cv.draw(lambda d: (d.rectangle(B((0, 320, W, 324)), fill=hx("#FFFFFF", 18)),
                       d.rectangle(B((0, 900, W, 902)), fill=hx("#FFFFFF", 12))))
    # v2: one VISIBLE tracking-glitch band across the game window — a white noise strip
    # with magenta/cyan chromatic lines, just under the caption so it reads as VHS
    # in 2 seconds without fighting the words
    def glitch(d):
        d.rectangle(B((0, 720, W, 760)), fill=hx("#FFFFFF", 26))
        for y in (724, 730, 738, 744, 752, 756):
            d.line(P([(0, y), (W, y)]), fill=hx("#FFFFFF", 70), width=2 * S)
        d.line(P([(0, 734), (W, 734)]), fill=hx("#FF2E88", 60), width=2 * S)
        d.line(P([(0, 748), (W, 748)]), fill=hx("#19C2E6", 60), width=2 * S)
        d.line(P([(0, 726), (W, 726)]), fill=hx("#000000", 50), width=2 * S)
    cv.draw(glitch)
    cv.draw(lambda d: (d.text((60 * S, 1640 * S), br.name.upper(), font=F2("vt323", 92), fill=WHT, anchor="ls"),
                       d.text((62 * S, 1720 * S), "SP 0:00:00", font=F2("vt323", 44), fill=AMB, anchor="ls"),
                       d.ellipse(B((60, 1783, 84, 1807)), fill=RED),
                       d.text((100 * S, 1810 * S), "REC", font=F2("vt323", 44), fill=RED, anchor="ls"),
                       d.text((62 * S, 1880 * S), L.tagline_text(br), font=F2("vt323", 36), fill=GREY, anchor="ls")))
    # VHS cassette for the empty bottom-right of the band (was bare black)
    # v2: MUCH bigger — it has to be spotted without hunting
    def cassette(d):
        d.rounded_rectangle(B((625, 1660, 1055, 1912)), radius=28, fill=hx("#2E2A26"), outline=GREY, width=4 * S)
        d.rectangle(B((645, 1680, 1035, 1752)), fill=WHT)
        d.text((662 * S, 1746 * S), "TAPE DECK TV", font=F2("vt323", 48), fill=BLK, anchor="ls")
        d.polygon(P([(985, 1700), (985, 1732), (1008, 1716)]), fill=RED)   # little play triangle
        for cx in (725, 945):   # two big reel windows
            d.ellipse(B((cx - 44, 1840 - 44, cx + 44, 1840 + 44)), fill=hx("#0A0908"), outline=GREY, width=3 * S)
            for ang in (0, 120, 240):
                x2 = cx + 34 * math.cos(math.radians(ang)); y2 = 1840 + 34 * math.sin(math.radians(ang))
                d.line(P([(cx, 1840), (x2, y2)]), fill=WHT, width=4 * S)
            d.ellipse(B((cx - 8, 1840 - 8, cx + 8, 1840 + 8)), fill=WHT)
        for (sx, sy) in ((648, 1684), (1032, 1684), (648, 1888), (1032, 1888)):   # corner screws
            d.ellipse(B((sx - 6, sy - 6, sx + 6, sy + 6)), fill=GREY)
    cv.draw(cassette)
    if br.handle:
        cv.draw(lambda d: d.text((1020 * S, 1640 * S), br.handle, font=F2("vt323", 40), fill=WHT, anchor="rs"))
    cv.draw(lambda d: (d.ellipse(B((820, 48, 840, 68)), fill=RED),
                       d.text((856 * S, 72 * S), "REC", font=F2("vt323", 40), fill=RED, anchor="ls"),
                       d.text((1050 * S, 72 * S), "PM 07:42", font=F2("vt323", 40), fill=WHT, anchor="rs"),
                       d.rectangle(B((0, 0, W, 4)), fill=WHT), d.rectangle(B((0, GH - 4, W, GH)), fill=WHT),
                       d.rectangle(B((0, 0, 4, GH)), fill=WHT), d.rectangle(B((W - 4, 0, W, GH)), fill=WHT)))
    return cv.out(), {"game_y": 0}


# ================================================================ REDLINE (dashboard / gauges)
def frame_redline(br: Brand):
    cv = Cv(); GH = WIN_H
    BLK, RED, AMB, STEEL, WHT = hx("#101014"), hx("#FF2E2E"), hx("#FFB627"), hx("#C8CCD4"), hx("#FFFFFF")
    cv.draw(lambda d: (d.rectangle(B((0, GH, W, H)), fill=BLK),
                       d.rectangle(B((0, GH, W, GH + 6)), fill=RED)))
    # POLISH v2c (Sierra: it needs texturing): brushed-metal texture —
    # fine horizontal steel lines across the black band, so it stops
    # reading as flat black.
    cv.draw(lambda d: [d.line(P([(0, y), (W, y)]), fill=hx("#C8CCD4", 12), width=1 * S) for y in range(GH + 12, H, 6)])
    cx, cy, r = 180, 1700, 130   # POLISH v2: gauge 105 -> 130 (was the tiniest
    # element in the band; cx nudged left so the bigger dome still clears the name)
    # POLISH v2c: soft red glow behind the gauge so it sits in light.
    cv.glow(lambda d: d.ellipse(B((cx - 190, cy - 190, cx + 190, cy + 190)), fill=255), RED, 30, 0.35)
    # POLISH v2b (Sierra: sizes right, the add-ons need more focus): the
    # gauge arc, ticks, needle and hub are all thicker, and the red zone
    # now covers the last THREE ticks, not two.
    cv.draw(lambda d: d.arc(B((cx - r, cy - r, cx + r, cy + r)), 180, 360, fill=WHT, width=10 * S))
    # POLISH v2: red zone on the gauge's high end (last three ticks), like a real rev counter.
    cv.draw(lambda d: d.arc(B((cx - r, cy - r, cx + r, cy + r)), 315, 360, fill=RED, width=10 * S))
    for k in range(9):
        a = math.radians(180 + k * 22.5)
        x0, y0 = cx + (r - 14) * math.cos(a), cy + (r - 14) * math.sin(a)
        x1, y1 = cx + r * math.cos(a), cy + r * math.sin(a)
        cv.draw(lambda d, x0=x0, y0=y0, x1=x1, y1=y1: d.line(P([(x0, y0), (x1, y1)]), fill=WHT, width=4 * S))
    na = math.radians(180 + 67.5)
    nx, ny = cx + 115 * math.cos(na), cy + 115 * math.sin(na)
    cv.draw(lambda d: (d.line(P([(cx, cy), (nx, ny)]), fill=RED, width=8 * S),
                       d.ellipse(B((cx - 18, cy - 18, cx + 18, cy + 18)), fill=RED),
                       d.text((cx * S, 1795 * S), "120", font=F2("chakra", 48), fill=WHT, anchor="ms"),
                       d.text((cx * S, 1835 * S), "MPH", font=F2("chakra_sb", 24), fill=STEEL, anchor="ms")))
    # POLISH v2: FM tuner strip fills the dead top-right of the band
    # (was bare black from x ~700 to the edge, y 1470-1620).
    # POLISH v2b: tuner is bigger and bolder, and a 4-bar EQ sits under
    # it (x 880-1040, clear of the name which ends ~785) so the corner
    # reads as a finished radio unit, not one thin line.
    cv.draw(lambda d: (d.text((700 * S, 1545 * S), "88.5 FM", font=F2("chakra_sb", 32), fill=AMB, anchor="ls"),
                       d.line(P([(700, 1580), (1040, 1580)]), fill=STEEL, width=4 * S),
                       [d.line(P([(x, 1580), (x, 1600)]), fill=STEEL, width=3 * S) for x in range(700, 1041, 34)],
                       d.line(P([(905, 1566), (905, 1600)]), fill=RED, width=7 * S),
                       d.rectangle(B((895, 1552, 915, 1566)), fill=RED)))
    for bx, bh, bc in ((880, 40, RED), (930, 65, AMB), (980, 50, RED), (1030, 70, AMB)):
        cv.draw(lambda d, bx=bx, bh=bh, bc=bc: d.rectangle(B((bx, 1690 - bh, bx + 30, 1690)), fill=bc))
    fname, _ = fit2("chakra", 62, 560, br.name.upper(), None, 34)
    cv.draw(lambda d: (d.text((330 * S, 1680 * S), br.name.upper(), font=fname, fill=WHT, anchor="ls"),
                       d.text((332 * S, 1745 * S), L.tagline_text(br), font=F2("chakra_sb", 26), fill=AMB, anchor="ls")))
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
    # Panel Punch (comic) and Spray Lane (graffiti) were retired in v2.10.1.
    # Their frame/caption code stays in this file for backup, but is not registered.
    active = ["news", "vhs", "redline"]
    L.FRAMES.update({k: FRAMES[k] for k in active})
    L.STYLES.update({k: STYLES[k] for k in active})
    for k in active:
        if k not in L.LOOKS:
            L.LOOKS.append(k)


register()


if __name__ == "__main__":
    main()
