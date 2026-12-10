#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""Several documents, each in its own window (decided 1 Dec 2026;
src/gem/epdoc.h, common's winset.c), on common's speed rig:

    multiwin.py WORK [MACHINE...]        (default: ST:mono Falcon-4:16)

EPDF started with two files on its command line (as a desktop does for
two files dropped on its icon): two windows, each its document opened and
read whole, the one behind read in the front one's idle turns ("behind"
lines, each a switch out and back); its switches counted and their turns
timed. Then ^W twice (the other in front, then the first again: "front"
lines), the Window menu's entries as the documents' names, ^U (the front
one closed, the other in front, EPDF still running), ^U again (the last:
EPDF ends, out of the AES), and no CRASH.LOG.
"""
import os
import re
import shutil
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


WINDOW_X = 360      # " Window ", after EPDF, File, Edit, View, Page and Library
NEXT_Y = 43         # its second row, Next window (ST:mono and Falcon-4:16 640x400)


def wait(r, what, most, after=0):
    end = time.time() + most
    while time.time() < end and what not in r.console()[after:]:
        time.sleep(1)
    return what in r.console()[after:]


def lines(r, what, after=0):
    return [ln.strip() for ln in r.console()[after:].splitlines() if ln.startswith("EPDF " + what)]


def run(work, machine):
    bad = []
    r = speed.Rig(os.path.join(work, machine.replace(":", "_")), machine, display=os.environ.get("XDISPLAY", ":97"))
    try:
        d = os.path.join(r.hd, "EPDF")
        os.makedirs(d)
        shutil.copy(os.environ.get("EPDF_PRG") or os.path.join(TOP, "binary", "EPDF.PRG"), os.path.join(d, "EPDF.PRG"))
        make_pdf(os.path.join(r.hd, "ONE.PDF"), book(12))
        make_pdf(os.path.join(r.hd, "TWO.PDF"), book(20))
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        r.write("EPDF/epdf.inf", "NATFEATS=1\n")
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\ONE.PDF C:\\TWO.PDF\n")
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG", ready="EPDF started", boot=600)
        if not wait(r, "EPDF opened TWO.PDF", 300) or not wait(r, "EPDF opened ONE.PDF", 300):
            bad.append("not both opened: %s" % (lines(r, "opened") + lines(r, "window-")))
            raise RuntimeError
        if len(lines(r, "window-new")) != 1:
            bad.append("windows made: %s" % lines(r, "window-new"))
        # both read whole: the one behind in the idle turns
        end = time.time() + 600
        while time.time() < end:
            behind = lines(r, "behind")
            if behind and behind[-1].endswith(" 0"):
                break
            time.sleep(2)
        behind = lines(r, "behind")
        if not behind or not behind[-1].endswith(" 0"):
            bad.append("the one behind not read whole: %s" % behind[-3:])
        turns = [int(m.group(1)) for m in (re.search(r" (\d+) ms ", b) for b in behind) if m]
        print("  behind: %d turns (%d switches out and back), %s ms each (most %s)" %
              (len(turns), 2 * len(turns), sum(turns) // max(1, len(turns)), max(turns) if turns else "-"))
        r.shot("two")
        # ^W: the other in front, then the first again
        a = len(r.console())
        r.key("ctrl+w")
        time.sleep(3)
        r.key("ctrl+w")
        time.sleep(3)
        fronts = lines(r, "front", a)
        if len(fronts) != 2 or fronts[0] == fronts[1]:
            bad.append("^W twice: %s" % fronts)
        r.shot("next")
        # the Window menu (decided 3 Dec 2026: Close window and Next window at
        # its top, a line, then the windows): its shot, then Next window by mouse
        a = len(r.console())
        r.click(WINDOW_X, 8)
        time.sleep(1.5)
        r.shot("winmenu")
        r.click(WINDOW_X + 20, NEXT_Y)
        time.sleep(3)
        if len(lines(r, "front", a)) != 1:
            bad.append("Window > Next window: %s" % lines(r, "front", a))
        # ^U: the front one closed, the other left
        a = len(r.console())
        r.key("ctrl+u")
        if not wait(r, "EPDF window-closed", 60, a):
            bad.append("^U: no window closed")
        time.sleep(3)
        if "EPDF quit" in r.console()[a:]:
            bad.append("^U with two windows quit EPDF")
        r.shot("one")
        # ^U again: the last, EPDF ends
        r.key("ctrl+u")
        if not wait(r, "EPDF quit out of the AES", 120):
            bad.append("^U on the last window: not out of the AES")
        time.sleep(3)
        for root, _, files in os.walk(r.hd):
            if any(f.lower() == "crash.log" for f in files):
                bad.append("a CRASH.LOG in %s" % os.path.relpath(root, r.hd))
        for ln in lines(r, "window-") + lines(r, "front"):
            print("  " + ln)
    except RuntimeError:
        pass
    finally:
        r.stop()
    print("%s: %s  (%s)" % (r.describe(), "; ".join(bad) if bad else "ok", os.path.join(r.work, "shots")))
    return bad


def main(argv):
    if not argv:
        sys.exit(__doc__)
    bad = []
    for m in argv[1:] or ("ST:mono", "Falcon-4:16"):
        bad += run(argv[0], m)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
