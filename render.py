"""
render.py — "Как АНБ сломало половину VPN мира" shorts (1080x1920, ~59.5 s).

Pipeline:
  edge-tts -> voice_final.mp3 (~59.34 s after atempo=1.13)
  render.py -> frames/frame_*.png (30 fps)
  ffmpeg -> output.mp4

This file renders all frames. Scenes are driven by a list of (start, end, fn, accent)
tuples. Subtitle blocks are timed from voice.vtt (divided by 1.13 because we sped
the voice up after generation).

Run:
    python3 render.py
"""
import math
import os
import random
from multiprocessing import Pool, cpu_count

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ============================================================================
# Constants
# ============================================================================

W, H = 1080, 1920
FPS = 30
DURATION = 62.5
TOTAL_FRAMES = int(DURATION * FPS)

FONTS_DIR = "fonts"
F_BLACK = os.path.join(FONTS_DIR, "Montserrat-Black.ttf")
F_XBOLD = os.path.join(FONTS_DIR, "Montserrat-ExtraBold.ttf")
F_BOLD = os.path.join(FONTS_DIR, "Montserrat-Bold.ttf")

# Color palette ---------------------------------------------------------------
BG_DEEP = (10, 14, 22)
BG_DARK = (16, 20, 30)
BG_DARK_RED = (28, 8, 14)
BG_DARK_GREEN = (8, 22, 16)
BG_DARK_VIOLET = (20, 10, 28)

ACCENT_CYAN = (78, 220, 255)
ACCENT_BLUE = (76, 150, 255)
ACCENT_RED = (255, 70, 70)
ACCENT_ORANGE = (255, 150, 60)
ACCENT_YELLOW = (255, 220, 60)
ACCENT_GREEN = (90, 230, 130)
ACCENT_VIOLET = (200, 120, 255)
ACCENT_WHITE = (235, 240, 245)
ACCENT_GRAY = (130, 140, 160)

# ============================================================================
# Helpers
# ============================================================================

def clamp01(x):
    return max(0.0, min(1.0, x))


def lerp(a, b, t):
    return a + (b - a) * t


def ease_out_cubic(t):
    return 1 - (1 - t) ** 3


def ease_in_cubic(t):
    return t ** 3


def ease_out_back(t, s=1.7):
    t -= 1
    return 1 + t * t * ((s + 1) * t + s)


def ease_in_out(t):
    return 0.5 - 0.5 * math.cos(math.pi * t)


# Font caching ---------------------------------------------------------------
_font_cache = {}

def get_font(path, size):
    key = (path, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(path, size)
    return _font_cache[key]


def sized_font(path, text, target_size, max_w):
    f = get_font(path, target_size)
    tmp = Image.new("RGB", (1, 1))
    bbox = ImageDraw.Draw(tmp).textbbox((0, 0), text, font=f)
    if bbox[2] - bbox[0] <= max_w:
        return f
    # binary-search the largest size that fits.
    lo, hi = 20, target_size
    while lo < hi:
        mid = (lo + hi + 1) // 2
        f = get_font(path, mid)
        bbox = ImageDraw.Draw(tmp).textbbox((0, 0), text, font=f)
        if bbox[2] - bbox[0] <= max_w:
            lo = mid
        else:
            hi = mid - 1
    return get_font(path, lo)


def draw_centered_text(img, text, font, y, fill=(255, 255, 255), x_offset=0,
                       stroke=0, stroke_fill=None):
    d = ImageDraw.Draw(img)
    bbox = d.textbbox((0, 0), text, font=font)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    x = (W - w) // 2 - bbox[0] + x_offset
    yy = y - h // 2 - bbox[1]
    if stroke and stroke_fill:
        d.text((x, yy), text, font=font, fill=fill,
               stroke_width=stroke, stroke_fill=stroke_fill)
    else:
        d.text((x, yy), text, font=font, fill=fill)


def make_bg(t, accent, base=BG_DEEP):
    """Background with subtle vignette + animated grain feel."""
    img = Image.new("RGBA", (W, H), base + (255,))
    # Radial vignette toward edges, slight accent glow at top.
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    # Top glow
    for i, alpha in enumerate(range(0, 90, 8)):
        r = 600 + i * 50
        cy = -150
        od.ellipse([W//2 - r, cy - r, W//2 + r, cy + r],
                   fill=accent + (max(2, 12 - i),))
    overlay = overlay.filter(ImageFilter.GaussianBlur(40))
    img = Image.alpha_composite(img, overlay)
    # Subtle scanline noise via XOR pattern (cheap).
    return img


def add_hex_grid(img, t, accent, alpha=22):
    """Tiny hex dots, slowly drifting."""
    d = ImageDraw.Draw(img, "RGBA")
    spacing = 60
    offset = int((t * 8) % spacing)
    for y in range(-spacing, H + spacing, spacing):
        for x in range(-spacing, W + spacing, spacing):
            xx = x + offset
            yy = y + (offset if (x // spacing) % 2 else 0)
            r = 1.5
            d.ellipse([xx - r, yy - r, xx + r, yy + r],
                      fill=accent + (alpha,))
    return img


def add_scanlines(img, alpha=18):
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(0, H, 3):
        d.line([(0, y), (W, y)], fill=(0, 0, 0, alpha))
    return img


def add_grain(img, t, intensity=12):
    """Cheap noise via tiny dots."""
    rng = random.Random(int(t * 1000))
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for _ in range(280):
        x = rng.randint(0, W - 1)
        y = rng.randint(0, H - 1)
        v = rng.randint(180, 255)
        a = rng.randint(8, intensity)
        od.point((x, y), fill=(v, v, v, a))
    return Image.alpha_composite(img, overlay)


def rgb_shift(img, dx, dy, opacity=1.0):
    rgb = img.convert("RGB")
    r, g, b = rgb.split()
    sr = Image.new("L", img.size, 0); sr.paste(r, (dx, dy))
    sg = Image.new("L", img.size, 0); sg.paste(g, (-dx // 2, -dy // 2))
    sb = Image.new("L", img.size, 0); sb.paste(b, (0, 0))
    shifted = Image.merge("RGB", (sr, sg, sb))
    out = Image.blend(rgb, shifted, opacity)
    return out.convert("RGBA")


def color_flash(img, color, intensity=1.0):
    overlay = Image.new("RGBA", img.size, color + (int(220 * intensity),))
    return Image.alpha_composite(img.convert("RGBA"), overlay)


def black_flash(img, intensity=1.0):
    return color_flash(img, (0, 0, 0), intensity)


# ============================================================================
# Icons (drawn from primitives)
# ============================================================================

def shield_icon(d, cx, cy, size, color, alpha=255):
    if size < 8:
        return
    pts = [
        (cx, cy - size),
        (cx + size * .85, cy - size * .6),
        (cx + size * .85, cy + size * .25),
        (cx, cy + size),
        (cx - size * .85, cy + size * .25),
        (cx - size * .85, cy - size * .6),
    ]
    d.polygon(pts, fill=color + (alpha,))


def lock_icon(d, cx, cy, size, color, alpha=255, broken=False, open_amount=0):
    if size < 12:
        return
    body_w = int(size * 1.4)
    body_h = int(size * 1.1)
    bx = cx - body_w // 2
    by = cy - body_h // 4
    d.rounded_rectangle([bx, by, bx + body_w, by + body_h],
                        radius=int(size * 0.18), fill=color + (alpha,))
    # Shackle (arc as polygon)
    arc_r = int(size * 0.5)
    arc_cx, arc_cy = cx, by - 5
    if open_amount:
        arc_cx += int(arc_r * open_amount * 0.6)
    d.arc([arc_cx - arc_r, arc_cy - arc_r, arc_cx + arc_r, arc_cy + arc_r],
          start=180, end=360,
          fill=color + (alpha,), width=int(size * 0.15))
    if broken:
        # crack — zigzag of bg color across body
        bg = (10, 14, 22, 255)
        pts = []
        for i in range(7):
            xi = bx + 8 + i * (body_w - 16) // 6
            yi = by + body_h // 2 + (10 if i % 2 == 0 else -10)
            pts.append((xi, yi))
        for i in range(len(pts) - 1):
            d.line([pts[i], pts[i + 1]], fill=bg, width=6)


def folder_icon(d, cx, cy, size, color, alpha=255, papers_out=0):
    """Folder with optional papers spilling out (papers_out: 0..1)."""
    if size < 10:
        return
    fw, fh = int(size * 2.2), int(size * 1.6)
    fx, fy = cx - fw // 2, cy - fh // 2
    tab_h = int(size * 0.3)
    d.polygon(
        [(fx, fy + tab_h),
         (fx + fw * 0.42, fy + tab_h),
         (fx + fw * 0.50, fy),
         (fx + fw, fy),
         (fx + fw, fy + fh),
         (fx, fy + fh)],
        fill=color + (alpha,),
    )
    # papers (white) flying out the top
    if papers_out > 0:
        for i in range(4):
            p = papers_out
            offx = int(lerp(-fw * 0.2, -fw * 0.4 + i * fw * 0.25, p))
            offy = int(lerp(0, -size * 1.4 - i * 30, p))
            pw, ph = int(size * 0.55), int(size * 0.75)
            px, py = fx + fw // 2 + offx, fy + offy
            angle = (i - 1.5) * 8 * p
            # crude rotation by drawing as polygon
            corners = [(px, py), (px + pw, py), (px + pw, py + ph), (px, py + ph)]
            cx2, cy2 = px + pw // 2, py + ph // 2
            ang = math.radians(angle)
            rotated = []
            for (xx, yy) in corners:
                dx, dy = xx - cx2, yy - cy2
                rx = dx * math.cos(ang) - dy * math.sin(ang) + cx2
                ry = dx * math.sin(ang) + dy * math.cos(ang) + cy2
                rotated.append((rx, ry))
            d.polygon(rotated, fill=(235, 235, 240, int(alpha * 0.95)))
            # text lines on paper
            for li in range(3):
                line_y = py + 12 + li * 16
                d.line([(px + 8, line_y), (px + pw - 8, line_y)],
                       fill=(120, 120, 130, int(alpha * 0.7)), width=2)


def money_icon(d, cx, cy, size, color, alpha=255):
    if size < 8:
        return
    # circle with $ sign
    r = size
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (alpha,))
    d.ellipse([cx - r, cy - r, cx + r, cy + r],
              outline=(255, 255, 255, alpha), width=4)


def eye_icon(d, cx, cy, size, color, alpha=255, pupil_color=ACCENT_RED):
    if size < 12:
        return
    # almond eye
    rw, rh = int(size * 1.6), int(size * 0.9)
    d.ellipse([cx - rw, cy - rh, cx + rw, cy + rh], fill=(245, 245, 250, alpha))
    d.ellipse([cx - rw, cy - rh, cx + rw, cy + rh],
              outline=color + (alpha,), width=5)
    pr = int(size * 0.55)
    d.ellipse([cx - pr, cy - pr, cx + pr, cy + pr], fill=pupil_color + (alpha,))
    pr2 = int(size * 0.22)
    d.ellipse([cx - pr2, cy - pr2, cx + pr2, cy + pr2],
              fill=(0, 0, 0, alpha))


def bug_icon(d, cx, cy, size, color, alpha=255):
    if size < 10:
        return
    # Body
    r = size
    d.ellipse([cx - r, cy - r * 0.8, cx + r, cy + r * 0.8],
              fill=color + (alpha,))
    # head
    d.ellipse([cx - r * 0.4, cy - r * 1.25, cx + r * 0.4, cy - r * 0.6],
              fill=color + (alpha,))
    # legs
    for i in range(3):
        ly = cy - r * 0.5 + i * r * 0.5
        d.line([(cx - r, ly), (cx - r * 1.7, ly + r * 0.2 * (i - 1))],
               fill=color + (alpha,), width=4)
        d.line([(cx + r, ly), (cx + r * 1.7, ly + r * 0.2 * (i - 1))],
               fill=color + (alpha,), width=4)
    # antennae
    d.line([(cx - r * 0.25, cy - r * 1.2), (cx - r * 0.7, cy - r * 1.7)],
           fill=color + (alpha,), width=4)
    d.line([(cx + r * 0.25, cy - r * 1.2), (cx + r * 0.7, cy - r * 1.7)],
           fill=color + (alpha,), width=4)


def person_icon(d, cx, cy, size, color, alpha=255):
    if size < 20:
        return
    # head
    hr = int(size * 0.35)
    d.ellipse([cx - hr, int(cy - size - hr * 0.2), cx + hr, int(cy - size + hr * 1.8)],
              fill=color + (alpha,))
    # body (rounded rect with broad shoulders)
    bw, bh = int(size * 1.4), int(size * 1.4)
    bx = cx - bw // 2
    by = int(cy - size + hr * 1.8) + 6
    d.rounded_rectangle([bx, by, bx + bw, by + bh],
                        radius=int(size * 0.3), fill=color + (alpha,))


def laptop_icon(d, cx, cy, size, color, alpha=255):
    if size < 20:
        return
    sw, sh = int(size * 2.2), int(size * 1.3)
    sx, sy = cx - sw // 2, cy - sh // 2
    pad = max(3, int(size * 0.10))
    d.rounded_rectangle([sx, sy, sx + sw, sy + sh],
                        radius=12, fill=(35, 40, 55, alpha))
    if sw - 2 * pad > 2 and sh - 2 * pad > 2:
        d.rounded_rectangle([sx + pad, sy + pad, sx + sw - pad, sy + sh - pad],
                            radius=6, fill=color + (alpha,))
    # base
    bw = int(size * 2.6)
    bx = cx - bw // 2
    by = sy + sh + 4
    d.polygon([(bx, by), (bx + bw, by),
               (bx + bw - 20, by + 16), (bx + 20, by + 16)],
              fill=(60, 65, 80, alpha))


def tombstone_icon(d, cx, cy, size, color, alpha=255, text="RIP"):
    sw, sh = int(size * 1.8), int(size * 2.2)
    sx, sy = cx - sw // 2, cy - sh // 2
    # rounded top half via arc + rect
    d.rounded_rectangle([sx, sy, sx + sw, sy + sh],
                        radius=sw // 3, fill=color + (alpha,))
    d.rectangle([sx, sy + sh // 3, sx + sw, sy + sh],
                fill=color + (alpha,))
    # Cross outline cut-out (drawn darker)
    pass


def code_block(d, cx, cy, w, h, color, alpha=255, density=10, seed=42):
    rng = random.Random(seed)
    lh = max(8, h // density)
    margin = 2
    for i in range(density):
        indent = rng.choice([0, 0.05, 0.1, 0.15]) * w
        width = rng.uniform(0.25, 0.95) * (w - indent)
        y = cy - h // 2 + i * lh
        d.rounded_rectangle(
            [cx - w // 2 + indent, y, cx - w // 2 + indent + width, y + lh - margin],
            radius=4, fill=color + (alpha,),
        )


def open_book(d, cx, cy, size, color, alpha=255):
    """Open book — two pages forming a V."""
    if size < 20:
        return
    pw, ph = int(size * 1.4), int(size * 1.6)
    # left page
    d.polygon(
        [(cx, cy - ph // 2), (cx - pw, cy - ph // 2 + 20),
         (cx - pw, cy + ph // 2 + 20), (cx, cy + ph // 2)],
        fill=(245, 245, 250, alpha),
    )
    d.polygon(
        [(cx, cy - ph // 2), (cx + pw, cy - ph // 2 + 20),
         (cx + pw, cy + ph // 2 + 20), (cx, cy + ph // 2)],
        fill=(245, 245, 250, alpha),
    )
    # lines
    for side in (-1, 1):
        for i in range(6):
            ly = cy - ph // 2 + 30 + i * (ph - 20) // 7
            ax = cx + side * 12
            bx = cx + side * pw - side * 12
            d.line([(ax, ly + 10 if side > 0 else ly + 8),
                    (bx, ly + 15 + i * 2)],
                   fill=color + (alpha,), width=3)


def tux_icon(d, cx, cy, size, alpha=255):
    """Crude Linux penguin."""
    if size < 20:
        return
    # body
    bw, bh = int(size * 0.9), int(size * 1.25)
    d.ellipse([cx - bw, cy - bh * 0.7, cx + bw, cy + bh],
              fill=(20, 20, 25, alpha))
    # belly
    d.ellipse([cx - bw * 0.6, cy - bh * 0.3, cx + bw * 0.6, cy + bh * 0.95],
              fill=(245, 245, 245, alpha))
    # eyes
    d.ellipse([cx - bw * 0.35, cy - bh * 0.55, cx - bw * 0.05, cy - bh * 0.25],
              fill=(245, 245, 245, alpha))
    d.ellipse([cx + bw * 0.05, cy - bh * 0.55, cx + bw * 0.35, cy - bh * 0.25],
              fill=(245, 245, 245, alpha))
    d.ellipse([cx - bw * 0.22, cy - bh * 0.45, cx - bw * 0.08, cy - bh * 0.30],
              fill=(15, 15, 18, alpha))
    d.ellipse([cx + bw * 0.08, cy - bh * 0.45, cx + bw * 0.22, cy - bh * 0.30],
              fill=(15, 15, 18, alpha))
    # beak
    d.polygon([(cx - bw * 0.15, cy - bh * 0.15),
               (cx + bw * 0.15, cy - bh * 0.15),
               (cx, cy - bh * 0.02)],
              fill=(255, 180, 60, alpha))


def hex_badge(d, cx, cy, size, color, alpha=255):
    """Hexagonal badge."""
    if size < 6:
        return
    pts = []
    for i in range(6):
        a = math.radians(60 * i - 30)
        pts.append((cx + size * math.cos(a), cy + size * math.sin(a)))
    d.polygon(pts, fill=color + (alpha,))


def stamp_icon(d, cx, cy, size, color, alpha=255, text="APPROVED"):
    """Rotating ink stamp."""
    if size < 20:
        return
    r = size
    # Outer ring
    d.ellipse([cx - r, cy - r, cx + r, cy + r],
              outline=color + (alpha,), width=8)
    d.ellipse([cx - r * 0.85, cy - r * 0.85, cx + r * 0.85, cy + r * 0.85],
              outline=color + (alpha,), width=4)


def key_icon(d, cx, cy, size, color, alpha=255):
    """Classic key — circle head + rectangular shaft."""
    if size < 12:
        return
    hr = int(size * 0.45)
    inner_pad = max(3, int(size * 0.12))
    head_left = cx - hr - int(size * 0.7)
    head_right = cx - int(size * 0.7) + hr
    d.ellipse([head_left, cy - hr, head_right, cy + hr], fill=color + (alpha,))
    if head_right - head_left > 2 * inner_pad + 2 and 2 * hr > 2 * inner_pad + 2:
        d.ellipse(
            [head_left + inner_pad, cy - hr + inner_pad,
             head_right - inner_pad, cy + hr - inner_pad],
            fill=(10, 14, 22, alpha),
        )
    # shaft
    sh = max(3, int(size * 0.10))
    d.rectangle([head_right - inner_pad, cy - sh,
                 cx + int(size * 0.9), cy + sh], fill=color + (alpha,))
    # teeth
    d.rectangle([cx + int(size * 0.5), cy + sh,
                 cx + int(size * 0.65), cy + int(size * 0.4)], fill=color + (alpha,))
    d.rectangle([cx + int(size * 0.75), cy + sh,
                 cx + int(size * 0.9), cy + int(size * 0.35)], fill=color + (alpha,))


# ============================================================================
# Subtitles (timings divided by 1.13 because voice_final.mp3 = voice.mp3 atempo=1.13)
# ============================================================================

SUBTITLES = [
    # Title card (new in v2)
    (0.09, 2.73,  "КАК АНБ СЛОМАЛО VPN"),
    # Rest — same as v1 but shifted +2.73 to make room for title
    (2.81, 5.12,  "2013 • ЭДВАРД СНОУДЕН"),
    (5.12, 6.79,  "1.5 МЛН ФАЙЛОВ"),
    (6.79, 8.79,  "ПРОГРАММА BULLRUN"),
    (8.79, 11.43, "$250 МЛН В ГОД"),
    (11.43, 13.94, "СЛОМАТЬ ВСЁ ШИФРОВАНИЕ"),
    (13.94, 15.18, "НЕ ИЗВНЕ"),
    (15.18, 16.39, "ИЗНУТРИ"),
    (16.39, 18.89, "АНБ → RSA: $10 МЛН"),
    (18.89, 21.39, "DUAL_EC = СТАНДАРТ"),
    (21.39, 22.93, "NIST ОДОБРИЛ"),
    (22.93, 25.06, "ВНУТРИ — БЭКДОР"),
    (25.06, 27.89, "IPsec • VPN КОРПОРАЦИЙ"),
    (27.89, 31.00, "1024-БИТНЫЙ КЛЮЧ У ВСЕХ"),
    (31.00, 33.13, "АНБ ВЗЛОМАЛО"),
    (33.13, 35.71, "VPN = ОТКРЫТАЯ КНИГА"),
    (35.71, 38.26, "PPTP МЁРТВ (2012)"),
    (38.26, 40.02, "OPENVPN УСТОЯЛ"),
    (40.02, 41.75, "БЕЗ DUAL_EC"),
    (41.75, 44.27, "2015 • ДЖЕЙСОН ДОНЕНФЕЛЬД"),
    (44.27, 45.88, "WIREGUARD"),
    (45.88, 47.02, "С НУЛЯ"),
    (47.02, 48.12, "ОДИН"),
    (48.12, 49.50, "CHACHA20"),
    (49.50, 51.81, "CURVE25519"),
    (51.81, 53.48, "4 000 СТРОК"),
    (53.48, 56.47, "WIREGUARD В ЯДРЕ LINUX"),
    (56.47, 58.97, "БЭКДОРОВ БОЛЬШЕ НЕТ"),
    (58.97, 62.45, "ПЕРЕПИСАЛ ИНТЕРНЕТ"),
]

# ============================================================================
# Scenes — every scene takes (img, t_local, dur) and draws stage content.
# Subtitles are drawn separately on top.
# ============================================================================

def scene_title(img, t, dur, accent):
    """0.0 - 2.81  Title card: 'КАК АНБ СЛОМАЛО / ПОЛОВИНУ VPN МИРА'."""
    d = ImageDraw.Draw(img)

    # Three-line stack: subtitle "VPN HISTORY • EP. 1", title L1, title L2.
    # Each line punches in with ease_out_back, staggered by 0.18s.
    lines = [
        ("VPN HISTORY  •  EP. 1", 64, ACCENT_CYAN, F_BOLD, int(H * 0.30), 0.00),
        ("КАК АНБ",                240, (245, 250, 255), F_BLACK, int(H * 0.42), 0.18),
        ("СЛОМАЛО ПОЛОВИНУ",       150, ACCENT_RED, F_BLACK, int(H * 0.52), 0.34),
        ("VPN МИРА",               260, ACCENT_CYAN, F_BLACK, int(H * 0.64), 0.50),
    ]
    for (txt, target_sz, color, font_path, y, delay) in lines:
        local = t - delay
        if local < 0:
            continue
        p = clamp01(local / 0.35)
        size = int(lerp(target_sz * 0.4, target_sz, ease_out_back(p)))
        f = sized_font(font_path, txt, size, int(W * 0.88))
        shake = int(math.sin(local * 35) * 3) if local < 0.25 else 0
        draw_centered_text(img, txt, f, y,
                           fill=color, x_offset=shake,
                           stroke=4 if target_sz > 100 else 2,
                           stroke_fill=(0, 0, 0))

    # Bottom: scanning bar - red sweep across, suggesting redaction/declassified.
    if t > 0.5:
        p = clamp01((t - 0.5) / 1.6)
        bar_w = int(W * 0.85)
        bar_x = (W - bar_w) // 2
        bar_y = int(H * 0.80)
        bar_h = 18
        d.rounded_rectangle([bar_x, bar_y, bar_x + bar_w, bar_y + bar_h],
                            radius=8, fill=(40, 50, 70, 255))
        d.rounded_rectangle([bar_x, bar_y, bar_x + int(bar_w * p), bar_y + bar_h],
                            radius=8, fill=ACCENT_RED + (255,))
        # "CLASSIFIED" label with a small red dot drawn separately.
        f_lab = get_font(F_BOLD, 38)
        draw_centered_text(img, "CLASSIFIED", f_lab, bar_y - 36,
                           fill=ACCENT_RED, stroke=0)
        # red dot to the left of the label (blinking)
        if int(t * 6) % 2 == 0:
            dot_x, dot_y = W // 2 - 175, bar_y - 36
            d.ellipse([dot_x - 10, dot_y - 10, dot_x + 10, dot_y + 10],
                      fill=ACCENT_RED + (255,))

    # Bottom corners — file tabs hint
    if t > 0.8:
        p = clamp01((t - 0.8) / 0.5)
        for (xx, yy) in [(int(W*0.18), int(H*0.88)), (int(W*0.82), int(H*0.88))]:
            f_path = get_font(F_BOLD, 24)
            label = "TOP SECRET" if xx < W // 2 else "DECLASSIFIED"
            d.text((xx - 60, yy), label, font=f_path,
                   fill=(180, 60, 60, int(255 * p)))


def scene_snowden(img, t, dur, accent):
    """0.0 - 4.18  Snowden silhouette + '2013' typewriter + leak"""
    d = ImageDraw.Draw(img)
    # Big year "2013"
    if t < 2.5:
        p = clamp01(t / 0.5)
        size = int(lerp(60, 380, ease_out_back(p)))
        shake = int(math.sin(t * 30) * 2) if t < 0.6 else 0
        f = sized_font(F_BLACK, "2013", size, int(W * 0.85))
        draw_centered_text(img, "2013", f, int(H * 0.32),
                           fill=accent, x_offset=shake,
                           stroke=4, stroke_fill=(0, 0, 0))
    # Snowden silhouette appears around 1.0
    if t > 0.9:
        p = clamp01((t - 0.9) / 0.45)
        cy = int(lerp(H * 0.70, H * 0.58, ease_out_cubic(p)))
        alpha = int(255 * p)
        person_icon(d, W // 2, cy, 200, (220, 230, 240), alpha)
        # glasses bar across face
        gx, gy = W // 2, cy - 195
        d.rounded_rectangle([gx - 60, gy - 8, gx + 60, gy + 8],
                            radius=4, fill=(30, 35, 45, alpha))
    # "ЛИК" label that becomes the leak shows after 2.5
    if t > 2.4:
        p = clamp01((t - 2.4) / 0.4)
        # files flying out
        folder_icon(d, W // 2, int(H * 0.78), 80,
                    ACCENT_YELLOW, int(255 * p), papers_out=p)


def scene_bullrun(img, t, dur, accent):
    """4.18 - 11.33  BULLRUN logo + budget + 'сломать шифрование'"""
    d = ImageDraw.Draw(img)
    # Subscene A: 0..2  BULLRUN
    if t < 2.0:
        p = clamp01(t / 0.5)
        size = int(lerp(60, 220, ease_out_back(p)))
        f = sized_font(F_BLACK, "BULLRUN", size, int(W * 0.85))
        shake = int(math.sin(t * 40) * 3) if t < 0.5 else 0
        draw_centered_text(img, "BULLRUN", f, int(H * 0.40),
                           fill=ACCENT_RED, x_offset=shake,
                           stroke=5, stroke_fill=(0, 0, 0))
        # NSA logo (hexagonal eagle abstraction)
        if t > 0.8:
            pp = clamp01((t - 0.8) / 0.5)
            hex_badge(d, W // 2, int(H * 0.62), int(120 * pp),
                      (60, 30, 30), int(255 * pp))
            f_lab = get_font(F_BOLD, 44)
            draw_centered_text(img, "NSA", f_lab, int(H * 0.62),
                               fill=ACCENT_RED if pp > 0.8 else (200, 200, 200))
    # Subscene B: 2..4.6  $250M
    elif t < 4.6:
        local = t - 2.0
        p = clamp01(local / 0.35)
        # $250M giant
        f = sized_font(F_BLACK, "$250M", int(lerp(80, 420, ease_out_back(p))),
                       int(W * 0.85))
        draw_centered_text(img, "$250M", f, int(H * 0.40),
                           fill=ACCENT_YELLOW,
                           stroke=5, stroke_fill=(0, 0, 0))
        # "В ГОД" small
        if local > 0.4:
            f2 = sized_font(F_BOLD, "В ГОД", 70, int(W * 0.5))
            draw_centered_text(img, "В ГОД", f2, int(H * 0.55),
                               fill=ACCENT_WHITE)
        # money icons orbiting
        if local > 0.6:
            cnt = 6
            for i in range(cnt):
                a = local * 1.2 + i * (math.pi * 2 / cnt)
                cx = W // 2 + int(math.cos(a) * 360)
                cy_ = int(H * 0.70) + int(math.sin(a) * 80)
                money_icon(d, cx, cy_, 28,
                           (60, 50, 30), 200)
                f3 = get_font(F_BLACK, 36)
                draw_centered_text(img, "$", f3, cy_,
                                   fill=ACCENT_YELLOW,
                                   x_offset=cx - W // 2)
    # Subscene C: 4.6..7  "СЛОМАТЬ ВСЁ ШИФРОВАНИЕ" with lock cracking
    else:
        local = t - 4.6
        p = clamp01(local / 0.45)
        # big lock at top, crack on it after a bit
        lock_alpha = int(255 * p)
        lock_y = int(lerp(H * 0.55, H * 0.36, ease_out_cubic(p)))
        broken = local > 0.7
        lock_icon(d, W // 2, lock_y, 130, ACCENT_RED, lock_alpha,
                  broken=broken)
        # Hammer/crack effect from above
        if local > 0.6:
            pp = clamp01((local - 0.6) / 0.25)
            for i in range(5):
                ang = -90 + (i - 2) * 22
                a_r = math.radians(ang)
                dx = math.cos(a_r) * 200 * pp
                dy = math.sin(a_r) * 200 * pp
                d.line([(W // 2, lock_y),
                        (W // 2 + dx, lock_y + dy)],
                       fill=ACCENT_YELLOW + (200,), width=8)


def scene_inside(img, t, dur, accent):
    """11.33 - 13.78  Не извне → Изнутри"""
    d = ImageDraw.Draw(img)
    if t < 1.24:
        p = clamp01(t / 0.3)
        f = sized_font(F_BLACK, "НЕ ИЗВНЕ", int(lerp(60, 280, ease_out_back(p))),
                       int(W * 0.85))
        # red strike-through after 0.6
        draw_centered_text(img, "НЕ ИЗВНЕ", f, int(H * 0.45),
                           fill=ACCENT_GRAY, stroke=4, stroke_fill=(0, 0, 0))
        if t > 0.55:
            pp = clamp01((t - 0.55) / 0.4)
            x_end = int(W // 2 + int(W * 0.36 * pp))
            x_start = int(W // 2 - int(W * 0.36))
            d.line([(x_start, int(H * 0.45)),
                    (x_end, int(H * 0.45))],
                   fill=ACCENT_RED, width=14)
    else:
        local = t - 1.24
        p = clamp01(local / 0.3)
        size = int(lerp(80, 360, ease_out_back(p)))
        # Strong slam-in
        f = sized_font(F_BLACK, "ИЗНУТРИ", size, int(W * 0.92))
        draw_centered_text(img, "ИЗНУТРИ", f, int(H * 0.45),
                           fill=ACCENT_RED, stroke=6, stroke_fill=(0, 0, 0))
        # white expanding ring
        if local < 0.4:
            r = int(lerp(80, 800, ease_out_cubic(local / 0.4)))
            w = int(lerp(20, 2, local / 0.4))
            d.ellipse([W // 2 - r, int(H * 0.45) - r,
                       W // 2 + r, int(H * 0.45) + r],
                      outline=(255, 255, 255, 180), width=w)


def scene_rsa_deal(img, t, dur, accent):
    """13.78 - 22.45  АНБ→RSA $10M, Dual_EC standard, NIST stamp, бэкдор"""
    d = ImageDraw.Draw(img)
    # 0..2.5: NSA → RSA: $10M
    if t < 2.5:
        # two boxes with arrow + $10M between them
        # NSA box (left)
        p = clamp01(t / 0.4)
        nsa_y = int(H * 0.40)
        nsa_x = int(lerp(-300, W * 0.18, ease_out_cubic(p)))
        hex_badge(d, nsa_x + 100, nsa_y, 90, (60, 25, 25), int(255 * p))
        f = get_font(F_BLACK, 64)
        draw_centered_text(img, "АНБ", f, nsa_y,
                           fill=ACCENT_RED, x_offset=(nsa_x + 100) - W // 2)
        # RSA box (right)
        if t > 0.4:
            pp = clamp01((t - 0.4) / 0.4)
            rsa_x = int(lerp(W + 200, W * 0.62, ease_out_cubic(pp)))
            d.rounded_rectangle(
                [rsa_x - 10, nsa_y - 90, rsa_x + 210, nsa_y + 90],
                radius=20, fill=(40, 20, 20, int(255 * pp))
            )
            draw_centered_text(img, "RSA", f, nsa_y,
                               fill=ACCENT_ORANGE,
                               x_offset=(rsa_x + 100) - W // 2)
        # arrow money
        if t > 0.9:
            pp = clamp01((t - 0.9) / 0.4)
            ax_start = W * 0.32
            ax_end = W * 0.62
            ax_now = lerp(ax_start, ax_end, pp)
            d.line([(ax_start, nsa_y), (ax_now, nsa_y)],
                   fill=ACCENT_YELLOW, width=10)
            # arrowhead
            d.polygon(
                [(ax_now, nsa_y - 18),
                 (ax_now + 24, nsa_y),
                 (ax_now, nsa_y + 18)],
                fill=ACCENT_YELLOW,
            )
            # $10M label
            if t > 1.3:
                ppp = clamp01((t - 1.3) / 0.3)
                f2 = sized_font(F_BLACK, "$10M",
                                int(lerp(40, 200, ease_out_back(ppp))),
                                int(W * 0.4))
                draw_centered_text(img, "$10M", f2,
                                   int(H * 0.62),
                                   fill=ACCENT_YELLOW,
                                   stroke=5, stroke_fill=(0, 0, 0))
    # 2.5..5.0: Dual_EC = СТАНДАРТ (with hidden bug appearing later)
    elif t < 5.0:
        local = t - 2.5
        p = clamp01(local / 0.35)
        # "Dual_EC" text
        f = sized_font(F_BLACK, "Dual_EC",
                       int(lerp(50, 260, ease_out_back(p))), int(W * 0.85))
        draw_centered_text(img, "Dual_EC", f, int(H * 0.38),
                           fill=ACCENT_ORANGE,
                           stroke=5, stroke_fill=(0, 0, 0))
        if local > 0.5:
            f2 = sized_font(F_XBOLD, "СТАНДАРТ NIST", 70, int(W * 0.86))
            draw_centered_text(img, "СТАНДАРТ NIST", f2, int(H * 0.50),
                               fill=ACCENT_WHITE)
        # NIST stamp comes thumping in
        if local > 1.0:
            pp = clamp01((local - 1.0) / 0.4)
            r = int(lerp(220, 130, ease_out_back(pp)))
            stamp_icon(d, W // 2, int(H * 0.66), r,
                       ACCENT_GREEN if local < 1.6 else ACCENT_RED,
                       int(255 * pp))
            f3 = sized_font(F_BLACK, "APPROVED",
                            int(r * 0.32), int(r * 1.4))
            col = ACCENT_GREEN if local < 1.6 else ACCENT_RED
            draw_centered_text(img, "APPROVED", f3, int(H * 0.66),
                               fill=col)
    # 5.0..8.67: ВНУТРИ — БЭКДОР (Dual_EC reveals bug inside)
    else:
        local = t - 5.0
        p = clamp01(local / 0.4)
        # Dual_EC shrinks to top, bug appears inside
        f = sized_font(F_BLACK, "Dual_EC",
                       int(lerp(260, 180, ease_out_cubic(p))), int(W * 0.85))
        draw_centered_text(img, "Dual_EC", f, int(H * 0.30),
                           fill=ACCENT_ORANGE,
                           stroke=5, stroke_fill=(0, 0, 0))
        # bug icon
        bug_p = clamp01(local / 0.5)
        bug_size = int(lerp(20, 130, ease_out_back(bug_p)))
        bug_color = ACCENT_RED
        # shake
        sx = int(math.sin(local * 35) * 4) if local < 1.0 else 0
        bug_icon(d, W // 2 + sx, int(H * 0.55), bug_size,
                 bug_color, int(255 * bug_p))
        if local > 0.5:
            f2 = sized_font(F_XBOLD, "БЭКДОР",
                            int(lerp(40, 200, ease_out_back(clamp01((local - 0.5) / 0.3)))),
                            int(W * 0.86))
            draw_centered_text(img, "БЭКДОР", f2, int(H * 0.72),
                               fill=ACCENT_RED,
                               stroke=5, stroke_fill=(0, 0, 0))


def scene_ipsec(img, t, dur, accent):
    """22.45 - 30.52  IPsec corporate VPN + 1024-bit key + NSA cracks"""
    d = ImageDraw.Draw(img)
    # 0..2.8: IPsec • VPN КОРПОРАЦИЙ
    if t < 2.83:
        p = clamp01(t / 0.4)
        f = sized_font(F_BLACK, "IPsec",
                       int(lerp(60, 280, ease_out_back(p))), int(W * 0.85))
        draw_centered_text(img, "IPsec", f, int(H * 0.36),
                           fill=ACCENT_ORANGE,
                           stroke=5, stroke_fill=(0, 0, 0))
        if t > 0.45:
            pp = clamp01((t - 0.45) / 0.35)
            f2 = sized_font(F_XBOLD, "VPN КОРПОРАЦИЙ",
                            int(lerp(30, 80, pp)), int(W * 0.88))
            draw_centered_text(img, "VPN КОРПОРАЦИЙ", f2, int(H * 0.48),
                               fill=ACCENT_WHITE)
        # Office buildings row
        if t > 1.0:
            pp = clamp01((t - 1.0) / 0.5)
            for i in range(5):
                bx = int(W * (0.1 + i * 0.18))
                bh = int(180 + (i % 3) * 60)
                by = int(H * 0.72)
                d.rounded_rectangle(
                    [bx, by - bh, bx + int(W * 0.14), by],
                    radius=12, fill=(50, 55, 75, int(255 * pp))
                )
                # windows
                for ry in range(5):
                    for rx in range(3):
                        wx = bx + 10 + rx * 32
                        wy = by - bh + 18 + ry * 30
                        if wy > by - 24:
                            continue
                        a = 255 if (rx + ry + i) % 3 else 100
                        d.rounded_rectangle(
                            [wx, wy, wx + 22, wy + 18],
                            radius=3,
                            fill=ACCENT_YELLOW + (int(a * pp),),
                        )
    # 2.83..6.11: 1024-битный ключ у всех один
    elif t < 6.11:
        local = t - 2.83
        p = clamp01(local / 0.35)
        # giant 1024
        f = sized_font(F_BLACK, "1024",
                       int(lerp(80, 460, ease_out_back(p))),
                       int(W * 0.85))
        draw_centered_text(img, "1024", f, int(H * 0.36),
                           fill=ACCENT_ORANGE,
                           stroke=6, stroke_fill=(0, 0, 0))
        if local > 0.4:
            f2 = sized_font(F_XBOLD, "БИТ • ОДИН НА ВСЕХ", 64, int(W * 0.92))
            draw_centered_text(img, "БИТ • ОДИН НА ВСЕХ", f2, int(H * 0.54),
                               fill=ACCENT_WHITE)
        # Identical keys in a row (8 of them)
        if local > 0.9:
            pp = clamp01((local - 0.9) / 0.5)
            for i in range(7):
                kx = int(W * (0.12 + i * 0.115))
                ky = int(H * 0.74)
                key_icon(d, kx, ky, int(70 * pp),
                         ACCENT_YELLOW, int(255 * pp))
        # blinking warning at end
        if local > 2.3:
            f3 = sized_font(F_BLACK, "АНБ ВЗЛОМАЛО", 110, int(W * 0.92))
            shake = int(math.sin(local * 50) * 4)
            draw_centered_text(img, "АНБ ВЗЛОМАЛО", f3, int(H * 0.86),
                               fill=ACCENT_RED, x_offset=shake,
                               stroke=4, stroke_fill=(0, 0, 0))
    # 6.11..8.07: VPN — открытая книга
    else:
        local = t - 6.11
        p = clamp01(local / 0.4)
        # open book center
        open_book(d, W // 2, int(H * 0.40),
                  int(lerp(60, 280, ease_out_back(p))),
                  ACCENT_RED, int(255 * p))
        # eye on top of book — surveillance
        if local > 0.5:
            pp = clamp01((local - 0.5) / 0.4)
            eye_icon(d, W // 2, int(H * 0.62), int(70 * pp),
                     ACCENT_RED, int(255 * pp),
                     pupil_color=ACCENT_RED)
        if local > 0.8:
            f = sized_font(F_BLACK, "VPN", 200, int(W * 0.6))
            draw_centered_text(img, "VPN", f, int(H * 0.78),
                               fill=ACCENT_RED,
                               stroke=5, stroke_fill=(0, 0, 0))


def scene_pptp(img, t, dur, accent):
    """30.52 - 35.65  PPTP мёртв (2012) — gravestone."""
    d = ImageDraw.Draw(img)
    p = clamp01(t / 0.45)
    # Tombstone
    cy = int(lerp(H + 200, H * 0.55, ease_out_cubic(p)))
    sw, sh = int(280 * p), int(380 * p)
    sx = W // 2 - sw // 2
    sy = cy - sh // 2
    d.rounded_rectangle([sx, sy, sx + sw, sy + sh],
                        radius=sw // 3,
                        fill=(140, 145, 155, int(255 * p)))
    d.rectangle([sx, sy + sh // 3, sx + sw, sy + sh],
                fill=(140, 145, 155, int(255 * p)))
    # PPTP text on stone
    if p > 0.5:
        f = sized_font(F_BLACK, "PPTP", 100, int(sw * 0.85))
        draw_centered_text(img, "PPTP", f, cy - 30,
                           fill=(35, 35, 45))
        f2 = get_font(F_BOLD, 56)
        draw_centered_text(img, "✝ 2012", f2, cy + 80,
                           fill=(35, 35, 45))
    # MS-CHAPv2 small label below
    if t > 0.8:
        pp = clamp01((t - 0.8) / 0.4)
        f3 = sized_font(F_BOLD, "MS-CHAPv2 СЛОМАН", int(60 * pp),
                        int(W * 0.85))
        draw_centered_text(img, "MS-CHAPv2 СЛОМАН", f3,
                           int(H * 0.85), fill=ACCENT_GRAY)


def scene_openvpn(img, t, dur, accent):
    """35.65 - 39.14  OpenVPN survived. Без Dual_EC."""
    d = ImageDraw.Draw(img)
    p = clamp01(t / 0.4)
    f = sized_font(F_BLACK, "OPENVPN",
                   int(lerp(60, 240, ease_out_back(p))), int(W * 0.85))
    draw_centered_text(img, "OPENVPN", f, int(H * 0.34),
                       fill=ACCENT_GREEN, stroke=5, stroke_fill=(0, 0, 0))
    # Shield with checkmark
    if t > 0.4:
        pp = clamp01((t - 0.4) / 0.4)
        size = int(120 * pp)
        shield_icon(d, W // 2, int(H * 0.52), size, ACCENT_GREEN, int(255 * pp))
        # checkmark
        cx, cy_ = W // 2, int(H * 0.52)
        d.line([(cx - 50, cy_), (cx - 10, cy_ + 40), (cx + 60, cy_ - 40)],
               fill=(20, 30, 22, int(255 * pp)), width=14)
    # "Без Dual_EC"  with strike-through Dual_EC text
    if t > 1.2:
        pp = clamp01((t - 1.2) / 0.3)
        f2 = sized_font(F_XBOLD, "Dual_EC",
                        int(lerp(40, 120, pp)), int(W * 0.6))
        draw_centered_text(img, "Dual_EC", f2, int(H * 0.74),
                           fill=ACCENT_GRAY)
        # strikethrough
        x_start = int(W * 0.30)
        x_end = int(W * 0.70)
        d.line([(x_start, int(H * 0.74)),
                (x_end, int(H * 0.74))],
               fill=ACCENT_RED, width=10)


def scene_donenfeld(img, t, dur, accent):
    """39.14 - 45.50  2015 • Доненфельд → пишет WireGuard. С нуля. Один."""
    d = ImageDraw.Draw(img)
    # 0..2.5: 2015 • Доненфельд
    if t < 2.52:
        p = clamp01(t / 0.4)
        f = sized_font(F_BLACK, "2015",
                       int(lerp(60, 360, ease_out_back(p))), int(W * 0.85))
        draw_centered_text(img, "2015", f, int(H * 0.30),
                           fill=ACCENT_VIOLET, stroke=5, stroke_fill=(0, 0, 0))
        if t > 0.4:
            pp = clamp01((t - 0.4) / 0.4)
            f2 = sized_font(F_XBOLD, "JASON DONENFELD",
                            int(lerp(30, 78, pp)), int(W * 0.92))
            draw_centered_text(img, "JASON DONENFELD", f2, int(H * 0.46),
                               fill=ACCENT_WHITE)
        # Lone coder figure with laptop
        if t > 0.8:
            pp = clamp01((t - 0.8) / 0.5)
            person_icon(d, W // 2, int(H * 0.68),
                        int(150 * pp), ACCENT_VIOLET, int(255 * pp))
            laptop_icon(d, W // 2, int(H * 0.82),
                        int(80 * pp), ACCENT_VIOLET, int(255 * pp))
    # 2.52..4.13: WireGuard
    elif t < 4.13:
        local = t - 2.52
        p = clamp01(local / 0.35)
        f = sized_font(F_BLACK, "WIREGUARD",
                       int(lerp(60, 240, ease_out_back(p))), int(W * 0.92))
        draw_centered_text(img, "WIREGUARD", f, int(H * 0.34),
                           fill=ACCENT_VIOLET,
                           stroke=6, stroke_fill=(0, 0, 0))
        # lightning bolt icon
        if local > 0.4:
            pp = clamp01((local - 0.4) / 0.4)
            cx_, cy_ = W // 2, int(H * 0.58)
            s = int(150 * pp)
            d.polygon(
                [(cx_ - s * 0.3, cy_ - s),
                 (cx_ + s * 0.2, cy_ - s * 0.2),
                 (cx_ - s * 0.05, cy_ - s * 0.2),
                 (cx_ + s * 0.3, cy_ + s),
                 (cx_ - s * 0.2, cy_ + s * 0.1),
                 (cx_ + s * 0.05, cy_ + s * 0.1)],
                fill=ACCENT_VIOLET + (int(255 * pp),),
            )
    # 4.13..6.36: С нуля. Один.
    else:
        local = t - 4.13
        if local < 1.15:
            p = clamp01(local / 0.35)
            f = sized_font(F_BLACK, "С НУЛЯ",
                           int(lerp(60, 360, ease_out_back(p))), int(W * 0.85))
            draw_centered_text(img, "С НУЛЯ", f, int(H * 0.42),
                               fill=ACCENT_VIOLET,
                               stroke=6, stroke_fill=(0, 0, 0))
        else:
            local2 = local - 1.15
            p = clamp01(local2 / 0.30)
            f = sized_font(F_BLACK, "ОДИН",
                           int(lerp(80, 420, ease_out_back(p))), int(W * 0.85))
            draw_centered_text(img, "ОДИН", f, int(H * 0.42),
                               fill=ACCENT_VIOLET,
                               stroke=6, stroke_fill=(0, 0, 0))
            # lone person silhouette
            if local2 > 0.3:
                pp = clamp01((local2 - 0.3) / 0.4)
                person_icon(d, W // 2, int(H * 0.72),
                            int(180 * pp), ACCENT_WHITE, int(255 * pp))


def scene_crypto(img, t, dur, accent):
    """45.50 - 50.87  ChaCha20 / Curve25519 / 4 000 строк"""
    d = ImageDraw.Draw(img)
    # 0..1.39: ChaCha20
    if t < 1.39:
        p = clamp01(t / 0.3)
        f = sized_font(F_BLACK, "ChaCha20",
                       int(lerp(60, 280, ease_out_back(p))), int(W * 0.92))
        draw_centered_text(img, "ChaCha20", f, int(H * 0.34),
                           fill=ACCENT_CYAN,
                           stroke=5, stroke_fill=(0, 0, 0))
        # code block
        if t > 0.4:
            pp = clamp01((t - 0.4) / 0.4)
            code_block(d, W // 2, int(H * 0.62),
                       int(W * 0.78), int(400 * pp),
                       ACCENT_CYAN, int(220 * pp), density=10, seed=20)
    # 1.39..3.7: Curve25519
    elif t < 3.7:
        local = t - 1.39
        p = clamp01(local / 0.3)
        f = sized_font(F_BLACK, "Curve25519",
                       int(lerp(60, 240, ease_out_back(p))), int(W * 0.92))
        draw_centered_text(img, "Curve25519", f, int(H * 0.30),
                           fill=ACCENT_CYAN, stroke=5, stroke_fill=(0, 0, 0))
        # curve squiggle
        if local > 0.4:
            pp = clamp01((local - 0.4) / 0.5)
            cy_base = int(H * 0.58)
            pts = []
            for x in range(int(W * 0.1), int(W * 0.9), 6):
                # Elliptic-curve-ish wave
                u = (x - W // 2) / 200.0
                y = cy_base + int(120 * math.sin(u) * math.cos(u * 0.7) *
                                  ease_in_out(pp))
                pts.append((x, y))
            for i in range(len(pts) - 1):
                d.line([pts[i], pts[i + 1]],
                       fill=ACCENT_CYAN + (int(255 * pp),), width=8)
        # 2 dots on curve (key exchange)
        if local > 1.2:
            pp = clamp01((local - 1.2) / 0.5)
            for sx_offset in (-260, 260):
                cx_ = W // 2 + sx_offset
                cy_ = int(H * 0.58) + int(math.sin((sx_offset) / 200.0) * 30)
                r = int(22 * pp)
                d.ellipse([cx_ - r, cy_ - r, cx_ + r, cy_ + r],
                          fill=ACCENT_VIOLET + (255,))
    # 3.7..5.37: 4 000 строк
    else:
        local = t - 3.7
        p = clamp01(local / 0.3)
        f = sized_font(F_BLACK, "4 000",
                       int(lerp(80, 480, ease_out_back(p))), int(W * 0.85))
        draw_centered_text(img, "4 000", f, int(H * 0.32),
                           fill=ACCENT_VIOLET, stroke=6, stroke_fill=(0, 0, 0))
        if local > 0.4:
            f2 = sized_font(F_XBOLD, "СТРОК КОДА", 100, int(W * 0.92))
            draw_centered_text(img, "СТРОК КОДА", f2, int(H * 0.50),
                               fill=ACCENT_WHITE)
        # bar comparison: WireGuard 4000 vs OpenSSL ~600k
        if local > 0.8:
            pp = clamp01((local - 0.8) / 0.5)
            # WG bar
            bx = int(W * 0.20)
            by = int(H * 0.78)
            wg_w = int(60 * pp)
            d.rounded_rectangle([bx, by - wg_w * 0, bx + wg_w * 4, by + 60],
                                radius=10, fill=ACCENT_VIOLET + (int(255 * pp),))
            f3 = get_font(F_BOLD, 32)
            d.text((bx, by - 50), "WireGuard", font=f3,
                   fill=(220, 220, 230, int(255 * pp)))
            # vs OpenSSL (huge)
            if local > 1.3:
                ppp = clamp01((local - 1.3) / 0.4)
                ox = int(W * 0.20)
                oy = int(H * 0.86)
                d.rounded_rectangle(
                    [ox, oy, ox + int((W * 0.70) * ppp), oy + 24],
                    radius=8, fill=ACCENT_RED + (int(180 * ppp),))
                d.text((ox, oy - 36), "OpenSSL ~600k", font=f3,
                       fill=(220, 220, 230, int(255 * ppp)))


def scene_linux(img, t, dur, accent):
    """50.87 - 53.86  WireGuard в ядре Linux."""
    d = ImageDraw.Draw(img)
    p = clamp01(t / 0.4)
    f = sized_font(F_BLACK, "2020",
                   int(lerp(60, 320, ease_out_back(p))), int(W * 0.85))
    draw_centered_text(img, "2020", f, int(H * 0.28),
                       fill=ACCENT_CYAN, stroke=5, stroke_fill=(0, 0, 0))
    if t > 0.5:
        pp = clamp01((t - 0.5) / 0.4)
        # Tux
        tux_icon(d, W // 2, int(H * 0.55), int(180 * pp), int(255 * pp))
        f2 = sized_font(F_XBOLD, "LINUX KERNEL 5.6", 70, int(W * 0.92))
        draw_centered_text(img, "LINUX KERNEL 5.6", f2, int(H * 0.78),
                           fill=ACCENT_CYAN)


def scene_payoff(img, t, dur, accent):
    """53.86 - 59.5  Бэкдоров больше нет → Переписал интернет."""
    d = ImageDraw.Draw(img)
    # 0..2.49: Бэкдоров больше нет (no backdoors)
    if t < 2.49:
        p = clamp01(t / 0.35)
        f = sized_font(F_BLACK, "НИ ОДНОГО",
                       int(lerp(60, 240, ease_out_back(p))), int(W * 0.92))
        draw_centered_text(img, "НИ ОДНОГО", f, int(H * 0.32),
                           fill=ACCENT_CYAN, stroke=5, stroke_fill=(0, 0, 0))
        f2 = sized_font(F_XBOLD, "БЭКДОРА", 160, int(W * 0.92))
        if t > 0.4:
            draw_centered_text(img, "БЭКДОРА", f2, int(H * 0.46),
                               fill=ACCENT_CYAN, stroke=5, stroke_fill=(0, 0, 0))
        # Globe with locks
        if t > 0.8:
            pp = clamp01((t - 0.8) / 0.5)
            cy_ = int(H * 0.74)
            r = int(180 * pp)
            d.ellipse([W // 2 - r, cy_ - r, W // 2 + r, cy_ + r],
                      outline=ACCENT_CYAN + (int(255 * pp),), width=6)
            for i in range(5):
                a = i * math.pi * 2 / 5 + t * 0.3
                lx = W // 2 + int(math.cos(a) * r * 0.85)
                ly = cy_ + int(math.sin(a) * r * 0.85)
                lock_icon(d, lx, ly, int(28 * pp),
                          ACCENT_CYAN, int(255 * pp))
    # 2.49..5.6: Переписал интернет
    else:
        local = t - 2.49
        p = clamp01(local / 0.3)
        f = sized_font(F_BLACK, "ОДИН ПАРЕНЬ",
                       int(lerp(40, 110, p)), int(W * 0.92))
        draw_centered_text(img, "ОДИН ПАРЕНЬ", f, int(H * 0.30),
                           fill=ACCENT_WHITE)
        if local > 0.3:
            pp = clamp01((local - 0.3) / 0.35)
            f2 = sized_font(F_BLACK, "ПЕРЕПИСАЛ",
                            int(lerp(60, 240, ease_out_back(pp))),
                            int(W * 0.92))
            draw_centered_text(img, "ПЕРЕПИСАЛ", f2, int(H * 0.45),
                               fill=ACCENT_CYAN,
                               stroke=5, stroke_fill=(0, 0, 0))
        if local > 0.7:
            pp = clamp01((local - 0.7) / 0.35)
            f3 = sized_font(F_BLACK, "ИНТЕРНЕТ",
                            int(lerp(60, 280, ease_out_back(pp))),
                            int(W * 0.92))
            draw_centered_text(img, "ИНТЕРНЕТ", f3, int(H * 0.58),
                               fill=ACCENT_CYAN,
                               stroke=5, stroke_fill=(0, 0, 0))
        # final pulse circle
        if local > 1.2:
            pp = clamp01((local - 1.2) / 1.2)
            r = int(lerp(50, 600, ease_out_cubic(pp)))
            a = int(lerp(180, 0, pp))
            d.ellipse([W // 2 - r, int(H * 0.78) - r,
                       W // 2 + r, int(H * 0.78) + r],
                      outline=ACCENT_CYAN + (a,), width=8)


# ============================================================================
# Subtitles drawing
# ============================================================================

def draw_subtitle(img, t):
    text = None
    appear_t = 0.0
    for (a, b, s) in SUBTITLES:
        if a <= t < b:
            text = s
            appear_t = t - a
            break
    if not text:
        return img
    d = ImageDraw.Draw(img, "RGBA")
    f = sized_font(F_XBOLD, text, 76, int(W * 0.86))
    bbox = d.textbbox((0, 0), text, font=f)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    pad_x, pad_y = 36, 22
    # pop-in
    pp = clamp01(appear_t / 0.18)
    scale = ease_out_back(pp)
    pill_w = int((tw + pad_x * 2) * scale)
    pill_h = int((th + pad_y * 2) * scale)
    cy = int(H * 0.90)
    px = W // 2 - pill_w // 2
    py = cy - pill_h // 2
    # shadow
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([px, py + 6, px + pill_w, py + pill_h + 6],
                         radius=pill_h // 2, fill=(0, 0, 0, 120))
    shadow = shadow.filter(ImageFilter.GaussianBlur(8))
    img.alpha_composite(shadow)
    # pill
    d.rounded_rectangle([px, py, px + pill_w, py + pill_h],
                        radius=pill_h // 2, fill=(255, 255, 255, 240))
    if scale > 0.75:
        # text
        f_actual = sized_font(F_XBOLD, text, 76, int(pill_w - pad_x * 2))
        b2 = d.textbbox((0, 0), text, font=f_actual)
        tw2 = b2[2] - b2[0]
        th2 = b2[3] - b2[1]
        d.text((W // 2 - tw2 // 2 - b2[0], cy - th2 // 2 - b2[1]),
               text, font=f_actual, fill=(20, 22, 30))
    return img


# ============================================================================
# HUD (top channel mark + bottom progress bar)
# ============================================================================

def draw_hud(img, t):
    d = ImageDraw.Draw(img, "RGBA")
    # Top-left channel mark
    f = get_font(F_XBOLD, 32)
    d.rounded_rectangle([40, 56, 360, 116], radius=20,
                        fill=(255, 255, 255, 26))
    d.text((58, 64), "NSA • VPN HISTORY", font=f, fill=(220, 230, 240, 255))
    # Top-right timecode
    sec = int(t)
    tc = f"00:{sec:02d}"
    f2 = get_font(F_BOLD, 28)
    bbox = d.textbbox((0, 0), tc, font=f2)
    tw = bbox[2] - bbox[0]
    d.text((W - tw - 100, 70), tc, font=f2,
           fill=(220, 230, 240, 255))
    # REC dot pulsing
    pulse = (math.sin(t * 5) + 1) / 2
    r = 12
    d.ellipse([W - 76, 78, W - 76 + r * 2, 78 + r * 2],
              fill=(255, 80, 80, int(180 + 60 * pulse)))
    # Bottom progress bar
    pw = int(W * (t / DURATION))
    d.rectangle([0, H - 8, W, H], fill=(255, 255, 255, 30))
    d.rectangle([0, H - 8, pw, H], fill=(78, 220, 255, 220))


# ============================================================================
# SCENES table
# ============================================================================

SCENES = [
    (0.00,  2.81,  scene_title,    ACCENT_CYAN,   BG_DEEP),
    (2.81,  6.79,  scene_snowden,  ACCENT_CYAN,   BG_DEEP),
    (6.79, 13.94,  scene_bullrun,  ACCENT_RED,    BG_DARK_RED),
    (13.94, 16.39, scene_inside,   ACCENT_RED,    BG_DARK_RED),
    (16.39, 25.06, scene_rsa_deal, ACCENT_ORANGE, BG_DARK_RED),
    (25.06, 35.71, scene_ipsec,    ACCENT_ORANGE, BG_DARK_RED),
    (35.71, 38.26, scene_pptp,     ACCENT_GRAY,   BG_DARK),
    (38.26, 41.75, scene_openvpn,  ACCENT_GREEN,  BG_DARK_GREEN),
    (41.75, 48.12, scene_donenfeld, ACCENT_VIOLET, BG_DARK_VIOLET),
    (48.12, 53.48, scene_crypto,    ACCENT_CYAN,   BG_DARK_VIOLET),
    (53.48, 56.47, scene_linux,     ACCENT_CYAN,   BG_DEEP),
    (56.47, 63.00, scene_payoff,    ACCENT_CYAN,   BG_DEEP),
]


# Glitch zones — list of (t_start, t_end, intensity).  RGB shift + jitter.
GLITCH_ZONES = [
    (2.6, 2.85, 0.8),    # title fade -> snowden
    (8.6, 9.0, 1.0),     # whoosh into BULLRUN reveal (was 6.0)
    (16.2, 16.6, 1.0),   # "ИЗНУТРИ" slam (was 13.6)
    (22.7, 23.1, 1.0),   # bug reveal (was 20.0)
    (30.8, 31.2, 1.0),   # "АНБ ВЗЛОМАЛО" (was 28.2)
    (32.9, 33.3, 0.8),   # VPN = open book (was 30.3)
    (35.6, 35.9, 0.7),   # transition to PPTP (was 33.0)
]

# Flash zones — color flash at scene-change beats.
FLASH_ZONES = [
    (2.78, 2.98, ACCENT_CYAN, 0.55),     # title -> snowden
    (6.75, 6.95, ACCENT_RED, 0.7),       # snowden -> BULLRUN (was 4.10)
    (13.91, 14.09, ACCENT_RED, 0.6),     # BULLRUN -> twist (was 11.30)
    (16.30, 16.55, (255, 255, 255), 0.55),  # -> ИЗНУТРИ (was 13.70)
    (25.02, 25.18, ACCENT_ORANGE, 0.5),  # -> IPsec (was 22.40)
    (35.66, 35.86, (255, 255, 255), 0.55),  # -> PPTP (was 33.05)
    (38.22, 38.42, ACCENT_GREEN, 0.45),  # -> OpenVPN (was 35.60)
    (41.71, 41.91, ACCENT_VIOLET, 0.55), # -> Donenfeld (was 39.10)
    (53.45, 53.65, (255, 255, 255), 0.45),  # -> Linux (was 50.85)
    (56.43, 56.63, ACCENT_CYAN, 0.5),    # -> payoff (was 53.85)
]


# ============================================================================
# Frame rendering
# ============================================================================

def render_frame(frame_idx):
    t = frame_idx / FPS
    # find scene
    accent = ACCENT_CYAN
    bg_color = BG_DEEP
    scene_fn = None
    scene_a = scene_b = 0
    for (a, b, fn, ac, bg) in SCENES:
        if a <= t < b:
            accent = ac
            bg_color = bg
            scene_fn = fn
            scene_a, scene_b = a, b
            break
    if scene_fn is None:
        accent, bg_color = ACCENT_CYAN, BG_DEEP

    img = make_bg(t, accent, base=bg_color)
    img = add_hex_grid(img, t, accent, alpha=20)

    if scene_fn:
        scene_fn(img, t - scene_a, scene_b - scene_a, accent)

    # Glitch zones — apply RGB shift.
    for (gs, ge, intensity) in GLITCH_ZONES:
        if gs <= t < ge:
            p = (t - gs) / (ge - gs)
            shake_curve = math.sin(p * math.pi)
            dx = int(14 * intensity * shake_curve)
            dy = int(6 * intensity * shake_curve)
            img = rgb_shift(img, dx, dy, opacity=0.85)
            break

    img = add_scanlines(img, alpha=14)
    img = add_grain(img, t, intensity=14)

    img = draw_subtitle(img, t)
    draw_hud(img, t)

    # Flash overlay (scene change pop)
    for (fs, fe, col, inten) in FLASH_ZONES:
        if fs <= t < fe:
            p = (t - fs) / (fe - fs)
            # quick fade-out
            cur_intensity = inten * (1 - p) ** 2
            if cur_intensity > 0.02:
                img = color_flash(img, col, intensity=cur_intensity)
            break

    return img.convert("RGB")


def _render_one(i):
    img = render_frame(i)
    path = f"frames/frame_{i:05d}.png"
    img.save(path, optimize=False)
    return i


def main():
    os.makedirs("frames", exist_ok=True)
    print(f"Rendering {TOTAL_FRAMES} frames at {FPS} fps ({DURATION}s)...")
    procs = max(1, cpu_count() - 1)
    with Pool(procs) as pool:
        for n, _ in enumerate(pool.imap_unordered(_render_one, range(TOTAL_FRAMES)), 1):
            if n % 60 == 0:
                print(f"  rendered {n}/{TOTAL_FRAMES}")
    print("Done.")


if __name__ == "__main__":
    main()
