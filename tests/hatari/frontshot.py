#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""the front page's two pictures (the family's 1.5): EPDF on the reference
configuration (erz.py: a Falcon with TOS 4.04, 4 MB, NVDI, 640 x 480 in
256 colours), made by this rig, never by hand:

    frontshot.py WORK            (the pictures: WORK/pages.png, WORK/text.png)

The document is the corpus's gen-orbit (tools/gen_orbit.py: words written
for it, NASA's public-domain photographs, a highlight). EPDF opens it on the
Gateway (pdfgate.py from gateway/ with build/econvert, as gateway.py runs
it), so the copy is made for this screen's pens and carries the Optimised
badge; the window fills the screen with the page strip at its left. The
first picture is View > Pages on page 1, the second the text view of the
same page, reflowed. Both are saved as palette PNGs, 640 x 480.
"""
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(TOP, "tools"))
import erz  # noqa: E402
import gateway  # noqa: E402
import natfeats  # noqa: E402
from prepared import differ  # noqa: E402
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("aera_speed", os.path.join(TOP, "common", "tests", "speed", "speed.py"))
speed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(speed)

DOC = os.path.join(TOP, "build", "pdfs", "gen-orbit.pdf")


def palette_png(src, dest):
    """the screen's shot as a palette PNG (the Falcon's 256 pens at most)"""
    from PIL import Image
    im = Image.open(src).convert("RGB")
    if im.size != (640, 480):
        im = im.resize((640, 480), Image.NEAREST)
    n = len(im.getcolors(1 << 24))
    im.quantize(colors=min(256, n), method=Image.Quantize.MAXCOVERAGE, dither=Image.Dither.NONE).save(dest, optimize=True)
    return n


def park(r):
    """the pointer out of the way: its tip in the screen's last pixel, the
    arrow clipped off (the family's 1.5)"""
    g = dict(l.split("=") for l in r.xdo("getwindowgeometry", "--shell", r.win()).split())
    r.xdo("mousemove", str(int(g["X"]) + int(g["WIDTH"]) - 1), str(int(g["Y"]) + int(g["HEIGHT"]) - 1))
    time.sleep(0.5)


def wait_for(r, text, most, count=1):
    end = time.time() + most
    while time.time() < end and r.console().count(text) < count:
        time.sleep(1)
    return r.console().count(text) >= count


def run(work):
    if not os.path.exists(DOC):
        import gen_orbit
        os.makedirs(os.path.dirname(DOC), exist_ok=True)
        gen_orbit.generate(DOC, os.path.join(os.path.dirname(DOC), "photos"))
    subprocess.run(["make", "-s", "-C", TOP, "build/econvert"], check=True)
    gate, port, _log = gateway.gateway(work)
    r = speed.Rig(os.path.join(work, "falcon"), erz.MACHINE, display=os.environ.get("XDISPLAY", ":91"))
    bad = []
    try:
        r.extra += r.m.network(None)
        d = os.path.join(r.hd, "EPDF")
        os.makedirs(d)
        os.makedirs(os.path.join(r.hd, "DOCS"))
        shutil.copy(os.path.join(TOP, "binary", "EPDF.PRG"), os.path.join(d, "EPDF.PRG"))
        shutil.copy(os.path.join(TOP, "binary", "render.ovl"), os.path.join(d, "RENDER.OVL"))
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        shutil.copy(DOC, os.path.join(r.hd, "DOCS", "ORBIT.PDF"))
        # the window over the whole desktop, under the menu bar
        r.write("EPDF/epdf.inf", "GATEWAY=1\nGATE=127.0.0.1\nGATEPORT=%d\nPAGESTRIP=1\nGWPAGES=colour\n"
                "WINDOW=0,19,640,461\n" % port)
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\DOCS\\ORBIT.PDF\n")
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG", ready="EPDF started")
        if not wait_for(r, "EPDF gateway-done", 1200):
            bad.append("the Gateway's copy didn't come")
        elif "EPDF gateway-done 0" not in r.console():
            bad.append([l for l in r.console().splitlines() if "gateway-done" in l][-1])
        else:
            # the copy read, its pictures and the strip's previews made
            wait_for(r, "EPDF page ", 300, r.console().count("EPDF page ") + 4)
            time.sleep(20)
            park(r)
            r.still(60)
            text = r.shot("text")
            r.click(184, 8)
            time.sleep(1.5)
            if differ(text, r.shot("view-menu")) < 500:
                bad.append("the View menu didn't drop")
            r.click(204, 44)
            if not wait_for(r, "EPDF pages 1", 30):
                bad.append("View > Pages didn't come on")
            time.sleep(20)
            park(r)
            r.still(120)
            pages = r.shot("pages")
            if differ(text, pages) < 20000:
                bad.append("View > Pages: the window didn't show a page")
            print("  pages.png: %d colours; text.png: %d colours"
                  % (palette_png(pages, os.path.join(work, "pages.png")), palette_png(text, os.path.join(work, "text.png"))))
            if "EPDF opening gate" not in r.console():
                bad.append("the Gateway's copy wasn't opened")
        print("%s: %s  (%s)" % (r.describe(), "ok" if not bad else "; ".join(map(str, bad)), work))
    finally:
        r.stop()
        r.m.stop()
        gate.kill()
        gate.wait()
    return bad


def main(argv):
    if not argv:
        sys.exit(__doc__)
    erz.setup()
    os.makedirs(argv[0], exist_ok=True)
    return 1 if run(os.path.abspath(argv[0])) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
