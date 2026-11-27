"""news-image-20261127 — V-A "Storm Lead".

Draws a 1024x1024 front page summing up the world news of Friday
27 November 2026: the Thanksgiving storm on the US East Coast leads,
with five more stories in a strip below.

Primary renderer: Pillow (PIL). If Pillow is unavailable, a pure
standard-library fallback draws the same layout (bitmap font + PNG
encoder written from scratch, zlib + struct only).

Deterministic: no time, no randomness, no network, no external input.
Two runs must produce byte-identical output.
"""

import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- colors
YELLOW = (255, 200, 0)        # banner + balloon
YELLOW_BRIGHT = (255, 214, 10)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
LEAD_TOP = (11, 31, 58)       # storm sky, top
LEAD_BOTTOM = (39, 75, 115)   # storm sky, bottom
CLOUD = (22, 50, 79)
RAIN = (170, 195, 225)
STRIP_BG = (237, 239, 242)
CARD_TEXT = (51, 51, 51)
FOOTER_TEXT = (154, 160, 166)
BALLOON_OUTLINE = (185, 122, 0)
BALLOON_HI = (255, 207, 77)

# ---------------------------------------------------------------- content
DATE_LINE = "FRIDAY 27 NOVEMBER 2026"
BANNER_SUB = "THE WORLD IN ONE IMAGE"
HEADLINE = ["STORM STOPS", "THANKSGIVING"]
PARADE = [
    "MACY'S 100TH PARADE POSTPONED \u2014 FIRST TIME EVER",
    "MOVED TO SATURDAY 28 NOV \u00b7 8:30 AM",
]
# (yellow part, white part) per fact, 2 columns x 3 rows
LEAD_FACTS = [
    ("900,000+", " WITHOUT POWER"),
    ("2,100+", " FLIGHTS DELAYED"),
    ("400+", " FLIGHTS CANCELLED"),
    ("80 MILLION", " TRAVELLING"),
    ("70 MPH", " GUSTS"),
    ("STATE OF EMERGENCY:", " NY + NJ"),
]
# (label, accent hex, title, fact)
CARDS = [
    ("UKRAINE", "#0057B7", "UKRAINE HITS RUSSIAN AIRBASE",
     "5 planes hit at Savasleyka \u2014 3 MiG-31 + 2 Su-34"),
    ("CAIRO", "#C0392B", "CAIRO FUEL TANKER BLAST",
     "31 killed on the Ring Road; driver detained"),
    ("BANGKOK", "#E67E22", "BANGKOK REFINERY BLAST",
     "9 injured; Bangchak shuts all units"),
    ("GAZA", "#1E8449", "GAZA CEASEFIRE FRAYING",
     "9 killed overnight; Hamas minister among dead"),
    ("TRADE", "#7D3C98", "TARIFFS ROCK MARKETS",
     "New Section 301 tariffs; Dow -1,039, Nasdaq -4.4%"),
]
FOOTER = ("FRIDAY 27 NOVEMBER 2026 \u2014 WORLD NEWS IN ONE IMAGE "
          "\u00b7 SOURCES: WIRE REPORTS OF 26\u201327 NOV 2026")


def _hex(rgb_hex):
    rgb_hex = rgb_hex.lstrip("#")
    return tuple(int(rgb_hex[i:i + 2], 16) for i in (0, 2, 4))


# ================================================================ PIL path
def _pil_font(bold, size):
    from PIL import ImageFont
    paths = ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
             if bold else
             "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    for p in (paths,
              "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf" if bold else
              "/usr/share/fonts/TTF/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    try:
        return ImageFont.load_default(size)
    except TypeError:
        return ImageFont.load_default()


def _fit(draw, text, bold, start, max_w):
    size = start
    while size > 10:
        f = _pil_font(bold, size)
        if draw.textlength(text, font=f) <= max_w:
            return f
        size -= 2
    return _pil_font(bold, 10)


def _text_w(draw, text, font):
    return draw.textlength(text, font=font)


def render_pil(path):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(img)

    # ---- banner (y 0..108) ----
    d.rectangle([0, 0, W - 1, 107], fill=YELLOW)
    f = _fit(d, DATE_LINE, True, 58, W - 60)
    d.text((W / 2, 14), DATE_LINE, font=f, fill=BLACK, anchor="ma")
    f2 = _fit(d, BANNER_SUB, True, 28, W - 60)
    d.text((W / 2, 74), BANNER_SUB, font=f2, fill=BLACK, anchor="ma")
    d.rectangle([0, 108, W - 1, 111], fill=BLACK)

    # ---- lead panel (y 112..556): storm sky gradient ----
    for y in range(112, 556):
        t = (y - 112) / 443.0
        c = tuple(round(LEAD_TOP[i] + (LEAD_BOTTOM[i] - LEAD_TOP[i]) * t)
                  for i in range(3))
        d.line([(0, y), (W - 1, y)], fill=c)
    # clouds
    d.ellipse([60, 122, 330, 192], fill=CLOUD)
    d.ellipse([300, 106, 620, 176], fill=CLOUD)
    d.ellipse([700, 116, 990, 182], fill=CLOUD)
    # diagonal rain (fixed arithmetic pattern, no randomness);
    # kept to the sky/headline zone so it never crosses the text below
    for i in range(110):
        x = 20 + (i * 67) % 980
        y0 = 112 + (i * 41) % 190
        d.line([(x, y0), (x - 16, y0 + 30)], fill=RAIN, width=2)

    # ---- balloon (right side, tilted) ----
    from PIL import Image as _I
    layer = _I.new("RGBA", (280, 240), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse([12, 8, 268, 168], fill=YELLOW + (255,),
               outline=BALLOON_OUTLINE + (255,), width=4)
    ld.ellipse([62, 30, 132, 82], fill=BALLOON_HI + (255,))
    ld.line([(70, 162), (122, 196)], fill=(122, 74, 18, 255), width=3)
    ld.line([(210, 162), (158, 196)], fill=(122, 74, 18, 255), width=3)
    ld.line([(140, 168), (140, 196)], fill=(122, 74, 18, 255), width=3)
    ld.rectangle([118, 196, 162, 220], fill=(122, 74, 18, 255))
    layer = layer.resize((238, 204), _I.LANCZOS)
    layer = layer.rotate(-18, expand=True, resample=_I.BICUBIC)
    img.paste(layer, (712, 96), layer)

    # ---- LEAD tag ----
    d.rectangle([44, 126, 196, 154], fill=YELLOW)
    ft = _pil_font(True, 20)
    d.text((120, 140), "LEAD \u00b7 USA", font=ft, fill=BLACK, anchor="mm")

    # ---- headline ----
    fh = _fit(d, "THANKSGIVING", True, 68, 620)
    d.text((44, 168), HEADLINE[0], font=fh, fill=WHITE)
    d.text((44, 240), HEADLINE[1], font=fh, fill=WHITE)

    # ---- parade lines ----
    fp = _fit(d, PARADE[0], True, 26, W - 80)
    d.text((W / 2, 330), PARADE[0], font=fp, fill=YELLOW_BRIGHT, anchor="ma")
    d.text((W / 2, 362), PARADE[1], font=fp, fill=YELLOW_BRIGHT, anchor="ma")

    # ---- lead fact grid: 2 cols x 3 rows ----
    ff = _pil_font(True, 23)
    rows_y = [412, 464, 516]
    cols_x = [44, 540]
    for idx, (num, rest) in enumerate(LEAD_FACTS):
        x = cols_x[idx % 2]
        y = rows_y[idx // 2]
        d.text((x, y), num, font=ff, fill=YELLOW_BRIGHT)
        d.text((x + _text_w(d, num, ff), y), rest, font=ff, fill=WHITE)

    # ---- strip background + 5 cards ----
    d.rectangle([0, 556, W - 1, 979], fill=STRIP_BG)
    for i, (label, accent, title, fact) in enumerate(CARDS):
        y0 = 560 + i * 84
        y1 = y0 + 80
        d.rectangle([16, y0, 1007, y1], fill=WHITE)
        d.rectangle([16, y0, 28, y1], fill=_hex(accent))
        fl = _fit(d, label, True, 24, 140)
        d.text((44, y0 + 40), label, font=fl, fill=_hex(accent), anchor="lm")
        ftit = _fit(d, title, True, 30, 790)
        d.text((200, y0 + 10), title, font=ftit, fill=BLACK)
        ff2 = _fit(d, fact, False, 22, 790)
        d.text((200, y0 + 46), fact, font=ff2, fill=CARD_TEXT)

    # ---- footer ----
    d.rectangle([0, 980, W - 1, H - 1], fill=BLACK)
    ffoot = _fit(d, FOOTER, False, 17, W - 40)
    d.text((W / 2, 1002), FOOTER, font=ffoot, fill=FOOTER_TEXT, anchor="mm")

    img.save(path, "JPEG", quality=90, subsampling=2,
             optimize=False, progressive=False)


# ============================================ stdlib fallback (no PIL)
FONT5X7 = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "=": ("00000", "00000", "01110", "00000", "01110", "00000", "00000"),
    "\u00b7": ("00000", "00000", "00000", "01100", "01100", "00000", "00000"),
}


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.buf = bytearray(bg * (w * h))

    def _px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i:i + 3] = bytes(c)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            for x in range(max(0, x0), min(self.w, x1 + 1)):
                self._px(x, y, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self._px(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def ellipse(self, x0, y0, x1, y1, c):
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        rx, ry = (x1 - x0) / 2.0, (y1 - y0) / 2.0
        for yy in range(int(y0), int(y1) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * (1 - t * t) ** 0.5
            self.rect(int(cx - dx), yy, int(cx + dx), yy, c)

    def text(self, s, x, y, scale, color, align="left", max_w=None):
        s = s.upper().replace("\u2014", "-").replace("\u2019", "'")
        while scale > 1 and max_w and len(s) * 6 * scale > max_w:
            scale -= 1
        tw = len(s) * 6 * scale
        if align == "center":
            x -= tw // 2
        elif align == "right":
            x -= tw
        cx = x
        for ch in s:
            g = FONT5X7.get(ch, FONT5X7[" "])
            for r in range(7):
                for col in range(5):
                    if g[r][col] == "1":
                        self.rect(cx + col * scale, y + r * scale,
                                  cx + col * scale + scale - 1,
                                  y + r * scale + scale - 1, color)
            cx += 6 * scale
        return scale


def _png_bytes(cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw += cv.buf[y * cv.w * 3:(y + 1) * cv.w * 3]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def render_fallback(path):
    cv = Canvas(W, H, WHITE)
    # banner
    cv.rect(0, 0, W - 1, 107, YELLOW)
    cv.text(DATE_LINE, W // 2, 20, 8, BLACK, align="center", max_w=W - 60)
    cv.text(BANNER_SUB, W // 2, 76, 4, BLACK, align="center", max_w=W - 60)
    cv.rect(0, 108, W - 1, 111, BLACK)
    # lead gradient (banded)
    for y in range(112, 556):
        t = (y - 112) / 443.0
        c = tuple(round(LEAD_TOP[i] + (LEAD_BOTTOM[i] - LEAD_TOP[i]) * t)
                  for i in range(3))
        cv.rect(0, y, W - 1, y, c)
    cv.ellipse(60, 122, 330, 192, CLOUD)
    cv.ellipse(300, 106, 620, 176, CLOUD)
    cv.ellipse(700, 116, 990, 182, CLOUD)
    for i in range(110):
        x = 20 + (i * 67) % 980
        y0 = 112 + (i * 41) % 190
        cv.line(x, y0, x - 16, y0 + 30, RAIN)
    # balloon (upright ellipse + basket, no rotation in fallback)
    cv.ellipse(720, 135, 955, 275, YELLOW)
    cv.ellipse(790, 160, 860, 210, BALLOON_HI)
    cv.line(770, 270, 820, 300, (122, 74, 18))
    cv.line(915, 270, 860, 300, (122, 74, 18))
    cv.rect(820, 300, 860, 320, (122, 74, 18))
    # LEAD tag
    cv.rect(44, 126, 196, 154, YELLOW)
    cv.text("LEAD \u00b7 USA", 120, 133, 2, BLACK, align="center")
    # headline
    cv.text(HEADLINE[0], 44, 168, 9, WHITE, max_w=620)
    cv.text(HEADLINE[1], 44, 240, 9, WHITE, max_w=620)
    # parade lines
    cv.text(PARADE[0], W // 2, 330, 3, YELLOW_BRIGHT,
            align="center", max_w=W - 80)
    cv.text(PARADE[1], W // 2, 362, 3, YELLOW_BRIGHT,
            align="center", max_w=W - 80)
    # fact grid
    rows_y = [412, 464, 516]
    cols_x = [44, 540]
    for idx, (num, rest) in enumerate(LEAD_FACTS):
        x = cols_x[idx % 2]
        y = rows_y[idx // 2]
        wnum = len(num) * 6 * 3
        cv.text(num, x, y, 3, YELLOW_BRIGHT)
        cv.text(rest, x + wnum, y, 3, WHITE)
    # strip
    cv.rect(0, 556, W - 1, 979, STRIP_BG)
    for i, (label, accent, title, fact) in enumerate(CARDS):
        y0 = 560 + i * 84
        y1 = y0 + 80
        cv.rect(16, y0, 1007, y1, WHITE)
        cv.rect(16, y0, 28, y1, _hex(accent))
        cv.text(label, 44, y0 + 28, 3, _hex(accent))
        cv.text(title, 200, y0 + 12, 4, BLACK, max_w=790)
        cv.text(fact, 200, y0 + 48, 3, CARD_TEXT, max_w=790)
    # footer
    cv.rect(0, 980, W - 1, H - 1, BLACK)
    cv.text(FOOTER, W // 2, 1000, 2, FOOTER_TEXT,
            align="center", max_w=W - 40)
    with open(path, "wb") as f:
        f.write(_png_bytes(cv))


# ------------------------------------------------------------------- main
def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    try:
        import PIL  # noqa: F401
        render_pil(path)
    except Exception:
        render_fallback(path)


if __name__ == "__main__":
    main()
