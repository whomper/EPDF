# The test corpus

EPDF is tested on PDFs as people have them, not only on small made-up files (the family's rule 1.7). The
corpus is a set of freely redistributable PDFs: `python3 tools/fetch-corpus.py` fetches them into
`build/pdfs`, checks each against the sha256 pinned in `tools/corpus.json`, and makes the generated ones.
None of them is committed. The made-up files of the unit tests and fault cases stay beside it.

| Case | What it exercises | Where it comes from |
| --- | --- | --- |
| novel-twocities | a long novel of plain text: reading, reflow, the text store, scrolling a big book | Project Gutenberg, public domain |
| novel-boymechanic | a book of text with line drawings and a page-sized one-bit scan: memory on a 1 MB ST | Project Gutenberg, public domain |
| manual-compendium | a big manual: many fonts, tables, listings, contents pages | Internet Archive (Atari documentation shared by the community) |
| manual-stinternals-text | a scanned book with a text layer: big pictures behind text, the reader's peak memory | Internet Archive, read here only |
| scan-stinternals | scanned pages as JPEG: the DSP on a Falcon, the 68000's decoder | Internet Archive, read here only |
| scan-gfabasic | a big scanned manual: a large file, pictures in view | Internet Archive, read here only |
| tech-rfc9110 | technical text of about 200 pages: monospaced listings, headings | IETF Trust, BSD-licensed text |
| tech-rfc2616 | an older RFC: LZW-compressed streams | IETF Trust, BSD-licensed text |
| datasheet-mc6850 | a scanned datasheet | Internet Archive, read here only |
| datasheet-ym2151 | a datasheet: tables, diagrams, two columns | Internet Archive, read here only |
| magazine-nasa-ask | a magazine with photos and columns | NASA, public domain |
| photo-nasa-sunda | photos with captions: big pictures, the content loop | NASA, public domain |
| photo-shuttle | a pamphlet with photos | NASA, public domain |
| map-europe | a map in vectors: the content interpreter's numbers | Maps of the World, public domain |
| map-physical-world | a big map in vectors: the heaviest page of the corpus | Maps of the World, public domain |
| map-timezones | a map in vectors | Maps of the World, public domain |
| hebrew-idf-guide | Hebrew text: right to left, the Atari's Hebrew codes | CC0, Internet Archive |
| hebrew-hava | Hebrew text | CC0, Internet Archive |
| scan-patent-ccitt | a scanned patent: CCITT fax pictures | US patent, public domain |
| gen-hebrew | Hebrew in an embedded TrueType font | made here (Genesis 1, public domain; DejaVu Sans) |
| gen-charts | charts in vectors | made here |
| gen-orbit | magazine pages: colour photos, headings, two columns, a pull quote, a highlight; the showcase pictures' page | made here (`tools/gen_orbit.py`: words written for it, NASA photographs, public domain, pinned by sha256) |
| enc-rc4-40 | encrypted, RC4 40-bit with an empty user password | novel-twocities, encrypted here with qpdf |
| enc-rc4-128 | encrypted, RC4 128-bit | the same |
| enc-aes-128 | encrypted, AES 128-bit | the same |
| enc-aes-256 | encrypted, AES 256-bit | the same |

"Read here only" means the file is fetched for the tests on the build machine and never put in this
repository or a release.

## Where the rigs use it

- `tests/hatari/big.py` opens every case on a 1 MB ST and reports pages and pictures refused;
  `tests/hatari/measure.py` and `tools/measure` time the reader on each; `tests/hatari/profile.py` profiles
  one (the maps, novel-twocities).
- `make test` runs the host tests on the cases it has (the extractor against poppler, JBIG2 and JPX
  pictures, the converter), and passes over those not fetched.
- The showcase pictures (`tests/hatari/frontshot.py`) are taken on gen-orbit.

## The speed rows

`tests/hatari/speed.py` times each action against the guidelines' times. Until 2.60 its rows ran on a
30-page book made by `tests/hatari/pdfgen.py` (text only). From the next release the paired speed runs
also take two corpus cases, named in the report (`EPDF_DOC=NAME`):

- **tech-rfc9110**, the typical case: a long text with headings and listings;
- **gen-orbit**, the heavy case: colour photos, two columns and a highlight on every page.

The made-up book stays as the row that compares with the releases before.
