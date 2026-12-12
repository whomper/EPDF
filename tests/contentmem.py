#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""A page whose content stream can't be opened for want of memory is failed,
not read empty (12 Dec 2026: a 1 MB ST stored most pages of a book as empty
when inflate's window was refused, and never read them again):

    contentmem.py [WORK]

A Flate-packed page is read by build/pdftext under no cap, which must give
its text whole, and under memory caps (PDF_MEMCAP, KB) from too little to
enough: each must give the text whole with exit 0, or exit non-zero (3: the
page failed, 1: the document not opened). A cap that gives exit 0 without
the text fails the test, and so does no cap ending in exit 3 (the case then
proves nothing). Then build/pdftext_oom with no malloc over 50,000 bytes
(MALLOC_MAX: a 1 MB ST's heap cut into pieces) must give a page of 110 KB
whole with nothing refused, not decoded whole as a fallback:
inflate's 40 KB ring where its 72 KB piece buffer is refused. Exit 1 on a
failure.
"""
import os
import subprocess
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import filtmem  # noqa: E402


def main(argv):
    work = argv[0] if argv else os.path.join(TOP, "build", "contentmem")
    os.makedirs(work, exist_ok=True)
    tool = os.path.join(TOP, "build", "pdftext")
    pdf = os.path.join(work, "flate.pdf")
    filtmem.make_pdf(pdf, b"FlateDecode", zlib.compress)
    last = "Line %d " % (filtmem.LINES - 1)
    bad, failed, whole = [], 0, 0
    p = subprocess.run([tool, pdf, "1"], capture_output=True, text=True)
    if p.returncode or last not in p.stdout:
        bad.append("no cap: the page's text not whole (exit %d)" % p.returncode)
    for cap in range(8, 300, 2):
        p = subprocess.run([tool, pdf, "1"], env=dict(os.environ, PDF_MEMCAP=str(cap)),
                           capture_output=True, text=True)
        if p.returncode == 3:
            failed += 1
        elif p.returncode == 0:
            if last not in p.stdout:
                bad.append("%d KB: exit 0 with %d bytes of text" % (cap, len(p.stdout)))
            else:
                whole += 1
                if whole >= 5:
                    break
    print("contentmem: %d caps failed the page, %d gave it whole" % (failed, whole))
    # (a page of 110 KB unpacked, so that decoding it whole can't stand in)
    oom = os.path.join(TOP, "build", "pdftext_oom")
    big = os.path.join(work, "big.pdf")
    filtmem.LINES = 2000
    filtmem.make_pdf(big, b"FlateDecode", zlib.compress)
    last = "Line %d " % (filtmem.LINES - 1)
    p = subprocess.run([oom, big, "1"], env=dict(os.environ, MALLOC_MAX="50000", PDFTEXT_OOM="1",
                                                 ASAN_OPTIONS="detect_leaks=0"), capture_output=True, text=True)
    if p.returncode or last not in p.stdout or "oom 0\n" not in p.stderr:
        bad.append("no block over 50,000 bytes: the page's text not whole (exit %d)%s" %
                   (p.returncode, " " + p.stderr.strip().split("\n")[-1][:120] if p.stderr.strip() else ""))
    else:
        print("contentmem: no block over 50,000 bytes, the page whole")
    if not failed:
        bad.append("no cap failed the page: the case proves nothing")
    for b in bad:
        print("FAIL " + b)
    if not bad:
        print("passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
