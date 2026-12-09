#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""Password-protected PDFs (decided 1 Dec 2026; src/pdfcrypt.c), on the
host: a book made here, protected by qpdf in every kind EPDF reads (RC4 40
and 128 bit, AES-128, AES-256 revisions 5 and 6), each with a user and an
owner password:

  - no password, or a wrong one: "needs a password" (refused, not damaged);
  - the user's: opened, its text the book's own, the author's restrictions
    kept (no printing, no copying: pdf_may_print, pdf_may_copy);
  - the owner's: opened, the restrictions lifted;
  - an empty user password with restrictions: opened with none asked, the
    restrictions kept; with them allowed, print and copy;
  - a password with letters past ASCII (UTF-8, AES-256);
  - an unknown security handler: "can't read", not "needs a password".

Needs build/pdftext and qpdf (make test)."""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "hatari"))
from pdfgen import make_pdf, book  # noqa: E402

PT = os.path.join(TOP, "build", "pdftext")
fails = 0
KINDS = (("RC4 40", ["--bits=40", "--print=n", "--extract=n"], True),
         ("RC4 128", ["--bits=128", "--print=none", "--extract=n", "--use-aes=n"], True),
         ("AES-128", ["--bits=128", "--print=none", "--extract=n", "--use-aes=y"], False),
         ("AES-256 r5", ["--bits=256", "--print=none", "--extract=n", "--force-R5"], False),
         ("AES-256 r6", ["--bits=256", "--print=none", "--extract=n"], False))


def check(ok, what):
    global fails
    print("%s  %s" % ("ok  " if ok else "FAIL", what))
    if not ok:
        fails += 1


def protect(src, out, user, owner, opts, weak):
    cmd = ["qpdf"] + (["--allow-weak-crypto"] if weak else []) + \
          ["--encrypt", "--user-password=" + user, "--owner-password=" + owner] + opts + ["--", src, out]
    subprocess.run(cmd, check=True, capture_output=True)


def read(pdf, pw, page=1):
    env = dict(os.environ, PDF_PASSWORD=pw)
    r = subprocess.run([PT, pdf, str(page)], capture_output=True, env=env)
    return r.returncode, r.stdout, r.stderr.decode("latin-1")


def main():
    if not shutil.which("qpdf"):
        print("password: SKIPPED (no qpdf)")
        return 0
    if not os.path.exists(PT):
        sys.exit("password: build/pdftext first")
    with tempfile.TemporaryDirectory() as w:
        src = os.path.join(w, "book.pdf")
        make_pdf(src, book(3))
        plain = read(src, "", 2)[1]
        for name, opts, weak in KINDS:
            pdf = os.path.join(w, "e.pdf")
            protect(src, pdf, "userpw", "ownerpw", opts, weak)
            for pw in ("", "wrong"):
                rc, out, err = read(pdf, pw)
                check(rc == 1 and "needs a password" in err, "%s, password %r: needs a password" % (name, pw))
            rc, out, err = read(pdf, "userpw", 2)
            check(rc == 0 and out == plain, "%s, the user's: opened, the book's text" % name)
            check("owner 0 print 0 copy 0" in err, "%s, the user's: no printing, no copying (%s)" % (name, err.strip()))
            rc, out, err = read(pdf, "ownerpw", 2)
            check(rc == 0 and out == plain and "owner 1 print 1 copy 1" in err,
                  "%s, the owner's: opened, the restrictions lifted" % name)
        # /P written unsigned (pypdf's 4294967292 for -4, nothing restricted):
        # its 32 bits go into revisions 2-4's key; 2.52's lexer saturated
        # 429496729x to 0xFFFFFFFF and no password opened it
        if shutil.which("fix-qdf"):
            for name, opts in (("RC4 40", ["--bits=40"]), ("RC4 128", ["--bits=128", "--use-aes=n"]),
                               ("AES-128", ["--bits=128", "--use-aes=y"])):
                q = os.path.join(w, "q.pdf")
                subprocess.run(["qpdf", "--allow-weak-crypto", "--qdf", "--encrypt", "--user-password=userpw",
                                "--owner-password=ownerpw"] + opts + ["--", src, q], check=True, capture_output=True)
                data = open(q, "rb").read()
                check(b"/P -4 " in data, "%s, nothing restricted: qpdf's /P -4" % name)
                q2 = os.path.join(w, "q2.pdf")
                with open(q2, "wb") as f:
                    f.write(subprocess.run(["fix-qdf"], input=data.replace(b"/P -4 ", b"/P 4294967292 "),
                                           capture_output=True, check=True).stdout)
                for pw in ("userpw", "ownerpw"):
                    rc, out, err = read(q2, pw, 2)
                    check(rc == 0 and out == plain and "print 1 copy 1" in err,
                          "%s, /P 4294967292, the %s: opened" % (name, pw[:-2]))
        else:
            print("password: /P unsigned SKIPPED (no fix-qdf)")
        # an empty user password: nothing asked, the restrictions as set
        pdf = os.path.join(w, "e.pdf")
        protect(src, pdf, "", "ownerpw", ["--bits=256", "--print=none", "--extract=n"], False)
        rc, out, err = read(pdf, "x")
        check(rc == 0 and "owner 0 print 0 copy 0" in err, "an empty user password, restricted: opened, kept")
        protect(src, pdf, "", "ownerpw", ["--bits=256"], False)
        rc, out, err = read(pdf, "x")
        check(rc == 0 and "print 1 copy 1" in err, "an empty user password, nothing restricted: print and copy")
        # a password past ASCII (UTF-8: revisions 5 and 6)
        protect(src, pdf, "סוד café", "o", ["--bits=256"], False)
        rc, out, err = read(pdf, "סוד café", 2)
        check(rc == 0 and out == plain, "a UTF-8 password (Hebrew and an accent)")
        # an accented password on revisions 2-4 (Latin-1 bytes), the user's and
        # the owner's: UTF-8 given, Latin-1 tried
        weak = os.path.join(w, "weak.pdf")
        for name, opts in (("RC4 40", ["--bits=40"]), ("RC4 128", ["--bits=128", "--use-aes=n"]),
                           ("AES-128", ["--bits=128", "--use-aes=y"])):
            subprocess.run(["qpdf", "--allow-weak-crypto", "--password-mode=bytes", "--encrypt",
                            b"--user-password=caf\xe9", b"--owner-password=\xe9t\xe9"] + opts + ["--",
                            src, weak], check=True, capture_output=True)
            for pw, who in (("caf\u00e9", "user's"), ("\u00e9t\u00e9", "owner's")):
                rc, out, err = read(weak, pw, 2)
                check(rc == 0 and out == plain, "an accented password on %s, the %s: UTF-8 given, Latin-1 tried"
                      % (name, who))
        # pdftext --index (the Library's index on the Gateway): exit 5 for a PDF
        # that needs a password, so it is marked AERA.locked=1
        pdf = os.path.join(w, "e.pdf")
        protect(src, pdf, "userpw", "ownerpw", ["--bits=256"], False)
        r = subprocess.run([PT, "--index", pdf], capture_output=True, env=dict(os.environ, PDF_PASSWORD=""))
        check(r.returncode == 5 and not r.stdout, "pdftext --index, a protected PDF: exit 5, nothing indexed")
        r = subprocess.run([PT, "--index", src], capture_output=True)
        check(r.returncode == 0 and r.stdout.startswith(b"pages "), "pdftext --index, the book: indexed")
        # econvert (aerapdf on the Gateway) with --password-fd: no password or a
        # wrong one exit 5 (pdfgate's 401), the right one converts, the copy
        # with no /Encrypt and the book's text (docs/GATEWAY.md)
        ec = os.path.join(TOP, "build", "econvert")
        if os.path.exists(ec):
            prot = os.path.join(w, "prot.pdf")
            protect(src, prot, "userpw", "ownerpw", ["--bits=256"], False)
            base = [ec, "--fonts", os.path.join(TOP, "third_party", "liberation", "fonts"), "--pages", "mono",
                    "--pictures", "screen", "--page-width", "640", "--picture-width", "640"]

            def conv(pw, out):
                if pw is None:
                    return subprocess.run(base + [prot, out], capture_output=True).returncode
                rfd, wfd = os.pipe()
                os.write(wfd, pw.encode())
                os.close(wfd)
                r = subprocess.run(base + ["--password-fd", str(rfd), prot, out], capture_output=True,
                                   pass_fds=(rfd,)).returncode
                os.close(rfd)
                return r
            check(conv(None, os.path.join(w, "c0.pdf")) == 5, "econvert, no password: exit 5")
            check(conv("wrong", os.path.join(w, "c1.pdf")) == 5, "econvert, a wrong one: exit 5")
            out = os.path.join(w, "c2.pdf")
            ok = conv("userpw", out) == 0 and os.path.exists(out)
            check(ok and b"/Encrypt" not in open(out, "rb").read(), "econvert, the user's: converted, no /Encrypt")
            plainc = os.path.join(w, "c3.pdf")
            subprocess.run(base + [src, plainc], capture_output=True)
            st = lambda f: subprocess.run([ec, "--store", f, "2"], capture_output=True).stdout
            check(ok and st(out) == st(plainc), "... its text the unprotected book's")
        # another security handler: can't be read, no password would help
        b = open(src, "rb").read()
        at = b.rindex(b"trailer")
        bad = os.path.join(w, "bad.pdf")
        open(bad, "wb").write(b[:at] + b"5000 0 obj\n<< /Filter /Other /V 2 /R 3 /O (x) /U (y) /P -4 >>\nendobj\n" +
                              b[at:].replace(b"<<", b"<< /Encrypt 5000 0 R", 1))
        rc, out, err = read(bad, "")
        check(rc == 1 and "needs a password" not in err, "another handler: not taken for a password (%s)" % err.strip())
    print("password: %s" % ("FAILED" if fails else "all passed"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
