import math
import os
import random
import struct
import zlib

W = 1024
H = 1024
rng = random.Random(20261225)
px = bytearray(W * H * 3)


def clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def blend(x, y, color, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            px[i], px[i + 1], px[i + 2] = color
        else:
            px[i] = clamp(px[i] * (1 - alpha) + color[0] * alpha)
            px[i + 1] = clamp(px[i + 1] * (1 - alpha) + color[1] * alpha)
            px[i + 2] = clamp(px[i + 2] * (1 - alpha) + color[2] * alpha)


def mix(a, b, t):
    return tuple(clamp(a[k] + (b[k] - a[k]) * t) for k in range(3))


def rect(x0, y0, x1, y1, color, alpha=1.0):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            blend(x, y, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0, top=None):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        dy = (y - cy) / ry
        if abs(dy) > 1:
            continue
        span = rx * math.sqrt(1 - dy * dy)
        c = mix(top, color, (dy + 1) / 2) if top else color
        for x in range(int(cx - span), int(cx + span) + 1):
            blend(x, y, c, alpha)


def circle(cx, cy, r, color, alpha=1.0, top=None):
    ellipse(cx, cy, r, r, color, alpha, top)


def polygon(points, color, alpha=1.0, top=None):
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        t = (y - min(ys)) / max(1, max(ys) - min(ys))
        c = mix(top, color, t) if top else color
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                blend(x, y, c, alpha)


def line(x1, y1, x2, y2, color, width=3, alpha=1.0):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1)))
    r = max(1, width // 2)
    for s in range(steps + 1):
        t = s / steps
        cx = x1 + (x2 - x1) * t
        cy = y1 + (y2 - y1) * t
        for yy in range(int(cy - r), int(cy + r) + 1):
            for xx in range(int(cx - r), int(cx + r) + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r + 1:
                    blend(xx, yy, color, alpha)


def arc(cx, cy, rx, ry, a0, a1, color, width=4, alpha=1.0):
    steps = 60
    prev = None
    for s in range(steps + 1):
        a = a0 + (a1 - a0) * s / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], color, width, alpha)
        prev = p


def splat(cx, cy, r, color, alpha=0.9):
    for _ in range(26):
        a = rng.uniform(0, math.tau)
        d = rng.uniform(0, r)
        circle(cx + d * math.cos(a), cy + d * math.sin(a) * 0.55,
               rng.uniform(3, r * 0.42), color, alpha)
    for _ in range(16):
        a = rng.uniform(0, math.tau)
        d = rng.uniform(r, r * 1.9)
        circle(cx + d * math.cos(a), cy + d * math.sin(a) * 0.5,
               rng.uniform(1.5, 5), color, alpha)


def room():
    for y in range(720):
        c = mix((246, 226, 190), (222, 183, 140), y / 720)
        rect(0, y, W, y + 1, c)
    for gy in range(36, 700, 64):
        for gx in range(30, W, 64):
            ox = 32 if (gy // 64) % 2 else 0
            circle(gx + ox, gy, 4, (214, 172, 128), 0.45)
            circle(gx + ox, gy + 14, 2, (200, 90, 80), 0.35)
    rect(0, 690, W, 722, (150, 104, 70))
    rect(0, 690, W, 698, (176, 128, 88))
    for y in range(722, H):
        c = mix((150, 102, 64), (104, 66, 40), (y - 722) / 302)
        rect(0, y, W, y + 1, c)
    for y in range(756, H, 52):
        line(0, y, W, y, (82, 52, 32), 3, 0.7)
        for x in range((y * 7) % 300, W, 300):
            line(x, y - 50, x, y, (82, 52, 32), 3, 0.55)
    for _ in range(260):
        x = rng.uniform(0, W)
        y = rng.uniform(730, H - 8)
        line(x, y, x + rng.uniform(30, 130), y + rng.uniform(-3, 3),
             (126, 84, 50), 2, 0.5)


def window():
    rect(56, 64, 344, 452, (96, 62, 40))
    rect(72, 80, 328, 436, (24, 42, 84))
    for y in range(80, 436):
        c = mix((18, 34, 76), (58, 86, 128), (y - 80) / 356)
        rect(72, y, 328, y + 1, c)
    circle(262, 140, 34, (244, 238, 205))
    circle(248, 132, 30, (34, 52, 96))
    for _ in range(190):
        circle(rng.uniform(76, 324), rng.uniform(84, 432),
               rng.uniform(1, 3.4), (245, 248, 255), rng.uniform(0.5, 1))
    ellipse(200, 436, 150, 26, (232, 240, 248))
    rect(192, 80, 208, 436, (96, 62, 40))
    rect(72, 248, 328, 264, (96, 62, 40))
    polygon([(40, 48), (128, 48), (104, 452), (52, 452)], (150, 38, 44),
            top=(196, 62, 66))
    polygon([(272, 48), (360, 48), (348, 452), (296, 452)], (150, 38, 44),
            top=(196, 62, 66))
    for x in range(58, 122, 14):
        line(x, 60, x - 8, 440, (112, 26, 34), 5, 0.65)
    for x in range(292, 350, 14):
        line(x, 60, x + 4, 440, (112, 26, 34), 5, 0.65)
    rect(36, 40, 364, 58, (120, 78, 46))
    circle(44, 49, 13, (196, 150, 64))
    circle(356, 49, 13, (196, 150, 64))


def tree():
    cx = 838
    rect(cx - 24, 640, cx + 24, 712, (96, 60, 36))
    layers = [(150, 250, 96), (238, 392, 138), (356, 538, 178),
              (478, 672, 216)]
    for top_y, bot_y, half in layers:
        polygon([(cx, top_y), (cx - half, bot_y), (cx + half, bot_y)],
                (28, 92, 54), top=(52, 138, 76))
    for _ in range(4200):
        t = rng.random()
        y = 170 + t * 500
        half = 40 + t * 185
        x = cx + rng.uniform(-half, half) * (0.35 + 0.65 * rng.random())
        shade = rng.choice([(22, 78, 46), (38, 116, 64), (64, 156, 84),
                            (18, 64, 40)])
        line(x, y, x + rng.uniform(-16, 16), y + rng.uniform(6, 18),
             shade, 3, 0.85)
    for row in range(6):
        y = 250 + row * 74
        half = 70 + row * 30
        for s in range(41):
            t = s / 40
            x = cx - half + 2 * half * t
            yy = y + 26 * math.sin(t * math.pi)
            circle(x, yy, 4, (232, 190, 84), 0.95)
    palette = [(206, 48, 52), (238, 190, 70), (70, 130, 210),
               (238, 238, 240), (170, 80, 190)]
    for _ in range(74):
        t = rng.random()
        y = 220 + t * 440
        half = 34 + t * 180
        x = cx + rng.uniform(-half, half)
        r = rng.uniform(9, 16)
        c = rng.choice(palette)
        circle(x, y, r, c, top=mix(c, (255, 255, 255), 0.55))
        circle(x - r * 0.35, y - r * 0.35, r * 0.28, (255, 255, 255), 0.85)
    star = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = 42 if i % 2 == 0 else 18
        star.append((cx + r * math.cos(a), 122 + r * math.sin(a)))
    polygon(star, (244, 196, 66), top=(255, 232, 140))
    gifts = [(688, 700, 104, 76, (178, 42, 52), (244, 208, 110)),
             (806, 724, 92, 62, (44, 104, 168), (240, 240, 244)),
             (908, 694, 96, 84, (52, 140, 92), (226, 70, 70))]
    for x, y, w, h, c, ribbon in gifts:
        rect(x, y, x + w, y + h, c)
        rect(x, y, x + w, y + 14, mix(c, (255, 255, 255), 0.25))
        rect(x + w // 2 - 7, y, x + w // 2 + 7, y + h, ribbon)
        rect(x, y + h // 2 - 6, x + w, y + h // 2 + 6, ribbon)


def table():
    polygon([(150, 606), (706, 606), (768, 706), (92, 706)],
            (238, 232, 220), top=(255, 252, 244))
    for x in range(150, 720, 56):
        line(x, 610, x - 26, 702, (198, 70, 70), 7, 0.5)
    polygon([(92, 706), (768, 706), (736, 806), (128, 806)],
            (214, 206, 192), top=(240, 234, 222))
    for x in range(150, 740, 58):
        line(x, 710, x - 8, 800, (190, 64, 64), 8, 0.45)
    rect(150, 800, 178, 902, (96, 62, 40))
    rect(676, 800, 704, 902, (96, 62, 40))
    ellipse(300, 622, 158, 42, (196, 202, 210), top=(244, 246, 250))
    ellipse(300, 616, 132, 32, (214, 218, 226))
    ellipse(300, 606, 92, 34, (176, 108, 62), top=(214, 150, 92))
    for i in range(7):
        x = 238 + i * 20
        arc(x, 606, 12, 30, math.pi * 1.05, math.pi * 1.95,
            (238, 228, 204), 7)
    line(214, 596, 176, 566, (240, 232, 212), 11)
    circle(168, 560, 15, (246, 240, 222))
    circle(184, 552, 13, (246, 240, 222))
    splat(300, 640, 66, (122, 74, 36), 0.85)
    splat(520, 652, 52, (150, 30, 44), 0.9)
    splat(618, 626, 40, (122, 74, 36), 0.85)
    for _ in range(90):
        circle(rng.uniform(160, 700), rng.uniform(606, 692),
               rng.uniform(4, 8), rng.choice([(92, 168, 70),
               (120, 190, 84), (232, 150, 60)]))
    ellipse(566, 612, 44, 18, (240, 242, 246))
    polygon([(540, 600), (596, 588), (612, 618), (552, 628)],
            (226, 230, 238), top=(252, 252, 254))
    line(596, 596, 636, 578, (226, 230, 238), 9)
    splat(640, 590, 30, (122, 74, 36), 0.9)
    for cx, cy in [(452, 664), (492, 640), (420, 636)]:
        polygon([(cx, cy), (cx + 44, cy + 8), (cx + 12, cy + 22)],
                (244, 246, 250))
    line(660, 690, 716, 664, (210, 214, 222), 5)
    ellipse(724, 660, 20, 10, (226, 230, 238))
    rect(196, 540, 214, 606, (244, 238, 224))
    line(205, 540, 188, 576, (244, 238, 224), 12)
    ellipse(186, 584, 24, 10, (238, 230, 210))
    splat(196, 606, 34, (238, 226, 196), 0.8)


def paw_print(cx, cy, s, color, alpha):
    ellipse(cx, cy, 17 * s, 13 * s, color, alpha)
    for dx, dy in [(-20, -14), (-7, -20), (7, -20), (20, -14)]:
        ellipse(cx + dx * s, cy + dy * s, 7 * s, 9 * s, color, alpha)


def dog():
    ellipse(470, 968, 300, 42, (70, 44, 28), 0.45)
    ellipse(470, 806, 222, 196, (176, 116, 58), top=(226, 172, 102))
    ellipse(470, 826, 138, 150, (240, 206, 152), top=(252, 232, 192))
    for side in (-1, 1):
        ellipse(470 + side * 218, 872, 66, 104, (158, 100, 50),
                top=(206, 148, 84))
        ellipse(470 + side * 196, 966, 78, 34, (226, 172, 102),
                top=(246, 204, 140))
        for toe in (-1, 0, 1):
            line(470 + side * 196 + toe * 34, 944,
                 470 + side * 196 + toe * 34, 976, (140, 92, 48), 5, 0.8)
    for _ in range(3600):
        a = rng.uniform(0, math.tau)
        r = math.sqrt(rng.random())
        x = 470 + 216 * r * math.cos(a)
        y = 806 + 190 * r * math.sin(a)
        shade = rng.choice([(196, 138, 72), (226, 172, 102),
                            (160, 104, 52), (244, 198, 128)])
        line(x, y, x + rng.uniform(-6, 6), y + rng.uniform(10, 26),
             shade, 3, 0.55)
    ellipse(318, 486, 66, 138, (128, 76, 40), top=(172, 112, 62))
    ellipse(622, 486, 66, 138, (128, 76, 40), top=(172, 112, 62))
    ellipse(470, 478, 198, 176, (206, 148, 84), top=(242, 196, 128))
    for _ in range(3000):
        a = rng.uniform(0, math.tau)
        r = math.sqrt(rng.random())
        x = 470 + 192 * r * math.cos(a)
        y = 478 + 170 * r * math.sin(a)
        shade = rng.choice([(226, 172, 102), (242, 196, 128),
                            (188, 128, 68), (252, 220, 160)])
        line(x, y, x + rng.uniform(-8, 8), y + rng.uniform(8, 22),
             shade, 3, 0.5)
    ellipse(470, 566, 112, 78, (248, 222, 176), top=(255, 240, 206))
    ellipse(470, 522, 46, 32, (52, 38, 36), top=(104, 82, 78))
    ellipse(452, 510, 15, 9, (255, 255, 255), 0.75)
    arc(470, 548, 58, 44, math.pi * 0.12, math.pi * 0.88,
        (110, 70, 44), 6)
    for s in range(25):
        x = 428 + s * 3.5
        y = 600 + 7 * math.sin(s * 1.4)
        circle(x, y, 4, (110, 70, 44))
    splat(414, 576, 34, (122, 74, 36), 0.92)
    splat(534, 596, 26, (150, 30, 44), 0.9)
    line(438, 606, 436, 644, (122, 74, 36), 9, 0.9)
    circle(436, 652, 9, (122, 74, 36), 0.9)
    line(508, 612, 512, 640, (122, 74, 36), 7, 0.85)
    for cx in (392, 548):
        ellipse(cx, 452, 40, 44, (252, 250, 246))
        circle(cx - 17, 440, 19, (92, 54, 30))
        circle(cx - 17, 440, 10, (26, 18, 16))
        circle(cx - 23, 433, 5, (255, 255, 255))
        arc(cx, 446, 42, 46, math.pi * 1.02, math.pi * 1.98,
            (140, 92, 48), 7)
    arc(392, 392, 48, 26, math.pi * 1.08, math.pi * 1.86, (128, 80, 42), 11)
    arc(548, 392, 48, 26, math.pi * 1.14, math.pi * 1.92, (128, 80, 42), 11)
    ellipse(342, 540, 30, 20, (238, 150, 120), 0.45)
    ellipse(598, 540, 30, 20, (238, 150, 120), 0.45)
    arc(470, 646, 150, 62, math.pi * 0.08, math.pi * 0.92,
        (178, 40, 48), 22)
    circle(470, 708, 24, (244, 196, 66), top=(255, 232, 140))
    line(456, 718, 484, 718, (160, 116, 36), 5)
    polygon([(356, 356), (470, 196), (648, 318), (586, 386), (420, 404)],
            (196, 42, 50), top=(232, 84, 88))
    ellipse(500, 382, 158, 42, (250, 248, 244), top=(255, 255, 255))
    for x in range(356, 650, 26):
        circle(x, 382 + 10 * math.sin(x / 40), 24, (252, 250, 246))
    circle(652, 322, 40, (252, 250, 246), top=(255, 255, 255))
    for _ in range(120):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(0, 36)
        circle(652 + r * math.cos(a), 322 + r * math.sin(a), 3,
               (226, 228, 234), 0.8)
    ellipse(664, 830, 58, 40, (226, 172, 102), top=(246, 204, 140))
    line(700, 806, 764, 756, (240, 232, 212), 15)
    circle(772, 748, 19, (246, 240, 222))
    circle(752, 736, 16, (246, 240, 222))
    splat(676, 842, 30, (122, 74, 36), 0.9)


FONT = {
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    " ": ["00000"] * 7,
}


def sign():
    rect(84, 928, 940, 1006, (92, 58, 36))
    rect(96, 938, 928, 996, (128, 84, 50))
    for y in range(946, 996, 16):
        line(100, y, 924, y + rng.uniform(-2, 2), (104, 66, 40), 2, 0.6)
    text = "THE TURKEY STARTED IT"
    scale = 6
    step = 5 * scale + 9
    x0 = (W - step * len(text) + 9) // 2
    for i, ch in enumerate(text):
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    rect(x0 + i * step + gx * scale,
                         946 + gy * scale,
                         x0 + i * step + (gx + 1) * scale - 1,
                         946 + (gy + 1) * scale - 1, (252, 240, 214))


def finish():
    for _ in range(90000):
        x = rng.randrange(W)
        y = rng.randrange(H)
        i = (y * W + x) * 3
        d = rng.randint(-13, 13)
        px[i] = clamp(px[i] + d)
        px[i + 1] = clamp(px[i + 1] + d)
        px[i + 2] = clamp(px[i + 2] + d)
    for y in range(H):
        for x in range(W):
            dx = (x - 512) / 720
            dy = (y - 512) / 720
            v = 1 - 0.16 * max(0.0, dx * dx + dy * dy - 0.35)
            if v < 1:
                i = (y * W + x) * 3
                px[i] = clamp(px[i] * v)
                px[i + 1] = clamp(px[i + 1] * v)
                px[i + 2] = clamp(px[i + 2] * v)
    rect(0, 0, W, 10, (70, 44, 30))
    rect(0, H - 10, W, H, (70, 44, 30))
    rect(0, 0, 10, H, (70, 44, 30))
    rect(W - 10, 0, W, H, (70, 44, 30))


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(px[y * stride:(y + 1) * stride])

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as handle:
        handle.write(png)
    os.chmod(path, 0o644)


def main():
    room()
    window()
    tree()
    table()
    paw_print(210, 862, 1.0, (122, 74, 36), 0.75)
    paw_print(292, 910, 0.9, (122, 74, 36), 0.7)
    paw_print(742, 896, 0.95, (150, 30, 44), 0.65)
    ellipse(168, 872, 92, 30, (226, 230, 238), top=(252, 252, 254))
    ellipse(168, 866, 66, 20, (206, 212, 222))
    splat(168, 862, 52, (122, 74, 36), 0.92)
    splat(96, 902, 34, (150, 30, 44), 0.9)
    for _ in range(46):
        circle(rng.uniform(70, 270), rng.uniform(838, 916),
               rng.uniform(4, 8), rng.choice([(92, 168, 70),
               (120, 190, 84), (232, 150, 60)]))
    line(226, 848, 282, 806, (240, 232, 212), 12)
    circle(290, 800, 16, (246, 240, 222))
    circle(272, 790, 14, (246, 240, 222))
    dog()
    sign()
    finish()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
