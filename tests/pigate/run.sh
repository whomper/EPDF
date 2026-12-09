#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 AERA | Erez Yaary
# pigate.c against the Gateway's protocol on this computer: the stand-in
# tests/pigate/fakegate.py with this build's converter (build/econvert); no
# other AERA program (guidelines 1.2, decided 8 Nov 2026). A PDF converted
# through it is the same, byte for byte, as build/econvert writes on its own;
# a stop half-way leaves no file; a refusal comes back in its words.
#
# By default against pdfgate.py itself, from EPDF's read-only gateway/ copy
# (tools/sync-gateway.sh; PDFGATE=FOLDER for another): EPDF tests every
# change to pdfgate (guidelines 1.2); PDFGATE=none, or no copy: the stand-in.
#
# AERAPDF=PROGRAM gives the Gateway another converter (AERA-Gateway's aerapdf
# built from its pdf/): every PDF it makes must be build/econvert's, byte for
# byte.
#
#   [PDFGATE=FOLDER|none] [AERAPDF=PROGRAM] tests/pigate/run.sh [IN.pdf]   (a book of 6 pages, a photo on its second)
set -e
cd "$(dirname "$0")/../.."
fonts=${FONTS:-third_party/liberation/fonts}
w=$(mktemp -d)
trap 'kill $pid 2>/dev/null; rm -rf "$w"' EXIT
in=$1
if [ -z "$in" ]; then
	in=$w/BOOK.PDF
	python3 -c 'import sys; sys.path.insert(0, "tests/hatari"); from pdfgen import make_pdf, book, jpeg; make_pdf(sys.argv[1], book(6), pictures={1: (jpeg(200, 150), 200, 150, 300, 225)})' "$in"
fi
make -s build/econvert
cc -O1 -Wall -Wextra -Werror -Wno-unused-parameter -Wno-sign-compare -fsanitize=address,undefined \
   -Isrc -Icommon/src -o "$w/test_pigate" tests/pigate/test_pigate.c src/pigate.c \
   common/src/conn.c common/src/tls_none.c common/src/util.c common/src/charset.c src/pdfio_host.c src/conv/cvio_host.c
port=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')
PDFGATE=${PDFGATE:-gateway}
aerapdf=${AERAPDF:-build/econvert}
echo "the converter at the Gateway: $aerapdf"
[ "$PDFGATE" != none ] && [ -f "$PDFGATE/pdfgate.py" ] || PDFGATE=
if [ -n "$PDFGATE" ]; then
	echo "aerapdf test" > "$w/SOURCE"
	echo "the Gateway: pdfgate.py from $PDFGATE"
	python3 "$PDFGATE/pdfgate.py" --bind 127.0.0.1 --port "$port" --aerapdf "$aerapdf" --fonts "$fonts" \
		--source "$w/SOURCE" --tmp "$w" 2> "$w/gate.log" &
else
	echo "the Gateway: EPDF's stand-in, tests/pigate/fakegate.py"
	python3 tests/pigate/fakegate.py --port "$port" --aerapdf "$aerapdf" --fonts "$fonts" --log "$w/gate.log" &
fi
pid=$!
sleep 1
"$w/test_pigate" "$port" "$in" "$w/pi.pdf"
build/econvert --fonts "$fonts" --pages mono --pictures screen --page-width 640 --picture-width 640 \
	"$in" "$w/direct.pdf" > /dev/null
cmp "$w/pi.pdf" "$w/direct.pdf" && echo "ok   the Gateway's PDF is the direct one, byte for byte"
# Faster display: 16 pens, the column 600 (test_pigate.c's PENS); a Gateway
# that has pens= converts with them, as build/econvert does; one without
# refuses them and is asked again without (the PDF as before)
PENS=1 "$w/test_pigate" "$port" "$in" "$w/pens.pdf"
if { [ -z "$PDFGATE" ] || grep -q '"pens"' "$PDFGATE/pdfgate.py"; }; then
	hex=$(python3 -c 'print("".join("%02x%02x%02x" % (i * 17, 255 if i & 1 else 0, 255 - i * 16) for i in range(16)))')
	build/econvert --fonts "$fonts" --pages mono --pictures screen --page-width 640 --picture-width 640 \
		--pens-hex "$hex" --column 600 --aspect 16 "$in" "$w/pdirect.pdf" > /dev/null
	grep -q /AERAShown "$w/pdirect.pdf" && cmp "$w/pens.pdf" "$w/pdirect.pdf" && echo "ok   pens=: the Gateway's PDF is the direct one with --pens-hex"
	# a screen of 256 colours (EPDF 2.51): colour pages at 8 bits a pixel in
	# its pens (test_pigate.c's 3-3-2 pens)
	PENS=256 PAGES=colour "$w/test_pigate" "$port" "$in" "$w/p256.pdf" > /dev/null
	hex=$(python3 -c 'print("".join("%02x%02x%02x" % (i & 0xe0, (i & 0x1c) << 3, (i & 3) << 6) for i in range(256)))')
	build/econvert --fonts "$fonts" --pages colour --pictures screen --page-width 640 --picture-width 640 \
		--pens-hex "$hex" --column 600 --aspect 16 "$in" "$w/p256direct.pdf" > /dev/null
	if grep -q '/Colour' "$w/p256direct.pdf" && cmp -s "$w/p256.pdf" "$w/p256direct.pdf"; then
		echo "ok   256 pens: colour pages, the Gateway's PDF is the direct one"
	else
		echo "FAIL 256 pens through the Gateway"; exit 1
	fi
else
	cmp "$w/pens.pdf" "$w/direct.pdf" && echo "ok   pens= refused by this pdfgate: asked again without, the PDF as before"
fi
# the original's path (EConvert's Gateway mode): the Gateway's PDF as it came,
# then an update whose catalog's /Source has /Path, read so by EPDF's reader
# and by qpdf
SOURCE_PATH='C:\DOCS\MY (1).PDF' "$w/test_pigate" "$port" "$in" "$w/path.pdf"
make -s build/pdftext
if python3 -c 'import sys; a = open(sys.argv[1], "rb").read(); b = open(sys.argv[2], "rb").read(); sys.exit(not (len(b) > len(a) and b.startswith(a)))' "$w/pi.pdf" "$w/path.pdf" &&
   PDFTEXT_SOURCE=1 build/pdftext "$w/path.pdf" 1 2>&1 >/dev/null | grep -qF 'path "C:\DOCS\MY (1).PDF" bytes '"$(stat -c %s "$in")" &&
   { ! command -v qpdf > /dev/null || qpdf --check "$w/path.pdf" > /dev/null; }; then
	echo "ok   the original's path: added at the copy's end, read back"
else
	echo "FAIL the original's path"; PDFTEXT_SOURCE=1 build/pdftext "$w/path.pdf" 1 2>&1 >/dev/null | head -3
fi
"$w/test_pigate" "$port" "$in" "$w/stopped.pdf" 30 && echo "ok   a stop at 30%: nothing left"
printf 'GIF89a not a pdf' > "$w/x.pdf"
"$w/test_pigate" "$port" "$w/x.pdf" "$w/y.pdf" | grep -q 'err "pdfgate: not a PDF"' && \
	echo "ok   a refusal in pdfgate's words"
# a PDF with object streams (29 Nov 2026: the reader found none of their
# objects, and such a PDF didn't open): converted as the direct one
if command -v qpdf > /dev/null; then
	qpdf --object-streams=generate "$in" "$w/os.pdf" 2> /dev/null
	"$w/test_pigate" "$port" "$w/os.pdf" "$w/pios.pdf" > /dev/null
	build/econvert --fonts "$fonts" --pages mono --pictures screen --page-width 640 --picture-width 640 \
		"$w/os.pdf" "$w/osdirect.pdf" > /dev/null
	if [ -s "$w/pios.pdf" ] && cmp -s "$w/pios.pdf" "$w/osdirect.pdf"; then
		echo "ok   object streams: the Gateway's PDF is the direct one, byte for byte"
	else
		echo "FAIL object streams through the Gateway"
	fi
else
	echo "SKIPPED: object streams (no qpdf)"
fi
# keep=1 (decided 29 Nov 2026: "Keep the original pages"): a Gateway that
# has it converts as build/econvert --keep-original, byte for byte, its pages
# with /Original; one without refuses it and is asked again without (the PDF
# as before)
KEEP=1 "$w/test_pigate" "$port" "$in" "$w/keep.pdf" > /dev/null
if [ -n "$PDFGATE" ] && grep -q '"keep"' "$PDFGATE/pdfgate.py"; then
	build/econvert --fonts "$fonts" --pages mono --pictures screen --page-width 640 --picture-width 640 \
		--keep-original "$in" "$w/kdirect.pdf" > /dev/null
	if grep -q '/Original' "$w/kdirect.pdf" && cmp -s "$w/keep.pdf" "$w/kdirect.pdf"; then
		echo "ok   keep=1: the Gateway's PDF is the direct one with --keep-original"
	else
		echo "FAIL keep=1"
	fi
elif cmp -s "$w/keep.pdf" "$w/direct.pdf"; then
	echo "ok   keep=1 refused by this Gateway (the stand-in, or a pdfgate before it): asked again without, the PDF as before"
else
	echo "FAIL keep=1 refused: not asked again without"
fi
# truecolour=1 (decided 8 Dec 2026: the Gateway works as the Atari): a
# Gateway that has it converts as build/econvert --true-colour, byte for
# byte, its colour pages 8-bit RGB; one without refuses it and is asked
# again without (the PDF as the colour pages without it)
PAGES=colour "$w/test_pigate" "$port" "$in" "$w/col.pdf" > /dev/null
TRUECOLOUR=1 PAGES=colour "$w/test_pigate" "$port" "$in" "$w/tc.pdf" > /dev/null
if [ -n "$PDFGATE" ] && grep -q '"truecolour"' "$PDFGATE/pdfgate.py"; then
	build/econvert --fonts "$fonts" --pages colour --pictures screen --page-width 640 --picture-width 640 \
		--true-colour "$in" "$w/tcdirect.pdf" > /dev/null
	if grep -aq '/ColorSpace /DeviceRGB /BitsPerComponent 8' "$w/tcdirect.pdf" && cmp -s "$w/tc.pdf" "$w/tcdirect.pdf"; then
		echo "ok   truecolour=1: RGB colour pages, the Gateway's PDF is the direct one with --true-colour"
	else
		echo "FAIL truecolour=1"; exit 1
	fi
elif cmp -s "$w/tc.pdf" "$w/col.pdf"; then
	echo "ok   truecolour=1 refused by this Gateway (the stand-in, or a pdfgate before it): asked again without, the PDF as before"
else
	echo "FAIL truecolour=1 refused: not asked again without"; exit 1
fi
# a protected PDF (decided 1 Dec 2026; docs/GATEWAY.md): the password
# in X-PDF-Password, never the query; none or a wrong one 401 "needs a
# password"; the user's converts (no /Encrypt), and the log names neither
if command -v qpdf > /dev/null && { [ -z "$PDFGATE" ] || grep -q "X-PDF-Password" "$PDFGATE/pdfgate.py"; }; then
	qpdf --encrypt --user-password=userpw --owner-password=ownerpw --bits=256 -- "$in" "$w/prot.pdf"
	"$w/test_pigate" "$port" "$w/prot.pdf" "$w/p0.pdf" | grep -q 'needs a password' && \
		echo "ok   a protected PDF without a password: needs a password (401)"
	PDF_PASSWORD=wrong "$w/test_pigate" "$port" "$w/prot.pdf" "$w/p1.pdf" | grep -q 'needs a password' && \
		echo "ok   a wrong password: needs a password (401)"
	PDF_PASSWORD=userpw "$w/test_pigate" "$port" "$w/prot.pdf" "$w/p2.pdf" > /dev/null
	if [ -s "$w/p2.pdf" ] && ! grep -q /Encrypt "$w/p2.pdf"; then
		echo "ok   the user's password: converted, no /Encrypt"
	else
		echo "FAIL a protected PDF with its password"
	fi
	if grep -q "userpw\|d3Jvbmc\|dXNlcnB3" "$w/gate.log"; then
		echo "FAIL a password in the Gateway's log"
	else
		echo "ok   no password in the Gateway's log"
	fi
else
	echo "SKIPPED: a protected PDF (no qpdf, or a pdfgate before X-PDF-Password)"
fi
# a JPEG: the Gateway takes PDFs only (pdfgate's 415; EConvert sends a photo as
# the one-page PDF it makes)
printf '\377\330\377\340\000\020JFIF\000' > "$w/photo.jpg"
"$w/test_pigate" "$port" "$w/photo.jpg" "$w/photo.pdf" | grep -q 'err "pdfgate: not a PDF"' && \
	echo "ok   a JPEG refused in pdfgate's words"
! grep -q "$(basename "$in")" "$w/gate.log" && echo "ok   the Gateway's log names no file"
# translate=CODE (docs/GATEWAY.md): pdfgate.py, translateclient.py and
# translategate.py's stand-in engine from gateway/, with this build's aerapdf
if [ -n "$PDFGATE" ] && [ -f "$PDFGATE/translateclient.py" ]; then
	python3 tests/pigate/translate_gate.py "$PDFGATE" "$in"
else
	echo "SKIPPED: translate=CODE (no pdfgate.py with translateclient.py to run)"
fi
