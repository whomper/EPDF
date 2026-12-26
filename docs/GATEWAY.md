# Gateway mode: PDFs converted by the AERA Gateway (pdfgate)

EConvert and EPDF can have a PDF converted by the AERA Gateway
instead of by the Atari itself: the PDF goes to pdfgate, AERA-Gateway's `pdf`
service, and the converted PDF comes back. The converted file is the same,
byte for byte, as EConvert writes on a Falcon with the same settings
(`CONVERTED-PDF.md`): the Gateway runs `aerapdf`, which is EPDF's own converter
(`tools/econvert.c` and `src/conv/`) built for Linux. One difference: a
Falcon whose memory can't hold a page's double size (1280 pixels wide)
whole leaves that page's double picture out (a stock 4 MB one does); the
Gateway always has the room for it.

The Gateway's side lives in AERA-Gateway (`gateway/pdfgate.py`, `pdf/`), its
copy of the converter taken from this repository by its
`tools/sync-pdf.sh` at a named commit. The protocol is EPDF's: a change to
it is made here first, then in pdfgate. Everything the user sees says
"Gateway" (guideline 7.3, decided 7 Nov), and the docs "the AERA Gateway"
(decided 9 Dec 2026): what it runs on is said only in AERA-Gateway's own pages.

## The exchange

HTTP/1.1 over a plain TCP connection to the Gateway (port 8380 by default), one
PDF per connection. EConvert and EPDF send:

    POST /convert?pages=mono&photos=indexed&pictures=screen&page_width=640&picture_width=640&double=1&name=REPORT.PDF HTTP/1.1
    Host: PI_IP
    Content-Length: N

and then the PDF's N bytes, read from disk and sent in pieces. Every
option may be left out (the converter's own default then); they are
EConvert's settings:

| Option          | Values                      | econvert's flag      |
|-----------------|-----------------------------|----------------------|
| `pages`         | `none`, `mono`, `colour`    | `--pages`            |
| `photos`        | `indexed`, `jpeg`           | `--photos`           |
| `pictures`      | `page`, `screen`            | `--pictures`         |
| `page_width`    | 160 to 4096                 | `--page-width`       |
| `picture_width` | 64 to 4096                  | `--picture-width`    |
| `double`        | `1`, `0`                    | `--normal-pages` (0) |
| `name`          | the PDF's own name          | (kept in the result) |
| `translate`     | a language, ISO 639-1 (`en`, `he`, ...) | `--translate` (below) |
| `thumbs`        | `1`                         | `--thumbs`           |
| `pens`          | 2 to 256 pens, 6 lower-case hex digits each | `--pens-hex` |
| `column`        | 64 to 4096                  | `--column`           |
| `aspect`        | 4 to 64                     | `--aspect`           |

`thumbs=1` (EPDF 2.33, decided 15 Nov 2026; AERA-Gateway 1.48 on, an older one refuses it): each page carries
its preview, its `/Thumb` (CONVERTED-PDF.md, "The page's preview"). EConvert sends it with **Page
previews** checked in its Settings, EPDF's Open on the Gateway while View > Page strip is checked; without
it the converted PDF has none.

`pens`, `column` and `aspect` (EPDF 2.41, Faster display; decided 17 Nov 2026): the Atari's screen's pens
by hardware register (register 0 first, red, green and blue as two hex digits each), the text view's
column in pixels and a pixel's height to its width x 16 (16 square). Each picture in color or gray then
also carries a copy in those pens at the size the text view shows it (CONVERTED-PDF.md, "Faster
display"). EConvert sends them with **Optimize for: Faster display** (its default); EPDF's Open on the
Gateway always, on a screen of 256 colors or fewer, with its window's column as it is. A pdfgate without
them refuses `pens` (400, "no option pens"): EPDF and EConvert then ask again without, and the PDF comes
as before.

`translate` (decided 8 Nov 2026; EPDF with View > Translate checked): the converted PDF also carries each
page's text translated into that language (CONVERTED-PDF.md, `/Translation`), translated on the
Gateway's own machine by its translation service, so the text crosses the network once. Without
`translate` the exchange is byte for byte as before. The 102 answers cover converting and translating
(the Atari says "The Gateway is converting and translating..."). The final 200 also carries
`X-Translate-From: CODE` (the language most of the pages were in) and, when every page was in that
language already, `X-Translate-Same: 1`. The translation service's refusals come back as pdfgate's:
422 `pdfgate: no translation from LANG into LANG` (a pair not installed: "Settings > Languages" on the
Atari), 503 `pdfgate: the translation service is busy`, 504 as before.

`name` is what the converted PDF's AERA entry records as the original
(`/Name`): letters, digits, `_`, `.`, `-` and spaces, at most 64, not
starting with a dot. Anything else in the query is refused.

While the Gateway converts, it answers with interim responses, at most two a
second:

    HTTP/1.1 102 Processing
    X-Progress: 3125/8000

(`DONE/TOTAL`, thousandths of the file's pages, as `CVOPT.progress` gives
them), and then one final response:

- `200`, `Content-Type: application/pdf`, `Content-Length`: the converted
  PDF, written to disk in pieces as it comes;
- or an error, `Content-Type: text/plain`, one line starting `pdfgate: `,
  which the Atari shows in its alert as it is:

| Status | When                                                  |
|--------|-------------------------------------------------------|
| 400    | an option or value it doesn't take                    |
| 403    | the Atari isn't on the home network, or not `--allow`ed |
| 411    | no `Content-Length`                                   |
| 413    | the PDF is bigger than the Gateway takes (64 MB)           |
| 415    | the body isn't a PDF                                  |
| 422    | the converter couldn't convert it (its reason)        |
| 503    | no converter on the Gateway                               |
| 504    | the conversion took too long (600 s)                  |

The connection closes after the final response.

`GET /version` answers `aerapdf COMMIT`: the EPDF commit the Gateway's
converter was built from.

### A password-protected PDF (decided 1 Dec 2026)

A PDF that needs a password is converted only when the user asks and gives it. EConvert first
warns, once a file: "The optimized copy of NAME won't need a password: anyone with the file can read
it." (Cancel / Convert); then it asks for the password with the family's prompt (common's askpass).
EPDF's Open on the Gateway does the same for a protected document it shows, with the password it
opened it with (nothing asked twice). The converted copy carries no password and no /Encrypt: its
text, pictures and pages are plain, as the warning says.

**The request.** The password goes in a request header, never in the query (a query string is the
part servers log):

    POST /convert?pages=mono&...&name=REPORT.PDF HTTP/1.1
    Host: PI_IP
    X-PDF-Password: BASE64
    Content-Length: N

BASE64 is the password's UTF-8 bytes in Base64 (RFC 4648, no line breaks), so a password with any
character travels as one header line. Over plain HTTP on the home network only (pdfgate's rule
7.3: it answers only the home network). Without the header the exchange is as before.

**pdfgate** (AERA-Gateway):
- never writes the header, its value or anything taken from it (its length, a hash) to its log, an
  error's words or a file on disk;
- passes the password to aerapdf through an inherited pipe: `aerapdf --password-fd N ...`, N the
  pipe's descriptor, the password's UTF-8 bytes then the pipe closed. Never on aerapdf's command line
  (which `ps` and /proc show to every user) and never in its environment;
- keeps it in a `bytearray`, overwritten with zeros once aerapdf has read it and again when the
  request ends, whatever the outcome;
- a PDF that needs a password and has none, or a wrong one: 401 `pdfgate: the PDF needs a password`.
  The Atari then asks again ("Wrong password: try again.") and sends the request again. A pdfgate
  before this refuses the header's PDF as today (422, the converter's words), and the Atari says so.

**aerapdf** (EPDF's sources, `tools/econvert.c`): `--password-fd N` reads the password from
descriptor N to its end (at most 384 bytes), gives it to the reader (`pdf_password`, which tries it as
the user's and then the owner's) and wipes its copy; the reader's own copy is wiped once the file is
open. An encrypted PDF without the password, or with a wrong one, exits with code 5 and "needs a
password" on stderr (pdfgate's 401).

`--keep-password` (before `--password-fd`, which it needs: alone it exits with code 2) writes the copy
encrypted under that same password: AES-256, revision 6 (PDF 1.7's extension level 3 and PDF 2.0),
a random file key, every stream and string sealed, metadata too. The author's restrictions are
carried when the original was opened with its user's password (EPDF keeps Copy and Print grayed in
the copy as in the original); opened with its owner's, the copy has none (`/P -4`). Each copy has its own key
and `/ID`. EPDF, qpdf and poppler open it with the password and refuse it without
(`tests/keeppw.py`, in `make test`).

**The Library** (LIBRARY.md): a protected master is stored as it is and not indexed (its text can't
be read without the password, and the AERA Gateway never keeps one). Its variant is made only when the Atari
gives the password with its PREPARE (EFTP's review, agreed 2 Dec 2026):

1. `SITE VARIANT password=PIECE` lines, last of the variant's lines: the Base64 split into pieces of
   at most 480 characters (384 bytes of UTF-8 are 512 of Base64, past the 512-byte line), joined at
   PREPARE. Each line is answered `200 variant set`, as every SITE VARIANT line; no reply ever
   echoes the value (replies show in the client's log pane).
2. The Atari sends them with common's `ftp_quote_secret(f, line, 2)` (ftp.c), which shows
   `SITE VARIANT ********` in the log pane and the connection log and wipes its copy; never with
   `ftp_quote`. The same for any PASS it sends.
3. eftpgate keeps the password apart from the variant's options, in a bytearray zeroed as pdfgate's,
   never in an exception's text or a log line, and drops it at `SITE VARIANT RESET`, at PREPARE
   whatever its outcome, and at the session's end. It passes it to aerapdf by the pipe, as pdfgate.
   The variant made with it is sent once and not cached.
4. No password, or a wrong one: `450 the PDF needs a password` (the Atari asks again: "Wrong
   password: try again."). A Gateway before this (1.68) answers `501 no option password`, and the
   Atari says the Gateway needs updating.
5. Optional: the MLSD fact `AERA.locked=1` on a protected master, so the Atari can ask for the
   password before PREPARE.


### aerapdf and the translator (who does what)

aerapdf is EPDF's converter (`tools/econvert.c`): EPDF builds and tests it. The translator is the
Gateway's (AERA-Gateway's session builds it): a program `translateclient` on the Gateway that sends
text to translategate on the same machine. pdfgate runs

    aerapdf ... --translate CODE --translator PATH IN.pdf OUT.pdf

and aerapdf, for each page, after its text is made:

- runs `PATH --to CODE` with the page's paragraphs on its standard input: UTF-8, paragraphs separated
  by an empty line, a paragraph's soft breaks as spaces, the lines CONVERTED-PDF.md leaves out not sent
  (a page with nothing to send is not run);
- reads the translation from its standard output, the same paragraphs in the same order, separated
  by an empty line, and on its standard error first line `from CODE` (or `same CODE`);
- exit status 0 done; 2 the pair isn't installed, 3 busy, 4 too long: aerapdf stops and pdfgate
  answers 422, 503 or 504; any other: 422.

`--progress` goes on counting the pages' thousandths, translating included. The translator splits the
text into pieces of 2 KB for translategate, keeps nothing and logs no word of it (TRANSLATION-SERVICE.md).
A stand-in translator in EPDF's tests (`tests/pigate/`) lets aerapdf's side be tested without an engine.

## On the Atari

- Through common's `net_tos.c` (STinG, MiNTnet, MagiC-Net); the Gateway by its
  address (`PI_IP`), not its name.
- The PDF is read from disk and the result written to disk a piece at a
  time: nothing is held whole, so an ST with 1 MB can do it.
- Esc stops it; the window is answered between pieces, within the
  family's times.
- With Gateway mode off, nothing of this runs and nothing is sent.
- The log names the Gateway and the bytes, never a file's name or contents.

## On the Gateway

`sudo aera-gateway install pdf --allow ATARI_IP` builds `aerapdf` (with
`cc` and `make`) and starts pdfgate. One conversion at a time, each with
600 s and 768 MB at most; the PDF and the result are on the Gateway's disk
only while it runs. The log says who converted how many bytes, never the
file's name or what is in it.
