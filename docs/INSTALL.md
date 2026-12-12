# Installing EPDF

The README's Getting started, in full. The user guide ([GUIDE.md](GUIDE.md)) says the same from
the Atari side.

Take the latest release from the [Releases page](https://github.com/whomper/EPDF/releases). It has
two zips: `epdf-x.y.zip` for an ST, STE, TT or Falcon, and `epdf-x.y-firebee.zip` for a FireBee. Both
hold the same files under the same names; in the FireBee's, the programs and the `.OVL` files are built
for its ColdFire. A program started on the other kind of machine says which package to install.
Each zip holds:

| File | What it is |
|---|---|
| `EPDF.PRG` | the program, for every ST, STE, TT and Falcon |
| `EPDFEDIT.OVL`, `EPDFNET.OVL`, `EPDFLIB.OVL`, `EPDFPIC.OVL`, `EPDFUI.OVL` | printing and page editing, the Gateway and translation, the Library, JPEG 2000 and JBIG2 pictures, and Settings: loaded from beside `EPDF.PRG` only when you use them |
| `RENDER.OVL` | the pages' drawing on a TT or Falcon (View > Pages, zoom), loaded only on a 68020 or better |
| `EPDF.HYP`, `EPDF.REF` | the guide, for EHypView or ST-Guide |
| `NOTICES.TXT` | the licences of the parts EPDF is made with |
| `icons/EPDF.RSC`, `EPDF.ICN`, `EPDFMK.ICN` | the program's desktop icon |
| `icons/EPDFDOC.RSC` | the icon for PDF files on the desktop |
| `icons/EPDFNV.RSC`, `EPDFDNV.RSC` | the same two for NVDI without TOS's palette loaded |
| `icons/ECONVERT.RSC`, `ECONVERT.ICN`, `ECONVMK.ICN` | EConvert's desktop icon (`ECONVNV.RSC` for NVDI with its own palette) |
| `econvert/` | EConvert, which prepares PDFs for EPDF on a Falcon or a TT: `ECONVERT.PRG` and the fonts it draws with (`fonts/`) |

1. Copy `EPDF.PRG` and the five `.OVL` files beside it (`EPDFEDIT.OVL`, `EPDFNET.OVL`, `EPDFLIB.OVL`,
   `EPDFPIC.OVL`, `EPDFUI.OVL`) into a folder of their own, such as `C:\EPDF\`.
   EPDF keeps `EPDF.INF` (its settings),
   `EPDF.TXC` (the text of the document open, while it is) and any `CRASH.LOG` beside itself.
2. On a TT or Falcon, put `RENDER.OVL` beside `EPDF.PRG`, and the fonts from `econvert/fonts`
   in a `FONTS` folder beside it (or leave EConvert's in `ECONVERT\FONTS`): they draw the pages.
3. Copy `EPDF.HYP` and `EPDF.REF` into `C:\GUIDES\`, or beside `EPDF.PRG`. **Help** in EPDF opens
   them in EHypView or ST-Guide.
4. **To open a PDF with a double-click**, install `EPDF.PRG` on the desktop as the application for
   `PDF` files: on TOS 2, 3 and 4 with **Options > Install application...**; in Thing and Teradesk
   in their own settings for applications.
5. **The icons:** take `EPDF.RSC` and `EPDFDOC.RSC` under TOS, EmuTOS, MagiC, or NVDI with TOS's
   palette loaded (COLORVDI.CPX); `EPDFNV.RSC` and `EPDFDNV.RSC` under NVDI with its own palette.
   `EPDFDOC` is the icon for `*.PDF` in the desktop's **Install icon...**.

**Needs:** any ST, STE, TT or Falcon with 1 MB or more; TOS 1.04 or newer, EmuTOS, MagiC or MiNT, with
or without NVDI; a screen 640 pixels wide or more. The pages as printed and EConvert need a 68030
(TT or Falcon); on a stock 4 MB Falcon the zoom stops at 150 %. EPDF takes about 390 KB when it starts, and more as it reads (the
pages' text up to a quarter of what is free, the rest in `EPDF.TXC`; a picture's own buffers while
it is decoded): on a 1 MB ST, run it without the family's accessories.

**Under TOS, put Atari's `FOLDR100.PRG` first in `AUTO`**, renamed for more room (`FOLDR400.PRG`).
TOS keeps an entry in a small internal pool for every folder a program or accessory has looked
into, and halts with "OUT OF INTERNAL MEMORY" when it runs out; FOLDRxxx makes the pool bigger.

