#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""Page editing (decided 29 Nov 2026), on common's speed rig:

    pagedit.py WORK [MACHINE...]        (default: ST:mono and the reference configuration, erz.py)

A book of 5 pages made here (pdfgen) is opened from C:\\, a second of 2
pages beside it. Checked, each file with qpdf --check and pdftotext:
- Page > Delete page with page 1 in view: an edit ("edit delete page"),
  the edit file opened under the book's name; ^S saves it over C:\\BOOK.PDF
  ("saved"): 4 pages, the book's 2-5;
- File > Insert PDF... (the AES's selector, INS.PDF): its 2 pages after the
  page in view; Shift+^S, the family's save dialog, "OUT": C:\\OUT.PDF of 6
  pages, the book's 2, INS's 1-2, the book's 3-5; C:\\BOOK.PDF as it was;
- the strip: a click on page 1's cell and Control+click on page 2's (both
  selected, the grid shown), Del: those pages gone ("edit delete pages");
- ^Q with changes: "Save the changes to OUT.PDF?"; Esc (Cancel) keeps EPDF
  running; ^Q and Return (Save) saves and quits; C:\\OUT.PDF has 4 pages;
- ^S whose copy can't be made (a folder in its way): an alert, the file
  byte for byte as it was, the changes still to save;
- no edit1.pdf or edit2.pdf left beside EPDF.PRG after the quit.
"""
import os
import re
import shutil
import stat
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import erz  # noqa: E402
from pdfgen import make_pdf, book  # noqa: E402
import importlib.util  # noqa: E402
import natfeats  # noqa: E402
_spec = importlib.util.spec_from_file_location("aera_speed", os.path.join(TOP, "common", "tests", "speed", "speed.py"))
speed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(speed)

FILE_X, INSERT_Y = 88, 44       # File, its second row
PAGE_X, DELETE_Y = 232, 124     # Page, its seventh row (after the four moves and two lines)
STRIP_X, CELL1_Y, CELL2_Y = 60, 110, 260    # the page strip's first two cells


def wait(r, what, count=1, most=90):
    end = time.time() + most
    while time.time() < end and r.console().count(what) < count:
        time.sleep(0.5)
    return r.console().count(what) >= count


def pages_text(f):
    """each page's first words (pdfgen's books start each page differently)"""
    n = int(re.search(rb"Pages:\s+(\d+)", subprocess.run(["pdfinfo", f], capture_output=True).stdout).group(1))
    out = []
    for p in range(1, n + 1):
        t = subprocess.run(["pdftotext", "-q", "-f", str(p), "-l", str(p), f, "-"], capture_output=True).stdout
        out.append(" ".join(t.decode("latin-1").split()[:6]))
    return out


def qok(f):
    r = subprocess.run(["qpdf", "--check", f], capture_output=True, text=True)
    return r.returncode == 0


def run(work, machine):
    r = speed.Rig(os.path.join(work, machine.replace(":", "_")), machine, display=os.environ.get("XDISPLAY", ":95"))
    bad = []
    try:
        os.makedirs(os.path.join(r.hd, "EPDF"), exist_ok=True)
        shutil.copy(os.path.join(TOP, "binary", "EPDF.PRG"), os.path.join(r.hd, "EPDF", "EPDF.PRG"))
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        bk, ins = os.path.join(r.hd, "BOOK.PDF"), os.path.join(r.hd, "INS.PDF")
        make_pdf(bk, book(5, lines=20))
        make_pdf(ins, book(9, lines=20)[7:])
        orig = pages_text(bk)
        ins_t = pages_text(ins)
        r.write("EPDF/epdf.inf", "PAGESTRIP=1\n")
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\BOOK.PDF\n")
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG", ready="EPDF started")
        wait(r, "EPDF page ", 5, 180)
        time.sleep(2)
        # Delete page, page 1 in view
        r.menu(PAGE_X, DELETE_Y)
        if not wait(r, "edit delete page", 1, 30):
            r.shot("no-delete")
            bad.append("Page > Delete page made no edit")
            raise RuntimeError
        wait(r, "opened", 2, 180)
        time.sleep(2)
        r.shot("deleted")
        r.key("ctrl+s")
        if not wait(r, "saved", 1, 120):
            bad.append("^S didn't save")
        time.sleep(2)
        got = pages_text(bk)
        if got != orig[1:]:
            bad.append("BOOK.PDF after Delete page and ^S: %r" % got)
        if not qok(bk):
            bad.append("BOOK.PDF fails qpdf --check")
        before = open(bk, "rb").read()
        # Insert PDF... after the page in view (the book's page 2, now its first)
        wait(r, "EPDF page ", 9, 120)
        r.menu(FILE_X, INSERT_Y)
        time.sleep(4)
        r.key("Escape")
        r.type("INS.PDF")
        r.key("Return")
        if not wait(r, "edit insert", 1, 60):
            r.shot("no-insert")
            bad.append("Insert PDF... made no edit")
            raise RuntimeError
        wait(r, "opened", 3, 180)
        time.sleep(3)
        r.key("shift+ctrl+s")
        if not wait(r, "EPDF geom", 1, 30):
            bad.append("Save as... didn't open the family's dialog")
            raise RuntimeError
        time.sleep(2)
        r.key("Escape")
        r.type("OUT")
        r.key("Return")
        if not wait(r, "saved", 2, 120):
            bad.append("Save as... didn't save")
        time.sleep(2)
        out = os.path.join(r.hd, "OUT.PDF")
        want = [orig[1]] + ins_t + orig[2:]
        if not os.path.exists(out):
            bad.append("C:\\OUT.PDF not written: %s" % sorted(os.listdir(r.hd)))
        else:
            got = pages_text(out)
            if got != want:
                bad.append("OUT.PDF: %r, not %r" % (got, want))
            if not qok(out):
                bad.append("OUT.PDF fails qpdf --check")
        if open(bk, "rb").read() != before:
            bad.append("Save as... changed BOOK.PDF")
        # the strip: a click on page 1's cell, Control+click on page 2's: both
        # selected, the grid; Del takes them
        wait(r, "EPDF page ", 15, 120)
        time.sleep(3)
        r.click(STRIP_X, CELL1_Y)
        time.sleep(2)
        r.xdo("keydown", "Control_L")
        r.click(STRIP_X, CELL2_Y)
        time.sleep(2)
        r.xdo("keyup", "Control_L")
        time.sleep(4)
        r.shot("grid")
        if "strip-ctrl-click 2" not in r.console():
            bad.append("no Control+click on the strip's second cell")
        r.key("Delete")
        if not wait(r, "edit delete pages", 1, 30):
            bad.append("Del with two pages selected made no edit")
        wait(r, "opened", 6, 180)
        time.sleep(2)
        r.key("ctrl+q")
        time.sleep(3)
        r.shot("ask")
        if "save-ask" in r.console():
            bad.append("asked before the alert was answered?")
        r.key("Escape")
        if not wait(r, "save-ask cancel", 1, 30):
            bad.append("Esc on the alert wasn't Cancel")
        time.sleep(2)
        if "EPDF quit" in r.console():
            bad.append("Cancel quit all the same")
        # a save that fails before the rename (its copy can't be made: a
        # folder where OUT.PD$ would go): an alert, OUT.PDF byte for byte as
        # it was (the rig runs as root on the host: read-only files are no test)
        blocker = os.path.join(r.hd, "OUT.PD$")
        os.makedirs(blocker, exist_ok=True)
        was = open(out, "rb").read()
        r.key("ctrl+s")
        wait(r, "save over", 1, 30)
        if not wait(r, "edit-failed", 1, 60):
            bad.append("a save whose copy couldn't be made didn't fail")
        time.sleep(3)
        r.shot("failed")
        r.key("Return")                 # (the alert that it couldn't be saved)
        time.sleep(3)
        if open(out, "rb").read() != was:
            bad.append("a failed save changed OUT.PDF")
        shutil.rmtree(blocker, ignore_errors=True)
        r.key("ctrl+q")
        time.sleep(3)
        r.key("Return")                 # Save
        if not wait(r, "save-ask save", 1, 30):
            bad.append("Return on the alert wasn't Save")
        wait(r, "EPDF quit out of the AES", 1, 120)
        time.sleep(2)
        if os.path.exists(out):
            got = pages_text(out)
            if got != want[2:]:
                bad.append("OUT.PDF after Save at the quit: %r, not %r" % (got, want[2:]))
        left = [f for f in os.listdir(os.path.join(r.hd, "EPDF")) if f.lower().startswith("edit")]
        if left:
            bad.append("edit files left: %s" % left)
    except RuntimeError:
        pass
    finally:
        print("%s: %s  (%s)" % (r.describe(), "ok" if not bad else "; ".join(bad), r.shots))
        r.stop()
    return bad


def main(argv):
    if not argv:
        sys.exit(__doc__)
    work = os.path.abspath(argv[0])
    bad = []
    erz.setup()
    for m in argv[1:] or ["ST:mono", erz.MACHINE]:
        bad += run(work, m)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
