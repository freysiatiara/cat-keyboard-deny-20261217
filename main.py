#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

One original picture, drawn from scratch with the Python standard library
only: a close-up orange tabby caught on a keyboard, wide innocent eyes
staring at the viewer, one paw raised palm-out in denial while the other
paw is still planted on a sunk key, monitor glow with typed gibberish
behind it. Writes a single PNG to /output/entry.png.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersample factor, downsampled at the end
CW, CH = W * SS, H * SS
rows = [bytearray(CW * 3) for _ in range(CH)]


def C(hexstr):
    return bytes((int(hexstr[0:2], 16), int(hexstr[2:4], 16),
                  int(hexstr[4:6], 16)))


def span(x0, x1, y, color):
    if y < 0 or y >= CH:
        return
    x0 = max(0, int(round(x0 * SS)))
    x1 = min(CW - 1, int(round(x1 * SS)))
    if x1 < x0:
        return
    rows[y][x0 * 3:(x1 + 1) * 3] = color * (x1 - x0 + 1)


def blend_span(x0, x1, y, color, alpha):
    if y < 0 or y >= CH:
        return
    x0 = max(0, int(round(x0 * SS)))
    x1 = min(CW - 1, int(round(x1 * SS)))
    r, g, b = color
    row = rows[y]
    ia = 1.0 - alpha
    for x in range(x0, x1 + 1):
        i = x * 3
        row[i] = int(row[i] * ia + r * alpha)
        row[i + 1] = int(row[i + 1] * ia + g * alpha)
        row[i + 2] = int(row[i + 2] * ia + b * alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    y0 = int((cy - ry) * SS)
    y1 = int((cy + ry) * SS)
    for yy in range(y0, y1 + 1):
        t = (yy / SS - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        if alpha >= 1.0:
            span(cx - dx, cx + dx, yy, color)
        else:
            blend_span(cx - dx, cx + dx, yy, color, alpha)


def poly(points, color):
    ys = [p[1] for p in points]
    y0, y1 = int(min(ys) * SS), int(max(ys) * SS)
    n = len(points)
    for yy in range(y0, y1 + 1):
        y = yy / SS
        xs = []
        for i in range(n):
            x1, yy1 = points[i]
            x2, yy2 = points[(i + 1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                xs.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(xs[i], xs[i + 1], yy, color)


def rrect(x0, y0, x1, y1, r, color):
    for yy in range(int(y0 * SS), int(y1 * SS) + 1):
        y = yy / SS
        if y < y0 + r:
            dy = y0 + r - y
        elif y > y1 - r:
            dy = y - (y1 - r)
        else:
            dy = 0
        inset = r - math.sqrt(max(0.0, r * r - dy * dy)) if dy else 0
        span(x0 + inset, x1 - inset, yy, color)


def line(x1, y1, x2, y2, width, color):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist / max(1.0, width * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                width / 2, width / 2, color)


def polyline(points, width, color):
    for i in range(len(points) - 1):
        line(points[i][0], points[i][1], points[i + 1][0],
             points[i + 1][1], width, color)


def arc(cx, cy, rx, ry, a0, a1, width, color):
    pts = []
    steps = max(8, int(abs(a1 - a0) * 40))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    polyline(pts, width, color)


def lerp_color(c1, c2, t):
    return bytes(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


# palette
INK = C("1d2733")
ROOM_TOP = C("14202e")
ROOM_BOT = C("274b57")
GLOW = C("bfeef2")
SCREEN = C("dff7f4")
SCREEN_LINE = C("2e7d8c")
DESK = C("3a2e35")
DESK_EDGE = C("57424a")
KB_BODY = C("232a38")
KB_EDGE = C("39445c")
KEY = C("cfd9e4")
KEY_SHADE = C("9fb0c4")
KEY_GLYPH = C("5a6b82")
FUR = C("f08c2e")
FUR_DARK = C("c96a1b")
FUR_DEEP = C("a85412")
CREAM = C("fff1dc")
PINK = C("f28bab")
PINK_DARK = C("d95f86")
EYE_GREEN = C("3fae6a")
WHITE = C("ffffff")
RED_KEY = C("e5484d")


def background():
    for yy in range(CH):
        t = yy / CH
        rows[yy][:] = lerp_color(ROOM_TOP, ROOM_BOT, t) * CW
    # soft pool of monitor light, upper right
    for i in range(6):
        ellipse(770, 250, 430 - i * 55, 330 - i * 42, GLOW, alpha=0.05)


def monitor():
    # stand + bezel, behind the cat, upper right
    poly([(700, 470), (860, 470), (890, 545), (670, 545)], INK)
    rrect(545, 55, 995, 480, 26, INK)
    rrect(565, 75, 975, 438, 16, SCREEN)
    # gibberish the cat just typed: uneven squiggle lines, no real words
    widths = [300, 355, 260, 380, 210, 340, 150]
    for i, w in enumerate(widths):
        y = 118 + i * 42
        x = 600
        seg = 0
        while x < 600 + w:
            segw = 26 + ((i * 37 + seg * 53) % 44)
            rrect(x, y, min(x + segw, 600 + w), y + 15, 7, SCREEN_LINE)
            x += segw + 16
            seg += 1
    # blinking-cursor block at the end of the last line + a sent bubble
    rrect(762, 370, 786, 398, 4, RED_KEY)
    rrect(806, 96, 952, 150, 18, C("8fd8de"))
    poly([(838, 148), (866, 148), (842, 176)], C("8fd8de"))
    for i, w in enumerate((104, 78)):
        rrect(826, 112 + i * 20, 826 + w, 124 + i * 20, 6, SCREEN_LINE)


def desk_and_keyboard():
    poly([(0, 690), (1024, 650), (1024, 1024), (0, 1024)], DESK)
    poly([(0, 690), (1024, 650), (1024, 672), (0, 714)], DESK_EDGE)
    # keyboard slab in perspective, foreground
    poly([(70, 712), (954, 712), (1006, 1006), (18, 1006)], KB_EDGE)
    poly([(82, 724), (942, 724), (990, 992), (34, 992)], KB_BODY)
    # keycap rows: quads interpolated between the slab's slanted sides
    row_tops = [738, 796, 858, 924]
    row_h = [46, 50, 54, 56]
    for r in range(4):
        yt, yb = row_tops[r], row_tops[r] + row_h[r]
        # slab half-width grows toward the viewer
        def side_x(y, left):
            t = (y - 724) / (992 - 724)
            return (82 - 48 * t) if left else (942 + 48 * t)
        cols = 11 if r < 3 else 7
        xl, xr = side_x(yt, True) + 18, side_x(yt, False) - 18
        cell = (xr - xl) / cols
        for cidx in range(cols):
            if r == 3 and cidx in (2, 3, 4):
                continue  # spacebar spans these
            kx0 = xl + cidx * cell + 5
            kx1 = xl + (cidx + 1) * cell - 5
            grow = (yb - yt) * 0.06
            poly([(kx0, yt), (kx1, yt), (kx1 + grow, yb), (kx0 - grow, yb)],
                 KEY_SHADE)
            poly([(kx0 + 3, yt + 3), (kx1 - 3, yt + 3),
                  (kx1 + grow - 3, yb - 9), (kx0 - grow + 3, yb - 9)], KEY)
            # tiny glyph dash so caps read as keys, never as text
            gx = (kx0 + kx1) / 2
            rrect(gx - 9, yt + 13, gx + 9, yt + 20, 3, KEY_GLYPH)
        if r == 3:
            sx0, sx1 = xl + 2 * cell + 5, xl + 5 * cell - 5
            poly([(sx0, yt), (sx1, yt), (sx1 + 3, yb), (sx0 - 3, yb)],
                 KEY_SHADE)
            poly([(sx0 + 3, yt + 3), (sx1 - 3, yt + 3),
                  (sx1, yb - 9), (sx0, yb - 9)], KEY)


def cat():
    # tail curling up on the right, cream tip
    polyline([(660, 720), (820, 690), (895, 585), (890, 470)], 58, FUR_DARK)
    ellipse(890, 462, 29, 38, CREAM)
    for x, y in ((845, 640), (888, 545)):
        line(x - 24, y + 14, x + 24, y - 14, 15, FUR_DEEP)
    # body loafing over the back rows of the keyboard
    ellipse(415, 750, 300, 172, FUR)
    ellipse(415, 775, 200, 128, CREAM)
    # ears
    poly([(185, 320), (212, 100), (372, 212)], FUR)
    poly([(645, 320), (618, 100), (458, 212)], FUR)
    poly([(222, 285), (240, 158), (330, 222)], PINK)
    poly([(608, 285), (590, 158), (500, 222)], PINK)
    # head, dominant close-up
    ellipse(415, 430, 288, 258, FUR)
    ellipse(415, 470, 288, 218, C("f59a3d"))
    # forehead + cheek stripes
    for dx, ln in ((-90, 62), (-32, 78), (32, 78), (90, 62)):
        line(415 + dx, 196, 415 + dx, 196 + ln, 17, FUR_DEEP)
    for s in (-1, 1):
        line(415 + s * 268, 470, 415 + s * 196, 492, 16, FUR_DEEP)
        line(415 + s * 262, 540, 415 + s * 196, 548, 16, FUR_DEEP)
    # muzzle
    ellipse(415, 552, 158, 100, CREAM)
    ellipse(268, 540, 52, 30, PINK, alpha=0.45)
    ellipse(562, 540, 52, 30, PINK, alpha=0.45)
    # huge innocent eyes, staring straight at the viewer
    for cx in (298, 532):
        ellipse(cx, 418, 64, 76, WHITE)
        ellipse(cx, 424, 40, 50, EYE_GREEN)
        ellipse(cx, 424, 19, 34, INK)
        ellipse(cx - 15, 398, 13, 13, WHITE)
        ellipse(cx + 16, 448, 7, 7, WHITE)
        arc(cx, 418, 64, 76, math.pi * 1.08, math.pi * 1.92, 11, INK)
        arc(cx, 330, 56, 30, math.pi * 1.15, math.pi * 1.85, 12, FUR_DEEP)
    # nose + small protesting open mouth
    poly([(388, 512), (442, 512), (415, 542)], PINK_DARK)
    line(415, 542, 415, 556, 7, INK)
    ellipse(415, 588, 27, 34, INK)
    ellipse(415, 604, 17, 15, PINK)
    # whiskers
    for s in (-1, 1):
        for dy, tilt in ((-26, -34), (2, -4), (30, 28)):
            line(415 + s * 105, 545 + dy, 415 + s * 300, 545 + dy + tilt,
                 6, WHITE)
    # raised left paw, palm out: the denial gesture
    line(250, 665, 132, 492, 98, FUR)
    line(196, 596, 254, 564, 16, FUR_DEEP)
    line(168, 542, 226, 512, 16, FUR_DEEP)
    for dx in (-52, 0, 52):                      # toe bumps
        ellipse(122 + dx, 300, 30, 38, FUR)
    ellipse(122, 386, 82, 96, FUR)
    ellipse(122, 400, 58, 70, CREAM)             # palm
    ellipse(122, 428, 30, 24, PINK)              # main pad
    for dx, dy in ((-40, 382), (-14, 366), (14, 366), (40, 382)):
        ellipse(122 + dx, dy - 18, 13, 17, PINK)      # toe beans
    # the caught paw: arm reaching down to the keys, foreground right
    line(585, 650, 688, 798, 112, FUR)
    line(612, 700, 668, 668, 16, FUR_DEEP)
    line(645, 752, 700, 722, 16, FUR_DEEP)
    # sunk red key under the paw, edges peeking out, glow of guilt
    ellipse(716, 862, 150, 82, RED_KEY, alpha=0.30)
    poly([(598, 822), (838, 806), (862, 902), (612, 922)], C("8f1d22"))
    poly([(606, 814), (830, 798), (850, 884), (620, 902)], RED_KEY)
    # paw planted squarely on it
    ellipse(716, 848, 108, 74, FUR)
    ellipse(716, 862, 88, 56, C("f7a54a"))
    for dx in (-38, 0, 38):                      # toe separations
        polyline([(716 + dx, 806), (716 + dx, 858), (716 + dx, 896)],
                 7, FUR_DEEP)
    # one keycap popped clean off, mid-flight: the twist
    poly([(852, 742), (912, 718), (934, 772), (874, 798)], C("8f1d22"))
    poly([(858, 736), (908, 716), (926, 764), (876, 786)], KEY)
    for x1, y1, x2, y2 in ((826, 726, 806, 706), (818, 762, 792, 756),
                           (832, 796, 810, 810)):
        line(x1, y1, x2, y2, 8, WHITE)


def render():
    background()
    monitor()
    desk_and_keyboard()
    cat()
    # 2x2 box downsample to final size
    out = []
    for y in range(H):
        r0, r1 = rows[2 * y], rows[2 * y + 1]
        row = bytearray(W * 3)
        for x in range(W):
            i, j = x * 6, x * 3
            row[j] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3]) // 4
            row[j + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]) // 4
            row[j + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]) // 4
        out.append(bytes(row))
    return out


def write_png(path, scanlines):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + line for line in scanlines)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    scanlines = render()
    try:
        os.makedirs("/output", exist_ok=True)
        write_png("/output/entry.png", scanlines)
    except OSError:
        write_png(os.path.join(os.getcwd(), "entry.png"), scanlines)


if __name__ == "__main__":
    main()
