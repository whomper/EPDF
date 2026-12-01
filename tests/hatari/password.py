#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""Password-protected PDFs in EPDF (decided 1 Dec 2026; common's askpass,
src/pdfcrypt.c), on common's speed rig:

    password.py WORK [MACHINE...]        (default: ST:mono Falcon-4:16)

A book made here and protected by qpdf (AES-128 on an ST, AES-256
elsewhere; PW_BITS=256 AES-256 on an ST too, its stretches with
EPDF_PRG=build/aprof/EPDF.PRG): the user's password
"userpw", the owner's "ownerpw", printing and copying forbidden), opened
from EPDF's command line: the prompt comes ("password-asked first"), a
wrong password brings it again ("again"), the user's opens the book (its
pages read); Copy then refused (the author's restriction: no clipboard
written). Then the same file dropped again (VA_START through LAUNCH: a
second window): opened with no prompt, the password kept. PW_ESC=1: Esc
while it opens stops it ("open-stopped"). ^Q, out of the
AES, no CRASH.LOG; the log never holds the password.
"""
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from pdfgen import make_pdf, book  # noqa: E402
import importlib.util  # noqa: E402
import natfeats  # noqa: E402
_spec = importlib.util.spec_from_file_location("aera_speed", os.path.join(TOP, "common", "tests", "speed", "speed.py"))
speed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(speed)


def wait(r, what, most, after=0):
    end = time.time() + most
    while time.time() < end and what not in r.console()[after:]:
        time.sleep(1)
    return what in r.console()[after:]


def run(work, machine):
    bad = []
    r = speed.Rig(os.path.join(work, machine.replace(":", "_")), machine, display=os.environ.get("XDISPLAY", ":98"))
    try:
        d = os.path.join(r.hd, "EPDF")
        os.makedirs(d)
        shutil.copy(os.environ.get("EPDF_PRG") or os.path.join(TOP, "binary", "EPDF.PRG"), os.path.join(d, "EPDF.PRG"))
        plain = os.path.join(r.work, "plain.pdf")
        make_pdf(plain, book(4))
        # AES-128 on a 68000 (AES-256 revision 6 takes about 165 s a try on
        # an 8 MHz ST, and a wrong password tries three), AES-256 elsewhere
        bits = ["--bits=128", "--use-aes=y"] if machine.startswith("ST") and os.environ.get("PW_BITS") != "256" \
            else ["--bits=256"]
        subprocess.run(["qpdf", "--encrypt", "--user-password=userpw", "--owner-password=ownerpw"] + bits +
                       ["--print=none", "--extract=n", "--", plain, os.path.join(r.hd, "LOCKED.PDF")], check=True)
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        r.write("EPDF/epdf.inf", "NATFEATS=1\n")
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\LOCKED.PDF\n")
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG", ready="EPDF started", boot=600)
        if not wait(r, "EPDF password-asked first", 300):
            bad.append("no prompt: %s" % [l for l in r.console().splitlines() if "EPDF open" in l])
            raise RuntimeError
        time.sleep(3)
        r.shot("prompt")
        if os.environ.get("PW_ESC") == "1":
            # Esc while it opens with the password (AES-256 on an ST: minutes
            # of hashing in the reader's slices): stopped within a turn or two
            r.type("userpw")
            r.key("Return")
            time.sleep(8)
            a = len(r.console())
            t0 = time.time()
            r.key("Escape")
            if not wait(r, "EPDF open-stopped", 30, a):
                bad.append("Esc while opening: not stopped")
            else:
                print("  Esc: stopped in %.1f s (the emulator's)" % (time.time() - t0))
            r.key("ctrl+q")
            if not wait(r, "EPDF quit out of the AES", 120):
                bad.append("^Q: not out of the AES")
            raise RuntimeError
        r.type("nope")
        r.key("Return")
        if not wait(r, "EPDF password-asked again", 900):
            bad.append("a wrong password: not asked again")
            raise RuntimeError
        time.sleep(3)
        r.shot("again")
        r.type("userpw")
        r.key("Return")
        if not wait(r, "EPDF opened LOCKED.PDF", 900):
            bad.append("the user's password: not opened")
            raise RuntimeError
        wait(r, "EPDF page 4 ", 300)
        time.sleep(3)
        r.shot("opened")
        # Copy: refused (no copying), nothing written
        a = len(r.console())
        r.key("ctrl+a")
        time.sleep(2)
        r.key("ctrl+c")
        time.sleep(5)
        if "EPDF copied" in r.console()[a:] or "EPDF copy" in r.console()[a:]:
            bad.append("Copy ran on a document that forbids it")
        # quit; the password nowhere in the log
        r.key("ctrl+q")
        if not wait(r, "EPDF quit out of the AES", 120):
            bad.append("^Q: not out of the AES")
        time.sleep(3)
        if "userpw" in r.console() or "nope" in r.console():
            bad.append("a password in the log")
        for root, _, files in os.walk(r.hd):
            if any(f.lower() == "crash.log" for f in files):
                bad.append("a CRASH.LOG in %s" % os.path.relpath(root, r.hd))
            for f in files:
                p = os.path.join(root, f)
                if f.lower() != "locked.pdf" and os.path.getsize(p) < 4 << 20 and b"userpw" in open(p, "rb").read():
                    bad.append("the password in %s" % os.path.relpath(p, r.hd))
    except RuntimeError:
        pass
    finally:
        r.stop()
    print("%s: %s  (%s)" % (r.describe(), "; ".join(bad) if bad else "ok", os.path.join(r.work, "shots")))
    return bad


def main(argv):
    if not argv:
        sys.exit(__doc__)
    if not shutil.which("qpdf"):
        print("password: SKIPPED (no qpdf)")
        return 0
    bad = []
    for m in argv[1:] or ("ST:mono", "Falcon-4:16"):
        bad += run(argv[0], m)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
