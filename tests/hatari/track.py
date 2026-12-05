#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""A click on the window's scroll bar moves one screen (4 Dec 2026: on EmuTOS
a click below the slider moved two, the AES's repeats with no delay; common's
gem_emu.c drops them), on common's speed rig:

    track.py WORK [MACHINE...]        (default: ST:mono Falcon:16)

A book of 30 pages through LAUNCH.PRG, read whole. From the top, a click
below the slider (held 80 ms, a person's click) must give Shift+Down's
screen; from the end (Shift+Clr/Home), a click above it Shift+Up's.
Then a held arrow (5 Dec 2026: gem_emu.c dropped every repeat of a held
arrow in a program waiting with MU_BUTTON, TOS giving mbutton 0 with a
message event; EPDF's loop waits so): a click on the down arrow (80 ms)
must give Down's line, three separate short clicks on it (5 Dec 2026: a
click on the same arrow soon after one could be dropped in a program with
a timer) Down's three lines, and from the top the arrow held 1.5 s (about 650 ms
of the emulator's) must move further than Down twice.
AERA_TOS=emutos runs it on EmuTOS, where the fault was. EPDF_PRG names another EPDF.PRG (2.56's fails on EmuTOS).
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
from prepared import differ, park  # noqa: E402
import importlib.util  # noqa: E402
import natfeats  # noqa: E402 (NATFEATS=1 in the programs' INFs)
_spec = importlib.util.spec_from_file_location("aera_speed", os.path.join(TOP, "common", "tests", "speed", "speed.py"))
speed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(speed)

SAME = 50	# pixels a shot may differ by (the pointer's trail)


def press(r, x, y, ms):
    """the button held ms on (x, y) of the screen"""
    g = dict(l.split("=") for l in r.xdo("getwindowgeometry", "--shell", r.win()).split())
    r.xdo("mousemove", str(int(g["X"]) + x), str(int(g["Y"]) + y))
    time.sleep(0.4)
    r.xdo("mousedown", "1")
    time.sleep(ms / 1000.0)
    r.xdo("mouseup", "1")


def settle(r, name):
    time.sleep(3)
    park(r)
    r.still()
    return r.shot(name)


def run(work, machine):
    r = speed.Rig(os.path.join(work, machine.replace(":", "_")), machine, display=os.environ.get("XDISPLAY", ":91"))
    bad = []
    try:
        os.makedirs(os.path.join(r.hd, "EPDF"), exist_ok=True)
        shutil.copy(os.environ.get("EPDF_PRG", os.path.join(TOP, "binary", "EPDF.PRG")),
                    os.path.join(r.hd, "EPDF", "EPDF.PRG"))
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        make_pdf(os.path.join(r.hd, "BOOK.PDF"), book(30))
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\BOOK.PDF\n")
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG", ready="EPDF started")
        end = time.time() + 300		# the book read: no progress row in the shots
        while time.time() < end and r.console().count("EPDF page ") < 30:
            time.sleep(1)
        g = dict(l.split("=") for l in r.xdo("getwindowgeometry", "--shell", r.win()).split())
        w, h = int(g["WIDTH"]), int(g["HEIGHT"])
        bar_x = w - 10			# the right bar, below and above its slider
        below = h - 70
        top = settle(r, "top")
        r.key("shift+Down")
        keyed = settle(r, "shift-down")
        if differ(top, keyed) < 2000:
            bad.append("Shift+Down didn't move the text")
        r.key("shift+Up")
        if differ(top, settle(r, "shift-up")) > SAME:
            bad.append("Shift+Up didn't bring the top back")
        press(r, bar_x, below, 80)
        clicked = settle(r, "below")
        n = differ(keyed, clicked)
        if n > SAME:
            bad.append("a click below the slider isn't Shift+Down's screen (%d pixels differ)" % n)
        # from the end (Shift+Clr/Home: the slider at the bar's foot), a click above it
        r.key("shift+Home")
        settle(r, "end")
        r.key("shift+Up")
        keyed = settle(r, "end-shift-up")
        r.key("shift+Home")
        settle(r, "end-again")
        press(r, bar_x, h // 2, 80)
        n = differ(keyed, settle(r, "above"))
        if n > SAME:
            bad.append("a click above the slider isn't Shift+Up's screen (%d pixels differ)" % n)
        # the down arrow, above the sizer at the bar's foot: a click is Down's line, a hold repeats
        arrow_y = h - 28
        r.key("Home")
        top = settle(r, "arrow-top")
        r.key("Down")
        line1 = settle(r, "down1")
        r.key("Down")
        line2 = settle(r, "down2")
        r.key("Down")
        line3 = settle(r, "down3")
        r.key("Home")
        settle(r, "arrow-top-again")
        press(r, bar_x, arrow_y, 80)
        n = differ(line1, settle(r, "arrow-click"))
        if n > SAME:
            bad.append("a click on the down arrow isn't Down's line (%d pixels differ)" % n)
        r.key("Home")
        settle(r, "arrow-top-clicks")
        for i in range(3):          # each press 0.4 s after the pointer's move: about 0.5 s apart
            press(r, bar_x, arrow_y, 80)
        n = differ(line3, settle(r, "arrow-clicks"))
        if n > SAME:
            bad.append("three clicks on the down arrow aren't Down's three lines (%d pixels differ)" % n)
        r.key("Home")
        settle(r, "arrow-top-held")
        press(r, bar_x, arrow_y, 1500)
        held = settle(r, "arrow-held")
        moved = [differ(s, held) for s in (top, line1, line2)]  # (and not 0, 1 or 2 lines)
        if min(moved) <= SAME:
            bad.append("the down arrow held 1.5 s moved two lines or fewer (%s pixels from 0, 1 and 2 lines)" % moved)
        print("%s: %s" % (r.describe(), "ok" if not bad else "; ".join(bad)))
    finally:
        r.stop()
    return bad


def main():
    work = sys.argv[1] if len(sys.argv) > 1 else "/tmp/track"
    machines = sys.argv[2:] or ["ST:mono", "Falcon:16"]
    subprocess.run(["make", "-C", TOP, "binary/EPDF.PRG", "binary/LAUNCH.PRG"], check=True,
                   stdout=subprocess.DEVNULL)
    bad = []
    for m in machines:
        bad += ["%s: %s" % (m, b) for b in run(work, m)]
    for b in bad:
        print("FAIL", b)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
