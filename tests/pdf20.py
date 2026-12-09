#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""A PDF 2.0 file (ISO 32000-2, its header "%PDF-2.0") is read (3 Dec 2026:
the reader took only "%PDF-1.", so such a file was "not a PDF file", here
and on the Gateway, where the Library's aerapdf refused to make its copy). The
page is made here from scratch, with the same page under "%PDF-1.7" beside
it: both must give the same text, and a file with no header at all must
still be refused. Needs build/pdftext (make test)."""
import os
import subprocess
import sys
import tempfile

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXT = "A page from a PDF 2.0 file."


def make(path, header):
    content = b"BT /F1 12 Tf 72 720 Td (" + TEXT.encode() + b") Tj ET"
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >>"
            b" /Contents 5 0 R >>",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
            b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream"]
    out = header + b"\n%\xe2\xe3\xcf\xd3\n"
    offs = []
    for i, o in enumerate(objs):
        offs.append(len(out))
        out += b"%d 0 obj\n" % (i + 1) + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offs)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    with open(path, "wb") as f:
        f.write(out)


def text(path):
    p = subprocess.run([os.path.join(TOP, "build", "pdftext"), path, "1"], capture_output=True, text=True)
    return p.returncode, p.stdout.strip(), p.stderr.strip()


def main():
    fails = []
    with tempfile.TemporaryDirectory() as d:
        got = {}
        for name, header in (("17", b"%PDF-1.7"), ("20", b"%PDF-2.0"), ("none", b"%XYZ-2.0")):
            path = os.path.join(d, name + ".pdf")
            make(path, header)
            got[name] = text(path)
        if TEXT not in got["17"][1]:
            fails.append("the 1.7 page: %r" % (got["17"],))
        if got["20"][1] != got["17"][1]:
            fails.append("the 2.0 page: %r, not %r" % (got["20"], got["17"][1]))
        if "not a PDF file" not in got["none"][2]:
            fails.append("no header: %r, not refused" % (got["none"],))
    for f in fails:
        print("FAIL  " + f)
    print("pdf20: " + ("all passed" if not fails else "%d failed" % len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
