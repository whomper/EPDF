#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""EConvert's window by the mouse, the way a user goes (decided 5 Nov 2026):

    econv_fsel.py WORK [MACHINE...]        (default: the reference configuration, erz.py)

EConvert started with no files; Add files..., the family dialog (decided 3
Dec 2026), IN.PDF clicked, Add; Add folder..., the folder dialog, up to the
drive, MORE opened, Choose; Write to..., up, OUT opened, Choose; then
Convert. Checked from its log: the list holds the file after it was
added ("ECONVERT files 1"), then MORE's TWO.PDF too ("files 2", not lost
when the folder to write to was chosen), "out-dialog C:\\OUT", and the batch
converts both into C:\\OUT. The clicks are at the window's places on a 640 x
480 screen with the system font's 16-pixel cells (Falcon:16, Falcon:256, TT
high's lower half is not covered); the dialogs are EConvert's own on every TOS.
ECONVERT_PRG another build: 1.2's prints no "files" lines, so with it only
the shots' "Files to convert: N" say anything. The band's colour icon must
be whole after the list changes (step3 against start). Shots in WORK/<machine>/shots.
"""
import os
import shutil
import sys
import time
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import erz  # noqa: E402
from pdfgen import make_pdf, book  # noqa: E402
import natfeats  # noqa: E402 (NATFEATS=1 in the programs' INFs)
_spec = importlib.util.spec_from_file_location("aera_speed", os.path.join(TOP, "common", "tests", "speed", "speed.py"))
speed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(speed)

# (what, x, y): the window's buttons and the family dialog's places (centred
# the same way on a 640 x 480 screen by every TOS: the dialog is EConvert's own)
STEPS = [
    ("click", 515, 135),        # Add files... (the B2 window's buttons at its right, centred on 640 x 480)
    ("click", 220, 206),        # IN.PDF, the first in C:\PDFS, in the family dialog
    ("click", 440, 401),        # Add
    ("click", 515, 159),        # Add folder...: the folder dialog at C:\PDFS
    ("click", 476, 108),        # up to C:\
    ("folder", "MORE", 0),      # MORE's row (the drive's folders by name: NVDI's too)
    ("key", "Return", 0),       # opens it
    ("click", 440, 401),        # Choose: TWO.PDF added
    ("click", 515, 231),        # Write to...: at C:\MORE
    ("click", 476, 108),        # up to C:\
    ("folder", "OUT", 0),       # OUT's row
    ("key", "Return", 0),       # opens it
    ("click", 440, 401),        # Choose
]


# where the band's icon is in the window's default place on a 640 x 480 screen
ICON_BOX = (60, 86, 100, 122)


def icon_differs(a, b):
    from PIL import Image, ImageChops
    d = ImageChops.difference(Image.open(a).convert("RGB").crop(ICON_BOX), Image.open(b).convert("RGB").crop(ICON_BOX))
    return sum(1 for p in d.getdata() if p != (0, 0, 0))


def run(work, machine):
    r = speed.Rig(os.path.join(work, machine.replace(":", "_")), machine, display=os.environ.get("XDISPLAY", ":91"))
    bad = []
    try:
        for d in ("ECONV", "PDFS", "MORE", "OUT"):
            os.makedirs(os.path.join(r.hd, d), exist_ok=True)
        shutil.copy(os.environ.get("ECONVERT_PRG") or os.path.join(TOP, "binary", "ECONVERT.PRG"),
                    os.path.join(r.hd, "ECONV", "ECONVERT.PRG"))
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        make_pdf(os.path.join(r.hd, "PDFS", "IN.PDF"), book(2))
        make_pdf(os.path.join(r.hd, "MORE", "TWO.PDF"), book(1))
        r.write("ECONV/ECONVERT.INF", "FOLDER=C:\\PDFS\n")
        r.write("LAUNCH.TXT", "C:\\ECONV\\ECONVERT.PRG\n")
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG", ready="ECONVERT started")
        end = time.time() + 120
        while time.time() < end and "ECONVERT started" not in r.console():
            time.sleep(1)
        time.sleep(3)
        r.still()
        start = r.shot("start")
        for i, (what, x, y) in enumerate(STEPS):
            if what == "key":
                r.key(x)
                time.sleep(1)
            elif what == "folder":      # the list's rows from y 206, 16 high, folders by name
                names = sorted(f.upper() for f in os.listdir(r.hd) if os.path.isdir(os.path.join(r.hd, f)))
                r.click(260, 206 + 16 * names.index(x))
            elif what == "type":
                r.type(x)
            elif what == "double":
                g = dict(l.split("=") for l in r.xdo("getwindowgeometry", "--shell", r.win()).split())
                r.xdo("mousemove", str(int(g["X"]) + x), str(int(g["Y"]) + y))
                time.sleep(0.4)
                r.xdo("click", "--repeat", "2", "--delay", "120", "1")
            else:
                r.click(x, y)
            time.sleep(2)
            r.still()
            r.shot("step%d" % (i + 1))
        # the band's colour icon whole after the list changed (2.45 and before
        # redrew the band's second line only, painted it navy over the icon's
        # lower half and left the icon so)
        icon = icon_differs(start, os.path.join(r.shots, "step3.png"))
        if icon:
            bad.append("the band's icon changed after a file was added: %d pixels" % icon)
        con = r.console()
        counts = [l.split()[2] for l in con.splitlines() if l.startswith("ECONVERT files ")]
        if "1" not in counts:
            bad.append("the file never came into the list (%s)" % " ".join(counts))
        elif counts[-1] != "2":
            bad.append("the list isn't IN.PDF and the folder's TWO.PDF: files %s" % " ".join(counts))
        if "ECONVERT out-dialog C:\\OUT" not in con:
            bad.append("Write to... didn't choose C:\\OUT: %s" % [l for l in con.splitlines() if "-dialog" in l])
        r.click(515, 415)            # Convert
        end = time.time() + 120
        while time.time() < end and "ECONVERT batch-done" not in r.console():
            time.sleep(1)
        for f in ("IN.PDF", "TWO.PDF"):
            if "ECONVERT converted %s 0" % f not in r.console():
                bad.append("%s not converted" % f)
        made = [f.upper() for f in os.listdir(os.path.join(r.hd, "OUT"))]
        if len(made) != 2:
            bad.append("C:\\OUT holds %s" % made)
        r.still()
        r.shot("done")
        print("%s: %s  (%s)" % (r.describe(), "ok" if not bad else "; ".join(bad), r.shots))
    finally:
        r.stop()
    return bad


def main(argv):
    if not argv:
        sys.exit(__doc__)
    bad = 0
    erz.setup()
    for m in argv[1:] or [erz.MACHINE]:
        bad += bool(run(argv[0], m))
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
