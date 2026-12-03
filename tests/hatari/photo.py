#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""A photo opened from a disk (decided 3 Dec 2026: a JPEG opens from a disk
as from the Library), on common's speed rig:

    photo.py WORK [MACHINE...]        (default: ST:mono Falcon-4:16)

Two JPEGs made here from scratch with Pillow (four coloured quarters; the
second stored on its side with EXIF orientation 6, a made-up camera name
and GPS position) and a PDF, all three on EPDF's command line: three
windows. Each photo is made a one-page PDF beside EPDF by epdfedit.ovl
("photo" lines, photo1.pdf and photo2.pdf), opened and shown under the
photo's own name (its "opened" line); the page's shape is tests/jpg2pdf.py's. The PDF opens as always. ^U closes the front window
(the second photo): photo2.pdf is removed; ^U twice more ends EPDF and
photo1.pdf is gone too. No CRASH.LOG.
"""
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(TOP, "tests"))
from pdfgen import make_pdf, book  # noqa: E402
import importlib.util  # noqa: E402
import natfeats  # noqa: E402
import jpg2pdf  # noqa: E402  (its pictures and EXIF)
_spec = importlib.util.spec_from_file_location("aera_speed", os.path.join(TOP, "common", "tests", "speed", "speed.py"))
speed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(speed)


def wait(r, what, most, after=0):
    end = time.time() + most
    while time.time() < end and what not in r.console()[after:]:
        time.sleep(1)
    return what in r.console()[after:]


def lines(r, what, after=0):
    return [ln.strip() for ln in r.console()[after:].splitlines() if ln.startswith("EPDF " + what)]


def photos(d):
    """WIDE.JPG (240 x 160, upright) and SIDE.JPG (stored 160 x 240 on its side, orientation 6: shown 240 x 160)"""
    im = jpg2pdf.upright(240, 160)
    im.save(os.path.join(d, "WIDE.JPG"), quality=85)
    im.transpose(jpg2pdf.STORE[6]).save(os.path.join(d, "SIDE.JPG"), quality=85, exif=jpg2pdf.exif_with(6))


def run(work, machine):
    bad = []
    r = speed.Rig(os.path.join(work, machine.replace(":", "_")), machine, display=os.environ.get("XDISPLAY", ":97"))
    try:
        d = os.path.join(r.hd, "EPDF")
        os.makedirs(d)
        shutil.copy(os.environ.get("EPDF_PRG") or os.path.join(TOP, "binary", "EPDF.PRG"), os.path.join(d, "EPDF.PRG"))
        photos(r.hd)
        make_pdf(os.path.join(r.hd, "ONE.PDF"), book(3))
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        r.write("EPDF/epdf.inf", "NATFEATS=1\n")
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\WIDE.JPG C:\\ONE.PDF C:\\SIDE.JPG\n")
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG", ready="EPDF started", boot=600)
        for f in ("WIDE.JPG", "ONE.PDF", "SIDE.JPG"):   # (a photo's window under the photo's name)
            if not wait(r, "EPDF opened %s" % f, 300):
                bad.append("%s not opened: %s" % (f, lines(r, "opened") + lines(r, "photo")))
        ph = lines(r, "photo")
        if len(ph) != 2 or any("failed" in p for p in ph) or not ph[0].endswith("photo1.pdf") or \
                not ph[1].endswith("photo2.pdf"):
            bad.append("photo lines: %s" % ph)
        time.sleep(5)
        r.still()
        r.shot("three")
        made = [f.lower() for f in os.listdir(d)]
        for f in ("photo1.pdf", "photo2.pdf"):
            if f not in made:
                bad.append("%s not beside EPDF while open: %s" % (f, made))
        # ^U: the front (the last opened, SIDE.JPG) closed, its page's PDF removed
        a = len(r.console())
        r.key("ctrl+u")
        if not wait(r, "EPDF window-closed", 60, a):
            bad.append("^U: no window closed")
        time.sleep(3)
        made = [f.lower() for f in os.listdir(d)]
        if "photo2.pdf" in made:
            bad.append("photo2.pdf kept after its window closed")
        if "photo1.pdf" not in made:
            bad.append("photo1.pdf removed while its window is open")
        r.key("ctrl+u")
        time.sleep(3)
        r.key("ctrl+u")
        if not wait(r, "EPDF quit out of the AES", 120):
            bad.append("the last ^U: not out of the AES")
        time.sleep(3)
        made = [f.lower() for f in os.listdir(d)]
        if any(f.startswith("photo") for f in made):
            bad.append("photos' PDFs kept at the end: %s" % made)
        for root, _, files in os.walk(r.hd):
            if any(f.lower() == "crash.log" for f in files):
                bad.append("a CRASH.LOG in %s" % os.path.relpath(root, r.hd))
        for ln in ph + lines(r, "window-"):
            print("  " + ln)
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
