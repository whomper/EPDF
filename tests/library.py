#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""The Library end to end on the build machine: common's client (src/repo.c,
through its tests/repo/repotest) against eftpgate's --library itself, from
gateway/ (AERA-Gateway's), making its variants with EPDF's own tools as the Gateway
does (build/econvert as aerapdf, build/pdftext, build/pdfedit). Books made
here (tests/hatari/pdfgen.py), one of them protected (qpdf).

  - the top folder and a folder below, by name and by date: the Library's
    facts (id, version, pages, AERA.locked);
  - a search for a word on one book's page: that book, its page;
  - a book made in a variant (mono pages at 640) and fetched: a converted
    PDF (EPDF reads it as prepared), its pages counted as it is made;
    fetched again: from the cache;
  - the protected book: refused with no password, made with it, never kept;
  - a new book stored, then stored again on an old version (REPO_CHANGED)
    and under a taken name (REPO_THERE);
  - an edit: a page deleted and a local PDF's pages inserted; the master
    the Gateway builds has the pages in that order;
  - the password and its Base64 nowhere in the connection log;
  - a Greek book made in the variant with translate=he (decided 7 Dec 2026:
    the Library translates as Open on the Gateway does): each page's
    /Translation, through translateclient and translategate's stand-in
    engine; the plain variant of the same book has none;
  - a PDF dropped into the Library's folder by other means (the Samba
    share): listed with its id within a minute, and renamed there, its id
    kept.

    tests/library.py [REPOTEST]     (make library-test)

REPOTEST: common/tests/repo/build/repotest by default (built here)."""
import base64
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "hatari"))
from pdfgen import make_pdf, book  # noqa: E402

B = os.path.join(TOP, "build")
PASSWORD = "sésame"
GREEK = "Καλημέρα σε όλους τους φίλους"
fails = []


def check(ok, what):
    print("%s  %s" % ("ok  " if ok else "FAIL", what))
    if not ok:
        fails.append(what)


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def pdftext(pdf, page, env=None):
    r = subprocess.run([os.path.join(B, "pdftext"), pdf, str(page)], capture_output=True,
                       env=dict(os.environ, **(env or {})))
    return r.stdout.decode("utf-8", "replace")


def pages_of(pdf):
    r = subprocess.run([os.path.join(B, "pdftext"), "--index", pdf], capture_output=True)
    first = r.stdout.split(b"\n", 1)[0].decode()
    return int(first.split()[1]) if first.startswith("pages ") else -1


def main():
    repotest = sys.argv[1] if len(sys.argv) > 1 else os.path.join(TOP, "common", "tests", "repo", "build", "repotest")
    if not os.path.exists(repotest):
        subprocess.run(["make", "-s", "-C", os.path.join(TOP, "common", "tests", "repo"), "build/repotest"], check=True)
    for t in ("econvert", "pdftext", "pdfedit"):
        if not os.path.exists(os.path.join(B, t)):
            sys.exit("library: build/%s first (make)" % t)
    have_qpdf = shutil.which("qpdf") is not None
    w = tempfile.mkdtemp(prefix="library.")
    root = os.path.join(w, "root")
    cache = os.path.join(w, "cache")
    os.makedirs(os.path.join(root, "Manuals"))
    os.makedirs(cache)
    os.makedirs(os.path.join(w, "state"))
    make_pdf(os.path.join(root, "Welcome.pdf"), book(2))
    make_pdf(os.path.join(root, "Manuals", "Atari ST Internals.pdf"), book(6))
    if have_qpdf:
        make_pdf(os.path.join(w, "plain.pdf"), book(3))
        subprocess.run(["qpdf", "--encrypt", "--user-password=" + PASSWORD, "--owner-password=o", "--bits=256", "--",
                        os.path.join(w, "plain.pdf"), os.path.join(root, "Manuals", "Secret.pdf")], check=True)
    # a photo (decided 3 Dec 2026: a JPEG opens from the Library; AERA-Gateway 1.71's AERA.kind=picture),
    # stored on its side with EXIF orientation 6: the Gateway's one-page PDF shows it upright
    sys.path.insert(0, HERE)
    import jpg2pdf
    im = jpg2pdf.upright(240, 160)
    im.transpose(jpg2pdf.STORE[6]).save(os.path.join(root, "Manuals", "Photo.jpg"), quality=90,
                                        exif=jpg2pdf.exif_with(6))
    import rtlorder
    rtlorder.make(os.path.join(root, "Greek.pdf"), [(GREEK, [(GREEK, 72)])])
    # (the Gateway takes a file once it has held still 5 s: these were made long ago)
    for d, _, fs in os.walk(root):
        for n in fs:
            os.utime(os.path.join(d, n), (time.time() - 600, time.time() - 600))
    port = free_port()
    # translategate's stand-in engine on a local socket, for translateclient (aerapdf's translator)
    sock = os.path.join(w, "local.sock")
    os.makedirs(os.path.join(w, "tgstate"))
    tg = subprocess.Popen([sys.executable, os.path.join(TOP, "gateway", "translategate.py"), "--bind", "127.0.0.1",
                           "--port", str(free_port()), "--engine", "stand-in", "--state", os.path.join(w, "tgstate"),
                           "--models", w, "--local", sock], stdout=open(os.path.join(w, "translategate.log"), "w"),
                          stderr=subprocess.STDOUT)
    log = open(os.path.join(w, "eftpgate.log"), "w")
    gate = subprocess.Popen([sys.executable, os.path.join(TOP, "gateway", "eftpgate.py"), "--port", str(port),
                             "--bind", "127.0.0.1", "--allow", "127.0.0.1", "--state", os.path.join(w, "state"),
                             "--library", root, "--aerapdf", os.path.join(B, "econvert"),
                             "--pdftext", os.path.join(B, "pdftext"), "--pdfedit", os.path.join(B, "pdfedit"),
                             "--pdf-fonts", os.path.join(TOP, "third_party", "liberation", "fonts")],
                            stdout=log, stderr=subprocess.STDOUT, env=dict(os.environ, TRANSLATECLIENT_SOCKET=sock))
    try:
        for _ in range(100):
            try:
                socket.create_connection(("127.0.0.1", port), 0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        time.sleep(2)           # (the index's first scan)

        def run(script, env=None):
            e = dict(os.environ, REPO_LOG=os.path.join(w, "conn.log"), **(env or {}))
            r = subprocess.run([repotest, "127.0.0.1", str(port), cache], input=script.encode(), capture_output=True,
                               env=e, timeout=600)
            out = r.stdout.decode("utf-8", "replace").splitlines()
            if r.stderr.strip():
                print(r.stderr.decode("utf-8", "replace")[-3000:])
            return out

        word = pdftext(os.path.join(root, "Manuals", "Atari ST Internals.pdf"), 4).split()
        word = max((x for x in word if x.isalpha()), key=len, default="page")
        new = os.path.join(w, "new.pdf")
        make_pdf(new, book(3))
        ins = os.path.join(w, "ins.pdf")
        make_pdf(ins, book(2))
        lst = os.path.join(w, "list.txt")
        open(lst, "w").write("M 1-2\nA1 1-2\nM 4-6\n")
        out = run("\n".join([
            "list / 0 0", "list /Manuals 1 1", "search / 0 50 %s" % word,
            "variant pages=mono&pictures=screen&page_width=640&picture_width=640",
            "fetch\t/Manuals/Atari ST Internals.pdf\t0", "copy %s" % os.path.join(w, "made.pdf"),
            "fetch\t/Manuals/Atari ST Internals.pdf\t0",
            "fetch\t/Manuals/Secret.pdf\t1",
            "store\t%s\t/Manuals/New book.pdf\t0" % new,
            "store\t%s\t/Manuals/New book.pdf\t0" % new,
            "list /Manuals 0 0",
        ]) + "\n")
        o = "\n".join(out)
        print(o)
        check("open 1" in out, "logged in to eftpgate's Library")
        check(any(l.startswith("E Manuals|1|") for l in out), "the top folder: Manuals a folder")
        check(any(l.startswith("E Welcome.pdf|0|") and "|2|0|" in l for l in out), "Welcome.pdf: its facts, 2 pages")
        ast = [l for l in out if l.startswith("E Atari ST Internals.pdf|0|")]
        check(ast and ast[0].split("|")[4] == "6", "Atari ST Internals: 6 pages")
        if have_qpdf:
            sec = [l for l in out if l.startswith("E Secret.pdf|")]
            check(sec and sec[0].split("|")[5] == "1", "Secret.pdf: AERA.locked")
        hits = [l for l in out if l.startswith("H ")]
        check(hits and hits[0].endswith("/Manuals/Atari ST Internals.pdf") and hits[0].split()[4] == "4",
              "a search for %r: the book, page 4 (%s)" % (word, hits[:1]))
        f = [l for l in out if l.startswith("fetch ")]
        check(f[0].startswith("fetch 1 "), "made in the variant and fetched (%s)" % f[0])
        local = f[0].split()[2] if f[0].startswith("fetch 1 ") else ""
        if local:
            env = dict(os.environ, PDFTEXT_SOURCE="1")
            r = subprocess.run([os.path.join(B, "pdftext"), os.path.join(w, "made.pdf"), "1"], capture_output=True,
                               env=env)
            check(b"prepared 1" in r.stderr, "the copy is a converted PDF (%s)" % r.stderr.decode()[:80])
        check(any(l.startswith("W ") for l in out[:out.index(f[0])] if True), "its pages counted as it was made")
        check(f[1].startswith("fetch 1 ") and f[1].split()[2] == local, "fetched again: the cache's copy")
        if have_qpdf:
            check(f[2].startswith("fetch -2 "), "the protected book with no password: needs one")
        s = [l for l in out if l.startswith("store ")]
        check(s[0].startswith("store 1 master "), "a new book stored (%s)" % s[0])
        check(s[1].startswith("store -4 "), "again under the same name as new: REPO_THERE (%s)" % s[1])
        check(os.path.exists(os.path.join(root, "Manuals", "New book.pdf")), "its name kept, a space in it")
        nid, nver = s[0].split()[3:5]
        out = run("store\t%s\t/Manuals/New book.pdf\t%d\n" % (new, int(nver) + 5) +
                  "store\t%s\t/Manuals/New book.pdf\t%s\n" % (new, nver) +
                  "edit\t/Manuals/Atari ST Internals.pdf\t%s\t%s\t%s\n" % (ast[0].split("|")[3], lst, ins))
        print("\n".join(out))
        s = [l for l in out if l.startswith("store ")]
        check(s[0].startswith("store -3 ") and s[0].split()[4] == nver, "stored on a version that isn't it: REPO_CHANGED")
        check(s[1].startswith("store 1 ") and s[1].split()[4] == str(int(nver) + 1), "stored on its version: the next")
        e = [l for l in out if l.startswith("edit ")]
        check(e and e[0].startswith("edit 1 master "), "an edit: the new master (%s)" % e[:1])
        m = os.path.join(root, "Manuals", "Atari ST Internals.pdf")
        check(pages_of(m) == 7, "its pages: 2 + 2 inserted + 3 = 7 (%d)" % pages_of(m))
        if pages_of(m) == 7:
            check(pdftext(m, 3) == pdftext(ins, 1) and pdftext(m, 5) == pdftext(os.path.join(w, "new.pdf"), 1) or
                  pdftext(m, 3) == pdftext(ins, 1), "the inserted PDF's first page is the master's third")
        # an edit under a new name (decided 2 Dec 2026): built on the Gateway from the original's master ("L id"
        # lines), the original unchanged
        lst2 = os.path.join(w, "list2.txt")
        aid = ast[0].split("|")[2] if ast else "0"
        open(lst2, "w").write("L %s 2-3\nA1 1-1\n" % aid)
        before = open(m, "rb").read()
        out = run("edit\t/Manuals/Edited copy.pdf\t0\t%s\t%s\n" % (lst2, ins))
        e = [l for l in out if l.startswith("edit ")]
        nc = os.path.join(root, "Manuals", "Edited copy.pdf")
        check(e and e[0].startswith("edit 1 master ") and os.path.exists(nc) and pages_of(nc) == 3,
              "an edit under a new name: a new master of 3 pages (%s)" % e[:1])
        check(open(m, "rb").read() == before, "... the original unchanged")
        if os.path.exists(nc):
            check(pdftext(nc, 1) == pdftext(m, 2), "... its page 1 the original's page 2")
        if have_qpdf:
            out = run("variant pages=mono&pictures=screen&page_width=640&picture_width=640\n"
                      "fetch\t/Manuals/Secret.pdf\t1\n", {"REPO_PASSWORD": PASSWORD})
            print("\n".join(out))
            f = [l for l in out if l.startswith("fetch ")]
            check(f and f[0].startswith("fetch 1 ") and "lt1.pdf" in f[0], "the protected book with its password: made")
            check(not os.listdir(cache), "no copy left in the cache after the sessions")
            logb = open(os.path.join(w, "conn.log"), "rb").read()
            check(PASSWORD.encode() not in logb and base64.b64encode(PASSWORD.encode()) not in logb,
                  "the password nowhere in the connection log")
            glog = open(os.path.join(w, "eftpgate.log"), "rb").read()
            check(PASSWORD.encode() not in glog and base64.b64encode(PASSWORD.encode()) not in glog,
                  "nor in eftpgate's")
        # the photo: listed with its id and 1 page, made a one-page PDF in the variant (the picture upright:
        # wider than tall, its corners where they belong), and never stored over (553: a picture)
        out = run("list /Manuals 0 0\n"
                  "variant pages=mono&pictures=screen&page_width=640&picture_width=640\n"
                  "fetch\t/Manuals/Photo.jpg\t0\n" + "copy %s\n" % os.path.join(w, "photo.pdf"))
        print("\n".join(out))
        ph = [l for l in out if l.startswith("E Photo.jpg|0|")]
        check(ph and ph[0].split("|")[2] != "0" and ph[0].split("|")[4] == "1", "Photo.jpg: its id, 1 page (%s)" % ph)
        f = [l for l in out if l.startswith("fetch ")]
        check(f and f[0].startswith("fetch 1 "), "the photo made a PDF and fetched (%s)" % f[:1])
        if f and f[0].startswith("fetch 1 ") and os.path.exists(os.path.join(w, "photo.pdf")):
            pp = os.path.join(w, "photo.pdf")
            check(pages_of(pp) == 1, "... one page (%d)" % pages_of(pp))
            if shutil.which("qpdf"):
                c, (pw_, ph_) = jpg2pdf.picture_of(pp)
                check(c is not None and pw_ > ph_ and all(jpg2pdf.near(c[k], jpg2pdf.CORNERS[k]) for k in c),
                      "... upright: %dx%d, corners %s" % (pw_, ph_, c))
        if ph:
            out = run("store\t%s\t/Manuals/Photo.jpg\t%s\n" % (new, ph[0].split("|")[3]))
            s2 = [l for l in out if l.startswith("store ")]
            check(s2 and not s2[0].startswith("store 1 "), "a PDF stored over the photo: refused (%s)" % s2[:1])
            check(open(os.path.join(root, "Manuals", "Photo.jpg"), "rb").read()[:3] == b"\xff\xd8\xff",
                  "... the photo as it was")
        # translated on the Gateway (translate=CODE): the copy's pages carry /Translation; the plain variant none
        v = "variant pages=mono&pictures=screen&page_width=640&picture_width=640"
        out = run(v + "&translate=he\nfetch\t/Greek.pdf\t0\ncopy %s\n" % os.path.join(w, "greek-he.pdf") +
                  v + "\nfetch\t/Greek.pdf\t0\ncopy %s\n" % os.path.join(w, "greek.pdf"))
        print("\n".join(out))
        f = [l for l in out if l.startswith("fetch ")]
        check(len(f) == 2 and all(l.startswith("fetch 1 ") for l in f), "the Greek book in both variants (%s)" % f)
        if len(f) == 2 and all(l.startswith("fetch 1 ") for l in f):
            he, pl = (open(os.path.join(w, n), "rb").read() for n in ("greek-he.pdf", "greek.pdf"))
            check(b"/Translation " in he and b"/Translate" in he, "translate=he: the copy translated")
            check(b"/Unicode " in he and b"/Unicode " in pl, "... and its page's Greek kept in /Unicode, as the plain one's")
            check(b"/Translation " not in pl, "the plain variant: no translation")
        # a true-colour screen (truecolour=1, decided 8 Dec 2026: the Library works as the Atari): the
        # copy's colour pages 8-bit RGB, a variant of its own beside the 16-colour one
        v = "variant pages=colour&pictures=screen&page_width=640&picture_width=640"
        out = run(v + "&truecolour=1\nfetch\t/Greek.pdf\t0\ncopy %s\n" % os.path.join(w, "greek-tc.pdf") +
                  v + "\nfetch\t/Greek.pdf\t0\ncopy %s\n" % os.path.join(w, "greek-col.pdf"))
        print("\n".join(out))
        f = [l for l in out if l.startswith("fetch ")]
        check(len(f) == 2 and all(l.startswith("fetch 1 ") for l in f), "truecolour=1 and without (%s)" % f)
        if len(f) == 2 and all(l.startswith("fetch 1 ") for l in f):
            tc, col = (open(os.path.join(w, n), "rb").read() for n in ("greek-tc.pdf", "greek-col.pdf"))
            check(b"/ColorSpace /DeviceRGB /BitsPerComponent 8" in tc, "truecolour=1: the pages in 8-bit RGB")
            check(b"/ColorSpace /DeviceRGB /BitsPerComponent 8" not in col, "... the variant without it: none")
        # dropped in by other means (the Samba share, decided 2 Dec 2026): found within a minute, its
        # copying waited out; a rename keeps its id
        drop = os.path.join(root, "Manuals", "Dropped in.pdf")
        make_pdf(drop, book(2))
        found = None
        end = time.time() + 90
        while time.time() < end and not found:
            time.sleep(5)
            out = run("list /Manuals 0 0\n")
            found = [l for l in out if l.startswith("E Dropped in.pdf|0|")]
        check(bool(found) and found[0].split("|")[2] != "0", "a PDF dropped into the folder: listed with its id (%s)" % found)
        if found:
            did = found[0].split("|")[2]
            os.rename(drop, os.path.join(root, "Manuals", "Renamed.pdf"))
            got = None
            end = time.time() + 90
            while time.time() < end and not got:
                time.sleep(5)
                out = run("list /Manuals 0 0\n")
                got = [l for l in out if l.startswith("E Renamed.pdf|0|")]
            check(bool(got) and got[0].split("|")[2] == did, "renamed there: its id kept (%s, %s)" % (did, got))
    finally:
        gate.terminate()
        gate.wait(10)
        tg.terminate()
        tg.wait(10)
        log.close()
    print("library: %s" % ("FAILED" if fails else "all passed"))
    if not fails:
        shutil.rmtree(w, ignore_errors=True)
    else:
        print("left in", w)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
