#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""EPDF's speed rig (the guidelines' Speed), on the family's
common/tests/speed/speed.py:

    speed.py WORK [MACHINE...]        (default: ST:mono ST:med Falcon-4:16)

The hub's switches, from the environment: AERA_WITH_NVDI=1 (NVDI),
EPDF_PROF_PRG (another profiled build), EPDF_FONT ("name,size" into
EPDF.INF), EPDF_DOC (a corpus case's name: the rows on it, docs/CORPUS.md),
XDISPLAY (the display). A run with EPDF_FONT compares the
menu bar with the one a system-font run left in the same WORK
(WORK/menubar-MACHINE.png): run that one first.

EPDF.PRG built with -DAES_PROFILE=20 (make speed-test builds it into
build/aprof) starts on a 30-page book made here (pdfgen.py), through
LAUNCH.PRG as a desktop would start it with a file. Each action's
longest stretch between event calls is checked against the guidelines'
time. The first scrolls come while the pages are still being read in the
background: what a key waits for then is the page reading stopping.
"""
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from pdfgen import make_pdf, book  # noqa: E402

# common's speed.py by its path: this file has its name
import importlib.util  # noqa: E402
import natfeats  # noqa: E402 (NATFEATS=1 in the programs' INFs)
_spec = importlib.util.spec_from_file_location("aera_speed", os.path.join(TOP, "common", "tests", "speed", "speed.py"))
speed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(speed)


# EPDF_DOC=NAME: the rows on a corpus case (tools/corpus.json, build/pdfs;
# the family's 1.7, docs/CORPUS.md) in place of the 30-page book: the pairs
# name it in their report
DOC = os.environ.get("EPDF_DOC")


def corpus_pdf(name):
    p = os.path.join(TOP, "build", "pdfs", name + ".pdf")
    if not os.path.exists(p):
        subprocess.run([sys.executable, os.path.join(TOP, "tools", "fetch-corpus.py")], check=True)
    if not os.path.exists(p):
        sys.exit("speed: no corpus case %s (tools/corpus.json)" % name)
    return p


def mouse(r, x, y, what):
    """the mouse to (x, y) in the Atari's screen, then xdotool's what"""
    g = dict(l.split("=") for l in r.xdo("getwindowgeometry", "--shell", r.win()).split())
    r.xdo("mousemove", str(int(g["X"]) + x), str(int(g["Y"]) + y))
    time.sleep(0.4)
    r.xdo(*what.split())


def differ(a, b):
    """pixels that differ between two shots"""
    c = subprocess.run(["compare", "-metric", "AE", a, b, "null:"], capture_output=True, text=True)
    try:
        return int(float(c.stderr.split()[0]))
    except (ValueError, IndexError):
        return -1


def held_press(r, what, x, y, mods=()):
    """5.8 by its pixels (the hub, 1 Nov 2026): a press held still for a
    second shows what it draws before the release. TOS's AES holds
    BEG_UPDATE back while the button is held still, and AESGAP can't see
    that wait (it is inside an AES call), so the shot is the check: held
    the same as after the release, and not the same as before the press.
    Gives (what, pixels held against after, before against after)"""
    g = dict(l.split("=") for l in r.xdo("getwindowgeometry", "--shell", r.win()).split())
    r.xdo("mousemove", str(int(g["X"]) + x), str(int(g["Y"]) + y))
    time.sleep(1)
    tag = re.sub(r"[^a-z0-9]+", "-", what.lower()).strip("-")
    before = shutil.copy(r.shot("held-before"), os.path.join(r.shots, "held-%s-0-before.png" % tag))
    for m in mods:
        r.xdo("keydown", m)
    r.xdo("mousedown", "1")
    time.sleep(1)
    held = shutil.copy(r.shot("held-held"), os.path.join(r.shots, "held-%s-1-held.png" % tag))
    r.xdo("mouseup", "1")
    for m in mods:
        r.xdo("keyup", m)
    time.sleep(1)
    r.still()
    after = shutil.copy(r.shot("held-after"), os.path.join(r.shots, "held-%s-2-after.png" % tag))
    return what, differ(held, after), differ(before, after)


# a menu command's screen changes by more than the pointer does (16 x 16,
# where it was and where it is: a missed menu changed the screen by that,
# and passed, the hub's Courier run, 1 Nov 2026)
MENU_CHANGED = 2000


def menu_bar(r, shot, font):
    """the menu bar of a shot (its top 19 rows) kept as WORK/menubar-MACHINE
    for the system font; with EPDF_FONT, the pixels it differs from that
    one by (the bar is the AES's, in the system font, whatever the
    document's font: Courier 14 laid it out with its own cell, the hub, 1
    Nov 2026), None when there is no system-font run in WORK to compare"""
    ref = os.path.join(os.path.dirname(r.work), "menubar-%s.png" % os.path.basename(r.work))
    bar = os.path.join(r.shots, "menubar.png")
    subprocess.run(["convert", shot, "-crop", "640x19+0+0", "+repage", bar], check=True)
    if not font:
        shutil.copy(bar, ref)
        return 0
    return differ(bar, ref) if os.path.exists(ref) else None


skipped = []           # the steps not run, said in the summary (guideline 1.2)


def menu_act(r, what, budget, title_x, row_y):
    """a menu command as an action; gives (what, pixels the screen changed
    by): under MENU_CHANGED is a menu that didn't open or a click that
    missed its item"""
    tag = re.sub(r"[^a-z0-9]+", "-", what.lower()).strip("-")
    before = r.shot("menu-before-" + tag)
    r.act(what, budget, lambda: r.menu(title_x, row_y))
    return what, differ(before, os.path.join(r.shots, "%02d-%s.png" % (r.n, tag)))


def run(work, machine):
    # the hub's runs (switches, from the environment): AERA_WITH_NVDI=1
    # boots NVDI; EPDF_PROF_PRG another profiled build (0.3's, to compare);
    # EPDF_FONT a font in EPDF.INF ("Courier 10 Pitch,14"); EPDF_STRIP=1
    # View > Page strip on; XDISPLAY the display
    r = speed.Rig(os.path.join(work, machine.replace(":", "_")), machine,
                  nvdi=os.environ.get("AERA_WITH_NVDI") == "1", display=os.environ.get("XDISPLAY", ":91"))
    try:
        prg = os.environ.get("EPDF_PROF_PRG") or os.path.join(TOP, "build", "aprof", "EPDF.PRG")
        os.makedirs(os.path.join(r.hd, "EPDF"), exist_ok=True)
        shutil.copy(prg, os.path.join(r.hd, "EPDF", "EPDF.PRG"))
        inf = ("FONT=%s\n" % os.environ["EPDF_FONT"] if os.environ.get("EPDF_FONT") else "") + \
              ("PAGESTRIP=1\n" if os.environ.get("EPDF_STRIP") == "1" else "")
        if inf:
            r.write("EPDF/EPDF.INF", inf)
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        if DOC:
            shutil.copy(corpus_pdf(DOC), os.path.join(r.hd, "BOOK.PDF"))
        else:
            make_pdf(os.path.join(r.hd, "BOOK.PDF"), book(30))
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\BOOK.PDF\n")
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG")
        # the start is AESSTART and the stretches until the window is first
        # drawn: after that the screen keeps changing as the pages are read
        # (the info line), which the family's rig would count as the start too
        for _ in range(60):
            if "EPDF opened" in r.console():
                break
            time.sleep(1)
        con = r.console()
        # every wait fails the run when it times out (the hub, 13 Nov 2026:
        # EFTP's row had timed the wrong folder since 1.76)
        waits = []
        if "EPDF opened" not in con:
            waits.append("the book wasn't opened within 60 s")
        s = con.find("EPDF started")
        # (the document opens in the reader's slices since 0.5: the start
        # is until its window is drawn, after "opened")
        o = con.find("EPDF opened", s)
        d = con.find("EPDF drawn", o if o >= 0 else s)
        if s >= 0 and d >= 0:
            r.start_end = len(con[:d].encode("utf-8", "replace"))
        # the progress row (decided 2 Nov 2026) as the book begins to be read
        # (half a second after it opens): a shot of it as soon as it shows,
        # for the eye (under NVDI, a GDOS font: the hub's)
        for _ in range(30):
            if "EPDF progress shown" in r.console():
                break
            time.sleep(0.1)
        time.sleep(0.3)                                     # (the row is drawn in the turn after)
        row = shutil.copy(r.shot("progress"), os.path.join(r.shots, "progress-row.png"))
        con = r.console()
        row_shown = ("in the shot" if "EPDF progress shown" in con and "EPDF progress gone" not in con else
                     "came and went before the shot (the book read)" if "EPDF progress shown" in con else "not shown within 3 s")
        r.act("a line scrolled, pages being read", speed.LINE, lambda: r.key("Down"))
        first = os.path.join(r.shots, "01-a-line-scrolled-pages-being-read.png")
        r.act("a page scrolled, pages being read", speed.PAGE, lambda: r.key("shift+Down"))
        r.act("next page", speed.WINDOW, lambda: r.key("ctrl+Right"))
        # the reading done: the book's 30 pages each logged ("EPDF page N")
        for _ in range(600):
            if r.console().count("EPDF page ") >= 30:
                break
            time.sleep(1)
        else:
            waits.append("the book's 30 pages weren't read within 600 s")
        r.act("a line scrolled", speed.LINE, lambda: r.key("Down"))
        r.act("a line scrolled up", speed.LINE, lambda: r.key("Up"))
        r.act("a page scrolled", speed.PAGE, lambda: r.key("shift+Down"))
        r.act("the last page", speed.WINDOW, lambda: r.key("shift+ctrl+Home"))
        r.act("the start", speed.WINDOW, lambda: r.key("Home"))
        # each row opens what it says: the window changed (the last page's
        # key had gone nowhere on TOS 4.04 and EmuTOS until 2.14, its row
        # timing nothing)
        for a, b, what in (("02-a-page-scrolled-pages-being-read", "03-next-page", "next page"),
                           ("06-a-page-scrolled", "07-the-last-page", "the last page"),
                           ("07-the-last-page", "08-the-start", "the start")):
            if differ(os.path.join(r.shots, a + ".png"), os.path.join(r.shots, b + ".png")) <= 0:
                waits.append("%s: the window didn't change" % what)
        # 5.8: the selection's first cell on the press, nothing more on the
        # release where it was; a double click's word on its second release
        r.act("a press in the text", speed.KEY, lambda: mouse(r, 200, 160, "mousedown 1"))
        r.act("its release", speed.KEY, lambda: r.xdo("mouseup", "1"))
        r.act("a double click: the word", speed.KEY, lambda: mouse(r, 200, 160, "click --repeat 2 --delay 60 1"))
        # the presses that draw, each held still a second (5.8): Shift's
        # taking the word's selection on two rows, and a press taking it off
        held = [held_press(r, "Shift+press: the selection taken on", 200, 192, ("shift",)),
                held_press(r, "a press: the selection off", 200, 160)]
        r.act("Select all", speed.KEY, lambda: r.key("ctrl+a"))
        r.act("Copy", speed.KEY, lambda: r.key("ctrl+c"), job=True)    # its turns: a sliced job (2.2)
        # the menu bar's titles, 8 pixels a character from x 16: " EPDF "
        # 16-63, " File " 64-111, " Edit " 112-159, " View " 160-207; the
        # items 16 pixels a row from y 20. x 150 was Edit's title (its
        # separator clicked: the row measured nothing, and a menu left so
        # took the About box's click on TOS 4 with NVDI, the hub, 1 Nov)
        menus = [menu_act(r, "View > The page's lines", speed.WINDOW, 184, 28),
                 menu_act(r, "About box", r.about, 36, 28)]
        r.act("About box closed", speed.WINDOW, lambda: r.key("Escape"))
        # Options > Settings... (^,): epdfui.ovl's since 12 Dec 2026, loaded by
        # the first opening, the second from memory (the hub's condition: no
        # slower than 2.60's beyond a tick)
        for n in ("Settings", "Settings again"):
            r.act(n, speed.WINDOW, lambda: r.key("ctrl+comma"))
            r.act(n + " closed", speed.WINDOW, lambda: r.key("Escape"))
        if DOC:
            print("the document: the corpus's %s" % DOC)
        bad = r.report()
        for w in waits:
            print("  FAILED: %s" % w)
        bad |= bool(waits)
        if "EPDF ovl-failed" in r.console():
            # (an overlay refused: another build's beside EPDF_PROF_PRG, so its rows timed an alert;
            # EPDF_PRG=that build's binary/EPDF.PRG gives it its own, natfeats.overlays)
            print("  FAILED: %s" % [l for l in r.console().splitlines() if "ovl-failed" in l][:2])
            bad = True
        print("\nthe status bar's job as the pages were read: %s  (%s)" % (row_shown, row))
        print("\nheld still a second (5.8): pixels held against after the release, before against after")
        for what, ha, ba in held:
            ok = ha == 0 and ba > 0
            print("  %-40s %6d %6d  %s" % (what, ha, ba, "ok" if ok else "NOT SHOWN WHILE HELD"))
            bad |= not ok
        for what, px in menus:
            if px < MENU_CHANGED:
                print("  %-40s the screen changed by %d pixels: the menu or its item missed" % (what, px))
                bad = 1
        font = os.environ.get("EPDF_FONT")
        bar = menu_bar(r, first, font)
        if font:
            if bar is None:
                # (guideline 1.2: a step not run is said so, never a pass)
                print("  the menu bar with %s: SKIPPED: no system-font run in this WORK to compare with" % font)
                skipped.append("menu bar")
            else:
                print("  the menu bar with %s against the system font's: %d pixels differ  %s"
                      % (font, bar, "ok" if bar == 0 else "NOT THE SAME"))
                bad |= bar != 0
        return bad, row_shown
    finally:
        r.stop()


def bar_shot(work, machine):
    """the status bar's job and its line, for the eye, where the 30 pages
    were read before the shot (a fast machine, NVDI: the hub's): EPDF
    started again on a book of 400 pages, the shot as soon as the job
    shows; gives what it found"""
    r = speed.Rig(os.path.join(work, machine.replace(":", "_") + "-bar"), machine,
                  nvdi=os.environ.get("AERA_WITH_NVDI") == "1", display=os.environ.get("XDISPLAY", ":91"))
    try:
        prg = os.environ.get("EPDF_PROF_PRG") or os.path.join(TOP, "build", "aprof", "EPDF.PRG")
        os.makedirs(os.path.join(r.hd, "EPDF"), exist_ok=True)
        shutil.copy(prg, os.path.join(r.hd, "EPDF", "EPDF.PRG"))
        inf = ("FONT=%s\n" % os.environ["EPDF_FONT"] if os.environ.get("EPDF_FONT") else "") + \
              ("PAGESTRIP=1\n" if os.environ.get("EPDF_STRIP") == "1" else "")
        if inf:
            r.write("EPDF/EPDF.INF", inf)
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        make_pdf(os.path.join(r.hd, "LONG.PDF"), book(400))
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\LONG.PDF\n")
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG")
        for _ in range(600):
            if "EPDF progress shown" in r.console():
                break
            time.sleep(0.1)
        time.sleep(0.3)                                     # (drawn in its turn)
        shot = shutil.copy(r.shot("bar"), os.path.join(r.shots, "status-bar-job.png"))
        con = r.console()
        found = ("in the shot" if "EPDF progress shown" in con and "EPDF progress gone" not in con else
                 "came and went before the shot" if "EPDF progress shown" in con else "not shown within 60 s")
        return found, shot
    finally:
        r.stop()


def main(argv):
    if not argv:
        sys.exit(__doc__)
    work, machines = argv[0], argv[1:] or ["ST:mono", "ST:med", "Falcon-4:16"]
    bad = 0
    for m in machines:
        b, row = run(work, m)
        bad |= b
        if row != "in the shot":
            print("the status bar's job on a book of 400 pages: %s  (%s)" % bar_shot(work, m))
    print("speed: %s%s" % ("FAILED" if bad else "passed", ", %d skipped (%s)" % (len(skipped), ", ".join(skipped))
                                                         if skipped else ""))
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
