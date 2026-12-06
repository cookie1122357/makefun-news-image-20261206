#!/usr/bin/env python3
"""Draw the 6 December 2026 world-news front page (1024x1024 PNG, <=1 MiB).

Pure Pillow drawing: no external images. Every text block is word-wrapped
and auto-fitted, and every text bounding box is asserted inside its panel.
"""
import hashlib
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

W = H = 1024
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")

SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

PAPER = (247, 242, 231, 255)   # newsprint cream
INK = (18, 18, 18, 255)
RED = (178, 34, 28, 255)
GREY = (90, 86, 78, 255)
RULE = (60, 56, 48, 255)
WHITE = (255, 255, 255, 255)

# One accent colour per story panel.
ACCENTS = {
    "lead": (178, 34, 28, 255),
    "pakistan": (146, 94, 20, 255),
    "usa": (24, 66, 128, 255),
    "hormuz": (196, 82, 10, 255),
    "japan": (150, 24, 84, 255),
}

boxes = []  # (x0, y0, x1, y1, label) of every text block, for overlap checks


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(d, text, f, max_w):
    """Greedy word wrap; returns list of lines, each fitting max_w."""
    lines = []
    for para in text.split("\n"):
        words = para.split()
        if not words:
            lines.append("")
            continue
        cur = words[0]
        for w in words[1:]:
            trial = cur + " " + w
            if d.textlength(trial, font=f) <= max_w:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def fit(d, text, path, start_size, max_w, max_h, min_size=12, leading=1.18):
    """Largest font size (<= start_size) whose wrapped text fits max_w x max_h."""
    size = start_size
    while size >= min_size:
        f = font(path, size)
        lines = wrap(d, text, f, max_w)
        total = int(len(lines) * size * leading)
        if total <= max_h and all(
            d.textlength(ln, font=f) <= max_w for ln in lines
        ):
            return f, lines, size
        size -= 1
    raise AssertionError(f"cannot fit text in {max_w}x{max_h}: {text[:40]!r}")


def draw_text_block(d, x, y, max_w, max_h, text, path, start_size,
                    fill=INK, align="left", label="text", leading=1.18,
                    min_size=12):
    f, lines, size = fit(d, text, path, start_size, max_w, max_h,
                         min_size=min_size, leading=leading)
    line_h = int(size * leading)
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=f)
        lx = x if align == "left" else x + (max_w - tw) / 2
        d.text((lx, y + i * line_h), ln, font=f, fill=fill)
    x0 = x
    x1 = x + max_w
    y0 = y
    y1 = y + len(lines) * line_h
    boxes.append((x0, y0, x1, y1, label))
    assert 0 <= x0 and x1 <= W and 0 <= y0 and y1 <= H, f"{label} out of canvas"
    return y1


def panel(d, x, y, w, h, accent, tag, headline, deck, stat, draw_art):
    """One story panel: tag band, headline, deck, big stat, pictogram."""
    assert 0 <= x and x + w <= W and 0 <= y and y + h <= H, "panel out of canvas"
    d.rectangle([x, y, x + w, y + h], fill=WHITE, outline=RULE, width=2)
    # tag band
    band_h = 34
    d.rectangle([x, y, x + w, y + band_h], fill=accent)
    draw_text_block(d, x + 12, y + 5, w - 24, band_h - 6, tag, SANS_B, 22,
                    fill=WHITE, label=f"tag:{tag}", leading=1.0)
    art_x = x + w - 142
    art_y = y + band_h + 6
    draw_art(d, art_x, art_y, 130, 72)
    tx = x + 14
    tw = w - 172
    ycur = y + band_h + 10
    ycur = draw_text_block(d, tx, ycur, tw, 78, headline, SANS_B, 36,
                           label=f"head:{tag}", leading=1.08, min_size=20)
    # deck runs full width below the art (art is only as tall as the headline)
    deck_y = y + band_h + 10 + 80
    draw_text_block(d, tx, deck_y, w - 28, 66, deck, SANS, 20, fill=GREY,
                    label=f"deck:{tag}", leading=1.15, min_size=15)
    # big stat bottom-left
    draw_text_block(d, tx, y + h - 42, w - 28, 38, stat, SANS_B, 32,
                    fill=accent, label=f"stat:{tag}", leading=1.0, min_size=18)


# ---- pictograms (pure shapes) -------------------------------------------

def art_gaza(d, x, y, w, h):
    # skyline + explosion starburst (no backdrop block)
    cx, cy, r = x + 150, y + 34, 30
    pts = []
    for i in range(16):
        ang = math.pi * i / 8
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=(255, 176, 32, 255))
    d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(178, 34, 28, 255))
    for bx, bw, bh in [(0, 52, 96), (58, 44, 128), (108, 56, 84),
                       (170, 48, 118), (224, 52, 92), (282, 18, 70)]:
        d.rectangle([x + bx, y + h - bh, x + bx + bw, y + h],
                    fill=(30, 28, 24, 255))
    # a few lit windows
    for wx, wy in [(x + 70, y + h - 96), (x + 84, y + h - 70),
                   (x + 186, y + h - 88), (x + 236, y + h - 60)]:
        d.rectangle([wx, wy, wx + 8, wy + 10], fill=(255, 200, 60, 255))


def art_mine(d, x, y, w, h):
    # mountains + dark mine mouth
    d.polygon([(x, y + h), (x + 45, y + 8), (x + 95, y + h)],
              fill=(120, 96, 58, 255))
    d.polygon([(x + 60, y + h), (x + 105, y + 26), (x + w, y + h)],
              fill=(146, 94, 20, 255))
    d.pieslice([x + 44, y + 52, x + 96, y + h], 180, 360, fill=(20, 18, 16, 255))


def art_capitol(d, x, y, w, h):
    # US Capitol dome + columns (fits 130x72)
    cx = x + w // 2
    d.pieslice([cx - 30, y + 2, cx + 30, y + 58], 180, 360, fill=(24, 66, 128, 255))
    d.rectangle([cx - 3, y, cx + 3, y + 8], fill=(24, 66, 128, 255))
    d.rectangle([cx - 38, y + 30, cx + 38, y + 38], fill=(24, 66, 128, 255))
    for i in range(5):
        px = cx - 34 + i * 17
        d.rectangle([px, y + 38, px + 7, y + 62], fill=(24, 66, 128, 255))
    d.rectangle([cx - 42, y + 62, cx + 42, y + h], fill=(24, 66, 128, 255))


def art_tanker(d, x, y, w, h):
    # tanker hull + flames + waves (fits 130x72)
    for fx, fh in [(x + 18, 26), (x + 38, 34), (x + 58, 22)]:
        d.polygon([(fx, y + 40), (fx + 8, y + 40 - fh), (fx + 16, y + 40)],
                  fill=(230, 110, 20, 255))
        d.polygon([(fx + 4, y + 40), (fx + 8, y + 40 - fh + 11), (fx + 12, y + 40)],
                  fill=(255, 200, 40, 255))
    d.polygon([(x + 4, y + 40), (x + w - 4, y + 40), (x + w - 18, y + 58),
               (x + 18, y + 58)], fill=(40, 40, 44, 255))
    d.rectangle([x + 76, y + 24, x + 102, y + 40], fill=(60, 60, 66, 255))
    for i in range(4):
        d.arc([x + i * 34, y + 62, x + i * 34 + 30, y + 70], 180, 360,
              fill=(24, 90, 140, 255), width=3)


def art_yen(d, x, y, w, h):
    # rising arrow + yen sign (fits 130x72)
    f = font(SANS_B, 44)
    d.text((x + 4, y), "¥", font=f, fill=(150, 24, 84, 255))
    d.line([x + 52, y + 62, x + 84, y + 30, x + 116, y + 44],
           fill=(150, 24, 84, 255), width=6)
    d.polygon([(x + 116, y + 44), (x + 98, y + 36), (x + 102, y + 56)],
              fill=(150, 24, 84, 255))


def main():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    M = 36  # margin

    # ---- masthead ----
    y = 26
    y = draw_text_block(d, M, y, W - 2 * M, 78, "THE WORLD IN ONE PAGE",
                        SERIF_B, 62, label="masthead", leading=1.0)
    d.rectangle([M, y + 8, W - M, y + 12], fill=RED)
    y = draw_text_block(d, M, y + 22, W - 2 * M, 56, "SUNDAY, 6 DECEMBER 2026",
                        SANS_B, 40, fill=RED, align="center",
                        label="date", leading=1.0)
    y = draw_text_block(d, M, y + 4, W - 2 * M, 30,
                        "ONE DAY  ·  FIVE STORIES  ·  THE NEWS THAT MATTERED",
                        SANS, 20, fill=GREY, align="center",
                        label="kicker", leading=1.0)
    d.rectangle([M, y + 10, W - M, y + 13], fill=RULE)

    # ---- lead story ----
    ly = y + 24
    lh = 268
    d.rectangle([M, ly, W - M, ly + lh], fill=WHITE, outline=RULE, width=2)
    d.rectangle([M, ly, W - M, ly + 36], fill=ACCENTS["lead"])
    draw_text_block(d, M + 12, ly + 5, W - 2 * M - 24, 30,
                    "LEAD  ·  GAZA", SANS_B, 22, fill=WHITE,
                    label="tag:lead", leading=1.0)
    art_gaza(d, W - M - 320, ly + 52, 300, 200)
    tx, tw = M + 16, W - 2 * M - 360
    ycur = draw_text_block(d, tx, ly + 52, tw, 120,
                           "ISRAEL KILLS HAMAS MILITARY CHIEF IN GAZA",
                           SANS_B, 52, label="head:lead", leading=1.05,
                           min_size=30)
    ycur = draw_text_block(d, tx, ycur + 10, tw, 62,
                           "Nafez Sabih, the fifth chief of the armed wing "
                           "since Oct 2023, dies in a pre-dawn strike on a "
                           "Gaza City apartment; six killed.",
                           SANS, 22, fill=GREY, label="deck:lead",
                           leading=1.18, min_size=16)
    draw_text_block(d, tx, ly + lh - 46, tw, 40, "5TH CHIEF KILLED",
                    SANS_B, 32, fill=ACCENTS["lead"], label="stat:lead",
                    leading=1.0, min_size=18)

    # ---- 2x2 grid ----
    gy = ly + lh + 18
    gh = (H - 52 - gy) // 2 - 9
    gw = (W - 2 * M - 18) // 2
    stories = [
        ("pakistan", "PAKISTAN", "8 HOSTAGES KILLED AT REKO DIQ MINE",
         "Militants storm Barrick's copper-gold camp; 1,000+ workers "
         "rescued, mine shut down.", "8 DEAD · 1,000 RESCUED", art_mine),
        ("usa", "UNITED STATES", "SCHUMER TO RETIRE IN 2028",
         "The Senate's top Democrat ends a near 50-year run in Congress.",
         "NEARLY 50 YEARS", art_capitol),
        ("hormuz", "STRAIT OF HORMUZ", "FIVE TANKERS ABLAZE IN HORMUZ",
         "F-16 down near the strait; its pilot is rescued by a drone boat.",
         "5 TANKERS ON FIRE", art_tanker),
        ("japan", "JAPAN", "BANK OF JAPAN TO LIFT RATE TO 1.5%",
         "Kyodo: a hike is planned next week as the yen slides.",
         "RATE 1.5%", art_yen),
    ]
    for i, (key, tag, head, deck, stat, art) in enumerate(stories):
        px = M + (i % 2) * (gw + 18)
        py = gy + (i // 2) * (gh + 18)
        panel(d, px, py, gw, gh, ACCENTS[key], tag, head, deck, stat, art)

    # ---- footer ----
    fy = H - 44
    d.rectangle([M, fy - 8, W - M, fy - 5], fill=RULE)
    draw_text_block(d, M, fy, W - 2 * M, 24,
                    "Sources: AP · Reuters · The New York Times · Dawn · "
                    "Al Jazeera · Kyodo  —  As reported on Sunday 6 Dec 2026",
                    SANS, 17, fill=GREY, align="center", label="footer",
                    leading=1.0, min_size=12)

    # ---- overlap assertions: no two text boxes may intersect ----
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            overlap = (a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3])
            assert not overlap, f"text overlap: {a[4]} vs {b[4]}"

    img.save(OUT, format="PNG", optimize=True)
    data = open(OUT, "rb").read()
    assert len(data) <= 1048576, f"entry.png {len(data)} bytes > 1 MiB"
    im2 = Image.open(OUT)
    assert im2.size == (1024, 1024), im2.size
    print(f"entry.png: {len(data)} bytes, 1024x1024, "
          f"sha256={hashlib.sha256(data).hexdigest()}")
    # 300px legibility preview
    img.resize((300, 300)).save(
        os.path.join(os.path.dirname(OUT), "entry-300px.png"))
    print("wrote entry-300px.png preview")


if __name__ == "__main__":
    main()
