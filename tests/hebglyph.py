#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""Hebrew set a glyph at a time (5 Dec 2026: each letter its own string
at its place, as some programs write a PDF, came out in the text view
with a space between every two letters, "ש ל ו ם"). The page is made here
from scratch with tests/rtlorder.py's font (Identity-H, DW 550): each
letter drawn alone 5.5 points after the one before it, the words a space
apart. A space only where there is a gap: the words whole, one space
between them, in lines mostly Hebrew and mostly Latin, and Hebrew words
drawn whole keep their spaces. Needs build/pdftext (make test)."""
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rtlorder  # noqa: E402

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEP = 5.5      # DW 550 at 10 points


def glyphs(visual, x):
    """each character of a line as drawn left to right a string of its own"""
    out = []
    for ch in visual:
        if ch != " ":
            out.append((ch, x))
        x += STEP
    return out


LINES = [
    ("שלום עולם", glyphs("םלוע םולש", 300)),
    ("מחיר 42 שקל", glyphs("לקש 42 ריחמ", 300)),
    ("ספר טוב מאוד", glyphs("דואמ בוט רפס", 250)),
    ("The word שלום in English text", glyphs("The word םולש in English text", 60)),
    ("שלום עולם", [("םלוע", 300), ("םולש", 300 + 5 * STEP)]),
]


def main():
    tool = os.path.join(TOP, "build", "pdftext")
    with tempfile.TemporaryDirectory() as d:
        pdf = os.path.join(d, "heb.pdf")
        rtlorder.make(pdf, LINES)
        got = subprocess.run([tool, pdf, "1"], capture_output=True, check=True).stdout.decode("utf-8", "replace")
    lines = [l.strip() for l in got.splitlines() if l.strip()]
    bad = 0
    for want, _p in LINES:
        ok = want in lines
        print(("ok    " if ok else "FAIL  ") + want)
        bad += not ok
    if bad:
        print("got:\n" + "\n".join(lines))
    print("hebglyph: %s" % ("ok" if not bad else "FAILED"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
