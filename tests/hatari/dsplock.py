#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""A JPEG on a Falcon with the DSP held by another program (common c525e8f2:
Dsp_Lock's 16-bit answer was read as a long, so a refusal looked free and
a picture's DSP JPEG reset the DSP that program held):

    dsplock.py WORK [MACHINE...]        (default: Falcon-4:16)

Each machine boots twice with a photo made here from scratch (Pillow:
coloured bands and noise, 560 x 400) on EPDF's command line: once as it
is, once with C:\\AUTO\\DSPHOLD.PRG, made here, which takes the DSP with
Dsp_Lock and stays resident without giving it back. Both show the photo
(its "picture-what" line) and no CRASH.LOG; the held boot's photo is
decoded by the 68030 (slower than the DSP's by at least a half: both
times are printed) and its screen is the free boot's: under 2 % of the
screen's blocks of 8 x 8 differ by more than 24 of 255 (the noise is
dithered apart pixel by pixel). The held boot's longest stretch between
two turns (picture-what's "most") is under 150 ms.
"""
import os
import random
import re
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(TOP, "common", "tools"))
import importlib.util  # noqa: E402
import natfeats  # noqa: E402
from machines import write_prg  # noqa: E402
_spec = importlib.util.spec_from_file_location("aera_speed", os.path.join(TOP, "common", "tests", "speed", "speed.py"))
speed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(speed)

MOST_MS = 150                   # the held boot's longest stretch, Falcon-4

# move.w #104,-(sp); trap #14; addq.l #2,sp      Dsp_Lock
# clr.w -(sp); move.l #256+20,-(sp); move.w #49,-(sp); trap #1   Ptermres
DSPHOLD = bytes.fromhex("3f3c0068" "4e4e" "548f" "4267" "2f3c00000114" "3f3c0031" "4e41")


def wait(r, what, most, after=0):
    end = time.time() + most
    while time.time() < end and what not in r.console()[after:]:
        time.sleep(1)
    return what in r.console()[after:]


def photo(path):
    from PIL import Image
    rnd = random.Random(7)
    w, h = 560, 400
    im = Image.new("RGB", (w, h))
    px = im.load()
    for y in range(h):
        for x in range(w):
            b = (x // 70 + y // 100) % 4
            base = ((200, 40, 40), (40, 160, 60), (40, 60, 200), (220, 200, 60))[b]
            n = rnd.randint(-40, 40)
            px[x, y] = tuple(max(0, min(255, c + n)) for c in base)
    im.save(path, quality=90)


def boot(work, machine, held):
    r = speed.Rig(os.path.join(work, machine.replace(":", "_") + ("-held" if held else "-free")), machine,
                  display=os.environ.get("XDISPLAY", ":97"))
    out = {"ms": None, "most": None, "bad": [], "shot": None, "r": r}
    try:
        d = os.path.join(r.hd, "EPDF")
        os.makedirs(d)
        shutil.copy(os.environ.get("EPDF_PRG") or os.path.join(TOP, "binary", "EPDF.PRG"), os.path.join(d, "EPDF.PRG"))
        photo(os.path.join(r.hd, "BANDS.JPG"))
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        r.write("EPDF/epdf.inf", "NATFEATS=1\n")
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\BANDS.JPG\n")
        if held:
            write_prg(os.path.join(r.hd, "AUTO", "DSPHOLD.PRG"), DSPHOLD)
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG", ready="EPDF started", boot=600)
        if not wait(r, "EPDF opened BANDS.JPG", 300):
            out["bad"].append("BANDS.JPG not opened")
        if not wait(r, "EPDF picture-what", 600):
            out["bad"].append("no picture-what line")
        else:
            ln = [x for x in r.console().splitlines() if x.startswith("EPDF picture-what")][0]
            m = re.search(r" in (\d+) ms", ln)
            out["ms"] = int(m.group(1)) if m else None
            m = re.search(r" most (\d+)", ln)
            out["most"] = int(m.group(1)) if m else None
            print("  %s: %s" % ("held" if held else "free", ln.strip()))
        time.sleep(3)
        r.still()
        out["shot"] = r.shot("photo")
        r.key("ctrl+u")
        if not wait(r, "EPDF quit out of the AES", 120):
            out["bad"].append("^U: not out of the AES")
        time.sleep(2)
        for root, _, files in os.walk(r.hd):
            if any(f.lower() == "crash.log" for f in files):
                out["bad"].append("a CRASH.LOG in %s" % os.path.relpath(root, r.hd))
    finally:
        r.stop()
    return out


def differ(a, b):
    from PIL import Image, ImageChops
    ia, ib = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    if ia.size != ib.size:
        return 1.0
    # the noise is dithered differently pixel by pixel (the two decoders round
    # apart): compared in blocks of 8 x 8, a block differing past 24 of 255
    w, h = ia.size[0] // 8, ia.size[1] // 8
    da = ImageChops.difference(ia.resize((w, h), Image.BOX), ib.resize((w, h), Image.BOX)).convert("L")
    return sum(da.histogram()[25:]) / float(w * h)


def run(work, machine):
    free = boot(work, machine, False)
    held = boot(work, machine, True)
    bad = ["free: " + b for b in free["bad"]] + ["held: " + b for b in held["bad"]]
    if free["ms"] and held["ms"]:
        if held["ms"] < free["ms"] * 1.5:
            bad.append("held %d ms against free %d: the DSP was used while another program held it" %
                       (held["ms"], free["ms"]))
    # the 68030's TJpgDec takes a turn after each block (common c0921f98):
    # a 560-wide row of blocks had been one stretch of 945 ms on Falcon-4
    if held["most"] is not None and held["most"] >= MOST_MS:
        bad.append("held: a stretch of %d ms (under %d)" % (held["most"], MOST_MS))
    if free["shot"] and held["shot"]:
        f = differ(free["shot"], held["shot"])
        print("  screens differ in %.2f %% of blocks" % (f * 100))
        if f > 0.02:
            bad.append("the held boot's screen differs in %.1f %% of blocks" % (f * 100))
    print("%s: %s  (free %s ms, held %s ms)" % (free["r"].describe(), "; ".join(bad) if bad else "ok",
                                               free["ms"], held["ms"]))
    return bad


def main(argv):
    if not argv:
        sys.exit(__doc__)
    bad = []
    for m in argv[1:] or ("Falcon-4:16",):
        bad += run(argv[0], m)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
