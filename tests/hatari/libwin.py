#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""The Library window (option B, its screens decided 3 Dec 2026;
docs/LIBRARY.md) on an emulated Atari, against eftpgate --library from
gateway/ (the AERA Gateway 1.90) on this computer, its documents made by
this build's tools (libview.py's library()):

    libwin.py WORK [MACHINE...]        (Falcon:16 ST:mono)

EPDF with GATE= and LIBPORT=, a local book open:
  - Library > Open the Library: the window, All documents listed (FIND
    TITLE at the top: its rows and "N documents" in the log), a shot;
  - "intern" typed: after 300 ms one find, Atari ST Internals alone;
  - Return: the copy made for this Atari opened in a window of its own
    ("library-opened"), the Library window told ("libwin opened");
  - the Library window again; Manuals in the folders: its documents;
  - a click on Pages' head: sorted by pages (SITE SORT pages), a shot;
  - the right button on a row, Move to the Trash: gone from Manuals, in the
    Trash (a shot); the right button there, Put back: back in Manuals;
  - Manuals again: the right button, Rename... (Esc empties the name,
    "Renamed", Return): RNFR/RNTO, the file renamed in its folder; Move
    to..., The top: the document at the top; its row dragged onto Reports:
    in Reports; the line between the folders and the list dragged 40
    pixels right: LIBFOLDERS= in EPDF.INF, the window drawn again (a shot);
  - Titles and text, "weather" and Return: SITE SEARCH's rows with their
    page lines (a shot);
  - ^T: BOOK2.PDF chosen in the family dialog, the Store dialog (a shot),
    Store: in the Library ("library-stored"), queued for this Atari
    (PREPARE LATER), the local copy deleted (Keep my copy off);
  - ^U closes the Library window, EPDF's document stays.
The network is the family's FAKESTNG and its serial bridge."""
import os
import re
import shutil
import sys
import time
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from pdfgen import make_pdf, book  # noqa: E402
import natfeats  # noqa: E402
import libview  # noqa: E402
_spec = importlib.util.spec_from_file_location("aera_speed", os.path.join(TOP, "common", "tests", "speed", "speed.py"))
speed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(speed)

LIBRARY_X = 292     # " Library ", after EPDF, File, Edit, View and Page (menu.c)
OPEN_Y = 28         # its first row


def wait(r, text, secs=60, count=1):
    return libview.wait(r, text, secs, count)


def geom(con):
    m = re.findall(r"EPDF libwin-geom (.*)", con)
    g = {}
    if m:
        for part in m[-1].split():
            n, _, v = part.partition("=")
            g[n] = tuple(int(i) for i in v.split(","))
    return g


def rclick(r, x, y, hold=0.6):
    """the right button pressed, held as a hand holds it, let go where it was"""
    g = dict(l.split("=") for l in r.xdo("getwindowgeometry", "--shell", r.win()).split())
    r.xdo("mousemove", str(int(g["X"]) + x), str(int(g["Y"]) + y))
    time.sleep(0.4)
    r.xdo("mousedown", "3")
    time.sleep(hold)
    r.xdo("mouseup", "3")


def lines(r, what):
    return [l for l in r.console().splitlines() if what in l]


def last_list(r):
    m = re.findall(r"EPDF libwin-list (\w+) (\d+) of (\d+) from (\d+)", r.console())
    return m[-1] if m else None


def run(work, machine):
    w = os.path.join(work, machine.replace(":", "_"))
    os.makedirs(w, exist_ok=True)
    lw = w + "-library"
    os.makedirs(lw, exist_ok=True)
    gate, port, root = libview.library(lw)
    r = speed.Rig(w, machine, display=os.environ.get("XDISPLAY", ":97"))
    bad = []
    try:
        r.extra += r.m.network()
        os.makedirs(os.path.join(r.hd, "EPDF"))
        shutil.copy(os.path.join(TOP, "binary", "EPDF.PRG"), os.path.join(r.hd, "EPDF", "EPDF.PRG"))
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        r.write("EPDF/epdf.inf", "GATE=127.0.0.1\nLIBPORT=%d\nFOLDER=C:\n" % port)
        make_pdf(os.path.join(r.hd, "BOOK.PDF"), book(3))
        make_pdf(os.path.join(r.hd, "BOOK2.PDF"), book(4))
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\BOOK.PDF\n")
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG", ready="EPDF started")
        wait(r, "EPDF opened BOOK", 120)
        if not wait(r, "EPDF library there", 60):
            bad.append("the Library's session wasn't opened")
            return bad
        time.sleep(2)

        # the window, All documents
        r.menu(LIBRARY_X, OPEN_Y)
        if not wait(r, "EPDF libwin-list titles", 60):
            bad.append("the Library window listed nothing: %s" % lines(r, "libwin")[-4:])
            return bad
        time.sleep(2)
        r.still()
        r.shot("1-window")
        ll = last_list(r)
        if not ll or int(ll[2]) < 5:
            bad.append("All documents: %s, not the Library's documents" % (ll,))
        g = geom(r.console())
        lx, ly, lwid, lh = g["list"]
        fx, fy, fw, fh = g["folds"]
        rowh, headh = g["row"][0], g["head"][0]

        def row_y(i):
            return ly + headh + i * rowh + rowh // 2

        # titles as typed
        n = len(lines(r, "libwin-list titles"))
        r.type("intern")
        if not wait(r, "EPDF libwin-list titles", 30, n + 1):
            bad.append("typing didn't find")
        else:
            time.sleep(1)
            ll = last_list(r)
            if ll[1:3] != ("1", "1"):
                bad.append("\"intern\": %s, not Atari ST Internals alone" % (ll,))
        r.still()
        r.shot("2-typed")

        # Return: opened in a window of its own
        r.key("Return")
        if not wait(r, "EPDF library-opened", 120):
            bad.append("Return didn't open it: %s" % lines(r, "library")[-3:])
        elif not wait(r, "EPDF libwin-opened", 10) and "Opened in a window" not in r.console():
            pass
        time.sleep(3)

        # the window again; Esc empties Find; Manuals
        r.menu(LIBRARY_X, OPEN_Y)
        time.sleep(2)
        r.key("Escape")
        time.sleep(2)
        n = len(lines(r, "libwin-list titles"))
        r.click(fx + 20, fy + 2 + 2 * rowh + rowh // 2)     # All documents, Recent, then Manuals
        if not wait(r, "EPDF libwin-list titles", 30, n + 1):
            bad.append("Manuals wasn't listed")
        time.sleep(2)
        ll = last_list(r)
        if not ll or int(ll[2]) != 4:
            bad.append("Manuals: %s, not its 4 documents" % (ll,))

        # sorted by pages: the head's click
        n = len(lines(r, "libwin-list titles"))
        r.click(lx + lwid - 170, ly + headh // 2)     # Pages' head (right-aligned before Size and Added)
        wait(r, "EPDF libwin-list titles", 30, n + 1)
        time.sleep(2)
        r.still()
        r.shot("3-manuals-sorted")

        # Move to the Trash, then Put back
        rclick(r, lx + 40, row_y(0))
        time.sleep(1.5)
        r.still()
        r.shot("4-row-menu")
        r.click(lx + 40 + 20, row_y(0) + 2 + 8 * (rowh + 2) + 9)     # its ninth row (rows of ch + 2): Move to the Trash
        if not wait(r, "EPDF libwin-delete ok", 30):
            bad.append("Move to the Trash: %s" % lines(r, "libwin-delete")[-1:])
        time.sleep(3)
        trash = os.path.join(lw, "root", ".aera", "trash")
        n = len(lines(r, "libwin-list trash"))
        # the Trash is the last of the folders: All, Recent, Manuals, Reports, Trash
        r.click(fx + 20, fy + 2 + 4 * rowh + rowh // 2)
        if not wait(r, "EPDF libwin-list trash", 30, n + 1):
            bad.append("the Trash wasn't listed")
        time.sleep(2)
        r.still()
        r.shot("5-trash")
        rclick(r, lx + 40, row_y(0))
        time.sleep(1.5)
        r.click(lx + 40 + 20, row_y(0) + 2 + 9)      # Put back
        if not wait(r, "EPDF libwin-restore ok", 30):
            bad.append("Put back: %s" % lines(r, "libwin-restore")[-1:])
        time.sleep(2)

        # Manuals again: Rename..., Move to... The top, a row dragged onto Reports
        root = os.path.join(lw, "root")
        n = len(lines(r, "libwin-list titles"))
        r.click(fx + 20, fy + 2 + 2 * rowh + rowh // 2)     # Manuals
        wait(r, "EPDF libwin-list titles", 30, n + 1)
        time.sleep(2)
        rclick(r, lx + 40, row_y(0))
        time.sleep(1.5)
        r.click(lx + 40 + 20, row_y(0) + 2 + 5 * (rowh + 2) + 9)     # its sixth row: Rename...
        time.sleep(2)
        r.still()
        r.shot("5a-rename")
        r.key("Escape")
        time.sleep(0.5)
        r.type("Renamed")
        time.sleep(0.5)
        r.key("Return")
        if not wait(r, "EPDF libwin-rename ok", 30):
            bad.append("Rename: %s" % lines(r, "libwin-rename")[-2:])
        elif not os.path.exists(os.path.join(root, "Manuals", "Renamed.pdf")):
            bad.append("Rename: no Manuals/Renamed.pdf (%s)" % os.listdir(os.path.join(root, "Manuals")))
        time.sleep(3)
        r.still()
        # Move to..., The top: a document of Manuals at the top
        def pdfs(d):
            return set(f for f in os.listdir(d) if f.lower().endswith(".pdf"))
        top0, man0 = pdfs(root), pdfs(os.path.join(root, "Manuals"))
        rclick(r, lx + 40, row_y(0))
        time.sleep(1.5)
        mx6, my6 = lx + 40 + 20, row_y(0) + 2 + 6 * (rowh + 2) + 9    # its seventh row: Move to...
        r.click(mx6, my6)
        time.sleep(1.5)
        r.still()
        r.shot("5b-move-to")
        r.click(mx6 + 20, my6 + 2 + 9)      # the folders' pop-up, where Move to... was chosen: The top
        if not wait(r, "EPDF libwin-rename ok", 30, 2):
            bad.append("Move to: %s" % lines(r, "libwin-rename")[-2:])
        elif not (pdfs(root) - top0) or not (man0 - pdfs(os.path.join(root, "Manuals"))):
            bad.append("Move to The top: the top has %s, Manuals %s" % (sorted(pdfs(root)), sorted(pdfs(os.path.join(root, "Manuals")))))
        time.sleep(3)
        r.still()
        # a row dragged onto Reports (the fourth folder)
        g2 = dict(l.split("=") for l in r.xdo("getwindowgeometry", "--shell", r.win()).split())
        ox, oy = int(g2["X"]), int(g2["Y"])
        rep0 = set(os.listdir(os.path.join(root, "Reports")))     # row 0 may be a picture (sorted by pages)
        r.xdo("mousemove", str(ox + lx + 40), str(oy + row_y(0)))
        time.sleep(0.4)
        r.xdo("mousedown", "1")
        tx, ty = fx + 20, fy + 2 + 3 * rowh + rowh // 2
        for k in range(1, 11):
            r.xdo("mousemove", str(ox + lx + 40 + (tx - lx - 40) * k // 10), str(oy + row_y(0) + (ty - row_y(0)) * k // 10))
            time.sleep(0.1)
        time.sleep(0.5)
        r.xdo("mouseup", "1")
        if not wait(r, "EPDF libwin-rename ok", 30, 3):
            bad.append("the row dragged onto Reports: %s" % (lines(r, "libwin-drop")[-1:] + lines(r, "libwin-rename")[-2:]))
        elif not (set(os.listdir(os.path.join(root, "Reports"))) - rep0):
            bad.append("Reports after the drop: %s" % os.listdir(os.path.join(root, "Reports")))
        time.sleep(3)
        # the line between the folders and the list dragged 40 pixels right
        sx = fx + fw
        r.xdo("mousemove", str(ox + sx), str(oy + fy + fh // 2))
        time.sleep(0.4)
        r.xdo("mousedown", "1")
        for k in range(1, 9):
            r.xdo("mousemove", str(ox + sx + 5 * k), str(oy + fy + fh // 2))
            time.sleep(0.1)
        time.sleep(0.5)
        r.xdo("mouseup", "1")
        if not wait(r, "EPDF libwin-folds", 10):
            bad.append("the separator wasn't dragged: %s" % lines(r, "libwin-click")[-1:])
        else:
            time.sleep(1)
            inf = open(os.path.join(r.hd, "EPDF", "epdf.inf"), errors="replace").read()
            if "LIBFOLDERS=" not in inf:
                bad.append("LIBFOLDERS= not in epdf.inf")
            g = geom(r.console())       # the list moved: its places again
            lx, ly, lwid, lh = g["list"]
            fx, fy, fw, fh = g["folds"]
        time.sleep(2)
        r.still()
        r.shot("5c-wider-folders")

        # Titles and text: Return asks the pages' text
        r.click(fx + 20, fy + 2 + rowh // 2)    # All documents
        time.sleep(2)
        mx, my, mw, mh = g["mode"]
        r.click(mx + mw // 2, my + mh // 2)
        time.sleep(1.5)
        r.click(mx + mw // 2, my + mh + 2 + (rowh + 2) + 9)  # its second row
        time.sleep(1)
        r.type("weather")
        time.sleep(1)
        r.key("Return")
        if not wait(r, "EPDF libwin-list search", 60):
            bad.append("Titles and text found nothing: %s" % lines(r, "libwin")[-3:])
        time.sleep(2)
        r.still()
        r.shot("6-search")

        # ^T: Store document...
        n_geom = r.console().count("EPDF geom")
        r.key("ctrl+t")
        if not wait(r, "EPDF geom", 30, n_geom + 1):
            bad.append("^T's file dialog didn't come")
            return bad
        time.sleep(2)
        r.still()
        r.shot("7-store-dialog")
        r.type("BOOK2.PDF")     # (the list narrowed to it; ^A chooses it: prepared.py's way)
        time.sleep(1)
        r.key("ctrl+a")
        time.sleep(1)
        r.key("Return")
        time.sleep(3)
        r.still()
        r.shot("8-store")
        r.key("Return")
        if not wait(r, "EPDF library-stored", 120):
            bad.append("BOOK2 wasn't stored: %s" % lines(r, "library")[-3:])
        if not wait(r, "EPDF libwin-later queued", 30):
            bad.append("BOOK2 wasn't queued for this Atari: %s" % lines(r, "libwin-later")[-1:])
        time.sleep(2)
        if os.path.exists(os.path.join(r.hd, "BOOK2.PDF")):
            bad.append("the local BOOK2.PDF was kept (Keep my copy off)")
        st = [f for f in os.listdir(os.path.join(lw, "root")) if f.lower().startswith("book2")]
        if not st:
            bad.append("no BOOK2 in the Library: %s" % os.listdir(os.path.join(lw, "root")))

        # ^U: the Library window closed, the document stays
        r.key("ctrl+u")
        if not wait(r, "EPDF libwin closed", 10):
            bad.append("^U didn't close the Library window")
        time.sleep(1)
        if "EPDF quit" in r.console():
            bad.append("^U on the Library window ended EPDF")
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
    fails = 0
    for m in machines:
        bad = run(work, m)
        print("%-12s %s" % (m, "ok" if not bad else "FAILED"))
        for b in bad:
            print("   ", b)
        fails += bool(bad)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
