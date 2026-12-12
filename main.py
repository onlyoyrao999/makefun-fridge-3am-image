#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

Draws a 1024x1024 PNG of a fridge's secret 3 a.m. night life using only the
Python standard library (the grader sandbox has no Pillow and no fonts):
the scene is painted into an RGB pixel buffer with hand-written shape
helpers, then encoded as PNG with zlib + struct.

Output: /output/entry.png (override with the ENTRY_OUTPUT env var for tests).
"""
import math
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


# ---------------------------------------------------------------- primitives
def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c


def blend_px(x, y, c, a):
    """Alpha-blend colour c over the current pixel, a in 0..1."""
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = int(buf[i] * (1 - a) + c[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + c[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + c[2] * a)


def rect(x0, y0, x1, y1, c):
    x0, x1 = max(0, int(x0)), min(W, int(x1))
    row = bytes(c) * max(0, x1 - x0)
    for y in range(max(0, int(y0)), min(H, int(y1))):
        i = (y * W + x0) * 3
        buf[i:i + len(row)] = row


def vgrad(x0, y0, x1, y1, top, bottom):
    """Vertical gradient rectangle."""
    span = max(1, y1 - y0 - 1)
    for y in range(y0, y1):
        t = (y - y0) / span
        c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
        rect(x0, y, x1, y + 1, c)


def ellipse(cx, cy, rx, ry, c, alpha=1.0):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        if alpha >= 1.0:
            rect(cx - dx, y, cx + dx + 1, y + 1, c)
        else:
            for x in range(int(cx - dx), int(cx + dx) + 1):
                blend_px(x, y, c, alpha)


def circle(cx, cy, r, c, alpha=1.0):
    ellipse(cx, cy, r, r, c, alpha)


def ring(cx, cy, r, width, c):
    for y in range(int(cy - r), int(cy + r) + 1):
        for x in range(int(cx - r), int(cx + r) + 1):
            d = math.hypot(x - cx, y - cy)
            if r - width <= d <= r:
                px(x, y, c)


def line(x0, y0, x1, y1, width, c):
    steps = int(max(abs(x1 - x0), abs(y1 - y0))) * 2 + 1
    r = width / 2
    for s in range(steps + 1):
        t = s / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, c)


def poly(points, c, alpha=1.0):
    """Filled polygon via scanline even-odd fill."""
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            if alpha >= 1.0:
                rect(nodes[i], y, nodes[i + 1] + 1, y + 1, c)
            else:
                for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                    blend_px(x, y, c, alpha)


def rrect(x0, y0, x1, y1, r, c):
    """Rounded rectangle."""
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)


def glow(cx, cy, rx, ry, c, strength=0.55):
    """Soft radial glow, strongest at the centre."""
    for y in range(int(cy - ry), int(cy + ry) + 1):
        for x in range(int(cx - rx), int(cx + rx) + 1):
            d = math.hypot((x - cx) / rx, (y - cy) / ry)
            if d < 1:
                blend_px(x, y, c, strength * (1 - d) ** 2)


# ------------------------------------------------------------------- palette
INK = (38, 34, 52)
CREAM = (255, 243, 214)
WARM = (255, 205, 110)
GLOW = (255, 190, 90)
PINK = (244, 130, 160)
RED = (214, 64, 74)
TEAL = (84, 190, 178)
BLUE = (96, 150, 220)
GREEN = (122, 200, 110)
PURPLE = (150, 118, 214)


def face(cx, cy, s=1.0, happy=True):
    """Simple cute face: dot eyes, smile, blush."""
    for dx in (-13, 13):
        circle(cx + dx * s, cy, 4.2 * s, INK)
        circle(cx + dx * s + 1.5 * s, cy - 1.5 * s, 1.5 * s, (255, 255, 255))
    if happy:  # open smile: small filled half-disc
        for a in range(15, 166, 6):
            t = math.radians(a)
            circle(cx + 9 * s * math.cos(t), cy + 7 * s + 8 * s * math.sin(t),
                   2.4 * s, INK)
        ellipse(cx, cy + 12 * s, 5 * s, 3.4 * s, (150, 60, 70))
    for dx in (-24, 24):
        ellipse(cx + dx * s, cy + 9 * s, 7 * s, 4 * s, PINK, alpha=0.55)


def arm(x0, y0, x1, y1, c=INK):
    line(x0, y0, x1, y1, 6, c)
    circle(x1, y1, 6, c)


def music_note(x, y, c, s=1.0):
    ellipse(x, y, 11 * s, 8 * s, c)
    line(x + 10 * s, y - 2 * s, x + 10 * s, y - 42 * s, 4.5 * s, c)
    poly([(x + 10 * s, y - 42 * s), (x + 30 * s, y - 34 * s),
          (x + 30 * s, y - 18 * s), (x + 10 * s, y - 26 * s)], c)


# --------------------------------------------------------------------- scene
def draw():
    # Night kitchen: wall gradient + floor.
    vgrad(0, 0, W, 812, (13, 18, 44), (30, 38, 74))
    vgrad(0, 812, W, H, (44, 34, 52), (24, 19, 34))
    rect(0, 806, W, 814, (18, 20, 40))
    for i in range(7):  # floor boards
        y = 840 + i * 28
        line(0, y, W, y - 10, 2, (34, 27, 44))

    # Window with moon and stars (left).
    rrect(56, 84, 308, 396, 14, (52, 60, 96))
    vgrad(72, 100, 292, 380, (10, 16, 48), (26, 34, 78))
    stars = [(100, 140), (150, 118), (262, 132), (120, 300), (268, 320),
             (210, 110), (92, 220), (278, 230), (180, 340), (130, 356)]
    for sx, sy in stars:
        circle(sx, sy, 3, (255, 246, 200))
        line(sx - 8, sy, sx + 8, sy, 2, (255, 246, 200))
        line(sx, sy - 8, sx, sy + 8, 2, (255, 246, 200))
    circle(222, 178, 44, (250, 238, 190))          # moon
    circle(244, 162, 40, (16, 23, 60))             # crescent bite
    rect(176, 100, 188, 380, (52, 60, 96))         # mullions
    rect(72, 232, 292, 244, (52, 60, 96))
    poly([(56, 84), (116, 84), (96, 396), (56, 396)], (96, 58, 96))   # curtains
    poly([(308, 84), (248, 84), (268, 396), (308, 396)], (96, 58, 96))
    rect(44, 392, 320, 408, (64, 72, 112))         # sill

    # Clock showing 3:00 (top right).
    circle(884, 150, 76, (70, 58, 92))
    circle(884, 150, 66, CREAM)
    for h in range(12):
        a = math.radians(h * 30 - 90)
        circle(884 + 54 * math.cos(a), 150 + 54 * math.sin(a),
               5 if h % 3 == 0 else 3, INK)
    line(884, 150, 884, 104, 7, INK)               # minute hand up
    line(884, 150, 922, 150, 9, RED)               # hour hand on 3
    circle(884, 150, 8, INK)

    # Hanging sign: "3 AM" in block letters.
    rrect(408, 44, 668, 138, 16, (40, 34, 64))
    rrect(418, 54, 658, 128, 12, (24, 22, 46))
    block_text("3 AM", 452, 68, 9, WARM)

    # Light spilling from the fridge across the floor.
    poly([(380, 812), (712, 812), (920, 1024), (180, 1024)], GLOW, alpha=0.10)
    poly([(392, 812), (700, 812), (880, 1024), (220, 1024)], GLOW, alpha=0.16)
    poly([(430, 812), (670, 812), (780, 1024), (330, 1024)], GLOW, alpha=0.16)
    ellipse(552, 940, 240, 66, (255, 214, 140), alpha=0.14)

    # Fridge body (open, glowing interior).
    glow(545, 520, 430, 420, GLOW, strength=0.35)
    rrect(356, 196, 724, 830, 26, (86, 128, 150))          # outer shell
    rrect(368, 208, 712, 818, 20, (64, 102, 124))
    vgrad(386, 226, 694, 800, (255, 236, 190), (255, 205, 130))  # interior
    for vx in range(420, 694, 46):                         # back-wall ribs
        rect(vx, 246, vx + 5, 800, (250, 222, 168))
    rect(386, 226, 694, 246, (255, 248, 220))              # top light strip
    bulb_cols = [PINK, TEAL, WARM, PURPLE, GREEN, RED]
    for i in range(9):                                     # party string lights
        bx = 404 + i * 34
        by = 252 + (10 if i % 2 else 0)
        line(bx - 17, by - 8, bx, by, 2, (120, 96, 70))
        glow(bx, by + 6, 20, 20, bulb_cols[i % 6], strength=0.35)
        circle(bx, by + 6, 6, bulb_cols[i % 6])
    glow(540, 330, 280, 240, (255, 240, 200), strength=0.5)
    for sy in (428, 592, 736):                             # shelves
        rect(386, sy, 694, sy + 12, (240, 222, 180))
        rect(386, sy + 12, 694, sy + 17, (214, 186, 138))
    rect(386, 786, 694, 800, (240, 222, 180))              # crisper line
    rect(404, 828, 470, 844, INK)                         # feet
    rect(612, 828, 678, 844, INK)

    # Open door, swung toward the viewer on the right.
    poly([(724, 226), (902, 306), (902, 742), (724, 812)], (74, 114, 136))
    poly([(738, 252), (886, 322), (886, 716), (738, 782)], (255, 228, 172))
    for i, by in enumerate((420, 560, 680)):               # door bins
        t = (by - 252) / 530
        lx = 738 + (738 - 738) * t
        poly([(748, by), (876, by + 34), (876, by + 66), (748, by + 40)],
             (240, 214, 164))
    # Bottles and jars sitting in the door bins.
    bottle(790, 436, TEAL)
    bottle(838, 448, RED)
    jar(796, 576, PURPLE, s=0.8)
    bottle(846, 590, GREEN)
    jar(800, 696, (240, 160, 60), s=0.8)
    for ex in (842, 866):                           # spare eggs, bottom bin
        ellipse(ex, 682, 13, 16, (252, 248, 238))
    for by in (420, 560, 680):                      # translucent bin fronts
        poly([(748, by + 16), (876, by + 48), (876, by + 66), (748, by + 40)],
             (255, 246, 224), alpha=0.38)
        line(748, by + 16, 876, by + 48, 4, (232, 204, 156))

    # Soft shadows grounding every character on its shelf.
    for sx, sy, sr in ((478, 430, 52), (592, 430, 44), (664, 430, 40),
                       (472, 594, 66), (598, 594, 60), (670, 594, 26),
                       (462, 738, 44), (566, 738, 50), (650, 738, 34)):
        ellipse(sx, sy, sr, 9, (176, 128, 72), alpha=0.35)

    # ---- Shelf 1 (y=428): milk carton partying + jam jar + egg
    milk_carton(478, 428)
    jar(592, 428, RED)
    egg(664, 428)

    # ---- Shelf 2 (y=592): cheese wedge dancing + cake slice + carrot
    cheese(472, 592)
    cake_slice(598, 592)
    carrot(670, 592)

    # ---- Shelf 3 (y=736): pickle jar, cupcake, bottle
    jar(462, 736, GREEN)
    cupcake(566, 736)
    bottle(650, 736, BLUE)

    # Music notes + confetti floating in the glow.
    music_note(430, 330, PURPLE)
    music_note(660, 320, RED, s=0.85)
    music_note(548, 500, TEAL, s=0.8)
    confetti = [(420, 280, PINK), (470, 262, TEAL), (620, 268, PURPLE),
                (668, 452, PINK), (416, 470, WARM), (640, 640, TEAL),
                (430, 648, RED), (560, 282, GREEN), (700, 540, WARM)]
    for cx, cy, c in confetti:
        rect(cx - 7, cy - 3, cx + 7, cy + 3, c)

    # Disco ball hanging inside the fridge: it really is a party in there.
    line(540, 246, 540, 262, 3, (120, 110, 140))
    circle(540, 292, 29, (196, 200, 226))
    for dx, dy, c in ((-16, -14, PINK), (4, -20, TEAL), (18, -6, WARM),
                      (-20, 6, TEAL), (0, 2, PURPLE), (16, 14, PINK),
                      (-8, 18, WARM), (8, -2, (255, 255, 255))):
        circle(540 + dx, 292 + dy, 7, c, alpha=0.85)
    ring(540, 292, 29, 2, (140, 146, 180))
    for sx, sy in ((492, 262), (592, 270), (540, 338)):
        line(sx - 9, sy, sx + 9, sy, 2, (255, 250, 220))
        line(sx, sy - 9, sx, sy + 9, 2, (255, 250, 220))

    # Framed fish picture + plant shelf on the quiet left wall.
    rrect(92, 478, 282, 628, 10, (70, 58, 92))
    rect(106, 492, 268, 614, (24, 32, 64))
    ellipse(178, 556, 52, 26, TEAL)                        # fish
    poly([(224, 556), (256, 528), (256, 584)], TEAL)
    circle(146, 548, 6, INK)
    for bx, by in ((128, 516), (150, 504), (238, 512)):
        ring(bx, by, 7, 2, (150, 190, 230))
    rect(84, 676, 292, 688, (64, 72, 112))                 # shelf
    poly([(150, 676), (196, 676), (188, 632), (158, 632)], (196, 96, 72))
    for dx, dy in ((-22, -10), (0, -18), (22, -10), (-10, -24), (12, -26)):
        line(173, 634, 173 + dx, 634 + dy, 6, (72, 160, 96))
        ellipse(173 + dx, 630 + dy, 13, 8, GREEN)
    rrect(228, 640, 262, 676, 6, PURPLE)                   # mug
    ring(268, 658, 11, 4, PURPLE)

    # Rug under the cat + paw prints sneaking toward the light.
    ellipse(200, 962, 158, 36, (84, 58, 104), alpha=0.75)
    ellipse(200, 962, 118, 25, (104, 72, 124), alpha=0.75)
    for paw_x, paw_y in ((320, 928), (372, 902), (330, 876), (392, 852)):
        ellipse(paw_x, paw_y, 11, 8, (250, 220, 170), alpha=0.5)
        for toe in (-9, 0, 9):
            circle(paw_x + toe, paw_y - 11, 4, (250, 220, 170), alpha=0.5)

    # Cat silhouette watching from the dark (bottom left).
    cat(196, 946)

    # Soft vignette corners.
    glow(0, 0, 420, 420, (0, 0, 10), strength=0.35)
    glow(W, H, 460, 460, (0, 0, 10), strength=0.30)


# ---------------------------------------------------------------- characters
def milk_carton(cx, base):
    arm(cx - 34, base - 78, cx - 66, base - 122)   # arms up, partying
    arm(cx + 34, base - 78, cx + 66, base - 122)
    rect(cx - 38, base - 118, cx + 38, base, (250, 250, 246))
    poly([(cx - 38, base - 118), (cx, base - 152), (cx + 38, base - 118)],
         (96, 150, 220))                            # folded roof
    rect(cx - 38, base - 52, cx + 38, base - 34, BLUE)
    circle(cx, base - 86, 19, (196, 224, 250))      # label badge
    face(cx, base - 86, s=0.85)
    poly([(cx - 16, base - 146), (cx + 2, base - 196), (cx + 20, base - 146)],
         PINK)                                      # party hat
    circle(cx + 2, base - 198, 8, WARM)


def jar(cx, base, c, s=1.0):
    arm(cx - 30 * s, base - 52 * s, cx - 56 * s, base - 86 * s)
    arm(cx + 30 * s, base - 52 * s, cx + 58 * s, base - 30 * s)
    rrect(cx - 34 * s, base - 92 * s, cx + 34 * s, base, 12 * s, c)
    ellipse(cx - 20 * s, base - 50 * s, 6 * s, 32 * s, (255, 255, 255), alpha=0.35)
    rrect(cx - 38 * s, base - 108 * s, cx + 38 * s, base - 88 * s, 6 * s,
          (240, 200, 90))                           # lid
    face(cx + 4 * s, base - 48 * s, s=0.9 * s)


def egg(cx, base):
    ellipse(cx, base - 44, 34, 46, (252, 248, 238))
    circle(cx, base - 34, 17, (250, 190, 70))       # yolk belly
    arm(cx - 30, base - 52, cx - 54, base - 84)
    arm(cx + 30, base - 52, cx + 56, base - 78)
    face(cx, base - 66, s=0.8)


def cheese(cx, base):
    line(cx - 18, base - 6, cx - 30, base + 16, 7, INK)   # dancing legs
    line(cx + 22, base - 6, cx + 40, base + 12, 7, INK)
    ellipse(cx - 34, base + 18, 11, 6, RED)
    ellipse(cx + 44, base + 14, 11, 6, RED)
    poly([(cx - 62, base), (cx + 58, base), (cx + 58, base - 92)],
         (250, 196, 64))                            # wedge
    poly([(cx - 62, base), (cx + 58, base), (cx + 58, base - 18)],
         (240, 172, 44))
    for hx, hy, hr in ((cx + 30, base - 62, 11), (cx + 6, base - 34, 8),
                       (cx + 40, base - 26, 7), (cx - 24, base - 16, 6)):
        circle(hx, hy, hr, (232, 158, 40))          # holes
    arm(cx + 52, base - 70, cx + 84, base - 108)
    face(cx + 26, base - 44, s=0.9)


def cake_slice(cx, base):
    poly([(cx - 58, base), (cx + 52, base), (cx + 52, base - 94)],
         (244, 186, 138))                           # sponge wedge
    poly([(cx - 30, base - 24), (cx + 52, base - 24), (cx + 52, base - 40),
          (cx - 12, base - 40)], (255, 246, 230))   # cream filling layer
    line(cx - 58, base - 2, cx + 52, base - 94, 9, (252, 150, 184))  # frosting
    line(cx + 52, base - 94, cx + 52, base, 8, (252, 172, 202))
    circle(cx + 32, base - 104, 13, RED)            # cherry
    line(cx + 32, base - 114, cx + 44, base - 130, 4, (90, 60, 40))
    circle(cx + 27, base - 109, 4, (255, 200, 200))
    arm(cx + 48, base - 46, cx + 78, base - 80)
    face(cx + 16, base - 62, s=0.85)


def carrot(cx, base):
    poly([(cx - 20, base - 92), (cx + 20, base - 92), (cx, base)],
         (244, 128, 52))
    for dx in (-14, 0, 14):                         # leafy top
        line(cx, base - 92, cx + dx, base - 126, 7, GREEN)
    line(cx - 12, base - 62, cx + 8, base - 62, 4, (214, 100, 36))
    line(cx - 8, base - 38, cx + 6, base - 38, 4, (214, 100, 36))
    face(cx, base - 74, s=0.65)


def cupcake(cx, base):
    poly([(cx - 38, base - 52), (cx + 38, base - 52), (cx + 28, base),
          (cx - 28, base)], (150, 100, 200))        # wrapper
    for dx in (-20, -7, 7, 20):
        line(cx + dx, base - 48, cx + dx * 0.8, base - 4, 4, (126, 80, 172))
    ellipse(cx, base - 62, 44, 26, (252, 200, 216))  # frosting
    ellipse(cx, base - 84, 30, 20, (252, 214, 228))
    circle(cx, base - 104, 11, RED)
    arm(cx - 36, base - 40, cx - 62, base - 70)
    arm(cx + 36, base - 40, cx + 62, base - 70)
    face(cx, base - 30, s=0.8)


def bottle(cx, base, c):
    rrect(cx - 24, base - 92, cx + 24, base, 10, c)
    rect(cx - 10, base - 124, cx + 10, base - 88, c)
    rect(cx - 12, base - 136, cx + 12, base - 122, (240, 200, 90))
    ellipse(cx - 13, base - 48, 5, 34, (255, 255, 255), alpha=0.4)
    face(cx + 3, base - 52, s=0.75)


def cat(cx, base):
    c = (16, 15, 28)
    ellipse(cx, base - 52, 62, 56, c)               # body
    circle(cx + 6, base - 128, 42, c)               # head
    poly([(cx - 30, base - 156), (cx - 22, base - 196), (cx + 2, base - 164)], c)
    poly([(cx + 16, base - 166), (cx + 40, base - 196), (cx + 44, base - 154)], c)
    for s in range(40):                             # curled tail
        t = s / 40
        circle(cx - 58 - 46 * math.sin(t * 2.4), base - 14 - 60 * t, 11, c)
    ellipse(cx + 44, base - 10, 30, 12, c)          # paw
    for dx in (-14, 22):                            # glowing eyes
        ellipse(cx + dx, base - 132, 6, 9, (250, 214, 110))
        ellipse(cx + dx, base - 132, 2.4, 7, INK)
    line(cx + 4, base - 112, cx + 12, base - 112, 3, (120, 110, 140))


# --------------------------------------------------------------- block text
GLYPHS = {
    "3": ["01110", "10001", "00001", "00110", "00001", "10001", "01110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    " ": ["00000"] * 7,
}


def block_text(text, x, y, cell, c):
    cx = x
    for ch in text:
        glyph = GLYPHS[ch]
        for r, row in enumerate(glyph):
            for col, bit in enumerate(row):
                if bit == "1":
                    rect(cx + col * cell, y + r * cell,
                         cx + (col + 1) * cell - 1, y + (r + 1) * cell - 1, c)
        cx += 6 * cell


# ------------------------------------------------------------------ PNG out
def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw += buf[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    draw()
    path = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
    size = write_png(path)
    print(f"wrote {path}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
