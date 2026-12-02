#!/usr/bin/env python3
"""PBE word-by-word caption builder.

Look: 4x supersampled distance-transform rounded stroke + metallic accent gradient +
tight offset shadow, single-step resample from the 4x master during the pop. No halo.

What you normally use (all new in v2):
  fit_size(text, max_w, ...)        biggest font size that fits a width (safe box = 840 px)
  break_lines(words, max_w, ...)    line-break helper: splits a caption into lines that fit
  layout_line(masters, cx, gap)     x-centres for the words of one line
  make_hook(text, ...)              the opening hook, auto-fit to 1-2 lines, visible on frame 1
  place_word(..., start_visible=)   start_visible=True = full opacity on the first frame
  accent colours: make_text_master_4x(..., style="gold") or style=("#RRGGBB","#RRGGBB","#RRGGBB")
                  (top, middle, bottom of the brand-colour gradient)

Run `python3 captions.py --demo out_dir` for a real example (a hook + 2 caption lines
rendered over a still), or read main() below. render_short.py uses these functions.
The old CURRENT-vs-NEW comparison demo lives in compare_demo() (kept for editors only).
"""
from __future__ import annotations

import math, re
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

TOOLS_DIR = Path(__file__).resolve().parent
FONTS_DIR = TOOLS_DIR.parent / "fonts"
OUT = Path("./caption_preview")
MO = OUT / "motion"
FONT_BLACK = str(FONTS_DIR / "Montserrat-Black.ttf")
FONT_VAR = str(FONTS_DIR / "Montserrat-VariableFont_wght.ttf")

# Safe box for 1080x1920 (pack section 1): x 48..888, y 288..1248
SAFE_X0, SAFE_X1, SAFE_Y0, SAFE_Y1 = 48, 888, 288, 1248
SAFE_W = SAFE_X1 - SAFE_X0          # 840
SAFE_CX = (SAFE_X0 + SAFE_X1) / 2   # 468


# Mild and common swearing only, for captions. Slurs are not masked here: mute or cut
# them in the edit. word_fixes in the cut list always win over automatic masking.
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


def mask_swear_token(text: str) -> str:
    """Mask one caption token, keeping punctuation. 'shit.' -> 's**t.'"""
    if not text:
        return text
    m = re.match(r"^(\W*)(.*?)(\W*)$", text, re.DOTALL)
    if not m:
        return text
    pre, core, post = m.groups()
    if core.lower() in _MASK_ROOTS and len(core) >= 3:
        return pre + core[0] + ("*" * (len(core) - 2)) + core[-1] + post
    return text


def mask_caption_words(words, fixes=None):
    """Apply word_fixes first (they win), then mask remaining swearing in the 'w' field."""
    fixes = fixes or {}
    out = []
    for w in words:
        item = dict(w)
        raw = item.get("w") or item.get("word") or ""
        key = raw if raw in fixes else (raw.lower() if raw.lower() in fixes else None)
        fixed = fixes[key] if key is not None else raw
        item["w"] = mask_swear_token(fixed)
        out.append(item)
    return out



FPS = 30000 / 1001
NFRAMES = 150
GRADE = ((0.9720, -0.16), (0.9764, -0.87), (0.9843, -0.25))


def load_font(size: int, weight: int = 900) -> ImageFont.FreeTypeFont:
    if weight == 900:
        return ImageFont.truetype(FONT_BLACK, size)
    f = ImageFont.truetype(FONT_VAR, size)
    f.set_variation_by_axes([weight])
    return f


def make_text_master_4x(
    text: str,
    size_1x: int,
    weight: int = 900,
    style: str = "gold",
    stroke_1x: float = 4.5,
    shadow_offset_1x: tuple[float, float] = (2.5, 4.5),
    shadow_blur_1x: float = 2.0,
    shadow_alpha: int = 175,
    ss: int = 4,
):
    """Build 4x master RGBA (fg + stroke) and ink-content bbox at 1x."""
    f = load_font(size_1x * ss, weight)
    dummy = Image.new("L", (8, 8), 0)
    dd = ImageDraw.Draw(dummy)
    b = dd.textbbox((0, 0), text, font=f)
    tw, th = b[2] - b[0], b[3] - b[1]
    ox, oy = -b[0], -b[1]

    pad_1x = int(math.ceil(stroke_1x + max(abs(shadow_offset_1x[0]), abs(shadow_offset_1x[1])) + shadow_blur_1x * 3 + 6))
    pad = pad_1x * ss
    W, H = tw + pad * 2, th + pad * 2

    mask_im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask_im).text((pad + ox, pad + oy), text, font=f, fill=255)
    mask_u8 = np.array(mask_im, dtype=np.uint8)

    inv_bin = (mask_u8 < 128).astype(np.uint8)
    dist_out = cv2.distanceTransform(inv_bin, cv2.DIST_L2, 5)
    stroke_px = stroke_1x * ss
    aa = 0.65 * ss
    stroke_alpha = np.clip((stroke_px + aa - dist_out) / (2.0 * aa), 0.0, 1.0)
    fill_alpha = mask_u8.astype(np.float32) / 255.0
    stroke_alpha = np.maximum(stroke_alpha, fill_alpha)

    in_bin = (mask_u8 >= 128).astype(np.uint8)
    dist_in = cv2.distanceTransform(in_bin, cv2.DIST_L2, 5)

    ys = np.arange(H, dtype=np.float32)[:, None]
    y_norm = np.clip((ys - pad) / max(1.0, float(th)), 0.0, 1.0)

    if isinstance(style, (tuple, list)):
        def _hex(h):
            h = h.lstrip("#"); return [int(h[i:i + 2], 16) for i in (0, 2, 4)]
        c0, c1, c2 = (_hex(c) for c in style)
        t1 = np.clip(y_norm / 0.48, 0.0, 1.0)
        t2 = np.clip((y_norm - 0.48) / 0.52, 0.0, 1.0)
        r, g, bl = [np.where(y_norm <= 0.48, c0[k] + (c1[k] - c0[k]) * t1, c1[k] + (c2[k] - c1[k]) * t2)
                    for k in range(3)]
    elif style == "gold":
        t1 = np.clip(y_norm / 0.48, 0.0, 1.0)
        t2 = np.clip((y_norm - 0.48) / 0.52, 0.0, 1.0)
        r = np.where(y_norm <= 0.48, 255.0, 255.0 + (238.0 - 255.0) * t2)
        g = np.where(y_norm <= 0.48, 236.0 + (206.0 - 236.0) * t1, 206.0 + (152.0 - 206.0) * t2)
        bl = np.where(y_norm <= 0.48, 98.0 + (16.0 - 98.0) * t1, 16.0 + (0.0 - 16.0) * t2)

        shift = max(1, int(round(1.5 * ss)))
        dist_below = np.zeros_like(dist_in)
        dist_below[:-shift, :] = dist_in[shift:, :]
        bevel_up = np.clip((dist_below - dist_in) / (1.5 * ss), 0.0, 1.0) * np.clip(1.0 - dist_in / (4.0 * ss), 0.0, 1.0)
        r = np.clip(r + bevel_up * 26.0, 0, 255)
        g = np.clip(g + bevel_up * 30.0, 0, 255)
        bl = np.clip(bl + bevel_up * 70.0, 0, 255)
    else:
        r = 255.0 - 12.0 * y_norm
        g = 255.0 - 10.0 * y_norm
        bl = 255.0 - 5.0 * y_norm

    out_rgba = np.zeros((H, W, 4), dtype=np.float32)
    sc_r, sc_g, sc_b = 11.0, 11.0, 14.0
    out_a = stroke_alpha
    denom = np.maximum(out_a, 1e-5)
    out_rgba[..., 0] = (r * fill_alpha + sc_r * (out_a - fill_alpha)) / denom
    out_rgba[..., 1] = (g * fill_alpha + sc_g * (out_a - fill_alpha)) / denom
    out_rgba[..., 2] = (bl * fill_alpha + sc_b * (out_a - fill_alpha)) / denom
    out_rgba[..., 3] = out_a * 255.0

    fg_4x = Image.fromarray(np.clip(out_rgba, 0, 255).astype(np.uint8), "RGBA")

    # Optional clean inner specular sheen mask (no outer halo!) for subtle beat pulse
    sheen_4x = None
    if style == "gold" or isinstance(style, (tuple, list)):
        sh_arr = np.zeros((H, W, 4), dtype=np.float32)
        # brighten only strictly inside fill_alpha
        sh_arr[..., 0] = 255.0
        sh_arr[..., 1] = 250.0
        sh_arr[..., 2] = 205.0
        sh_arr[..., 3] = fill_alpha * 70.0 * (1.0 - 0.5 * y_norm)
        sheen_4x = Image.fromarray(np.clip(sh_arr, 0, 255).astype(np.uint8), "RGBA")

    return {
        "fg_4x": fg_4x,
        "sheen_4x": sheen_4x,
        "w1": W // ss,
        "h1": H // ss,
        "shadow_offset": shadow_offset_1x,
        "shadow_blur": shadow_blur_1x,
        "shadow_alpha": shadow_alpha,
        "cache": {},
    }


def render_at_scale(master, scale: float = 1.0, sheen_amp: float = 0.0) -> tuple[Image.Image, tuple[float, float]]:
    """Single-step LANCZOS downsample from 4x master -> target scale + crisp offset shadow."""
    qscale = round(scale, 3)
    if qscale not in master["cache"]:
        W1 = max(1, int(round(master["w1"] * qscale)))
        H1 = max(1, int(round(master["h1"] * qscale)))
        fg = master["fg_4x"].resize((W1, H1), Image.Resampling.LANCZOS)
        fg_a = fg.split()[-1]
        sh_canvas = Image.new("RGBA", (W1, H1), (0, 0, 0, 0))
        sa = master["shadow_alpha"]
        sh_solid = Image.new("RGBA", (W1, H1), (0, 0, 0, sa))
        sh_solid.putalpha(fg_a.point(lambda a: int(a * sa / 255)))
        ox, oy = master["shadow_offset"]
        sh_canvas.paste(sh_solid, (int(round(ox * qscale)), int(round(oy * qscale))), sh_solid)
        if master["shadow_blur"] > 0:
            sh_canvas = sh_canvas.filter(ImageFilter.GaussianBlur(master["shadow_blur"] * qscale))
        base = Image.alpha_composite(sh_canvas, fg)

        sheen = None
        if master["sheen_4x"] is not None:
            sheen = master["sheen_4x"].resize((W1, H1), Image.Resampling.LANCZOS)

        # Compute tight ink bbox (alpha > 120) so spacing & center ignore drop shadow
        a_np = np.array(fg_a)
        ys, xs = np.where(a_np > 120)
        if len(xs) == 0:
            ccx, ccy, ink_w = W1 / 2.0, H1 / 2.0, W1
        else:
            x0, x1 = int(xs.min()), int(xs.max())
            y0, y1 = int(ys.min()), int(ys.max())
            ccx, ccy, ink_w = (x0 + x1) / 2.0, (y0 + y1) / 2.0, x1 - x0 + 1

        master["cache"][qscale] = (base, sheen, ccx, ccy, ink_w)

    base, sheen, ccx, ccy, ink_w = master["cache"][qscale]
    if sheen_amp > 0.01 and sheen is not None:
        base = Image.alpha_composite(base, apply_alpha(sheen, sheen_amp))
    return base, (ccx, ccy, ink_w)


def _mix_rgb(a, b, t):
    return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3))


def _parse_hex_color(h):
    h = (h or "").lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def make_option3_tag(ss: int = 4, platform: str = "TWITCH", handle: str = "yourhandle",
                     accent_hex: str | None = None) -> Image.Image:
    """Platform pill + @handle. The pill uses accent_hex when given, otherwise the pack gold."""
    if str(platform).upper() == "TWITCH":
        handle = str(handle or "").lstrip("@")      # v2.9.2: Twitch names are shown without "@"
    elif handle and not str(handle).startswith("@"):
        handle = "@" + handle
    f_pill = load_font(33 * ss, 900)
    f_hand = load_font(33 * ss, 900)
    dummy = Image.new("L", (8, 8), 0)
    dd = ImageDraw.Draw(dummy)
    bt = dd.textbbox((0, 0), platform, font=f_pill)
    tw, th = bt[2] - bt[0], bt[3] - bt[1]
    tox, toy = -bt[0], -bt[1]

    px, py = 14 * ss, 8 * ss
    pw, ph = tw + px * 2, th + py * 2
    rad = 11 * ss
    bw = int(round(1.75 * ss))

    if accent_hex:
        A = _parse_hex_color(accent_hex)
        top = _mix_rgb(A, (255, 255, 255), 0.40)
        mid = _mix_rgb(A, (255, 255, 255), 0.05)
        bot = _mix_rgb(A, (0, 0, 0), 0.22)
        border_rgb = _mix_rgb(A, (0, 0, 0), 0.38)
        hi_rgb = _mix_rgb(A, (255, 255, 255), 0.72)
    else:
        top, mid, bot = (255, 236, 96), (255, 202, 16), (236, 152, 0)
        border_rgb, hi_rgb = (158, 104, 0), (255, 248, 200)
    yy = np.linspace(0, 1, ph, dtype=np.float32)[:, None]
    t1 = np.clip(yy / 0.48, 0.0, 1.0)
    t2 = np.clip((yy - 0.48) / 0.52, 0.0, 1.0)
    r = np.where(yy <= 0.48, top[0] + (mid[0] - top[0]) * t1, mid[0] + (bot[0] - mid[0]) * t2)
    g = np.where(yy <= 0.48, top[1] + (mid[1] - top[1]) * t1, mid[1] + (bot[1] - mid[1]) * t2)
    bl = np.where(yy <= 0.48, top[2] + (mid[2] - top[2]) * t1, mid[2] + (bot[2] - mid[2]) * t2)
    grad = np.zeros((ph, pw, 4), dtype=np.uint8)
    grad[..., 0] = np.clip(r, 0, 255).astype(np.uint8)
    grad[..., 1] = np.clip(g, 0, 255).astype(np.uint8)
    grad[..., 2] = np.clip(bl, 0, 255).astype(np.uint8)
    grad[..., 3] = 255
    grad_im = Image.fromarray(grad, "RGBA")

    outer_m = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(outer_m).rounded_rectangle((0, 0, pw - 1, ph - 1), radius=rad, fill=255)
    inner_m = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(inner_m).rounded_rectangle((bw, bw, pw - 1 - bw, ph - 1 - bw), radius=max(2, rad - bw), fill=255)

    border_im = Image.new("RGBA", (pw, ph), (*border_rgb, 255))
    border_im.putalpha(outer_m)
    grad_im.putalpha(inner_m)
    pill = Image.alpha_composite(border_im, grad_im)

    hi_m = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(hi_m).rounded_rectangle((bw + ss, bw + ss, pw - 1 - bw - ss, bw + 3 * ss), radius=max(1, rad - bw), fill=90)
    hi_m = Image.composite(hi_m, Image.new("L", (pw, ph), 0), inner_m)
    hi_im = Image.new("RGBA", (pw, ph), (*hi_rgb, 255))
    hi_im.putalpha(hi_m)
    pill = Image.alpha_composite(pill, hi_im)

    ImageDraw.Draw(pill).text((px + tox, py + toy), platform, font=f_pill, fill=(17, 17, 20, 255))

    bh = dd.textbbox((0, 0), handle, font=f_hand)
    hw, hh = bh[2] - bh[0], bh[3] - bh[1]
    hox, hoy = -bh[0], -bh[1]
    h_stroke = 3.5
    hpad = int(math.ceil(h_stroke + 4)) * ss
    hW, hH = hw + hpad * 2, hh + hpad * 2
    hm = Image.new("L", (hW, hH), 0)
    ImageDraw.Draw(hm).text((hpad + hox, hpad + hoy), handle, font=f_hand, fill=255)
    hm_u8 = np.array(hm, dtype=np.uint8)
    dist_out = cv2.distanceTransform((hm_u8 < 128).astype(np.uint8), cv2.DIST_L2, 5)
    aa = 0.65 * ss
    sa = np.clip((h_stroke * ss + aa - dist_out) / (2.0 * aa), 0.0, 1.0)
    fa = hm_u8.astype(np.float32) / 255.0
    sa = np.maximum(sa, fa)
    hr = np.zeros((hH, hW, 4), dtype=np.float32)
    denom = np.maximum(sa, 1e-5)
    hr[..., 0] = (255.0 * fa + 11.0 * (sa - fa)) / denom
    hr[..., 1] = (255.0 * fa + 11.0 * (sa - fa)) / denom
    hr[..., 2] = (255.0 * fa + 14.0 * (sa - fa)) / denom
    hr[..., 3] = sa * 255.0
    handle = Image.fromarray(np.clip(hr, 0, 255).astype(np.uint8), "RGBA")

    gap = 10 * ss
    cw = pw + gap + hW - hpad + 8 * ss
    ch = max(ph, hH) + 8 * ss
    comb = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    comb.alpha_composite(pill, (4 * ss, (ch - ph) // 2))
    comb.alpha_composite(handle, (4 * ss + pw + gap - hpad, (ch - hH) // 2))

    rot = comb.rotate(-4.0, resample=Image.Resampling.BICUBIC, expand=True)
    pad1 = 10
    w1 = max(1, int(round(rot.width / ss))) + pad1 * 2
    h1 = max(1, int(round(rot.height / ss))) + pad1 * 2
    down = rot.resize((w1 - pad1 * 2, h1 - pad1 * 2), Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (w1, h1), (0, 0, 0, 0))
    sh = Image.new("RGBA", (w1, h1), (0, 0, 0, 0))
    da = down.split()[-1]
    sh_solid = Image.new("RGBA", down.size, (0, 0, 0, 150))
    sh_solid.putalpha(da.point(lambda a: int(a * 150 / 255)))
    sh.paste(sh_solid, (pad1 + 2, pad1 + 4), sh_solid)
    sh = sh.filter(ImageFilter.GaussianBlur(2.2))
    canvas = Image.alpha_composite(sh, canvas)
    canvas.alpha_composite(down, (pad1, pad1))
    return canvas


def apply_alpha(im: Image.Image, a: float) -> Image.Image:
    if a >= 0.999:
        return im
    if a <= 0.001:
        return Image.new("RGBA", im.size, (0, 0, 0, 0))
    out = im.copy()
    ch = list(out.split())
    ch[3] = ch[3].point(lambda v, k=a: int(v * k))
    return Image.merge("RGBA", ch)


def overshoot_scale(dt: float, dur: float = 0.13, peak: float = 1.12, start: float = 0.88) -> float:
    if dt < 0:
        return 0.0
    if dt >= dur:
        return 1.0
    u = dt / dur
    if u < 0.38:
        e = u / 0.38
        e = 1 - (1 - e) * (1 - e)
        return start + (peak - start) * e
    e = (u - 0.38) / 0.62
    e = e * e * (3 - 2 * e)
    return peak + (1.0 - peak) * e


def fade_in(dt: float, dur: float = 0.08) -> float:
    if dt < 0:
        return 0.0
    if dt >= dur:
        return 1.0
    u = dt / dur
    return u * u * (3 - 2 * u)


def fade_out(t: float, t_end: float, dur: float = 0.14) -> float:
    if t >= t_end:
        return 0.0
    if t <= t_end - dur:
        return 1.0
    u = (t_end - t) / dur
    return u * u * (3 - 2 * u)


def breathe(t: float, t0: float, t1: float, period: float = 1.25, amp: float = 0.65) -> float:
    if t < t0 or t > t1:
        return 0.0
    mid = (t0 + t1) / 2
    half = (t1 - t0) / 2
    env = math.cos((t - mid) / half * math.pi / 2)
    env = max(0.0, env) ** 1.2
    return env * amp * (0.5 + 0.5 * math.sin(2 * math.pi * (t - t0) / period))


def color_match_crop(vod_im: Image.Image, left_top: Image.Image) -> Image.Image:
    arr = np.array(vod_im, dtype=np.float32)
    out = np.empty_like(arr)
    for c, (a, b) in enumerate(GRADE):
        out[..., c] = np.clip(a * arr[..., c] + b, 0, 255)
    return Image.fromarray(out.astype(np.uint8), "RGB")


def build_right_bg(left: Image.Image, vod1450: Image.Image) -> Image.Image:
    matched = color_match_crop(vod1450, left.crop((0, 0, 1080, 1450)))
    canvas = Image.new("RGBA", (1080, 1920), (0, 0, 0, 255))
    canvas.paste(matched, (0, 0))
    canvas.paste(left.crop((0, 1450, 1080, 1920)), (0, 1450))
    return canvas


def place_word(base: Image.Image, master, cx: float, cy: float, t: float, t_appear: float, t_end: float,
               *, pop: bool = False, peak: float = 1.12, pop_dur: float = 0.13, fade_dur: float = 0.08,
               sheen_amp: float = 0.0, sheen_t0: float | None = None, sheen_t1: float | None = None,
               start_visible: bool = False):
    """Composite one word. start_visible=True skips the fade-in and pop, so the word is
    fully visible on the very first frame (use it for the hook at t=0)."""
    if t_appear is None or t < t_appear - 0.001 or t >= t_end:
        return
    if start_visible:
        fade_dur = 0.0
        pop = False
    a = (1.0 if fade_dur <= 0 else fade_in(t - t_appear, fade_dur)) * fade_out(t, t_end, 0.14)
    if a <= 0:
        return
    sc = 1.0
    if pop:
        sc = overshoot_scale(t - t_appear, dur=pop_dur, peak=peak, start=0.88)
        if sc <= 0:
            return
    sh = 0.0
    if sheen_amp:
        sh = breathe(t, sheen_t0 or t_appear, sheen_t1 or t_end, amp=sheen_amp)
    im, (ccx, ccy, _) = render_at_scale(master, scale=sc, sheen_amp=sh)
    im = apply_alpha(im, a)
    base.alpha_composite(im, (int(round(cx - ccx)), int(round(cy - ccy))))


def compare_demo():
    """Old editor-only CURRENT vs NEW comparison (hard-wired example). Not a template."""
    print("pre-building 4x masters...")
    L1a = make_text_master_4x("Pretty sure this", 64, 800, "white", stroke_1x=3.8)
    L1b = make_text_master_4x("is how you get", 64, 800, "white", stroke_1x=3.8)

    L2_free = make_text_master_4x("FREE CARS", 120, 900, "gold", stroke_1x=4.5)
    L2_in = make_text_master_4x("in", 62, 800, "white", stroke_1x=3.8)
    L2_grand = make_text_master_4x("Grand", 62, 800, "white", stroke_1x=3.8)
    L2_theft = make_text_master_4x("Theft", 62, 800, "white", stroke_1x=3.8)
    L2_auto = make_text_master_4x("Auto.", 62, 800, "white", stroke_1x=3.8)

    L3_yo = make_text_master_4x("Yo,", 64, 800, "white", stroke_1x=3.8)
    L3_clip = make_text_master_4x("CLIP", 104, 900, "gold", stroke_1x=4.2)
    L3_that = make_text_master_4x("THAT.", 64, 800, "white", stroke_1x=3.8)

    L4_how = make_text_master_4x("How", 64, 800, "white", stroke_1x=3.8)
    L4_to = make_text_master_4x("to", 64, 800, "white", stroke_1x=3.8)
    L4_get = make_text_master_4x("get", 64, 800, "white", stroke_1x=3.8)
    L4_free = make_text_master_4x("FREE CARS", 104, 900, "gold", stroke_1x=4.2)
    L4_in = make_text_master_4x("in GTA.", 64, 800, "white", stroke_1x=3.8)

    tag = make_option3_tag(ss=4)
    TAG_XY = (46, 305)

    def line_layout(masters, gap=18):
        widths = []
        for m in masters:
            _, (_, _, w) = render_at_scale(m, 1.0)
            widths.append(w)
        total = sum(widths) + gap * (len(widths) - 1)
        xs = []
        x = 0.0
        for w in widths:
            xs.append(x + w / 2.0)
            x += w + gap
        return total, xs

    conn_w, conn_cx = line_layout([L2_in, L2_grand, L2_theft, L2_auto], gap=20)
    l3_w, l3_cx = line_layout([L3_yo, L3_clip, L3_that], gap=18)
    l4a_w, l4a_cx = line_layout([L4_how, L4_to, L4_get], gap=16)
    print(f"line widths: conn={conn_w:.0f}, l3={l3_w:.0f}, l4a={l4a_w:.0f}")

    out_dir = MO / "opt3_sbs_png"
    out_dir.mkdir(parents=True, exist_ok=True)

    CAN_W, CAN_H = 1920, 1080
    LABEL_H = 64
    panel_h = CAN_H - LABEL_H - 16
    panel_w = int(round(panel_h * 9 / 16))
    left_x = (960 - panel_w) // 2
    right_x = 960 + (960 - panel_w) // 2
    panel_y = LABEL_H
    lab_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
    canvas_bg = (16, 16, 18)

    CX = 540
    Y_L1A, Y_L1B = 495, 575
    Y_FREE = 520
    Y_CONN = 625
    Y_L3 = 555
    Y_L4A, Y_L4F, Y_L4I = 468, 568, 662

    print("rendering frames...")
    for n in range(NFRAMES):
        t = n / FPS
        left = Image.open(MO / "left_png" / f"{n:04d}.png").convert("RGB")
        vod = Image.open(MO / "vod_png" / f"{n:04d}.png").convert("RGB")
        right = build_right_bg(left, vod)

        # Line 1
        a1 = fade_out(t, 0.52, 0.14)
        if a1 > 0:
            for m, y in ((L1a, Y_L1A), (L1b, Y_L1B)):
                im, (ccx, ccy, _) = render_at_scale(m, 1.0)
                im = apply_alpha(im, a1)
                right.alpha_composite(im, (int(round(CX - ccx)), int(round(y - ccy))))

        # Line 2: FREE CARS + connectors
        place_word(right, L2_free, CX, Y_FREE, t,
                   0.50, 2.22, pop=True, peak=1.12, pop_dur=0.13,
                   sheen_amp=0.80, sheen_t0=0.66, sheen_t1=2.00)

        conn_origin = CX - conn_w / 2.0
        for m, appear, cx_local in (
            (L2_in, 1.04, conn_cx[0]),
            (L2_grand, 1.26, conn_cx[1]),
            (L2_theft, 1.42, conn_cx[2]),
            (L2_auto, 1.58, conn_cx[3]),
        ):
            place_word(right, m, conn_origin + cx_local, Y_CONN, t,
                       appear, 2.22, pop=False, fade_dur=0.08)

        # Line 3: Yo, CLIP THAT.
        l3_origin = CX - l3_w / 2.0
        place_word(right, L3_yo, l3_origin + l3_cx[0], Y_L3, t,
                   2.22, 3.78, pop=False, fade_dur=0.08)
        place_word(right, L3_clip, l3_origin + l3_cx[1], Y_L3, t,
                   2.74, 3.78, pop=True, peak=1.10, pop_dur=0.12,
                   sheen_amp=0.45, sheen_t0=2.88, sheen_t1=3.55)
        place_word(right, L3_that, l3_origin + l3_cx[2], Y_L3, t,
                   2.90, 3.78, pop=False, fade_dur=0.08)

        # Line 4: How to get FREE CARS in GTA.
        l4_origin = CX - l4a_w / 2.0
        place_word(right, L4_how, l4_origin + l4a_cx[0], Y_L4A, t,
                   3.68, 5.10, pop=False, fade_dur=0.08)
        place_word(right, L4_to, l4_origin + l4a_cx[1], Y_L4A, t,
                   3.86, 5.10, pop=False, fade_dur=0.08)
        place_word(right, L4_get, l4_origin + l4a_cx[2], Y_L4A, t,
                   4.02, 5.10, pop=False, fade_dur=0.08)
        place_word(right, L4_free, CX, Y_L4F, t,
                   4.18, 5.10, pop=True, peak=1.08, pop_dur=0.13,
                   sheen_amp=0.35, sheen_t0=4.35, sheen_t1=5.00)
        place_word(right, L4_in, CX, Y_L4I, t,
                   4.80, 5.10, pop=False, fade_dur=0.08)

        # Tag
        tag_a = fade_out(t, 3.68, 0.16)
        if tag_a > 0:
            right.alpha_composite(apply_alpha(tag, tag_a), TAG_XY)

        canvas = Image.new("RGB", (CAN_W, CAN_H), canvas_bg)
        lp = left.resize((panel_w, panel_h), Image.Resampling.LANCZOS)
        rp = right.convert("RGB").resize((panel_w, panel_h), Image.Resampling.LANCZOS)
        canvas.paste(lp, (left_x, panel_y))
        canvas.paste(rp, (right_x, panel_y))

        d = ImageDraw.Draw(canvas)
        for px, label in ((left_x, "CURRENT"), (right_x, "NEW")):
            bb = d.textbbox((0, 0), label, font=lab_font)
            tw = bb[2] - bb[0]
            d.text((px + (panel_w - tw) // 2, 18), label, font=lab_font, fill=(230, 230, 230))

        canvas.save(out_dir / f"{n:04d}.png")
        if n % 25 == 0 or n == NFRAMES - 1:
            print(f"  frame {n+1}/{NFRAMES} t={t:.2f}s")

    print("done frames", NFRAMES)


# ---------------------------------------------------------------------------
# v2 helpers: sizing, line breaks, layout, hook
# ---------------------------------------------------------------------------
_W_CACHE: dict = {}


def text_width(text: str, size: int, weight: int = 900, stroke_1x: float = 4.5) -> float:
    """Ink width in px at 1x, including the outline (fast: no 4x render)."""
    key = (text, size, weight)
    if key not in _W_CACHE:
        f = load_font(size, weight)
        b = ImageDraw.Draw(Image.new("L", (8, 8))).textbbox((0, 0), text, font=f)
        _W_CACHE[key] = (b[2] - b[0]) + 2 * stroke_1x
    return _W_CACHE[key]


def fit_size(text: str, max_w: float = SAFE_W, max_size: int = 120, min_size: int = 56,
             weight: int = 900) -> int:
    """Largest font size (<= max_size) at which text fits max_w. Returns min_size if nothing fits
    (then break the line with break_lines instead)."""
    for size in range(max_size, min_size - 1, -2):
        if text_width(text, size, weight) <= max_w:
            return size
    return min_size


def display_text(it):
    """The exact string that will be painted: punch words are uppercase, others as written."""
    w = it["w"] if isinstance(it, dict) else str(it)
    punch = bool(it.get("punch")) if isinstance(it, dict) else False
    return w.upper() if punch else w


def default_sizes(it):
    return (100, 900) if it.get("punch") else (62, 800)


def item_width(it, sizes=None, gap=18):
    sizes = sizes or default_sizes
    sz, wt = sizes(it)
    return text_width(display_text(it), sz, wt)


def line_width(items, sizes=None, gap=18):
    if not items:
        return 0.0
    return sum(item_width(it, sizes) for it in items) + gap * (len(items) - 1)


def row_in_safe(width, cx=SAFE_CX, pad=0.0):
    """True if a row of this ink width, centred on cx, stays inside the 48-888 safe box."""
    left = cx - width / 2.0 - pad
    right = cx + width / 2.0 + pad
    return left >= SAFE_X0 - 0.01 and right <= SAFE_X1 + 0.01


def break_lines(words, max_w: float = SAFE_W, sizes=None, gap: int = 18, max_lines: int | None = None):
    """Line-break helper. words: list of str (or dicts with "w" and optional "punch").
    Width is measured on the same case and size that get drawn (punch = uppercase, size 100).
    Returns a list of lines, each a list of the same items, every line <= max_w wide."""
    items = [w if isinstance(w, dict) else {"w": w} for w in words]
    if sizes is None:
        sizes = default_sizes
    lines, cur, cur_w = [], [], 0.0
    for it in items:
        w = item_width(it, sizes)
        add = w if not cur else gap + w
        if cur and cur_w + add > max_w:
            lines.append(cur); cur, cur_w = [it], w
        else:
            cur.append(it); cur_w += add
    if cur:
        lines.append(cur)
    # don't leave a single orphan word on the last line when the previous line can spare one
    if len(lines) >= 2 and len(lines[-1]) == 1 and len(lines[-2]) >= 3:
        moved = lines[-2].pop()
        trial = [moved] + lines[-1]
        if line_width(lines[-2], sizes, gap) <= max_w and line_width(trial, sizes, gap) <= max_w:
            lines[-1] = trial
        else:
            lines[-2].append(moved)
    if max_lines and len(lines) > max_lines:
        raise ValueError(f"caption needs {len(lines)} lines (max {max_lines}); shorten it or lower the sizes")
    # A single word can still be wider than max_w at the default punch size.
    # Do not crash: the renderer shrinks that word. Never walk a later word onto this line.
    return lines


def layout_line(masters, cx: float = SAFE_CX, gap: int = 18):
    """x-centres for a row of word masters so the row is centred on cx.
    Returns (row_width, [centre_x for each word])."""
    widths = [render_at_scale(m, 1.0)[1][2] for m in masters]
    total = sum(widths) + gap * (len(widths) - 1)
    x = cx - total / 2.0
    centres = []
    for w in widths:
        centres.append(x + w / 2.0)
        x += w + gap
    return total, centres


def make_hook(text: str, style="gold", max_w: float = SAFE_W, max_size: int = 120,
              min_one_line: int = 88, line_gap: int = 10):
    """Build the opening hook as 1 or 2 auto-fitted lines. Returns list of (master, height).
    One line if it fits at >= min_one_line px, else split into two balanced lines."""
    words = text.split()
    size = fit_size(text, max_w, max_size)
    if text_width(text, size) <= max_w and size >= min_one_line or len(words) == 1:
        rows = [text]
    else:
        best = None
        for k in range(1, len(words)):
            a, b = " ".join(words[:k]), " ".join(words[k:])
            sc = max(text_width(a, 100), text_width(b, 100))
            if best is None or sc < best[0]:
                best = (sc, [a, b])
        rows = best[1]
        size = min(fit_size(r, max_w, max_size) for r in rows)
    return [make_text_master_4x(r, size, 900, style, stroke_1x=4.5 if size >= 90 else 4.0) for r in rows]


def draw_hook(frame: Image.Image, hook_masters, t: float, t_end: float, cy: float = 420,
              cx: float = SAFE_CX, line_gap: int = 8):
    """Draw the hook centred around cy. Fully visible on frame 1 (t=0); fades out at t_end."""
    hs = [render_at_scale(m, 1.0)[0].size[1] * 0.62 for m in hook_masters]
    total = sum(hs) + line_gap * (len(hs) - 1)
    y = cy - total / 2.0
    for m, h in zip(hook_masters, hs):
        place_word(frame, m, cx, y + h / 2.0, t, 0.0, t_end, start_visible=True)
        y += h + line_gap


def main():
    """Real example: renders a hook + two word-by-word caption lines over a still frame
    into OUT_DIR (frames 0, 5, 30, 60). Use it to check the look before a full render."""
    import argparse
    ap = argparse.ArgumentParser(description="caption demo")
    ap.add_argument("--demo", default="caption_demo", help="output folder")
    ap.add_argument("--still", help="optional 1080x1920 background image")
    a = ap.parse_args()
    out = Path(a.demo); out.mkdir(parents=True, exist_ok=True)
    bg = (Image.open(a.still).convert("RGBA").resize((1080, 1920)) if a.still
          else Image.new("RGBA", (1080, 1920), (40, 60, 70, 255)))
    hook = make_hook("EVERY CAR I TOUCH FLIPS OVER")
    caption = [{"w": "I'm"}, {"w": "flipping"}, {"w": "EVERY", "punch": True}, {"w": "CAR", "punch": True},
               {"w": "I"}, {"w": "get"}, {"w": "in"}]
    t0 = 1.0
    for i, it in enumerate(caption):
        it["t"] = t0 + i * 0.25
    lines = break_lines(caption)
    masters = [[make_text_master_4x(it["w"], 100 if it.get("punch") else 62, 900 if it.get("punch") else 800,
                                    "gold" if it.get("punch") else "white",
                                    stroke_1x=4.5 if it.get("punch") else 3.8) for it in ln] for ln in lines]
    for fi in (0, 5, 30, 60):
        t = fi / 30.0
        fr = bg.copy()
        draw_hook(fr, hook, t, t_end=0.9)
        y = 1020
        for ln, ms in zip(lines, masters):
            _, xs = layout_line(ms)
            for it, m, x in zip(ln, ms, xs):
                place_word(fr, m, x, y, t, it["t"], 4.0, pop=bool(it.get("punch")))
            y += 105
        fr.convert("RGB").save(out / f"frame_{fi:03d}.png")
    print(f"wrote {out}/frame_000.png ... (hook is visible on frame 0)")


if __name__ == "__main__":
    main()
