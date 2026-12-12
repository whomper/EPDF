#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""epdfpic.ovl, the JPX and JBIG2 decoders (src/gem/epovl.c), on a book of
JBIG2 scans made here (tests/jbig2.py's coder: a page each, no text):

    picovl.py WORK [MACHINE...]        (default: ST:mono Falcon-4:16)
    picovl.py WORK --case CASE [MACHINE...]

  book      every page read and its picture made while the reader pages
            through: epdfpic.ovl loaded once ("ovl-load"), not given back
            between pages (a scan book mustn't load it a page at a time),
            given back when the document closes at ^Q at the latest
  missing   no epdfpic.ovl beside EPDF.PRG: one "ovl-failed epdfpic.ovl
            missing" (not tried again for the next pages), no picture
            made, no alert (^Q quits)

Each run ends with ^Q: out of the AES, and no CRASH.LOG.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(TOP, "tests"))
import importlib.util  # noqa: E402
import natfeats  # noqa: E402
import jbig2  # noqa: E402 (tests/jbig2.py: the MQ coder and a page's stream)
_spec = importlib.util.spec_from_file_location("aera_speed", os.path.join(TOP, "common", "tests", "speed", "speed.py"))
speed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(speed)

CASES = ("book", "missing")
MACHINES = ("ST:mono", "Falcon-4:16")
PAGES = 5
W, H = 320, 200


def book(path):
    """PAGES pages, each one JBIG2 picture filling it (a scan, no text)"""
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", None]
    kids = []
    for p in range(PAGES):
        img = jbig2.picture(W, H, 100 + p)
        jb2 = jbig2.stream(W, H, 0, jbig2.AT_DEFAULT[0], jbig2.encode_generic(img, W, H, 0, jbig2.AT_DEFAULT[0], False))
        n = len(objs) + 1          # this page's object; its content n+1, its picture n+2
        kids.append(n)
        objs.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] /Resources << /XObject << /Im %d 0 R >> >>"
                    b" /Contents %d 0 R >>" % (W, H, n + 2, n + 1))
        c = b"q %d 0 0 %d 0 0 cm /Im Do Q" % (W, H)
        objs.append(b"<< /Length %d >>\nstream\n" % len(c) + c + b"\nendstream")
        objs.append(b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /BitsPerComponent 1 /ColorSpace /DeviceGray"
                    b" /Filter /JBIG2Decode /Length %d >>\nstream\n" % (W, H, len(jb2)) + jb2 + b"\nendstream")
    objs[1] = b"<< /Type /Pages /Kids [%s] /Count %d >>" % (b" ".join(b"%d 0 R" % k for k in kids), PAGES)
    out = bytearray(b"%PDF-1.5\n")
    offs = []
    for i, o in enumerate(objs):
        offs.append(len(out))
        out += b"%d 0 obj\n" % (i + 1) + o + b"\nendobj\n"
    x = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for o in offs:
        out += b"%010d 00000 n \n" % o
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, x)
    open(path, "wb").write(bytes(out))


def wait(r, what, most, after=0):
    end = time.time() + most
    while time.time() < end and what not in r.console()[after:]:
        time.sleep(1)
    return what in r.console()[after:]


def lines(r, what, after=0):
    return [ln.strip() for ln in r.console()[after:].splitlines() if ln.startswith("EPDF " + what)]


def run(work, machine, case):
    bad = []
    r = speed.Rig(os.path.join(work, case + "-" + machine.replace(":", "_")), machine,
                  display=os.environ.get("XDISPLAY", ":94"))
    try:
        d = os.path.join(r.hd, "EPDF")
        os.makedirs(d, exist_ok=True)
        r.put(os.environ.get("EPDF_PRG") or os.path.join(TOP, "binary", "EPDF.PRG"), "EPDF")
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        book(os.path.join(r.hd, "SCANS.PDF"))
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\SCANS.PDF\n")
        natfeats.on(r.hd)
        if case == "missing":
            for f in os.listdir(d):
                if f.lower() == "epdfpic.ovl":
                    os.remove(os.path.join(d, f))
        r.start("C:\\LAUNCH.PRG", ready="EPDF started", boot=600)
        if not wait(r, "EPDF page %d " % PAGES, 300):
            bad.append("the document wasn't read")
            raise RuntimeError
        for p in range(PAGES):
            if case == "book":
                end = time.time() + 240
                while time.time() < end and len(lines(r, "picture ready")) < p + 1:
                    time.sleep(1)
                if len(lines(r, "picture ready")) < p + 1:
                    bad.append("page %d's picture wasn't made" % (p + 1))
                    break
            else:
                time.sleep(4)
            if p + 1 < PAGES:
                r.key("ctrl+Right")       # (the next page)
                time.sleep(2)
        r.shot("last")
        loads, frees = lines(r, "ovl-load epdfpic.ovl"), lines(r, "ovl-free epdfpic.ovl")
        failed = lines(r, "ovl-failed epdfpic.ovl")
        if case == "book":
            if len(loads) != 1 or frees:
                bad.append("%d loads and %d gives back before the quit, not 1 and 0" % (len(loads), len(frees)))
        else:
            if len(failed) != 1 or not failed[0].endswith(" missing"):
                bad.append("ovl-failed %s, not once missing" % failed)
            if loads or lines(r, "picture ready"):
                bad.append("a picture made without epdfpic.ovl")
        for ln in lines(r, "ovl-"):
            print("  " + ln)
        r.key("ctrl+q")
        if not wait(r, "EPDF quit out of the AES", 120):
            bad.append("^Q: not out of the AES (an alert up?)")
        time.sleep(3)
        for root, _, files in os.walk(r.hd):
            if any(f.lower() == "crash.log" for f in files):
                bad.append("a CRASH.LOG in %s" % os.path.relpath(root, r.hd))
    except RuntimeError:
        pass
    finally:
        r.stop()
    print("%s, %s: %s" % (r.describe(), case, "; ".join(bad) if bad else "ok"))
    return bad


def main(argv):
    if not argv:
        sys.exit(__doc__)
    work, rest = argv[0], argv[1:]
    cases = CASES
    if rest[:1] == ["--case"]:
        cases, rest = (rest[1],), rest[2:]
    bad = []
    for m in rest or MACHINES:
        for c in cases:
            bad += run(work, m, c)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
