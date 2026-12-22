#!/usr/bin/env python3
"""Zero-G Ramen Break, Earth in the Window.

A cheerful corgi astronaut slurping instant ramen in zero gravity,
drawn entirely with Pillow. Deterministic: seeded random only.
Writes a 1024x1024 PNG to /output/entry.png.
"""
import io
import math
import os
import random

import sys
import zipfile

try:
    import PIL  # noqa: F401
except ImportError:
    if not os.path.exists("/tmp/pillow-vendor/PIL/__init__.py"):
        os.makedirs("/tmp/pillow-vendor", exist_ok=True)
        with zipfile.ZipFile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor", "pillow-13.0.0-cp313-cp313-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl")) as _wheel:
            _wheel.extractall("/tmp/pillow-vendor")
    sys.path.insert(0, "/tmp/pillow-vendor")
from PIL import Image, ImageDraw, ImageFilter

S = 2                      # supersample factor
W = 1024                   # logical size
SS = W * S                 # supersampled size (2048)
RNG = random.Random(20261223)


# ---------------------------------------------------------------- helpers
def sc(v):
    return v * S


def box(b):
    return [sc(b[0]), sc(b[1]), sc(b[2]), sc(b[3])]


def pts(p):
    return [(sc(x), sc(y)) for x, y in p]


def E(d, b, fill=None, outline=None, width=1):
    d.ellipse(box(b), fill=fill, outline=outline, width=max(1, int(sc(width))))


def RR(d, b, radius, fill=None, outline=None, width=1):
    d.rounded_rectangle(box(b), radius=sc(radius), fill=fill,
                        outline=outline, width=max(1, int(sc(width))))


def POLY(d, p, fill=None, outline=None, width=1):
    d.polygon(pts(p), fill=fill, outline=outline, width=max(1, int(sc(width))))


def LINE(d, p, fill, width=3, joint="curve"):
    d.line(pts(p), fill=fill, width=max(1, int(sc(width))), joint=joint)


def ARC(d, b, start, end, fill, width=3):
    d.arc(box(b), start, end, fill=fill, width=max(1, int(sc(width))))


def CHORD(d, b, start, end, fill=None, outline=None, width=1):
    d.chord(box(b), start, end, fill=fill, outline=outline,
            width=max(1, int(sc(width))))


def PIE(d, b, start, end, fill=None, outline=None, width=1):
    d.pieslice(box(b), start, end, fill=fill, outline=outline,
               width=max(1, int(sc(width))))


def layer():
    return Image.new("RGBA", (SS, SS), (0, 0, 0, 0))


def vgrad(top, bottom, size=SS):
    """Vertical gradient image (RGBA, square)."""
    strip = Image.new("RGB", (1, size))
    px = strip.load()
    for y in range(size):
        t = y / max(1, size - 1)
        px[0, y] = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
    return strip.resize((size, size)).convert("RGBA")


def soft_ellipse(base, b, color, blur=18):
    """Blurred ellipse (glow / soft shadow) composited onto base."""
    ov = layer()
    E(ImageDraw.Draw(ov), b, fill=color)
    ov = ov.filter(ImageFilter.GaussianBlur(sc(blur)))
    base.alpha_composite(ov)


def grad_ellipse(base, b, top, bottom):
    """Ellipse filled with a vertical gradient."""
    grad = vgrad(top, bottom)
    mask = Image.new("L", (SS, SS), 0)
    ImageDraw.Draw(mask).ellipse(box(b), fill=255)
    base.paste(grad, (0, 0), mask)


def wavy(p0, p1, amp, waves, n=60, phase=0.0):
    """Points along a sine-wavy line from p0 to p1."""
    out = []
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length, dx / length
    for i in range(n + 1):
        t = i / n
        off = math.sin(phase + t * waves * 2 * math.pi) * amp * math.sin(t * math.pi)
        out.append((p0[0] + dx * t + nx * off, p0[1] + dy * t + ny * off))
    return out


def spiral(cx, cy, r0, r1, turns, n=90, phase=0.0):
    out = []
    for i in range(n + 1):
        t = i / n
        a = phase + t * turns * 2 * math.pi
        r = r0 + (r1 - r0) * t
        out.append((cx + r * math.cos(a), cy + r * math.sin(a) * 0.72))
    return out


def star(d, cx, cy, r, color):
    E(d, [cx - r, cy - r, cx + r, cy + r], fill=color)
    LINE(d, [(cx - r * 3.2, cy), (cx + r * 3.2, cy)], color, width=max(1, r * 0.55))
    LINE(d, [(cx, cy - r * 3.2), (cx, cy + r * 3.2)], color, width=max(1, r * 0.55))


# ---------------------------------------------------------------- palette
NAVY_TOP = (9, 24, 48)
TEAL_BOT = (23, 66, 78)
WALL_LINE = (70, 130, 145, 160)
METAL = (148, 168, 182, 255)
METAL_DK = (84, 104, 122, 255)
METAL_LT = (205, 222, 232, 255)
ORANGE = (238, 146, 52, 255)
ORANGE_DK = (205, 105, 34, 255)
ORANGE_LT = (252, 183, 96, 255)
CREAM = (255, 244, 224, 255)
PINK = (250, 150, 150, 255)
SUIT = (244, 248, 250, 255)
SUIT_SH = (168, 190, 205, 255)
SUIT_DK = (110, 134, 155, 255)
RED = (214, 48, 49, 255)
RED_DK = (160, 28, 34, 255)
NOODLE = (252, 205, 96, 255)
NOODLE_LT = (255, 230, 150, 255)
NOODLE_DK = (238, 182, 84, 255)
BROWN = (92, 52, 30, 255)
DARK = (38, 30, 34, 255)


# ---------------------------------------------------------------- scene
def draw_cabin(img):
    d = ImageDraw.Draw(img)
    # warm-cool cabin wall panels (gradient base already laid down)
    for x in (36, 250, 790):
        RR(d, [x, 640, x + 190, 985], 26, outline=WALL_LINE, width=3)
    RR(d, [36, 60, 210, 300], 26, outline=WALL_LINE, width=3)
    RR(d, [36, 330, 180, 560], 26, outline=WALL_LINE, width=3)
    # rivets on panels
    for cx, cy in [(60, 84), (186, 84), (60, 276), (186, 276),
                   (60, 664), (202, 664), (814, 664), (956, 664),
                   (60, 960), (202, 960), (814, 960), (956, 960)]:
        E(d, [cx - 6, cy - 6, cx + 6, cy + 6], fill=(120, 165, 178, 200))
        E(d, [cx - 2, cy - 3, cx + 2, cy + 1], fill=(210, 235, 240, 220))
    # blinking panel lights (blank dots) bottom-right + left wall
    lights = [(838, 720, (255, 190, 80, 255)), (882, 720, (110, 235, 170, 255)),
              (926, 720, (255, 110, 110, 255)), (838, 766, (110, 200, 255, 255)),
              (882, 766, (255, 190, 80, 255)), (926, 766, (110, 235, 170, 255)),
              (78, 380, (255, 190, 80, 255)), (118, 380, (110, 235, 170, 255)),
              (78, 424, (255, 110, 110, 255)), (118, 424, (110, 200, 255, 255))]
    for cx, cy, col in lights:
        soft_ellipse(img, [cx - 16, cy - 16, cx + 16, cy + 16],
                     col[:3] + (90,), blur=10)
    d = ImageDraw.Draw(img)
    for cx, cy, col in lights:
        E(d, [cx - 9, cy - 9, cx + 9, cy + 9], fill=col)
        E(d, [cx - 3, cy - 4, cx + 2, cy + 1], fill=(255, 255, 255, 230))
    # warm cabin light wash from upper left
    soft_ellipse(img, [-260, -300, 560, 420], (255, 176, 92, 52), blur=90)


def draw_window(img):
    cx, cy, r = 694, 330, 284
    # cool glow spilling from window into cabin
    soft_ellipse(img, [cx - r - 70, cy - r - 70, cx + r + 70, cy + r + 70],
                 (90, 170, 255, 70), blur=55)
    # space + Earth, clipped to the porthole
    space = vgrad((4, 8, 26), (10, 26, 58))
    sd = ImageDraw.Draw(space)
    for _ in range(80):
        x = RNG.uniform(cx - r, cx + r)
        y = RNG.uniform(cy - r, cy + r)
        if math.hypot(x - cx, y - cy) > r - 8:
            continue
        rad = RNG.choice([1.2, 1.6, 2.2, 3.0])
        a = RNG.randint(120, 255)
        E(sd, [x - rad, y - rad, x + rad, y + rad], fill=(235, 244, 255, a))
    for sx, sy, sr in [(560, 120, 3.4), (905, 250, 3.0), (640, 520, 2.6),
                       (955, 430, 2.8), (520, 300, 2.4)]:
        star(sd, sx, sy, sr, (255, 250, 225, 235))
    # small moon
    E(sd, [842, 108, 902, 168], fill=(226, 230, 236, 255))
    E(sd, [856, 122, 874, 140], fill=(196, 202, 212, 255))
    E(sd, [874, 140, 888, 154], fill=(200, 206, 216, 255))
    E(sd, [848, 144, 860, 156], fill=(204, 210, 220, 255))
    soft_ellipse(space, [832, 98, 912, 178], (220, 232, 255, 60), blur=16)
    # Earth: big blue curve rising from lower part of window
    ex, ey, er = 762, 648, 318
    grad_ellipse(space, [ex - er, ey - er, ex + er, ey + er],
                 (86, 178, 246), (18, 84, 178))
    sd = ImageDraw.Draw(space)
    # continents: clusters of overlapping rounded blobs in pale green,
    # drawn on their own layer and lightly blurred so no hard polygon
    # edges survive; paler inner blobs give a soft two-tone landmass.
    land = layer()
    ld = ImageDraw.Draw(land)
    continent_blobs = [
        # three large soft landmasses only
        [(648, 452, 68, 42), (706, 438, 56, 36), (684, 486, 58, 34),
         (616, 478, 40, 30)],
        [(852, 500, 66, 42), (900, 484, 50, 34), (876, 536, 52, 32)],
        [(714, 566, 56, 34), (762, 552, 42, 28), (690, 592, 38, 24)],
    ]
    for cluster in continent_blobs:
        for cx, cy, rx, ry in cluster:
            E(ld, [cx - rx, cy - ry, cx + rx, cy + ry],
              fill=(116, 198, 140, 255))
        for cx, cy, rx, ry in cluster:
            E(ld, [cx - rx * 0.62, cy - ry * 0.62,
                   cx + rx * 0.62, cy + ry * 0.62],
              fill=(156, 222, 164, 255))
    land = land.filter(ImageFilter.GaussianBlur(sc(2.5)))
    space.alpha_composite(land)
    sd = ImageDraw.Draw(space)
    # cloud wisps: three single soft arcs, kept sparse and natural
    for bx, by, bw in [(668, 428, 180), (838, 478, 160), (730, 552, 190)]:
        ARC(sd, [bx - bw / 2, by - 18, bx + bw / 2, by + 24],
            198, 342, (255, 255, 255, 165), width=9)
    # night-side shading on Earth limb
    soft_ellipse(space, [ex + 60, ey - er - 40, ex + er + 120, ey + er],
                 (6, 20, 60, 120), blur=60)
    # glowing atmosphere rim
    rim = layer()
    rd = ImageDraw.Draw(rim)
    ARC(rd, [ex - er - 4, ey - er - 4, ex + er + 4, ey + er + 4],
        168, 372, (140, 220, 255, 255), width=7)
    rim = rim.filter(ImageFilter.GaussianBlur(sc(5)))
    space.alpha_composite(rim)
    sd = ImageDraw.Draw(space)
    ARC(sd, [ex - er, ey - er, ex + er, ey + er], 175, 365,
        (200, 240, 255, 255), width=3)
    # clip to porthole and paste
    mask = Image.new("L", (SS, SS), 0)
    ImageDraw.Draw(mask).ellipse(box([cx - r, cy - r, cx + r, cy + r]), fill=255)
    img.paste(space, (0, 0), mask)
    # thick riveted metal frame
    d = ImageDraw.Draw(img)
    E(d, [cx - r - 34, cy - r - 34, cx + r + 34, cy + r + 34],
      outline=METAL_DK, width=40)
    E(d, [cx - r - 34, cy - r - 34, cx + r + 34, cy + r + 34],
      outline=METAL, width=30)
    ARC(d, [cx - r - 34, cy - r - 34, cx + r + 34, cy + r + 34],
        120, 300, METAL_LT, width=9)
    ARC(d, [cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6],
        0, 360, (60, 80, 98, 255), width=6)
    for i in range(16):
        a = i / 16 * 2 * math.pi + 0.12
        bx, by = cx + (r + 17) * math.cos(a), cy + (r + 17) * math.sin(a)
        E(d, [bx - 11, by - 11, bx + 11, by + 11], fill=METAL_DK)
        E(d, [bx - 8, by - 8, bx + 8, by + 8], fill=METAL_LT)
        LINE(d, [(bx - 5, by), (bx + 5, by)], METAL_DK, width=3)


def draw_props_back(img):
    d = ImageDraw.Draw(img)
    # drifting spoon, lower right (sole background prop; juice pouch
    # and plant leaf removed as clutter per panel review)
    LINE(d, [(812, 812), (902, 716)], METAL_LT, width=13)
    LINE(d, [(812, 812), (902, 716)], METAL, width=7)
    E(d, [884, 664, 946, 730], fill=METAL_LT)
    E(d, [894, 674, 936, 720], fill=(178, 196, 210, 255))
    E(d, [902, 680, 922, 700], fill=(235, 244, 250, 255))

def draw_tether(img):
    d = ImageDraw.Draw(img)
    # coiled tether curling away to lower-left corner
    pts_all = []
    for i in range(121):
        t = i / 120
        x = 250 - 190 * t + math.sin(t * 5.2 * math.pi) * 34 * (1 - t * 0.4)
        y = 760 + 210 * t + math.cos(t * 5.2 * math.pi) * 20
        pts_all.append((x, y))
    LINE(d, pts_all, (70, 96, 116, 255), width=13)
    LINE(d, pts_all, (150, 180, 198, 255), width=7)
    LINE(d, pts_all, (225, 238, 246, 255), width=2.5)


def draw_corgi(img):
    # soft shadow blob behind corgi on cabin wall
    soft_ellipse(img, [120, 180, 640, 940], (2, 10, 26, 110), blur=45)
    d = ImageDraw.Draw(img)

    # backpack life-support box (behind body, left)
    RR(d, [128, 520, 268, 800], 34, fill=(196, 212, 224, 255),
       outline=SUIT_DK, width=5)
    RR(d, [150, 548, 246, 660], 20, fill=(226, 236, 243, 255))
    for i, col in enumerate([(255, 110, 110, 255), (110, 235, 170, 255),
                             (110, 200, 255, 255)]):
        E(d, [168 + i * 34, 574, 192 + i * 34, 598], fill=col)
    for i in range(3):
        LINE(d, [(162, 690 + i * 30), (234, 690 + i * 30)], SUIT_DK, width=8)
    # antenna with blinking tip
    LINE(d, [(170, 522), (128, 428)], SUIT_DK, width=7)
    soft_ellipse(img, [104, 396, 152, 444], (255, 110, 110, 110), blur=12)
    d = ImageDraw.Draw(img)
    E(d, [114, 406, 142, 434], fill=(255, 110, 110, 255))
    E(d, [120, 411, 130, 421], fill=(255, 255, 255, 235))

    # tail wagging behind body (right side) + motion arcs
    for k, rr in enumerate((58, 86, 114)):
        ARC(d, [520 - rr, 700 - rr, 520 + rr, 700 + rr], -52, 38,
            (255, 220, 170, 200 - k * 55), width=7 - k)
    E(d, [492, 664, 576, 740], fill=ORANGE)
    E(d, [520, 678, 576, 730], fill=CREAM)

    # tiny kicking legs + boots (behind/below suit)
    LINE(d, [(300, 800), (252, 872)], SUIT, width=52)
    LINE(d, [(300, 800), (252, 872)], SUIT_SH, width=52 - 38)
    LINE(d, [(438, 806), (500, 856)], SUIT, width=52)
    E(d, [196, 848, 300, 922], fill=RED)
    E(d, [196, 892, 300, 922], fill=RED_DK)
    E(d, [214, 856, 262, 880], fill=(255, 150, 140, 255))
    E(d, [462, 824, 568, 896], fill=RED)
    E(d, [462, 868, 568, 896], fill=RED_DK)
    E(d, [482, 832, 530, 856], fill=(255, 150, 140, 255))
    # kick motion arcs
    ARC(d, [168, 820, 330, 956], 95, 185, (190, 225, 245, 190), width=6)
    ARC(d, [440, 796, 604, 932], -25, 60, (190, 225, 245, 190), width=6)

    # chubby suit body
    grad_ellipse(img, [188, 492, 548, 862], (252, 254, 255), (196, 216, 230))
    d = ImageDraw.Draw(img)
    E(d, [188, 492, 548, 862], outline=SUIT_DK, width=5)
    # shaded side (cool window light from right, warm from left)
    soft_ellipse(img, [392, 540, 560, 860], (120, 170, 215, 95), blur=34)
    soft_ellipse(img, [176, 520, 340, 760], (255, 196, 130, 70), blur=34)
    d = ImageDraw.Draw(img)
    # cool rim light on the window side of the suit
    ARC(d, [196, 500, 540, 854], -58, 52, (170, 222, 255, 235), width=9)
    ARC(d, [196, 500, 540, 854], 128, 215, (255, 214, 160, 200), width=7)
    # belly seam + belt
    ARC(d, [238, 560, 498, 856], 25, 155, (170, 196, 212, 255), width=5)
    RR(d, [232, 758, 504, 800], 20, fill=(88, 120, 150, 255))
    RR(d, [338, 762, 398, 796], 10, fill=(255, 205, 90, 255))
    RR(d, [354, 772, 382, 788], 5, fill=(214, 160, 50, 255))

    # chest control panel with blank colored buttons
    RR(d, [282, 588, 452, 716], 24, fill=(52, 78, 104, 255),
       outline=(30, 52, 74, 255), width=5)
    RR(d, [298, 604, 436, 656], 14, fill=(140, 225, 240, 255))
    ARC(d, [316, 612, 392, 660], 180, 330, (40, 140, 180, 255), width=6)
    E(d, [398, 618, 420, 640], fill=(255, 190, 80, 255))
    btn_cols = [(255, 110, 110, 255), (110, 235, 170, 255),
                (255, 205, 90, 255), (140, 180, 255, 255)]
    for i, col in enumerate(btn_cols):
        bx = 306 + i * 36
        E(d, [bx, 672, bx + 26, 698], fill=col)
        E(d, [bx + 5, 676, bx + 13, 684], fill=(255, 255, 255, 220))
    # mission patch (blank circle) on chest left
    E(d, [222, 566, 282, 626], fill=(64, 110, 190, 255),
      outline=(255, 205, 90, 255), width=6)
    E(d, [240, 584, 264, 608], fill=(140, 220, 250, 255))
    star(d, 252, 596, 3.2, (255, 255, 255, 255))

    # left arm waving up
    LINE(d, [(232, 606), (140, 522), (112, 428)], SUIT, width=56)
    LINE(d, [(140, 522), (112, 428)], SUIT_SH, width=16)
    E(d, [76, 372, 156, 452], fill=SUIT, outline=SUIT_DK, width=5)
    for fx, fy in [(92, 384), (116, 374), (138, 386)]:
        E(d, [fx - 13, fy - 13, fx + 13, fy + 13], fill=SUIT,
          outline=SUIT_DK, width=4)
    E(d, [102, 402, 132, 432], fill=PINK)
    for k, rr in enumerate((66, 94)):
        ARC(d, [116 - rr, 412 - rr, 116 + rr, 412 + rr], 150, 245,
            (255, 220, 170, 190 - k * 60), width=6)

    # right arm reaching to chopsticks
    LINE(d, [(500, 622), (580, 566), (618, 492)], SUIT, width=56)
    LINE(d, [(580, 566), (618, 492)], SUIT_SH, width=16)

    # ---- head inside helmet ----
    # ears poking up
    POLY(d, [(238, 300), (216, 150), (322, 216)], fill=ORANGE,
         outline=ORANGE_DK, width=5)
    POLY(d, [(248, 272), (238, 186), (298, 226)], fill=PINK)
    POLY(d, [(478, 300), (504, 150), (398, 216)], fill=ORANGE,
         outline=ORANGE_DK, width=5)
    POLY(d, [(468, 272), (482, 186), (422, 226)], fill=PINK)
    # huge head
    grad_ellipse(img, [198, 196, 522, 492], (252, 176, 88), (232, 128, 44))
    d = ImageDraw.Draw(img)
    E(d, [198, 196, 522, 492], outline=ORANGE_DK, width=5)
    soft_ellipse(img, [400, 230, 530, 470], (190, 90, 30, 80), blur=30)
    soft_ellipse(img, [196, 220, 330, 420], (255, 214, 150, 80), blur=30)
    d = ImageDraw.Draw(img)
    # white forehead blaze + muzzle
    POLY(d, [(332, 200), (388, 200), (404, 330), (316, 330)], fill=CREAM)
    E(d, [262, 348, 458, 492], fill=CREAM)
    E(d, [262, 348, 458, 492], outline=(232, 196, 160, 255), width=4)
    # rosy cheeks
    soft_ellipse(img, [222, 372, 310, 440], (252, 130, 130, 150), blur=14)
    soft_ellipse(img, [410, 372, 498, 440], (252, 130, 130, 150), blur=14)
    d = ImageDraw.Draw(img)
    # squeezed-happy eyes (upward arcs) + brows
    ARC(d, [252, 296, 330, 356], 200, 340, DARK, width=11)
    ARC(d, [390, 296, 468, 356], 200, 340, DARK, width=11)
    ARC(d, [262, 272, 320, 306], 205, 335, ORANGE_DK, width=7)
    ARC(d, [400, 272, 458, 306], 205, 335, ORANGE_DK, width=7)
    # nose
    E(d, [330, 372, 390, 416], fill=(52, 36, 40, 255))
    E(d, [342, 378, 364, 392], fill=(255, 255, 255, 220))
    # open happy mouth + tongue out (noodles land here)
    CHORD(d, [316, 398, 428, 492], 15, 165, fill=(120, 44, 48, 255))
    E(d, [348, 446, 414, 510], fill=(250, 120, 140, 255))
    LINE(d, [(381, 458), (381, 496)], (226, 84, 108, 255), width=5)
    ARC(d, [316, 398, 428, 492], 15, 165, DARK, width=6)

    # ---- glass bubble helmet over head ----
    glass = layer()
    gd = ImageDraw.Draw(glass)
    E(gd, [148, 122, 572, 546], fill=(190, 228, 255, 42))
    img.alpha_composite(glass)
    d = ImageDraw.Draw(img)
    E(d, [148, 122, 572, 546], outline=(226, 242, 252, 255), width=10)
    ARC(d, [166, 140, 554, 528], 128, 232, (255, 255, 255, 235), width=14)
    ARC(d, [196, 170, 524, 498], 140, 205, (255, 255, 255, 150), width=8)
    soft_ellipse(img, [196, 150, 330, 280], (255, 255, 255, 90), blur=26)
    d = ImageDraw.Draw(img)
    # helmet neck ring
    E(d, [226, 486, 494, 566], outline=METAL_DK, width=26)
    E(d, [226, 486, 494, 566], outline=METAL, width=17)
    ARC(d, [226, 486, 494, 566], 15, 165, METAL_LT, width=6)
    for bx in (262, 360, 458):
        E(d, [bx - 9, 522, bx + 9, 540], fill=METAL_DK)
        E(d, [bx - 5, 525, bx + 5, 535], fill=METAL_LT)
    # side lamp on helmet
    RR(d, [540, 300, 584, 348], 12, fill=METAL_DK)
    soft_ellipse(img, [548, 292, 636, 360], (255, 226, 150, 110), blur=16)
    d = ImageDraw.Draw(img)
    E(d, [552, 310, 578, 338], fill=(255, 226, 150, 255))


def draw_ramen(img):
    cup_cx, cup_top, cup_bot = 688, 512, 668
    # soft shadow under floating cup
    soft_ellipse(img, [580, 640, 800, 716], (2, 10, 26, 100), blur=22)
    d = ImageDraw.Draw(img)

    # noodle strands stretching from cup swirl to mouth: several thin
    # pale wavy strands with real gaps between them (spacing > width),
    # over a much thinner, softer underlay so they stay separate lines
    # instead of merging into one blocky mass.
    mouth = (398, 438)
    strand_paths = []
    for i, (off, col, wd) in enumerate([
            (-30, NOODLE, 5), (-18, NOODLE_LT, 6), (-6, NOODLE, 5),
            (6, NOODLE_LT, 6), (18, NOODLE, 5), (30, NOODLE_LT, 5)]):
        # arched path: bend upward in the middle so the noodles float
        # in a clear curve from cup up to mouth, not a straight braid
        p0 = (648 + off, 458)
        p1 = (mouth[0] + off // 3, mouth[1] + off // 2)
        path = []
        for j in range(61):
            t = j / 60
            x = p0[0] + (p1[0] - p0[0]) * t
            y = p0[1] + (p1[1] - p0[1]) * t
            y -= math.sin(t * math.pi) * 78          # zero-G arc lift
            y += math.sin(i * 1.15 + t * 3.2 * 2 * math.pi) * 9 * math.sin(t * math.pi)
            path.append((x, y))
        strand_paths.append((path, col, wd))
    for path, col, wd in strand_paths:
        LINE(d, [(x, y + 3) for x, y in path], (140, 92, 44, 150), width=wd + 2)
    for path, col, wd in strand_paths:
        LINE(d, path, col, width=wd)
    # swirl bundle lifted by chopsticks: thin rings with gaps between
    for k, (col, wd) in enumerate([(NOODLE_DK, 7), (NOODLE_LT, 6),
                                   (NOODLE, 5), (NOODLE_LT, 5),
                                   (NOODLE_DK, 4)]):
        LINE(d, spiral(652, 452, 62 - k * 12, 8, 1.6, phase=k * 0.9), col, width=wd)
    # dangling strands from swirl into cup
    for i, x0 in enumerate((606, 626, 646, 666, 686, 704)):
        LINE(d, wavy((x0, 478), (x0 + 8, 528), amp=10, waves=2.4, phase=i * 1.7),
             NOODLE_LT if i % 2 else NOODLE, width=5)
    # paw first, then chopsticks OVER it so the grip reads clearly:
    # handles cross the paw, tips converge pinching the top of the
    # lifted noodle swirl
    E(d, [578, 452, 652, 526], fill=SUIT, outline=SUIT_DK, width=5)
    for fx, fy in [(600, 468), (624, 462)]:
        E(d, [fx - 12, fy - 12, fx + 12, fy + 12], fill=SUIT,
          outline=SUIT_DK, width=4)
    E(d, [602, 482, 630, 510], fill=PINK)
    LINE(d, [(566, 506), (668, 402)], BROWN, width=10)
    LINE(d, [(584, 524), (686, 426)], BROWN, width=10)
    LINE(d, [(566, 506), (668, 402)], (170, 112, 64, 255), width=3)
    LINE(d, [(584, 524), (686, 426)], (170, 112, 64, 255), width=3)
    # noodle ends caught between the chopstick tips
    LINE(d, wavy((662, 408), (648, 452), amp=7, waves=1.8), NOODLE_LT, width=6)
    LINE(d, wavy((682, 428), (664, 462), amp=7, waves=1.8, phase=1.6), NOODLE, width=5)

    # steam curls
    for i, sx in enumerate((622, 688, 748)):
        path = wavy((sx, 496), (sx + (14 if i % 2 else -14), 396),
                    amp=16, waves=1.6, phase=i * 2.1)
        LINE(d, path, (255, 255, 255, 165), width=9)
        LINE(d, path, (255, 255, 255, 220), width=4)

    # instant ramen cup (red, blank label band)
    POLY(d, [(cup_cx - 104, cup_top), (cup_cx + 104, cup_top),
             (cup_cx + 76, cup_bot), (cup_cx - 76, cup_bot)], fill=RED)
    POLY(d, [(cup_cx + 30, cup_top), (cup_cx + 104, cup_top),
             (cup_cx + 76, cup_bot), (cup_cx + 22, cup_bot)], fill=RED_DK)
    POLY(d, [(cup_cx - 104, cup_top), (cup_cx - 58, cup_top),
             (cup_cx - 48, cup_bot), (cup_cx - 76, cup_bot)],
         fill=(238, 92, 84, 255))
    # blank cream label band with a simple blank circle motif
    POLY(d, [(cup_cx - 97, 560), (cup_cx + 97, 560),
             (cup_cx + 88, 618), (cup_cx - 88, 618)], fill=CREAM)
    E(d, [cup_cx - 30, 566, cup_cx + 30, 612], fill=(250, 190, 90, 255))
    LINE(d, spiral(cup_cx, 589, 20, 4, 1.5), NOODLE_DK, width=5)
    # rim + broth surface with toppings
    E(d, [cup_cx - 108, cup_top - 30, cup_cx + 108, cup_top + 30],
      fill=(255, 240, 220, 255), outline=RED_DK, width=5)
    E(d, [cup_cx - 94, cup_top - 22, cup_cx + 94, cup_top + 22],
      fill=(244, 164, 72, 255))
    for k in range(3):
        LINE(d, spiral(cup_cx - 34 + k * 34, cup_top, 22, 5, 1.4, phase=k),
             NOODLE, width=6)
    for gx, gy in [(cup_cx - 62, cup_top - 6), (cup_cx + 58, cup_top + 4),
                   (cup_cx + 8, cup_top - 12)]:
        E(d, [gx - 9, gy - 6, gx + 9, gy + 6], fill=(84, 190, 110, 255))
    # cup bottom shadow line
    ARC(d, [cup_cx - 76, cup_bot - 34, cup_cx + 76, cup_bot + 16],
        20, 160, RED_DK, width=7)


def draw_floating_food(img):
    d = ImageDraw.Draw(img)
    # small narutomaki slice floating near the cup (not by the helmet)
    E(d, [528, 534, 572, 578], fill=(255, 250, 244, 255),
      outline=(240, 170, 180, 255), width=5)
    LINE(d, spiral(550, 556, 15, 3, 1.8), (250, 130, 160, 255), width=6)
    # halved egg drifting
    E(d, [798, 452, 884, 536], fill=(255, 252, 246, 255),
      outline=(232, 216, 196, 255), width=5)
    E(d, [824, 476, 862, 514], fill=(252, 176, 52, 255))
    E(d, [834, 484, 848, 496], fill=(255, 220, 150, 255))
    # just a few peas + broth droplets for zero-G
    for cx, cy, r in [(566, 380, 12), (842, 596, 11), (516, 610, 10)]:
        E(d, [cx - r, cy - r, cx + r, cy + r], fill=(96, 200, 110, 255))
        E(d, [cx - r // 2, cy - r // 2, cx, cy], fill=(190, 245, 190, 255))
    for cx, cy, r in [(540, 452, 9), (736, 420, 8), (806, 560, 7)]:
        E(d, [cx - r, cy - r * 1.25, cx + r, cy + r * 1.25],
          fill=(244, 164, 72, 235))
        E(d, [cx - 3, cy - 6, cx + 2, cy], fill=(255, 236, 200, 255))

def finish(img):
    img = img.resize((W, W), Image.LANCZOS)
    # No grain/speckle overlay: per-pixel noise defeats PNG compression
    # and pushed the file past 1 MiB. The flat shapes, gradients and
    # soft glows carry the finish on their own.
    # subtle vignette
    mask = Image.new("L", (W, W), 0)
    ImageDraw.Draw(mask).ellipse([-W * 0.22, -W * 0.22, W * 1.22, W * 1.22],
                                 fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(90))
    dark = Image.new("RGBA", (W, W), (4, 8, 20, 255))
    img = Image.composite(img, Image.blend(img, dark, 0.55), mask)
    return img.convert("RGB")


def main():
    img = vgrad(NAVY_TOP, TEAL_BOT)
    draw_cabin(img)
    draw_window(img)
    draw_props_back(img)
    draw_tether(img)
    draw_corgi(img)
    draw_ramen(img)
    draw_floating_food(img)
    out = finish(img)
    os.makedirs("/output", exist_ok=True)
    # Deterministic size guard: encode optimized first; only if that is
    # still near the 1 MiB gate, quantize to an adaptive 256-color
    # palette with no dithering (flat illustration colors stay clean
    # and no dither speckle is introduced).
    buf = io.BytesIO()
    out.save(buf, format="PNG", optimize=True)
    if buf.tell() > 950_000:
        dither_none = getattr(getattr(Image, "Dither", Image), "NONE", 0)
        quantized = out.quantize(colors=256, method=Image.MEDIANCUT,
                                 dither=dither_none)
        buf = io.BytesIO()
        quantized.save(buf, format="PNG", optimize=True)
    with open("/output/entry.png", "wb") as fh:
        fh.write(buf.getvalue())


if __name__ == "__main__":
    main()
