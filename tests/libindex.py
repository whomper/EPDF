#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""What the Library's Gateway side takes from EPDF's sources (docs/LIBRARY.md,
decided 1 Dec 2026), on a book made here from scratch:

  - a converted copy that keeps its original pages (a master-pages
    document) converted again is, byte for byte, the master converted:
    mono pages, 256-colour pages in a screen's pens, and with the original
    pages kept again; its /Source names the master, not the copy;
  - build/pdftext --index: one run, "pages N kind K title T", then each
    page after a form feed; the master, its master-pages copy and its
    optimised copy give the same text, kinds master, master-pages and
    optimised; the /Info /Title in UTF-8 (UTF-16 with its mark and
    PDFDocEncoding); a file that isn't a PDF fails with 1.

Needs build/econvert and build/pdftext (make test)."""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "hatari"))
from pdfgen import make_pdf, book, jpeg  # noqa: E402

EC = os.path.join(TOP, "build", "econvert")
PT = os.path.join(TOP, "build", "pdftext")
FONTS = os.path.join(TOP, "third_party", "liberation", "fonts")
BASE = ["--fonts", FONTS, "--pictures", "screen", "--page-width", "640", "--picture-width", "640"]
PENS = "".join("%02x%02x%02x" % (i & 0xe0, (i & 0x1c) << 3, (i & 3) << 6) for i in range(256))

fails = 0


def check(ok, what):
    global fails
    print("%s  %s" % ("ok  " if ok else "FAIL", what))
    if not ok:
        fails += 1


def conv(src, out, *extra):
    subprocess.run([EC] + BASE + list(extra) + [src, out], check=True, stdout=subprocess.DEVNULL)
    return open(out, "rb").read()


def index(pdf):
    r = subprocess.run([PT, "--index", pdf], capture_output=True)
    return r.returncode, r.stdout


def with_title(src, out, title):
    """src with an /Info /Title (raw bytes of the string), as an update"""
    b = open(src, "rb").read()
    start = int(b[b.rindex(b"startxref") + 9:].split()[0])
    size = int(b[b.rindex(b"/Size") + 5:].split(b"/")[0].split(b">")[0])
    root = re.search(rb"/Root\s+\d+\s+\d+\s+R", b[b.rindex(b"trailer"):]).group(0)
    at = len(b)
    obj = b"%d 0 obj\n<< /Title (" % size + title + b") >>\nendobj\n"
    xref = b"xref\n0 1\n0000000000 65535 f \n%d 1\n%010d 00000 n \n" % (size, at)
    trailer = b"trailer\n<< /Size %d %s /Info %d 0 R /Prev %d >>\nstartxref\n%d\n%%%%EOF\n" % (
        size + 1, root, size, start, at + len(obj))
    open(out, "wb").write(b + obj + xref + trailer)


def main():
    for p in (EC, PT):
        if not os.path.exists(p):
            sys.exit("libindex: %s first" % os.path.relpath(p, TOP))
    with tempfile.TemporaryDirectory() as w:
        master = os.path.join(w, "master.pdf")
        make_pdf(master, book(5), pictures={1: (jpeg(200, 150), 200, 150, 300, 225)})
        kept = os.path.join(w, "kept.pdf")
        conv(master, kept, "--pages", "mono", "--keep-original")
        for name, extra in (("mono pages", ["--pages", "mono"]),
                            ("256-colour pages", ["--pages", "colour", "--pens-hex", PENS, "--column", "600",
                                                  "--aspect", "16"]),
                            ("the original pages kept again", ["--pages", "mono", "--keep-original"])):
            a = conv(master, os.path.join(w, "a.pdf"), *extra)
            b = conv(kept, os.path.join(w, "b.pdf"), *extra)
            check(a == b, "master-pages converted again: %s, byte for byte the master's" % name)
        check(b"/Name (master.pdf)" in b and b"(kept.pdf)" not in b, "its /Source names the master")

        opt = os.path.join(w, "opt.pdf")
        conv(master, opt, "--pages", "mono")
        texts = {}
        for kind, pdf in (("master", master), ("master-pages", kept), ("optimised", opt)):
            rc, out = index(pdf)
            head, _, body = out.partition(b"\n")
            check(rc == 0 and head == b"pages 5 kind %s title " % kind.encode(), "%s: %r" % (kind, head))
            check(body.count(b"\f") == 5 and len(body) > 1000, "%s: 5 pages of text" % kind)
            check(b"\x7f" not in body, "%s: no picture lines" % kind)
            texts[kind] = body
        check(texts["master"] == texts["master-pages"] == texts["optimised"], "the three give the same text")

        t1 = os.path.join(w, "t1.pdf")
        with_title(master, t1, b"\xfe\xff\x05\xd0\x05\xd1\x00 \x00S\x00T")
        rc, out = index(t1)
        check(rc == 0 and out.split(b"\n")[0] == "pages 5 kind master title אב ST".encode(),
              "a UTF-16 title: %r" % out.split(b"\n")[0])
        t2 = os.path.join(w, "t2.pdf")
        with_title(master, t2, b"Caf\xe9")
        rc, out = index(t2)
        check(rc == 0 and out.split(b"\n")[0].endswith("title Café".encode()), "a PDFDocEncoding title")
        bad = os.path.join(w, "x.pdf")
        open(bad, "wb").write(b"GIF89a not a pdf")
        rc, out = index(bad)
        check(rc == 1 and not out, "not a PDF: 1, nothing on stdout")
    print("libindex: %s" % ("FAILED" if fails else "all passed"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
