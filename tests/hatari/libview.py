#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""The Library in EPDF on an emulated Atari (decided 1 Dec 2026; the
screens of 2 Dec 2026; docs/LIBRARY.md), against eftpgate's --library
itself from gateway/ on this computer, its documents made by this build's
tools as the Pi makes them (build/econvert as aerapdf, pdftext, pdfedit):

    libview.py WORK [MACHINE...]        (Falcon:16 ST:mono)

EPDF with GATE= and LIBPORT=, a local book open:
  - Save as... (Shift+^S): the Library from the drive pop-up, the book stored
    there as it is (the Pi's file the same bytes);
File > Open (^O) is the family dialog:
  - the drive pop-up gains "Library" once it answers (a shot);
  - the Library chosen: its top folder (a shot); Manuals opened with the keys;
  - "internals" and Return: the search's results (a shot), and Esc twice
    back to the folder;
  - Atari ST Internals opened: made for this Atari and fetched ("library-
    opened"), its window named so (a shot of the window: the Optimised
    badge);
  - a page deleted (Del) and Save (^S): the page list to the Pi, which
    builds the new master from the original (5 pages of 6); Save as... under
    another name: its master stored again there (the same bytes); another
    page deleted and Save as... "Shorter": a new document built on the Pi
    from the original's master (4 pages, a master, its page 1 the
    original's page 2), the original unchanged;
  - Secret.pdf (protected): the password asked, given: opened;
  - Zebra.jpg, a photo: made a one-page PDF by the Pi, opened under its name;
  - the Atari's copies deleted at the quit.
The network is the family's FAKESTNG and its serial bridge (machines.py
network()), the Gateway at 127.0.0.1."""
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from pdfgen import make_pdf, book  # noqa: E402
import natfeats  # noqa: E402
_spec = importlib.util.spec_from_file_location("aera_speed", os.path.join(TOP, "common", "tests", "speed", "speed.py"))
speed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(speed)
B = os.path.join(TOP, "build")
PASSWORD = "sesame"
PAGE_X, DELETE_Y = 232, 124     # Page > Delete page (pagedit.py's places)


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def library(work):
    """eftpgate --library at 127.0.0.1 on a root of three books; (process, port, root)"""
    root = os.path.join(work, "root")
    state = os.path.join(work, "state")
    os.makedirs(os.path.join(root, "Manuals"), exist_ok=True)
    os.makedirs(state, exist_ok=True)
    make_pdf(os.path.join(root, "Welcome.pdf"), book(2))
    make_pdf(os.path.join(root, "Manuals", "Atari ST Internals.pdf"), book(6))
    if shutil.which("qpdf"):
        plain = os.path.join(work, "plain.pdf")
        make_pdf(plain, book(3))
        subprocess.run(["qpdf", "--encrypt", "--user-password=" + PASSWORD, "--owner-password=o", "--bits=256", "--",
                        plain, os.path.join(root, "Manuals", "Secret.pdf")], check=True)
    # a photo (decided 3 Dec 2026: a JPEG opens from the Library; AERA-Gateway's AERA.kind=picture), last
    # by name in Manuals
    from PIL import Image
    Image.new("RGB", (240, 160), (30, 140, 200)).save(os.path.join(root, "Manuals", "Zebra.jpg"), quality=85)
    for d, _, fs in os.walk(root):
        for n in fs:
            os.utime(os.path.join(d, n), (time.time() - 600, time.time() - 600))
    port = free_port()
    log = open(os.path.join(work, "eftpgate.log"), "w")
    p = subprocess.Popen([sys.executable, os.path.join(TOP, "gateway", "eftpgate.py"), "--port", str(port),
                          "--bind", "127.0.0.1", "--allow", "127.0.0.1", "--state", state, "--library", root,
                          "--aerapdf", os.path.join(B, "econvert"), "--pdftext", os.path.join(B, "pdftext"),
                          "--pdfedit", os.path.join(B, "pdfedit"),
                          "--pdf-fonts", os.path.join(TOP, "third_party", "liberation", "fonts")],
                         stdout=log, stderr=subprocess.STDOUT)
    for _ in range(100):
        try:
            socket.create_connection(("127.0.0.1", port), 0.2).close()
            break
        except OSError:
            time.sleep(0.1)
    time.sleep(3)
    return p, port, root


def wait(r, text, secs=60, count=1):
    end = time.time() + secs
    while time.time() < end and r.console().count(text) < count:
        time.sleep(0.5)
    return r.console().count(text) >= count


def geometry(con):
    m = re.findall(r"EPDF geom (.*)", con)
    g = {}
    if m:
        for part in m[-1].split():
            n, _, v = part.partition("=")
            g[n] = tuple(int(i) for i in v.split(","))
    return g


def to_library(r, n_geom, what):
    """the family dialog (the n_geom'th "EPDF geom") come, the Library chosen from its drive pop-up once it
    answers; the reason it couldn't, or None"""
    if not wait(r, "EPDF geom", 30, n_geom + 1):
        return "%s: the dialog didn't come" % what
    if not wait(r, "EPDF library there", 60):
        return "%s: the Library never answered" % what
    g = geometry(r.console())
    x, y, bw, bh = g["drive"]
    rowh = g["type"][3]
    n_list = r.console().count("EPDF library-list")
    r.click(x + bw // 2, y + bh // 2)
    time.sleep(1.5)
    r.still()
    r.click(x + 30, y + bh // 2 + 2 * (rowh + 2))
    if not wait(r, "EPDF library-list", 30, n_list + 1):
        return "%s: the Library wasn't listed" % what
    time.sleep(2)
    r.still()
    return None


def run(work, machine):
    w = os.path.join(work, machine.replace(":", "_"))
    os.makedirs(w, exist_ok=True)
    lw = w + "-library"            # (the rig's own folder is made afresh by speed.Rig)
    os.makedirs(lw, exist_ok=True)
    gate, port, root = library(lw)
    r = speed.Rig(w, machine, display=os.environ.get("XDISPLAY", ":97"))
    bad = []
    try:
        r.extra += r.m.network()
        os.makedirs(os.path.join(r.hd, "EPDF"))
        shutil.copy(os.path.join(TOP, "binary", "EPDF.PRG"), os.path.join(r.hd, "EPDF", "EPDF.PRG"))
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        r.write("EPDF/epdf.inf", "GATE=127.0.0.1\nLIBPORT=%d\n" % port)
        make_pdf(os.path.join(r.hd, "BOOK.PDF"), book(3))
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\BOOK.PDF\n")
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG", ready="EPDF started")
        wait(r, "EPDF opened BOOK", 120)
        time.sleep(4)
        # Save as... a local PDF into the Library (the Library's top): the name proposed (the file's, no title),
        # stored as it is, its master the same bytes
        n = r.console().count("EPDF geom")
        r.key("shift+ctrl+s")
        why = to_library(r, n, "Save as (a local PDF)")
        if why:
            bad.append(why)
            return bad
        r.shot("0-save-local")
        r.key("Return")
        if not wait(r, "EPDF library-stored master", 120):
            bad.append("a local PDF wasn't stored: %s" % [l for l in r.console().splitlines() if "library" in l][-3:])
        else:
            st = os.path.join(root, "BOOK.pdf")
            if not os.path.exists(st) or open(st, "rb").read() != open(os.path.join(r.hd, "BOOK.PDF"), "rb").read():
                bad.append("the Library's BOOK.pdf isn't the local file: %s" % os.listdir(root))
        time.sleep(3)
        n_open = r.console().count("EPDF geom")
        r.key("ctrl+o")
        if not wait(r, "EPDF geom", 30, n_open + 1):
            bad.append("File > Open's dialog didn't come: %s" % [l for l in r.console().splitlines() if "ovl" in l][-2:])
            return bad
        g = geometry(r.console())
        if not wait(r, "EPDF library there", 60):
            bad.append("the Library never answered: %s" % [l for l in r.console().splitlines() if "library" in l][-3:])
            return bad
        x, y, bw, bh = g["drive"]
        rowh = g["type"][3]
        r.click(x + bw // 2, y + bh // 2)
        time.sleep(1.5)
        r.still()
        r.shot("1-drive")
        # the ticked drive (C:) over the button, then a line, then the Library: two rows below it
        r.click(x + 30, y + bh // 2 + 2 * (rowh + 2))
        if not wait(r, "EPDF library-list /", 30):
            bad.append("the Library wasn't listed after choosing it")
            return bad
        time.sleep(2)
        r.still()
        r.shot("2-top")
        r.key("Down")               # the keys' place on Manuals (folders first), then Return opens it
        r.key("Up")
        r.key("Return")
        if not wait(r, "EPDF library-list /Manuals", 30):
            bad.append("Return on Manuals didn't open it")
        time.sleep(2)
        r.still()
        r.shot("3-manuals")
        r.type("internals")
        r.key("Return")
        if not wait(r, "EPDF library-find /Manuals", 30):
            bad.append("no search")
        time.sleep(2)
        r.still()
        r.shot("4-found")
        r.key("Escape")
        r.key("Escape")
        time.sleep(2)
        r.still()
        r.shot("5-back")
        r.key("Return")             # Atari ST Internals: the first document, the keys' place
        if not wait(r, "EPDF library-opened", 300):
            bad.append("the book never opened: %s" % [l for l in r.console().splitlines() if "library" in l][-4:])
            return bad
        time.sleep(8)
        r.still()
        r.shot("6-opened")
        # an edit: the page in view deleted (Del), then Save (^S): the page list to the Pi, the new master
        # built there from the original (5 pages); "library-stored master"
        r.menu(PAGE_X, DELETE_Y)    # Page > Delete page, page 1 in view
        if not wait(r, "EPDF edit delete", 60):
            bad.append("Del didn't delete the page")
        else:
            time.sleep(6)
            r.still()
            n_st = r.console().count("EPDF library-stored master")
            r.key("ctrl+s")
            if not wait(r, "EPDF library-stored master", 300, n_st + 1):
                bad.append("Save didn't store the edit: %s" % [l for l in r.console().splitlines() if "library" in l][-3:])
            else:
                m = os.path.join(root, "Manuals", "Atari ST Internals.pdf")
                pg = subprocess.run([os.path.join(B, "pdftext"), "--index", m], capture_output=True).stdout.split(b"\n")[0]
                if not pg.startswith(b"pages 5 "):
                    bad.append("the master after the edit: %r, not 5 pages" % pg[:40])
            time.sleep(3)
            r.still()
            r.shot("6b-saved")
            # Save as... the Library book under another name, in the Library's top: its master stored again there
            n = r.console().count("EPDF geom")
            r.key("shift+ctrl+s")
            why = to_library(r, n, "Save as (a Library book)")
            if why:
                bad.append(why)
            else:
                r.shot("6c-save-copy")
                n_st = r.console().count("EPDF library-stored")
                r.key("Return")
                if not wait(r, "EPDF library-stored", 120, n_st + 1) or "EPDF library-copy" not in r.console():
                    bad.append("Save as under another name: %s" % [l for l in r.console().splitlines() if "library" in l][-3:])
                else:
                    c = os.path.join(root, "Atari ST Internals.pdf")
                    m = os.path.join(root, "Manuals", "Atari ST Internals.pdf")
                    if not os.path.exists(c) or open(c, "rb").read() != open(m, "rb").read():
                        bad.append("the copy in the top isn't the master: %s" % os.listdir(root))
            time.sleep(3)
            # edited, then Save as... under a new name (decided 2 Dec 2026): a new document built on the Pi
            # from the original's master (SITE EDIT with "L id" lines), never from this copy; the original
            # unchanged
            n_ed = r.console().count("EPDF edit delete")
            r.menu(PAGE_X, DELETE_Y)
            if not wait(r, "EPDF edit delete", 60, n_ed + 1):
                bad.append("the second Delete page made no edit")
            else:
                time.sleep(6)
                r.still()
                n = r.console().count("EPDF geom")
                r.key("shift+ctrl+s")
                why = to_library(r, n, "Save as (an edited Library book)")
                if why:
                    bad.append(why)
                else:
                    r.key("Escape")             # (the name proposed emptied)
                    r.type("Shorter")
                    r.shot("6d-save-edited")
                    n_st = r.console().count("EPDF library-stored")
                    r.key("Return")
                    m = os.path.join(root, "Manuals", "Atari ST Internals.pdf")
                    before = open(m, "rb").read()
                    if not wait(r, "EPDF library-stored", 300, n_st + 1):
                        bad.append("Save as an edited book: %s" % [l for l in r.console().splitlines() if "library" in l][-3:])
                    else:
                        new = os.path.join(root, "Shorter.pdf")
                        idx = subprocess.run([os.path.join(B, "pdftext"), "--index", new],
                                             capture_output=True).stdout.split(b"\n")[0] if os.path.exists(new) else b""
                        if not idx.startswith(b"pages 4 kind master"):
                            bad.append("the new document: %r, not 4 pages of a master" % idx[:40])
                        elif subprocess.run([os.path.join(B, "pdftext"), new, "1"], capture_output=True).stdout != \
                                subprocess.run([os.path.join(B, "pdftext"), m, "2"], capture_output=True).stdout:
                            bad.append("the new document's page 1 isn't the master's page 2")
                        if open(m, "rb").read() != before:
                            bad.append("the original's master changed")
                        if "EPDF library-edit" not in r.console():
                            bad.append("not sent as an edit")
                time.sleep(3)
        # Secret.pdf: protected, the password asked
        n_open = r.console().count("EPDF geom")
        r.key("ctrl+o")
        if wait(r, "EPDF geom", 30, n_open + 1) and "Secret.pdf" in open(os.path.join(lw, "eftpgate.log")).read() + "Secret.pdf":
            time.sleep(3)
            r.still()
            r.shot("7-again")
            # the dialog opens where it was: \Manuals\; Secret.pdf is the second document by name
            r.key("Down")
            r.key("Return")
            if wait(r, "EPDF password-asked first library", 120):
                time.sleep(2)
                r.shot("8-password")
                r.type(PASSWORD)
                r.key("Return")
                if not wait(r, "EPDF library-opened", 300, 2):
                    bad.append("the protected book didn't open with its password")
            else:
                bad.append("no password asked for Secret.pdf: %s" % [l for l in r.console().splitlines() if "library" in l][-4:])
        # Zebra.jpg, a photo: made a PDF by the Pi and opened under its name
        time.sleep(4)
        n_open = r.console().count("EPDF geom")
        r.key("ctrl+o")
        if wait(r, "EPDF geom", 30, n_open + 1):
            time.sleep(3)
            r.still()
            r.key("Down")
            r.key("Down")
            r.key("Return")
            if not wait(r, "EPDF opened Zebra.jpg", 300):
                bad.append("the photo didn't open from the Library: %s" %
                           [l for l in r.console().splitlines() if "library" in l][-4:])
            time.sleep(4)
            r.still()
            r.shot("9-photo")
        time.sleep(4)
        r.shot("9-end")
        r.key("ctrl+q")
        wait(r, "EPDF quit", 30)
        time.sleep(3)
        left = [f for f in os.listdir(os.path.join(r.hd, "EPDF")) if re.match(r"l(t)?\d", f)]
        if left:
            bad.append("the Library's copies left beside EPDF.PRG: %s" % left)
        con = r.console()
        if PASSWORD in con or PASSWORD in open(os.path.join(lw, "eftpgate.log")).read():
            bad.append("the password in a log")
    finally:
        print("%s: %s  (%s)" % (r.describe(), "ok" if not bad else "; ".join(bad), r.shots))
        r.stop()
        gate.terminate()
        gate.wait(10)
    return bad


def main(argv):
    if not argv:
        sys.exit(__doc__)
    work = os.path.abspath(argv[0])
    fails = 0
    for m in argv[1:] or ["Falcon:16", "ST:mono"]:
        fails += bool(run(work, m))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
