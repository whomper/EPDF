#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""EPDF.PRG's overlays (decided 1 Dec 2026; src/gem/epovl.h), on common's
speed rig, through File > Print... ^P (epdfedit.ovl) on ST:mono with NVDI,
printing page 2 to NVDI's picture driver (PRINTTO=, as print.py):

    ovl.py WORK [CASE...]        (default: all)

  twice     ^P twice in one run: epdfedit.ovl loaded for each and given
            back after each ("ovl-load", "ovl-free"), the heap's room after
            the second give-back where it was after the first (no leak)
  missing   no overlays beside EPDF.PRG: ^P says so in an alert, nothing
            printed, EPDF quits as usual
  damaged   epdfedit.ovl cut short: the alert says damaged
  other     epdfedit.ovl's imports from another build (its CRC changed):
            the alert says it doesn't suit this EPDF
  memory    epdfedit.ovl asking for 3.6 MB of BSS: not enough memory, and
            tried again at the next ^P (the second ^P says it again)

Each case ends with ^Q: out of the AES, and no CRASH.LOG.
"""
import os
import shutil
import struct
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

CASES = ("twice", "missing", "damaged", "other", "memory")
MACHINE = "ST:mono"


def wait(r, what, most, after=0):
    end = time.time() + most
    while time.time() < end and what not in r.console()[after:]:
        time.sleep(1)
    return what in r.console()[after:]


def lines(r, what):
    return [ln.strip() for ln in r.console().splitlines() if ln.startswith("EPDF " + what)]


def spoil(d, case):
    """epdfedit.ovl beside EPDF.PRG, as the case has it"""
    src = os.path.join(TOP, "binary", "epdfedit.ovl")
    b = bytearray(open(src, "rb").read())
    if case == "damaged":
        b = b[:len(b) - 40]             # (its imports' last places cut off)
    elif case == "other":
        at = b.rindex(b"EPEI")
        b[at + 7] ^= 1                  # (the CRC of another build's names)
    elif case == "memory":
        b[10:14] = struct.pack(">I", 3600 << 10)   # (under ovl.c's 4 MB for any overlay)
    open(os.path.join(d, "epdfedit.ovl"), "wb").write(b)
    shutil.copy(os.path.join(TOP, "binary", "epdfnet.ovl"), os.path.join(d, "epdfnet.ovl"))


def run(work, case):
    bad = []
    r = speed.Rig(os.path.join(work, case), MACHINE, nvdi=True, display=os.environ.get("XDISPLAY", ":96"))
    try:
        d = os.path.join(r.hd, "EPDF")
        os.makedirs(d)
        shutil.copy(os.path.join(TOP, "binary", "EPDF.PRG"), os.path.join(d, "EPDF.PRG"))
        if case != "missing":
            spoil(d, case)
        make_pdf(os.path.join(r.hd, "DOC.PDF"), book(4))
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        # (NVDI's WDIALOG, as print.py: PRINTTO='s driver opened through it)
        wd = os.path.join(os.environ.get("AERA_NVDI", os.path.expanduser("~/.aera/nvdi/x")), "auto", "wdialog.prg")
        if os.path.exists(wd):
            r.put(wd, "AUTO")
        r.write("EPDF/epdf.inf", "NATFEATS=1\nPRINTTO=91 C:\\PAGE.IMG\nPRINTRANGE=2 2\n")
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\DOC.PDF\n")
        if case == "missing":
            os.environ["EPDF_OVL"] = "none"
        natfeats.on(r.hd)
        os.environ.pop("EPDF_OVL", None)
        r.start("C:\\LAUNCH.PRG", ready="EPDF started", boot=600)
        if not wait(r, "EPDF page 4 ", 300):
            bad.append("the document wasn't read")
            raise RuntimeError
        time.sleep(3)
        rounds = 2 if case in ("twice", "memory") else 1
        for n in range(rounds):
            a = len(r.console())
            r.key("ctrl+p")
            if case == "twice":
                if not wait(r, "EPDF print-done", 300, a):
                    bad.append("^P %d: not printed: %s" % (n + 1, lines(r, "print")[-2:]))
                    raise RuntimeError
                if not wait(r, "EPDF ovl-free epdfedit.ovl", 60, a):
                    bad.append("^P %d: epdfedit.ovl not given back" % (n + 1))
            else:
                if not wait(r, "EPDF ovl-failed epdfedit.ovl", 60, a):
                    bad.append("^P %d: no ovl-failed: %s" % (n + 1, lines(r, "ovl")))
                    raise RuntimeError
                time.sleep(3)
                r.shot("alert%d" % (n + 1))
                r.key("Return")             # (the alert's OK)
                if "EPDF print-open" in r.console():
                    bad.append("printed without the overlay")
            time.sleep(5)
        for ln in lines(r, "ovl-"):
            print("  " + ln)
        failed = lines(r, "ovl-failed")
        want = {"missing": "missing", "damaged": "damaged", "other": "other", "memory": "memory"}.get(case)
        if want and (len(failed) != rounds or any(not f.endswith(" " + want) for f in failed)):
            bad.append("ovl-failed %s, not %d x %s" % (failed, rounds, want))
        if case == "twice":
            loads, frees = lines(r, "ovl-load epdfedit.ovl"), lines(r, "ovl-free epdfedit.ovl")
            if len(loads) != 2 or len(frees) != 2:
                bad.append("%d loads and %d gives back, not 2 and 2" % (len(loads), len(frees)))
            elif frees[0].split()[-1] != frees[1].split()[-1]:
                bad.append("the heap's room after each give-back: %s, %s" % (frees[0], frees[1]))
        r.key("ctrl+q")
        if not wait(r, "EPDF quit out of the AES", 120):
            bad.append("^Q: not out of the AES")
        time.sleep(5)
        for root, _, files in os.walk(r.hd):
            if any(f.lower() == "crash.log" for f in files):
                bad.append("a CRASH.LOG in %s" % os.path.relpath(root, r.hd))
        r.shot("quit")
    except RuntimeError:
        pass
    finally:
        r.stop()
    print("%s, %s: %s" % (r.describe(), case, "; ".join(bad) if bad else "ok"))
    return bad


def main(argv):
    if not argv:
        sys.exit(__doc__)
    bad = []
    for c in argv[1:] or CASES:
        bad += run(argv[0], c)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
