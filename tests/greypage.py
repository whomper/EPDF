#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""A page of black text and grey shading, no colour, converted with
--pages colouronly (decided 8 Dec 2026: the Gateway works exactly as the
Atari draws the page on its screen). With the screen's pens (16 or 256) it
comes as a colour page in those pens and no mono page, on a true-colour
screen (--true-colour) in 8-bit RGB; without pens (a
screen not known) as before, the mono page, since it has no colour. Needs
build/econvert (make test)."""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import pages256  # noqa: E402

EC = os.path.join(TOP, "build", "econvert")
FONTS = os.path.join(TOP, "third_party", "liberation", "fonts")


def pdf(path):
    """one A4 page: a title, lines of text and four light grey boxes"""
    c = ["BT /F1 18 Tf 300 780 Td (SAMPLE FORM) Tj ET"]
    for k in range(4):
        c.append("0.85 g %d %d 240 30 re f 0 g" % (300, 640 - k * 60))
    y = 690
    for i in range(30):
        c.append("BT /F1 8 Tf 50 %d Td (Line %d of the form, with its words.) Tj ET" % (y, i))
        y -= 11
    s = "\n".join(c).encode()
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
            b"/Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(s) + s + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out = b"%PDF-1.4\n"
    offs = []
    for i, o in enumerate(objs):
        offs.append(len(out))
        out += b"%d 0 obj\n" % (i + 1) + o + b"\nendobj\n"
    x = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for o in offs:
        out += b"%010d 00000 n \n" % o
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, x)
    open(path, "wb").write(out)


def wholes(path):
    """the whole pages' kinds: 'colour N' (N pens), 'rgb' or 'mono', 400 or more wide"""
    d = open(path, "rb").read()
    out = []
    for m in re.finditer(rb"/Width (\d+) /Height \d+ /ColorSpace (\[/Indexed /DeviceRGB (\d+)|/DeviceGray|/DeviceRGB)", d):
        if int(m.group(1)) >= 400:
            out.append("colour %d" % (int(m.group(3)) + 1) if m.group(3) else
                       "mono" if m.group(2) == b"/DeviceGray" else "rgb")
    return out


def main():
    if not os.path.exists(EC):
        sys.exit("greypage: build/econvert first")
    bad = []
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "in.pdf")
        pdf(src)
        p256 = pages256.pens()
        cases = (("no pens", None, ["mono"]),
                 ("16 pens", p256[:16], ["colour 16"]),
                 ("256 pens", p256, ["colour 256"]),
                 ("true colour", "true", ["rgb"]))
        for name, pens, want in cases:
            out = os.path.join(d, "out.pdf")
            extra = []
            if pens == "true":
                extra = ["--true-colour"]
            elif pens:
                pf = os.path.join(d, "pens.bin")
                open(pf, "wb").write(bytes(c for t in pens for c in t))
                extra = ["--pens", pf]
            r = subprocess.run([EC, "--fonts", FONTS, "--pages", "colouronly"] + extra + [src, out],
                               capture_output=True, text=True)
            if r.returncode:
                bad.append("%s: not converted: %s" % (name, r.stderr[-200:]))
                continue
            got = sorted(set(wholes(out)))
            if got != want:
                bad.append("%s: the whole page is %s, not %s" % (name, got, want))
    for b in bad:
        print("greypage: " + b)
    print("greypage: %s" % ("FAILED" if bad else "ok (no pens: mono; 16 and 256 pens: the page in them; true colour: RGB)"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
