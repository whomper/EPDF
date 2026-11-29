#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""Pages of PDFs written as one, as EPDF's Save does (decided 29 Nov 2026:
page editing; src/pdfsave.c through build/pdfedit). The PDFs are made here
from scratch: pages whose MediaBox, Rotate and Resources come from the page
tree, a page drawn by two content streams, a form XObject, links between
pages, a stream whose /Length is wrong, and the same file again with object
streams and a cross-reference stream (qpdf). Each is copied whole, merged
with another, and has pages deleted; every result passes qpdf --check and
each of its pages has the text and the pixels (pdftotext, pdftoppm) of the
page it came from. A link to a page left out goes nowhere; one to a page
kept still reaches it. A converted pair (build/econvert) merged keeps each
page's prepared parts byte for byte and gives each its own /Source; mixed
with a plain PDF, the catalog has no /AERA. An encrypted PDF is refused.
Needs build/pdfedit, build/econvert, qpdf and poppler-utils (make test)."""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zlib

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDIT = os.path.join(TOP, "build", "pdfedit")
EC = os.path.join(TOP, "build", "econvert")
FONTS = os.path.join(TOP, "third_party", "liberation", "fonts")


def write_pdf(path, objs, root=1, info=None):
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offs = []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    x = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for o in offs:
        out += b"%010d 00000 n \n" % o
    out += b"trailer\n<< /Size %d /Root %d 0 R%s >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objs) + 1, root, b" /Info %d 0 R" % info if info else b"", x)
    open(path, "wb").write(out)


def stream(dict_, data, wrong_len=False):
    n = len(data) + (7 if wrong_len else 0)
    return b"<< " + dict_ + b" /Length %d >>\nstream\n" % n + data + b"\nendstream"


def make_a(path, name):
    """6 pages: 1-2 under a Pages node that gives MediaBox, Rotate 90 and
    Resources; 3 with two content streams; 4 drawing a form; 5 with a
    wrong /Length; each linking to the next and to page 1"""
    objs = {}
    font = 3
    objs[font] = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"
    objs[4] = b"<< /Font << /F1 3 0 R >> /XObject << /Fm 5 0 R >> >>"
    objs[5] = stream(b"/Type /XObject /Subtype /Form /BBox [0 0 300 100] /Resources << /Font << /F1 3 0 R >> >>",
                     b"BT /F1 18 Tf 10 40 Td (In a form, %s) Tj ET 0 0 1 rg 5 5 50 20 re f" % name.encode())
    pages = [20, 21, 22, 23, 24, 25]
    nodes = {10: b"<< /Type /Pages /Kids [11 0 R 22 0 R 23 0 R 24 0 R 25 0 R] /Count 6 /MediaBox [0 0 400 500] >>",
             11: b"<< /Type /Pages /Parent 10 0 R /Kids [20 0 R 21 0 R] /Count 2 /Rotate 90 /Resources 4 0 R "
                 b"/MediaBox [0 0 300.5 420.25] >>"}
    objs.update(nodes)
    objs[1] = b"<< /Type /Catalog /Pages 10 0 R >>"
    objs[2] = b"<< /Title (Made from scratch) /Producer (pdfedit.py) >>"
    cnum = 30
    for i, p in enumerate(pages):
        parent = 11 if i < 2 else 10
        text = b"BT /F1 24 Tf 30 300 Td (%s page %d) Tj ET 1 0 0 rg 30 30 80 40 re f" % (name.encode(), i + 1)
        annots = b"/Annots [<< /Type /Annot /Subtype /Link /Rect [0 0 50 50] /Dest [%d 0 R /Fit] >> " \
                 b"<< /Type /Annot /Subtype /Link /Rect [60 0 110 50] /Dest [20 0 R /Fit] >>]" % \
                 pages[(i + 1) % len(pages)]
        res = b"" if parent == 11 else b"/Resources 4 0 R"
        if i == 2:
            objs[cnum] = stream(b"/Filter /FlateDecode", zlib.compress(text[:len(text) // 2]))
            objs[cnum + 1] = stream(b"", text[len(text) // 2:])
            cont = b"[%d 0 R %d 0 R]" % (cnum, cnum + 1)
            cnum += 2
        elif i == 3:
            objs[cnum] = stream(b"", text + b" q 1 0 0 1 40 120 cm /Fm Do Q")
            cont = b"%d 0 R" % cnum
            cnum += 1
        else:
            objs[cnum] = stream(b"", text, wrong_len=(i == 4))
            cont = b"%d 0 R" % cnum
            cnum += 1
        objs[p] = b"<< /Type /Page /Parent %d 0 R /Contents %s %s %s >>" % (parent, cont, res, annots)
    top = max(objs)
    write_pdf(path, [objs.get(k, b"null") for k in range(1, top + 1)], root=1, info=2)


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, **kw)


def page_text(f, p):
    return run(["pdftotext", "-q", "-f", str(p), "-l", str(p), f, "-"]).stdout


def page_px(f, p):
    return hashlib.md5(run(["pdftoppm", "-q", "-r", "36", "-f", str(p), "-l", str(p), f]).stdout).hexdigest()


def npages(f):
    m = re.search(rb"Pages:\s+(\d+)", run(["pdfinfo", f]).stdout)
    return int(m.group(1)) if m else -1


def qcheck(f):
    r = run(["qpdf", "--check", f])
    return r.returncode == 0 and b"No syntax or stream encoding errors" in r.stdout


def qjson(f):
    import json
    r = run(["qpdf", "--json=2", "--json-key=qpdf", f], text=True)
    if r.returncode not in (0, 3):
        return {}
    return {k[4:]: v.get("value") for k, v in json.loads(r.stdout)["qpdf"][1].items()
            if k.startswith("obj:") and isinstance(v, dict)}


def main():
    for tool in ("qpdf", "pdftotext", "pdftoppm"):
        if not shutil.which(tool):
            print("pdfedit: SKIPPED (no %s)" % tool)
            return 0
    if not os.path.exists(EDIT):
        sys.exit("pdfedit: build/pdfedit first")
    bad = []
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, "a.pdf"), os.path.join(d, "b.pdf")
        make_a(a, "Alpha")
        make_a(b, "Bravo")
        ao = os.path.join(d, "a-os.pdf")
        run(["qpdf", "--object-streams=generate", a, ao])
        # the reader finds an object stream's objects (29 Nov 2026: none was
        # found, a file with them didn't open: "damaged: no page tree")
        pt = os.path.join(TOP, "build", "pdftext")
        ta, tb = run([pt, a, "3"]).stdout, run([pt, ao, "3"]).stdout
        if not ta or ta != tb:
            bad.append("object streams: page 3's text %r against %r" % (tb[:60], ta[:60]))

        def edit(out, *args):
            r = run([EDIT, out] + list(args))
            if r.returncode:
                bad.append("pdfedit %s: %s" % (" ".join(os.path.basename(x) for x in args), r.stderr.decode()[-200:]))
                return False
            if not qcheck(out):
                bad.append("%s: qpdf --check fails" % os.path.basename(out))
            return True

        def same(out, k, src, p):
            if page_text(out, k) != page_text(src, p):
                bad.append("%s page %d: text not %s's page %d" % (os.path.basename(out), k, os.path.basename(src), p))
            if page_px(out, k) != page_px(src, p):
                bad.append("%s page %d: pixels not %s's page %d" % (os.path.basename(out), k, os.path.basename(src), p))

        # whole copies, plain and with object streams
        for src in (a, ao):
            o = os.path.join(d, "whole-" + os.path.basename(src))
            if edit(o, src):
                if npages(o) != 6:
                    bad.append("%s: %d pages, not 6" % (os.path.basename(o), npages(o)))
                for p in range(1, 7):
                    same(o, p, src, p)
        # merged: a's 1-3, all of b, a's 6
        m = os.path.join(d, "merged.pdf")
        if edit(m, a, "1-3", b, ao, "6"):
            want = [(a, 1), (a, 2), (a, 3)] + [(b, p) for p in range(1, 7)] + [(ao, 6)]
            if npages(m) != len(want):
                bad.append("merged: %d pages, not %d" % (npages(m), len(want)))
            for k, (src, p) in enumerate(want, 1):
                same(m, k, src, p)
        # deleted: a without 2 and 5; page 1's link to page 2 goes nowhere,
        # page 4's to page 5 too, page 3's to page 4 reaches it, every page's to 1 too
        x = os.path.join(d, "deleted.pdf")
        if edit(x, a, "x2,5"):
            for k, p in enumerate([1, 3, 4, 6], 1):
                same(x, k, a, p)
            objs = qjson(x)
            kids = []
            links = []
            for key, vv in objs.items():
                if isinstance(vv, dict) and vv.get("/Type") == "/Pages":
                    kids = vv.get("/Kids", [])
            for k in kids:
                for an in (objs.get(k) or {}).get("/Annots", []):
                    an = objs.get(an, an) if isinstance(an, str) else an
                    dd = an.get("/Dest") if isinstance(an, dict) else None
                    links.append(dd[0] if isinstance(dd, list) and dd else None)
            if not kids or len(kids) != 4:
                bad.append("deleted: its /Kids %r" % kids)
            elif not any(l == kids[0] for l in links):
                bad.append("deleted: no link reaches page 1")
            if any(l not in kids and l is not None for l in links):
                bad.append("deleted: a link reaches no page of the file: %r" % links)
            if sum(1 for l in links if l is None) < 2:
                bad.append("deleted: the links to pages 2 and 5 aren't null: %r" % links)
        # an encrypted PDF refused
        e = os.path.join(d, "enc.pdf")
        run(["qpdf", "--encrypt", "u", "o", "256", "--", a, e])
        r = run([EDIT, os.path.join(d, "e-out.pdf"), e])
        if r.returncode == 0 or os.path.exists(os.path.join(d, "e-out.pdf")):
            bad.append("an encrypted PDF was saved")
        # converted: each page's prepared parts as they were, each its own /Source
        if os.path.exists(EC):
            ca, cb = os.path.join(d, "ca.pdf"), os.path.join(d, "cb.pdf")
            ok = True
            for src, out in ((a, ca), (b, cb)):
                r = run([EC, "--fonts", FONTS, "--pages", "mono", src, out])
                ok = ok and r.returncode == 0
            if not ok:
                bad.append("econvert failed")
            else:
                cm = os.path.join(d, "cmerged.pdf")
                if edit(cm, ca, "2-3", cb, "1"):
                    t = open(cm, "rb").read()
                    srcs = re.findall(rb"/Source << /Name <([0-9A-F]+)> /Bytes (\d+) /Pages (\d+) /Page (\d+) >>", t)
                    names = [(bytes.fromhex(n.decode()).decode(), int(pg)) for n, _b, _n, pg in srcs]
                    if sorted(names) != sorted([("a.pdf", 2), ("a.pdf", 3), ("b.pdf", 1)]):
                        bad.append("converted merge: the pages' /Source %r" % names)
                    if not re.search(rb"/Catalog[^>]*/AERA << /Type /AERAPrepared /Version 1", t):
                        bad.append("converted merge: no catalog /AERA")
                    for k, (src, p) in enumerate([(ca, 2), (ca, 3), (cb, 1)], 1):
                        st = run([EC, "--store", src, str(p)]).stdout
                        so = run([EC, "--store", cm, str(k)]).stdout
                        if st != so or not st:
                            bad.append("converted merge page %d: its /Text not %s's page %d" % (k, os.path.basename(src), p))
                mixed = os.path.join(d, "mixed.pdf")
                if edit(mixed, ca, "1", a, "2"):
                    if re.search(rb"/Catalog[^>]*/AERA", open(mixed, "rb").read()):
                        bad.append("mixed: the catalog has /AERA")
    for m in bad:
        print("FAIL  " + m)
    print("pdfedit: %s" % ("ok" if not bad else "FAILED (%d)" % len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
