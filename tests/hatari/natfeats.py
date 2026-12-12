# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""NATFEATS=1 in the INF beside each EPDF.PRG and ECONVERT.PRG of a rig's hard
disk, before it starts: EPDF and EConvert look for NatFeats (the emulator's
console, where the rigs read their log lines) only when their INF asks (decided
15 Nov 2026). An INF the rig wrote keeps its lines, NATFEATS
first; one that has it already is left as it is; where there is none, one is
made in lowercase (6.6). The test programs (ROVLTEST, CONVTEST, MEASURE...)
and the rigs' builds (build/aprof, build/times) have NatFeats on in their code.

Each EPDF.PRG also gets the overlays it loads when a command needs them,
epdfnet.ovl, epdfedit.ovl, epdflib.ovl, epdfpic.ovl and epdfui.ovl (src/gem/epovl.h), beside it as a release has
them, where the rig hasn't put its own: the FireBee's from binary/fb/ beside
the FireBee's EPDF.PRG, else binary/'s. EPDF_OVL=none leaves them out (the
rigs' "missing" case).
"""
import filecmp
import os

TOP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OVLS = ("epdfnet.ovl", "epdfedit.ovl", "epdflib.ovl", "epdfpic.ovl", "epdfui.ovl")


def overlays(root, prg):
    """the overlays beside the EPDF.PRG at root/prg"""
    if os.environ.get("EPDF_OVL") == "none":
        return
    fb = os.path.join(TOP, "binary", "fb")
    src = fb if os.path.exists(os.path.join(fb, "EPDF.PRG")) and \
        filecmp.cmp(os.path.join(root, prg), os.path.join(fb, "EPDF.PRG"), shallow=False) else os.path.join(TOP, "binary")
    alt = os.path.dirname(os.environ.get("EPDF_PRG", ""))
    if alt and os.path.exists(os.path.join(alt, OVLS[0])):
        src = alt                       # (another build's: its own overlays, which suit it)
    have = set(f.lower() for f in os.listdir(root))
    for o in OVLS:
        if o not in have and os.path.exists(os.path.join(src, o)):
            with open(os.path.join(src, o), "rb") as f, open(os.path.join(root, o), "wb") as t:
                t.write(f.read())

PROGS = (("epdf.prg", "epdf.inf"), ("econvert.prg", "econvert.inf"))


def on(hd):
    for root, _dirs, files in os.walk(hd):
        low = dict((f.lower(), f) for f in files)
        for prg, inf in PROGS:
            if prg not in low:
                continue
            if prg == "epdf.prg":
                overlays(root, low[prg])
            p = os.path.join(root, low.get(inf, inf))
            old = open(p, "rb").read() if os.path.exists(p) else b""
            if b"NATFEATS=" in old:
                continue
            nl = b"\r\n" if (b"\r\n" in old or not old) else b"\n"
            with open(p, "wb") as f:
                f.write(b"NATFEATS=1" + nl + old)
