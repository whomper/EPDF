#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""Whole colour pages in a 256-colour screen's pens (decided 30 Nov 2026):
the showcase's cut (tests/hatari/showcase.py) converted by build/econvert
with --pages colouronly, without pens (TOS's 16 colours, 4 bits a pixel,
as before) and with a palette of 256 pens (8 bits a pixel, the palette the
pens given). The 256-colour page keeps the text's ink: of the dark pixels
of poppler's page at the same width, at least 97 % are dark in it within a
pixel (pens.c: a colour near a pen is that pen; common's dither had made
thin letters lose pixels). Needs build/econvert, pdfimages and pdftoppm
(make test)."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "hatari"))
import showcase  # noqa: E402

EC = os.path.join(TOP, "build", "econvert")
FONTS = os.path.join(TOP, "third_party", "liberation", "fonts")


def pens():
    tos = [(255, 255, 255), (255, 0, 0), (0, 255, 0), (255, 255, 0), (0, 0, 255), (255, 0, 255), (0, 255, 255),
           (187, 187, 187), (136, 136, 136), (170, 0, 0), (0, 170, 0), (170, 170, 0), (0, 0, 170), (170, 0, 170),
           (0, 170, 170), (0, 0, 0)]
    cube = [(r * 51, g * 51, b * 51) for r in range(6) for g in range(6) for b in range(6)]
    grey = [(v * 255 // 23,) * 3 for v in range(24)]
    return (tos + cube + grey)[:256]


def colour_images(pdf):
    """each /Colour image: (width, height, bits, palette entries, palette bytes)"""
    d = open(pdf, "rb").read()
    out = []
    for m in re.finditer(rb"/Width (\d+) /Height (\d+) /ColorSpace \[/Indexed /DeviceRGB (\d+) <([0-9A-Fa-f]+)>\] "
                         rb"/BitsPerComponent (\d+)", d):
        out.append((int(m.group(1)), int(m.group(2)), int(m.group(5)), int(m.group(3)) + 1, bytes.fromhex(m.group(4).decode())))
    return out


def main():
    for tool in ("pdfimages", "pdftoppm"):
        if not shutil.which(tool):
            print("pages256: SKIPPED (no %s)" % tool)
            return 0
    if not os.path.exists(EC):
        sys.exit("pages256: build/econvert first")
    bad = []
    from PIL import Image
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "in.pdf")
        showcase.cut(src)
        pf = os.path.join(d, "pens.bin")
        p = pens()
        open(pf, "wb").write(bytes(c for t in p for c in t))
        c16, c256 = os.path.join(d, "c16.pdf"), os.path.join(d, "c256.pdf")
        for out, extra in ((c16, []), (c256, ["--pens", pf])):
            r = subprocess.run([EC, "--fonts", FONTS, "--pages", "colouronly"] + extra + [src, out], capture_output=True, text=True)
            if r.returncode:
                bad.append("%s not converted: %s" % (os.path.basename(out), r.stderr[-200:]))
        if not bad:
            a = [i for i in colour_images(c16) if i[0] >= 400]
            b = [i for i in colour_images(c256) if i[0] >= 400]
            if not a or any(i[2] != 4 or i[3] != 16 for i in a):
                bad.append("without pens the colour pages aren't TOS's 16 at 4 bits: %s" % [(i[2], i[3]) for i in a])
            if not b or any(i[2] != 8 or i[3] != 256 for i in b):
                bad.append("with 256 pens the colour pages aren't 8 bits of 256: %s" % [(i[2], i[3]) for i in b])
            if b and b[0][4] != bytes(c for t in p for c in t):
                bad.append("the 256-colour page's palette isn't the pens given")
            if b:
                # the first page's ink against poppler's at the page's width
                w, h = b[0][0], b[0][1]
                subprocess.run(["pdfimages", "-png", "-f", "1", "-l", "1", c256, os.path.join(d, "img")], check=True)
                imgs = sorted(f for f in os.listdir(d) if f.startswith("img") and f.endswith(".png"))
                page = Image.open(os.path.join(d, imgs[-1])).convert("L")
                subprocess.run(["pdftoppm", "-f", "1", "-l", "1", "-scale-to-x", str(w), "-scale-to-y", str(h), "-gray",
                                "-png", src, os.path.join(d, "ref")], check=True)
                ref = Image.open(os.path.join(d, sorted(f for f in os.listdir(d) if f.startswith("ref"))[0])).convert("L")
                if ref.size != page.size:
                    ref = ref.resize(page.size)
                P, R = page.load(), ref.load()
                ink = kept = 0
                for y in range(1, h - 1):
                    for x in range(1, w - 1):
                        if R[x, y] < 96:
                            ink += 1
                            if min(P[x + dx, y + dy] for dx in (-1, 0, 1) for dy in (-1, 0, 1)) < 128:
                                kept += 1
                share = kept / ink if ink else 0
                print("  the 256-colour page's ink: %d of poppler's %d dark pixels (%.1f %%)" % (kept, ink, 100 * share))
                if share < 0.97:
                    bad.append("the 256-colour page kept %.1f %% of the text's ink" % (100 * share))
            print("  sizes: 16 colours %d bytes, 256 colours %d bytes" % (os.path.getsize(c16), os.path.getsize(c256)))
    for m in bad:
        print("FAIL  " + m)
    print("pages256: %s" % ("ok" if not bad else "FAILED (%d)" % len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
