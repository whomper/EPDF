#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""A page's highlights in the text view (decided 6 Dec 2026), on common's
speed rig:

    highlights.py WORK [MACHINE...]        (Falcon:16 ST:mono)

A page of three lines, a cyan highlight on "Beta Gamma" in the first and
a yellow one (no /C) over the whole second; the third is plain. On a colour
screen the shot's text area holds a light pen that is neither white nor
black (the words on it); on ST high none (a line under the marked words:
the shot shows it). Each machine twice: the page, and its optimised copy
(build/econvert's, its /AERA /Marks).
"""
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(TOP, "tests"))
import marks as M  # noqa: E402 (tests/marks.py's page)
from prepared import park  # noqa: E402
import importlib.util  # noqa: E402
import natfeats  # noqa: E402
_spec = importlib.util.spec_from_file_location("aera_speed", os.path.join(TOP, "common", "tests", "speed", "speed.py"))
speed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(speed)


def page(path):
    x0 = 72 + M.width("Alpha ", 20) - 1
    x1 = 72 + M.width("Alpha Beta Gamma", 20) + 1
    a = b"<< /Type /Annot /Subtype /Highlight /Rect [%.2f 694 %.2f 720] /C [0 1 1] /QuadPoints %s >>" % (
        x0, x1, M.quad(x0, 694, x1, 720))
    b = b"<< /Type /Annot /Subtype /Highlight /Rect [60 594 300 622] >>"
    M.page_pdf(path, [a, b])


def colours(png):
    """the shot's colours and their pixel counts"""
    from PIL import Image
    im = Image.open(png).convert("RGB")
    im = im.crop((0, 20, im.width - 40, im.height - 40))   # (the window: not the drive's light)
    return im.getcolors(1 << 20) or []


def wait(r, what, count=1, most=60):
    end = time.time() + most
    while time.time() < end and r.console().count(what) < count:
        time.sleep(0.5)
    return r.console().count(what) >= count


def run(work, machine, copy):
    r = speed.Rig(os.path.join(work, machine.replace(":", "_") + ("_copy" if copy else "")), machine,
                  display=os.environ.get("XDISPLAY", ":94"))
    bad = []
    try:
        os.makedirs(os.path.join(r.hd, "EPDF"))
        shutil.copy(os.path.join(TOP, "binary", "EPDF.PRG"), os.path.join(r.hd, "EPDF", "EPDF.PRG"))
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        page(os.path.join(r.hd, "MARKS.PDF"))
        if copy:
            # (its optimised copy, made by build/econvert: /AERA /Marks)
            os.rename(os.path.join(r.hd, "MARKS.PDF"), os.path.join(r.hd, "SRC.PDF"))
            p = subprocess.run([os.path.join(TOP, "build", "econvert"), "--fonts",
                                os.path.join(TOP, "third_party", "liberation", "fonts"),
                                os.path.join(r.hd, "SRC.PDF"), os.path.join(r.hd, "MARKS.PDF")],
                               capture_output=True, text=True)
            os.remove(os.path.join(r.hd, "SRC.PDF"))
            if p.returncode:
                bad.append("econvert: %s" % p.stderr[-200:])
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\MARKS.PDF\n")
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG", ready="EPDF started")
        if not wait(r, "EPDF page 1", 1, 120):
            bad.append("the page wasn't read")
        time.sleep(2)
        park(r)
        r.still()
        r.shot("marks")
        cols = colours(os.path.join(r.shots, "marks.png"))
        got = dict((c, n) for n, c in cols)
        if machine.endswith(":mono"):
            if len(got) > 2:
                bad.append("a colour on ST high: %s" % sorted(cols, reverse=True)[:4])
        else:
            # (the VDI's cyan and yellow, pens 5 and 6: the words on them)
            for name, c in (("cyan", (0, 255, 255)), ("yellow", (255, 255, 0))):
                if got.get(c, 0) < 500:
                    bad.append("no %s behind the words: %s" % (name, sorted(cols, reverse=True)[:6]))
    finally:
        print("%s: %s  (%s)" % (r.describe(), "ok" if not bad else "; ".join(bad), r.shots))
        r.stop()
    return bad


def main(argv):
    if not argv:
        sys.exit(__doc__)
    work = os.path.abspath(argv[0])
    bad = []
    for m in argv[1:] or ["Falcon:16", "ST:mono"]:
        for copy in (False, True):
            bad += ["%s%s: %s" % (m, " copy" if copy else "", b) for b in run(work, m, copy)]
    for b in bad:
        print("FAIL", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
