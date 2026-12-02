#!/usr/bin/env python3
"""Crafted wall, paint and can drawing for a premium pass on Spray Lane
and Spray & Pray. All helpers work in 2x pixel space (S=2 of the pack)."""
from __future__ import annotations
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

S = 2


def _rgba(c, a=255):
    if len(c) == 4:
        return c
    return (int(c[0]), int(c[1]), int(c[2]), int(a))


def mix(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a[:3], b[:3]))


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def dark_sprayed_wall(w, h, seed=11):
    """Dark painted-metal / asphalt wall with roller streaks, scuffs and grain."""
    rng = np.random.RandomState(seed)
    base = np.zeros((h, w, 3), dtype=np.float32)
    base[:,:,0] = 28
    base[:,:,1] = 27
    base[:,:,2] = 32
    x = np.arange(w, dtype=np.float32)
    y = np.arange(h, dtype=np.float32)
    # vertical roller / metal sheen
    bands = (10.0 * np.sin(x / 46.0) + 6.0 * np.sin(x / 118.0 + 1.2)
             + 5.0 * np.exp(-((x - w * 0.38) ** 2) / (2 * (w * 0.10) ** 2)))
    base += bands[None, :, None]
    # horizontal roller overlap
    scuff = 3.6 * np.sin(y / 19.0) * (0.4 + 0.6 * ((y.astype(int) // 11) % 2))
    base += scuff[:, None, None]
    # fine + medium grain
    base += rng.normal(0, 5.5, (h, w, 3))
    base[:,:,0] += rng.normal(0, 1.5, (h, w))
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(img)
    rr = random.Random(seed + 3)
    # scratches
    for _ in range(34):
        x0 = rr.randint(0, w)
        y0 = rr.randint(0, h)
        ln = rr.randint(30, 280)
        ang = rr.uniform(-0.25, 0.25)
        x1 = int(x0 + ln * math.cos(ang))
        y1 = int(y0 + ln * math.sin(ang))
        d.line([(x0, y0), (x1, y1)], fill=(8, 8, 10, rr.randint(40, 90)), width=rr.randint(1, 2))
    # faint dried spray blooms
    bloom = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for i, col in enumerate(((255, 46, 136), (255, 107, 26), (184, 255, 46))):
        cx, cy = rr.randint(0, w), rr.randint(0, h)
        spray_mist(bloom, cx, cy, col, 90, 160, seed=40 + i, alpha=(8, 22))
    img = Image.alpha_composite(img, bloom)
    return img


def brick_wall(w, h, seed=7):
    """Weathered red-brick wall with mortar depth, per-brick color, chips and stains."""
    rng = random.Random(seed)
    npr = np.random.RandomState(seed)
    mortar = (62, 54, 50, 255)
    im = Image.new("RGBA", (w, h), mortar)
    # mortar grain
    arr = np.array(im)
    arr[:,:,:3] = np.clip(arr[:,:,:3].astype(np.int16) + npr.randint(-6, 7, (h, w, 3)), 0, 255)
    im = Image.fromarray(arr, "RGBA")
    d = ImageDraw.Draw(im)
    bh, bw, gap = 46 * S, 118 * S, 3 * S
    row, y = 0, 0
    while y < h:
        off = (bw // 2) if row % 2 else 0
        x = -bw + off
        while x < w:
            shade = rng.choice([-16, -10, -6, 0, 0, 6, 10, 16, 22])
            # independent slight hue wander so bricks don't look stamped
            r = clamp(0xA6 + shade + rng.randint(-8, 8), 70, 200)
            g = clamp(0x3A + shade // 2 + rng.randint(-6, 6), 28, 110)
            b = clamp(0x2B + shade // 3 + rng.randint(-6, 4), 18, 90)
            # occasional sooty / paler brick
            kind = rng.random()
            if kind < 0.08:
                r, g, b = mix((r, g, b), (40, 34, 32), 0.45)
            elif kind < 0.14:
                r, g, b = mix((r, g, b), (180, 150, 130), 0.28)
            x0, y0 = x + gap, y + gap
            x1, y1 = x + bw - gap, y + bh - gap
            d.rectangle([x0, y0, x1, y1], fill=(r, g, b, 255))
            # baked top-light / bottom-dark on the face, then a tight bevel
            face_h = max(1, y1 - y0)
            for k in range(0, face_h, 2):
                shade = -10 + 16 * (1 - k / face_h)
                d.line([(x0 + 1, y0 + k), (x1 - 1, y0 + k)],
                       fill=tuple(int(clamp(c + shade, 0, 255)) for c in (r, g, b)) + (40,))
            hi = mix((r, g, b), (255, 230, 210), 0.22)
            sh = mix((r, g, b), (20, 12, 10), 0.35)
            d.line([(x0, y0), (x1, y0)], fill=hi + (255,), width=2)
            d.line([(x0, y0), (x0, y1)], fill=hi + (255,), width=1)
            d.line([(x0, y1), (x1, y1)], fill=sh + (255,), width=3)
            d.line([(x1, y0), (x1, y1)], fill=sh + (255,), width=2)
            # stain blotch
            if rng.random() < 0.18:
                sx = rng.randint(x0 + 4, max(x0 + 5, x1 - 8))
                sy = rng.randint(y0 + 4, max(y0 + 5, y1 - 8))
                rw = rng.randint(8, 28)
                rh = rng.randint(6, 18)
                d.ellipse([sx, sy, sx + rw, sy + rh], fill=mix((r, g, b), (30, 20, 18), 0.4) + (70,))
            # corner chip
            if rng.random() < 0.10:
                cx = x0 if rng.random() < 0.5 else x1
                cy = y0 if rng.random() < 0.5 else y1
                cr = rng.randint(3, 7)
                d.polygon([(cx, cy), (cx + (cr if cx == x0 else -cr), cy),
                           (cx, cy + (cr if cy == y0 else -cr))], fill=mortar)
            x += bw
        y += bh
        row += 1
    # fine grain over bricks
    a = np.array(im)
    a[:,:,:3] = np.clip(a[:,:,:3].astype(np.int16) + npr.randint(-8, 9, (h, w, 3)), 0, 255)
    return Image.fromarray(a, "RGBA")


def volume_drip(im, x, y0, length, width, color, seed=1, bead=True):
    """A hanging paint drip with a wet highlight, dark edge and a bead."""
    d = ImageDraw.Draw(im)
    rng = random.Random(seed)
    col = _rgba(color)
    hi = mix(col, (255, 255, 255), 0.35) + (255,)
    sh = mix(col, (0, 0, 0), 0.28) + (255,)
    # slightly wavy path
    pts_l, pts_r = [], []
    steps = max(6, length // 4)
    for i in range(steps + 1):
        t = i / steps
        yy = y0 + int(length * t)
        # gentle taper, a slightly rounded tip — never a balloon
        if t < 0.82:
            w = width * (1.0 - 0.16 * t)
        else:
            w = width * (0.84 + 0.10 * ((t - 0.82) / 0.18))
        wob = math.sin(t * 6.2 + seed) * (width * 0.10)
        pts_l.append((x + wob - w / 2, yy))
        pts_r.append((x + wob + w / 2, yy))
    poly = pts_l + pts_r[::-1]
    d.polygon(poly, fill=col)
    if len(pts_l) > 2:
        d.line([(p[0] + 1, p[1]) for p in pts_l], fill=hi, width=max(1, int(width // 8)))
        d.line([(p[0] - 1, p[1]) for p in pts_r], fill=sh, width=max(1, int(width // 10)))
    if bead:
        bx = (pts_l[-1][0] + pts_r[-1][0]) / 2
        by = pts_l[-1][1]
        end_w = max(2, pts_r[-1][0] - pts_l[-1][0])
        br = end_w * 0.55
        d.ellipse([bx - br, by - br * 0.35, bx + br, by + br * 0.85], fill=col)
        # opaque pale highlight, never a translucent smudge
        hl = mix(col, (255, 255, 255), 0.40) + (255,)
        d.ellipse([bx - br * 0.45, by - br * 0.15, bx - br * 0.05, by + br * 0.25], fill=hl)


def organic_splat(im, cx, cy, r, color, seed=2, satellites=True):
    rng = random.Random(seed)
    d = ImageDraw.Draw(im)
    col = _rgba(color)
    # irregular 9–13 pointed blob, not a circle
    n = rng.randint(9, 13)
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n + rng.uniform(-0.12, 0.12)
        rr = r * rng.uniform(0.72, 1.22)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a) * 0.82))
    d.polygon(pts, fill=col)
    if satellites:
        for _ in range(rng.randint(4, 8)):
            ang = rng.uniform(0, 6.28)
            dist = r * rng.uniform(0.9, 1.7)
            sr = rng.uniform(1.5, r * 0.28)
            sx, sy = cx + dist * math.cos(ang), cy + dist * math.sin(ang)
            d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=col)
        # a couple of tiny overspray dots
        for _ in range(rng.randint(6, 12)):
            ang = rng.uniform(0, 6.28)
            dist = r * rng.uniform(1.2, 2.4)
            sr = rng.uniform(0.8, 2.2)
            sx, sy = cx + dist * math.cos(ang), cy + dist * math.sin(ang)
            d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=col[:3] + (200,))


def spray_mist(im, cx, cy, color, n, radius, seed=3, alpha=(18, 55)):
    rng = random.Random(seed)
    d = ImageDraw.Draw(im)
    for _ in range(n):
        ang = rng.uniform(0, 6.28)
        dist = radius * (rng.random() ** 0.55)
        x, y = cx + dist * math.cos(ang), cy + dist * math.sin(ang)
        rr = rng.uniform(0.7, 2.4)
        a = rng.randint(*alpha)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=_rgba(color, a))


def enamel_blob(im, cx, cy, r, color, accent, seed=4):
    """Wet enamel splash (the Spray Lane SL mark) with a rim, highlight and droplets."""
    rng = random.Random(seed)
    col = _rgba(color)
    acc = _rgba(accent)
    # draw on a tight tile so we can blur and clip cleanly
    pad = int(r * 1.8)
    tw, th = pad * 2, pad * 2
    ox, oy = cx - pad, cy - pad
    tile = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    lx, ly = pad, pad
    n = 28
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        lobe = 1.0 + 0.20 * math.cos(2 * a + 0.6) + 0.10 * math.cos(3 * a + 0.2)
        rr = r * lobe
        pts.append((lx + rr * math.cos(a), ly + rr * math.sin(a) * 0.90))
    # body
    body = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(body).polygon(pts, fill=col)
    # two attached lobes, overlapping the body so they merge
    bd = ImageDraw.Draw(body)
    bd.ellipse([lx - r * 1.22, ly + r * 0.05, lx - r * 0.40, ly + r * 0.78], fill=col)
    bd.ellipse([lx + r * 0.45, ly - r * 0.85, lx + r * 1.12, ly - r * 0.18], fill=col)
    # slightly soften the polygon facets
    body = body.filter(ImageFilter.GaussianBlur(1.1))
    # rebuild a firm mask so the fill stays opaque in the centre
    mask = body.split()[-1].point(lambda a: 255 if a > 80 else 0)
    firm = Image.new("RGBA", (tw, th), col)
    firm.putalpha(mask)
    body = Image.alpha_composite(body, firm)
    # drop shadow from the mask
    sh = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    sh.putalpha(mask)
    sh = ImageChops.offset(sh, 6, 10)
    # tint black
    black = Image.new("RGBA", (tw, th), (0, 0, 0, 90))
    black.putalpha(sh.split()[-1].point(lambda a: int(a * 0.55)))
    black = black.filter(ImageFilter.GaussianBlur(4))
    # wet shade, clipped to the body
    shade = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(shade).ellipse([lx - r * 0.05, ly - r * 0.05, lx + r * 1.0, ly + r * 1.0],
                                  fill=mix(col, (0, 0, 0), 0.30) + (80,))
    shade = shade.filter(ImageFilter.GaussianBlur(7))
    shade.putalpha(ImageChops.multiply(shade.split()[-1], mask))
    # specular, clipped
    hi = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hi)
    lit = mix(col, (255, 255, 255), 0.62)
    hd.ellipse([lx - r * 0.50, ly - r * 0.58, lx - r * 0.18, ly - r * 0.28], fill=lit + (255,))
    hd.arc([lx - r * 0.70, ly - r * 0.72, lx + r * 0.10, ly - r * 0.05], 210, 340, fill=lit + (255,), width=5)
    hi.putalpha(ImageChops.multiply(hi.split()[-1], mask))
    tile = Image.alpha_composite(black, body)
    tile = Image.alpha_composite(tile, shade)
    tile = Image.alpha_composite(tile, hi)
    # satellite drops with their own tiny highlights — kept off the main body
    d2 = ImageDraw.Draw(tile)
    for (dx, dy, rr, c) in ((-r * 1.38, -0.08 * r, r * 0.12, col),
                            (r * 1.22, 0.42 * r, r * 0.11, acc)):
        sx, sy = lx + dx, ly + dy
        d2.ellipse([sx - rr, sy - rr, sx + rr, sy + rr], fill=c)
        lit2 = mix(c, (255, 255, 255), 0.5)
        d2.ellipse([sx - rr * 0.45, sy - rr * 0.50, sx - rr * 0.05, sy - rr * 0.10], fill=lit2 + (255,))
    im.alpha_composite(tile, (int(ox), int(oy)))



def spray_can_image(h=380, body=(25, 194, 230), cap=(255, 46, 136), label="SP",
                    font=None, seed=5, shadow=True):
    """A metallic spray can with cap, nozzle, label and a wall shadow. 2x pixels."""
    w = int(h * 0.48)
    im = Image.new("RGBA", (w + 48, h + 48), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ox, oy = 24, 22
    bw = w - 8
    # shadow on the wall
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([ox + 10, oy + 28, ox + bw + 16, oy + h - 6],
                                            radius=14, fill=(0, 0, 0, 70))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    # body
    bx0, by0, bx1, by1 = ox, oy + int(h * 0.16), ox + bw, oy + int(h * 0.96)
    # metal gradient first into a clip-like fill
    body_w = int(bx1 - bx0)
    body_h = int(by1 - by0)
    xs = np.linspace(0, 1, max(1, body_w), dtype=np.float32)
    grad_arr = np.zeros((body_h, body_w, 3), dtype=np.float32)
    body_f = np.array(body[:3], dtype=np.float32)
    white = np.array([255, 255, 255], dtype=np.float32)
    black = np.array([0, 0, 0], dtype=np.float32)
    for i, tt in enumerate(xs):
        if tt < 0.16:
            u = tt / 0.16
            c = (body_f * 0.62) * (1 - u) + body_f * u
        elif tt < 0.42:
            u = (tt - 0.16) / 0.26
            c = body_f * (1 - u * 0.50) + white * (u * 0.50)
        elif tt < 0.55:
            u = (tt - 0.42) / 0.13
            c = white * (1 - u) + body_f * u
        else:
            u = (tt - 0.55) / 0.45
            c = body_f * (1 - u) + (body_f * 0.70) * u
        grad_arr[:, i, :] = c
    grad = Image.fromarray(np.clip(grad_arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    # rounded body mask
    mask = Image.new("L", (body_w, body_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, body_w - 1, body_h - 1], radius=14, fill=255)
    grad.putalpha(mask)
    im.paste(grad, (bx0, by0), grad)
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=14, outline=(18, 18, 22, 255), width=3)
    # crimped bottom rim
    d.arc([bx0 + 2, by1 - 18, bx1 - 2, by1 + 2], 10, 170, fill=mix(body, (0, 0, 0), 0.35) + (200,), width=3)
    # shoulder
    mid = (bx0 + bx1) / 2
    d.rounded_rectangle([mid - bw * 0.22, oy + int(h * 0.10), mid + bw * 0.22, oy + int(h * 0.18)],
                        radius=5, fill=mix(body, (0, 0, 0), 0.15) + (255,), outline=(18, 18, 22, 255), width=2)
    # cap with highlight
    cap_box = [mid - bw * 0.18, oy + int(h * 0.02), mid + bw * 0.18, oy + int(h * 0.13)]
    d.rounded_rectangle(cap_box, radius=6, fill=_rgba(cap), outline=(18, 18, 22, 255), width=2)
    d.line([(cap_box[0] + 4, cap_box[1] + 5), (cap_box[2] - 6, cap_box[1] + 5)],
           fill=mix(cap, (255, 255, 255), 0.45) + (230,), width=2)
    # nozzle
    d.rectangle([mid - 3, oy - 2, mid + 3, oy + int(h * 0.03)], fill=(20, 20, 22, 255))
    d.rectangle([mid - 7, oy - 7, mid + 7, oy - 1], fill=(48, 48, 52, 255))
    d.rectangle([mid - 7, oy - 7, mid + 7, oy - 1], outline=(18, 18, 22, 255), width=1)
    # faint mist leaving the nozzle
    spray_mist(im, mid - bw * 0.35, oy + 2, body, 28, int(h * 0.16), seed=seed + 1, alpha=(40, 110))
    spray_mist(im, mid - bw * 0.45, oy - 4, cap, 18, int(h * 0.12), seed=seed + 2, alpha=(30, 90))
    # label band
    ly0, ly1 = oy + int(h * 0.48), oy + int(h * 0.62)
    d.rectangle([bx0 + 3, ly0, bx1 - 3, ly1], fill=(255, 255, 255, 255))
    d.rectangle([bx0 + 3, ly1, bx1 - 3, ly1 + 6], fill=(20, 20, 22, 255))
    if label and font is not None:
        d.text(((bx0 + bx1) / 2, (ly0 + ly1) / 2 + 1), label, font=font, fill=(20, 20, 22, 255), anchor="mm")
    elif label:
        # tiny built-in fallback block letters
        d.text(((bx0 + bx1) / 2, (ly0 + ly1) / 2), label, fill=(20, 20, 22, 255), anchor="mm")
    return im




def paint_lip(im, x0, y, x1, colors, seed=99, min_w=22, max_w=38, min_ln=18, max_ln=52, bar_h=12):
    """A continuous wet paint cap with hanging tongues — a drip edge, not a row of balloons."""
    d = ImageDraw.Draw(im)
    cols = list(colors)
    # bar
    d.rectangle([x0, y, x1, y + bar_h], fill=_rgba(cols[0]))
    rng = random.Random(seed)
    x = x0
    i = 0
    while x < x1:
        w = rng.randint(min_w, max_w)
        ln = rng.randint(min_ln, max_ln)
        col = cols[i % len(cols)]
        cx = x + w / 2
        # tongue hangs from the bar, width close to the tongue's seat so they read as one edge
        volume_drip(im, cx, y + bar_h * 0.35, ln, w * 0.85, col, seed=seed + i, bead=True)
        x += w + rng.randint(4, 12)
        i += 1


def paint_swipe(im, x0, y0, x1, y1, width, color, seed=5, highlight=True):
    """An uneven paint swipe with a wet core and a slightly ragged edge."""
    col = _rgba(color)
    hi = mix(col, (255, 255, 255), 0.35) + (255,)
    sh = mix(col, (0, 0, 0), 0.22) + (255,)
    rng = random.Random(seed)
    steps = 18
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy) or 1
    nx, ny = -dy / length, dx / length
    left, right = [], []
    for i in range(steps + 1):
        t = i / steps
        # slight waviness along the path
        wob = math.sin(t * 5.2) * (width * 0.08) + rng.uniform(-width * 0.06, width * 0.06)
        # taper a little at both ends
        flare = 1.0 if 0.12 < t < 0.88 else 0.55 + 0.45 * (t / 0.12 if t <= 0.12 else (1 - t) / 0.12)
        w = width * flare + wob
        px = x0 + dx * t
        py = y0 + dy * t
        left.append((px + nx * w / 2, py + ny * w / 2))
        right.append((px - nx * w / 2, py - ny * w / 2))
    d = ImageDraw.Draw(im)
    d.polygon(left + right[::-1], fill=col)
    if highlight:
        # thinner wet core along the upper/left edge
        core = [((a[0] + b[0]) / 2 + nx * width * 0.12, (a[1] + b[1]) / 2 + ny * width * 0.12)
                for a, b in zip(left, right)]
        if len(core) > 2:
            d.line(core, fill=hi, width=max(3, int(width * 0.28)))
            d.line(left, fill=sh, width=max(1, int(width * 0.08)))


def overspray_around_text_mask(im, bbox, color, n=40, seed=9):
    """Clustered overspray just outside a text bbox (doesn't rewrite the letters)."""
    d = ImageDraw.Draw(im)
    rng = random.Random(seed)
    x0, y0, x1, y1 = bbox
    # a few seed clumps along the edge, then dots around each clump
    n_clumps = max(3, n // 8)
    clumps = []
    for _ in range(n_clumps):
        side = rng.choice(("t", "b", "t", "b", "l", "r"))
        if side == "t":
            clumps.append((rng.uniform(x0, x1), y0 - rng.uniform(1, 6)))
        elif side == "b":
            clumps.append((rng.uniform(x0, x1), y1 + rng.uniform(1, 6)))
        elif side == "l":
            clumps.append((x0 - rng.uniform(1, 6), rng.uniform(y0, y1)))
        else:
            clumps.append((x1 + rng.uniform(1, 6), rng.uniform(y0, y1)))
    for _ in range(n):
        cx, cy = clumps[rng.randrange(len(clumps))]
        x = cx + rng.gauss(0, 3.2)
        y = cy + rng.gauss(0, 2.4)
        # keep dots out of the interior of the bbox
        if x0 + 4 < x < x1 - 4 and y0 + 3 < y < y1 - 3:
            continue
        rr = rng.uniform(0.6, 1.7)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=_rgba(color, rng.randint(60, 150)))
