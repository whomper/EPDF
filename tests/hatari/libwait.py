#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""The Library's session against a Gateway that takes the connection and
never answers (4 Dec 2026: a reply that never came kept the Library out
of File > Open for a minute), on common's speed rig:

    libwait.py WORK [MACHINE...]        (ST:mono)

EPDF with GATE= and LIBPORT= on a socket of the rig's own that accepts and
says nothing. Checked: the session opening from the start ("library
connecting"); File > Open (^O) opens at once meanwhile, on a drive (a shot
of the drive pop-up); the opening given up within the timeout ("library
failed", 10 s a reply: 2.56 waited 60), and tried again ("connecting" a
second time). EPDF_PRG names another EPDF.PRG (2.56's fails the timeout).
"""
import os
import shutil
import socket
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from pdfgen import make_pdf, book  # noqa: E402
import importlib.util  # noqa: E402
import natfeats  # noqa: E402 (NATFEATS=1 in the programs' INFs)
_spec = importlib.util.spec_from_file_location("aera_speed", os.path.join(TOP, "common", "tests", "speed", "speed.py"))
speed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(speed)

GIVE_UP = 35        # s of the host's from "connecting" to "failed" (10 s a reply, the emulator's pace)


def silent():
    """a port that takes connections and never answers: (socket, port)"""
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("127.0.0.1", 0))
    s.listen(8)
    held = []

    def take():
        while True:
            try:
                held.append(s.accept()[0])
            except OSError:
                return
    threading.Thread(target=take, daemon=True).start()
    return s, s.getsockname()[1]


def wait(r, text, secs=60, count=1):
    end = time.time() + secs
    while time.time() < end and r.console().count(text) < count:
        time.sleep(0.5)
    return r.console().count(text) >= count


def run(work, machine, port):
    r = speed.Rig(os.path.join(work, machine.replace(":", "_")), machine, display=os.environ.get("XDISPLAY", ":96"))
    bad = []
    try:
        r.extra += r.m.network()
        os.makedirs(os.path.join(r.hd, "EPDF"))
        prg = os.environ.get("EPDF_PRG") or os.path.join(TOP, "binary", "EPDF.PRG")
        shutil.copy(prg, os.path.join(r.hd, "EPDF", "EPDF.PRG"))
        if os.environ.get("EPDF_PRG"):     # (another build's: its overlays from beside it)
            d = os.path.dirname(prg)
            for f in os.listdir(d):
                if f.lower().endswith(".ovl"):
                    shutil.copy(os.path.join(d, f), os.path.join(r.hd, "EPDF", f.lower()))
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        r.write("EPDF/epdf.inf", "GATE=127.0.0.1\nLIBPORT=%d\nLOG=1\n" % port)
        make_pdf(os.path.join(r.hd, "BOOK.PDF"), book(3))
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\BOOK.PDF\n")
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG", ready="EPDF started")
        if not wait(r, "EPDF library connecting", 120):
            bad.append("the session wasn't opened at the start")
            return bad
        t0 = time.time()
        time.sleep(1)
        # File > Open while the session opens: the dialog at once, on a drive, and the opening
        # going on under it (2.56 stopped it there for good: the Library never came)
        n = r.console().count("EPDF geom")
        r.key("ctrl+o")
        if not wait(r, "EPDF geom", 15, n + 1):
            bad.append("File > Open waited for the Library")
            return bad
        geom = dict((k, [int(v) for v in vs.split(",")]) for k, vs in
                    (f.split("=") for f in [l for l in r.console().splitlines() if "EPDF geom" in l][-1].split()[2:]))
        r.still(most=10)
        x, y, w, h = geom["drive"]
        r.click(x + w // 2, y + h // 2)
        time.sleep(2)
        r.still(most=10)
        r.shot("drive-connecting")
        r.key("Escape")             # (the pop-up closed)
        time.sleep(1)
        if not wait(r, "EPDF library failed", GIVE_UP):
            bad.append("the opening never given up under the dialog")
        else:
            print("  given up under the dialog after %.0f s of the host's: %s" %
                  (time.time() - t0, [l for l in r.console().splitlines() if "library failed" in l][:1]))
            if not wait(r, "EPDF library connecting", 40, 2):
                bad.append("not tried again under the dialog")
            elif not wait(r, "EPDF library failed", GIVE_UP, 2):
                bad.append("the second try never given up")
        x, y, w, h = geom["cancel"]
        r.click(x + w // 2, y + h // 2)
        time.sleep(2)
        r.shot("end")
        print("%s: %s  (%s)" % (r.describe(), "ok" if not bad else "; ".join(bad), r.shots))
    finally:
        r.stop()
        r.m.stop()
    return bad


def main(argv):
    if not argv:
        sys.exit(__doc__)
    work = os.path.abspath(argv[0])
    s, port = silent()
    bad = []
    try:
        for m in argv[1:] or ["ST:mono"]:
            bad += ["%s: %s" % (m, b) for b in run(work, m, port)]
    finally:
        s.close()
    for b in bad:
        print("FAIL", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
