# EPDF

<img src="docs/icon16.png" width="96" align="right" alt="EPDF icon: a red book with PDF on its cover">

A PDF viewer for the Atari ST, STE, TT, Falcon and FireBee, written in C for GEM: the text of a
document on every machine, and its pages as they were made on the TT and the Falcon. EConvert, which
comes with it, prepares PDFs so that EPDF opens them fast.

<img src="docs/screenshot.png" width="640" alt="EPDF's window on a Falcon: a book's first page as reflowed text">

<img src="docs/econvert.png" width="532" alt="EConvert's window converting two PDFs">

**Highlights**

- **Every page's text on any Atari, down to a 1 MB ST**, wrapped to the window, pictures in place;
  several documents at once, password-protected ones too.
- **Fast on the stock machines, and Atari through and through:** iconify, drag and drop, AV, help.
- **The pages as printed on a TT or Falcon**, in 16 or 256 colours, a 200 % zoom and a page strip.
- **JPEG 2000 and JBIG2 scans**, such as archive.org's books.
- **Printing and page editing:** print through NVDI or another GDOS; insert a PDF, delete pages, save.
- **The Library** on a Raspberry Pi: your PDFs in one place, opened and saved from the file dialog.
- **EConvert:** PDFs, whole folders or a JPEG photo made into PDFs ready for the Atari.
- **The Gateway** on a Raspberry Pi: a PDF converted while you read it, or translated.
- **Hebrew** and other right-to-left text; find, select and copy.
- **The FireBee** in a package of its own.

What each does, in more detail: [docs/FEATURES.md](docs/FEATURES.md).

## Getting started

Take the latest release from the [Releases page](https://github.com/whomper/EPDF/releases):
`epdf-x.y.zip` for an ST, STE, TT or Falcon, `epdf-x.y-firebee.zip` for a FireBee. Copy `EPDF.PRG`
and its `.OVL` files into a folder of their own, such as `C:\EPDF\`, and the guide (`EPDF.HYP`,
`EPDF.REF`) into `C:\GUIDES\`. Each file, the icons and EConvert: [docs/INSTALL.md](docs/INSTALL.md).

**Needs:** any ST, STE, TT, Falcon or FireBee with 1 MB or more; TOS 1.04 or newer, EmuTOS, MagiC or
MiNT, with or without NVDI; a screen 640 pixels wide or more. The pages as printed and EConvert need a
TT or Falcon.

## How it reaches the servers

EPDF and EConvert work on files. Only the Gateway's work uses the network: through STinG, MiNTnet
or MagiC-Net, a PDF goes to AERA-Gateway on a Raspberry Pi at home and the converted PDF comes back;
View > Translate uses its translation service the same way. Its address is set in **Options >
Settings...**, nothing is sent while both are off, and it is plain HTTP on the home network
([docs/PI-GATEWAY.md](docs/PI-GATEWAY.md)).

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

`make test` runs the host unit tests and checks the Atari programs; the Hatari rigs in
`tests/hatari/` start the family's machines and test EPDF on them (`make gui-test`,
`make speed-test`, `make files-test` and others): [docs/BUILDING.md](docs/BUILDING.md#tests).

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

Part of **AERA** for Atari: [ECal](https://github.com/whomper/ECal) · [EContact](https://github.com/whomper/EContact) · [EMail](https://github.com/whomper/EMail) · [EFTP](https://github.com/whomper/EFTP) · [EHypView](https://github.com/whomper/EHypView) · [ClaudeST](https://github.com/whomper/ClaudeST) · [EWeb](https://github.com/whomper/EWeb) · [EUpdate](https://github.com/whomper/EUpdate) · [EPDF](https://github.com/whomper/EPDF) · 8-bit: [EDOS](https://github.com/whomper/EDOS) · [EFTP_XL](https://github.com/whomper/EFTP_XL) · Pi: [AERA-Gateway](https://github.com/whomper/AERA-Gateway)
