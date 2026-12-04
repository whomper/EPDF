#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""Page > Go to page... (4 Dec 2026), from the menu, on common's speed rig:

    gotopage.py WORK [MACHINE...]        (ST:mono Falcon:16)

A book of 30 pages. The dialog from the Page menu (its sixth row), Esc
empties the field, 17 and Return: page 17 at the top ("top 17"), a shot.
Again with 99: the alert names the range (a shot), its OK gives the dialog
back, Undo cancels it, the view still on page 17.
"""
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from pdfgen import make_pdf, book  # noqa: E402
from prepared import park  # noqa: E402
import importlib.util  # noqa: E402
import natfeats  # noqa: E402 (NATFEATS=1 in the programs' INFs)
_spec = importlib.util.spec_from_file_location("aera_speed", os.path.join(TOP, "common", "tests", "speed", "speed.py"))
speed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(speed)

PAGE_X = 231                    # the Page title (EPDF File Edit View Page Window Options Help)


def wait(r, what, count=1, most=60):
    end = time.time() + most
    while time.time() < end and r.console().count(what) < count:
        time.sleep(0.5)
    return r.console().count(what) >= count


def typed(r, *keys):
    for k in keys:
        r.key(k)
        time.sleep(0.4)


def run(work, machine):
    r = speed.Rig(os.path.join(work, machine.replace(":", "_")), machine, display=os.environ.get("XDISPLAY", ":94"))
    bad = []
    try:
        os.makedirs(os.path.join(r.hd, "EPDF"))
        shutil.copy(os.path.join(TOP, "binary", "EPDF.PRG"), os.path.join(r.hd, "EPDF", "EPDF.PRG"))
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        make_pdf(os.path.join(r.hd, "BOOK.PDF"), book(30))
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\BOOK.PDF\n")
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG", ready="EPDF started")
        wait(r, "EPDF page ", 30, 300)
        time.sleep(2)
        row = 20 + 5 * 16 + 8           # (rows 16 high from 20: fontdlg.py's second is 44)
        r.menu(PAGE_X, row)             # Page > Go to page... (its sixth row)
        time.sleep(3)
        r.shot("dialog")
        typed(r, "Escape", "1", "7", "Return")
        if not wait(r, "EPDF dialog-closed goto 17", 1, 20):
            bad.append("the dialog didn't take 17: %s" % [l for l in r.console().splitlines() if "goto" in l])
        elif not wait(r, "EPDF top 17", 1, 20):
            bad.append("page 17 not at the top")
        time.sleep(3)
        park(r)
        r.still()
        r.shot("page17")
        r.menu(PAGE_X, row)
        time.sleep(3)
        typed(r, "Escape", "9", "9", "Return")
        time.sleep(3)
        r.shot("range")
        typed(r, "Return")              # (the alert's OK: the dialog again)
        time.sleep(3)
        r.shot("again")
        typed(r, "Undo")
        if not wait(r, "EPDF dialog-closed goto cancel", 1, 20):
            bad.append("no dialog after the range's alert, or Undo didn't cancel it: %s" %
                       [l for l in r.console().splitlines() if "goto" in l])
        if r.console().count("EPDF top ") != 1:
            bad.append("the view moved after 99: %s" % [l for l in r.console().splitlines() if "EPDF top" in l])
    finally:
        print("%s: %s  (%s)" % (r.describe(), "ok" if not bad else "; ".join(bad), r.shots))
        r.stop()
    return bad


def main(argv):
    if not argv:
        sys.exit(__doc__)
    work = os.path.abspath(argv[0])
    bad = []
    for m in argv[1:] or ["ST:mono", "Falcon:16"]:
        bad += ["%s: %s" % (m, b) for b in run(work, m)]
    for b in bad:
        print("FAIL", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
