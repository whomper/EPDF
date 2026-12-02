# EPDF: what it does

The README's highlights, each in more detail. How to use them is in the user guide
([GUIDE.md](GUIDE.md), `EPDF.HYP`).

- **Every page's text on any Atari, down to a 1 MB ST:** the paragraphs joined and wrapped to the
  window, or each line as it is on the page, with the pictures where they stand. The text is read in
  the background, a page at a time, while you read; a long document's text goes to a cache file when
  memory is short.
- **Fast on the stock machines, and Atari through and through:** a scroll moves what stays on the
  screen and draws only what comes in; nothing waits for the reading. Iconify, drag and drop, the
  desktop's AV protocol, help in EHypView or ST-Guide, the AERA family's look and keys.
- **The pages as printed on a TT or Falcon:** View > Pages draws each page with its fonts, pictures
  and drawings, in the screen's colours (16 or 256), from the top down. View > Zoom In (^+, or the
  keypad's +) shows the page at 200 % (150 % where memory is short), dragged with the mouse; a page
  converted by EConvert is drawn sharp from its original when zoomed. JPEG pictures go through the
  Falcon's DSP. View > Page strip shows the pages in a column at the window's left, each its own
  preview (a PDF converted with EConvert's Page previews, in colour) or its first line; a click goes
  to the page.
- **JPEG 2000 and JBIG2 scans,** such as archive.org's books: decoded on the Atari itself, a row at a
  time, at the size the page shows them.
- **Printing:** File > Print... (^P) through NVDI or another GDOS. An ST prints the text; a TT or
  Falcon prints each page as drawn.
- **Page editing:** File > Insert PDF... after the page in view, Page > Delete page (or Del in the
  page strip, several pages chosen with Shift+click and Control+click), then Save (^S) or Save as...
  A converted page keeps its optimisations.
- **EConvert:** many PDFs or a whole folder made ready for the Atari, on a Falcon or TT or through
  the Gateway: the text reflowed already, the pictures at the size the screen shows them (and, with
  Optimise for: Faster display, in its own colours), and each page whole in mono, colour or both.
  EPDF opens such a file at once on any Atari and marks its pages **Optimised**. A JPEG photo becomes
  a PDF of its own, turned upright by its EXIF orientation.
- **The Gateway** (AERA-Gateway on a Raspberry Pi): with Options > Open on the Gateway, a PDF is
  converted there while you read it; File > Save Optimised... keeps the converted copy. View >
  Translate shows the text in another language, through the Gateway's translation service.
- **Hebrew** and other right-to-left text, find, select and copy to the clipboard.
- **Encrypted PDFs** with an empty user password: RC4 and AES, up to AES-256.
- **The FireBee:** `epdf-x.y-firebee.zip` holds the same files built for its ColdFire; a program
  started on the other kind of machine says which package to install.
