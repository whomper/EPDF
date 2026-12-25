# The Library: the protocol

The Library is the family's Document Repository: documents kept on the AERA Gateway,
opened and saved from the Atari through the family's file dialog (decided
1 Dec 2026). EPDF uses it first. This is its protocol, reviewed by EFTP's
session (eftpgate's protocol is EFTP's) and built: the Gateway's side in AERA-Gateway
1.70 (photos 1.71), the Atari side in EPDF 2.52 (the Library as a place in the
file dialog). After 2.55 come the Library window (option B: its screens
decided 3 Dec 2026, every recommendation taken) and Word documents (.doc,
.docx; decided 3 Dec 2026: see "A file that isn't a PDF").

## What it keeps

- The Library is a folder tree on the AERA Gateway: `eftpgate --library ROOT`. Phase 1
  serves a folder on the AERA Gateway. A NAS or USB share needs packages on the AERA Gateway
  (cifs-utils, nfs-common), and that is a separate decision.
- Each document is one file in the tree, its **master**: the original PDF.
  The user never sees two files.
- The Atari is only ever sent an **optimized copy**, a variant. The AERA Gateway makes it
  from the master with aerapdf, for the options the Atari names: EPDF's one
  optimization setting, its screen's pens and the column. The AERA Gateway keeps each
  variant in its cache (`ROOT/.aera/variants/`). A variant is removed when
  its master changes, and an old one is removed when the cache passes its
  size.
- Search, and every other operation on the AERA Gateway, works on the masters.
- There is one copy of each document in the tree (decided 1 Dec 2026); the
  trash keeps its last 5 earlier versions (decided 3 Dec 2026: "The Library
  window" below). Each document has a **version number** that goes up by one at
  every store, and that number tells a save that the master changed
  elsewhere.
- Each document has an **id** that stays the same through renames and moves.
  The Atari's cache names its copies by id and version.
- The index is `STATE/library.db`: SQLite with FTS5, both in Python and in
  the system's libsqlite3, so the index adds no package. It holds:
  - for each document: its id, path, size, time, version, pages and title;
  - each page's text, which aerapdf extracts when the document is stored.

  At login, and then every few minutes, the AERA Gateway checks the tree against the
  index by size and time, so files copied onto the AERA Gateway by other means are found.
- `ROOT/.aera/` is the AERA Gateway's own. It is never listed, and the Atari can't
  write to it except through the commands below.

## Logging in

The Library is a site that eftpgate serves itself. It doesn't relay to
another server.

    USER library
    PASS (anything, or the Library's password when it has one)
    230 the Library: 1234 documents

The password is never on eftpgate's command line or in its unit (7.3):
`aera-gateway install ftp --library DIR --library-password` writes a salted
PBKDF2 hash to a file, which eftpgate reads with `--library-password-file`.
The Atari side is the same, its PASS.

`library` is taken in any letter case. Every other login works as before:
a bare word can't be mistaken for a relayed login's `proto:user@host`. The home-network rule (`--allow`) stands.
Paths are confined to ROOT: `..`, symbolic links out of ROOT, and `.aera` are
refused with 550. Under `.aera` the Atari may only write its own edit's
files, `/.aera/edit/TOKEN-N.pdf` with this session's TOKEN. A name with CR or
LF is left out of listings and refused with 553. The log names no path or
document (7.3).

FEAT says what the Library has, as eftpgate's FEAT does, but without MFMT: a
file's time is the AERA Gateway's, set at each store, so the index can tell a change
made by other means.

## Replies

Every reply follows RFC 959. A long operation sends progress as replies of
their own before its final one:

    112 work 12 of 126
    112 work 40 of 126
    200 ready 318 4 2381337

A 1xx reply is preliminary: the client reads on while the code's first digit
is 1. Common's ftp.c needs a small patch to do that (the Library client
reads 112 lines into its progress bar). A long step sends a 112 line at
least every 30 seconds, so neither side times out. Lists that can be long,
the search results and the edit's page list, go over the data connection,
never as a multi-line reply: common's client keeps only 8 KB of a reply's
lines, and a command line of at most 600 bytes.

## Browsing

The Atari browses with `CWD`, `PWD`, `MLSD`, `MLST`, `SIZE` and `MDTM`, as on
any server. Names are UTF-8, and the Atari shows them in its character set.
MLSD adds three facts to a document:

    type=file;size=482113;modify=20261201101500;AERA.id=318;AERA.ver=4;AERA.pages=126; Atari ST Internals.pdf

- `SIZE` and `MDTM` give the master's.
- MLSD lists folders first, then documents by name, ignoring case.
- `SITE SORT name|modify|size [asc|desc]` changes the order of this session's
  listings. The dialog's sort pop-up offers By name and By date in the
  Library (By size and By type are local files' only: a document's size
  there is its master's, which the Atari is never sent). Recent and favorites belong to the Library window, phase 3.
- The data connection is a stream, so an 8 MHz ST draws the rows as they
  come and needs no paging.

## Searching

    PASV
    SITE SEARCH FROM COUNT words...      (SITE SEARCH 0 50 atari internals)
    150 the results
    (the data connection: one line for each document, best first)
    226 found 37

It searches the titles and the full text (decided 1 Dec 2026), in the
current folder and the folders under it: CWD to / to search everything.
FROM (from 0) and COUNT (50 at most) are always given, numbers first, so a
folder's name or a search for "in" can't be misread. Each line on the data
connection is tab-separated, ending in CR LF:

    318	4	126	12	/Manuals/Atari ST Internals.pdf

The fields are the id, the version, the pages, the page of the best hit and
the path. The final reply gives how many there are in all, for the next
page.
- The sixth field is a snippet: the words around the best page's best
  match, about 12 of them (FTS5's snippet), UTF-8, with each matched word
  between STX and ETX (0x02, 0x03) and an ellipsis (U+2026) where the text
  was cut; tabs, CR and LF in it are spaces. The Library window shows it
  under the document's row with its page (decided 3 Dec 2026: one row a
  document, its best page). A client that reads five fields ignores it.

## Opening: the variant

    SITE VARIANT RESET
    200 variant original
    SITE VARIANT pages=mono&pictures=screen&page_width=640&picture_width=640&column=600&aspect=16
    200 variant set
    SITE VARIANT pens=000000ff0000...           (several lines, each under 512 bytes)
    200 variant set

Each line has its own reply, as the client sends one command at a time. An
option that isn't one, or a value it can't have, is refused at its own line
(501, in pdfgate's words), and the variant is as it was before that line.

The options are pdfgate's names and checks: pages, pictures, page_width,
picture_width, double, pens, column, aspect, thumbs and keep. They build up
over as many lines as they need: pens for 256 colors is about 1.5 KB, and a
line is at most 600 bytes. A value that runs on over several lines is given
again with the same name, and its parts are joined. `SITE VARIANT RESET`
clears them. Since a value given again is joined to the one before, a
changed value (column 600 to 640) needs RESET and all the options again.
A session starts with the variant **original**, the masters as
they are, so an ordinary FTP client (EFTP) gets the files themselves. The
variant holds for the rest of the session, as TYPE does.

    SITE PREPARE /Manuals/Atari ST Internals.pdf
    112 work 12 of 126
    112 work 40 of 126
    200 ready 318 4 2381337

- If the variant is in the cache, the answer is the final line at once.
- Otherwise the AERA Gateway makes it, with a 112 line at most every half second and
  at least every 30 seconds. The pages it has made go to the bar, as
  pdfgate's progress does.
- The final line gives the id, the version and the variant's size.
- Then PASV, REST if it resumes, and RETR of the same path send the
  variant. PREPARE comes first: eftpgate's listener waits only 30 s for the
  data connection.
- RETR with a variant set that wasn't prepared for that path is refused:
  `450 SITE PREPARE first`. With the variant original it sends the master.
- An error is a 4xx or 5xx reply in aerapdf's words, as pdfgate gives
  them.

The Atari keeps the copy in its cache under the id and version. A Library
document can only be opened while the AERA Gateway answers (decided 1 Dec 2026), so
the cache holds only the session's copies.

## Storing

A document enters the Library only by a deliberate store: Save or Save as...
to the Library in EPDF, or the Library as EConvert's destination (decided
1 Dec 2026). Opening a file through the AERA Gateway never stores it.

    SITE BASE 4          (the version this save was based on; 0 for a new document)
    200 base 4
    PASV
    STOR /Manuals/Atari ST Internals.pdf
    150 ready
    226 stored 318 5 master

BASE is used up by the next STOR or EDIT, as REST is. A STOR without one
stores as `SITE BASE ANY` does, which is what an ordinary client (EFTP)
expects. REST then STOR, and APPE, are refused: `554 can't resume here: send
it whole` (SIZE gives the master's, so a resume would start at the wrong
place).

- STOR writes to `ROOT/.aera/incoming/` and renames into place only when the
  file is whole, so a dropped line loses nothing.
- BASE is checked before the 150 and again at the rename. If the master's
  version isn't BASE, nothing is stored, and the reply is
  `450 changed elsewhere 6` (its version now). The Atari asks the user to
  choose:
  - save as a copy, under a new name with BASE 0;
  - or replace, with `SITE BASE ANY`.

  The words are the owner's. The Atari can check MLST's AERA.ver before it
  sends, to spare a long upload.
- A new name whose file already exists, with BASE 0, is
  `450 already there 6`.
- MKD makes folders: EConvert sends a folder tree as it found it.
- RNFR/RNTO moves and renames, and keeps the id.
- DELE moves the master to `ROOT/.aera/trash/`. RMD of a folder that isn't
  empty moves the whole folder there. The Library window may show the trash
  later.

The last word of 226 says what the AERA Gateway kept (decided 1 Dec 2026):

- `master`: an ordinary PDF.
- `master-pages`: an optimized PDF with each page's original inside
  (`/AERA /Original`, "Keep the original pages"). The AERA Gateway makes its variants
  from those pages.
- `optimised` (the Library's own word on the wire; `optimized` is read as well since 25 Dec 2026): an optimized PDF with no original. It is its own master, and
  every Atari is sent it as it is. The Atari says so once, in the owner's
  words.

When an optimized PDF is saved to the Library, the Atari first looks for its
original, as doc.c's find_original does (`/AERA /Source /Path`, or `/Name`
in the folder above, with `/Bytes`). When it finds one, it sends the original
instead.

## Editing: SITE EDIT

A Library document whose pages were deleted or that had a PDF inserted is
never stored from its optimized copy. The Atari sends the edit, and the AERA Gateway
applies it to the master (decided 1 Dec 2026).

1. `SITE EDIT BEGIN` gives the TOKEN (`200 TOKEN`). Each inserted local
   PDF is sent with `STOR /.aera/edit/TOKEN-N.pdf`, N = 1, 2, ... These are
   originals, found by the same search as above.
2. The base and the page list:

       SITE BASE 4
       200 base 4
       PASV
       SITE EDIT TOKEN /Manuals/Atari ST Internals.pdf
       150 send the page list
       (the list on the data connection, then the Atari closes it)
       112 work 3 of 9
       226 stored 318 5 master

   The list is text, one line for each run of the new document's pages, in
   order:

       M 1-2          the master's pages 1 to 2
       A1 1-3         pages 1 to 3 of the first sent file
       M 4-9
       L 77 2-5       pages 2 to 5 of Library document 77 (its master)

3. The AERA Gateway checks BASE as STOR does, builds the new master from the listed
   pages, and stores it as one store (version + 1, the variants made again).
   An inserted Library document is named by its id, and the AERA Gateway takes its
   master. Nothing optimized becomes part of a master.
4. Under a new name (decided 2 Dec 2026, the AERA Orchestrator's review):
   an edited Library document saved where no document is yet is still built
   on the AERA Gateway from masters, never stored from the Atari's variant. The Atari
   sends `SITE BASE 0` and `SITE EDIT TOKEN NEWPATH` with a list of `L` lines
   (the original's id) and `A` lines only; the AERA Gateway builds a new document
   (version 1, a new id) and leaves the original unchanged. An `M` line
   there is 501; a name already taken is `450 already there N`.

EPDF's own tools/pdfedit does the build (`pdfedit OUT.pdf IN.pdf PAGES
[IN.pdf PAGES]...`), through src/pdfcopy.c and src/pdfsave.c as EPDF's Save
does. AERA-Gateway builds it from pdf/ beside aerapdf, so qpdf, which would
be a package on the AERA Gateway, isn't needed. The AERA Gateway turns the list into its
arguments. The sent files are deleted when the edit ends or the session
closes.

## Stop

eftpgate reads no command while a PREPARE or an EDIT runs, so the Atari's
Stop closes the control connection (common's conn_stop). The AERA Gateway then stops
aerapdf or pdfedit and keeps nothing half made: no partial variant in the
cache, no new master. The session's edit files are deleted, as for any
closed session.

## The trash

DELE and RMD move to `ROOT/.aera/trash/` under a name of their own there
(the id, or the time it came), so two documents of one name can both be
there.

## A file that isn't a PDF

Open (to the owner): a STOR of a file that isn't a PDF. The recommendation
(EFTP and the AERA Orchestrator) is to keep it as a plain file, listed but
not indexed or searched, with no variants; the other way is
`553 the Library keeps PDFs`. eftpgate has both behind
`--library-other refuse|keep`, refuse until the owner answers. Whether the
Library window shows such files is the owner's, with the screens.

A photo (decided 3 Dec 2026: EPDF opens a JPEG from the Library and from a
disk; AERA-Gateway's dd48ca7): a `.jpg` or `.jpeg` whose bytes start
`FF D8 FF` is a document of its own, `AERA.kind=picture;AERA.pages=1` in
MLSD, indexed by its name. PREPARE makes its variant with aerapdf as for a
PDF: one page in the photo's shape, upright by its EXIF orientation
(src/conv/picpdf.c). A STOR or SITE EDIT over the photo's own name is
`553 a picture: save it under another name`; EPDF goes to Save as...
itself (^S on a photo asks for a name, proposing NAME without `.jpg`). An
`L ID` line naming a picture takes its page from aerapdf's
`--keep-original` copy (an edit that began from a photo). On a disk EPDF
makes the page itself with the same picpdf.c (in epdfedit.ovl), as
`photo1.pdf` to `photo8.pdf` beside EPDF.PRG, removed when its window
closes (tests/hatari/photo.py; the Library's in libview.py).

Word documents (decided 3 Dec 2026, after EPDF 2.55; not built yet): a `.doc`
or `.docx` is a document of its own, its variant made on the AERA Gateway by LibreOffice
headless (run as a program, nothing linked) into a PDF, then by aerapdf as for
a PDF; the same step serves pdfgate for EPDF's Open on the Gateway and
EConvert's Gateway mode. Later the Atari reads a `.docx` itself (EPDF and
EConvert, no `.doc`). The Gateway's side is AERA-Gateway's.

## The Library window (option B)

The window (its screens decided 3 Dec 2026, every recommendation taken: a
Library menu, folders at the left and the list at the right, Name, Pages,
Size, Added and State, titles found as typed and the pages' text on
Return, a double-click opens the copy made for this Atari, Store with
"Make it for this Atari now" on and "Keep my copy on this Atari too" off,
the protected copy keeps its password, Save replaces with the earlier one
in the Trash, option A's place stays) needs these of the AERA Gateway. Every
list goes over a data connection, 50 lines at most a request, as SITE
SEARCH's; every new fact or field is added at the end, so an older client
reads on.

### Its rows

MLSD and the lists below give a document two more facts:

    ...;AERA.pages=126;AERA.added=20261128091500;AERA.state=ready; Atari ST Internals.pdf

- `AERA.added` is when the document first came into the Library (its id's
  first store), UTC; `modify` stays the master's last store.
- `AERA.state` for the session's variant (SITE VARIANT): `ready` (its copy
  is in the cache, so it opens at once), `making` (being prepared: by
  SITE PREPARE LATER, or another session's PREPARE), `locked` (protected:
  the password comes with PREPARE), or left out. `AERA.locked` stays as it is.
- `SITE SORT` takes `pages`, `added` and `state` as well: a click on a
  column's head sorts by it, a second reverses it, on the AERA Gateway,
  since the rows come 50 at a time.

### All documents, Recent and titles as typed

    PASV
    SITE FIND TITLE FROM COUNT [words...]    (SITE FIND TITLE 0 50 dsp fal)
    150 the documents
    (the data connection: one MLSD line for each document)
    226 found 3 ready 1

- The documents under the current folder and every folder under it (CWD
  to / for All documents), in the session's SITE SORT order, whose titles
  (their Library names) hold every word; the last word is a prefix, so a
  title is found while its word is still being typed. Case and accents
  are ignored (FTS5's unicode61 with remove_diacritics). With no words,
  every document there: the window's All documents.
- The 226 gives how many in all and how many of them are ready for the
  session's variant: "214 documents · 51 made for this Atari" is
  `SITE FIND TITLE 0 50` at / and its 226.
- Each line is MLSD's, the path from the current folder before the name
  (`Manuals/Atari ST Internals.pdf`), so the window can say where it is.
- The Atari asks after 300 ms without a key, so a burst of typing is one
  request; an answer to words since changed is dropped.

    PASV
    SITE FIND RECENT FROM COUNT
    226 found 12

- Recent: the documents opened from the Library (a RETR of a variant or
  of the master) by any Atari, newest first, the last 50 at most; MLSD
  lines as FIND TITLE's. The AERA Gateway keeps the time of each document's last
  opening in the index.

### The pages' text on Return

SITE SEARCH as above, with its sixth field; Return on a find opens the
document at that page (EPDF's goto after the open).

### Store, then "Make it for this Atari now"

    STOR /Manuals/Motorola DSP56000 user's manual.pdf
    226 stored 340 1 master
    SITE PREPARE LATER /Manuals/Motorola DSP56000 user's manual.pdf
    200 queued

PREPARE LATER queues the session's variant for that path and answers at
once; the AERA Gateway makes it after the store's index work, one at a time, and
the document's `AERA.state` is `making` till its copy is `ready` (or left
out if it fails: the failure is logged, and an ordinary PREPARE later says
why). It reads the session's SITE VARIANT as it stands at the request.
The Atari's window stays its own while the AERA Gateway works: PREPARE as it is
keeps the session till it ends (its 112 lines), which the window uses only
for the document being opened, on a second session.

A protected document stored with "Make it for this Atari now" has no
password yet, so it isn't queued: `450 protected: the password comes with
PREPARE`.

### The protected copy

The copy made for this Atari keeps the protection (decided 3 Dec 2026):
aerapdf writes the variant encrypted, AES-256 (revision 6), under the
password it was opened with (`--password-fd` and `--keep-password`, in
aerapdf since EPDF's main of 10 Dec 2026; GATEWAY.md). It is cached as any variant, under its id,
version and variant, and RETR sends it as it is; EPDF opens it with the
password it asked for. Until the AERA Gateway runs an aerapdf with
`--keep-password`, 1.70's way stands: the copy is unprotected, made for one
RETR and never cached.

### Saving over a document, and the Trash

- A STOR with BASE, or a SITE EDIT, that replaces a master moves the
  earlier master into the trash as a version of that id; the trash keeps
  the last 5 versions of each document (decided 3 Dec 2026), the oldest
  removed. "Save as new" is a STOR with BASE 0 under another name, as now.
- DELE and RMD go to the trash as now.

        PASV
        SITE TRASH LIST FROM COUNT
        150 the trash
        (the data connection: one line for each, newest first)
        226 found 7

  Each line is tab-separated: the trash item's own name (as `.aera/trash/`
  holds it), the document's id, its version, when it went to the trash
  (YYYYMMDDHHMMSS, UTC), its pages, its size, and the path it had.
- `SITE TRASH RESTORE NAME` puts it back at its path, as a new version of
  its id (the master there, if any, goes to the trash in its turn), or
  under "NAME 2" when its folder is gone or the name is another id's:
  `226 restored 318 6 /Manuals/Atari ST Internals.pdf`.
- `SITE TRASH EMPTY` removes everything in the trash: `226 emptied 7`.
  The window asks first.
- RETR of `/.aera/trash/NAME` sends the master as it is (with the variant
  original), so a version can be looked at before it is restored.

### Word documents in the window

As the AERA Gateway gives them (3 Dec 2026): `AERA.kind=word` in MLSD, with no
`AERA.pages` until it has been converted; opening one is a PREPARE, its
errors `451 no LibreOffice on the Gateway`, `451 the Word file took too
long`, `451 LibreOffice couldn't read it`, and a STOR or SITE EDIT over it
`553 a Word file: save it under another name`. The window shows the 451's
words in an alert, as the other failures.

## What EPDF's sources give the AERA Gateway (built by AERA-Gateway from pdf/)

- `build/pdftext --index FILE.pdf`: the index's text and facts in one run.
  It exits 5 for a PDF that needs a password (nothing on stdout): the index
  keeps it unindexed and MLSD gives it `AERA.locked=1`.
  stdout, UTF-8: a first line `pages N kind K title T` (K master,
  master-pages or optimized, from the catalog's /AERA; T the /Info /Title,
  maybe empty, to the end of the line), then each page's text after a form
  feed, pictures left out. A master-pages copy is read from its kept
  originals, an optimized one from its prepared text. Exit 0, or 1 with the
  reader's words on stderr. tests/libindex.py.
- aerapdf converts a master-pages file from the original pages it keeps,
  with no flag: the result is byte for byte the master's conversion, its
  /Source naming the master (mono, 256-color pages, and the originals kept
  again; tests/libindex.py). A variant of an optimized file is the file as
  it is.
- `build/pdfedit` (tools/pdfedit.c), for SITE EDIT.

## On the Atari

- `common/src/ftp.c`: EFTP's FTP client, in common, reading on through 1xx
  replies (ftp_reply_next), `ftp_quote_secret` for the password lines, and
  `ftp_data` for a command with a data connection of its own.
- `common/src/repo.c` (AERA-Atari fc4c57b) sits on top of it: login, the
  listings' facts, SORT, SEARCH, VARIANT (the password last, in pieces),
  PREPARE with progress, the cache by id and version (the session's copies,
  deleted at its close; a protected document's never reused), BASE with
  STOR and the 450 answers, and EDIT. common/tests/repo runs it against a
  stand-in; EPDF's tests/library.py against eftpgate itself.
- The family file dialog (common's filepick.c, AERA-Atari ea2dff6) takes a
  place beside the drives (FP_PLACE), built only with `-DFP_PLACES`: the
  Library entry is added when `ready()` says it answers, and `ready()`
  never waits.
- EPDF: `epdflib.ovl` (src/gem/libcli.c with repo.c, ftp.c), loaded into TT
  RAM where the machine has it, else the heap's tail. File > Open is the
  family dialog with the Library place where GATE= is set (LIBPORT=,
  eftpgate's, 2121 by default). Opening runs in the main loop's turns
  ("Making it for this Atari: page N of M", then "Opening from the
  Library: 216 KB of 480 KB"; Esc stops it). A protected document asks
  with askpass. Save as... into the Library stores the original where an
  optimized copy has one; a Library document's own Save sends its edits as
  the page list (EPDF keeps each page's origin through its edits); another
  name for an unedited one stores its master again there (RETR with the
  variant original, then STOR). tests/hatari/libview.py runs it all
  against eftpgate on Falcon:16 and ST:mono.
- The dialog's screens, approved as drawn (decided 2 Dec 2026):
  - **The place.** "Library" is the last entry of the drive pop-up, below a
    line, added once the Library answers. The drive button reads "Lib" and
    the folder line shows the Library's folder. The dialog opens where it was
    last.
  - **A folder.** Documents are listed by their Library names, without
    ".pdf", with their pages and date in place of size and date. One
    document at a time: All and None are hidden.
  - **Find** takes the Name field's place: Return or the Find button
    searches titles and full text in this folder and every folder under it.
    Each result row gives the name, `p.N` (the page of the best hit) and the
    last name of its folder, best first. Rows come 50 at a time, and
    scrolling to the end fetches the next 50. The line under the list says
    "37 found, best first. Esc: back to \". Open goes to that page.
  - **Save.** The save dialog with the Library chosen. The line under the
    list says what will be kept: "Kept: the original, made for each Atari"
    or "Kept: this optimized copy, as it is". An existing name asks the
    family's "NAME is there already. Replace it?".
  - **Alerts:**
    - `[2][NAME was changed|in the Library since you opened|it (on another Atari, or here|in another window).][Save a copy|Replace|Cancel]`,
      Cancel the default. Save a copy stores it as "NAME 2".
    - `[1][This optimized PDF has no|original, so the Library keeps|it as it is: every Atari is|sent this copy.][OK]`,
      once a document, after the `optimized` answer.
    - `[1][The Library isn't answering.|Check that the Gateway is on.][OK]`.
    - `[1][The Gateway needs updating to|open a protected PDF from the|Library.][OK]` (the 501 answer).
    - A protected document asks with askpass, as a local one does.
  - **The status bar:** "Opening from the Library: 45%, 216 KB of 480 KB",
    "Storing in the Library: 62%, 1 min left", "Making it for this Atari:
    page 31 of 126" (the 112 replies). Esc stops either, and a stopped
    store leaves the Library as it was.
- **Long names** (decided 2 Dec 2026). The Library keeps a document's name
  as it is given, up to 127 characters of UTF-8 (Hebrew included); 8+3 is
  only the Atari's own disks'. Saving to the Library proposes the PDF's
  title (/Info /Title, else the XMP's dc:title), cut at a character the
  Library refuses, and the file's name only where it has none. The Save as
  field scrolls past its 31 cells, and the 8+3 check is left out in the
  Library. EConvert's folder uploads name each file the same way, without
  asking; a name already in the folder gets " 2", " 3".
- **From a PC or Mac** (decided 2 Dec 2026): the Library's folder is shared
  on the home network by Samba on the AERA Gateway (a new package there; as a guest
  with no password, read and write, the home network only, SMB2 and 3), so files
  and folders are dropped in with their own names. The AERA Gateway notices them
  (inotify, then a scan at its start for anything missed) and adds each to
  the index within a minute: its id, its text and its title; a file still
  being copied is taken only once its size has held still. A file moved or
  renamed in the share keeps its id when its contents are the same. Files
  that aren't PDFs follow the non-PDF rule above.
  What a Mac or PC leaves behind (names beginning with a dot, Thumbs.db,
  desktop.ini) is neither listed nor indexed. EPDF's dialog shows only the
  files the index has (an AERA.id): one the AERA Gateway lists but hasn't taken in yet,
  or doesn't take, isn't offered (2.54 offered it, and opening it said "no such
  document"; fixed 3 Dec 2026).
- **Names the AERA Gateway refuses** (STOR, MKD, RNTO): `\ / : * ? " < > |` and
  control characters, more than 127 characters, and "", "." or "..", each
  with a 553 and its words. The Atari cuts a proposed title at the same set
  and refuses it in the save dialog first.
- **The Library window as built** (option B, its screens decided 3 Dec 2026;
  src/gem/libview.c in `epdflib.ovl`, its list on common/ui/listview.c (made in src/gem first, to
  move; in common's ui/ since 10 Dec 2026). The Library menu sits between Page and Window and is
  grayed without GATE=: Open the Library, Store document... ^T, Find in the
  Library. The window is outside the documents' set (^W and ^U treat it as
  one more window; ^U closes it and leaves EPDF running). Folders at the left
  (All documents, Recent, the Library's folder tree, Trash; Tab moves between
  them and the list; decided 13 Dec 2026: folders inside folders, each
  indented two cells under its parent with an arrow, \x03 closed and \x02
  open, shown only where a folder holds folders (decided 15 Dec 2026: each
  folder in view counted by a quiet MLSD while nothing else is asked, its
  sub-folders not taken in, "libwin-peek PATH N"; a folder something moved
  into shows its arrow at once and is counted again); at first the top level
  only, a folder's sub-folders taken in when it is first opened by its arrow, a double
  click or Right, the status line saying "Loading the folders in NAME..."
  till they come ("Loading NAME..." while a folder's list comes;
  "libwin-loading"); the column scrolled by a pane bar of its own when its
  rows don't fit ("libwin-fscroll TOP"); Left closes it or goes to its parent; a folder closed over
  the chosen one is chosen; at most 200 folders known), the list at the right with Name, Pages, Size, Added
  (DD.MM.YY) and State ("not made yet" for a document not yet made for this
  Atari; decided 13 Dec 2026: its figures drawn as any other's, not dimmed);
  the line between the folders and the list dragged (graf_dragbox) sets the
  folders' width, kept as LIBFOLDERS= in EPDF.INF; a click on a
  column's head sorts by it (SITE SORT; Added newest first), again the other
  way. The info line says "214 documents · 51 made for this Atari". Find
  takes titles as typed (one FIND TITLE 300 ms after the last key); with
  "Titles and text" chosen, Return asks the pages' text (SITE SEARCH), each
  hit with a line under it, "p 4: ...their words...". Return or a double
  click opens the copy made for this Atari in a window of its own, a hit's
  at its page; the right button gives Open, Open the original, Make it for
  this Atari (PREPARE LATER), Rename..., Move to... (The top or a folder)
  and Move to the Trash (decided 13 Dec 2026: Rename and Move through
  common's repo_rename, RNFR/RNTO, the id kept; a row dragged onto a folder
  moves it there, onto the Trash to the Trash), and in the Trash Put
  back and Empty the Trash. The right button on a folder (decided 13 Dec
  2026) gives New folder... (MKD inside it; on All documents or Recent at
  the top), Rename... and Move to... (RNFR/RNTO: the ids under it kept;
  never into itself), Move to the Trash (RMD: a folder that isn't empty
  goes to the Trash whole); a folder dragged onto another moves into it,
  onto All documents to the top, onto the Trash to the Trash. After each,
  the folders it left and went to are listed again (MLSD), the open ones
  under them opened again. Move to... and the Store dialog's folder offer
  The top and every folder the window knows, indented (40 at most). Store document... takes a file from the family
  dialog, then asks its name, folder, "Make it for this Atari now" (on) and
  "Keep my copy on this Atari too" (off: the file is deleted once stored,
  unless it is open). Every request runs on libcli.c's job stack in the
  main loop's turns, one at a time; a list asked while another runs is
  asked when it ends, and the rows shown stay until the new list's first
  row comes. Log lines for the rigs: "libwin open|closed", "libwin-geom",
  "libwin-list titles|search|trash|recent N of M from F", "libwin-click",
  "libwin-menu N", "libwin-delete|restore|empty ok|failed", "libwin-rename
  FROM TO" and "libwin-rename ok|failed", "libwin-drop NAME N" (the folder's
  row), "libwin-folds N", "libwin-tree PATH" (a folder's sub-folders
  listed), "libwin-fold open|closed PATH", "libwin-folder new|move|trash
  PATH" and "libwin-folder ok|failed PATH", "libwin-folder-drop NAME N", "libwin-later
  queued", "libwin-store". tests/hatari/libwin.py (`make libwin-test`, Falcon:16
  and ST:mono) runs each against eftpgate; tests/hatari/libtree.py (`make
  libtree-test`) the folder tree.
