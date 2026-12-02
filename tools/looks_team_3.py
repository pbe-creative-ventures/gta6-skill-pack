#!/usr/bin/env python3
"""Five new looks for the PBE GTA 6 Skill Pack (team looks, set 3).

Five made-up channels, each completely different from the pack's six built-in looks
(house, neon, pixel, luxe, hazard, pastel) and from each other — and from the other
ten team looks.
All five are shown on the same Auto Drive demo frame with the pack's default caption
("and then the CAR will DRIVE ITSELF?") so the looks compare directly.

  noir      The Case File    @casefile       Special Elite typewriter on torn case-file paper
  diner     The Getaway Grill @getawaygrill  Lilita One on a mustard order ticket, checkerboard band
  deepsea   Low Tide         @lowtideplays   Quicksand Bold, wavy bubble captions, porthole badge
  terminal  sudo drive       @sudodrive      IBM Plex Mono terminal window, prompt + status bar
  graffiti  Spray & Pray     @sprayandpray   Permanent Marker, paint splatter, brick band

Each look is a frame_<look>(brand) overlay function + a CaptionStyle subclass, in the
exact shape of tools/looks.py (v2.5). Each look also has a badge_<look>(size) function
that draws its badge on a transparent canvas — the frame function pastes it into the
band, and the standalone badge PNG is exported from the same function.

To adopt into the pack: move the five frame/style classes into tools/looks.py, add the
fonts to fonts/ (with their OFL texts), and register the names in FONT_FILES + LOOKS.
New fonts (all SIL OFL, https://fonts.google.com/specimen/<Name>):
  special  SpecialElite-Regular.ttf   marker   PermanentMarker-Regular.ttf
  lilita   LilitaOne-Regular.ttf      plex     IBMPlexMono-Regular.ttf
  quick    Quicksand[wght].ttf       plexb    IBMPlexMono-Bold.ttf
"""
from __future__ import annotations
import math, random, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import looks
import paint_craft
from looks import (W, H, WIN_H, S, SAFE_X0, SAFE_X1, SAFE_Y0, SAFE_Y1, SAFE_CX,
                   Cv, F, hx, fit_font, Brand, CaptionStyle, visible, vgrad, FONTS, B, P)

# Defensive: register the new fonts even if the build copy's FONT_FILES lacks them.
looks.FONT_FILES.update({
    "special": "SpecialElite-Regular.ttf", "lilita": "LilitaOne-Regular.ttf",
    "quick": "Quicksand[wght].ttf", "plex": "IBMPlexMono-Regular.ttf",
    "plexb": "IBMPlexMono-Bold.ttf", "marker": "PermanentMarker-Regular.ttf"})

LOOKS = ["noir", "diner", "deepsea", "terminal", "graffiti"]


def star_pts(cx, cy, r_out, r_in, rot=-90):
    """5-point star polygon (frame coords or tile coords — caller scales)."""
    pts = []
    for k in range(10):
        r = r_out if k % 2 == 0 else r_in
        a = math.radians(rot + k * 36)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


# ---------------------------------------------------------------- badges (transparent, any size)
def badge_noir(size):
    """Magnifying glass: amber lens ring, dark glass, amber handle."""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    AMBER, INK = hx("#E8A33D"), hx("#14100C")
    cx, cy, r = 0.42 * size, 0.42 * size, 0.30 * size
    hx0, hy0 = cx + r * 0.72, cy + r * 0.72
    hx1, hy1 = 0.88 * size, 0.88 * size
    d.line([hx0, hy0, hx1, hy1], fill=AMBER, width=max(2, int(0.075 * size)))
    d.ellipse([hx1 - 0.04 * size, hy1 - 0.04 * size, hx1 + 0.04 * size, hy1 + 0.04 * size], fill=AMBER)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=INK, outline=AMBER, width=max(2, int(0.045 * size)))
    d.ellipse([cx - r * 0.82, cy - r * 0.82, cx + r * 0.82, cy + r * 0.82],
              outline=hx("#E8A33D", 120), width=max(1, int(0.02 * size)))
    d.arc([cx - r * 0.55, cy - r * 0.55, cx + r * 0.15, cy + r * 0.15], 200, 320,
          fill=hx("#FFFFFF", 140), width=max(1, int(0.03 * size)))
    return im


def badge_diner(size):
    """Tyson v6: a red kettle grill in a cream circle with a red ring.
    Rounded-rect lid (flatter top, squarer corners), pink highlight blob
    upper-left and a white knob center-right, thin inner red ring, far-right
    burner knob red, longer thin side handles, taller legs and bigger wheels
    under a wider base shelf. Drawn to match diner-polished-v6.png.
    """
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    RED, CREAM, CHAR, SILVER, WHT = hx("#D7263D"), hx("#FFF3E0"), hx("#1A1712"), hx("#D4D4D4"), hx("#FFFFFF")
    PINK = hx("#F4B6B0")
    LIDLIT = hx("#F6E4D4")
    cx, cy, r = 0.5 * size, 0.5 * size, 0.47 * size
    ring = max(3, int(0.092 * size))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=CREAM, outline=RED, width=ring)
    # thin RED inner ring, just inside the cream disc near its edge (v6)
    cream_gap = max(2, int(0.016 * size))
    inner_w = max(2, int(0.014 * size))
    inset = r - ring - cream_gap
    d.ellipse([cx - inset, cy - inset, cx + inset, cy + inset],
              outline=RED, width=inner_w)
    ink = CHAR
    sw = max(2, int(0.020 * size))
    # lid — rounded rectangle, flatter top, squarer corners (not a capsule)
    lx0, ly0 = cx - 0.265 * size, cy - 0.248 * size
    lx1, ly1 = cx + 0.265 * size, cy - 0.018 * size
    d.rounded_rectangle([lx0, ly0, lx1, ly1], radius=0.042 * size, fill=RED, outline=ink, width=sw)
    # soft pink highlight oval, upper-LEFT of the lid (v6 shine, tight, no hard outline)
    bw, bh = 0.038 * size, 0.028 * size
    bx, by = cx - 0.150 * size, cy - 0.205 * size
    blob = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blob)
    bd.ellipse([bx - bw, by - bh, bx + bw, by + bh], fill=hx("#F3B8B2", 240))
    bd.ellipse([bx - bw * 0.40, by - bh * 0.50, bx + bw * 0.15, by + bh * 0.05], fill=hx("#FFE4DE", 220))
    blob = blob.filter(ImageFilter.GaussianBlur(radius=max(0.6, size * 0.004)))
    im.alpha_composite(blob)
    d = ImageDraw.Draw(im)
    # white thermometer knob, center-RIGHT of the lid
    kr = 0.030 * size
    kx, ky = cx + 0.080 * size, cy - 0.172 * size
    d.ellipse([kx - kr, ky - kr, kx + kr, ky + kr], fill=WHT, outline=ink, width=max(1, sw // 2))
    # thin light bar across the lower lid
    d.rounded_rectangle([cx - 0.195 * size, cy - 0.082 * size, cx + 0.195 * size, cy - 0.048 * size],
                        radius=0.01 * size, fill=LIDLIT, outline=ink, width=max(1, int(0.008 * size)))
    # control panel
    px0, py0 = cx - 0.275 * size, cy - 0.018 * size
    px1, py1 = cx + 0.275 * size, cy + 0.088 * size
    d.rounded_rectangle([px0, py0, px1, py1], radius=0.016 * size, fill=SILVER, outline=ink, width=sw)
    # side handles — thinner and longer (v6)
    sh_h0 = cy + 0.016 * size
    sh_h1 = cy + 0.050 * size
    arm = 0.088 * size
    d.rectangle([px0 - arm, sh_h0, px0, sh_h1], fill=RED, outline=ink, width=sw)
    d.rectangle([px1, sh_h0, px1 + arm, sh_h1], fill=RED, outline=ink, width=sw)
    # four black knobs, then a red igniter on the far right
    ky = (py0 + py1) / 2
    black = [(-0.175, 0.026), (-0.085, 0.026), (0.005, 0.026), (0.095, 0.026)]
    for ox, krn in black:
        d.ellipse([cx + ox * size - krn * size, ky - krn * size,
                   cx + ox * size + krn * size, ky + krn * size], fill=CHAR, outline=ink, width=max(1, sw // 2))
    rr = 0.022 * size
    rx = cx + 0.185 * size
    d.ellipse([rx - rr, ky - rr, rx + rr, ky + rr], fill=RED, outline=ink, width=max(1, sw // 2))
    # cabinet
    bx0, by0 = cx - 0.200 * size, cy + 0.088 * size
    bx1, by1 = cx + 0.200 * size, cy + 0.318 * size
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=0.016 * size, fill=RED, outline=ink, width=sw)
    # chrome rail under the panel
    d.rectangle([bx0 + 0.006 * size, by0, bx1 - 0.006 * size, by0 + 0.024 * size], fill=SILVER, outline=ink, width=max(1, sw // 2))
    d.line([(cx, by0 + 0.024 * size), (cx, by1 - 0.004 * size)], fill=ink, width=sw)
    # door handles
    hw, hh = 0.055 * size, 0.018 * size
    hy = cy + 0.145 * size
    for hx_ in (cx - 0.105 * size, cx + 0.105 * size):
        d.rounded_rectangle([hx_ - hw / 2, hy, hx_ + hw / 2, hy + hh],
                            radius=0.006 * size, fill=SILVER, outline=ink, width=max(1, sw // 2))
    # wider base shelf bar (extends past the cabinet)
    shelf_x0 = cx - 0.245 * size
    shelf_x1 = cx + 0.245 * size
    shelf_y0 = by1 - 0.010 * size
    shelf_y1 = by1 + 0.022 * size
    d.rounded_rectangle([shelf_x0, shelf_y0, shelf_x1, shelf_y1],
                        radius=0.008 * size, fill=SILVER, outline=ink, width=max(1, sw // 2))
    # taller legs + bigger wheels set lower, under the wide shelf
    for wx in (cx - 0.175 * size, cx + 0.175 * size):
        d.rectangle([wx - 0.012 * size, shelf_y1, wx + 0.012 * size, shelf_y1 + 0.042 * size],
                    fill=SILVER, outline=ink, width=max(1, sw // 2))
        wr = 0.030 * size
        d.ellipse([wx - wr, shelf_y1 + 0.034 * size, wx + wr, shelf_y1 + 0.034 * size + wr * 2], fill=CHAR)
    return im

def badge_deepsea(size):
    """Porthole: cyan ring, dark water, a wave + 3 bubbles inside."""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    CYAN, DEEP = hx("#2DE1C2"), hx("#0B3D4A")
    cx, cy, r = 0.5 * size, 0.5 * size, 0.44 * size
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=DEEP, outline=CYAN, width=max(2, int(0.05 * size)))
    pts = []
    for k in range(41):
        x = cx - r * 0.78 + (r * 1.56) * k / 40
        y = cy + 0.06 * size * math.sin(k / 40 * math.pi * 2)
        pts.append((x, y))
    d.line(pts, fill=CYAN, width=max(2, int(0.03 * size)))
    for (bx, by, br, a) in [(0.34, 0.30, 0.05, 200), (0.64, 0.26, 0.07, 160), (0.52, 0.68, 0.045, 200)]:
        d.ellipse([bx * size - br * size, by * size - br * size, bx * size + br * size, by * size + br * size],
                  outline=hx("#EAF7F4", a), width=max(1, int(0.02 * size)))
    return im


def badge_terminal(size):
    """">_" in a rounded square, phosphor green on transparent."""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    GRN = hx("#33FF66")
    m = 0.08 * size
    d.rounded_rectangle([m, m, size - m, size - m], radius=0.16 * size,
                        outline=GRN, width=max(2, int(0.045 * size)))
    txt = ">_"
    fs = int(0.42 * size)
    f = ImageFont.truetype(str(FONTS / "IBMPlexMono-Bold.ttf"), fs)
    while f.getlength(txt) > size - 2 * m - 0.1 * size and fs > 10:
        fs -= 4
        f = ImageFont.truetype(str(FONTS / "IBMPlexMono-Bold.ttf"), fs)
    d.text((size / 2, size / 2 + fs * 0.06), txt, font=f, fill=GRN, anchor="mm")
    return im


def badge_graffiti(size):
    """Crafted spray can on a poured-concrete circle."""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    CYAN, PINK, BLK, CONC = hx("#19C2E6"), hx("#FF2E88"), hx("#141414"), hx("#C9C9C9")
    cx, cy, r = 0.5 * size, 0.5 * size, 0.44 * size
    # concrete disc with grain and a slight bevel
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=CONC, outline=BLK, width=max(2, int(0.035 * size)))
    # inner highlight / shadow ring
    d.arc([cx - r + 3, cy - r + 3, cx + r - 3, cy + r - 3], 200, 40,
          fill=(255, 255, 255, 70), width=max(2, int(0.02 * size)))
    d.arc([cx - r + 3, cy - r + 3, cx + r - 3, cy + r - 3], 40, 200,
          fill=(0, 0, 0, 50), width=max(2, int(0.02 * size)))
    grain = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grain)
    rnd = random.Random(11)
    for _ in range(max(40, size // 3)):
        gx = rnd.randint(int(cx - r), int(cx + r))
        gy = rnd.randint(int(cy - r), int(cy + r))
        if (gx - cx) ** 2 + (gy - cy) ** 2 > (r * 0.9) ** 2:
            continue
        gr = rnd.uniform(0.6, 1.8)
        shade = rnd.choice([(255, 255, 255, 40), (0, 0, 0, 35), (80, 80, 80, 30)])
        gd.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=shade)
    im.alpha_composite(grain)
    # crafted can, sized to sit inside the disc
    can_h = int(size * 0.72)
    try:
        font = F("marker", max(10, int(size * 0.055 / S)))
    except Exception:
        font = None
    can = paint_craft.spray_can_image(h=can_h, body=(25, 194, 230), cap=(255, 46, 136),
                                      label="SP", font=font, seed=5, shadow=False)
    im.alpha_composite(can, (int(cx - can.width / 2), int(cy - can.height / 2 + size * 0.04)))
    return im


BADGES = {"noir": badge_noir, "diner": badge_diner, "deepsea": badge_deepsea,
          "terminal": badge_terminal, "graffiti": badge_graffiti}

# ================================================================ NOIR captions
class NoirCaptions(CaptionStyle):
    """Special Elite on torn-paper strips; punch words red + underlined; block cursor."""
    look = "noir"
    font_n = font_h = "special"
    base_size, gap, max_w, line_h, cy_default = 64, 18, 772, 1.5, 950  # SAFE-BOX FIX: max_w 820 -> 772 so max_w + 2*pad_x(28) + tilt stays <= 840
    # POLISH v2f (Sierra: captions stay the same size — the 80 was
    # reverted to the original 64; the punch underline goes back to 3
    # too, it was thickened for the bigger type).
    pad_top, pad_bot = 1.1, 0.6
    INK, CREAM, AMBER, RED = hx("#14100C"), hx("#F2E8D5"), hx("#E8A33D"), hx("#B3372F")

    def draw(self, cv, lay, nvis):
        s, oy = lay["size"], cv.oy
        pad_x = 28  # SAFE-BOX FIX: was 40 (strips hung 6-9 px outside x 48-888)
        last_li = max([i for i, (ln2, vis2) in enumerate(visible(lay, nvis)) if vis2], default=-1)
        for li, (ln, vis) in enumerate(visible(lay, nvis)):
            if not vis:
                continue
            lw = int((ln["w"] + pad_x * 2) * S)
            lh = int(s * 2.0 * S)
            tile = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
            td = ImageDraw.Draw(tile)
            rnd = random.Random(1000 + li)
            top, bot = [], []
            step = max(8, lw // 24)
            for x in range(0, lw + 1, step):
                top.append((x, int(s * 0.28 * S) + rnd.randint(-5, 5) * S // 2))
                bot.append((x, int(s * 1.62 * S) + rnd.randint(-5, 5) * S // 2))
            poly = top + bot[::-1]
            td.polygon(poly, fill=self.CREAM)
            td.line(poly + [poly[0]], fill=hx("#D8C9A8"), width=2 * S)
            f = F("special", s)
            base_y = int(s * 1.28 * S)
            x = int(pad_x * S)
            for w in vis:
                fill = self.RED if w["hi"] else self.INK
                td.text((x, base_y), w["t"], font=f, fill=fill, anchor="ls")
                if w["hi"]:
                    ww = f.getlength(w["t"])
                    td.line([(x, base_y + 8 * S), (x + ww, base_y + 8 * S)], fill=self.RED, width=3 * S)
                x += int(w["w"] * S) + int(self.gap * S)
            if li == last_li:   # blinking block cursor after the last visible word
                cw, chh = int(16 * S), int(s * 0.95 * S)
                td.rectangle([x + 6 * S, base_y - chh, x + 6 * S + cw, base_y], fill=self.AMBER)
            ang = [-1.2, 1.0][li % 2]
            tile = tile.rotate(ang, resample=Image.Resampling.BICUBIC, expand=True)
            cxl = ln["x0"] + ln["w"] / 2
            cy_line = ln["base"] - s * 0.35
            cv.paste(tile, cxl * S - tile.width / 2, (cy_line - oy) * S - tile.height / 2)


# ================================================================ DINER captions
class DinerCaptions(CaptionStyle):
    """Lilita One caps on a mustard order ticket; punch words cherry red + star."""
    look = "diner"
    font_n = font_h = "lilita"
    base_size, gap, max_w, line_h, upper_all, cy_default = 72, 20, 772, 1.5, True, 560  # SAFE-BOX FIX: max_w 820 -> 772
    pad_top, pad_bot = 1.1, 0.6
    RED, CREAM, MUST, CHAR = hx("#D7263D"), hx("#FFF3E0"), hx("#F4A259"), hx("#26221F")

    def draw(self, cv, lay, nvis):
        s, oy = lay["size"], cv.oy
        pad_x = 30  # SAFE-BOX FIX: was 44 (tickets hung ~24 px outside x 48-888)
        for li, (ln, vis) in enumerate(visible(lay, nvis)):
            if not vis:
                continue
            lw = int((ln["w"] + pad_x * 2) * S)
            lh = int(s * 2.1 * S)
            tile = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
            td = ImageDraw.Draw(tile)
            td.rounded_rectangle([0, int(s * 0.35 * S), lw, int(s * 1.75 * S)], radius=int(s * 0.3 * S),
                                 fill=self.MUST)
            for cxh in (0, lw):   # punched ticket holes at both ends
                td.ellipse([cxh - 14 * S, lh // 2 - 14 * S, cxh + 14 * S, lh // 2 + 14 * S], fill=self.CHAR)
            f = F("lilita", s)
            sw = max(2, int(s * S * 0.05))
            base_y = int(s * 1.45 * S)
            x = int(pad_x * S)
            for w in vis:
                if w["hi"]:
                    td.text((x, base_y), w["t"], font=f, fill=self.RED, anchor="ls",
                            stroke_width=sw, stroke_fill=self.CHAR)
                    sx = x + int(f.getlength(w["t"]) / 2)
                    sy = base_y - int(s * 1.02 * S)
                    td.polygon([(sx + a * S, sy + b * S) for a, b in
                                [(px, py) for px, py in star_pts(0, 0, 15, 6.5)]], fill=self.RED)
                else:
                    td.text((x, base_y), w["t"], font=f, fill=self.CREAM, anchor="ls",
                            stroke_width=sw, stroke_fill=self.RED)
                x += int(w["w"] * S) + int(self.gap * S)
            ang = [-1.0, 1.0][li % 2]
            tile = tile.rotate(ang, resample=Image.Resampling.BICUBIC, expand=True)
            cxl = ln["x0"] + ln["w"] / 2
            cy_line = ln["base"] - s * 0.35
            cv.paste(tile, cxl * S - tile.width / 2, (cy_line - oy) * S - tile.height / 2)


# ================================================================ DEEPSEA captions
class DeepseaCaptions(CaptionStyle):
    """Quicksand Bold, lowercase, wavy baseline; punch words cyan in a bubble outline."""
    look = "deepsea"
    font_n = font_h = "quick"
    wght_n = wght_h = 700
    base_size, gap, max_w, line_h, cy_default = 64, 20, 820, 1.6, 750
    pad_top, pad_bot = 1.1, 0.6
    CYAN, FOAM = hx("#2DE1C2"), hx("#EAF7F4")
    WOB = [-7, 5, -4, 7, -6, 4, -5]

    def text_of(self, w, hi):
        return w.lower()

    def draw(self, cv, lay, nvis):
        s, oy = lay["size"], cv.oy
        # POLISH v2: dark deep-sea plate behind each caption line, drawn
        # first so the glow + text sit on it. The bare glow text vanished
        # over bright road and sky (low contrast, and the punch-word
        # bubble outlines blended into the car roof). Same type, same
        # wavy baseline, same bubbles — now readable over any frame.
        # Plate top is 1.10*s so it also covers the wobbling punch bubbles.
        # POLISH v2b (Sierra: sizes right, the add-ons need more focus):
        # the plates are now the focus — thicker cyan outline, darker
        # fill, and a soft cyan glow behind each one so the caption block
        # holds its own against the bright porthole.
        for ln, vis in visible(lay, nvis):
            if not vis:
                continue
            cy_ = ln["base"]
            x0 = ln["x0"] - 26
            x1 = vis[-1]["x"] + vis[-1]["w"] + 26
            y0, y1 = cy_ - s * 1.10, cy_ + s * 0.38
            cv.glow(lambda d, x0=x0, x1=x1, y0=y0, y1=y1:
                    d.rounded_rectangle(B((x0, y0, x1, y1), oy), radius=int(s * 0.5 * S), fill=255),
                    self.CYAN, 10, 0.5)
            cv.draw(lambda d, x0=x0, x1=x1, y0=y0, y1=y1:
                    d.rounded_rectangle(B((x0, y0, x1, y1), oy), radius=int(s * 0.5 * S),
                                        fill=hx("#04121F", 225), outline=self.CYAN, width=4 * S))
        words = [(w, ln["base"] + self.WOB[w["i"] % len(self.WOB)] * s / 64)
                 for ln, vis in visible(lay, nvis) for w in vis]
        cv.glow(lambda d: [d.text((w["x"] * S, (b - oy) * S), w["t"], font=F("quick", s, 700),
                                   fill=255, anchor="ls", stroke_width=4 * S) for w, b in words],
                self.CYAN, 8, 0.9)

        def cap(d):
            for w, b in words:
                f = F("quick", s, 700)
                if w["hi"]:
                    x0 = (w["x"] - 12) * S
                    x1 = (w["x"] + w["w"] + 12) * S
                    y0 = (b - s * 0.95 - oy) * S
                    y1 = (b + s * 0.35 - oy) * S
                    d.rounded_rectangle([x0, y0, x1, y1], radius=int(s * 0.5 * S),
                                        outline=self.CYAN, width=3 * S)
                d.text((w["x"] * S, (b - oy) * S), w["t"], font=f,
                       fill=(self.CYAN if w["hi"] else self.FOAM), anchor="ls")
        cv.draw(cap)


# ================================================================ TERMINAL captions
class TerminalCaptions(CaptionStyle):
    """IBM Plex Mono, lowercase, "> " prompt; punch words amber bold + glow; block cursor."""
    look = "terminal"
    font_n, font_h = "plex", "plexb"
    base_size, gap, max_w, line_h, cy_default = 60, 16, 750, 1.55, 520  # SAFE-BOX FIX: max_w 820 -> 750 (cursor + plate hung 1 px past x 888)
    pad_top, pad_bot = 1.1, 0.6
    GRN, DIM, AMB = hx("#33FF66"), hx("#1A7A3A"), hx("#FFB000")

    def text_of(self, w, hi):
        return w.lower()

    def layout(self, words, cx=SAFE_CX, cy=None):
        # Same as CaptionStyle.layout, but the first word carries the "> " prompt.
        items = [(self.text_of(w["w"], w.get("punch")), bool(w.get("punch"))) for w in words]
        items[0] = ("> " + items[0][0], items[0][1])
        size = self.base_size
        while True:
            lines, widths = self._break(items, size)
            if lines is not None or size <= 18:
                break
            size -= 2
        if lines is None:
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
        return {"size": size, "lines": L, "cx": cx, "top": top, "bottom": top + block_h, "n": len(items)}

    def draw(self, cv, lay, nvis):
        s, oy = lay["size"], cv.oy
        last_li = max([i for i, (ln2, vis2) in enumerate(visible(lay, nvis)) if vis2], default=-1)
        for li, (ln, vis) in enumerate(visible(lay, nvis)):
            if not vis:
                continue
            cy_ = ln["base"]
            x0 = ln["x0"] - 26
            x1 = vis[-1]["x"] + vis[-1]["w"] + 26
            y0, y1 = cy_ - s * 1.02, cy_ + s * 0.38
            cv.draw(lambda d, x0=x0, x1=x1, y0=y0, y1=y1:
                    d.rounded_rectangle(B((x0, y0, x1, y1), oy), radius=int(s * 0.28 * S),
                                        fill=hx("#0A0F0A", 205), outline=self.DIM, width=2 * S))
            pw = [w for w in vis if w["hi"]]
            if pw:
                cv.glow(lambda d, pw=pw, cy_=cy_:
                        [d.text((w["x"] * S, (cy_ - oy) * S), w["t"], font=F("plexb", s),
                                fill=255, anchor="ls") for w in pw], self.AMB, 7, 0.9)
            cv.draw(lambda d, vis=vis, cy_=cy_:
                    [d.text((w["x"] * S, (cy_ - oy) * S), w["t"],
                            font=F("plexb" if w["hi"] else "plex", s),
                            fill=(self.AMB if w["hi"] else self.GRN), anchor="ls") for w in vis])
            if li == last_li:   # block cursor after the last visible word
                ex = vis[-1]["x"] + vis[-1]["w"]
                cv.draw(lambda d, ex=ex, cy_=cy_:
                        d.rectangle(B((ex + 12, cy_ - s * 0.95, ex + 12 + s * 0.55, cy_ + s * 0.05), oy),
                                    fill=self.GRN))


# ================================================================ GRAFFITI captions
class GraffitiCaptions(CaptionStyle):
    """Permanent Marker, slight rotation per word; v2: the WHOLE caption sits on one
    continuous bold black spray banner per line (pink punch words, white normal words)
    so it dominates at a glance — per-word splatter blobs were too subtle."""
    look = "spraypray"  # id is "spraypray" because "graffiti" is taken by another team look
    font_n = font_h = "marker"
    base_size, gap, max_w, line_h, cy_default = 62, 22, 780, 1.55, 680  # SAFE-BOX FIX: max_w 820 -> 780 (splatter hung 3 px past x 48)
    # POLISH v2f (Sierra: captions stay the same size — the 80 was
    # reverted to the original 62, and max_w goes back to 780 with it;
    # the banner needed the room only at the bigger size).
    pad_top, pad_bot = 1.1, 0.6
    CYAN, PINK, BLK, WHT = hx("#19C2E6"), hx("#FF2E88"), hx("#141414"), hx("#FFFFFF")
    ANG = [-3, 2.5, -2, 3, -2.5, 2, -3]

    def draw(self, cv, lay, nvis):
        s, oy = lay["size"], cv.oy
        pad = 30
        # --- v2: one continuous black spray banner behind each caption line ---
        for li, (ln, vis) in enumerate(visible(lay, nvis)):
            if not vis:
                continue
            bpad = 14
            tw = int((ln["w"] + bpad * 2) * S)
            th = int(s * 2.0 * S)
            tile = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
            td = ImageDraw.Draw(tile)
            base_y = int(s * 1.3 * S)
            top = base_y - int(s * 1.05 * S)
            bot = base_y + int(s * 0.40 * S)
            td.rounded_rectangle([0, top, tw, bot], radius=int(s * 0.35 * S), fill=self.BLK)
            rnd = random.Random(900 + li)   # deterministic jagged spray edges
            for _ in range(9):
                ex = rnd.randint(0, tw); er = rnd.randint(4, 12) * S
                td.ellipse([ex - er, top - er // 2, ex + er, top + er // 2], fill=self.BLK)
            for _ in range(9):
                ex = rnd.randint(0, tw); er = rnd.randint(4, 12) * S
                td.ellipse([ex - er, bot - er // 2, ex + er, bot + er // 2], fill=self.BLK)
            for _ in range(6):
                ex = rnd.randint(0, tw)
                ey = rnd.choice([top - rnd.randint(6, 18) * S, bot + rnd.randint(6, 18) * S])
                er = rnd.randint(2, 5) * S
                td.ellipse([ex - er, ey - er, ex + er, ey + er], fill=self.BLK)
            cv.paste(tile, (ln["x0"] - bpad) * S, (ln["base"] - oy) * S - s * 1.3 * S)
        for ln, vis in visible(lay, nvis):
            for w in vis:
                f = F("marker", s)
                tw = int((w["w"] + pad * 2) * S)
                th = int(s * 2.0 * S)
                tile = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
                td = ImageDraw.Draw(tile)
                base_y = int(s * 1.3 * S)
                sw = max(3, int(s * S * 0.13))
                sh = max(2, int(s * S * 0.05))  # drop-shadow offset
                if w["hi"]:
                    # pink punch word straight on the black banner — no per-word plate
                    td.text((pad * S, base_y), w["t"], font=f, fill=self.PINK, anchor="ls",
                            stroke_width=max(2, int(s * S * 0.06)), stroke_fill=self.BLK)
                else:
                    td.text(((pad + 4) * S, base_y + sh), w["t"], font=f, fill=hx("#000000", 140), anchor="ls",
                            stroke_width=sw, stroke_fill=hx("#000000", 140))
                    td.text((pad * S, base_y), w["t"], font=f, fill=self.WHT, anchor="ls",
                            stroke_width=sw, stroke_fill=self.BLK)
                tile = tile.rotate(self.ANG[w["i"] % len(self.ANG)],
                                   resample=Image.Resampling.BICUBIC, expand=True)
                cv.paste(tile, (w["x"] - pad) * S - (tile.width - tw) / 2,
                         (ln["base"] - oy) * S - s * 1.3 * S - (tile.height - th) / 2)

# ================================================================ NOIR frame
def frame_noir(br: Brand):
    """v2: the whole still is a case board. The game is a PHOTOGRAPH pinned to a dark
    board (white photo border, pin at top centre, drop shadow, red string from the
    photo's corner to the EVIDENCE stamp). The band is the bottom of the board."""
    cv = Cv(); GH = WIN_H
    INK, CREAM, AMBER, RED, FOG = hx("#14100C"), hx("#F2E8D5"), hx("#E8A33D"), hx("#B3372F"), hx("#8A8378")
    cv.draw(lambda d: d.rectangle(B((0, GH, W, H)), fill=INK))

    def board_dots(d):   # POLISH v2: faint cork-dot texture on the band
        for yy in range(GH + 22, H - 10, 34):
            for xx in range(24 if ((yy - GH) // 34) % 2 == 0 else 41, W, 34):
                d.ellipse(B((xx - 2, yy - 2, xx + 2, yy + 2)), fill=hx("#F2E8D5", 14))
    cv.draw(board_dots)

    # --- the photograph: board margins, drop shadow, white photo border ---
    cv.draw(lambda d: d.rectangle(B((0, 0, W, 28)), fill=INK))            # board, top
    cv.draw(lambda d: d.rectangle(B((0, 1422, W, GH)), fill=INK))          # board, bottom
    cv.draw(lambda d: d.rectangle(B((0, 28, 28, 1422)), fill=INK))         # board, left
    cv.draw(lambda d: d.rectangle(B((1052, 28, W, 1422)), fill=INK))       # board, right
    cv.draw(lambda d: d.rectangle(B((38, 40, 1062, 1434)), fill=hx("#000000", 100)))  # drop shadow
    cv.draw(lambda d: d.rectangle(B((28, 28, 1052, 44)), fill=hx("#FFFFFF")))   # photo border, top
    cv.draw(lambda d: d.rectangle(B((28, 1406, 1052, 1422)), fill=hx("#FFFFFF"))) # photo border, bottom
    cv.draw(lambda d: d.rectangle(B((28, 44, 44, 1406)), fill=hx("#FFFFFF")))   # photo border, left
    cv.draw(lambda d: d.rectangle(B((1036, 44, 1052, 1406)), fill=hx("#FFFFFF"))) # photo border, right
    cv.draw(lambda d: d.rectangle(B((44, 44, 1036, 1406)), outline=AMBER, width=2 * S))  # amber hairline

    def blinds(d):   # venetian-blind shadow across the top of the photo
        for i in range(7):
            y0 = 44 + i * 28
            d.rectangle(B((44, y0, 1036, y0 + 13)), fill=hx("#000000", max(18, 70 - i * 7)))
    cv.draw(blinds)

    # pin at the top centre of the photo
    cv.draw(lambda d: d.ellipse(B((540 - 9, 34 - 9, 540 + 9, 34 + 9)), fill=hx("#26221F"), outline=hx("#8A8378"), width=2 * S))
    cv.draw(lambda d: d.ellipse(B((537, 31, 541, 35)), fill=hx("#FFFFFF", 200)))

    # POLISH v2: tape strips holding the photo's top corners (was bare white border)
    cv.draw(lambda d: (d.polygon(P([(28, 28), (190, 28), (170, 66), (28, 66)]), fill=hx("#F2E8D5", 190)),
                       d.polygon(P([(1052, 28), (890, 28), (910, 66), (1052, 66)]), fill=hx("#F2E8D5", 190))))

    def tab(d):   # manila folder tab, top-left of the band
        d.rounded_rectangle(B((36, GH, 480, GH + 112)), radius=14 * S, fill=hx("#C9A86A"))
        d.text((60 * S, (GH + 52) * S), "CASE #042", font=F("special", 40), fill=INK, anchor="ls")
        d.text((60 * S, (GH + 92) * S), br.handle, font=F("special", 24), fill=hx("#3A2E1A"), anchor="ls")
    cv.draw(tab)
    # POLISH v2: bigger magnifier badge (190 -> 230) — it was getting lost
    # next to the name at chat size.
    cv.paste(badge_noir(int(230 * S)), (150 - 115) * S, (1700 - 115) * S)
    # POLISH v2: name moved left (300 -> 285) and capped at 62 (was 66) so
    # "The Case File" ends clear of the CASE NOTES card at x 740 — the
    # 66-pt name ran to ~x 745 and the card's edge clipped its final "e".
    fname, _ = fit_font("special", 62, 700, br.name, None, 36)
    cv.draw(lambda d: d.text((285 * S, 1690 * S), br.name, font=fname, fill=CREAM, anchor="ls"))
    cv.draw(lambda d: d.text((288 * S, 1752 * S), br.tagline, font=F("special", 30), fill=AMBER, anchor="ls"))

    # --- v2 band: red EVIDENCE stamp, top-right (slightly transparent, rotated -4 deg) ---
    st = Image.new("RGBA", (560, 120), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rectangle([5, 5, 555, 115], outline=hx("#B3372F", 220), width=10)
    sd.text((280, 64), "EVIDENCE", font=F("special", 36), fill=hx("#B3372F", 220), anchor="mm")
    st = st.rotate(-4, resample=Image.Resampling.BICUBIC, expand=True)
    cv.paste(st, 840 * S - st.width // 2, 1535 * S - st.height // 2)

    # red string from the photo's bottom-right corner to the stamp
    cv.draw(lambda d: d.line(P([(1050, 1424), (1015, 1462), (985, 1495)]), fill=RED, width=3 * S))
    cv.draw(lambda d: d.ellipse(B((1050 - 5, 1424 - 5, 1050 + 5, 1424 + 5)), fill=RED))
    cv.draw(lambda d: d.ellipse(B((985 - 5, 1495 - 5, 985 + 5, 1495 + 5)), fill=RED))

    # --- POLISH v2 band: CASE NOTES card fills the empty bottom-right
    # (the look's known weak spot — bare board from x ~740 to the edge).
    # Generic detective dressing, true for any clip: driver unknown,
    # getaway fast, dents several. Pin on top, red string runs on to it.
    cv.draw(lambda d: (d.rounded_rectangle(B((740, 1620, 1020, 1905)), radius=12 * S, fill=hx("#C9A86A")),
                       d.line(P([(760, 1660), (1000, 1660)]), fill=hx("#8A6D3B"), width=2 * S),
                       d.text((880 * S, 1652 * S), "CASE NOTES", font=F("special", 28), fill=INK, anchor="ms"),
                       d.text((760 * S, 1696 * S), "driver:", font=F("special", 26), fill=hx("#3A2E1A"), anchor="ls"),
                       d.text((760 * S, 1732 * S), "unknown", font=F("special", 26), fill=INK, anchor="ls"),
                       d.text((760 * S, 1776 * S), "getaway:", font=F("special", 26), fill=hx("#3A2E1A"), anchor="ls"),
                       d.text((760 * S, 1812 * S), "fast", font=F("special", 26), fill=INK, anchor="ls"),
                       d.text((760 * S, 1856 * S), "dents: several", font=F("special", 26), fill=INK, anchor="ls")))
    cv.draw(lambda d: d.ellipse(B((880 - 9, 1620 - 9, 880 + 9, 1620 + 9)), fill=hx("#B3372F"), outline=hx("#7A1F1A"), width=2 * S))
    cv.draw(lambda d: d.line(P([(985, 1495), (930, 1560), (880, 1612)]), fill=RED, width=3 * S))
    cv.draw(lambda d: d.ellipse(B((880 - 5, 1612 - 5, 880 + 5, 1612 + 5)), fill=RED))

    def fingerprint(d):   # thumbprint arcs stamped on the notes card, top-right
        for r in (10, 15, 20):
            d.arc(B((978 - r, 1680 - r, 978 + r, 1680 + r)), 200, 340, fill=hx("#14100C", 110), width=3 * S)
    cv.draw(fingerprint)

    # --- v2 band: coffee-ring stain, moved bottom-left under the badge
    # (it sat alone in the bottom-right corner the notes card now fills).
    cv.draw(lambda d: d.ellipse(B((180 - 38, 1868 - 38, 180 + 38, 1868 + 38)), outline=hx("#6B4A2F", 110), width=6 * S))
    cv.draw(lambda d: d.ellipse(B((180 - 33, 1868 - 33, 180 + 33, 1868 + 33)), outline=hx("#6B4A2F", 80), width=3 * S))
    cv.draw(lambda d: d.arc(B((180 - 38, 1868 - 38, 180 + 38, 1868 + 38)), 20, 120, fill=hx("#6B4A2F", 150), width=8 * S))
    return cv.out(), {"game_y": 0}


# ================================================================ DINER frame
def frame_diner(br: Brand):
    """Tyson v6: cream wall + chrome TV, charcoal counter, grill badge, red name sign.
    Rebuilt from diner-polished-v6.png (code file was not in the drop)."""
    cv = Cv(); GH = WIN_H
    RED, CREAM, MUST, CHAR = hx("#D7263D"), hx("#FFF3E0"), hx("#EE8A1E"), hx("#26221F")
    CHROME, DARK, WHT = hx("#D8D8D8"), hx("#6E6E6E"), hx("#FFFFFF")

    # --- wall + TV (same seat as the upgrade: game shows through the TV) ---
    cv.draw(lambda d: (d.rectangle(B((0, 0, W, 84)), fill=CREAM),
                       d.rectangle(B((0, 1430, W, GH)), fill=CREAM),
                       d.rectangle(B((0, 84, 28, 1430)), fill=CREAM),
                       d.rectangle(B((1052, 84, W, 1430)), fill=CREAM)))
    def wallcheck(d):
        sq = 28
        for i, x in enumerate(range(0, W, sq)):
            d.rectangle(B((x, 0, x + sq, 56)), fill=RED if i % 2 == 0 else CREAM)
    cv.draw(wallcheck)
    cv.draw(lambda d: (d.rectangle(B((14, 70, 1066, 84)), fill=CHROME),
                       d.rectangle(B((14, 1430, 1066, 1444)), fill=CHROME),
                       d.rectangle(B((14, 84, 28, 1430)), fill=CHROME),
                       d.rectangle(B((1052, 84, 1066, 1430)), fill=CHROME),
                       d.rectangle(B((14, 70, 1066, 1444)), outline=DARK, width=2 * S),
                       d.rectangle(B((28, 84, 1052, 1430)), outline=DARK, width=2 * S),
                       d.line(P([(22, 73), (1058, 73)]), fill=hx("#FFFFFF", 180), width=2 * S)))
    cv.draw(lambda d: (d.rounded_rectangle(B((920, 58, 1052, 96)), radius=12 * S, fill=RED),
                       d.ellipse(B((933, 70, 947, 84)), fill=WHT),
                       d.text((955 * S, 77 * S), "ON AIR", font=F("lilita", 20), fill=WHT, anchor="lm")))

    # --- counter: chrome lip, red/cream awning, solid charcoal (no checkerboard) ---
    cv.draw(lambda d: (d.rectangle(B((0, GH, W, 1482)), fill=CHROME),
                       d.rectangle(B((0, GH, W, 1482)), outline=DARK, width=2 * S),
                       d.line(P([(0, GH + 4), (W, GH + 4)]), fill=hx("#FFFFFF", 180), width=2 * S),
                       d.rectangle(B((0, 1482, W, H)), fill=CHAR)))
    def awning(d):
        sq = 28
        for i, x in enumerate(range(0, W, sq)):
            d.rectangle(B((x, 1482, x + sq, 1506)), fill=RED if i % 2 == 0 else CREAM)
    cv.draw(awning)

    # OPEN 24 HRS — red pill, cream type, soft glow (v6)
    cv.glow(lambda d: d.rounded_rectangle(B((833, 1525, 1036, 1578)), radius=16 * S, fill=255),
            RED, 10, 0.45)
    cv.draw(lambda d: (d.rounded_rectangle(B((833, 1525, 1036, 1578)), radius=16 * S, fill=RED, outline=CREAM, width=3 * S),
                       d.text((934 * S, 1551 * S), "OPEN 24 HRS", font=F("lilita", 24), fill=CREAM, anchor="mm")))

    # name sign — red rounded plate, cream outline, thin top highlight; name in caps as on v6
    name = (br.name or "").upper()
    cv.draw(lambda d: d.rounded_rectangle(B((280, 1602, 1026, 1708)), radius=22 * S, fill=RED, outline=CREAM, width=3 * S))
    cv.draw(lambda d: d.line(P([(300, 1618), (1006, 1618)]), fill=hx("#FFFFFF", 90), width=2 * S))
    fname, _ = fit_font("lilita", 72, 720, name, None, 40)
    cv.draw(lambda d: d.text((653 * S, 1658 * S), name, font=fname, fill=CREAM, anchor="mm"))

    # tagline ticket — mustard, notched ends, tagline exactly as written
    tag = looks.tagline_text(br)
    cv.draw(lambda d: d.rounded_rectangle(B((303, 1735, 1026, 1808)), radius=20 * S, fill=MUST))
    cv.draw(lambda d: (d.ellipse(B((303 - 14, 1757, 303 + 14, 1785)), fill=CHAR),
                       d.ellipse(B((1026 - 14, 1757, 1026 + 14, 1785)), fill=CHAR)))
    ftag, _ = fit_font("lilita", 32, 660, tag or " ", None, 20)
    cv.draw(lambda d: d.text((664 * S, 1772 * S), tag, font=ftag, fill=CHAR, anchor="mm"))

    # grill badge
    cv.paste(badge_diner(int(194 * S)), (150 - 97) * S, (1690 - 97) * S)

    # daily specials bar — thin cream outline, cream type, handle as written
    cv.draw(lambda d: d.rounded_rectangle(B((40, 1828, 1040, 1912)), radius=16 * S, fill=CHAR, outline=CREAM, width=2 * S))
    # v6 uses a condensed, lighter-weight face, not bold rounded Lilita
    fspec = F("oswald", 24, 400)
    fhand = F("oswald", 24, 400)
    cv.draw(lambda d: d.text((70 * S, 1870 * S), "DAILY SPECIALS  •  BURGER 2FOR1  •  PIE  •  MILKSHAKE", font=fspec, fill=CREAM, anchor="ls"))
    if br.handle:
        cv.draw(lambda d: d.text((1010 * S, 1870 * S), br.handle, font=fhand, fill=CREAM, anchor="rs"))
    return cv.out(), {"game_y": 0}

def frame_deepsea(br: Brand):
    """v2: the game is seen THROUGH A PORTHOLE — a big circle (centre 540,780, r 620)
    with a thick cyan ring + bolt dots; water, kelp and bubbles fill the corners
    outside the circle. The band is the seabed."""
    cv = Cv(); GH = WIN_H
    ABYSS, TEAL, CYAN, FOAM = hx("#04121F"), hx("#0B3D4A"), hx("#2DE1C2"), hx("#EAF7F4")
    cv.paste(vgrad(W * S, (H - GH) * S, ABYSS, TEAL), 0, GH * S)
    rnd = random.Random(42)

    # --- the porthole: water tile with a circular hole for the game ---
    tile = vgrad(W * S, WIN_H * S, TEAL, ABYSS).copy()
    td = ImageDraw.Draw(tile)
    krnd = random.Random(11)
    for bx in (40, 90, 140, 190, 890, 940, 990, 1040):   # kelp blades from the bottom edge
        hgt = krnd.randint(120, 260)
        pts = []
        for k in range(9):
            yy = WIN_H - k * hgt / 8
            xx = bx + 14 * math.sin(k * 0.9 + bx)
            pts.append((xx * S, yy * S))
        td.line(pts, fill=hx("#062A33"), width=5 * S)
    brnd = random.Random(23)
    for _ in range(24):   # bubbles in the water (the mask cuts any inside the circle)
        x = brnd.randint(20, 1060)
        y = brnd.randint(20, 1430)
        r = brnd.randint(3, 16)
        a = brnd.randint(40, 110)
        td.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], outline=hx("#2DE1C2", a), width=2 * S)
    # POLISH v2c (Sierra: it needs texturing): god rays fanning down from
    # the surface. They live on their own transparent overlay, composited
    # onto the tile AFTER the mask — drawing them on the tile directly
    # cannot work: the mask replaces the whole alpha channel (first pass
    # came out as solid pale pillars), and the tile's Draw object was
    # created while it was still RGB, so it drops alpha entirely.
    # The mask still cuts the rays out of the porthole circle, because
    # the overlay is composited after putalpha.
    mask = Image.new("L", tile.size, 255)
    md = ImageDraw.Draw(mask)
    md.ellipse([(540 - 620) * S, (780 - 620) * S, (540 + 620) * S, (780 + 620) * S], fill=0)
    tile.putalpha(mask)
    rays = Image.new("RGBA", tile.size, (0, 0, 0, 0))
    rd = ImageDraw.Draw(rays)
    for (rx, rw) in ((120, 55), (330, 45), (760, 50), (970, 60)):
        rd.polygon([(rx * S, 0), ((rx + rw) * S, 0), ((rx + rw + 50) * S, 500 * S), ((rx - 30) * S, 500 * S)], fill=hx("#9ADCD2", 14))
    tile = Image.alpha_composite(tile, rays)
    cv.paste(tile, 0, 0)
    # thick cyan porthole ring + bolt dots around it
    cv.draw(lambda d: (d.ellipse(B((540 - 620, 780 - 620, 540 + 620, 780 + 620)), outline=CYAN, width=24 * S),
                       d.ellipse(B((540 - 608, 780 - 608, 540 + 608, 780 + 608)), outline=ABYSS, width=3 * S),
                       d.ellipse(B((540 - 632, 780 - 632, 540 + 632, 780 + 632)), outline=ABYSS, width=3 * S)))
    # POLISH v2c: glass glare arc inside the ring, top-left, so the
    # porthole reads as glass instead of a flat circle edge. Kept soft
    # (alpha 50, width 20) so it reads as reflection, not a smudge.
    cv.draw(lambda d: d.arc(B((540 - 580, 780 - 580, 540 + 580, 780 + 580)), 200, 250, fill=hx("#FFFFFF", 50), width=20 * S))
    for k in range(12):
        a = math.radians(k * 30)
        bx, by = 540 + 620 * math.cos(a), 780 + 620 * math.sin(a)
        if 20 <= bx <= 1060 and 20 <= by <= 1430:
            cv.draw(lambda d, bx=bx, by=by: (d.ellipse(B((bx - 11, by - 11, bx + 11, by + 11)), fill=hx("#9ADCD2"), outline=ABYSS, width=2 * S),
                                              d.ellipse(B((bx - 4, by - 4, bx + 4, by + 4)), fill=ABYSS)))

    def bub(d):   # rising bubbles in the band
        for _ in range(26):
            x = rnd.randint(20, 1060)
            y = rnd.randint(GH + 20, H - 20)
            r = rnd.randint(4, 24)
            a = rnd.randint(30, 95)
            d.ellipse(B((x - r, y - r, x + r, y + r)), outline=hx("#2DE1C2", a), width=2 * S)
            if rnd.random() < 0.4:
                d.ellipse(B((x - r, y - r, x + r, y + r)), fill=hx("#EAF7F4", a // 2))
    cv.draw(bub)
    # POLISH v2c: a few big hero bubbles with a highlight dot, so the
    # water reads at chat size instead of only as faint small circles.
    def bigbub(d):
        for (x, y, r) in ((90, 1560, 30), (990, 1620, 34), (60, 1820, 26), (1020, 1780, 28), (540, 1900, 22)):
            d.ellipse(B((x - r, y - r, x + r, y + r)), outline=hx("#2DE1C2", 110), width=3 * S)
            d.ellipse(B((x - r // 2, y - r // 2 - 4, x - r // 2 + 7, y - r // 2 + 3)), fill=hx("#EAF7F4", 160))
    cv.draw(bigbub)

    # --- v2 band: seabed, seaweed, more bubbles, depth readout ---
    # POLISH v2c: the seabed is taller now (top ~1852 instead of ~1900)
    # so there is a real sandy floor to texture, with sand speckles and
    # pebbles across it.
    def seabed(d):
        pts = [(0, H)] + [(x, 1852 + 10 * math.sin(x / 180.0)) for x in range(0, W + 1, 60)] + [(W, H)]
        d.polygon(P(pts), fill=hx("#062A33"))
    cv.draw(seabed)
    srnd2 = random.Random(99)
    def sand(d):
        for _ in range(160):
            x = srnd2.randint(10, 1070); y = srnd2.randint(1860, 1912)
            r = srnd2.randint(1, 3)
            d.ellipse(B((x - r, y - r, x + r, y + r)), fill=hx("#2DE1C2", srnd2.randint(25, 60)))
        for (px, py, pr) in ((120, 1905, 9), (420, 1898, 7), (880, 1908, 10), (1010, 1896, 6), (620, 1908, 5), (240, 1892, 6)):
            d.ellipse(B((px - pr, py - pr // 2, px + pr, py + pr // 2)), fill=hx("#0E4A5A"))
    cv.draw(sand)
    def weeds(d):
        for bx, hgt in ((640, 70), (690, 95), (740, 60), (790, 80)):
            pts = []
            for k in range(7):
                yy = H - k * hgt / 6
                xx = bx + 8 * math.sin(k * 1.1 + bx)
                pts.append((xx, yy))
            d.line(P(pts), fill=hx("#1E6B5A"), width=4 * S)
    cv.draw(weeds)
    srnd = random.Random(43)
    def bub2(d):
        for _ in range(14):
            x = srnd.randint(30, 1050)
            y = srnd.randint(GH + 40, H - 40)
            r = srnd.randint(2, 9)
            a = srnd.randint(40, 90)
            d.ellipse(B((x - r, y - r, x + r, y + r)), outline=hx("#2DE1C2", a), width=2 * S)
    cv.draw(bub2)
    cv.draw(lambda d: d.text((40 * S, 1892 * S), "DEPTH 42M · TEMP 18°C", font=F("quick", 22, 700), fill=hx("#2DE1C2", 150), anchor="ls"))

    cv.paste(badge_deepsea(int(180 * S)), (150 - 90) * S, (1690 - 90) * S)
    fname, _ = fit_font("quick", 66, 700, br.name, 700, 36)
    cv.draw(lambda d: d.text((300 * S, 1688 * S), br.name, font=fname, fill=FOAM, anchor="ls"))
    cv.draw(lambda d: d.text((303 * S, 1750 * S), br.tagline, font=F("quick", 30, 700), fill=CYAN, anchor="ls"))
    cv.draw(lambda d: d.text((1040 * S, 1888 * S), br.handle, font=F("quick", 26, 700), fill=CYAN, anchor="rs"))

    def sonar(d):   # small sonar arcs in the top corners (now in the water, outside the porthole)
        for (cx0, cy0) in ((64, 64), (W - 64, 64)):
            for rr in (34, 58, 82):
                if cx0 < 540:
                    d.arc(B((cx0 - rr, cy0 - rr, cx0 + rr, cy0 + rr)), 0, 90,
                          fill=hx("#2DE1C2", 130), width=3 * S)
                else:
                    d.arc(B((cx0 - rr, cy0 - rr, cx0 + rr, cy0 + rr)), 90, 180,
                          fill=hx("#2DE1C2", 130), width=3 * S)
    cv.draw(sonar)
    return cv.out(), {"game_y": 0}


# ================================================================ TERMINAL frame
def frame_terminal(br: Brand):
    """v2: the game is a MONITOR on a dark desktop — dark bezel, a title bar on top
    of the game ('live_feed — sudo drive'), a thin taskbar at the bottom of the
    game window. The band below stays the terminal window. The game is shifted
    down 44 px (game_y 44, game_h 1406) so the title bar sits above the feed,
    like the pack's pixel look moves its game window."""
    cv = Cv(); GH = WIN_H
    BLK, GRN, DIM, AMB, GREY = hx("#0A0F0A"), hx("#33FF66"), hx("#1A7A3A"), hx("#FFB000"), hx("#8A9A8A")
    MON = 44   # monitor title bar height; the game is shifted down by this

    # --- the monitor ---
    cv.draw(lambda d: (d.rectangle(B((0, 0, W, 12)), fill=hx("#050705")),
                       d.rectangle(B((0, 1438, W, GH)), fill=hx("#050705")),
                       d.rectangle(B((0, 12, 12, 1438)), fill=hx("#050705")),
                       d.rectangle(B((1068, 12, W, 1438)), fill=hx("#050705"))))
    cv.draw(lambda d: d.rectangle(B((0, 12, W, MON)), fill=hx("#0F1A0F")))
    cv.draw(lambda d: d.text((40 * S, 36 * S), "live_feed — sudo drive", font=F("plex", 22), fill=GREY, anchor="ls"))
    cv.draw(lambda d: d.rectangle(B((12, MON, 1068, 1438)), outline=GRN, width=2 * S))
    cv.draw(lambda d: d.rectangle(B((12, 1412, 1068, 1438)), fill=hx("#0F1A0F")))
    cv.draw(lambda d: (d.text((28 * S, 1432 * S), "> live_feed", font=F("plex", 20), fill=DIM, anchor="ls"),
                       d.text((1052 * S, 1432 * S), "20:41", font=F("plex", 20), fill=GREY, anchor="rs")))

    def brack(d):   # corner brackets on the screen
        L, t = 48, 8
        for (x0, y0, sx, sy) in ((16, 48, 1, 1), (W - 16, 48, -1, 1), (16, 1400, 1, -1), (W - 16, 1400, -1, -1)):
            d.line(P([(x0, y0), (x0 + sx * L, y0)]), fill=GRN, width=t * S)
            d.line(P([(x0, y0), (x0, y0 + sy * L)]), fill=GRN, width=t * S)
    cv.draw(brack)

    def gscan(d):   # faint scanlines over the game window
        for y in range(MON, 1412, 6):
            d.line(P([(0, y), (W, y)]), fill=hx("#33FF66", 12), width=1 * S)
    cv.draw(gscan)

    # --- the terminal window (band) ---
    cv.draw(lambda d: d.rectangle(B((0, GH, W, GH + 52)), fill=hx("#0F1A0F")))
    # POLISH v3 (Sierra's terminal refs, Dec 1 — high skilled CRT): the
    # traffic lights get a glossy highlight + dark outline, like real
    # macOS buttons, and a 1px highlight along the title bar's top edge.
    cv.draw(lambda d: d.line(P([(0, GH + 1), (W, GH + 1)]), fill=hx("#1E3A1E"), width=1 * S))
    for (x, col) in ((60, "#FF5F57"), (100, "#FEBC2E"), (140, "#28C840")):
        cv.draw(lambda d, x=x, col=col: d.ellipse(B((x - 11, GH + 15, x + 11, GH + 37)), fill=hx(col), outline=hx("#000000", 120), width=1 * S))
        cv.draw(lambda d, x=x: d.ellipse(B((x - 7, GH + 18, x - 1, GH + 24)), fill=hx("#FFFFFF", 150)))
    cv.draw(lambda d: d.text((540 * S, (GH + 35) * S), "pbe@sudodrive: ~", font=F("plex", 26), fill=GREY, anchor="ms"))
    cv.draw(lambda d: d.rectangle(B((0, GH + 52, W, H)), fill=BLK))

    def scan(d):
        for y in range(GH + 56, H, 6):
            d.line(P([(0, y), (W, y)]), fill=hx("#33FF66", 18), width=1 * S)
    cv.draw(scan)
    # POLISH v2 (batch 5): faint green speckle across the band so the
    # black isn't flat — fixed seed, drawn before the text so it never
    # speckles the type.
    def _speck(d):
        _rnd = random.Random(5)
        for _ in range(200):
            _sx = _rnd.randint(8, 1072); _sy = _rnd.randint(1510, 1856)
            d.ellipse(B((_sx - 2, _sy - 2, _sx + 2, _sy + 2)), fill=hx("#33FF66", _rnd.randint(8, 18)))
    cv.draw(_speck)
    cv.paste(badge_terminal(int(130 * S)), (140 - 65) * S, (1650 - 65) * S)
    fname, _ = fit_font("plex", 56, 760, "$ ./sudodrive", None, 30)
    # POLISH v2b (Sierra: "a little more pizzaz"): a soft green glow
    # behind the command line, like a lit terminal.
    cv.glow(lambda d: d.text((240 * S, 1668 * S), "$ ./sudodrive", font=fname, fill=255, anchor="ls"), GRN, 12, 0.5)
    cv.draw(lambda d: d.text((240 * S, 1668 * S), "$ ./sudodrive", font=fname, fill=GRN, anchor="ls"))
    ftag = F("plex", 28)
    pre_w = ftag.getlength("> ") / S
    tag_w = ftag.getlength(br.tagline) / S
    # POLISH v3b (Sierra: "the glow isnt done right"): the big diffuse
    # central glow washed the band into a green haze. The glow now hugs
    # the text instead — a tight halo behind each line, like a real
    # glowing terminal (ref: the Terminal Glow overlay).
    cv.glow(lambda d: d.text((243 * S, 1732 * S), "> " + br.tagline, font=ftag, fill=255, anchor="ls"), GRN, 10, 0.35)
    cv.draw(lambda d: (d.text((243 * S, 1732 * S), "> ", font=ftag, fill=DIM, anchor="ls"),
                       d.text(((243 + pre_w + 6) * S, 1732 * S), br.tagline, font=ftag, fill=GREY, anchor="ls")))
    # blinking-style block cursor after the output line
    cur_x = 243 + pre_w + 6 + tag_w
    cv.draw(lambda d: d.rectangle(B((cur_x + 10, 1710, cur_x + 22, 1734)), fill=GRN))
    # POLISH v2 (batch 5): the band's middle (y ~1750-1860) was a big
    # black void under the tagline. Fill it with a scrolling log readout
    # in the look's own voice (consistent with the bottom line's "3
    # stars"), plus a SIGNAL meter on the right. POLISH v2b (Sierra: "a
    # little more pizzaz"): the newest log line and the SIGNAL label in
    # amber — the active alert pops against the dim green.
    _flog = F("plex", 20)
    _loglines = ["[20:41:04] boost engaged — 0-60 in 2.1s",
                 "[20:41:07] traffic cleared — 3 cars overtaken",
                 "[20:41:11] pursuit active — 3 stars"]
    for _i, _ln in enumerate(_loglines):
        _gc = AMB if _i == 2 else GRN
        cv.glow(lambda d, _ln=_ln, _y=1780 + _i * 30: d.text((240 * S, _y * S), _ln, font=_flog, fill=255, anchor="ls"), _gc, 10, 0.3)
    for _i, _ln in enumerate(_loglines):
        cv.draw(lambda d, _ln=_ln, _y=1780 + _i * 30, _c=AMB if _i == 2 else DIM: d.text((240 * S, _y * S), _ln, font=_flog, fill=_c, anchor="ls"))
    # POLISH v4b (Sierra: "lets better the signal thing"): the meter
    # was five plain rectangles with a random-looking height pattern
    # (the 5th bar shorter than the 4th). Now it's a proper instrument
    # — a dark panel with a thin outline, a clean staircase of rounded
    # bars, the tallest (amber) glowing like the peak, and a real
    # reading ("SIGNAL · 87%"). Moved left 24px (Sierra, Dec 1) so it
    # sits inside the screen outline with margin, nothing over the edge,
    # then another 16px left (Sierra: "just a little more left").
    cv.draw(lambda d: d.rounded_rectangle(B((868, 1760, 1016, 1858)), radius=8 * S, fill=hx("#0F1A0F"), outline=hx("#1A7A3A", 120), width=1 * S))
    cv.draw(lambda d: d.text((942 * S, 1782 * S), "SIGNAL · 87%", font=F("plex", 16), fill=AMB, anchor="ms"))
    cv.glow(lambda d: d.rectangle(B((984, 1786, 1002, 1850)), fill=255), AMB, 8, 0.4)
    for _i, _h in enumerate([16, 28, 40, 52, 64]):
        _bx = 880 + _i * 26
        cv.draw(lambda d, _bx=_bx, _h=_h, _i=_i: d.rounded_rectangle(B((_bx, 1850 - _h, _bx + 18, 1850)), radius=4 * S, fill=AMB if _i == 4 else GRN))
    # POLISH v5b (Sierra: "lets try 1 and 3"): the bottom-left corner
    # (below the badge) gets the circuit trace; the second command
    # line lives in the UPPER RIGHT corner above SIGNAL (Sierra's
    # correction, Dec 1 — the bottom-left was the wrong corner for it).
    # (3) Circuit trace — a PCB-style trace from the badge's bottom
    # edge, DIM green, with a bright node dot at the end. KEPT.
    cv.draw(lambda d: (d.line(P([(140, 1715), (140, 1740), (180, 1740), (180, 1770)]), fill=DIM, width=2 * S),
                       d.ellipse(B((176, 1766, 184, 1774)), fill=GRN)))
    # (1) Second command line — the terminal pinging the network
    # (ties to the SIGNAL meter below it — test the connection, here's
    # your signal). Plex 16, DIM green, with a bright block cursor.
    # Right-aligned to the SIGNAL panel below it (block ends x 1026).
    # Sierra, Dec 1: ping agreed; SIGNAL moved left a tad so nothing
    # sits over the screen's edge — everything stays inside the outline.
    _fcmd = F("plex", 16)
    _cmd = "> ping 8.8.8.8"
    _cmdw = _fcmd.getlength(_cmd) / S
    _cx0 = 1010 - _cmdw - 16
    cv.draw(lambda d: d.text((_cx0 * S, 1700 * S), _cmd, font=_fcmd, fill=DIM, anchor="ls"))
    cv.draw(lambda d: d.rectangle(B((_cx0 + _cmdw + 8, 1684, _cx0 + _cmdw + 16, 1700)), fill=GRN))
    # --- v2 band: status bar lifted, one scrolling log line at the very bottom ---
    cv.draw(lambda d: (d.rectangle(B((0, 1862, W, 1890)), fill=hx("#0F1A0F")),
                       d.rectangle(B((0, 1862, W, 1864)), fill=DIM)))
    fs = F("plex", 24)
    cv.draw(lambda d: (d.text((40 * S, 1884 * S), "CPU 12% · MEM 4.2G · UPTIME 00:42", font=fs, fill=DIM, anchor="ls"),
                       d.text((1040 * S, 1884 * S), br.handle, font=fs, fill=GREY, anchor="rs")))
    cv.draw(lambda d: d.text((40 * S, 1914 * S), "[20:41:03] chase.log — 3 stars, still running", font=F("plex", 20), fill=DIM, anchor="ls"))
    # POLISH v3: CRT vignette — concentric dark rings over the terminal
    # area so the edges fall away like a curved screen (ref: the
    # scanline texture). Drawn last, kept subtle (max ~35) so the type
    # at the edges stays readable. Title bar is window chrome, not
    # vignetted.
    def _vig(d):
        for _i in range(10):
            _a = int(35 * (_i / 9) ** 1.5)
            _o = _i * 6
            d.rectangle(B((_o, GH + 52 + _o, W - _o, H - _o)), outline=hx("#000000", _a), width=6 * S)
    cv.draw(_vig)
    return cv.out(), {"game_y": MON, "game_h": WIN_H - MON}


# ================================================================ GRAFFITI frame
def frame_graffiti(br: Brand):
    """Premium pass: weathered brick wall, wheatpaste poster, crafted paint and can.
    Typography, poster, tape and caption-safe layout stay where the upgrade put them."""
    cv = Cv(); GH = WIN_H
    CYAN, PINK, BLK, CONC, WHT = hx("#19C2E6"), hx("#FF2E88"), hx("#141414"), hx("#C9C9C9"), hx("#FFFFFF")
    PX0, PY0, PX1, PY1 = 60, 60, 1020, 1390   # poster rect

    # --- weathered brick over the whole frame, cut out where the poster sits ---
    wall = paint_craft.brick_wall(W * S, H * S, seed=7)
    wmask = Image.new("L", wall.size, 255)
    wmd = ImageDraw.Draw(wmask)
    wmd.rectangle([PX0 * S, PY0 * S, PX1 * S, PY1 * S], fill=0)
    wall.putalpha(wmask)
    cv.paste(wall, 0, 0)

    # --- the poster's torn-paper white edge (jagged strips straddling the rect) ---
    trnd = random.Random(21)
    def strip_h(d, y, x0, x1, hw):
        top, bot = [], []
        x = x0
        while x < x1:
            top.append((x, y - hw + trnd.randint(-3, 3)))
            bot.append((x, y + hw + trnd.randint(-3, 3)))
            x += 34
        top.append((x1, y - hw + trnd.randint(-3, 3)))
        bot.append((x1, y + hw + trnd.randint(-3, 3)))
        d.polygon(P(top + bot[::-1]), fill=WHT)
    def strip_v(d, x, y0, y1, hw):
        lft, rgt = [], []
        y = y0
        while y < y1:
            lft.append((x - hw + trnd.randint(-3, 3), y))
            rgt.append((x + hw + trnd.randint(-3, 3), y))
            y += 34
        lft.append((x - hw + trnd.randint(-3, 3), y1))
        rgt.append((x + hw + trnd.randint(-3, 3), y1))
        d.polygon(P(lft + rgt[::-1]), fill=WHT)
    cv.draw(lambda d: (strip_h(d, PY0, PX0, PX1, 8), strip_h(d, PY1, PX0, PX1, 8),
                       strip_v(d, PX0, PY0, PY1, 8), strip_v(d, PX1, PY0, PY1, 8)))

    # --- tape strips at the poster's top corners ---
    def tape_tile(angle):
        t = Image.new("RGBA", (300, 92), (0, 0, 0, 0))
        td = ImageDraw.Draw(t)
        td.rounded_rectangle([0, 0, 300, 92], radius=8, fill=hx("#FFF3E0", 210), outline=hx("#D8C9A8", 220), width=4)
        td.line([(10, 30), (290, 30)], fill=hx("#D8C9A8", 120), width=2)
        td.line([(10, 62), (290, 62)], fill=hx("#D8C9A8", 120), width=2)
        return t.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    for angle, cx, cy in ((-7, 130, 62), (7, 950, 62)):
        t = tape_tile(angle)
        cv.paste(t, cx * S - t.width // 2, cy * S - t.height // 2)

    # --- organic splatters around the poster edges (same placements, richer shape) ---
    paint = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    for i, (x, y, r, col) in enumerate(((300, 25, 8, PINK), (520, 30, 6, CYAN), (760, 22, 9, PINK),
                           (25, 300, 7, CYAN), (25, 700, 9, PINK), (25, 1100, 6, CYAN),
                           (1055, 300, 8, PINK), (1055, 700, 6, CYAN), (1055, 1100, 9, PINK),
                           (400, 1425, 7, PINK), (700, 1425, 6, CYAN),
                           (330, 42, 3, CYAN), (550, 14, 3, PINK), (1030, 1140, 3, CYAN), (50, 740, 3, PINK))):
        paint_craft.organic_splat(paint, x * S, y * S, r * S, col, seed=50 + i, satellites=(r >= 6))
    # continuous wet paint cap with hanging tongues (a drip edge, not balloons)
    paint_craft.paint_lip(paint, 0, 0, W * S, (CYAN, PINK), seed=99,
                          min_w=22 * S, max_w=36 * S, min_ln=16 * S, max_ln=48 * S, bar_h=12 * S)
    cv.paste(paint, 0, 0)

    # --- the wall's bottom: badge, name, tagline, handle ---
    cv.paste(badge_graffiti(int(180 * S)), (150 - 90) * S, (1690 - 90) * S)
    fname, _ = fit_font("marker", 66, 700, br.name, None, 36)
    cv.draw(lambda d: d.text((300 * S, 1690 * S), br.name, font=fname, fill=WHT, anchor="ls"))
    cv.draw(lambda d: d.text((303 * S, 1752 * S), br.tagline, font=F("marker", 30), fill=CYAN, anchor="ls",
                             stroke_width=4 * S, stroke_fill=BLK))
    cv.draw(lambda d: d.text((1040 * S, 1888 * S), br.handle, font=F("marker", 26), fill=WHT, anchor="rs"))

    # --- second tag 'stay loud' + crown doodle, top-right, with a little overspray ---
    tg = Image.new("RGBA", (720, 240), (0, 0, 0, 0))
    tgd = ImageDraw.Draw(tg)
    tgd.polygon([(240, 88), (272, 20), (312, 62), (360, 16), (408, 62), (448, 20), (480, 88)], fill=CYAN)
    for (bx, by) in ((272, 20), (360, 16), (448, 20)):
        tgd.ellipse([bx - 13, by - 13, bx + 13, by + 13], fill=CYAN)
    tgd.text((360, 168), "stay loud", font=F("marker", 44), fill=CYAN, anchor="mm")
    paint_craft.overspray_around_text_mask(tg, (200, 130, 520, 210), CYAN, n=36, seed=90)
    tg = tg.rotate(-6, resample=Image.Resampling.BICUBIC, expand=True)
    cv.paste(tg, 880 * S - tg.width // 2, 1570 * S - tg.height // 2)

    # --- organic splatters on the brick band ---
    bandp = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    for i, (x, y, r, col) in enumerate(((80, 1860, 9, PINK), (260, 1870, 6, CYAN), (500, 1860, 8, CYAN),
                           (700, 1870, 6, PINK), (1020, 1830, 7, PINK), (60, 1560, 6, CYAN),
                           (980, 1860, 5, CYAN), (40, 1900, 4, PINK), (560, 1905, 4, CYAN))):
        paint_craft.organic_splat(bandp, x * S, y * S, r * S, col, seed=100 + i, satellites=(r >= 6))

    # --- pink paint swipe with a wet core, ragged edge and a hanging drip ---
    paint_craft.paint_swipe(bandp, 100 * S, 1548 * S, 480 * S, 1596 * S, 44 * S, PINK, seed=5)
    paint_craft.organic_splat(bandp, 92 * S, 1512 * S, 12 * S, CYAN, seed=120)
    paint_craft.organic_splat(bandp, 500 * S, 1610 * S, 10 * S, PINK, seed=121)
    paint_craft.organic_splat(bandp, 300 * S, 1496 * S, 8 * S, CYAN, seed=122)
    paint_craft.organic_splat(bandp, 380 * S, 1632 * S, 7 * S, PINK, seed=123)
    paint_craft.volume_drip(bandp, 470 * S, 1590 * S, 62 * S, 16 * S, PINK, seed=124)
    cv.paste(bandp, 0, 0)

    # --- crafted spray can, bottom-right, seated above the handle ---
    can = paint_craft.spray_can_image(h=int(165 * S), body=(25, 194, 230), cap=(255, 46, 136),
                                      label="SP", font=F("marker", 28), seed=5, shadow=True)
    # Keep the can in the original pocket (950,1680)-(1030,1860) and clear of the handle at y=1888.
    cx = int((950 + 1030) / 2 * S - can.width / 2)
    cy = int(1872 * S - can.height)
    cv.paste(can, cx, cy)

    # --- drips hanging from the top edge of the band: two hero drips, then thinner tongues ---
    band_drips = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    paint_craft.volume_drip(band_drips, 580 * S, GH * S, 110 * S, 22 * S, PINK, seed=130)
    paint_craft.volume_drip(band_drips, 654 * S, GH * S, 70 * S, 16 * S, CYAN, seed=131)
    drnd = random.Random(31)
    for i, x in enumerate((80, 200, 320, 440, 800, 920)):
        w_ = drnd.randint(10, 16)
        ln = drnd.randint(22, 48)
        col = CYAN if drnd.random() < 0.5 else PINK
        paint_craft.volume_drip(band_drips, (x + w_ / 2) * S, GH * S, ln * S, w_ * S, col, seed=140 + i)
    cv.paste(band_drips, 0, 0)
    return cv.out(), {"game_y": 0}




FRAMES = {"noir": frame_noir, "diner": frame_diner, "deepsea": frame_deepsea,
          "terminal": frame_terminal, "graffiti": frame_graffiti}
STYLES = {"noir": NoirCaptions, "diner": DinerCaptions, "deepsea": DeepseaCaptions,
          "terminal": TerminalCaptions, "graffiti": GraffitiCaptions}


def build(look, brand: Brand):
    """-> (overlay RGBA 1080x1920 with a transparent game window, geom dict, CaptionStyle instance)."""
    ov, geom = FRAMES[look](brand)
    geom["look"] = look
    return ov, geom, STYLES[look]()


def compose_still(look, brand, game_png, words, cy=None):
    """One finished still: game frame (1080x1450) + look + caption. Mirrors looks.compose_still.
    A look may return geom['game_y'] / geom['game_h'] to move or shrink its game window
    (the pack's pixel look moves it; terminal shrinks it for its monitor title bar)."""
    ov, geom, st = build(look, brand)
    gy = geom.get("game_y", 0)
    gh = geom.get("game_h", WIN_H)
    g = Image.open(game_png).convert("RGB")
    if g.size != (W, gh):
        if g.size[0] == W and g.size[1] >= gh:
            g = g.crop((0, 0, W, gh))
        else:
            g = g.resize((W, int(g.height * W / g.width))).crop((0, 0, W, gh))
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    fr.paste(g, (0, gy))
    fr = Image.alpha_composite(fr, ov)
    lay = st.layout(words, cy=(cy + geom["game_y"]) if cy is not None else None)
    im, x, y = st.render(lay, len(words))
    fr.alpha_composite(im, (x, y))
    return fr.convert("RGB")


# ---------------------------------------------------------------- render
SLUGS = [
    ("noir", "ren_01_the-case-file", Brand("The Case File", "every getaway leaves a clue.", "@casefile"), 950),
    ("diner", "ren_02_the-getaway-grill", Brand("The Getaway Grill", "eat fast, drive faster.", "@getawaygrill"), 560),
    ("deepsea", "ren_03_low-tide", Brand("Low Tide", "down here, nobody can hear you drift.", "@lowtideplays"), 750),
    ("terminal", "ren_04_sudo-drive", Brand("sudo drive", "permission granted. floor it.", "@sudodrive"), 520),
    ("graffiti", "ren_05_spray-and-pray", Brand("Spray & Pray", "tag it, then drive it.", "@sprayandpray"), 680),
]
WORDS = [{"w": t.strip("*"), "punch": t.startswith("*") and t.endswith("*")}
         for t in "and then the *CAR* will *DRIVE* *ITSELF?*".split()]
BASE = Path(__file__).resolve().parent.parent
GAME = BASE / "demo-frame-clean.png"
OUT = BASE / "stills"


def render_all(suffix=""):
    OUT.mkdir(parents=True, exist_ok=True)
    made = []
    for lk, slug, br, cy in SLUGS:
        im = compose_still(lk, br, str(GAME), WORDS, cy=cy)
        sp = OUT / f"{slug}_still_1080x1920{suffix}.png"
        im.save(sp)
        bp = OUT / f"{slug}_badge_1024.png"
        BADGES[lk](1024).save(bp)
        made.append((lk, slug, sp, bp))
        print(lk, "->", sp.name, im.size, "| badge ->", bp.name)
    # contact sheet (1x fonts: F() returns 2x supersampled fonts, wrong scale here)
    def sheet_font(fname, size, wght=None):
        f = ImageFont.truetype(str(FONTS / fname), size)
        if wght is not None:
            try:
                vals = []
                for a in f.get_variation_axes():
                    nm = a["name"].decode() if isinstance(a["name"], bytes) else a["name"]
                    vals.append(wght if nm == "Weight" else a["default"])
                f.set_variation_by_axes(vals)
            except Exception:
                pass
        return f

    tw, th = 360, 640
    header_h, label_h = 56, 100
    sheet = Image.new("RGB", (5 * (tw + 20) + 20, header_h + th + label_h + 20), (14, 14, 18))
    d = ImageDraw.Draw(sheet)
    fh = sheet_font("Oswald-VariableFont_wght.ttf", 30, 600)
    header = "TEAM SET 3 - 5 NEW MOCK-CHANNEL LOOKS | same Auto Drive demo frame, 1080x1920"
    while fh.getlength(header) > 5 * (tw + 20):
        fh = sheet_font("Oswald-VariableFont_wght.ttf", fh.size - 2, 600)
    d.text((20, 14), header, font=fh, fill=(235, 220, 170))
    fl = sheet_font("Oswald-VariableFont_wght.ttf", 24, 600)
    fs = sheet_font("Lato-Regular.ttf", 20)
    for i, (lk, slug, br, cy) in enumerate(SLUGS):
        im = Image.open(OUT / f"{slug}_still_1080x1920{suffix}.png").resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(im, (20 + i * (tw + 20), header_h))
        y = header_h + th + 12
        d.text((20 + i * (tw + 20), y), f"{lk.upper()} - {br.name}", font=fl, fill=(235, 220, 170))
        d.text((20 + i * (tw + 20), y + 34), br.handle, font=fs, fill=(180, 180, 180))
    cp = OUT / f"ren_00_contact-sheet{suffix}.png"
    sheet.save(cp, quality=90)
    print("contact sheet ->", cp.name, sheet.size)
    return made



# ---- Registers this set into the pack's looks module.
# "graffiti" is taken by another team look, so this one is registered as "spraypray" (alias: team-graffiti).
def register():
    # Spray & Pray (spraypray) was retired in v2.10.1. Its frame/caption code stays
    # in this file for backup, but is not registered. Old ids fail in resolve_look.
    looks.FRAMES.update({"noir": frame_noir, "diner": frame_diner, "deepsea": frame_deepsea,
                         "terminal": frame_terminal})
    looks.STYLES.update({"noir": NoirCaptions, "diner": DinerCaptions, "deepsea": DeepseaCaptions,
                         "terminal": TerminalCaptions})
    for k in ["noir", "diner", "deepsea", "terminal"]:
        if k not in looks.LOOKS:
            looks.LOOKS.append(k)


register()

if __name__ == "__main__":
    # Running this file directly prints usage unless the demo frame is present.
    if "-h" in sys.argv or "--help" in sys.argv or not GAME.exists():
        print("looks_team_3.py registers 5 looks (noir, diner, deepsea, terminal, spraypray) into the pack's looks module.\n"
              "Use them with: render_short.py cutlist.json --look noir|diner|deepsea|terminal|spraypray\n"
              "(Its still-rendering mode needs demo-frame-clean.png next to the pack folder.)")
    else:
        render_all(sys.argv[1] if len(sys.argv) > 1 else "")
