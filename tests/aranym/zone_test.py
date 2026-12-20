#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""zone_test.py [WORK] [PRG]: Settings > Translate into and Languages... under XaAES.

ARAnyM's 68040 with FreeMiNT, XaAES and MiNTnet (common/tests/aranym/run.py
--inet). EMail 2.48 fixed a kill under XaAES ("MEMORY VIOLATION") on Cancel and
OK of a pick list built over the open Settings window's own tree (20 Dec 2026);
EPDF's pick list (the pop-up) and Languages... are dialogs of their own, in
trees of their own (langs.c's ltree). The rig runs translategate's stand-in
on the tap's address, opens Settings, chooses a language in the pop-up (OK),
opens it and Escapes, opens Languages... (Cancel, then OK), then Cancel and OK
in Settings, and quits: it passes only when EPDF's own "quit -- out of the AES"
line is in epdf.log (an XaAES kill shows in an alert, no log)."""
import os
import socket
import subprocess
import sys
import tempfile
import time

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(os.path.dirname(here))
work = sys.argv[1] if len(sys.argv) > 1 else "/tmp/epdf-zone"
prg = sys.argv[2] if len(sys.argv) > 2 else os.path.join(root, "binary", "EPDF.PRG")
HOST_IP = "192.168.78.1"		# run.py's tap (its HOST_IP)
indir = work.rstrip("/") + "-in"
os.makedirs(indir, exist_ok=True)
s = socket.socket()
s.bind(("127.0.0.1", 0))
port = s.getsockname()[1]
s.close()
with open(os.path.join(indir, "epdf.inf"), "w", newline="") as f:
    f.write("[OPTIONS]\r\nNATFEATS=1\r\nLOG=1\r\nGATE=%s\r\nTRPORT=%d\r\n" % (HOST_IP, port))
state = tempfile.mkdtemp(prefix="zt")
tg = subprocess.Popen([sys.executable, os.path.join(root, "gateway", "translategate.py"), "--bind", "0.0.0.0",
                       "--port", str(port), "--engine", "stand-in", "--state", state, "--models", state,
                       "--allow", "192.168.78.20"],
                      stdout=open(os.path.join(indir, "translategate.log"), "w"), stderr=subprocess.STDOUT)
time.sleep(2)
settings = "click 436 8; wait 2; click 450 28; wait 3"
steps = "; ".join(os.environ.get("ZONE_STEPS", "; ".join([
    "wait 45", settings,
    "click 508 217", "wait 6", "click 455 253", "wait 2",		# Translate into: Hebrew
    "click 508 217", "wait 5", "key Escape", "wait 2",		# the list again, Esc
    "click 470 241", "wait 6", "shot", "click 440 413", "wait 3",	# Languages...: Cancel
    "click 470 241", "wait 6", "click 535 413", "wait 3", "shot",	# Languages...: OK
    "click 480 377", "wait 3",					# Settings: Cancel
    settings, "click 575 377", "wait 3", "shot",		# Settings: OK
    "ctrl q", "wait 5"])).split("; "))
ovl = [os.path.join(os.path.dirname(prg), n) for n in ("epdfui.ovl", "epdfnet.ovl", "epdflib.ovl", "epdfedit.ovl", "epdfpic.ovl")]
try:
    r = subprocess.run([sys.executable, os.path.join(root, "common", "tests", "aranym", "run.py"), work, prg,
                        "--inet", "--copy", os.path.join(indir, "epdf.inf")] + ovl +
                       ["--steps", steps, "--expect-in", "epdf.log", "quit -- out of the AES"])
finally:
    tg.terminate()
sys.exit(r.returncode)
