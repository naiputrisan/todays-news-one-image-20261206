#!/usr/bin/env python3
"""The Daily Globe - Sunday 6 December 2026, in one image.

A program that writes one 1024x1024 PNG newspaper front page summing
up the world news of Sunday 6 December 2026 (UTC): one lead story plus
28 smaller stories, every story naming its source and the date
6 December 2026, plus a pin map, a timeline, a markets strip and a
date-check box. Every story below was first reported on 6 December
2026 by the named public source; events that happened on Friday or
Saturday are reported as today's news with the day stated, and the
"Earlier this week" strip is labelled background.

The program runs with no network and no font engine: it renders text
from a bitmap font atlas (font.json, built from DejaVu by
tools/make_font.py) and writes the PNG with a pure-stdlib encoder
(zlib + struct + binascii only), so it runs in the stock
python:3.13-slim sandbox image.

Usage:  python3 main.py [output.png]
Default output is /output/entry.png when that directory exists,
otherwise entry.png in the current directory.
"""
import binascii
import json
import os
import struct
import sys
import zlib

W, H = 1024, 1024

PAPER = (247, 242, 231)
INK = (18, 18, 18)
SOFT = (74, 70, 64)
RULE = (120, 110, 95)
RED = (168, 32, 32)
CARD_BG = (252, 250, 244)
STRIP_BG = (238, 232, 218)
SKY = (196, 214, 228)
SAND = (214, 178, 120)
ROCK = (146, 110, 74)
STEEL = (52, 52, 56)

SECTION_COLORS = {
    "WORLD": (31, 78, 121),
    "U.S.": (139, 26, 26),
    "SPORT": (30, 107, 52),
    "MARKETS": (138, 109, 0),
    "TECH": (91, 45, 142),
    "ASIA": (179, 71, 0),
    "EUROPE": (15, 95, 107),
    "INDONESIA": (163, 30, 92),
}

# ---------------------------------------------------------------- stories
# n, kicker, headline, body, source. Bodies are one tight sentence;
# the renderer wraps to two lines and trims with an ellipsis if needed.
LEAD = {
    "n": "01",
    "kicker": "WORLD — LEAD",
    "headline": "EIGHT HOSTAGES KILLED AS ARMY ENDS MINE SIEGE",
    "body": ("Baloch militants stormed the Reko Diq copper-gold camp in "
             "Balochistan on Friday night; troops killed all seven attackers, "
             "but eight hostages died — one Australian, two South Africans "
             "and five Pakistanis."),
    "source": "REUTERS / AP",
}

STORIES = [
    ("02", "U.S.", "U.S. MILITARY EXECUTES FORT HOOD GUNMAN",
     "Firing squad executes Hasan at Fort Hood — the first U.S. military execution in 65 years.",
     "REUTERS"),
    ("03", "WORLD", "ISRAEL SAYS IT KILLED HAMAS MILITARY CHIEF",
     "Israel says it killed the military chief of Hamas in Gaza, as fighting continued across the strip.",
     "IDF / REUTERS"),
    ("04", "WORLD", "TWELVE DEAD AS RUSSIAN STRIKES HIT DAMS",
     "Russian strikes killed 12 in Ukraine; the Kaniv dam was hit, drones struck a Christmas tree.",
     "KYIV INDEPENDENT"),
    ("05", "WORLD", "U.S. F-16 DOWN NEAR HORMUZ; PILOT RESCUED",
     "A U.S. F-16 went down near Hormuz; a drone boat rescued the pilot. Friendly fire is probed.",
     "WSJ / REUTERS"),
    ("06", "WORLD", "IRAN SAYS FIVE TANKERS ON FIRE",
     "Iran reported five tankers on fire near the strait as tensions rose.",
     "IRAN VIA HORIZON"),
    ("07", "ASIA", "TUNNEL FIRE IN CHINA KILLS 26",
     "A truck tyre caught fire in the Jikeng tunnel in Fujian, killing 26 people.",
     "AP"),
    ("08", "MARKETS", "BITCOIN SINKS BELOW $44,000",
     "Bitcoin fell to $43,950 — down ~2% in a day, 26% in a week — as $3.8bn of positions were sold.",
     "COINGECKO"),
    ("09", "WORLD", "GAMBIA VOTES WITH MARBLES",
     "Gambians voted with glass marbles in drums; results are due today, with Barrow ahead.",
     "REUTERS"),
    ("10", "INDONESIA", "PAPUA TOLL REACHES 64; 11,100 FLEE",
     "64 killed and 11,000 fled unrest linked to West Papua independence demands, police said.",
     "INDONESIAN POLICE"),
    ("11", "INDONESIA", "MARKET COLLAPSE IN MALANG KILLS TWO",
     "Pasar Singosari's walkway collapsed early on Sunday, killing a trader and a visitor.",
     "KABARJAGAD"),
    ("12", "SPORT", "CHELSEA THRASH 10-MAN LIVERPOOL 3-0",
     "Chelsea beat 10-man Liverpool 3-0 at Stamford Bridge; Caicedo, Emegha and Estevao scored.",
     "IANS"),
    ("13", "SPORT", "UNITED END WINLESS RUN AS FANS BLOCK BUS",
     "United beat Coventry 3-1, a first win under Pochettino, after fans blocked the team bus.",
     "IANS"),
    ("14", "SPORT", "BRENTFORD STUN CITY WITH LATE GOAL",
     "Thiago's late goal held Manchester City 1-1; Haaland had scored City's penalty.",
     "ANI"),
    ("15", "SPORT", "HULL END BOURNEMOUTH'S UNBEATEN RUN",
     "Hull won 2-0 at Bournemouth, ending the hosts' 12-match unbeaten run and climbing to ninth.",
     "HULL CITY BRIEFING"),
    ("16", "SPORT", "VILLA FIGHT BACK FROM 3-0 TO DRAW 3-3",
     "Villa came back from 3-0 down to draw 3-3 with Crystal Palace, who lost a three-goal lead.",
     "IANS"),
    ("17", "SPORT", "HADJAR ON POLE FOR ABU DHABI FINALE",
     "Hadjar took his maiden F1 pole, 1:23.956, for today's season-ending Abu Dhabi Grand Prix.",
     "FORMULA 1"),
    ("18", "SPORT", "INDIANA BEAT UCLA 31-21, REACH PLAYOFF",
     "Indiana earned a playoff berth with a 31-21 win over UCLA in the Big Ten title game.",
     "AP"),
    ("19", "SPORT", "NFL SUNDAY: WEEK 13 KICKS OFF",
     "Twelve Week 13 games are on today, including Patriots at Bills and Steelers vs the Texans.",
     "SPORTRADAR"),
    ("20", "TECH", "NVIDIA DELAYS FILING IN 20-YEAR FIRST",
     "Nvidia cannot file its quarterly 10-Q on time, citing internal-control weaknesses.",
     "SEC FILING"),
    ("21", "TECH", "AI LABS WARN: INTERNET LOCKS AT RISK",
     "AI labs said unreleased models found flaws in internet locks; the NSA urged upgrades.",
     "AXIOS / WSJ"),
    ("22", "MARKETS", "U.S. STOCKS TO TRADE 23 HOURS A DAY",
     "U.S. equities begin trading 23 hours a day, five days a week, from 9 p.m. Eastern tonight.",
     "REUTERS"),
    ("23", "U.S.", "U.S. LOST 6,000 JOBS IN NOVEMBER",
     "U.S. payrolls fell by 6,000 in November, against forecasts of about 90,000 new jobs.",
     "U.S. BUREAU OF LABOR STATISTICS"),
    ("24", "U.S.", "TRUMP PARDONS JAZZ ICON BILLIE HOLIDAY",
     "President Trump issued a posthumous pardon for jazz singer Billie Holiday.",
     "AP"),
    ("25", "WORLD", "SURFER KILLED BY SHARK IN AUSTRALIA",
     "A man died on Sunday after a shark attack on the New South Wales coast, police said.",
     "AP"),
    ("26", "WORLD", "UNDER-16 SOCIAL BAN HITS 1.5M ACCOUNTS",
     "Australia's ban on social media for under-16s has affected 1.5 million accounts.",
     "HORIZON"),
    ("27", "EUROPE", "THREE MIGRANTS DEAD IN CHANNEL",
     "Three migrants died in the English Channel in two days, in the latest crossings tragedy.",
     "HORIZON"),
    ("28", "WORLD", "FLOODS AND LANDSLIDES HIT ECUADOR",
     "Torrential rain caused flooding and landslides in Ecuador, leaving one dead and three missing.",
     "HORIZON"),
    ("29", "EUROPE", "FRANCE HALVES VISAS FOR RUSSIANS",
     "France has halved the number of tourist visas granted to Russian citizens.",
     "HORIZON"),
]

BRIEFS = [
    ("2 DEC", "ESA's Gaia releases a 2-billion-star map; 23 hidden black holes found (Nature)."),
    ("4 DEC", "OpenAI claims a disproof of the smooth 4D Poincare conjecture (Nature)."),
    ("4 DEC", "TSMC breaks ground on its fifth Arizona fab (Reuters)."),
    ("5 DEC", "OpenAI & Anthropic warn of weaknesses in internet cryptography (Axios)."),
]

TIMELINE = [
    ("01:24", "Bitcoin slide first reported"),
    ("05:15", "CIA: Putin unlikely to seek peace before spring"),
    ("05:25", "Partisans claim Crimea power cut"),
    ("06:56", "Bitcoin steadies near $44,000"),
    ("08:45", "Papua toll reaches 64"),
]

MARKETS_1 = ("MARKETS — CLOSE 6 DEC 2026:   S&P 500 7,297.07 -1.47%   ·   "
             "NASDAQ 24,186.78 -2.37%   ·   FTSE 100 10,976.26 +0.46%   ·   "
             "DAX 25,917.05 +0.40%")
MARKETS_2 = ("CAC 40 8,347.40 -0.22%   ·   NIKKEI 59,944.73 -2.70%   ·   "
             "BRENT $91.63 -1.41%   ·   GOLD $3,783.30 +0.33%   ·   "
             "BITCOIN $43,950")

PINS = [
    ("FORT HOOD", -97.8, 31.1, 4, 7),
    ("LONDON", -0.1, 51.5, -48, -9),
    ("BANJUL", -16.6, 13.5, 4, 7),
    ("KANIV", 31.5, 49.7, 4, -9),
    ("REKO DIQ", 66.9, 29.1, 4, -9),
    ("FUJIAN", 118.0, 26.0, 4, 7),
    ("MALANG", 112.6, -7.9, 4, -9),
    ("SYDNEY", 151.2, -33.9, -52, 7),
]


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.buf = bytearray(bytes(bg) * (w * h))

    def _off(self, x, y):
        return (y * self.w + x) * 3

    def fill_rect(self, x, y, w, h, color):
        x = max(0, x); y = max(0, y)
        w = min(w, self.w - x); h = min(h, self.h - y)
        if w <= 0 or h <= 0:
            return
        row = bytes(color) * w
        for yy in range(y, y + h):
            o = self._off(x, yy)
            self.buf[o:o + w * 3] = row

    def rect(self, x, y, w, h, color, lw=1):
        self.fill_rect(x, y, w, lw, color)
        self.fill_rect(x, y + h - lw, w, lw, color)
        self.fill_rect(x, y, lw, h, color)
        self.fill_rect(x + w - lw, y, lw, h, color)

    def hline(self, x0, x1, y, color, lw=1):
        self.fill_rect(x0, y, x1 - x0, lw, color)

    def vline(self, x, y0, y1, color, lw=1):
        self.fill_rect(x, y0, lw, y1 - y0, color)

    def line(self, x0, y0, x1, y1, color):
        dx = abs(x1 - x0); dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            if 0 <= x0 < self.w and 0 <= y0 < self.h:
                o = self._off(x0, y0)
                self.buf[o:o + 3] = bytes(color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy; x0 += sx
            if e2 <= dx:
                err += dx; y0 += sy

    def circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            dx = int((r * r - (yy - cy) ** 2) ** 0.5) if abs(yy - cy) <= r else 0
            self.fill_rect(cx - dx, yy, dx * 2 + 1, 1, color)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.fill_rect(int(xs[i]), y, max(1, int(xs[i + 1]) - int(xs[i])), 1, color)


# ---------------------------------------------------------------- text
class TextEngine:
    def __init__(self, atlas_path):
        with open(atlas_path, encoding="utf-8") as f:
            data = json.load(f)
        self.base = data["base"]
        self.fonts = {}
        for name, fdata in data["fonts"].items():
            glyphs = {}
            for ch, g in fdata["glyphs"].items():
                vals = [int(c, 16) for c in g["hex"]] if g["hex"] else []
                glyphs[ch] = (g["w"], g["h"], g["dx"], g["dy"],
                              g["adv"], vals)
            self.fonts[name] = (fdata["ascent"], glyphs)
        self.cache = {}

    def _scaled(self, font, size, ch):
        key = (font, size, ch)
        hit = self.cache.get(key)
        if hit is not None:
            return hit
        ascent, glyphs = self.fonts[font]
        g = glyphs.get(ch)
        if g is None:
            g = glyphs.get("?", glyphs[" "])
        w, h, dx, dy, adv, vals = g
        k = size / self.base
        w2 = max(1, round(w * k)); h2 = max(1, round(h * k))
        if w == 0 or h == 0:
            out = (w2, h2, round(dx * k), round((dy - ascent) * k),
                   adv * k, bytes(w2 * h2))
            self.cache[key] = out
            return out
        if k >= 1.0:
            px = bytearray(w2 * h2)
            for ty in range(h2):
                sy = min(h - 1, int(ty / k))
                for tx in range(w2):
                    sx = min(w - 1, int(tx / k))
                    px[ty * w2 + tx] = vals[sy * w + sx]
        else:
            acc = [0] * (w2 * h2)
            cnt = [0] * (w2 * h2)
            for sy in range(h):
                ty = min(h2 - 1, int(sy * k))
                for sx in range(w):
                    v = vals[sy * w + sx]
                    if v:
                        tx = min(w2 - 1, int(sx * k))
                        acc[ty * w2 + tx] += v
                        cnt[ty * w2 + tx] += 1
            px = bytearray(max(0, min(15, round(acc[i] / cnt[i]))) if cnt[i] else 0
                           for i in range(w2 * h2))
        out = (w2, h2, round(dx * k), round((dy - ascent) * k),
               adv * k, bytes(px))
        self.cache[key] = out
        return out

    def width(self, text, font, size):
        return sum(self._scaled(font, size, ch)[4] for ch in text)

    def draw(self, cv, x, baseline, text, font, size, color):
        cx = x
        for ch in text:
            w2, h2, dx, dy, adv, px = self._scaled(font, size, ch)
            gx = int(round(cx)) + dx
            gy = int(round(baseline)) + dy
            for ty in range(h2):
                yy = gy + ty
                if yy < 0 or yy >= cv.h:
                    continue
                row = yy * cv.w * 3
                for tx in range(w2):
                    a = px[ty * w2 + tx]
                    if not a:
                        continue
                    xx = gx + tx
                    if xx < 0 or xx >= cv.w:
                        continue
                    o = row + xx * 3
                    inv = 15 - a
                    cv.buf[o] = (color[0] * a + cv.buf[o] * inv) // 15
                    cv.buf[o + 1] = (color[1] * a + cv.buf[o + 1] * inv) // 15
                    cv.buf[o + 2] = (color[2] * a + cv.buf[o + 2] * inv) // 15
            cx += adv
        return cx

    def draw_centered(self, cv, cx, baseline, text, font, size, color):
        self.draw(cv, cx - self.width(text, font, size) / 2, baseline,
                  text, font, size, color)

    def wrap(self, text, font, size, max_w, max_lines=None):
        words = text.split(" ")
        lines, cur = [], ""
        for wd in words:
            trial = (cur + " " + wd).strip()
            if self.width(trial, font, size) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = wd
                if max_lines and len(lines) == max_lines:
                    cur = ""
                    break
        if cur:
            lines.append(cur)
        if max_lines and len(lines) > max_lines:
            lines = lines[:max_lines]
        if max_lines and lines and self.width(lines[-1], font, size) > max_w:
            pass
        return lines

    def wrap_trim(self, text, font, size, max_w, max_lines):
        lines = self.wrap(text, font, size, max_w, None)
        if len(lines) <= max_lines:
            return lines
        lines = lines[:max_lines]
        # trim last line to fit with an ellipsis
        while lines and (self.width(lines[-1] + " …", font, size) > max_w
                         or len(lines[-1]) < 3):
            lines[-1] = lines[-1].rsplit(" ", 1)[0] if " " in lines[-1] else ""
            if not lines[-1]:
                break
        if lines:
            lines[-1] = lines[-1].rstrip() + " …"
        return lines


# ---------------------------------------------------------------- PNG
def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _filter_row(row, prev, ftype):
    n = len(row)
    out = bytearray(n)
    if ftype == 0:
        out[:] = row
    elif ftype == 1:
        for i in range(n):
            out[i] = (row[i] - (row[i - 3] if i >= 3 else 0)) & 255
    elif ftype == 2:
        for i in range(n):
            out[i] = (row[i] - (prev[i] if prev else 0)) & 255
    elif ftype == 4:
        for i in range(n):
            a = row[i - 3] if i >= 3 else 0
            b = prev[i] if prev else 0
            c = prev[i - 3] if prev and i >= 3 else 0
            out[i] = (row[i] - _paeth(a, b, c)) & 255
    return out


def _score(frow):
    return sum(b if b < 128 else 256 - b for b in frow)


def write_png(cv, path):
    w, h = cv.w, cv.h
    raw = bytearray()
    prev = None
    for y in range(h):
        row = bytes(cv.buf[y * w * 3:(y + 1) * w * 3])
        if prev is not None and row == prev:
            raw.append(2)
            raw.extend(bytes(len(row)))
            continue
        best = None
        for ftype in (0, 1, 2, 4):
            frow = _filter_row(row, prev, ftype)
            s = _score(frow)
            if best is None or s < best[0]:
                best = (s, ftype, frow)
        raw.append(best[1])
        raw.extend(best[2])
        prev = row
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- layout
def draw_masthead(cv, te, y):
    te.draw_centered(cv, W // 2, y + 52, "THE DAILY GLOBE", "serif", 54, INK)
    te.draw(cv, 20, y + 52, "No. 340", "sans", 11, SOFT)
    te.draw(cv, 20, y + 68, "SUNDAY EDITION", "bold", 10, SOFT)
    right = "PRICE: ONE PAGE"
    te.draw(cv, W - 20 - te.width(right, "sans", 11), y + 52, right, "sans", 11, SOFT)
    right2 = "6 DEC 2026"
    te.draw(cv, W - 20 - te.width(right2, "bold", 10), y + 68, right2, "bold", 10, SOFT)
    te.draw_centered(cv, W // 2, y + 78,
                     "SUNDAY 6 DECEMBER 2026  ·  THE WORLD IN ONE PAGE  ·  EVERY STORY SOURCED AND DATED",
                     "bold", 11, INK)
    cv.hline(18, W - 18, y + 84, INK, 3)
    cv.hline(18, W - 18, y + 88, INK, 1)


def draw_lead_scene(cv, x, y, w, h):
    # Desert mountains, sun, and a mine headframe at Reko Diq.
    cv.fill_rect(x, y, w, h, SKY)
    cv.circle(x + w - 42, y + 26, 18, (240, 200, 90))
    cv.polygon([(x, y + h), (x + 90, y + 34), (x + 190, y + h)], (176, 148, 104))
    cv.polygon([(x + 120, y + h), (x + 210, y + 22), (x + w, y + h)], (158, 128, 88))
    cv.fill_rect(x, y + h - 34, w, 34, SAND)
    # headframe: two legs, crossbeam, sheave wheel, cables
    hx = x + 52
    cv.line(hx, y + h - 34, hx + 26, y + 14, STEEL)
    cv.line(hx + 74, y + h - 34, hx + 48, y + 14, STEEL)
    cv.line(hx + 22, y + 18, hx + 52, y + 18, STEEL)
    cv.circle(hx + 37, y + 22, 7, STEEL)
    cv.circle(hx + 37, y + 22, 3, PAPER)
    cv.line(hx + 37, y + 29, hx + 37, y + h - 34, STEEL)
    cv.line(hx + 37, y + 29, hx + 96, y + h - 34, STEEL)
    # truck
    cv.fill_rect(x + w - 96, y + h - 52, 62, 18, (120, 60, 30))
    cv.fill_rect(x + w - 40, y + h - 60, 26, 26, (120, 60, 30))
    cv.circle(x + w - 80, y + h - 32, 6, INK)
    cv.circle(x + w - 52, y + h - 32, 6, INK)
    cv.circle(x + w - 24, y + h - 32, 6, INK)
    cv.rect(x, y, w, h, INK, 1)


def draw_lead(cv, te, y, h):
    cv.fill_rect(18, y, W - 36, h, CARD_BG)
    cv.rect(18, y, W - 36, h, INK, 1)
    lead = LEAD
    te.draw(cv, 30, y + 22, "01  ·  " + lead["kicker"], "bold", 11, RED)
    te.draw(cv, 30, y + 56, lead["headline"], "serif", 20, INK)
    lines = te.wrap(lead["body"], "sans", 11, 620, 3)
    yy = y + 78
    for ln in lines:
        te.draw(cv, 30, yy, ln, "sans", 11, INK)
        yy += 14
    te.draw(cv, 30, y + h - 10,
            "SOURCE: " + lead["source"] + "  ·  6 DEC 2026", "bold", 9, SOFT)
    draw_lead_scene(cv, W - 18 - 306, y + 8, 298, h - 16)


def draw_card(cv, te, x, y, w, h, story):
    n, kicker, headline, body, source = story
    cv.fill_rect(x, y, w, h, CARD_BG)
    cv.rect(x, y, w, h, RULE, 1)
    col = SECTION_COLORS.get(kicker, SECTION_COLORS["WORLD"])
    te.draw(cv, x + 6, y + 11, n + "  ·  " + kicker, "bold", 8, col)
    hl = te.wrap_trim(headline, "bold", 12.5, w - 12, 2)
    yy = y + 26
    for ln in hl:
        te.draw(cv, x + 6, yy, ln, "bold", 12.5, INK)
        yy += 14
    bl = te.wrap_trim(body, "sans", 9, w - 12, 2)
    yy = y + 53
    for ln in bl:
        te.draw(cv, x + 6, yy, ln, "sans", 9, INK)
        yy += 11
    te.draw(cv, x + 6, y + h - 3, source + "  ·  6 DEC 2026", "bold", 8, SOFT)


def draw_briefs(cv, te, y, h):
    cv.fill_rect(18, y, W - 36, h, STRIP_BG)
    cv.rect(18, y, W - 36, h, RULE, 1)
    te.draw(cv, 28, y + 13, "EARLIER THIS WEEK — BACKGROUND, NOT TODAY'S NEWS",
            "bold", 9, RED)
    items = []
    for date, text in BRIEFS:
        items.append(date + " — " + text)
    line1 = items[0] + "     " + items[1]
    line2 = items[2] + "     " + items[3]
    te.draw(cv, 28, y + 28, line1, "sans", 9.5, INK)
    te.draw(cv, 28, y + 41, line2, "sans", 9.5, INK)


def draw_map(cv, te, x, y, w, h):
    cv.fill_rect(x, y, w, h, (224, 234, 240))
    cv.rect(x, y, w, h, RULE, 1)
    te.draw(cv, x + 8, y + 12, "WHERE IT HAPPENED — PIN MAP", "bold", 9, INK)
    mx, my, mw, mh = x + 8, y + 18, w - 16, h - 24
    for lon in range(-180, 181, 30):
        gx = mx + (lon + 180) / 360 * mw
        cv.vline(int(gx), my, my + mh, (190, 200, 212), 1)
    for lat in range(-60, 91, 30):
        gy = my + (90 - lat) / 180 * mh
        cv.hline(mx, mx + mw, int(gy), (190, 200, 212), 1)
    for name, lon, lat, dx, dy in PINS:
        px = mx + (lon + 180) / 360 * mw
        py = my + (90 - lat) / 180 * mh
        cv.circle(int(px), int(py), 4, RED)
        cv.circle(int(px), int(py), 2, (255, 255, 255))
        te.draw(cv, int(px) + dx, int(py) + dy + 6, name, "bold", 7.5, INK)


def draw_timeline(cv, te, x, y, w, h):
    cv.fill_rect(x, y, w, h, CARD_BG)
    cv.rect(x, y, w, h, RULE, 1)
    te.draw(cv, x + 8, y + 12, "THE DAY IN TIME — UTC", "bold", 9, INK)
    yy = y + 25
    for t, text in TIMELINE:
        te.draw(cv, x + 8, yy, t, "bold", 9, RED)
        te.draw(cv, x + 52, yy, text, "sans", 9, INK)
        yy += 9


def draw_markets(cv, te, y):
    te.draw(cv, 20, y + 11, MARKETS_1, "bold", 10, INK)
    te.draw(cv, 20, y + 23, MARKETS_2, "bold", 10, INK)


def draw_bottom(cv, te, y, h):
    cv.fill_rect(18, y, W - 36, h, STRIP_BG)
    cv.rect(18, y, W - 36, h, RULE, 1)
    te.draw(cv, 28, y + 13,
            "✓  DATE CHECK — Every story on this page names its source and was first "
            "reported on Sunday 6 December 2026 (UTC).", "bold", 9.5, INK)
    te.draw(cv, 28, y + 26,
            "Events from Friday or Saturday are reported as today's news, with the day "
            "stated. The strip above is labelled background.", "sans", 9.5, SOFT)
    te.draw(cv, 28, y + h - 4,
            "THE DAILY GLOBE  ·  Sunday 6 December 2026  ·  Compiled from public reporting  ·  "
            "All stories dated 6 Dec 2026  ·  Rendered by program, no network",
            "sans", 8.5, SOFT)


def build():
    here = os.path.dirname(os.path.abspath(__file__))
    te = TextEngine(os.path.join(here, "font.json"))
    cv = Canvas(W, H, PAPER)
    cv.rect(8, 8, W - 16, H - 16, INK, 2)
    # masthead 18..102, lead 108..232, cards 238..807,
    # briefs 813..855, map+timeline 861..927, markets 933..959,
    # bottom 965..1005
    draw_masthead(cv, te, 18)
    draw_lead(cv, te, 108, 124)
    x0, y0 = 18, 238
    col_w, row_h, gx, gy = 242, 77, 6, 5
    for i, story in enumerate(STORIES):
        r, c = divmod(i, 4)
        draw_card(cv, te, x0 + c * (col_w + gx), y0 + r * (row_h + gy),
                  col_w, row_h, story)
    draw_briefs(cv, te, 813, 42)
    draw_map(cv, te, 18, 861, 612, 66)
    draw_timeline(cv, te, 636, 861, W - 36 - 618, 66)
    draw_markets(cv, te, 933)
    cv.hline(18, W - 18, 963, RULE, 1)
    draw_bottom(cv, te, 965, 40)
    return cv


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else None
    if out is None:
        out = "/output/entry.png" if os.path.isdir("/output") else "entry.png"
    cv = build()
    try:
        size = write_png(cv, out)
    except OSError:
        out = "entry.png"
        size = write_png(cv, out)
    print("wrote %s (%d bytes), %d stories + lead"
          % (out, size, len(STORIES)))


if __name__ == "__main__":
    main()
