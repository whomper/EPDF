#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""deflate.c's streaming zlib (zs_open/zs_write/zs_close, decided 30 Nov
2026: a 256-colour page compressed a band at a time) against the whole one:
for a white page, noise, a dither's pattern and text on white, in pieces
of random sizes (a few bytes to past the window), each inflated by Python's
zlib to the bytes given, and within a tenth of zdeflate's size. Needs
build/zstream (make test)."""
import os
import subprocess
import sys
import tempfile
import zlib

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    bad = []
    with tempfile.TemporaryDirectory() as d:
        for kind in ("zeros", "random", "dither", "text"):
            for seed in (1, 2, 7, 10):
                r = subprocess.run([os.path.join(TOP, "build", "zstream"), kind, str(seed), d], capture_output=True, text=True)
                if r.returncode:
                    bad.append("%s %d: zstream failed" % (kind, seed))
                    continue
                raw = open(os.path.join(d, "RAW"), "rb").read()
                w = open(os.path.join(d, "WHOLE"), "rb").read()
                p = open(os.path.join(d, "PIECES"), "rb").read()
                if zlib.decompress(w) != raw:
                    bad.append("%s %d: zdeflate's stream doesn't inflate to the bytes" % (kind, seed))
                if zlib.decompress(p) != raw:
                    bad.append("%s %d: the pieces' stream doesn't inflate to the bytes" % (kind, seed))
                if len(p) > len(w) * 1.1 + 64:
                    bad.append("%s %d: pieces %d bytes against whole %d" % (kind, seed, len(p), len(w)))
    for m in bad:
        print("FAIL  " + m)
    print("zstream: %s" % ("ok" if not bad else "FAILED (%d)" % len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
