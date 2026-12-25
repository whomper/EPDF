#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""EConvert's Gateway mode on an emulated Atari against the Gateway's
protocol on this computer (decided 7 Nov 2026):

    [PDFGATE=FOLDER|none] gateway.py WORK [MACHINE...]   (ST:mono)

The Atari's network is the family's FAKESTNG and its serial bridge
(machines.py network()); the Gateway is EPDF's stand-in for it,
tests/pigate/fakegate.py, with this build's converter (build/econvert), at
127.0.0.1, when there is no pdfgate.py to run (PDFGATE=none). By default
the Gateway is pdfgate.py itself from EPDF's read-only gateway/ copy
(tools/sync-gateway.sh; PDFGATE=FOLDER for another): pdfgate is EPDF's
protocol and EPDF tests every change to it (guidelines 1.2, decided 8 Nov
2026). EConvert
starts with CONVERT=gateway and two PDFs; Return converts. Checked:
- both come back, and each is byte for byte what build/econvert writes on
  its own with the sizes EConvert sent ("gateway-sizes" in its log), then
  an update naming the original (/Source /Path: EPDF draws its pages from
  it);
- an ST shows This Atari disabled (shot), and converts nothing itself;
- the Gateway's log names no file;
- GW_PAGES=colouronly: EConvert's Colour pages reach the converter as such;
- GW_PREVIEWS=1: EConvert with Page previews ticked (PREVIEWS=1) and EPDF
  with View > Page strip shown ask for thumbs=1 (AERA-Gateway 1.48 on):
  every page of the copies carries its /Thumb, byte for byte econvert's
  own with --thumbs;
- a Gateway that isn't there: the alert, and the files stay in the list.
GW_EPDF="GWPAGES=both GWPHOTOS=jpeg" (EPDF's Settings > Gateway, decided 20 Nov
2026, in its INF): EPDF's copy is econvert's own with those.
Then EPDF with Open on the Gateway ticked (GATEWAY=1): a book opened is
shown, converted by the Gateway meanwhile into EPDF's own copy beside the
program (gate1.pdf: byte for byte the direct conversion with EPDF's sizes;
no folder atari beside the PDF, decided 8 Nov 2026) and opened in its place
(the Optimised badge: a shot); no Gateway: the alert, the book stays
shown.
GW_MULTI=1: EPDF with Open on the Gateway and four PDFs opened at once
(each its window, the copies converted one after another): every copy is
opened in its window and none fails ("cannot open the file": 2.60 deleted
a window's copy while it was still opening behind the front one, 9 Dec
2026).
"""
import os
import re
import shutil
import subprocess
import sys
import time
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from pdfgen import make_pdf, book  # noqa: E402
import showcase  # noqa: E402
import natfeats  # noqa: E402 (NATFEATS=1 in the programs' INFs)
_spec = importlib.util.spec_from_file_location("aera_speed", os.path.join(TOP, "common", "tests", "speed", "speed.py"))
speed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(speed)

FONTS = os.path.join(TOP, "third_party", "liberation", "fonts")


# the converter the Gateway runs: build/econvert, or AERAPDF= (AERA-Gateway's
# aerapdf built from its pdf/, which must write what build/econvert writes)
AERAPDF = os.environ.get("AERAPDF") or os.path.join(TOP, "build", "econvert")


def ARGS_NOTED(work):
    return os.path.join(work, "aerapdf-args.jsonl")


def noted_calls(work):
    """each converter call's options, in order (the wrapper's notes)"""
    import json
    p = ARGS_NOTED(work)
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []


def replay_same(src, call, got, work):
    """got is byte for byte build/econvert's own conversion of src with the
    options the Gateway gave the converter for it (call: its argv but the
    input and output, --progress and --password-fd left out)"""
    want = os.path.join(work, "replay-" + os.path.basename(src))
    opts = [a for a in call[:-2] if a != "--progress"]
    subprocess.run([os.path.join(TOP, "build", "econvert")] + opts + [src, want], check=True,
                   stdout=subprocess.DEVNULL)
    return os.path.exists(got) and open(got, "rb").read() == open(want, "rb").read()


def opt(call, name):
    return call[call.index(name) + 1] if name in call else None


def free_port():
    import socket
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def gateway(work):
    """the Gateway on 127.0.0.1 with build/econvert, AERA-Gateway's pdfgate
    (PDFGATE) or the stand-in: (process, port, log path)"""
    port = free_port()
    log = os.path.join(work, "pdfgate.log")
    gate = os.environ.get("PDFGATE", os.path.join(TOP, "gateway"))
    if gate == "none" or not os.path.exists(os.path.join(gate, "pdfgate.py")):
        gate = None
    # the converter through a wrapper that notes each call's options, so a
    # copy is compared with build/econvert given exactly those (EPDF 2.60
    # sends the screen's pens, column and aspect on an automatic open too)
    wrap = os.path.join(work, "aerapdf-noted")
    with open(wrap, "w") as f:
        f.write("#!/usr/bin/env python3\nimport json, os, sys\n"
                "open(%r, 'a').write(json.dumps(sys.argv[1:]) + '\\n')\n"
                "os.execv(%r, [%r] + sys.argv[1:])\n" % (ARGS_NOTED(work), AERAPDF, AERAPDF))
    os.chmod(wrap, 0o755)
    if gate:
        with open(os.path.join(work, "SOURCE"), "w") as f:
            f.write("rig\n")
        p = subprocess.Popen([sys.executable, os.path.join(gate, "pdfgate.py"), "--bind", "127.0.0.1",
                              "--port", str(port), "--aerapdf", wrap,
                              "--fonts", FONTS, "--source", os.path.join(work, "SOURCE"), "-v"],
                             stderr=open(log, "w"))
    else:
        p = subprocess.Popen([sys.executable, os.path.join(TOP, "tests", "pigate", "fakegate.py"),
                              "--port", str(port), "--aerapdf", wrap,
                              "--fonts", FONTS, "--log", log])
    print("the Gateway: %s" % ("pdfgate.py from " + gate if gate else "EPDF's stand-in, tests/pigate/fakegate.py"))
    time.sleep(1)
    return p, port, log


def run(work, machine, port, there=True):
    r = speed.Rig(os.path.join(work, machine.replace(":", "_") + ("" if there else "-none")), machine,
                  display=os.environ.get("XDISPLAY", ":91"))
    bad = []
    names = ("ONE.PDF", "TWO.PDF")
    try:
        r.extra += r.m.network()
        os.makedirs(os.path.join(r.hd, "ECONV"))
        os.makedirs(os.path.join(r.hd, "OUT"))
        shutil.copy(os.environ.get("ECONVERT_PRG") or os.path.join(TOP, "binary", "ECONVERT.PRG"),
                    os.path.join(r.hd, "ECONV", "ECONVERT.PRG"))
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        showcase.cut(os.path.join(r.hd, names[0]))     # (pictures, drawings, fonts: the hub's cut)
        make_pdf(os.path.join(r.hd, names[1]), book(5))
        # (OPTIMIZE=size: no pens=, so the copies are econvert's own without
        # --pens-hex; tests/pigate/run.sh checks pens= byte for byte)
        r.write("ECONV/ECONVERT.INF", "WRITETO=C:\\OUT\nCONVERT=gateway\nGATE=127.0.0.1\nGATEPORT=%d\nPAGES=%s\nOPTIMIZE=size\n%s" %
                (port if there else 1, PAGES, "PREVIEWS=1\n" if THUMBS else ""))
        r.write("LAUNCH.TXT", "C:\\ECONV\\ECONVERT.PRG\nC:\\%s C:\\%s\n" % names)
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG", ready="ECONVERT started")
        end = time.time() + 120
        while time.time() < end and "ECONVERT started" not in r.console():
            time.sleep(1)
        time.sleep(4)
        r.still()
        r.shot("before")
        r.key("Return")
        end = time.time() + 600
        while time.time() < end and "ECONVERT batch-done" not in r.console():
            time.sleep(2)
        time.sleep(3)
        r.still()
        r.shot("done")
        con = r.console()
        if not there:
            if "ECONVERT gateway-off" not in con:
                bad.append("no Gateway: not said so")
            if "ECONVERT files 2" not in con.split("ECONVERT batch-done")[-1] and \
                    "ECONVERT files" in con.split("ECONVERT batch-done")[-1]:
                bad.append("no Gateway: the files left the list")
            r.key("Return")
            time.sleep(2)
        else:
            sizes = [l.split()[2:4] for l in con.splitlines() if l.startswith("ECONVERT gateway-sizes")]
            for n in names:
                if "ECONVERT converted %s 0" % n not in con:
                    bad.append("%s not converted" % n)
                    continue
                if not sizes:
                    bad.append("no sizes logged")
                    break
                got = os.path.join(r.hd, "OUT", n)
                want = os.path.join(r.work, "direct-" + n)
                subprocess.run([os.path.join(TOP, "build", "econvert"), "--fonts", FONTS, "--pages", PAGES,
                                "--photos", "indexed", "--pictures", "screen", "--page-width", sizes[0][0],
                                "--picture-width", sizes[0][1]] + (["--thumbs"] if THUMBS else []) +
                               [os.path.join(r.hd, n), want], check=True, stdout=subprocess.DEVNULL)
                # the copy: the direct conversion as the Gateway sent it, then
                # the update that names the original (the catalog's /Source
                # /Path, as EConvert's own conversion writes it: EPDF draws
                # the pages from it, decided 24 Nov 2026)
                data = open(got, "rb").read() if os.path.exists(got) else b""
                direct = open(want, "rb").read()
                path = ("C:\\" + n).replace("\\", "\\\\").encode()
                if not data.startswith(direct):
                    bad.append("%s differs from the direct conversion" % n)
                elif b"/Path (" + path + b")" not in data[len(direct):] or b"/Prev " not in data[len(direct):]:
                    bad.append("%s: no update naming the original after it: %r" % (n, data[len(direct):][:200]))
                else:
                    bad += thumbs_ok(got)
        print("%s%s: %s  (%s)" % (r.describe(), "" if there else ", no Gateway", "ok" if not bad else "; ".join(bad),
                                  r.shots))
    finally:
        r.stop()
        r.m.stop()
    return bad


def thumbs_ok(path):
    """[] if the copy's pages carry a /Thumb each with GW_PREVIEWS, none without"""
    data = open(path, "rb").read()
    pages = len(re.findall(rb"/Type\s*/Page[^s]", data))
    thumbs = len(re.findall(rb"/Thumb \d+ 0 R", data))
    print("  %s: %d of %d pages with a preview" % (os.path.basename(path), thumbs, pages))
    return [] if thumbs == (pages if THUMBS else 0) else ["%s: %d of %d pages with a /Thumb" % (path, thumbs, pages)]


def direct_same(src, sizes, got, work, pages="mono", photos="indexed"):
    """got is byte for byte build/econvert's own conversion of src with sizes
    (pages: EPDF asks for colouronly on a screen of 16 colours or more)"""
    want = os.path.join(work, "direct-" + os.path.basename(src))
    subprocess.run([os.path.join(TOP, "build", "econvert"), "--fonts", FONTS, "--pages", pages,
                    "--photos", photos, "--pictures", "screen", "--page-width", sizes[0],
                    "--picture-width", sizes[1]] + (["--thumbs"] if THUMBS else []) + [src, want],
                   check=True, stdout=subprocess.DEVNULL)
    return os.path.exists(got) and open(got, "rb").read() == open(want, "rb").read()


PAGES = os.environ.get("GW_PAGES", "mono")    # EConvert's whole pages (colouronly: Gateway 1.42)
THUMBS = os.environ.get("GW_PREVIEWS") == "1"   # Page previews and the page strip on (thumbs=1: Gateway 1.48)
RATE = int(os.environ.get("GW_RATE", "0")) or None    # bytes a second on the serial line: the phases' shots
# EPDF's Settings > Gateway (decided 20 Nov 2026) in its INF, e.g. GW_EPDF="GWPAGES=both GWPHOTOS=jpeg":
# the copy byte for byte econvert's with those
GW_EPDF = dict(kv.split("=", 1) for kv in os.environ.get("GW_EPDF", "").split())


def run_epdf(work, machine, port, there=True):
    r = speed.Rig(os.path.join(work, "epdf-" + machine.replace(":", "_") + ("" if there else "-none")), machine,
                  display=os.environ.get("XDISPLAY", ":91"))
    bad = []
    try:
        r.extra += r.m.network(RATE)
        os.makedirs(os.path.join(r.hd, "EPDF"))
        os.makedirs(os.path.join(r.hd, "DOCS"))
        shutil.copy(os.path.join(TOP, "binary", "EPDF.PRG"), os.path.join(r.hd, "EPDF", "EPDF.PRG"))
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        src = os.path.join(r.hd, "DOCS", "BOOK.PDF")
        make_pdf(src, book(4))
        r.write("EPDF/epdf.inf", "GATEWAY=1\nGATE=127.0.0.1\nGATEPORT=%d\n%s%s" % (port if there else 1,
                "PAGESTRIP=1\n" if THUMBS else "", "".join("%s=%s\n" % kv for kv in GW_EPDF.items())))
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\nC:\\DOCS\\BOOK.PDF\n")
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG", ready="EPDF started")
        end = time.time() + 900
        k = 0
        while time.time() < end and "EPDF gateway-done" not in r.console():
            time.sleep(1)
            if RATE and "EPDF gateway started" in r.console() and k < 40:
                k += 1
                if k % 4 == 0:
                    r.shot("phase%02d" % k)     # (GW_RATE: the three phases as they go)
        time.sleep(6)
        r.still()
        r.shot("after")
        con = r.console()
        if not there:
            if "EPDF gateway-done -3" not in con:
                bad.append("no Gateway: not said so")
        else:
            sizes = [l.split()[2:4] for l in con.splitlines() if l.startswith("EPDF gateway-sizes")]
            if "EPDF gateway-done 0" not in con:
                bad.append("not converted")
            elif not sizes:
                bad.append("no sizes logged")
            else:
                # the copy is EPDF's own, beside the program (gate1.pdf to
                # gate8.pdf), never beside the PDF (decided 8 Nov 2026: no
                # pre-save; File > Save Optimised... keeps it)
                ed = os.path.join(r.hd, "EPDF")
                copies = [os.path.join(ed, f) for f in os.listdir(ed) if re.fullmatch(r"(?i)gate[1-8]\.pdf", f)]
                if os.path.exists(os.path.join(r.hd, "DOCS", "atari")) or os.path.exists(os.path.join(r.hd, "DOCS", "ATARI")):
                    bad.append("a folder atari was made beside the PDF")
                if len(copies) != 1:
                    bad.append("EPDF's copy: %s" % sorted(os.listdir(ed)))
                else:
                    call = (noted_calls(work) or [[]])[-1]
                    pages = {"none": "none", "mono": "mono", "colour": "colouronly", "color": "colouronly", "both": "colour"}.get(
                        GW_EPDF.get("GWPAGES"), "colouronly" if machine.split(":")[-1] in ("16", "256") else "mono")
                    want = {"--page-width": sizes[0][0], "--picture-width": sizes[0][1], "--pages": pages,
                            "--photos": GW_EPDF.get("GWPHOTOS", "indexed")}
                    got = dict((k, opt(call, k)) for k in want)
                    if got != want:
                        bad.append("the converter was given %s, not %s" % (got, want))
                    # (the screen's pens on every automatic open since 2.60: 16 on Falcon:16, 2 on ST:mono)
                    pens = opt(call, "--pens-hex")
                    npens = int(machine.split(":")[-1]) if machine.split(":")[-1].isdigit() else 2
                    if not pens or len(pens) != 6 * npens:
                        bad.append("the screen's pens not sent (%s)" % (pens and "%d" % (len(pens) // 6)))
                    if not replay_same(src, call, copies[0], r.work):
                        bad.append("EPDF's copy isn't the direct conversion")
                if not bad:
                    bad += thumbs_ok(copies[0])
            if con.count("EPDF opening") < 2:
                bad.append("the copy wasn't opened after")
        print("EPDF %s%s: %s  (%s)" % (r.describe(), "" if there else ", no Gateway", "ok" if not bad else "; ".join(bad),
                                       r.shots))
    finally:
        r.stop()
        r.m.stop()
    return bad


def run_multi(work, machine, port, n=4):
    """four PDFs at once, each converted by the Gateway into its window"""
    r = speed.Rig(os.path.join(work, "multi-" + machine.replace(":", "_")), machine,
                  display=os.environ.get("XDISPLAY", ":91"))
    bad = []
    try:
        r.extra += r.m.network(RATE)
        os.makedirs(os.path.join(r.hd, "EPDF"))
        os.makedirs(os.path.join(r.hd, "DOCS"))
        shutil.copy(os.path.join(TOP, "binary", "EPDF.PRG"), os.path.join(r.hd, "EPDF", "EPDF.PRG"))
        r.put(os.path.join(TOP, "binary", "LAUNCH.PRG"))
        names = []
        for k in range(n):
            name = "DOC%d.PDF" % (k + 1)
            make_pdf(os.path.join(r.hd, "DOCS", name), book(2 + k))
            names.append("C:\\DOCS\\" + name)
        r.write("EPDF/epdf.inf", "GATEWAY=1\nGATE=127.0.0.1\nGATEPORT=%d\n" % port)
        r.write("LAUNCH.TXT", "C:\\EPDF\\EPDF.PRG\n%s\n" % " ".join(names))
        natfeats.on(r.hd)
        r.start("C:\\LAUNCH.PRG", ready="EPDF started", boot=600)
        end = time.time() + 1200
        while (time.time() < end and r.console().count("EPDF gateway-done") < n
               and "EPDF open-failed" not in r.console()):
            time.sleep(2)
        time.sleep(20)          # (the last copy's open, and the windows behind theirs)
        r.still()
        r.shot("after")
        con = r.console()
        done = con.count("EPDF gateway-done 0")
        failed = [l for l in con.splitlines() if l.startswith("EPDF open-failed")]
        copies = sorted(set(c.lower() for c in re.findall(r"(?im)^EPDF opening (gate\d\.pdf)", con)))
        ed = os.path.join(r.hd, "EPDF")
        there = sorted(f.lower() for f in os.listdir(ed) if re.fullmatch(r"(?i)gate[1-8]\.pdf", f))
        if done != n:
            bad.append("%d of %d converted" % (done, n))
        if failed:
            bad.append("; ".join(failed))
        if len(copies) != n:
            bad.append("copies opened: %s" % copies)
        if there != copies:
            bad.append("copies on the disk %s, opened %s" % (there, copies))
        print("EPDF %s, %d PDFs at once: %s  (%s)" % (r.describe(), n, "ok" if not bad else "; ".join(bad), r.shots))
    finally:
        r.stop()
        r.m.stop()
    return bad


def main(argv):
    if not argv:
        sys.exit(__doc__)
    work = os.path.abspath(argv[0])
    os.makedirs(work, exist_ok=True)
    subprocess.run(["make", "-s", "-C", TOP, "build/econvert"], check=True)
    gate, port, log = gateway(work)
    bad = 0
    try:
        if os.environ.get("GW_MULTI") == "1":
            for m in argv[1:] or ["ST:mono"]:
                bad += bool(run_multi(work, m, port))
            return bad
        for m in argv[1:] or ["ST:mono"]:
            bad += bool(run(work, m, port))
        bad += bool(run(work, (argv[1:] or ["ST:mono"])[0], port, there=False))
        for m in argv[1:] or ["ST:mono"]:
            bad += bool(run_epdf(work, m, port))
        bad += bool(run_epdf(work, (argv[1:] or ["ST:mono"])[0], port, there=False))
    finally:
        gate.kill()
        gate.wait()
    text = open(log).read()
    if any(n in text for n in ("ONE.PDF", "TWO.PDF", "ONE", "TWO")):
        print("FAIL the Gateway's log names a file")
        bad += 1
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
