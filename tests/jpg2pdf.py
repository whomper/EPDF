#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""A JPEG converted to an optimised PDF (decided 29 Nov 2026: one JPEG,
one PDF; its page shaped as the photo shows, the longer side 842 points,
A4's; a photo stored on its side turned upright by its EXIF orientation;
nothing of the camera's in the file). The photos are made here from
scratch with Pillow: a picture whose four corners are four colours, saved
baseline, progressive, grey and CMYK, and stored turned with EXIF
orientations 3, 6 and 8 (an EXIF block with a made-up GPS position and
camera name). Each goes through build/econvert; its PDF must be a
converted one (catalog /AERA, no /Source) of one page whose MediaBox has
the photo's shape with 842 its longer side, whose picture (pdfimages) has
the corners' colours where the upright photo has them, and which holds no
"Exif", no GPS block and no camera name. Needs build/econvert, Pillow and
poppler-utils (make test)."""
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EC = os.path.join(TOP, "build", "econvert")
FONTS = os.path.join(TOP, "third_party", "liberation", "fonts")
CAMERA = "MadeUpCam 3000"
CORNERS = {"tl": (220, 30, 30), "tr": (30, 200, 30), "bl": (30, 30, 220), "br": (230, 230, 30)}


def upright(w=480, h=320):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (w, h), (128, 128, 128))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w // 2 - 1, h // 2 - 1], fill=CORNERS["tl"])
    d.rectangle([w // 2, 0, w - 1, h // 2 - 1], fill=CORNERS["tr"])
    d.rectangle([0, h // 2, w // 2 - 1, h - 1], fill=CORNERS["bl"])
    d.rectangle([w // 2, h // 2, w - 1, h - 1], fill=CORNERS["br"])
    return im


def exif_with(orient):
    from PIL import Image
    ex = Image.Exif()
    ex[0x0112] = orient
    ex[0x0110] = CAMERA                     # Model
    gps = {1: "N", 2: (32.0, 4.0, 30.0), 3: "E", 4: (34.0, 46.0, 50.0)}
    ex[0x8825] = gps                        # GPSInfo
    return ex.tobytes()


# how to store an upright picture so that orientation o shows it upright
STORE = {1: None, 3: 3, 6: 2, 8: 4}       # PIL transpose: ROTATE_180=3, ROTATE_90=2 (anticlockwise), ROTATE_270=4


def corners_of(png):
    from PIL import Image
    im = Image.open(png).convert("RGB")
    w, h = im.size
    pick = lambda x, y: im.getpixel((int(x * w), int(y * h)))
    return {"tl": pick(.25, .25), "tr": pick(.75, .25), "bl": pick(.25, .75), "br": pick(.75, .75)}, (w, h)


def picture_of(pdf):
    """the text view's picture (the page's text's picture line): its
    corners' colours and its size, from its object as stored"""
    from PIL import Image
    st = subprocess.run([EC, "--store", pdf, "1"], capture_output=True).stdout
    m = re.search(rb"\x7f(\d+) ", st)
    if not m:
        return None, (1, 1)
    num = m.group(1).decode()
    dic = subprocess.run(["qpdf", "--show-object=" + num, pdf], capture_output=True, text=True).stdout
    raw = subprocess.run(["qpdf", "--show-object=" + num, "--filtered-stream-data", pdf], capture_output=True).stdout
    w = int(re.search(r"/Width (\d+)", dic).group(1))
    h = int(re.search(r"/Height (\d+)", dic).group(1))
    if "/DCTDecode" in dic:
        import io
        im = Image.open(io.BytesIO(raw)).convert("RGB")
    elif "/Indexed" in dic:
        pal = bytes.fromhex(re.search(r"/Indexed /DeviceRGB \d+ <([0-9a-fA-F]+)>", dic).group(1))
        im = Image.frombytes("P", (w, h), raw[:w * h])
        im.putpalette(pal + bytes(768 - len(pal)))
        im = im.convert("RGB")
    else:
        im = Image.frombytes("L", (w, h), raw[:w * h]).convert("RGB")
    pick = lambda x, y: im.getpixel((int(x * w), int(y * h)))
    return {"tl": pick(.25, .25), "tr": pick(.75, .25), "bl": pick(.25, .75), "br": pick(.75, .75)}, (w, h)


def near(a, b, tol=70):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def main():
    try:
        import PIL  # noqa: F401
    except ImportError:
        print("jpg2pdf: SKIPPED (no Pillow)")
        return 0
    if not shutil.which("pdfimages"):
        print("jpg2pdf: SKIPPED (no pdfimages)")
        return 0
    if not os.path.exists(EC):
        sys.exit("jpg2pdf: build/econvert first")
    bad = []
    cases = []
    with tempfile.TemporaryDirectory() as d:
        up = upright()
        # (name, file, how it shows: w x h)
        f = os.path.join(d, "base.jpg")
        up.save(f, quality=90, exif=exif_with(1))
        cases.append(("baseline", f, up.size))
        f = os.path.join(d, "prog.jpg")
        up.save(f, quality=90, progressive=True)
        cases.append(("progressive", f, up.size))
        f = os.path.join(d, "grey.jpg")
        up.convert("L").save(f, quality=90)
        cases.append(("grey", f, up.size))
        f = os.path.join(d, "cmyk.jpg")
        up.convert("CMYK").save(f, quality=90)
        cases.append(("cmyk", f, up.size))
        for o in (3, 6, 8):
            f = os.path.join(d, "orient%d.jpg" % o)
            up.transpose(STORE[o]).save(f, quality=90, exif=exif_with(o))
            from PIL import Image, ImageOps
            shown = ImageOps.exif_transpose(Image.open(f)).convert("RGB")     # (the case itself right)
            if shown.size != up.size or not near(shown.getpixel((up.size[0] // 4, up.size[1] // 4)), CORNERS["tl"]):
                bad.append("orientation %d: the case isn't stored as it says" % o)
            cases.append(("orientation %d" % o, f, up.size))
        for name, src, (sw, sh) in cases:
            out = os.path.join(d, os.path.basename(src)[:-4] + ".pdf")
            r = subprocess.run([EC, "--fonts", FONTS, "--pages", "mono", src, out], capture_output=True, text=True)
            if r.returncode or not os.path.exists(out):
                bad.append("%s: not converted: %s" % (name, r.stderr.strip()[-200:]))
                continue
            t = open(out, "rb").read()
            if b"/AERAPrepared" not in t or b"/Source" in t:
                bad.append("%s: not a converted PDF, or one with a /Source" % name)
            for leak in (b"Exif", CAMERA.encode(), b"\x88\x25"):
                if leak in t:
                    bad.append("%s: the file holds %r" % (name, leak))
            if glob.glob(os.path.join(d, "*.pd$")) or glob.glob(os.path.join(d, "*.PD$")):
                bad.append("%s: its wrapper was left" % name)
            m = re.search(rb"/MediaBox \[0 0 ([\d.]+) ([\d.]+)\]", t)
            if not m:
                bad.append("%s: no MediaBox" % name)
            else:
                pw, ph = float(m.group(1)), float(m.group(2))
                want = (842.0, 842.0 * sh / sw) if sw >= sh else (842.0 * sw / sh, 842.0)
                if abs(pw - want[0]) > 1 or abs(ph - want[1]) > 1:
                    bad.append("%s: MediaBox %gx%g, not %gx%g" % (name, pw, ph, want[0], want[1]))
            n = int(re.search(rb"/Count (\d+)", t).group(1)) if re.search(rb"/Count (\d+)", t) else 0
            if n != 1:
                bad.append("%s: %d pages" % (name, n))
            # (decided 17 Dec 2026: a photo is its own page, no whole-page copies of it: a
            # small JPEG converted had grown to twice its size)
            if len(t) > 2 * os.path.getsize(src) + 20000:
                bad.append("%s: %d bytes from a %d-byte photo" % (name, len(t), os.path.getsize(src)))
            got, size = picture_of(out)
            if got and abs(size[0] / size[1] - sw / sh) > 0.05:
                bad.append("%s: its picture %dx%d, not the photo's shape" % (name, size[0], size[1]))
            if not got:
                bad.append("%s: no picture of the photo's shape in it" % name)
            elif name != "grey":
                for k, col in CORNERS.items():
                    if not near(got[k], col):
                        bad.append("%s: its %s corner %r, not %r" % (name, k, got[k], col))
    for m in bad:
        print("FAIL  " + m)
    print("jpg2pdf: %s" % ("ok" if not bad else "FAILED (%d)" % len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
