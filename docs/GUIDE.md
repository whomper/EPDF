# EPDF - user guide

EPDF shows PDF documents on the Atari ST, STE, TT and Falcon. Its text view gives you the text of
every page, one after another in one window, on any machine down to a 1 MB ST: the paragraphs
joined and wrapped to the window, or each line as it is on the page.

## Getting started

| File | What it is |
|---|---|
| `EPDF.PRG` | the program, for every ST, STE, TT and Falcon |
| `EPDFEDIT.OVL`, `EPDFNET.OVL` | printing and page editing, and the Gateway and translation: loaded from beside `EPDF.PRG` only when you use them |
| `EPDF.HYP`, `EPDF.REF` | this guide, for EHypView or ST-Guide |
| `NOTICES.TXT` | the licences of the parts EPDF is made with |
| `icons/` | the desktop icons: `EPDF.RSC` for the program, `EPDFDOC.RSC` for PDF files, `ECONVERT.RSC` for EConvert (`EPDFNV.RSC`, `EPDFDNV.RSC` and `ECONVNV.RSC` under NVDI with its own palette) |
| `econvert/` | EConvert, which prepares PDFs for EPDF on a Falcon or a TT: `ECONVERT.PRG` and the fonts it draws with (`fonts/`); see [EConvert](#econvert) |

- **Install:** copy `EPDF.PRG`, `EPDFEDIT.OVL` and `EPDFNET.OVL` into a folder of their own, such
  as `C:\EPDF\`. EPDF keeps its
  settings (`EPDF.INF`), the text of the document open (`EPDF.TXC`, removed when you close it)
  and any `CRASH.LOG` beside itself.
- **This guide:** copy `EPDF.HYP` and `EPDF.REF` into `C:\GUIDES\`, or beside `EPDF.PRG`. **Help**
  in EPDF opens it in EHypView or ST-Guide.
- **Open a PDF:** **File > Open...** (^O), drop a PDF on EPDF's window or on `EPDF.PRG`, or
  double-click a PDF once EPDF is installed as the application for `PDF` files (on TOS 2, 3 and 4:
  **Options > Install application...** on the desktop).
- **Open a photo:** a JPEG opens the same way, from a disk or the Library. EPDF shows it as a page
  of its own, the right way up, under the photo's name. To keep it with changes (pages inserted),
  **Save as...** writes a PDF beside it; the photo itself is never changed.

**Needs:** any ST, STE, TT or Falcon with 1 MB or more; TOS 1.04 or newer, EmuTOS, MagiC or MiNT;
a screen 640 pixels wide or more. EPDF takes about 390 KB when it starts, and more as it reads: on a
1 MB ST, run it without accessories.

**Under TOS, put Atari's `FOLDR100.PRG` first in `AUTO`**, renamed for more room (`FOLDR400.PRG`).

## Windows and menus

EPDF has one window. Its title is the document's name.

**The status bar** at the foot of the window says which page is at the top ("Viewing page 3 / 8"),
then what EPDF is doing, if it is working on something you wait for: how far it has got and about
how long is left, "Reading page 5 of 8 · 30% · 2 min left" while it reads the document's text (a
slow page, such as a map on an ST, counts too), "Picture on page 1" while a picture is made,
"Searching page 5 of 8", "Copying page 2 of 12", "Converting on the Gateway". A thin line along its foot fills from the left as
the work goes on. What a search found, or that a copy is done, is said there too.

Every page follows the one before, under a line that names it ("Page 3"). EPDF reads the text a
page at a time while you read, starting with the page you are on; a page it hasn't read yet shows
"..." until it has. You can scroll, jump to a page or open another document at any time: reading
gives way to you at once.

- **File:** Open... (^O), Save Optimised... (a converted PDF written where you choose, as it is:
  nothing is converted again; greyed for a PDF that isn't converted), Print... (^P: see
  [Printing](#printing)), Quit (^Q).
- **Edit:** Copy (^C) puts the text you selected on the clipboard (a big selection is copied a
  page at a time, with its progress in the status bar; Esc stops it); Select all (^A); Find... (^F)
  looks for a word or a phrase, whatever its case, across the lines it was set on; Find next (^G)
  and Find previous (⇧^G) look again. A search goes round the whole document, reading pages it
  hasn't read yet first, and says in the status bar where it found the text.
- **View:** **The page's lines**: ticked, each line is as it is on the page; not ticked (as EPDF
  starts), the lines of a paragraph are joined and wrapped to the window, so the text reads at any
  window width. **Pages**: each page whole, as it is printed: on a Falcon or a TT any PDF (see
  below), on an ST a converted PDF's; greyed where there are none. **Page strip**: ticked, a column
  of the pages at the window's left, one under another with its number; a page shows its own
  preview where the PDF has one (a PDF converted with EConvert's **Page previews**, or opened on the
  Gateway while the strip is shown), on a Falcon or a TT with View > Pages
  the page drawn small, else a box with its first line. A click
  on one goes to that page; the page at the top of the view has a double frame, and the column
  follows it. Not shown in a window too narrow for text beside it. **Zoom In** (^+, or the
  keypad's +) shows the page in view at 200% (150% where the memory holds no more), ticked while
  it does; chosen again, or ^-, the keypad's -, ^0 or Esc, gives the pages back. A click on a page
  zooms it too, and a click back. On a Falcon or a TT the
  bigger page is drawn by the Atari, in colour; a converted PDF's from its original where EPDF
  finds it (where EConvert on the Atari read it, or with its name in the folder above the
  converted one; the Gateway's own copies always). On an ST, it's EConvert's double page in black and white (200 %).
  A zoomed page is moved with the window's sliders and arrows (the one at its foot sideways), by
  dragging it with the mouse, or with the arrow keys. **Translate**: ticked, the text view shows each page translated into the language
  chosen in Settings (see [Translating](#translating)).
- **Page:** the previous and the next page (^Left, ^Right), the first and the last (^Clr/Home,
  ⇧^Clr/Home).
- **Library** (greyed until the Gateway's address is set): Open the Library, Store document...
  (^T) and Find in the Library: see [The Library](#the-library).
- **Options:** Settings... (^,): three pages, **General** (the language View > Translate translates
  into, and Languages...: see [Translating](#translating)), **Optimisation** (how a PDF opened on
  the Gateway is converted) and **Gateway** (the Gateway's address and port: see
  [The Gateway](#the-gateway)). Font...: the system font in its two sizes, or
  a fixed-width GDOS font, kept in `EPDF.INF`. Open on the Gateway (ticked: see
  [The Gateway](#the-gateway)). Write a log (ticked: see [The log](#the-log)).
- **Help:** EPDF help (Help): this guide. Keys...: EPDF's keys.

**Pictures** stand where they are on the page, as wide as the window lets them (a point of the
page a pixel at most), in the screen's colours. A frame stands in the picture's place until it is
decoded, which a big JPEG takes a while on an ST; the text goes on being read meanwhile. A
picture over most of a page that has text (a background, or the scan behind a text layer) is left
out: the text is what you read. JBIG2 and JPEG 2000 pictures (scanned books have them) show too,
but slowly: on a Falcon a JPEG 2000 picture takes from a few seconds to a minute and a JBIG2 page
about half a minute, on an ST several times as long; the Gateway converts them in a moment. A
picture EPDF can't show keeps its frame and says so.

**Hebrew** shows in the Atari's own Hebrew letters, each line in the order it is read, and a line
that starts in Hebrew is set at the right. A letter the Atari's character set doesn't have shows as
"?".

**Selecting text:** drag over it with the mouse; ⇧-click takes the selection on to where you click; a
double-click takes a word; a click alone lets the selection go. The right mouse button, or Insert,
opens a menu of what you can do there.

Two columns side by side are read one after the other, the left one first.

**Highlights** made in another program show in the text: on a colour screen the words on the
nearest light colour to the highlight's, on a black-and-white screen with a line under them. A
converted PDF keeps them, and its pages (View > Pages) show them as the page does, with the notes'
marks. A translation shows none.

**Converted PDFs** are PDFs EConvert prepared for the Atari (EConvert comes with EPDF; it runs on
a Falcon or a TT, and the files it makes read on every Atari). EPDF reads them at once, with no
fonts to read and no JPEG to decode on a 68000, and each page's line says **Optimised** at its
right. Their charts and maps are pictures, with their labels in them. When EConvert was asked
for the pages whole, **View > Pages** shows each page as a picture, in 16 colours on a screen with
them, else in black and white; choose it again for the text.

**Pages as printed** (a Falcon or a TT): View > Pages shows any PDF's pages whole, with their
fonts, pictures and drawings where the page has them, drawn by the Atari itself. A page is drawn
when it comes into view (the status bar says "Drawing page 3 / 9").
EPDF needs `RENDER.OVL` beside `EPDF.PRG` and the standard fonts in a `FONTS` folder beside it
(or EConvert's, in `ECONVERT\FONTS`), as the release's zip has them.

The window can be moved, sized, sent to the back and iconified (where the AES can iconify); the
icon shows the page you are on.

## Keyboard

| Key | Does |
|---|---|
| Up, Down | a line up or down |
| ⇧Up, ⇧Down, Space, ⇧Space | a window's height up or down |
| Clr/Home, ⇧Clr/Home | the start, the end of the document |
| ^Left, ^Right | the previous, the next page |
| ^Clr/Home | the first page |
| ⇧^Clr/Home, ^End | the last page |
| ^O | open a document |
| ^P | print |
| ^T | store a document in the Library |
| ^C, ^A | copy the selection, select everything |
| ^F, ^G, ⇧^G | find, find next, find previous |
| ^+, ^-, ^0 (and the keypad's + and -) | the page larger, smaller, as it was (View > Pages) |
| ^, | Settings (the Gateway) |
| Insert | the menu for the selection (as the right mouse button) |
| ^U, ^W | close the window (the last one quits), the next window (Window menu) |
| ^Q | quit |
| Help | this guide |

The Control keys work even when EPDF was busy as you pressed them.

## Settings

**Options > Settings...** (^,) has three pages: choose one in the list at its left. **OK** keeps
what you changed; **Cancel** (or Esc, or Undo) puts every value back.

### General

- **Translate into:** the language View > Translate translates into. The button shows the
  languages the Gateway has installed: choose one (see [Translating](#translating)).
- **Languages...:** every language the Gateway offers, with its size; it installs or removes them
  (the Gateway does it in the background; the status bar follows it).
- **Use the system file selector** (off at first): ticked, **File > Save Optimised...** asks with
  the system's file selector instead of EPDF's own save dialog.

### Optimisation

How the Gateway converts a PDF you open with **Options > Open on the Gateway**, or one the Library
makes for this Atari, with EConvert's choices:

- **Whole pages:** Automatic (at first: in colour on a screen of 16 colours or more, else in black
  and white), None, Mono, Colour, or Mono and colour.
- **Photos:** 256 colours (fast on every Atari) or JPEG (smaller files, slow to show on an ST).
- **Optimise for:** Faster display (at first: the pictures made for this screen) or Smaller files.
- **Page previews:** With the page strip (at first: while View > Page strip is shown), Always or
  Never.
- **Keep the original pages** (off at first): the converted PDF also carries each page as it was,
  so EPDF draws a page sharp and zoomed when the original PDF is gone. The files are bigger.

### Gateway

- **Gateway** and **Port:** the Gateway's address and port (8380): see [The Gateway](#the-gateway).
  A port outside 1 to 65535 is refused, with the cursor left in it.

### EConvert's Settings

EConvert's **Options > Settings...** (^,) has two pages:

- **General: Optimise for:** **Faster display** (at first) makes each picture ready for the screen
  it is converted on, or, on the Gateway, for EPDF's screen: EPDF then copies it as it is instead
  of fitting its colours each time it is shown (the pictures in about a third of the time on a
  Falcon in 256 colours). The files are bigger, and they open anywhere: on another screen EPDF
  shows the pictures as before. **Smaller files** leaves that copy out.
- **General: Page previews** (off at first): each converted page also carries a small picture of
  itself, which EPDF's **View > Page strip** shows. Converting on a Falcon, it takes about two
  seconds more a page; on the Gateway hardly any.
- **General: Keep the original pages** (off at first): the converted PDF also carries each page as
  it was, so EPDF still draws a page sharp and zoomed when the original PDF is gone. The files are
  bigger.
- **General: Use the system file selector** (off at first): ticked, **Add files...** asks with the
  system's file selector, a file at a time, instead of the family's file dialog, and **Add
  folder...** and **Write to...** take the folder of the file you pick in it.
- **Gateway:** the Gateway's address and port; until you set them, EPDF's, from `EPDF.INF` in the
  folder above.

### EPDF.INF

EPDF keeps its settings in `EPDF.INF` beside `EPDF.PRG`, and writes it as soon as you change one.
Each setting has a note above it in the file:

- `WINDOW=` the window's place and size, as you left it;
- `FOLDER=` the folder **File > Open...** shows first: the one you last opened a document from;
- `LINES=` 1 when **View > The page's lines** is ticked;
- `PAGESTRIP=` 1 when **View > Page strip** is ticked;
- `GATEWAY=` 1 when **Options > Open on the Gateway** is ticked;
- `GATE=` and `GATEPORT=` the Gateway's address and port (**Options > Settings...**, Gateway);
- `GWPAGES=`, `GWPHOTOS=`, `GWOPTIMISE=` and `GWPREVIEWS=` the **Optimisation** page's choices, once
  you change them;
- `LOG=` 1 when **Options > Write a log** is ticked.

A line EPDF doesn't know is kept as it is.

## The log

When something doesn't work as it should, tick **Options > Write a log** and do it again. EPDF then writes what it does to `EPDF.LOG` beside
`EPDF.PRG`: a line for each step, with the time, such as the document opened, each page read, a
picture refused memory, a connection to the Gateway, and each page printed, with what went to the
printer. Send that file with your report. The log keeps its last 256 to 512 KB: an older part is
moved to `EPDF.OLD`. Untick it when you are done: it is off at first, and EPDF writes nothing while
it is off. EConvert has the same, in its Options menu, writing `ECONVERT.LOG`.

## The Gateway

The AERA Gateway, on your home network, can convert PDFs for EPDF much faster than
an Atari can, and for every Atari, an ST included. On the AERA Gateway, `sudo aera-gateway install
pdf --allow ATARI_IP` sets it up. On the Atari you need STinG, MiNTnet or MagiC-Net.

- **Options > Settings...** (^,), **Gateway**: the Gateway's address and port (8380; see
  [Settings](#settings)).
- **Options > Open on the Gateway:** ticked, a PDF you open that isn't converted yet is shown as it
  is, while the Gateway converts it; the status bar says "Converting on the Gateway" (or "Waiting
  for the Gateway", while it converts another Atari's), and when the converted PDF has come, EPDF
  shows it in its place, with View > Pages (on a screen of 16 colours or more the pages in colour
  only: a page without colour comes in black and white). Nothing is written beside the PDF: the converted PDF
  is kept only while it is open (beside `EPDF.PRG`); **File > Save Optimised...** keeps it where
  you choose. Esc stops it.
- **Options > Settings...**, **Optimisation**: how the Gateway converts a PDF you open (see
  [Settings](#settings)).

## The Library

The Library keeps your documents on the AERA Gateway, each once, for every Atari: an ST is sent a
copy made for it, a Falcon one made for its screen. It is set up on the AERA Gateway with the PDF
service; EPDF finds it at the Gateway's address (Settings, **Gateway**).

**Library > Open the Library** opens its window. Its folders are at the left: **All documents**,
**Recent** (the ones opened lately), the Library's own folders, and the **Trash**. The list at the
right gives each document's name, pages, size and when it was added; a document not yet made for
this Atari is shown dimmed. A click on a column's title sorts the list by it, and a second click
turns the order round. Tab moves between the folders and the list.

- **Find:** type in the Find field and the list keeps only the titles with those words. Choose
  **Titles and text** beside it and press Return to look through every page's text too: each
  document found has a line under it with its page and the words round what you looked for.
- **Open:** Return or a double-click opens the document, made for this Atari, in a window of its
  own; a found line opens it at that page. The right mouse button gives **Open**, **Open the
  original** (the PDF as it was stored), **Make it for this Atari** (made on the Gateway now, so it
  opens at once later) and **Move to the Trash**.
- **Store document...** (^T): choose a PDF or a Word file, then its name and folder in the
  Library. **Make it for this Atari now** (ticked at first) has the Gateway make this Atari's copy
  at once; **Keep my copy on this Atari too** (not ticked at first) leaves your file where it was,
  else it is deleted once the Library has it (never while it is open).
- **Saving:** a document opened from the Library is saved back into it with Save (^S): the
  Library keeps the version before in its Trash. Save as... under another name keeps both.
- **The Trash** keeps what you moved there and the last versions saved over; the right mouse button
  gives **Put back** and **Empty the Trash**.

The Library is also in the file dialog's drive list (File > Open and Save as...), below the
drives.

## Printing

**File > Print...** (^P) prints through NVDI (or another GDOS) on any printer its drivers drive.
With WDIALOG installed you choose the printer, the pages and the copies in its dialog; without it
the GDOS's default printer prints every page.

- On a Falcon or a TT each page is printed as it looks, at the printer's resolution, pictures and
  drawings included (a converted PDF's from its original where EPDF finds it).
- On an ST each page's text is printed as the text view has it, text only.
- The status bar says "Printing page 3 of 12" with its bar; Esc stops it. At the end it says
  "Printed." (or "Printing stopped."). On a Falcon short of memory (a 4 MB one, beside the
  printer driver's page) a page is drawn smaller and enlarged to the paper; a picture there is
  no room for is left out, and the status bar says "Printed without some pictures: not enough
  memory."
- Without NVDI or another GDOS, EPDF says printing needs one.

## Translating

EPDF translates the text view through the Gateway's translation service (translategate, on the
AERA Gateway: `sudo aera-gateway install translate`).

- **Options > Settings...** (^,), **General**: **Translate into**, the language, and
  **Languages...**, the Gateway's languages (see [Settings](#settings)).
- **View > Translate**: ticked, each page's text is shown translated, the page in view first, then
  the pages after it; a page shows as it is until its translation has come, and its line then says
  where it came from ("Page 3 · from English"). Untick it for the pages as they are; tick it again
  and the translations come back at once (they are kept in memory, never on the disk). Pictures and
  the pages whole (View > Pages) are not translated. Esc stops it for the document.
- With **Open on the Gateway** ticked, the Gateway translates while it converts: nothing more is
  sent, and the converted PDF carries both texts.
- **Translate...** in the right mouse button's menu shows the words selected translated, in a box.

Nothing is asked of the Gateway while Translate is unticked.

## EConvert

EConvert prepares PDFs for EPDF: each page's text already read, its pictures at the size EPDF
shows them, its charts and maps drawn as pictures, and, if you want them, its pages whole as
pictures (**View > Pages** in EPDF). The files it writes are still PDFs that any viewer opens, and
EPDF reads them quickly on every Atari. EConvert converts on a Falcon or a TT (a 68030); on any
Atari, an ST too, it can have the Gateway convert them instead.

- **Install:** copy the `econvert` folder (`ECONVERT.PRG` and its `fonts` folder) anywhere. It
  keeps its settings in `ECONVERT.INF` beside itself.
- **The batch:** the list shows each PDF, its size and how it went (✓ converted, with its size
  before and after; ► under way, with its page). **Add files...** (^O) opens the family's file dialog: choose
  several PDFs and JPEGs at once (click, Shift-click, All), and a folder chosen there is added with
  all its PDFs as **Add folder...** adds it; **Add
  folder...** opens the family's folder dialog: open the folder (double-click it, or click it and
  press Return), then **Choose**; every PDF in it and in all its subfolders is added (the
  list shows a subfolder's PDF with its place, such as `2021\B.PDF`); **Remove** (Delete) takes out the
  one you clicked; **Clear** empties the list. You can also drop PDFs on its window or on
  `ECONVERT.PRG`. The band at the top says how many PDFs there are, where they go and where they
  are converted.
- **Write to...** chooses, in the same folder dialog, the folder the converted PDFs go to, with their own names: a folder of
  their own, not the PDFs' own. PDFs added with **Add folder...** keep their subfolders there:
  `2021\B.PDF` is written to `2021\B.PDF` in that folder, the subfolders made as needed.
- **Whole pages**, **Photos**, **Convert on** and **Translate** are buttons that open their choices
  over them.
- **Whole pages:** None, Mono (black and white, for every Atari), Colour (16 colours, for a Falcon
  or a TT: quicker to make, and an ST shows them in black and white), or Mono and colour (both; a
  page with little colour gets the black and white one only).
- **Photos:** 256 colours (fast on every Atari) or JPEG (smaller files, but slow to show on an
  8 MHz ST). Charts and pictures of few colours are kept exact either way.
- **Convert on:** This Atari, or the Gateway (its address and port in **Options > Settings...**, ^,;
  until you set them there, EPDF's, from `EPDF.INF` in the folder above). On an ST only the Gateway. The Gateway's converted PDFs are the same as the Falcon's.
- **Translate:** Off (each time EConvert starts), or a language the Gateway's translation service
  has installed (the button asks it for them): each page's text is translated too, and EPDF's
  text view shows the translation with View > Translate. On This Atari only the text goes to the
  Gateway; on the Gateway it translates while it converts. A converted PDF remembers where its
  original was, so EPDF can draw its pages sharp and zoomed from it.
- **Optimise for**, **Page previews** and **Keep the original pages** are in **Options >
  Settings...** (^,), General: see [EConvert's Settings](#settings).
- **Convert** (Return, ^R) works through the batch. Two bars show the file and the whole batch,
  each with how far it has got and about how long is left. **Stop** (Esc) stops at once; the file
  under way is left out, the ones done stay.

A page takes some seconds on a Falcon, more with many pictures or a map. You can go on using the
Atari meanwhile: EConvert works in turns.

## Troubleshooting

- **"EPDF can't read this file as a PDF."** The file isn't a PDF, or it is damaged beyond what
  EPDF can repair, or it is encrypted with a password you would have to type (EPDF opens only
  documents whose user password is empty).
- **A page shows no text, or letters that make no sense.** The page is a scanned picture with no
  text in it, or its fonts don't say which letters they draw. EPDF can't read such text.
- **Columns run into each other.** EPDF finds two columns side by side by the gap between them;
  three or more, or columns that don't line up, are read line by line across the page.
- **EPDF stopped with an alert about a crash.** What happened is in `CRASH.LOG` beside
  `EPDF.PRG`; EPDF offers to show it the next time it starts. Please send it with a bug report.
- **"EPDFEDIT.OVL is missing"** (or `EPDFNET.OVL`). Printing and page editing are in
  `EPDFEDIT.OVL`, the Gateway and translation in `EPDFNET.OVL`: copy them from the release's zip
  beside `EPDF.PRG`. "Doesn't suit this EPDF" means they came from another release: take the ones
  from the same zip as `EPDF.PRG`.
- **The machine halts with "OUT OF INTERNAL MEMORY".** Put `FOLDR400.PRG` first in `AUTO` (see
  [Getting started](#getting-started)).

## About

EPDF is made by AERA | Erez Yaary, one of the AERA programs for the Atari (ECal, EContact,
EMail, EFTP, EHypView, ClaudeST, EWeb, EUpdate), and is free software under the GNU General Public
License, version 2 or later. Its source and releases: github.com/whomper/EPDF.

The parts it is made with and their licences are listed in `NOTICES.TXT`. PDF is a trademark of
Adobe; EPDF is not made by or affiliated with Adobe.
