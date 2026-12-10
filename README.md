# EPDF

<img src="docs/icon16.png" width="96" align="right" alt="EPDF icon: a red book with PDF on its cover">

Read today's PDFs on your Atari: manuals, books, magazines and scans, on anything from a 1 MB ST to a
Falcon, a TT, a CT60/CT63, a V4SA or a FireBee, in a GEM window that feels at home. With an AERA
Gateway, EPDF also opens Word files, translates pages into your language and keeps all your documents
in one place.

**Highlights**

- **Any PDF on any Atari, even a 1 MB ST:** the text flows to fit your window, with the pictures in
  place and the 400-page book still scrolling as you read.
- **The pages exactly as printed on a Falcon, TT, CT60/CT63, V4SA or FireBee:** fonts, drawings and
  photos in 16, 256 or true colour, a 200 % zoom you drag with the mouse, and a strip of page
  previews down the side.
- **archive.org's scanned books:** their JPEG 2000 and JBIG2 pictures decoded on the Atari itself,
  with JPEG photos made on the Falcon's DSP.
- **Optimised PDFs, open at once:** a PDF prepared once, by EConvert or the AERA Gateway, for your
  screen: its text already flowed, its pictures and whole pages in your screen's colours. It opens
  at once on any Atari, marked with a green **Optimised** badge, and stays a PDF every other
  computer reads.
- **Word documents too:** File > Open takes a `.doc` or `.docx`, which the AERA Gateway makes into a
  PDF.
- **A page in your language:** View > Translate shows a Greek, German or French page in English or
  Hebrew, as you scroll.
- **Your Library on the AERA Gateway:** every document kept once, opened and saved from the file
  dialog, and found by any word on any page.
- **EConvert, the converter:** takes PDFs, whole folders or a JPEG photo and writes Optimised PDFs,
  on your Atari or through the AERA Gateway, with a bar for each file and the batch, and Stop.
- **The everyday tools:** print through NVDI, insert and delete pages, open password-protected
  PDFs, search, copy, Hebrew, and several documents at once.

<img src="docs/screenshot.png" width="640" alt="EPDF on a Falcon: an Optimised page drawn whole in View &gt; Pages, beside the page strip">

<img src="docs/screenshot-text.png" width="640" alt="The same page in the text view: its words reflowed to the window, with its highlight">

## Getting started

Take the latest release from the [Releases page](https://github.com/whomper/EPDF/releases):
`epdf-x.y.zip` for an ST, STE, TT, Falcon, CT60/CT63 or V4SA, `epdf-x.y-firebee.zip` for a FireBee.
Copy `EPDF.PRG` and its `.OVL` files into a folder of their own, such as `C:\EPDF\`, and the guide
(`EPDF.HYP`, `EPDF.REF`) into `C:\GUIDES\`. For Word files, translation and the Library, set your
AERA Gateway's address in **Options > Settings...**. Each file, the icons and EConvert:
[docs/INSTALL.md](docs/INSTALL.md). What each feature does: [docs/FEATURES.md](docs/FEATURES.md).

**Needs:** any ST, STE, TT or Falcon with 1 MB or more, a CT60/CT63, a V4SA or a FireBee; TOS 1.04 or
newer, EmuTOS, MagiC or MiNT, with or without NVDI; a screen 640 pixels wide or more. The pages as
printed and EConvert on the Atari itself need a TT, Falcon, CT60/CT63, V4SA or FireBee; Word files,
translation and the Library need an AERA Gateway.

## How it reaches the Gateway

EPDF and EConvert work on files. Only the Gateway's work uses the network: through STinG, MiNTnet
or MagiC-Net, a PDF or Word file goes to the AERA Gateway on your home network and the Optimised PDF
comes back; View > Translate and the Library reach it the same way. Its address is set in **Options >
Settings...**; nothing is sent while it is off, and it is plain HTTP and FTP on the home network
([docs/GATEWAY.md](docs/GATEWAY.md)).

## Building

```sh
sudo apt install gcc-m68k-linux-gnu python3   # Debian/Ubuntu; no MiNTLib needed
make            # binary/EPDF.PRG; host tools in build/
make test       # unit tests on this computer
make dist       # the two zips, as on the Releases page
```

The help file, the icons and how a release is made: [docs/BUILDING.md](docs/BUILDING.md).

## Source

`src/` the PDF reader, `src/view/` the text view's model, `src/gem/` the GEM program, `src/conv/`
and `src/econv/` EConvert, `src/rovl/` the pages' drawing; `common/` the shared AERA library (from
AERA-Atari, never changed here). The whole tree: [docs/BUILDING.md](docs/BUILDING.md#source).

## Tests

EPDF is tested on a real Falcon and in daily use there, and on the family's emulated machines; `make test`
runs the unit tests, the rest is in [docs/BUILDING.md](docs/BUILDING.md#tests).

## Licence

EPDF is free software under the GNU General Public License, version 2 or (at your option) any
later version, with NO WARRANTY: see [COPYING](COPYING).

Copyright (C) 2026 AERA | Erez Yaary.

It includes, under their own licences (compatible with the GPL), as `NOTICES.TXT` lists:

- [BearSSL](common/third_party/bearssl) by Thomas Pornin (MD5, SHA-2, AES for encrypted PDFs): MIT
  licence
- [TJpgDec](common/third_party/tjpgd) by ChaN (JPEG pictures): its own free licence
- [libnsgif](common/third_party/nsgif) from NetSurf (GIF, in the family's picture code): MIT licence
- [FreeType](third_party/freetype), the FreeType Project Licence or the GPL version 2 (the pages'
  drawing and EConvert)
- [Liberation fonts](third_party/liberation) 2.1.5, the SIL Open Font Licence 1.1 (the standard
  fonts EConvert and the pages' drawing use)

---

Part of **AERA** for Atari: [ECal](https://github.com/whomper/ECal) · [EContact](https://github.com/whomper/EContact) · [EMail](https://github.com/whomper/EMail) · [EFTP](https://github.com/whomper/EFTP) · [EHypView](https://github.com/whomper/EHypView) · [ClaudeST](https://github.com/whomper/ClaudeST) · [EWeb](https://github.com/whomper/EWeb) · [EUpdate](https://github.com/whomper/EUpdate) · [EPDF](https://github.com/whomper/EPDF) · [EBackup](https://github.com/whomper/EBackup) · [EPlay](https://github.com/whomper/EPlay) · [EVideo](https://github.com/whomper/EVideo) · 8-bit: [EDOS](https://github.com/whomper/EDOS) · [EFTP_XL](https://github.com/whomper/EFTP_XL) · Gateway: [AERA-Gateway](https://github.com/whomper/AERA-Gateway)
