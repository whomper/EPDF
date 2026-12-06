#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""A page's annotations drawn into the page (decided 5 Dec 2026: highlights
and notes in the optimised copy and View > Pages). A PDF made here from
scratch, its page of two lines of black text with:

  a highlight with an appearance (yellow, /BM /Multiply): drawn under the
      text, the box yellow and the words still black in it;
  a highlight with none, its /QuadPoints and /C green: filled green under
      the second line, the words black;
  a note with an appearance (a red square, its BBox 10 x 10 fitted to a
      20 x 20 /Rect, a /Matrix that turns it): red there, and its own text
      ("NOTEWORD") no part of the page's text in the converted copy;
  a hidden one (/F 2, blue) and a pop-up (green): not drawn.

The page drawn by build/econvert --render (render.ovl's renderer) and the
copy econvert makes from it read back as EPDF's store has it (econvert
--store). Needs build/econvert (make test)."""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
EC = os.path.join(TOP, "build", "econvert")
FONTS = os.path.join(TOP, "third_party", "liberation", "fonts")
W = 700


def pdf(objs):
    """objs: {number: bytes}; the catalog is 1"""
    out = bytearray(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n")
    offs = {}
    for n in sorted(objs):
        offs[n] = len(out)
        out += b"%d 0 obj\n" % n + objs[n] + b"\nendobj\n"
    x = len(out)
    top = max(objs) + 1
    out += b"xref\n0 %d\n0000000000 65535 f \n" % top
    for n in range(1, top):
        out += b"%010d 00000 n \n" % offs[n] if n in offs else b"0000000000 65535 f \n"
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (top, x)
    return bytes(out)


def stream(d, body):
    return b"<< " + d + b" /Length %d >>\nstream\n" % len(body) + body + b"\nendstream"


def make(path):
    content = (b"BT /F1 24 Tf 72 700 Td (Highlighted words here) Tj ET\n"
               b"BT /F1 24 Tf 72 600 Td (Second line marked too) Tj ET\n")
    hl_ap = b"q /G0 gs 1 1 0 rg 0 0 300 30 re f Q"
    note_ap = b"q 1 0 0 rg 0 0 10 10 re f Q BT /F1 2 Tf 1 1 Td (NOTEWORD) Tj ET"
    blue_ap = b"q 0 0 1 rg 0 0 50 50 re f Q"
    objs = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        2: b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        3: b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R"
           b" /Resources << /Font << /F1 5 0 R >> >> /Annots [6 0 R 8 0 R 9 0 R 11 0 R 13 0 R] >>",
        4: stream(b"", content),
        5: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        # a highlight with its appearance: 300 x 30 at 66,692
        6: b"<< /Type /Annot /Subtype /Highlight /Rect [66 692 366 722] /C [1 1 0]"
           b" /QuadPoints [66 722 366 722 66 692 366 692] /AP << /N 7 0 R >> >>",
        7: stream(b"/Type /XObject /Subtype /Form /BBox [0 0 300 30]"
                  b" /Resources << /ExtGState << /G0 << /BM /Multiply >> >> >>", hl_ap),
        # a highlight with none: green quads over the second line
        8: b"<< /Type /Annot /Subtype /Highlight /Rect [66 592 366 622] /C [0 1 0]"
           b" /QuadPoints [66 622 366 622 66 592 366 592] >>",
        # a note: its 10 x 10 box turned a quarter by its matrix, fitted to 500,400 .. 520,420
        9: b"<< /Type /Annot /Subtype /Text /Rect [500 400 520 420] /AP << /N 10 0 R >> /Popup 13 0 R >>",
        10: stream(b"/Type /XObject /Subtype /Form /BBox [0 0 10 10] /Matrix [0 1 -1 0 0 0]"
                   b" /Resources << /Font << /F1 5 0 R >> >>", note_ap),
        # hidden
        11: b"<< /Type /Annot /Subtype /Square /F 2 /Rect [100 200 150 250] /AP << /N 12 0 R >> >>",
        12: stream(b"/Type /XObject /Subtype /Form /BBox [0 0 50 50]", blue_ap),
        # a pop-up, with an appearance that would show
        13: b"<< /Type /Annot /Subtype /Popup /Rect [300 100 350 150] /AP << /N 12 0 R >> >>",
    }
    open(path, "wb").write(pdf(objs))


def ppm(path):
    d = open(path, "rb").read()
    parts = d.split(maxsplit=4)
    w, h = int(parts[1]), int(parts[2])
    return w, h, parts[4][-w * h * 3:]


def main():
    if not os.path.exists(EC):
        sys.exit("annots: build/econvert first")
    fails = []
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "annots.pdf")
        make(src)
        out = os.path.join(tmp, "p1.ppm")
        r = subprocess.run([EC, "--fonts", FONTS, "--width", str(W), "--render", "1", out, src],
                           capture_output=True, text=True)
        if r.returncode or not os.path.exists(out):
            sys.exit("annots: econvert --render failed: %s" % r.stderr[-400:])
        w, h, px = ppm(out)
        s = w / 612.0

        def at(x, y):
            """the pixel at the point x, y (from the page's foot)"""
            i = (int((792 - y) * s) * w + int(x * s)) * 3
            return tuple(px[i:i + 3])

        def count(x0, y0, x1, y1, test):
            n = 0
            for yy in range(int((792 - y1) * s) + 1, int((792 - y0) * s) - 1):
                for xx in range(int(x0 * s) + 1, int(x1 * s) - 1):
                    i = (yy * w + xx) * 3
                    if test(px[i], px[i + 1], px[i + 2]):
                        n += 1
            return n

        def yellow(r, g, b):
            return r > 200 and g > 200 and b < 80

        def green(r, g, b):
            return r < 80 and g > 200 and b < 80

        def dark(r, g, b):
            return r < 80 and g < 80 and b < 80

        def red(r, g, b):
            return r > 200 and g < 80 and b < 80

        def blue(r, g, b):
            return r < 80 and g < 80 and b > 200

        checks = [
            ("the highlight's box yellow", count(300, 694, 364, 720, yellow) > 500),
            ("the words black in the highlight", count(72, 694, 300, 720, dark) > 300),
            ("the quads green under the second line", count(66, 594, 364, 620, green) > 2000),
            ("the second line's words black", count(72, 594, 300, 620, dark) > 300),
            ("the note's square red at its /Rect", count(501, 401, 519, 419, red) > 200),
            ("nothing red outside the note's /Rect", count(470, 380, 498, 440, red) == 0),
            ("the hidden annotation not drawn", count(100, 200, 150, 250, blue) == 0),
            ("the pop-up not drawn", count(300, 100, 350, 150, blue) == 0),
        ]
        for name, ok in checks:
            print("%s %s" % ("ok  " if ok else "FAIL", name))
            if not ok:
                fails.append(name)
        # the converted copy: its text the page's, not the note's
        copy = os.path.join(tmp, "copy.pdf")
        r = subprocess.run([EC, "--fonts", FONTS, src, copy], capture_output=True, text=True)
        if r.returncode or not os.path.exists(copy):
            fails.append("econvert didn't convert it: %s" % r.stderr[-300:])
        else:
            t = subprocess.run([EC, "--store", copy, "1"], capture_output=True).stdout.decode("latin-1")
            ok = "Highlighted words here" in t and "NOTEWORD" not in t
            print("%s the copy's text the page's, without the note's" % ("ok  " if ok else "FAIL"))
            if not ok:
                fails.append("the copy's text: %r" % t[:200])
    print("annots: all passed" if not fails else "annots: %d failed" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
