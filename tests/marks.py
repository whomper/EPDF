#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""The text view's highlights (decided 5 Dec 2026; their look 6 Dec 2026):
the extractor marks the text a highlight annotation covers. PDFs made here
from scratch, read by build/pdftext with PDFTEXT_MARKS=1 ([[RGB:...]]):

  part of a line: "Alpha Beta Gamma Delta" in one Tj, a highlight over
      "Beta Gamma" (its quads from Helvetica's widths): only those words;
  a page turned a quarter (/Rotate 90): its highlight found through the turn;
  a hidden highlight (/F 2) and a note: nothing marked;
  a highlight with /Rect and no /QuadPoints, /C a grey: marked "888";
  no highlights: the text as before, byte for byte without PDFTEXT_MARKS.

The optimised copy keeps them: build/econvert converts the page (plain, and
with a picture's line before the words, which the converter rewrites), its
/AERA /Marks read back as EPDF's store has them where the original's are.

Needs build/pdftext and build/econvert (make test)."""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
PT = os.path.join(TOP, "build", "pdftext")
EC = os.path.join(TOP, "build", "econvert")
FONTS = os.path.join(TOP, "third_party", "liberation", "fonts")

# Helvetica's widths (1000 units) for the letters used
HW = {" ": 278, "A": 667, "B": 667, "G": 778, "D": 722, "l": 222, "p": 556, "h": 556, "a": 556,
      "e": 556, "t": 278, "m": 833}


def width(s, size):
    return sum(HW[c] for c in s) * size / 1000.0


def pdf(objs):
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


def stream(body):
    return b"<< /Length %d >>\nstream\n" % len(body) + body + b"\nendstream"


def page_pdf(path, annots, rotate=0, extra=b"", picture=False):
    line = "Alpha Beta Gamma Delta"
    pic = b"q 200 0 0 50 72 730 cm /Im1 Do Q\n" if picture else b""
    content = (pic + b"BT /F1 20 Tf 72 700 Td (%s) Tj ET\n" % line.encode() +
               b"BT /F1 20 Tf 72 600 Td (Second line) Tj ET\n" + extra)
    objs = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        2: b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        3: b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Rotate %d"
           b" /Resources << /Font << /F1 5 0 R >>%s >> /Annots [%s] >>"
           % (rotate, b" /XObject << /Im1 60 0 R >>" if picture else b"",
              b" ".join(b"%d 0 R" % (10 + i) for i in range(len(annots)))),
        4: stream(content),
        5: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    }
    if picture:     # (a grey ramp 64 x 16: its line before the words; object 60, the copy's 6 or so)
        objs[60] = (b"<< /Type /XObject /Subtype /Image /Width 64 /Height 16 /ColorSpace /DeviceGray"
                   b" /BitsPerComponent 8 /Length 1024 >>\nstream\n" +
                   bytes((x * 4) & 255 for y in range(16) for x in range(64)) + b"\nendstream")
    for i, a in enumerate(annots):
        objs[10 + i] = a
    open(path, "wb").write(pdf(objs))


def quad(x0, y0, x1, y1):
    return b"[%.2f %.2f %.2f %.2f %.2f %.2f %.2f %.2f]" % (x0, y1, x1, y1, x0, y0, x1, y0)


def store(path):
    env = dict(os.environ, PDFTEXT_MARKS="1")
    r = subprocess.run([EC, "--store", path, "1"], capture_output=True, env=env)
    return r.stdout.decode("latin-1")


def read(path, marks=True):
    env = dict(os.environ)
    if marks:
        env["PDFTEXT_MARKS"] = "1"
    else:
        env.pop("PDFTEXT_MARKS", None)
    r = subprocess.run([PT, path, "1"], capture_output=True, env=env)
    return r.stdout.decode("utf-8", "replace")


def main():
    if not os.path.exists(PT):
        sys.exit("marks: build/pdftext first")
    fails = []

    def check(name, ok, got):
        print("%s %s" % ("ok  " if ok else "FAIL", name))
        if not ok:
            print("     got %r" % got)
            fails.append(name)

    x0 = 72 + width("Alpha ", 20) - 1
    x1 = 72 + width("Alpha Beta Gamma", 20) + 1
    hl = b"<< /Type /Annot /Subtype /Highlight /Rect [%.2f 694 %.2f 720] /C [0 1 1] /QuadPoints %s >>" % (
        x0, x1, quad(x0, 694, x1, 720))
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "part.pdf")
        page_pdf(p, [hl])
        t = read(p)
        check("part of a line: Beta Gamma alone, cyan", "Alpha [[0FF:Beta Gamma" in t and "]] Delta" in t, t)
        check("the second line unmarked", "\nSecond line" in t and "[[" not in t.split("\n", 1)[1], t)

        r = os.path.join(tmp, "turned.pdf")
        page_pdf(r, [hl], rotate=90)
        t = read(r)
        check("a turned page: its highlight found", "[[0FF:Beta Gamma" in t and "Delta" in t, t)

        h = os.path.join(tmp, "hidden.pdf")
        page_pdf(h, [b"<< /Type /Annot /Subtype /Highlight /F 2 /Rect [60 690 400 725] /QuadPoints %s >>"
                     % quad(60, 690, 400, 725),
                     b"<< /Type /Annot /Subtype /Text /Rect [60 690 400 725] >>"])
        t = read(h)
        check("a hidden highlight and a note: nothing marked", "[[" not in t and "Alpha Beta" in t, t)

        g = os.path.join(tmp, "rect.pdf")
        page_pdf(g, [b"<< /Type /Annot /Subtype /Highlight /Rect [60 594 300 622] /C [0.53] >>"])
        t = read(g)
        check("a /Rect, a grey /C: the second line", "[[888:Second line]]" in t, t)

        # the optimised copy keeps them (/AERA /Marks), its text read back
        # as EPDF's store has it, with a picture's line before the words
        # (rewritten by the converter: the runs moved with the text)
        for name, pic in (("plain", False), ("picture", True)):
            src = os.path.join(tmp, "c%s.pdf" % name)
            copy = os.path.join(tmp, "c%s-copy.pdf" % name)
            page_pdf(src, [hl], picture=pic)
            r = subprocess.run([EC, "--fonts", FONTS, src, copy], capture_output=True, text=True)
            if r.returncode or not os.path.exists(copy):
                check("the copy made (%s)" % name, False, r.stderr[-300:])
                continue
            a = store(src)
            b = store(copy)
            check("the copy's marks where the page's are (%s)" % name,
                  "[[0FF:Beta Gamma]]" in b and a.replace("\x7f", "").split("Alpha")[1:] ==
                  b.replace("\x7f", "").split("Alpha")[1:], (a, b))
            check("the copy's /Marks in its page (%s)" % name, b"/Marks [" in open(copy, "rb").read(), "")

        n = os.path.join(tmp, "none.pdf")
        page_pdf(n, [])
        check("no highlights: the text as without marks", read(n) == read(n, marks=False), read(n))
    print("marks: all passed" if not fails else "marks: %d failed" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
