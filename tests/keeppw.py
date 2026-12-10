#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""The Library's protected copy (decided 3 Dec 2026; docs/LIBRARY.md, "The
protected copy"): econvert --keep-password writes the optimised copy of a
protected PDF encrypted, revision 6, AES-256, under the password it was
opened with (aerapdf's side, for the AERA Gateway):

  - the copy needs the password: EPDF's reader, qpdf and poppler refuse it
    without and open it with it (a password with letters past ASCII);
  - EPDF reads its prepared text with it, the same as the unprotected
    copy's; poppler draws its pages without a stream error;
  - its strings (the /Info, /Producer, the palettes) are sealed: the
    /Producer isn't in the file as it is;
  - two copies of the same PDF differ (a key and IVs of their own);
  - without --keep-password the copy is written as before (no /Encrypt);
    --keep-password without --password-fd is refused.

Needs build/econvert, build/pdftext, qpdf and poppler-utils (make test)."""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "hatari"))
from pdfgen import make_pdf, book  # noqa: E402

EC = os.path.join(TOP, "build", "econvert")
PT = os.path.join(TOP, "build", "pdftext")
FONTS = os.path.join(TOP, "third_party", "liberation", "fonts")
PW = "sésame ouvre-toi"
fails = 0


def check(ok, what):
    global fails
    print("%s  %s" % ("ok  " if ok else "FAIL", what))
    fails += not ok


def convert(src, dst, keep, pw=PW, extra=()):
    r, w = os.pipe()
    os.write(w, pw.encode("utf-8"))
    os.close(w)
    args = [EC] + (["--keep-password"] if keep else []) + ["--password-fd", str(r), "--fonts", FONTS] + \
        list(extra) + [src, dst]
    p = subprocess.run(args, pass_fds=(r,), capture_output=True, text=True)
    os.close(r)
    return p.returncode, p.stderr


def store(path, pw=None):
    """the copy's prepared text, as EPDF reads it (econvert --store)"""
    env = dict(os.environ)
    env.pop("PDF_PASSWORD", None)
    if pw is not None:
        env["PDF_PASSWORD"] = pw
    p = subprocess.run([PT, path, "1"], capture_output=True, env=env)
    return p.returncode, p.stdout + (b"NEEDS" if b"needs a password" in p.stderr else b"")


def main():
    with tempfile.TemporaryDirectory() as t:
        plain = os.path.join(t, "plain.pdf")
        make_pdf(plain, book(3))
        src = os.path.join(t, "locked.pdf")
        subprocess.run(["qpdf", "--encrypt", PW, "owner-pw", "256", "--", plain, src], check=True)
        out = os.path.join(t, "out.pdf")
        out2 = os.path.join(t, "out2.pdf")
        free = os.path.join(t, "free.pdf")
        rc, err = convert(src, out, True)
        check(rc == 0, "the protected copy made (%s)" % err.strip()[-80:])
        convert(src, out2, True)
        rc, _ = convert(src, free, False)
        data = open(out, "rb").read()
        check(b"/Encrypt" in data and b"/R 6" in data and b"/AESV3" in data, "/Encrypt: revision 6, AESV3")
        check(b"/Encrypt" not in open(free, "rb").read(), "without --keep-password: no /Encrypt, as before")
        check(b"prepared for the Atari" in open(free, "rb").read() and b"prepared for the Atari" not in data,
              "its strings sealed: the /Producer isn't in the file as it is")
        check(open(out2, "rb").read() != data, "another copy: a key and IVs of its own")

        # EPDF's reader
        rc0, t0 = store(out)
        rcw, tw = store(out, "wrong")
        rc1, text = store(out, PW)
        _, ftext = store(free)
        check(rc0 and rcw and t0.endswith(b"NEEDS") and tw.endswith(b"NEEDS"),
              "EPDF's reader: no password or a wrong one, \"needs a password\"")
        check(rc1 == 0 and text and text == ftext, "with the password: the same text as the unprotected copy's")

        # qpdf and poppler
        q0 = subprocess.run(["qpdf", "--check", out], capture_output=True)
        q1 = subprocess.run(["qpdf", "--password=" + PW, "--check", out], capture_output=True, text=True)
        check(q0.returncode != 0 and q1.returncode == 0, "qpdf: refused without, checked with (%s)" % q1.stdout.strip()[-60:])
        i = subprocess.run(["pdfinfo", "-upw", PW, out], capture_output=True, text=True)
        check("EConvert 1.1 (AERA): prepared for the Atari" in i.stdout, "poppler: the /Producer read back")
        d = subprocess.run(["pdftoppm", "-upw", PW, "-r", "20", "-png", out, os.path.join(t, "pg")],
                           capture_output=True, text=True)
        check(d.returncode == 0 and not d.stderr.strip(), "poppler draws its pages, no stream error (%s)" % d.stderr.strip()[:80])
        n = subprocess.run(["pdfinfo", out], capture_output=True, text=True)
        check(n.returncode != 0, "poppler: refused without the password")

        # restrictions: carried from a copy opened by the user's password, none for the owner's
        lim = os.path.join(t, "lim.pdf")
        subprocess.run(["qpdf", "--encrypt", PW, "owner-pw", "256", "--print=none", "--extract=n", "--",
                        plain, lim], check=True)
        for pw, want in ((PW, "restricted"), ("owner-pw", "free")):
            o3 = os.path.join(t, "lim-%s.pdf" % want)
            rc, err = convert(lim, o3, True, pw)
            sh = subprocess.run(["qpdf", "--password=" + pw, "--show-encryption", o3],
                                capture_output=True, text=True).stdout
            got = "restricted" if "print high resolution: not allowed" in sh and "extract for any purpose: not allowed" in sh \
                else "free" if "print high resolution: allowed" in sh and "extract for any purpose: allowed" in sh else "?"
            check(rc == 0 and got == want, "opened by %s's password: the copy %s (%s)" %
                  ("the user" if pw == PW else "the owner", got, want))

        p = subprocess.run([EC, "--keep-password", "--fonts", FONTS, plain, os.path.join(t, "x.pdf")],
                           capture_output=True, text=True)
        check(p.returncode == 2 and "password-fd" in p.stderr, "--keep-password without --password-fd: refused")
    print("keeppw: %s" % ("FAILED" if fails else "all passed"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
