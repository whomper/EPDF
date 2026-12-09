#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""A Word document opened in EPDF (decided 3 Dec 2026; File > Open's Word
files, 4 Dec 2026): EPDF reads no Word file, the Gateway makes it an
optimised PDF and the PDF opens under the Word file's name.

    word.py WORK [MACHINE...]        (ST:mono)

On this computer: a .docx made by LibreOffice from known words, pdfgate.py
from gateway/ (its Word files through aera-word: gateway/wordconv.py run
for each connection on a socket of the rig's own, as systemd runs it on
the Gateway), build/econvert as aerapdf. On the Atari (FAKESTNG): EPDF with
GATE= and the .docx on its command line, as File > Open hands it on.
Checked: "word started", "gateway-done 0", the copy opened under
REPORT.DOCX ("word-opened", the window's name; a shot); and with
no GATE= nothing is sent ("word not-started" after the alert's Cancel).
"""
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import importlib.util  # noqa: E402
import natfeats  # noqa: E402
_spec = importlib.util.spec_from_file_location("aera_speed", os.path.join(TOP, "common", "tests", "speed", "speed.py"))
speed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(speed)

GATEWAY = os.path.join(TOP, "gateway")
AERAPDF = os.environ.get("AERAPDF") or os.path.join(TOP, "build", "econvert")
FONTS = os.path.join(TOP, "third_party", "liberation", "fonts")
WORDS = "Quarterly figures for the Falcon club"


def docx(folder):
    """REPORT.DOCX with WORDS, by LibreOffice"""
    txt = os.path.join(folder, "report.txt")
    with open(txt, "w") as f:
        f.write(WORDS + "\n\nThe second paragraph of the report.\n")
    subprocess.run(["soffice", "--headless", "--convert-to", "docx", "--outdir", folder, txt],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   env=dict(os.environ, HOME=folder))
    return os.path.join(folder, "report.docx")


def aera_word(sock):
    """wordconv.py for each connection on sock (systemd's Accept=yes)"""
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.bind(sock)
    s.listen(4)

    def serve():
        while True:
            try:
                c, _ = s.accept()
            except OSError:
                return
            state = tempfile.mkdtemp(prefix="aera-word-")
            subprocess.Popen([sys.executable, os.path.join(GATEWAY, "wordconv.py")], stdin=c.fileno(),
                             stdout=c.fileno(), env=dict(os.environ, STATE_DIRECTORY=state)).wait()
            c.close()
    threading.Thread(target=serve, daemon=True).start()
    return s


def gateway(work):
    """pdfgate.py on 127.0.0.1, its Word converter on the rig's socket: (process, port)"""
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    sock = os.path.join(work, "aera-word.sock")
    if os.path.exists(sock):
        os.remove(sock)
    aera_word(sock)
    with open(os.path.join(work, "SOURCE"), "w") as f:
        f.write("rig\n")
    run = ("import sys, runpy; sys.path.insert(0, %r); import word; "
           "word.Converter.__init__.__defaults__ = (%r, %r, word.SECONDS); "
           "sys.argv = ['pdfgate.py'] + sys.argv[1:]; runpy.run_path(%r, run_name='__main__')"
           % (GATEWAY, sock, sock, os.path.join(GATEWAY, "pdfgate.py")))
    p = subprocess.Popen([sys.executable, "-c", run, "--bind", "127.0.0.1", "--port", str(port),
                          "--aerapdf", AERAPDF, "--fonts", FONTS, "--source", os.path.join(work, "SOURCE"), "-v"],
                         stderr=open(os.path.join(work, "pdfgate.log"), "w"))
    time.sleep(1)
    return p, port


def run(work, machine, port, there=True):
    r = speed.Rig(os.path.join(work, machine.replace(":", "_") + ("" if there else "-nogate")), machine,
                  display=os.environ.get("XDISPLAY", ":93"))
    bad = []
    try:
        r.extra += r.m.network()
        os.makedirs(os.path.join(r.hd, "EPDF"))
        os.makedirs(os.path.join(r.hd, "DOCS"))
        shutil.copy(os.path.join(TOP, "binary", "EPDF.PRG"), os.path.join(r.hd, "EPDF", "EPDF.PRG"))
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        shutil.copy(docx(work), os.path.join(r.hd, "DOCS", "REPORT.DOCX"))
        r.write("EPDF/epdf.inf", "GATE=127.0.0.1\nGATEPORT=%d\n" % port if there else "")
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\DOCS\\REPORT.DOCX\n")
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG", ready="EPDF pages-tick")    # (no Gateway: its alert before "started")
        if not there:
            time.sleep(8)
            r.still()
            r.shot("no-gate")
            r.key("Return")           # (the alert's Settings: its default)
            time.sleep(4)
            r.still()
            r.shot("settings")
            r.key("Escape")           # (Settings cancelled: no address, nothing sent)
            time.sleep(4)
            con = r.console()
            if "EPDF word started" in con:
                bad.append("sent with no Gateway given")
            if "EPDF word" not in con and "EPDF started" not in con:
                bad.append("EPDF stuck after the alert")
        else:
            end = time.time() + 600
            while time.time() < end and "EPDF gateway-done" not in r.console():
                time.sleep(1)
            end = time.time() + 120
            while time.time() < end and "EPDF page 1 " not in r.console():
                time.sleep(1)
            time.sleep(4)
            r.still()
            r.shot("opened")
            con = r.console()
            if "EPDF word started" not in con:
                bad.append("not sent to the Gateway: %s" % [l for l in con.splitlines() if "word" in l])
            if "EPDF gateway-done 0" not in con:
                bad.append("not converted: %s" % [l for l in con.splitlines() if "gateway" in l][-3:])
            if "EPDF page 1 " not in con:
                bad.append("the PDF wasn't opened")
            if "EPDF word-opened REPORT.DOCX" not in con:
                bad.append("not opened under REPORT.DOCX: %s" % [l for l in con.splitlines() if "word" in l])
        print("%s%s: %s  (%s)" % (r.describe(), "" if there else ", no Gateway", "ok" if not bad else "; ".join(bad),
                                  r.shots))
    finally:
        r.stop()
        r.m.stop()
    return bad


def main(argv):
    if not argv:
        sys.exit(__doc__)
    work = os.path.abspath(argv[0])
    os.makedirs(work, exist_ok=True)
    if not shutil.which("soffice"):
        sys.exit("word.py: no LibreOffice (soffice) on this computer")
    g, port = gateway(work)
    bad = []
    try:
        for m in argv[1:] or ["ST:mono"]:
            bad += run(work, m, port)
            bad += run(work, m, port, there=False)
    finally:
        g.terminate()
    for b in bad:
        print("FAIL", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
