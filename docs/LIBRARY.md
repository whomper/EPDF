# The Library: the protocol (draft for review)

The Library is the family's Document Repository: documents kept on the Pi,
opened and saved from the Atari through the family's file dialog (decided
1 Dec 2026). EPDF uses it first. This is the draft of the protocol, for EFTP's
session to review (eftpgate's protocol is EFTP's) before AERA-Gateway builds
the Pi side. Nothing here is built yet.

## What it keeps

- The Library is a folder tree on the Pi: `eftpgate --library ROOT`. Phase 1
  serves a folder on the Pi. A NAS or USB share needs packages on the Pi
  (cifs-utils, nfs-common), and that is a separate decision.
- Each document is one file in the tree, its **master**: the original PDF.
  The user never sees two files.
- The Atari is only ever sent an **optimised copy**, a variant. The Pi makes it
  from the master with aerapdf, for the options the Atari names: EPDF's one
  optimisation setting, its screen's pens and the column. The Pi keeps each
  variant in its cache (`ROOT/.aera/variants/`). A variant is removed when
  its master changes, and an old one is removed when the cache passes its
  size.
- Search, and every other operation on the Pi, works on the masters.
- There is one copy of each document, with no version history (decided
  1 Dec 2026). Each document has a **version number** that goes up by one at
  every store, and that number tells a save that the master changed
  elsewhere.
- Each document has an **id** that stays the same through renames and moves.
  The Atari's cache names its copies by id and version.
- The index is `STATE/library.db`: SQLite with FTS5, both in Python and in
  Raspberry Pi OS's libsqlite3, so the index adds no package. It holds:
  - for each document: its id, path, size, time, version, pages and title;
  - each page's text, which aerapdf extracts when the document is stored.

  At login, and then every few minutes, the Pi checks the tree against the
  index by size and time, so files copied onto the Pi by other means are found.
- `ROOT/.aera/` is the Pi's own. It is never listed, and the Atari can't
  write to it except through the commands below.

## Logging in

The Library is a site that eftpgate serves itself. It doesn't relay to
another server.

    USER library
    PASS (anything, or --library-password's when it is set)
    230 the Library: 1234 documents

Every other login works as before. The home-network rule (`--allow`) stands.
Paths are confined to ROOT: `..`, symbolic links out of ROOT, and `.aera` are
refused with 550. The log names no path or document (7.3).

## Browsing

The Atari browses with `CWD`, `PWD`, `MLSD`, `MLST`, `SIZE` and `MDTM`, as on
any server. Names are UTF-8, and the Atari shows them in its character set.
MLSD adds three facts to a document:

    type=file;size=482113;modify=20261201101500;AERA.id=318;AERA.ver=4;AERA.pages=126; Atari ST Internals.pdf

- `SIZE` and `MDTM` give the master's.
- MLSD lists folders first, then documents by name, ignoring case.
- `SITE SORT name|modify|size [asc|desc]` changes the order of this session's
  listings. Recent and favourites belong to the Library window, phase 3.
- The data connection is a stream, so an 8 MHz ST draws the rows as they
  come and needs no paging.

## Searching

    SITE SEARCH [IN /folder] [FROM n] [COUNT m] words...

It searches the titles and the full text (decided 1 Dec 2026). The reply is a
multi-line reply, one line for each matching document, best first:

    211-found 37
    211-318	4	126	12	/Manuals/Atari ST Internals.pdf
    211-...
    211 end

The fields are tab-separated: id, version, pages, the page of the best hit
and the path.

- `FROM` and `COUNT` page the results. COUNT is 50 at most, and 20 when not
  given.
- A snippet of the text around the hit can be added as a sixth field if the
  screens show one. The results list itself is the owner's.

## Opening: the variant

    SITE VARIANT pages=mono&pictures=screen&page_width=640&picture_width=640&pens=...&column=600&aspect=16
    200 variant set

The options are pdfgate's names and checks: pages, pictures, page_width,
picture_width, double, pens, column, aspect, thumbs and keep. The variant
holds for the rest of the session, as TYPE does. `SITE VARIANT original`
sends the masters as they are.

    SITE PREPARE /Manuals/Atari ST Internals.pdf
    211-work 12 of 126
    211-work 40 of 126
    ...
    200 ready 318 4 2381337

- If the variant is in the cache, the answer is the last line at once.
- Otherwise the Pi makes it, sending a progress line at most every half
  second. The pages it has made go to the bar, as pdfgate's progress does.
- The last line gives the id, the version and the variant's size.
- Then `RETR` of the same path sends the variant, and `REST` resumes it.
- An error is a 4xx or 5xx line in aerapdf's words, as pdfgate gives them.

The Atari keeps the copy in its cache under the id and version. A Library
document can only be opened while the Pi answers (decided 1 Dec 2026), so
the cache holds only the session's copies.

## Storing

A document enters the Library only by a deliberate store: Save or Save as...
to the Library in EPDF, or the Library as EConvert's destination (decided
1 Dec 2026). Opening a file through the Pi never stores it.

    SITE BASE 4          (the version this save was based on; 0 for a new document)
    STOR /Manuals/Atari ST Internals.pdf
    226 stored 318 5 master

- STOR writes to `ROOT/.aera/incoming/` and renames into place only when the
  file is whole, so a dropped line loses nothing.
- If the master's version isn't BASE, nothing is stored, and the reply is
  `450 changed elsewhere 6`. The Atari asks the user to choose:
  - save as a copy, under a new name with BASE 0;
  - or replace, with `SITE BASE ANY`.

  The words are the owner's. The Atari can check MLST's AERA.ver before it
  sends, to spare a long upload.
- A new name whose file already exists, with BASE 0, is also 450.
- MKD makes folders: EConvert sends a folder tree as it found it.
- RNFR/RNTO moves and renames, and keeps the id.
- DELE moves the master to `ROOT/.aera/trash/`. RMD of a folder that isn't
  empty moves the whole folder there. The Library window may show the trash
  later.

The last word of 226 says what the Pi kept (decided 1 Dec 2026):

- `master`: an ordinary PDF.
- `master-pages`: an optimised PDF with each page's original inside
  (`/AERA /Original`, "Keep the original pages"). The Pi makes its variants
  from those pages.
- `optimised`: an optimised PDF with no original. It is its own master, and
  every Atari is sent it as it is. The Atari says so once, in the owner's
  words.

When an optimised PDF is saved to the Library, the Atari first looks for its
original, as doc.c's find_original does (`/AERA /Source /Path`, or `/Name`
in the folder above, with `/Bytes`). When it finds one, it sends the original
instead.

## Editing: SITE EDIT

A Library document whose pages were deleted or that had a PDF inserted is
never stored from its optimised copy. The Atari sends the edit, and the Pi
applies it to the master (decided 1 Dec 2026).

1. Each inserted local PDF is sent with `STOR /.aera/edit/TOKEN-N.pdf`,
   N = 1, 2, ... TOKEN comes from `SITE EDIT BEGIN` (`200 TOKEN`). These are
   originals, found by the same search as above.
2. The page list is sent:

       SITE EDIT TOKEN BASE 4 /Manuals/Atari ST Internals.pdf
       211-work 3 of 9
       226 stored 318 5 master

   with the list on the data connection as text, one line for each run of
   the new document's pages, in order:

       M 1-2          the master's pages 1 to 2
       A1 1-3         pages 1 to 3 of the first sent file
       M 4-9
       L 77 2-5       pages 2 to 5 of Library document 77 (its master)

3. The Pi checks BASE as STOR does, builds the new master from the listed
   pages, and stores it as one store (version + 1, the variants made again).
   An inserted Library document is named by its id, and the Pi takes its
   master. Nothing optimised becomes part of a master.

EPDF's own tools/pdfedit does the build (`pdfedit OUT.pdf IN.pdf PAGES
[IN.pdf PAGES]...`), through src/pdfcopy.c and src/pdfsave.c as EPDF's Save
does. AERA-Gateway builds it from pdf/ beside aerapdf, so qpdf, which would
be a package on the Pi, isn't needed. The Pi turns the list into its
arguments. The sent files are deleted when the edit ends or the session
closes.

## What aerapdf needs (EPDF's sources, built by AERA-Gateway)

- `--text`: each page's text for the index (the reader that build/pdftext
  uses).
- pdfedit (tools/pdfedit.c) built beside it, for SITE EDIT.
- A way to tell master, master-pages and optimised apart (the catalog's
  `/AERA` entry), and a conversion of a master-pages file from its
  `/Original` forms.

## On the Atari

- `common/src/ftp.c`: EFTP's FTP client, moved to common unchanged.
- `common/src/repo.c` sits on top of it: login, the listings' facts, SEARCH,
  VARIANT, PREPARE with progress, the cache by id and version (its size in
  the INF), BASE and the 450 answer, and EDIT.
- The client is built as an overlay loaded when used, into TT RAM where the
  machine has it (ovl.c's pf_ovl_alloc).
- The family file dialog (common's filepick.c) gets a hook that the program
  fills in. The Library place appears only in a program that links the
  client and has a Gateway set. Local drives are drawn at once, and the
  Library entry is added when the Pi answers: a dead Pi costs a short
  timeout, never the first draw.
- The dialog's look and words, the Library window, recent, favourites, the
  "changed elsewhere" choice and the note for an optimised file without its
  original all go to the owner as screens before they are built.
