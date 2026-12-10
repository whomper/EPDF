# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
"""The showcase document (the family's guideline 1.5, decided 10 Dec 2026):
four pages made for EPDF's pictures, a magazine's way, in two columns with
headings, a large colour photograph on each, captions, a pull quote and
one yellow highlight. Its words are written for it; its photographs are
NASA's (public domain: NASA's media guidelines), fetched from NASA's image
library and pinned by their sha256. tools/fetch-corpus.py makes it as
build/pdfs/gen-orbit.pdf.
"""
import hashlib
import os
import urllib.request

NASA = "https://images-assets.nasa.gov/image/%s/%s~medium.jpg"
PHOTOS = {
    "as17-148-22727": "a68408d781f529434e210cf261c43fb529754659e300bbc9385a71441ecc0a83",
    "as08-14-2383": "4326e44ea3266c7dd28a65f17117290ca16000f2a719af32b8c79b0e36e8c058",
    "as11-40-5903": "24bf4ce093822101801f5ba3cad3f84525a5c6a42927b0a29579581c13c691ce",
    "iss040e081008": "5eb6c68dc692c372c0fbe75954db4151b1686ca85cf3883632b78ddf17b21464",
}

NAVY = (0.06, 0.13, 0.30)
ACCENT = (0.85, 0.35, 0.10)

PAGES = [
    {
        "photo": "as17-148-22727", "crop": (0.08, 0.08, 0.92, 0.92), "kicker": "THE WHOLE EARTH",
        "head": "One frame, one planet",
        "stand": ["Three astronauts on their way to the Moon turned a",
                  "camera back towards home, and the picture they took",
                  "became the most reproduced photograph ever made."],
        "caption": "The Earth from Apollo 17, about 29,000 km out, 7 December 1972. Africa and Arabia "
                   "lie at the top, the Antarctic ice cap at the foot. (NASA, AS17-148-22727)",
        "body": [
            ("p", "The crew of Apollo 17 had left Earth orbit only a few hours before. With the Sun "
                  "behind them, the planet below was lit almost from edge to edge, something no crew had "
                  "seen so fully before and none has seen since, because no person has travelled so far "
                  "from home after 1972."),
            ("h", "A planet with no borders"),
            ("p", "What strikes a reader first is what the picture leaves out. There are no lines on it: "
                  "the deserts of North Africa run into the green of the tropics, the clouds of the "
                  "southern ocean wheel round the pole, and the continents are simply where the water is "
                  "not. Within a few years it hung on classroom walls all over the world."),
            ("h", "How it was made"),
            ("p", "The camera was a Hasselblad with an 80 mm lens, loaded with colour film. The picture was "
                  "taken by hand through a window of the spacecraft; nobody on board could be sure it "
                  "would come out until the film was developed after splashdown."),
            ("p", "Printed, it is usually turned so that the south pole is at the bottom, as a map would "
                  "show it. As the crew saw it, the Antarctic was at the top."),
        ],
    },
    {
        "photo": "as08-14-2383", "crop": (0.0, 0.42, 1.0, 1.0), "kicker": "APOLLO 8",
        "head": "Earthrise over the lunar horizon",
        "stand": ["On their fourth orbit of the Moon, the crew of Apollo 8",
                  "saw the Earth come up over the lunar horizon. There was",
                  "a scramble for a camera with colour film in it."],
        "caption": "Earthrise, photographed from lunar orbit on 24 December 1968. The lunar surface "
                   "in the foreground is about 780 km below. (NASA, AS08-14-2383)",
        "quote": "“Oh my God! Look at that picture over there!”",
        "body": [
            ("p", "Apollo 8 was the first crewed flight to leave Earth orbit. Its three astronauts spent "
                  "twenty hours circling the Moon at Christmas 1968, mapping landing sites for the "
                  "missions that would follow."),
            ("h", "Four orbits in"),
            ("p", "The spacecraft was turning when the Earth appeared, small and blue above the grey "
                  "horizon. The first picture was in black and white; the crew found a magazine of "
                  "colour film and took two more as the Earth climbed higher."),
            ("h", "A turning point"),
            ("p", "The picture was taken to show the Moon. It is remembered for showing the Earth: a "
                  "small, bright world alone in the dark. Many date the modern environmental movement "
                  "from the months after it was published."),
            ("p", "The photograph is usually printed as shown here, with the lunar horizon below. In "
                  "the spacecraft the horizon ran up the side of the window."),
        ],
    },
    {
        "photo": "as11-40-5903", "crop": (0.0, 0.0, 1.0, 1.0), "kicker": "APOLLO 11",
        "head": "A visor full of the Moon",
        "stand": ["The best-known picture of a person on the Moon",
                  "shows Buzz Aldrin, and in his visor the man",
                  "who took it."],
        "caption": "Edwin “Buzz” Aldrin at Tranquillity Base, 20 July 1969, photographed by "
                   "Neil Armstrong, who is reflected in the visor. (NASA, AS11-40-5903)",
        "body": [
            ("p", "Neil Armstrong carried the crew's surface camera for most of their two and a half "
                  "hours outside. As a result there are few good photographs of the first man on the "
                  "Moon, and many of the second."),
            ("h", "What the visor shows"),
            ("p", "Look closely at the gold visor and the lunar module stands in it, with Armstrong "
                  "beside it holding the camera. The flag and the long shadows of a low Sun are there "
                  "too: the landing was made early in the lunar morning so that every rock would cast "
                  "a shadow the pilots could judge."),
            ("h", "The colour of the Moon"),
            ("p", "The surface looks grey in nearly every photograph, but the crews described it as "
                  "changing with the angle of the light: a warm tan with the Sun behind them, a "
                  "charcoal grey looking into it."),
            ("p", "The footprints left that day are still there. With no wind and no rain they may "
                  "last a million years."),
        ],
    },
    {
        "photo": "iss040e081008", "crop": (0.0, 0.0, 1.0, 1.0), "kicker": "FROM THE STATION",
        "head": "Sand seas from 400 km up",
        "stand": ["Crews on the International Space Station take",
                  "thousands of photographs of the ground below.",
                  "Deserts are among the most striking."],
        "caption": "Dunes and dry ground photographed from the International Space Station by an "
                   "Expedition 40 crew member in 2014. (NASA, ISS040-E-81008)",
        "body": [
            ("p", "The station circles the Earth about sixteen times a day, and its crews photograph "
                  "the ground for scientists who study coasts, cities, crops and weather. Many of the "
                  "pictures are taken simply because the view is remarkable."),
            ("h", "Reading a desert"),
            ("p", "From orbit, a field of dunes shows the wind that made it. Long ridges lie across "
                  "the wind that built them; where the wind changes with the seasons, stars and chains "
                  "form instead. Darker ground is rock or gravel the sand has left bare."),
            ("h", "Colour without filters"),
            ("p", "The reds and oranges here are the sand's own, from a thin coat of iron oxide on "
                  "each grain. The older the dunes, the redder they tend to be."),
            ("p", "Photographs like this one are kept in a public catalogue with the station's place "
                  "and time when each was taken, so anyone can find the same ground on a map."),
        ],
    },
]


def fetch(cache):
    """the photographs into cache (once), each checked against its pin"""
    os.makedirs(cache, exist_ok=True)
    got = {}
    for pid, pin in PHOTOS.items():
        path = os.path.join(cache, pid + ".jpg")
        if not os.path.exists(path):
            req = urllib.request.Request(NASA % (pid, pid), headers={"User-Agent": "EPDF-corpus-fetch/0.1"})
            with urllib.request.urlopen(req, timeout=120) as r, open(path + ".part", "wb") as f:
                f.write(r.read())
            os.rename(path + ".part", path)
        with open(path, "rb") as f:
            if hashlib.sha256(f.read()).hexdigest() != pin:
                raise IOError("%s: not the pinned photograph" % pid)
        got[pid] = path
    return got


def cropped(path, box, cache):
    """the photograph cut to box (fractions of its width and height), a JPEG
    again for the PDF (DCT, as most PDFs carry their photographs)"""
    from PIL import Image
    im = Image.open(path).convert("RGB")
    w, h = im.size
    out = os.path.join(cache, os.path.basename(path)[:-4] + "-c.jpg")
    im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h))).save(out, quality=88)
    return out


def generate(dest, cache):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Frame, KeepTogether, Paragraph
    from reportlab.pdfgen import canvas
    from PIL import Image

    photos = fetch(cache)
    w, h = A4
    m = 42                                  # margins
    gut = 18                                # the columns' gutter
    colw = (w - 2 * m - gut) / 2
    body = ParagraphStyle("body", fontName="Times-Roman", fontSize=10.5, leading=13.6, spaceAfter=6)
    head = ParagraphStyle("head", fontName="Helvetica-Bold", fontSize=12, leading=15, spaceBefore=4,
                          spaceAfter=3, textColor="#0F214D")
    c = canvas.Canvas(dest, pagesize=A4, pageCompression=1)
    c.setTitle("From Orbit: four photographs")
    c.setAuthor("EPDF's showcase (NASA photographs)")
    for n, pg in enumerate(PAGES):
        # the band at the top
        c.setFillColorRGB(*NAVY)
        c.rect(0, h - 58, w, 58, stroke=0, fill=1)
        c.setFillColorRGB(1, 1, 1)
        c.setFont("Helvetica-Bold", 22)
        c.drawString(m, h - 38, "FROM ORBIT")
        c.setFont("Helvetica", 9)
        c.drawRightString(w - m, h - 36, "Photographs from the space programme  ·  %d / %d" % (n + 1, len(PAGES)))
        # the kicker, the headline and the standfirst
        y = h - 84
        c.setFillColorRGB(*ACCENT)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(m, y, pg["kicker"])
        y -= 28
        c.setFillColorRGB(*NAVY)
        c.setFont("Helvetica-Bold", 26)
        c.drawString(m, y, pg["head"])
        y -= 20
        c.setFillColorRGB(0.2, 0.2, 0.2)
        c.setFont("Times-Italic", 13)
        for k, line in enumerate(pg["stand"]):
            c.drawString(m, y, line)
            if n == 0 and k == 2:
                # (a reader's highlight on the last line of the first page's standfirst)
                tw = c.stringWidth(line, "Times-Italic", 13)
                x0, y0, x1, y1 = m - 1, y - 4, m + tw + 1, y + 12
                c.highlightAnnotation("", (x0, y0, x1, y1), QuadPoints=[x0, y1, x1, y1, x0, y0, x1, y0],
                                      Color=[1, 0.9, 0.2], relative=0)
            y -= 16
        y -= 6
        # the photograph: across both columns, or the right column only (page 3)
        src = cropped(photos[pg["photo"]], pg["crop"], cache)
        iw, ih = Image.open(src).size
        if n == 2:
            pw = colw
            ph = pw * ih / iw
            px, py = m + colw + gut, y - ph
            text_frames = [(m, 60, colw, y - 60), (px, 60, colw, py - 44 - 60)]
        else:
            pw = w - 2 * m
            ph = min(pw * ih / iw, 300)
            pw2 = ph * iw / ih
            px, py = m + (pw - pw2) / 2, y - ph
            pw = pw2
            text_frames = [(m, 60, colw, py - 44 - 60), (m + colw + gut, 60, colw, py - 44 - 60)]
        c.drawImage(src, px, py, pw, ph)
        # its caption
        cap = Paragraph(pg["caption"], ParagraphStyle("cap", fontName="Helvetica-Oblique", fontSize=8,
                                                       leading=10, textColor="#444444"))
        cw_ = pw if n == 2 else w - 2 * m
        cx_ = px if n == 2 else m
        cap.wrapOn(c, cw_, 40)
        cap.drawOn(c, cx_, py - 4 - cap.height)
        # the article in two columns
        story = []
        for k, t in pg["body"]:
            if story and isinstance(story[-1], Paragraph) and story[-1].style is head:
                story[-1] = KeepTogether([story[-1], Paragraph(t, body)])   # (a heading never alone at a column's foot)
            else:
                story.append(Paragraph(t, head if k == "h" else body))
        if "quote" in pg:
            story.insert(3, Paragraph(pg["quote"], ParagraphStyle(
                "q", fontName="Helvetica-Bold", fontSize=13, leading=16, textColor="#D95A1A",
                spaceBefore=6, spaceAfter=8)))
        for fx, fy, fw, fh in text_frames:
            Frame(fx, fy, fw, fh, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0).addFromList(story, c)
        # the foot
        c.setStrokeColorRGB(*NAVY)
        c.setLineWidth(0.6)
        c.line(m, 44, w - m, 44)
        c.setFillColorRGB(0.35, 0.35, 0.35)
        c.setFont("Helvetica", 8)
        c.drawString(m, 32, "Photographs: NASA (public domain). Words written for EPDF's showcase.")
        c.drawRightString(w - m, 32, str(n + 1))
        c.showPage()
    c.save()


if __name__ == "__main__":
    import sys
    generate(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(sys.argv[1]), "photos"))
