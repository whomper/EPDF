#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""The original pages kept in a converted copy (decided 29 Nov 2026: "Keep
the original pages", econvert --keep-original, /AERA /Original). Made here
from scratch (tests/pdfedit.py's pages: inherited attributes, two content
streams, a form, a page box in fractions of a point): converted with it,
the copy passes qpdf --check, its catalog's /Prepared has /Original, each
page an /Original form; with the original deleted, each page drawn from
the copy as its original (build/econvert --render PAGE OUT "*COPY", as
render.ovl does) is the original's drawing pixel for pixel; without the
setting the copy has no /Original and is as before, byte for byte. Needs
build/econvert and qpdf (make test)."""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import pdfedit  # noqa: E402

EC = os.path.join(TOP, "build", "econvert")
FONTS = os.path.join(TOP, "third_party", "liberation", "fonts")


def render(pdf, page, out):
    r = subprocess.run([EC, "--fonts", FONTS, "--width", "700", "--render", str(page), out, pdf], capture_output=True)
    return r.returncode == 0 and open(out, "rb").read()


def main():
    if not shutil.which("qpdf"):
        print("keeporig: SKIPPED (no qpdf)")
        return 0
    if not os.path.exists(EC):
        sys.exit("keeporig: build/econvert first")
    bad = []
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "orig.pdf")
        pdfedit.make_a(src, "Kept")
        t = open(src, "rb").read().replace(b"/MediaBox [0 0 400 500]", b"/MediaBox [0 0 400.4 500.75]")
        open(src, "wb").write(t)
        plain, kept = os.path.join(d, "plain.pdf"), os.path.join(d, "kept.pdf")
        for out, extra in ((plain, []), (kept, ["--keep-original"])):
            r = subprocess.run([EC, "--fonts", FONTS, "--pages", "mono"] + extra + [src, out], capture_output=True, text=True)
            if r.returncode:
                bad.append("%s: not converted: %s" % (os.path.basename(out), r.stderr[-200:]))
        if not bad:
            k = open(kept, "rb").read()
            if b"/Original" in open(plain, "rb").read():
                bad.append("without the setting the copy has /Original")
            if not re.search(rb"/Prepared \[[^\]]*/Original", k):
                bad.append("the catalog's /Prepared has no /Original")
            if len(re.findall(rb"/Original \d+ 0 R", k)) != 6:
                bad.append("not every page has its /Original")
            if subprocess.run(["qpdf", "--check", kept], capture_output=True).returncode:
                bad.append("the copy fails qpdf --check")
            want = {p: render(src, p, os.path.join(d, "a%d.ppm" % p)) for p in range(1, 7)}
            os.remove(src)
            for p in range(1, 7):
                got = render("*" + kept, p, os.path.join(d, "b%d.ppm" % p))
                if not want[p] or got != want[p]:
                    bad.append("page %d drawn from the kept original isn't the original's drawing" % p)
    for m in bad:
        print("FAIL  " + m)
    print("keeporig: %s" % ("ok" if not bad else "FAILED (%d)" % len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
