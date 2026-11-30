#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""View > Pages' scroll timed on common's speed rig (decided 30 Nov 2026:
pages in 16 colours on a 4 MB Falcon in 256 colours, each copy widened to
the screen's 8 planes; its cost measured against the release before):

    pagescroll.py WORK [MACHINE...]        (default: the reference configuration, erz.py)

The showcase opened with render.ovl and the fonts beside the profiled
EPDF.PRG (build/aprof, -DAES_PROFILE: its stretches), View > Pages, the
first page drawn whole (its progress gone); then a line down, a page down twice and the next
page, each the longest stretch till the screen rests (the page's
drawing goes on in turns of its own). The log's "pages-planes" says
whether the pages were drawn in 16 colours. EPDF_PROF_PRG and EPDF_BIN
take another release's profiled build and render.ovl (a pair).
"""
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import erz  # noqa: E402
import showcase  # noqa: E402
from prepared import park  # noqa: E402
import importlib.util  # noqa: E402
import natfeats  # noqa: E402
_spec = importlib.util.spec_from_file_location("aera_speed", os.path.join(TOP, "common", "tests", "speed", "speed.py"))
speed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(speed)

FONTS = os.path.join(TOP, "third_party", "liberation", "fonts")
BIN = os.environ.get("EPDF_BIN") or os.path.join(TOP, "binary")
PRG = os.environ.get("EPDF_PROF_PRG") or os.path.join(TOP, "build", "aprof", "EPDF.PRG")


def wait(r, what, count=1, most=300):
    end = time.time() + most
    while time.time() < end and r.console().count(what) < count:
        time.sleep(1)
    return r.console().count(what) >= count


def run(work, machine):
    r = speed.Rig(os.path.join(work, machine.replace(":", "_")), machine, display=os.environ.get("XDISPLAY", ":91"))
    bad = []
    try:
        d = os.path.join(r.hd, "EPDF")
        os.makedirs(os.path.join(d, "FONTS"), exist_ok=True)
        shutil.copy(PRG, os.path.join(d, "EPDF.PRG"))
        shutil.copy(os.path.join(BIN, "render.ovl"), os.path.join(d, "RENDER.OVL"))
        for f in os.listdir(FONTS):
            shutil.copy(os.path.join(FONTS, f), os.path.join(d, "FONTS", f.upper()))
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        showcase.make(os.path.join(r.hd, "SHOW.PDF"))
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\SHOW.PDF\n")
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG", ready="EPDF started")
        if not wait(r, "EPDF page ", 9, 180):
            bad.append("the showcase's pages weren't read in 180 s")
        park(r)
        r.still()
        r.menu(184, 44)                         # View > Pages
        if not wait(r, "EPDF pages 1", 1, 30):
            bad.append("View > Pages didn't come on")
            raise RuntimeError
        # the first page whole: its drawing's progress gone (the scroll timed,
        # not a band of render.ovl's coming meanwhile)
        end = time.time() + 300
        while time.time() < end and "EPDF progress gone" not in r.console().split("EPDF pages 1")[-1]:
            time.sleep(1)
        if "EPDF progress gone" not in r.console().split("EPDF pages 1")[-1]:
            bad.append("the first page wasn't drawn in 300 s")
        time.sleep(3)
        park(r)
        r.still()
        before = r.console().count("picture-failed")
        r.act("pages: a line scrolled", speed.LINE, lambda: r.key("Down"))
        r.act("pages: a page scrolled", speed.PAGE, lambda: r.key("shift+Down"))
        r.act("pages: a page scrolled again", speed.PAGE, lambda: r.key("shift+Down"))
        r.act("pages: next page", speed.WINDOW, lambda: r.key("ctrl+Right"))
        con = r.console()
        planes = [l.split()[-1] for l in con.splitlines() if l.startswith("EPDF pages-planes")]
        print("  pages-planes: %s" % (planes[-1] if planes else "the screen's"))
        # (a page refused while the one before is held: 2.46 too, said)
        print("  pages refused while scrolling: %d" % (con.count("picture-failed") - before))
        r.results = [x for x in r.results if not x[0].startswith("the program started")]
        if r.report():
            bad.append("a stretch over its time")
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
    erz.setup()
    for m in argv[1:] or [erz.MACHINE]:
        bad += run(os.path.abspath(argv[0]), m)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
