# Building and testing EPDF

## Building

```sh
sudo apt install gcc-m68k-linux-gnu python3   # Debian/Ubuntu; no MiNTLib needed
make            # binary/EPDF.PRG; host tools in build/
make test       # unit tests on this computer
make dist       # dist/epdf-x.y.zip and dist/epdf-x.y-firebee.zip, as on the Releases page
make help HCP=/path/to/hcp   # EPDF.HYP from docs/GUIDE.md (hcp: common/tools/build-hcp.sh)
make icons      # icons/, src/gem/icon*.h and src/econv/icon*.h from common/icons/EPDF.txt, EPDFDOC.txt
```

`binary/` and `dist/` are what make builds; they are never committed, and a build changes no tracked
file. A release: `tools/bump.py`, commit and push, then **Actions > Release > Run workflow** on `main`
with what is new. The workflow tests, builds, tags the commit `vX.Y` and publishes the two
zips on the Releases page. Builds in between are never handed out: to try a change, release it.

The measurement run that chose EPDF's design (stage 0) is in [MEASUREMENT.md](MEASUREMENT.md):
`make measure` on this computer, `make measure-atari` and `tests/hatari/measure.py` in Hatari.

## Source

```
src/        the PDF reader (portable C, also built for this computer in the tests)
src/view/   the text view's model: layout, the pages' text store, settings (host-tested)
src/gem/    GEM: the window, the menu, the dialogs, the pictures, the Gateway
src/conv/   the converter (EConvert's and the Gateway's): reflow, pictures, pages whole
src/econv/  EConvert's window
src/rovl/   RENDER.OVL, the pages' drawing on a 68030
gateway/    a read-only copy of AERA-Gateway's services, for the tests
atari/      the stage 0 measuring programs and LAUNCH.PRG for the rigs
tests/      host unit tests and the Hatari rigs (tests/hatari)
tools/      the corpus fetch, the measurement run, the help file, the release bump
docs/       the user guide (GUIDE.md, the source of EPDF.HYP), the measurement report, pictures
icons/      the desktop icons (made by make icons)
third_party/ FreeType and the Liberation fonts (pinned, with their licences)
common/     the shared AERA library (from AERA-Atari; never changed here)
```

## Tests

EPDF is tested on a real Falcon (TOS 4.04, NVDI, an accelerated 68030) before and after each release,
and is in daily use there. The emulated machines below add the rest: the ST, the TT and the FireBee are
tested in emulation. The rigs run on a corpus of real-world PDFs, listed in [CORPUS.md](CORPUS.md).

`make test` runs the host unit tests (the text layout, the page store, the document view, the
settings file, the CCITT decoder) and checks the Atari programs: no FPU instruction in a 68030
build, no word or long at an odd stack offset in the 68000 one.

The Hatari rigs start the family's machines (`ST`, `ST-1`, `TT`, `Falcon`, `Falcon-4`) through
`common/tools/machines.py`:

- `make gui-test` (`tests/hatari/gui.py`): EPDF opened on a document, scrolled, paged;
- `make speed-test` (`tests/hatari/speed.py`): each action's longest stretch between event calls on
  `ST` and `Falcon-4`, against the guidelines' times;
- `make files-test` (`tests/hatari/files.py`): each file's opens on a 1 MB ST, from Hatari's GEMDOS
  trace, while a 40-page book is read, paged through and closed: the PDF opened once, `EPDF.TXC` made
  and opened once;
- `tests/hatari/zoom.py`, `prepared.py`, `econv.py`, `econv_speed.py`, `gateway.py` (against the
  Gateway's own `pdfgate.py`) and `translate_view.py`: the pages, converted PDFs, EConvert, the
  Gateway and translation.

The Falcon of these rigs is the reference configuration where the machine has the files: a 4 MB Falcon with
TOS 4.04 and NVDI in 256 colours (`tests/hatari/erz.py`); else the same machine on EmuTOS.

