#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""The Library window's folder tree (decided 13 Dec 2026: folders inside
folders, each under its parent with an arrow that opens or closes it, and
New folder..., Rename..., Move to..., Move to the Trash and dragging for
folders) on an emulated Atari, against eftpgate --library from gateway/ on
this computer (libview.py's library(): Manuals, and Reports holding two
folders):

    libtree.py WORK [MACHINE...]        (Falcon:16 ST:mono)

  - Library > Open the Library: the top level only (All documents, Recent,
    Manuals, Reports, Trash);
  - a click on Reports' arrow: its two folders listed and shown under it
    ("libwin-fold open", "libwin-tree Reports"), a shot;
  - the right button on Reports, New folder..., "Letters": Reports/Letters
    on the Pi, shown under Reports;
  - the right button on Letters, Rename..., "Notes": Reports/Notes;
  - Notes dragged onto Manuals: Manuals/Notes;
  - Manuals chosen, Right: Manuals opened, Notes under it;
  - the right button on Notes, Move to the Trash: gone from Manuals;
  - Manuals chosen, Left: closed;
  - a document of Manuals, Move to..., the first of Reports' folders: the
    document in it on the Pi (Move to... offers the whole tree), a shot;
  - the arrows only where there are sub-folders (decided 15 Dec 2026): each
    folder shown counted quietly ("libwin-peek Manuals 0", "Reports 2");
    opening a folder says so in the status line ("libwin-loading");
  - Zoo, holding 40 folders, opened: the column gets a bar, and its down
    arrow scrolls it ("libwin-fscroll"), a shot.
The network is the family's FAKESTNG and its serial bridge."""
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from pdfgen import make_pdf, book  # noqa: E402
import natfeats  # noqa: E402
import libview  # noqa: E402
import libwin  # noqa: E402

speed = libwin.speed
wait, geom, rclick, lines, last_list = libwin.wait, libwin.geom, libwin.rclick, libwin.lines, libwin.last_list


def run(work, machine):
    w = os.path.join(work, machine.replace(":", "_"))
    os.makedirs(w, exist_ok=True)
    lw = w + "-library"
    os.makedirs(lw, exist_ok=True)
    gate, port, root = libview.library(lw)
    for i in range(40):     # (after Reports by name: the rows above stay)
        os.makedirs(os.path.join(root, "Zoo", "Pen %02d" % (i + 1)), exist_ok=True)
    r = speed.Rig(w, machine, display=os.environ.get("XDISPLAY", ":97"))
    bad = []
    try:
        r.extra += r.m.network()
        os.makedirs(os.path.join(r.hd, "EPDF"))
        shutil.copy(os.path.join(TOP, "binary", "EPDF.PRG"), os.path.join(r.hd, "EPDF", "EPDF.PRG"))
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        r.write("EPDF/epdf.inf", "GATE=127.0.0.1\nLIBPORT=%d\nFOLDER=C:\n" % port)
        make_pdf(os.path.join(r.hd, "BOOK.PDF"), book(3))
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\BOOK.PDF\n")
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG", ready="EPDF started")
        wait(r, "EPDF opened BOOK", 120)
        if not wait(r, "EPDF library there", 60):
            bad.append("the Library's session wasn't opened")
            return bad
        time.sleep(2)

        r.menu(libwin.LIBRARY_X, libwin.OPEN_Y)
        if not wait(r, "EPDF libwin-list titles", 60):
            bad.append("the Library window listed nothing: %s" % lines(r, "libwin")[-4:])
            return bad
        time.sleep(2)
        g = geom(r.console())
        lx, ly, lwid, lh = g["list"]
        fx, fy, fw, fh = g["folds"]
        rowh, headh = g["row"][0], g["head"][0]

        def frow(i):
            return fy + 2 + i * rowh + rowh // 2

        def row_y(i):
            return ly + headh + i * rowh + rowh // 2

        def item(y0, k):
            """the k'th row of a pop-up opened at y0 (rows of ch + 2)"""
            return y0 + 2 + k * (rowh + 2) + 9

        def folder_ok(n):
            if not wait(r, "EPDF libwin-folder ok", 30, n):
                bad.append("folder change %d: %s" % (n, lines(r, "libwin-folder")[-2:] + lines(r, "EPDF libwin failed")[-1:]))
                return False
            time.sleep(2)
            return True

        def tree(n):
            return wait(r, "EPDF libwin-tree", 30, n)

        reports = os.path.join(root, "Reports")
        manuals = os.path.join(root, "Manuals")
        # the arrows: only Reports and Zoo hold folders
        for name, n in (("Manuals", 0), ("Reports", 2), ("Zoo", 40)):
            if not wait(r, "EPDF libwin-peek %s %d" % (name, n), 60):
                bad.append("%s not counted as %d: %s" % (name, n, lines(r, "libwin-peek")))
        time.sleep(1)
        r.still()
        r.shot("0-arrows")
        # Reports' arrow (rows: All, Recent, Manuals, Reports, Trash)
        nt = len(lines(r, "EPDF libwin-tree"))
        r.click(fx + 8, frow(3))
        if not wait(r, "EPDF libwin-fold open", 10) or not tree(nt + 1):
            bad.append("Reports didn't open: %s" % lines(r, "libwin-fold")[-1:])
            return bad
        if "EPDF libwin-loading Loading the folders in Reports..." not in r.console():
            bad.append("opening Reports said nothing: %s" % lines(r, "libwin-loading"))
        time.sleep(2)
        r.still()
        r.shot("1-reports-open")

        # New folder... in Reports: "Letters" (rows now: ..., Reports, Letters?, its two, Trash)
        rclick(r, fx + 40, frow(3))
        time.sleep(1.5)
        r.still()
        r.shot("2-folder-menu")
        r.click(fx + 60, item(frow(3), 0))
        time.sleep(2)
        r.type("Letters")
        time.sleep(0.5)
        r.key("Return")
        if folder_ok(1) and not os.path.isdir(os.path.join(reports, "Letters")):
            bad.append("New folder: no Reports/Letters (%s)" % os.listdir(reports))
        r.still()
        r.shot("3-new-folder")

        # Rename... Letters (the first of Reports' folders: Latin before Hebrew) to "Notes"
        rclick(r, fx + 40, frow(4))
        time.sleep(1.5)
        r.click(fx + 60, item(frow(4), 2))
        time.sleep(2)
        r.key("Escape")
        time.sleep(0.5)
        r.type("Notes")
        time.sleep(0.5)
        r.key("Return")
        if folder_ok(2) and not os.path.isdir(os.path.join(reports, "Notes")):
            bad.append("Rename: no Reports/Notes (%s)" % os.listdir(reports))

        # Notes dragged onto Manuals
        g2 = dict(l.split("=") for l in r.xdo("getwindowgeometry", "--shell", r.win()).split())
        ox, oy = int(g2["X"]), int(g2["Y"])
        r.xdo("mousemove", str(ox + fx + 40), str(oy + frow(4)))
        time.sleep(0.4)
        r.xdo("mousedown", "1")
        for k in range(1, 9):
            r.xdo("mousemove", str(ox + fx + 40), str(oy + frow(4) + (frow(2) - frow(4)) * k // 8))
            time.sleep(0.1)
        time.sleep(0.5)
        r.xdo("mouseup", "1")
        if folder_ok(3) and not os.path.isdir(os.path.join(manuals, "Notes")):
            bad.append("Notes dragged onto Manuals: Manuals has %s, Reports %s" % (os.listdir(manuals), os.listdir(reports)))

        # Manuals chosen, Right: opened, Notes under it
        nt = len(lines(r, "EPDF libwin-tree"))
        r.click(fx + 40, frow(2))
        time.sleep(1.5)
        r.key("Right")
        if not wait(r, "EPDF libwin-fold open Manuals", 10) or not tree(nt + 1):
            bad.append("Right didn't open Manuals: %s" % lines(r, "libwin-fold")[-1:])
        time.sleep(2)
        r.still()
        r.shot("4-manuals-open")

        # Notes (under Manuals) to the Trash
        rclick(r, fx + 40, frow(3))
        time.sleep(1.5)
        r.click(fx + 60, item(frow(3), 5))
        if folder_ok(4) and os.path.isdir(os.path.join(manuals, "Notes")):
            bad.append("Move to the Trash: Manuals/Notes still there")

        # Manuals chosen, Left: closed
        r.click(fx + 40, frow(2))
        time.sleep(1.5)
        r.key("Left")
        if not wait(r, "EPDF libwin-fold closed Manuals", 10):
            bad.append("Left didn't close Manuals: %s" % lines(r, "libwin-fold")[-1:])
        time.sleep(2)

        # a document of Manuals moved into Reports' first folder (Move to...: The top, Manuals, Reports, its two)
        def pdfs(d):
            return set(f for f in os.listdir(d) if f.lower().endswith(".pdf"))
        sub = sorted(d for d in os.listdir(reports) if os.path.isdir(os.path.join(reports, d)))[0]
        sub0, man0 = pdfs(os.path.join(reports, sub)), pdfs(manuals)
        n = len(lines(r, "libwin-list titles"))
        r.click(fx + 40, frow(2))
        wait(r, "EPDF libwin-list titles", 30, n + 1)
        time.sleep(2)
        rclick(r, lx + 40, row_y(0))
        time.sleep(1.5)
        mx6, my6 = lx + 60, item(row_y(0), 6)       # Move to...
        r.click(mx6, my6)
        time.sleep(1.5)
        r.still()
        r.shot("5-move-to-tree")
        nr = len(lines(r, "EPDF libwin-rename ok"))
        r.click(mx6 + 20, item(my6, 3))
        if not wait(r, "EPDF libwin-rename ok", 30, nr + 1):
            bad.append("Move to a sub-folder: %s" % lines(r, "libwin-rename")[-2:])
        elif not (pdfs(os.path.join(reports, sub)) - sub0) or not (man0 - pdfs(manuals)):
            bad.append("Move to Reports/%s: it has %s, Manuals %s" % (sub, sorted(pdfs(os.path.join(reports, sub))),
                                                                  sorted(pdfs(manuals))))
        time.sleep(2)
        r.still()
        r.shot("6-moved")

        # Zoo (rows: All, Recent, Manuals, Reports, its two, Zoo, Trash) opened: 40 folders, a bar
        nt = len(lines(r, "EPDF libwin-tree"))
        r.click(fx + 8, frow(6))
        if not wait(r, "EPDF libwin-fold open Zoo", 10) or not tree(nt + 1):
            bad.append("Zoo didn't open: %s" % lines(r, "libwin-fold")[-1:])
        else:
            time.sleep(2)
            r.click(fx + fw - 6, fy + fh - 6)       # (the bar's down arrow)
            if not wait(r, "EPDF libwin-fscroll", 10):
                bad.append("the folders' column didn't scroll: %s" % lines(r, "libwin-click")[-1:])
            time.sleep(1.5)
            r.still()
            r.shot("7-scrolled")
        r.key("ctrl+u")
        wait(r, "EPDF libwin closed", 10)
        r.key("ctrl+q")
        wait(r, "EPDF quit", 20)
    finally:
        r.stop()
        gate.terminate()
    return bad


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    work = os.path.abspath(sys.argv[1])
    machines = sys.argv[2:] or ["Falcon:16", "ST:mono"]
    rc = 0
    for m in machines:
        bad = run(work, m)
        print("%-12s %s" % (m, "ok" if not bad else "FAILED"))
        for b in bad:
            print("   ", b)
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
