#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""A Library document translated on the Pi (decided 7 Dec 2026: with View >
Translate on, the Library makes the copy translated, as Open on the Gateway
does; AERA-Gateway 1.81's SITE VARIANT translate=CODE), on an emulated
Atari against gateway/'s eftpgate --library and translategate (its stand-in
engine, through translateclient as aerapdf's translator on the Pi):

    libtrans.py WORK [MACHINE...]       (ST:mono by default)

EPDF with GATE=, LIBPORT=, TRANSLATE=1 and TRANSLATETO=he; a Library of one
Greek book, opened through File > Open's Library:
  - translated: the variant asked with translate=he, aerapdf run with
    --translate, the copy's pages shown from its /Translation, nothing sent
    by EPDF itself (no "translate-piece");
  - fallback: translategate away, so the Pi can't make it translated: the
    book opened all the same, made as it is ("library untranslated").
The network is the family's FAKESTNG (machines.py network())."""
import os
import shutil
import socket
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
from pdfgen import make_pdf, book  # noqa: E402
import natfeats  # noqa: E402
import rtlorder  # noqa: E402
from libview import speed, wait, to_library, free_port, B  # noqa: E402

GREEK = ["Καλημέρα σε όλους τους φίλους", "Ευχαριστώ πολύ για τη βοήθεια"]


def services(work, translator):
    """translategate's stand-in on a local socket (none: translator False)
    and eftpgate --library on a root of one Greek book; (procs, tg port, lib port)"""
    root = os.path.join(work, "root")
    os.makedirs(root)
    os.makedirs(os.path.join(work, "state"))
    os.makedirs(os.path.join(work, "tgstate"))
    rtlorder.make(os.path.join(root, "Greek.pdf"), [(g, [(g, 72)]) for g in GREEK])
    os.utime(os.path.join(root, "Greek.pdf"), (time.time() - 600, time.time() - 600))
    sock = os.path.join(work, "local.sock")
    env = dict(os.environ, TRANSLATECLIENT_SOCKET=sock)
    procs = []
    tg_port = free_port()
    if translator:
        procs.append(subprocess.Popen([sys.executable, os.path.join(TOP, "gateway", "translategate.py"),
                                       "--bind", "127.0.0.1", "--port", str(tg_port), "--engine", "stand-in",
                                       "--state", os.path.join(work, "tgstate"), "--models", work, "--local", sock,
                                       "-v"], stdout=open(os.path.join(work, "translategate.log"), "w"),
                                      stderr=subprocess.STDOUT))
    port = free_port()
    procs.append(subprocess.Popen([sys.executable, os.path.join(TOP, "gateway", "eftpgate.py"), "--port", str(port),
                                   "--bind", "127.0.0.1", "--allow", "127.0.0.1", "--state",
                                   os.path.join(work, "state"), "--library", root,
                                   "--aerapdf", os.path.join(B, "econvert"), "--pdftext", os.path.join(B, "pdftext"),
                                   "--pdfedit", os.path.join(B, "pdfedit"), "-v",
                                   "--pdf-fonts", os.path.join(TOP, "third_party", "liberation", "fonts")],
                                  stdout=open(os.path.join(work, "eftpgate.log"), "w"), stderr=subprocess.STDOUT,
                                  env=env))
    for _ in range(100):
        try:
            socket.create_connection(("127.0.0.1", port), 0.2).close()
            break
        except OSError:
            time.sleep(0.1)
    time.sleep(3)
    return procs, tg_port, port


def run(work, machine, case):
    w = os.path.join(work, machine.replace(":", "_") + "-" + case)
    sw = w + "-services"
    shutil.rmtree(sw, ignore_errors=True)
    os.makedirs(sw)
    procs, tg_port, port = services(sw, case == "translated")
    r = speed.Rig(w, machine, display=os.environ.get("XDISPLAY", ":96"))
    bad = []
    pieces = -1
    try:
        r.extra += r.m.network()
        os.makedirs(os.path.join(r.hd, "EPDF"))
        shutil.copy(os.environ.get("EPDF_PRG") or os.path.join(TOP, "binary", "EPDF.PRG"),
                    os.path.join(r.hd, "EPDF", "EPDF.PRG"))
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        r.write("EPDF/epdf.inf", "GATE=127.0.0.1\nLIBPORT=%d\nTRPORT=%d\nTRANSLATE=1\nTRANSLATETO=he\nGATEWAY=0\n"
                % (port, tg_port))
        make_pdf(os.path.join(r.hd, "BOOK.PDF"), book(2))
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\BOOK.PDF\n")
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG", ready="EPDF started")
        wait(r, "EPDF opened BOOK", 120)
        time.sleep(4)
        n = r.console().count("EPDF geom")
        r.key("ctrl+o")
        why = to_library(r, n, "File > Open")
        if why:
            return [why]
        r.shot("1-library")
        r.key("Down")               # (the keys' place on the one book, then Return opens it)
        r.key("Up")
        r.key("Return")
        if not wait(r, "EPDF library-opened", 300):
            return ["the book never opened: %s" % [l for l in r.console().splitlines() if "library" in l][-4:]]
        time.sleep(10)
        r.still()
        r.shot("2-opened")
        con = r.console()
        glog = open(os.path.join(sw, "eftpgate.log"), errors="replace").read()
        pieces = con.count("EPDF translate-piece")
        if case == "translated":
            if "translate=he" not in glog and "--translate" not in glog:
                bad.append("the Library wasn't asked for translate=he")
            if "EPDF library untranslated" in con:
                bad.append("made untranslated: %s" % [l for l in con.splitlines() if "untranslated" in l][:1])
            if pieces:
                bad.append("EPDF translated it itself (%d pieces) though the Pi did" % pieces)
            if "EPDF translated" in con and "EPDF translated 1 done" not in con:
                bad.append("page 1 not shown translated: %s" % [l for l in con.splitlines() if "translated" in l][:2])
        else:
            if "EPDF library untranslated" not in con:
                bad.append("no untranslated fallback: %s" % [l for l in con.splitlines() if "library" in l][-4:])
        r.key("ctrl+q")
        time.sleep(3)
    finally:
        r.stop()
        for p in procs:
            p.terminate()
            p.wait(10)
    print("%s, %s: %s  (%s; %d pieces)" % (r.describe(), case, "ok" if not bad else "; ".join(bad), r.shots, pieces))
    return bad


def main(argv):
    if not argv:
        sys.exit(__doc__)
    work = os.path.abspath(argv[0])
    fails = 0
    for m in argv[1:] or ["ST:mono"]:
        for case in os.environ.get("LT_CASES", "translated fallback").split():
            fails += bool(run(work, m, case))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
