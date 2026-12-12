#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""Help > Keys... from the menu, on common's speed rig (gui.py types keys only):

    keysdlg.py WORK [MACHINE...]        (default: ST:mono Falcon-4:16)

The dialog opened from the menu (epdfui.ovl loaded for it: "ovl-load
epdfui.ovl"), drawn over the window whole (a shot: its 15 lines, ^S, ^T and
Del among them since 2.62), and Return closes it, the window as before.
"""
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from pdfgen import make_pdf, book  # noqa: E402
from prepared import differ, park  # noqa: E402
import importlib.util  # noqa: E402
import natfeats  # noqa: E402 (NATFEATS=1 in the programs' INFs)
_spec = importlib.util.spec_from_file_location("aera_speed", os.path.join(TOP, "common", "tests", "speed", "speed.py"))
speed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(speed)

HELP_X = 490                    # the Help title (EPDF File Edit View Page Library Window Options Help)


def wait(r, what, count=1, most=60):
    end = time.time() + most
    while time.time() < end and r.console().count(what) < count:
        time.sleep(0.5)
    return r.console().count(what) >= count


def run(work, machine):
    r = speed.Rig(os.path.join(work, machine.replace(":", "_")), machine, display=os.environ.get("XDISPLAY", ":92"))
    bad = []
    try:
        os.makedirs(os.path.join(r.hd, "EPDF"))
        for f in ("EPDF.PRG",):
            shutil.copy(os.path.join(TOP, "binary", f), os.path.join(r.hd, "EPDF", f))
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        make_pdf(os.path.join(r.hd, "BOOK.PDF"), book(2))
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\BOOK.PDF\n")
        natfeats.on(r.hd)               # (the overlays beside EPDF.PRG too)
        r.start("C:\\LAUNCH.PRG", ready="EPDF started")
        wait(r, "EPDF page ", 2, 120)
        park(r)
        r.still()
        before = r.shot("text")
        r.menu(HELP_X, 44)              # Help > Keys... (its second row)
        if not wait(r, "ovl-load epdfui.ovl", 1, 30):
            bad.append("Help > Keys... didn't load epdfui.ovl: %s" % r.console().splitlines()[-3:])
            raise RuntimeError
        time.sleep(4)
        park(r)
        r.still()
        keys = r.shot("keys")
        if differ(before, keys) < 20000:
            bad.append("the Keys dialog wasn't drawn (%d pixels)" % differ(before, keys))
        r.key("Return")
        time.sleep(3)
        park(r)
        r.still()
        after = r.shot("after")
        if differ(before, after) > 500:
            bad.append("the window not as before after OK (%d pixels)" % differ(before, after))
    except RuntimeError:
        pass
    finally:
        print("%s: %s  (%s)" % (r.describe(), "ok" if not bad else "; ".join(bad), r.shots))
        r.stop()
    return bad


def main(argv):
    if not argv:
        sys.exit(__doc__)
    bad = []
    for m in argv[1:] or ["ST:mono", "Falcon-4:16"]:
        bad += run(argv[0], m)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
