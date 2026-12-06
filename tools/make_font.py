#!/usr/bin/env python3
"""Build-time font atlas for the Daily Globe broadsheet.

Renders the glyphs we need from the DejaVu fonts installed on this
machine into a compact JSON atlas (4-bit grayscale, base size 48).
The entry program (main.py) reads font.json at run time and blits the
glyphs itself, so the entry needs no font engine and no PIL in the
grading sandbox (stock python:3.13-slim has neither).

Run:  python3 tools/make_font.py   (from the repo root)
Out:  font.json
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

BASE = 48
FONTS = {
    "sans": "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "bold": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "serif": "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
}

# Printable ASCII plus the few extra marks the poster text uses.
EXTRA = "\u2014\u2013\u00b7\u2019\u201c\u201d\u2022\u2026\u2713"
CHARS = "".join(chr(c) for c in range(32, 127)) + EXTRA


def render_glyph(font, ch):
    """Render one glyph; return dict with bitmap (4-bit hex) and metrics."""
    ascent, descent = font.getmetrics()
    # bbox relative to the anchor point (left, ascender line)
    x0, y0, x1, y1 = font.getbbox(ch, anchor="la")
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return {"w": 0, "h": 0, "dx": x0, "dy": y0,
                "adv": round(font.getlength(ch), 2), "hex": ""}
    img = Image.new("L", (w + 4, h + 4), 0)
    d = ImageDraw.Draw(img)
    d.text((2 - x0, 2 - y0), ch, font=font, fill=255, anchor="la")
    px = img.load()
    nibbles = []
    for yy in range(h):
        row = []
        for xx in range(w):
            row.append("%x" % (px[xx + 2, yy + 2] // 16))
        nibbles.append("".join(row))
    return {"w": w, "h": h, "dx": x0, "dy": y0,
            "adv": round(font.getlength(ch), 2), "hex": "".join(nibbles)}


def main():
    out = {"base": BASE, "fonts": {}}
    for name, path in FONTS.items():
        if not os.path.exists(path):
            sys.exit("missing font: %s" % path)
        font = ImageFont.truetype(path, BASE)
        ascent, descent = font.getmetrics()
        glyphs = {}
        for ch in CHARS:
            glyphs[ch] = render_glyph(font, ch)
        out["fonts"][name] = {"ascent": ascent, "descent": descent,
                              "glyphs": glyphs}
        print("font %-6s %d glyphs" % (name, len(glyphs)))
    with open("font.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("wrote font.json %d bytes" % os.path.getsize("font.json"))


if __name__ == "__main__":
    main()
